using Hexalith.Platform.Secrets.Runtime.Tests;
using Shouldly;
using System.Diagnostics;
using Hexalith.Agents.Server.Ports;
using NSubstitute;
using static SecretsVerifier.Checks;

namespace SecretsVerifier.Tests;

/// <summary>Public adapter paths, independent authorization, plan and evidence checks.</summary>
public sealed class VerifierTests
{
    static VerifierTests() => Directory.SetCurrentDirectory(Environment.GetEnvironmentVariable("SECRETS_SOURCE")!);
    private static readonly DateTimeOffset Now = OperationalFixture.Start;
    private static readonly string Target = Hash("revision")[..40];
    private static readonly string Harness = Hash("harness");
    private static string Graph => Read(Environment.GetEnvironmentVariable("SECRETS_GRAPH")!);
    private static Plan Offline() => new(Plan.Root + "/synthetic", Plan.OfflinePins, false, Now, Graph);

    /// <summary>Runs all cases through the installed handlers with substituted external services only.</summary>
    [Fact]
    public async Task CampaignAndReceiptAsync()
    {
        var plan = Offline();
        using var services = new OfflineServices(plan);
        using var client = services.Client();
        var context = Receipt.Context(plan, Harness, Target, Hash("run"));
        var campaign = new Campaign(plan, services, client, services, services.Controller, services.Observer, () => { });
        using var root = new Activity("campaign").Start();
        int emissions = 0;
        using var listener = new ActivityListener
        {
            ShouldListenTo = _ => true,
            Sample = (ref ActivityCreationOptions<ActivityContext> _) => ActivitySamplingResult.AllData,
            ActivityStarted = a => { if (a.TraceId == root.TraceId) { Interlocked.Increment(ref emissions); } },
        };
        ActivitySource.AddActivityListener(listener);
        JsonObject receipt;
        try { receipt = await campaign.ExecuteAsync(context, TestContext.Current.CancellationToken); }
        catch (Exception e) { throw new Exception(services.CurrentId + " " + e.GetType().Name + (e is Refusal ? e.Message : "")); }
        emissions.ShouldBe(0);
        root.Events.ShouldBeEmpty();
        root.Tags.ShouldBeEmpty();
        root.Baggage.ShouldBeEmpty();
        client.ReceivedCalls().All(c => c.GetMethodInfo().Name == "GetSecretAsync").ShouldBeTrue();
        services.Cases.ShouldBe(131);
        services.Reads.ShouldBe(Plan.Cases.Sum(s => s!["reads"]!.GetValue<int>()));
        OperationalFixture.Safe(receipt.ToJsonString());
        Should.Throw<ShouldAssertException>(() => OperationalFixture.Safe(OperationalFixture.Diagnostic));
        var now = services.GetUtcNow();
        void Validate(JsonNode candidate) => Receipt.Verify(candidate, context, plan, services.Observer, now);
        Validate(Parse(receipt.ToJsonString()));
        foreach (string field in new[] { "run", "harness", "target", "inputs", "environment", "installation", "level" })
        {
            var changed = receipt.DeepClone();
            changed["context"]![field] = Hash("different-" + field);
            Should.Throw<Refusal>(() => Validate(changed));
        }
        foreach (string mutation in new[] { "duplicate", "omitted", "failed", "skipped", "link", "signature",
            "commitment", "persisted", "source", "outcome", "stale", "mixed", "refusal-only", "simulated" })
        {
            var changed = receipt.DeepClone();
            var rows = changed["results"]!.AsArray();
            var first = rows[0]!;
            var proof = Receipt.Open(first["evidence"]!, services.Observer);
            switch (mutation)
            {
                case "duplicate": rows[1] = first.DeepClone(); break;
                case "omitted": rows.RemoveAt(0); break;
                case "failed" or "skipped": first["status"] = mutation; break;
                case "link": first["link"] = "urn:sha256:" + Hash("changed"); break;
                case "signature": first["evidence"]!["signature"] = Convert.ToBase64String(new byte[64]); break;
                case "commitment": proof["resultHash"] = Hash("different"); break;
                case "persisted": proof["persisted"]!.AsObject().Remove("inventory"); break;
                case "stale": proof["observed"] = OperationalFixture.Z(Now.AddDays(-1)); break;
                case "mixed": proof["context"]!["run"] = Hash("other"); break;
                case "outcome" or "refusal-only": proof["outcome"] = "Unavailable"; break;
                default: proof["source"] = mutation; break;
            }
            if (mutation != "signature") { first["evidence"] = OfflineServices.Sign(proof, services.Observer); }
            if (mutation != "link") { first["link"] = "urn:sha256:" + Hash(first["evidence"]!.ToJsonString()); }
            Should.Throw<Refusal>(() => Validate(changed));
        }
        Should.Throw<Refusal>(() => Receipt.Verify(receipt, context, plan, services.Observer, now.AddMinutes(16)));
    }

    /// <summary>Either a failed control or an independent wrong read count ends execution.</summary>
    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task WrongReplyAsync(bool wrongData)
    {
        var plan = Offline();
        using var services = new OfflineServices(plan) { WrongReply = wrongData, WrongReadback = !wrongData };
        using var client = services.Client();
        var campaign = new Campaign(plan, services, client, services, services.Controller, services.Observer, () => { });
        await Should.ThrowAsync<Refusal>(() => campaign.ExecuteAsync(Receipt.Context(plan, Harness, Target, Hash("run")),
            TestContext.Current.CancellationToken));
        services.Cases.ShouldBe(1);
    }

    /// <summary>Independent pins reject substitution even after recomputing the submitted packet.</summary>
    [Fact]
    public void InputSubstitution()
    {
        var path = Directory.CreateTempSubdirectory().FullName;
        foreach (var file in Directory.EnumerateFiles(Plan.Root + "/synthetic"))
        {
            File.Copy(file, Path.Combine(path, Path.GetFileName(file)));
        }
        var original = Plan.OfflinePins;
        Plan Check(bool installed = false) => new(path, original, installed, Now, Graph);
        Check().Installed.ShouldBeFalse();
        Should.Throw<Refusal>(() => Check(true));
        foreach (var (file, field) in new (string, string)[]
        {
            ("profile", "issuer"), ("profile", "validUntil"), ("versions", "A.TrustedEnvelope"),
            ("workloads", "data"), ("workloads", "metadataRecord"), ("installation", "transport"),
            ("installation", "images"), ("installation", "inventory"), ("installation", "access"),
            ("installation", "trust"), ("installation", "observer"), ("installation", "loaded"),
            ("installation", "vectors"), ("installation", "routes"),
        })
        {
            string target = Path.Combine(path, file + ".json");
            var body = Read(target);
            var modified = Parse(body);
            modified[field] = "changed";
            File.WriteAllText(target, modified.ToJsonString());
            var packet = Parse(Read(Plan.Root + "/synthetic/manifest.json"));
            packet["files"]![file] = Hash(Read(target));
            File.WriteAllText(Path.Combine(path, "manifest.json"), packet.ToJsonString());
            Should.Throw<Refusal>(() => Check()).Message.ShouldBe(file);
            File.WriteAllText(target, body);
        }
        foreach (string mutation in new[] { "remove", "disable", "replace", "duplicate" })
        {
            var cases = Plan.Cases.DeepClone().AsArray();
            if (mutation == "remove") { cases.RemoveAt(0); }
            else if (mutation == "duplicate") { cases[1] = cases[0]!.DeepClone(); }
            else { cases[0]!["id"] = mutation; }
            File.WriteAllText(Path.Combine(path, "cases.json"), cases.ToJsonString());
            Should.Throw<Refusal>(() => Check()).Message.ShouldBe("cases");
        }
        foreach (string key in new[] { "roots", "platformSource", "catalog", "extensionApi", "packages", "sdk", "observer", "projects" })
        {
            var changed = Parse(Graph);
            changed[key] = "other";
            Should.Throw<Refusal>(() => new Plan(Plan.Root + "/synthetic", original, false, Now, changed.ToJsonString()))
                .Message.ShouldBe("release");
        }
        Should.Throw<Refusal>(() => new Plan(Plan.Root + "/synthetic", original, false, Now.AddDays(4), Graph));
        Should.Throw<System.Text.Json.JsonException>(() => Parse("""{"a":1,"a":2}"""));
        Should.Throw<Refusal>(() => Parse("""{"t":"2026-10-29T14:00:00+00:00"}""").Utc("t"));
    }

    /// <summary>Checks every accepted field and the caller independently from offline plan completeness.</summary>
    [Fact]
    public void OwnerAndDependencyEligibility()
    {
        var plan = Offline();
        var enrollment = new JsonObject { ["uid"] = 1001u, ["target"] = Target, ["date"] = "2026-12-27", ["harness"] = Harness };
        var accepted = new JsonObject
        {
            ["record"] = Registration.Record(Target, "2026-12-27", plan.Inputs, Harness), ["by"] = "Platform Maintainer",
            ["decision"] = "Accepted", ["acceptedAt"] = OperationalFixture.Z(Now), ["expires"] = OperationalFixture.Z(Now.AddHours(1)),
            ["ownerUid"] = 1001u, ["installation"] = "offline", ["vectors"] = plan.Installation.Text("vectors"),
            ["confirmedByAgents"] = true,
            ["source"] = $"https://github.com/Hexalith/Hexalith.Agents/blob/{Target}/_bmad-output/initiative-agents/external-dependency-register.md",
        };
        void Check(JsonNode register) => Registration.Check(plan, register, enrollment, 1001, Now);
        Check(accepted);
        Should.Throw<Refusal>(() => Registration.Check(plan, accepted, enrollment, 1002, Now));
        foreach (var (key, _) in accepted["record"]!.AsObject())
        {
            var modified = accepted.DeepClone();
            modified["record"]!.AsObject().Remove(key);
            Should.Throw<Refusal>(() => Check(modified));
            modified["record"]![key] = "Uncommitted";
            Should.Throw<Refusal>(() => Check(modified));
        }
        foreach (var key in new[] { "decision", "by", "source", "installation", "vectors", "acceptedAt" })
        {
            var modified = accepted.DeepClone();
            modified[key] = "Declined";
            Should.Throw<Refusal>(() => Check(modified));
        }
        var self = accepted.DeepClone();
        self["record"]!["CompatibilityContractAndVerificationCommand"]!["command"] = "self";
        Should.Throw<Refusal>(() => Check(self));

        const string peer = "EXT-GATEWAY-1";
        plan.Installation["routes"]!["inventory"] = new JsonArray(peer);
        Should.Throw<Refusal>(() => Check(accepted));
        var binding = new JsonObject { ["owner"] = "Gateway", ["target"] = Target, ["inputs"] = Hash(peer),
            ["command"] = "gateway", ["installation"] = "offline" };
        enrollment["peers"] = new JsonObject { [peer] = binding };
        var actual = new JsonObject { ["binding"] = binding.DeepClone(), ["status"] = "Available", ["passing"] = true,
            ["expires"] = OperationalFixture.Z(Now.AddHours(1)) };
        accepted["peers"] = new JsonObject { [peer] = actual };
        Check(accepted);
        plan.Dependencies(Plan.Cases.First(x => x!.Text("id") == "P2.absent.A")).ShouldBeEmpty();
        plan.Dependencies(Plan.Cases.First(x => x!.Text("id") == "P1.current.A")).ShouldBe([peer]);
        actual["passing"] = false;
        Should.Throw<Refusal>(() => Check(accepted));
        actual["passing"] = true;
        actual["binding"]!["target"] = Hash(peer)[..40];
        Should.Throw<Refusal>(() => Check(accepted));
        actual["binding"] = binding.DeepClone();
        actual["status"] = "Uncommitted";
        Should.Throw<Refusal>(() => Check(accepted));
        actual["status"] = "Committed";
        Should.Throw<Refusal>(() => Check(accepted));
        var joint = new JsonObject
        {
            ["participants"] = new JsonObject
            {
                [Plan.Id] = new JsonObject { ["binding"] = accepted["record"]!.DeepClone(), ["approvedBy"] = "Platform Maintainer" },
                [peer] = new JsonObject { ["binding"] = binding.DeepClone(), ["approvedBy"] = "Gateway" },
            },
            ["order"] = new JsonArray(Plan.Id, peer), ["criteria"] = "all-cases-pass", ["decision"] = "Approved",
            ["approvedAt"] = OperationalFixture.Z(Now), ["expires"] = OperationalFixture.Z(Now.AddMinutes(5)),
            ["current"] = Plan.Id, ["mutuallyDependent"] = true,
        };
        accepted["joint"] = joint;
        enrollment["joint"] = joint.DeepClone();
        Check(accepted);
        joint["order"] = new JsonArray(peer, Plan.Id);
        enrollment["joint"] = joint.DeepClone();
        Should.Throw<Refusal>(() => Check(accepted)).Message.ShouldBe("joint-progress");
        accepted["completed"] = new JsonObject { [peer] = new JsonObject { ["at"] = OperationalFixture.Z(Now),
            ["receipt"] = Hash("receipt"), ["binding"] = binding.DeepClone(), ["decision"] = "passed" } };
        Check(accepted);
        foreach (string key in new[] { "participants", "order", "criteria", "current", "decision" })
        {
            var changed = accepted.DeepClone();
            changed["joint"]![key] = "altered";
            Should.Throw<Refusal>(() => Check(changed));
        }
        foreach (string key in new[] { "owner", "inputs", "target", "command" })
        {
            var changed = accepted.DeepClone();
            changed["joint"]!["participants"]![peer]!["binding"]![key] = "other";
            Should.Throw<Refusal>(() => Check(changed));
        }
    }

    /// <summary>A late normal return must never be reported as observed cancellation.</summary>
    [Fact]
    public async Task LatePositiveIsNotCancellationAsync()
    {
        var observer = Substitute.For<IProviderSecretReferenceObserver>();
        using var cancel = new CancellationTokenSource();
        observer.ObserveAsync("provider", "model", "reference", cancel.Token).Returns(_ =>
        {
            cancel.Cancel();
            return Task.FromResult(ProviderSecretReferenceObservation.Resolvable(DateTimeOffset.UtcNow));
        });
        var probe = new ProviderProbe(observer, TimeProvider.System, "A", "provider", "model", "reference", "Cancelled");
        await Should.ThrowAsync<Refusal>(() => probe.CheckAsync(false, cancel.Token));
    }

    /// <summary>A passing classification with the wrong read version cannot prove rotation.</summary>
    [Fact]
    public async Task RejectUnchangedVersionAsync()
    {
        var plan = Offline();
        using var services = new OfflineServices(plan) { UnchangedVersion = true };
        using var client = services.Client();
        var campaign = new Campaign(plan, services, client, services, services.Controller, services.Observer, () => { });
        await Should.ThrowAsync<Refusal>(() => campaign.ExecuteAsync(Receipt.Context(plan, Harness, Target, Hash("run")),
            TestContext.Current.CancellationToken));
        services.CurrentId.ShouldBe("P1.rotation.A");
    }

    /// <summary>One approved control cannot stand in for a different manifest or handle.</summary>
    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task SubstitutedVectorAsync(bool handle)
    {
        var plan = Offline();
        using var services = new OfflineServices(plan) { WrongHandle = handle, WrongVector = !handle };
        using var client = services.Client();
        var campaign = new Campaign(plan, services, client, services, services.Controller, services.Observer, () => { });
        var refusal = await Should.ThrowAsync<Refusal>(() => campaign.ExecuteAsync(Receipt.Context(plan, Harness, Target, Hash("run")),
            TestContext.Current.CancellationToken));
        refusal.Message.ShouldBe(handle ? "handle-drift" : "manifest-vector");
    }

    /// <summary>Even a positive state cannot bypass UTC observation checks.</summary>
    [Theory]
    [InlineData(-60, 0)]
    [InlineData(0, 1)]
    [InlineData(60, 0)]
    public async Task InvalidObservationAsync(int seconds, int offset)
    {
        using var clock = new OperationalFixture();
        var observer = Substitute.For<IProviderSecretReferenceObserver>();
        var time = Now.AddSeconds(seconds).ToOffset(TimeSpan.FromHours(offset));
        var token = TestContext.Current.CancellationToken;
        observer.ObserveAsync("provider", "model", "reference", token).Returns(ProviderSecretReferenceObservation.Resolvable(time));
        var probe = new ProviderProbe(observer, clock, "A", "provider", "model", "reference", "Resolvable");
        await Should.ThrowAsync<Refusal>(() => probe.CheckAsync(false, token));
    }
}
