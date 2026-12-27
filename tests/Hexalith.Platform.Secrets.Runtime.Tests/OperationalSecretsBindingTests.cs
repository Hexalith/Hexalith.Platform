using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

using Hexalith.Platform.Custody;

using Shouldly;

using static Hexalith.Platform.Secrets.Runtime.Tests.OperationalFixture;

namespace Hexalith.Platform.Secrets.Runtime.Tests;

public sealed class OperationalSecretsBindingTests
{
    private static CancellationToken Token => TestContext.Current.CancellationToken;
    private static readonly TrustedEnvelopeIdentity Identity = new(1, "p1", "issuer",
        new(TrustedPrincipalKind.Administrator, "A", Personal, null, null, "admin", null, null, null, null),
        "command", "family", "A", "resource", "correlation", "cause", ["first", "é😀"], "fingerprint", "digest-1", "audience", "logical");
    private static readonly TimeSpan Lifetime = TimeSpan.FromSeconds(300);
    private static readonly PlatformHmacScope Digest = new("A", PlatformHmacPurpose.ContentDigest);
    private static readonly PlatformHmacScope Observation = new("system", PlatformHmacPurpose.SecurityObservation);

    private static string Tag(TrustedEnvelope delivery, string tenant = "A", string purpose = "TrustedEnvelope", string native = "17")
    {
        static string Frame(string value) => FormattableString.Invariant($"{value.Length}:{value}\u001f");
        string?[] fields = ["trusted-envelope", "1", "p1", "issuer", "Administrator", "A", Personal, null, null,
            "admin", null, null, null, null, "command", "family", "A", "resource", "correlation", "cause", "2",
            "first", "é😀", "fingerprint", "digest-1", "audience", "logical"];
        string canonical = string.Concat(fields.Select(v => v == null ? "\0" + Frame("") : "\u0001" + Frame(v)))
            + Frame(delivery.IssuedAt.UtcTicks.ToString(CultureInfo.InvariantCulture))
            + Frame(delivery.ExpiresAt.UtcTicks.ToString(CultureInfo.InvariantCulture)) + Frame(delivery.DeliveryNonce) + Frame(delivery.SigningKeyVersion);
        return Convert.ToHexStringLower(HMACSHA256.HashData(Key(OperationalFixture.Path(tenant, purpose), native), Encoding.UTF8.GetBytes(canonical)));
    }

    private static async Task<TrustedEnvelope> Issue(OperationalFixture f)
    {
        var result = await f.Get<TrustedEnvelopeAuthenticator>().IssueAsync(Identity, Lifetime, Token);
        result.Status.ShouldBe(CustodyStatus.Succeeded);
        return result.Envelope.ShouldNotBeNull();
    }

    [Theory]
    [InlineData("issuer")][InlineData("audience")][InlineData("version")][InlineData("notBefore")][InlineData("validUntil")]
    [InlineData("maximumLifetimeSeconds")][InlineData("clockSkewSeconds")][InlineData("rotationOverlapSeconds")]
    [InlineData("recoveryHorizonSeconds")][InlineData("replayRetentionSeconds")][InlineData("offset")][InlineData("missing")]
    [InlineData("extra")][InlineData("fraction")][InlineData("challenge")]
    public async Task D1_ProfileMustMatchIndependentValuesForBothOperations(string change)
    {
        using var f = new OperationalFixture();
        TrustedEnvelope delivery = await Issue(f);
        var auth = f.Get<TrustedEnvelopeAuthenticator>();
        (await auth.VerifyAsync(delivery, Identity, Token)).Status.ShouldBe(CustodyStatus.Succeeded);
        f.Reads.Clear();
        f.Alter = (app, reply) =>
        {
            if (app != "profiles") { return; }
            JsonObject p = reply["proof"]!.AsObject();
            switch (change)
            {
                case "challenge": reply["request"]!["challenge"] = "old"; break;
                case "missing": p.Remove("rotationOverlapSeconds"); break;
                case "extra": p["extra"] = true; break;
                case "fraction": p["clockSkewSeconds"] = "30"; break;
                case "offset": p["notBefore"] = Start.AddDays(-1).ToString("O", CultureInfo.InvariantCulture); break;
                case "notBefore": p[change] = Z(Start.AddHours(-1)); break;
                case "validUntil": p[change] = Z(Start.AddHours(1)); break;
                case "issuer": case "audience": case "version": p[change] = "changed"; break;
                case "replayRetentionSeconds": p[change] = 86400; break;
                default: p[change] = p[change]!.GetValue<int>() + 1; break;
            }
        };
        (await auth.IssueAsync(Identity, Lifetime, Token)).Status.ShouldNotBe(CustodyStatus.Succeeded);
        (await auth.VerifyAsync(delivery, Identity, Token)).Status.ShouldNotBe(CustodyStatus.Succeeded);
        f.Reads.ShouldBeEmpty();
    }

    [Fact]
    public async Task D1_InclusiveStartExclusiveEnd()
    {
        using var f = new OperationalFixture { Now = Start.AddDays(-1), TechnicalEnd = Start.AddDays(4) };
        await Issue(f);
        f.Now = Start.AddDays(3).AddSeconds(-1);
        var delivery = await Issue(f);
        var auth = f.Get<TrustedEnvelopeAuthenticator>();
        (await auth.VerifyAsync(delivery, Identity, Token)).Status.ShouldBe(CustodyStatus.Succeeded);
        f.Now = Start.AddDays(3);
        (await auth.VerifyAsync(delivery, Identity, Token)).Status.ShouldBe(CustodyStatus.StaleProfile);
        (await auth.IssueAsync(Identity, Lifetime, Token)).Status.ShouldBe(CustodyStatus.StaleProfile);
    }

    [Fact]
    public async Task D2_FullIndependentTagAndExactIdentity()
    {
        using var f = new OperationalFixture();
        var auth = f.Get<TrustedEnvelopeAuthenticator>();
        TrustedEnvelope d = await Issue(f);
        (d.Tag == Tag(d)).ShouldBeTrue();
        (await auth.VerifyAsync(d, Identity, Token)).Status.ShouldBe(CustodyStatus.Succeeded);
        static char Flip(char c) => c == 'a' ? 'b' : 'a';
        foreach (var bad in new[]
        {
            d with { Identity = Identity with { PayloadFingerprint = "different" } },
            d with { Identity = Identity with { LogicalCommandId = "other" } },
            d with { Identity = Identity with { Audience = "other" } },
            d with { Identity = Identity with { IdempotencyTuple = ["é😀", "first"] } },
            d with { Identity = null! }, d with { DeliveryNonce = "another" },
            d with { IssuedAt = d.IssuedAt.AddTicks(1) }, d with { ExpiresAt = d.ExpiresAt.AddTicks(-1) },
            d with { Tag = Flip(d.Tag[0]) + d.Tag[1..] }, d with { Tag = d.Tag[..^1] + Flip(d.Tag[^1]) },
            d with { Tag = d.Tag[..^2] }, d with { Tag = d.Tag + "00" },
            d with { Tag = Tag(d, "B") }, d with { Tag = Tag(d, purpose: "ContentDigest") },
        })
        {
            var result = await auth.VerifyAsync(bad, Identity, Token);
            result.Status.ShouldNotBe(CustodyStatus.Succeeded);
            result.Envelope.ShouldBeNull();
            Safe(JsonSerializer.Serialize(result));
        }
        (await auth.VerifyAsync(d, Identity with { TargetResource = "other" }, Token)).Status.ShouldBe(CustodyStatus.ScopeMismatch);
        (await auth.IssueAsync(Identity, Lifetime.Add(TimeSpan.FromTicks(1)), Token)).Status.ShouldBe(CustodyStatus.Invalid);
        (await auth.IssueAsync(Identity, TimeSpan.Zero, Token)).Status.ShouldBe(CustodyStatus.Invalid);
    }

    [Theory]
    [InlineData(0, 0, false)][InlineData(0, 300, true)][InlineData(0, 301, false)]
    [InlineData(30, 300, true)][InlineData(31, 300, false)][InlineData(-300, 300, false)]
    public async Task D2_IndependentlySignedTiming(int skew, int seconds, bool success)
    {
        using var f = new OperationalFixture();
        TrustedEnvelope d = await Issue(f);
        d = d with { IssuedAt = Start.AddSeconds(skew), ExpiresAt = Start.AddSeconds(skew + seconds) };
        var result = await f.Get<TrustedEnvelopeAuthenticator>().VerifyAsync(d with { Tag = Tag(d) }, Identity, Token);
        (result.Status == CustodyStatus.Succeeded).ShouldBe(success);
    }

    [Fact]
    public async Task D3_RotationRetirementAndFreshRedispatch()
    {
        using var f = new OperationalFixture();
        var auth = f.Get<TrustedEnvelopeAuthenticator>();
        TrustedEnvelope d = await Issue(f);
        f.Now = Start.AddSeconds(1);
        f.Retired = f.Now;
        (await auth.VerifyAsync(d, Identity, Token)).Status.ShouldBe(CustodyStatus.Succeeded);
        f.Revoked = KeyLabel;
        (await auth.VerifyAsync(d, Identity, Token)).Status.ShouldBe(CustodyStatus.RevokedKey);
        f.Revoked = null;
        f.Now = d.ExpiresAt;
        (await auth.VerifyAsync(d, Identity, Token)).Status.ShouldBe(CustodyStatus.Expired);
        var provider = f.Get<IPlatformHmacKeyProvider>();
        var scope = new PlatformHmacScope("A", PlatformHmacPurpose.TrustedEnvelope);
        f.Now = f.Retired.Value.AddSeconds(599);
        PlatformHmacKeyResolution old = await provider.ResolveAsync(scope, KeyLabel, Token);
        using (var snapshot = old.Key.ShouldNotBeNull())
        {
            snapshot.Metadata.State.ShouldBe(PlatformHmacKeyState.Retained);
            Should.Throw<InvalidOperationException>(() => snapshot.ComputeTag([1], f.Now, true));
        }
        f.Now = f.Now.AddSeconds(1);
        (await provider.ResolveAsync(scope, KeyLabel, Token)).Status.ShouldBe(CustodyStatus.OutsideKeyWindow);
        f.Now = f.Now.AddSeconds(-2);
        f.TechnicalEnd = f.Now;
        (await provider.ResolveAsync(scope, KeyLabel, Token)).Status.ShouldBe(CustodyStatus.OutsideKeyWindow);
        f.TechnicalEnd = Start.AddDays(2);
        f.Now = Start.AddSeconds(86399);
        TrustedEnvelope fresh = (await auth.IssueAsync(d.Identity, Lifetime, Token)).Envelope.ShouldNotBeNull();
        fresh.SigningKeyVersion.ShouldBe("fixture-2");
        fresh.DeliveryNonce.ShouldNotBe(d.DeliveryNonce);
        fresh.IssuedAt.ShouldBe(f.Now);
        fresh.ExpiresAt.ShouldBe(f.Now + Lifetime);
        (fresh.Tag != d.Tag && fresh.Tag == Tag(fresh, native: "24")).ShouldBeTrue();
        fresh.Identity.LogicalCommandId.ShouldBe(d.Identity.LogicalCommandId);
        fresh.Identity.IdempotencyTuple.ShouldBe(d.Identity.IdempotencyTuple);
        fresh.Identity.PayloadFingerprint.ShouldBe(d.Identity.PayloadFingerprint);
        fresh.Identity.DigestKeyVersion.ShouldBe(d.Identity.DigestKeyVersion);
        (await auth.VerifyAsync(fresh, Identity, Token)).Status.ShouldBe(CustodyStatus.Succeeded);
        f.Calls.All(c => c.App is "access" or "profiles" or "inventory").ShouldBeTrue();
    }

    private static Task<PlatformHmacResult> Compute(OperationalFixture f, PlatformHmacScope scope, string? version = null)
        => f.Get<PlatformHmacService>().DigestAsync(scope, [Content, null, "é"], version, Token);

    [Theory]
    [InlineData("A")][InlineData("B")]
    public async Task K1_K2_TenantAndPurposeIsolationRetainedDigest(string tenant)
    {
        using var f = new OperationalFixture(tenant);
        var scope = Digest with { TenantId = tenant };
        var other = scope with { TenantId = tenant == "A" ? "B" : "A" };
        var identity = Identity with { TargetTenantId = tenant, Principal = Identity.Principal with { ActorTenantId = tenant } };
        var auth = f.Get<TrustedEnvelopeAuthenticator>();
        var issued = await auth.IssueAsync(identity, Lifetime, Token);
        issued.Status.ShouldBe(CustodyStatus.Succeeded);
        (await auth.VerifyAsync(issued.Envelope!, identity, Token)).Status.ShouldBe(CustodyStatus.Succeeded);
        PlatformHmacResult original = await Compute(f, scope);
        original.Status.ShouldBe(CustodyStatus.Succeeded);
        original.KeyVersion.ShouldBe(KeyLabel);
        f.Reads.ToArray().ShouldBe(Enumerable.Repeat(("store", OperationalFixture.Path(tenant, "TrustedEnvelope"), "17"), 4)
            .Concat(Enumerable.Repeat(("store", OperationalFixture.Path(tenant, "ContentDigest"), "17"), 2)).ToArray());
        f.Reads.Clear();
        (await Compute(f, other)).Status.ShouldNotBe(CustodyStatus.Succeeded);
        (await Compute(f, scope, "unknown")).Status.ShouldNotBe(CustodyStatus.Succeeded);
        var provider = f.Get<IPlatformHmacKeyProvider>();
        foreach (var invalid in new[] { other, new("system", PlatformHmacPurpose.ContentDigest),
            new(tenant, PlatformHmacPurpose.SecurityObservation), new(tenant, PlatformHmacPurpose.ReleaseManifest),
            new(tenant, PlatformHmacPurpose.PrivateOwnerOperation), new(tenant, (PlatformHmacPurpose)999) })
        {
            (await provider.ResolveAsync(invalid, KeyLabel, Token)).Status.ShouldNotBe(CustodyStatus.Succeeded);
        }
        f.Reads.ShouldBeEmpty();
        f.Retired = Start;
        f.Now = Start.AddHours(1);
        PlatformHmacResult current = await Compute(f, scope);
        current.Status.ShouldBe(CustodyStatus.Succeeded);
        current.KeyVersion.ShouldBe("fixture-2");
        current.Digest.ShouldNotBe(original.Digest);
        (await Compute(f, scope, original.KeyVersion)).ShouldBe(original);
        f.Reads.Select(r => r.NativeVersion).ShouldBe(["24", "24", "17", "17"]);
        using var foreign = new OperationalFixture(other.TenantId);
        var foreignDigest = await Compute(foreign, other, KeyLabel);
        foreignDigest.Status.ShouldBe(CustodyStatus.Succeeded);
        foreignDigest.Digest.ShouldNotBe(original.Digest);
        f.Reads.Clear();
        f.Revoked = KeyLabel;
        (await Compute(f, scope, KeyLabel)).Status.ShouldBe(CustodyStatus.RevokedKey);
        f.Revoked = null;
        f.TechnicalEnd = f.Now;
        (await Compute(f, scope, KeyLabel)).Status.ShouldBe(CustodyStatus.OutsideKeyWindow);
        f.TechnicalEnd = Start.AddDays(2);
        f.Alter = (app, reply) => { if (app == "inventory") { reply["proof"]!["binding"] = null; } };
        (await Compute(f, scope, KeyLabel)).Status.ShouldNotBe(CustodyStatus.Succeeded);
        f.Reads.ShouldBeEmpty();
    }

    [Theory]
    [InlineData("store")][InlineData("tenantId")][InlineData("purpose")][InlineData("requestedVersion")]
    [InlineData("secretField")][InlineData("secretReference")][InlineData("secretVersion")][InlineData("revision")]
    [InlineData("0")][InlineData("01")][InlineData("+1")][InlineData("latest")][InlineData("malformed")]
    [InlineData("short")][InlineData("extra")][InlineData("wrong")][InlineData("foreign")][InlineData("missing")]
    public async Task K1_ExactRequestNoFallback(string change)
    {
        using var f = new OperationalFixture();
        (await Compute(f, Digest, KeyLabel)).Status.ShouldBe(CustodyStatus.Succeeded);
        f.Reads.Clear();
        f.Alter = (app, reply) =>
        {
            if (app == "profiles") { return; }
            JsonNode binding = reply["proof"]!["binding"]!;
            switch (change)
            {
                case "store": reply["request"]!["storeName"] = "other"; break;
                case "tenantId": case "purpose": case "requestedVersion": reply["request"]![change] = "other"; break;
                case "secretField": case "secretReference": case "secretVersion": case "revision":
                    if (app == "inventory") { binding[change] = "other"; }
                    break;
                case "0": case "01": case "+1": binding["secretVersion"] = change; break;
                case "latest": binding["secretReference"] = "test/latest"; break;
            }
        };
        f.Reply = (_, _) =>
        {
            var response = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            string value = Convert.ToBase64String(Key(OperationalFixture.Path("A", "ContentDigest"), "17"));
            if (change == "foreign") { value = Convert.ToBase64String(Key(OperationalFixture.Path("B", "ContentDigest"), "17")); }
            if (change == "short") { value = Convert.ToBase64String(new byte[31]); }
            if (change == "malformed") { value = new string('!', 44); }
            if (change == "extra") { response["extra"] = value; }
            if (change != "missing") { response[change == "wrong" ? "VALUE" : "value"] = value; }
            return Task.FromResult(response);
        };
        (await Compute(f, Digest, KeyLabel)).Status.ShouldNotBe(CustodyStatus.Succeeded);
        f.Reads.Count.ShouldBe(change is "malformed" or "short" or "extra" or "wrong" or "foreign" or "missing" ? 1 : 0);
        f.Responses.All(r => r.Count == 0).ShouldBeTrue();
    }

    private const string Body = """
        {"AssuranceProfile":"SoloOperatorV1","DecisionPins":[{"AffectedEvaluations":["A","B"],"DecisionId":"fixture","DecisionVersion":"1","Outcome":"fixture"}],"DigestKeyVersion":"fixture-1","IssuedAt":"2026-12-27T00:00:00Z","ManifestVersion":"fixture-v1","OperationGateMatrixVersion":9,"ReleaseProfile":"RQ-R0","TopologyPosture":"SingleNodePilot"}
        """;
    private const string Known = "2961168e356831f4d058ea45ad0b25ba29607909df38ef2a0ec5651337096c4c";

    [Fact]
    public async Task K3_ManifestM1ThroughM6AndSystemSeparation()
    {
        using var f = new OperationalFixture();
        var verifier = f.Get<ReleaseManifestHmacVerifier>();
        static string Document(string body, string tag) => "{ \"HmacTag\":\"" + tag + "\", " + body[1..];
        Task<CustodyStatus> Verify(string text) => verifier.VerifyAsync(Encoding.UTF8.GetBytes(text), Token);
        string valid = Document(Body, Known);
        (await Verify(valid)).ShouldBe(CustodyStatus.Succeeded);
        f.Calls.Where(c => c.App != "profiles").All(c => c.Request["requestedVersion"]?.ToString() == KeyLabel
            && c.Request["purpose"]?.ToString() == "ReleaseManifest" && c.Request["tenantId"]?.ToString() == "system").ShouldBeTrue();
        f.Reads.Count.ShouldBe(2);
        f.Reads.All(r => r.Reference == OperationalFixture.Path("system", "ReleaseManifest")).ShouldBeTrue();
        (await Verify(valid.Replace("\"DecisionId\":\"fixture\",\"DecisionVersion\":\"1\"", "\"DecisionVersion\":\"1\",\"DecisionId\":\"fixture\"")))
            .ShouldBe(CustodyStatus.Succeeded);
        (await Verify(valid.Replace("fixture-v1", "other"))).ShouldBe(CustodyStatus.InvalidTag);
        (await Verify(valid.Replace("A\",\"B", "B\",\"A"))).ShouldBe(CustodyStatus.InvalidTag);
        f.Reads.Clear();
        foreach (string malformed in new[] { "", "{", Body, Document(Body, Known[..62]), valid.Insert(1, "\"HmacTag\":\"\",") })
        {
            (await Verify(malformed)).ShouldBe(CustodyStatus.Invalid);
        }
        string omitted = Body.Replace("\"ReleaseProfile\":\"RQ-R0\",", "");
        string omittedTag = Convert.ToHexStringLower(HMACSHA256.HashData(Key(OperationalFixture.Path("system", "ReleaseManifest"), "17"), Encoding.UTF8.GetBytes(omitted)));
        (await Verify(Document(omitted, omittedTag))).ShouldBe(CustodyStatus.Invalid);
        f.Reads.ShouldBeEmpty();
        string unknown = Body.Replace(KeyLabel, "unknown");
        byte[] manifest = Key(OperationalFixture.Path("system", "ReleaseManifest"), "17");
        (await Verify(Document(unknown, Convert.ToHexStringLower(HMACSHA256.HashData(manifest, Encoding.UTF8.GetBytes(unknown))))))
            .ShouldNotBe(CustodyStatus.Succeeded);
        f.Revoked = KeyLabel;
        (await Verify(valid)).ShouldBe(CustodyStatus.RevokedKey);
        f.Reads.ShouldBeEmpty();
        f.Revoked = null;
        // Independent Node.js vector from UTF-16 key sorting, JSON.stringify and createHmac.
        const string expected = "3b6fb10f1fc33827ea60eb02568cd42128157a26678ce1247efc80c38c510fad";
        string body = Body.Replace("\"Outcome\":\"fixture\"",
            """
            "Outcome":"caf\u00e9\ud83d\ude00\n\"\\\/\u000F\u2028","HmacTag":"nested"
            """);
        body = body[..^1] + """
            ,"Extra":{"\uE000":true,"😀":[null,false,-0,1e-6,1e-7,1e21,1e20,333333333.33333329,5e-324]}}
            """;
        (await Verify(Document(body, expected))).ShouldBe(CustodyStatus.Succeeded);
        (await Verify(Document(body.Replace("nested", "other"), expected))).ShouldBe(CustodyStatus.InvalidTag);
        (await Compute(f, Observation)).Status.ShouldBe(CustodyStatus.Succeeded);
        byte[] observation = Key(OperationalFixture.Path("system", "SecurityObservation"), "17");
        string foreignTag = Convert.ToHexStringLower(HMACSHA256.HashData(observation, Encoding.UTF8.GetBytes(Body)));
        f.Reply = (path, _) => Task.FromResult(new Dictionary<string, string>
            { ["value"] = Convert.ToBase64String(path.EndsWith("ReleaseManifest", StringComparison.Ordinal) ? observation : manifest) });
        (await Verify(Document(Body, foreignTag))).ShouldNotBe(CustodyStatus.Succeeded);
        (await Compute(f, Observation)).Status.ShouldNotBe(CustodyStatus.Succeeded);
        f.Reply = (_, _) =>
        {
            f.Alter = (app, reply) => { if (app == "profiles") { reply["proof"]!["issuer"] = "other"; } };
            return Task.FromResult(new Dictionary<string, string> { ["value"] = Convert.ToBase64String(manifest) });
        };
        (await Verify(valid)).ShouldNotBe(CustodyStatus.Succeeded);
        f.Alter = null;
        f.Reply = null;
        f.Failure = "store";
        var failed = await Verify(valid);
        failed.ShouldBe(CustodyStatus.Unavailable);
        Safe(failed.ToString());
    }

    [Theory]
    [InlineData("data")][InlineData("metadata")][InlineData("revoked")][InlineData("expired")]
    [InlineData("stale")][InlineData("revision")][InlineData("caller")][InlineData("lease")]
    [InlineData("inventory")][InlineData("access")][InlineData("profiles")][InlineData("store")]
    public async Task K4_S2_AuthorizationBeforeReadAndNoCachedSuccess(string change)
    {
        using var f = new OperationalFixture();
        (await Compute(f, Digest)).Status.ShouldBe(CustodyStatus.Succeeded);
        f.Reads.Clear();
        f.Failure = change;
        if (change == "revoked") { f.Decision = "revoked"; }
        if (change == "caller") { f.Current = f.Authorized with { Revision = "other" }; }
        f.Alter = (app, reply) =>
        {
            if (app == "access")
            {
                JsonNode request = reply["request"]!;
                JsonNode proof = reply["proof"]!;
                switch (change)
                {
                    case "data": request["data"] = request["metadata"]!.DeepClone(); break;
                    case "metadata": request["metadata"]!["policy"] = "read-policy"; break;
                    case "expired": proof["dataLeaseUntil"] = Z(Start); break;
                    case "lease": proof["metadataLeaseUntil"] = Z(Start); break;
                    case "stale": proof["observedAt"] = Z(Start.AddMinutes(-1)); break;
                    case "revision": proof["binding"]!["revision"] = "foreign"; break;
                }
            }
        };
        var failed = await Compute(f, Digest);
        failed.Status.ShouldNotBe(CustodyStatus.Succeeded);
        failed.Digest.ShouldBeNull();
        Safe(JsonSerializer.Serialize(failed));
        f.Reads.Count.ShouldBe(change == "store" ? 1 : 0);
        f.Failure = null;
        f.Decision = "authorized";
        f.Current = f.Authorized;
        f.Alter = null;
        (await Compute(f, Digest)).Status.ShouldBe(CustodyStatus.Succeeded);
    }

    [Theory]
    [InlineData("profile")][InlineData("caller")][InlineData("key")][InlineData("inventory")][InlineData("revoked")]
    [InlineData("grant")][InlineData("expired")][InlineData("outage")][InlineData("material")]
    public async Task K4_ChangesDuringSuspendedRead(string change)
    {
        using var f = new OperationalFixture();
        var d = await Issue(f);
        var auth = f.Get<TrustedEnvelopeAuthenticator>();
        (await auth.VerifyAsync(d, Identity, Token)).Status.ShouldBe(CustodyStatus.Succeeded);
        f.Reads.Clear();
        var pending = new TaskCompletionSource<Dictionary<string, string>>(TaskCreationOptions.RunContinuationsAsynchronously);
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        f.Reply = (_, _) => { entered.TrySetResult(); return pending.Task; };
        Task<TrustedEnvelopeResult> verify = auth.VerifyAsync(d, Identity, Token);
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(5), Token);
        if (change == "profile") { f.Alter = (app, r) => { if (app == "profiles") { r["proof"]!["issuer"] = "other"; } }; }
        if (change == "caller") { f.Current = null; }
        if (change == "key") { f.Retired = Start; }
        if (change == "inventory") { f.Revision = "inventory-2"; }
        if (change == "revoked") { f.Revoked = KeyLabel; }
        if (change == "grant") { f.Decision = "revoked"; }
        if (change == "expired") { f.Now = Start.AddSeconds(20); }
        if (change == "outage") { f.Failure = "access"; }
        byte[] key = Key(OperationalFixture.Path(change == "material" ? "B" : "A", "TrustedEnvelope"), "17");
        pending.SetResult(new() { ["value"] = Convert.ToBase64String(key) });
        (await verify).Status.ShouldNotBe(CustodyStatus.Succeeded);
        f.Reads.Count.ShouldBe(1);
        f.Responses.All(r => r.Count == 0).ShouldBeTrue();
    }

    [Theory]
    [InlineData(true)][InlineData(false)]
    public async Task S1_SecondReadCancelledAndLateResultCleared(bool fault)
    {
        using var f = new OperationalFixture();
        (await Compute(f, Digest)).Status.ShouldBe(CustodyStatus.Succeeded);
        var capture = new Capture(f.Get<IPlatformHmacKeyProvider>());
        var service = new PlatformHmacService(capture, f.Get<IPlatformSigningProfileProvider>(), f);
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var pending = new TaskCompletionSource<Dictionary<string, string>>(TaskCreationOptions.RunContinuationsAsynchronously);
        f.Reads.Clear();
        f.Reply = (path, native) =>
        {
            if (f.Reads.Count == 1) { return Task.FromResult(new Dictionary<string, string> { ["value"] = Convert.ToBase64String(Key(path, native)) }); }
            entered.TrySetResult();
            return pending.Task;
        };
        using var cts = CancellationTokenSource.CreateLinkedTokenSource(Token);
        var result = service.DigestAsync(Digest, [Content], cancellationToken: cts.Token);
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(5), Token);
        cts.Cancel();
        Safe((await Should.ThrowAsync<OperationCanceledException>(result)).ToString());
        var snapshot = capture.Keys.Single();
        snapshot.IsDisposed.ShouldBeTrue();
        var bytes = (byte[])typeof(PlatformHmacKeySnapshot).GetField("_key",
            System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic)!.GetValue(snapshot)!;
        bytes.All(b => b == 0).ShouldBeTrue();
        if (fault) { pending.SetException(new IOException(Diagnostic)); }
        else
        {
            var late = new Dictionary<string, string> { ["value"] = Convert.ToBase64String(Key(OperationalFixture.Path("A", "ContentDigest"), "17")) };
            pending.SetResult(late);
            await Task.Run(() => SpinWait.SpinUntil(() => late.Count == 0, TimeSpan.FromSeconds(3)), Token);
            late.ShouldBeEmpty();
        }
        result.IsCanceled.ShouldBeTrue();
        f.Reads.Count.ShouldBe(2);
    }

    private sealed class Capture(IPlatformHmacKeyProvider inner) : IPlatformHmacKeyProvider
    {
        internal List<PlatformHmacKeySnapshot> Keys { get; } = [];

        public async ValueTask<PlatformHmacKeyResolution> ResolveAsync(PlatformHmacScope scope, string? version = null,
            CancellationToken cancellationToken = default)
        {
            var result = await inner.ResolveAsync(scope, version, cancellationToken);
            if (result.Key is { } key) { Keys.Add(key); }
            return result;
        }
    }

    [Theory]
    [InlineData("digest")][InlineData("issue")][InlineData("verify")][InlineData("manifest")]
    public async Task K4_RevisionMustMatchAcrossBothResolutions(string operation)
    {
        using var f = new OperationalFixture();
        var auth = f.Get<TrustedEnvelopeAuthenticator>();
        var delivery = await Issue(f);
        async Task<CustodyStatus> Run() => operation switch
        {
            "digest" => (await Compute(f, Digest)).Status,
            "issue" => (await auth.IssueAsync(Identity, Lifetime, Token)).Status,
            "verify" => (await auth.VerifyAsync(delivery, Identity, Token)).Status,
            _ => await f.Get<ReleaseManifestHmacVerifier>().VerifyAsync(
                Encoding.UTF8.GetBytes(Body[..^1] + ",\"HmacTag\":\"" + Known + "\"}"), Token),
        };
        (await Run()).ShouldBe(CustodyStatus.Succeeded);
        int grants = 0;
        f.Alter = (app, _) =>
        {
            if (app == "inventory" && ++grants == 2) { f.Revision = "inventory-2"; }
        };
        (await Run()).ShouldNotBe(CustodyStatus.Succeeded);
    }

    [Fact]
    public async Task S2_ResultsAndDiagnosticsContainNoPrivateInputs()
    {
        using var f = new OperationalFixture();
        await f.AssertIsolatedAsync(async () =>
        {
            var delivery = await Issue(f);
            Safe(JsonSerializer.Serialize(await Compute(f, Observation)));
            Safe(JsonSerializer.Serialize(await Compute(f, Digest)));
            f.Failure = "store";
            Safe(JsonSerializer.Serialize(await f.Get<TrustedEnvelopeAuthenticator>().VerifyAsync(delivery, Identity, Token)));
            Safe(JsonSerializer.Serialize(await Compute(f, Digest)));
            f.Responses.All(r => r.Count == 0).ShouldBeTrue();
        });
    }
}
