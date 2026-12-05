namespace Hexalith.Platform.Composition;

using System.Text.Json;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Hexalith.Platform.CatalogArtifacts;

/// <summary>Admits the verified Release files used by the bounded package-mode composition.</summary>
internal static class PlatformPreparedNativeBuild
{
    /// <summary>The distinct Projects suite allowed to use the prepared Development topology.</summary>
    internal static bool SelectsProjects(CompositionRunPlan? plan) =>
        plan is
        {
            PlatformActiveModule: "projects",
            SourceMapping: { Mode: WorkspaceMode.Package, ActiveModule: "Hexalith.Projects" },
            SelectedTest: { ModuleId: "projects", Name: "durable-story-7-1-package", Mode: "package", Executor: "mtp",
                Entry: "tests/Hexalith.Projects.Platform.IntegrationTests/Hexalith.Projects.Platform.IntegrationTests.csproj" } selected,
            SelectedTests: [var only],
            CandidatePolicy: null,
            QualificationOwners: null,
            QualificationOwnersBinding: null,
        }
        && selected == only;

    /// <summary>Resolves the package-compiled executable from the active Projects checkout only.</summary>
    internal static string ProjectsProject(PlatformCompositionOptions options)
    {
        if (!SelectsProjects(options.RunPlan)
            || options.Mapping.Entries.SingleOrDefault(entry => entry.Identity == "Hexalith.Projects") is not { Origin: "source", Path: { } path } owner
            || path != options.Mapping.Root)
            throw Refusal();
        string project = Path.Combine(path, PlatformServerBindings.ReferenceProjects["projects/domain"]);
        return (options.Mapping with { Entries = [owner], PlatformIdentity = null }).ContainsProject(project) ? project : throw Refusal();
    }

    /// <summary>Verifies the sealed owner role and its binding to the Projects executable project.</summary>
    internal static string ProjectsEntry(PlatformCompositionOptions options, PlatformServerBinding server)
    {
        const string dependency = "owner.projects";
        var plan = options.RunPlan!;
        string role = PreparedNativeBuild.CompositionRole(Profile(options), dependency);
        if (plan.PreparedNativeBuild?.Components.GetValueOrDefault(role) is not { Entry: "Hexalith.Projects.Server.dll" } component
            || component.Project != server.ProjectPath || component.Project != ProjectsProject(options))
            throw Refusal();
        return Entry(options, dependency);
    }

    /// <summary>Uses the integration closure whenever a batch includes the current owner profile.</summary>
    internal static string Profile(PlatformCompositionOptions options)
        => PlatformCurrentOwnerProof.SelectsIntegration(options) ? PlatformCurrentOwnerProof.Profile : options.RunPlan!.SelectedTest!.Name;

    /// <summary>Verifies a measured composition component in the owner-private inventory.</summary>
    internal static string Entry(PlatformCompositionOptions options, string dependency)
    {
        CompositionRunPlan plan = options.RunPlan ?? throw Refusal();
        PreparedNativeBuild build = plan.PreparedNativeBuild ?? throw Refusal();
        return build.VerifyEntry(plan.Workspace, PreparedNativeBuild.CompositionRole(Profile(options), dependency));
    }

    /// <summary>Checks the complete configured EventStore closure before building the resource graph.</summary>
    internal static string EventStoreEntry(PlatformCompositionOptions options, PlatformServerBinding gateway)
    {
        string entry = Entry(options, "owner.eventstore");
        string? project = Path.GetFileName(gateway.ProjectPath) == PackagedHostProject.ProjectFileName
            ? "Hexalith.Builds.Module.EventStoreHost" : Path.GetFileNameWithoutExtension(gateway.ProjectPath);
        if (Path.GetFileNameWithoutExtension(entry) != project
            || (SelectsProjects(options.RunPlan) && options.RunPlan!.PreparedNativeBuild!.Components[
                PreparedNativeBuild.CompositionRole(Profile(options), "owner.eventstore")].Project != gateway.ProjectPath))
            throw Refusal();

        string output = Path.GetDirectoryName(entry)!;
        OwnerPackageLock owners = PlatformPackageCatalogQualification.RequireLockedPackages(options);
        using JsonDocument graph = JsonDocument.Parse(File.ReadAllBytes(Path.ChangeExtension(entry, ".deps.json")));
        IReadOnlyDictionary<string, OwnerPackageAsset> assets = OwnerPackageLock.ReadAssets(graph.RootElement);
        IReadOnlyList<OwnerPackageIdentity> checkedPackages = owners.VerifyDirectory(graph.RootElement,
            [Path.Combine(output, "packages")], output, new HashSet<string>(StringComparer.Ordinal));
        string version = PlatformServerBindings.Version(options, "eventstore", "prepared owner");
        string[] required = gateway.EventStoreHost is null
            ? ["Hexalith.EventStore.Server", "Hexalith.EventStore.ServiceDefaults", "Hexalith.EventStore.Contracts", "Hexalith.EventStore.Gateway"]
            : ["Hexalith.EventStore.Server", "Hexalith.EventStore.ServiceDefaults", "Hexalith.EventStore.Contracts"];
        foreach (string package in required)
            if (!checkedPackages.Any(identity => identity.Assembly == package && identity.PackageId == package && identity.Version == version))
                throw Refusal();
        foreach (PlatformEventStoreExtensionBinding extension in gateway.EventStoreHost?.Extensions ?? [])
            if (!assets.Values.Any(asset => asset.PackageId == extension.PackageId && asset.Version == extension.PackageVersion)
                || !checkedPackages.Any(asset => asset.PackageId == extension.PackageId && asset.Version == extension.PackageVersion))
                throw Refusal();

        return entry;
    }

    /// <summary>Returns a uniform refusal without including runtime configuration or credentials.</summary>
    internal static InvalidDataException Refusal() =>
        new("The prepared Platform package run requires its matching catalog reader and verified Release owner closures.");
}
