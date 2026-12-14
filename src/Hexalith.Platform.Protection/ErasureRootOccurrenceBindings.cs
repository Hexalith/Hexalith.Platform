using System.Text.Json;
using System.Text.Json.Serialization;
using Hexalith.EventStore.Contracts.Identity;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.PayloadProtection;

namespace Hexalith.Platform.Protection;

/// <summary>ERC-retained complete occurrence bindings and one-time writer/encryption leases. Caller aliases cannot enroll an occurrence.</summary>
public sealed class ErasureRootOccurrenceBindings(ErasureRootCustody custody, IErasureRootAuthorization authorization,
    IErasureRootOccurrenceSource source, ErasureRootDigestKeyResolver? digestKeys = null) : IInteractionProtectionBindingProvider, IInteractionProtectionBindingSource
{
    /// <inheritdoc />
    public async Task<bool> IsCustodyPermanentlyLostAsync(AggregateIdentity owner, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(owner);
        return await custody.ReadPermanentLossAsync(owner.TenantId, cancellationToken).ConfigureAwait(false) is not null;
    }
    /// <inheritdoc />
    public async Task<byte[]?> ReadErasedSnapshotSkeletonAsync(InteractionProtectionBinding binding, byte[] sealedPayload, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(binding);
        ArgumentNullException.ThrowIfNull(sealedPayload);
        if (sealedPayload.Length == 0 || !ValidSnapshotBinding(binding)) { return null; }
        var loss = await custody.ReadPermanentLossAsync(binding.Identity.Target.TenantId, cancellationToken).ConfigureAwait(false);
        if (!ValidPermanentLoss(loss, binding.Identity.Target.TenantId)) { return null; }
        byte[]? skeleton = await source.ReadErasedSnapshotSkeletonAsync(binding, Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(sealedPayload)), loss!, cancellationToken).ConfigureAwait(false);
        return ValidSnapshotSkeleton(skeleton, binding.Identity.Target) ? skeleton : null;
    }
    /// <inheritdoc />
    public async Task<InteractionProtectionBinding?> ResolveErasedStoredAsync(AggregateIdentity owner, PayloadProtectionOccurrenceContext occurrence,
        byte[] sealedPayload, string keyReference, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(owner);
        ArgumentNullException.ThrowIfNull(occurrence);
        ArgumentNullException.ThrowIfNull(sealedPayload);
        if (sealedPayload.Length == 0 || !CanonicalReference(keyReference)) { return null; }
        var loss = await custody.ReadPermanentLossAsync(owner.TenantId, cancellationToken).ConfigureAwait(false);
        if (!ValidPermanentLoss(loss, owner.TenantId)) { return null; }
        var original = await source.ResolveErasedStoredAsync(owner, occurrence, Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(sealedPayload)),
            keyReference, loss!, cancellationToken).ConfigureAwait(false);
        return original is not null && ValidEnrollment(original, owner, occurrence, null) && original.RootIdentity.StoreTarget == loss!.StoreId
            && original.Binding.KeyReference == keyReference ? original.Binding : null;
    }
    /// <inheritdoc />
    public async Task<IReadOnlyList<InteractionProtectionBinding>?> ResolveSnapshotEntriesAsync(AggregateIdentity owner, PayloadProtectionOccurrenceContext parent,
        string containerDigest, IReadOnlyList<SnapshotProtectionEntry> entries, bool writing, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(entries);
        ArgumentNullException.ThrowIfNull(owner);
        ArgumentNullException.ThrowIfNull(parent);
        if (parent.PayloadKind != PayloadProtectionPayloadKind.Snapshot || containerDigest is not { Length: 64 } || entries.Count is < 2 or > 1000
            || entries.Select(entry => entry.Path).Distinct(StringComparer.Ordinal).Count() != entries.Count) { return null; }
        var enrolled = new List<ErasureRootOccurrenceEnrollment>();
        // The entire independent source manifest must exist before resolving any writing binding can issue a root.
        foreach (var entry in entries)
        {
            var child = InteractionSnapshotEntries.EntryOccurrence(parent, entry.Path);
            var original = await source.ResolveAsync(owner, child, cancellationToken).ConfigureAwait(false);
            if (original is null || !ValidEnrollment(original, owner, child, entry.Target) || original.SnapshotEntry != new SnapshotEntrySourceBinding(parent, entry.Path, containerDigest, entries.Count)
                || original.Binding.Identity.Target != entry.Target || entry.Target.TenantId != owner.TenantId) { return null; }
            if (writing && (!await source.VerifyEnrollmentAsync(original, cancellationToken).ConfigureAwait(false) || !await PreflightAsync(original, cancellationToken).ConfigureAwait(false)
                || !await authorization.AuthorizeAsync(owner.TenantId, Id(owner, child), "EnrollOccurrence", ErasureRootCustody.Hash(original), cancellationToken).ConfigureAwait(false))) { return null; }
            enrolled.Add(original);
        }
        string digest = ErasureRootCustody.Hash(new { owner, parent, containerDigest, entries });
        if (!await authorization.AuthorizeAsync(owner.TenantId, Id(owner, parent), "VerifySnapshotEntryManifest", digest, cancellationToken).ConfigureAwait(false)) { return null; }
        var result = new List<InteractionProtectionBinding>();
        for (int index = 0; index < entries.Count; index++)
        {
            var resolved = await ResolveCoreAsync(owner, InteractionSnapshotEntries.EntryOccurrence(parent, entries[index].Path), entries[index].Target, writing, enrolled[index], cancellationToken).ConfigureAwait(false);
            if (resolved is null || resolved != enrolled[index].Binding) { return null; } result.Add(resolved);
        }
        return result;
    }

    /// <inheritdoc />
    public async Task<bool> AcquireSnapshotCompletionLeasesAsync(IReadOnlyList<InteractionProtectionBinding> bindings, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(bindings);
        if (bindings.Count is < 2 or > 1000 || bindings.Select(binding => binding.Identity.Owner).Distinct().Count() != 1
            || bindings.Select(binding => binding.OperationId).Distinct(StringComparer.Ordinal).Count() != bindings.Count) { return false; }
        string tenant = bindings[0].Identity.Owner.TenantId, digest = ErasureRootCustody.Hash(bindings);
        for (int attempt = 0; attempt < 16; attempt++)
        {
            if (!await authorization.AuthorizeAsync(tenant, bindings[0].OperationId, "AcquireSnapshotCompletionLeases", digest, cancellationToken).ConfigureAwait(false)) { return false; }
            var read = await custody.ReadAsync(tenant, cancellationToken).ConfigureAwait(false);
            if (read is not { } current || current.Head.Pending is not null) { return false; }
            foreach (var binding in bindings)
            {
                string id = Id(binding.Identity.Owner, Occurrence(binding.Identity));
                if (binding.Identity.Target.TenantId != tenant || await custody.ReadErasedAsync(current.Head, ErasureRootCustody.TargetId(binding.Identity.Target), cancellationToken).ConfigureAwait(false) is not null
                    || (await custody.ReadOccurrenceAsync(current.Head, id, cancellationToken).ConfigureAwait(false) is not { } original) || original.Enrollment.Binding != binding || original.CompletionLease
                    || original.EncryptionRequestDigest is null || original.Enrollment.SnapshotEntry is null) { return false; }
            }
            foreach (var binding in bindings)
            {
                string id = Id(binding.Identity.Owner, Occurrence(binding.Identity)); current.Head.Occurrences[id] = current.Head.Occurrences[id] with { CompletionLease = true };
            }
            if (await custody.SaveAsync(tenant, current.Version, current.Head, cancellationToken).ConfigureAwait(false)) { return true; }
        }
        return false;
    }
    internal static string Id(AggregateIdentity owner, PayloadProtectionOccurrenceContext occurrence) => CustodyInteractionProtectionBindingSource.ResourceId(owner, occurrence);
    internal static PayloadProtectionOccurrenceContext Occurrence(InteractionOccurrenceIdentity identity) => new(identity.Sequence, identity.Kind, identity.PayloadTypeId);

    /// <inheritdoc />
    public async Task<InteractionProtectionBinding?> ResolveAsync(AggregateIdentity owner, PayloadProtectionOccurrenceContext occurrence,
        ProtectionTarget? requestedTarget, bool writing, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(owner);
        ArgumentNullException.ThrowIfNull(occurrence);
        return await ResolveCoreAsync(owner, occurrence, requestedTarget, writing, null, cancellationToken).ConfigureAwait(false);
    }

    private async Task<InteractionProtectionBinding?> ResolveCoreAsync(AggregateIdentity owner, PayloadProtectionOccurrenceContext occurrence,
        ProtectionTarget? requestedTarget, bool writing, ErasureRootOccurrenceEnrollment? validated, CancellationToken cancellationToken)
    {
        try
        {
            // Independently authenticated permanent loss must not depend on the former ERC endpoint being reachable.
            if (!writing && await custody.ReadPermanentLossAsync(owner.TenantId, cancellationToken).ConfigureAwait(false) is { } loss)
            {
                if (!ValidPermanentLoss(loss, owner.TenantId)) { return null; }
                var lost = await source.ResolveAsync(owner, occurrence, cancellationToken).ConfigureAwait(false);
                return lost is not null && ValidEnrollment(lost, owner, occurrence, requestedTarget) && lost.RootIdentity.StoreTarget == loss.StoreId ? lost.Binding : null;
            }
            var retained = await FindAsync(owner, occurrence, cancellationToken).ConfigureAwait(false);
            if (retained is not null) { return requestedTarget is null || retained.Enrollment.Binding.Identity.Target == requestedTarget ? retained.Enrollment.Binding : null; }
            if (!writing)
            {
                var fallbackLoss = await custody.ReadPermanentLossAsync(owner.TenantId, cancellationToken).ConfigureAwait(false);
                if (!ValidPermanentLoss(fallbackLoss, owner.TenantId)) { return null; }
                var lost = await source.ResolveAsync(owner, occurrence, cancellationToken).ConfigureAwait(false);
                return lost is not null && ValidEnrollment(lost, owner, occurrence, requestedTarget) && lost.RootIdentity.StoreTarget == fallbackLoss!.StoreId ? lost.Binding : null;
            }
            var enrolled = await source.ResolveAsync(owner, occurrence, cancellationToken).ConfigureAwait(false);
            if (enrolled is null || !ValidEnrollment(enrolled, owner, occurrence, requestedTarget)
                || validated is not null && ErasureRootCustody.Hash(validated) != ErasureRootCustody.Hash(enrolled)) { return null; }
            if (!await PreflightAsync(enrolled, cancellationToken).ConfigureAwait(false) || !await source.VerifyEnrollmentAsync(enrolled, cancellationToken).ConfigureAwait(false)) { return null; }
            string id = Id(owner, occurrence), digest = ErasureRootCustody.Hash(enrolled);
            if (!await authorization.AuthorizeAsync(owner.TenantId, id, "EnrollOccurrence", digest, cancellationToken).ConfigureAwait(false)) { return null; }
            var registration = await custody.WrapAsync(enrolled.RootIdentity, enrolled.RootOperationId, enrolled.ExpectedLifecycleRevision, cancellationToken).ConfigureAwait(false);
            if (registration is null) { return null; }
            for (int attempt = 0; attempt < 16; attempt++)
            {
                var read = await custody.ReadAsync(owner.TenantId, cancellationToken).ConfigureAwait(false);
                if (read is not { } current || current.Head.Pending is not null || await custody.ReadErasedAsync(current.Head, ErasureRootCustody.TargetId(enrolled.RootIdentity), cancellationToken).ConfigureAwait(false) is not null) { return null; }
                if ((await custody.ReadOccurrenceAsync(current.Head, id, cancellationToken).ConfigureAwait(false) is { } original))
                { return ErasureRootCustody.Hash(original.Enrollment) == digest && original.Registration == registration ? original.Enrollment.Binding : null; }
                if (!await authorization.AuthorizeAsync(owner.TenantId, id, "EnrollOccurrence", digest, cancellationToken).ConfigureAwait(false)) { return null; }
                current.Head.Occurrences.Add(id, new(enrolled, registration));
                if (await custody.SaveAsync(owner.TenantId, current.Version, current.Head, cancellationToken).ConfigureAwait(false)) { return enrolled.Binding; }
            }
        }
        catch (OperationCanceledException) when (cancellationToken.IsCancellationRequested) { throw; }
        catch (Exception) { cancellationToken.ThrowIfCancellationRequested(); }
        return null;
    }

    internal async Task<bool> PreflightAsync(ErasureRootOccurrenceEnrollment enrollment, CancellationToken token)
    {
        if (digestKeys is null || !ValidEnrollment(enrollment, enrollment.Binding.Identity.Owner, Occurrence(enrollment.Binding.Identity), enrollment.Binding.Identity.Target)) { return false; }
        if (!await custody.PreflightWrapAsync(enrollment.RootIdentity, enrollment.RootOperationId, enrollment.ExpectedLifecycleRevision, token).ConfigureAwait(false)) { return false; }
        using var digest = await digestKeys.ResolveAsync(enrollment, enrollment.Binding.DigestKeyVersion, token).ConfigureAwait(false);
        if (digest is null) { return false; }
        return await PreflightPermissionsAsync(authorization, enrollment, token).ConfigureAwait(false);
    }

    internal static async Task<bool> PreflightPermissionsAsync(IErasureRootAuthorization authority, ErasureRootOccurrenceEnrollment enrollment, CancellationToken token)
    {
        var binding = enrollment.Binding; string tenant = binding.Identity.Target.TenantId;
        string id = Id(binding.Identity.Owner, Occurrence(binding.Identity));
        if (!await authority.AuthorizeAsync(tenant, id, "EnrollOccurrence", ErasureRootCustody.Hash(enrollment), token).ConfigureAwait(false)
            || !await authority.AuthorizeAsync(tenant, binding.OperationId, "OccurrenceWrite", ErasureRootCustody.Hash(binding), token).ConfigureAwait(false)
            || !await authority.AuthorizeAsync(tenant, binding.OperationId, "OccurrenceRead", ErasureRootCustody.Hash(binding), token).ConfigureAwait(false)
            || !await authority.AuthorizeAsync(tenant, id, "RegisterIndependentSourceOriginal", ErasureRootCustody.Hash(enrollment), token).ConfigureAwait(false)) { return false; }
        foreach (string operation in new[] { "Reserve", "RetainSealed", "CompleteWriter", "AcquireEncryptionLease", "AcquireCompletionLease", "ReadIndependentSourceOriginal", "VerifyCommittedSourceEnrollment", "ReadOccurrenceBinding", "ReadInstalledRegistryEpoch",
            "UnwrapDek", "CompleteRootHolder", "AdmitIndependentSourceReservation", "VerifyNativeEngineSealedOriginal", "ConfirmNativePersistedWriter", "RetainOccurrenceIndex", "MigrateOccurrenceIndex", "RetainLifetimeIndex", "MigrateLifetimeIndex" })
        {
            // This explicitly authorized phase binds known complete inputs. Final result-dependent checks
            // remain mandatory at their actual effect boundaries and are never manufactured here.
            string proof = ErasureRootCustody.Hash(new { Phase = "Preflight", Enrollment = enrollment, Operation = operation });
            if (!await authority.AuthorizeAsync(tenant, id, operation, proof, token).ConfigureAwait(false)) { return false; }
        }
        if (enrollment.SnapshotEntry is not null)
        {
            foreach (string operation in new[] { "VerifySnapshotEntryManifest", "AcquireSnapshotCompletionLeases" })
            {
                if (!await authority.AuthorizeAsync(tenant, id, operation, ErasureRootCustody.Hash(new { Phase = "Preflight", Enrollment = enrollment, Operation = operation }), token).ConfigureAwait(false)) { return false; }
            }
        }
        return true;
    }
    internal static bool ValidEnrollment(ErasureRootOccurrenceEnrollment enrolled, AggregateIdentity owner, PayloadProtectionOccurrenceContext occurrence, ProtectionTarget? requestedTarget)
    {
        try
        {
            Hexalith.Platform.Custody.CustodyKeyLifecycleActor.ValidateIdentity(enrolled.RootIdentity);
            var binding = enrolled.Binding; var identity = binding.Identity;
            return identity.Owner == owner && identity.Sequence == occurrence.RecordSequence && identity.Kind == occurrence.PayloadKind
                && identity.PayloadTypeId == occurrence.PayloadTypeId && identity.Target.TenantId == owner.TenantId
                && enrolled.RootIdentity.TenantId == owner.TenantId && enrolled.RootIdentity.ObjectId == identity.Target.AgentInteractionId
                && enrolled.RootIdentity.KeyAlias == identity.Target.TargetProtectionKeyAlias && enrolled.RootIdentity.KeyVersion == identity.RootKeyVersion
                && enrolled.RootIdentity.Purpose == Hexalith.Platform.Custody.PlatformKeyPurpose.InteractionRootDek
                && enrolled.Digest.InventoryKey.TenantId == owner.TenantId && enrolled.Digest.InventoryKey.Version == binding.DigestKeyVersion
                && CanonicalReference(binding.KeyReference) && CanonicalReference(binding.OperationId)
                && binding.ReservationAttemptOrdinal >= 1 && binding.LifecycleEpoch > 0 && enrolled.ExpectedLifecycleRevision >= 0
                && enrolled.RootOperationId is { Length: > 0 and <= 2048 } && !string.IsNullOrWhiteSpace(enrolled.RegistryEpoch)
                && (requestedTarget is null || identity.Target == requestedTarget);
        }
        catch (Exception) { return false; }
    }
    private sealed record SnapshotReplaySkeletonDescriptor(string Format, string Layout, ProtectionTarget Target);

    private static readonly JsonSerializerOptions SnapshotSkeletonJson = new()
    {
        PropertyNameCaseInsensitive = true,
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    };

    internal static bool IsSha256Hex(string? value) => value is { Length: 64 } && value.All(char.IsAsciiHexDigit);

    internal static bool ValidPermanentLoss(ErasureRootPermanentLossReceipt? loss, string expectedTenantId)
        => loss is not null
            && !string.IsNullOrWhiteSpace(expectedTenantId)
            && loss.TenantId == expectedTenantId
            && !string.IsNullOrWhiteSpace(loss.StoreId)
            && !string.IsNullOrWhiteSpace(loss.EnrollmentId)
            && !string.IsNullOrWhiteSpace(loss.RetiredVolumeIdentity)
            && !string.IsNullOrWhiteSpace(loss.ReceiptId)
            && IsSha256Hex(loss.CopyPolicySha256);

    internal static bool ValidSnapshotBinding(InteractionProtectionBinding? binding)
        => binding?.Identity is { Owner: not null, Target: not null } identity
            && identity.Kind == PayloadProtectionPayloadKind.Snapshot
            && !string.IsNullOrWhiteSpace(identity.Owner.TenantId)
            && identity.Owner.TenantId == identity.Target.TenantId
            && !string.IsNullOrWhiteSpace(identity.PayloadTypeId)
            && CanonicalReference(binding.KeyReference)
            && CanonicalReference(binding.OperationId)
            && binding.ReservationAttemptOrdinal >= 1
            && binding.LifecycleEpoch > 0;

    internal static bool ValidSnapshotSkeleton(byte[]? skeleton, ProtectionTarget expectedTarget)
    {
        if (skeleton is not { Length: > 0 and <= 16777216 })
        {
            return false;
        }

        try
        {
            var descriptor = JsonSerializer.Deserialize<SnapshotReplaySkeletonDescriptor>(skeleton, SnapshotSkeletonJson);
            return descriptor is not null
                && descriptor.Format == "hexalith-whole-snapshot-replay-v1"
                && descriptor.Layout is "protected-content" or "opaque"
                && descriptor.Target == expectedTarget;
        }
        catch (JsonException)
        {
            return false;
        }
    }

    internal static bool CanonicalReference(string? value) => value is { Length: 26 } && value[0] is >= '0' and <= '7'
        && value.All(character => "0123456789ABCDEFGHJKMNPQRSTVWXYZ".Contains(character, StringComparison.Ordinal));

    internal async Task<ErasureRootOccurrence?> FindAsync(AggregateIdentity owner, PayloadProtectionOccurrenceContext occurrence, CancellationToken token)
    {
        string id = Id(owner, occurrence);
        if (!await authorization.AuthorizeAsync(owner.TenantId, id, "ReadOccurrenceBinding", ErasureRootCustody.Hash(new { owner, occurrence }), token).ConfigureAwait(false)) { return null; }
        var read = await custody.ReadAsync(owner.TenantId, token).ConfigureAwait(false);
        if (read is not { } current || (await custody.ReadOccurrenceAsync(current.Head, id, token).ConfigureAwait(false) is not { } original)) { return null; }
        var identity = original.Enrollment.Binding.Identity;
        return identity.Owner == owner && identity.Target.TenantId == owner.TenantId && identity.Sequence == occurrence.RecordSequence
            && identity.Kind == occurrence.PayloadKind && identity.PayloadTypeId == occurrence.PayloadTypeId ? original : null;
    }

    /// <inheritdoc />
    public async Task<InteractionProtectionBinding?> FindRetainedAsync(AggregateIdentity owner, PayloadProtectionOccurrenceContext occurrence, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(occurrence);
        ArgumentNullException.ThrowIfNull(owner);
        return (await FindAsync(owner, occurrence, cancellationToken).ConfigureAwait(false))?.Enrollment.Binding;
    }
    /// <inheritdoc />
    public Task<bool> AcquireCompletionLeaseAsync(InteractionProtectionBinding binding, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(binding);
        return LeaseAsync(binding, null, cancellationToken);
    }
    /// <inheritdoc />
    public Task<bool> TryAcquireCompletionLeaseAsync(InteractionProtectionBinding binding, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(binding);
        return LeaseAsync(binding, null, cancellationToken);
    }
    internal Task<bool> AcquireEncryptionLeaseAsync(InteractionProtectionBinding binding, InteractionOccurrenceRecord record, CancellationToken token)
        => LeaseAsync(binding, record, token);

    private async Task<bool> LeaseAsync(InteractionProtectionBinding binding, InteractionOccurrenceRecord? encryption, CancellationToken token)
    {
        string id = Id(binding.Identity.Owner, Occurrence(binding.Identity));
        string operation = encryption is null ? "AcquireCompletionLease" : "AcquireEncryptionLease";
        string digest = ErasureRootCustody.Hash(new { binding, encryption });
        for (int attempt = 0; attempt < 16; attempt++)
        {
            if (!await authorization.AuthorizeAsync(binding.Identity.Target.TenantId, id, operation, digest, token).ConfigureAwait(false)) { return false; }
            var read = await custody.ReadAsync(binding.Identity.Target.TenantId, token).ConfigureAwait(false);
            if (read is not { } current || current.Head.Pending is not null || await custody.ReadErasedAsync(current.Head, ErasureRootCustody.TargetId(binding.Identity.Target), token).ConfigureAwait(false) is not null
                || (await custody.ReadOccurrenceAsync(current.Head, id, token).ConfigureAwait(false) is not { } original) || original.Enrollment.Binding != binding
                || encryption is null && original.CompletionLease || encryption is not null && original.EncryptionRequestDigest is not null) { return false; }
            if (encryption is not null && (encryption.Request.Identity != binding.Identity || encryption.KeyReference != binding.KeyReference
                || encryption.Sealed is not null || encryption.WriterState != InteractionOccurrenceWriterState.Reserved)) { return false; }
            current.Head.Occurrences[id] = encryption is null ? original with { CompletionLease = true }
                : original with { EncryptionRequestDigest = ErasureRootCustody.Hash(encryption.Request) };
            if (await custody.SaveAsync(binding.Identity.Target.TenantId, current.Version, current.Head, token).ConfigureAwait(false)) { return true; }
        }
        return false;
    }

    /// <inheritdoc />
    public async Task<bool> IsIrreversiblyErasedAsync(InteractionProtectionBinding binding, CancellationToken cancellationToken = default)
        => await ReadErasureAsync(binding, cancellationToken).ConfigureAwait(false) is not null;
    /// <inheritdoc />
    public async Task<InteractionProtectionErasureWitness?> ReadErasureAsync(InteractionProtectionBinding binding, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(binding);
        if (binding.Identity?.Owner is null || binding.Identity.Target is null || binding.Identity.Owner.TenantId != binding.Identity.Target.TenantId) { return null; }
        var loss = await custody.ReadPermanentLossAsync(binding.Identity.Target.TenantId, cancellationToken).ConfigureAwait(false);
        if (loss is not null)
        {
            if (!ValidPermanentLoss(loss, binding.Identity.Target.TenantId)) { return null; }
            var sourceOriginal = await source.ResolveAsync(binding.Identity.Owner, Occurrence(binding.Identity), cancellationToken).ConfigureAwait(false);
            if (sourceOriginal is null || sourceOriginal.Binding != binding
                || !ValidEnrollment(sourceOriginal, binding.Identity.Owner, Occurrence(binding.Identity), binding.Identity.Target)
                || sourceOriginal.RootIdentity.StoreTarget != loss.StoreId) { return null; }
            string[] lostTargets = [InteractionProtectionBindingProvider.TargetId(binding.Identity.Target)], lostReceipts = ["erc-permanent-loss:" + loss.ReceiptId + ":" + ErasureRootCustody.Hash(binding.Identity.Target)];
            return new(InteractionProtectionBindingProvider.ManifestDigest(binding), InteractionProtectionBindingProvider.ReceiptOrderDigest(lostTargets, lostReceipts),
                lostTargets, lostReceipts, true, false, null, false, null);
        }
        var original = await FindAsync(binding.Identity.Owner, Occurrence(binding.Identity), cancellationToken).ConfigureAwait(false);
        if (original?.Enrollment.Binding != binding) { return null; }
        var erased = await custody.ReadErasureAsync(binding.Identity.Target, cancellationToken).ConfigureAwait(false);
        if (erased is null) { return null; }
        string[] targets = [InteractionProtectionBindingProvider.TargetId(erased.Target)], receipts = [erased.ReceiptId];
        return new(InteractionProtectionBindingProvider.ManifestDigest(binding), InteractionProtectionBindingProvider.ReceiptOrderDigest(targets, receipts),
            targets, receipts, true, false, null, false, null);
    }
}
