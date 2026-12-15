using System.Text.Json.Nodes;
using Hexalith.Platform.Custody;
using Hexalith.Platform.Secrets.Runtime;

namespace Hexalith.Platform.Secrets.Custody;

/// <summary>The existing custody composition; readiness observes public metadata without retrieving key material.</summary>
public sealed class CustodyBinding
{
    /// <summary>Default maximum number of concurrent readiness probes admitted before failing fast.</summary>
    public const int DefaultMaxConcurrentReadyProbes = 4;

    private readonly SecretsRuntimeConfiguration _runtime;
    private readonly IDaprPlatformHmacAuthority _authority;
    private readonly JsonArray _permitted;
    private readonly Func<bool> _transportConfigured;
    private readonly SemaphoreSlim _readyProbes;
    private readonly Action? _onSlotReleased;
    private readonly Action? _onLateFaultObserved;

    /// <summary>Creates a custody binding with a finite non-queuing admission bound on readiness probes.</summary>
    public CustodyBinding(SecretsRuntimeConfiguration runtime, IDaprPlatformHmacAuthority authority,
        JsonArray permitted, string? missingInput, Func<bool> transportConfigured,
        int maxConcurrentReadyProbes = DefaultMaxConcurrentReadyProbes)
        : this(runtime, authority, permitted, missingInput, transportConfigured, maxConcurrentReadyProbes, null, null)
    {
    }

    internal CustodyBinding(SecretsRuntimeConfiguration runtime, IDaprPlatformHmacAuthority authority,
        JsonArray permitted, string? missingInput, Func<bool> transportConfigured,
        int maxConcurrentReadyProbes, Action? onSlotReleased, Action? onLateFaultObserved)
    {
        ArgumentOutOfRangeException.ThrowIfLessThan(maxConcurrentReadyProbes, 1);
        _runtime = runtime;
        _authority = authority;
        _permitted = permitted;
        MissingInput = missingInput;
        _transportConfigured = transportConfigured;
        _readyProbes = new SemaphoreSlim(maxConcurrentReadyProbes, maxConcurrentReadyProbes);
        _onSlotReleased = onSlotReleased;
        _onLateFaultObserved = onLateFaultObserved;
    }

    /// <summary>Gets the missing explicit opt-in input.</summary>
    public string? MissingInput { get; }

    /// <summary>Composes the shipped custody services and exact HMAC adapter without adding lifecycle or signer authority.</summary>
    public static CustodyBinding Compose(IServiceCollection services, SecretsRuntimeConfiguration runtime,
        ISecretsDaprInvoker invoker, JsonArray permitted, Func<bool> transportConfigured,
        int maxConcurrentReadyProbes = DefaultMaxConcurrentReadyProbes)
    {
        ArgumentOutOfRangeException.ThrowIfLessThan(maxConcurrentReadyProbes, 1);
        services.AddPlatformCustody();
        string? missing = services.AddExplicitHmac(runtime, invoker);
        var authority = new DaprHmacAuthorityAdapter(runtime, invoker);
        services.AddSingleton<IDaprPlatformHmacAuthority>(authority);
        return new(runtime, authority, permitted, missing, transportConfigured, maxConcurrentReadyProbes);
    }

    /// <summary>Requires an exact allowed scope; the HTTP receiver separately authenticates its tenant grant.</summary>
    public bool Permits(string tenant, PlatformHmacPurpose purpose) => _permitted.OfType<JsonObject>().Count(item =>
        item["tenantId"]?.GetValue<string>() == tenant && item["purpose"]?.GetValue<string>() == purpose.ToString()) == 1;

    /// <summary>Checks only current public profile and exact inventory proofs; no provider data or HMAC operation is requested.</summary>
    public async Task<bool> ReadyAsync(CancellationToken cancellationToken)
    {
        if (MissingInput is not null || !_transportConfigured() || _permitted.Count != 4 || _runtime.ExpectedProfile is null
            || _runtime.CallTimeout is not { } timeout || timeout <= TimeSpan.Zero || timeout > TimeSpan.FromSeconds(30)
            || _runtime.CurrentInventoryAuthorityReference == _runtime.ProfileReference) { return false; }
        cancellationToken.ThrowIfCancellationRequested();
        // Never queue readiness probes. A caller timeout or cancellation cannot release a still-running authority call's slot.
        if (!_readyProbes.Wait(0)) { return false; }
        Task? pendingWork = null;
        try
        {
            using var timer = new CancellationTokenSource(timeout);
            using var budget = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken, timer.Token);
            try
            {
                Task<PlatformSigningProfile?> profileTask = _authority.GetCurrentProfileAsync(_runtime.ProfileReference!, budget.Token).AsTask();
                pendingWork = profileTask;
                PlatformSigningProfile? profile = await profileTask.WaitAsync(budget.Token).ConfigureAwait(false);
                pendingWork = null;
                if (budget.IsCancellationRequested)
                {
                    cancellationToken.ThrowIfCancellationRequested();
                    return false;
                }
                if (profile != _runtime.ExpectedProfile) { return false; }
                var seen = new HashSet<PlatformHmacScope>();
                var expiries = new List<DateTimeOffset>();
                foreach (JsonNode? node in _permitted)
                {
                    if (node is not JsonObject item || item["tenantId"]?.GetValue<string>() is not { Length: > 0 } tenant
                        || item["purpose"]?.GetValue<string>() is not { } purpose
                        || !Enum.TryParse(purpose, out PlatformHmacPurpose parsed)
                        || parsed is not (PlatformHmacPurpose.TrustedEnvelope or PlatformHmacPurpose.ContentDigest)
                        || parsed.ToString() != purpose) { return false; }
                    var scope = new PlatformHmacScope(tenant, parsed);
                    if (!scope.IsValid || !seen.Add(scope)) { return false; }
                    Task<DaprPlatformHmacInventory?> proofTask = _authority.ResolveAsync(_runtime.CurrentInventoryAuthorityReference!, scope, null, budget.Token).AsTask();
                    pendingWork = proofTask;
                    DaprPlatformHmacInventory? proof = await proofTask.WaitAsync(budget.Token).ConfigureAwait(false);
                    pendingWork = null;
                    DateTimeOffset now = DateTimeOffset.UtcNow;
                    if (proof is null || proof.Metadata is null || !proof.Metadata.IsValid
                        || proof.Scope != scope || proof.AuthorityReference != _runtime.CurrentInventoryAuthorityReference
                        || proof.StoreName != _runtime.ProviderBinding || proof.CredentialReference != _runtime.HmacCredentialReference
                        || proof.Metadata.State != PlatformHmacKeyState.Active || proof.Metadata.NotBefore > now || now >= proof.Metadata.VerifyUntil
                        || proof.ObservedAt > now || now >= proof.ValidUntil || proof.ValidUntil - proof.ObservedAt > TimeSpan.FromSeconds(30)) { return false; }
                    expiries.Add(proof.ValidUntil);
                }
                if (budget.IsCancellationRequested)
                {
                    cancellationToken.ThrowIfCancellationRequested();
                    return false;
                }
                return expiries.All(expiry => DateTimeOffset.UtcNow < expiry)
                    && DateTimeOffset.UtcNow < _runtime.ExpectedProfile.ValidUntil;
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
                return false;
            }
        }
        finally
        {
            ReleaseSlot(pendingWork);
        }
    }

    private void ReleaseSlot(Task? pendingWork)
    {
        if (pendingWork is not null && !pendingWork.IsCompleted)
        {
            _ = pendingWork.ContinueWith(
                static (task, state) =>
                {
                    var binding = (CustodyBinding)state!;
                    if (task.IsFaulted)
                    {
                        _ = task.Exception;
                        binding._onLateFaultObserved?.Invoke();
                    }
                    binding._readyProbes.Release();
                    binding._onSlotReleased?.Invoke();
                },
                this,
                CancellationToken.None,
                TaskContinuationOptions.ExecuteSynchronously,
                TaskScheduler.Default);
            return;
        }

        if (pendingWork is { IsFaulted: true })
        {
            _ = pendingWork.Exception;
        }
        _readyProbes.Release();
        _onSlotReleased?.Invoke();
    }
}
