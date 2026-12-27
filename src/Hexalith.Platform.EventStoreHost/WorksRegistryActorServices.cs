#if HEXALITH_WORKS_REGISTRY
using System.Globalization;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;

using Hexalith.EventStore.Authentication;
using Hexalith.EventStore.Client.Routing;
using Hexalith.EventStore.Contracts.Effects;
using Hexalith.EventStore.Contracts.Routing;
using Hexalith.EventStore.DomainService;
using Hexalith.EventStore.Server.Commands;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.EventStore.ServiceDefaults.Routing;
using Hexalith.Platform.Works.Runtime;
using Hexalith.Works.Server.Aggregates;

using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;

internal static class WorksRegistryActorServices
{
    private static bool IsRegistryUiDisabled(IConfigurationSection section) =>
        section.Value is null && section.GetChildren().ToArray() is [var enabled]
        && enabled.Key.Equals("Enabled", StringComparison.OrdinalIgnoreCase) && !enabled.GetChildren().Any()
        && bool.TryParse(enabled.Value, out bool value) && !value;

    internal static void Register(WebApplicationBuilder builder, bool enabled)
    {
        IConfiguration configuration = builder.Configuration;
        string? revision = typeof(WorksRegistryActorServices).Assembly
            .GetCustomAttributes<AssemblyMetadataAttribute>().SingleOrDefault(a => a.Key == "WorksRegistryOwnerRevision")?.Value;
        static bool FromRevision(Assembly assembly, string expected) =>
            assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion
                .Split('+').Last().Split('.').Last() == expected;
        if (!enabled || !builder.Environment.IsDevelopment()
            || revision is not { Length: 40 } || !revision.All(char.IsAsciiHexDigitLower)
            || !FromRevision(typeof(RegistryChildCreationEvidenceAdapter).Assembly, revision)
            || !FromRevision(typeof(Hexalith.Works.Contracts.Events.WorkItemCreated).Assembly, revision)
            || configuration["Platform:Works:RegistryOwnerRevision"] != revision
            || string.IsNullOrEmpty(configuration["EventStore:RouteCatalog:DevelopmentBootstrap:CatalogPath"])
            || configuration["Platform:Works:RegistryAuditDirectory"] is not { Length: > 0 } directory
            || !Path.IsPathFullyQualified(directory) || !Directory.Exists(directory)
            || new DirectoryInfo(directory).LinkTarget is not null
            || !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("ASPNETCORE_HOSTINGSTARTUPASSEMBLIES"))
            || !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("DOTNET_STARTUP_HOOKS")))
            throw new InvalidOperationException("DependencyNotAvailable: confirmed Works Registry Development owner, catalog and audit.");

#if HEXALITH_WORKS_REGISTRY_UI
#if HEXALITH_REGISTRY_PACKAGE
        if (!configuration.GetValue<bool>("Platform:Works:RegistryUi:Enabled"))
            throw new InvalidOperationException("DependencyNotAvailable: Registry UI package authority.");
#endif
        if (!IsRegistryUiDisabled(configuration.GetSection("Platform:Works:RegistryUi")))
        {
            // The selected Works executable supplies the adapters. Reject a writer
            // built from different bytes even when its revision string matches.
            string? owner = configuration["EventStore:RouteCatalog:DevelopmentBootstrap:OwnerAssemblies:0"];
            if (owner is null || !Path.IsPathFullyQualified(owner) || Path.GetFileName(owner) != "Hexalith.Works.dll"
                || !File.Exists(owner))
                throw new InvalidOperationException("DependencyNotAvailable: Registry writer.");
            var server = typeof(RegistryChildCreationEvidenceAdapter).Assembly.Location;
            string writer = Path.Combine(Path.GetDirectoryName(owner)!, "Hexalith.Works.Server.dll");
            if (!File.Exists(writer) || !File.ReadAllBytes(writer).AsSpan().SequenceEqual(File.ReadAllBytes(server)))
                throw new InvalidOperationException("DependencyNotAvailable: Registry writer binding.");
            WorksRegistryUiGateway.Register(builder.Services, configuration);
        }
#else
        if (configuration.GetSection("Platform:Works:RegistryUi").Exists()
            && !IsRegistryUiDisabled(configuration.GetSection("Platform:Works:RegistryUi")))
            throw new InvalidOperationException("DependencyNotAvailable: Registry UI owner bindings.");
#endif

        // AddEventStore installs JWT delegation. Keep the SDK gateway's declared intent registry
        // and the actor's receipt-first fence unchanged.
        builder.Services.AddEventStoreTrustedEffectRetention();
        builder.Services.AddSingleton<ITrustedEffectSourceFloorProvider, ActorTrustedEffectSourceFloorProvider>();
        builder.Services.AddSingleton<ITrustedEffectJointRetentionPolicy, ActorTrustedEffectJointRetentionPolicy>();
        builder.Services.AddSingleton<ITrustedEffectAuditSink>(new DevelopmentAudit(directory));
        builder.Services.AddSingleton<IRegistryChildCreationEvidenceAdapter, RegistryChildCreationEvidenceAdapter>();

        if (configuration["Platform:Works:DelegationDirectory"] is { } workspace)
        {
            if (workspace != directory || configuration["Platform:Works:SyntheticTenantId"] is not { Length: > 0 } tenant
                || !WorksWorkTreePolicy.IsValidTenantId(tenant)
                || builder.Services.Single(d => d.ServiceType == typeof(ITrustedEffectDelegationVerifier))
                    .ImplementationType != typeof(JwtTrustedEffectDelegationVerifier))
                throw new InvalidOperationException("DependencyNotAvailable: Works delegation authority.");
            string pipe = WorksDelegationChannel.Name(directory);
            builder.Services.AddSingleton(_ => new WorksDelegationAuthority());
            // Only the SDK delegation verifier consumes this key. Do not change any shared bearer options.
            builder.Services.Replace(ServiceDescriptor.Singleton<ITrustedEffectDelegationVerifier>(provider =>
                new WorksDelegationVerifier(provider.GetRequiredService<WorksDelegationAuthority>(), tenant)));
            builder.Services.AddScoped<WorksDelegationSource>();
            builder.Services.AddHostedService(provider => new WorksDelegationService(pipe, tenant,
                provider.GetRequiredService<IServiceScopeFactory>(),
                provider.GetRequiredService<WorksDelegationAuthority>(),
                provider.GetRequiredService<IOptionsMonitor<JwtBearerOptions>>(),
                provider.GetRequiredService<IOptionsMonitor<WorkloadAuthenticationOptions>>()));
            if (configuration["Platform:Works:StoppedFleetOwner"] is { Length: > 0 } stoppedFleetOwner)
            {
                if (configuration.GetValue<bool>("Platform:Works:RegistryUi:Enabled")
                    || !Path.IsPathFullyQualified(stoppedFleetOwner) || !File.Exists(stoppedFleetOwner)
                    || new FileInfo(stoppedFleetOwner).LinkTarget is not null)
                    throw new InvalidOperationException("DependencyNotAvailable: Works stopped-fleet quiescence authority.");
                builder.Services.AddSingleton<StoppedFleetVerifier>();
                builder.Services.AddSingleton<IRouteCatalogQuiescenceVerifier>(provider => provider.GetRequiredService<StoppedFleetVerifier>());
                builder.Services.AddHostedService<StoppedFleetMaintenanceService>();
            }
        }
    }

    internal static void Verify(IServiceProvider services)
    {
        using IServiceScope scope = services.CreateScope();
        IServiceProvider provider = scope.ServiceProvider;
        if (provider.GetServices<IRegistryChildCreationEvidenceAdapter>().ToArray() is not [RegistryChildCreationEvidenceAdapter])
            throw new InvalidOperationException("DependencyNotAvailable: Works Registry requires exactly one owner evidence adapter.");
        if (provider.GetServices<ITrustedEffectSourceFloorProvider>().Single() is not ActorTrustedEffectSourceFloorProvider
            || provider.GetServices<ITrustedEffectJointRetentionPolicy>().Single() is not ActorTrustedEffectJointRetentionPolicy
            || provider.GetServices<ITrustedEffectRetentionGate>().Single() is not TrustedEffectRetentionGate
            || provider.GetServices<ITrustedEffectAuditSink>().Single() is not DevelopmentAudit
            || provider.GetServices<ITrustedEffectCommandAuthority>().Single() is not ConfiguredTrustedEffectCommandAuthority
            || !provider.GetRequiredService<IOptions<TrustedEffectAuthorityOptions>>().Value.Rules.SequenceEqual(
                WorksTrustedEffectPolicy.Rules.Select(rule =>
                    new TrustedEffectAuthorityRule(rule.Workload, rule.Purpose, rule.TargetDomain, rule.CommandType))))
            throw new InvalidOperationException("Works Registry actor host policy differs from the composed policy.");
        if (provider.GetServices<IIdempotencyIntentAdapterRegistry>().Single() is not IdempotencyIntentAdapterRegistry
            || provider.GetServices<ITrustedEffectAdmissionPolicy>().Single() is not TrustedEffectAdmissionPolicy)
            throw new InvalidOperationException("DependencyNotAvailable: Works Registry SDK admission.");
        _ = provider.GetRequiredService<TrustedRegistryCreationPolicy>();

        // A registered intent registry can be empty. Require the actual run's compiled Works
        // adapters and the matching SDK catalog entries before accepting any actor callbacks.
        IConfiguration configuration = provider.GetRequiredService<IConfiguration>();
        IConfigurationSection bootstrap = configuration.GetSection("EventStore:RouteCatalog:DevelopmentBootstrap");
        string? owner = bootstrap["OwnerAssemblies:0"];
        if (string.IsNullOrEmpty(bootstrap["Directory"]) || string.IsNullOrEmpty(bootstrap["RootDigest"])
            || bootstrap["HostId"] != "eventstore" || bootstrap["CoordinatorHostId"] != "eventstore"
            || bootstrap["BindingVersion"] != "2" || bootstrap["AdapterAssemblies:0"] != owner
            || Path.GetFileName(owner) != "Hexalith.Works.dll"
            || bootstrap.GetSection("OwnerAssemblies").GetChildren().Count() != 1
            || bootstrap.GetSection("AdapterAssemblies").GetChildren().Count() != 1)
            throw new InvalidOperationException("DependencyNotAvailable: Works Registry run-scoped catalog.");
        var catalog = RouteCatalogCodec.Decode(File.ReadAllBytes(bootstrap["CatalogPath"]!), bootstrap["RootDigest"]);
        IIdempotencyIntentAdapter[] adapters = [.. provider.GetServices<IIdempotencyIntentAdapter>()];
        if (catalog.Profile != "Development" || adapters.Length != catalog.Idempotency.Count
            || adapters.Select(adapter => adapter.CommandType).Distinct(StringComparer.Ordinal).Count() != adapters.Length
            || adapters.Any(adapter => adapter is not IDeclaredIdempotencyIntentAdapter declared
                || !catalog.Idempotency.Any(entry => entry.Domain == declared.Declaration.Route.Domain
                    && entry.CommandType == adapter.CommandType && entry.AdapterId == adapter.AdapterId
                    && entry.OperationId == adapter.OperationId && entry.PolicyVersion == declared.Declaration.PolicyVersion
                    && entry.RouteId == declared.Declaration.Route.RouteId
                    && entry.ContentDigest == ExpectedIdempotencyEntry(declared.Declaration, catalog.Generation, configuration).ContentDigest
                    && catalog.Declarations.Any(route => route.RouteId == entry.RouteId
                        && RouteCatalogCodec.ComputeDeclarationDigest(route) ==
                            RouteCatalogCodec.ComputeDeclarationDigest(declared.Declaration.Route)))))
            throw new InvalidOperationException("DependencyNotAvailable: Works Registry declared adapters differ from catalog.");
        foreach (var (domain, command) in WorksTrustedEffectPolicy.RegistryIntents)
        {
            if (catalog.Idempotency.Count(entry => entry.Domain == domain && entry.CommandType == command) != 1)
                throw new InvalidOperationException($"DependencyNotAvailable: Works live intent {domain}/{command}.");
        }

        bool delegated = configuration["Platform:Works:DelegationDirectory"] is { Length: > 0 };
        if (delegated)
        {
            WorksDelegationSource.RequireOwner();
            if (provider.GetServices<ITrustedEffectDelegationVerifier>().ToArray() is not [WorksDelegationVerifier]
                || provider.GetServices<WorksDelegationAuthority>().Count() != 1
                || provider.GetServices<IHostedService>().OfType<WorksDelegationService>().Count() != 1)
                throw new InvalidOperationException("DependencyNotAvailable: Works delegation authority.");
            // The writer supplies the catalog. Require its exact server and contracts in
            // this process, even when both builds advertise the same source revision.
            static string Hash(string path) => Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(path)));
            if (owner is null || !Path.IsPathFullyQualified(owner))
                throw new InvalidOperationException("DependencyNotAvailable: Works Registry writer binding.");
            var assemblies = new Dictionary<string, string>(StringComparer.Ordinal)
            {
                ["Hexalith.Works"] = Hash(owner),
                ["Hexalith.EventStore.Server"] = Hash(typeof(TrustedRegistryCreationPolicy).Assembly.Location),
            };
            foreach (var assembly in new[] { typeof(RegistryChildCreationEvidenceAdapter).Assembly,
                typeof(Hexalith.Works.Contracts.Events.WorkItemCreated).Assembly })
            {
                string name = assembly.GetName().Name!;
                string writerCopy = Path.Combine(Path.GetDirectoryName(owner)!, name + ".dll");
                string loaded = Hash(assembly.Location);
                if (!File.Exists(writerCopy) || Hash(writerCopy) != loaded)
                    throw new InvalidOperationException("DependencyNotAvailable: Works Registry writer binding.");
                assemblies.Add(name, loaded);
            }
            WorksRegistryObservation.Record("eventstore", configuration["Platform:Works:DelegationDirectory"]!,
                configuration["Platform:Works:SyntheticTenantId"]!, configuration, assemblies);
        }
        else if (provider.GetServices<ITrustedEffectDelegationVerifier>().Single() is not JwtTrustedEffectDelegationVerifier)
            throw new InvalidOperationException("DependencyNotAvailable: Works Registry SDK admission.");
    }

    private static IdempotencyCatalogEntry ExpectedIdempotencyEntry(
        CommandIntentDeclaration declaration,
        long generation,
        IConfiguration configuration)
    {
        IdempotencyCatalogEntry entry = DevelopmentIdempotencyBindings.Bind(declaration, generation);
        IConfigurationSection admission = configuration.GetSection("EventStore:IdempotencyAdmission");
        string? active = admission["ActiveDigestKeyVersion"];
        string? secretStore = admission["DigestKeySecretStoreName"];
        string? secretName = admission["DigestKeySecretName"];
        string? secretGeneration = admission["DigestKeySecretGeneration"];
        string[] keys = [.. admission.GetSection("DigestKeys").GetChildren()
            .Where(child => !string.IsNullOrEmpty(child.Value))
            .Select(child => child.Key)
            .Order(StringComparer.Ordinal)];
        if (active is null && secretStore is null && secretName is null && secretGeneration is null && keys.Length == 0)
            return entry;
        if (string.IsNullOrEmpty(active) || string.IsNullOrEmpty(secretStore)
            || string.IsNullOrEmpty(secretName) || string.IsNullOrEmpty(secretGeneration)
            || keys.Length == 0 || !keys.Contains(active, StringComparer.Ordinal))
            throw new InvalidOperationException("DependencyNotAvailable: Works Registry declared adapters differ from catalog.");
        entry = entry with
        {
            ActiveDigestKeyGeneration = active,
            ReaderDigestKeyGenerations = keys,
            SecretStore = secretStore,
            LogicalSecretName = secretName,
            SecretMapGeneration = secretGeneration,
            KeyMap = [.. keys.Select(version => new DigestKeyMapReference(version, version))],
        };
        return entry with { ContentDigest = RouteCatalogCodec.ComputeIdempotencyEntryDigest(entry) };
    }

    // One exclusive append per audit entry, flushed before admission can mutate actor state.
    // The preview owns and cleans this private directory after the entire fleet stops.
    private sealed class DevelopmentAudit(string directory) : ITrustedEffectAuditSink
    {
        private readonly object _gate = new();

        public Task AppendAsync(TrustedEffectAuditRecord record, CancellationToken cancellationToken = default)
        {
            lock (_gate)
            {
                cancellationToken.ThrowIfCancellationRequested();
                using var stream = new FileStream(Path.Combine(directory, "trusted-effects.jsonl"),
                    FileMode.Append, FileAccess.Write, FileShare.Read);
                // Denied ingress has no established origin. Never persist caller-supplied strings.
                JsonSerializer.Serialize(stream, record.Tenant is null
                    ? record with { Workload = null, Purpose = null }
                    : record);
                stream.WriteByte((byte)'\n');
                stream.Flush(flushToDisk: true);
            }
            return Task.CompletedTask;
        }
    }

    private sealed record StoppedFleetOwner(string OwnerId, string Backend, string SigningKey, string ProfilePath);
    private sealed record StoppedFleetProcess(int Pid, ulong Started, int Parent, int Group, int Session, string State);
    private sealed record StoppedFleetScope(string Boot, string PidNamespace, string Root, long Epoch, string Binding,
        string[] Hosts, StoppedFleetProcess[] Processes, int[] Groups);
    private sealed record StoppedFleetDocument(string Retirement, string Owner, StoppedFleetScope Scope,
        RouteCatalogDispatchFence[] Fences, string BackendDigest, string Signature);

    private sealed class StoppedFleetVerifier(IConfiguration configuration, IRouteCatalogStateStore store) : IRouteCatalogQuiescenceVerifier
    {
        private const int MaximumBytes = 8 * 1024 * 1024;
        internal const string ProofName = "stopped-fleet.json";

        internal static void RequirePrivateDirectory(string directory)
        {
            if (!Path.IsPathFullyQualified(directory))
                throw new RouteCatalogUnavailableException("Stopped-fleet proof directory must be absolute.");
            var info = new DirectoryInfo(directory);
            if (!info.Exists || !OperatingSystem.IsWindows() && (File.GetUnixFileMode(directory) & (UnixFileMode.GroupRead | UnixFileMode.GroupWrite
                | UnixFileMode.GroupExecute | UnixFileMode.OtherRead | UnixFileMode.OtherWrite | UnixFileMode.OtherExecute)) != 0)
                throw new RouteCatalogUnavailableException("Stopped-fleet proof directory must be owner-private.");
            for (DirectoryInfo? parent = info; parent is not null; parent = parent.Parent)
                if (parent.LinkTarget is not null || (parent.Attributes & FileAttributes.ReparsePoint) != 0)
                    throw new RouteCatalogUnavailableException("Stopped-fleet proof path cannot traverse a link.");
        }

        private static async Task<byte[]> ReadPrivateAsync(string path, CancellationToken token)
        {
            var file = new FileInfo(path);
            if (!file.Exists || file.LinkTarget is not null || (file.Attributes & FileAttributes.ReparsePoint) != 0 || file.Length > MaximumBytes
                || !OperatingSystem.IsWindows() && (File.GetUnixFileMode(path) & (UnixFileMode.GroupRead | UnixFileMode.GroupWrite
                    | UnixFileMode.GroupExecute | UnixFileMode.OtherRead | UnixFileMode.OtherWrite | UnixFileMode.OtherExecute)) != 0)
                throw new RouteCatalogUnavailableException("Stopped-fleet proof file is not a bounded owner-private regular file.");
            return await File.ReadAllBytesAsync(path, token).ConfigureAwait(false);
        }

        private static Dictionary<int, StoppedFleetProcess> ReadProcesses()
        {
            if (!OperatingSystem.IsLinux())
                throw new RouteCatalogUnavailableException("Stopped-fleet verification requires a Linux PID namespace.");
            var result = new Dictionary<int, StoppedFleetProcess>();
            foreach (string entry in Directory.EnumerateDirectories("/proc"))
            {
                if (!int.TryParse(Path.GetFileName(entry), NumberStyles.None, CultureInfo.InvariantCulture, out int pid)) continue;
                try
                {
                    string stat = File.ReadAllText(Path.Combine(entry, "stat"));
                    string[] fields = stat[(stat.LastIndexOf(')') + 2)..].Split(' ', StringSplitOptions.RemoveEmptyEntries);
                    result[pid] = new(pid, ulong.Parse(fields[19], CultureInfo.InvariantCulture), int.Parse(fields[1], CultureInfo.InvariantCulture),
                        int.Parse(fields[2], CultureInfo.InvariantCulture), int.Parse(fields[3], CultureInfo.InvariantCulture), fields[0]);
                }
                catch (IOException)
                {
                    if (Directory.Exists(entry))
                        throw new RouteCatalogUnavailableException("A live process could not be independently inspected.");
                }
                catch (UnauthorizedAccessException)
                {
                    throw new RouteCatalogUnavailableException("The Linux process namespace cannot be independently inspected.");
                }
            }
            return result;
        }

        private static string Sign(StoppedFleetOwner owner, StoppedFleetDocument document)
            => Convert.ToHexStringLower(HMACSHA256.HashData(Convert.FromBase64String(owner.SigningKey),
                JsonSerializer.SerializeToUtf8Bytes(document with { Signature = "" })));

        private static RouteCatalogDispatchFence? MatchSignedFence(StoppedFleetDocument document, RouteCatalogDispatchFence fence)
        {
            if (document.Fences.Contains(fence)) return fence;
            if (fence.SharedAdmissionSealed == true)
            {
                var unsealed = fence with { SharedAdmissionSealed = false };
                if (document.Fences.Contains(unsealed)) return unsealed;
            }
            return null;
        }

        internal static string FenceProof(StoppedFleetOwner owner, StoppedFleetDocument document, RouteCatalogDispatchFence fence)
        {
            var original = MatchSignedFence(document, fence)
                ?? throw new RouteCatalogUnavailableException("The fence is not in the stopped owner's original roster.");
            return Convert.ToHexStringLower(HMACSHA256.HashData(Convert.FromBase64String(owner.SigningKey),
                JsonSerializer.SerializeToUtf8Bytes(new { document.Retirement, document.Signature, Fence = original })));
        }

        internal async Task<(StoppedFleetOwner Owner, StoppedFleetDocument Document, RouteCatalogActivationState State)> ReadAsync(CancellationToken token)
        {
            string ownerPath = configuration["Platform:Works:StoppedFleetOwner"]
                ?? throw new RouteCatalogUnavailableException("Missing stopped-fleet owner path.");
            string ownerDirectory = Path.GetDirectoryName(ownerPath)!;
            RequirePrivateDirectory(ownerDirectory);
            var owner = JsonSerializer.Deserialize<StoppedFleetOwner>(await ReadPrivateAsync(ownerPath, token).ConfigureAwait(false))
                ?? throw new RouteCatalogUnavailableException("Invalid stopped-fleet owner binding.");
            if (!Guid.TryParseExact(owner.OwnerId, "N", out _) || Convert.FromBase64String(owner.SigningKey).Length != 32
                || !Path.IsPathFullyQualified(owner.ProfilePath) || Path.GetDirectoryName(owner.ProfilePath) != ownerDirectory)
                throw new RouteCatalogUnavailableException("Invalid stopped-fleet owner metadata.");
            var document = JsonSerializer.Deserialize<StoppedFleetDocument>(
                await ReadPrivateAsync(Path.Combine(ownerDirectory, ProofName), token).ConfigureAwait(false))
                ?? throw new RouteCatalogUnavailableException("Invalid stopped-fleet proof document.");
            var state = (await store.ReadAsync(token).ConfigureAwait(false)).State;
            var scope = document.Scope;
            if (!Guid.TryParseExact(document.Retirement, "N", out _) || document.Owner != owner.OwnerId
                || document.Signature.Length != 64 || !CryptographicOperations.FixedTimeEquals(
                    Convert.FromHexString(document.Signature), Convert.FromHexString(Sign(owner, document)))
                || state.Committed?.RootDigest != scope.Root || state.Epoch != scope.Epoch
                || RouteCatalogActivationBinding.ComputeDigest(state.Committed) != scope.Binding
                || !state.Committed.RequiredHosts.Select(host => host.HostId).Order(StringComparer.Ordinal).SequenceEqual(scope.Hosts, StringComparer.Ordinal)
                || document.Fences.Select(fence => fence.LeaseId).Distinct(StringComparer.Ordinal).Count() != document.Fences.Length
                || document.Fences.Any(fence => fence.RootDigest != scope.Root || fence.Epoch != scope.Epoch || !scope.Hosts.Contains(fence.HostId, StringComparer.Ordinal))
                || state.Leases.Select(fence => fence.LeaseId).Distinct(StringComparer.Ordinal).Count() != state.Leases.Count
                || state.Leases.Any(fence => MatchSignedFence(document, fence) is null))
                throw new RouteCatalogUnavailableException("The stopped-fleet proof does not bind this exact retained authority and fence subset.");

            string boot = File.ReadAllText("/proc/sys/kernel/random/boot_id").Trim();
            string pidNamespace = new FileInfo("/proc/self/ns/pid").LinkTarget
                ?? throw new RouteCatalogUnavailableException("Cannot inspect current PID namespace.");
            var current = ReadProcesses();
            if (scope.Boot != boot || scope.PidNamespace != pidNamespace || scope.Processes.Length == 0 || scope.Groups.Length == 0
                || scope.Processes.Any(old => current.TryGetValue(old.Pid, out var process) && process.Started == old.Started && process.State is not ("Z" or "X"))
                || current.Values.Any(process => (scope.Groups.Contains(process.Group) || scope.Processes.Any(old => old.Session == process.Session)) && process.State is not ("Z" or "X")))
                throw new RouteCatalogUnavailableException("Actual same-namespace old runtime and sidecar process groups are not quiescent.");

            using var profileDoc = JsonDocument.Parse(await ReadPrivateAsync(owner.ProfilePath, token).ConfigureAwait(false));
            JsonElement catalogSection = profileDoc.RootElement.GetProperty("Catalog");
            string? component = catalogSection.GetProperty("AuthorityComponentName").GetString();
            string? stateKey = catalogSection.GetProperty("AuthorityStateKey").GetString();
            if (store.Coordinates is not { } coordinates || coordinates.StateStore != component || coordinates.StateKey != stateKey)
                throw new RouteCatalogUnavailableException("The verifier is not attached to the retained owner's actual authority cell.");

            string bootstrapDir = configuration["EventStore:RouteCatalog:DevelopmentBootstrap:Directory"]!;
            RequirePrivateDirectory(bootstrapDir);
            byte[] actualBackend = await ReadPrivateAsync(Path.Combine(bootstrapDir, "authority.backend.json"), token).ConfigureAwait(false);
            if (Convert.ToHexStringLower(SHA256.HashData(actualBackend)) != document.BackendDigest)
                throw new RouteCatalogUnavailableException("The successor's actual authority backend differs from the stopped owner.");
            return (owner, document, state);
        }

        public async Task VerifyAsync(RouteCatalogQuiescenceRequest request, RouteCatalogDispatchFence fence, CancellationToken cancellationToken)
        {
            var verified = await ReadAsync(cancellationToken).ConfigureAwait(false);
            string expected = FenceProof(verified.Owner, verified.Document, fence);
            if (request.LeaseId != fence.LeaseId || request.RootDigest != fence.RootDigest || request.Epoch != fence.Epoch
                || request.Proof.Length != 64 || !CryptographicOperations.FixedTimeEquals(Convert.FromHexString(expected), Convert.FromHexString(request.Proof)))
                throw new RouteCatalogUnavailableException("The owner proof is not for this exact retained dispatch fence.");
        }
    }

    private sealed class StoppedFleetMaintenanceService(IConfiguration configuration, IRouteCatalogStateStore store,
        IRouteCatalogAuthority authority, IOptions<RouteCatalogHostOptions> options, StoppedFleetVerifier verifier) : BackgroundService
    {
        protected override async Task ExecuteAsync(CancellationToken stoppingToken)
        {
            string? ownerPath = configuration["Platform:Works:StoppedFleetOwner"];
            if (string.IsNullOrEmpty(ownerPath)) return;
            string proofPath = Path.Combine(Path.GetDirectoryName(ownerPath)!, StoppedFleetVerifier.ProofName);
            if (!File.Exists(proofPath)) return;
            while (true)
            {
                stoppingToken.ThrowIfCancellationRequested();
                if (options.Value.Identity is not null)
                {
                    try
                    {
                        var state = (await store.ReadAsync(stoppingToken).ConfigureAwait(false)).State;
                        if (state.Leases.Count == 0) return;
                        if (state.Pending is not null)
                        {
                            var verified = await verifier.ReadAsync(stoppingToken).ConfigureAwait(false);
                            foreach (var fence in verified.State.Leases)
                                await authority.ReconcileAsync(new RouteCatalogQuiescenceRequest(fence.LeaseId, fence.RootDigest, fence.Epoch,
                                    StoppedFleetVerifier.FenceProof(verified.Owner, verified.Document, fence)), stoppingToken).ConfigureAwait(false);
                            return;
                        }
                    }
                    catch (RouteCatalogUnavailableException exception) when (exception.Category == RouteCatalogRefusalReason.Backend) { }
                }
                await Task.Delay(50, stoppingToken).ConfigureAwait(false);
            }
        }
    }
}
#endif
