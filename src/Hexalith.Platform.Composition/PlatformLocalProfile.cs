namespace Hexalith.Platform.Composition;

using System.Text.Json;
using System.Security.Cryptography;
using Hexalith.Builds.Tooling.Manifest;

/// <summary>Explicit local configuration bindings keyed by owner, server and complete configuration key.</summary>
public static class PlatformLocalProfile
{
    // Supplied together by PlatformRoutingCatalogBootstrap, never by static profile defaults.
    private static readonly Dictionary<string, string> MemoriesGatewayInputs = new(StringComparer.Ordinal)
    {
        ["Authentication:BoundStreamRead:PublicKeys:memories"] = "memories-bound-stream-read-public-key",
        ["Authentication:BoundStreamRead:AllowedDomains:memories"] = "memories-bound-stream-read-allowed-domains",
        ["Authentication:BoundStreamRead:RequireProof:memories"] = "memories-bound-stream-read-require-proof",
        ["Authentication:BoundCommand:AllowedDomains:memories"] = "memories-bound-command-allowed-domains",
    };

    /// <summary>Resolves all required inputs and converts structured sections to .NET environment keys.</summary>
    public static Dictionary<string, string> Bind(PlatformCompositionOptions options, PlatformModuleDeclaration module, string server)
    {
        ArgumentNullException.ThrowIfNull(options);
        ArgumentNullException.ThrowIfNull(module);
        PlatformDaprBindings dapr = PlatformDaprBindings.Resolve([module]);
        Dictionary<string, string> environment = Bind(options, module, server, new Dictionary<string, string>(StringComparer.Ordinal),
            hasMemoriesReadDeclaration: dapr.HasMemoriesReadDeclaration);
        foreach (var pair in dapr.Environment(PlatformDeclarationSet.Id(module.Declaration), server)) environment[pair.Key] = pair.Value;
        return environment;
    }

    internal static void RequireMemoriesInputs(JsonElement extension, Func<string, bool> supplied)
    {
        Dictionary<string, (string Source, string Reference)> expected = new(StringComparer.Ordinal)
        {
            ["Authentication:BoundStreamRead:PrivateKey"] = ("secret", "memories-bound-stream-read-private-key"),
            ["EventStore:CommandGateway:BoundCommand:PrivateKeyPkcs8Base64"] = ("secret", "memories-bound-command-private-key"),
            ["Authentication:WorkloadIssuer:Workload"] = ("configuration", "workloadissuerworkload"),
            ["Authentication:WorkloadIssuer:LifetimeSeconds"] = ("configuration", "workloadissuerlifetimeseconds"),
            ["Authentication:WorkloadIssuer:AudienceScopePrefix"] = ("configuration", "workloadissueraudiencescopeprefix"),
            ["Authentication:WorkloadIssuer:OperationScopePrefix"] = ("configuration", "workloadissueroperationscopeprefix"),
            ["Authentication:WorkloadIssuer:ClientId"] = ("configuration", "workloadissuerclientid"),
            ["Authentication:WorkloadIssuer:ClientSecret"] = ("secret", "workload-issuer-client-secret"),
            ["Authentication:WorkloadIssuer:TokenEndpoint"] = ("configuration", "workloadissuertokenendpoint"),
            ["EventStore:Gateway:AppId"] = ("configuration", "eventstore-gateway-appid"),
            ["EventStore:CommandGateway:AppId"] = ("configuration", "eventstore-commandgateway-appid"),
            ["EventStore:CommandGateway:Audience"] = ("configuration", "eventstore-commandgateway-audience"),
        };
        foreach (var input in extension.GetProperty("configurationInputs").EnumerateArray())
        {
            string key = input.GetProperty("key").GetString()!;
            if (!expected.Remove(key, out var binding) || supplied(key)
                || input.GetProperty("source").GetString() != binding.Source
                || input.GetProperty("reference").GetString() != binding.Reference)
                throw new InvalidDataException("Hexalith.Memories.Server requires its run-owned input bindings.");
        }
        if (expected.Count != 0) throw new InvalidDataException("Missing Hexalith.Memories.Server input binding.");
    }

    internal static Dictionary<string, string> Bind(PlatformCompositionOptions options, PlatformModuleDeclaration module, string server, Dictionary<string, string> secretValues, IReadOnlyDictionary<string, string>? runnerConfiguration = null,
        bool hasMemoriesReadDeclaration = false)
    {
        string id = PlatformDeclarationSet.Id(module.Declaration);
        string directory = options.ComponentsDirectory ?? Path.Combine(options.PlatformRoot, "DaprComponents", "reference");
        Dictionary<string, string> defaults = ReadDefaults(options.PlatformRoot);
        runnerConfiguration ??= options.RunnerSigningKey is { } signingKey
            ? PlatformAppModel.RunnerConfiguration(signingKey, options.UseGeneratedRealm, [id + "/" + server])
            : null;
        Dictionary<string, string> environment = new(StringComparer.Ordinal);
        bool gateway = id == "eventstore" && server == "gateway";
        HashSet<string> catalogInputs = new(StringComparer.Ordinal);
        string? clockSources = null;
        string? clockTokens = null;
        var extensions = module.Declaration.GetProperty("runtime").GetProperty("extensions").EnumerateArray();
        bool candidate = id == "memories" && options.CandidateProof?.Memories == true;
        if (id == "memories")
        {
            JsonElement? memoriesServer = null;
            foreach (JsonElement extension in extensions)
            {
                if (extension.GetProperty("packageId").GetString() == "Hexalith.Memories.Server")
                {
                    if (memoriesServer is not null) throw new InvalidDataException("Duplicate Hexalith.Memories.Server extension.");
                    memoriesServer = extension;
                }
            }
            if (candidate && server == "server" && memoriesServer is null)
                throw new InvalidDataException("Missing Hexalith.Memories.Server extension.");
            if (memoriesServer is { } owner && server == "server")
                RequireMemoriesInputs(owner, key => options.Configuration.ContainsKey("memories/server/" + key)
                    || defaults.ContainsKey("memories/server/" + key) || runnerConfiguration?.ContainsKey("memories/server/" + key) == true);
        }
        foreach (JsonElement extension in extensions)
        foreach (JsonElement input in extension.GetProperty("configurationInputs").EnumerateArray())
        {
            // These inputs are supplied exclusively to the server by the routing catalog and workload realm.
            if (id == "memories" && extension.GetProperty("packageId").GetString() == "Hexalith.Memories.Server") continue;
            if (id == "conversations" && extension.GetProperty("packageId").GetString() !=
                (server == "api" ? "Hexalith.Conversations.Api" : "Hexalith.Conversations.Server")) continue;
            string key = input.GetProperty("key").GetString()!;
            string scoped = id + "/" + server + "/" + key;
            if (gateway && key.StartsWith("Authentication:Bound", StringComparison.OrdinalIgnoreCase)
                && key.EndsWith(":memories", StringComparison.OrdinalIgnoreCase))
            {
                if (!hasMemoriesReadDeclaration || !MemoriesGatewayInputs.TryGetValue(key, out string? reference) || !catalogInputs.Add(key)
                    || extension.GetProperty("packageId").GetString() != "Hexalith.EventStore.Aspire"
                    || input.GetProperty("source").GetString() != "configuration"
                    || !input.TryGetProperty("reference", out JsonElement binding) || binding.GetString() != reference
                    || options.Configuration.ContainsKey(scoped) || runnerConfiguration?.ContainsKey(scoped) == true
                    || defaults.ContainsKey(scoped))
                    throw new InvalidDataException($"{module.Source}: {scoped}: expected the run-owned Memories gateway binding.");
                continue;
            }
            if (options.UseGeneratedRealm && (key is "Authentication:JwtBearer:SigningKey" or "EventStore:Authentication:SigningKey" or "Jwt:SigningKey"
                || id == "eventstore" && server == "gateway" && key == "Authentication:DaprInternal:AllowedCallers"
                || id == "conversations" && server == "domain" && key is "Authentication:WorkloadJwtBearer:Authority"
                    or "Authentication:WorkloadJwtBearer:Issuer" or "EventStore:Authentication:Authority"
                    or "EventStore:Authentication:TokenEndpoint" or "EventStore:Authentication:ClientId"
                    or "EventStore:Authentication:ClientSecret"))
                continue;
            if (!options.Configuration.TryGetValue(scoped, out string? value)
                && (runnerConfiguration is null || !runnerConfiguration.TryGetValue(scoped, out value))
                && !defaults.TryGetValue(scoped, out value)) throw new InvalidDataException($"{module.Source}: {scoped}: runtime.extensions.configurationInputs: binding is unavailable.");
            string source = input.GetProperty("source").GetString()!;
            if (source == "secret" && string.IsNullOrEmpty(value))
            {
                string identity = key is "Authentication:JwtBearer:SigningKey" or "EventStore:Authentication:SigningKey" or "Jwt:SigningKey"
                    ? "platform/authentication-signing"
                    : id + "/" + key;
                if (!secretValues.TryGetValue(identity, out value))
                {
                    value = Convert.ToBase64String(RandomNumberGenerator.GetBytes(48));
                    secretValues.Add(identity, value);
                }
            }
            if (key == "Clock:Sources") clockSources = value;
            if (key == "Clock:SourceAuthenticationTokens")
            {
                clockTokens = value;
                continue;
            }
            string? component = key switch
            {
                "EventStore:DaprConfigPath" => "accesscontrol.eventstore.yaml", "Tenants:DaprConfigPath" => "accesscontrol.tenants.yaml",
                "EventStore:StateStoreComponentPath" => "statestore.yaml", "EventStore:PubSubComponentPath" => "pubsub.yaml",
                "Memories:LlmComponentPath" => "llm.yaml", "AccessTelemetryLifecycle:StateStoreComponentPath" => "telemetry-state.yaml",
                "AccessTelemetryLifecycle:ConfigurationStoreComponentPath" => "telemetry-config.yaml", _ => null,
            };
            if (component is not null)
            {
                value = Path.Combine(directory, component);
                if (!File.Exists(value)) throw new FileNotFoundException($"{module.Source}: {scoped}: local component '{value}' is unavailable.", value);
            }
            ReadOnlySpan<char> structuredValue = value.AsSpan().TrimStart();
            if (source is not ("secret" or "dynamic-secret") && !structuredValue.IsEmpty && structuredValue[0] is '[' or '{')
            {
                try
                {
                    using JsonDocument structured = JsonDocument.Parse(value);
                    Flatten(environment, key, structured.RootElement);
                }
                catch (JsonException exception)
                {
                    throw new InvalidDataException($"{module.Source}: {scoped}: structured configuration is invalid: {exception.Message}", exception);
                }
            }
            else environment[key.Replace(":", "__", StringComparison.Ordinal)] = value;
            string? runtime = (id, server, key) switch
            {
                ("parties", "domain", "EventStore:AppChannelToken") => "APP_API_TOKEN",
                ("eventstore", "gateway", "EventStore:AppChannelToken") => "APP_API_TOKEN",
                ("tenants", "domain" or "api", "Tenants:AppChannelToken") => "APP_API_TOKEN",
                ("tenants", "api", "Tenants:ApiDaprToken") => "DAPR_API_TOKEN",
                ("memories", _, "Memories:AppChannelToken") => "APP_API_TOKEN",
                ("memories", _, "Memories:DaprApiToken") => "DAPR_API_TOKEN", _ => null,
            };
            if (runtime is not null) environment[runtime] = value;
        }
        if (gateway && hasMemoriesReadDeclaration && catalogInputs.Count != MemoriesGatewayInputs.Count)
            throw new InvalidDataException($"{module.Source}: eventstore/gateway: incomplete Memories proof configuration.");
        if (clockSources is not null || clockTokens is not null)
        {
            try { MapClockTokens(module.Source, id, server, clockSources, clockTokens, environment); }
            catch (JsonException exception) { throw new InvalidDataException($"{module.Source}: {id}/{server}/Clock:SourceAuthenticationTokens: structured configuration is invalid: {exception.Message}", exception); }
        }
        if (id == "memories" && options.RetentionProfile is { } retention) retention.Configure(environment, server);
        return environment;
    }

    internal static void BindFolders(string platformRoot, List<PlatformServerBinding> servers)
    {
        var folders = servers.Where(server => PlatformDeclarationSet.Id(server.Module.Declaration) == "folders").ToArray();
        if (folders.Length == 0) return;

        var gateway = BindEnvironment("eventstore");
        var memories = BindEnvironment("memories");
        Dictionary<string, string> defaults = ReadDefaults(platformRoot);
        string receipt = SharedHumanAuthorityReceiptKey(gateway);
        BindSetting(gateway, "eventstore/gateway", "EventStore:Publisher:TopicOverrides:folders");
        BindSetting(memories, "memories/server", "EventStoreIntegration:Routing:SourceToTenantMap:hexalith-folders");
        BindSetting(memories, "memories/server", "EventStoreIntegration:Routing:AutoProvisionRoutedTenants");

        foreach (var server in folders)
        {
            var environment = BindEnvironment(server.ResourceId);
            string token = Convert.ToBase64String(RandomNumberGenerator.GetBytes(48));
            environment["EventStore__AppChannelToken"] = token;
            environment["APP_API_TOKEN"] = token;
            if (server.ServerId == "domain")
                environment["Authentication__HumanAuthorityReceipt__SigningKey"] = receipt;

            // The gateway trusts a different proof key for each transport and each Folders workload.
            BindProof("BoundStreamRead");
            BindProof("NativeSourceScan");
            gateway["Authentication__BoundStreamRead__MetadataOnlyCallers__" + server.AppId] = "true";

            void BindProof(string section)
            {
                using RSA proof = RSA.Create(2048);
                string prefix = "Authentication__" + section + "__";
                environment[prefix + "PrivateKey"] = Convert.ToBase64String(proof.ExportPkcs8PrivateKey());
                gateway[prefix + "PublicKeys__" + server.AppId] = Convert.ToBase64String(proof.ExportSubjectPublicKeyInfo());
                gateway[prefix + "AllowedDomains__" + server.AppId] = "folders";
            }
        }

        void BindSetting(Dictionary<string, string> environment, string identity, string key) =>
            environment[key.Replace(":", "__", StringComparison.Ordinal)] = defaults[identity + "/" + key];

        Dictionary<string, string> BindEnvironment(string resourceId) => BindResourceEnvironment(servers, "folders", resourceId);
    }

    internal static void BindProjects(List<PlatformServerBinding> servers)
    {
        var projects = servers.Where(server => PlatformDeclarationSet.Id(server.Module.Declaration) == "projects").ToArray();
        if (projects.Length == 0) return;

        var gateway = BindResourceEnvironment(servers, "projects", "eventstore");
        string receipt = SharedHumanAuthorityReceiptKey(gateway);
        foreach (var server in projects)
        {
            var environment = BindResourceEnvironment(servers, "projects", server.ResourceId);
            string token = Convert.ToBase64String(RandomNumberGenerator.GetBytes(48));
            environment["EventStore__AppChannelToken"] = token;
            environment["APP_API_TOKEN"] = token;
            if (server.ServerId == "domain")
            {
                environment["Authentication__HumanAuthorityReceipt__SigningKey"] = receipt;
                environment["Authentication__JwtBearer__AllowAnonymousDevelopment"] = "false";
            }
        }
    }

    private static string SharedHumanAuthorityReceiptKey(Dictionary<string, string> gateway)
    {
        if (!gateway.TryGetValue("Authentication__HumanAuthorityReceipt__SigningKey", out string? receipt)
            || string.IsNullOrWhiteSpace(receipt))
        {
            receipt = Convert.ToBase64String(RandomNumberGenerator.GetBytes(48));
            gateway["Authentication__HumanAuthorityReceipt__SigningKey"] = receipt;
        }

        return receipt;
    }

    private static Dictionary<string, string> BindResourceEnvironment(List<PlatformServerBinding> servers, string owner, string resourceId)
    {
        int index = servers.FindIndex(server => server.ResourceId == resourceId);
        if (index < 0) throw new InvalidDataException($"{owner}: required resource '{resourceId}' is unavailable.");
        var server = servers[index];
        var environment = server.Environment.ToDictionary(StringComparer.Ordinal);
        servers[index] = server with { Environment = environment };
        return environment;
    }

    private static Dictionary<string, string> ReadDefaults(string root)
    {
        string profile = Path.Combine(root, "src", "Hexalith.Platform.Composition", "Declarations", "local-profile.json");
        return JsonSerializer.Deserialize<Dictionary<string, string>>(File.ReadAllText(profile))!;
    }

    private static void MapClockTokens(string source, string module, string server, string? sources, string? tokens, Dictionary<string, string> environment)
    {
        if (sources is null || tokens is null) throw new InvalidDataException($"{source}: {module}/{server}/Clock:SourceAuthenticationTokens: source or token binding is unavailable.");
        using JsonDocument sourceDocument = JsonDocument.Parse(sources);
        using JsonDocument tokenDocument = JsonDocument.Parse(tokens);
        if (sourceDocument.RootElement.ValueKind != JsonValueKind.Array || tokenDocument.RootElement.ValueKind != JsonValueKind.Object)
            throw new InvalidDataException($"{source}: {module}/{server}/Clock:SourceAuthenticationTokens: sources must be an array and tokens must be an object.");
        Dictionary<string, int> indices = new(StringComparer.Ordinal);
        int index = 0;
        foreach (JsonElement clockSource in sourceDocument.RootElement.EnumerateArray())
        {
            string? id = clockSource.TryGetProperty("Id", out JsonElement upper) ? upper.GetString() : clockSource.TryGetProperty("id", out JsonElement lower) ? lower.GetString() : null;
            if (string.IsNullOrWhiteSpace(id) || !indices.TryAdd(id, index++))
                throw new InvalidDataException($"{source}: {module}/{server}/Clock:Sources: source ID is missing or duplicated.");
        }
        foreach (JsonProperty token in tokenDocument.RootElement.EnumerateObject())
        {
            if (!indices.TryGetValue(token.Name, out int sourceIndex))
                throw new InvalidDataException($"{source}: {module}/{server}/Clock:SourceAuthenticationTokens:{token.Name}: no source has this ID.");
            if (token.Value.ValueKind != JsonValueKind.String || string.IsNullOrWhiteSpace(token.Value.GetString()))
                throw new InvalidDataException($"{source}: {module}/{server}/Clock:SourceAuthenticationTokens:{token.Name}: token is unavailable.");
            environment[$"Clock__Sources__{sourceIndex}__AuthenticationToken"] = token.Value.GetString()!;
        }
        foreach (string id in indices.Keys)
            if (!tokenDocument.RootElement.TryGetProperty(id, out _))
                throw new InvalidDataException($"{source}: {module}/{server}/Clock:Sources:{id}: authentication token is unavailable.");
    }

    internal static void Flatten(Dictionary<string, string> environment, string key, JsonElement value)
        => Flatten(key, value, (leaf, body) => environment[leaf] = body);

    internal static void Flatten(string key, JsonElement value, Action<string, string> bind)
    {
        if (value.ValueKind == JsonValueKind.Object) foreach (JsonProperty property in value.EnumerateObject()) Flatten(key + ":" + property.Name, property.Value, bind);
        else if (value.ValueKind == JsonValueKind.Array)
        {
            int index = 0;
            foreach (JsonElement item in value.EnumerateArray()) Flatten(key + ":" + index++, item, bind);
        }
        else bind(key.Replace(":", "__", StringComparison.Ordinal), value.ValueKind == JsonValueKind.String ? value.GetString()! : value.GetRawText());
    }
}
