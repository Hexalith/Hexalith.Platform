#if HEXALITH_WORKS_REGISTRY
using System.Reflection;
using System.Text.Json;

using Hexalith.EventStore.Contracts.Effects;
using Hexalith.EventStore.Server.Commands;
using Hexalith.Platform.Works.Runtime;
using Hexalith.Works.Server.Aggregates;

using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;

internal static class WorksRegistryActorServices
{
    internal static void Register(WebApplicationBuilder builder, bool enabled)
    {
        IConfiguration configuration = builder.Configuration;
        string? revision = typeof(WorksRegistryActorServices).Assembly
            .GetCustomAttributes<AssemblyMetadataAttribute>().SingleOrDefault(a => a.Key == "WorksRegistryOwnerRevision")?.Value;
        string? ownerVersion = typeof(RegistryChildCreationEvidenceAdapter).Assembly
            .GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion;
        if (!enabled || !builder.Environment.IsDevelopment()
            || revision is not { Length: 40 }
            || ownerVersion?.EndsWith("+" + revision, StringComparison.Ordinal) != true
            || configuration["Platform:Works:RegistryOwnerRevision"] != revision
            || string.IsNullOrEmpty(configuration["EventStore:RouteCatalog:DevelopmentBootstrap:CatalogPath"])
            || configuration["Platform:Works:RegistryAuditDirectory"] is not { Length: > 0 } directory
            || !Path.IsPathFullyQualified(directory) || !Directory.Exists(directory)
            || new DirectoryInfo(directory).LinkTarget is not null
            || !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("ASPNETCORE_HOSTINGSTARTUPASSEMBLIES"))
            || !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("DOTNET_STARTUP_HOOKS")))
            throw new InvalidOperationException("DependencyNotAvailable: confirmed Works Registry Development owner, catalog and audit.");

        // AddEventStore installs JWT delegation. Keep the SDK gateway's declared intent registry
        // and the actor's receipt-first fence unchanged.
        builder.Services.AddEventStoreTrustedEffectRetention();
        builder.Services.AddSingleton<ITrustedEffectSourceFloorProvider, ActorTrustedEffectSourceFloorProvider>();
        builder.Services.AddSingleton<ITrustedEffectJointRetentionPolicy, ActorTrustedEffectJointRetentionPolicy>();
        builder.Services.AddSingleton<ITrustedEffectAuditSink>(new DevelopmentAudit(directory));
        builder.Services.AddSingleton<IRegistryChildCreationEvidenceAdapter, RegistryChildCreationEvidenceAdapter>();
    }

    internal static void Verify(IServiceProvider services)
    {
        using IServiceScope scope = services.CreateScope();
        IServiceProvider provider = scope.ServiceProvider;
        if (provider.GetServices<IRegistryChildCreationEvidenceAdapter>().Single() is not RegistryChildCreationEvidenceAdapter
            || provider.GetServices<ITrustedEffectSourceFloorProvider>().Single() is not ActorTrustedEffectSourceFloorProvider
            || provider.GetServices<ITrustedEffectJointRetentionPolicy>().Single() is not ActorTrustedEffectJointRetentionPolicy
            || provider.GetServices<ITrustedEffectRetentionGate>().Single() is not TrustedEffectRetentionGate
            || provider.GetServices<ITrustedEffectAuditSink>().Single() is not DevelopmentAudit
            || provider.GetServices<ITrustedEffectCommandAuthority>().Single() is not ConfiguredTrustedEffectCommandAuthority
            || !provider.GetRequiredService<IOptions<TrustedEffectAuthorityOptions>>().Value.Rules.SequenceEqual(
                WorksTrustedEffectPolicy.Rules.Select(rule =>
                    new TrustedEffectAuthorityRule(rule.Workload, rule.Purpose, rule.TargetDomain, rule.CommandType))))
            throw new InvalidOperationException("Works Registry actor host policy differs from the composed policy.");
        _ = provider.GetServices<IIdempotencyIntentAdapterRegistry>().Single();
        _ = provider.GetServices<ITrustedEffectDelegationVerifier>().Single();
    }

    // One exclusive append per audit entry, flushed before admission can mutate actor state.
    // The preview owns and cleans this private directory after the entire fleet stops.
    private sealed class DevelopmentAudit(string directory) : ITrustedEffectAuditSink
    {
        private readonly object _gate = new();

        public Task AppendAsync(TrustedEffectAuditRecord record, CancellationToken cancellationToken = default)
        {
            lock (_gate)
            {
                cancellationToken.ThrowIfCancellationRequested();
                using var stream = new FileStream(Path.Combine(directory, "trusted-effects.jsonl"),
                    FileMode.Append, FileAccess.Write, FileShare.Read);
                JsonSerializer.Serialize(stream, record);
                stream.WriteByte((byte)'\n');
                stream.Flush(flushToDisk: true);
            }
            return Task.CompletedTask;
        }
    }
}
#endif
