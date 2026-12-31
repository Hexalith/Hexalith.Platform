using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.Contracts.Streams;

namespace Hexalith.Platform.Identity;

/// <summary>One target permission and the independently mapped subject and membership it depends on.</summary>
/// <param name="Scope">Exact authorized request before signing.</param>
/// <param name="Principal">Authenticated subject or dedicated workload.</param>
/// <param name="Issuer">Trusted issuer for a human only.</param>
/// <param name="Actor">Mapped stable actor for a human only.</param>
/// <param name="BindingVersion">Mapped binding version, zero for candidate selection.</param>
/// <param name="Revision">Monotone mapping and permission generation, including alias changes.</param>
/// <param name="Membership">Fresh native tenant proof for this principal.</param>
/// <param name="ExpiresAt">Earliest exclusive authority expiry.</param>
public sealed record CurrentReaderGrant(IdentityAdmissionScope Scope, string Principal, string? Issuer,
    string? Actor, long BindingVersion, long Revision, NativeSourceObservation Membership, DateTimeOffset ExpiresAt);
