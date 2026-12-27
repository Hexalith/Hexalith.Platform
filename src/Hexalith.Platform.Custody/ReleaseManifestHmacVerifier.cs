using System.Security.Cryptography;

namespace Hexalith.Platform.Custody;

/// <summary>Authenticates SoloOperatorV1 manifest bytes only. Decision and readiness policy belong to the consumer.</summary>
public sealed class ReleaseManifestHmacVerifier(IPlatformHmacKeyProvider keys, IPlatformSigningProfileProvider profiles, TimeProvider clock)
{
    private static readonly PlatformHmacScope Scope = new("system", PlatformHmacPurpose.ReleaseManifest);

    /// <summary>Checks a UTF-8 manifest with a full hexadecimal HMAC-SHA-256 tag against fresh, exact-version authority.</summary>
    public async Task<CustodyStatus> VerifyAsync(ReadOnlyMemory<byte> manifest, CancellationToken cancellationToken = default)
    {
        byte[] body = [], supplied = [], computed = [];
        try
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (!ReleaseManifestCodec.TryRead(manifest.Span, out string version, out body, out supplied))
            {
                return CustodyStatus.Invalid;
            }

            PlatformSigningProfile? profile = await PlatformKeyResolution.ProfileAsync(profiles, cancellationToken).ConfigureAwait(false);
            if (profile is null || !profile.IsValid(clock.GetUtcNow()))
            {
                return CustodyStatus.StaleProfile;
            }

            PlatformHmacKeyResolution first = await PlatformKeyResolution.ReadAsync(keys, Scope, version, cancellationToken).ConfigureAwait(false);
            using PlatformHmacKeySnapshot? key = first.Key;
            DateTimeOffset now = clock.GetUtcNow();
            CustodyStatus status = PlatformKeyResolution.Check(first, Scope, version, now, issue: false);
            if (status != CustodyStatus.Succeeded) { return status; }

            computed = key!.ComputeTag(body, now, issue: false);
            if (!CryptographicOperations.FixedTimeEquals(computed, supplied))
            {
                return CustodyStatus.InvalidTag;
            }

            PlatformHmacKeyResolution fresh = await PlatformKeyResolution.ReadAsync(keys, Scope, version, cancellationToken).ConfigureAwait(false);
            using PlatformHmacKeySnapshot? current = fresh.Key;
            status = PlatformKeyResolution.Check(fresh, Scope, version, clock.GetUtcNow(), issue: false);
            if (status != CustodyStatus.Succeeded) { return status; }
            if (ReferenceEquals(key, current) || current!.Metadata != key.Metadata || !key.HasSameMaterial(current))
            {
                return CustodyStatus.Unavailable;
            }

            PlatformSigningProfile? selected = await PlatformKeyResolution.ProfileAsync(profiles, cancellationToken).ConfigureAwait(false);
            DateTimeOffset decidedAt = clock.GetUtcNow();
            cancellationToken.ThrowIfCancellationRequested();
            if (selected != profile || !profile.IsValid(decidedAt)) { return CustodyStatus.StaleProfile; }
            if (!current.Confirms(key, decidedAt)) { return CustodyStatus.Unavailable; }
            return PlatformKeyResolution.Check(fresh, Scope, version, decidedAt, issue: false);
        }
        catch (Exception)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return CustodyStatus.Unavailable;
        }
        finally
        {
            CryptographicOperations.ZeroMemory(body);
            CryptographicOperations.ZeroMemory(supplied);
            CryptographicOperations.ZeroMemory(computed);
        }
    }
}
