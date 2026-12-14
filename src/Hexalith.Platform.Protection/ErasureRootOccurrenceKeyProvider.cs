using System.Collections.Concurrent;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.PayloadProtection;
using Hexalith.Platform.Custody;

namespace Hexalith.Platform.Protection;

/// <summary>Actual occurrence key port over native ERC roots, retained one-time encryption leases and independently enrolled tenant DigestKeys.</summary>
public sealed class ErasureRootOccurrenceKeyProvider(ErasureRootCustody custody, ErasureRootOccurrenceBindings bindings,
    IInteractionOccurrenceRegistry registry, ErasureRootDigestKeyResolver digests, IErasureRootAuthorization authorization) : IInteractionOccurrenceKeyProvider
{
    private readonly ErasureRootQuiescence _quiescence = new();
    internal void BeginQuiescence() => _quiescence.Close();
    internal Task WaitForQuiescenceAsync(CancellationToken token) => _quiescence.WaitAsync(token);

    /// <summary>Health of this process's disposed occurrence consumers; live buffers remain restrictive.</summary>
    public ErasureRootCompletionDiagnostics CompletionDiagnostics { get; } = new();
    private readonly ConcurrentDictionary<string, (CustodyKeyRegistration Registration, OwnedErasureRootKey Key, InteractionOccurrenceOwnedKey Use)> _holders = new(StringComparer.Ordinal);
    private readonly ConcurrentDictionary<string, byte> _inFlightHolders = new(StringComparer.Ordinal);
    private readonly ConcurrentDictionary<OwnedErasureRootKey, CustodyKeyRegistration> _untrackedDisposedHolders = new();

    internal bool HasPendingUses => !_holders.IsEmpty || !_untrackedDisposedHolders.IsEmpty;
    /// <summary>Validates actual native digest inventory and current source-write permission before source enrollment or root issue.</summary>
    public async Task<bool> PreflightEnrollmentAsync(ErasureRootOccurrenceEnrollment enrollment, CancellationToken token)
    {
        ArgumentNullException.ThrowIfNull(enrollment);
        return await bindings.PreflightAsync(enrollment, token).ConfigureAwait(false);
    }
    /// <inheritdoc />
    public async Task<InteractionOccurrenceOwnedKey?> ResolveDigestAsync(InteractionOccurrenceIdentity identity, string version, CancellationToken token)
    {
        ArgumentNullException.ThrowIfNull(identity);
        var original = await bindings.FindAsync(identity.Owner, ErasureRootOccurrenceBindings.Occurrence(identity), token).ConfigureAwait(false);
        if (original?.Enrollment.Binding.Identity != identity || !await IsCurrentAsync(identity, "Read", token).ConfigureAwait(false)) { return null; }
        return await digests.ResolveAsync(original.Enrollment, version, token).ConfigureAwait(false);
    }

    /// <inheritdoc />
    public async Task<bool> AcquireEncryptionLeaseAsync(InteractionOccurrenceRecord record, CancellationToken token)
    {
        ArgumentNullException.ThrowIfNull(record);
        var identity = record.Request.Identity;
        var original = await bindings.FindAsync(identity.Owner, ErasureRootOccurrenceBindings.Occurrence(identity), token).ConfigureAwait(false);
        if (original?.Enrollment.Binding.Identity != identity || original.Enrollment.Binding.KeyReference != record.KeyReference) { return false; }
        var current = await registry.LookupAsync(identity, token).ConfigureAwait(false);
        return current.Status == InteractionOccurrenceReservationStatus.Reserved && ErasureRootCustody.Hash(current.Record) == ErasureRootCustody.Hash(record)
            && await bindings.AcquireEncryptionLeaseAsync(original.Enrollment.Binding, record, token).ConfigureAwait(false);
    }

    /// <inheritdoc />
    public async Task<InteractionOccurrenceOwnedKey?> ResolveRootAsync(InteractionOccurrenceIdentity identity, string keyReference, bool writing, CancellationToken token)
    {
        ArgumentNullException.ThrowIfNull(identity);
        using var acquisition = _quiescence.Enter();
        if (acquisition is null) { return null; }
        await CompleteDisposedUsesAsync(token).ConfigureAwait(false);
        var original = await bindings.FindAsync(identity.Owner, ErasureRootOccurrenceBindings.Occurrence(identity), token).ConfigureAwait(false);
        if (original?.Enrollment.Binding.Identity != identity || original.Enrollment.Binding.KeyReference != keyReference
            || writing && original.EncryptionRequestDigest is null || !await IsCurrentAsync(identity, writing ? "Write" : "Read", token).ConfigureAwait(false)) { return null; }
        string holderId;
        if (writing) { holderId = "erc-write:" + ErasureRootCustody.Hash(new { identity, keyReference }); }
        else
        {
            holderId = await ReserveReadAsync(original.Enrollment.Binding, token).ConfigureAwait(false) ?? string.Empty;
            if (holderId.Length == 0) { return null; }
        }
        if (!_inFlightHolders.TryAdd(holderId, 0)) { return null; }
        try
        {
            if (_holders.ContainsKey(holderId)) { return null; }
            var owned = await custody.UnwrapAsync(original.Registration, holderId, token).ConfigureAwait(false);
            if (owned is null) { return null; }
            return await TrackOrRetireAsync(identity, original.Registration, holderId, owned).ConfigureAwait(false);
        }
        finally { _inFlightHolders.TryRemove(holderId, out _); }
    }

    internal async Task<InteractionOccurrenceOwnedKey?> TrackOrRetireAsync(
        InteractionOccurrenceIdentity identity,
        CustodyKeyRegistration registration,
        string holderId,
        OwnedErasureRootKey owned)
    {
        InteractionOccurrenceOwnedKey? use = null;
        bool tracked = false;
        try
        {
            use = new InteractionOccurrenceOwnedKey(identity.Target, "interaction-root", identity.RootKeyVersion, owned.Bytes);
            if (_holders.TryAdd(holderId, (registration, owned, use)))
            {
                tracked = true;
                return use;
            }
        }
        finally
        {
            if (!tracked)
            {
                use?.Dispose();
                owned.Dispose();
                CompletionDiagnostics.Track(owned);
                _untrackedDisposedHolders.TryAdd(owned, registration);
            }
        }
        await TryCompleteUntrackedHolderAsync(registration, owned).ConfigureAwait(false);
        return null;
    }

    private async Task TryCompleteUntrackedHolderAsync(CustodyKeyRegistration registration, OwnedErasureRootKey owned)
    {
        try
        {
            if (await custody.CompleteHolderAsync(registration, owned, CancellationToken.None).ConfigureAwait(false))
            {
                _untrackedDisposedHolders.TryRemove(owned, out _);
                CompletionDiagnostics.Complete(owned);
            }
            else if (_untrackedDisposedHolders.ContainsKey(owned))
            {
                CompletionDiagnostics.Refused();
            }
            else
            {
                CompletionDiagnostics.Complete(owned);
            }
        }
        catch (Exception)
        {
            if (_untrackedDisposedHolders.ContainsKey(owned)) { CompletionDiagnostics.Failed(); }
            else { CompletionDiagnostics.Complete(owned); }
        }
    }

    private async Task<string?> ReserveReadAsync(InteractionProtectionBinding binding, CancellationToken token)
    {
        string tenant = binding.Identity.Target.TenantId;
        string id = ErasureRootOccurrenceBindings.Id(binding.Identity.Owner, ErasureRootOccurrenceBindings.Occurrence(binding.Identity));
        for (int attempt = 0; attempt < 16; attempt++)
        {
            var read = await custody.ReadAsync(tenant, token).ConfigureAwait(false);
            if (read is not { } current || current.Head.Pending is not null || (await custody.ReadOccurrenceAsync(current.Head, id, token).ConfigureAwait(false) is not { } original)
                || original.Enrollment.Binding != binding || await custody.ReadErasedAsync(current.Head, ErasureRootCustody.TargetId(binding.Identity.Target), token).ConfigureAwait(false) is not null) { return null; }
            long ordinal = checked(original.ReadOrdinal + 1);
            string holder = "erc-read:" + ErasureRootCustody.Hash(new { binding, ordinal });
            if (!await authorization.AuthorizeAsync(tenant, holder, "AdmitOccurrenceRead", ErasureRootCustody.Hash(new { binding, ordinal }), token).ConfigureAwait(false)) { return null; }
            current.Head.Occurrences[id] = original with { ReadOrdinal = ordinal };
            if (await custody.SaveAsync(tenant, current.Version, current.Head, token).ConfigureAwait(false)) { return holder; }
        }
        return null;
    }

    /// <inheritdoc />
    public async Task<bool> IsCurrentAsync(InteractionOccurrenceIdentity identity, string operation, CancellationToken token)
    {
        ArgumentNullException.ThrowIfNull(identity);
        if (operation is not ("Read" or "Write")) { return false; }
        var original = await bindings.FindAsync(identity.Owner, ErasureRootOccurrenceBindings.Occurrence(identity), token).ConfigureAwait(false);
        if (original?.Enrollment.Binding.Identity != identity || operation == "Write" && original.EncryptionRequestDigest is null) { return false; }
        var read = await custody.ReadAsync(identity.Target.TenantId, token).ConfigureAwait(false);
        return read is { } current && current.Head.Pending is null
            && current.Head.Targets.TryGetValue(ErasureRootCustody.TargetId(identity.Target), out var root) && root.Registration == original.Registration
            && await authorization.AuthorizeAsync(identity.Target.TenantId, original.Enrollment.Binding.OperationId, "Occurrence" + operation,
                ErasureRootCustody.Hash(original.Enrollment.Binding), token).ConfigureAwait(false);
    }

    /// <summary>Retires only original owned root buffers actually cleared by the engine; independently authorized completion keeps crash/unknown holders restrictive.</summary>
    public async Task<int> CompleteDisposedUsesAsync(CancellationToken token = default)
    {
        int completed = 0;
        foreach (var holder in _holders)
        {
            if (!holder.Value.Use.IsDisposed || holder.Value.Key.Bytes.AsSpan().IndexOfAnyExcept((byte)0) >= 0) { continue; }
            if (!_holders.TryGetValue(holder.Key, out var live) || !ReferenceEquals(live.Key, holder.Value.Key)) { continue; }
            holder.Value.Key.Dispose();
            CompletionDiagnostics.Track(holder.Value.Key);
            bool done;
            try { done = await custody.CompleteHolderAsync(holder.Value.Registration, holder.Value.Key, token).ConfigureAwait(false); }
            catch
            {
                if (!_holders.TryGetValue(holder.Key, out var remaining) || !ReferenceEquals(remaining.Key, holder.Value.Key))
                {
                    CompletionDiagnostics.Complete(holder.Value.Key);
                }
                throw;
            }
            if (done)
            {
                bool removed = _holders.TryRemove(new KeyValuePair<string, (CustodyKeyRegistration Registration, OwnedErasureRootKey Key, InteractionOccurrenceOwnedKey Use)>(holder.Key, holder.Value));
                CompletionDiagnostics.Complete(holder.Value.Key);
                if (removed) { completed++; }
            }
            else if (!_holders.TryGetValue(holder.Key, out var current) || !ReferenceEquals(current.Key, holder.Value.Key))
            {
                CompletionDiagnostics.Complete(holder.Value.Key);
            }
            else { CompletionDiagnostics.Refused(); }
        }
        foreach (var untracked in _untrackedDisposedHolders)
        {
            if (!_untrackedDisposedHolders.ContainsKey(untracked.Key)) { continue; }
            CompletionDiagnostics.Track(untracked.Key);
            bool done;
            try { done = await custody.CompleteHolderAsync(untracked.Value, untracked.Key, token).ConfigureAwait(false); }
            catch
            {
                if (!_untrackedDisposedHolders.ContainsKey(untracked.Key))
                {
                    CompletionDiagnostics.Complete(untracked.Key);
                }
                throw;
            }
            if (done)
            {
                bool removed = _untrackedDisposedHolders.TryRemove(untracked.Key, out _);
                CompletionDiagnostics.Complete(untracked.Key);
                if (removed) { completed++; }
            }
            else if (!_untrackedDisposedHolders.ContainsKey(untracked.Key))
            {
                CompletionDiagnostics.Complete(untracked.Key);
            }
            else { CompletionDiagnostics.Refused(); }
        }
        return completed;
    }
}
