namespace Hexalith.Platform.Composition;

using System.Globalization;
using System.Collections.Immutable;
using System.Security.Cryptography;
using System.Text.Json;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using CommunityToolkit.Aspire.Hosting.Dapr;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Hexalith.EventStore.Contracts.Identity;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Configuration.UserSecrets;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Aspire.Hosting.Lifecycle;
using YamlDotNet.RepresentationModel;

/// <summary>The single Platform-owned declaration composition used by the file AppHost and Builds.</summary>
public static class PlatformAppModel
{
    internal const string FoldersProbeSetting = "Platform:FoldersProbe:Enabled";
    internal const string FoldersProbeUserSecretsId = "hexalith-platform-folders-probe";
    internal const string FoldersProbeProfileRefusal = "Platform:FoldersProbe:Enabled requires a complete interactive Builds Development run without test, candidate, or qualification attachments.";
    internal const string FoldersProbeCredentialRefusal = "Platform:FoldersProbe:Enabled requires the folders-probe-password secret parameter.";

    /// <summary>Routes the thin file entry while refusing incompatible local topologies.</summary>
    public static void ComposeEntry(IDistributedApplicationBuilder builder)
        => ComposeEntry(builder, validateAmbientDaprTools: false);

    /// <summary>Routes the thin file entry while refusing incompatible local topologies and optionally preflighting selected native and ambient Dapr tools.</summary>
    public static void ComposeEntry(IDistributedApplicationBuilder builder, bool validateAmbientDaprTools)
        => ComposeEntry(builder, validateAmbientDaprTools, ambientDaprHome: null);

    internal static void ComposeEntry(
        IDistributedApplicationBuilder builder,
        bool validateAmbientDaprTools,
        string? ambientDaprHome,
        Func<System.Diagnostics.ProcessStartInfo, TimeSpan, CancellationToken, Task<CompositionProcessResult>>? ambientDaprProbeRunner = null,
        Func<string, bool>? ambientDaprFileExists = null)
    {
        ArgumentNullException.ThrowIfNull(builder);
        _ = SelectFoldersProbe(builder, plan: null);
        if (builder.Configuration.GetValue<bool>("Platform:Hosted:Enabled"))
        {
            PlatformHostedPublishing.ComposeNativeProbe(builder);
            return;
        }
        if (bool.TryParse(builder.Configuration["Platform:Agents:Enabled"], out bool agents) && agents)
        {
            if (!AgentsHostComposition.TryCompose(
                builder,
                CancellationToken.None,
                TimeSpan.FromSeconds(30),
                validateAmbientDaprTools: validateAmbientDaprTools,
                ambientDaprHome: ambientDaprHome,
                ambientDaprProbeRunner: ambientDaprProbeRunner,
                ambientDaprFileExists: ambientDaprFileExists))
                throw new InvalidOperationException("DependencyNotAvailable: EXT-HOST-1. Full Agents composition and accepted owner prerequisites are unavailable.");
            return;
        }
        bool works = bool.TryParse(builder.Configuration["Platform:Works:Enabled"], out bool selected) && selected;
        if (works && builder.Configuration.GetValue<bool>("Platform:Timesheets:Enabled"))
            throw new InvalidOperationException("Hexalith.Timesheets: Platform:Timesheets:Enabled cannot be combined with Platform:Works:Enabled; select one Development composition.");
        if (works) WorksPreviewModel.Compose(builder, validateAmbientDaprTools, ambientDaprHome, ambientDaprProbeRunner, ambientDaprFileExists);
        else ComposeFileEntry(builder, validateAmbientDaprTools, ambientDaprHome, ambientDaprProbeRunner, ambientDaprFileExists);
    }

    /// <summary>Validates and binds the complete set, without adding any resources.</summary>
    public static IReadOnlyList<PlatformServerBinding> Prepare(PlatformCompositionOptions options)
    {
        ArgumentNullException.ThrowIfNull(options);
        PlatformTimesheetsBinding.ValidateMode(options);
        return PlatformServerBindings.Resolve(options, PlatformDeclarationSet.Load(options));
    }

    /// <summary>Composes the thin file AppHost from the command's persisted source mapping.</summary>
    public static void Compose(IDistributedApplicationBuilder builder)
    {
        ArgumentNullException.ThrowIfNull(builder);
        _ = SelectFoldersProbe(builder, plan: null);
        ComposeFileEntry(builder);
    }

    private static void ComposeFileEntry(
        IDistributedApplicationBuilder builder,
        bool validateAmbientDaprTools = false,
        string? ambientDaprHome = null,
        Func<System.Diagnostics.ProcessStartInfo, TimeSpan, CancellationToken, Task<CompositionProcessResult>>? ambientDaprProbeRunner = null,
        Func<string, bool>? ambientDaprFileExists = null)
    {
        bool timesheets = builder.Configuration.GetValue<bool>("Platform:Timesheets:Enabled");
        if (timesheets && (!builder.Environment.IsDevelopment() || !builder.ExecutionContext.IsRunMode))
            throw new InvalidOperationException("Hexalith.Timesheets: Platform:Timesheets:Enabled requires a Development run. A qualified release and production profile are unavailable.");
        if (!builder.Environment.IsDevelopment())
            throw new InvalidOperationException("Platform declaration composition requires a Development host. A production profile is unavailable.");
        string? active = builder.Configuration["Platform:ActiveModule"];
        if (active is not null && string.IsNullOrWhiteSpace(active)) throw new InvalidDataException("Platform:ActiveModule: module identity is empty.");
        string? declaration = builder.Configuration["Platform:DeclarationPath"];
        if (declaration is not null && string.IsNullOrWhiteSpace(declaration)) throw new InvalidDataException("Platform:DeclarationPath: declaration path is empty.");
        string completeManifest = Path.GetFullPath(Path.Combine(builder.AppHostDirectory, PlatformDeclarationSet.CompleteManifest));
        if (active == PlatformDeclarationSet.CompleteModule && declaration is null)
            declaration = completeManifest;
        bool isCompleteManifest = declaration is not null && string.Equals(
            Path.GetFullPath(declaration),
            completeManifest,
            OperatingSystem.IsWindows() ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal);
        string? mappingPath = builder.Configuration["Platform:SourceMapping:Path"] ?? Environment.GetEnvironmentVariable("HEXALITH_SOURCE_MAPPING_PATH");
        string? hash = builder.Configuration["Platform:SourceMapping:Hash"] ?? Environment.GetEnvironmentVariable("HEXALITH_SOURCE_MAPPING_HASH");
        SourceMapping mapping = mappingPath is null
            ? WorkspaceRootResolver.ResolveAsync(declaration ?? Path.Combine(builder.AppHostDirectory, "hexalith-platform.json"), WorkspaceMode.Source, CancellationToken.None).GetAwaiter().GetResult()
            : SourceMapping.LoadVerified(mappingPath, hash ?? string.Empty);
        Compose(builder, new PlatformCompositionOptions
        {
            PlatformRoot = builder.AppHostDirectory,
            Mapping = mapping,
            ActiveModule = active,
            DeclarationPaths = declaration is null ? [] : [declaration],
            TimesheetsEnabled = timesheets,
            UseGeneratedRealm = !timesheets && (active == PlatformDeclarationSet.CompleteModule || isCompleteManifest || (active is null && declaration is null)),
            EventStoreSeedProject = builder.Configuration["Platform:EventStoreSeedProject"],
            EnvironmentId = builder.Configuration["Platform:EnvironmentId"],
            UsePrebuiltProjects = builder.Configuration.GetValue<bool>("Platform:UsePrebuiltProjects"),
            ValidateAmbientDaprTools = validateAmbientDaprTools,
            AmbientDaprHome = ambientDaprHome,
            AmbientDaprProbeRunner = ambientDaprProbeRunner ?? CompositionProcess.RunAsync,
            AmbientDaprFileExists = ambientDaprFileExists ?? File.Exists,
        }, foldersProbe: null);
    }

    /// <summary>Composes the key-bearing Builds runner handoff, keeping its package-mode gateway seed.</summary>
    public static void ComposeRun(IDistributedApplicationBuilder builder, CompositionRunPlan plan, string signingKey, string? seedProject)
    {
        ArgumentNullException.ThrowIfNull(builder);
        ArgumentNullException.ThrowIfNull(plan);
        if (plan.PreparedNativeBuild is not null || PlatformPreparedNativeBuild.SelectsProjects(plan)) throw PlatformPreparedNativeBuild.Refusal();
        ComposeRun(builder, plan, signingKey, seedProject, static options => options);
    }

    /// <summary>Composes the owner-verified native Release outputs selected by the Builds runner.</summary>
    public static void ComposePreparedRun(IDistributedApplicationBuilder builder, CompositionRunPlan plan, string signingKey, string? seedProject)
    {
        ArgumentNullException.ThrowIfNull(builder);
        ArgumentNullException.ThrowIfNull(plan);
        if (plan.PreparedNativeBuild is null || plan.SourceMapping?.Mode != WorkspaceMode.Package
            || (plan.PlatformActiveModule != "parties" && !PlatformPreparedNativeBuild.SelectsProjects(plan))
            || plan.SelectedTest is null || plan.SelectedTests.Count == 0
            || !builder.Environment.IsDevelopment() || !builder.ExecutionContext.IsRunMode
            || plan.CandidatePolicy is not null || plan.QualificationOwners is not null)
            throw PlatformPreparedNativeBuild.Refusal();
        if (PlatformPreparedNativeBuild.SelectsProjects(plan))
            CompositionPreparedNativeBuild.Verify(plan, signingKey, required: true);
        ComposeRun(builder, plan, signingKey, seedProject, static options => options);
    }

    internal static void ComposeRun(IDistributedApplicationBuilder builder, CompositionRunPlan plan, string signingKey, string? seedProject, Func<PlatformCompositionOptions, PlatformCompositionOptions> configureOptions, Func<bool>? isRetentionHostOperatingSystemSupported = null)
    {
        var foldersProbe = SelectFoldersProbe(builder, plan);
        PlatformQualificationOwnerProof? ownerProof = plan.QualificationOwners is not null || plan.QualificationOwnersBinding is not null
            ? PlatformQualificationOwnerProof.Create(plan, signingKey) : null;
        SourceMapping mapping = plan.SourceMapping ?? throw new InvalidDataException("Platform v2 composition requires the command-resolved source mapping.");
        string root = mapping.PlatformIdentity?.PlatformPath ?? mapping.Entries.Single(e => e.Identity == "Hexalith.Platform").Path!;
        bool timesheets = PlatformTimesheetsBinding.SelectRun(plan, root, builder.Configuration.GetValue<bool>("Platform:Timesheets:Enabled"));
        bool complete = plan.PlatformActiveModule == PlatformDeclarationSet.CompleteModule;
        bool developmentRun = builder.Environment.IsDevelopment() && builder.ExecutionContext.IsRunMode;
        bool projectsPackage = plan.PreparedNativeBuild is not null && PlatformPreparedNativeBuild.SelectsProjects(plan);
        bool useGeneratedRealm = complete || (!timesheets && developmentRun && (projectsPackage || SelectsProjectsNativeRealm(plan, developmentRun)));
        if (!useGeneratedRealm) ArgumentException.ThrowIfNullOrWhiteSpace(signingKey);
        Dictionary<string, string> configuration = new(StringComparer.Ordinal);
        if (plan.PlatformActiveModule == PlatformFixturePackageQualification.Module && mapping.Mode == WorkspaceMode.Package)
            configuration[PlatformFixturePackageQualification.MarkerKey] = PlatformFixturePackageQualification.Marker;

        PlatformCompositionOptions options = new()
        {
            PlatformRoot = root, Mapping = mapping, DeclarationPaths = plan.PlatformDeclarationPaths,
            QualificationOwners = plan.QualificationOwners ?? [], QualificationOwnerProof = ownerProof,
            ActiveModule = plan.PlatformActiveModule, EventStoreSeedProject = seedProject, Configuration = configuration, RunPlan = plan,
            TimesheetsEnabled = timesheets, RetentionProfile = PlatformRetentionProfile.Select(plan, root, isRetentionHostOperatingSystemSupported),
            RunnerSigningKey = useGeneratedRealm ? null : signingKey, CompleteRunner = complete, UseGeneratedRealm = useGeneratedRealm,
        };
        if (plan.CandidatePolicy is not null)
            options = options with { CandidateProof = PlatformCandidateProof.Authenticate(options, signingKey, developmentRun) };
        if (mapping.Mode == WorkspaceMode.Package && plan.PlatformActiveModule == "parties")
        {
            options = options with { PartiesRunProof = PlatformPartiesRunProof.Create(options, signingKey) };
            if (PlatformCurrentOwnerProof.SelectsIntegration(options))
            {
                var declarations = PlatformDeclarationSet.Load(options);
                PlatformPartiesPackageCatalogQualification.Bind(options, declarations, PlatformServerBindings.Resolve(options, declarations), developmentRun);
                var current = plan.PreparedNativeBuild is null
                    ? PlatformCurrentOwnerProof.Create(options, signingKey, developmentRun)
                    : PlatformCurrentOwnerProof.CreatePrepared(options, signingKey);
                options = options with { CurrentOwnerProof = current, PartiesRunProof = current.Parent };
            }
        }
        if (CompositionFixtureProducer.RequiresProof(plan) || plan.FixtureProducerBinding is not null)
            options = options with { FixturePackageProof = PlatformFixturePackageQualification.Authenticate(options, signingKey) };

        Compose(builder, configureOptions(options), foldersProbe);
    }

    internal static PlatformLocalRealm.FoldersProbeEnrollment? SelectFoldersProbe(IDistributedApplicationBuilder builder, CompositionRunPlan? plan,
        string? localSettingsPath = null)
    {
        // Builds intentionally scrubs arbitrary variables before starting the AppHost. Keep this dedicated
        // operator-owned input outside the checkout and never add its contents to general host configuration.
        string? explicitOptIn = builder.Configuration[FoldersProbeSetting];
        if (explicitOptIn is not null && !IsEnabled(explicitOptIn)) return null;

        bool eligible = builder.Environment.IsDevelopment() && builder.ExecutionContext.IsRunMode
            && plan is { Schema: CompositionRunPlan.SupportedSchema, PlatformActiveModule: PlatformDeclarationSet.CompleteModule,
                IsPlatformComposition: true, SelectedTest: null, SelectedTests.Count: 0, CandidatePolicy: null,
                QualificationOwners: null, QualificationOwnersBinding: null, FixtureProducerBinding: null,
                PreparedNativeBuild: null, PreparedNativeBuildBinding: null, ExecutionTiming: null }
            && CompositionRunPlanFactory.IsRunId(plan.RunId)
            && TenantCanonicalizer.TryCanonicalize(plan.TenantNamespace, out string canonicalTenant) && canonicalTenant == plan.TenantNamespace
            && !new[] { "Hosted", "Works", "Agents", "Timesheets" }.Any(profile =>
                bool.TryParse(builder.Configuration[$"Platform:{profile}:Enabled"], out bool enabled) && enabled);
        if (explicitOptIn is not null && !eligible) throw new InvalidDataException(FoldersProbeProfileRefusal);

        IConfigurationRoot? local = null;
        try
        {
            string? Setting(string key) => builder.Configuration[key] ?? (local ??= LoadLocalSettings())?[key];

            if (explicitOptIn is null && !IsEnabled(Setting(FoldersProbeSetting), refuseInvalid: eligible)) return null;
            if (!eligible) throw new InvalidDataException(FoldersProbeProfileRefusal);

            string? password = Setting("Parameters:" + PlatformLocalRealm.FoldersProbeEnrollment.PasswordParameter);
            if (string.IsNullOrWhiteSpace(password))
                throw new InvalidDataException(FoldersProbeCredentialRefusal);
            return new PlatformLocalRealm.FoldersProbeEnrollment(password);
        }
        finally
        {
            (local as IDisposable)?.Dispose();
        }

        static bool IsEnabled(string? value, bool refuseInvalid = true)
        {
            if (value is null) return false;
            if (bool.TryParse(value, out bool parsed)) return parsed;
            if (!refuseInvalid) return false;
            throw new InvalidDataException("Platform:FoldersProbe:Enabled must be true or false.");
        }

        IConfigurationRoot? LoadLocalSettings()
        {
            string path;
            try
            {
                path = localSettingsPath ?? PathHelper.GetSecretsPathFromSecretsId(FoldersProbeUserSecretsId);
            }
            catch (InvalidOperationException) when (localSettingsPath is null)
            {
                // .NET cannot find a per-user root. There is no optional local store to read.
                return null;
            }
            try
            {
                using FileStream stream = File.OpenRead(path);
                return new ConfigurationBuilder().AddJsonStream(stream).Build();
            }
            catch (Exception error) when (error is FileNotFoundException or DirectoryNotFoundException)
            {
                return null;
            }
            catch (Exception error) when (error is IOException or UnauthorizedAccessException or FormatException or JsonException)
            {
                if (eligible || explicitOptIn is not null)
                    throw new InvalidDataException("Platform:FoldersProbe:Enabled could not read the local probe settings.");
                return null;
            }
        }
    }

    /// <summary>Identifies the exact Projects source probe that needs the run-owned OIDC realm.</summary>
    /// <param name="plan">The runner-owned composition plan.</param>
    /// <param name="developmentRun">Whether this is a local Development run.</param>
    /// <returns>Whether this probe requires the generated realm.</returns>
    internal static bool SelectsProjectsNativeRealm(CompositionRunPlan plan, bool developmentRun) =>
        developmentRun
        && plan.SourceMapping?.Mode == WorkspaceMode.Source
        && plan.PlatformActiveModule == "projects"
        && plan.SelectedTest is
        {
            ModuleId: "projects",
            Name: "durable-story-7-1",
            Executor: "mtp",
            Entry: "tests/Hexalith.Projects.Platform.IntegrationTests/Hexalith.Projects.Platform.IntegrationTests.csproj",
            Mode: "source",
        } selected
        && plan.SelectedTests.Count == 1
        && plan.SelectedTests[0] == selected;

    /// <summary>Creates the runner-scoped input bindings that are kept in memory for the selected servers.</summary>
    internal static Dictionary<string, string> RunnerConfiguration(string signingKey, bool useGeneratedRealm, IEnumerable<string> servers)
    {
        ArgumentNullException.ThrowIfNull(servers);
        Dictionary<string, string> configuration = new(StringComparer.Ordinal);
        if (useGeneratedRealm)
        {
            foreach (string server in servers)
                if (string.IsNullOrWhiteSpace(server))
                    throw new ArgumentException("Server identity cannot be null or whitespace.", nameof(servers));
            return configuration;
        }

        ArgumentException.ThrowIfNullOrWhiteSpace(signingKey);
        string validAudiences = JsonSerializer.Serialize(new[] { CompositionEnvironment.TokenAudience });
        foreach (string server in servers)
        {
            if (string.IsNullOrWhiteSpace(server))
                throw new ArgumentException("Server identity cannot be null or whitespace.", nameof(servers));
            configuration[server + "/Authentication:JwtBearer:SigningKey"] = signingKey;
            configuration[server + "/Authentication:JwtBearer:Issuer"] = CompositionEnvironment.TokenIssuer;
            configuration[server + "/Authentication:JwtBearer:Audience"] = CompositionEnvironment.TokenAudience;
            configuration[server + "/Authentication:JwtBearer:ValidAudiences"] = validAudiences;
            if (server is "tenants/domain" or "tenants/api")
            {
                configuration[server + "/EventStore:Authentication:SigningKey"] = signingKey;
                configuration[server + "/EventStore:Authentication:Issuer"] = CompositionEnvironment.TokenIssuer;
                configuration[server + "/EventStore:Authentication:Audience"] = CompositionEnvironment.TokenAudience;
                configuration[server + "/Jwt:SigningKey"] = signingKey;
            }
        }
        return configuration;
    }

    /// <summary>Retains the exact verified ordinary Parties runner snapshot, including dynamically evaluated reader versions.</summary>
    internal static void MaterializeSourceMapping(PlatformCompositionOptions options, string workspace)
    {
        if ((options.CompleteRunner || options.CandidateProof?.Matches(options) == true) && options.Mapping.Mode == WorkspaceMode.Package)
        {
            if (workspace != options.RunPlan!.Workspace) throw new InvalidDataException("The package snapshot does not belong to the selected run.");
            _ = SourceMapping.LoadVerified(Path.Combine(workspace, "source-mapping", "mapping.json"), options.Mapping.ContentHash);
            return;
        }
        if (options.Mapping.Mode == WorkspaceMode.Package && options.RunPlan?.PlatformActiveModule == "parties")
        {
            if (workspace != options.RunPlan.Workspace || (options.PartiesRunProof?.Matches(options) != true && options.CurrentOwnerProof?.Matches(options) != true))
                throw new InvalidDataException("The ordinary Parties package snapshot requires its unchanged trusted parent proof.");
            return;
        }
        if (PlatformFixturePackageQualification.Selects(options))
        {
            if (workspace != options.RunPlan?.Workspace || options.FixturePackageProof?.Matches(options) != true)
                throw PlatformFixturePackageQualification.Refusal();
            _ = SourceMapping.LoadVerified(Path.Combine(workspace, "source-mapping", "mapping.json"), options.Mapping.ContentHash);
            return;
        }
        if (options.Mapping.Mode == WorkspaceMode.Package && options.Mapping.HasGit && options.QualificationOwnerProof?.Matches(options) == true)
        {
            if (workspace != options.RunPlan!.Workspace) throw new InvalidDataException("The EventStore package snapshot does not belong to this run.");
            _ = SourceMapping.LoadVerified(Path.Combine(workspace, "source-mapping", "mapping.json"), options.Mapping.ContentHash);
            return;
        }
        SourceMappingMaterializer.WriteAsync(options.Mapping, workspace, CancellationToken.None).GetAwaiter().GetResult();
    }

    /// <summary>Adds exactly the prepared environment, with owner readiness and lifecycle metadata.</summary>
    public static void Compose(IDistributedApplicationBuilder builder, PlatformCompositionOptions options)
    {
        ArgumentNullException.ThrowIfNull(builder);
        _ = SelectFoldersProbe(builder, plan: null);
        Compose(builder, options, foldersProbe: null);
    }

    private static void Compose(IDistributedApplicationBuilder builder, PlatformCompositionOptions options, PlatformLocalRealm.FoldersProbeEnrollment? foldersProbe)
    {
        ArgumentNullException.ThrowIfNull(builder);
        ArgumentNullException.ThrowIfNull(options);
        if (options.TimesheetsEnabled && (!builder.Environment.IsDevelopment() || !builder.ExecutionContext.IsRunMode))
            throw new InvalidOperationException("Hexalith.Timesheets: Platform:Timesheets:Enabled requires a Development run. A qualified release and production profile are unavailable.");
        PlatformTimesheetsBinding.ValidateMode(options);
        if (options.UsePrebuiltProjects && (!builder.Environment.IsDevelopment() || options.Mapping.Mode != WorkspaceMode.Source))
            throw new InvalidDataException("Prebuilt owner launches require the explicit Development/source verification lane.");
        if (options.RetentionProfile is not null)
        {
            options.RetentionProfile.EnsureSupportedHostOperatingSystem();
            if (!builder.Environment.IsDevelopment() || options.Mapping.Mode != WorkspaceMode.Source || options.RunPlan is null)
                throw new InvalidDataException("The PostgreSQL retention experiment requires a runner-owned Development source run.");
        }
        HashSet<IResource> existingResources = [.. builder.Resources];
        var declarations = PlatformDeclarationSet.Load(options);
        if (options.CompleteRunner) PlatformDeclarationSet.ValidateCompleteRunner(options, declarations);
        if (declarations.Any(module => PlatformDeclarationSet.Id(module.Declaration) == "conversations"))
        {
            // Only the domain consumes operator-provisioned Party bindings and history-reader credentials.
            var scoped = options.Configuration.ToDictionary(StringComparer.Ordinal);
            foreach (string key in new[] { "Conversations:Pilot:HumanPartyBindings", "Authentication:WorkloadJwtBearer:Authority",
                "Authentication:WorkloadJwtBearer:Issuer", "EventStore:Authentication:Authority", "EventStore:Authentication:TokenEndpoint",
                "EventStore:Authentication:ClientId", "EventStore:Authentication:ClientSecret" })
                if (builder.Configuration["Platform:Conversations:Domain:" + key] is { Length: > 0 } value)
                    scoped["conversations/domain/" + key] = value;
            const string partyKey = "Conversations:Pilot:HumanPartyBindings";
            var partySection = builder.Configuration.GetSection("Platform:Conversations:Domain:" + partyKey);
            if (partySection.Value is null && partySection.GetChildren().Any())
            {
                var bindings = partySection.Get<Dictionary<string, string>[]>();
                scoped["conversations/domain/" + partyKey] = JsonSerializer.Serialize(bindings);
            }
            options = options with { Configuration = scoped };
        }
        if (options.Mapping.Mode == WorkspaceMode.Package && options.ActiveModule == "parties"
            && PlatformCurrentOwnerProof.SelectsIntegration(options) && options.CurrentOwnerProof?.Matches(options) != true)
            throw new InvalidDataException("The Parties integration profile requires its authenticated and sealed Release owner.");
        PlatformDaprBindings dapr = PlatformDaprBindings.Resolve(declarations, options.RetentionProfile);
        IReadOnlyList<PlatformServerBinding> servers = PlatformServerBindings.Resolve(options, declarations, dapr);
        IReadOnlyList<PlatformServerBinding> catalogParticipants = PlatformRoutingCatalogBootstrap.ResolveParticipants(options, servers, dapr);
        bool eventStorePackageTest = options.ActiveModule == "eventstore" && options.RunPlan?.SelectedTest is { Mode: "package" };
        bool fixturePackageTest = PlatformFixturePackageQualification.Selects(options);
        var packageLock = options.CompleteRunner && options.Mapping.Mode == WorkspaceMode.Package
            ? PlatformPackageCatalogQualification.RequireCompletePackages(options, declarations, builder.Environment.IsDevelopment() && builder.ExecutionContext.IsRunMode)
            : null;
        bool projectsPackageTest = options.RunPlan?.PreparedNativeBuild is not null && PlatformPreparedNativeBuild.SelectsProjects(options.RunPlan);
        if (projectsPackageTest)
            servers = PlatformPackageCatalogQualification.BindProjects(options, declarations, servers, builder.Environment.IsDevelopment() && builder.ExecutionContext.IsRunMode);
        string? realmContainerRunId = null;
        if ((options.UseGeneratedRealm || options.CandidateProof?.Memories == true) && servers.FirstOrDefault(server => server.Image is not null) is { } containerOwner)
        {
            if ((packageLock is null && !projectsPackageTest && options.CandidateProof?.Memories != true) || options.RunPlan is not { } packageRun || !CompositionRunPlanFactory.IsRunId(packageRun.RunId))
                throw new InvalidDataException($"{containerOwner.Module.Source}: {containerOwner.AppId}: the generated local realm is on host loopback. Container issuer access requires an authenticated Development package runner.");
            PlatformRealmTransport.RequireHostResolution();
            realmContainerRunId = packageRun.RunId;
        }
        if (packageLock is null && !projectsPackageTest && options.Mapping.Mode == WorkspaceMode.Package && (catalogParticipants.Count > 0 || eventStorePackageTest || options.ActiveModule == "parties" || fixturePackageTest))
        {
            servers = PlatformPackageCatalogQualification.Bind(options, declarations, servers, builder.Environment.IsDevelopment() && builder.ExecutionContext.IsRunMode);
            catalogParticipants = PlatformRoutingCatalogBootstrap.ResolveParticipants(options, servers, dapr);
        }
        Dictionary<string, string> preparedOwners = servers.Where(server => server.CandidateEntry is not null)
            .ToDictionary(server => server.ResourceId, server => server.CandidateEntry!, StringComparer.Ordinal);
        if (options.RunPlan?.PreparedNativeBuild is not null)
        {
            foreach (PlatformServerBinding server in servers.Where(server => server.ProjectPath is not null))
                preparedOwners.Add(server.ResourceId, server.ResourceId switch
                {
                    "eventstore" => PlatformPreparedNativeBuild.EventStoreEntry(options, server),
                    "projects" when projectsPackageTest => PlatformPreparedNativeBuild.ProjectsEntry(options, server),
                    "parties" when options.CurrentOwnerProof is not null => PlatformPreparedNativeBuild.Entry(options, "owner.parties"),
                    _ => throw PlatformPreparedNativeBuild.Refusal(),
                });
        }

        bool runBoundImages = options.CompleteRunner || options.CandidateProof?.Matches(options) == true || projectsPackageTest || options.PartiesRunProof is not null || options.QualificationOwnerProof is not null || fixturePackageTest;
        servers = servers.Select(server => server.Image is null ? server : PreflightImage(server)).ToArray();

        PlatformServerBinding PreflightImage(PlatformServerBinding server)
        {
            if (runBoundImages)
            {
                var resolved = PlatformReleasedImages.Resolve(options, server);
                if (fixturePackageTest) PlatformFixturePackageQualification.VerifyImage(resolved);
                return resolved;
            }
            IEnumerable<string> arguments = ["manifest", "inspect", server.Image!];
#if HEXALITH_PLATFORM_LOCAL_PACKAGE_QUALIFICATION
            arguments = PlatformLoopbackRegistryProbe.Arguments(server.Image!, options.Mapping.Mode, builder.Environment.IsDevelopment());
#endif
            System.Diagnostics.ProcessStartInfo probe = CompositionProcess.CreateStartInfo("docker", arguments, options.PlatformRoot, null);
            CompositionProcessResult result = options.ImageProbeRunner(probe, TimeSpan.FromSeconds(20), CancellationToken.None).GetAwaiter().GetResult();
            if (result.ExitCode != 0 || result.TimedOut) throw new InvalidDataException($"{server.Module.Source}: {PlatformDeclarationSet.Id(server.Module.Declaration)}/{server.ServerId}: image '{server.Image}' is unavailable from its released registry.");
            return server;
        }

        string components = options.ComponentsDirectory ?? Path.Combine(options.PlatformRoot, "DaprComponents", "reference");
        string? selectedDaprHome = PlatformAmbientDaprPreflight.ResolveSelectedDaprHome(options.RunPlan?.DaprHome);
        string ambientDaprHome = options.AmbientDaprHome ?? Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        string daprHome = selectedDaprHome ?? ambientDaprHome;
        bool hasMemories = servers.Any(server => PlatformDeclarationSet.Id(server.Module.Declaration) == "memories");
        bool hasGateway = servers.Any(server => server.ResourceId == "eventstore");
        if (options.UseGeneratedRealm && !hasGateway)
            throw new InvalidDataException("eventstore: the generated local realm requires the eventstore gateway.");
        bool hasTimesheets = servers.Any(server => server.ResourceId == "timesheets");
        PlatformServerBinding? projectsServer = servers.SingleOrDefault(server => server.ResourceId == "projects");
        string rendered = options.RunPlan is null ? Path.Combine(Path.GetTempPath(), "hexalith-platform", Guid.NewGuid().ToString("N")) : Path.Combine(options.RunPlan.Workspace, "platform-components");
        string[] checkouts = options.Mapping.Entries.Select(entry => entry.Path).OfType<string>().ToArray();
        // Refuse a misplaced certificate parent before this attempt claims ports or writes run state.
        _ = DaprSelfHostedMtls.ResolveCertificateParent(builder, options.PlatformRoot, rendered, checkouts);
        string? retentionDiagnostics = options.RetentionProfile is not null ? RetentionDiagnosticsPath(options) : null;
        PlatformAmbientDaprPreflight.ValidateIfAmbient(
            options.ValidateAmbientDaprTools,
            builder.ExecutionContext.IsRunMode,
            selectedDaprHome,
            ambientDaprHome,
            options.AmbientDaprProbeRunner,
            options.AmbientDaprFileExists,
            isRunnerOwned: options.RunPlan is not null);
        if (options.RetentionProfile is { } retentionObserver) builder.Services.AddSingleton<ICompositionTestObservationProvider>(retentionObserver);
        CompositionWorkspace.CreatePrivateDirectory(Path.GetDirectoryName(rendered)!);
        CompositionWorkspace.CreatePrivateDirectory(rendered);
        PlatformRoutingCatalogBootstrap? catalog = null;
        List<string> generatedSecrets = [];
        if (!string.IsNullOrEmpty(options.RunnerSigningKey)) generatedSecrets.Add(options.RunnerSigningKey);
        generatedSecrets.AddRange(PlatformCompositionWorkspace.ExtractSensitiveValues(servers.SelectMany(static server => server.Environment)));
        string? externalCertificates = null;
        try
        {
            CompositionRunPorts localPorts = AllocateOwnedSecondaryPorts(Math.Max(1, servers.Count(server => server.ResourceId != "eventstore")), options.RunPlan);
            int redisPort = options.RunPlan?.Ports.Redis ?? localPorts.Redis;
            int vectorPort = localPorts.UiHttp;
            int sentryPort = localPorts.PlacementHealth;
            int placementPort = options.RunPlan?.Ports.Placement ?? localPorts.Placement;
            int schedulerPort = options.RunPlan?.Ports.Scheduler ?? localPorts.Scheduler;
            string sentryAddress = "localhost:" + sentryPort;
            string placementAddress = "localhost:" + placementPort;
            string schedulerAddress = "localhost:" + schedulerPort;
            string discovery = options.RunPlan is null
                ? CompositionDaprComponentRenderer.RenderConfiguration("platform-" + Path.GetFileName(rendered), rendered)
                : File.ReadAllText(options.RunPlan.DaprConfigPath);
            if (options.RetentionProfile is { } retentionDiscovery) discovery = retentionDiscovery.ConfigureDiscovery(discovery);
            string mappingWorkspace = options.RunPlan?.Workspace ?? rendered;
            MaterializeSourceMapping(options, mappingWorkspace);
            catalog = PlatformRoutingCatalogBootstrap.Create(options, servers, dapr, rendered, packageLock);
            if (runBoundImages && servers.Any(server => server.ImageDigest is not null))
                builder.Services.AddSingleton<ICompositionRunPreparation>(_ => new PlatformReleasedImages(options, servers, catalog?.Directory ?? rendered));
            if (options.FixturePackageProof is { } fixtureProof)
            {
                if (catalog is null || options.RunPlan is null) throw PlatformFixturePackageQualification.Refusal();
                builder.Services.AddSingleton<ICompositionRunPreparation>(_ => new PlatformFixtureHostPreparation(options.RunPlan, fixtureProof.Producer, catalog.Directory));
            }
            IResourceBuilder<IDaprComponentResource>? memoriesOperator = null;
            bool memoriesCandidate = options.CandidateProof?.Memories == true;
            PlatformLocalRealm.RealmResource? workloadRealm = null;
            IPlatformOperatorCredentials? candidateCredentials = null;
            if (memoriesCandidate)
            {
                var plan = options.RunPlan!;
                if (options.UseGeneratedRealm || catalog is null) throw new InvalidDataException("Missing private Memories catalog.");
                var workload = PlatformLocalRealm.PrepareDevelopment(declarations, localPorts.EventStoreHttp, plan.TenantNamespace,
                    catalog.GatewayQueryDomains, containerRunId: realmContainerRunId, memoriesCandidate: true);
                workloadRealm = workload.AddResource(builder, rendered, plan.RunId);
                var access = catalog.TenantBootstrapAccess;
                candidateCredentials = new PlatformRunnerOperatorCredentials(options.RunnerSigningKey!, "g4-operator-" + plan.RunId,
                    access.Issuer, access.AppId, (workloadRealm.Authority, workload.Secret(access.AppId),
                        workload.Transport is { } transport ? transport.CreateHostHandler : null));
                if (workload.Transport is null)
                    workloadRealm.Keycloak.WithContainerRuntimeArgs("--label", $"{CompositionEnvironment.ContainerRunLabel}={plan.RunId}");
            }
            if (catalog is not null && options.RunPlan is not null && (options.RunPlan.SelectedTest?.ModuleId == "parties" || memoriesCandidate))
            {
                PlatformServerBinding memories = servers.Single(server => server.ResourceId == "memories");
                string operatorComponent = PlatformMemoriesTestProvisioning.WriteComponent(options.RunPlan, rendered, memories.AppId, DateTimeOffset.UtcNow);
                memoriesOperator = builder.AddDaprComponent(PlatformMemoriesTestProvisioning.Store, PlatformMemoriesTestProvisioning.StoreType,
                    new DaprComponentOptions { LocalPath = operatorComponent });
                builder.Services.AddSingleton<ICompositionRunPreparation>(_ => new PlatformNativeTestPreparation(options.RunPlan, catalog.Directory,
                    servers.Single(server => server.ResourceId == "eventstore").Environment["Authentication__JwtBearer__SigningKey"], catalog.TenantBootstrapAccess,
                    memories, catalog.ExpectedHosts, options, candidateCredentials));
            }
            options.RetentionProfile?.Prepare(rendered, localPorts.Redis);
            if (options.RetentionProfile is { } preparedRetention)
            {
                preparedRetention.RegisterProcessExitCleanup();
                generatedSecrets.AddRange(preparedRetention.SensitiveValues);
            }
            PlatformLocalRealm.RealmResource? realm = null;
            PlatformLocalRealm.PreparedRealm? preparedRealm = null;
            Func<HttpMessageHandler>? realmHostHandler = null;
            PlatformRealmOperator? realmOperator = null;
            PlatformRealmOperatorTokenSource? operatorTokenSource = null;
            if (options.UseGeneratedRealm && hasGateway)
            {
                string tenant = options.RunPlan?.TenantNamespace ?? "platform-local-" + Guid.NewGuid().ToString("N");
                // The instance-only operator gets one optional scope per grant. Only a scheduled Tenants task adds the relay's
                // permissions; otherwise the operator can only request the cutover's global-administrator role.
                IReadOnlyList<PlatformOperatorGrant> operatorGrants = [PlatformOperatorGrant.GlobalAdministrator];
#if HEXALITH_PLATFORM_CANONICAL_SCOPES
                if (PlatformOperatorTaskRelay.SelectTask(options.RunPlan) is not null && catalog?.OperatorTask is { } relayBinding)
                    operatorGrants = relayBinding.Grants;
#endif
                preparedRealm = PlatformLocalRealm.PrepareDevelopment(declarations, localPorts.EventStoreHttp, tenant,
                    catalog?.GatewayQueryDomains, operatorGrants, realmContainerRunId, foldersProbe);
                realm = preparedRealm.AddResource(builder, rendered);
                if (preparedRealm.Transport is null && options.RunPlan is { } realmRun)
                    realm.Keycloak.WithContainerRuntimeArgs("--label", $"{CompositionEnvironment.ContainerRunLabel}={realmRun.RunId}");
                File.WriteAllBytes(Path.Combine(rendered, "realm-instance.json"), JsonSerializer.SerializeToUtf8Bytes(new
                {
                    runId = options.RunPlan?.RunId,
                    issuer = realm.Authority,
                    syntheticTenantId = tenant,
                }));
                // The Builds writer-protocol cutover uses a realm-signed operator token and never falls back to the runner key.
                if (preparedRealm.Transport is { } transport) realmHostHandler = transport.CreateHostHandler;
                realmOperator = new PlatformRealmOperator(new Uri(realm.Authority + "/protocol/openid-connect/token"),
                    preparedRealm.Secret(PlatformRealmOperator.ClientId), realmHostHandler);
                operatorTokenSource = new PlatformRealmOperatorTokenSource(realmOperator, preparedRealm.Transport);
                builder.Services.AddSingleton<ICompositionOperatorTokenSource>(operatorTokenSource);
            }
#if HEXALITH_PLATFORM_CANONICAL_SCOPES
            if (PlatformOperatorTaskRelay.SelectTask(options.RunPlan) is { } operatorTask)
            {
                CompositionRunPlan relayPlan = options.RunPlan!;
                if (catalog?.OperatorTask is not { } operatorBinding)
                    throw new InvalidDataException($"tenants: operator task '{PlatformOperatorTaskBinding.TaskName}' requires the routing catalog's internal bootstrap and synthetic-tenant commands.");
                PlatformTenantBootstrapAccess access = catalog.TenantBootstrapAccess;
                IPlatformOperatorCredentials credentials;
                if (realmOperator is not null)
                {
                    credentials = new PlatformRealmOperatorCredentials(realmOperator, realm!.Authority, access.AppId, preparedRealm!.Secret(access.AppId),
                        PlatformRealmContract.GatewayUserAudience, realmHostHandler);
                }
                else
                {
                    string signingKey = servers.Single(server => server.ResourceId == "eventstore").Environment.GetValueOrDefault("Authentication__JwtBearer__SigningKey") ?? string.Empty;
                    if (signingKey.Length == 0 || access.Issuer.Length == 0)
                        throw new InvalidDataException($"tenants: operator task '{PlatformOperatorTaskBinding.TaskName}' without the generated realm requires the run signing key and Tenants issuer.");
                    credentials = candidateCredentials ?? new PlatformRunnerOperatorCredentials(signingKey, "g4-operator-" + relayPlan.RunId, access.Issuer, access.AppId);
                }

                // The relay writes the task's private invocation and serves it on loopback before readiness.json is written.
                builder.Services.AddSingleton<ICompositionRunPreparation>(_ => new PlatformOperatorTaskRelay(relayPlan, operatorTask, operatorBinding, access, credentials));
            }
#endif
            using ECDsa clockKey = ECDsa.Create(ECCurve.NamedCurves.nistP256);
            string clockKeyMaterial = Convert.ToBase64String(clockKey.ExportPkcs8PrivateKey());
            string markerKeyMaterial = Convert.ToBase64String(RandomNumberGenerator.GetBytes(32));
            generatedSecrets.Add(clockKeyMaterial);
            generatedSecrets.Add(markerKeyMaterial);
            string secrets = Path.Combine(rendered, "secrets.json");
            File.WriteAllText(secrets, JsonSerializer.Serialize(new Dictionary<string, object>
            {
                ["access-telemetry-clock-key"] = clockKeyMaterial,
                ["access-telemetry-marker-key"] = markerKeyMaterial,
            }));
            if (!OperatingSystem.IsWindows()) File.SetUnixFileMode(secrets, UnixFileMode.UserRead | UnixFileMode.UserWrite);
            IReadOnlyDictionary<string, string> daprFiles = dapr.Render(components, redisPort, vectorPort, secrets, discovery, sentryAddress);
            string subscriptionsDirectory = Path.Combine(rendered, "subscriptions");
            bool hasSubscriptions = daprFiles.Keys.Any(file => file.StartsWith("subscription.", StringComparison.Ordinal));
            if (hasSubscriptions) CompositionWorkspace.CreatePrivateDirectory(subscriptionsDirectory);
            foreach (var file in daprFiles) File.WriteAllText(Path.Combine(file.Key.StartsWith("subscription.", StringComparison.Ordinal) ? subscriptionsDirectory : rendered, file.Key), file.Value);
            string sentryConfiguration = Path.Combine(rendered, "sentry.yaml");
            File.WriteAllText(sentryConfiguration, "apiVersion: dapr.io/v1alpha1\nkind: Configuration\nmetadata:\n  name: platform-sentry\nspec:\n  mtls:\n    enabled: true\n    workloadCertTTL: 24h\n");
            if (hasTimesheets) File.WriteAllText(Path.Combine(rendered, "timesheets-readmodels.yaml"), File.ReadAllText(Path.Combine(components, "timesheets-readmodels.yaml")).Replace("localhost:6379", "127.0.0.1:" + redisPort, StringComparison.Ordinal));
            if (projectsServer is not null) File.WriteAllText(Path.Combine(rendered, "projects-conversation-start-setup.yaml"),
                "apiVersion: dapr.io/v1alpha1\nkind: Component\nmetadata:\n  name: projects-conversation-start-setup\nspec:\n  type: state.redis\n  version: v1\n  metadata:\n    - name: redisHost\n      value: \"127.0.0.1:" + redisPort + "\"\n    - name: redisPassword\n      value: \"\"\n    - name: keyPrefix\n      value: \"name\"\nscopes:\n  - " + projectsServer.AppId + "\n");

            string schedulerData = Path.Combine(rendered, "scheduler-data");
            CompositionWorkspace.CreatePrivateDirectory(schedulerData);
            PlatformServerBinding? gatewayBinding = servers.FirstOrDefault(server => server.ResourceId == "eventstore");
            // A composed host keeps the EventStore server's own settings; its generated bindings add only the declared packages.
            string? gatewayContentRoot = gatewayBinding?.ProjectPath is { } gatewayProject
                ? PlatformGatewayConfiguration.Create(preparedOwners.GetValueOrDefault("eventstore")
                    ?? gatewayBinding.EventStoreHost?.ServerProject ?? gatewayProject, rendered, servers, options.FixturePackageProof?.Settings) : null;
            string? gatewayExtensionBindings = !preparedOwners.ContainsKey("eventstore") && gatewayBinding?.EventStoreHost is { } composedHost
                ? PlatformEventStoreExtensionBindings.Write(composedHost, Path.Combine(rendered, "eventstore-extensions")) : null;

            var (sentry, certificates) = DaprSelfHostedMtls.AddSentry(builder, sentryConfiguration, options.PlatformRoot, rendered, sentryPort, options.RetentionProfile is null ? null : PlatformRetentionProfile.RuntimeVersion, checkouts);
            options.RetentionProfile?.BindCertificateDirectory(certificates);
            // An explicitly selected parent can live outside the workspace. Dispose only this run's child.
            if (builder.Configuration["Dapr:Mtls:CertificateDirectory"] is not null)
            {
                externalCertificates = certificates;
                builder.Services.AddSingleton<IHostedService>(_ => new PlatformCompositionWorkspace(certificates));
            }
            string redisData = Path.Combine(rendered, "redis-data");
            CompositionWorkspace.CreatePrivateDirectory(redisData);
            string[] redisReference = CompositionToolchainPins.RedisImageReference.Split('@', 2);
            int colon = redisReference[0].LastIndexOf(':');
            IResourceBuilder<ContainerResource> redis = builder.AddContainer("redis", redisReference[0][..colon], redisReference[0][(colon + 1)..])
                .WithImageSHA256(redisReference[1]["sha256:".Length..])
                .WithBindMount(redisData, "/data")
                .WithArgs("redis-server", "--appendonly", "yes", "--dir", "/data")
                .WithEndpoint(port: redisPort, targetPort: 6379, name: "tcp", scheme: "tcp", isProxied: false);
            if (DaprSelfHostedMtls.ResolveContainerUser() is { } redisUser) redis.WithContainerRuntimeArgs("--user", redisUser);
            PlatformRedisHealthCheck.Attach(builder, redis);
            if (options.RunPlan is { } run) redis.WithContainerName(run.RedisContainerName).WithContainerRuntimeArgs("--label", $"{CompositionEnvironment.ContainerRunLabel}={run.RunId}");
            IResourceBuilder<ContainerResource>? telemetryPostgres = options.RetentionProfile?.AddResource(builder);
            Dictionary<string, IResourceBuilder<IDaprComponentResource>> daprComponents = dapr.ComponentNames.ToDictionary(name => name,
                name => builder.AddDaprComponent(name, dapr.Type(name), new DaprComponentOptions { LocalPath = Path.Combine(rendered, dapr.FileName(name)) }), StringComparer.Ordinal);
            IResourceBuilder<IDaprComponentResource>? timesheetsReadModels = hasTimesheets
                ? builder.AddDaprComponent(PlatformTimesheetsBinding.Component, "state.redis", new DaprComponentOptions { LocalPath = Path.Combine(rendered, "timesheets-readmodels.yaml") }) : null;
            IResourceBuilder<IDaprComponentResource>? projectsConversationStartSetup = projectsServer is not null
                ? builder.AddDaprComponent("projects-conversation-start-setup", "state.redis", new DaprComponentOptions { LocalPath = Path.Combine(rendered, "projects-conversation-start-setup.yaml") }) : null;
            IResourceBuilder<ContainerResource>? vectors = null;
            IResourceBuilder<ContainerResource>? graph = null;
            if (hasMemories)
            {
                vectors = builder.AddContainer("memories-vectors", options.RetentionProfile is null ? "redis/redis-stack" : "docker.io/redis/redis-stack-server", options.RetentionProfile is null ? "latest" : "7.4.0-v8").WithEndpoint(port: vectorPort, targetPort: 6379, name: "tcp", scheme: "tcp", isProxied: false);
                graph = builder.AddContainer("memories-graph", "falkordb/falkordb", options.RetentionProfile is null ? "latest" : "v4.12.0").WithEndpoint(targetPort: 6379, name: "tcp", scheme: "tcp");
                foreach (var store in new[] { (Resource: vectors, Name: "vectors-data"), (Resource: graph, Name: "graph-data") })
                {
                    string data = Path.Combine(rendered, store.Name);
                    CompositionWorkspace.CreatePrivateDirectory(data);
                    store.Resource.WithBindMount(data, "/data").WithEnvironment("REDIS_ARGS", "--appendonly yes");
                    if (DaprSelfHostedMtls.ResolveContainerUser() is { } storeUser) store.Resource.WithContainerRuntimeArgs("--user", storeUser);
                }
                PlatformRedisHealthCheck.Attach(builder, vectors);
                graph.WithEnvironment("FALKORDB_DATA_PATH", "/data");
                PlatformRedisHealthCheck.Attach(builder, graph);
                if (options.RetentionProfile is not null)
                {
                    vectors.WithImageSHA256("798ab84d9f266936b034ab11c4d04a2b8e4b441884c5aa7d17ac951eefdf742a");
                    graph.WithImageSHA256("7927eb194df0fadf70e2deb6c20c8178743ec92aacd739c790f8a35ce5dee613");
                }
                if (options.RunPlan is { } scoped)
                {
                    vectors.WithContainerRuntimeArgs("--label", $"{CompositionEnvironment.ContainerRunLabel}={scoped.RunId}");
                    graph.WithContainerRuntimeArgs("--label", $"{CompositionEnvironment.ContainerRunLabel}={scoped.RunId}");
                }
            }
            if (selectedDaprHome is not null) builder.AddDapr(daprOptions => daprOptions.DaprPath = Path.Combine(daprHome, "tools", OperatingSystem.IsWindows() ? "dapr.exe" : "dapr"));
            var (placement, scheduler) = DaprSelfHostedMtls.AddControlPlane(builder, sentry, certificates, schedulerData, placementPort, schedulerPort, options.RetentionProfile is null ? null : PlatformRetentionProfile.RuntimeVersion);
            if (options.RunPlan is { } securityRun)
                foreach (var control in new[] { sentry, placement, scheduler }) control.WithContainerRuntimeArgs("--label", $"{CompositionEnvironment.ContainerRunLabel}={securityRun.RunId}");
            PlatformFixtureProtection? fixtureProtection = fixturePackageTest ? PlatformFixtureProtection.Attach(builder, options) : null;
            // Standalone Parties debug launches parallel source builds sharing the same transitive projects.
            // Isolate their outputs and delay actor discovery until the applications respond through the proxy.
            bool partiesSourceRun = options.RunPlan?.PlatformActiveModule == "parties" && options.Mapping.Mode == WorkspaceMode.Source;
            Dictionary<string, IResourceBuilder<ProjectResource>> projects = new(StringComparer.Ordinal);
            Dictionary<string, IResourceBuilder<ContainerResource>> containers = new(StringComparer.Ordinal);
            foreach (PlatformServerBinding server in servers)
            {
                if (server.ProjectPath is { } projectPath)
                {
                    IResourceBuilder<ProjectResource> project = builder.AddProject(server.ResourceId, projectPath, launchProfileName: null)
                        .WithAnnotation(new PlatformServerAnnotation(server));
                    if (preparedOwners.TryGetValue(server.ResourceId, out string? preparedEntry))
                    {
                        project.WithAnnotation(new ExecutableAnnotation { Command = "dotnet", WorkingDirectory = Path.GetDirectoryName(preparedEntry)! })
                            .WithArgs(preparedEntry);
                    }
                    else
                    {
                        project.WithAnnotation(new ExecutableAnnotation { Command = "dotnet", WorkingDirectory = Path.GetDirectoryName(projectPath)! })
                            .WithArgs("run", "--project", projectPath, "--configuration", options.Mapping.Mode == WorkspaceMode.Source ? "Debug" : "Release", "--no-launch-profile", "-p:GeneratePackageOnBuild=false");
                        // The signed package payload can be extracted without an executable mode.
                        // Let dotnet run host the managed EventStore payload in the private build directory.
                        if (server.ResourceId == "eventstore" && options.Mapping.Mode == WorkspaceMode.Package && projectPath == options.EventStoreSeedProject)
                            project.WithArgs("-p:UseAppHost=false");
                        if (server.EventStoreHost is not null) project.WithArgs("-p:" + PlatformEventStoreExtensionBindings.BindingsProperty + "=" + gatewayExtensionBindings);
                        if (server.ResourceId == "eventstore" && options.FixturePackageProof is { } fixture)
                        {
                            fixtureProtection!.Configure(project);
                            const string prefix = "Platform__SignedFixtureQualification__";
                            project.WithEnvironment(prefix + "Workspace", options.RunPlan!.Workspace)
                                .WithEnvironment(prefix + "RunId", fixture.Producer.RunId)
                                .WithEnvironment(prefix + "Version", fixture.Producer.Version)
                                .WithEnvironment(prefix + "ArchiveSha256", fixture.Producer.ArchiveSha256)
                                .WithEnvironment(prefix + "LibrarySha256", fixture.Producer.LibrarySha256);
                        }
                        if (options.UsePrebuiltProjects || options.CurrentOwnerProof is not null && server.ResourceId == "parties") project.WithArgs("--no-build", "--no-restore");
                        if (options.RetentionProfile is not null)
                            project.WithArgs("--artifacts-path", RetentionArtifactsPath(options, server));
                        else if (options.CurrentOwnerProof is { } measured && server.ResourceId == "parties")
                            project.WithArgs("--artifacts-path", measured.Artifacts);
                        else if (options.RunPlan is { } buildRun && (buildRun.SelectedTest is not null || options.CompleteRunner || partiesSourceRun))
                            project.WithArgs("--artifacts-path", Path.Combine(buildRun.Workspace, "project-builds", server.ResourceId));
                    }
                    if (server.ResourceId == "timesheets")
                    {
                        project.WithHttpEndpoint(name: "public")
                            .WithHttpEndpoint(name: "internal", isProxied: false)
                            .WithEndpoint("internal", endpoint => { endpoint.IsExternal = false; endpoint.ExcludeReferenceEndpoint = true; })
                            .WithHttpHealthCheck(server.ReadinessEndpoint, endpointName: "public")
                            .WithEnvironment("Timesheets__InternalSurface__Port", project.GetEndpoint("internal").Property(EndpointProperty.TargetPort))
                            .WithArgs("-p:HexalithEventStoreRoot=" + options.Mapping.Entries.Single(entry => entry.Identity.Equals("Hexalith.EventStore", StringComparison.OrdinalIgnoreCase)).Path);
                    }
                    else project.WithHttpEndpoint(port: server.ResourceId == "eventstore" ? options.RunPlan?.Ports.EventStoreHttp : null, name: "http").WithHttpHealthCheck(server.ReadinessEndpoint);
                    ConfigureEnvironment(project, server, options, clockKey);
                    catalog?.Configure(project, server);
                    realm?.ConfigureDevelopment(project, server, builder.Configuration);
                    if (workloadRealm is not null && catalog?.Participates(server) == true)
                    {
                        workloadRealm.ConfigureValidator(project, builder.Configuration, PlatformRealmContract.GatewayUserAudience,
                            server.AppId, workloadOnly: true);
                        if (server.ResourceId == "eventstore")
                            workloadRealm.ConfigureWorkloadIssuer(project, "eventstore", workloadRealm.BoundClients.Contains("eventstore"));
                        if (server.ResourceId == "memories")
                        {
                            if (!workloadRealm.BoundClients.Contains("memories"))
                                throw new InvalidDataException("Missing bound Memories workload.");
                            workloadRealm.ConfigureWorkloadIssuer(project, "memories", allowBindings: true);
                            project.WithEnvironment("Authentication__WorkloadIssuer__LifetimeSeconds", "120")
                                .WithEnvironment("Authentication__JwtBearer__Audience", "memories-api")
                                .WithEnvironment("EventStore__Gateway__AppId", "eventstore")
                                .WithEnvironment("EventStore__CommandGateway__AppId", "eventstore")
                                .WithEnvironment("EventStore__CommandGateway__Audience", "eventstore")
                                .WithEnvironment("Candidate__Tenant", options.RunPlan!.TenantNamespace)
                                .WithEnvironment("Candidate__Isolation", options.RunPlan.ResourceNamespace)
                                .WithEnvironment("Ingestion__OwnershipGeneration", options.RunPlan.RunId)
                                .WithEnvironment("Ingestion__OwnershipWriterExclusionEvidenceId", options.RunPlan.ResourceNamespace);
                        }
                    }
                    if (server.ResourceId == "eventstore") project.WithEnvironment("ASPNETCORE_CONTENTROOT", gatewayContentRoot!);
                    if (PlatformDeclarationSet.Id(server.Module.Declaration) == "memories" && vectors is not null && graph is not null)
                        project.WithEnvironment("ConnectionStrings__redis", ReferenceExpression.Create($"{vectors.GetEndpoint("tcp").Property(EndpointProperty.Host)}:{vectors.GetEndpoint("tcp").Property(EndpointProperty.Port)}")).WithEnvironment("ConnectionStrings__falkordb", ReferenceExpression.Create($"{graph.GetEndpoint("tcp").Property(EndpointProperty.Host)}:{graph.GetEndpoint("tcp").Property(EndpointProperty.Port)}")).WaitFor(vectors).WaitFor(graph);
                    var imports = SourceMappingMaterializer.Environment(options.Mapping, options.CurrentOwnerProof is { } currentMapping && server.ResourceId == "parties" && options.RunPlan?.PreparedNativeBuild is null ? currentMapping.MappingWorkspace : mappingWorkspace);
                    if ((server.EventStoreHost is not null || memoriesCandidate && server.ResourceId == "eventstore") && PlatformRoutingCatalog.CandidateEnvironment(options) is { } candidateEnvironment)
                    {
                        // The composed host owns its internal Platform project edges. Import the run catalog and private feed.
                        imports = candidateEnvironment;
                        string catalogPath = Path.Combine(mappingWorkspace, "source-mapping", "pinned-tree", "Props", "Directory.Packages.props");
                        project.WithArgs("-p:CustomBeforeDirectoryBuildProps=" + catalogPath, "-p:ImportDirectoryPackagesProps=false",
                            "-p:CentralPackageVersionsFileImported=true", "-p:DirectoryPackagesPropsPath=" + catalogPath, "-p:UseHexalithProjectReferences=false");
                    }
                    foreach (KeyValuePair<string, string> pair in imports) project.WithEnvironment(pair.Key, pair.Value);
                    projects.Add(server.ResourceId, project);
                }
                else
                {
                    int separator = server.Image!.LastIndexOf(':');
                    IResourceBuilder<ContainerResource> container = builder.AddContainer(server.ResourceId, server.Image[..separator], server.Image[(separator + 1)..])
                        .WithHttpEndpoint(targetPort: 8080, name: "http")
                        .WithHttpHealthCheck(server.ReadinessEndpoint)
                        .WithAnnotation(new PlatformServerAnnotation(server));
                    if (server.ImageDigest is not null) container.WithImageSHA256(server.ImageDigest);
                    ConfigureEnvironment(container, server, options, clockKey);
                    catalog?.Configure(container, server);
                    realm?.ConfigureDevelopment(container, server, builder.Configuration);
                    if (workloadRealm is not null && catalog?.Participates(server) == true)
                    {
                        workloadRealm.ConfigureValidator(container, builder.Configuration, PlatformRealmContract.GatewayUserAudience,
                            server.AppId, workloadOnly: true);
                        if (workloadRealm.Credentials.ContainsKey(server.AppId))
                            workloadRealm.ConfigureWorkloadIssuer(container, server.AppId, workloadRealm.BoundClients.Contains(server.AppId));
                    }
                    if (catalog?.Participates(server) == true)
                    {
                        string authorityComponent = Path.Combine(rendered, "routing-catalog.yaml");
                        string accessControl = Path.Combine(rendered, "accesscontrol." + server.AppId + ".yaml");
                        container.WithBindMount(catalog.Directory, catalog.Directory)
                            .WithBindMount(authorityComponent, authorityComponent, isReadOnly: true)
                            .WithBindMount(accessControl, accessControl, isReadOnly: true);
                        if (DaprSelfHostedMtls.ResolveContainerUser() is { } applicationUser)
                            container.WithContainerRuntimeArgs("--user", applicationUser);
                    }
                    if (PlatformDeclarationSet.Id(server.Module.Declaration) == "memories" && vectors is not null && graph is not null)
                        container.WithEnvironment("ConnectionStrings__redis", ReferenceExpression.Create($"{vectors.GetEndpoint("tcp").Property(EndpointProperty.Host)}:{vectors.GetEndpoint("tcp").Property(EndpointProperty.Port)}")).WithEnvironment("ConnectionStrings__falkordb", ReferenceExpression.Create($"{graph.GetEndpoint("tcp").Property(EndpointProperty.Host)}:{graph.GetEndpoint("tcp").Property(EndpointProperty.Port)}")).WaitFor(vectors).WaitFor(graph);
                    if (options.RunPlan is not null)
                        container.WithContainerRuntimeArgs("--label", $"{CompositionEnvironment.ContainerRunLabel}={options.RunPlan.RunId}",
                            "--label", $"{PlatformReleasedImages.ResourceLabel}={server.ResourceId}");
                    containers.Add(server.ResourceId, container);
                }
            }
            if (projects.TryGetValue("eventstore", out IResourceBuilder<ProjectResource>? eventStore))
            {
                eventStore.WaitFor(redis);
                if (servers.Any(s => s.AppId == "tenants"))
                    eventStore.WithEnvironment("EventStore__DomainServices__Registrations__wildcard_tenants_v1__AppId", "tenants")
                        .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_tenants_v1__MethodName", "process")
                        .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_tenants_v1__TenantId", "*")
                        .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_tenants_v1__Domain", "tenants")
                        .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_tenants_v1__Version", "v1");
                if (servers.Any(s => s.AppId == "parties"))
                    eventStore.WithEnvironment("EventStore__DomainServices__Registrations__wildcard_party_v1__AppId", "parties")
                        .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_party_v1__MethodName", "process")
                        .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_party_v1__TenantId", "*")
                        .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_party_v1__Domain", "party")
                        .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_party_v1__Version", "v1");
                if (hasTimesheets)
                    eventStore.WithEnvironment("EventStore__DomainServices__Registrations__*|timesheets|v1__AppId", "timesheets")
                        .WithEnvironment("EventStore__DomainServices__Registrations__*|timesheets|v1__MethodName", "process")
                        .WithEnvironment("EventStore__DomainServices__Registrations__*|timesheets|v1__TenantId", "*")
                        .WithEnvironment("EventStore__DomainServices__Registrations__*|timesheets|v1__Domain", "timesheets")
                        .WithEnvironment("EventStore__DomainServices__Registrations__*|timesheets|v1__Version", "v1");
            }
            int sidecarIndex = 0;
            foreach (PlatformServerBinding server in servers)
            {
                CompositionDaprSidecarPorts ports = server.ResourceId == "eventstore"
                    ? new CompositionDaprSidecarPorts(options.RunPlan?.Ports.EventStoreDaprHttp ?? localPorts.EventStoreDaprHttp, options.RunPlan?.Ports.EventStoreDaprGrpc ?? localPorts.EventStoreDaprGrpc, options.RunPlan?.Ports.EventStoreDaprInternalGrpc ?? localPorts.EventStoreDaprInternalGrpc, options.RunPlan?.Ports.EventStoreDaprMetrics ?? localPorts.EventStoreDaprMetrics)
                    : localPorts.ModuleDapr[sidecarIndex++];
                {
                    void Attach<T>(IResourceBuilder<T> resource) where T : IResourceWithEnvironment, IResourceWithEndpoints, IResourceWithWaitSupport
                    {
                        // Under proxied Aspire endpoints, daprd otherwise probes /dapr/config (actor hosts) and
                        // /dapr/subscribe (folders-workers programmatic subscriptions) while parallel source builds are
                        // still compiling and drops actor/subscription discovery forever. Excluded for memories because
                        // Hexalith.Memories.Server tags DaprSidecarHealthCheck with "live", which deadlocks /alive -> daprd.
                        bool discoverViaAppHealth = server.ResourceId == "folders-workers"
                            || ((options.CompleteRunner || options.UseGeneratedRealm || partiesSourceRun)
                                && server.ResourceId is "eventstore" or "memories-access-telemetry" or "parties");
                        resource.WithDaprSidecar(sidecar =>
                        {
                            sidecar.WithOptions(new DaprSidecarOptions { AppId = server.AppId, Config = Path.Combine(rendered, "accesscontrol." + server.AppId + ".yaml"),
                                ResourcesPaths = hasSubscriptions ? ImmutableHashSet.Create(subscriptionsDirectory) : ImmutableHashSet<string>.Empty,
                                AppEndpoint = server.ResourceId == "timesheets" ? "internal" : null,
                                DaprHttpPort = ports.Http, DaprGrpcPort = ports.Grpc, DaprInternalGrpcPort = ports.InternalGrpc, MetricsPort = ports.Metrics,
                                EnableAppHealthCheck = discoverViaAppHealth,
                                AppHealthCheckPath = discoverViaAppHealth ? "/alive" : null,
                                AppHealthProbeInterval = discoverViaAppHealth ? 5 : null,
                                AppHealthProbeTimeout = discoverViaAppHealth ? 2000 : null,
                                PlacementHostAddress = placementAddress,
                                SchedulerHostAddress = schedulerAddress });
                            if (server.ResourceId == "memories" && memoriesOperator is not null) sidecar.WithReference(memoriesOperator);
                            if (server.ResourceId == "timesheets") sidecar.WithReference(timesheetsReadModels!);
                            if (server.ResourceId == "projects") sidecar.WithReference(projectsConversationStartSetup!);
                            foreach (var component in daprComponents.Where(component => dapr.Consumes(component.Key, server.AppId))) sidecar.WithReference(component.Value);
                        }).WaitFor(redis);
                        if (telemetryPostgres is not null && PlatformDeclarationSet.Id(server.Module.Declaration) == "memories") resource.WaitFor(telemetryPostgres);
                        // Host processes share daprd's loopback. Container transport is bound after Toolkit allocates its provider.
                        if (hasGateway && server.ResourceId == "memories" && projects.ContainsKey(server.ResourceId))
                            resource.WithEnvironment("EventStore__CommandGateway__BaseAddress", "http://127.0.0.1:" + ports.Http);
                        else if (hasGateway && PlatformDeclarationSet.Id(server.Module.Declaration) != "eventstore")
                            resource.WithEnvironment("EventStore__CommandGateway__BaseAddress", projects["eventstore"].GetEndpoint("http"));
                        if (hasGateway && server.ResourceId == "conversations")
                            resource.WithEnvironment("Hexalith__Conversations__TenantAccess__GatewayBaseAddress", projects["eventstore"].GetEndpoint("http"));
                        if (hasGateway && server.ResourceId == "tenants-api") resource.WithEnvironment("EventStore__GatewayReadiness__BaseAddress", projects["eventstore"].GetEndpoint("http"));
                        if (catalog is not null && server.ResourceId == "parties") resource.WithEnvironment("Tenants__ReadinessBaseAddress", projects.TryGetValue("tenants", out var tenantProject) ? tenantProject.GetEndpoint("http") : containers["tenants"].GetEndpoint("http"));
                    }
                    if (projects.TryGetValue(server.ResourceId, out IResourceBuilder<ProjectResource>? project)) Attach(project);
                    else Attach(containers[server.ResourceId]);
                }
                IResource resource = projects.TryGetValue(server.ResourceId, out IResourceBuilder<ProjectResource>? p) ? p.Resource : containers[server.ResourceId].Resource;
                IDaprSidecarResource sidecarResource = resource.Annotations.OfType<DaprSidecarAnnotation>().Single().Sidecar;
                DaprSidecarOptionsAnnotation sidecarOptions = sidecarResource.Annotations.OfType<DaprSidecarOptionsAnnotation>().Single();
                sidecarResource.Annotations[sidecarResource.Annotations.IndexOf(sidecarOptions)] = new DaprSidecarOptionsAnnotation(sidecarOptions.Options with { RuntimePath = daprHome, DaprHttpPort = ports.Http, DaprGrpcPort = ports.Grpc, DaprInternalGrpcPort = ports.InternalGrpc, MetricsPort = ports.Metrics });
                if (projects.TryGetValue(server.ResourceId, out IResourceBuilder<ProjectResource>? tokenProject)) tokenProject.WithEnvironment("DAPR_HTTP_ENDPOINT", "http://127.0.0.1:" + ports.Http).WithEnvironment("DAPR_GRPC_ENDPOINT", "http://127.0.0.1:" + ports.Grpc);
                if (options.RetentionProfile is { } retained && PlatformDeclarationSet.Id(server.Module.Declaration) == "memories") retained.Track((IResourceWithEndpoints)resource, ports.Http, server.Environment);
                if (projects.TryGetValue(server.ResourceId, out var securedProject)) DaprSelfHostedMtls.ConfigureSidecar(securedProject, sidecarResource, sentry, certificates, placement, scheduler);
                else DaprSelfHostedMtls.ConfigureSidecar(containers[server.ResourceId], sidecarResource, sentry, certificates, placement, scheduler);
            }
            foreach (PlatformServerBinding server in servers)
            foreach (JsonElement dependency in server.Module.Declaration.GetProperty("identity").GetProperty("dependencies").EnumerateArray())
            foreach (PlatformServerBinding target in servers.Where(s => PlatformDeclarationSet.Id(s.Module.Declaration) == dependency.GetString()))
            {
                // Catalog participants must start together. Workers that wait for the committed
                // gateway cannot be startup prerequisites of a participant in that same cohort.
                if (catalog?.Participates(server) == true && !catalog.Participates(target)) continue;
                if (projects.TryGetValue(server.ResourceId, out IResourceBuilder<ProjectResource>? sourceProject))
                {
                    if (projects.TryGetValue(target.ResourceId, out IResourceBuilder<ProjectResource>? targetProject))
                    {
                        if (catalog?.Participates(server) == true && catalog.Participates(target)) sourceProject.WaitForStart(targetProject);
                        else sourceProject.WaitFor(targetProject);
                    }
                    else if (catalog?.Participates(server) == true && catalog.Participates(target)) sourceProject.WaitForStart(containers[target.ResourceId]);
                    else sourceProject.WaitFor(containers[target.ResourceId]);
                }
                else if (projects.TryGetValue(target.ResourceId, out IResourceBuilder<ProjectResource>? targetProject))
                {
                    if (catalog?.Participates(server) == true && catalog.Participates(target)) containers[server.ResourceId].WaitForStart(targetProject);
                    else containers[server.ResourceId].WaitFor(targetProject);
                }
                else if (catalog?.Participates(server) == true && catalog.Participates(target)) containers[server.ResourceId].WaitForStart(containers[target.ResourceId]);
                else containers[server.ResourceId].WaitFor(containers[target.ResourceId]);
            }
            string? selectedModule = options.ActiveModule ?? options.RunPlan?.SelectedTest?.ModuleId;
            string? infrastructureOwner = declarations.Where(module => PlatformDeclarationSet.Id(module.Declaration) == selectedModule)
                .Select(module => PlatformDeclarationSet.Id(module.Declaration)).SingleOrDefault();
            foreach (IResource resource in builder.Resources.Where(resource => !existingResources.Contains(resource)))
            {
                string name = resource.Name.EndsWith("-dapr-cli", StringComparison.Ordinal) ? resource.Name[..^"-dapr-cli".Length] : resource.Name;
                PlatformServerBinding? declaringServer = servers.SingleOrDefault(server => server.ResourceId == name)
                    ?? builder.Resources.FirstOrDefault(candidate => candidate.Annotations.OfType<DaprSidecarAnnotation>().Any(annotation => ReferenceEquals(annotation.Sidecar, resource)))?.Annotations.OfType<PlatformServerAnnotation>().SingleOrDefault()?.Binding;
                string? owner = declaringServer is not null ? PlatformDeclarationSet.Id(declaringServer.Module.Declaration)
                    : name is "memories-vectors" or "memories-graph" or "memories-retention-postgresql" ? declarations.Where(module => PlatformDeclarationSet.Id(module.Declaration) == "memories").Select(module => PlatformDeclarationSet.Id(module.Declaration)).SingleOrDefault()
                    : name == "projects-conversation-start-setup" ? declarations.Where(module => PlatformDeclarationSet.Id(module.Declaration) == "projects").Select(module => PlatformDeclarationSet.Id(module.Declaration)).SingleOrDefault()
                    : infrastructureOwner;
                resource.Annotations.Add(new PlatformResourceOwnerAnnotation(owner));
                if (resource.Annotations.OfType<DaprSidecarAnnotation>().SingleOrDefault()?.Sidecar is { } ownedSidecar
                    && !builder.Resources.Contains(ownedSidecar))
                    ownedSidecar.Annotations.Add(new PlatformResourceOwnerAnnotation(owner));
            }
            builder.Services.AddSingleton<IDistributedApplicationEventingSubscriber>(new PlatformDaprEndpointSubscriber(servers, certificates, sentryAddress, rendered));
            if (options.RetentionProfile is not null)
            {
                string diagnostics = retentionDiagnostics!;
                builder.Services.AddSingleton<PlatformDaprDiagnostics>(_ => new(diagnostics, servers.Select(server => server.ResourceId).ToArray(),
                    servers.SelectMany(server => server.Environment).Where(pair => pair.Value.Length >= 8).Select(pair => pair.Value).ToArray()));
                builder.Services.AddSingleton<IDistributedApplicationEventingSubscriber>(services => services.GetRequiredService<PlatformDaprDiagnostics>());
                PlatformRetentionProfile retentionProfile = options.RetentionProfile;
                builder.Services.AddSingleton<PlatformRetentionSecretCleanup>(services =>
                    new(retentionProfile, services.GetService<Microsoft.Extensions.Hosting.IHostApplicationLifetime>()));
                builder.Services.AddSingleton<Microsoft.Extensions.Hosting.IHostedService>(services =>
                    services.GetRequiredService<PlatformRetentionSecretCleanup>());
                builder.Services.AddSingleton<IDistributedApplicationEventingSubscriber>(services =>
                    services.GetRequiredService<PlatformRetentionSecretCleanup>());
                builder.Services.AddSingleton<Microsoft.Extensions.Options.IConfigureOptions<Microsoft.Extensions.Hosting.HostOptions>>(services =>
                    services.GetRequiredService<PlatformRetentionSecretCleanup>());
            }
            if (options.RunPlan is null)
            {
                builder.Services.AddSingleton(_ => new PlatformCompositionWorkspace(rendered));
                builder.Services.AddSingleton<Microsoft.Extensions.Hosting.IHostedService>(services => services.GetRequiredService<PlatformCompositionWorkspace>());
            }
            if (options.RunPlan is null && projects.TryGetValue("eventstore", out _))
            {
                string runId = "platform-" + Path.GetFileName(rendered);
                TimeSpan cutoverTimeout = TimeSpan.FromSeconds(CompositionStartupDeadlineResolver.Resolve(declarations, TimeSpan.FromMinutes(10)).TimeoutSeconds);
                // DCP startup can wait on dependent resources; this operation must start before that wait.
                if (options.UseGeneratedRealm)
                {
                    ICompositionOperatorTokenSource tokenSource = operatorTokenSource
                        ?? throw new InvalidOperationException("eventstore: generated local realm operator token source is unavailable.");
                    builder.Services.Insert(0, ServiceDescriptor.Singleton<Microsoft.Extensions.Hosting.IHostedService>(services => new PlatformGatewayStartup(services, runId, string.Empty, rendered, tokenSource, cutoverTimeout)));
                }
                else
                {
                    PlatformServerBinding binding = servers.Single(server => server.ResourceId == "eventstore");
                    builder.Services.Insert(0, ServiceDescriptor.Singleton<Microsoft.Extensions.Hosting.IHostedService>(services => new PlatformGatewayStartup(services, runId, binding.Environment["Authentication__JwtBearer__SigningKey"], rendered, null, cutoverTimeout)));
                }
            }
        }
        catch (Exception failure)
        {
            // The private workspace belongs to this attempt. Retain only sanitized diagnostics and purge generated credentials.
            PlatformCompositionWorkspace.MarkFailed(rendered, failure.Message, generatedSecrets);
            options.RetentionProfile?.CleanupTemporarySecrets();
            if (externalCertificates is not null)
                PlatformCompositionWorkspace.TryDeleteOwnedDirectory(externalCertificates, rendered);
            throw;
        }
    }

    internal static string RetentionArtifactsPath(PlatformCompositionOptions options, PlatformServerBinding server)
    {
        string? runId = options.RunPlan?.RunId;
        string resource = server.ResourceId;
        if (!CompositionRunPlanFactory.IsRunId(runId) || string.IsNullOrEmpty(resource) || resource.Length > 64
            || !char.IsAsciiLetterOrDigit(resource[0]) || resource.Any(character => !char.IsAsciiLetterOrDigit(character) && character != '-'))
            throw new InvalidDataException("Selected retention build outputs require a valid run identity and resource path segment.");
        string owner = CompositionDeclarationClosure.TaskRepositoryRoot(options.Mapping, server.Module);
        return Path.Combine(Path.GetFullPath(owner), "artifacts", "retention", runId!, "build", resource);
    }

    internal static string RetentionDiagnosticsPath(PlatformCompositionOptions options)
    {
        ArgumentNullException.ThrowIfNull(options);
        ArgumentException.ThrowIfNullOrWhiteSpace(options.PlatformRoot);
        ArgumentNullException.ThrowIfNull(options.Mapping);
        if (options.RunPlan is not { } plan || !CompositionRunPlanFactory.IsRunId(plan.RunId))
            throw new InvalidDataException("Selected retention native-sidecar diagnostics require a runner-owned plan with a valid run identity.");

        string candidate;
        if (!string.IsNullOrWhiteSpace(plan.ResourceClaimStateDirectory))
            candidate = Path.Combine(Path.GetFullPath(plan.ResourceClaimStateDirectory), "diagnostics", plan.RunId, "native-sidecars");
        else if (!string.IsNullOrWhiteSpace(plan.Workspace))
            candidate = Path.Combine(Path.GetFullPath(plan.Workspace), "diagnostics", "native-sidecars");
        else
            throw new InvalidDataException("Selected retention native-sidecar diagnostics require a run state or workspace directory.");

        string resolved = ResolveExistingLinks(candidate);
        StringComparison pathComparison = OperatingSystem.IsWindows() || OperatingSystem.IsMacOS()
            ? StringComparison.OrdinalIgnoreCase
            : StringComparison.Ordinal;
        IEnumerable<string> checkouts = new[] { options.PlatformRoot, options.Mapping.Root }
            .Concat(options.Mapping.Entries.Select(static entry => entry.Path).OfType<string>())
            .Where(static path => !string.IsNullOrWhiteSpace(path))
            .Distinct(StringComparer.Ordinal);
        foreach (string checkout in checkouts)
        {
            string repositoryRoot = ResolveExistingLinks(checkout);
            if (IsPathWithinRoot(resolved, repositoryRoot, pathComparison)
                || IsPathWithinRoot(candidate, repositoryRoot, pathComparison)
                || IsPathWithinRoot(resolved, checkout, pathComparison)
                || IsPathWithinRoot(candidate, checkout, pathComparison))
                throw new InvalidOperationException(
                    $"Retention native-sidecar diagnostics must resolve outside source checkouts; got '{resolved}' inside checkout '{repositoryRoot}'.");
        }

        return candidate;
    }

    private static bool IsPathWithinRoot(string path, string root, StringComparison comparison)
    {
        string fullPath = Path.GetFullPath(path);
        string fullRoot = Path.GetFullPath(root);
        if (!string.Equals(Path.GetPathRoot(fullPath), Path.GetPathRoot(fullRoot), comparison))
            return false;
        string relative = Path.GetRelativePath(fullRoot, fullPath);
        return !relative.StartsWith(".." + Path.DirectorySeparatorChar, comparison)
            && !string.Equals(relative, "..", comparison);
    }

    private static string ResolveExistingLinks(string path, int depth = 0)
    {
        if (depth > 40)
            throw new InvalidOperationException($"Path '{path}' has too many nested symbolic links.");
        string resolved = Path.GetFullPath(path);
        string root = Path.GetPathRoot(resolved)
            ?? throw new InvalidOperationException($"Path '{resolved}' has no filesystem root.");
        string current = root;
        string[] segments = resolved[root.Length..]
            .Split(
                [Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar],
                StringSplitOptions.RemoveEmptyEntries);

        foreach (string segment in segments)
        {
            string candidate = Path.Combine(current, segment);
            DirectoryInfo entry = new(candidate);
            if (entry.LinkTarget is not null)
            {
                FileSystemInfo target = entry.ResolveLinkTarget(returnFinalTarget: true)
                    ?? throw new InvalidOperationException($"Could not resolve symbolic link '{candidate}'.");
                current = ResolveExistingLinks(target.FullName, depth + 1);
            }
            else
            {
                current = candidate;
            }
        }

        return Path.GetFullPath(current);
    }

    internal static CompositionRunPorts AllocateOwnedSecondaryPorts(int count, CompositionRunPlan? plan, Func<int, CompositionRunPorts>? allocator = null)
    {
        if (plan is not { ResourceClaimStateDirectory: { } claims })
            return AllocateSecondaryPorts(count, plan?.Ports, allocator);
        CompositionResourceClaimStore store = new(claims);
        CompositionResourceClaimConflictException? lastConflict = null;
        for (int attempt = 0; attempt < 64; attempt++)
        {
            CompositionRunPorts accepted = AllocateSecondaryPorts(count, plan.Ports, allocator ?? (slots => CompositionPortAllocator.Allocate(slots, includeSecondEventStore: false, excludedPorts: store.ClaimedPorts())));
            try
            {
                store.Acquire(plan.RunId, accepted.ToList().Select(port => "tcp:127.0.0.1:" + port.ToString(System.Globalization.CultureInfo.InvariantCulture)));
                return accepted;
            }
            catch (CompositionResourceClaimConflictException conflict)
            {
                lastConflict = conflict;
            }
        }
        throw new InvalidOperationException("No independent secondary runner port allocation is available.", lastConflict);
    }

    internal static CompositionRunPorts AllocateSecondaryPorts(int count, CompositionRunPorts? persisted, Func<int, CompositionRunPorts>? allocator = null)
    {
        allocator ??= slots => CompositionPortAllocator.Allocate(slots);
        HashSet<int> excluded = persisted?.ToList().ToHashSet() ?? [];
        for (int attempt = 0; attempt < 64; attempt++)
        {
            CompositionRunPorts allocated = allocator(count);
            if (!allocated.ToList().Any(excluded.Contains)) return allocated;
        }
        throw new InvalidOperationException("Secondary Platform ports overlap the persisted run ports.");
    }

    internal static string RenderSecretStore(string content, string secrets) =>
        content.Replace(JsonSerializer.Serialize("DaprComponents/secrets.json"), JsonSerializer.Serialize(secrets), StringComparison.Ordinal);

    internal static string MergeRunDiscovery(string accessControl, string configuration)
    {
        System.Text.Json.Nodes.JsonNode acl = System.Text.Json.Nodes.JsonNode.Parse(accessControl)!;
        YamlStream run = new();
        run.Load(new StringReader(configuration));
        var spec = (YamlMappingNode)((YamlMappingNode)run.Documents[0].RootNode).Children[new YamlScalarNode("spec")];
        acl["spec"]!["nameResolution"] = ToJson(spec.Children[new YamlScalarNode("nameResolution")]);
        return acl.ToJsonString();

        static System.Text.Json.Nodes.JsonNode ToJson(YamlNode node) => node switch
        {
            YamlMappingNode mapping => new System.Text.Json.Nodes.JsonObject(mapping.Children.Select(pair =>
                new KeyValuePair<string, System.Text.Json.Nodes.JsonNode?>(pair.Key.ToString(), ToJson(pair.Value)))),
            YamlScalarNode scalar => System.Text.Json.Nodes.JsonValue.Create(scalar.Value)!,
            _ => throw new InvalidDataException("Run discovery must contain mappings and scalar values."),
        };
    }

    private static void ConfigureEnvironment<T>(IResourceBuilder<T> resource, PlatformServerBinding server, PlatformCompositionOptions options, ECDsa clockKey) where T : IResourceWithEnvironment
    {
        resource.WithEnvironment("ASPNETCORE_ENVIRONMENT", "Development").WithEnvironment("DOTNET_ENVIRONMENT", "Development");
        resource.WithEnvironment("UseSharedCompilation", "false").WithEnvironment("MSBUILDDISABLENODEREUSE", "1").WithEnvironment("DOTNET_CLI_USE_MSBUILD_SERVER", "0");
        if (options.RunPlan is not null) resource.WithEnvironment(CompositionEnvironment.RunId, options.RunPlan.RunId);
        foreach (KeyValuePair<string, string> pair in server.Environment) resource.WithEnvironment(pair.Key, pair.Value);
        if (PlatformDeclarationSet.Id(server.Module.Declaration) == "memories") resource.WithEnvironment("AccessTelemetryLifecycle__AttestationVerificationKey", Convert.ToBase64String(clockKey.ExportSubjectPublicKeyInfo()));
    }
}
