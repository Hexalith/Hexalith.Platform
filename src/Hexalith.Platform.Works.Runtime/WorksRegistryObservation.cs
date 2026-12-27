namespace Hexalith.Platform.Works.Runtime;

using System.Security.Cryptography;
using System.Text.Json;

using Microsoft.Extensions.Configuration;

/// <summary>Records the actual Development Registry child process and a bounded allowlist of public settings.</summary>
public static class WorksRegistryObservation
{
    /// <summary>Records startup in the private, disposable Platform workspace. Each resource may start once.</summary>
    public static void Record(string resource, string directory, string tenant, IConfiguration configuration,
        IReadOnlyDictionary<string, string>? assemblies = null)
    {
        ArgumentNullException.ThrowIfNull(configuration);
        if (resource is not ("works" or "eventstore") || !WorksWorkTreePolicy.IsValidTenantId(tenant)
            || !Path.IsPathFullyQualified(directory) || new DirectoryInfo(directory).LinkTarget is not null)
            throw new InvalidOperationException("The Registry observation must belong to this Development run.");

        string startup = Environment.GetEnvironmentVariable("ASPNETCORE_HOSTINGSTARTUPASSEMBLIES") ?? "";
        string expected = resource == "works" ? typeof(WorksRegistryObservation).Assembly.GetName().Name! : "";
        if (startup != expected || !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("DOTNET_STARTUP_HOOKS"))
            || AppDomain.CurrentDomain.GetAssemblies().Any(assembly => assembly.GetName().Name == "Hexalith.Works.IntegrationTests"))
            throw new InvalidOperationException("The Registry deployment contains a foreign startup.");

        string catalog = configuration["EventStore:RouteCatalog:DevelopmentBootstrap:CatalogPath"]
            ?? throw new InvalidOperationException("Missing Registry catalog.");
        string catalogSha256 = Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(catalog)));
        WorksWorkTreeTenantPolicy? policy = null;
        int? maxDepth = null;
        if (resource == "works")
        {
            WorksWorkTreePolicy tree = WorksWorkTreePolicy.FromConfiguration(configuration, WorksWorkTreePolicy.RuntimeConfigurationSection);
            if (tree.Tenants.Count != 1 || !tree.Tenants.TryGetValue(tenant, out policy))
                throw new InvalidOperationException("Registry writer requires exactly one enrolled tenant.");
            maxDepth = policy.MaxDepth ?? tree.DefaultMaxDepthLimit;
        }

        string location = typeof(WorksRegistryObservation).Assembly.Location;
        var settings = new Dictionary<string, string?>(StringComparer.Ordinal);
        foreach (string key in new[]
        {
            "DOTNET_ENVIRONMENT", "DOTNET_ROLL_FORWARD", "Works__Recovery__UseSdkRuntime", "Works__Projection__UseSdkDelivery",
            "EventStore__RateLimiting__PermitLimit", "EventStore__RateLimiting__ConsumerPermitLimit",
            "EventStore__RateLimiting__TenantPermitLimits__anonymous", "EventStore__RateLimiting__ConsumerPermitLimits__anonymous",
            "Authentication__Workload__AllowedCallers__0", "Authentication__Workload__AllowedCallers__1",
        })
        {
            if (Environment.GetEnvironmentVariable(key) is { } value)
                settings.Add(key, value);
        }

        using var output = new FileStream(Path.Combine(directory, "registry-" + resource + ".json"),
            FileMode.CreateNew, FileAccess.Write, FileShare.None);
        JsonSerializer.Serialize(output, new
        {
            resource,
            tenant,
            catalogSha256,
            maxDepth,
            topologyQuota = policy?.TopologyQuota,
            pid = Environment.ProcessId,
            startup,
            location,
            sha256 = Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(location))),
            environment = settings,
            assemblies,
        });
    }
}
