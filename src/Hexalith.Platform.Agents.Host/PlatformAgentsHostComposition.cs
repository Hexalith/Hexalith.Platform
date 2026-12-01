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
using Hexalith.Agents.Server.Projections;
using Hexalith.EventStore.Client.Gateway;
using Hexalith.EventStore.Client.Registration;
using Hexalith.EventStore.Contracts.Commands;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.DomainService;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.Parties.Client.Extensions;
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
        IGovernanceScopeGuard? installedPrivateGuard = null,
        IAgentDependencyAvailability? availability = null)
    {
        ArgumentNullException.ThrowIfNull(builder);
        if (owningProcessInstallation is not null && privateHandles is not null)
        {
            throw new InvalidOperationException("Cannot supply both owningProcessInstallation and privateHandles.");
        }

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
        RegisterPlatformAuthorityPorts(builder.Services, availability);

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

            builder.Services.TryAddSingleton<IAgentsTrustedEnvelopeContextAccessor, AsyncLocalAgentsTrustedEnvelopeContextAccessor>();
            builder.Services.TryAddSingleton<PlatformTrustedCommandProofLedger>();
            builder.Services.Replace(ServiceDescriptor.Singleton<IAgentTrustedCommandAdmission>(provider =>
            {
                Func<CancellationToken, Task<bool>> readinessProbe = async ct =>
                {
                    HealthCheckServiceOptions options = provider.GetRequiredService<IOptions<HealthCheckServiceOptions>>().Value;
                    HealthCheckRegistration? spoolCheck = options.Registrations.FirstOrDefault(
                        static registration => string.Equals(registration.Name, "agents-security-audit", StringComparison.Ordinal));
                    if (spoolCheck is null)
                    {
                        return false;
                    }

                    HealthCheckResult result = await spoolCheck.Factory(provider)
                        .CheckHealthAsync(new HealthCheckContext { Registration = spoolCheck }, ct)
                        .ConfigureAwait(false);
                    return result.Status == HealthStatus.Healthy;
                };

                return new PlatformAgentTrustedCommandAdmission(
                    provider.GetRequiredService<TrustedEnvelopeReplayVerifier>(),
                    provider.GetRequiredService<PlatformSecurityDenialRecorder>(),
                    readinessProbe,
                    provider.GetRequiredService<IAgentsTrustedEnvelopeContextAccessor>(),
                    provider.GetRequiredService<IAgentDependencyAvailability>(),
                    provider.GetRequiredService<PlatformTrustedCommandProofLedger>());
            }));

            builder.Services.Replace(ServiceDescriptor.Singleton<IAgentsTrustedCommandProofReader>(provider =>
                new PlatformAgentsTrustedCommandProofReader(
                    provider.GetRequiredService<PlatformTrustedCommandProofLedger>(),
                    "agents")));
        }
        else if (privateHandles is not null)
        {
            builder.Services.AddPlatformAgentsPrivateCapabilities(privateHandles);
        }
        else
        {
            ReplaceHealthCheck(
                builder.Services,
                "agents-security-audit",
                new HealthCheckRegistration(
                    "agents-security-audit",
                    static _ => new FailClosedReadinessCheck("DependencyNotAvailable: EXT-HOST-1 security-audit-spool."),
                    failureStatus: null,
                    tags: ["ready"]));
            ReplaceHealthCheck(
                builder.Services,
                "agents-protection-fr34",
                new HealthCheckRegistration(
                    "agents-protection-fr34",
                    static _ => new FailClosedReadinessCheck("DependencyNotAvailable: EXT-PROTECTION-1 FR-34."),
                    failureStatus: null,
                    tags: ["ready"]));
        }

        if (builder.Configuration.GetValue<bool>("Agents:Workflow:Enabled"))
        {
            // Explicit opt-in only; resolve availability without building a temporary ServiceProvider.
            IAgentDependencyAvailability resolvedAvailability = availability
                ?? ResolveAvailabilityWithoutServiceProvider(builder.Services);
            builder.Services.AddAgentsInteractionWorkflow(resolvedAvailability);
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

        services.AddHealthChecks();
        ReplaceHealthCheck(
            services,
            "agents-security-audit",
            new HealthCheckRegistration(
                "agents-security-audit",
                _ => new PrivateSpoolReadinessCheck(readinessProbe),
                failureStatus: null,
                tags: ["ready"]));

        if (handles.Fr34Gate is { } gate)
        {
            services.AddSingleton(gate);
            services.AddHostedService<Fr34ProtectionStartupGate>();
            ReplaceHealthCheck(
                services,
                "agents-protection-fr34",
                new HealthCheckRegistration(
                    "agents-protection-fr34",
                    _ => new PrivateFr34ReadinessCheck(gate),
                    failureStatus: null,
                    tags: ["ready"]));
        }
        else
        {
            ReplaceHealthCheck(
                services,
                "agents-protection-fr34",
                new HealthCheckRegistration(
                    "agents-protection-fr34",
                    static _ => new FailClosedReadinessCheck("DependencyNotAvailable: EXT-PROTECTION-1 FR-34."),
                    failureStatus: null,
                    tags: ["ready"]));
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
        string? bundleRoot = configuration["Agents:Bundle:Root"];
        string? manifestPath = configuration["Agents:Bundle:ManifestPath"];
        if (string.IsNullOrWhiteSpace(bundleRoot) && string.IsNullOrWhiteSpace(manifestPath))
        {
            return;
        }

        if (string.IsNullOrWhiteSpace(bundleRoot) || string.IsNullOrWhiteSpace(manifestPath))
        {
            throw new InvalidDataException("Agents bundle immutability verification requires both Agents:Bundle:Root and Agents:Bundle:ManifestPath.");
        }

        string manifestJson = AgentsBundleImmutabilityVerifier.ReadManifestFile(manifestPath);
        _ = AgentsBundleImmutabilityVerifier.Verify(bundleRoot, manifestJson);
    }

    private static IAgentDependencyAvailability ResolveAvailabilityWithoutServiceProvider(IServiceCollection services)
    {
        if (services.LastOrDefault(static d => d.ServiceType == typeof(IAgentDependencyAvailability))?.ImplementationInstance is IAgentDependencyAvailability existing)
        {
            return existing;
        }

        IPlatformInstalledAvailabilityStore store =
            services.LastOrDefault(static d => d.ServiceType == typeof(IPlatformInstalledAvailabilityStore))?.ImplementationInstance as IPlatformInstalledAvailabilityStore
            ?? new FailClosedInstalledAvailabilityStore();
        TimeProvider clock =
            services.LastOrDefault(static d => d.ServiceType == typeof(TimeProvider))?.ImplementationInstance as TimeProvider
            ?? TimeProvider.System;
        return new PlatformAgentDependencyAvailability(store, clock);
    }

    private static void ReplaceHealthCheck(IServiceCollection services, string name, HealthCheckRegistration registration)
    {
        services.AddHealthChecks();
        services.Configure<HealthCheckServiceOptions>(options =>
        {
            HealthCheckRegistration[] prior = options.Registrations
                .Where(existing => string.Equals(existing.Name, name, StringComparison.Ordinal))
                .ToArray();
            foreach (HealthCheckRegistration existing in prior)
            {
                options.Registrations.Remove(existing);
            }

            options.Registrations.Add(registration);
        });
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
        services.Configure<AgentSetupReadModelOptions>(configuration.GetSection(AgentSetupReadModelOptions.SectionName));
        services.Configure<ProviderCatalogReadModelOptions>(configuration.GetSection(ProviderCatalogReadModelOptions.SectionName));

        if (configuration.GetSection("Parties").Exists())
        {
            services.AddPartiesClient(configuration);
        }

        services.TryAddScoped<IAgentPartyDirectory, PartiesAgentPartyDirectory>();
        services.TryAddSingleton<IAgentCommandIdentityFactory, AgentCommandIdentityFactory>();
        services.TryAddSingleton<IAgentAdministrationContextProvider, HttpAgentAdministrationContextProvider>();
        services.TryAddSingleton<IAgentAuditGovernanceReadinessProvider, AgentAuditGovernanceReadinessProvider>();
        services.TryAddSingleton<IAgentCommandDispatcher, DeferredAgentCommandDispatcher>();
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

        services.AddScoped<AgentPartyIdentityOrchestrator>();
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
        services.AddScoped<AutomaticInteractionIntakeOrchestrator>();
        services.AddScoped<InteractionOutboxRecoveryOrchestrator>();
        services.AddScoped<AutomaticInteractionStepOrchestrator>();

        string? baseUrl = configuration["Agents:EventStore:BaseUrl"];
        string? appId = configuration["Agents:EventStore:AppId"];
        if (!string.IsNullOrWhiteSpace(baseUrl)
            && !string.IsNullOrWhiteSpace(appId)
            && Uri.TryCreate(baseUrl, UriKind.Absolute, out Uri? baseAddress)
            && (baseAddress.Scheme == Uri.UriSchemeHttp || baseAddress.Scheme == Uri.UriSchemeHttps))
        {
            string? daprApiToken = configuration["Agents:EventStore:DaprApiToken"];
            IHttpClientBuilder gatewayBuilder = services
                .AddEventStoreGatewayClient(options => options.BaseAddress = baseAddress)
                .AddEventStoreDaprServiceInvocation(appId, daprApiToken);

            services.TryAddScoped<IAgentCommandStatusReader>(provider => new PlatformEventStoreAgentCommandStatusReader(domain =>
                new EventStoreGatewayClient(
                    provider.GetRequiredService<IHttpClientFactory>().CreateClient(gatewayBuilder.Name),
                    provider.GetRequiredService<IOptions<EventStoreGatewayClientOptions>>(),
                    new PlatformCommandStatusWorkloadAssertionSource(
                        provider.GetService<IEventStoreGatewayWorkloadAssertionSource>(),
                        domain))));

            services.Replace(ServiceDescriptor.Singleton<IAgentCommandDispatcher, EventStoreAgentCommandDispatcher>());
            services.Replace(ServiceDescriptor.Scoped<IAgentAdministrationOperations, EventStoreAgentAdministrationOperations>());
            services.Replace(ServiceDescriptor.Scoped<IProviderCatalogOperations, EventStoreProviderCatalogOperations>());
            services.Replace(ServiceDescriptor.Scoped<IProviderCatalogReader, ProjectedProviderCatalogReader>());
            services.Replace(ServiceDescriptor.Scoped<IAgentsClient>(provider => AgentsClient.WithProviderCatalog(
                provider.GetRequiredService<IProviderCatalogOperations>(),
                provider.GetRequiredService<IAgentAdministrationOperations>())));
        }
        else
        {
            services.TryAddSingleton<IAgentCommandStatusReader, DeferredAgentCommandStatusReader>();
        }
    }

    private static void RegisterPlatformAuthorityPorts(IServiceCollection services, IAgentDependencyAvailability? availability)
    {
        services.TryAddSingleton<IPlatformInstalledAvailabilityStore, FailClosedInstalledAvailabilityStore>();
        services.TryAddSingleton<IPlatformTenantAuthorityBackend, UnavailablePlatformTenantAuthorityBackend>();
        services.TryAddSingleton<IPlatformHumanActorBackend, UnavailablePlatformHumanActorBackend>();
        services.TryAddSingleton<IPlatformApproverEvidenceBackend, UnavailablePlatformApproverEvidenceBackend>();
        services.TryAddSingleton<IPlatformAuditAuthorizationBackend, UnavailablePlatformAuditAuthorizationBackend>();

        if (availability is not null)
        {
            services.Replace(ServiceDescriptor.Singleton(availability));
        }
        else
        {
            services.Replace(ServiceDescriptor.Singleton<IAgentDependencyAvailability, PlatformAgentDependencyAvailability>());
        }

        services.Replace(ServiceDescriptor.Singleton<ICurrentTenantAuthoritySource, PlatformCurrentTenantAuthoritySource>());
        services.Replace(ServiceDescriptor.Singleton<ICurrentHumanActorSource, PlatformCurrentHumanActorSource>());
        services.Replace(ServiceDescriptor.Singleton<ICurrentApproverEvidenceSource, PlatformCurrentApproverEvidenceSource>());
        services.Replace(ServiceDescriptor.Singleton<IAgentInteractionAuditAuthority, PlatformAgentInteractionAuditAuthority>());
        services.Replace(ServiceDescriptor.Singleton<ITenantAccessReader, ProjectedTenantAccessReader>());
        services.Replace(ServiceDescriptor.Singleton<IApproverPolicyResolver, ProjectedApproverPolicyResolver>());
        services.TryAddSingleton<IAgentTrustedCommandAdmission, UnavailableAgentTrustedCommandAdmission>();
    }

    private sealed class FailClosedReadinessCheck(string description) : IHealthCheck
    {
        public Task<HealthCheckResult> CheckHealthAsync(HealthCheckContext context, CancellationToken cancellationToken = default)
            => Task.FromResult(HealthCheckResult.Unhealthy(description));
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

    private sealed class PlatformCommandStatusWorkloadAssertionSource(
        IEventStoreGatewayWorkloadAssertionSource? source,
        string domain) : IEventStoreGatewayWorkloadAssertionSource
    {
        public ValueTask<string?> IssueAsync(string operation, string tenant, CancellationToken cancellationToken)
            => IssueAsync(operation, tenant, domain, cancellationToken);

        public ValueTask<string?> IssueAsync(string operation, string tenant, string requestedDomain, CancellationToken cancellationToken)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return source is not null
                && operation == EventStoreGatewayWorkloadOperations.CommandStatus
                && string.Equals(domain, requestedDomain, StringComparison.Ordinal)
                ? source.IssueAsync(operation, tenant, domain, cancellationToken)
                : ValueTask.FromResult<string?>(null);
        }
    }

    private sealed class PlatformEventStoreAgentCommandStatusReader(
        Func<string, IEventStoreGatewayClient> gatewayFactory) : IAgentCommandStatusReader
    {
        public bool SupportsScope(string tenantId, string domain)
            => !string.IsNullOrWhiteSpace(tenantId)
                && !string.IsNullOrWhiteSpace(domain)
                && !string.Equals(tenantId, "system", StringComparison.Ordinal);

        public Task<bool?> WasRejectedAsync(string messageId, CancellationToken ct)
        {
            ct.ThrowIfCancellationRequested();
            return Task.FromResult<bool?>(null);
        }

        public async Task<bool?> WasRejectedAsync(string tenantId, string domain, string messageId, string correlationId, CancellationToken ct)
        {
            CommandStatusQueryResponse? status = await ReadAsync(tenantId, domain, messageId, correlationId, ct).ConfigureAwait(false);
            return status?.IsRejected is true ? true : null;
        }

        public async Task<CommandStatusQueryResponse?> ReadAsync(
            string tenantId,
            string domain,
            string messageId,
            string? correlationId,
            CancellationToken ct)
        {
            ct.ThrowIfCancellationRequested();
            if (string.IsNullOrWhiteSpace(tenantId)
                || string.IsNullOrWhiteSpace(domain)
                || string.IsNullOrWhiteSpace(messageId)
                || (correlationId is not null && string.IsNullOrWhiteSpace(correlationId)))
            {
                return null;
            }

            try
            {
                CommandStatusQueryResponse? status = await gatewayFactory(domain)
                    .GetWorkloadCommandStatusAsync(tenantId, messageId, ct)
                    .ConfigureAwait(false);
                ct.ThrowIfCancellationRequested();
                return status is not null
                    && string.Equals(status.TenantId, tenantId, StringComparison.Ordinal)
                    && string.Equals(status.Domain, domain, StringComparison.Ordinal)
                    && string.Equals(status.MessageId, messageId, StringComparison.Ordinal)
                    && !string.IsNullOrWhiteSpace(status.CorrelationId)
                    && (correlationId is null || string.Equals(status.CorrelationId, correlationId, StringComparison.Ordinal))
                    && Enum.IsDefined((CommandStatus)status.StatusCode)
                    && string.Equals(Enum.GetName((CommandStatus)status.StatusCode), status.Status, StringComparison.Ordinal)
                    ? status
                    : null;
            }
            catch (Exception)
            {
                ct.ThrowIfCancellationRequested();
                return null;
            }
        }
    }
}
