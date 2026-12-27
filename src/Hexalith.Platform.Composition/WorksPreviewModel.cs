using System.Collections.Immutable;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using Hexalith.EventStore.Contracts.Routing;
using Microsoft.Extensions.Configuration;

namespace Hexalith.Platform.Composition;

using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;

using CommunityToolkit.Aspire.Hosting.Dapr;

using Hexalith.EventStore.Aspire;
using Hexalith.Platform.Composition;
using Hexalith.Platform.Works.Runtime;

using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.DependencyInjection;
using Hexalith.Builds.Tooling.Runtime;
using Aspire.Hosting.Lifecycle;

/// <summary>The preserved opt-in Works preview.</summary>
public static class WorksPreviewModel
{
    /// <summary>The explicit development/test EventStore rate limits composed for the Works preview.</summary>
    public static IReadOnlyList<(string Key, string Value)> DevelopmentRateLimits { get; } =
    [
        ("EventStore__RateLimiting__PermitLimit", "8192"),
        ("EventStore__RateLimiting__ConsumerPermitLimit", "8192"),
        ("EventStore__RateLimiting__TenantPermitLimits__anonymous", "8192"),
        ("EventStore__RateLimiting__ConsumerPermitLimits__anonymous", "8192"),
    ];

    internal static string? RegistryUiRedirect(IDistributedApplicationBuilder builder, bool registry)
    {
        IConfigurationSection ui = builder.Configuration.GetSection("Platform:Works:RegistryUi");
        if (!ui.Exists()) return null;
        if (ui.Value is not null || ui.GetChildren().Any(setting =>
                !(setting.Key.Equals("Enabled", StringComparison.OrdinalIgnoreCase)
                  || setting.Key.Equals("RedirectUri", StringComparison.OrdinalIgnoreCase)) || setting.GetChildren().Any()))
            throw new InvalidDataException("Invalid Registry UI settings.");
        if (!bool.TryParse(ui["Enabled"], out bool enabled))
            throw new InvalidDataException("Invalid Registry UI opt-in.");
        if (!enabled && ui["RedirectUri"] is null) return null;
        if (!enabled || !registry || !builder.Environment.IsDevelopment()
            || !builder.ExecutionContext.IsRunMode || builder.Configuration["Platform:Works:ProductionProfile"] is not null
            || builder.Configuration.GetValue<bool>("Platform:Identity:Enabled")
            || builder.Configuration.GetValue<bool>("Platform:Works:SyntheticIdentity")
            || builder.Configuration.GetValue<bool>(PlatformAppModel.FoldersProbeSetting))
            throw new InvalidOperationException("Registry UI requires isolated Development Registry admission.");
        return PlatformRealmContract.RequireRegistryRedirect(ui["RedirectUri"]);
    }

    internal static bool RegistrySyntheticCaller(IDistributedApplicationBuilder builder, bool registry, string? registryRedirect)
    {
        string? raw = builder.Configuration["Platform:Works:RegistrySyntheticCaller"];
        if (string.IsNullOrEmpty(raw)) return false;
        if (!bool.TryParse(raw, out bool enabled))
            throw new InvalidDataException("Invalid Registry synthetic caller setting.");
        if (!enabled) return false;
        if (!registry || registryRedirect is not null || !builder.Environment.IsDevelopment()
            || !builder.ExecutionContext.IsRunMode || builder.Configuration["Platform:Works:ProductionProfile"] is not null
            || builder.Configuration.GetValue<bool>("Platform:Identity:Enabled")
            || builder.Configuration.GetValue<bool>("Platform:Works:SyntheticIdentity")
            || builder.Configuration.GetValue<bool>(PlatformAppModel.FoldersProbeSetting))
            throw new InvalidOperationException("Registry synthetic caller requires isolated Development Registry admission.");
        return true;
    }

    internal static void RequireRegistryUiPolicy(WorksWorkTreePolicy policy, string tenant, int replicas)
    {
        if (replicas != 1 || !WorksRegistryAccess.IsRegistryTenant(tenant) || policy.Tenants.Count != 1
            || !policy.Tenants.TryGetValue(tenant, out var selected) || selected.TenantId != tenant
            || (selected.MaxDepth ?? policy.DefaultMaxDepthLimit) != 32 || selected.TopologyQuota != 1)
            throw new InvalidOperationException("Registry UI requires one writer and one disposable tenant at depth 32 with quota one.");
    }

    /// <summary>Adds the existing Works graph.</summary>
    public static void Compose(IDistributedApplicationBuilder builder)
        => Compose(builder, validateAmbientDaprTools: false);

    internal static void Compose(
        IDistributedApplicationBuilder builder,
        bool validateAmbientDaprTools,
        string? ambientDaprHome = null,
        Func<System.Diagnostics.ProcessStartInfo, TimeSpan, CancellationToken, Task<CompositionProcessResult>>? ambientDaprProbeRunner = null,
        Func<string, bool>? ambientDaprFileExists = null)
        => ComposeCore(builder, validateAmbientDaprTools, ambientDaprHome, ambientDaprProbeRunner, ambientDaprFileExists, null);

    /// <summary>Dedicated run-owner entry. The ordinary preview has no route to this method.</summary>
    public static void ComposeStandalone(IDistributedApplicationBuilder builder)
    {
        var preparation = new WorksRegistryPreparation(WorksRegistryPreparation.ReadProtected);
        ComposeStandalone(builder, preparation);
    }

    internal static void ComposeStandalone(IDistributedApplicationBuilder builder, WorksRegistryPreparation preparation)
    {
        ArgumentNullException.ThrowIfNull(preparation);
        preparation.Validate(builder);
        ComposeCore(builder, false, null, null, null, preparation);
    }

    private static void ComposeCore(IDistributedApplicationBuilder builder, bool validateAmbientDaprTools,
        string? ambientDaprHome,
        Func<System.Diagnostics.ProcessStartInfo, TimeSpan, CancellationToken, Task<CompositionProcessResult>>? ambientDaprProbeRunner,
        Func<string, bool>? ambientDaprFileExists, WorksRegistryPreparation? preparation)
    {
        ArgumentNullException.ThrowIfNull(builder);
        // The Works migration lane resolves sibling source projects until producer packages and a clean-checkout
        // deployment contract exist. A missing source tree is a failed composition, never an empty green host.
        bool registry = builder.Configuration.GetValue<bool>("Platform:Works:RegistryAdmission");
        string? registryRedirect = RegistryUiRedirect(builder, registry);
        bool registrySyntheticEnabled = RegistrySyntheticCaller(builder, registry, registryRedirect);
        if (registrySyntheticEnabled && preparation is not null)
            throw WorksRegistryPreparation.Denied();
        string worksRoot = Path.GetFullPath(builder.Configuration["Platform:Works:SourceRoot"]
            ?? (registry ? Path.Combine(builder.AppHostDirectory, "references", "Hexalith.Works")
                : Path.Combine(builder.AppHostDirectory, "..", "works")));
        string eventStoreRoot = Path.GetFullPath(builder.Configuration["Platform:Works:EventStoreSourceRoot"]
            ?? Path.Combine(registry ? builder.AppHostDirectory : worksRoot, "references", "Hexalith.EventStore"));
        string worksProject = Path.Combine(worksRoot, "src", "Hexalith.Works", "Hexalith.Works.csproj");
        bool identityEnabled = bool.TryParse(builder.Configuration["Platform:Identity:Enabled"], out bool configuredIdentity) && configuredIdentity;
        if (identityEnabled && builder.Configuration["Platform:Works:SyntheticIdentity"] != "true")
            throw new InvalidOperationException("Platform.Identity has test-only provenance in the Works proof; select Platform:Works:SyntheticIdentity=true explicitly.");
        bool platformEventStore = identityEnabled || registry;
        string eventStoreProject = platformEventStore
            ? Path.Combine(builder.AppHostDirectory, PlatformEventStoreExtensionBindings.HostProject)
            : Path.Combine(eventStoreRoot, "src", "Hexalith.EventStore", "Hexalith.EventStore.csproj");
        string adminProject = Path.Combine(eventStoreRoot, "src", "Hexalith.EventStore.Admin.Server.Host", "Hexalith.EventStore.Admin.Server.Host.csproj");
        string operationsProject = Path.Combine(eventStoreRoot, "src", "Hexalith.EventStore.Operations", "Hexalith.EventStore.Operations.csproj");
        foreach (string project in new[] { worksProject, eventStoreProject, adminProject, operationsProject })
        {
            if (!File.Exists(project))
            {
                throw new FileNotFoundException("Works Platform composition requires the sibling Works source checkout.", project);
            }
        }

        string? profile = builder.Configuration["Platform:Works:ProductionProfile"];
        if (!string.IsNullOrWhiteSpace(profile)) WorksProductionProfile.Validate(File.ReadAllText(profile));
        if (!builder.Environment.IsDevelopment())
        {
            if (string.IsNullOrWhiteSpace(profile))
                throw new InvalidOperationException("A validated Works production profile is required before production admission.");
            throw new InvalidOperationException(
                "Works Dapr hosting is a development-only preview. A Maintainer time-bounded exception and qualified production providers are unavailable.");
        }

        WorksWorkTreePolicy workTreePolicy = WorksWorkTreePolicy.FromConfiguration(builder.Configuration);

        string components = Path.Combine(builder.AppHostDirectory, "DaprComponents");
        string Component(string relativePath)
        {
            string path = Path.Combine(components, relativePath);
            return File.Exists(path)
                ? path
                : throw new FileNotFoundException("Platform Dapr component is missing.", path);
        }

        string eventStoreAcl = Component("accesscontrol.yaml");
        string worksAcl = Component("accesscontrol.works.yaml");
        string adminAcl = Component("accesscontrol.eventstore-admin.yaml");
        string operationsAcl = Component("accesscontrol.eventstore-operations.yaml");
        string resiliencyPath = Component(Path.Combine("resiliency", "resiliency.yaml"));
        string stateStorePath;
        string pubSubPath;
        string configStorePath;
        string sentryPath = Component("sentry.yaml");
        _ = Component(Path.Combine("works", "subscription.work.events.yaml"));
        _ = Component(Path.Combine("works", "subscription.work-tree.events.yaml"));

        string? configuredPlacement = builder.Configuration[AspireDaprLocalServiceEndpoints.PlacementHostAddressKey];
        string? configuredScheduler = builder.Configuration[AspireDaprLocalServiceEndpoints.SchedulerHostAddressKey];
        if (string.IsNullOrWhiteSpace(configuredPlacement) != string.IsNullOrWhiteSpace(configuredScheduler))
        {
            throw new InvalidOperationException("Dapr placement and scheduler must be configured together.");
        }

        if (preparation is not null && (configuredPlacement is not null || configuredScheduler is not null))
            throw WorksRegistryPreparation.Denied();
        string workspace = preparation is null
            ? Path.Combine(Path.GetTempPath(), "hexalith-works-preview", Guid.NewGuid().ToString("N"))
            : Path.Combine(preparation.Root, "composition", "work");
        // The whole Platform checkout stays excluded even when the AppHost directory is nested inside it.
        string platformRoot = LocatePlatformRoot(builder.AppHostDirectory);
        var proofRuntime = WorksProofRuntimeContext.Load(builder.Configuration["Platform:Works:ProofRuntimeManifest"], worksRoot);
        string[] checkouts = [builder.AppHostDirectory, worksRoot, eventStoreRoot];
        // Refuse a misplaced certificate parent before this preview creates its workspace.
        _ = DaprSelfHostedMtls.ResolveCertificateParent(builder, platformRoot, workspace, checkouts);
        string? selectedDaprHome = PlatformAmbientDaprPreflight.ResolveSelectedDaprHome();
        string resolvedAmbientHome = ambientDaprHome ?? Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        string daprHome = preparation is null ? selectedDaprHome ?? resolvedAmbientHome : "/opt/hexalith/dapr";
        preparation?.RequireRuntime(daprHome);
        PlatformAmbientDaprPreflight.ValidateIfAmbient(
            validateAmbientDaprTools,
            builder.ExecutionContext.IsRunMode,
            selectedDaprHome,
            resolvedAmbientHome,
            ambientDaprProbeRunner,
            ambientDaprFileExists,
            isRunnerOwned: false);
        var developmentProfile = WorksDevelopmentCatalogProfile.Load(builder.Configuration, platformRoot, worksRoot, eventStoreRoot);
        if (preparation is not null)
            developmentProfile.RequireIsolated(preparation, components);
        string? registryRevision = null;
        if (registry)
        {
            if (developmentProfile.Replicas != 1 || proofRuntime is not null || identityEnabled
                || builder.Configuration.GetValue<bool>("Platform:Works:SyntheticIdentity")
                || new[] { "DOTNET_STARTUP_HOOKS", "ASPNETCORE_HOSTINGSTARTUPASSEMBLIES",
                    "HexalithWorksProofAssembly", "CustomAfterMicrosoftCommonTargets", "WORKS_SDK_REGISTRY_PROOF",
                    "WORKS_SDK_PROOF_CALLBACKS" }.Any(key => !string.IsNullOrEmpty(Environment.GetEnvironmentVariable(key))))
                throw new InvalidOperationException("Registry admission requires one Works writer and no proof runtime.");
            registryRevision = RequireRegistryOwner(platformRoot, worksRoot);
        }
        preparation?.Require();
        WorksPreviewManagedRuntime.Require();
        preparation?.Require();
        // Standalone ports are already held by the independent lease broker.
        // The ordinary preview's allocator releases its probes before launch.
        CompositionRunPorts? allocated = preparation is null ? CompositionPortAllocator.Allocate(1) : null;
        var controlPorts = preparation?.Selected.ControlPorts ?? new WorksRegistryPreparation.Ports(
            allocated!.Placement, allocated.PlacementHealth, allocated.Scheduler, allocated.EventStoreDaprHttp);
        string? configuredTenant = builder.Configuration["Platform:Works:SyntheticTenantId"] is { Length: > 0 } tenant ? tenant : null;
        string syntheticTenantId = configuredTenant ?? "works-preview-" + Guid.NewGuid().ToString("N");
        if (registry && (configuredTenant is null || workTreePolicy.Tenants.Count != 1
            || !workTreePolicy.Tenants.ContainsKey(syntheticTenantId)))
            throw new InvalidOperationException("Registry admission requires one explicit synthetic tenant with positive topology quota.");
        if (registryRedirect is not null || registrySyntheticEnabled)
            RequireRegistryUiPolicy(workTreePolicy, syntheticTenantId, developmentProfile.Replicas);
        PlatformLocalRealm.RegistrySyntheticEnrollment? registrySynthetic = registrySyntheticEnabled
            ? new(Convert.ToHexString(RandomNumberGenerator.GetBytes(24)))
            : null;
        var preparedRealm = PlatformLocalRealm.PrepareWorksPreview(
            Path.Combine(eventStoreRoot, "module", "hexalith.module-manifest.v2.json"),
            allocated?.UiHttp ?? 19090, syntheticTenantId, registryRedirect, registrySynthetic);
        if (registryRedirect is not null && preparation is null)
            throw new InvalidOperationException(PlatformLocalRealm.RegistryBlocked);
        if (configuredTenant is null)
        {
            // Nothing persists this tenant yet (Story 3.5). A retained profile reads its streams only under the same tenant.
            Console.WriteLine("WORKS_PREVIEW_SYNTHETIC_TENANT allocated=" + syntheticTenantId
                + " reuse=--Platform:Works:SyntheticTenantId=" + syntheticTenantId);
        }
        stateStorePath = developmentProfile.StateStoreComponentPath;
        preparation?.Require();
        CompositionWorkspace.CreatePrivateDirectory(workspace);
        builder.Services.AddSingleton<IHostedService>(_ => new PlatformCompositionWorkspace(workspace));
        string CopyOwnerComponent(string source, string name)
        {
            string directory = Path.Combine(workspace, "components", name);
            preparation?.Require();
            CompositionWorkspace.CreatePrivateDirectory(directory);
            string target = Path.Combine(directory, name + ".yaml");
            preparation?.Require();
            File.Copy(source, target);
            if (preparation is not null)
                WorksDevelopmentCatalogProfile.RequireOwnedComponent(File.ReadAllText(Component(name + ".yaml")),
                    File.ReadAllText(target), preparation.Selected.Redis);
            if (!OperatingSystem.IsWindows()) File.SetUnixFileMode(target, UnixFileMode.UserRead | UnixFileMode.UserWrite);
            return target;
        }
        // Dapr scans a LocalPath's directory. Never expose owner keys/custody or ambient
        // default components through that resource path; each selected component owns one directory.
        stateStorePath = CopyOwnerComponent(stateStorePath, "statestore");
        pubSubPath = CopyOwnerComponent(developmentProfile.PubSubComponentPath!, "pubsub");
        configStorePath = CopyOwnerComponent(developmentProfile.ConfigStoreComponentPath!, "configstore");
        if (preparation is not null)
        {
            eventStoreAcl = preparation.Isolate(eventStoreAcl, workspace, controlPorts.Sentry);
            worksAcl = preparation.Isolate(worksAcl, workspace, controlPorts.Sentry);
            adminAcl = preparation.Isolate(adminAcl, workspace, controlPorts.Sentry);
            operationsAcl = preparation.Isolate(operationsAcl, workspace, controlPorts.Sentry);
        }
        var realm = preparation is null ? preparedRealm.AddResource(builder, workspace)
            : preparedRealm.AddStandalone(builder, workspace, preparation);
        if (registrySynthetic is not null)
        {
            string callerPath = Path.Combine(workspace, "registry-synthetic-caller.json");
            using (var stream = new FileStream(callerPath, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                JsonSerializer.Serialize(stream, new
                {
                    authority = realm.Authority,
                    clientId = PlatformRealmContract.RegistryUi,
                    clientSecret = preparedRealm.Secret(PlatformRealmContract.RegistryUi),
                    redirectUri = PlatformLocalRealm.RegistrySyntheticEnrollment.RedirectUri,
                    username = PlatformLocalRealm.RegistrySyntheticEnrollment.Username,
                    password = registrySynthetic.Password,
                    tenant = syntheticTenantId,
                });
            }
            if (!OperatingSystem.IsWindows())
                File.SetUnixFileMode(callerPath, UnixFileMode.UserRead | UnixFileMode.UserWrite);
        }
        preparation?.Require();
        var (sentry, certificateDirectory) = DaprSelfHostedMtls.AddSentry(builder, sentryPath, platformRoot, workspace, controlPorts.Sentry, checkoutRoots: checkouts);
        // Default credentials belong to the workspace and are purged on disposal or failure.
        if (builder.Configuration["Dapr:Mtls:CertificateDirectory"] is not null)
            builder.Services.AddSingleton<IHostedService>(_ => new PlatformCompositionWorkspace(certificateDirectory));
        IResourceBuilder<ContainerResource>? placement = null;
        IResourceBuilder<ContainerResource>? scheduler = null;
        string placementAddress;
        string schedulerAddress;
        if (string.IsNullOrWhiteSpace(configuredPlacement))
        {
            preparation?.Require();
            (placement, scheduler) = DaprSelfHostedMtls.AddControlPlane(builder, sentry, certificateDirectory,
                Path.Combine(preparation?.Root ?? workspace, "scheduler-data"), controlPorts.Placement, controlPorts.Scheduler);
            if (preparation is not null)
            {
                sentry.WithImageSHA256(preparation.Selected.SentryDigest).WithEnvironment(_ => preparation.Require());
                placement.WithImageSHA256(preparation.Selected.PlacementDigest).WithEnvironment(_ => preparation.Require());
                scheduler.WithImageSHA256(preparation.Selected.SchedulerDigest).WithEnvironment(_ => preparation.Require());
            }
            placementAddress = "localhost:" + controlPorts.Placement;
            schedulerAddress = "localhost:" + controlPorts.Scheduler;
        }
        else
        {
            (string? resolvedPlacement, string? resolvedScheduler) = AspireDaprLocalServiceEndpoints.Resolve(
                configuredPlacement!, configuredScheduler!);
            placementAddress = resolvedPlacement ?? throw new InvalidOperationException("Dapr placement endpoint is unavailable.");
            schedulerAddress = resolvedScheduler ?? throw new InvalidOperationException("Dapr scheduler endpoint is unavailable.");
        }

        IResourceBuilder<IDaprComponentResource> resiliency = builder.AddDaprComponent(
            "resiliency", "resiliency", new DaprComponentOptions { LocalPath = resiliencyPath });
        IResourceBuilder<IDaprComponentResource> configStore = builder.AddDaprComponent(
            "configstore", "configuration.redis", new DaprComponentOptions { LocalPath = configStorePath });

        var eventStore = builder.AddProject("eventstore", eventStoreProject)
            .WithEnvironment("MSBUILDDISABLENODEREUSE", "1")
            .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_work_v1__AppId", "works")
            .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_work_v1__MethodName", "process")
            .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_work_v1__TenantId", "*")
            .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_work_v1__Domain", "work")
            .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_work_v1__Version", "v1")
            .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_work-tree_v1__AppId", "works")
            .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_work-tree_v1__MethodName", "process")
            .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_work-tree_v1__TenantId", "*")
            .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_work-tree_v1__Domain", "work-tree")
            .WithEnvironment("EventStore__DomainServices__Registrations__wildcard_work-tree_v1__Version", "v1")
            .WithEnvironment("EventStore__Publisher__TopicOverrides__work", "work.events")
            .WithEnvironment("EventStore__Publisher__TopicOverrides__work-tree", "work-tree.events")
            .WithEnvironment("EventStore__Publisher__DeadLetterTopicPrefix", "commanddeadletter")
            // Projection freshness keeps the SDK's direct ETag/SignalR transport. The broker owns
            // only the declared Works event/DLQ topics; do not advertise an unused wildcard subscription.
            .WithEnvironment("EventStore__ProjectionChanges__Transport", "Direct")
            .WithEnvironment("Dapr__DeclarativeSubscriptions", "true")
            .WithEnvironment("Authentication__DaprInternal__AllowedCallers__0", "works");

        // Development/test limits for this preview only. EventStore's defaults (1000 per minute per tenant,
        // 100 per second per consumer) reject the preview's own internal actor, projection and recovery
        // traffic with 429, and the dropped projection update is an open EventStore defect. These values
        // carry the twelve-source parity load while keeping both SDK limiters finite. Production admission
        // is refused above and must size its own limits.
        foreach ((string key, string value) in DevelopmentRateLimits)
            _ = eventStore.WithEnvironment(key, value);

        foreach ((string key, string value) in WorksTrustedEffectPolicy.ToEventStoreEnvironmentVariables())
            _ = eventStore.WithEnvironment(key, value);

        string delegationDirectory = preparation?.AuditDirectory ?? workspace;
        // The Platform actor project has no launch profile. The SDK sidecar, command
        // gateway and readiness probe all resolve this endpoint by name.
        if (registry || identityEnabled)
            eventStore.WithHttpEndpoint(name: "http");
        if (registry)
        {
            eventStore.WithEnvironment("Platform__Works__RegistryAdmission", "true")
                .WithEnvironment("Platform__Works__RegistryOwnerRevision", registryRevision!)
                .WithEnvironment("Platform__Works__RegistryAuditDirectory", delegationDirectory)
                .WithEnvironment("Platform__Works__DelegationDirectory", delegationDirectory)
                .WithEnvironment("Platform__Works__SyntheticTenantId", syntheticTenantId)
                .WithEnvironment("EventStore__CommandPreAdmissionAuthorization__RequiredDomains__0", "work");
            if (registrySyntheticEnabled && builder.Configuration["Platform:Works:DevelopmentCatalogProfile"] is { Length: > 0 } profilePath)
            {
                string ownerPath = Path.Combine(Path.GetDirectoryName(Path.GetFullPath(profilePath))!, "quiescence-owner.json");
                if (File.Exists(ownerPath))
                    eventStore.WithEnvironment("Platform__Works__StoppedFleetOwner", ownerPath);
            }
        }

        if (preparation is not null)
        {
            preparation.Require();
            var httpPort = eventStore.GetEndpoint("http").Property(EndpointProperty.TargetPort);
            eventStore.WithEnvironment("Platform__Works__RegistryUi__Enabled", "true")
                .WithEnvironment("Platform__Works__RegistryUi__RedirectUri", WorksRegistryPreparation.Redirect)
                .WithEnvironment("Kestrel__Endpoints__Internal__Url", ReferenceExpression.Create($"http://127.0.0.1:{httpPort}"))
                .WithEnvironment("Kestrel__Endpoints__Registry__Url", $"https://{preparation.Selected.Gateway}:443")
                .WithEnvironment("Kestrel__Endpoints__Registry__Certificate__Path", "/run/hexalith/works-registry-gateway/https.pem")
                .WithEnvironment("Kestrel__Endpoints__Registry__Certificate__KeyPath", "/run/hexalith/works-registry-gateway/https.key")
                .WithEnvironment("Logging__LogLevel__Default", "None");
        }

        var admin = builder.AddProject("eventstore-admin", adminProject)
            .WithEnvironment("MSBUILDDISABLENODEREUSE", "1");

        HexalithEventStoreResources eventStoreResources = builder.AddHexalithEventStore(
            eventStore,
            admin,
            adminUI: null,
            eventStoreDaprConfigPath: eventStoreAcl,
            adminServerDaprConfigPath: adminAcl,
            resiliencyConfigPath: resiliencyPath,
            stateStoreComponentPath: stateStorePath,
            eventStoreDaprHttpPort: controlPorts.EventStoreDaprHttp,
            daprPlacementHostAddress: placementAddress,
            daprSchedulerHostAddress: schedulerAddress,
            pubSubComponentPath: pubSubPath);

        IResourceBuilder<ProjectResource> AddWorks(string resourceName)
        {
            IResourceBuilder<ProjectResource> worksHost = builder.AddProject(resourceName, worksProject)
                .WithHttpEndpoint()
                .WithEnvironment("Dapr__DeclarativeSubscriptions", "true")
                .WithEnvironment("Works__Projection__UseSdkDelivery", "true")
                .WithEnvironment("Works__Recovery__UseSdkRuntime", "true")
                .WithEnvironment("EventStore__SubscriberDelivery__DevelopmentOperationsAppId", "eventstore-operations")
                .WithEnvironment("EventStore__Authentication__Authority", string.Empty)
                .WithEnvironment("Works__Query__GatewayWorkloadId", "eventstore")
                .WithEnvironment("Authentication__Workload__Audience", "works")
                .WithEnvironment("Authentication__Workload__AllowedCallers__0", "eventstore")
                .WithEnvironment("Authentication__Workload__AllowedCallers__1", "eventstore-admin")
                .WithEnvironment("WORKS_PLATFORM_RUNTIME", "1")
                .WithEnvironment("ASPNETCORE_HOSTINGSTARTUPASSEMBLIES", typeof(WorksRecoveryHostingStartup).Assembly.GetName().Name!)
                .AddEventStoreDomainModule(
                    eventStoreResources,
                    "works",
                    worksAcl,
                    daprPlacementHostAddress: placementAddress,
                    daprSchedulerHostAddress: schedulerAddress)
                .WithEnvironment("EventStore__CommandGateway__BaseAddress", eventStore.GetEndpoint("http"))
                .WaitFor(eventStoreResources.StateStore);

            if (registry)
            {
                worksHost.WithEnvironment("Platform__Works__RegistryAdmission", "true")
                    .WithEnvironment("Platform__Works__DelegationDirectory", delegationDirectory)
                    .WithEnvironment("Platform__Works__SyntheticTenantId", syntheticTenantId);
                if (registrySyntheticEnabled)
                {
                    worksHost.WithEnvironment("EventStore__Reminders__ReconciliationInterval", "00:00:20")
                        .WithEnvironment("EventStore__Reminders__CatalogOperationTimeout", "00:00:03")
                        .WithEnvironment("EventStore__Reminders__CatalogServiceBudget", "00:00:30")
                        .WithEnvironment("Works__Recovery__ContextReadTimeout", "00:00:03")
                        .WithEnvironment("EventStore__Processes__ReconciliationInterval", "00:00:05")
                        .WithEnvironment("EventStore__Processes__RetryLimit", "10")
                        .WithEnvironment("EventStore__Processes__SupportedCandidateCount", "5")
                        .WithEnvironment("EventStore__Processes__OperationTimeout", "00:00:04")
                        .WithEnvironment("EventStore__Processes__LeaseDuration", "00:00:30")
                        .WithEnvironment("EventStore__Processes__SourceServiceQuantum", "00:01:56")
                        .WithEnvironment("EventStore__Processes__ReadinessMaxAge", "00:30:00");
                }
                if (builder.Configuration["Platform:Works:RegistryCallbacks"] is { Length: > 0 } callbacks)
                    worksHost.WithEnvironment("Platform__Works__RegistryCallbacks", callbacks);
            }

            foreach ((string key, string value) in workTreePolicy.ToWorksEnvironmentVariables())
                _ = worksHost.WithEnvironment(key, value);

            return worksHost;
        }

        var works = AddWorks("works");
        IResourceBuilder<ProjectResource>[] worksHosts = developmentProfile.Replicas == 2 ? [works, AddWorks("works-ha")] : [works];

        // This preview already requires sibling Works sources and a synthetic Platform runtime.
        // Declare that runtime in each ordinary child build before the SDK freezes its deps graph;
        // hosting-startup activation then uses normal dependency resolution, without runtime hooks.
        IResourceBuilder<ProjectResource>[] declaredHosts = registry ? [.. worksHosts, eventStore]
            : proofRuntime is null ? worksHosts : [.. worksHosts, eventStore, admin];
        foreach (var host in declaredHosts)
        {
#pragma warning disable ASPIREEXTENSION001
            var launch = (ProjectLaunchConfiguration)host.Resource.CreateLaunchConfigurationAsync(ExecutableLaunchMode.NoDebug)
                .GetAwaiter().GetResult();
            launch.BuildEnvironment = new Dictionary<string, string>(launch.BuildEnvironment ?? [], StringComparer.Ordinal);
            if (registry && preparation is not null)
            {
                preparation.Require();
                if (launch.BuildConfiguration is { Length: > 0 } configuration && configuration != "Release")
                    throw new InvalidOperationException("Registry packages require Release.");
                var settings = host == eventStore
                    ? PlatformEventStoreExtensionBindings.RegistryPackageBuild(workspace, platformRoot, registryRevision!, launcher: true)
                    : PlatformEventStoreExtensionBindings.RegistryWriterBuild(platformRoot);
                foreach (var pair in settings) launch.BuildEnvironment[pair.Key] = pair.Value;
            }
            else if (worksHosts.Contains(host))
                launch.BuildEnvironment["PlatformWorksRuntimeRoot"] = platformRoot;
            else if (registry && host == eventStore)
                launch.BuildEnvironment[PlatformEventStoreExtensionBindings.BindingsProperty] =
                    PlatformEventStoreExtensionBindings.WriteWorksRegistry(workspace, platformRoot, worksRoot, registryRevision!);
            proofRuntime?.Configure(launch);
            host.WithDebugSupport(_ => Task.FromResult(launch), "project");
#pragma warning restore ASPIREEXTENSION001
        }

        foreach (var host in worksHosts)
        {
            IDaprSidecarResource worksSidecar = SidecarOf(host.Resource)!;
            DaprSidecarOptionsAnnotation options = worksSidecar.Annotations.OfType<DaprSidecarOptionsAnnotation>().Single();
            worksSidecar.Annotations.Remove(options);
            worksSidecar.Annotations.Add(new DaprSidecarOptionsAnnotation(options.Options with
            {
                ResourcesPaths = (options.Options.ResourcesPaths ?? []).Append(Path.Combine(components, "works")).ToImmutableHashSet(StringComparer.Ordinal),
            }));

        // Gateway startup discovers this module's protected metadata. A readiness wait in the opposite
        // direction prevents either service from starting; keep the SDK's references and sidecar wiring.
        foreach (WaitAnnotation wait in host.Resource.Annotations.OfType<WaitAnnotation>()
            .Where(wait => ReferenceEquals(wait.Resource, eventStore.Resource)).ToArray())
            host.Resource.Annotations.Remove(wait);
        }

        SdkReadinessHealthCheck.Attach(builder, eventStore);
        foreach (var host in worksHosts) SdkReadinessHealthCheck.Attach(builder, host);
        builder.CreateResourceBuilder(SidecarOf(eventStore.Resource)!).WithReference(configStore);

        var operations = builder.AddProject("eventstore-operations", operationsProject)
            .WithHttpEndpoint()
            .WithHttpHealthCheck("/alive")
            .WithEnvironment("DOTNET_ENVIRONMENT", builder.Environment.EnvironmentName)
            .WithEnvironment("DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER", "1")
            .WithEnvironment("MSBUILDDISABLENODEREUSE", "1")
            .WithEnvironment("EventStoreOperations__PubSubName", "pubsub")
            .WithEnvironment("EventStoreOperations__TopicName", "deadletter.work.events")
            .WithEnvironment("EventStoreOperations__AdditionalSubscriberDomains__0", "work-tree")
            .WithEnvironment("EventStoreOperations__CaptureRoute", "/dead-letters/work/events")
            .WithEnvironment("EventStoreOperations__AdminCallerAppId", "eventstore-admin")
            .WithEnvironment("EventStoreOperations__ReplayAppId", "works")
            .WithEnvironment("EventStoreOperations__ReplayMethodName", "work/events")
            .WithEnvironment("EventStoreOperations__IsolatedSubscriberRecovery", "true")
            // The one-MiB event writer payload expands in the Base64 CloudEvent and observation wrapper.
            .WithEnvironment("EventStoreOperations__MaxBodyBytes", "1572864")
            .WithReference(works)
            .WaitForStart(works)
            .WaitFor(eventStoreResources.StateStore)
            .WithDaprSidecar(sidecar => sidecar
                .WithOptions(new DaprSidecarOptions
                {
                    AppId = "eventstore-operations",
                    Config = operationsAcl,
                    EnableAppHealthCheck = true,
                    AppHealthCheckPath = "/alive",
                    PlacementHostAddress = placementAddress,
                    SchedulerHostAddress = schedulerAddress,
                })
                .WithReference(eventStoreResources.StateStore)
                .WithReference(eventStoreResources.PubSub));

        _ = admin
            .WithEnvironment("AdminServer__OperationsAppId", "eventstore-operations")
            .WithReference(operations)
            .WaitFor(operations);

        foreach (IDaprSidecarResource sidecar in builder.Resources
            .OfType<ProjectResource>()
            .Select(SidecarOf)
            .OfType<IDaprSidecarResource>()
            .Distinct())
        {
            _ = builder.CreateResourceBuilder(sidecar).WithReference(resiliency);
        }

        foreach (ProjectResource project in builder.Resources
            .OfType<ProjectResource>()
            .Where(static project => SidecarOf(project) is not null).ToArray())
        {
            if (preparation is not null)
                builder.CreateResourceBuilder(project).WithEnvironment(context =>
                {
                    preparation.Validate(builder);
                    preparation.RequireRuntime(daprHome);
                    foreach (string key in new[] { "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy",
                        "all_proxy", "OTEL_EXPORTER_OTLP_ENDPOINT", "OTEL_EXPORTER_OTLP_HEADERS" })
                        context.EnvironmentVariables.Remove(key);
                    context.EnvironmentVariables["NO_PROXY"] = "*";
                    context.EnvironmentVariables["OTEL_SDK_DISABLED"] = "true";
                    context.EnvironmentVariables["DOTNET_EnableDiagnostics"] = "0";
                });
            IDaprSidecarResource securedSidecar = SidecarOf(project)!;
            var runtimeOptions = securedSidecar.Annotations.OfType<DaprSidecarOptionsAnnotation>().Single();
            securedSidecar.Annotations[securedSidecar.Annotations.IndexOf(runtimeOptions)] = new DaprSidecarOptionsAnnotation(runtimeOptions.Options with
            {
                RuntimePath = daprHome,
            });
            DaprSelfHostedMtls.ConfigureSidecar(
                builder.CreateResourceBuilder(project),
                SidecarOf(project)!,
                sentry,
                certificateDirectory,
                placement,
                scheduler);
            _ = builder.CreateResourceBuilder(project).WithGeneratedEventStoreAppChannelToken();
        }

        builder.Services.AddSingleton<IDistributedApplicationEventingSubscriber>(new PlatformDaprEndpointSubscriber([], certificateDirectory, "127.0.0.1:" + controlPorts.Sentry, workspace));

        foreach (IResourceBuilder<ProjectResource> jwtValidator in new[] { eventStore, admin, operations }.Concat(worksHosts))
        {
            string workloadAudience = worksHosts.Contains(jwtValidator) ? "works" : "eventstore";
            _ = realm.ConfigureValidator(jwtValidator, builder.Configuration, HexalithEventStoreSecurityOptions.DefaultAudience, workloadAudience)
                .WithEnvironment("DOTNET_ENVIRONMENT", builder.Environment.EnvironmentName)
                // These source projects retain net10 targets; only this Development graph uses the qualified shared exporter.
                .WithEnvironment("DOTNET_ROLL_FORWARD", "LatestMajor");
        }

        realm.ConfigureWorkloadIssuer(eventStore, "eventstore");
        realm.ConfigureWorkloadIssuer(admin, "eventstore-admin");
        foreach (var host in worksHosts) realm.ConfigureWorkloadIssuer(host, "works", allowBindings: true);
        operations.WithEnvironment("Authentication__WorkloadIssuer__EnableResourceBindingRequests", "false")
            .WithEnvironment("Authentication__WorkloadIssuer__Workload", string.Empty)
            .WithEnvironment("Authentication__WorkloadIssuer__ClientId", string.Empty)
            .WithEnvironment("Authentication__WorkloadIssuer__ClientSecret", string.Empty);

        admin.WithEnvironment("EventStore__RouteCatalog__DevelopmentBootstrap__Role", "admin-receiver");
        operations.WithEnvironment("EventStore__RouteCatalog__DevelopmentBootstrap__Role", "operations-receiver");
        // Read the actual selected child through its launch/build environment. The executable owns
        // both contracts and adapters; Works retains its existing five-package publication inventory.
        proofRuntime?.Verify();
        preparation?.Require();
        var preparedOwner = works.PrepareEventStoreDevelopmentOwnerAsync(TimeSpan.FromMinutes(5)).GetAwaiter().GetResult();
        try
        {
            proofRuntime?.Verify();
            if (registry)
            {
                RequireRegistryDeclarations(preparedOwner.Owner.Contracts);
                if (RequireRegistryOwner(platformRoot, worksRoot) != registryRevision)
                    throw new InvalidOperationException("Works Registry owner changed during preparation.");
            }
            proofRuntime?.ObserveStarts(builder, declaredHosts.Select(host => host.Resource));
            // Preparation has built and hash-verified this selected executable and its SDK.
            // Every physical replica runs that same output; concurrent dotnet-run builds of
            // one project would race the shared static-web-assets intermediates.
            foreach (var host in worksHosts) host.WithArgs("--no-build", "--no-restore");
            preparation?.Require();
            DevelopmentRouteCatalogReceiver CaptureWorksReceiver(IResourceBuilder<ProjectResource> host)
            {
                DevelopmentRouteCatalogReceiver receiver = host.CaptureEventStoreDevelopmentReceiver(eventStore, operations, admin);
                return registry
                    ? receiver with
                    {
                        Invocations =
                        [
                            .. receiver.Invocations,
                            new DevelopmentRouteCatalogInvocation(eventStore, "/process/authorize", ["POST"]),
                        ],
                    }
                    : receiver;
            }
            var catalog = builder.AddEventStoreDevelopmentRouteCatalog(eventStore, [preparedOwner.Owner],
                [eventStore.CaptureEventStoreDevelopmentReceiver([.. worksHosts, admin]) with { TechnicalHttp = true },
                    .. worksHosts.Select(CaptureWorksReceiver),
                    admin.CaptureEventStoreDevelopmentReceiver() with { TechnicalHttp = true, ActorStateOwners = [eventStore] },
                    operations.CaptureEventStoreDevelopmentReceiver(admin, works)], eventStoreResources.StateStore, developmentProfile.Catalog);
            builder.Services.AddSingleton<IHostedService>(_ => new WorksRoutingCatalogLifetime(preparedOwner, catalog));
        }
        catch
        {
            preparedOwner.DisposeAsync().AsTask().GetAwaiter().GetResult();
            throw;
        }

        static IDaprSidecarResource? SidecarOf(ProjectResource project)
        {
            DaprSidecarAnnotation[] annotations = [.. project.Annotations.OfType<DaprSidecarAnnotation>()];
            return annotations.Length switch
            {
                0 => null,
                1 => annotations[0].Sidecar,
                _ => throw new InvalidOperationException(
                    $"Project resource '{project.Name}' has {annotations.Length} Dapr sidecars; expected one."),
            };
        }
    }

    private static string RequireRegistryOwner(string platformRoot, string worksRoot)
    {
        const string dependency = "DependencyNotAvailable: Works Registry requires a jointly confirmed owner with " +
            "RegistryChildCreationEvidenceAdapter, live Registry intents and occurrence-bound works.registry-admit and works.registry-conflict delegation.";
        if (ResolveExistingLinks(worksRoot) != Path.Combine(platformRoot, "references", "Hexalith.Works")
            || !File.Exists(Path.Combine(worksRoot, "src", "Hexalith.Works.Server", "Aggregates", "RegistryChildCreationEvidenceAdapter.cs"))
            || !File.Exists(Path.Combine(worksRoot, "src", "Hexalith.Works.Contracts", "Commands", "AdmitChild.cs"))
            || !File.Exists(Path.Combine(worksRoot, "src", "Hexalith.Works.Contracts", "Commands", "RecordChildConflict.cs")))
            throw new InvalidOperationException(dependency);

        string ReadGit(params string[] args)
        {
            var result = CompositionProcess.RunAsync(CompositionProcess.CreateStartInfo("git", args, worksRoot, null),
                TimeSpan.FromSeconds(10), CancellationToken.None).GetAwaiter().GetResult();
            if (!result.Started || result.ExitCode != 0 || result.TimedOut || result.OutputTruncated)
                throw new InvalidOperationException(dependency);
            return result.Output.Trim();
        }

        string revision = ReadGit("-C", platformRoot, "rev-parse", "HEAD:references/Hexalith.Works");
        if (revision.Length != 40 || ReadGit("rev-parse", "HEAD") != revision
            || ReadGit("status", "--porcelain", "--untracked-files=all") != "")
            throw new InvalidOperationException(dependency);
        return revision;
    }

    internal static void RequireRegistryDeclarations(Assembly owner)
    {
        // The SDK validates the adapter factories against this compiled declaration set.
        CommandIntentDeclaration[] commands = [.. owner.GetCustomAttributes<RouteCatalogDeclarationSourceAttribute>()
            .SelectMany(source => source.SourceType.GetProperty("Commands", BindingFlags.Public | BindingFlags.Static)
                ?.GetValue(null) as IEnumerable<CommandIntentDeclaration> ?? [])];
        foreach ((string domain, string command) in WorksTrustedEffectPolicy.RegistryIntents)
        {
            if (commands.Count(entry => entry.Route.Kind == "command" && entry.Route.ContractVersion == "v1"
                && entry.Route.Domain == domain && entry.Route.MessageType == command) != 1)
                throw new InvalidOperationException($"DependencyNotAvailable: Works live intent {domain}/{command}.");
        }
    }

    /// <summary>Resolves the outer Platform checkout root independently of nested AppHost markers.</summary>
    internal static string LocatePlatformRoot(string appHostDirectory)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(appHostDirectory);
        string fullDirectory = Path.TrimEndingDirectorySeparator(ResolveExistingLinks(appHostDirectory));
        string? solutionRoot = null;
        string? gitRoot = null;
        string? outermostAppHost = null;

        for (DirectoryInfo? directory = new(fullDirectory); directory is not null; directory = directory.Parent)
        {
            string candidate = directory.FullName;
            if (solutionRoot is null && File.Exists(Path.Combine(candidate, "Hexalith.Platform.slnx")))
            {
                solutionRoot = candidate;
            }

            if (gitRoot is null && HasGitMarker(candidate))
            {
                gitRoot = candidate;
            }

            if (HasAppHostMarkers(candidate))
            {
                outermostAppHost = candidate;
            }
        }

        return solutionRoot ?? gitRoot ?? outermostAppHost ?? fullDirectory;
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
            var entry = new DirectoryInfo(candidate);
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

    private static bool HasGitMarker(string directory)
    {
        string gitPath = Path.Combine(directory, ".git");
        return Directory.Exists(gitPath) || File.Exists(gitPath);
    }

    private static bool HasAppHostMarkers(string directory)
        => File.Exists(Path.Combine(directory, "apphost.cs"))
            && File.Exists(Path.Combine(directory, "aspire.config.json"));
}
