using System.Security.Claims;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.Contracts.Streams;

namespace Hexalith.Platform.Identity;

/// <summary>Independent operator mapping and operation permissions. No installed implementation.</summary>
public interface ICurrentBindingAuthority
{
    /// <summary>Authenticate the human separately, map its subject to the proven stable operator,
    /// require the exact writer operation and any additional cleanup permission, then obtain fresh
    /// tenant-owner and global-administrator observations with the earliest exclusive deadline.</summary>
    Task<(NativeSourceObservation Tenant, NativeSourceObservation Administrators, DateTimeOffset ExpiresAt)?>
        ObserveAsync(ClaimsPrincipal human, string writer, string operatorId, IdentityAdmissionScope scope,
            bool cleanup, DateTimeOffset started, CancellationToken cancellationToken);
}
