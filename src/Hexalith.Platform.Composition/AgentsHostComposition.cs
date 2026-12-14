namespace Hexalith.Platform.Composition;

using System.Collections.Immutable;
using System.Globalization;
using System.Text;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using Aspire.Hosting.Lifecycle;
using CommunityToolkit.Aspire.Hosting.Dapr;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.Platform.Custody;
using Hexalith.Platform.Secrets.Runtime;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;

/// <summary>Platform-owned Agents composition. A missing accepted profile keeps the existing refusal and adds no resource.</summary>
public static class AgentsHostComposition
{
    /// <summary>Configuration key for the reference-only deployment profile path.</summary>
    public const string ProfilePathKey = "Platform:Agents:DeploymentProfile";

    /// <summary>Configuration key for an optional published .NET host bundle root to verify before composition.</summary>
    public const string BundleRootKey = "Platform:Agents:BundleRoot";

    /// <summary>Configuration key for an optional SHA-256 bundle manifest file path to verify before composition.</summary>
    public const string BundleManifestPathKey = "Platform:Agents:BundleManifestPath";

    /// <summary>Relative path of the Platform-owned thin Agents DomainService host wrapper.</summary>
    public const string AgentsHostProjectRelativePath = "src/Hexalith.Platform.Agents.Host/Hexalith.Platform.Agents.Host.csproj";

    /// <summary>Relative path of the Platform-owned runnable FrontComposer Agents UI host wrapper.</summary>
    public const string AgentsUiHostProjectRelativePath = "src/Hexalith.Platform.Agents.UiHost/Hexalith.Platform.Agents.UiHost.csproj";

    /// <summary>EventStore domain owning the nine Agents interaction audit queries enrolled for caller-authority binding.</summary>
    public const string AuditQueryDomain = "agent-interaction";

    /// <summary>
    /// Exact nine <c>agent-interaction</c> audit query types enrolled on the EventStore gateway for
    /// <c>eventstore:bound-query-authority-v1</c> caller-authority binding.
    /// </summary>
    public static IReadOnlyList<string> EnrolledAuditQueryTypes { get; } =
    [
        "get-agent-audit-availability",
        "get-agent-generation-evidence",
        "get-agent-interaction-context-evidence",
        "get-agent-interaction-gate-evidence",
        "get-agent-interaction-status",
        "get-agent-posting-evidence",
        "get-agent-proposal-approval-evidence",
        "get-agent-proposal-edit-evidence",
        "get-agent-proposal-regeneration-evidence",
    ];

    /// <summary>Begins deterministic ownership before composition. Use its Build method and dispose the returned application.</summary>
    public static AcceptedLaunchLifetime OwnLaunch(IDistributedApplicationBuilder builder) => new(builder ?? throw new ArgumentNullException(nameof(builder)));

    private static readonly (string Service, string Relative, string Resource)[] Projects =
    [
        ("eventStore", "src/Hexalith.EventStore/Hexalith.EventStore.csproj", "eventstore"),
        ("tenants", "src/Hexalith.Tenants/Hexalith.Tenants.csproj", "tenants"),
        ("tenants", "src/Hexalith.Tenants.Api/Hexalith.Tenants.Api.csproj", "tenants-api"),
        ("parties", "src/Hexalith.Parties/Hexalith.Parties.csproj", "parties"),
        ("conversations", "src/Hexalith.Conversations.Server/Hexalith.Conversations.Server.csproj", "conversations"),
        ("agents", "src/Hexalith.Agents.Server/Hexalith.Agents.Server.csproj", "agents"),
        ("agents", "src/Hexalith.Agents.UI/Hexalith.Agents.UI.csproj", "agents-ui"),
    ];

    private static readonly string[] AgentsDomains =
    [
        "agent",
        "provider-catalog",
        "tenant-provider-enablement",
        "conversation-agent-state",
        AuditQueryDomain,
    ];

    /// <summary>Composes sibling services only when the configured profile validates. Returns false when the profile is absent or rejected.</summary>
    /// <param name="builder">The platform application builder.</param>
    public static bool TryCompose(IDistributedApplicationBuilder builder)
        => TryCompose(builder, CancellationToken.None, TimeSpan.FromSeconds(30));

    internal static bool TryCompose(
        IDistributedApplicationBuilder builder,
        CancellationToken cancellationToken,
        TimeSpan startupTimeout,
        Func<string, int, CancellationToken, Task<byte[]>>? acquire = null,
        TimeProvider? startupClock = null,
        bool validateAmbientDaprTools = false,
        string? ambientDaprHome = null,
        Func<System.Diagnostics.ProcessStartInfo, TimeSpan, CancellationToken, Task<CompositionProcessResult>>? ambientDaprProbeRunner = null,
        Func<string, bool>? ambientDaprFileExists = null)
    {
        ArgumentNullException.ThrowIfNull(builder);
        // Production keeps its original linked-token/System timer path. The internal clock is only a deterministic test seam.
        using CancellationTokenSource? startupDeadline = startupClock is null ? null : new CancellationTokenSource(startupTimeout, startupClock);
        using var budget = startupDeadline is null
            ? CancellationTokenSource.CreateLinkedTokenSource(cancellationToken)
            : CancellationTokenSource.CreateLinkedTokenSource(cancellationToken, startupDeadline.Token);
        if (startupDeadline is null)
        {
            budget.CancelAfter(startupTimeout);
        }

        var utf8 = new UTF8Encoding(false, true);
        byte[] Read(string path) => (acquire is not null
            ? acquire(path, 1024 * 1024, budget.Token)
            : builder.Environment.IsDevelopment()
                ? BoundedDevelopmentFile.ReadAsync(path, 1024 * 1024, budget.Token)
                : BoundedRegularFile.ReadAsync(path, 1024 * 1024, budget.Token)).WaitAsync(budget.Token).GetAwaiter().GetResult();

        string? configured = builder.Configuration[ProfilePathKey];
        if (string.IsNullOrWhiteSpace(configured))
        {
            return false;
        }

        AgentsDeploymentProfileModel profile;
        try
        {
            string path = Path.GetFullPath(configured, builder.AppHostDirectory);
            string json;
            try
            {
                json = utf8.GetString(Read(path));
            }
            catch (FileNotFoundException) when (builder.Environment.IsDevelopment())
            {
                return false;
            }

            if (builder.Environment.IsDevelopment())
            {
                profile = AgentsDeploymentProfile.Validate(json);
            }
            else
            {
                string? registerPath = builder.Configuration["Platform:Agents:AcceptedRegister"];
                string? packetPath = builder.Configuration["Platform:Agents:AcceptancePacket"];
                if (string.IsNullOrWhiteSpace(registerPath) || string.IsNullOrWhiteSpace(packetPath))
                {
                    return false;
                }

                profile = AgentsDeploymentProfile.ValidateAcceptedContext(
                    json,
                    utf8.GetString(Read(Path.GetFullPath(registerPath, builder.AppHostDirectory))),
                    utf8.GetString(Read(Path.GetFullPath(packetPath, builder.AppHostDirectory))));
            }

            ComposeCore(
                builder,
                profile,
                capabilities: null,
                budget.Token,
                Read,
                validateAmbientDaprTools,
                ambientDaprHome,
                ambientDaprProbeRunner,
                ambientDaprFileExists);
            return true;
        }
        catch (Exception exception) when (exception is OperationCanceledException or InvalidDataException or IOException or UnauthorizedAccessException or ArgumentException or System.Text.Json.JsonException or InvalidOperationException or KeyNotFoundException or FormatException
            && !exception.Data.Contains(PlatformAmbientDaprPreflight.ExceptionMarker))
        {
            if (builder.Environment.IsDevelopment() && exception is FileNotFoundException)
            {
                throw;
            }

            return false;
        }
    }

    /// <summary>Adds the sibling services and binds tenant, identity, and credential references. Private objects are registered only when the caller already holds them.</summary>
    /// <param name="builder">The platform application builder.</param>
    /// <param name="profile">A validated reference-only profile.</param>
    /// <param name="capabilities">Existing private registrar and spool. Null installs neither credentials nor spool storage.</param>
    public static void Compose(IDistributedApplicationBuilder builder, AgentsDeploymentProfileModel profile, AgentsPrivateCapabilities? capabilities)
    {
        using var budget = new CancellationTokenSource(TimeSpan.FromSeconds(30));
        ComposeCore(
            builder,
            profile,
            capabilities,
            budget.Token,
            path => (builder.Environment.IsDevelopment()
                ? BoundedDevelopmentFile.ReadAsync(path, 1024 * 1024, budget.Token)
                : BoundedRegularFile.ReadAsync(path, 1024 * 1024, budget.Token)).GetAwaiter().GetResult());
    }

    private static void ComposeCore(
        IDistributedApplicationBuilder builder,
        AgentsDeploymentProfileModel profile,
        AgentsPrivateCapabilities? capabilities,
        CancellationToken token,
        Func<string, byte[]> read,
        bool validateAmbientDaprTools = false,
        string? ambientDaprHome = null,
        Func<System.Diagnostics.ProcessStartInfo, TimeSpan, CancellationToken, Task<CompositionProcessResult>>? ambientDaprProbeRunner = null,
        Func<string, bool>? ambientDaprFileExists = null)
    {
        ArgumentNullException.ThrowIfNull(builder);
        ArgumentNullException.ThrowIfNull(profile);
        profile = profile.CompositionSnapshot(!builder.Environment.IsDevelopment());
        if (string.IsNullOrWhiteSpace(profile.SpoolBackend) || string.IsNullOrWhiteSpace(profile.ReplayReference)
            || string.IsNullOrWhiteSpace(profile.RecorderReference) || string.IsNullOrWhiteSpace(profile.WorkerReference))
        {
            throw new InvalidDataException("Agents deployment profile requires every reference slot.");
        }

        if (!builder.Environment.IsDevelopment() && !profile.AcceptedContextValidated)
        {
            throw new InvalidDataException("Production composition requires the coordinated accepted register/packet/profile context.");
        }

        string? bundleRoot = builder.Configuration[BundleRootKey];
        string? bundleManifestPath = builder.Configuration[BundleManifestPathKey];
        if (!string.IsNullOrWhiteSpace(bundleRoot) || !string.IsNullOrWhiteSpace(bundleManifestPath))
        {
            if (string.IsNullOrWhiteSpace(bundleRoot) || string.IsNullOrWhiteSpace(bundleManifestPath))
            {
                throw new InvalidDataException("Agents bundle immutability verification requires both BundleRoot and BundleManifestPath.");
            }

            string resolvedManifest = Path.GetFullPath(bundleManifestPath, builder.AppHostDirectory);
            string resolvedBundle = Path.GetFullPath(bundleRoot, builder.AppHostDirectory);
            string manifestJson = Encoding.UTF8.GetString(read(resolvedManifest));
            _ = AgentsBundleImmutabilityVerifier.Verify(resolvedBundle, manifestJson, token);
        }

        bool production = !builder.Environment.IsDevelopment();
        var lifetime = builder.Services.LastOrDefault(value => value.ServiceType == typeof(AcceptedLaunchLifetime))?.ImplementationInstance as AcceptedLaunchLifetime;
        List<(string Resource, string Project, AcceptedLaunchArtifactLease? Lease)> projects = [];
        IReadOnlyDictionary<string, AcceptedResourceListener>? listeners = null;
        string agentsHostWrapper = Path.GetFullPath(Path.Combine(builder.AppHostDirectory, AgentsHostProjectRelativePath));
        string agentsUiHostWrapper = Path.GetFullPath(Path.Combine(builder.AppHostDirectory, AgentsUiHostProjectRelativePath));
        bool usePlatformHostWrappers = !production && File.Exists(agentsHostWrapper) && File.Exists(agentsUiHostWrapper);

        try
        {
            using var inventory = profile.AcceptedLaunchInventoryJson is null ? null : System.Text.Json.JsonDocument.Parse(profile.AcceptedLaunchInventoryJson);
            if (production && inventory is null)
            {
                throw new InvalidDataException("External.AcceptedCompleteImmutableLaunchGraphV1");
            }

            if (production && (inventory!.RootElement.GetProperty("resources").GetArrayLength() != Projects.Length
                || inventory.RootElement.GetProperty("resources").EnumerateArray().Select(value => value.GetProperty("resource").GetString()).Distinct(StringComparer.Ordinal).Count() != Projects.Length))
            {
                throw new InvalidDataException("Exact complete selected launch graph required.");
            }

            if (production)
            {
                listeners = AcceptedListenerBindings.Validate(inventory!.RootElement, profile);
            }

            if (listeners is not null && builder.Resources.SelectMany(resource => resource.Annotations.OfType<EndpointAnnotation>())
                .Any(endpoint => listeners.Values.Any(listener => endpoint.Port == listener.Port || endpoint.TargetPort == listener.Port)))
            {
                throw new InvalidDataException(AcceptedListenerBindings.Requirement + ": existing endpoint owns an accepted listener port.");
            }

            foreach ((string service, string relative, string resource) in Projects)
            {
                if (production)
                {
                    if (lifetime is null)
                    {
                        throw new InvalidDataException("Accepted launch composition requires an explicit OwnLaunch lifetime and its Build boundary.");
                    }

                    if (!profile.Services.TryGetValue(service, out var sourceRoot))
                    {
                        throw new InvalidDataException("Accepted sibling release root required.");
                    }

                    var lease = AcceptedLaunchArtifactLease.Acquire(inventory!.RootElement, resource, Path.GetFullPath(sourceRoot, builder.AppHostDirectory), token);
                    lifetime.Add(lease);
                    projects.Add((resource, lease.EntryPoint, lease));
                }
                else
                {
                    string ownerProject = RequireProject(builder, profile, service, relative, read);
                    string selectedProject = usePlatformHostWrappers
                        ? resource switch
                        {
                            "agents" => agentsHostWrapper,
                            "agents-ui" => agentsUiHostWrapper,
                            _ => ownerProject,
                        }
                        : ownerProject;
                    projects.Add((resource, selectedProject, null));
                }
            }

            if (Projects.Any(project => builder.Resources.Any(existing => string.Equals(existing.Name, project.Resource, StringComparison.OrdinalIgnoreCase)
                || (!production && string.Equals(existing.Name, project.Resource + "-rebuilder", StringComparison.OrdinalIgnoreCase)))))
            {
                throw new InvalidOperationException("An intended sibling resource name is already registered.");
            }

            token.ThrowIfCancellationRequested();
        }
        catch
        {
            foreach (var project in projects)
            {
                project.Lease?.Dispose();
            }

            throw;
        }

        void Configure<T>(IResourceBuilder<T> resourceBuilder, string resource)
            where T : IResourceWithEnvironment
        {
            var added = resourceBuilder
                .WithEnvironment("Agents__CurrentTenant", profile.CurrentTenant)
                .WithEnvironment("Agents__HumanIdentity", profile.HumanIdentity)
                .WithEnvironment("Agents__ApproverEvidence", profile.ApproverEvidence)
                .WithEnvironment("Agents__Replay__Reference", profile.ReplayReference)
                .WithEnvironment("Agents__Recorder__Reference", profile.RecorderReference)
                .WithEnvironment("Agents__Worker__Reference", profile.WorkerReference)
                .WithEnvironment("Agents__Spool__Backend", profile.SpoolBackend)
                .WithEnvironment("Agents__Spool__ReplicaCount", profile.ReplicaCount.ToString(CultureInfo.InvariantCulture))
                .WithEnvironment("Agents__Spool__FailureModel", profile.FailureModel)
                .WithEnvironment("Agents__Protection__Engine", profile.ProtectionEngine)
                .WithEnvironment("Agents__Protection__Observer", profile.ProtectionObserver)
                .WithEnvironment("Agents__Parties__Binding", profile.PartiesBinding)
                .WithEnvironment("Agents__Conversations__Binding", profile.ConversationsBinding);

            if (resource is "tenants" or "tenants-api")
            {
                added.WithEnvironment("Tenants__BootstrapGlobalAdminEnabled", "true")
                    .WithEnvironment("Tenants__BootstrapGlobalAdminUserId", profile.GlobalAdministrator);
            }

            if (resource == "eventstore")
            {
                added.WithEnvironment("Authentication__DaprInternal__Audience", "eventstore")
                    .WithEnvironment("Authentication__Workload__Audience", "eventstore")
                    .WithEnvironment("Authentication__QueryAuthority__GatewayWorkloadId", "eventstore")
                    .WithEnvironment("Authentication__WorkloadIssuer__Workload", "eventstore")
                    .WithEnvironment("Authentication__WorkloadIssuer__ClientId", "eventstore")
                    .WithEnvironment("Authentication__WorkloadIssuer__AudienceScopePrefix", WorkloadAssertionIssuerOptions.DefaultAudienceScopePrefix)
                    .WithEnvironment("Authentication__WorkloadIssuer__OperationScopePrefix", WorkloadAssertionIssuerOptions.DefaultOperationScopePrefix)
                    .WithEnvironment("Authentication__WorkloadIssuer__EnableResourceBindingRequests", "true");
                for (int index = 0; index < EnrolledAuditQueryTypes.Count; index++)
                {
                    added.WithEnvironment(
                        $"Authentication__QueryAuthority__RequiredQueries__{AuditQueryDomain}__{index.ToString(CultureInfo.InvariantCulture)}",
                        EnrolledAuditQueryTypes[index]);
                }
            }
            else if (resource == "agents")
            {
                added.WithEnvironment("EventStore__DomainService__AppId", "agents")
                    .WithEnvironment("Authentication__Workload__Audience", "agents")
                    .WithEnvironment("Authentication__Workload__AllowedCallers__0", "eventstore")
                    .WithEnvironment("Authentication__QueryAuthority__GatewayWorkloadId", "eventstore");
            }
        }

        try
        {
            if (usePlatformHostWrappers)
            {
                ComposePlatformDevelopmentTopology(
                    builder,
                    profile,
                    projects,
                    Configure,
                    validateAmbientDaprTools,
                    ambientDaprHome,
                    ambientDaprProbeRunner,
                    ambientDaprFileExists);
            }
            else
            {
                foreach (var project in projects)
                {
                    if (project.Lease is { } lease)
                    {
                        var listener = listeners![project.Resource];
                        Configure(builder.AddExecutable(project.Resource, lease.EntryPoint, lease.Root, "--urls", listener.Url)
                            .WithEnvironment("ASPNETCORE_URLS", listener.Url)
                            .WithHttpEndpoint(port: listener.Port, targetPort: listener.Port, name: listener.EndpointName, isProxied: false)
                            .WithEndpoint(listener.EndpointName, endpoint => endpoint.TargetHost = listener.Address).WithAnnotation(lease), project.Resource);
                    }
                    else
                    {
                        Configure(builder.AddProject(project.Resource, project.Project, launchProfileName: null), project.Resource);
                    }
                }
            }

            if (capabilities is not null)
            {
                BindPrivateCapabilities(builder.Services, capabilities);
            }
        }
        catch
        {
            foreach (var project in projects)
            {
                project.Lease?.Dispose();
            }

            throw;
        }
    }

    private static readonly string[] DevelopmentInfraResources =
    [
        "redis",
        "dapr-sentry",
        "dapr-placement-mtls",
        "dapr-scheduler-mtls",
        "statestore",
        "pubsub",
        "configstore",
    ];

    private static void ComposePlatformDevelopmentTopology(
        IDistributedApplicationBuilder builder,
        AgentsDeploymentProfileModel profile,
        List<(string Resource, string Project, AcceptedLaunchArtifactLease? Lease)> projects,
        Action<IResourceBuilder<ProjectResource>, string> configureCommon,
        bool validateAmbientDaprTools = false,
        string? ambientDaprHome = null,
        Func<System.Diagnostics.ProcessStartInfo, TimeSpan, CancellationToken, Task<CompositionProcessResult>>? ambientDaprProbeRunner = null,
        Func<string, bool>? ambientDaprFileExists = null)
    {
        if (DevelopmentInfraResources.Any(name => builder.Resources.Any(existing => string.Equals(existing.Name, name, StringComparison.OrdinalIgnoreCase))))
        {
            throw new InvalidOperationException("An intended Agents infrastructure resource name is already registered.");
        }

        string platformRoot = Path.GetFullPath(builder.AppHostDirectory);
        string[] checkouts =
        [
            platformRoot,
            .. profile.Services.Values.Select(path => Path.GetFullPath(path, platformRoot)),
        ];

        string workspace = Path.Combine(Path.GetTempPath(), "hexalith-agents-host", Guid.NewGuid().ToString("N"));
        // Refuse a misplaced certificate parent before allocating ports or writing run state.
        _ = DaprSelfHostedMtls.ResolveCertificateParent(builder, platformRoot, workspace, checkouts);

        string? selectedDaprHome = PlatformAmbientDaprPreflight.ResolveSelectedDaprHome();
        string resolvedAmbientHome = ambientDaprHome ?? Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        string daprHome = selectedDaprHome ?? resolvedAmbientHome;
        PlatformAmbientDaprPreflight.ValidateIfAmbient(
            validateAmbientDaprTools,
            builder.ExecutionContext.IsRunMode,
            selectedDaprHome,
            resolvedAmbientHome,
            ambientDaprProbeRunner,
            ambientDaprFileExists,
            isRunnerOwned: false);

        CompositionRunPorts ports = CompositionPortAllocator.Allocate(projects.Count);
        int redisPort = ports.Redis;
        int sentryPort = ports.PlacementHealth;
        int placementPort = ports.Placement;
        int schedulerPort = ports.Scheduler;
        string sentryAddress = "localhost:" + sentryPort.ToString(CultureInfo.InvariantCulture);
        string placementAddress = "localhost:" + placementPort.ToString(CultureInfo.InvariantCulture);
        string schedulerAddress = "localhost:" + schedulerPort.ToString(CultureInfo.InvariantCulture);

        string? certificates = null;
        try
        {
            CompositionWorkspace.CreatePrivateDirectory(workspace);
            builder.Services.AddSingleton<IHostedService>(_ => new PlatformCompositionWorkspace(workspace));

            string sentryConfigPath = Path.Combine(workspace, "sentry.yaml");
            File.WriteAllText(sentryConfigPath, RenderSentryConfiguration());

            string stateStoreDir = Path.Combine(workspace, "components", "statestore");
            string pubSubDir = Path.Combine(workspace, "components", "pubsub");
            string configStoreDir = Path.Combine(workspace, "components", "configstore");
            string subscriptionsDir = Path.Combine(workspace, "subscriptions");
            foreach (string dir in new[] { stateStoreDir, pubSubDir, configStoreDir, subscriptionsDir })
            {
                CompositionWorkspace.CreatePrivateDirectory(dir);
            }

            string stateStorePath = Path.Combine(stateStoreDir, "statestore.yaml");
            string pubSubPath = Path.Combine(pubSubDir, "pubsub.yaml");
            string configStorePath = Path.Combine(configStoreDir, "configstore.yaml");
            File.WriteAllText(stateStorePath, RenderRedisStateStore(redisPort));
            File.WriteAllText(pubSubPath, RenderRedisPubSub(redisPort));
            File.WriteAllText(configStorePath, RenderRedisConfigStore(redisPort));
            File.WriteAllText(Path.Combine(subscriptionsDir, "subscription.agents.events.yaml"), RenderAgentsDeclarativeSubscriptions());

            Dictionary<string, string> aclPaths = RenderPerReceiverAccessControl(workspace, sentryAddress);
            string schedulerData = Path.Combine(workspace, "scheduler-data");
            string redisData = Path.Combine(workspace, "redis-data");
            CompositionWorkspace.CreatePrivateDirectory(schedulerData);
            CompositionWorkspace.CreatePrivateDirectory(redisData);

            (IResourceBuilder<ContainerResource> sentry, certificates) = DaprSelfHostedMtls.AddSentry(builder, sentryConfigPath, platformRoot, workspace, sentryPort, checkoutRoots: checkouts);
            if (builder.Configuration["Dapr:Mtls:CertificateDirectory"] is not null)
            {
                string capturedCertificates = certificates;
                builder.Services.AddSingleton<IHostedService>(_ => new PlatformCompositionWorkspace(capturedCertificates));
            }

            string[] redisReference = CompositionToolchainPins.RedisImageReference.Split('@', 2);
            int colon = redisReference[0].LastIndexOf(':');
            IResourceBuilder<ContainerResource> redis = builder.AddContainer("redis", redisReference[0][..colon], redisReference[0][(colon + 1)..])
                .WithImageSHA256(redisReference[1]["sha256:".Length..])
                .WithBindMount(redisData, "/data")
                .WithArgs("redis-server", "--appendonly", "yes", "--dir", "/data")
                .WithEndpoint(port: redisPort, targetPort: 6379, name: "tcp", scheme: "tcp", isProxied: false);
            if (DaprSelfHostedMtls.ResolveContainerUser() is { } redisUser)
            {
                redis.WithContainerRuntimeArgs("--user", redisUser);
            }

            PlatformRedisHealthCheck.Attach(builder, redis);

            var (placement, scheduler) = DaprSelfHostedMtls.AddControlPlane(builder, sentry, certificates, schedulerData, placementPort, schedulerPort);

            IResourceBuilder<IDaprComponentResource> stateStore = builder.AddDaprComponent("statestore", "state.redis", new DaprComponentOptions { LocalPath = stateStorePath });
            IResourceBuilder<IDaprComponentResource> pubSub = builder.AddDaprComponent("pubsub", "pubsub.redis", new DaprComponentOptions { LocalPath = pubSubPath });
            IResourceBuilder<IDaprComponentResource> configStore = builder.AddDaprComponent("configstore", "configuration.redis", new DaprComponentOptions { LocalPath = configStorePath });

            Dictionary<string, IResourceBuilder<ProjectResource>> added = new(StringComparer.Ordinal);
            int sidecarIndex = 0;

            foreach (var entry in projects)
            {
                IResourceBuilder<ProjectResource> resource = builder.AddProject(entry.Resource, entry.Project, launchProfileName: null)
                    .WithHttpEndpoint(name: "http")
                    .WithHttpHealthCheck("/alive")
                    .WithEnvironment("DOTNET_ENVIRONMENT", builder.Environment.EnvironmentName)
                    .WithEnvironment("Dapr__DeclarativeSubscriptions", "true");
                configureCommon(resource, entry.Resource);

                CompositionDaprSidecarPorts daprPorts = ports.ModuleDapr[sidecarIndex++];
                DaprSidecarOptions sidecarOptions = new()
                {
                    AppId = entry.Resource,
                    Config = aclPaths[entry.Resource],
                    RuntimePath = daprHome,
                    EnableAppHealthCheck = true,
                    AppHealthCheckPath = "/alive",
                    PlacementHostAddress = placementAddress,
                    SchedulerHostAddress = schedulerAddress,
                    DaprHttpPort = daprPorts.Http,
                    DaprGrpcPort = daprPorts.Grpc,
                    DaprInternalGrpcPort = daprPorts.InternalGrpc,
                    MetricsPort = daprPorts.Metrics,
                };
                if (entry.Resource == "agents")
                {
                    sidecarOptions = sidecarOptions with { ResourcesPaths = ImmutableHashSet.Create(StringComparer.Ordinal, subscriptionsDir) };
                }

                resource.WithDaprSidecar(sidecar =>
                {
                    sidecar.WithOptions(sidecarOptions);

                    if (entry.Resource != "agents-ui")
                    {
                        sidecar.WithReference(stateStore).WithReference(pubSub);
                    }

                    if (entry.Resource is "eventstore" or "agents")
                    {
                        sidecar.WithReference(configStore);
                    }
                });

                IDaprSidecarResource sidecarResource = resource.Resource.Annotations.OfType<DaprSidecarAnnotation>().Single().Sidecar;
                DaprSelfHostedMtls.ConfigureSidecar(resource, sidecarResource, sentry, certificates, placement, scheduler);
                resource.WaitFor(redis);
                added.Add(entry.Resource, resource);
            }

            IResourceBuilder<ProjectResource> eventStore = added["eventstore"];
            IResourceBuilder<ProjectResource> tenants = added["tenants"];
            IResourceBuilder<ProjectResource> tenantsApi = added["tenants-api"];
            IResourceBuilder<ProjectResource> parties = added["parties"];
            IResourceBuilder<ProjectResource> conversations = added["conversations"];
            IResourceBuilder<ProjectResource> agents = added["agents"];
            IResourceBuilder<ProjectResource> agentsUi = added["agents-ui"];

            // Wire EventStore gateway domain-service registrations for Agents domains and allowed Dapr callers.
            eventStore.WithEnvironment("Authentication__DaprInternal__AllowedCallers__0", "agents")
                .WithEnvironment("Authentication__DaprInternal__AllowedCallers__1", "tenants")
                .WithEnvironment("Authentication__DaprInternal__AllowedCallers__2", "parties")
                .WithEnvironment("Authentication__DaprInternal__AllowedCallers__3", "conversations")
                .WithEnvironment("Authentication__DaprInternal__AllowedCallers__4", "tenants-api")
                .WithEnvironment("EventStore__Publisher__DeadLetterTopicPrefix", "commanddeadletter");
            foreach (string domain in AgentsDomains)
            {
                string key = "wildcard_" + domain.Replace('-', '_') + "_v1";
                eventStore
                    .WithEnvironment($"EventStore__DomainServices__Registrations__{key}__AppId", "agents")
                    .WithEnvironment($"EventStore__DomainServices__Registrations__{key}__MethodName", "process")
                    .WithEnvironment($"EventStore__DomainServices__Registrations__{key}__TenantId", "*")
                    .WithEnvironment($"EventStore__DomainServices__Registrations__{key}__Domain", domain)
                    .WithEnvironment($"EventStore__DomainServices__Registrations__{key}__Version", "v1")
                    .WithEnvironment($"EventStore__Publisher__TopicOverrides__{domain}", domain + ".events");
            }

            string resolvedAgentsRoot = Path.GetFullPath(profile.Services["agents"], platformRoot);
            bool workflowOptIn = bool.TryParse(builder.Configuration["Platform:Agents:Workflow:Enabled"], out bool wf) && wf;
            string providerRef = builder.Configuration["Platform:Agents:Provider:AdapterReference"] ?? "uncommitted:EXT-PROVIDER-1";
            string safetyRef = builder.Configuration["Platform:Agents:Safety:AdapterReference"] ?? "uncommitted:EXT-SAFETY-1";

            // Wire Agents DomainService host (Platform.Agents.Host) to EventStore, Parties, Conversations, Tenants, Workflow, Provider/Safety/Protection.
            agents
                .WithReference(eventStore)
                .WithReference(parties)
                .WithReference(conversations)
                .WithReference(tenantsApi)
                .WithReference(tenants)
                .WithEnvironment("HexalithAgentsRoot", resolvedAgentsRoot)
                .WithEnvironment("Agents__EventStore__BaseUrl", eventStore.GetEndpoint("http"))
                .WithEnvironment("Agents__EventStore__AppId", "eventstore")
                .WithEnvironment("Parties__BaseUrl", parties.GetEndpoint("http"))
                .WithEnvironment("Conversations__BaseUrl", conversations.GetEndpoint("http"))
                .WithEnvironment("Tenants__BaseUrl", tenantsApi.GetEndpoint("http"))
                .WithEnvironment("Agents__ReadModel__StateStoreName", "statestore")
                .WithEnvironment("Agents__Dapr__PubSubName", "pubsub")
                .WithEnvironment("Agents__Dapr__ConfigStoreName", "configstore")
                .WithEnvironment("Agents__Workflow__Enabled", workflowOptIn ? "true" : "false")
                .WithEnvironment("Agents__Provider__AdapterReference", providerRef)
                .WithEnvironment("Agents__Safety__AdapterReference", safetyRef)
                .WithEnvironment("Agents__Protection__Fr34__Enabled", "true")
                .WithEnvironment("Agents__Host__CompositionMode", "PlatformExtHost1");

            // Wire runnable FrontComposer Agents UI host (Platform.Agents.UiHost) to Agents Server and EventStore Gateway.
            agentsUi
                .WithReference(agents)
                .WithReference(eventStore)
                .WithEnvironment("HexalithAgentsRoot", resolvedAgentsRoot)
                .WithEnvironment("Agents__Server__BaseUrl", agents.GetEndpoint("http"))
                .WithEnvironment("Agents__EventStore__BaseUrl", eventStore.GetEndpoint("http"))
                .WithEnvironment("Agents__UiHost__CompositionMode", "PlatformFrontComposer");
            if (!string.IsNullOrWhiteSpace(builder.Configuration["Platform:Agents:Setup:AgentId"]))
            {
                agentsUi.WithEnvironment("Agents__Ui__AgentId", builder.Configuration["Platform:Agents:Setup:AgentId"]!);
            }

            // Wire Tenants API readiness to EventStore gateway HTTP health endpoint (no invocation permission required).
            tenantsApi.WithEnvironment("EventStore__GatewayReadiness__BaseAddress", eventStore.GetEndpoint("http"));

            builder.Services.AddSingleton<IDistributedApplicationEventingSubscriber>(
                new PlatformDaprEndpointSubscriber([], certificates, "127.0.0.1:" + sentryPort.ToString(CultureInfo.InvariantCulture), workspace));
        }
        catch
        {
            TryDeleteDirectory(workspace);
            if (!string.IsNullOrWhiteSpace(certificates))
            {
                TryDeleteDirectory(certificates);
            }

            throw;
        }
    }

    private static void TryDeleteDirectory(string path)
    {
        try
        {
            if (Directory.Exists(path))
            {
                Directory.Delete(path, recursive: true);
            }
        }
        catch (IOException)
        {
        }
        catch (UnauthorizedAccessException)
        {
        }
    }

    private static string RenderSentryConfiguration() =>
        """
        apiVersion: dapr.io/v1alpha1
        kind: Configuration
        metadata:
          name: platform-agents-sentry
        spec:
          mtls:
            enabled: true
            workloadCertTTL: 24h
        """;

    private static string RenderRedisStateStore(int redisPort) =>
        $"""
        apiVersion: dapr.io/v1alpha1
        kind: Component
        metadata:
          name: statestore
        spec:
          type: state.redis
          version: v1
          metadata:
            - name: redisHost
              value: "127.0.0.1:{redisPort.ToString(CultureInfo.InvariantCulture)}"
            - name: redisPassword
              value: ""
            - name: actorStateStore
              value: "true"
            - name: keyPrefix
              value: "name"
        scopes:
          - eventstore
          - tenants
          - parties
          - conversations
          - agents
        """;

    private static string RenderRedisPubSub(int redisPort) =>
        $"""
        apiVersion: dapr.io/v1alpha1
        kind: Component
        metadata:
          name: pubsub
        spec:
          type: pubsub.redis
          version: v1
          metadata:
            - name: redisHost
              value: "127.0.0.1:{redisPort.ToString(CultureInfo.InvariantCulture)}"
            - name: redisPassword
              value: ""
            - name: consumerID
              value: "hexalith-platform-agents"
        scopes:
          - eventstore
          - tenants
          - parties
          - conversations
          - agents
        """;

    private static string RenderRedisConfigStore(int redisPort) =>
        $"""
        apiVersion: dapr.io/v1alpha1
        kind: Component
        metadata:
          name: configstore
        spec:
          type: configuration.redis
          version: v1
          metadata:
            - name: redisHost
              value: "127.0.0.1:{redisPort.ToString(CultureInfo.InvariantCulture)}"
            - name: redisPassword
              value: ""
        scopes:
          - eventstore
          - agents
        """;

    private static string RenderAgentsDeclarativeSubscriptions()
    {
        StringBuilder sb = new();
        foreach (string domain in AgentsDomains)
        {
            if (sb.Length > 0)
            {
                sb.AppendLine("---");
            }

            sb.AppendLine("apiVersion: dapr.io/v2alpha1");
            sb.AppendLine("kind: Subscription");
            sb.AppendLine("metadata:");
            sb.AppendLine($"  name: agents-{domain}-events");
            sb.AppendLine("spec:");
            sb.AppendLine("  pubsubname: pubsub");
            sb.AppendLine($"  topic: {domain}.events");
            sb.AppendLine("  routes:");
            sb.AppendLine($"    default: /{domain}/events");
            sb.AppendLine($"  deadLetterTopic: commanddeadletter.{domain}.events");
            sb.AppendLine("scopes:");
            sb.AppendLine("  - agents");
        }

        return sb.ToString();
    }

    private static Dictionary<string, string> RenderPerReceiverAccessControl(string workspace, string sentryAddress)
    {
        Dictionary<string, (string AppId, (string Caller, string Path, string Verb)[] Rules)> receivers = new(StringComparer.Ordinal)
        {
            ["eventstore"] = ("eventstore",
            [
                ("agents", "/api/v1/commands", "POST"),
                ("agents", "/api/v1/commands/status/*", "GET"),
                ("agents", "/api/v1/queries", "POST"),
                ("tenants", "/api/v1/commands", "POST"),
                ("tenants", "/api/v1/queries", "POST"),
                ("tenants-api", "/api/v1/commands", "POST"),
                ("tenants-api", "/api/v1/queries", "POST"),
                ("parties", "/api/v1/commands", "POST"),
                ("parties", "/api/v1/queries", "POST"),
                ("conversations", "/api/v1/commands", "POST"),
                ("conversations", "/api/v1/queries", "POST"),
            ]),
            ["agents"] = ("agents",
            [
                ("eventstore", "/process", "POST"),
                ("eventstore", "/query", "POST"),
                ("agents-ui", "/api/v1/agents/**", "GET"),
                ("agents-ui", "/api/v1/agents/**", "POST"),
                ("agents-ui", "/api/v1/agents/**", "PUT"),
            ]),
            ["tenants"] = ("tenants",
            [
                ("eventstore", "/process", "POST"),
                ("eventstore", "/query", "POST"),
                ("tenants-api", "/query", "POST"),
                ("agents", "/query", "POST"),
            ]),
            ["tenants-api"] = ("tenants-api", []),
            ["parties"] = ("parties",
            [
                ("eventstore", "/process", "POST"),
                ("eventstore", "/query", "POST"),
                ("agents", "/api/v1/parties/*", "GET"),
                ("agents", "/api/v1/parties/*", "POST"),
            ]),
            ["conversations"] = ("conversations",
            [
                ("eventstore", "/process", "POST"),
                ("eventstore", "/query", "POST"),
                ("agents", "/api/v1/conversations/*", "GET"),
                ("agents", "/api/v1/conversations/*", "POST"),
            ]),
            ["agents-ui"] = ("agents-ui", []),
        };

        Dictionary<string, string> paths = new(StringComparer.Ordinal);
        foreach ((string resource, var definition) in receivers)
        {
            StringBuilder yaml = new();
            yaml.AppendLine("apiVersion: dapr.io/v1alpha1");
            yaml.AppendLine("kind: Configuration");
            yaml.AppendLine("metadata:");
            yaml.AppendLine($"  name: accesscontrol-{definition.AppId}");
            yaml.AppendLine("spec:");
            yaml.AppendLine("  mtls:");
            yaml.AppendLine("    enabled: true");
            yaml.AppendLine($"    sentryAddress: {sentryAddress}");
            yaml.AppendLine("    controlPlaneTrustDomain: localhost");
            yaml.AppendLine("  accessControl:");
            yaml.AppendLine("    defaultAction: deny");
            yaml.AppendLine("    trustDomain: public");
            if (definition.Rules.Length == 0)
            {
                yaml.AppendLine("    policies: []");
            }
            else
            {
                yaml.AppendLine("    policies:");
                foreach (IGrouping<string, (string Caller, string Path, string Verb)> group in definition.Rules.GroupBy(static r => r.Caller, StringComparer.Ordinal))
                {
                    yaml.AppendLine($"      - appId: {group.Key}");
                    yaml.AppendLine("        defaultAction: deny");
                    yaml.AppendLine("        trustDomain: public");
                    yaml.AppendLine("        namespace: default");
                    yaml.AppendLine("        operations:");
                    foreach (IGrouping<string, (string Caller, string Path, string Verb)> op in group.GroupBy(static r => r.Path, StringComparer.Ordinal))
                    {
                        yaml.AppendLine($"          - name: {op.Key}");
                        yaml.AppendLine($"            httpVerb: [{string.Join(", ", op.Select(static r => $"\"{r.Verb}\"").Distinct(StringComparer.Ordinal))}]");
                        yaml.AppendLine("            action: allow");
                    }
                }
            }

            string path = Path.Combine(workspace, $"accesscontrol.{resource}.yaml");
            File.WriteAllText(path, yaml.ToString());
            paths[resource] = path;
        }

        return paths;
    }

    /// <summary>Captures the registrar, spool, and worker in the existing private composition. Raw credentials are not registered for general resolution.</summary>
    /// <param name="services">The host service collection.</param>
    /// <param name="capabilities">Caller-owned private objects. This method does not mint them.</param>
    public static void BindPrivateCapabilities(IServiceCollection services, AgentsPrivateCapabilities capabilities)
    {
        ArgumentNullException.ThrowIfNull(services);
        ArgumentNullException.ThrowIfNull(capabilities);
        services.AddPrivateTrustedEnvelopeVerifier(capabilities.Registrar);
        services.AddPrivateSecurityDenialRecorder(capabilities.Spool);
        services.AddPrivateSecurityObservationDrainWorker(capabilities.Spool, capabilities.Interval, capabilities.MaximumCount);
    }

    /// <summary>Verifies the signed envelope through the existing replay verifier, then builds a target command only when the spool is ready.</summary>
    /// <param name="verifier">Existing verifier. Issuer and nonce registration happens inside it, after cryptographic validation, and before this method builds a command.</param>
    /// <param name="spool">Existing replicated spool. A spool that is not ready blocks the command with <c>SecurityAuditUnavailable</c>.</param>
    /// <param name="envelope">Signed delivery.</param>
    /// <param name="expected">Independent principal and scope.</param>
    /// <param name="construct">Target-command factory. It is not called when verification fails or the spool is unavailable.</param>
    /// <param name="cancellationToken">Caller cancellation.</param>
    /// <param name="denialContext">Optional private denial recorder context for persisting classified denials before returning.</param>
    public static async Task<AgentsAdmissionResult> AdmitAsync(
        TrustedEnvelopeReplayVerifier verifier,
        ReplicatedSecurityObservationSpool spool,
        TrustedEnvelope envelope,
        TrustedEnvelopeIdentity expected,
        Func<TrustedEnvelope, string> construct,
        CancellationToken cancellationToken = default,
        AgentsIngressDenialContext? denialContext = null)
    {
        ArgumentNullException.ThrowIfNull(verifier);
        ArgumentNullException.ThrowIfNull(spool);
        ArgumentNullException.ThrowIfNull(envelope);
        ArgumentNullException.ThrowIfNull(expected);
        ArgumentNullException.ThrowIfNull(construct);
        bool ready = false;
        bool probeFailed = false;
        TrustedEnvelopeResult verified = await verifier.VerifyForAdmissionAsync(
            envelope,
            expected,
            async token =>
            {
                try
                {
                    ready = await spool.IsReadyAsync(token).ConfigureAwait(false);
                }
                catch (Exception ex) when (ex is not OperationCanceledException)
                {
                    token.ThrowIfCancellationRequested();
                    ready = false;
                }

                probeFailed = !ready;
                return ready;
            },
            cancellationToken).ConfigureAwait(false);
        if (probeFailed || (verified.Status == CustodyStatus.Succeeded && !ready))
        {
            return AgentsAdmissionResult.Blocked("SecurityAuditUnavailable");
        }

        if (verified.Status != CustodyStatus.Succeeded || verified.Envelope is null
            || !verified.Envelope.Identity.Principal.IsValid(expected.TargetTenantId))
        {
            if (denialContext is null)
            {
                return AgentsAdmissionResult.Blocked("SecurityAuditUnavailable");
            }

            string reason = verified.DenialCause == TrustedEnvelopeDenialCause.ReplayConflictV1
                ? "replay-conflict"
                : verified.Status switch
                {
                    CustodyStatus.InvalidTag => "invalid-tag",
                    CustodyStatus.ScopeMismatch => "scope-mismatch",
                    CustodyStatus.StaleProfile => "stale-authority",
                    _ => "unavailable-owner",
                };
            var observation = await denialContext.Recorder.ObserveAsync(
                denialContext.RetainedServerReceiptId,
                reason,
                denialContext.UntrustedFields,
                denialContext.OriginalDigestKeyVersion,
                envelope,
                expected,
                cancellationToken).ConfigureAwait(false);
            return observation is null
                ? AgentsAdmissionResult.Blocked("SecurityAuditUnavailable")
                : new AgentsAdmissionResult(false, verified.Status.ToString()) { DenialOriginal = observation };
        }

        cancellationToken.ThrowIfCancellationRequested();
        return new AgentsAdmissionResult(true, construct(verified.Envelope));
    }

    private static string RequireProject(IDistributedApplicationBuilder builder, AgentsDeploymentProfileModel profile, string service, string relative, Func<string, byte[]> read)
    {
        if (!profile.Services.TryGetValue(service, out string? root) || string.IsNullOrWhiteSpace(root))
        {
            throw new FileNotFoundException("Agents Platform composition requires the sibling source checkout.", service);
        }

        string project = Path.GetFullPath(Path.Combine(root, relative), builder.AppHostDirectory);
        try
        {
            _ = read(project);
        }
        catch (IOException exception)
        {
            throw new FileNotFoundException("Agents Platform composition requires the sibling source checkout.", project, exception);
        }

        return project;
    }
}

/// <summary>Caller-owned private replay, spool, and worker handles. Composition stores them as constructor captures and does not mint replacements.</summary>
/// <param name="Registrar">Existing replay registrar.</param>
/// <param name="Spool">Existing replicated spool.</param>
/// <param name="Interval">Existing worker interval.</param>
/// <param name="MaximumCount">Existing bounded drain batch size.</param>
public sealed record AgentsPrivateCapabilities(
    ITrustedEnvelopeReplayRegistrar Registrar,
    ReplicatedSecurityObservationSpool Spool,
    TimeSpan Interval,
    int MaximumCount);

/// <summary>Admission outcome. <see cref="Command"/> is present only after verification and a ready spool.</summary>
/// <param name="CommandConstructed">Whether the target command factory ran.</param>
/// <param name="Command">Constructed command, or the blocked outcome name.</param>
public sealed record AgentsAdmissionResult(bool CommandConstructed, string? Command)
{
    /// <summary>Exact durable content-free denial accepted before this classified result was constructed; null never establishes a processed denial.</summary>
    public SecurityObservationRecord? DenialOriginal { get; init; }

    /// <summary>Builds a blocked admission that did not construct a command.</summary>
    /// <param name="outcome">Safe outcome name.</param>
    public static AgentsAdmissionResult Blocked(string outcome) => new(false, outcome);
}
