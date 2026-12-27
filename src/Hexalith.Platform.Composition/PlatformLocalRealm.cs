namespace Hexalith.Platform.Composition;

using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using Hexalith.Builds.Tooling.Manifest;
using Hexalith.EventStore.Contracts.Identity;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;

using Client = PlatformRealmContract.Client;
using RealmContract = PlatformRealmContract.Declaration;

/// <summary>Renders and composes the Platform-owned local Keycloak realm.</summary>
internal static class PlatformLocalRealm
{
    /// <summary>The exact authorization server used by the local realm.</summary>
    internal const string Image = _registry + "/" + _repository + ":" + _tag;

    private const string _registry = "quay.io";
    private const string _repository = "keycloak/keycloak";
    private const string _tag = "26.6.4";
    private const string _resourceName = "platform-local-realm";
    private const string _policyName = "platform-downscope-token-exchange";
    private const string _bindingPolicy = "hexalith-workload-binding-v1";
    private const string _bindingSignerEnd = "HEXALITH_LOCAL_REALM_BINDING_SIGNER_END";
    private const string _bindingEnabledAttribute = "hexalith.workload-binding.enabled";
    private const string _bindingSignerEndAttribute = "hexalith.workload-binding.signer-not-after";

    internal const string PolicyContainerPath = "/opt/keycloak/providers/platform-requester-audience.jar";
    internal const string BindingContainerPath = "/opt/keycloak/providers/platform-workload-binding.jar";
    internal const string ImportContainerDirectory = "/opt/keycloak/data/import/";
    internal static readonly string[] StartupArguments = ["start-dev", "--import-realm", "--features-disabled=token-exchange"];

    internal sealed class FoldersProbeEnrollment(string password)
    {
        internal const string Username = "folders-probe";
        internal const string PasswordParameter = "folders-probe-password";
        internal const string PasswordEnvironment = "HEXALITH_LOCAL_REALM_FOLDERS_PROBE_PASSWORD";
        internal const string ReadOnlyAttributesEnvironment = "KC_SPI_USER_PROFILE__DECLARATIVE_USER_PROFILE__READ_ONLY_ATTRIBUTES";
        internal const string AttributePrefix = "hexalith-folders-probe-";
        internal const string AdmissionGroup = "hexalith-synthetic-admission";
        internal const string Domain = "folders";
        internal const string CreateFolder = "Hexalith.Folders.Commands.CreateFolder";

        internal void Bind(IDistributedApplicationBuilder builder, IResourceBuilder<ContainerResource> keycloak)
        {
            // Keycloak substitutes placeholders in the JSON stream. Escape JSON and placeholder syntax
            // without restricting the operator's password alphabet or writing a resolved import.
            string encoded = JsonEncodedText.Encode(password).ToString().Replace("$", "\\u0024", StringComparison.Ordinal);
            var parameter = builder.AddParameter(PasswordParameter, () => encoded, publishValueAsDefault: false, secret: true);
            keycloak.WithEnvironment(PasswordEnvironment, parameter);
        }
    }

    internal sealed class RegistrySyntheticEnrollment(string password)
    {
        internal const string Username = "works-registry-synthetic";
        internal const string PasswordParameter = "works-registry-synthetic-password";
        internal const string PasswordEnvironment = "HEXALITH_LOCAL_REALM_WORKS_REGISTRY_SYNTHETIC_PASSWORD";
        internal const string RedirectUri = "http://127.0.0.1/works-registry-callback";
        internal static readonly string[] Domains = ["work", "work-tree"];
        internal static readonly string[] Permissions = ["command:submit", "command:query", "command:replay"];

        internal string Password => password;

        internal void Bind(IDistributedApplicationBuilder builder, IResourceBuilder<ContainerResource> keycloak)
        {
            string encoded = JsonEncodedText.Encode(password).ToString().Replace("$", "\\u0024", StringComparison.Ordinal);
            var parameter = builder.AddParameter(PasswordParameter, () => encoded, publishValueAsDefault: false, secret: true);
            keycloak.WithEnvironment(PasswordEnvironment, parameter);
        }
    }

    private static readonly JsonSerializerOptions RealmJson = new() { WriteIndented = true };

    /// <summary>Renders an import from validated selected module declarations and caller-supplied run values.</summary>
    /// <remarks>Only secret environment variable placeholders are written into the import.</remarks>
    internal static string Render(PlatformRealmContract contract, IEnumerable<PlatformModuleDeclaration> declarations,
        Uri realmUrl, string syntheticTenantId, IReadOnlyDictionary<string, string> clientSecrets)
    {
        ArgumentNullException.ThrowIfNull(contract);
        ArgumentNullException.ThrowIfNull(declarations);
        return Prepare(contract, contract.SelectClients(PlatformRealmContract.SelectDeclarations(declarations)),
            realmUrl, syntheticTenantId, clientSecrets).Import;
    }

    /// <summary>Writes the pinned Keycloak client-policy provider required by the generated realm.</summary>
    internal static void WriteAudiencePolicy(string path) => WriteProvider(path, "PlatformRealmRequesterAudiencePolicy");

    internal static void WriteWorkloadBindingPolicy(string path) => WriteProvider(path, "PlatformRealmWorkloadBinding");

    private static void WriteProvider(string path, string resource)
    {
        using Stream provider = typeof(PlatformLocalRealm).Assembly.GetManifestResourceStream(resource)
            ?? throw new InvalidOperationException($"Missing embedded Keycloak provider '{resource}'.");
        using (FileStream target = File.Create(path))
        {
            provider.CopyTo(target);
        }
        AllowContainerRead(path);
    }

    internal const string RegistryAttributePrefix = "hexalith-works-registry-";
    internal const string RegistryBlocked = "Registry UI requires approved server custody and exact gateway enforcement.";

    internal static PreparedRealm PrepareWorksPreview(string eventStoreDeclarationPath, int port, string syntheticTenantId,
        string? registryRedirect = null, RegistrySyntheticEnrollment? registrySynthetic = null)
    {
        if (registryRedirect is not null && registrySynthetic is not null)
            throw new InvalidOperationException(RegistryBlocked);
        if ((registryRedirect is not null || registrySynthetic is not null) && !WorksRegistryAccess.IsRegistryTenant(syntheticTenantId))
            throw new InvalidDataException("Registry UI requires one canonical disposable tenant.");
        PlatformRealmContract contract = PlatformRealmContract.Load();
        JsonElement eventStore = PlatformRealmContract.ReadEventStoreDeclaration(eventStoreDeclarationPath);
        IReadOnlyList<Client> clients = contract.SelectClients([eventStore, PlatformRealmContract.ReadWorksPreviewPrincipals()],
            registryRedirect, registrySynthetic is null ? null : RegistrySyntheticEnrollment.RedirectUri);
        foreach (string issuer in new[] { "eventstore", "eventstore-admin", "works" })
        {
            if (!clients.Any(client => client.Id == issuer && client.Surface == "service"))
            {
                throw new InvalidDataException($"Works preview realm requires the declared workload client '{issuer}'.");
            }
        }

        return PrepareLocal(contract, clients, port, syntheticTenantId, registrySynthetic: registrySynthetic);
    }

    /// <summary>Prepares the Development realm instance, adding the instance-only local operator when grants are supplied.</summary>
    /// <param name="declarations">The selected module declarations.</param>
    /// <param name="port">The realm's loopback port and, for a container run, its internal port.</param>
    /// <param name="syntheticTenantId">The run's synthetic tenant identifier.</param>
    /// <param name="gatewayQueryDomains">The gateway's bound query domains by audience.</param>
    /// <param name="operatorGrants">The single grants the local operator may request; null renders no operator.</param>
    /// <param name="containerRunId">The owning Development package run when the realm also serves containers.</param>
    /// <param name="foldersProbe">The run-only human enrollment, if explicitly enabled.</param>
    /// <param name="memoriesCandidate">Enable only the candidate's tenant-bound owner operations.</param>
    internal static PreparedRealm PrepareDevelopment(IReadOnlyList<PlatformModuleDeclaration> declarations, int port, string syntheticTenantId,
        IReadOnlyDictionary<string, string[]>? gatewayQueryDomains = null, IReadOnlyList<PlatformOperatorGrant>? operatorGrants = null,
        string? containerRunId = null, FoldersProbeEnrollment? foldersProbe = null, bool memoriesCandidate = false)
    {
        var contract = PlatformRealmContract.Load();
        var clients = contract.SelectClients(SelectDevelopmentDeclarations(contract, declarations));
        clients = clients.Select(client => client.Id switch
        {
            "eventstore" when gatewayQueryDomains is { Count: > 0 } =>
                client with { BoundOperations = [EventStoreWorkloadOperations.DomainServiceQuery] },
            "memories" when memoriesCandidate =>
                client with { BoundOperations = [EventStoreWorkloadOperations.GatewayStreamRead, EventStoreWorkloadOperations.GatewayCommandSubmit] },
            "folders" or "folders-workers" =>
                client with { BoundOperations = [EventStoreWorkloadOperations.GatewayStreamRead, EventStoreWorkloadOperations.GatewayNativeSourceScan] },
            _ => client,
        }).ToArray();
        return PrepareLocal(contract, clients, port, syntheticTenantId, gatewayQueryDomains, operatorGrants, containerRunId, foldersProbe);
    }

    /// <summary>Supplies Platform-owned workload principal bindings for enabled Development servers when the complete selector manifest is absent.</summary>
    private static IEnumerable<JsonElement> SelectDevelopmentDeclarations(PlatformRealmContract contract, IReadOnlyList<PlatformModuleDeclaration> declarations)
    {
        HashSet<string> enabledAppIds = new(StringComparer.Ordinal);
        HashSet<string> declaredPlatformPrincipals = new(StringComparer.Ordinal);
        List<JsonElement> selected = new(declarations.Count + 1);
        foreach (PlatformModuleDeclaration declaration in declarations)
        {
            selected.Add(declaration.Declaration);
            JsonElement identity = declaration.Declaration.GetProperty("identity");
            if (identity.TryGetProperty("servers", out JsonElement servers) && servers.ValueKind == JsonValueKind.Array)
            {
                foreach (JsonElement server in servers.EnumerateArray())
                {
                    if (server.ValueKind == JsonValueKind.Object
                        && server.TryGetProperty("enabled", out JsonElement enabled) && enabled.ValueKind == JsonValueKind.True
                        && server.TryGetProperty("appId", out JsonElement appId) && appId.ValueKind == JsonValueKind.String
                        && appId.GetString() is { Length: > 0 } serverAppId)
                    {
                        enabledAppIds.Add(serverAppId);
                    }
                }
            }

            if (PlatformDeclarationSet.Id(declaration.Declaration) == PlatformDeclarationSet.CompleteModule
                && declaration.Declaration.TryGetProperty("integration", out JsonElement integration)
                && integration.ValueKind == JsonValueKind.Object
                && integration.TryGetProperty("identityNeeds", out JsonElement needs)
                && needs.ValueKind == JsonValueKind.Array)
            {
                foreach (JsonElement need in needs.EnumerateArray())
                {
                    if (need.ValueKind == JsonValueKind.Object
                        && need.TryGetProperty("applicationPrincipal", out JsonElement applicationPrincipal)
                        && applicationPrincipal.ValueKind == JsonValueKind.True
                        && need.TryGetProperty("name", out JsonElement name)
                        && name.ValueKind == JsonValueKind.String
                        && name.GetString() is { Length: > 0 } principalName)
                    {
                        declaredPlatformPrincipals.Add(principalName);
                    }
                }
            }
        }

        const string platformPrefix = PlatformDeclarationSet.CompleteModule + "/";
        object[] missingPrincipals = contract.Model.Clients
            .Where(client => client.Surface == "service"
                && client.Principal is { } principal
                && principal.StartsWith(platformPrefix, StringComparison.Ordinal)
                && enabledAppIds.Contains(client.Id)
                && !declaredPlatformPrincipals.Contains(principal[platformPrefix.Length..]))
            .OrderBy(client => client.Id, StringComparer.Ordinal)
            .Select(client => (object)new
            {
                name = client.Principal![platformPrefix.Length..],
                audience = client.PrincipalAudience!,
                roles = client.Roles,
                claims = client.Claims.Where(claim => claim != RouteCatalogSurfacePolicy.ClaimType).ToArray(),
                applicationPrincipal = true,
            })
            .ToArray();

        if (missingPrincipals.Length > 0)
        {
            selected.Add(JsonSerializer.SerializeToElement(new
            {
                identity = new { moduleId = PlatformDeclarationSet.CompleteModule },
                integration = new { identityNeeds = missingPrincipals },
            }));
        }

        return selected;
    }

    private static PreparedRealm PrepareLocal(PlatformRealmContract contract, IReadOnlyList<Client> clients, int port, string syntheticTenantId,
        IReadOnlyDictionary<string, string[]>? gatewayQueryDomains = null, IReadOnlyList<PlatformOperatorGrant>? operatorGrants = null,
        string? containerRunId = null, FoldersProbeEnrollment? foldersProbe = null, RegistrySyntheticEnrollment? registrySynthetic = null)
    {
        var secrets = clients.Where(client => contract.Model.Classes[client.Surface] == "confidential")
            .ToDictionary(client => client.Id, _ => Convert.ToHexString(RandomNumberGenerator.GetBytes(32)), StringComparer.Ordinal);
        if (operatorGrants is not null) secrets.Add(PlatformRealmOperator.ClientId, Convert.ToHexString(RandomNumberGenerator.GetBytes(32)));
        string host = containerRunId is null ? "127.0.0.1" : PlatformRealmTransport.Host;
        var realmUrl = new UriBuilder(Uri.UriSchemeHttp, host, port, "/realms/" + contract.Model.Realm).Uri;
        var transport = containerRunId is null ? null : new PlatformRealmTransport(containerRunId, realmUrl);
        return Prepare(contract, clients, realmUrl, syntheticTenantId, secrets, gatewayQueryDomains, operatorGrants, transport, foldersProbe, registrySynthetic);
    }

    private static PreparedRealm Prepare(PlatformRealmContract contract, IReadOnlyList<Client> clients,
        Uri realmUrl, string syntheticTenantId, IReadOnlyDictionary<string, string> clientSecrets,
        IReadOnlyDictionary<string, string[]>? gatewayQueryDomains = null, IReadOnlyList<PlatformOperatorGrant>? operatorGrants = null,
        PlatformRealmTransport? transport = null, FoldersProbeEnrollment? foldersProbe = null, RegistrySyntheticEnrollment? registrySynthetic = null)
    {
        ArgumentNullException.ThrowIfNull(realmUrl);
        ArgumentNullException.ThrowIfNull(clientSecrets);
        RealmContract realm = contract.Model;
        if (!realmUrl.IsAbsoluteUri || !(realmUrl.IsLoopback || transport is not null && realmUrl.Host == PlatformRealmTransport.Host)
            || realmUrl.Scheme is not ("http" or "https")
            || realmUrl.AbsolutePath != "/realms/" + realm.Realm || realmUrl.Query.Length != 0
            || realmUrl.Fragment.Length != 0 || realmUrl.UserInfo.Length != 0)
        {
            throw new ArgumentException($"The realm URL must identify /realms/{realm.Realm} on a loopback HTTP(S) endpoint.", nameof(realmUrl));
        }

        if (!TenantCanonicalizer.TryCanonicalize(syntheticTenantId, out string canonicalTenant) || canonicalTenant != syntheticTenantId)
        {
            throw new ArgumentException("The synthetic tenant must be a canonical tenant identifier.", nameof(syntheticTenantId));
        }

        Client[] confidential = [.. clients.Where(client => realm.Classes[client.Surface] == "confidential")];
        if (operatorGrants is not null && (clients.Any(client => client.Id == PlatformRealmOperator.ClientId) || operatorGrants.Count == 0
            || operatorGrants.Select(grant => grant.Scope).Distinct(StringComparer.Ordinal).Count() != operatorGrants.Count))
        {
            throw new ArgumentException($"The instance-only operator '{PlatformRealmOperator.ClientId}' needs distinct grants and no contract client of that name.", nameof(operatorGrants));
        }

        Dictionary<string, string> secrets = new(StringComparer.Ordinal);
        HashSet<string> values = new(StringComparer.Ordinal);
        foreach (string clientId in confidential.Select(client => client.Id).Concat(operatorGrants is null ? [] : [PlatformRealmOperator.ClientId]))
        {
            if (!clientSecrets.TryGetValue(clientId, out string? secret) || secret is not { Length: >= 32 }
                || secret.Any(character => !char.IsAsciiLetterOrDigit(character) && character is not ('-' or '_' or '.' or '~'))
                || !values.Add(secret))
            {
                throw new ArgumentException($"Realm client '{clientId}' requires a distinct run secret of at least 32 URL-safe characters.", nameof(clientSecrets));
            }

            secrets.Add(clientId, secret);
        }

        if (clientSecrets.Count != secrets.Count)
        {
            throw new ArgumentException("Run secrets must match the selected confidential realm clients.", nameof(clientSecrets));
        }

        string import = BuildImport(realm, clients, realmUrl, syntheticTenantId, operatorGrants, foldersProbe is not null, registrySynthetic is not null)
            .ToJsonString(RealmJson) + "\n";
        string[] gatewayCallers = clients
            .Where(client => client.Surface == "service"
                && client.Id is not ("eventstore" or PlatformRealmContract.ConversationsReader or PlatformRealmOperator.ClientId)
                && client.Audiences.Contains("eventstore", StringComparer.Ordinal))
            .Select(client => client.Id)
            .Order(StringComparer.Ordinal)
            .ToArray();
        return new PreparedRealm(realmUrl, realm.Realm, import, secrets,
            clients.Where(client => client.BoundOperations is not null).ToArray(), syntheticTenantId, gatewayQueryDomains, gatewayCallers, transport, foldersProbe, registrySynthetic);
    }

    internal static JsonObject BuildImport(RealmContract realm, IReadOnlyList<Client> clients, Uri realmUrl, string tenant,
        IReadOnlyList<PlatformOperatorGrant>? operatorGrants = null, bool foldersProbe = false, bool registrySynthetic = false)
    {
        HashSet<string> selectedServices = clients.Where(client => client.Surface == "service")
            .Select(client => client.Id).ToHashSet(StringComparer.Ordinal);
        var workloadClients = clients.Where(client => client.Surface == "service" && client.Id != PlatformRealmContract.ConversationsReader).ToArray();
        var serviceAudiences = workloadClients
            .ToDictionary(client => client.Id, client => client.Audiences
                .Where(audience => client.Id == "eventstore" || selectedServices.Contains(audience)).Order(StringComparer.Ordinal).ToArray(), StringComparer.Ordinal);
        SortedDictionary<string, SortedSet<string>> audienceRoles = new(StringComparer.Ordinal);
        foreach (Client client in workloadClients)
        {
            string[] selectedAudiences = serviceAudiences[client.Id];
            if (selectedAudiences.Length == 0)
            {
                throw new InvalidDataException($"Realm client '{client.Id}' requires selected audience '{client.PrincipalAudience}'.");
            }

            foreach (string audience in selectedAudiences)
            {
                if (!audienceRoles.TryGetValue(audience, out SortedSet<string>? roles))
                {
                    roles = new SortedSet<string>(StringComparer.Ordinal);
                    audienceRoles.Add(audience, roles);
                }

                roles.UnionWith(client.Roles);
            }
        }

        JsonArray scopes = new(BasicScope());
        JsonObject roleDefinitions = new();
        JsonObject roleScopes = new();
        foreach ((string audience, SortedSet<string> roles) in audienceRoles)
        {
            string scope = AudienceScope(audience);
            scopes.Add(PlatformOwnerServices.Scope(scope, AudienceMapper(audience, clientAudience: selectedServices.Contains(audience))));
            if (!selectedServices.Contains(audience)) continue;
            roleDefinitions.Add(audience, new JsonArray(roles.Select(role => (JsonNode)new JsonObject { ["name"] = role }).ToArray()));
            roleScopes.Add(audience, new JsonArray(new JsonObject { ["clientScope"] = scope, ["roles"] = Strings(roles) }));
        }

        foreach (string operation in clients.SelectMany(client => client.Operations).Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal))
        {
            scopes.Add(PlatformOwnerServices.Scope(OperationScope(operation),
                PlatformOwnerServices.Claim(EventStoreWorkloadAuthenticationDefaults.OperationClaimType, operation)));
        }

        JsonArray users = new();
        JsonArray renderedClients = new();
        foreach (Client client in clients)
        {
            bool service = client.Surface == "service";
            bool publicClient = realm.Classes[client.Surface] == "public";
            bool exchange = realm.Exchange.Standard && client.TokenExchange;
            JsonObject attributes = new()
            {
                ["oauth2.device.authorization.grant.enabled"] = "false",
                ["oidc.ciba.grant.enabled"] = "false",
                ["standard.token.exchange.enabled"] = exchange ? "true" : "false",
                ["standard.token.exchange.enableRefreshRequestedTokenType"] = realm.Exchange.AllowRefreshTokens ? "SAME_SESSION" : "NO",
                ["access.token.signed.response.alg"] = "RS256",
            };
            if (client.Pkce is { } pkce)
            {
                attributes["pkce.code.challenge.method"] = pkce;
            }

            JsonArray mappers = new(PlatformOwnerServices.Claim(RouteCatalogSurfacePolicy.ClaimType, client.Surface));
            IEnumerable<string> optionalScopes = client.Scopes;
            if (client.Id == PlatformRealmContract.ConversationsReader)
            {
                mappers.Add(AudienceMapper(PlatformRealmContract.GatewayUserAudience, clientAudience: false));
                mappers.Add(PlatformOwnerServices.Claim("eventstore:permission", "tenants:read"));
            }
            else if (service)
            {
                string[] audiences = serviceAudiences[client.Id];
                optionalScopes = optionalScopes.Concat(audiences.Select(AudienceScope)).Concat(client.Operations.Select(OperationScope));
                JsonObject assignedRoles = new();
                foreach (string audience in audiences)
                {
                    if (selectedServices.Contains(audience)) assignedRoles.Add(audience, Strings(client.Roles));
                }

                users.Add(new JsonObject
                {
                    ["username"] = "service-account-" + client.Id,
                    ["enabled"] = true,
                    ["serviceAccountClientId"] = client.Id,
                    ["clientRoles"] = assignedRoles,
                });
                if (client.BoundOperations is not null)
                {
                    attributes["hexalith.workload-binding.workload"] = client.Id;
                    attributes["hexalith.workload-binding.grants"] = Placeholder(BindingGrantsEnvironmentName(client.Id));
                    mappers.Add(new JsonObject
                    {
                        ["name"] = "workload-binding",
                        ["protocol"] = "openid-connect",
                        ["protocolMapper"] = _bindingPolicy,
                        ["config"] = new JsonObject(),
                    });
                }
            }
            else
            {
                foreach (string audience in client.Audiences.Order(StringComparer.Ordinal))
                {
                    mappers.Add(AudienceMapper(audience, clientAudience: false));
                }
                if (foldersProbe && client.Id == "mcpcli") RenderFoldersProbe(tenant, mappers, users);
                if (client.Id == PlatformRealmContract.RegistryUi)
                {
                    // The realm operator alone supplies these on the approved subject after login.
                    foreach (string suffix in new[] { "tenant", "domain", "permission" })
                        mappers.Add(SubjectMapper(RegistryAttributePrefix, suffix, multiple: suffix != "tenant"));
                    if (registrySynthetic) RenderRegistrySyntheticUser(tenant, users);
                }
            }

            JsonObject clientJson = new()
            {
                ["clientId"] = client.Id,
                ["enabled"] = true,
                ["protocol"] = "openid-connect",
                ["publicClient"] = publicClient,
                ["serviceAccountsEnabled"] = service,
                ["standardFlowEnabled"] = client.StandardFlow,
                ["directAccessGrantsEnabled"] = false,
                ["implicitFlowEnabled"] = false,
                ["fullScopeAllowed"] = false,
                ["redirectUris"] = client.RedirectUri is { } redirect ? new JsonArray(redirect) : new JsonArray(),
                ["attributes"] = attributes,
                ["defaultClientScopes"] = new JsonArray("basic"),
                ["optionalClientScopes"] = Strings(optionalScopes),
                ["protocolMappers"] = mappers,
            };
            if (!publicClient)
            {
                clientJson["clientAuthenticatorType"] = "client-secret";
                clientJson["secret"] = Placeholder(SecretEnvironmentName(client.Id));
            }

            renderedClients.Add(clientJson);
        }

        if (operatorGrants is not null) RenderOperator(operatorGrants, scopes, renderedClients, users);

        JsonArray executors = new(
            new JsonObject { ["executor"] = "platform-require-requester-audience", ["configuration"] = new JsonObject() },
            new JsonObject { ["executor"] = realm.Exchange.DownscopePolicy, ["configuration"] = new JsonObject() });
        bool workloadBinding = clients.Any(client => client.BoundOperations is not null);
        if (workloadBinding)
        {
            executors.Add(new JsonObject { ["executor"] = _bindingPolicy, ["configuration"] = new JsonObject() });
        }

        JsonObject root = new()
        {
            ["realm"] = realm.Realm,
            ["enabled"] = true,
            ["sslRequired"] = "none",
            ["registrationAllowed"] = false,
            ["defaultSignatureAlgorithm"] = "RS256",
            ["attributes"] = new JsonObject
            {
                ["frontendUrl"] = realmUrl.GetLeftPart(UriPartial.Authority),
                [realm.SyntheticTenantSlot] = tenant,
                ["platform.surfaceClasses"] = string.Join(',', realm.Classes.Keys.Order(StringComparer.Ordinal)),
            },
            ["eventsEnabled"] = realm.Events.User,
            ["adminEventsEnabled"] = realm.Events.Admin,
            ["adminEventsDetailsEnabled"] = realm.Events.AdminDetails,
            ["eventsListeners"] = new JsonArray(),
            ["revokeRefreshToken"] = realm.Refresh.RevokeOnUse,
            ["refreshTokenMaxReuse"] = realm.Refresh.MaxReuse,
            ["ssoSessionIdleTimeout"] = realm.Refresh.IdleSeconds,
            ["ssoSessionMaxLifespan"] = realm.Refresh.MaxSeconds,
            ["groups"] = new JsonArray(realm.AdmissionGroups.Select(name => (JsonNode)new JsonObject { ["name"] = name }).ToArray()),
            ["defaultDefaultClientScopes"] = new JsonArray(),
            ["defaultOptionalClientScopes"] = new JsonArray(),
            ["roles"] = new JsonObject { ["client"] = roleDefinitions },
            ["clientScopeMappings"] = roleScopes,
            ["clientScopes"] = scopes,
            ["clients"] = renderedClients,
            ["users"] = users,
            ["clientProfiles"] = new JsonObject
            {
                ["profiles"] = new JsonArray(new JsonObject
                {
                    ["name"] = _policyName,
                    ["executors"] = executors,
                }),
            },
            ["clientPolicies"] = new JsonObject
            {
                ["policies"] = new JsonArray(new JsonObject
                {
                    ["name"] = _policyName,
                    ["enabled"] = realm.Exchange.RequireRequesterAudience,
                    ["conditions"] = new JsonArray(new JsonObject { ["condition"] = "any-client", ["configuration"] = new JsonObject() }),
                    ["profiles"] = new JsonArray(_policyName),
                }),
            },
        };
        if (workloadBinding)
        {
            root["attributes"]![_bindingEnabledAttribute] = "true";
            root["attributes"]![_bindingSignerEndAttribute] = Placeholder(_bindingSignerEnd);
        }

        return root;
    }

    private static JsonObject SubjectMapper(string prefix, string suffix, bool multiple) =>
        PlatformOwnerServices.Mapper(prefix + suffix, "oidc-usermodel-attribute-mapper", new()
        {
            ["user.attribute"] = prefix + suffix,
            ["claim.name"] = "eventstore:" + suffix,
            ["jsonType.label"] = "String",
            ["multivalued"] = multiple ? "true" : "false",
            ["aggregate.attrs"] = "false",
            ["access.token.claim"] = "true",
            ["id.token.claim"] = "false",
            ["userinfo.token.claim"] = "false",
        });

    private static void RenderRegistrySyntheticUser(string tenant, JsonArray users)
    {
        JsonObject attributes = new()
        {
            [RegistryAttributePrefix + "tenant"] = new JsonArray(tenant),
            [RegistryAttributePrefix + "domain"] = Strings(RegistrySyntheticEnrollment.Domains),
            [RegistryAttributePrefix + "permission"] = Strings(RegistrySyntheticEnrollment.Permissions),
        };
        users.Add(new JsonObject
        {
            ["username"] = RegistrySyntheticEnrollment.Username,
            ["firstName"] = "Works",
            ["lastName"] = "Registry",
            ["email"] = "works-registry-synthetic@example.test",
            ["emailVerified"] = true,
            ["enabled"] = true,
            ["groups"] = new JsonArray("/" + FoldersProbeEnrollment.AdmissionGroup),
            ["attributes"] = attributes,
            ["credentials"] = new JsonArray(new JsonObject
            {
                ["type"] = "password",
                ["value"] = Placeholder(RegistrySyntheticEnrollment.PasswordEnvironment),
                ["temporary"] = false,
            }),
        });
    }

    private static void RenderFoldersProbe(string tenant, JsonArray mappers, JsonArray users)
    {
        JsonObject attributes = new();
        foreach (var (suffix, value) in new (string Suffix, string Value)[]
        {
            ("tenant", tenant), ("domain", FoldersProbeEnrollment.Domain), ("permission", FoldersProbeEnrollment.CreateFolder),
        })
        {
            string attribute = FoldersProbeEnrollment.AttributePrefix + suffix;
            attributes[attribute] = new JsonArray(value);
            // These attributes are provisioned only on this subject and are read-only to end-user profiles.
            mappers.Add(SubjectMapper(FoldersProbeEnrollment.AttributePrefix, suffix, multiple: false));
        }

        users.Add(new JsonObject
        {
            ["username"] = FoldersProbeEnrollment.Username,
            ["firstName"] = "Folders",
            ["lastName"] = "Probe",
            ["email"] = "folders-probe@example.test",
            ["emailVerified"] = true,
            ["enabled"] = true,
            ["groups"] = new JsonArray("/" + FoldersProbeEnrollment.AdmissionGroup),
            ["attributes"] = attributes,
            ["credentials"] = new JsonArray(new JsonObject
            {
                ["type"] = "password",
                ["value"] = Placeholder(FoldersProbeEnrollment.PasswordEnvironment),
                ["temporary"] = false,
            }),
        });
    }

    /// <summary>Renders the instance-only local operator: a confidential service account with one optional scope per grant.</summary>
    /// <remarks>Its tokens carry the gateway user audience and only the grants each request names; it has no workload, tenant or surface claim.</remarks>
    private static void RenderOperator(IReadOnlyList<PlatformOperatorGrant> grants, JsonArray scopes, JsonArray clients, JsonArray users)
    {
        foreach (PlatformOperatorGrant grant in grants)
        {
            scopes.Add(PlatformOwnerServices.Scope(grant.Scope, PlatformOwnerServices.Claim(grant.ClaimType, grant.ClaimValue)));
        }

        clients.Add(new JsonObject
        {
            ["clientId"] = PlatformRealmOperator.ClientId,
            ["enabled"] = true,
            ["protocol"] = "openid-connect",
            ["publicClient"] = false,
            ["serviceAccountsEnabled"] = true,
            ["standardFlowEnabled"] = false,
            ["directAccessGrantsEnabled"] = false,
            ["implicitFlowEnabled"] = false,
            ["fullScopeAllowed"] = false,
            ["redirectUris"] = new JsonArray(),
            ["attributes"] = new JsonObject
            {
                ["oauth2.device.authorization.grant.enabled"] = "false",
                ["oidc.ciba.grant.enabled"] = "false",
                ["standard.token.exchange.enabled"] = "false",
                ["standard.token.exchange.enableRefreshRequestedTokenType"] = "NO",
                ["access.token.signed.response.alg"] = "RS256",
            },
            ["defaultClientScopes"] = new JsonArray("basic"),
            ["optionalClientScopes"] = Strings(grants.Select(grant => grant.Scope)),
            ["protocolMappers"] = new JsonArray(AudienceMapper(PlatformRealmContract.GatewayUserAudience, clientAudience: false)),
            ["clientAuthenticatorType"] = "client-secret",
            ["secret"] = Placeholder(SecretEnvironmentName(PlatformRealmOperator.ClientId)),
        });
        users.Add(new JsonObject
        {
            ["username"] = "service-account-" + PlatformRealmOperator.ClientId,
            ["enabled"] = true,
            ["serviceAccountClientId"] = PlatformRealmOperator.ClientId,
            ["clientRoles"] = new JsonObject(),
        });
    }

    internal static JsonObject BasicScope()
    {
        var scope = PlatformOwnerServices.Scope("basic", PlatformOwnerServices.Mapper("subject", "oidc-sub-mapper",
            new JsonObject { ["access.token.claim"] = "true" }));
        scope["attributes"]!["include.in.token.scope"] = "false";
        return scope;
    }

    internal static JsonObject AudienceMapper(string audience, bool clientAudience) =>
        PlatformOwnerServices.Mapper("audience-" + audience, "oidc-audience-mapper", new()
        {
            [clientAudience ? "included.client.audience" : "included.custom.audience"] = audience,
            ["access.token.claim"] = "true",
            ["id.token.claim"] = "false",
        });

    private static JsonArray Strings(IEnumerable<string> values) =>
        new(values.Order(StringComparer.Ordinal).Select(value => (JsonNode?)JsonValue.Create(value)).ToArray());

    private static string AudienceScope(string audience) => WorkloadAssertionIssuerOptions.DefaultAudienceScopePrefix + audience;

    private static string OperationScope(string operation) =>
        WorkloadAssertionIssuerOptions.DefaultOperationScopePrefix + operation.Replace(':', '.');

    internal static string SecretEnvironmentName(string client) =>
        "HEXALITH_LOCAL_REALM_SECRET_" + client.ToUpperInvariant().Replace('-', '_');

    private static string BindingGrantsEnvironmentName(string client) =>
        "HEXALITH_LOCAL_REALM_BINDINGS_" + client.ToUpperInvariant().Replace('-', '_');

    private static string Placeholder(string name) => "${" + name + "}";

    internal static void AllowContainerRead(string path)
    {
        if (!OperatingSystem.IsWindows())
        {
            // The private workspace contains only placeholders and the policy. Keycloak reads the mounts as uid 1000.
            File.SetUnixFileMode(path, UnixFileMode.UserRead | UnixFileMode.UserWrite
                | UnixFileMode.GroupRead | UnixFileMode.OtherRead);
        }
    }

    internal sealed class PreparedRealm(Uri url, string name, string import, IReadOnlyDictionary<string, string> secrets,
        IReadOnlyList<Client> boundClients, string syntheticTenantId, IReadOnlyDictionary<string, string[]>? gatewayQueryDomains, IReadOnlyList<string> gatewayCallers,
        PlatformRealmTransport? transport, FoldersProbeEnrollment? foldersProbe, RegistrySyntheticEnrollment? registrySynthetic = null)
    {
        internal string Import => import;

        // Keycloak quotes the literal prefix and expands only the trailing asterisk.
        internal string? ReadOnlyAttributes => secrets.ContainsKey(PlatformRealmContract.RegistryUi)
            ? RegistryAttributePrefix + "*"
            : foldersProbe is null ? null : FoldersProbeEnrollment.AttributePrefix + "*";

        internal PlatformRealmTransport? Transport => transport;

        /// <summary>Returns one run-generated confidential client secret. It stays in the AppHost and is never written outside the realm placeholders.</summary>
        internal string Secret(string client) => secrets.TryGetValue(client, out string? secret)
            ? secret : throw new InvalidOperationException($"Realm client '{client}' has no run secret.");

        internal IReadOnlyDictionary<string, string> WorkloadBindingEnvironment(DateTimeOffset now, string? memoriesRunId = null)
        {
            if (memoriesRunId is not null && (memoriesRunId.Length != 32 || !memoriesRunId.All(char.IsAsciiHexDigitLower)
                || syntheticTenantId != "a" + memoriesRunId[..19] || !boundClients.Any(client => client.Id == "memories")))
                throw new InvalidDataException("Invalid Memories workload binding scope.");
            if (boundClients.Count == 0)
            {
                return new Dictionary<string, string>();
            }

            long notBefore = now.AddMinutes(-1).ToUnixTimeSeconds();
            long expiresAt = now.AddDays(1).ToUnixTimeSeconds();
            JsonObject Bindings(string[] domains, params string[] tenants) => new()
            {
                [EventStoreWorkloadAuthenticationDefaults.TenantBindingClaimType] = Strings(tenants),
                [EventStoreWorkloadAuthenticationDefaults.DomainBindingClaimType] = Strings(domains),
            };

            var environment = new Dictionary<string, string>(StringComparer.Ordinal)
            {
                [_bindingSignerEnd] = expiresAt.ToString(System.Globalization.CultureInfo.InvariantCulture),
            };
            foreach (Client client in boundClients)
            {
                string[] boundOperations = client.BoundOperations!;
                JsonArray grants = new();
                if (client.Id == "works")
                {
                    string gateway = client.Audiences.Single();
                    grants.Add(Grant(client.Id, "works-bound-gateway", gateway, boundOperations, Bindings(["work", "work-tree"], syntheticTenantId), allowUnbound: false));
                    grants.Add(Grant(client.Id, "works-trusted-effect", gateway, [EventStoreWorkloadOperations.TrustedEffect], new JsonObject(), allowUnbound: true));
                }
                else if (client.Id == "memories")
                {
                    if (client.Audiences is not ["eventstore"] || boundOperations.Except(client.Operations).Any())
                        throw new InvalidDataException("Memories workload operations differ from the gateway contract.");
                    grants.Add(Grant(client.Id, "memories-bound-gateway", "eventstore", boundOperations,
                        Bindings(["memories-cases", "memories-memory-units", "memories-tenants"], syntheticTenantId), allowUnbound: false));
                    grants.Add(Grant(client.Id, "memories-command-status", "eventstore", [EventStoreWorkloadOperations.GatewayCommandStatus],
                        Bindings(["memories-memory-units"], syntheticTenantId), allowUnbound: false));
                }
                else if (client.Id is "folders" or "folders-workers")
                {
                    string gateway = client.Audiences.Single();
                    grants.Add(Grant(client.Id, client.Id + "-bound-source", gateway, boundOperations,
                        Bindings(["folders"], syntheticTenantId), allowUnbound: false));
                    grants.Add(Grant(client.Id, client.Id + "-trusted-effect", gateway, [EventStoreWorkloadOperations.TrustedEffect],
                        new JsonObject(), allowUnbound: true));
                }
                else
                {
                    foreach (string audience in client.Audiences)
                    {
                        grants.Add(Grant(client.Id, "eventstore-unbound-" + audience, audience, client.Operations, new JsonObject(), allowUnbound: true));
                        if (memoriesRunId is not null && client.Id == "eventstore" && audience == "tenants")
                        {
                            // The gateway maps platform management commands to Tenants' reserved storage tenant.
                            // EventStore binds the authenticated global administrator on the process hop.
                            var management = Bindings(["global-administrators", "tenants"], "system");
                            management[EventStoreWorkloadAuthenticationDefaults.ActorBindingClaimType] = Strings(["g4-operator-" + memoriesRunId]);
                            grants.Add(Grant(client.Id, "eventstore-memories-preparation", audience,
                                [EventStoreWorkloadOperations.DomainServiceProcess], management, allowUnbound: false));
                        }
                        if (gatewayQueryDomains?.TryGetValue(audience, out string[]? domains) == true)
                        {
                            string[] tenants = audience == "tenants" ? [syntheticTenantId, "system"] : [syntheticTenantId];
                            grants.Add(Grant(client.Id, "eventstore-bound-query-" + audience, audience, boundOperations,
                                Bindings(domains, tenants), allowUnbound: false, allowQueryAuthorityDigest: true));
                        }
                    }
                }

                // Keycloak substitutes the environment value into the JSON stream before parsing the attribute.
                environment.Add(BindingGrantsEnvironmentName(client.Id), JsonEncodedText.Encode(grants.ToJsonString()).ToString());
            }
            return environment;

            JsonObject Grant(string clientId, string id, string audience, string[] operations, JsonObject permittedBindings, bool allowUnbound,
                bool allowQueryAuthorityDigest = false) => new()
            {
                ["grantId"] = id,
                ["revision"] = 1,
                ["clientId"] = clientId,
                ["workload"] = clientId,
                ["audience"] = audience,
                ["operations"] = Strings(operations),
                ["bindings"] = permittedBindings,
                ["allowUnbound"] = allowUnbound,
                ["allowQueryAuthorityDigest"] = allowQueryAuthorityDigest,
                ["notBefore"] = notBefore,
                ["expiresAt"] = expiresAt,
                ["revoked"] = false,
            };
        }

        internal RealmResource AddResource(IDistributedApplicationBuilder builder, string workspace, string? memoriesRunId = null)
        {
            if (secrets.ContainsKey(PlatformRealmContract.RegistryUi) && registrySynthetic is null)
                throw new InvalidOperationException(RegistryBlocked);
            return AddCore(builder, workspace, null, memoriesRunId);
        }

        internal RealmResource AddStandalone(IDistributedApplicationBuilder builder, string workspace,
            WorksRegistryPreparation preparation)
        {
            preparation.Validate(builder);
            if (url.AbsoluteUri != WorksRegistryPreparation.Issuer || syntheticTenantId != WorksRegistryPreparation.Tenant
                || ReadOnlyAttributes != "hexalith-works-registry-*" || transport is not null || foldersProbe is not null
                || registrySynthetic is not null
                || JsonNode.Parse(import)!["clients"]!.AsArray().Single(
                    c => c!["clientId"]!.GetValue<string>() == PlatformRealmContract.RegistryUi)!["redirectUris"]!
                    .AsArray().Single()!.GetValue<string>() != WorksRegistryPreparation.Redirect
                || secrets.Values.Contains(preparation.Selected.Secret))
                throw WorksRegistryPreparation.Denied();
            return AddCore(builder, workspace, preparation);
        }

        private RealmResource AddCore(IDistributedApplicationBuilder builder, string workspace,
            WorksRegistryPreparation? preparation, string? memoriesRunId = null)
        {
            string path = Path.Combine(workspace, name + "-realm.json");
            string document = preparation?.InstanceImport(import) ?? import;
            preparation?.Require();
            using (var stream = new FileStream(path, preparation is null ? FileMode.Create : FileMode.CreateNew))
                stream.Write(System.Text.Encoding.UTF8.GetBytes(document));
            preparation?.Require();
            AllowContainerRead(path);
            string policyPath = Path.Combine(workspace, Path.GetFileName(PolicyContainerPath));
            preparation?.Require();
            WriteAudiencePolicy(policyPath);
            preparation?.Require();
            var keycloak = builder.AddContainer(_resourceName, _repository, _tag)
                .WithImageRegistry(_registry)
                .WithHttpEndpoint(port: url.Port, targetPort: transport is null ? 8080 : url.Port, name: "http", isProxied: false)
                .WithEndpoint("http", endpoint => endpoint.TargetHost = "127.0.0.1")
                .WithArgs(StartupArguments)
                .WithBindMount(path, ImportContainerDirectory + Path.GetFileName(path), isReadOnly: true)
                .WithBindMount(policyPath, PolicyContainerPath, isReadOnly: true)
                .WithEnvironment("KC_HOSTNAME", url.GetLeftPart(UriPartial.Authority));
            if (preparation is not null)
            {
                preparation.Require();
                keycloak.WithImageSHA256(preparation.Selected.KeycloakDigest)
                    .WithEnvironment("KC_HTTP_ACCESS_LOG_ENABLED", "false")
                    .WithEnvironment("KC_TRACING_ENABLED", "false")
                    .WithEnvironment("NO_PROXY", "*")
                    .WithEnvironment(_ => preparation.Require());
            }
            if (transport is null)
            {
                keycloak.WithHttpHealthCheck(url.AbsolutePath + "/.well-known/openid-configuration");
            }
            else
            {
                const string check = _resourceName + "-issuer";
                builder.Services.AddHealthChecks().AddCheck(check, transport);
                keycloak.WithContainerName(transport.ContainerName)
                    .WithContainerNetworkAlias(PlatformRealmTransport.NetworkAlias)
                    .WithContainerRuntimeArgs("--label", transport.RunLabel)
                    .WithEnvironment("KC_HTTP_PORT", url.Port.ToString(CultureInfo.InvariantCulture))
                    .WithHealthCheck(check);
            }
            if (boundClients.Count > 0)
            {
                string bindingPath = Path.Combine(workspace, Path.GetFileName(BindingContainerPath));
                preparation?.Require();
                WriteWorkloadBindingPolicy(bindingPath);
                keycloak.WithBindMount(bindingPath, BindingContainerPath, isReadOnly: true);
                foreach ((string key, string value) in WorkloadBindingEnvironment(DateTimeOffset.UtcNow, memoriesRunId))
                {
                    keycloak.WithEnvironment(key, value);
                }
            }

            Dictionary<string, IResourceBuilder<ParameterResource>> credentials = new(StringComparer.Ordinal);
            foreach ((string client, string secret) in secrets)
            {
                preparation?.Require();
                var parameter = builder.AddParameter("realm-" + client + "-secret", () =>
                {
                    preparation?.Require();
                    return preparation is not null && client == PlatformRealmContract.RegistryUi
                        ? preparation.Selected.Secret : secret;
                }, publishValueAsDefault: false, secret: true);
                keycloak.WithEnvironment(SecretEnvironmentName(client), parameter);
                credentials.Add(client, parameter);
            }
            preparation?.Require();
            foldersProbe?.Bind(builder, keycloak);
            registrySynthetic?.Bind(builder, keycloak);
            if (ReadOnlyAttributes is { } attributes)
                keycloak.WithEnvironment(FoldersProbeEnrollment.ReadOnlyAttributesEnvironment, attributes);

            return new RealmResource(keycloak, url.AbsoluteUri, credentials,
                boundClients.Select(client => client.Id).ToHashSet(StringComparer.Ordinal), gatewayCallers);
        }
    }

    internal sealed record RealmResource(IResourceBuilder<ContainerResource> Keycloak, string Authority,
        IReadOnlyDictionary<string, IResourceBuilder<ParameterResource>> Credentials, IReadOnlySet<string> BoundClients, IReadOnlyList<string> GatewayCallers)
    {
        internal void ConfigureDevelopment<T>(IResourceBuilder<T> resource, PlatformServerBinding server, IConfiguration configuration)
            where T : IResourceWithEnvironment, IResourceWithWaitSupport
        {
            ConfigureValidator(resource, configuration, PlatformRealmContract.GatewayUserAudience, server.AppId);
            if (new Uri(Authority).Host == PlatformRealmTransport.Host)
            {
                string bypass = PlatformRealmTransport.BypassProxy(Environment.GetEnvironmentVariable("no_proxy"), Environment.GetEnvironmentVariable("NO_PROXY"));
                resource.WithEnvironment("no_proxy", bypass).WithEnvironment("NO_PROXY", bypass);
            }
            resource.WithEnvironment("Authentication__JwtBearer__ValidAlgorithms__0", "RS256")
                .WithEnvironment("Authentication__Workload__Audience", server.AppId)
                .WithEnvironment("Authentication__Workload__AllowedCallers__0", "eventstore");

            if (Credentials.ContainsKey(server.AppId)) ConfigureWorkloadIssuer(resource, server.AppId, allowBindings: BoundClients.Contains(server.AppId));
            if (server.ResourceId == "eventstore")
            {
                string[] callers = GatewayCallers
                    .Where(name => Credentials.ContainsKey(name)
                        && name is not ("eventstore" or PlatformRealmContract.ConversationsReader or PlatformRealmOperator.ClientId))
                    .Order(StringComparer.Ordinal)
                    .ToArray();
                for (int index = 0; index < callers.Length; index++)
                    resource.WithEnvironment("Authentication__DaprInternal__AllowedCallers__" + index, callers[index]);
                resource.WithEnvironment("Authentication__DaprInternal__Audience", server.AppId);
            }

            if (server.ResourceId == "conversations")
            {
                const string reader = PlatformRealmContract.ConversationsReader;
                resource.WithEnvironment("EventStore__Authentication__Authority", Authority)
                    .WithEnvironment("EventStore__Authentication__TokenEndpoint", Authority + "/protocol/openid-connect/token")
                    .WithEnvironment("EventStore__Authentication__GrantType", "client_credentials")
                    .WithEnvironment("EventStore__Authentication__ClientId", reader)
                    .WithEnvironment("EventStore__Authentication__ClientSecret", Credentials[reader]);
            }

            if (server.ResourceId is "tenants" or "tenants-api")
            {
                resource.WithEnvironment("Oidc__Authority", Authority)
                    .WithEnvironment("Jwt__SigningKey", string.Empty)
                    .WithEnvironment("EventStore__Authentication__SigningKey", string.Empty)
                    .WithEnvironment("EventStore__Authentication__Issuer", Authority)
                    .WithEnvironment("EventStore__Authentication__Authority", Authority);
            }

            if (server.ResourceId == "projects")
                resource.WithEnvironment("Authentication__JwtBearer__AllowAnonymousDevelopment", "false");
        }

        internal IResourceBuilder<T> ConfigureValidator<T>(IResourceBuilder<T> resource, IConfiguration configuration,
            string userAudience, string workloadAudience, bool workloadOnly = false)
            where T : IResourceWithEnvironment, IResourceWithWaitSupport
        {
            if (workloadOnly && new Uri(Authority).Host == PlatformRealmTransport.Host)
            {
                string bypass = PlatformRealmTransport.BypassProxy(Environment.GetEnvironmentVariable("no_proxy"), Environment.GetEnvironmentVariable("NO_PROXY"));
                resource.WithEnvironment("no_proxy", bypass).WithEnvironment("NO_PROXY", bypass);
            }
            if (!workloadOnly) ConfigureSection(EventStoreWorkloadAuthenticationDefaults.JwtContractSection, userAudience);
            ConfigureSection(EventStoreWorkloadAuthenticationDefaults.DedicatedJwtContractSection, workloadAudience);
            return resource.WaitFor(Keycloak)
                .WithEnvironment("Authentication__WorkloadIssuer__TokenEndpoint", Authority + "/protocol/openid-connect/token");

            void ConfigureSection(string section, string audience)
            {
                string prefix = section.Replace(":", "__", StringComparison.Ordinal) + "__";
                resource.WithEnvironment(prefix + "Authority", Authority)
                    .WithEnvironment(prefix + "Issuer", Authority)
                    .WithEnvironment(prefix + "Audience", audience)
                    .WithEnvironment(prefix + "SigningKey", string.Empty)
                    .WithEnvironment(prefix + "AllowInsecureSymmetricKey", "false")
                    .WithEnvironment(prefix + "RequireHttpsMetadata", "false")
                    .WithEnvironment(prefix + "AllowedAlgorithms__0", "RS256")
                    .WithEnvironment(prefix + "ValidAudiences__0", audience);
                foreach (IConfigurationSection entry in configuration.GetSection(section + ":AllowedAlgorithms").GetChildren())
                {
                    resource.WithEnvironment(prefix + "AllowedAlgorithms__" + entry.Key, "RS256");
                }

                foreach (IConfigurationSection entry in configuration.GetSection(section + ":ValidAudiences").GetChildren())
                {
                    resource.WithEnvironment(prefix + "ValidAudiences__" + entry.Key, audience);
                }
            }
        }

        internal void ConfigureWorkloadIssuer<T>(IResourceBuilder<T> resource, string client, bool allowBindings = false)
            where T : IResourceWithEnvironment =>
            resource
                .WithEnvironment("Authentication__WorkloadIssuer__Workload", client)
                .WithEnvironment("Authentication__WorkloadIssuer__ClientId", client)
                .WithEnvironment("Authentication__WorkloadIssuer__AudienceScopePrefix", WorkloadAssertionIssuerOptions.DefaultAudienceScopePrefix)
                .WithEnvironment("Authentication__WorkloadIssuer__OperationScopePrefix", WorkloadAssertionIssuerOptions.DefaultOperationScopePrefix)
                .WithEnvironment("Authentication__WorkloadIssuer__EnableResourceBindingRequests", allowBindings ? "true" : "false")
                .WithEnvironment("Authentication__WorkloadIssuer__ClientSecret", Credentials[client]);
    }
}
