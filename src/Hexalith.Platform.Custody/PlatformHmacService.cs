using System.Security.Cryptography;

namespace Hexalith.Platform.Custody;

/// <summary>Purpose-separated digests with exact recorded-version recomputation.</summary>
public sealed class PlatformHmacService(IPlatformHmacKeyProvider keys, IPlatformSigningProfileProvider profiles, TimeProvider clock)
{
    /// <summary>Computes a tenant-content or system-observation digest; retained versions ignore envelope overlap.</summary>
    public async Task<PlatformHmacResult> DigestAsync(PlatformHmacScope scope, IReadOnlyList<string?> components,
        string? recordedVersion = null, CancellationToken cancellationToken = default)
    {
        try
        {
            PlatformHmacResult result = await DigestCoreAsync(scope, components, recordedVersion, cancellationToken).ConfigureAwait(false);
            cancellationToken.ThrowIfCancellationRequested();
            return result;
        }
        catch (OperationCanceledException) when (cancellationToken.IsCancellationRequested)
        {
            throw;
        }
        catch (ArgumentException)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return new(CustodyStatus.Invalid);
        }
        catch (Exception)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return new(CustodyStatus.Unavailable);
        }
    }
    private async Task<PlatformHmacResult> DigestCoreAsync(PlatformHmacScope scope, IReadOnlyList<string?> components,
        string? recordedVersion = null, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(scope);
        ArgumentNullException.ThrowIfNull(components);
        cancellationToken.ThrowIfCancellationRequested();
        if (!scope.IsValid || scope.Purpose is not (PlatformHmacPurpose.ContentDigest or PlatformHmacPurpose.SecurityObservation) || recordedVersion is not null && string.IsNullOrWhiteSpace(recordedVersion))
        {
            return new(CustodyStatus.Invalid);
        }
        string?[] snapshot = components.ToArray();
        PlatformSigningProfile? profile = await PlatformKeyResolution.ProfileAsync(profiles, cancellationToken).ConfigureAwait(false);
        if (profile is null || !profile.IsValid(clock.GetUtcNow()))
        {
            return new(CustodyStatus.StaleProfile);
        }
        byte[] bytes;
        try
        {
            bytes = PlatformCanonicalBytes.Components(new[]
            {
                scope.Purpose.ToString(), scope.TenantId
            }
            .Concat(snapshot));
        }
        catch (ArgumentException)
        {
            return new(CustodyStatus.Invalid);
        }
        try
        {
            PlatformHmacKeyResolution first = await PlatformKeyResolution.ReadAsync(keys, scope, recordedVersion, cancellationToken).ConfigureAwait(false);
            using PlatformHmacKeySnapshot? key = first.Key;
            bool issue = recordedVersion is null;
            DateTimeOffset keyDecisionAt = clock.GetUtcNow();
            CustodyStatus status = PlatformKeyResolution.Check(first, scope, recordedVersion, keyDecisionAt, issue);
            if (status != CustodyStatus.Succeeded)
            {
                return new(status);
            }
            byte[] digest = key!.ComputeTag(bytes, keyDecisionAt, issue);
            try
            {
                PlatformHmacKeyResolution fresh = await PlatformKeyResolution.ReadAsync(keys, scope, issue ? null : key.Metadata.Version, cancellationToken).ConfigureAwait(false);
                using PlatformHmacKeySnapshot? current = fresh.Key;
                keyDecisionAt = clock.GetUtcNow();
                status = PlatformKeyResolution.Check(fresh, scope, key.Metadata.Version, keyDecisionAt, issue);
                if (status != CustodyStatus.Succeeded)
                {
                    return new(status);
                }
                byte[] confirmation = current!.ComputeTag(bytes, keyDecisionAt, issue);
                try
                {
                    if (!CryptographicOperations.FixedTimeEquals(digest, confirmation))
                    {
                        return new(CustodyStatus.Unavailable);
                    }
                    cancellationToken.ThrowIfCancellationRequested();
                    if (await PlatformKeyResolution.ProfileAsync(profiles, cancellationToken).ConfigureAwait(false) != profile || !profile.IsValid(clock.GetUtcNow()))
                    {
                        return new(CustodyStatus.StaleProfile);
                    }
                    status = PlatformKeyResolution.Check(fresh, scope, key.Metadata.Version, clock.GetUtcNow(), issue);
                    if (status != CustodyStatus.Succeeded)
                    {
                        return new(status);
                    }
                    cancellationToken.ThrowIfCancellationRequested();
                    if (!current.Confirms(key, clock.GetUtcNow())) { return new(CustodyStatus.Unavailable); }
                    return new(CustodyStatus.Succeeded, key.Metadata.Version, Convert.ToHexStringLower(digest));
                }
                finally
                {
                    CryptographicOperations.ZeroMemory(confirmation);
                }
            }
            finally
            {
                CryptographicOperations.ZeroMemory(digest);
            }
        }
        finally
        {
            CryptographicOperations.ZeroMemory(bytes);
        }
    }
}
