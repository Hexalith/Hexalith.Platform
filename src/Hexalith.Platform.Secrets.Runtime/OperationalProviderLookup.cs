using Dapr.Client;

namespace Hexalith.Platform.Secrets.Runtime;

/// <summary>Safe outcomes only. Absence requires an independently confirmed inventory result.</summary>
public enum OperationalReferenceStatus
{
    /// <summary>No current answer.</summary>
    Unavailable,
    /// <summary>One usable value.</summary>
    Resolvable,
    /// <summary>Confirmed absent.</summary>
    Missing,
    /// <summary>Explicit refusal.</summary>
    Denied,
    /// <summary>Present but unusable.</summary>
    Unresolved,
}

/// <summary>Per-invocation, classification-only secret reader.</summary>
public sealed class OperationalProviderLookup
{
    private readonly DaprClient _client;
    private readonly OperationalSecretsOptions _options;
    private readonly OperationalAuthority _authority;
    private readonly TimeProvider _clock;

    internal OperationalProviderLookup(DaprClient client, OperationalSecretsOptions options, OperationalAuthority authority, TimeProvider clock)
        => (_client, _options, _authority, _clock) = (client, options, authority, clock);

    /// <summary>Reads one exact current binding, retaining neither credentials nor positive observations.</summary>
    public async Task<(OperationalReferenceStatus Status, DateTimeOffset ObservedAt)> ObserveAsync(
        string provider, string model, string handle, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        try
        {
            if (!_options.IsValid(_clock.GetUtcNow())) { return Unavailable(); }
            using var timeout = new CancellationTokenSource(_options.Hmac.CallTimeout, _clock);
            using var budget = CancellationTokenSource.CreateLinkedTokenSource(timeout.Token, cancellationToken);
            CancellationToken token = budget.Token;
            // Keep ownership in the worker if a transport ignores cancellation.
            var work = Task.Run(() => ReadAsync(provider, model, handle, token), CancellationToken.None);
            _ = work.ContinueWith(t => _ = t.Exception, CancellationToken.None, TaskContinuationOptions.OnlyOnFaulted, TaskScheduler.Default);
            var result = await work.WaitAsync(token).ConfigureAwait(false);
            bool current = _authority.Current();
            DateTimeOffset now = _clock.GetUtcNow();
            token.ThrowIfCancellationRequested();
            if (!current || now == default) { return Unavailable(); }
            return result.Status == OperationalReferenceStatus.Denied || result.First?.Matches(result.Last, now) == true
                ? (result.Status, now) : Unavailable();
        }
        catch (Exception)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return Unavailable();
        }
    }

    private (OperationalReferenceStatus, DateTimeOffset) Unavailable()
    {
        DateTimeOffset now = _clock.GetUtcNow();
        return (OperationalReferenceStatus.Unavailable, now == default ? TimeProvider.System.GetUtcNow() : now);
    }

    private async Task<(OperationalReferenceStatus Status, OperationalAuthority.Access? First, OperationalAuthority.Access? Last)> ReadAsync(
        string provider, string model, string handle, CancellationToken token)
    {
        OperationalAuthority.Access? first = await _authority.ProviderAsync(provider, model, handle, token).ConfigureAwait(false);
        if (first is { Denied: true }) { return (OperationalReferenceStatus.Denied, null, null); }
        if (first?.Binding is not { } binding) { return default; }
        OperationalReferenceStatus status;
        if (binding.Count == 2 && SecretsProof.SameText(binding, "status", "absent"))
        {
            status = OperationalReferenceStatus.Missing;
        }
        else if (binding.Count == 5 && SecretsProof.SameText(binding, "status", "present")
            && SecretsProof.Text(binding, "secretReference") is { } reference
            && SecretsProof.Text(binding, "secretVersion") is { } version && SecretsProof.Text(binding, "secretField") is { } field)
        {
            token.ThrowIfCancellationRequested();
            if (!_authority.Current() || _clock.GetUtcNow() >= first.Until) { return default; }
            Dictionary<string, string> response = await _client.GetSecretAsync(_options.Hmac.StoreName, reference,
                new Dictionary<string, string> { ["version_id"] = version }, token).ConfigureAwait(false);
            try
            {
                token.ThrowIfCancellationRequested();
                if (response.Count != 1 || response.First().Key != field) { return default; }
                status = string.IsNullOrWhiteSpace(response.First().Value) ? OperationalReferenceStatus.Unresolved : OperationalReferenceStatus.Resolvable;
            }
            finally { response.Clear(); }
        }
        else { return default; }

        OperationalAuthority.Access? last = await _authority.ProviderAsync(provider, model, handle, token).ConfigureAwait(false);
        return last is { Denied: true } ? (OperationalReferenceStatus.Denied, null, null) : (status, first, last);
    }
}
