using System.Text.Json;

using Hexalith.Agents.Contracts.Agent;
using Hexalith.Agents.Contracts.ProviderCatalog;
using Hexalith.Agents.Server.Application.Agents;
using Hexalith.Agents.Server.Ports;
using Hexalith.EventStore.Contracts.Commands;
using Hexalith.Platform.Secrets.Runtime.Tests;

using Microsoft.Extensions.DependencyInjection;

using NSubstitute;

using Shouldly;

using static Hexalith.Platform.Secrets.Runtime.Tests.OperationalFixture;

namespace Hexalith.Platform.Agents.Host.Tests;

public sealed class ProviderSecretReferenceObserverTests
{
    private static CancellationToken Token => TestContext.Current.CancellationToken;
    private static OperationalFixture Setup(string tenant = "A", bool enabled = true) => new(tenant, (services, options) =>
    {
        services.AddSingleton<IProviderSecretReferenceObserver, UnavailableProviderSecretReferenceObserver>();
        if (enabled) { services.AddAgentsOperationalSecrets(options); }
    });

    private static async Task Check(OperationalFixture f, ProviderSecretObservationOutcome outcome, string provider = "provider",
        string model = "model", string handle = Handle)
    {
        ProviderSecretReferenceObservation result = await f.Get<IProviderSecretReferenceObserver>().ObserveAsync(provider, model, handle, Token);
        result.Outcome.ShouldBe(outcome);
        result.ObservedAt.ShouldBe(f.Now);
        result.ObservedAt.Offset.ShouldBe(TimeSpan.Zero);
        result.HasValidTimestamp.ShouldBeTrue();
        result.IsResolvable.ShouldBe(outcome == ProviderSecretObservationOutcome.Resolvable);
        Safe(JsonSerializer.Serialize(result) + result);
        f.Responses.All(r => r.Count == 0).ShouldBeTrue();
    }

    [Fact]
    public async Task P1_RotationUsesExactCurrentBindingAndCompletionInstant()
    {
        using var f = Setup();
        await Check(f, ProviderSecretObservationOutcome.Resolvable);
        f.Revision = "inventory-2";
        f.Native = "23";
        f.Reply = (_, _) =>
        {
            f.Now = Start.AddSeconds(1);
            return Task.FromResult(new Dictionary<string, string> { ["value"] = Credential });
        };
        await Check(f, ProviderSecretObservationOutcome.Resolvable);
        f.Reads.ToArray().ShouldBe([("store", OperationalFixture.Path("A", "ProviderCredential"), "17"), ("store", OperationalFixture.Path("A", "ProviderCredential"), "23")]);
        f.Calls.Select(c => c.App).ShouldBe(Enumerable.Repeat(new[] { "profiles", "access", "inventory" }, 4).SelectMany(a => a));
        f.Calls.Select(c => c.Request["challenge"]!.ToString()).Distinct().Count().ShouldBe(12);
        f.Reply = (_, _) => Task.FromResult(new Dictionary<string, string>());
        await Check(f, ProviderSecretObservationOutcome.Unavailable);
    }

    [Theory]
    [InlineData("present", ProviderSecretObservationOutcome.Resolvable, ProviderSelectionValidationStatus.Valid)]
    [InlineData("absent", ProviderSecretObservationOutcome.Missing, ProviderSelectionValidationStatus.NotConfigured)]
    [InlineData("denied", ProviderSecretObservationOutcome.Denied, ProviderSelectionValidationStatus.Unavailable)]
    [InlineData("blank", ProviderSecretObservationOutcome.Unresolved, ProviderSelectionValidationStatus.Unavailable)]
    [InlineData("outage", ProviderSecretObservationOutcome.Unavailable, ProviderSelectionValidationStatus.Unavailable)]
    public async Task P1ThroughP5_ActualAgentsConsumers(string scenario, ProviderSecretObservationOutcome expected, ProviderSelectionValidationStatus verdict)
    {
        using var f = Setup();
        await Check(f, ProviderSecretObservationOutcome.Resolvable);
        f.Reads.Clear();
        if (scenario == "absent") { f.Missing = true; }
        if (scenario == "denied") { f.Decision = "revoked"; }
        if (scenario == "blank") { f.Reply = (_, _) => Task.FromResult(new Dictionary<string, string> { ["value"] = "  " }); }
        if (scenario == "outage") { f.Failure = "store"; }
        await Check(f, expected);
        await Consumers(f.Get<IProviderSecretReferenceObserver>(), f, Handle, verdict);
        f.Reads.Count.ShouldBe(scenario is "absent" or "denied" ? 0 : 4);
    }

    [Fact]
    public async Task P2_P5_NoHandleDefaultAndMalformedObservations()
    {
        using var f = Setup(enabled: false);
        await Check(f, ProviderSecretObservationOutcome.Unavailable);
        using var enabled = Setup();
        await Consumers(enabled.Get<IProviderSecretReferenceObserver>(), enabled, null, ProviderSelectionValidationStatus.NotConfigured);
        foreach (var bad in new[] { new ProviderSecretReferenceObservation((ProviderSecretObservationOutcome)999, Start),
            ProviderSecretReferenceObservation.Resolvable(default) })
        {
            var observer = Substitute.For<IProviderSecretReferenceObserver>();
            observer.ObserveAsync("provider", "model", Handle, Token).Returns(bad);
            await Consumers(observer, f, Handle, ProviderSelectionValidationStatus.Unavailable);
        }
        f.Calls.ShouldBeEmpty();
        enabled.Calls.ShouldBeEmpty();
        f.Reads.ShouldBeEmpty();
        enabled.Reads.ShouldBeEmpty();
    }

    private static async Task Consumers(IProviderSecretReferenceObserver observer, OperationalFixture f, string? handle,
        ProviderSelectionValidationStatus verdict)
    {
        var reader = Substitute.For<IProviderCatalogReader>();
        var sink = Substitute.For<IAgentCommandDispatcher>();
        sink.DispatchAsync(Arg.Any<AgentCommandIntent>(), Token).Returns(new SubmitCommandResponse("correlation"));
        var entry = new ProviderCatalogEntryView("provider", "model", "label", ProviderModelStatus.Enabled,
            true, 200, 100, new(1000, 0), ProviderModelCapabilityFlags.None, ProviderConfigurationState.Configured,
            handle, true, 1, new("USD", 1, 2, 1));
        reader.GetEntryAsync("A", "provider", "model", Token)
            .Returns(new ProviderCatalogEntryReadResult(ProviderCatalogInspectionStatus.Success, entry) { SourceTenantId = "A" });
        var selection = new AgentProviderSelectionOrchestrator(reader, sink, observer);
        (await selection.ExecuteAsync(new("message", "correlation", "A", "agent", "admin", true, "provider", "model"), Token))
            .Verdict.ShouldBe(verdict);
        var activation = new AgentActivationProviderRevalidation(reader, Substitute.For<IApproverPolicyResolver>(), sink, observer);
        (await activation.ExecuteAsync(new("message", "correlation", "A", "agent", "admin", true, 1, "provider", "model"), Token))
            .ProviderVerdict.ShouldBe(verdict);
        var catalog = new ProviderCatalogAdministrationOrchestrator(sink, observer, f);
        var result = await catalog.CreateAsync(new("message", "correlation", "A", "admin", true, IsPlatformOperator: true),
            new("provider", "model", "label", true, true, 200, 100, new(1000, 0), ProviderModelCapabilityFlags.None,
                handle, new("USD", 1, 2, 1)), Token);
        result.Dispatched.ShouldBeTrue();
        // The Server exposes this classification only to its own API layer.
        var property = typeof(AgentAdministrationOutcome).GetProperty("ObservedConfigurationState",
            System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
        property.ShouldNotBeNull().GetValue(result).ShouldBe(verdict == ProviderSelectionValidationStatus.Valid
            ? ProviderConfigurationState.Configured : ProviderConfigurationState.NotConfigured);
        sink.ReceivedCalls().Count().ShouldBe(3);
    }

    [Fact]
    public async Task P3_DenyOutsideGrantBeforeInventoryOrSecretRead()
    {
        using var f = Setup();
        await Check(f, ProviderSecretObservationOutcome.Resolvable);
        f.Calls.Clear();
        await Check(f, ProviderSecretObservationOutcome.Denied, provider: "other");
        await Check(f, ProviderSecretObservationOutcome.Denied, model: "other");
        await Check(f, ProviderSecretObservationOutcome.Denied, handle: OperationalFixture.Path("B", "ProviderCredential"));
        f.Decision = "denied";
        await Check(f, ProviderSecretObservationOutcome.Denied);
        f.Reads.Count.ShouldBe(1);
        f.Calls.Any(c => c.App == "inventory").ShouldBeFalse();
        foreach (string change in new[] { "subject", "tenant", "operation" })
        {
            using var other = Setup();
            other.Current = change switch
            {
                "subject" => other.Authorized with { Subject = "subject-B" },
                "tenant" => other.Authorized with { Tenant = "B" },
                _ => other.Authorized with { Operation = "other" },
            };
            await Check(other, ProviderSecretObservationOutcome.Denied);
            other.Reads.ShouldBeEmpty();
        }
    }

    [Theory]
    [InlineData("store")][InlineData("inventory")][InlineData("access")][InlineData("profiles")]
    [InlineData("wrong-field")][InlineData("extra")][InlineData("stale")][InlineData("unknown")]
    public async Task P5_NoFallbackOnUncertainty(string scenario)
    {
        using var f = Setup();
        await Check(f, ProviderSecretObservationOutcome.Resolvable);
        f.Failure = scenario;
        if (scenario == "unknown") { f.Decision = "unknown"; }
        if (scenario == "stale") { f.Alter = (app, r) => { if (app == "access") { r["proof"]!["validUntil"] = Z(Start); } }; }
        if (scenario is "wrong-field" or "extra")
        {
            f.Reply = (_, _) => Task.FromResult(scenario == "wrong-field"
                ? new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase) { ["Value"] = Credential }
                : new Dictionary<string, string> { ["other"] = Credential, ["value"] = Credential });
        }
        await Check(f, ProviderSecretObservationOutcome.Unavailable);
        f.Reads.Count.ShouldBe(scenario is "wrong-field" or "extra" or "store" ? 2 : 1);
    }

    [Theory]
    [InlineData("inventory")][InlineData("caller")][InlineData("revoked")][InlineData("expired")][InlineData("policy")]
    public async Task K4_P5_DriftDuringSuspendedRead(string scenario)
    {
        using var f = Setup();
        await Check(f, ProviderSecretObservationOutcome.Resolvable);
        var pending = new TaskCompletionSource<Dictionary<string, string>>(TaskCreationOptions.RunContinuationsAsynchronously);
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        f.Reply = (_, _) => { entered.SetResult(); return pending.Task; };
        Task check = Check(f, scenario == "revoked" ? ProviderSecretObservationOutcome.Denied : ProviderSecretObservationOutcome.Unavailable);
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(5), Token);
        if (scenario == "inventory") { f.Revision = "changed"; }
        if (scenario == "caller") { f.Current = f.Authorized with { Subject = "other" }; }
        if (scenario == "revoked") { f.Decision = "revoked"; }
        if (scenario == "expired") { f.Now = Start.AddSeconds(20); }
        if (scenario == "policy") { f.Alter = (app, r) => { if (app == "access") { r["proof"]!["authorityRevision"] = "other"; } }; }
        pending.SetResult(new() { ["value"] = Credential });
        await check;
        f.Reads.Count.ShouldBe(2);
    }

    [Theory]
    [InlineData(false)][InlineData(true)]
    public async Task S1_S2_ConcurrentSameHandleCancellationOwnsLateResponse(bool fault)
    {
        using var a = Setup();
        using var b = Setup("B");
        await Check(a, ProviderSecretObservationOutcome.Resolvable);
        var pending = new TaskCompletionSource<Dictionary<string, string>>(TaskCreationOptions.RunContinuationsAsynchronously);
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        a.Reply = (_, _) => { entered.SetResult(); return pending.Task; };
        using var cts = CancellationTokenSource.CreateLinkedTokenSource(Token);
        var task = a.Get<IProviderSecretReferenceObserver>().ObserveAsync("provider", "model", Handle, cts.Token);
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(5), Token);
        await Check(b, ProviderSecretObservationOutcome.Resolvable);
        cts.Cancel();
        Safe((await Should.ThrowAsync<OperationCanceledException>(task)).ToString());
        var late = new Dictionary<string, string> { ["value"] = Credential };
        if (fault) { pending.SetException(new IOException(Diagnostic)); }
        else
        {
            pending.SetResult(late);
            await Task.Run(() => SpinWait.SpinUntil(() => late.Count == 0, TimeSpan.FromSeconds(3)), Token);
            late.ShouldBeEmpty();
        }
        task.IsCanceled.ShouldBeTrue();
        a.Reads.All(r => r.Reference == OperationalFixture.Path("A", "ProviderCredential")).ShouldBeTrue();
        b.Reads.Single().Reference.ShouldBe(OperationalFixture.Path("B", "ProviderCredential"));
    }

    [Fact]
    public async Task P5_S1_S2_DeadlineIsNotAbsenceOrCallerCancellation()
    {
        using var f = Setup();
        await f.AssertIsolatedAsync(async () =>
        {
            await Check(f, ProviderSecretObservationOutcome.Resolvable);
            var pending = new TaskCompletionSource<Dictionary<string, string>>(TaskCreationOptions.RunContinuationsAsynchronously);
            f.Reply = (_, _) => pending.Task;
            await Check(f, ProviderSecretObservationOutcome.Unavailable).WaitAsync(TimeSpan.FromSeconds(6), Token);
            f.Reads.Count.ShouldBe(2);
            Token.IsCancellationRequested.ShouldBeFalse();
            var late = new Dictionary<string, string> { ["value"] = Credential };
            pending.SetResult(late);
            await Task.Run(() => SpinWait.SpinUntil(() => late.Count == 0, TimeSpan.FromSeconds(3)), Token);
            late.ShouldBeEmpty();
        });
    }

    [Fact]
    public async Task P5_InvalidClockCannotSupplyAPositive()
    {
        using var f = Setup();
        await Check(f, ProviderSecretObservationOutcome.Resolvable);
        f.Now = default;
        var result = await f.Get<IProviderSecretReferenceObserver>().ObserveAsync("provider", "model", Handle, Token);
        result.Outcome.ShouldBe(ProviderSecretObservationOutcome.Unavailable);
        result.HasValidTimestamp.ShouldBeTrue();
        result.ObservedAt.Offset.ShouldBe(TimeSpan.Zero);
        f.Reads.Count.ShouldBe(1);
    }
}
