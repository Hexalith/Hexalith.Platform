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
        var (_, catalog, digest, _) = WorksRegistryActorHostTests.PrepareCatalog(work, revision);
        catalog.Idempotency.Count.ShouldBe(20);
        catalog.Idempotency.Select(entry => entry.CommandType).Order().ShouldBe(WorksCatalogDeclarations.CommandTypes.Select(t => t.Name).Order());
        typeof(RegistryChildCreationEvidenceAdapter).Assembly.Location.ShouldBe(
            Path.Combine(AppContext.BaseDirectory, "Hexalith.Works.Server.dll"));
        File.WriteAllText(Path.Combine(work, "digest"), digest);
        PlatformEventStoreExtensionBindings.WriteWorksRegistry(work, platform, string.Empty, revision, packageBinding: true);
    }
}
#endif
