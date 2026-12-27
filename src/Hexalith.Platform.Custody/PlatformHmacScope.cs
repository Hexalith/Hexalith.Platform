namespace Hexalith.Platform.Custody;


/// <summary>An exact tenant and purpose, never inferred from an opaque key version.</summary>
/// <param name="TenantId">Security observations and release manifests require the reserved system tenant.</param>
/// <param name="Purpose">The independent key family.</param>
public sealed record PlatformHmacScope(string TenantId, PlatformHmacPurpose Purpose)
{
    /// <summary>Gets whether this exact scope is structurally permitted.</summary>
    public bool IsValid => !string.IsNullOrWhiteSpace(TenantId) && Enum.IsDefined(Purpose)
        && (Purpose is not (PlatformHmacPurpose.SecurityObservation or PlatformHmacPurpose.ReleaseManifest)
            || TenantId == "system");
}
