namespace Hexalith.Platform.Composition;

using System.Text.Json;
using System.Xml.Linq;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Hexalith.EventStore.Contracts.Routing;
using Hexalith.Platform.CatalogArtifacts;

/// <summary>The exact validated bytes owned by one environment, generated before any resource starts.</summary>
internal sealed record PlatformRoutingCatalog(string InstanceId, string Directory, string CatalogPath, string RootDigest,
    RouteCatalogEnvelope Envelope, IReadOnlyList<string> OwnerAssemblies, IReadOnlyList<string> AdapterAssemblies)
{
    internal static TimeSpan ReaderTimeout(TimeSpan maximum, DateTimeOffset? startupDeadlineUtc, DateTimeOffset now)
    {
        if (startupDeadlineUtc is null) return maximum;
        TimeSpan remaining = CompositionStartupClock.Remaining(startupDeadlineUtc, now);
        if (remaining <= TimeSpan.Zero) throw new InvalidDataException("The routing catalog startup deadline has expired.");
        return remaining < maximum ? remaining : maximum;
    }

    internal static PlatformRoutingCatalog Generate(PlatformCompositionOptions options, IReadOnlyList<PlatformServerBinding> servers, string workspace, OwnerPackageLock? completePackageLock = null)
    {
        string environment = options.RunPlan?.EnvironmentId ?? options.EnvironmentId ?? Path.GetFileName(workspace);
        string instance = environment + "-catalog";
        if (environment.Length == 0 || instance.Length > 128 || environment.Any(c => !char.IsAsciiLetterOrDigit(c) && c is not '-' and not '_')
            || options.RunPlan is not null && options.EnvironmentId is not null && options.EnvironmentId != options.RunPlan.EnvironmentId)
            throw new InvalidDataException("The routing catalog requires this run's exact environment identity and a derived instance identifier of at most 128 characters.");
        _ = ReaderTimeout(TimeSpan.FromMinutes(5), options.RunPlan?.StartupDeadlineUtc, DateTimeOffset.UtcNow);
        OwnerPackageLock? ownerPackages = completePackageLock;
        if (completePackageLock is not null && (!options.CompleteRunner || options.Mapping.Mode != WorkspaceMode.Package))
            throw new InvalidDataException("A complete owner package lock requires the complete package runner.");
        if (options.Mapping.Mode == WorkspaceMode.Package && completePackageLock is null)
        {
            bool authorized = options.ActiveModule switch
            {
                "projects" => options.RunPlan?.PreparedNativeBuild is not null && PlatformPreparedNativeBuild.SelectsProjects(options.RunPlan),
                "parties" => PlatformCurrentOwnerProof.SelectsIntegration(options) ? options.CurrentOwnerProof?.Matches(options) == true : options.PartiesRunProof?.Matches(options) == true,
                PlatformFixturePackageQualification.Module => options.FixturePackageProof?.Matches(options) == true,
                _ => options.CandidateProof?.Matches(options) == true || options.QualificationOwnerProof?.Matches(options) == true,
            };
            if (!authorized) throw new InvalidDataException("The private package reader requires the unchanged authenticated runner proof.");
            ownerPackages = PlatformPackageCatalogQualification.RequireLockedPackages(options);
        }
        var owners = PlatformCatalogContractBinding.Resolve(options, servers);
        string build = Path.Combine(workspace, "catalog-reader");
        CompositionWorkspace.CreatePrivateDirectory(build);
        string readerEntry;
        string[]? packageFolders;
        if (options.RunPlan?.PreparedNativeBuild is not null)
        {
            readerEntry = PlatformPreparedNativeBuild.Entry(options, "catalog-reader");
            if (Path.GetFileName(readerEntry) != "Hexalith.Platform.CatalogBuilder.dll")
                throw PlatformPreparedNativeBuild.Refusal();
            string readerOutput = Path.GetDirectoryName(readerEntry)!;
            packageFolders = [Path.Combine(readerOutput, "packages")];
            string assetsDirectory = Path.Combine(build, "obj");
            CompositionWorkspace.CreatePrivateDirectory(assetsDirectory);
            File.Copy(Path.Combine(readerOutput, "restore-evidence.json"), Path.Combine(assetsDirectory, "project.assets.json"), overwrite: true);
        }
        else
        {
            readerEntry = CompileReader(options, owners, workspace, build, audited: false);
            // Read the restored package folders before any pending output exists, so a refusal leaves nothing behind.
            packageFolders = ownerPackages is null ? null : ReaderPackageFolders(build);
        }
        string pending = Path.Combine(workspace, "catalog-pending-" + Guid.NewGuid().ToString("N"));
        CompositionWorkspace.CreatePrivateDirectory(pending);
        string request = Path.Combine(build, "request.json");
        File.WriteAllBytes(request, JsonSerializer.SerializeToUtf8Bytes(new
        {
            ownerPackageLock = ownerPackages?.Path, packageFolders,
            currentOwnerArtifacts = options.CurrentOwnerProof?.Bodies.Where(pair => pair.Key is "Hexalith.Parties.Contracts" or "Hexalith.Parties.EventStoreExtensions").ToDictionary(),
            generation = options.CatalogGeneration, instanceId = instance, outputDirectory = pending,
            gatewayAppId = servers.Single(server => server.ResourceId == "eventstore").AppId,
            sourceMappingHash = options.Mapping.ContentHash, mode = options.Mapping.Mode.ToString().ToLowerInvariant(),
            committedPredecessor = options.CommittedRoutingCatalogPath is { } predecessor ? Path.GetFullPath(predecessor) : null,
            committedPredecessorRootDigest = options.CommittedRoutingCatalogRootDigest,
            owners = owners.Select(owner => new { assembly = owner.Assembly, adapterAssembly = owner.AdapterAssembly, appId = owner.AppId }).ToArray(),
        }));
        try
        {
            var run = CompositionProcess.RunAsync(CompositionProcess.CreateStartInfo("dotnet", [readerEntry, request], build, CandidateEnvironment(options)),
                ReaderTimeout(TimeSpan.FromMinutes(1), options.RunPlan?.StartupDeadlineUtc, DateTimeOffset.UtcNow), CancellationToken.None).GetAwaiter().GetResult();
            File.WriteAllText(Path.Combine(build, "generation.log"), run.Output + run.ErrorOutput);
            if (run.ExitCode != 0 || run.TimedOut) throw new InvalidDataException($"Owner routing catalog generation refused; see {Path.Combine(build, "generation.log")}.");
            byte[] bytes = File.ReadAllBytes(Path.Combine(pending, "catalog.json"));
            byte[] verifiedReceipt = File.ReadAllBytes(Path.Combine(pending, "receipt.json"));
            using var receipt = JsonDocument.Parse(verifiedReceipt);
            // AR-12: every owner package the reader loaded is recorded against its lock-verified archive member.
            _ = ownerPackages?.VerifyReceipt(receipt.RootElement, RunBound(options));
            options.CurrentOwnerProof?.VerifyReader(receipt.RootElement);
            string root = receipt.RootElement.GetProperty("rootDigest").GetString()!;
            if (receipt.RootElement.GetProperty("instanceId").GetString() != instance) throw new InvalidDataException("Cross-run catalog binding refused.");
            var catalog = RouteCatalogCodec.Decode(bytes, root);
            if (options.FixturePackageProof is not null) PlatformFixturePackageQualification.VerifyReader(catalog, receipt.RootElement);
            string target = Path.Combine(workspace, instance);
            if (System.IO.Directory.Exists(target))
            {
                if (!File.ReadAllBytes(Path.Combine(target, "catalog.json")).AsSpan().SequenceEqual(bytes)) throw new InvalidDataException("The run already owns different valid catalog bytes.");
                System.IO.Directory.Delete(pending, true);
            }
            else System.IO.Directory.Move(pending, target);
            if (completePackageLock is not null) File.WriteAllBytes(Path.Combine(target, "complete-package-reader-receipt.json"), verifiedReceipt);
            if (options.CurrentOwnerProof is not null) File.WriteAllBytes(Path.Combine(target, "current-reader-receipt.json"), verifiedReceipt);
            if (PlatformPreparedNativeBuild.SelectsProjects(options.RunPlan)) File.WriteAllBytes(Path.Combine(target, "projects-package-reader-receipt.json"), verifiedReceipt);
            if (options.FixturePackageProof is not null) File.WriteAllBytes(Path.Combine(target, "fixture-reader-receipt.json"), verifiedReceipt);
            return new(instance, target, Path.Combine(target, "catalog.json"), root, catalog,
                receipt.RootElement.GetProperty("ownerAssemblies").EnumerateArray().Select(value => value.GetString()!).ToArray(),
                receipt.RootElement.GetProperty("adapterAssemblies").EnumerateArray().Select(value => value.GetString()!).ToArray());
        }
        catch
        {
            if (System.IO.Directory.Exists(pending)) System.IO.Directory.Delete(pending, true);
            throw;
        }
    }

    internal static string SourceBuildsRoot(PlatformCompositionOptions options)
    {
        SourceMapping mapping = options.Mapping;
        if (mapping.HasGit || mapping.ManagedAuthority is not null) return mapping.EffectiveBuildsRoot;

        // Standalone workspaces follow Directory.Build.props when no explicit source root was selected.
        string? selected = mapping.Entries.SingleOrDefault(entry => entry.Identity == "Hexalith.Builds" && entry.Origin == "source")?.Path;
        if (selected is not null) return Path.GetFullPath(selected, options.PlatformRoot);
        string sibling = Path.GetFullPath(Path.Combine(options.PlatformRoot, "..", "Hexalith.Builds"));
        return File.Exists(Path.Combine(sibling, "Props", "Directory.Packages.props"))
            ? sibling : Path.Combine(options.PlatformRoot, "references", "Hexalith.Builds");
    }

    /// <summary>Compiles the owner-selected reader once, without producing runtime catalog identities or credentials.</summary>
    internal static string CompileReader(PlatformCompositionOptions options, IReadOnlyList<PlatformCatalogContractBinding> owners, string workspace, string build, bool audited)
    {
        CompositionWorkspace.CreatePrivateDirectory(build);
        string template = Path.Combine(options.PlatformRoot, "src", "Hexalith.Platform.CatalogBuilder");
        string project = Path.Combine(build, "Hexalith.Platform.CatalogBuilder.csproj");
        string templateProject = Path.Combine(template, "Hexalith.Platform.CatalogBuilder.csproj");
        if (!File.Exists(templateProject))
            throw new InvalidDataException("The required Platform routing catalog reader project is unavailable: " + templateProject);
        var xml = XDocument.Load(templateProject);
        string mappingWorkspace = options.RunPlan?.Workspace ?? workspace;
        DateTimeOffset? packageReaderDeadline = null;
        IReadOnlyList<string> catalogArguments;
        if (options.Mapping.Mode == WorkspaceMode.Package)
        {
            DateTimeOffset now = DateTimeOffset.UtcNow;
            packageReaderDeadline = now + ReaderTimeout(TimeSpan.FromMinutes(5), options.RunPlan?.StartupDeadlineUtc, now);
            catalogArguments = PlatformPackageCatalogReader.Prepare(xml, options, mappingWorkspace, build, packageReaderDeadline.Value, audited);
            // The private reader compiles copied sources inside the attempt workspace.
            if (options.CandidateProof?.Matches(options) == true)
                catalogArguments = [.. catalogArguments, "-p:Deterministic=true", "-p:PathMap=" + build + "=/_/reader"];
        }
        else
        {
            // Pass the caller's catalog to every referenced owner before its standalone defaults are evaluated.
            string builds = SourceBuildsRoot(options);
            string catalog = Path.Combine(builds, "Props", "Directory.Packages.props");
            if (!File.Exists(catalog)) throw new InvalidDataException($"The mapped source reader requires the Builds catalog at '{catalog}'.");
            catalogArguments = ["-p:CentralPackageTransitivePinningEnabled=true", "-p:HexalithBuildsRoot=" + builds, "-p:Hexalith1BuildPackageProps=" + catalog];
            xml.Root!.AddFirst(new XElement("Import", new XAttribute("Project", Path.Combine(options.PlatformRoot, "Directory.Packages.props"))));
        }
        xml.Root!.AddFirst(new XElement("Import", new XAttribute("Project", Path.Combine(options.PlatformRoot, "Directory.Build.props"))));
        xml.Save(project);
        File.Copy(Path.Combine(template, "Program.cs"), Path.Combine(build, "Program.cs"), true);
        File.Copy(Path.Combine(template, "OwnerPackageLock.cs"), Path.Combine(build, "OwnerPackageLock.cs"), true);
        var references = new XElement("ItemGroup");
        foreach (var owner in owners)
        foreach (string reference in new[] { owner.ContractReference, owner.AdapterReference })
        {
            references.Add(owner.PackageVersion is null ? new XElement("ProjectReference", new XAttribute("Include", reference))
                : new XElement("PackageReference", new XAttribute("Include", reference)));
            if (owner.PackageVersion is not null)
                references.Add(new XElement("PackageVersion", new XAttribute("Update", reference), new XAttribute("Version", owner.PackageVersion)));
        }
        string props = Path.Combine(build, "bindings.props");
        new XDocument(new XElement("Project", references)).Save(props);
        string output = Path.Combine(build, "output");
        string[] buildIsolation = audited ? ["-m:1", "-nodeReuse:false", "--disable-build-servers"] : ["-nodeReuse:false"];
        IReadOnlyDictionary<string, string>? baseEnv = options.Mapping.Mode == WorkspaceMode.Source
            ? SourceMappingMaterializer.Environment(options.Mapping, mappingWorkspace)
            : CandidateEnvironment(options);
        Dictionary<string, string>? buildEnv = baseEnv is null ? null : new Dictionary<string, string>(baseEnv, StringComparer.Ordinal);
        if (PlatformCurrentOwnerProof.AmbientNuGetHttpCache() is { } httpCache)
        {
            buildEnv ??= new Dictionary<string, string>(StringComparer.Ordinal);
            buildEnv.TryAdd("NUGET_HTTP_CACHE_PATH", httpCache);
        }
        var start = CompositionProcess.CreateStartInfo("dotnet", ["build", project, "-c", options.Mapping.Mode == WorkspaceMode.Source ? "Debug" : "Release",
            "--output", output, .. buildIsolation, "-p:GeneratePackageOnBuild=false", "-p:CentralPackageVersionsFileImported=true", "-p:PlatformCatalogBindings=" + props, "--nologo", .. (audited ? new[] { "-p:NuGetAudit=true", "-p:NuGetAuditMode=all", "-p:NuGetAuditLevel=low", "-p:RestoreForceEvaluate=true" } : []), .. catalogArguments], options.PlatformRoot,
            buildEnv);
        var compiled = CompositionProcess.RunAsync(start, ReaderTimeout(TimeSpan.FromMinutes(5), packageReaderDeadline ?? options.RunPlan?.StartupDeadlineUtc, DateTimeOffset.UtcNow), CancellationToken.None).GetAwaiter().GetResult();
        string buildLog = Path.Combine(build, "build.log");
        File.WriteAllText(buildLog, compiled.Output + compiled.ErrorOutput);
        if (!compiled.Started || compiled.TimedOut || compiled.ExitCode != 0)
        {
            string reader = options.Mapping.Mode == WorkspaceMode.Package ? "Private package routing catalog reader" : "Mapped routing catalog owner";
            string failure = compiled switch
            {
                { TimedOut: true } => "timed out.",
                { Started: false } => "could not start.",
                _ => $"failed. See {buildLog}.",
            };
            throw new InvalidDataException($"{reader} build {failure}");
        }
        return Path.Combine(output, "Hexalith.Platform.CatalogBuilder.dll");
    }

    internal static IReadOnlyDictionary<string, string>? CandidateEnvironment(PlatformCompositionOptions options)
    {
        if (options.CandidateProof?.Matches(options) != true) return null;
        // The private reader already imports the verified catalog. Keep those imports and the candidate feed.
        return SourceMappingMaterializer.Environment(options.Mapping, options.RunPlan!.Workspace)
            .Where(pair => pair.Key.StartsWith("HEXALITH_", StringComparison.Ordinal)
                || pair.Key is "NUGET_PACKAGES" or "RestorePackagesPath" or "RestoreConfigFile" or "RestoreNoCache" or "DOTNET_STARTUP_HOOKS")
            .ToDictionary(StringComparer.Ordinal);
    }

    /// <summary>Run-built Parties bodies keep their run-bound authority; every other owner body is lock-verified.</summary>
    /// <param name="options">The composition whose current-owner proof, if any, measured the run-built bodies.</param>
    internal static IReadOnlySet<string> RunBound(PlatformCompositionOptions options)
        => (options.CurrentOwnerProof?.Bodies.Keys.Where(name => name is "Hexalith.Parties.Contracts" or "Hexalith.Parties.EventStoreExtensions") ?? [])
            .ToHashSet(StringComparer.Ordinal);

    /// <summary>Reads the package folders the reader build actually restored into.</summary>
    /// <param name="build">The reader build directory.</param>
    internal static string[] ReaderPackageFolders(string build)
    {
        using var assets = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(build, "obj", "project.assets.json")));
        string[] folders = assets.RootElement.GetProperty("packageFolders").EnumerateObject().Select(folder => Path.GetFullPath(folder.Name)).ToArray();
        return folders.Length > 0 ? folders : throw new InvalidDataException("The private package reader restored into no package folder.");
    }
}
