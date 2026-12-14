using Hexalith.EventStore.Contracts.Identity;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.Platform.Secrets.Runtime;

namespace Hexalith.Platform.Protection;

/// <summary>Current source originals through the existing independently authenticated ES256 authority transport, with exact identity/digest correlation.</summary>
public sealed class DaprErasureRootOccurrenceSource(ErasureRootTenantAuthority source) : IErasureRootOccurrenceSource
{
    /// <inheritdoc />
    public Task<bool> VerifyEnrollmentAsync(ErasureRootOccurrenceEnrollment enrollment, CancellationToken cancellationToken)
        => source.InvokeAsync<bool>("erc-verify-source-enrollment", new { enrollment }, cancellationToken);
    /// <inheritdoc />
    public async Task<byte[]?> ReadErasedSnapshotSkeletonAsync(Hexalith.EventStore.PayloadProtection.InteractionProtectionBinding binding, string sealedPayloadSha256, ErasureRootPermanentLossReceipt loss, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(binding);
        ArgumentNullException.ThrowIfNull(loss);
        if (!ErasureRootOccurrenceBindings.ValidSnapshotBinding(binding)
            || !ErasureRootOccurrenceBindings.IsSha256Hex(sealedPayloadSha256)
            || !ErasureRootOccurrenceBindings.ValidPermanentLoss(loss, binding.Identity.Target.TenantId))
        {
            return null;
        }

        byte[]? skeleton = await source.InvokeAsync<byte[]>("erc-read-erased-snapshot", new { binding, sealedPayloadSha256, loss }, cancellationToken).ConfigureAwait(false);
        return ErasureRootOccurrenceBindings.ValidSnapshotSkeleton(skeleton, binding.Identity.Target) ? skeleton : null;
    }
    /// <inheritdoc />
    public Task<bool> RegisterOriginalAsync(ErasureRootOccurrenceEnrollment enrollment, CancellationToken cancellationToken)
        => source.InvokeAsync<bool>("erc-register-source-original", new { enrollment }, cancellationToken);
    /// <inheritdoc />
    public async Task<ErasureRootOccurrenceEnrollment?> ResolveErasedStoredAsync(AggregateIdentity owner, PayloadProtectionOccurrenceContext occurrence,
        string sealedPayloadSha256, string keyReference, ErasureRootPermanentLossReceipt loss, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(owner);
        ArgumentNullException.ThrowIfNull(occurrence);
        ArgumentNullException.ThrowIfNull(loss);
        if (!ErasureRootOccurrenceBindings.IsSha256Hex(sealedPayloadSha256)
            || !ErasureRootOccurrenceBindings.CanonicalReference(keyReference)
            || !ErasureRootOccurrenceBindings.ValidPermanentLoss(loss, owner.TenantId))
        {
            return null;
        }

        var value = await source.InvokeAsync<ErasureRootOccurrenceEnrollment>("erc-read-erased-original", new { owner, occurrence, sealedPayloadSha256, keyReference, loss }, cancellationToken).ConfigureAwait(false);
        return value is not null
            && ErasureRootOccurrenceBindings.ValidEnrollment(value, owner, occurrence, null)
            && value.Binding.KeyReference == keyReference
            && value.RootIdentity.StoreTarget == loss.StoreId
            ? value
            : null;
    }
    /// <inheritdoc />
    public async Task<ErasureRootOccurrenceEnrollment?> ResolveAsync(AggregateIdentity owner, PayloadProtectionOccurrenceContext occurrence, CancellationToken token)
    {
        ArgumentNullException.ThrowIfNull(owner);
        ArgumentNullException.ThrowIfNull(occurrence);
        var value = await source.InvokeAsync<ErasureRootOccurrenceEnrollment>("erc-occurrence-original", new { owner, occurrence }, token).ConfigureAwait(false);
        return value is not null && ErasureRootOccurrenceBindings.ValidEnrollment(value, owner, occurrence, null) ? value : null;
    }
    /// <inheritdoc />
    public Task<bool> VerifyReservationAsync(InteractionOccurrenceRequest request, CancellationToken token)
    {
        ArgumentNullException.ThrowIfNull(request);
        return VerifyAsync(request.Identity.Target.TenantId, request.ProposedKeyReference, "VerifyOccurrenceReservation", request, token);
    }
    /// <inheritdoc />
    public Task<bool> VerifyWriterAsync(InteractionOccurrenceRecord original, string proofId, bool persisted, CancellationToken token)
    {
        ArgumentNullException.ThrowIfNull(original);
        return VerifyAsync(original.Request.Identity.Target.TenantId, proofId, persisted ? "VerifyPersistedWriter" : "VerifyNeverWritten", new { original, proofId, persisted }, token);
    }
    /// <inheritdoc />
    public Task<bool> VerifySealedAsync(InteractionOccurrenceRecord original, InteractionOccurrenceSealedResult result, CancellationToken token)
    {
        ArgumentNullException.ThrowIfNull(original);
        return VerifyAsync(original.Request.Identity.Target.TenantId, original.KeyReference, "VerifyOriginalSealedOutput", new { original, result }, token);
    }
    private async Task<bool> VerifyAsync(string tenant, string identity, string operation, object original, CancellationToken token)
    {
        string digest = ErasureRootCustody.Hash(original);
        var proof = await source.InvokeAsync<ErasureRootPermissionEvidence>("erc-source-proof", new { tenantId = tenant, identity, operation, requestDigest = digest, original }, token).ConfigureAwait(false);
        return proof is { Permitted: true } && proof.TenantId == tenant && proof.Identity == identity && proof.Operation == operation
            && proof.RequestDigest == digest && !string.IsNullOrWhiteSpace(proof.ReceiptId);
    }
}
