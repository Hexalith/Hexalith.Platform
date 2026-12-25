using System.Globalization;
using System.Text.Json.Nodes;

using Hexalith.Platform.Custody;
using Hexalith.Platform.Secrets.Runtime;

namespace Hexalith.Platform.Secrets.Inventory;

/// <summary>Requires actual reads from independently enrolled profile and revocation services; missing services or proofs deny.</summary>
public sealed class DaprHmacCurrentTrust(SecretsRuntimeConfiguration configuration, ISecretsDaprInvoker invoker, TimeProvider clock) : IHmacCurrentTrust
{
    private static readonly TimeSpan MaximumCallTimeout = TimeSpan.FromSeconds(30);

    /// <inheritdoc/>
    public async Task<CurrentHmacTrust?> ReadAsync(PlatformHmacScope? scope, string? version, CancellationToken cancellationToken)
    {
        if (!TryGetCallTimeout(out TimeSpan timeout)
            || string.IsNullOrWhiteSpace(configuration.PublicTrustReference) || string.IsNullOrWhiteSpace(configuration.CurrentRevocationReference)
            || string.IsNullOrWhiteSpace(configuration.CurrentInventoryAuthorityReference) || configuration.ProfileReference is not { Length: > 0 } profileReference
            || configuration.ExpectedProfile is not { } expected) { return null; }
        cancellationToken.ThrowIfCancellationRequested();
        using var timer = new CancellationTokenSource(timeout, clock);
        using var budget = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken, timer.Token);
        try
        {
            var profileReader = new DaprHmacAuthorityAdapter(configuration, invoker, clock);
            // SecretsDaprSession bounds the transport wait and observes late faults. A second
            // wait here can return before cancellation reaches the session's linked token.
            PlatformSigningProfile? profile = await profileReader.GetCurrentProfileAsync(
                profileReference, budget.Token).ConfigureAwait(false);
            DateTimeOffset now = clock.GetUtcNow();
            if (budget.IsCancellationRequested)
            {
                cancellationToken.ThrowIfCancellationRequested();
                return null;
            }
            if (profile != expected || now < expected.NotBefore || now >= expected.ValidUntil) { return null; }
            var request = new JsonObject
            {
                ["authorityReference"] = configuration.CurrentRevocationReference,
                ["publicTrustReference"] = configuration.PublicTrustReference, ["profileReference"] = profileReference,
                ["inventoryAuthorityReference"] = configuration.CurrentInventoryAuthorityReference,
                ["profileVersion"] = expected.Version, ["issuer"] = expected.Issuer, ["audience"] = expected.Audience,
                ["tenantId"] = scope?.TenantId, ["purpose"] = scope?.Purpose.ToString(), ["version"] = version,
            };
            string? json = await WaitObservedAsync(
                invoker.InvokeAsync(configuration.CurrentRevocationReference, "query-hmac-revocation", request.ToJsonString(), budget.Token),
                budget.Token).ConfigureAwait(false);
            JsonObject? proof = json is null ? null : InventorySources.ParseObject(json);
            if (proof is null || request.Any(pair => !JsonNode.DeepEquals(pair.Value, proof[pair.Key]))
                || proof["status"]?.GetValue<string>() != "Current" || proof["revoked"]?.GetValue<bool>() != false
                || proof["inventoryHostEnrolled"]?.GetValue<bool>() != true || proof["revision"]?.GetValue<string>() is not { Length: > 0 } revision
                || !DateTimeOffset.TryParse(proof["observedAt"]?.GetValue<string>(), CultureInfo.InvariantCulture, DateTimeStyles.RoundtripKind, out DateTimeOffset observed)
                || !DateTimeOffset.TryParse(proof["validUntil"]?.GetValue<string>(), CultureInfo.InvariantCulture, DateTimeStyles.RoundtripKind, out DateTimeOffset validUntil)
                || observed.Offset != TimeSpan.Zero || validUntil.Offset != TimeSpan.Zero) { return null; }
            now = clock.GetUtcNow();
            if (budget.IsCancellationRequested)
            {
                cancellationToken.ThrowIfCancellationRequested();
                return null;
            }
            return observed <= now && now < validUntil && validUntil > observed && validUntil - observed <= TimeSpan.FromSeconds(30)
                && now < expected.ValidUntil ? new(profile!, revision, observed, validUntil) : null;
        }
        catch (OperationCanceledException) when (cancellationToken.IsCancellationRequested)
        {
            try { timer.Cancel(); }
            catch (Exception) { }
            throw;
        }
        catch (Exception)
        {
            try { timer.Cancel(); }
            catch (Exception) { }
            return null;
        }
    }

    private static Task<T> WaitObservedAsync<T>(Task<T> pending, CancellationToken budgetToken)
    {
        _ = pending.ContinueWith(task => _ = task.Exception, CancellationToken.None, TaskContinuationOptions.OnlyOnFaulted, TaskScheduler.Default);
        return pending.WaitAsync(budgetToken);
    }

    private bool TryGetCallTimeout(out TimeSpan timeout)
    {
        if (configuration.CallTimeout is { } configured && configured > TimeSpan.Zero && configured <= MaximumCallTimeout)
        {
            timeout = configured;
            return true;
        }

        timeout = default;
        return false;
    }
}
