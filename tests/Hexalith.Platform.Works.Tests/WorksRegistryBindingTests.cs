#if HEXALITH_WORKS_REGISTRY
namespace Hexalith.Platform.Works.Tests;

using Hexalith.Platform.Composition;
using Hexalith.Works.Routing;
using Hexalith.Works.Server.Aggregates;
using Shouldly;

/// <summary>Exports the real writer's declaration inventory without starting a host.</summary>
public sealed class WorksRegistryBindingTests
{
    [Fact]
    public void ExportOwnerCatalogAndLauncherBinding()
    {
        string work = Environment.GetEnvironmentVariable("WORKS_REGISTRY_REHEARSAL").ShouldNotBeNull();
        string platform = Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_ROOT").ShouldNotBeNull();
        string revision = Environment.GetEnvironmentVariable("WorksRegistryOwnerRevision").ShouldNotBeNull();
        var (environment, catalog, digest, _) = WorksRegistryActorHostTests.PrepareCatalog(work, revision);
        catalog.Idempotency.Count.ShouldBe(20);
        catalog.Idempotency.Select(entry => entry.CommandType).Order().ShouldBe(WorksCatalogDeclarations.CommandTypes.Select(t => t.Name).Order());
        typeof(RegistryChildCreationEvidenceAdapter).Assembly.Location.ShouldBe(
            Path.Combine(AppContext.BaseDirectory, "Hexalith.Works.Server.dll"));
        File.WriteAllText(Path.Combine(work, "digest"), digest);
        File.WriteAllBytes(Path.Combine(work, "bootstrap.json"), System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(environment));
        File.WriteAllBytes(Path.Combine(work, "writer-build.json"), System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(
            PlatformEventStoreExtensionBindings.RegistryWriterBuild(platform)));
        foreach (bool launcher in new[] { false, true })
        {
            var settings = PlatformEventStoreExtensionBindings.RegistryPackageBuild(work, platform, revision, launcher);
            File.WriteAllBytes(Path.Combine(work, launcher ? "launcher-build.json" : "prebuild-build.json"),
                System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(settings));
        }
    }
}
#endif
