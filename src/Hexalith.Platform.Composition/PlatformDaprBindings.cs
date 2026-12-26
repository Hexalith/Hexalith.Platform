namespace Hexalith.Platform.Composition;

using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Hexalith.Builds.Tooling.Manifest;
using Hexalith.EventStore.Contracts.Routing;
using YamlDotNet.RepresentationModel;

/// <summary>Resolves the shared Dapr capability graph before resources exist.</summary>
public sealed class PlatformDaprBindings
{
    private static readonly HashSet<string> AllowedInvocationVerbs = new(["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"], StringComparer.Ordinal);
    private PlatformRetentionProfile? _retentionProfile;
    internal bool IsPhaseB { get; private init; }
    private readonly Dictionary<string, (string Kind, string Recovery, string Template, HashSet<string> Consumers)> _components = new(StringComparer.Ordinal);
    private readonly Dictionary<string, Dictionary<string, string>> _environment = new(StringComparer.Ordinal);
    private readonly Dictionary<string, List<(string Caller, string Path, string[] Verbs)>> _rules = new(StringComparer.Ordinal);
    private readonly List<(string Name, string Component, string Topic, string Route, string AppId, string? DeadLetter)> _subscriptions = [];

    /// <summary>Gets resolved component names.</summary>
    public IEnumerable<string> ComponentNames => _components.Where(component => component.Value.Consumers.Count > 0).Select(component => component.Key);

    /// <summary>Whether the local catalog must supply the declared Memories gateway bindings.</summary>
    internal bool HasMemoriesReadDeclaration { get; private set; }

    /// <summary>Keep the original receiver rules in declaration-only graphs, including hosted publishing.</summary>
    internal static PlatformDaprBindings ResolveDeclared(IReadOnlyList<PlatformModuleDeclaration> declarations)
        => Resolve(declarations, null, null);

    /// <summary>Resolve local bindings before the routing catalog enrolls its participants.</summary>
    public static PlatformDaprBindings Resolve(IReadOnlyList<PlatformModuleDeclaration> declarations, PlatformRetentionProfile? retentionProfile = null)
        => Resolve(declarations, retentionProfile, null, local: true);

    internal static PlatformDaprBindings ResolvePhaseB(IReadOnlyList<PlatformModuleDeclaration> declarations, PlatformPhaseBState state)
        => Resolve(declarations, null, state);

    private static PlatformDaprBindings Resolve(IReadOnlyList<PlatformModuleDeclaration> declarations, PlatformRetentionProfile? retentionProfile, PlatformPhaseBState? phaseB, bool local = false)
    {
        ArgumentNullException.ThrowIfNull(declarations);
        PlatformDaprBindings result = new() { _retentionProfile = retentionProfile, IsPhaseB = phaseB is not null };
        Dictionary<string, string> appIdsByWorkload = new(StringComparer.Ordinal);
        HashSet<(string AppId, string Component, string Topic)> registeredSubscriptions = [];
        foreach (PlatformModuleDeclaration module in declarations)
        {
            string owner = PlatformDeclarationSet.Id(module.Declaration);
            HashSet<string> declaredServers = new(StringComparer.Ordinal);
            Dictionary<string, string> servers = new(StringComparer.Ordinal);
            foreach (JsonElement server in module.Declaration.GetProperty("identity").GetProperty("servers").EnumerateArray())
            {
                string id = RequireNonEmptyString(module, server, "id", "identity.servers.id");
                if (!declaredServers.Add(id)) throw Failure(module, "identity.servers.id", $"duplicate server id '{id}'");
                if (server.GetProperty("enabled").GetBoolean())
                {
                    string appId = RequireNonEmptyString(module, server, "appId", "identity.servers.appId");
                    servers.Add(id, appId);
                }
            }
            foreach (var server in servers)
            {
                string workload = owner + "/" + server.Key;
                result._environment.Add(workload, new(StringComparer.OrdinalIgnoreCase));
                appIdsByWorkload.Add(workload, server.Value);
                result._rules.Add(server.Value, []);
            }
            JsonElement runtime = module.Declaration.GetProperty("runtime");
            if (phaseB is not null && servers.Count > 0)
            {
                foreach (JsonElement input in runtime.GetProperty("extensions").EnumerateArray()
                    .SelectMany(extension => extension.GetProperty("configurationInputs").EnumerateArray()))
                {
                    string key = input.GetProperty("key").GetString()!;
                    if (PlatformPhaseBState.IsStateSetting(key) && (!PlatformPhaseBState.OwnsInput(owner, key)
                        || input.GetProperty("source").GetString() != "configuration"))
                        throw Failure(module, "runtime.extensions.configurationInputs", $"Phase B has no disposition for '{key}'");
                }
            }
            foreach (JsonElement capability in runtime.GetProperty("dapr").EnumerateArray())
            {
                string role = capability.GetProperty("role").GetString()!;
                string kind = capability.GetProperty("capability").GetString()!;
                string recovery = capability.GetProperty("recoveryClass").GetString()!;
                string configurationKey = capability.GetProperty("configurationKey").GetString()!;
                IEnumerable<string> selected = ResolveCapabilityServers(module, capability, declaredServers, servers).Where(servers.ContainsKey);
                if (phaseB is not null && kind == "state")
                {
                    foreach (string server in selected)
                        phaseB.Declare(servers[server], configurationKey, role, recovery);
                    continue;
                }
                if (phaseB is not null && PlatformPhaseBState.IsStateSetting(configurationKey))
                    throw Failure(module, "runtime.dapr.configurationKey", $"Phase B state setting '{configurationKey}' requires a state capability");
                string template = (kind, role) switch
                {
                    ("state", "state") => "statestore.yaml", ("pubsub", "events") => "pubsub.yaml",
                    ("pubsub", "worker-inbound-events") when owner == "folders" => "pubsub.workers.yaml",
                    ("configuration", "rate-limit-configuration") => "configstore.yaml",
                    ("state", "telemetry-state") => "telemetry-state.yaml",
                    ("configuration", "telemetry-configuration") => "telemetry-config.yaml",
                    ("secret", "secrets" or "telemetry-secrets") => "secretstore.yaml",
                    ("conversation", "conversation") => "llm.yaml",
                    _ => throw Failure(module, "runtime.dapr", $"unsupported capability '{kind}' with role '{role}'"),
                };
                string name = Name(kind, role);
                if (result._components.TryGetValue(name, out var existing) && (existing.Kind != kind || existing.Recovery != recovery))
                    throw Failure(module, "runtime.dapr", $"conflicting recovery class for component '{name}'");
                if (!result._components.ContainsKey(name)) result._components.Add(name, (kind, recovery, template, new(StringComparer.Ordinal)));
                foreach (string server in selected)
                {
                    result._components[name].Consumers.Add(servers[server]);
                    string key = configurationKey.Replace(":", "__", StringComparison.Ordinal);
                    Dictionary<string, string> environment = result._environment[owner + "/" + server];
                    if (environment.TryGetValue(key, out string? previous) && previous != name) throw Failure(module, "runtime.dapr.configurationKey", $"conflicting binding for '{server}/{key}'");
                    environment[key] = name;
                }
            }
            foreach (JsonElement surface in module.Declaration.GetProperty("surfaces").GetProperty("interfaces").EnumerateArray())
            {
                string server = RequireNonEmptyString(module, surface, "server", "surfaces.interfaces.server");
                if (!declaredServers.Contains(server)) throw Failure(module, "surfaces.interfaces.server", $"unknown receiving owner server '{server}'");
                if (!surface.TryGetProperty("invocationRules", out JsonElement rules)) continue;
                if (rules.ValueKind != JsonValueKind.Array) throw Failure(module, "surfaces.interfaces.invocationRules", "invocationRules must be an array");
                if (rules.GetArrayLength() == 0) continue;
                if (!servers.TryGetValue(server, out string? appId)) throw Failure(module, "surfaces.interfaces.server", $"disabled receiving owner server '{server}' cannot declare invocation rules");
                foreach (JsonElement rule in rules.EnumerateArray())
                {
                    if (rule.ValueKind != JsonValueKind.Object) throw Failure(module, "surfaces.interfaces.invocationRules", "invocation rule must be an object");
                    string caller = RequireNonEmptyString(module, rule, "caller", "surfaces.interfaces.invocationRules.caller");
                    string path = RequireInvocationPath(module, rule);
                    string[] verbs = RequireInvocationVerbs(module, rule);
                    // A local read grant becomes effective only after the catalog validates the three command routes.
                    if (local && owner == "eventstore" && server == "gateway" && caller == "memories")
                    {
                        if (appId != "eventstore" || verbs is not ["POST"]
                            || path is not ("/api/v1/commands/bound/workload" or PlatformRoutingCatalogBootstrap.MemoriesReadPath))
                            throw Failure(module, "surfaces.interfaces.invocationRules", "unexpected Memories gateway operation");
                        if (path == PlatformRoutingCatalogBootstrap.MemoriesReadPath)
                        {
                            if (result.HasMemoriesReadDeclaration)
                                throw Failure(module, "surfaces.interfaces.invocationRules", "duplicate Memories stream-read POST");
                            result.HasMemoriesReadDeclaration = true;
                            continue;
                        }
                    }
                    result._rules[appId].Add((caller, path, verbs));
                }
            }
            if (owner == "eventstore" && result.HasMemoriesReadDeclaration
                && result._rules["eventstore"].Count(rule => rule.Caller == "memories") != 1)
                throw Failure(module, "surfaces.interfaces.invocationRules", "expected a single Memories bound-command POST");
            List<ValidatedTopic> validatedTopics = [];
            foreach (JsonElement topic in module.Declaration.GetProperty("integration").GetProperty("topics").EnumerateArray())
                validatedTopics.Add(ValidateTopic(module, topic, declaredServers, servers, result._components));
            foreach (ValidatedTopic topic in validatedTopics)
            {
                if (topic.Subscription is not { } subscription) continue;
                string? target = topic.DeadLetterStrategy == "topic"
                    ? ResolveDeadLetterTarget(module, topic, validatedTopics)
                    : null;
                if (!registeredSubscriptions.Add((subscription.AppId, topic.Component, topic.PhysicalTopic)))
                    throw Failure(module, "integration.topics.subscription", $"duplicate subscription for receiver '{subscription.AppId}', component '{topic.Component}', and topic '{topic.PhysicalTopic}'");
                string identity = "platform-" + Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(JsonSerializer.Serialize(new[] { owner, subscription.Server, topic.Name, topic.Component, topic.PhysicalTopic }))));
                result._subscriptions.Add((identity, topic.Component, topic.PhysicalTopic, subscription.Route, subscription.AppId, target));
            }
        }
        if (appIdsByWorkload.GetValueOrDefault("eventstore/gateway") == "eventstore")
        {
            var gateway = result._rules["eventstore"];
            foreach ((string workload, string caller) in new[] { ("folders/domain", "folders"), ("folders/workers", "folders-workers") })
            {
                if (appIdsByWorkload.GetValueOrDefault(workload) != caller) continue;
                gateway.Add((caller, "/api/v1/streams/read/workload", ["POST"]));
                gateway.Add((caller, "/api/v1/streams/scan/workload", ["POST"]));
                gateway.Add((caller, "/api/v1/commands/workload", ["POST"]));
            }
            if (appIdsByWorkload.GetValueOrDefault("projects/domain") == "projects")
            {
                gateway.Add(("projects", "/api/v1/commands", ["POST"]));
                gateway.Add(("projects", "/api/v1/queries/owner-authority/workload", ["POST"]));
                gateway.Add(("projects", "/api/v1/streams/read/workload", ["POST"]));
            }
        }
        phaseB?.Complete(result);
        return result;
    }

    internal void AddPhaseBStore(string name, string[] scopes) =>
        _components.Add(name, ("state", "authoritative-restore", name + ".yaml", new(scopes, StringComparer.Ordinal)));

    internal void AddPhaseBSetting(string workload, string configurationKey, string value)
    {
        if (!_environment[workload].TryAdd(configurationKey.Replace(":", "__", StringComparison.Ordinal), value))
            throw new InvalidDataException($"Phase B has a conflicting state setting: '{workload}/{configurationKey}'.");
    }

    /// <summary>Returns the deterministic name of a logical component.</summary>
    public static string Name(string kind, string role) => (kind, role) switch
    {
        ("state", "state") => "statestore",
        ("state", "operational-state") => "operational-statestore",
        ("state", "tenants-state") => "tenants-statestore",
        ("pubsub", "events") => "pubsub",
        ("pubsub", "worker-inbound-events") => "folders-workers-pubsub",
        ("configuration", "rate-limit-configuration") => "configstore",
        ("state", "telemetry-state") => "access-telemetry-store",
        ("secret", "telemetry-secrets") => "access-telemetry-secrets",
        ("configuration", "telemetry-configuration") => "access-telemetry-config",
        ("secret", "secrets") => "secretstore", ("conversation", "conversation") => "llm",
        _ => "platform-" + kind + "-" + role,
    };

    /// <summary>Gets configuration consumed by one selected owner server.</summary>
    internal IReadOnlyDictionary<string, string> Environment(string owner, string server) => _environment[owner + "/" + server];

    /// <summary>Gets the Dapr component implementation type.</summary>
    internal string Type(string name) => (IsPhaseB && _components[name].Kind == "state")
        || (_retentionProfile is not null && name == Name("state", "telemetry-state")) ? "state.postgresql" : _components[name].Kind switch { "state" => "state.redis", "pubsub" => "pubsub.redis", "secret" => "secretstores.local.file", "configuration" => "configuration.redis", "conversation" => "conversation.echo", _ => throw new InvalidOperationException(name) };

    /// <summary>Gets the rendered filename for a resolved component.</summary>
    internal string FileName(string name) => name == Name("secret", "telemetry-secrets") ? "telemetry-secrets.yaml" : _components[name].Template;

    /// <summary>Checks whether an app consumes a component.</summary>
    internal bool Consumes(string name, string appId) => _components.TryGetValue(name, out var binding) && binding.Consumers.Contains(appId);

    /// <summary>Adds an environment-specific catalog authority scoped only to its independently observing hosts.</summary>
    internal void BindRoutingCatalog(string name, IReadOnlyCollection<string> appIds)
    {
        _components.Add(name, ("state", "live-authority-only", "routing-catalog.yaml", new(appIds, StringComparer.Ordinal)));
    }

    /// <summary>Adds an invocation grant for an existing receiver without altering resolved owner declarations.</summary>
    internal void AllowInvocation(string receiverAppId, string callerAppId, string path, params string[] verbs)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(receiverAppId);
        ArgumentException.ThrowIfNullOrWhiteSpace(callerAppId);
        ArgumentException.ThrowIfNullOrWhiteSpace(path);
        ArgumentNullException.ThrowIfNull(verbs);
        if (!path.StartsWith('/') || path.Contains('*', StringComparison.Ordinal) || path.Contains('{', StringComparison.Ordinal)
            || path.Contains('}', StringComparison.Ordinal) || path.Any(char.IsWhiteSpace))
            throw new ArgumentException($"Invocation path '{path}' must be a concrete rooted path starting with '/' without whitespace, '*', '{{', or '}}'.", nameof(path));
        if (verbs.Length == 0)
            throw new ArgumentException("At least one HTTP verb is required.", nameof(verbs));
        foreach (string verb in verbs)
        {
            if (string.IsNullOrWhiteSpace(verb) || !AllowedInvocationVerbs.Contains(verb))
                throw new ArgumentException($"Unsupported HTTP verb '{verb}'.", nameof(verbs));
        }
        if (!_rules.TryGetValue(receiverAppId, out var rules))
            throw new InvalidDataException($"Unknown invocation receiver '{receiverAppId}'.");
        rules.Add((callerAppId, path, [.. verbs]));
    }

    /// <summary>Returns callers from the effective transport rules.</summary>
    internal IReadOnlyList<string> DeclaredCallers(string appId) => _rules[appId].Select(rule => rule.Caller).Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).ToArray();

    /// <summary>Returns the effective grants rendered into the receiver ACL.</summary>
    internal IReadOnlyList<RouteCatalogDeclaredInvocation> DeclaredInvocations(string appId) => AccessControl(appId, "default", "public")
        .GetProperty("policies").EnumerateArray().SelectMany(policy => policy.GetProperty("operations").EnumerateArray()
            .Select(operation => new RouteCatalogDeclaredInvocation(policy.GetProperty("appId").GetString()!, operation.GetProperty("name").GetString()!,
                operation.GetProperty("httpVerb").EnumerateArray().Select(verb => verb.GetString()!).ToArray()))).ToArray();

    /// <summary>Renders all components, receiver configurations and explicit subscriptions in memory.</summary>
    internal IReadOnlyDictionary<string, string> Render(string directory, int redisPort, int telemetryPort, string secretsPath, string? discovery, string? sentryAddress = null)
    {
        if (IsPhaseB) throw new InvalidOperationException("The Phase B graph requires hosted environment rendering.");
        Dictionary<string, string> files = new(StringComparer.Ordinal);
        foreach (var (name, binding) in _components.Where(pair => pair.Value.Consumers.Count > 0))
        {
            if (binding.Template == "routing-catalog.yaml")
            {
                files.Add(binding.Template, PlatformRoutingCatalogComponentRenderer.Render(name, binding.Consumers, redisPort));
                continue;
            }
            if (_retentionProfile is not null && name == Name("state", "telemetry-state"))
            {
                files.Add(binding.Template, _retentionProfile.RenderComponent(binding.Consumers));
                continue;
            }
            bool workerInbound = name == Name("pubsub", "worker-inbound-events");
            string source = Path.Combine(directory, workerInbound ? "pubsub.yaml" : binding.Template);
            if (!File.Exists(source)) throw new FileNotFoundException($"{source}: runtime.dapr: Platform shared local Dapr component template is unavailable.", source);
            YamlMappingNode component;
            try
            {
                component = Parse(File.ReadAllText(source));
                if (Scalar(component, "apiVersion") != "dapr.io/v1alpha1" || Scalar(component, "kind") != "Component") throw new InvalidDataException("expected a dapr.io/v1alpha1 Component");
                YamlMappingNode metadata = Mapping(component, "metadata");
                _ = Scalar(metadata, "name");
                YamlMappingNode spec = Mapping(component, "spec");
                if (Scalar(spec, "type") != Type(name)) throw new InvalidDataException("component type differs from the bound capability");
                _ = Scalar(spec, "version");
                if (binding.Template == "secretstore.yaml")
                {
                    if (!spec.Children.TryGetValue(new YamlScalarNode("metadata"), out YamlNode? entries) || entries is not YamlSequenceNode sequence) throw new InvalidDataException("spec.metadata must be a sequence");
                    bool boundSecretsFile = false;
                    foreach (YamlNode entry in sequence.Children)
                    {
                        if (entry is not YamlMappingNode item) throw new InvalidDataException("spec.metadata entries must be mappings");
                        if (Scalar(item, "name") == "secretsFile")
                        {
                            item.Children[new YamlScalarNode("value")] = new YamlScalarNode(secretsPath);
                            boundSecretsFile = true;
                        }
                    }
                    if (!boundSecretsFile) throw new InvalidDataException("spec.metadata must contain a secretsFile entry");
                }
                if (workerInbound)
                {
                    // The sender and workers use the same Redis broker, with independent topic permissions.
                    AddMetadata("concurrency", "1");
                    AddMetadata("protectedTopics", "tenants.events,folders.events,deadletter.folders.events,deadletter.tenants.events");
                    AddMetadata("publishingScopes", "folders-workers=deadletter.folders.events,deadletter.tenants.events");
                    AddMetadata("subscriptionScopes", "folders-workers=tenants.events,folders.events");
                }
                else if (name == Name("pubsub", "events") && binding.Consumers.Contains("folders-workers")
                    && Consumes(Name("pubsub", "worker-inbound-events"), "folders-workers"))
                {
                    AddMetadata("publishingScopes", "folders-workers=memories-events");
                    AddMetadata("subscriptionScopes", "folders-workers=");
                }

                void AddMetadata(string key, string value)
                {
                    var entries = (YamlSequenceNode)spec.Children[new YamlScalarNode("metadata")];
                    entries.Add(new YamlMappingNode { { "name", key }, { "value", value } });
                }

                metadata.Children[new YamlScalarNode("name")] = new YamlScalarNode(name);
                component.Children[new YamlScalarNode("scopes")] = new YamlSequenceNode(binding.Consumers.Order(StringComparer.Ordinal).Select(app => new YamlScalarNode(app)));
            }
            catch (Exception exception) when (exception is YamlDotNet.Core.YamlException or InvalidCastException or KeyNotFoundException or InvalidDataException)
            {
                throw new InvalidDataException($"{source}: runtime.dapr: invalid local component template: {exception.Message}", exception);
            }
            string content = Write(component).Replace("localhost:6379", "127.0.0.1:" + (binding.Template == "telemetry-state.yaml" ? telemetryPort : redisPort), StringComparison.Ordinal)
                .Replace("127.0.0.1:6379", "127.0.0.1:" + (binding.Template == "telemetry-state.yaml" ? telemetryPort : redisPort), StringComparison.Ordinal);
            files.Add(name == "access-telemetry-secrets" ? "telemetry-secrets.yaml" : binding.Template, content);
        }
        foreach (var (appId, rules) in _rules)
        {
            string content = JsonSerializer.Serialize(new { apiVersion = "dapr.io/v1alpha1", kind = "Configuration", metadata = new { name = "platform-" + appId }, spec = new { mtls = new { enabled = true, controlPlaneTrustDomain = "localhost", sentryAddress = sentryAddress ?? "localhost:50001" }, features = new[] { new { name = "HotReload", enabled = false } }, accessControl = AccessControl(appId, "default", "public") } });
            if (discovery is not null) content = PlatformAppModel.MergeRunDiscovery(content, discovery);
            files.Add("accesscontrol." + appId + ".yaml", content);
        }
        foreach (var subscription in _subscriptions)
            files.Add("subscription." + subscription.Name + ".yaml", JsonSerializer.Serialize(new { apiVersion = "dapr.io/v2alpha1", kind = "Subscription", metadata = new { name = subscription.Name }, spec = new { pubsubname = subscription.Component, topic = subscription.Topic, routes = new { @default = subscription.Route }, deadLetterTopic = subscription.DeadLetter }, scopes = new[] { subscription.AppId } }, new JsonSerializerOptions { DefaultIgnoreCondition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull }));
        return files;
    }

    /// <summary>Returns shared receiver ACLs with environment-selected trust and namespace.</summary>
    public JsonElement AccessControl(string appId, string applicationNamespace, string trustDomain)
    {
        var policies = _rules[appId].GroupBy(rule => rule.Caller, StringComparer.Ordinal).OrderBy(group => group.Key, StringComparer.Ordinal).Select(group =>
            {
                var operations = group.GroupBy(rule => rule.Path, StringComparer.OrdinalIgnoreCase).Select(path => new
                {
                    Path = path.Key.ToLowerInvariant(),
                    Verbs = path.SelectMany(rule => rule.Verbs).Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).ToArray(),
                }).ToArray();
                // The human status route takes one message ID. Keep the two human submission paths separate so
                // this caller never acquires POST on a workload or validation subroute.
                string InvocationPath(string path)
                {
                    if (appId == "eventstore" && group.Key == "conversations-api")
                        return path == "/api/v1/commands/status" ? path + "/*" : path;
                    if (appId == "projects")
                        return path;
                    return operations.Any(other => other.Path != path && other.Path.StartsWith(path.TrimEnd('/') + "/", StringComparison.Ordinal))
                        ? path.TrimEnd('/') + "/*" : path;
                }
                return new
                {
                    appId = group.Key, @namespace = applicationNamespace, trustDomain, defaultAction = "deny",
                    // Dapr returns the first populated prefix node; literal parent grants act as prefix grants
                    // while explicit descendants retain their verbs, and projects requires exact operation paths.
                    operations = operations.OrderByDescending(operation => operation.Path.Length).ThenBy(operation => operation.Path, StringComparer.Ordinal).Select(operation => new
                    {
                        name = InvocationPath(operation.Path),
                        httpVerb = operation.Verbs, action = "allow",
                    }).ToArray(),
                };
            }).ToArray();
        return JsonSerializer.SerializeToElement(new { defaultAction = "deny", trustDomain, policies });
    }

    /// <summary>Gets environment-owned capability requirements; no providers or credentials are selected.</summary>
    public object Capabilities => _components.Where(p => p.Value.Consumers.Count > 0).OrderBy(p => p.Key, StringComparer.Ordinal).Select(p => new
    {
        name = p.Key, kind = p.Value.Kind, recovery = p.Value.Recovery,
        consumers = p.Value.Consumers.Order(StringComparer.Ordinal).ToArray(),
    }).ToArray();

    /// <summary>Gets application-owned subscriptions, shared by local and hosted rendering.</summary>
    public object Subscriptions => _subscriptions.Select(s => new
    {
        name = s.Name, component = s.Component, topic = s.Topic, route = s.Route, appId = s.AppId, deadLetter = s.DeadLetter,
    }).ToArray();

    private static YamlMappingNode Parse(string content)
    {
        YamlStream yaml = new();
        yaml.Load(new StringReader(content));
        if (yaml.Documents.Count != 1 || yaml.Documents[0].RootNode is not YamlMappingNode root) throw new InvalidDataException("expected one YAML mapping document");
        return root;
    }
    private static YamlMappingNode Mapping(YamlMappingNode parent, string key) => parent.Children.TryGetValue(new YamlScalarNode(key), out YamlNode? value) && value is YamlMappingNode mapping ? mapping : throw new InvalidDataException($"{key} must be a mapping");
    private static string Scalar(YamlMappingNode parent, string key) => parent.Children.TryGetValue(new YamlScalarNode(key), out YamlNode? value) && value is YamlScalarNode { Value: { Length: > 0 } text } ? text : throw new InvalidDataException($"{key} must be a nonempty scalar");
    private static IEnumerable<string> ResolveCapabilityServers(PlatformModuleDeclaration module, JsonElement capability, HashSet<string> declaredServers, Dictionary<string, string> enabledServers)
    {
        if (!capability.TryGetProperty("servers", out JsonElement scopes)) return enabledServers.Keys;
        if (scopes.ValueKind != JsonValueKind.Array || scopes.GetArrayLength() == 0)
            throw Failure(module, "runtime.dapr.servers", "servers must be a non-empty array of declared server ids");
        HashSet<string> seen = new(StringComparer.Ordinal);
        List<string> selected = [];
        foreach (JsonElement scope in scopes.EnumerateArray())
        {
            if (scope.ValueKind != JsonValueKind.String || string.IsNullOrWhiteSpace(scope.GetString()))
                throw Failure(module, "runtime.dapr.servers", "each server id must be a non-empty string");
            string server = scope.GetString()!;
            if (!seen.Add(server))
                throw Failure(module, "runtime.dapr.servers", $"duplicate owner server '{server}'");
            if (!declaredServers.Contains(server))
                throw Failure(module, "runtime.dapr.servers", $"unknown owner server '{server}'");
            selected.Add(server);
        }
        return selected;
    }
    private static string RequireInvocationPath(PlatformModuleDeclaration module, JsonElement rule)
    {
        string path = RequireNonEmptyString(module, rule, "path", "surfaces.interfaces.invocationRules.path");
        if (!path.StartsWith('/') || path.Contains('*', StringComparison.Ordinal) || path.Contains('{', StringComparison.Ordinal) || path.Contains('}', StringComparison.Ordinal) || path.Any(char.IsWhiteSpace))
            throw Failure(module, "surfaces.interfaces.invocationRules.path", $"invocation path '{path}' must be a concrete rooted path starting with '/' without whitespace, '*', '{{', or '}}'");
        return path;
    }
    private static string[] RequireInvocationVerbs(PlatformModuleDeclaration module, JsonElement rule)
    {
        if (!rule.TryGetProperty("verbs", out JsonElement verbsElement) || verbsElement.ValueKind != JsonValueKind.Array || verbsElement.GetArrayLength() == 0)
            throw Failure(module, "surfaces.interfaces.invocationRules.verbs", "verbs must be a non-empty array of allowed HTTP verbs");
        HashSet<string> seen = new(StringComparer.Ordinal);
        List<string> verbs = [];
        foreach (JsonElement verbElement in verbsElement.EnumerateArray())
        {
            if (verbElement.ValueKind != JsonValueKind.String)
                throw Failure(module, "surfaces.interfaces.invocationRules.verbs", "every HTTP verb must be a string");
            string verb = verbElement.GetString()!;
            if (!AllowedInvocationVerbs.Contains(verb))
                throw Failure(module, "surfaces.interfaces.invocationRules.verbs", $"unsupported HTTP verb '{verb}'");
            if (!seen.Add(verb))
                throw Failure(module, "surfaces.interfaces.invocationRules.verbs", $"duplicate HTTP verb '{verb}'");
            verbs.Add(verb);
        }
        return [.. verbs];
    }
    private static ValidatedTopic ValidateTopic(
        PlatformModuleDeclaration module,
        JsonElement topic,
        HashSet<string> declaredServers,
        Dictionary<string, string> enabledServers,
        Dictionary<string, (string Kind, string Recovery, string Template, HashSet<string> Consumers)> components)
    {
        if (topic.ValueKind != JsonValueKind.Object)
            throw Failure(module, "integration.topics", "topic entry must be an object");
        string name = RequireNonEmptyString(module, topic, "name", "integration.topics.name");
        string role = RequireNonEmptyString(module, topic, "role", "integration.topics.role");
        if (!topic.TryGetProperty("deadLetter", out JsonElement deadLetter) || deadLetter.ValueKind != JsonValueKind.Object)
            throw Failure(module, "integration.topics.deadLetter.strategy", "deadLetter must be an object with strategy 'none' or 'topic'");
        string? strategy = deadLetter.TryGetProperty("strategy", out JsonElement strategyElement) && strategyElement.ValueKind == JsonValueKind.String ? strategyElement.GetString() : null;
        if (strategy is not ("none" or "topic"))
            throw Failure(module, "integration.topics.deadLetter.strategy", $"unsupported dead-letter strategy '{strategy ?? string.Empty}'; expected 'none' or 'topic'");
        string? deadLetterTopic = null;
        if (strategy == "none")
        {
            if (deadLetter.TryGetProperty("topic", out _))
                throw Failure(module, "integration.topics.deadLetter.topic", "deadLetter.topic is not permitted when deadLetter.strategy is 'none'");
        }
        else
        {
            deadLetterTopic = RequireNonEmptyString(module, deadLetter, "topic", "integration.topics.deadLetter.topic");
        }
        string component = Name("pubsub", role);
        string physicalTopic = name;
        ValidatedSubscription? validatedSubscription = null;
        if (topic.TryGetProperty("subscription", out JsonElement subscription))
        {
            if (subscription.ValueKind != JsonValueKind.Object)
                throw Failure(module, "integration.topics.subscription", "subscription must be an object");
            string server = RequireNonEmptyString(module, subscription, "server", "integration.topics.subscription.server");
            if (!declaredServers.Contains(server))
                throw Failure(module, "integration.topics.subscription.server", $"unknown receiving owner server '{server}'");
            if (!enabledServers.TryGetValue(server, out string? appId))
                throw Failure(module, "integration.topics.subscription.server", $"disabled receiving owner server '{server}' cannot receive subscriptions");
            if (!components.TryGetValue(component, out var binding) || !binding.Consumers.Contains(appId))
                throw Failure(module, "integration.topics.subscription.server", "receiver has no bound pubsub capability");
            string route = RequireNonEmptyString(module, subscription, "route", "integration.topics.subscription.route");
            if (!route.StartsWith('/') || route.Any(char.IsWhiteSpace))
                throw Failure(module, "integration.topics.subscription.route", $"subscription route '{route}' must start with '/' without whitespace");
            if (subscription.TryGetProperty("topic", out JsonElement physical))
            {
                if (physical.ValueKind != JsonValueKind.String || string.IsNullOrWhiteSpace(physical.GetString()))
                    throw Failure(module, "integration.topics.subscription.topic", "subscription topic must be a non-empty string when specified");
                physicalTopic = physical.GetString()!;
            }
            validatedSubscription = new ValidatedSubscription(server, appId, route);
        }
        return new ValidatedTopic(name, role, component, physicalTopic, strategy, deadLetterTopic, validatedSubscription);
    }
    private static string ResolveDeadLetterTarget(PlatformModuleDeclaration module, ValidatedTopic source, IReadOnlyList<ValidatedTopic> topics)
    {
        string targetName = source.DeadLetterTopic!;
        List<ValidatedTopic> matches = [];
        foreach (ValidatedTopic candidate in topics)
        {
            if (string.Equals(candidate.Name, targetName, StringComparison.Ordinal) && string.Equals(candidate.Role, source.Role, StringComparison.Ordinal))
                matches.Add(candidate);
        }
        if (matches.Count == 0)
            throw Failure(module, "integration.topics.deadLetter.topic", $"dead-letter topic '{targetName}' was not found for role '{source.Role}'");
        if (matches.Count > 1)
            throw Failure(module, "integration.topics.deadLetter.topic", $"dead-letter topic '{targetName}' is ambiguous for role '{source.Role}' ({matches.Count} matches)");
        string target = matches[0].PhysicalTopic;
        if (target.Contains('*', StringComparison.Ordinal))
            throw Failure(module, "integration.topics.deadLetter.topic", $"dead-letter topic '{targetName}' resolves to wildcard physical topic '{target}'");
        if (string.Equals(target, source.PhysicalTopic, StringComparison.Ordinal))
            throw Failure(module, "integration.topics.deadLetter.topic", $"dead-letter topic '{targetName}' cannot reference source topic '{source.PhysicalTopic}'");
        return target;
    }
    private static string RequireNonEmptyString(PlatformModuleDeclaration module, JsonElement parent, string property, string field)
    {
        if (!parent.TryGetProperty(property, out JsonElement value) || value.ValueKind != JsonValueKind.String || string.IsNullOrWhiteSpace(value.GetString()))
            throw Failure(module, field, $"{property} must be a non-empty string");
        return value.GetString()!;
    }
    private static string Write(YamlMappingNode root) { StringWriter writer = new(CultureInfo.InvariantCulture); new YamlStream(new YamlDocument(root)).Save(writer, false); return writer.ToString(); }
    private static InvalidDataException Failure(PlatformModuleDeclaration module, string field, string reason) => new($"{module.Source}: {field}: {reason}.");

    private sealed record ValidatedSubscription(string Server, string AppId, string Route);
    private sealed record ValidatedTopic(string Name, string Role, string Component, string PhysicalTopic, string DeadLetterStrategy, string? DeadLetterTopic, ValidatedSubscription? Subscription);
}
