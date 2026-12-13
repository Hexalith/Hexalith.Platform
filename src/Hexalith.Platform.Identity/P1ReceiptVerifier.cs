using System.Security.Cryptography;
using System.Text;

namespace Hexalith.Platform.Identity;

/// <summary>Pure offline P1 signature, exact-claim, scope and nonce-bound status verifier; supplies no retrieval.</summary>
public static class P1ReceiptVerifier
{
    private const string P256CurveOid = "1.2.840.10045.3.1.7";
    private const int MaxPayloadLength = 1024 * 1024;
    private const string ActorPrincipalPrefix = "platform:actor:";
    private const string WorkloadPrincipalPrefix = "platform:workload:";
    private const string CrockfordBase32Alphabet = "0123456789ABCDEFGHJKMNPQRSTVWXYZ";
    private const int CanonicalUlidLength = 26;

    /// <summary>Refuses unless the retained receipt and separately signed fresh status match independently supplied expectations.</summary>
    public static bool Verify(
        P1SignedDocument? receiptDocument, string? retrievalUri, P1SignedDocument? statusDocument, string? statusUri,
        P1ReceiptClaims? expected, byte[]? subjectBytes, P1AuthenticatedEnrollment? authenticatedEnrollment, string? requestNonce,
        DateTimeOffset authenticatedNowUtc)
        => TryVerify(receiptDocument, retrievalUri, statusDocument, statusUri, expected, subjectBytes,
            authenticatedEnrollment, requestNonce, authenticatedNowUtc, out _);

    /// <summary>Returns immutable exact-byte evidence only after the complete offline verification succeeds.</summary>
    public static bool TryVerify(
        P1SignedDocument? receiptDocument, string? retrievalUri, P1SignedDocument? statusDocument, string? statusUri,
        P1ReceiptClaims? expected, byte[]? subjectBytes, P1AuthenticatedEnrollment? authenticatedEnrollment, string? requestNonce,
        DateTimeOffset authenticatedNowUtc, out P1VerifiedReceiptEvidence? evidence)
    {
        evidence = null;
        try
        {
            P1ReceiptEnrollment? enrollment = authenticatedEnrollment?.Enrollment;
            byte[]? receiptPayload = receiptDocument?.Payload;
            byte[]? receiptSignature = receiptDocument?.Signature;
            byte[]? statusPayload = statusDocument?.Payload;
            byte[]? statusSignature = statusDocument?.Signature;
            if (receiptPayload is not { Length: > 0 and <= MaxPayloadLength }
                || receiptSignature is not { Length: 64 }
                || statusPayload is not { Length: > 0 and <= MaxPayloadLength }
                || statusSignature is not { Length: 64 }
                || expected is null || subjectBytes is null || enrollment is null || !Hex(requestNonce)
                || string.IsNullOrWhiteSpace(enrollment.Issuer)
                || string.IsNullOrWhiteSpace(enrollment.Audience)
                || string.IsNullOrWhiteSpace(enrollment.TrustRevision)
                || enrollment.ReceiptPublicKeySpki.AsSpan().SequenceEqual(enrollment.StatusPublicKeySpki)
                || authenticatedNowUtc.Offset != TimeSpan.Zero)
            {
                return false;
            }

            var receiptSnapshot = new P1SignedDocument(receiptPayload.ToArray(), receiptSignature.ToArray());
            var statusSnapshot = new P1SignedDocument(statusPayload.ToArray(), statusSignature.ToArray());
            byte[] subjectSnapshot = subjectBytes.ToArray();
            if (!P1ReceiptWireV1.TryDecodeReceipt(receiptSnapshot.Payload, out P1ReceiptClaims? receipt)
                || receipt is null || !P1ReceiptWireV1.TryDecodeStatus(statusSnapshot.Payload, out P1StatusClaims? status)
                || status is null || !ReceiptValid(receipt, expected, subjectSnapshot, enrollment, retrievalUri, authenticatedNowUtc)
                || !StatusValid(status, receipt, enrollment, statusUri, requestNonce!, authenticatedNowUtc))
            {
                return false;
            }

            if (!VerifySignature(receiptSnapshot, enrollment.ReceiptPublicKeySpki, enrollment.ReceiptKeyFingerprint)
                || !VerifySignature(statusSnapshot, enrollment.StatusPublicKeySpki, enrollment.StatusKeyFingerprint))
            {
                return false;
            }

            evidence = new(
                Convert.ToHexStringLower(SHA256.HashData(receiptSnapshot.Payload)),
                Convert.ToHexStringLower(SHA256.HashData(receiptSnapshot.Signature)),
                Convert.ToHexStringLower(SHA256.HashData(statusSnapshot.Payload)),
                Convert.ToHexStringLower(SHA256.HashData(statusSnapshot.Signature)),
                Convert.ToHexStringLower(SHA256.HashData(subjectSnapshot)), subjectSnapshot.LongLength,
                authenticatedEnrollment!.BootstrapSha256, retrievalUri!, statusUri!, requestNonce!);
            return true;
        }
        catch (Exception exception) when (exception is ArgumentException or CryptographicException or InvalidOperationException or EncoderFallbackException)
        {
            return false;
        }
    }

    internal static bool TryVerifyReceiptOnly(P1SignedDocument? document, string? retrievalUri,
        P1ReceiptClaims? expected, byte[]? subjectBytes, P1AuthenticatedEnrollment? authenticatedEnrollment,
        DateTimeOffset authenticatedNowUtc)
    {
        try
        {
            P1ReceiptEnrollment? enrollment = authenticatedEnrollment?.Enrollment;
            byte[]? payload = document?.Payload;
            byte[]? signature = document?.Signature;
            if (payload is not { Length: > 0 and <= MaxPayloadLength } || signature is not { Length: 64 }
                || expected is null || subjectBytes is null || enrollment is null
                || authenticatedNowUtc.Offset != TimeSpan.Zero
                || !P1ReceiptWireV1.TryDecodeReceipt(payload, out P1ReceiptClaims? claims) || claims is null)
            {
                return false;
            }

            var snapshot = new P1SignedDocument(payload.ToArray(), signature.ToArray());
            return ReceiptValid(claims, expected, subjectBytes.ToArray(), enrollment, retrievalUri, authenticatedNowUtc)
                && VerifySignature(snapshot, enrollment.ReceiptPublicKeySpki, enrollment.ReceiptKeyFingerprint);
        }
        catch (Exception exception) when (exception is ArgumentException or CryptographicException or InvalidOperationException or EncoderFallbackException)
        {
            return false;
        }
    }

    private static bool ReceiptValid(P1ReceiptClaims receipt, P1ReceiptClaims expected, byte[] subjectBytes, P1ReceiptEnrollment enrollment,
        string? retrievalUri, DateTimeOffset now)
    {
        if (!Hex(receipt.ReceiptId) || !Hex(receipt.KeyFingerprint) || !Hex(receipt.SubjectSha256)
            || !Hex(receipt.ProfileSha256) || !Hex(receipt.WorkloadSha256) || !Hex(receipt.TargetSha256)
            || receipt.SubjectLength <= 0 || receipt.SubjectLength != subjectBytes.LongLength
            || !string.Equals(receipt.SubjectSha256, Convert.ToHexStringLower(SHA256.HashData(subjectBytes)), StringComparison.Ordinal)
            || receipt.Issuer != enrollment.Issuer
            || receipt.KeyFingerprint != enrollment.ReceiptKeyFingerprint || receipt.Audience != enrollment.Audience
            || !((receipt.Kind, receipt.Action) is ("producer-execution", "capture") or ("grant", "grant-session")
                or ("target", "observe-target") or ("custody", "retain"))
            || !ValidPrincipal(receipt.Principal)
            || receipt.SubjectRef != "sha256:" + receipt.SubjectSha256 || string.IsNullOrWhiteSpace(receipt.TenantId)
            || string.IsNullOrWhiteSpace(receipt.ClusterId) || string.IsNullOrWhiteSpace(receipt.NamespaceUid)
            || string.IsNullOrWhiteSpace(receipt.SessionId) || string.IsNullOrWhiteSpace(receipt.SourceRevision)
            || string.IsNullOrWhiteSpace(receipt.RegistryRevision) || string.IsNullOrWhiteSpace(receipt.PolicyRevision)
            || string.IsNullOrWhiteSpace(receipt.GrantId) || string.IsNullOrWhiteSpace(receipt.Decision)
            || !P1ReceiptWireV1.Encode(expected).AsSpan().SequenceEqual(P1ReceiptWireV1.Encode(receipt)))
        {
            return false;
        }

        if (!ValidOrigin(enrollment.RetrievalOrigin))
        {
            return false;
        }

        return retrievalUri == enrollment.RetrievalOrigin + "/v1/receipts/" + receipt.ReceiptId
            && enrollment.EffectiveAtUtc.Offset == TimeSpan.Zero && enrollment.ExpiresAtUtc.Offset == TimeSpan.Zero
            && enrollment.EffectiveAtUtc <= receipt.IssuedAtUtc && enrollment.EffectiveAtUtc <= now
            && now < enrollment.ExpiresAtUtc && receipt.ExpiresAtUtc <= enrollment.ExpiresAtUtc
            && receipt.IssuedAtUtc <= now && now < receipt.ExpiresAtUtc
            && receipt.ExpiresAtUtc - receipt.IssuedAtUtc > TimeSpan.Zero
            && receipt.ExpiresAtUtc - receipt.IssuedAtUtc <= TimeSpan.FromDays(7);
    }

    private static bool StatusValid(P1StatusClaims status, P1ReceiptClaims receipt, P1ReceiptEnrollment enrollment,
        string? statusUri,
        string nonce, DateTimeOffset now)
        => ValidOrigin(enrollment.StatusOrigin)
            && statusUri == enrollment.StatusOrigin + "/v1/status/" + receipt.ReceiptId + "?nonce=" + nonce
            && status.Issuer == enrollment.Issuer && status.TrustRevision == enrollment.TrustRevision
            && status.ReceiptId == receipt.ReceiptId && status.KeyFingerprint == receipt.KeyFingerprint
            && status.GrantId == receipt.GrantId && status.SessionId == receipt.SessionId
            && status.PolicyRevision == receipt.PolicyRevision
            && status.Nonce == nonce && status.ReceiptState == "active" && status.KeyState == "active"
            && status.GrantState == "active" && status.PolicyState == "active" && status.SessionState == "active"
            && enrollment.EffectiveAtUtc <= status.ObservedAtUtc && status.ExpiresAtUtc <= enrollment.ExpiresAtUtc
            && status.ObservedAtUtc <= now && now < status.ExpiresAtUtc
            && now - status.ObservedAtUtc <= TimeSpan.FromSeconds(300)
            && status.ExpiresAtUtc - status.ObservedAtUtc > TimeSpan.Zero
            && status.ExpiresAtUtc - status.ObservedAtUtc <= TimeSpan.FromSeconds(300);

    private static bool VerifySignature(P1SignedDocument document, byte[] spki, string fingerprint)
    {
        if (spki is not { Length: > 0 and <= 512 } || document.Signature.Length != 64
            || !Hex(fingerprint) || !string.Equals(Convert.ToHexStringLower(SHA256.HashData(spki)), fingerprint, StringComparison.Ordinal))
        {
            return false;
        }

        using ECDsa key = ECDsa.Create();
        key.ImportSubjectPublicKeyInfo(spki, out int read);
        return read == spki.Length && key.KeySize == 256 && key.ExportParameters(false).Curve.Oid.Value == P256CurveOid
            && key.VerifyData(document.Payload, document.Signature, HashAlgorithmName.SHA256,
                DSASignatureFormat.IeeeP1363FixedFieldConcatenation);
    }

    private static bool Hex(string? value)
        => value is { Length: 64 } && value.All(c => c is >= '0' and <= '9' or >= 'a' and <= 'f');

    private static bool ValidPrincipal(string? value)
        => value is not null
            && ((value.StartsWith(ActorPrincipalPrefix, StringComparison.Ordinal)
                    && IsCanonicalUlid(value.AsSpan(ActorPrincipalPrefix.Length)))
                || (value.StartsWith(WorkloadPrincipalPrefix, StringComparison.Ordinal)
                    && value.Length > WorkloadPrincipalPrefix.Length));

    private static bool IsCanonicalUlid(ReadOnlySpan<char> value)
    {
        if (value.Length != CanonicalUlidLength || value[0] is < '0' or > '7')
        {
            return false;
        }

        foreach (char character in value)
        {
            if (!CrockfordBase32Alphabet.Contains(character, StringComparison.Ordinal))
            {
                return false;
            }
        }

        return true;
    }

    private static bool ValidOrigin(string? value)
        => value is not null && Uri.TryCreate(value, UriKind.Absolute, out Uri? origin)
            && origin.Scheme == Uri.UriSchemeHttps && origin.AbsolutePath == "/"
            && string.IsNullOrEmpty(origin.UserInfo) && string.IsNullOrEmpty(origin.Query)
            && string.IsNullOrEmpty(origin.Fragment) && !value.EndsWith('/');
}
