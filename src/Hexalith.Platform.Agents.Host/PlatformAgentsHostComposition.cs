namespace Hexalith.Platform.Agents.Host;

using Dapr.Client;
using Hexalith.Agents;
using Hexalith.Agents.Client;
using Hexalith.Agents.EventStore;
using Hexalith.Agents.Server;
using Hexalith.Agents.Server.Api;
using Hexalith.Agents.Server.Application.AgentInteractions;
using Hexalith.Agents.Server.Application.Agents;
using Hexalith.Agents.Server.Composition;
using Hexalith.Agents.Server.Ports;
using Hexalith.EventStore.Client.Gateway;
using Hexalith.EventStore.Client.Registration;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.DomainService;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.Platform.Composition;
using Hexalith.Platform.Custody;
using Hexalith.Platform.Secrets.Runtime;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Diagnostics.HealthChecks;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Diagnostics.HealthChecks;
using Microsoft.Extensions.Options;

/// <summary>
/// Private capability handles passed into the Platform Agents host closure.
/// Raw registrar, spool, and compromise-registrar handles stay captured privately and are never registered in general DI.
/// </summary>
public sealed record PlatformAgentsPrivateHostHandles(
    ITrustedEnvelopeReplayRegistrar ReplayRegistrar,
    ReplicatedSecurityObservationSpool Spool,
    TimeSpan DrainInterval,
    int DrainMaximumCount,
    Fr34ProtectionGate? Fr34Gate = null);

/// <summary>
/// Platform-owned composition for the thin Agents DomainService host wrapping <c>Hexalith.Agents.Server</c>.
/// Binds authority ports, exact availability, AD-30 admission, gateway proof reader, private spool/worker,
/// optional Workflow opt-in, FR-34 readiness gate, and immutable bundle verification without implementing domain logic.
/// </summary>
public static class PlatformAgentsHostComposition
{
    /// <summary>Configures the Platform-owned Agents DomainService host.</summary>
    public static WebApplicationBuilder AddPlatformAgentsHost(
        this WebApplicationBuilder builder,
        PlatformAgentsPrivateHostHandles? privateHandles = null,
        AgentsOwningProcessInstallation? owningProcessInstallation = null,
        DaprClient? owningProcessDaprClient = null,
        IGovernanceScopeGuard? installedPrivateGuard = null)
    {
        ArgumentNullException.ThrowIfNull(builder);

        VerifyConfiguredBundleImmutability(builder.Configuration);

        builder.AddEventStoreDomainService(
            typeof(AgentsAssemblyMarker).Assembly,
            typeof(ServerAssemblyMarker).Assembly);

        builder.Services.AddDaprClient();
        builder.Services.AddEventStoreReadModelStore();
        builder.Services.AddHttpContextAccessor();
        builder.Services.TryAddSingleton<TimeProvider>(TimeProvider.System);

        ConfigureHumanAuthentication(builder);
        RegisterAgentsOrchestratorsAndDefaults(builder.Services, builder.Configuration);
        RegisterPlatformAuthorityPorts(builder.Services);

        if (owningProcessInstallation is not null)
        {
            if (owningProcessDaprClient is null || installedPrivateGuard is null)
            {
                throw new InvalidOperationException("DependencyNotAvailable: EXT-HOST-1 owning-process DaprClient and private IGovernanceScopeGuard are required.");
            }

            builder.Services.AddInstalledAgentsOwningProcess(
                owningProcessDaprClient,
                owningProcessInstallation,
                installedPrivateGuard,
                TimeProvider.System);
        }

        if (privateHandles is not null)
        {
            builder.Services.AddPlatformAgentsPrivateCapabilities(privateHandles);
        }

        if (builder.Configuration.GetValue<bool>("Agents:Workflow:Enabled"))
        {
            // Explicit opt-in only; AddAgentsInteractionWorkflow enforces OD-DAPR-SECURITY-1 fail-closed.
            using ServiceProvider probe = builder.Services.BuildServiceProvider();
            IAgentDependencyAvailability availability = probe.GetRequiredService<IAgentDependencyAvailability>();
            builder.Services.AddAgentsInteractionWorkflow(availability);
        }

        return builder;
    }

    /// <summary>
    /// Captures the private replay registrar, replicated denial spool, drain worker, FR-34 gate, and AD-30
    /// admission/proof-reader bridge without exposing raw registrar or spool objects in general DI.
    /// </summary>
    public static IServiceCollection AddPlatformAgentsPrivateCapabilities(
        this IServiceCollection services,
        PlatformAgentsPrivateHostHandles handles)
    {
        ArgumentNullException.ThrowIfNull(services);
        ArgumentNullException.ThrowIfNull(handles);

        services.AddPlatformCustody();
        services.AddPrivateTrustedEnvelopeVerifier(handles.ReplayRegistrar);
        services.AddPrivateSecurityDenialRecorder(handles.Spool);
        services.AddPrivateSecurityObservationDrainWorker(handles.Spool, handles.DrainInterval, handles.DrainMaximumCount);

        services.TryAddSingleton<IAgentsTrustedEnvelopeContextAccessor, AsyncLocalAgentsTrustedEnvelopeContextAccessor>();
        services.TryAddSingleton<PlatformTrustedCommandProofLedger>();

        // Capture spool readiness only via a private closure delegate; the spool itself never enters DI.
        ReplicatedSecurityObservationSpool capturedSpool = handles.Spool;
        Func<CancellationToken, Task<bool>> readinessProbe = ct => capturedSpool.IsReadyAsync(ct);

        services.Replace(ServiceDescriptor.Singleton<IAgentTrustedCommandAdmission>(provider =>
            new PlatformAgentTrustedCommandAdmission(
                provider.GetRequiredService<TrustedEnvelopeReplayVerifier>(),
                provider.GetRequiredService<PlatformSecurityDenialRecorder>(),
                readinessProbe,
                provider.GetRequiredService<IAgentsTrustedEnvelopeContextAccessor>(),
                provider.GetRequiredService<IAgentDependencyAvailability>(),
                provider.GetRequiredService<PlatformTrustedCommandProofLedger>())));

        services.Replace(ServiceDescriptor.Singleton<IAgentsTrustedCommandProofReader>(provider =>
            new PlatformAgentsTrustedCommandProofReader(
                provider.GetRequiredService<PlatformTrustedCommandProofLedger>(),
                "agents")));

        IHealthChecksBuilder health = services.AddHealthChecks()
            .AddCheck("agents-security-audit", new PrivateSpoolReadinessCheck(readinessProbe), tags: ["ready"]);

        if (handles.Fr34Gate is { } gate)
        {
            services.AddSingleton(gate);
            health.AddCheck("agents-protection-fr34", new PrivateFr34ReadinessCheck(gate), tags: ["ready"]);
        }

        return services;
    }

    /// <summary>
    /// Registers Agents EventStore gateway intent adapters and trusted-command extension policy backed by
    /// the Platform verifier-owned <see cref="IAgentsTrustedCommandProofReader"/>.
    /// </summary>
    public static IServiceCollection AddPlatformAgentsEventStoreGateway(
        this IServiceCollection services,
        string agentsAppId,
        IAgentsTrustedCommandProofReader proofReader)
    {
        ArgumentNullException.ThrowIfNull(services);
        ArgumentException.ThrowIfNullOrWhiteSpace(agentsAppId);
        ArgumentNullException.ThrowIfNull(proofReader);
        return services.AddAgentsEventStore(agentsAppId, proofReader);
    }

    /// <summary>Maps EventStore domain-service endpoints, health endpoints, and policy-gated Agents operations.</summary>
    public static WebApplication UsePlatformAgentsHost(this WebApplication app)
    {
        ArgumentNullException.ThrowIfNull(app);

        app.UseEventStoreDomainService();
        app.MapHealthChecks("/alive", new HealthCheckOptions { Predicate = static _ => false });
        app.MapHealthChecks("/ready", new HealthCheckOptions { Predicate = static check => check.Tags.Contains("ready") });
        app.MapAgentsOperationEndpoints().RequireAuthorization(EventStoreHttpHostSecurityExtensions.HumanPolicy);
        return app;
    }

    internal static void VerifyConfiguredBundleImmutability(IConfiguration configuration)
    {
        string? manifestPath = configuration["Agents:Bundle:ManifestPath"];
        if (string.IsNullOrWhiteSpace(manifestPath))
        {
            return;
        }

        string bundleRoot = configuration["Agents:Bundle:Root"] ?? AppContext.BaseDirectory;
        string manifestJson = File.ReadAllText(manifestPath);
        _ = AgentsBundleImmutabilityVerifier.Verify(bundleRoot, manifestJson);
    }

    private static void ConfigureHumanAuthentication(WebApplicationBuilder builder)
    {
        IConfigurationSection humanJwt = builder.Configuration.GetSection(EventStoreWorkloadAuthenticationDefaults.JwtContractSection);
        if (humanJwt.Exists())
        {
            builder.Services.AddOptions<JwtBearerAuthenticationOptions>().Bind(humanJwt).ValidateOnStart();
            builder.Services.AddSingleton<IValidateOptions<JwtBearerAuthenticationOptions>, ValidateJwtBearerAuthenticationOptions>();
            builder.Services.AddSingleton<IConfigureOptions<JwtBearerOptions>, ConfigureJwtBearerAuthenticationOptions>();
            builder.Services.AddAuthentication().AddJwtBearer();
        }
        else
        {
            builder.Services.AddAuthentication().AddJwtBearer(options =>
                options.Events.OnMessageReceived = context =>
                {
                    context.NoResult();
                    return Task.CompletedTask;
                });
        }
    }

    private static void RegisterAgentsOrchestratorsAndDefaults(IServiceCollection services, IConfiguration configuration)
    {
        services.TryAddSingleton<IAgentCommandIdentityFactory, AgentCommandIdentityFactory>();
        services.TryAddSingleton<IAgentAdministrationContextProvider, HttpAgentAdministrationContextProvider>();
        services.TryAddSingleton<IAgentAuditGovernanceReadinessProvider, AgentAuditGovernanceReadinessProvider>();
        services.TryAddSingleton<IAgentCommandDispatcher, DeferredAgentCommandDispatcher>();
        services.TryAddSingleton<IAgentCommandStatusReader, DeferredAgentCommandStatusReader>();
        services.TryAddSingleton<IProviderCatalogReader, DeferredProviderCatalogReader>();
        services.TryAddSingleton<IAgentConfigurationSnapshotReader, DeferredAgentConfigurationSnapshotReader>();
        services.TryAddSingleton<IConversationAccessReader, DeferredConversationAccessReader>();
        services.TryAddSingleton<IAgentInvocationReadinessReader, DeferredAgentInvocationReadinessReader>();
        services.TryAddSingleton<IAgentInteractionAuditStateReader, DeferredAgentInteractionAuditStateReader>();
        services.TryAddSingleton<IAgentGenerationProvider, DeferredAgentGenerationProvider>();
        services.TryAddSingleton<IContentSafetyEvaluator, DeferredContentSafetyEvaluator>();
        services.TryAddSingleton<IAgentContentSafetyPolicyReader, DeferredAgentContentSafetyPolicyReader>();
        services.TryAddSingleton<IAgentPartyReader, DeferredAgentPartyReader>();
        services.TryAddSingleton<IAgentGeneratedVersionReader, DeferredAgentGeneratedVersionReader>();
        services.TryAddSingleton<IConversationContextTokenMeasurer, DeferredConversationContextTokenMeasurer>();
        services.TryAddSingleton<IConversationContextReader, DeferredConversationContextReader>();
        services.TryAddSingleton<IConversationResponsePoster, DeferredConversationResponsePoster>();
        services.TryAddSingleton<IProposalExpiryPolicyReader, DeferredProposalExpiryPolicyReader>();
        services.TryAddSingleton<IAutomaticInteractionIntakeGate, DeferredAutomaticInteractionIntakeGate>();
        services.TryAddSingleton<IInteractionDirectoryReadiness, DeferredInteractionDirectoryReadiness>();
        services.TryAddSingleton<IConversationAgentStateReader, DeferredConversationAgentStateReader>();
        services.TryAddSingleton<IAgentInteractionStateReader, DeferredAgentInteractionStateReader>();
        services.TryAddSingleton<IInteractionWorkflowScheduler, DeferredInteractionWorkflowScheduler>();
        services.TryAddSingleton<IAutomaticInteractionStepEffects, DeferredAutomaticInteractionStepEffects>();
        services.TryAddSingleton(AgentsClient.Unavailable().ProviderCatalog);
        services.TryAddSingleton<IAgentsClient>(_ => AgentsClient.Unavailable());

        services.AddScoped<AgentProviderSelectionOrchestrator>();
        services.AddScoped<AgentActivationProviderRevalidation>();
        services.AddScoped<AgentResponseModeOrchestrator>();
        services.AddScoped<AgentApproverPolicyOrchestrator>();
        services.AddScoped<AgentContentSafetyPolicyOrchestrator>();
        services.AddScoped<AgentAdministrationOrchestrator>();
        services.AddScoped<ProviderCatalogAdministrationOrchestrator>();
        services.AddScoped<ProviderCatalogMigrationService>();
        services.AddScoped<AgentInteractionRequestOrchestrator>();
        services.AddScoped<AgentInteractionGateOrchestrator>();
        services.AddScoped<AgentInteractionContextOrchestrator>();
        services.AddScoped<AgentInteractionGenerationOrchestrator>();
        services.AddScoped<AgentInteractionPostingOrchestrator>();
        services.AddScoped<AgentInteractionProposalOrchestrator>();
        services.AddScoped<AgentInteractionProposalEditOrchestrator>();
        services.AddScoped<AgentInteractionProposalRegenerationOrchestrator>();
        services.AddScoped<AgentInteractionProposalApprovalOrchestrator>();
        services.AddScoped<AgentInteractionProposalRejectionOrchestrator>();
        services.AddScoped<AgentInteractionProposalAbandonmentOrchestrator>();
        services.AddScoped<AgentInteractionProposalExpiryOrchestrator>();

        string? baseUrl = configuration["Agents:EventStore:BaseUrl"];
        string? appId = configuration["Agents:EventStore:AppId"];
        if (!string.IsNullOrWhiteSpace(baseUrl)
            && !string.IsNullOrWhiteSpace(appId)
            && Uri.TryCreate(baseUrl, UriKind.Absolute, out Uri? baseAddress)
            && (baseAddress.Scheme == Uri.UriSchemeHttp || baseAddress.Scheme == Uri.UriSchemeHttps))
        {
            string? daprApiToken = configuration["Agents:EventStore:DaprApiToken"];
            _ = services
                .AddEventStoreGatewayClient(options => options.BaseAddress = baseAddress)
                .AddEventStoreDaprServiceInvocation(appId, daprApiToken);

            services.Replace(ServiceDescriptor.Singleton<IAgentCommandDispatcher, EventStoreAgentCommandDispatcher>());
            services.Replace(ServiceDescriptor.Scoped<IAgentAdministrationOperations, EventStoreAgentAdministrationOperations>());
            services.Replace(ServiceDescriptor.Scoped<IProviderCatalogOperations, EventStoreProviderCatalogOperations>());
            services.Replace(ServiceDescriptor.Singleton<IProviderCatalogReader, ProjectedProviderCatalogReader>());
            services.Replace(ServiceDescriptor.Scoped<IAgentsClient>(provider => AgentsClient.WithProviderCatalog(
                provider.GetRequiredService<IProviderCatalogOperations>(),
                provider.GetRequiredService<IAgentAdministrationOperations>())));
        }
    }

    private static void RegisterPlatformAuthorityPorts(IServiceCollection services)
    {
        services.TryAddSingleton<IPlatformInstalledAvailabilityStore, FailClosedInstalledAvailabilityStore>();
        services.TryAddSingleton<IPlatformTenantAuthorityBackend, UnavailablePlatformTenantAuthorityBackend>();
        services.TryAddSingleton<IPlatformHumanActorBackend, UnavailablePlatformHumanActorBackend>();
        services.TryAddSingleton<IPlatformApproverEvidenceBackend, UnavailablePlatformApproverEvidenceBackend>();
        services.TryAddSingleton<IPlatformAuditAuthorizationBackend, UnavailablePlatformAuditAuthorizationBackend>();

        services.Replace(ServiceDescriptor.Singleton<IAgentDependencyAvailability, PlatformAgentDependencyAvailability>());
        services.Replace(ServiceDescriptor.Singleton<ICurrentTenantAuthoritySource, PlatformCurrentTenantAuthoritySource>());
        services.Replace(ServiceDescriptor.Singleton<ICurrentHumanActorSource, PlatformCurrentHumanActorSource>());
        services.Replace(ServiceDescriptor.Singleton<ICurrentApproverEvidenceSource, PlatformCurrentApproverEvidenceSource>());
        services.Replace(ServiceDescriptor.Singleton<IAgentInteractionAuditAuthority, PlatformAgentInteractionAuditAuthority>());
        services.Replace(ServiceDescriptor.Singleton<ITenantAccessReader, ProjectedTenantAccessReader>());
        services.Replace(ServiceDescriptor.Singleton<IApproverPolicyResolver, ProjectedApproverPolicyResolver>());
        services.TryAddSingleton<IAgentTrustedCommandAdmission, UnavailableAgentTrustedCommandAdmission>();
    }

    private sealed class PrivateSpoolReadinessCheck(Func<CancellationToken, Task<bool>> probe) : IHealthCheck
    {
        public async Task<HealthCheckResult> CheckHealthAsync(HealthCheckContext context, CancellationToken cancellationToken = default)
            => await probe(cancellationToken).ConfigureAwait(false)
                ? HealthCheckResult.Healthy()
                : HealthCheckResult.Unhealthy("DependencyNotAvailable: EXT-HOST-1 security-audit-spool.");
    }

    private sealed class PrivateFr34ReadinessCheck(Fr34ProtectionGate gate) : IHealthCheck
    {
        public async Task<HealthCheckResult> CheckHealthAsync(HealthCheckContext context, CancellationToken cancellationToken = default)
            => await gate.EvaluateAsync(cancellationToken).ConfigureAwait(false)
                ? HealthCheckResult.Healthy()
                : HealthCheckResult.Unhealthy("DependencyNotAvailable: EXT-PROTECTION-1 FR-34.");
    }
}
