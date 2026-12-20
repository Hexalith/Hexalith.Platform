#if HEXALITH_WORKS_REGISTRY
namespace Hexalith.Platform.Works.Tests;

using System.Security.Cryptography;
using System.Text.Json;

using Hexalith.EventStore.Contracts.Effects;
using Hexalith.EventStore.Extensions;
using Hexalith.EventStore.Server.Commands;
using Hexalith.EventStore.Server.Configuration;
using Hexalith.EventStore.Server.Routing;
using Hexalith.Platform.Composition;
using Hexalith.Works.Routing;
using Hexalith.Works.Server.Aggregates;

using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Shouldly;

/// <summary>Builds the candidate's actual SDK catalog and services without starting listeners or dispatching.</summary>
public sealed class WorksRegistryStartupTests
{
    [Theory]
    [InlineData(1, 1)]
    [InlineData(0, 1)]
    [InlineData(2, 1)]
    [InlineData(1, 0)]
    [InlineData(1, 2)]
    public async Task ActorStartupRequiresOneOwnerAdapterAndOneDelegationVerifier(int adapterCount, int verifierCount)
    {
        string directory = Directory.CreateTempSubdirectory("registry-startup-").FullName;
        try
        {
            string revision = Environment.GetEnvironmentVariable("WorksRegistryOwnerRevision").ShouldNotBeNull();
            var (environment, catalog, _, _) = WorksRegistryActorHostTests.PrepareCatalog(directory, revision);
            catalog.Idempotency.Count.ShouldBeGreaterThan(0);
            var builder = WebApplication.CreateBuilder(new WebApplicationOptions { EnvironmentName = "Development" });
            foreach (var (key, value) in environment)
                builder.Configuration[key.Replace("__", ":", StringComparison.Ordinal)] = value;
            builder.Configuration["Platform:Works:DelegationDirectory"] = directory;
            builder.Configuration["Platform:Works:SyntheticTenantId"] = "sdk415-tree-startup";
            builder.Services.AddDaprClient();
            builder.Services.AddEventStore();
            builder.Services.AddEventStoreServer(builder.Configuration);
            builder.Services.AddEventStoreRunScopedCatalogGateway(builder.Configuration);
            // The prepared owner binaries have no joined UI binding. Explicit opt-in
            // must fail here before actor services are installed, even in Development.
            builder.Configuration["Platform:Works:RegistryUi:Enabled"] = "true";
            Should.Throw<InvalidOperationException>(() => WorksRegistryActorServices.Register(builder, true))
                .Message.ShouldBe("DependencyNotAvailable: Registry UI owner bindings.");
            builder.Configuration["Platform:Works:RegistryUi:Enabled"] = "false";
            WorksRegistryActorServices.Register(builder, true);
            if (adapterCount == 0) builder.Services.RemoveAll<IRegistryChildCreationEvidenceAdapter>();
            if (adapterCount == 2) builder.Services.AddSingleton<IRegistryChildCreationEvidenceAdapter, RegistryChildCreationEvidenceAdapter>();
            if (verifierCount == 0) builder.Services.RemoveAll<ITrustedEffectDelegationVerifier>();
            if (verifierCount == 2) builder.Services.Add(builder.Services.Single(d => d.ServiceType == typeof(ITrustedEffectDelegationVerifier)));
            await using var app = builder.Build();
            string path = Path.Combine(directory, "registry-eventstore.json");
            if (adapterCount == 1 && verifierCount == 1)
            {
                WorksRegistryActorServices.Verify(app.Services);
                using var observed = JsonDocument.Parse(File.ReadAllBytes(path));
                observed.RootElement.GetProperty("catalogSha256").GetString().ShouldBe(
                    Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(Path.Combine(directory, "catalog.json")))));
            }
            else
            {
                var refusal = Should.Throw<InvalidOperationException>(() => WorksRegistryActorServices.Verify(app.Services));
                refusal.Message.ShouldBe(adapterCount != 1
                    ? "DependencyNotAvailable: Works Registry requires exactly one owner evidence adapter."
                    : "DependencyNotAvailable: Works delegation authority.");
                File.Exists(path).ShouldBeFalse();
            }
            File.Exists(Path.Combine(directory, "trusted-effects.jsonl")).ShouldBeFalse();
        }
        finally { Directory.Delete(directory, recursive: true); }
    }
}
#endif
