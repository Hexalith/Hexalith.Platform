using Dapr.Client;

using Hexalith.Platform.Custody;

using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;

namespace Hexalith.Platform.Secrets.Runtime;

/// <summary>Independently enrolled workload, policy and lease references. Contains no bearer.</summary>
public sealed record OperationalWorkload(string Identity, string Policy, string Lease);

/// <summary>Explicit Dapr enrollments for a single host. The metadata identity has no data permission.</summary>
public sealed record OperationalSecretsOptions(DaprPlatformHmacOptions Hmac, string Host, string AccessAuthority,
    OperationalWorkload Data, OperationalWorkload Metadata)
{
    internal bool IsValid(DateTimeOffset now)
        => Hmac is not null && Hmac.IsValid(now) && Hmac.ExpectedProfile.NotBefore.Offset == TimeSpan.Zero
            && Hmac.ExpectedProfile.ValidUntil.Offset == TimeSpan.Zero
            && SecretsProvisioning.IsDaprApplicationId(Hmac.ProfileReference)
            && SecretsProvisioning.IsDaprApplicationId(Hmac.AuthorityReference)
            && SecretsProvisioning.IsDaprApplicationId(AccessAuthority) && AccessAuthority != Hmac.AuthorityReference
            && Data is not null && Metadata is not null && Data.Identity == Hmac.CredentialReference
            && Data.Identity != Metadata.Identity && Data.Policy != Metadata.Policy && Data.Lease != Metadata.Lease
            && new[] { Host, Data.Identity, Data.Policy, Data.Lease, Metadata.Identity, Metadata.Policy, Metadata.Lease }
                .All(SecretsProvisioning.IsReference);
}

/// <summary>Authenticated invocation context supplied outside the operation arguments.</summary>
public sealed record OperationalCaller(string Host, string Subject, string Tenant, string Operation, string Revision)
{
    /// <inheritdoc/>
    public override string ToString() => nameof(OperationalCaller);
}

/// <summary>Reads the current authenticated invocation. Never populate this from a claimed target or handle.</summary>
public interface IOperationalCallerSource
{
    /// <summary>Returns null when the scoped caller is absent, expired or no longer current.</summary>
    OperationalCaller? Current { get; }
}

/// <summary>Explicit scoped composition only. No host startup or readiness registration.</summary>
public static class OperationalSecrets
{
    /// <summary>Requires a trusted scoped caller source, authenticated Dapr invoker and Dapr secret-store client.</summary>
    public static IServiceCollection AddOperationalSecrets(this IServiceCollection services, OperationalSecretsOptions options)
    {
        ArgumentNullException.ThrowIfNull(options);
        services.AddPlatformCustody();
        services.AddSingleton(options);
        services.AddScoped<OperationalAuthority>();
        services.Replace(ServiceDescriptor.Scoped<IPlatformSigningProfileProvider>(sp =>
            new DaprPlatformSigningProfileProvider(options.Hmac, sp.GetRequiredService<OperationalAuthority>(), sp.GetRequiredService<TimeProvider>())));
        services.Replace(ServiceDescriptor.Scoped<IPlatformHmacKeyProvider>(sp =>
            new DaprPlatformHmacKeyProvider(sp.GetRequiredService<DaprClient>(), options.Hmac,
                sp.GetRequiredService<OperationalAuthority>(), sp.GetRequiredService<TimeProvider>())));
        services.Replace(ServiceDescriptor.Scoped<TrustedEnvelopeAuthenticator, TrustedEnvelopeAuthenticator>());
        services.Replace(ServiceDescriptor.Scoped<PlatformHmacService, PlatformHmacService>());
        services.Replace(ServiceDescriptor.Scoped<ReleaseManifestHmacVerifier, ReleaseManifestHmacVerifier>());
        services.AddScoped(sp => new OperationalProviderLookup(sp.GetRequiredService<DaprClient>(), options,
            sp.GetRequiredService<OperationalAuthority>(), sp.GetRequiredService<TimeProvider>()));
        return services;
    }
}
