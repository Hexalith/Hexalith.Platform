namespace Hexalith.Platform.Composition;

using System.Collections.Frozen;
using System.Security.Cryptography;
using System.Text.Json;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using Hexalith.Builds.Tooling.Workspace;
using Hexalith.EventStore.Contracts.Routing;
using Hexalith.Platform.CatalogArtifacts;

/// <summary>Binds independently observing hosts to the already generated catalog and existing EventStore activation authority.</summary>
internal sealed class PlatformRoutingCatalogBootstrap
{
    /// <summary>Local grant activated only for the enrolled Memories server.</summary>
    internal const string MemoriesReadPath = "/api/v1/streams/read/workload";
    private static readonly string[] _memoriesBoundStreamReadDomains = ["memories-cases", "memories-memory-units", "memories-tenants"];
    private readonly Dictionary<string, Dictionary<string, string>> _environment = new(StringComparer.Ordinal);
    private PlatformTenantBootstrapAccess? _tenantBootstrap;

    /// <summary>Returns only the actual run-owned Tenants transport delegation required for native setup.</summary>
    internal PlatformTenantBootstrapAccess TenantBootstrapAccess => _tenantBootstrap
        ?? throw new InvalidOperationException("The actual Tenants bootstrap delegation is unavailable.");
    internal string Directory { get; }

    /// <summary>Gets the immutable receiver cohort resolved by the owning composition.</summary>
    internal IReadOnlyDictionary<string, string> ExpectedHosts { get; }

    internal IReadOnlyDictionary<string, string[]> GatewayQueryDomains { get; }

    /// <summary>Gets the catalog commands behind the Tenants synthetic-tenant task, or null when the catalog declares none.</summary>
    internal PlatformOperatorTaskBinding? OperatorTask { get; }

    private PlatformRoutingCatalogBootstrap(PlatformCompositionOptions options, IReadOnlyList<PlatformServerBinding> participants,
        PlatformRoutingCatalog catalog, string rendered, PlatformDaprBindings dapr, IReadOnlyList<PlatformServerBinding> servers,
        IReadOnlyList<string> memoriesReadDomains)
    {
        Directory = catalog.Directory;
        OperatorTask = PlatformOperatorTaskBinding.Resolve(catalog.Envelope, catalog.Directory, catalog.RootDigest);
        // Builds schedules the Tenants environment-creation task; its operator relay submits through the bound Tenants channel.
        bool operatorRelay = (options.RunPlan?.StartupTasks ?? []).Any(task => task.ModuleId == PlatformOperatorTaskBinding.ModuleId
            && task.Name == PlatformOperatorTaskBinding.TaskName && task.InvocationPath is not null);
        GatewayQueryDomains = (from route in catalog.Envelope.Routes
            where route.AppId is "projects" or "conversation" or "folders" or "tenants" or "parties"
            join declaration in catalog.Envelope.Declarations on route.RouteId equals declaration.RouteId
            where declaration.Kind == "query"
            group declaration.Domain by route.AppId).ToFrozenDictionary(group => group.Key,
                group => group.Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).ToArray(), StringComparer.Ordinal);
        ExpectedHosts = participants.ToFrozenDictionary(server => server.ResourceId, server => server.AppId, StringComparer.Ordinal);
        string[] hosts = participants.Select(server => server.ResourceId).Order(StringComparer.Ordinal).ToArray();
        foreach (var server in participants)
        {
            var environment = new Dictionary<string, string>(StringComparer.Ordinal)
            {
                ["EventStore__RouteCatalog__DevelopmentBootstrap__Directory"] = catalog.Directory,
                ["EventStore__RouteCatalog__DevelopmentBootstrap__HostId"] = server.ResourceId,
                ["EventStore__RouteCatalog__DevelopmentBootstrap__CoordinatorHostId"] = "eventstore",
                ["EventStore__RouteCatalog__DevelopmentBootstrap__AttemptId"] = options.RunPlan?.AttemptId ?? catalog.InstanceId,
                ["EventStore__RouteCatalog__DevelopmentBootstrap__InstanceId"] = catalog.InstanceId,
                ["EventStore__RouteCatalog__DevelopmentBootstrap__CatalogPath"] = catalog.CatalogPath,
                ["EventStore__RouteCatalog__DevelopmentBootstrap__RootDigest"] = catalog.RootDigest,
                ["EventStore__RouteCatalog__DevelopmentBootstrap__ComponentPath"] = Path.Combine(rendered, "routing-catalog.yaml"),
                ["EventStore__RouteCatalog__DevelopmentBootstrap__AccessControlPath"] = Path.Combine(rendered, "accesscontrol." + server.AppId + ".yaml"),
                ["EventStore__RouteCatalog__StateStore"] = AuthorityName(catalog.InstanceId),
                ["EventStore__RouteCatalog__StateKey"] = catalog.InstanceId + "-authority",
                ["EventStore__DomainService__AppId"] = server.AppId,
                ["EventStore__DomainService__ServiceVersion"] = "v1",
                ["Authentication__Workload__Audience"] = server.AppId,
            };
#if HEXALITH_PLATFORM_V2_CATALOG
            environment["EventStore__RouteCatalog__DevelopmentBootstrap__BindingVersion"] = "2";
            if (server.ResourceId == "eventstore")
                environment["EventStore__RouteCatalog__DevelopmentBootstrap__ReceiverProfile"] = Hexalith.EventStore.Contracts.Routing.RouteCatalogTechnicalHttpPolicy.FenceVersion;
#endif
            for (int index = 0; index < hosts.Length; index++) environment["EventStore__RouteCatalog__DevelopmentBootstrap__RequiredHostIds__" + index] = hosts[index];
            string[] selected = servers.Select(item => item.AppId).Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).ToArray();
            for (int index = 0; index < selected.Length; index++) environment["EventStore__RouteCatalog__DevelopmentBootstrap__SelectedAppIds__" + index] = selected[index];
            environment["EventStore__RouteCatalog__DevelopmentBootstrap__DeclaredInvocations"] = JsonSerializer.Serialize(dapr.DeclaredInvocations(server.AppId));
            _environment.Add(server.ResourceId, environment);
        }
        var gateway = _environment["eventstore"];
        if (_environment.TryGetValue("conversations-api", out var conversationsApi))
        {
            conversationsApi["EventStore__RouteCatalog__DevelopmentBootstrap__Role"] = "aux-client";
            conversationsApi["ASPNETCORE_HOSTINGSTARTUPASSEMBLIES"] = "Hexalith.EventStore.ServiceDefaults";
            gateway["Authentication__QueryAuthority__RequiredQueries__conversations__0"] = "conversation-detail";
            gateway["Authentication__QueryAuthority__RequiredQueries__conversations__1"] = "conversation-list";
        }
        if (_environment.TryGetValue("projects", out var projects))
        {
            projects["Projects__DevelopmentRouteCatalog__Enabled"] = "true";
            using RSA proof = RSA.Create(2048);
            projects["Authentication__BoundStreamRead__PrivateKey"] = Convert.ToBase64String(proof.ExportPkcs8PrivateKey());
            gateway["Authentication__BoundStreamRead__PublicKeys__projects"] = Convert.ToBase64String(proof.ExportSubjectPublicKeyInfo());
            gateway["Authentication__BoundStreamRead__AllowedDomains__projects"] = "projects";
            string[] allowedOwnerQueries = ResolveProjectsAllowedOwnerQueries(catalog.Envelope, _environment.Keys.ToHashSet(StringComparer.Ordinal));
            if (allowedOwnerQueries.Length > 0)
                gateway["Authentication__BoundOwnerQuery__AllowedQueries__projects"] = string.Join(',', allowedOwnerQueries);
            string[] queries = catalog.Envelope.Declarations.Where(declaration => declaration.Domain == "projects"
                && declaration.Kind == "query" && declaration.Execution?.RequiresDelegatedContext != true)
                .Select(declaration => declaration.MessageType!).Order(StringComparer.Ordinal).ToArray();
            for (int index = 0; index < queries.Length; index++)
                gateway["Authentication__QueryAuthority__RequiredQueries__projects__" + index] = queries[index];
        }
        gateway["Authentication__DaprInternal__Audience"] = participants.Single(server => server.ResourceId == "eventstore").AppId;
        if (_environment.TryGetValue("memories", out var memories)) memories["EventStore__CommandGateway__Audience"] = gateway["Authentication__DaprInternal__Audience"];
        gateway["EventStore__IdempotencyAdmission__Enabled"] = "true";
        gateway["EventStore__IdempotencyAdmission__DigestKeySource"] = "Configuration";
        gateway["EventStore__IdempotencyAdmission__ActiveDigestKeyVersion"] = "development-v1";
        gateway["EventStore__IdempotencyAdmission__DigestKeys__development-v1"] = Convert.ToBase64String(RandomNumberGenerator.GetBytes(32));
        gateway["EventStore__IdempotencyAdmission__DigestKeySecretStoreName"] = "secretstore";
        gateway["EventStore__IdempotencyAdmission__DigestKeySecretName"] = "eventstore-idempotency-ring";
        gateway["EventStore__IdempotencyAdmission__DigestKeySecretGeneration"] = "development-v1";
        for (int index = 0; index < catalog.OwnerAssemblies.Count; index++) gateway["EventStore__RouteCatalog__DevelopmentBootstrap__OwnerAssemblies__" + index] = catalog.OwnerAssemblies[index];
        for (int index = 0; index < catalog.AdapterAssemblies.Count; index++) gateway["EventStore__RouteCatalog__DevelopmentBootstrap__AdapterAssemblies__" + index] = catalog.AdapterAssemblies[index];
        foreach (var participant in participants.Where(server => server.AppId is "tenants" or "memories"))
        {
            using var proofKey = RSA.Create(2048);
            // EventStore verifies both proof purposes against the workload's single run-owned public key.
            string privateKey = Convert.ToBase64String(proofKey.ExportPkcs8PrivateKey());
            _environment[participant.ResourceId]["Authentication__BoundStreamRead__PrivateKey"] = privateKey;
            gateway["Authentication__BoundStreamRead__PublicKeys__" + participant.AppId] = Convert.ToBase64String(proofKey.ExportSubjectPublicKeyInfo());
            var domains = catalog.Envelope.Declarations.Where(declaration => catalog.Envelope.Routes.Any(route => route.RouteId == declaration.RouteId
                && (route.AppId == participant.AppId || participant.AppId == "memories" && route.AppId.StartsWith("memories-", StringComparison.Ordinal))))
                .Select(declaration => declaration.Domain).Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal);
            if (participant.AppId == "memories")
            {
                _environment[participant.ResourceId]["EventStore__CommandGateway__BoundCommand__PrivateKeyPkcs8Base64"] = privateKey;
                gateway["Authentication__BoundCommand__AllowedDomains__memories"] = string.Join(',', domains);
                gateway["Authentication__BoundStreamRead__AllowedDomains__memories"] = string.Join(',', memoriesReadDomains);
                gateway["Authentication__BoundStreamRead__RequireProof__memories"] = "true";
            }
            else
            {
                gateway["Authentication__BoundStreamRead__AllowedDomains__tenants"] = string.Join(',', domains);
            }
            bool partiesTest = options.RunPlan?.SelectedTest?.ModuleId == "parties";
            if (participant.AppId == "tenants" && (partiesTest || operatorRelay || options.CandidateProof?.Memories == true))
            {
                // Native preparation and the operator relay submit the same two internal commands: the bootstrap and the
                // synthetic tenant. Only their domains are admitted on the bound Tenants channel.
                IReadOnlyList<string> boundDomains = (OperatorTask ?? throw new InvalidDataException(
                    $"{participant.Module.Source}: tenants: the bound Tenants channel requires the catalog's internal bootstrap and synthetic-tenant commands.")).BoundDomains;
                gateway["Authentication__BoundCommand__AllowedDomains__" + participant.AppId] = string.Join(',', boundDomains);
                _tenantBootstrap = new(participant.ResourceId, participant.AppId,
                    _environment[participant.ResourceId]["Authentication__BoundStreamRead__PrivateKey"],
                    participant.Environment.GetValueOrDefault("DAPR_API_TOKEN"), participant.Environment.GetValueOrDefault("Authentication__JwtBearer__Issuer") ?? string.Empty);
            }
        }
        foreach (var group in catalog.Envelope.Declarations.Where(d => d.Kind == "command").GroupBy(d => (d.Domain, d.ContractVersion)))
        {
            var target = catalog.Envelope.Routes.Single(r => r.RouteId == group.First().RouteId);
            string key = "EventStore__DomainServices__Registrations__wildcard_" + group.Key.Domain + "_" + group.Key.ContractVersion + "__";
            gateway[key + "TenantId"] = "*"; gateway[key + "Domain"] = group.Key.Domain; gateway[key + "Version"] = group.Key.ContractVersion;
            gateway[key + "AppId"] = target.AppId; gateway[key + "MethodName"] = target.Method;
        }
        if (options.RunPlan is { SelectedTest: { } suite } plan)
        {
            var selected = participants.SingleOrDefault(server => PlatformDeclarationSet.Id(server.Module.Declaration) == suite.ModuleId && server.ServerId == "domain");
            if (selected is not null)
            {
                var domains = catalog.Envelope.Declarations.Where(declaration => declaration.Kind is "command" or "query"
                    && catalog.Envelope.Operations!.Any(operation => operation.RouteId == declaration.RouteId && operation.Ingress == "public")
                    && catalog.Envelope.Routes.Any(route => route.RouteId == declaration.RouteId && route.AppId == selected.AppId))
                    .Select(declaration => declaration.Domain).Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).ToArray();
                File.WriteAllBytes(Path.Combine(catalog.Directory, "native-scope.json"), JsonSerializer.SerializeToUtf8Bytes(new
                {
                    plan.RunId, ModuleId = suite.ModuleId, RoutingCatalogRoot = catalog.RootDigest,
#if HEXALITH_PLATFORM_CANONICAL_SCOPES
                    Domains = domains, Tenants = new[] { plan.TenantNamespace },
#else
                    Domains = domains, Tenants = new[] { plan.TenantNamespace, "system" },
#endif
                }));
            }
            File.WriteAllBytes(Path.Combine(catalog.Directory, "selected-closure.json"), JsonSerializer.SerializeToUtf8Bytes(new
            {
                plan.RunId, hosts = participants.Select(server => DescribeHost(server, options)).ToArray(),
                callerClosure = plan.Modules.Select(module => module.ModuleId).ToArray(),
            }));
        }
    }

    internal static object DescribeHost(PlatformServerBinding server, PlatformCompositionOptions options)
    {
        bool package = options.Mapping.Mode == WorkspaceMode.Package;
        string? seed = server.EventStoreHost?.ServerProject;
        var identity = new
        {
            server.ResourceId, server.AppId, artifact = server.ImmutableImage ?? server.Image ?? server.CandidateEntry ?? server.ProjectPath,
            artifactKind = server.Image is not null ? "released-image"
                : server.CandidateEntry is not null ? "candidate-release"
                : server.EventStoreHost is not null ? "composed-project"
                : server.ResourceId == "parties" && options.CurrentOwnerProof is not null ? "mapped-release-project"
                : package ? "published-seed" : "mapped-project",
            artifactSha256 = server.ImageDigest ?? ProjectHash(server.CandidateEntry),
            projectFileSha256 = ProjectHash(server.ProjectPath),
        };
        return seed is null ? identity : new
        {
            identity.ResourceId, identity.AppId, identity.artifact, identity.artifactKind, identity.artifactSha256, identity.projectFileSha256,
            seedArtifact = seed,
            seedArtifactSha256 = ProjectHash(seed),
            bindingsSha256 = Convert.ToHexStringLower(SHA256.HashData(PlatformEventStoreExtensionBindings.Render(server.EventStoreHost!))),
            extensions = server.EventStoreHost!.Extensions.Select(extension => new
            {
                moduleId = extension.Module, packageId = extension.PackageId, extensionId = extension.ExtensionId,
                apiMajor = extension.ApiMajor, reference = extension.Reference, version = extension.PackageVersion,
                projectFileSha256 = extension.PackageVersion is null ? ProjectHash(extension.Reference) : null,
            }).ToArray(),
        };
    }

    private static string? ProjectHash(string? path)
        => path is null ? null : Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(path)));

    internal static string AuthorityName(string instance) => "routing-" + instance.ToLowerInvariant();

    /// <summary>Resolves the declared receiver cohort and refuses selected callers without catalog enrollment before composition effects.</summary>
    internal static IReadOnlyList<PlatformServerBinding> ResolveParticipants(PlatformCompositionOptions options, IReadOnlyList<PlatformServerBinding> servers,
        PlatformDaprBindings dapr)
    {
        // A gateway-only infrastructure graph has no enrolled business operations.
        if (!servers.Any(server => server.ResourceId == "eventstore") || !servers.Any(server => server.ServerId == "domain")) return [];
        var participants = servers.Where(server => server.ResourceId == "eventstore" || server.ServerId == "domain"
            || server.ResourceId is "tenants-api" or "memories" or "conversations-api" or "folders-workers").ToArray();
        var selectedApps = servers.Select(server => server.AppId).ToHashSet(StringComparer.Ordinal);
        var enrolledApps = participants.Select(server => server.AppId).ToHashSet(StringComparer.Ordinal);
        foreach (var receiver in participants)
        foreach (var grant in dapr.DeclaredInvocations(receiver.AppId))
            if (selectedApps.Contains(grant.CallerAppId) && !enrolledApps.Contains(grant.CallerAppId)
                && !(grant.Method.Trim('/') is "ready" or "health" or "alive" && grant.HttpMethods.SequenceEqual(["GET"], StringComparer.Ordinal)))
                throw new InvalidDataException($"Selected caller '{grant.CallerAppId}' has a gateway/participant grant to '{receiver.AppId}/{grant.Method}' but lacks catalog enrollment; declaration-driven participant discovery is required by story 3.6.");
        return participants;
    }

    internal static PlatformRoutingCatalogBootstrap? Create(PlatformCompositionOptions options, IReadOnlyList<PlatformServerBinding> servers,
        PlatformDaprBindings dapr, string rendered, OwnerPackageLock? completePackageLock = null)
    {
        var participants = ResolveParticipants(options, servers, dapr);
        if (participants.Count == 0) return null;
        var catalog = PlatformRoutingCatalog.Generate(options, servers, rendered, completePackageLock);
        return Bind(options, participants, servers, catalog, dapr, rendered);
    }

    internal static PlatformRoutingCatalogBootstrap Bind(PlatformCompositionOptions options, IReadOnlyList<PlatformServerBinding> participants,
        IReadOnlyList<PlatformServerBinding> servers, PlatformRoutingCatalog catalog, PlatformDaprBindings dapr, string rendered)
    {
        ArgumentNullException.ThrowIfNull(options);
        ArgumentNullException.ThrowIfNull(participants);
        ArgumentNullException.ThrowIfNull(servers);
        ArgumentNullException.ThrowIfNull(catalog);
        ArgumentNullException.ThrowIfNull(dapr);
        ArgumentException.ThrowIfNullOrWhiteSpace(rendered);
        string gatewayAppId = participants.Single(server => server.ResourceId == "eventstore").AppId;
        var memories = participants.SingleOrDefault(server => server.AppId == "memories");
        if (memories is not null && (memories.ResourceId != "memories" || memories.ServerId != "server"
            || PlatformDeclarationSet.Id(memories.Module.Declaration) != "memories"))
            throw new InvalidDataException("Only the Memories server can receive the bound stream-read key.");
        bool hasMemories = memories is not null;
        string[] memoriesReadDomains = hasMemories ? ResolveMemoriesBoundStreamReadDomains(catalog.Envelope) : [];
        if (hasMemories)
        {
            dapr.AllowInvocation(gatewayAppId, "memories", MemoriesReadPath, "POST");
        }
        dapr.BindRoutingCatalog(AuthorityName(catalog.InstanceId), participants.Select(server => server.AppId).ToArray());
        return new(options, participants, catalog, rendered, dapr, servers, memoriesReadDomains);
    }

    /// <summary>Requires the three approved Memories recovery domains without granting access to other catalog domains.</summary>
    internal static string[] ResolveMemoriesBoundStreamReadDomains(RouteCatalogEnvelope catalog)
    {
        ArgumentNullException.ThrowIfNull(catalog);
        Dictionary<string, string> routes = catalog.Routes.ToDictionary(route => route.RouteId, route => route.AppId, StringComparer.Ordinal);
        foreach (string domain in _memoriesBoundStreamReadDomains)
        {
            bool hasCommand = false;
            foreach (RouteContractDeclaration declaration in catalog.Declarations)
            {
                if (declaration.Kind != "command" || declaration.Domain != domain)
                {
                    continue;
                }
                hasCommand = true;
                if (!routes.TryGetValue(declaration.RouteId, out string? appId))
                {
                    throw new InvalidDataException($"memories: catalog command route '{declaration.RouteId}' for bound stream-read domain '{domain}' is missing a route AppId.");
                }
                if (appId != "memories" && !appId.StartsWith("memories-", StringComparison.Ordinal))
                {
                    throw new InvalidDataException($"memories: catalog command route '{declaration.RouteId}' for bound stream-read domain '{domain}' is routed to '{appId}' instead of 'memories' or 'memories-*'.");
                }
            }
            if (!hasCommand)
            {
                throw new InvalidDataException($"memories: catalog is missing required command declarations for bound stream-read domain '{domain}' routed to 'memories' or 'memories-*'.");
            }
        }
        return [.. _memoriesBoundStreamReadDomains];
    }

    internal static string[] ResolveProjectsAllowedOwnerQueries(RouteCatalogEnvelope catalog, IReadOnlySet<string> enrolledResources)
    {
        ArgumentNullException.ThrowIfNull(catalog);
        ArgumentNullException.ThrowIfNull(enrolledResources);
        Dictionary<string, string> routeAppIds = catalog.Routes.ToDictionary(route => route.RouteId, route => route.AppId, StringComparer.Ordinal);
        List<string> allowed = [];
        void RequireOwnerQuery(string owner, string domain, string expectedAppId, string query)
        {
            bool matched = catalog.Declarations.Any(declaration => declaration.Kind == "query"
                && declaration.Domain == domain
                && declaration.MessageType == query
                && routeAppIds.TryGetValue(declaration.RouteId, out string? appId)
                && appId == expectedAppId);
            if (!matched)
                throw new InvalidDataException($"{owner}: catalog is missing the Projects owner query '{query}' routed to '{expectedAppId}'.");
            allowed.Add(query);
        }

        if (enrolledResources.Contains("conversations"))
        {
            RequireOwnerQuery("conversations", "conversations", "conversation", "conversation-detail");
            RequireOwnerQuery("conversations", "conversations", "conversation", "Hexalith.Conversations.Queries.GetConversationAdvisoryMetadata.v1");
        }
        if (enrolledResources.Contains("folders"))
            RequireOwnerQuery("folders", "folders", "folders", "Hexalith.Folders.Queries.AuthorizeFolderRead.v1");
        if (enrolledResources.Contains("tenants"))
            RequireOwnerQuery("tenants", "tenants", "tenants", "Hexalith.Tenants.Contracts.Queries.ResolveTenantOwnerAuthority");
        if (enrolledResources.Contains("parties"))
            RequireOwnerQuery("parties", "party", "parties", "Hexalith.Parties.Contracts.Queries.ResolveChatBotPartyAuthority");
        return allowed.ToArray();
    }

    internal bool Participates(PlatformServerBinding server) => _environment.ContainsKey(server.ResourceId);

    internal void Configure<T>(IResourceBuilder<T> resource, PlatformServerBinding server) where T : IResourceWithEnvironment
    {
        if (_environment.TryGetValue(server.ResourceId, out var settings))
            foreach (var pair in settings) resource.WithEnvironment(pair.Key, pair.Value);
    }
}
