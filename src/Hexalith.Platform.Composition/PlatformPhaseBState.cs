namespace Hexalith.Platform.Composition;

using System.Text.Json;

/// <summary>State capabilities selected by the hosted EventStore 5.16 proposal.</summary>
internal sealed class PlatformPhaseBState
{
    internal const string Profile = "eventstore-5.16-phase-b";
    private const string EventStore = "eventstore";
    private const string Admin = "eventstore-admin";
    private const string Tenants = "tenants";
    private const string TenantPersistenceKey = "EventStore:DataProtection:PersistToStateStore";
    private const string ResiliencyKey = "EventStore:ResiliencyConfigPath";
    private const string ComponentDirectory = "/etc/hexalith/environment/";
    private static readonly OutboundPolicy DefaultPolicy = new("defaultRetry", "daprSidecar", "defaultBreaker");
    private static readonly Store[] Stores =
    [
        new(PlatformDaprBindings.Name("state", "state"), true, EventStore, "EventStore:StateStoreComponentPath", [EventStore], []),
        new(PlatformDaprBindings.Name("state", "operational-state"), false, EventStore, "EventStore:OperationalStateStoreComponentPath", [EventStore, Admin],
            [new(EventStore, "EventStore:CommandStatus:StateStoreName"),
             new(EventStore, "EventStore:Projections:CheckpointStateStoreName"),
             new(EventStore, "EventStore:Projections:ReadModelStateStoreName"),
             new(Admin, "AdminServer:StateStoreName")]),
        new(PlatformDaprBindings.Name("state", "tenants-state"), false, Tenants, "Tenants:StateStoreComponentPath", [Tenants],
            [new(Tenants, "EventStore:Projections:ReadModelStateStoreName"),
             new(Tenants, "EventStore:DataProtection:StateStoreName")]),
    ];
    private static readonly Dictionary<string, string> WorkloadIdentities = new(StringComparer.Ordinal)
    {
        [EventStore] = "eventstore/gateway",
        [Admin] = "eventstore/admin",
        [Tenants] = "tenants/domain",
    };
    private readonly HashSet<Binding> _remaining = Stores.SelectMany(store => store.Bindings).ToHashSet();

    internal PlatformPhaseBState(IReadOnlyList<PlatformWorkload> workloads)
    {
        foreach (var (app, identity) in WorkloadIdentities)
        {
            if (workloads.Count(workload => workload.AppId == app && workload.Identity == identity) != 1)
                throw new InvalidDataException($"Phase B requires selected workload '{identity}' with app ID '{app}'.");
        }
    }

    internal void Declare(string appId, string configurationKey, string role, string recovery)
    {
        if (role != "state" || recovery != "authoritative-restore" || !_remaining.Remove(new(appId, configurationKey)))
            throw new InvalidDataException($"Phase B has no disposition for this state capability or it is declared more than once: '{appId}/{configurationKey}'.");
    }

    internal void Complete(PlatformDaprBindings dapr)
    {
        if (_remaining.Count != 0)
            throw new InvalidDataException("Phase B is missing declared state bindings: " + string.Join(", ",
                _remaining.Select(binding => binding.AppId + "/" + binding.ConfigurationKey).Order(StringComparer.Ordinal)));

        foreach (Store store in Stores)
        {
            dapr.AddPhaseBStore(store.Name, store.Scopes);
            foreach (Binding binding in store.Bindings)
                dapr.AddPhaseBSetting(WorkloadIdentities[binding.AppId], binding.ConfigurationKey, store.Name);
            dapr.AddPhaseBSetting(WorkloadIdentities[store.ComponentPathAppId], store.ComponentPathKey, ComponentDirectory + store.Name + ".yaml");
        }
        dapr.AddPhaseBSetting(WorkloadIdentities[EventStore], ResiliencyKey, ComponentDirectory + "resiliency.yaml");
        dapr.AddPhaseBSetting(WorkloadIdentities[Tenants], TenantPersistenceKey, "true");
    }

    internal static bool IsStateSetting(string key) => key.Replace("__", ":", StringComparison.Ordinal).Split(':').Any(segment =>
        segment.EndsWith("StateStore", StringComparison.OrdinalIgnoreCase)
        || segment.EndsWith("StateStoreName", StringComparison.OrdinalIgnoreCase)
        || segment.EndsWith("StateStoreComponentPath", StringComparison.OrdinalIgnoreCase)
        || segment.Equals("ResiliencyConfigPath", StringComparison.OrdinalIgnoreCase));

    internal static bool OwnsInput(string module, string key) =>
        Stores.Any(store => (WorkloadIdentities[store.ComponentPathAppId].StartsWith(module + "/", StringComparison.Ordinal) && store.ComponentPathKey == key)
            || store.Bindings.Any(binding => WorkloadIdentities[binding.AppId].StartsWith(module + "/", StringComparison.Ordinal) && binding.ConfigurationKey == key))
        || (module == EventStore && key == ResiliencyKey)
        || (module == Tenants && key == TenantPersistenceKey);

    internal static JsonElement Describe() => JsonSerializer.SerializeToElement(new
    {
        stores = Stores.Select(store => new
        {
            name = store.Name, type = "state.postgresql", version = "v1", actorStateStore = store.ActorStateStore, keyPrefix = "none",
            componentPathAppId = store.ComponentPathAppId, componentPathKey = store.ComponentPathKey, scopes = store.Scopes,
            bindings = store.Bindings.Select(binding => new { appId = binding.AppId, configurationKey = binding.ConfigurationKey }),
        }),
        resiliency = new
        {
            appId = EventStore, configurationKey = ResiliencyKey,
            policies = new
            {
                retries = new { defaultRetry = new { policy = "exponential", maxInterval = "15s", maxRetries = 10 } },
                timeouts = new { daprSidecar = "5s" },
                circuitBreakers = new { defaultBreaker = new { maxRequests = 1, interval = "60s", timeout = "60s", trip = "consecutiveFailures > 5" } },
            },
            targets = Stores.Select(store => new
            {
                store = store.Name, retry = DefaultPolicy.Retry, timeout = DefaultPolicy.Timeout, circuitBreaker = DefaultPolicy.CircuitBreaker,
            }),
        },
    });

    private sealed record Store(string Name, bool ActorStateStore, string ComponentPathAppId, string ComponentPathKey, string[] Scopes, Binding[] Bindings);
    private sealed record Binding(string AppId, string ConfigurationKey);
    private sealed record OutboundPolicy(string Retry, string Timeout, string CircuitBreaker);
}
