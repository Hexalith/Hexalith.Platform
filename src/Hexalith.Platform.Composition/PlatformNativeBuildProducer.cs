namespace Hexalith.Platform.Composition;

using System.Text.Json;
using Hexalith.Builds.Tooling.Manifest;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;

/// <summary>Produces the local package reader and owner outputs before any native run is issued.</summary>
internal static class PlatformNativeBuildProducer
{
    /// <summary>Runs the tool-selected private preparation entry point without composing resources.</summary>
    internal static int Run(string planPath)
    {
        try
        {
            if (!Path.IsPathFullyQualified(planPath)) throw PlatformPreparedNativeBuild.Refusal();
            CompositionRunPlan plan = CompositionDocumentStore.TryReadAsync<CompositionRunPlan>(planPath, CancellationToken.None)
                .GetAwaiter().GetResult() ?? throw PlatformPreparedNativeBuild.Refusal();
            if (planPath != Path.Combine(plan.Workspace, "plan.json")) throw PlatformPreparedNativeBuild.Refusal();
            var (options, declarations, servers) = Resolve(plan);
            bool projects = PlatformPreparedNativeBuild.SelectsProjects(plan);
            string seed = options.EventStoreSeedProject!;
            PlatformServerBinding gateway = servers.Single(server => server.ResourceId == "eventstore");
            if (projects ? gateway.EventStoreHost?.ServerProject != seed : gateway.EventStoreHost is not null || gateway.ProjectPath != seed)
                throw new InvalidDataException("The prepared companion requires its matching package-only EventStore gateway.");

            List<object> inputs = [];
            if (PlatformCurrentOwnerProof.SelectsIntegration(options))
            {
                PlatformCurrentOwnerProof proof = PlatformCurrentOwnerProof.Create(options, options.RunnerSigningKey!, developmentRun: true, audited: true);
                options = options with { CurrentOwnerProof = proof, PartiesRunProof = proof.Parent };
                inputs.Add(Input("owner.parties", Path.Combine(proof.OutputDirectory, "Hexalith.Parties.dll"),
                    Path.Combine(proof.Artifacts, "obj", "Hexalith.Parties", "project.assets.json"), PlatformCurrentOwnerProof.OwnerProject(options)));
            }

            string readerDirectory = !projects && options.CurrentOwnerProof is null ? Path.Combine(Path.GetDirectoryName(plan.Workspace)!, "ordinary-reader") : Path.Combine(plan.Workspace, "catalog-reader");
            string reader = Path.Combine(readerDirectory, "output", "Hexalith.Platform.CatalogBuilder.dll");
            if (projects || !File.Exists(reader))
            {
                var participants = PlatformRoutingCatalogBootstrap.ResolveParticipants(options, servers, PlatformDaprBindings.Resolve(declarations, options.RetentionProfile));
                reader = PlatformRoutingCatalog.CompileReader(options, PlatformCatalogContractBinding.Resolve(options, participants), plan.Workspace, readerDirectory, audited: true);
            }
            inputs.Add(Input("catalog-reader", reader, Path.Combine(readerDirectory, "obj", "project.assets.json"), Path.Combine(readerDirectory, "Hexalith.Platform.CatalogBuilder.csproj")));

            if (projects)
            {
                string project = PlatformPreparedNativeBuild.ProjectsProject(options);
                inputs.Add(BuildProjectsComponent(options, "owner.projects", project, []));
                string bindings = PlatformEventStoreExtensionBindings.Write(gateway.EventStoreHost!, Path.Combine(plan.Workspace, "extensions"));
                inputs.Add(BuildProjectsComponent(options, "owner.eventstore", gateway.ProjectPath!,
                    ["-p:" + PlatformEventStoreExtensionBindings.BindingsProperty + "=" + bindings], seed));
                Console.WriteLine(JsonSerializer.Serialize(inputs));
                return 0;
            }

            string gatewayRoot = Path.Combine(Path.GetDirectoryName(plan.Workspace)!, "eventstore");
            string gatewayOutput = Path.Combine(gatewayRoot, "output");
            string gatewayArtifacts = Path.Combine(gatewayRoot, "artifacts");
            var packageEnvironment = SourceMappingMaterializer.Environment(options.Mapping, plan.Workspace);
            const string gatewayAssembly = "Hexalith.Builds.Module.EventStoreHost";
            string gatewayEntry = Path.Combine(gatewayOutput, gatewayAssembly + ".dll");
            if (!File.Exists(gatewayEntry))
            {
                var built = CompositionProcess.RunAsync(CompositionProcess.CreateStartInfo("dotnet",
                    ["build", seed, "-c", "Release", "--output", gatewayOutput, "--artifacts-path", gatewayArtifacts, "-m:1", "-nodeReuse:false",
                     "-p:GeneratePackageOnBuild=false", "-p:MinVerVersionOverride=1.0.0", "-p:CopyLocalLockFileAssemblies=true",
                     "-p:UseHexalithProjectReferences=false", "-p:NuGetAudit=true", "-p:NuGetAuditMode=all", "-p:NuGetAuditLevel=low", "-p:RestoreForceEvaluate=true"],
                    Path.GetDirectoryName(seed), packageEnvironment), PlatformRoutingCatalog.ReaderTimeout(TimeSpan.FromMinutes(5), plan.StartupDeadlineUtc, DateTimeOffset.UtcNow), CancellationToken.None)
                    .GetAwaiter().GetResult();
                if (!built.Started || built.TimedOut || built.ExitCode != 0) throw new InvalidDataException("The locked EventStore Release gateway seed could not build.");
            }
            inputs.Add(Input("owner.eventstore", gatewayEntry,
                Path.Combine(gatewayArtifacts, "obj", gatewayAssembly, "project.assets.json"), seed));
            Console.WriteLine(JsonSerializer.Serialize(inputs));
            return 0;

            object Input(string dependency, string entry, string assets, string project) =>
                new { role = PreparedNativeBuild.CompositionRole(plan.SelectedTest!.Name, dependency), entry, assets, project };
        }
        catch (Exception exception) when (exception is InvalidDataException or IOException or UnauthorizedAccessException or InvalidOperationException or JsonException or WorkspaceMappingException)
        {
            Console.Error.WriteLine("The prepared Platform package companion refused an audited owner or reader input.");
            return 1;
        }
    }

    /// <summary>Validates the single package selection and binds its locked closure before building any component.</summary>
    internal static (PlatformCompositionOptions Options, IReadOnlyList<PlatformModuleDeclaration> Declarations,
        IReadOnlyList<PlatformServerBinding> Servers) Resolve(CompositionRunPlan plan)
    {
        bool projects = PlatformPreparedNativeBuild.SelectsProjects(plan);
        if (plan.SelectedTest is not { Mode: "package" } selection
            || (selection.ModuleId != "parties" && !projects)
            || plan.SelectedTests.Count != 1 || plan.SelectedTests[0] != selection || plan.PreparedNativeBuild is not null
            || plan.SourceMapping is not { Mode: WorkspaceMode.Package } mapping || plan.PlatformIdentity is not { } platform)
            throw PlatformPreparedNativeBuild.Refusal();

        string seed = Path.Combine(mapping.EffectiveBuildsRoot, "src", "hosts", "Hexalith.Builds.Module.EventStoreHost", "Hexalith.Builds.Module.EventStoreHost.csproj");
        string? signingKey = projects ? null : CompositionSigningKey.Create();
        PlatformCompositionOptions options = new()
        {
            PlatformRoot = platform.PlatformPath, Mapping = mapping, RunPlan = plan, DeclarationPaths = plan.PlatformDeclarationPaths,
            ActiveModule = plan.PlatformActiveModule, UseGeneratedRealm = projects, RunnerSigningKey = signingKey, EventStoreSeedProject = seed,
        };
        if (signingKey is not null) options = options with { PartiesRunProof = PlatformPartiesRunProof.Create(options, signingKey) };
        _ = PlatformPackageCatalogQualification.RequireLockedPackages(options);
        var declarations = PlatformDeclarationSet.Load(options);
        var servers = PlatformServerBindings.Resolve(options, declarations);
        return (options, declarations, servers);
    }

    private static object BuildProjectsComponent(PlatformCompositionOptions options, string dependency, string project, IReadOnlyList<string> arguments, string? settingsSeed = null)
    {
        CompositionRunPlan plan = options.RunPlan!;
        string directory = Path.Combine(plan.Workspace, dependency);
        string output = Path.Combine(directory, "output");
        string artifacts = Path.Combine(directory, "artifacts");
        string name = Path.GetFileNameWithoutExtension(project);
        string entry = Path.Combine(output, name + ".dll");
        SourceMapping mapping = options.Mapping;
        string workspace = plan.Workspace;
        if (dependency == "owner.eventstore")
        {
            // The composed gateway owns Platform project references. Keep its extensions (including Projects)
            // package-only and materialize the same pinned catalog without changing the consumer mapping.
            mapping = mapping with
            {
                Entries = [.. mapping.Entries.Select(entry => entry.Identity switch
                {
                    "Hexalith.Platform" => new SourceMappingEntry("Hexalith.Platform", "source", options.PlatformRoot),
                    "Hexalith.Projects" => new SourceMappingEntry("Hexalith.Projects", "package", null),
                    _ => entry,
                })],
            };
            workspace = directory;
            SourceMappingMaterializer.WriteAsync(mapping, workspace, CancellationToken.None).GetAwaiter().GetResult();
        }
        string catalog = Path.Combine(workspace, "source-mapping", "pinned-tree", "Props", "Directory.Packages.props");
        var result = CompositionProcess.RunAsync(CompositionProcess.CreateStartInfo("dotnet",
            ["build", project, "-c", "Release", "--output", output, "--artifacts-path", artifacts, "-m:1", "-nodeReuse:false", "--disable-build-servers",
             "-p:GeneratePackageOnBuild=false", "-p:MinVerVersionOverride=1.0.0", "-p:CopyLocalLockFileAssemblies=true",
             "-p:UseHexalithProjectReferences=false", "-p:NuGetAudit=true", "-p:NuGetAuditMode=all", "-p:NuGetAuditLevel=low", "-p:RestoreForceEvaluate=true",
             "-p:TreatWarningsAsErrors=true", "-p:ContinuousIntegrationBuild=true", "-p:CentralPackageTransitivePinningEnabled=true",
             "-p:ImportDirectoryPackagesProps=false", "-p:CentralPackageVersionsFileImported=true", "-p:DirectoryPackagesPropsPath=" + catalog,
             "-p:AlternateCommonProps=" + SourceMappingMaterializer.ModelCommonPropsPath(workspace), .. arguments],
            Path.GetDirectoryName(project), SourceMappingMaterializer.Environment(mapping, workspace)),
            PlatformRoutingCatalog.ReaderTimeout(TimeSpan.FromMinutes(5), plan.StartupDeadlineUtc, DateTimeOffset.UtcNow), CancellationToken.None).GetAwaiter().GetResult();
        if (!result.Started || result.TimedOut || result.ExitCode != 0 || !File.Exists(entry))
            throw new InvalidDataException("The locked Projects Release companion could not build.");

        if (settingsSeed is not null)
        {
            foreach (string filename in new[] { "appsettings.json", "appsettings.Development.json" })
            {
                string source = Path.Combine(Path.GetDirectoryName(settingsSeed)!, filename);
                if (File.Exists(source)) File.Copy(source, Path.Combine(output, filename));
            }
        }
        return new
        {
            role = PreparedNativeBuild.CompositionRole(plan.SelectedTest!.Name, dependency),
            entry,
            assets = Path.Combine(artifacts, "obj", name, "project.assets.json"),
            project,
        };
    }
}
