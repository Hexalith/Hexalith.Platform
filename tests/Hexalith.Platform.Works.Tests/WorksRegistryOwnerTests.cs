namespace Hexalith.Platform.Works.Tests;

using System.Security.Cryptography;
using System.Text.Json;

using Hexalith.Builds.Tooling.Runtime;
using Hexalith.EventStore.Client.Routing;
using Hexalith.EventStore.Contracts.Routing;
using Hexalith.EventStore.Contracts.Effects;
using Hexalith.Platform.Composition;
using Hexalith.Platform.Works.Runtime;
using Hexalith.Works.Routing;
using Hexalith.EventStore.Contracts.Projections;
using Hexalith.EventStore.Contracts.Serialization;
using Hexalith.EventStore.Server.Commands;
using Hexalith.Works.Contracts.Commands;
using Hexalith.Works.Contracts.Events;
using Hexalith.Works.Contracts.State;
using Hexalith.Works.Contracts.ValueObjects;
using Hexalith.Works.Server.Aggregates;

using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.DependencyInjection;

using Shouldly;

/// <summary>Component checks against isolated Works binaries and their exact serialized examples.</summary>
public sealed class WorksRegistryOwnerTests
{
    [Fact]
    public void OnlyTheRequestedParentInTheOriginalTenantCanAdmit()
    {
        ChildRequested source = Read<ChildRequested>();
        var command = new AdmitChild(source.RequestId, source.Request);
        WorkItemState intended = Parent(source.Request.TenantId, source.Request.Parent);
        WorkItemState other = Parent(source.Request.TenantId, new WorkItemId("work-other"));
        WorkItemState foreign = Parent(new TenantId("tenant-other"), source.Request.Parent);

        foreach (WorkItemState wrong in new[] { other, foreign })
        {
            long before = wrong.Sequence;
            Should.Throw<InvalidOperationException>(() => WorkItemAggregate.Admit(command, wrong));
            wrong.Sequence.ShouldBe(before);
            wrong.Admissions.ShouldBeEmpty();
        }

        ChildAdmitted admitted = WorkItemAggregate.Admit(command, intended).Events.Single().ShouldBeOfType<ChildAdmitted>();
        admitted.Admission.ShouldBe(Read<ChildAdmitted>().Admission);
        intended.Apply(admitted);
        intended.Sequence.ShouldBe(5);
        WorkItemAggregate.Admit(command, intended).Events.ShouldBeEmpty();
        intended.Admissions.Count.ShouldBe(1);
    }

    [Fact]
    public async Task ActorRegistrationReadsOwnerBytesAndRequiresCurrentCreating()
    {
        string directory = Directory.CreateTempSubdirectory("registry-owner-").FullName;
        try
        {
            var builder = WebApplication.CreateBuilder(new WebApplicationOptions { EnvironmentName = "Development" });
            string revision = Environment.GetEnvironmentVariable("WorksRegistryOwnerRevision").ShouldNotBeNull();
            builder.Configuration["Platform:Works:RegistryAuditDirectory"] = directory;
            builder.Configuration["Platform:Works:RegistryOwnerRevision"] = revision;
            Should.Throw<InvalidOperationException>(() => WorksRegistryActorServices.Register(builder, true));
            builder.Configuration["EventStore:RouteCatalog:DevelopmentBootstrap:CatalogPath"] = Path.Combine(directory, "catalog");
            WorksRegistryActorServices.Register(builder, true);
            await using ServiceProvider services = builder.Services.BuildServiceProvider();
            var reader = services.GetServices<IRegistryChildCreationEvidenceAdapter>().Single()
                .ShouldBeOfType<RegistryChildCreationEvidenceAdapter>();
            builder.Services.Single(d => d.ServiceType == typeof(ITrustedEffectSourceFloorProvider))
                .ImplementationType.ShouldBe(typeof(ActorTrustedEffectSourceFloorProvider));
            builder.Services.Single(d => d.ServiceType == typeof(ITrustedEffectJointRetentionPolicy))
                .ImplementationType.ShouldBe(typeof(ActorTrustedEffectJointRetentionPolicy));
            var audit = new TrustedEffectAuditRecord("submission", "tenant-alpha", null, "works", "works.registry-admit", "attempted");
            await services.GetServices<ITrustedEffectAuditSink>().Single().AppendAsync(audit, TestContext.Current.CancellationToken);
            JsonSerializer.Deserialize<TrustedEffectAuditRecord>(File.ReadAllLines(Path.Combine(directory, "trusted-effects.jsonl")).Single())
                .ShouldBe(audit);

            ProjectionEventDto[] facts = [.. new[] { "ChildRequested", "EdgeReserved", "ChildCreateAuthorized", "EdgeAttached" }
                .Select((name, index) => new ProjectionEventDto(name, Bytes(name), "json", index + 1, DateTimeOffset.UnixEpoch, "correlation"))];
            byte[] payload = Bytes("CreateWorkItem", "WorkTreeGolden");
            var creation = reader.ReadCommand(payload).ShouldNotBeNull();
            creation.ShouldBe(new RegistryChildCreation("tenant-alpha", "work-001", "child-001", "reservation-1", 1,
                Read<ChildAdmitted>().Admission.Digest));
            reader.ReadAuthorization(facts[2]).ShouldBe(creation);
            reader.FoldCreating(facts[..2], creation.Child).ShouldBeNull();
            reader.FoldCreating(facts[..3], creation.Child).ShouldBe((creation, 3L));
            reader.FoldCreating(facts, creation.Child).ShouldBeNull();
            Should.Throw<InvalidOperationException>(() => reader.FoldCreating([facts[0], facts[2]], creation.Child));
            var command = JsonSerializer.Deserialize<CreateWorkItem>(payload, EventStorePayloadSerialization.Options)!;
            var created = WorkItemAggregate.CreateAuthorized(command, null).Events.Single().ShouldBeOfType<WorkItemCreated>();
            JsonSerializer.SerializeToUtf8Bytes(created)
                .ShouldBe(Bytes("WorkItemCreated", "WorkTreeGolden"));
        }
        finally { Directory.Delete(directory, recursive: true); }
    }

    internal static WorkItemState Parent(TenantId tenant, WorkItemId parent)
    {
        var state = new WorkItemState();
        state.Apply(Read<WorkItemCreated>() with { TenantId = tenant, WorkItemId = parent, AggregateId = parent.Value });
        state.Apply(Read<WorkItemAssigned>() with { TenantId = tenant, WorkItemId = parent, AggregateId = parent.Value });
        state.Apply(Read<WorkItemQueued>() with { TenantId = tenant, WorkItemId = parent, AggregateId = parent.Value });
        state.Apply(Read<WorkItemClaimed>() with { TenantId = tenant, WorkItemId = parent, AggregateId = parent.Value });
        return state;
    }

    internal static T Read<T>() => JsonSerializer.Deserialize<T>(Bytes(typeof(T).Name), EventStorePayloadSerialization.Options)!;

    internal static byte[] Bytes(string name, string folder = "EventPersisterGolden")
        => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, folder, name + ".v1.json"));
}

/// <summary>Executes the actual actor host, stopping at its startup checks before Dapr activation.</summary>
public sealed class WorksRegistryActorHostTests
{
    private const string BootstrapPrefix = "EventStore__RouteCatalog__DevelopmentBootstrap__";

    /// <summary>Builds a run-scoped catalog and receipt, optionally excluding one route for a refusal check.</summary>
    internal static (Dictionary<string, string> Environment, RouteCatalogEnvelope Catalog, string Root, string Instance)
        PrepareCatalog(string directory, string revision, string? excludedRouteId = null)
    {
        var routes = WorksCatalogDeclarations.Routes.Where(route => route.RouteId != excludedRouteId).ToArray();
        var catalog = VersionedRouteCatalogBuilder.Build(new(1, "Development",
            routes, [.. WorksCatalogDeclarations.Operations.Where(operation => operation.RouteId != excludedRouteId)],
            [.. routes.Select(route => new RouteCompositionBinding(
                route.RouteId, "works", WorksCatalogDeclarations.ReceiverMethods[route.RouteId], "v1", false, "*"))],
            [.. WorksCatalogDeclarations.Commands.Where(command => command.Route.RouteId != excludedRouteId)
                .Select(command => DevelopmentIdempotencyBindings.Bind(command, 1))]));
        string root = RouteCatalogCodec.ComputeRootDigest(catalog);
        string instance = Guid.NewGuid().ToString("N");
        string path = Path.Combine(directory, "catalog.json");
        File.WriteAllBytes(path, RouteCatalogCodec.Encode(catalog));
        File.WriteAllBytes(Path.Combine(directory, "receipt.json"),
            JsonSerializer.SerializeToUtf8Bytes(new { instanceId = instance, rootDigest = root, bindingVersion = 2 }));
        var environment = WorksTrustedEffectPolicy.ToEventStoreEnvironmentVariables().ToDictionary(pair => pair.Key, pair => pair.Value);
        environment["DOTNET_ENVIRONMENT"] = "Development";
        environment["Platform__Works__RegistryAdmission"] = "true";
        environment["Platform__Works__RegistryAuditDirectory"] = directory;
        environment["Platform__Works__RegistryOwnerRevision"] = revision;
        environment["EventStore__DomainService__AppId"] = "eventstore";
        environment[BootstrapPrefix + "HostId"] = "eventstore";
        environment[BootstrapPrefix + "CoordinatorHostId"] = "eventstore";
        environment[BootstrapPrefix + "RequiredHostIds__0"] = "eventstore";
        environment[BootstrapPrefix + "RequiredHostIds__1"] = "works";
        environment[BootstrapPrefix + "Directory"] = directory;
        environment[BootstrapPrefix + "CatalogPath"] = path;
        environment[BootstrapPrefix + "InstanceId"] = instance;
        environment[BootstrapPrefix + "AttemptId"] = instance;
        environment[BootstrapPrefix + "BindingVersion"] = "2";
        environment[BootstrapPrefix + "RootDigest"] = root;
        environment[BootstrapPrefix + "OwnerAssemblies__0"] = typeof(WorksCatalogDeclarations).Assembly.Location;
        environment[BootstrapPrefix + "AdapterAssemblies__0"] = typeof(WorksCatalogDeclarations).Assembly.Location;
        return (environment, catalog, root, instance);
    }

    [Fact]
    public async Task ActorHostValidatesRunScopedOwnerIntentsBeforeServing()
    {
        string platform = Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_ROOT").ShouldNotBeNull();
        string revision = Environment.GetEnvironmentVariable("WorksRegistryOwnerRevision").ShouldNotBeNull();
        string owner = Environment.GetEnvironmentVariable("WorksRegistryOwnerRoot").ShouldNotBeNull();
        string prepared = Environment.GetEnvironmentVariable("WorksRegistryOwnerBin").ShouldNotBeNull();
        string directory = Directory.CreateTempSubdirectory("registry-host-").FullName;
        try
        {
            string bindings = PlatformEventStoreExtensionBindings.WriteWorksRegistry(directory, platform, owner, revision, prepared);
            string artifacts = Path.Combine(directory, "actor");
            var build = CompositionProcess.CreateStartInfo("dotnet",
                ["build", PlatformEventStoreExtensionBindings.HostProject, "-c", "Release", "--artifacts-path", artifacts,
                    "-p:PlatformEventStoreExtensionBindings=" + bindings, "--disable-build-servers", "-m:2"],
                platform, new Dictionary<string, string>
                {
                    ["CI"] = "true",
                    ["HexalithBuildsPublishedToolRoot"] = Environment.GetEnvironmentVariable("HexalithBuildsPublishedToolRoot").ShouldNotBeNull(),
                    ["HexalithBuildsRoot"] = Path.Combine(platform, "references", "Hexalith.Builds"),
                    ["DOTNET_PROCESSOR_COUNT"] = "4",
                });
            var result = await CompositionProcess.RunAsync(build, TimeSpan.FromMinutes(5), TestContext.Current.CancellationToken);
            result.ExitCode.ShouldBe(0, result.Output + result.ErrorOutput);
            string actor = Path.Combine(artifacts, "bin", "Hexalith.Platform.EventStoreHost", "release",
                "Hexalith.Platform.EventStoreHost.dll");

            static string Hash(string file) => Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(file)));
            string server = Path.Combine(Path.GetDirectoryName(actor)!, "Hexalith.Works.Server.dll");
            Hash(server).ShouldBe(Hash(Path.Combine(prepared, "Hexalith.Works.Server.dll")));
            Hash(typeof(WorksCatalogDeclarations).Assembly.Location).ShouldBe(Hash(Path.Combine(prepared, "Hexalith.Works.dll")));

            WorksPreviewModel.RequireRegistryDeclarations(typeof(WorksCatalogDeclarations).Assembly);
            var (environment, catalog, root, instance) = PrepareCatalog(directory, revision);
            catalog.Idempotency.Count.ShouldBe(21);
            var registryIntents = WorksTrustedEffectPolicy.RegistryIntents.Select(intent =>
            {
                var entry = catalog.Idempotency.Single(item => item.Domain == intent.Domain && item.CommandType == intent.Command);
                return $"{entry.Domain}/{entry.CommandType}";
            }).ToArray();

            async Task<string> RequireRefusalAsync(Dictionary<string, string> settings, string reason)
            {
                var start = CompositionProcess.CreateStartInfo("dotnet", [actor], directory, settings);
                var actual = await CompositionProcess.RunAsync(start, TimeSpan.FromSeconds(45), TestContext.Current.CancellationToken);
                actual.TimedOut.ShouldBeFalse();
                actual.ExitCode.ShouldNotBe(0);
                actual.ErrorOutput.ShouldContain(reason, customMessage: actual.Output + actual.ErrorOutput);
                return reason;
            }

            // Independently verify the real child process reaches the end of registration.
            // Withhold the sidecar credential so the SDK stops before opening any listener.
            string acl = Path.Combine(directory, "acl.json");
            File.WriteAllText(acl, """{"spec":{"accessControl":{"defaultAction":"deny","policies":[]}}}""");
            await RequireRefusalAsync(new(environment)
            {
                [BootstrapPrefix + "AccessControlPath"] = acl,
                ["Platform__Works__DelegationDirectory"] = directory,
                ["Platform__Works__SyntheticTenantId"] = "sdk415-tree-startup",
                ["ASPNETCORE_URLS"] = "http://127.0.0.1:0",
            }, "The finite Development receiver requires a configured actual sidecar channel token.");
            using var observation = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(directory, "registry-eventstore.json")));
            var observed = observation.RootElement;
            observed.GetProperty("startup").GetString().ShouldBe("");
            observed.GetProperty("pid").GetInt32().ShouldNotBe(Environment.ProcessId);
            observed.GetProperty("resource").GetString().ShouldBe("eventstore");
            observed.GetProperty("tenant").GetString().ShouldBe("sdk415-tree-startup");
            observed.GetProperty("catalogSha256").GetString().ShouldBe(Hash(Path.Combine(directory, "catalog.json")));
            var assemblies = observed.GetProperty("assemblies");
            foreach (string name in new[] { "Hexalith.Works", "Hexalith.Works.Server", "Hexalith.Works.Contracts" })
                assemblies.GetProperty(name).GetString().ShouldBe(Hash(Path.Combine(prepared, name + ".dll")));
            assemblies.GetProperty("Hexalith.EventStore.Server").GetString().ShouldBe(
                Hash(Path.Combine(Path.GetDirectoryName(actor)!, "Hexalith.EventStore.Server.dll")));

            // Keep the full compiled adapter set, but give the actor a valid catalog lacking AdmitChild.
            string admission = catalog.Idempotency.Single(item => item.Domain == "work" && item.CommandType == nameof(AdmitChild)).RouteId;
            string partialDirectory = Directory.CreateDirectory(Path.Combine(directory, "incomplete")).FullName;
            var (partialEnvironment, incomplete, incompleteRoot, _) = PrepareCatalog(partialDirectory, revision, admission);
            incomplete.Idempotency.Count.ShouldBe(20);
            incompleteRoot.ShouldNotBe(root);
            string incompleteCatalog = await RequireRefusalAsync(partialEnvironment,
                "DependencyNotAvailable: Works Registry declared adapters differ from catalog.");
            string changedGrant = await RequireRefusalAsync(new(environment)
            {
                [WorksTrustedEffectPolicy.EventStoreRulesEnvironmentPrefix + "10__CommandType"] = "CreateWorkItem",
            }, "Works Registry actor host policy differs from the composed policy.");
            string conflict = catalog.Idempotency.Single(item => item.Domain == "work" && item.CommandType == nameof(RecordChildConflict)).RouteId;
            var (noConflict, reduced, _, _) = PrepareCatalog(
                Directory.CreateDirectory(Path.Combine(directory, "no-conflict")).FullName, revision, conflict);
            reduced.Idempotency.Count.ShouldBe(20);
            string missingConflict = await RequireRefusalAsync(noConflict, incompleteCatalog);
            string changedConflict = await RequireRefusalAsync(new(environment)
            {
                [WorksTrustedEffectPolicy.EventStoreRulesEnvironmentPrefix + "11__CommandType"] = "AdmitChild",
            }, changedGrant);
            string corruptedRoot = await RequireRefusalAsync(new(environment)
            {
                [BootstrapPrefix + "RootDigest"] = new string('0', 64),
            }, "The catalog instance differs from this environment descriptor binding.");
            if (Environment.GetEnvironmentVariable("WORKS_REGISTRY_HOST_REPORT") is { } output)
            {
                var report = new
                {
                    kind = "actor-startup-diagnostic", candidateAcceptance = false, registryDeploymentQualified = false,
                    runId = Environment.GetEnvironmentVariable("HEXALITH_WORKS_REGISTRY_RUN_ID"),
                    platformRevision = Environment.GetEnvironmentVariable("WORKS_REGISTRY_PLATFORM_REVISION"),
                    worksRevision = revision, actorSha256 = Hash(actor), catalogRoot = root, instance,
                    worksSha256 = Hash(typeof(WorksCatalogDeclarations).Assembly.Location),
                    worksServerSha256 = Hash(server),
                    intentCount = catalog.Idempotency.Count, registryIntents,
                    incompleteIntentCount = incomplete.Idempotency.Count, incompleteRoot,
                    registration = new { assemblies, startup = observed.GetProperty("startup"),
                        catalogSha256 = observed.GetProperty("catalogSha256"), pid = observed.GetProperty("pid") },
                    refusals = new { incompleteCatalog, changedGrant, missingConflict, changedConflict, corruptedRoot },
                };
                await File.WriteAllBytesAsync(output, JsonSerializer.SerializeToUtf8Bytes(report), TestContext.Current.CancellationToken);
            }
        }
        finally { Directory.Delete(directory, recursive: true); }
    }
}
