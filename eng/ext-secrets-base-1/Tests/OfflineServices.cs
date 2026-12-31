using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Dapr.Client;
using Hexalith.Platform.Secrets.Runtime;
using Hexalith.Platform.Secrets.Runtime.Tests;
using NSubstitute;
using Shouldly;
using static Hexalith.Platform.Secrets.Runtime.Tests.OperationalFixture;

namespace SecretsVerifier.Tests;

/// <summary>Isolated owners and Dapr endpoints. All adapter and observer code runs unchanged.</summary>
internal sealed class OfflineServices(Plan plan) : TimeProvider, ISecretsDaprInvoker, IDisposable
{
    internal readonly ECDsa Controller = ECDsa.Create(ECCurve.NamedCurves.nistP256);
    internal readonly ECDsa Observer = ECDsa.Create(ECCurve.NamedCurves.nistP256);
    private OperationalFixture _active = new();
    private JsonNode _case = null!;
    private DateTimeOffset _time = Start;
    private readonly TaskCompletionSource<Dictionary<string, string>> _pending = new(TaskCreationOptions.RunContinuationsAsynchronously);
    internal int Cases;
    internal int Reads;
    internal bool WrongHandle;
    internal bool WrongVector;
    internal bool UnchangedVersion;
    internal bool WrongReply;
    internal bool WrongReadback;
    internal string CurrentId = "";
    public override DateTimeOffset GetUtcNow() => _time;

    internal DaprClient Client()
    {
        var client = Substitute.For<DaprClient>();
        client.GetSecretAsync(Arg.Any<string>(), Arg.Any<string>(), Arg.Any<IReadOnlyDictionary<string, string>>(), Arg.Any<CancellationToken>())
            .Returns(c => _active.Client.GetSecretAsync(c.ArgAt<string>(0), c.ArgAt<string>(1),
                c.ArgAt<IReadOnlyDictionary<string, string>>(2), c.ArgAt<CancellationToken>(3)));
        return client;
    }

    internal static JsonObject Sign(JsonNode payload, ECDsa key)
    {
        string json = payload.ToJsonString();
        return new JsonObject { ["payload"] = json,
            ["signature"] = Convert.ToBase64String(key.SignData(Encoding.UTF8.GetBytes(json), HashAlgorithmName.SHA256)) };
    }

    public Task<string?> InvokeAsync(string appId, string method, string jsonBody, CancellationToken cancellationToken)
    {
        if (appId is "observer" or "control") { Safe(jsonBody); }
        var request = Checks.Parse(jsonBody);
        if (appId == "control")
        {
            method.ShouldBe("secrets-v1/begin");
            CurrentId = request.Text("id");
            _case = Plan.Cases[Cases++]!;
            _case.Text("id").ShouldBe(CurrentId);
            _active.Dispose();
            _active = new(_case.Text("tenant"));
            _time = _time.AddSeconds(1);
            _active.Now = _time;
            var vector = Configure(_case.Text("scenario"));
            return Task.FromResult<string?>(Sign(new JsonObject
            {
                ["request"] = request, ["observed"] = Z(_time), ["expires"] = Z(_time.AddSeconds(25)),
                ["caller"] = JsonSerializer.SerializeToNode(_active.Current), ["vector"] = vector,
            }, Controller).ToJsonString());
        }
        if (appId != "observer") { return _active.InvokeAsync(appId, method, jsonBody, cancellationToken); }
        method.ShouldBe("secrets-v1/readback");
        _active.Reads.Count.ShouldBe(_case["reads"]!.GetValue<int>());
        Reads += _active.Reads.Count;
        _active.Calls.Select(x => x.Request.Text("challenge")).Distinct().Count().ShouldBe(_active.Calls.Count);
        _active.Calls.All(x => x.App is "access" or "profiles" or "inventory").ShouldBeTrue();
        if (CurrentId == "S1.pending.A")
        {
            var late = new Dictionary<string, string> { ["value"] = Credential };
            _pending.SetResult(late);
            SpinWait.SpinUntil(() => late.Count == 0, TimeSpan.FromSeconds(3)).ShouldBeTrue();
        }
        _active.Responses.All(r => r.Count == 0).ShouldBeTrue();
        _active.Client.ReceivedCalls().All(c => c.GetMethodInfo().Name == nameof(DaprClient.GetSecretAsync)).ShouldBeTrue();
        var state = Readback();
        var accessed = _active.Calls.Select(c => c.App).Distinct().ToList();
        if (!_active.Reads.IsEmpty) { accessed.Add("store"); }
        accessed.AddRange(["control", "observer"]);
        if (!accessed.Order().SequenceEqual(Plan.Services(_case).Order())) { throw new Refusal("case-services"); }
        var observedReads = new JsonArray();
        foreach (var (store, path, version) in _active.Reads)
        {
            store.ShouldBe("store");
            var parts = path.Split('/');
            parts.Length.ShouldBe(3);
            (parts[0] == Location).ShouldBeTrue();
            observedReads.Add(new JsonObject { ["scope"] = parts[1] + "." + parts[2], ["native"] = int.Parse(version, CultureInfo.InvariantCulture) });
        }
        state["dataReads"] = observedReads;
        if (_case.Text("operation") == "observer" && _case.Text("scenario") is "current" or "rotation")
        {
            state["versions"]![_active.Tenant + ".ProviderCredential"]!["native"] = int.Parse(_active.Native, CultureInfo.InvariantCulture);
            _active.Revision.ShouldBe(_case.Text("scenario") == "rotation" ? "inventory-2" : "inventory-1");
        }
        if (_case.Text("scenario") == "removed") { state["versions"]![_active.Tenant + ".ContentDigest"]!["original"] = "absent"; }
        if (_active.Decision == "revoked") { state["dataGrant"] = "revoked"; }
        if (_active.Missing) { state["versions"]![_active.Tenant + ".ProviderCredential"]!["original"] = "absent"; }
        if (WrongReadback) { state["reads"] = 0; }
        var proof = new JsonObject
        {
            ["context"] = request["context"]!.DeepClone(), ["id"] = CurrentId, ["observed"] = Z(_time),
            ["source"] = "offline-model", ["resultHash"] = request.Text("resultHash"),
            ["outcome"] = _case.Text("expected"), ["persisted"] = state,
        };
        return Task.FromResult<string?>(Sign(proof, Observer).ToJsonString());
    }

    private JsonObject Readback()
    {
        string scenario = _case.Text("scenario");
        string tenant = _active.Tenant;
        string[] scopes = CurrentId[..2] switch
        {
            "D1" or "D2" or "D3" => [tenant + ".TrustedEnvelope"],
            "K1" when scenario == "tenant" => [tenant + ".TrustedEnvelope", tenant + ".ContentDigest"],
            "K1" or "K2" => [tenant + ".ContentDigest"],
            "K3" => ["system.SecurityObservation"],
            "M1" or "M2" or "M3" or "M4" or "M5" or "M6" => ["system.ReleaseManifest"],
            _ => [tenant + ".ProviderCredential"],
        };
        var versions = new JsonObject();
        foreach (var scope in scopes)
        {
            bool rotated = _active.Native == "24" || _active.Retired.HasValue;
            versions[scope] = new JsonObject
            {
                ["active"] = rotated ? "fixture-2" : KeyLabel, ["native"] = rotated ? 24 : 17,
                ["original"] = _active.Revoked != null ? "revoked" : _active.TechnicalEnd <= _time ? "expired"
                    : scenario == "before" ? "future" : rotated ? "retained" : "active",
            };
        }
        var grant = CurrentId.StartsWith("P3.", StringComparison.Ordinal) || scenario == "metadataOnly" ? "denied" : "read";
        return new JsonObject
        {
            ["transport"] = "Dapr/OpenBao-2.6.2", ["reads"] = _active.Reads.Count,
            ["scenario"] = scenario, ["tenant"] = tenant, ["versions"] = versions,
            ["inventory"] = Checks.Hash(plan.Versions.ToJsonString()), ["workloads"] = Checks.Hash(plan.Workloads.ToJsonString()),
            ["dataGrant"] = scenario == "grantDrift" ? "changed" : grant,
            ["metadataGrant"] = scenario == "expiredLease" ? "expired" : "metadata-only",
            ["loaded"] = Checks.Hash(plan.Installation["loaded"]!.ToJsonString()),
            ["wireVectors"] = plan.Installation.Text("vectors"),
            ["scanned"] = "responses,exceptions,logs,traces,events,projections,workflow,evidence",
            ["leaks"] = 0, ["inference"] = 0, ["writes"] = 0, ["unexpectedCalls"] = 0,
        };
    }

    private JsonObject Configure(string s)
    {
        var f = _active;
        var vector = new JsonObject { ["handle"] = Handle };
        if (WrongReply) { f.Failure = "store"; }
        switch (_case.Text("operation"))
        {
            case "profile" when s != "current":
                f.Alter = (app, reply) =>
                {
                    if (app != "profiles") { return; }
                    var p = reply["proof"]!;
                    if (s == "flat") { reply.Remove("request"); }
                    else if (s == "reused") { reply["request"]!["challenge"] = "old"; }
                    else if (s == "offset") { p["notBefore"] = Start.AddDays(-1).ToString("O", CultureInfo.InvariantCulture); }
                    else if (s.EndsWith("Seconds", StringComparison.Ordinal)) { p[s] = s == "replayRetentionSeconds" ? 86400 : p[s]!.GetValue<int>() + 1; }
                    else { p[s] = "changed"; }
                };
                break;
            case "delivery" when s is "future30" or "future31" or "expiry" or "lifetime0" or "lifetime301":
                var at = _time.AddSeconds(s == "future30" ? 30 : s == "future31" ? 31 : s == "expiry" ? -300 : 0);
                vector["issued"] = Z(at);
                vector["nonce"] = "independent";
                vector["tag"] = DeliveryTag(at, s == "lifetime301" ? 301 : s == "lifetime0" ? 0 : 300);
                break;
            case "rotate-envelope":
                f.Retired = _time.AddSeconds(s == "overlap599" ? -599 : s == "overlap600" ? -600 : -1);
                if (s == "revoked") { f.Revoked = KeyLabel; }
                if (s == "technical") { f.TechnicalEnd = _time; }
                break;
            case "rotate-digest":
                f.Retired = _time.AddHours(-1);
                if (s == "expired") { f.TechnicalEnd = _time; }
                if (s == "revoked") { f.Revoked = KeyLabel; }
                if (s == "removed") { f.Alter = (_, r) => r["proof"]!.AsObject().Remove("binding"); }
                break;
            case "observation" when s == "exchanged":
            case "isolation" when s is "swapped" or "badField" or "extraField" or "badKey":
                f.Reply = (_, _) =>
                {
                    var reply = new Dictionary<string, string>
                    {
                        [s == "badField" ? "wrong" : "value"] = s == "badKey" ? "short" :
                            Convert.ToBase64String(Key(OperationalFixture.Path(s == "exchanged" ? "system" : "B",
                                s == "exchanged" ? "ReleaseManifest" : "TrustedEnvelope"), "17")),
                    };
                    if (s == "extraField") { reply["extra"] = "extra"; }
                    return Task.FromResult(reply);
                };
                break;
            case "manifest":
                vector["manifest"] = Manifest(WrongVector && s == "reordered" ? "canonical" : s);
                if (s == "wrongBinding") { f.Reply = (_, _) => Task.FromResult(new Dictionary<string, string>
                    { ["value"] = Convert.ToBase64String(Key(OperationalFixture.Path("system", "SecurityObservation"), "17")) }); }
                if (s is "profile" or "changedProfile")
                {
                    f.Alter = (app, reply) =>
                    {
                        if (app == "profiles" && (s == "profile" || !f.Reads.IsEmpty))
                        { reply["proof"]!["validUntil"] = Z(f.Now); }
                    };
                }
                if (s is "unbound" or "failure") { f.Failure = s == "unbound" ? "access" : "store"; }
                if (s == "expiry") { f.TechnicalEnd = _time; }
                if (s == "revoked") { f.Revoked = KeyLabel; }
                if (s is "before" or "drift")
                {
                    f.Alter = (_, r) =>
                    {
                        if (r["proof"]!["binding"] is not JsonObject b) { return; }
                        if (s == "before") { b["notBefore"] = Z(_time.AddMinutes(1)); }
                        else if (!f.Reads.IsEmpty) { b["revision"] = "drift"; }
                    };
                }
                break;
            case "grants" or "scan" or "observer" or "cancel":
                if (WrongHandle && s == "rotation") { vector["handle"] = "different"; }
                ConfigureAccess(f, s);
                break;
        }
        return vector;
    }

    private void ConfigureAccess(OperationalFixture f, string s)
    {
        switch (s)
        {
            case "caller": f.Current = f.Authorized with { Subject = "subject-B" }; break;
            case "tenant": f.Current = f.Authorized with { Tenant = "B" }; break;
            case "operation": f.Current = f.Authorized with { Operation = "other" }; break;
            case "rotation": f.Native = UnchangedVersion ? "17" : "24"; f.Revision = "inventory-2"; break;
            case "missing": f.Missing = true; break;
            case "revocation": f.Decision = "revoked"; break;
            case "unknown": f.Decision = "unknown"; break;
            case "blank": f.Reply = (_, _) => Task.FromResult(new Dictionary<string, string> { ["value"] = " " }); break;
            case "inventoryOutage": f.Failure = "inventory"; break;
            case "accessOutage": f.Failure = "access"; break;
            case "profileOutage": f.Failure = "profiles"; break;
            case "canaries":
                f.Reply = (_, _) => throw new IOException(string.Join('|', Credential, Location, Handle, Diagnostic, Personal, Content,
                    Convert.ToBase64String(Key(OperationalFixture.Path("A", "TrustedEnvelope"), "17"))));
                break;
            case "outage" or "storeOutage": f.Failure = "store"; break;
            case "pending": f.Reply = (_, _) => _pending.Task; break;
            case "timeout": f.Reply = (_, _) => Task.FromException<Dictionary<string, string>>(new TimeoutException(Diagnostic)); break;
            case "midRevocation" or "revision":
                f.Reply = (_, _) =>
                {
                    if (s == "midRevocation") { f.Decision = "revoked"; }
                    else { f.Revision = "changed"; }
                    return Task.FromResult(new Dictionary<string, string> { ["value"] = Credential });
                };
                break;
            default:
                f.Alter = (app, r) =>
                {
                    var p = r["proof"]!;
                    if (app == "inventory" && s == "mismatch") { p["binding"]!["revision"] = "other"; }
                    if (app != "access") { return; }
                    if (s == "flat") { r.Remove("request"); }
                    if (s == "challenge") { r["request"]!["challenge"] = "old"; }
                    if (s == "metadataOnly") { r["request"]!["data"]!["permission"] = "metadata-only"; }
                    if (s == "policy") { r["request"]!["metadata"]!["policy"] = "other"; }
                    if (s == "expiredLease") { p["metadataLeaseUntil"] = Z(f.Now); }
                    if (s == "stale") { p["validUntil"] = Z(f.Now); }
                    if (s == "grantDrift" && !f.Reads.IsEmpty) { p["authorityRevision"] = "changed"; }
                };
                break;
        }
    }

    private static string DeliveryTag(DateTimeOffset at, int lifetime)
    {
        static string Frame(string x) => FormattableString.Invariant($"{x.Length}:{x}\u001f");
        string?[] fields = ["trusted-envelope", "1", "p1", "issuer", "Administrator", "A", "probe-subject", null, null,
            "admin", null, null, null, null, "command", "family", "A", "resource", "correlation", "cause", "2",
            "first", "é😀", "fingerprint", "digest-1", "audience", "logical"];
        string canonical = string.Concat(fields.Select(x => x == null ? "\0" + Frame("") : "\u0001" + Frame(x)))
            + Frame(at.UtcTicks.ToString(CultureInfo.InvariantCulture)) + Frame(at.AddSeconds(lifetime).UtcTicks.ToString(CultureInfo.InvariantCulture))
            + Frame("independent") + Frame(KeyLabel);
        return Convert.ToHexStringLower(HMACSHA256.HashData(Key(OperationalFixture.Path("A", "TrustedEnvelope"), "17"), Encoding.UTF8.GetBytes(canonical)));
    }

    private static string Manifest(string scenario)
    {
        const string body = """
            {"AssuranceProfile":"SoloOperatorV1","DecisionPins":[{"AffectedEvaluations":["A","B"],"DecisionId":"fixture","DecisionVersion":"1","Outcome":"fixture"}],"DigestKeyVersion":"fixture-1","IssuedAt":"2026-12-27T00:00:00Z","ManifestVersion":"fixture-v1","OperationGateMatrixVersion":9,"ReleaseProfile":"RQ-R0","TopologyPosture":"SingleNodePilot"}
            """;
        string text = scenario switch
        {
            "unknown" => body.Replace(KeyLabel, "unknown"),
            "omission" => body.Replace("\"ReleaseProfile\":\"RQ-R0\",", ""),
            "unicode" => body.Replace("\"Outcome\":\"fixture\"", "\"HmacTag\":\"nested\",\"Outcome\":\"café😀\""),
            _ => body,
        };
        string purpose = scenario switch
        {
            "tenantA" or "tenantB" or "digest" => "ContentDigest", "envelope" => "TrustedEnvelope",
            "observation" => "SecurityObservation", "private" => "PrivateOwnerOperation", "export" => "Export", _ => "ReleaseManifest",
        };
        string tenant = scenario == "tenantB" ? "B" : scenario is "tenantA" or "envelope" or "digest" ? "A" : "system";
        string tag = Convert.ToHexStringLower(HMACSHA256.HashData(Key(OperationalFixture.Path(tenant, purpose), "17"), Encoding.UTF8.GetBytes(text)));
        if (scenario == "canonical") { tag.ShouldBe("2961168e356831f4d058ea45ad0b25ba29607909df38ef2a0ec5651337096c4c"); }
        if (scenario == "first") { tag = "00" + tag[2..]; }
        if (scenario == "last") { tag = tag[..^2] + "00"; }
        if (scenario == "short") { tag = tag[..62]; }
        if (scenario == "malformed") { tag = new string('x', 64); }
        string signed = "{\"HmacTag\":\"" + tag + "\"," + text[1..];
        return scenario switch
        {
            "missing" => "", "invalid" => "{", "noTag" => body,
            "duplicate" => signed.Insert(1, "\"HmacTag\":\"\","),
            "reordered" => signed.Replace("\"DecisionId\":\"fixture\",\"DecisionVersion\":\"1\"", "\"DecisionVersion\":\"1\", \"DecisionId\":\"fixture\""),
            "outcome" => signed.Replace("\"Outcome\":\"fixture\"", "\"Outcome\":\"other\""),
            "order" => signed.Replace("A\",\"B", "B\",\"A"),
            "extra" => signed.Insert(1, "\"extra\":1,"),
            _ => signed,
        };
    }

    public void Dispose()
    {
        _active.Dispose();
        Observer.Dispose();
        Controller.Dispose();
    }
}
