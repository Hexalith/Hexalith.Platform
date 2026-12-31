using Hexalith.Agents.Contracts.Agent;
using Hexalith.Agents.Contracts.ProviderCatalog;
using Hexalith.Agents.Server.Application.Agents;
using Hexalith.Agents.Server.Ports;
using Hexalith.EventStore.Contracts.Commands;
using static SecretsVerifier.Checks;

namespace SecretsVerifier;

/// <summary>Exercises the actual Agents verdicts with an eligible entry, terminating intents in memory.</summary>
internal sealed class ProviderProbe(IProviderSecretReferenceObserver observer, TimeProvider clock, string tenant,
    string provider, string model, string? handle, string expected) :
    IProviderCatalogReader, IAgentCommandDispatcher, IApproverPolicyResolver, IProviderSecretReferenceObserver
{
    private int _observations;
    private int _intents;

    /// <summary>Checks an observation at the caller boundary before a consumer can use it.</summary>
    public async Task<ProviderSecretReferenceObservation> ObserveAsync(string providerId, string modelId,
        string reference, CancellationToken ct)
    {
        DateTimeOffset start = clock.GetUtcNow();
        var result = await observer.ObserveAsync(providerId, modelId, reference, ct);
        DateTimeOffset end = clock.GetUtcNow();
        Require(!ct.IsCancellationRequested, "late-return");
        Require(result.HasValidTimestamp && result.ObservedAt.Offset == TimeSpan.Zero
            && result.ObservedAt >= start && result.ObservedAt <= end && end - result.ObservedAt < TimeSpan.FromSeconds(30)
            && result.Outcome.ToString() == expected, "observation");
        _observations++;
        return result;
    }

    /// <summary>Confirms both verdicts and the catalog configuration decision without launching Host.</summary>
    internal async Task<string> CheckAsync(bool consumers, CancellationToken ct)
    {
        if (handle != null) { await ObserveAsync(provider, model, handle, ct); }
        if (!consumers) { return expected; }
        var verdict = expected switch
        {
            "Resolvable" => ProviderSelectionValidationStatus.Valid,
            "Missing" or "NotConfigured" => ProviderSelectionValidationStatus.NotConfigured,
            _ => ProviderSelectionValidationStatus.Unavailable,
        };
        var selection = new AgentProviderSelectionOrchestrator(this, this, this);
        var selected = await selection.ExecuteAsync(new("message", "correlation", tenant, "agent", "admin", true, provider, model), ct);
        var activation = new AgentActivationProviderRevalidation(this, this, this, this);
        var activated = await activation.ExecuteAsync(new("message", "correlation", tenant, "agent", "admin", true, 1, provider, model), ct);
        Require(selected.Verdict == verdict && activated.ProviderVerdict == verdict, "consumer");
        if (handle != null)
        {
            var catalog = new ProviderCatalogAdministrationOrchestrator(this, this, clock);
            var outcome = await catalog.CreateAsync(new("message", "correlation", tenant, "admin", true, IsPlatformOperator: true),
                new(provider, model, "label", true, true, 200, 100, new(1000, 0), ProviderModelCapabilityFlags.None,
                    handle, new("USD", 1, 2, 1)), ct);
            var configuration = typeof(AgentAdministrationOutcome).GetProperty("ObservedConfigurationState",
                System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic)?.GetValue(outcome);
            Require(outcome.Dispatched && Equals(configuration, verdict == ProviderSelectionValidationStatus.Valid
                ? ProviderConfigurationState.Configured : ProviderConfigurationState.NotConfigured), "catalog");
        }
        Require(_observations == (handle == null ? 0 : 4) && _intents == (handle == null ? 2 : 3), "consumer-count");
        return expected;
    }

    /// <inheritdoc/>
    public Task<ProviderCatalogEntryReadResult> GetEntryAsync(string tenantId, string providerId, string modelId, CancellationToken ct)
        => Task.FromResult(new ProviderCatalogEntryReadResult(ProviderCatalogInspectionStatus.Success,
            new(provider, model, "label", ProviderModelStatus.Enabled, true, 200, 100, new(1000, 0),
                ProviderModelCapabilityFlags.None, ProviderConfigurationState.Configured, handle, true, 1, new("USD", 1, 2, 1)))
            { SourceTenantId = tenant });

    /// <inheritdoc/>
    public Task<SubmitCommandResponse> DispatchAsync(AgentCommandIntent intent, CancellationToken ct)
    {
        _intents++;
        return Task.FromResult(new SubmitCommandResponse("correlation"));
    }

    /// <inheritdoc/>
    public Task<ApproverPolicyResolutionResult> ResolveAsync(string tenantId, AgentApproverPolicy policy, CancellationToken ct)
        => throw new Refusal("unexpected-approver");
}
