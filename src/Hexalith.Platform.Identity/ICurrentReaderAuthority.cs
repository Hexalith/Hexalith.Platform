using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.Server.Identity;

namespace Hexalith.Platform.Identity;

/// <summary>Private authority port. No installed implementation.</summary>
public interface ICurrentReaderAuthority
{
    /// <summary>Require exact purpose and Party permission, map the verified issuer and subject independently
    /// of the request body and observe fresh Tenants membership for the authenticated principal.</summary>
    Task<CurrentReaderGrant?> ObserveAsync(string principal, string? issuer, IdentityAdmissionScope scope,
        DateTimeOffset started, DateTimeOffset expires, CancellationToken token);

    /// <summary>Compare all captured authorities including the exact native tenant proof, trust, permissions,
    /// alias generation and any observed registry entry under the shared invalidation fence.</summary>
    bool Current(CurrentReaderGrant grant, ActorRegistryEntry? actor);
}
