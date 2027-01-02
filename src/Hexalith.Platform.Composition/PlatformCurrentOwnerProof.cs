namespace Hexalith.Platform.Composition;

using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Runtime.Versioning;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.RegularExpressions;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Hexalith.Platform.CatalogArtifacts;

/// <summary>Private runner authority for one measured current owner; never candidate or public-package authority.</summary>
internal sealed class PlatformCurrentOwnerProof
{
    internal const string Profile = "platform-package";
    internal const string LifecycleProfile = "lifecycle-package";
    internal PlatformPartiesRunProof Parent { get; }
    internal string SelectedProfileName { get; }
    private readonly IReadOnlyDictionary<string, string> _files;
    private readonly string _receipt;
    private readonly string _seal;
    private readonly byte[] _key;
    private readonly PlatformCurrentOwnerSourceState _source;

    private PlatformCurrentOwnerProof(PlatformCompositionOptions options, string key, string directory, IReadOnlyDictionary<string, string> bodies,
        OwnerPackageLock owners, IReadOnlyDictionary<string, OwnerPackageIdentity> ownerPackages, IReadOnlyDictionary<string, string> files, PlatformCurrentOwnerSourceState source,
        string? preparedOutput = null, IReadOnlyDictionary<string, string>? preparedPackages = null)
    {
        Parent = PlatformPartiesRunProof.Create(options, key);
        SelectedProfileName = SelectedProfile(options) ?? Profile;
        source.RequireUnchanged(ActiveRoot(options), source.Revision, options.RunPlan!.StartupDeadlineUtc);
        _source = source;
        Directory = directory;
        OutputDirectory = preparedOutput ?? Path.Combine(Artifacts, "bin", "Hexalith.Parties", "release");
        OwnerPackages = owners;
        SdkVersion = PlatformServerBindings.Version(options, "eventstore", "Parties Release preparation");
        Bodies = bodies;
        OwnerBodies = ownerPackages;
        PackageArchives = preparedPackages ?? files.Where(pair => pair.Key.EndsWith(".nupkg", StringComparison.Ordinal)).ToDictionary(pair => Path.GetFileName(pair.Key), pair => pair.Value, StringComparer.Ordinal);
        _files = files;
        _key = Convert.FromBase64String(key);
        _receipt = JsonSerializer.Serialize(new
        {
            profile = SelectedProfileName, revision = source.Revision, options.Mapping.ContentHash,
            options.RunPlan!.RunId, options.RunPlan.AttemptId, options.RunPlan.EnvironmentId,
            platform = options.Mapping.PlatformIdentity, configuration = "Release", targetFramework = PreparationTargetFramework,
            options.RunPlan.PlatformDeclarationHash, options.RunPlan.SelectedTests, sdkVersion = SdkVersion, bodies, files,
            ownerPackageLock = OwnerPackages.Sha256, ownerPackages = ownerPackages.Values.OrderBy(identity => identity.Assembly, StringComparer.Ordinal),
        });
        _seal = Convert.ToHexStringLower(HMACSHA256.HashData(_key, System.Text.Encoding.UTF8.GetBytes(_receipt)));
    }

    /// <summary>Optional isolated test observation after real measurement; cannot replace artifacts or grant authority.</summary>
    internal static AsyncLocal<Action?> PreparedObserver { get; } = new();

    /// <summary>Gets the owner package lock admitted for this run's catalog selection.</summary>
    internal OwnerPackageLock OwnerPackages { get; }
    /// <summary>Identifies whether a Parties package profile uses the current active owner build.</summary>
    internal static bool IsIntegrationProfile(string? profile)
        => profile is Profile or LifecycleProfile;

    /// <summary>Returns the selected Parties current-owner integration profile name, if any.</summary>
    internal static string? SelectedProfile(PlatformCompositionOptions options)
        => options.RunPlan?.SelectedTests.FirstOrDefault(test => test is { ModuleId: "parties", Mode: "package" } && IsIntegrationProfile(test.Name))?.Name;

    /// <summary>Identifies the active owner integration entry within the authenticated package selection.</summary>
    internal static bool SelectsIntegration(PlatformCompositionOptions options)
        => SelectedProfile(options) is not null;

    /// <summary>The authenticated loaded Builds generation fixes this private preparation target.</summary>
    internal static string PreparationTargetFramework => typeof(CompositionEngine).Assembly
        .GetCustomAttribute<TargetFrameworkAttribute>()?.FrameworkName switch
        {
            ".NETCoreApp,Version=v10.0" => "net10.0",
            ".NETCoreApp,Version=v11.0" => "net11.0",
            _ => throw Refusal(),
        };

    /// <summary>Refuses old or mixed owner graphs before private artifact authority can be issued.</summary>
    internal static void RequirePreparationFramework(JsonElement assets, string expected)
    {
        if (expected is not ("net10.0" or "net11.0")) throw Refusal();
        JsonProperty[] frameworks = assets.GetProperty("project").GetProperty("frameworks").EnumerateObject().ToArray();
        if (frameworks.Length != 1 || frameworks[0].Name != expected
            || frameworks[0].Value.GetProperty("targetAlias").GetString() != expected) throw Refusal();
    }

    internal string SdkVersion { get; }
    internal string Directory { get; }
    internal string Artifacts => Path.Combine(Directory, "build");
    internal string OutputDirectory { get; }
    internal string MappingWorkspace => Path.Combine(Directory, "owner-mapping");
    internal string Cache => Path.Combine(Directory, "reader-packages");
    internal string? ReaderFallbackCache => System.IO.Directory.Exists(Path.Combine(Directory, "reader-fallback")) ? Path.Combine(Directory, "reader-fallback") : null;
    internal string ReaderConfig => Path.Combine(Directory, "reader.nuget.config");
    /// <summary>Gets the immutable pre-build source identity retained by the proof and readiness observation.</summary>
    internal string SourceRevision => _source.Revision;
    internal IReadOnlyDictionary<string, string> Bodies { get; }
    /// <summary>Gets the lock-verified owner package bodies of the Release output, keyed by assembly name (AR-12 expected identities).</summary>
    internal IReadOnlyDictionary<string, OwnerPackageIdentity> OwnerBodies { get; }
    internal IReadOnlyDictionary<string, string> PackageArchives { get; }

    internal static PlatformCurrentOwnerProof Create(PlatformCompositionOptions options, string key, bool developmentRun, bool audited = false)
    {
        if (!developmentRun || !OperatingSystem.IsLinux() || RuntimeInformation.ProcessArchitecture != Architecture.X64
            || options.Mapping.Entries.Any(entry => entry.Identity is not ("Hexalith.Parties" or "Hexalith.Platform") && (entry.Origin != "package" || entry.Path is not null))
            || options.Projects != PlatformServerBindings.ReferenceProjects || options.TimesheetsEnabled || options.UsePrebuiltProjects
            || !SelectsIntegration(options) || options.PartiesRunProof?.Matches(options) != true)
            throw Refusal();
        OwnerPackageLock owners = PlatformPackageCatalogQualification.RequireLockedPackages(options);
        string active = ActiveRoot(options);
        string revision = Git(active, "rev-parse", "HEAD");
        PlatformCurrentOwnerSourceState source = PlatformCurrentOwnerSourceState.Capture(active, revision, options.RunPlan!.StartupDeadlineUtc);
        IReadOnlyDictionary<string, string> inputs = source.Inputs;
        string declaration = options.DeclarationPaths.Single();
        VerifyDeclaration(declaration, options.RunPlan.PlatformDeclarationHash!, source);
        string project = OwnerProject(options);
        string directory = Path.Combine(options.RunPlan!.Workspace, "current-owner", Guid.NewGuid().ToString("N"));
        CompositionWorkspace.CreatePrivateDirectory(directory);
        string artifacts = Path.Combine(directory, "build");
        string? ambientPackages = audited ? null : AmbientNuGetPackages();
        string cache = ambientPackages ?? Path.Combine(directory, "build-packages");
        if (ambientPackages is not null) CreateReaderFallbackCache(Path.Combine(directory, "reader-fallback"), ambientPackages);
        string feed = Path.Combine(directory, "feed");
        CompositionWorkspace.CreatePrivateDirectory(feed);
        string publicConfig = Path.Combine(directory, "public.nuget.config");
        File.WriteAllText(publicConfig, "<configuration><packageSources><clear/><add key=\"public\" value=\"https://api.nuget.org/v3/index.json\"/></packageSources></configuration>");
        string readerConfig = Path.Combine(directory, "reader.nuget.config");
        new System.Xml.Linq.XDocument(new System.Xml.Linq.XElement("configuration",
            new System.Xml.Linq.XElement("packageSources", new System.Xml.Linq.XElement("clear"),
                new System.Xml.Linq.XElement("add", new System.Xml.Linq.XAttribute("key", "current"), new System.Xml.Linq.XAttribute("value", feed)),
                new System.Xml.Linq.XElement("add", new System.Xml.Linq.XAttribute("key", "public"), new System.Xml.Linq.XAttribute("value", "https://api.nuget.org/v3/index.json"))),
            new System.Xml.Linq.XElement("packageSourceMapping",
                new System.Xml.Linq.XElement("packageSource", new System.Xml.Linq.XAttribute("key", "current"),
                    new System.Xml.Linq.XElement("package", new System.Xml.Linq.XAttribute("pattern", "Hexalith.Parties.Contracts")),
                    new System.Xml.Linq.XElement("package", new System.Xml.Linq.XAttribute("pattern", "Hexalith.Parties.EventStoreExtensions"))),
                new System.Xml.Linq.XElement("packageSource", new System.Xml.Linq.XAttribute("key", "public"),
                    new System.Xml.Linq.XElement("package", new System.Xml.Linq.XAttribute("pattern", "*")))))).Save(readerConfig);
        string ownerMapping = Path.Combine(directory, "owner-mapping");
        SourceMappingMaterializer.WriteAsync(options.Mapping, ownerMapping, CancellationToken.None).GetAwaiter().GetResult();
        if (Hash(Path.Combine(ownerMapping, "source-mapping", "pinned-tree", "Props", "Directory.Packages.props"))
            != Hash(Path.Combine(options.RunPlan.Workspace, "source-mapping", "pinned-tree", "Props", "Directory.Packages.props"))) throw Refusal();
        Dictionary<string, string> environment = new(SourceMappingMaterializer.Environment(options.Mapping, ownerMapping), StringComparer.Ordinal)
        { ["NUGET_PACKAGES"] = cache };
        if (AmbientNuGetHttpCache() is { } httpCache) environment["NUGET_HTTP_CACHE_PATH"] = httpCache;
        string version = PlatformServerBindings.Version(options, "parties", "current owner");
        string[] buildIsolation = audited ? ["-m:1", "-nodeReuse:false", "--disable-build-servers"] : ["-nodeReuse:false"];
        string[] arguments = ["-c", "Release", "--artifacts-path", artifacts, "-p:GeneratePackageOnBuild=false",
            "-p:HexalithPinnedModelCatalogBuild=true",
            "-p:HexalithPartiesPackageVersion=" + version, "-p:ContinuousIntegrationBuild=true", "-p:RepositoryCommit=" + revision, "-p:RepositoryUrl=https://github.com/Hexalith/Hexalith.Parties", "-p:RestoreConfigFile=" + publicConfig,
            .. buildIsolation, "--nologo",
            .. (audited ? new[] { "-p:NuGetAudit=true", "-p:NuGetAuditMode=all", "-p:NuGetAuditLevel=low", "-p:RestoreForceEvaluate=true" } : [])];
        Run(["build", project, .. arguments], "runtime-build.log");
        foreach (string name in new[] { "Hexalith.Parties.Contracts", "Hexalith.Parties.EventStoreExtensions" })
        {
            string ownProject = Path.Combine(active, "src", name, name + ".csproj");
            RequireOwned(options, ownProject);
            // Hexalith.Parties already builds both owned projects into the same --artifacts-path.
            if (!File.Exists(Path.Combine(artifacts, "bin", name, "release", name + ".dll")))
                Run(["build", ownProject, .. arguments], name + "-build.log");
            Run(["pack", ownProject, "--no-build", "--no-restore", "--output", feed, .. arguments], name + "-pack.log");
        }
        string output = Path.Combine(artifacts, "bin", "Hexalith.Parties", "release");
        // Every owner package body in the Release output must equal its lock-verified archive member; Parties bodies are run-built.
        Dictionary<string, OwnerPackageIdentity> ownerPackages;
        using (JsonDocument runtimeGraph = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(output, "Hexalith.Parties.deps.json"))))
            ownerPackages = owners.VerifyDirectory(runtimeGraph.RootElement, [cache], output, RunBuiltBodies)
                .ToDictionary(identity => identity.Assembly, StringComparer.Ordinal);
        foreach (string name in ObservedSdk)
            if (!ownerPackages.ContainsKey(name)) throw new InvalidDataException($"The Parties Release has no lock-verified '{name}' package body.");
        Dictionary<string, string> bodies = new(StringComparer.Ordinal);
        Dictionary<string, string> files = new(inputs, StringComparer.Ordinal);
        foreach (string path in System.IO.Directory.GetFiles(output, "*")) files[path] = Hash(path);
        foreach (string name in new[] { "Hexalith.Parties", "Hexalith.Parties.Contracts", "Hexalith.Parties.Projections", "Hexalith.Parties.Authentication", "Hexalith.Parties.Security" })
            bodies[name] = files[Path.Combine(output, name + ".dll")];
        foreach (string name in new[] { "Hexalith.Parties.Contracts", "Hexalith.Parties.EventStoreExtensions" })
        {
            string body = Path.Combine(artifacts, "bin", name, "release", name + ".dll");
            string archive = Path.Combine(feed, name + "." + version + ".nupkg");
            using ZipArchive package = ZipFile.OpenRead(archive);
            using Stream nuspec = package.GetEntry(name + ".nuspec")?.Open()
                ?? throw new InvalidDataException($"The Parties package '{name}' has no nuspec.");
            var metadata = System.Xml.Linq.XDocument.Load(nuspec).Descendants().Single(element => element.Name.LocalName == "metadata");
            var repository = metadata.Elements().Single(element => element.Name.LocalName == "repository");
            if (metadata.Elements().Single(element => element.Name.LocalName == "id").Value != name
                || metadata.Elements().Single(element => element.Name.LocalName == "version").Value != version
                || (string?)repository.Attribute("commit") != revision
                || (string?)repository.Attribute("url") != "https://github.com/Hexalith/Hexalith.Parties")
                throw new InvalidDataException($"The Parties package '{name}' metadata differs from its {version} source revision.");
            using Stream embedded = package.GetEntry("lib/" + PreparationTargetFramework + "/" + name + ".dll")?.Open()
                ?? throw new InvalidDataException($"The Parties package '{name}' has no {PreparationTargetFramework} body.");
            string digest = Convert.ToHexStringLower(SHA256.HashData(embedded));
            if (digest != Hash(body) || bodies.TryGetValue(name, out string? runtime) && runtime != digest)
                throw new InvalidDataException($"The Parties package '{name}' differs from its measured Release body.");
            bodies[name] = digest;
            files[body] = digest;
            files[archive] = Hash(archive);
        }
        foreach (string path in new[] { publicConfig, readerConfig, project }) files[path] = Hash(path);
        // Every project dependency must remain owned; reference repositories are package-only.
        foreach (string asset in System.IO.Directory.GetFiles(Path.Combine(artifacts, "obj"), "project.assets.json", SearchOption.AllDirectories))
        {
            using JsonDocument document = JsonDocument.Parse(File.ReadAllBytes(asset));
            RequirePreparationFramework(document.RootElement, PreparationTargetFramework);
            foreach (JsonProperty library in document.RootElement.GetProperty("libraries").EnumerateObject())
            {
                string name = library.Name.Split('/')[0];
                string actualVersion = library.Name.Split('/')[1];
                if (library.Value.GetProperty("type").GetString() == "package")
                {
                    if (name.StartsWith("Hexalith.Parties.", StringComparison.Ordinal))
                        throw new InvalidDataException($"The Parties Release restored '{name}' {actualVersion} outside the selected catalog dependencies.");
                    // Every other restored owner package must be exactly the locked version.
                    if (OwnerPackageLock.IsOwnerPackage(name)) _ = owners.Require(name, actualVersion);
                }
                if (library.Value.GetProperty("type").GetString() == "project")
                {
                    string path = Path.GetFullPath(Path.Combine(Path.GetDirectoryName(document.RootElement.GetProperty("project").GetProperty("restore").GetProperty("projectPath").GetString()!)!, library.Value.GetProperty("msbuildProject").GetString()!));
                    RequireOwned(options, path);
                }
            }
            files[asset] = Hash(asset);
        }
        foreach (string path in System.IO.Directory.GetFiles(ownerMapping, "*", SearchOption.AllDirectories)) files[path] = Hash(path);
        source.RequireUnchanged(active, revision, options.RunPlan.StartupDeadlineUtc);
        string readerPreflight = Path.Combine(directory, "reader-preflight");
        CompositionWorkspace.CreatePrivateDirectory(readerPreflight);
        _ = PlatformPackageCatalogReader.Prepare(new System.Xml.Linq.XDocument(new System.Xml.Linq.XElement("Project")), options,
            options.RunPlan.Workspace, readerPreflight, DateTimeOffset.UtcNow + PlatformRoutingCatalog.ReaderTimeout(TimeSpan.FromMinutes(5), options.RunPlan.StartupDeadlineUtc, DateTimeOffset.UtcNow));
        VerifyPreparedRevision(active, revision, source, options.RunPlan.StartupDeadlineUtc);
        // Seal the admitted lock bytes, not a later re-read of the lock file.
        files[owners.Path] = owners.Sha256;
        return new(options, key, directory, bodies, owners, ownerPackages, files, source);

        void Run(string[] command, string log)
        {
            TimeSpan timeout = PlatformRoutingCatalog.ReaderTimeout(TimeSpan.FromMinutes(5), options.RunPlan.StartupDeadlineUtc, DateTimeOffset.UtcNow);
            CompositionProcessResult result = CompositionProcess.RunAsync(CompositionProcess.CreateStartInfo("dotnet", command, active, environment), timeout, CancellationToken.None).GetAwaiter().GetResult();
            File.WriteAllText(Path.Combine(directory, log), result.Output + result.ErrorOutput);
            if (result.ExitCode != 0 || result.TimedOut || result.OutputTruncated) throw PreparationFailure(log, result);
        }
    }

    /// <summary>Issues the same current-run owner proof from the already sealed Release components.</summary>
    internal static PlatformCurrentOwnerProof CreatePrepared(PlatformCompositionOptions options, string key)
    {
        string entry = PlatformPreparedNativeBuild.Entry(options, "owner.parties");
        string reader = PlatformPreparedNativeBuild.Entry(options, "catalog-reader");
        if (Path.GetFileName(entry) != "Hexalith.Parties.dll" || Path.GetFileName(reader) != "Hexalith.Platform.CatalogBuilder.dll"
            || !OperatingSystem.IsLinux() || RuntimeInformation.ProcessArchitecture != Architecture.X64
            || !SelectsIntegration(options) || options.PartiesRunProof?.Matches(options) != true)
            throw Refusal();

        OwnerPackageLock owners = PlatformPackageCatalogQualification.RequireLockedPackages(options);
        CompositionRunPlan plan = options.RunPlan!;
        string active = ActiveRoot(options);
        string revision = Git(active, "rev-parse", "HEAD");
        PlatformCurrentOwnerSourceState source = PlatformCurrentOwnerSourceState.Capture(active, revision, plan.StartupDeadlineUtc);
        VerifyDeclaration(options.DeclarationPaths.Single(), plan.PlatformDeclarationHash!, source);
        string output = Path.GetDirectoryName(entry)!;
        string readerOutput = Path.GetDirectoryName(reader)!;
        string dependencyGraph = Path.ChangeExtension(entry, ".deps.json");
        using JsonDocument graph = JsonDocument.Parse(File.ReadAllBytes(dependencyGraph));
        var ownerPackages = owners.VerifyDirectory(graph.RootElement, [Path.Combine(output, "packages")], output, RunBuiltBodies)
            .ToDictionary(identity => identity.Assembly, StringComparer.Ordinal);
        if (ObservedSdk.Any(name => !ownerPackages.ContainsKey(name))) throw Refusal();

        Dictionary<string, string> files = new(source.Inputs, StringComparer.Ordinal) { [owners.Path] = owners.Sha256 };
        Dictionary<string, string> bodies = new(StringComparer.Ordinal);
        foreach (string name in new[] { "Hexalith.Parties", "Hexalith.Parties.Contracts", "Hexalith.Parties.Projections", "Hexalith.Parties.Authentication", "Hexalith.Parties.Security" })
        {
            string path = Path.Combine(output, name + ".dll");
            bodies[name] = files[path] = Hash(path);
        }
        Dictionary<string, string> archives = new(StringComparer.Ordinal);
        foreach (string name in RunBuiltBodies)
        {
            string readerBody = Path.Combine(readerOutput, name + ".dll");
            string digest = Hash(readerBody);
            if (bodies.TryGetValue(name, out string? measured) && measured != digest) throw Refusal();
            bodies[name] = files[readerBody] = digest;
            string version = PlatformServerBindings.Version(options, "parties", "current owner");
            string archive = Path.Combine(readerOutput, "packages", name.ToLowerInvariant(), version, OwnerPackageLock.ArchiveName(name, version));
            using ZipArchive package = ZipFile.OpenRead(archive);
            using Stream member = package.GetEntry("lib/" + PreparationTargetFramework + "/" + name + ".dll")?.Open() ?? throw Refusal();
            if (Convert.ToHexStringLower(SHA256.HashData(member)) != digest) throw Refusal();
            using Stream nuspec = package.GetEntry(name + ".nuspec")?.Open() ?? throw Refusal();
            var metadata = System.Xml.Linq.XDocument.Load(nuspec).Descendants().Single(element => element.Name.LocalName == "metadata");
            if (metadata.Elements().Single(element => element.Name.LocalName == "id").Value != name
                || metadata.Elements().Single(element => element.Name.LocalName == "version").Value != version
                || (string?)metadata.Elements().Single(element => element.Name.LocalName == "repository").Attribute("commit") != revision)
                throw Refusal();
            archives[name + "." + version + ".nupkg"] = files[archive] = Hash(archive);
        }
        foreach (string dependency in new[] { "owner.parties", "catalog-reader" })
        {
            var component = plan.PreparedNativeBuild!.Components[PreparedNativeBuild.CompositionRole(PlatformPreparedNativeBuild.Profile(options), dependency)];
            string directory = dependency == "owner.parties" ? output : readerOutput;
            foreach (var file in component.Files) files[Path.Combine(directory, file.Key)] = file.Value;
        }
        return new(options, key, plan.Workspace, bodies, owners, ownerPackages, files, source, output, archives);
    }

    /// <summary>Retains only finite preparation phases, process status and bounded public diagnostic codes.</summary>
    internal static InvalidDataException PreparationFailure(string log, CompositionProcessResult result)
    {
        string phase = log switch
        {
            "runtime-build.log" => "runtime-build",
            "Hexalith.Parties.Contracts-build.log" => "contracts-build",
            "Hexalith.Parties.Contracts-pack.log" => "contracts-pack",
            "Hexalith.Parties.EventStoreExtensions-build.log" => "extensions-build",
            "Hexalith.Parties.EventStoreExtensions-pack.log" => "extensions-pack",
            _ => "unknown",
        };
        string[] codes = Regex.Matches(result.Output + "\n" + result.ErrorOutput,
            @"\b(?:HXW[0-9]{3}|NU[0-9]{4}|CS[0-9]{4}|MSB[0-9]{4})\b", RegexOptions.CultureInvariant | RegexOptions.NonBacktracking)
            .Select(match => match.Value).Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).Take(8).ToArray();
        return new InvalidDataException(FormattableString.Invariant(
            $"Current owner Release preparation failed: phase={phase}; started={result.Started}; exit={result.ExitCode}; timedOut={result.TimedOut}; truncated={result.OutputTruncated}; codes={(codes.Length == 0 ? "none" : string.Join(',', codes))}."));
    }

    /// <summary>Requires the pinned revision after final real reader preparation, before any proof can be issued.</summary>
    /// <param name="root">The actual active owner root.</param>
    /// <param name="revision">The immutable revision whose inputs and bodies were measured.</param>
    /// <param name="source">The complete pre-build input state, or a fresh component-only boundary capture.</param>
    /// <param name="startupDeadlineUtc">The existing preparation deadline; it does not add expiry to the retained source identity.</param>
    internal static void VerifyPreparedRevision(string root, string revision, PlatformCurrentOwnerSourceState? source = null, DateTimeOffset? startupDeadlineUtc = null)
    {
        source ??= PlatformCurrentOwnerSourceState.Capture(root, revision, startupDeadlineUtc);
        PreparedObserver.Value?.Invoke();
        source.RequireUnchanged(root, revision, startupDeadlineUtc);
    }

    internal void VerifyReader(JsonElement receipt)
    {
        var artifacts = receipt.GetProperty("loadedArtifacts").EnumerateArray().ToArray();
        foreach (string name in new[] { "Hexalith.Parties.Contracts", "Hexalith.Parties.EventStoreExtensions" })
        {
            var matches = artifacts.Where(item => new System.Reflection.AssemblyName(item.GetProperty("assemblyIdentity").GetString()!).Name == name).ToArray();
            if (matches.Length != 1 || matches[0].GetProperty("sha256").GetString() != Bodies[name]
                || Hash(matches[0].GetProperty("path").GetString()!) != Bodies[name])
                throw new InvalidDataException($"The reader artifact '{name}' differs from its measured Parties Release body.");
        }
        // AR-12: each lock-verified reference body the reader loaded is recorded against its archive member.
        IReadOnlyList<OwnerPackageIdentity> records = OwnerPackages.VerifyReceipt(receipt, RunBuiltBodies);
        foreach (string name in ObservedSdk)
            if (!records.Any(record => record.Assembly == name))
                throw new InvalidDataException($"The reader receipt has no lock-verified '{name}' package body.");
    }

    /// <summary>The SDK bodies the running Parties executable maps; each must equal its lock-verified package member.</summary>
    internal static IReadOnlyList<string> ObservedSdk { get; } = ["Hexalith.EventStore.Contracts", "Hexalith.EventStore.ServiceDefaults", "Hexalith.EventStore.Client", "Hexalith.EventStore.DomainService"];

    /// <summary>The run-built Parties reader bodies; they keep their run-bound authority and are never locked.</summary>
    internal static IReadOnlySet<string> RunBuiltBodies { get; } = new HashSet<string>(["Hexalith.Parties.Contracts", "Hexalith.Parties.EventStoreExtensions"], StringComparer.Ordinal);

    /// <summary>Requires the selected declaration to belong to the already measured immutable source and exact purpose.</summary>
    internal static void VerifyDeclaration(string path, string declaredHash, PlatformCurrentOwnerSourceState source)
    {
        if (!source.Inputs.TryGetValue(path, out string? measured)
            || !string.Equals(measured, declaredHash, StringComparison.OrdinalIgnoreCase) || Hash(path) != measured)
            throw new InvalidDataException($"The Parties declaration '{path}' differs from the authenticated source and runner plan.");
    }

    internal bool Matches(PlatformCompositionOptions options)
    {
        try
        {
            if (!Parent.Matches(options) || !SelectsIntegration(options) || options.Projects != PlatformServerBindings.ReferenceProjects) return false;
            _source.RequireUnchanged(ActiveRoot(options), SourceRevision);
            return _files.All(pair => (_source.Inputs.TryGetValue(pair.Key, out string? inputHash) && inputHash == pair.Value) || Hash(pair.Key) == pair.Value)
                && Convert.ToHexStringLower(HMACSHA256.HashData(_key, System.Text.Encoding.UTF8.GetBytes(_receipt))) == _seal;
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or InvalidDataException) { return false; }
    }

    internal static string? AmbientNuGetPackages()
    {
        string? configured = Environment.GetEnvironmentVariable("NUGET_PACKAGES");
        if (!string.IsNullOrWhiteSpace(configured) && System.IO.Directory.Exists(configured)) return Path.GetFullPath(configured);
        string profile = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        if (profile.Length == 0) return null;
        string standard = Path.Combine(profile, ".nuget", "packages");
        return System.IO.Directory.Exists(standard) ? standard : null;
    }

    internal static string? AmbientNuGetHttpCache()
    {
        string? configured = Environment.GetEnvironmentVariable("NUGET_HTTP_CACHE_PATH");
        if (!string.IsNullOrWhiteSpace(configured)) return Path.GetFullPath(configured);
        string profile = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        return profile.Length == 0 ? null : Path.Combine(profile, ".local", "share", "NuGet", "http-cache");
    }

    private static void CreateReaderFallbackCache(string fallback, string sourcePackages)
    {
        CompositionWorkspace.CreatePrivateDirectory(fallback);
        foreach (string packageDirectory in System.IO.Directory.EnumerateDirectories(sourcePackages))
        {
            string name = Path.GetFileName(packageDirectory);
            // Never expose ambient Hexalith.Parties.* packages so the reader always restores run-built packages from feed/.
            if (name.StartsWith("hexalith.parties.", StringComparison.OrdinalIgnoreCase)) continue;
            string link = Path.Combine(fallback, name);
            try { System.IO.Directory.CreateSymbolicLink(link, packageDirectory); }
            catch (Exception exception) when (exception is IOException or UnauthorizedAccessException) { }
        }
    }

    internal static string OwnerProject(PlatformCompositionOptions options)
    {
        string project = Path.Combine(ActiveRoot(options), "src", "Hexalith.Parties", "Hexalith.Parties.csproj");
        RequireOwned(options, project);
        return project;
    }

    private static string ActiveRoot(PlatformCompositionOptions options) => options.Mapping.Entries.Single(entry => entry.Identity == "Hexalith.Parties" && entry.Origin == "source").Path ?? throw Refusal();
    private static void RequireOwned(PlatformCompositionOptions options, string path)
    {
        SourceMapping owner = options.Mapping with { Entries = options.Mapping.Entries.Where(entry => entry.Identity == "Hexalith.Parties").ToArray(), PlatformIdentity = null };
        if (!owner.ContainsProject(path) || Git(Path.GetDirectoryName(path)!, "rev-parse", "--show-toplevel") != ActiveRoot(options)) throw Refusal();
        _ = Hash(path);
    }
    private static string Git(string root, params string[] arguments)
    {
        CompositionProcessResult result = CompositionProcess.RunAsync(CompositionProcess.CreateStartInfo("git", arguments, root, null), TimeSpan.FromSeconds(10), CancellationToken.None).GetAwaiter().GetResult();
        return result.ExitCode == 0 && !result.TimedOut && !result.OutputTruncated ? result.Output.Trim() : throw Refusal();
    }
    private static string Hash(string path)
    {
        FileInfo file = new(path);
        if (!Path.IsPathFullyQualified(path) || !file.Exists || file.LinkTarget is not null || file.Length > 268435456) throw Refusal();
        for (DirectoryInfo? parent = file.Directory; parent is not null; parent = parent.Parent) if (parent.LinkTarget is not null) throw Refusal();
        return Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(path)));
    }
    private static InvalidDataException Refusal() => new("The Parties integration profile requires its authenticated package run and exact Release dependency artifacts.");
}
