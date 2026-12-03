namespace Hexalith.Platform.Agents.Host;

using System.Security.Cryptography;
using Dapr.Client;
using Hexalith.Platform.Custody;
using Hexalith.Platform.Protection;
using Hexalith.Platform.Secrets.Runtime;

/// <summary>Consumes explicitly installed owner references without inferring register acceptance.</summary>
internal sealed record PlatformAgentsOwningProcessBootstrap(
    AgentsOwningProcessInstallation Installation,
    IndependentDaprAuthorityBinding GuardAuthority)
{
    private const int MaximumDrainIntervalSeconds = (int)((uint.MaxValue - 1L) / 1000);

    internal static PlatformAgentsOwningProcessBootstrap? Load(IConfiguration configuration)
    {
        IConfigurationSection settings = configuration.GetSection("Agents:OwningProcess");
        if (!settings.Exists())
        {
            return null;
        }

        try
        {
            SecretsRuntimeConfiguration runtime = SecretsRuntimeConfiguration.Load(Absolute(settings, "RuntimeReferenceFile"))
                ?? throw Missing("RuntimeReferenceFile");
            string tenant = Required(settings, "ProtectionTarget:TenantId");
            IndependentDaprAuthorityBinding guard = Authority("GuardAuthority");
            if (!string.Equals(guard.AppId, runtime.CompromiseGuardMirrorReference, StringComparison.Ordinal))
            {
                throw Missing("GuardAuthority");
            }

            if (!int.TryParse(settings["DrainIntervalSeconds"], System.Globalization.CultureInfo.InvariantCulture, out int interval)
                || interval is < 1 or > MaximumDrainIntervalSeconds)
            {
                throw Missing("DrainIntervalSeconds");
            }

            if (!int.TryParse(settings["DrainMaximumCount"], System.Globalization.CultureInfo.InvariantCulture, out int count) || count is < 1 or > 10000)
            {
                throw Missing("DrainMaximumCount");
            }

            var installation = new AgentsOwningProcessInstallation(
                Authority("SpoolAuthority"), Authority("Recorder"), Authority("ReplayAuthority"), runtime,
                new(runtime.Issuer ?? throw Missing("RuntimeIssuer"), runtime.Audience ?? throw Missing("RuntimeAudience"), tenant),
                Authority("ProtectionEngine"), Authority("ProtectionObserver"),
                new Fr34ProtectionTarget(Required(settings, "ProtectionTarget:EngineId"), Required(settings, "ProtectionTarget:EngineVersion"),
                    Required(settings, "ProtectionTarget:CustodyTargetId"), tenant),
                TimeSpan.FromSeconds(interval), count);
            return new(installation, guard);
        }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException or OperationCanceledException or ArgumentException or CryptographicException)
        {
            throw Missing("ValidInstalledReferences");
        }

        IndependentDaprAuthorityBinding Authority(string name)
        {
            IConfigurationSection role = settings.GetSection(name);
            string pem = BoundedRegularFile.UseUtf8Async(Absolute(role, "PublicAnchorFile"), 4096, static content =>
            {
                using ECDsa key = ECDsa.Create();
                if (!content.AsSpan().Trim().StartsWith("-----BEGIN PUBLIC KEY-----", StringComparison.Ordinal))
                {
                    throw Missing("PublicAnchorFile");
                }

                key.ImportFromPem(content);
                if (key.ExportParameters(false).Curve.Oid.Value != "1.2.840.10045.3.1.7")
                {
                    throw Missing("PublicAnchorFile");
                }

                return key.ExportSubjectPublicKeyInfoPem();
            }).GetAwaiter().GetResult();
            return new(Required(role, "AppId"), "file:" + Absolute(role, "CredentialFile"), pem,
                Required(role, "EnrollmentId"), Required(role, "Scope"), Required(role, "TrustRevision"));
        }
    }

    internal void Configure(WebApplicationBuilder builder, DaprClient dapr)
    {
        if (Installation.Secrets.ExpectedProfile?.IsValid(TimeProvider.System.GetUtcNow()) != true)
        {
            throw Missing("CurrentHmacProfile");
        }

        if (!DaprSecretsInvoker.IsMountedCredentialReadableAsync(GuardAuthority.CredentialReference).GetAwaiter().GetResult())
        {
            throw Missing("GuardAuthorityCredential");
        }

        if (Installation.Secrets.CompromiseSubscriberCredentialReference is not { } subscriber
            || !DaprSecretsInvoker.IsMountedCredentialReadableAsync(subscriber).GetAwaiter().GetResult())
        {
            throw Missing("CompromiseSubscriberCredential");
        }

        var transport = new DaprSecretsInvoker(dapr);
        string? missing = builder.Services.AddExplicitHmac(Installation.Secrets, transport);
        if (missing is not null)
        {
            throw Missing(missing);
        }

        var tenantAuthorities = new Dictionary<string, IndependentDaprAuthority>(StringComparer.Ordinal)
        {
            [Installation.CompromiseSubscription.TenantId] = new(transport, GuardAuthority, TimeProvider.System),
        };
        builder.AddPlatformAgentsHost(owningProcessInstallation: Installation, owningProcessDaprClient: dapr,
            installedPrivateGuard: new DaprErasureRootGovernanceGuard(new ErasureRootTenantAuthority(tenantAuthorities)));
    }

    private static string Required(IConfiguration configuration, string name)
        => configuration[name] is { Length: > 0 } value && !string.IsNullOrWhiteSpace(value) ? value : throw Missing(name);

    private static string Absolute(IConfiguration configuration, string name)
    {
        string value = Required(configuration, name);
        return Path.IsPathFullyQualified(value) ? value : throw Missing(name);
    }

    private static InvalidOperationException Missing(string field)
        => new("DependencyNotAvailable: EXT-HOST-1 owning-process " + field + ".");
}
