using System.Diagnostics.CodeAnalysis;
using System.Text;
using Hexalith.EventStore.Contracts.Security;

namespace Hexalith.Platform.Protection;

/// <summary>Independent actual admission/registrar/activation evidence verification for the existing published-trust proof protocol; it never advances an owner anchor.</summary>
public sealed class DaprErasureRootEvidenceJournal(ErasureRootTenantAuthority evidence) : IAnchoredStateTransitionAuthority
{
    private static readonly UTF8Encoding StrictUtf8 = new(encoderShouldEmitUTF8Identifier: false, throwOnInvalidBytes: true);

    /// <inheritdoc />
    public async Task<bool> VerifyTransitionAsync(AnchoredStateTransition transition, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(transition);
        if (!TryExtractExpectedTenant(transition, out string? expectedTenant))
        {
            return false;
        }

        string digest = ErasureRootCustody.Hash(transition);
        var proof = await evidence.InvokeAsync<ErasureRootPermissionEvidence>("erc-current-protocol-evidence", new { transition, requestDigest = digest }, cancellationToken).ConfigureAwait(false);
        return proof is { Permitted: true }
            && string.Equals(proof.TenantId, expectedTenant, StringComparison.Ordinal)
            && string.Equals(proof.Identity, transition.ScopeId, StringComparison.Ordinal)
            && string.Equals(proof.Operation, "VerifyProtocolEvidence", StringComparison.Ordinal)
            && string.Equals(proof.RequestDigest, digest, StringComparison.Ordinal)
            && !string.IsNullOrWhiteSpace(proof.ReceiptId);
    }

    private static bool TryExtractExpectedTenant(AnchoredStateTransition transition, [NotNullWhen(true)] out string? expectedTenant)
    {
        expectedTenant = null;
        if (transition.TargetBytes is not { Length: > 0 })
        {
            return false;
        }

        string payload;
        try
        {
            payload = StrictUtf8.GetString(transition.TargetBytes);
        }
        catch (DecoderFallbackException)
        {
            return false;
        }

        string[] parts = payload.Split('\n');
        if (parts.Length != 5
            || string.IsNullOrWhiteSpace(parts[0])
            || string.IsNullOrWhiteSpace(parts[1])
            || string.IsNullOrWhiteSpace(parts[2])
            || !string.Equals(transition.ScopeId, "published-trust|" + parts[0] + "|" + parts[1] + "|" + parts[2], StringComparison.Ordinal))
        {
            return false;
        }

        expectedTenant = parts[1];
        return true;
    }
}
