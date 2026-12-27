using System.Security.Cryptography;

namespace Hexalith.Platform.Custody;


/// <summary>Owns a short-lived key copy which cannot be exported or serialized.</summary>
public sealed class PlatformHmacKeySnapshot : IDisposable
{
    private readonly byte[] _key;
    private bool _disposed;

    /// <summary>Copies provider material; the provider must clear its input after construction.</summary>
    public PlatformHmacKeySnapshot(PlatformHmacScope scope, PlatformHmacKeyMetadata metadata,
        ReadOnlySpan<byte> key)
    {
        ArgumentNullException.ThrowIfNull(scope);
        ArgumentNullException.ThrowIfNull(metadata);
        if (!scope.IsValid || !metadata.IsValid || key.Length < 32)
        {
            throw new ArgumentException("Custody key snapshot is invalid.");
        }

        Scope = scope;
        Metadata = metadata;
        _key = key.ToArray();
    }

    /// <summary>Gets the exact scope authenticated by the provider.</summary>
    public PlatformHmacScope Scope { get; }

    /// <summary>Gets content-free lifecycle facts.</summary>
    public PlatformHmacKeyMetadata Metadata { get; }

    /// <summary>Gets whether this owned capability has been cleared.</summary>
    public bool IsDisposed => _disposed;

    internal DaprKeyAuthorization? Authorization { get; init; }
    internal DateTimeOffset ValidUntil { get; init; }

    internal bool IsCurrent(DateTimeOffset now)
        => Authorization is null || (now < ValidUntil && Authorization.IsCurrent());

    internal bool Confirms(PlatformHmacKeySnapshot first, DateTimeOffset now)
        => Authorization == first.Authorization && first.IsCurrent(now) && IsCurrent(now)
            && (Authorization is null || Metadata == first.Metadata);

    // Equal HMACs alone cannot detect a change to an equivalent zero-padded key.
    internal bool HasSameMaterial(PlatformHmacKeySnapshot other)
        => !_disposed && !other._disposed && CryptographicOperations.FixedTimeEquals(_key, other._key);

    /// <summary>Computes a tag for the specified operation and lifecycle decision instant.</summary>
    internal byte[] ComputeTag(ReadOnlySpan<byte> canonicalBytes, DateTimeOffset evaluatedAt,
        bool issue, TimeSpan? overlap = null)
    {
        ObjectDisposedException.ThrowIf(_disposed, this);
        if (PlatformKeyResolution.CheckLifecycle(Metadata, evaluatedAt, issue, overlap) != CustodyStatus.Succeeded)
        {
            throw new InvalidOperationException("The custody key is not valid for tag computation.");
        }

        return HMACSHA256.HashData(_key, canonicalBytes);
    }

    /// <inheritdoc/>
    public void Dispose()
    {
        if (!_disposed)
        {
            CryptographicOperations.ZeroMemory(_key);
            _disposed = true;
        }

        GC.SuppressFinalize(this);
    }

    /// <inheritdoc/>
    public override string ToString() => "PlatformHmacKeySnapshot";
}
