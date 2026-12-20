namespace Hexalith.Platform.Identity;

using Microsoft.IdentityModel.Tokens;

/// <summary>
/// Read-only view of one protected operator decision and ready realm. Implementations must obtain
/// this immutable selection independently of browser input, bearer claims and application settings.
/// </summary>
public interface IWorksRegistryAuthority
{
    /// <summary>Unique decision for this ordinary human and grant matrix.</summary>
    Guid EnrollmentId { get; }

    /// <summary>Unique identity of the current ready realm, even when reusing the issuer URL.</summary>
    Guid RealmInstance { get; }

    /// <summary>Approved ordinary subject.</summary>
    string Subject { get; }

    /// <summary>Single disposable tenant.</summary>
    string Tenant { get; }

    /// <summary>Exact local realm issuer.</summary>
    string Issuer { get; }

    /// <summary>Exact HTTPS callback approved for this client.</summary>
    string RedirectUri { get; }

    /// <summary>Approved HTTPS origin for all server-side requests.</summary>
    Uri GatewayOrigin { get; }

    /// <summary>Approval expiry.</summary>
    DateTimeOffset ExpiresAt { get; }

    /// <summary>Approved upper limit for access lifetime.</summary>
    TimeSpan MaximumAccessLifetime { get; }

    /// <summary>Public verification key pinned to this realm.</summary>
    SecurityKey VerificationKey { get; }

    /// <summary>Independently approved stream addresses.</summary>
    IReadOnlyCollection<(string Domain, string Aggregate)> Streams { get; }

    /// <summary>
    /// Confirm readiness, ordinary enrollment, current grants and revocation for this exact decision.
    /// For a token ID also confirm its active, direct human session. Missing evidence must deny.
    /// </summary>
    Task<bool> IsCurrentAsync(Guid enrollmentId, Guid realmInstance, string? tokenId, CancellationToken cancellation);
}
