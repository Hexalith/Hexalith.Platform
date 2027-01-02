namespace Hexalith.Platform.Composition.Tests;

using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using CommunityToolkit.Aspire.Hosting.Dapr;
using Hexalith.Builds.Tooling.Runtime;
using Shouldly;
using System.Text.Json.Nodes;
using YamlDotNet.RepresentationModel;
using System.Net;
using System.Net.Sockets;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;

public sealed partial class PlatformAppModelTests
{
    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task EventStoreEndpointUsesRunPlanPortAndKeepsUnownedAllocationAsync(bool owned)
    {
        string directory = Path.Combine(Path.GetTempPath(), "platform-eventstore-port-" + Guid.NewGuid().ToString("N"));
        CompositionWorkspace.CreatePrivateDirectory(directory);
        var builder = Builder();
        try
        {
            CompositionRunPlan? plan = null;
            if (owned)
            {
                var mapping = Options().Mapping with { Entries = [.. Options().Mapping.Entries, new Hexalith.Builds.Tooling.Workspace.SourceMappingEntry("Hexalith.Platform", "source", Root)] };
                plan = CompositionRunPlanFactory.Create(CompositionRunPlanFactory.NewRunId(), Path.Combine(directory, "run"), directory,
                    CompositionPortAllocator.Allocate(1), [], [], mapping,
                    [Path.Combine(PlatformTestRepository.ReferenceRoot(Root, "Hexalith.EventStore"), "module", "hexalith.module-manifest.v2.json")], "eventstore", typeof(PlatformAppModel).Assembly.Location);
                await CompositionDaprComponentRenderer.WriteAsync(plan, TestContext.Current.CancellationToken);
                PlatformAppModel.ComposeRun(builder, plan, CompositionSigningKey.Create(), null);
            }
            else PlatformAppModel.Compose(builder, Options(active: "eventstore"));
            var endpoint = builder.Resources.Single(resource => resource.Name == "eventstore").Annotations.OfType<EndpointAnnotation>().Single(value => value.Name == "http");
            endpoint.Port.ShouldBe(plan?.Ports.EventStoreHttp);
            endpoint.IsProxied.ShouldBeTrue();
            builder.Resources.Where(resource => resource.Name != "eventstore").ShouldAllBe(resource => resource.Annotations.OfType<EndpointAnnotation>().All(value => plan == null || (value.Port != plan.Ports.EventStoreHttp && value.TargetPort != plan.Ports.EventStoreHttp)));
        }
        finally
        {
            using ServiceProvider services = builder.Services.BuildServiceProvider();
            services.GetService<PlatformCompositionWorkspace>()?.Dispose();
            await CompositionWorkspace.TryDeleteAsync(directory, CancellationToken.None);
        }
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task IdenticalSelectionsOwnPortsCredentialsDiscoveryAndStorageAsync(bool signed)
    {
        string directory = Path.Combine(Path.GetTempPath(), "platform-isolation-" + Guid.NewGuid().ToString("N"));
        CompositionWorkspace.CreatePrivateDirectory(directory);
        List<int> listeners = [];
        List<string> writable = [];
        List<string> registries = [];
        try
        {
            for (int index = 0; index < 2; index++)
            {
                var builder = Builder();
                // A configured path is a parent, never the shared issuer directory itself.
                string certificateParent = Path.Combine(directory, "certificate-parent");
                builder.Configuration["Dapr:Mtls:CertificateDirectory"] = certificateParent;
                CompositionRunPlan? plan = null;
                if (signed)
                {
                    string workspace = Path.Combine(directory, "run-" + index);
                    var mapping = Options().Mapping with { Entries = [.. Options().Mapping.Entries, new Hexalith.Builds.Tooling.Workspace.SourceMappingEntry("Hexalith.Platform", "source", Root)] };
                    plan = CompositionRunPlanFactory.Create(CompositionRunPlanFactory.NewRunId(), workspace, directory,
                        CompositionPortAllocator.Allocate(1), [], [], mapping,
                        [Path.Combine(Root, "references/Hexalith.Tenants/module/hexalith.module-manifest.v2.json")], "tenants", typeof(PlatformAppModel).Assembly.Location) with { ResourceClaimStateDirectory = Path.Combine(directory, "state") };
                    await CompositionDaprComponentRenderer.WriteAsync(plan, TestContext.Current.CancellationToken);
                    PlatformAppModel.ComposeRun(builder, plan, CompositionSigningKey.Create(), null);
                }
                else PlatformAppModel.Compose(builder, Options(active: "tenants"));

                var servers = builder.Resources.Where(resource => resource.Annotations.OfType<PlatformServerAnnotation>().Any()).ToArray();
                servers.Length.ShouldBe(7);
                builder.Resources.ShouldNotContain(resource => resource.Name.Contains("keycloak", StringComparison.OrdinalIgnoreCase));
                var sentry = builder.Resources.Single(resource => resource.Name == "dapr-sentry");
                string credentials = sentry.Annotations.OfType<ContainerMountAnnotation>().Single(mount => mount.Target == "/var/run/dapr/credentials").Source!;
                Path.GetDirectoryName(credentials).ShouldBe(certificateParent);
                writable.ShouldNotContain(credentials);
                writable.Add(credentials);
                Directory.Exists(credentials).ShouldBeTrue();
                if (!OperatingSystem.IsWindows()) File.GetUnixFileMode(credentials).ShouldBe(UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
                File.WriteAllText(Path.Combine(credentials, "issuer.key"), "run-" + index);

                foreach (string name in new[] { "dapr-sentry", "dapr-placement-mtls", "dapr-scheduler-mtls", "redis", "memories-vectors", "memories-graph" })
                {
                    var resource = builder.Resources.Single(resource => resource.Name == name);
                    if (name is "dapr-sentry" or "dapr-placement-mtls" or "dapr-scheduler-mtls")
                        resource.Annotations.OfType<EndpointAnnotation>().Single(endpoint => endpoint.Name == "grpc").IsProxied.ShouldBeFalse();
                    foreach (int port in resource.Annotations.OfType<EndpointAnnotation>().Select(endpoint => endpoint.Port).OfType<int>())
                    {
                        listeners.ShouldNotContain(port);
                        listeners.Add(port);
                    }
                    resource.Annotations.OfType<ContainerMountAnnotation>().ShouldNotContain(mount => mount.Type == ContainerMountType.Volume);
                    foreach (var mount in resource.Annotations.OfType<ContainerMountAnnotation>().Where(mount => !mount.IsReadOnly))
                    {
                        if (mount.Source == credentials) continue;
                        writable.ShouldNotContain(mount.Source);
                        writable.Add(mount.Source!);
                        Path.GetRelativePath(Root, mount.Source!).ShouldStartWith("..");
                        File.WriteAllText(Path.Combine(mount.Source!, "same-key"), "run-" + index);
                    }
                }
                int sentryPort = sentry.Annotations.OfType<EndpointAnnotation>().Single(endpoint => endpoint.Name == "grpc").Port!.Value;
                foreach (var server in servers)
                    server.Annotations.OfType<PlatformResourceOwnerAnnotation>().Single().ModuleId.ShouldBe(PlatformDeclarationSet.Id(server.Annotations.OfType<PlatformServerAnnotation>().Single().Binding.Module.Declaration));
                // Shared infrastructure belongs to the active module, while declared stores retain their owner.
                foreach (string name in new[] { "dapr-sentry", "dapr-placement-mtls", "dapr-scheduler-mtls", "redis" })
                    builder.Resources.Single(resource => resource.Name == name).Annotations.OfType<PlatformResourceOwnerAnnotation>().Single().ModuleId.ShouldBe("tenants", name);
                foreach (string name in new[] { "memories-vectors", "memories-graph" })
                    builder.Resources.Single(resource => resource.Name == name).Annotations.OfType<PlatformResourceOwnerAnnotation>().Single().ModuleId.ShouldBe("memories", name);
                if (plan is not null)
                {
                    var claims = new CompositionResourceClaimStore(plan.ResourceClaimStateDirectory!);
                    claims.ClaimedPorts().ShouldContain(sentryPort);
                    Should.Throw<CompositionResourceClaimConflictException>(() => claims.Acquire(CompositionRunPlanFactory.NewRunId(), ["tcp:127.0.0.1:" + sentryPort])).OwnerRunId.ShouldBe(plan.RunId);
                }
                int redisPort = builder.Resources.Single(resource => resource.Name == "redis").Annotations.OfType<EndpointAnnotation>().Single(endpoint => endpoint.Name == "tcp").Port!.Value;
                int vectorPort = builder.Resources.Single(resource => resource.Name == "memories-vectors").Annotations.OfType<EndpointAnnotation>().Single(endpoint => endpoint.Name == "tcp").Port!.Value;
                foreach (string name in new[] { "redis", "memories-vectors", "memories-graph" })
                {
                    var store = builder.Resources.Single(resource => resource.Name == name);
                    // The image entrypoint must not re-own the private host bind mount.
                    if (DaprSelfHostedMtls.ResolveContainerUser() is { } user)
                    {
                        List<object> runtimeArguments = [];
                        foreach (var callback in store.Annotations.OfType<ContainerRuntimeArgsCallbackAnnotation>())
                            await callback.Callback(new ContainerRuntimeArgsCallbackContext(runtimeArguments, TestContext.Current.CancellationToken));
                        int option = runtimeArguments.IndexOf("--user");
                        option.ShouldBeGreaterThanOrEqualTo(0, name);
                        runtimeArguments[option + 1].ShouldBe(user, name);
                    }
                    if (name == "redis")
                    {
                        List<object> arguments = [];
                        foreach (var callback in store.Annotations.OfType<CommandLineArgsCallbackAnnotation>())
                            await callback.Callback(new CommandLineArgsCallbackContext(arguments, TestContext.Current.CancellationToken));
                        arguments[arguments.IndexOf("--dir") + 1].ShouldBe("/data");
                        arguments[arguments.IndexOf("--appendonly") + 1].ShouldBe("yes");
                    }
                    else
                    {
                        Dictionary<string, object> environment = [];
                        foreach (var callback in store.Annotations.OfType<EnvironmentCallbackAnnotation>())
                            await callback.Callback(new EnvironmentCallbackContext(builder.ExecutionContext, store, environment, TestContext.Current.CancellationToken));
                        environment["REDIS_ARGS"].ShouldBe("--appendonly yes");
                        if (name == "memories-graph") environment["FALKORDB_DATA_PATH"].ShouldBe("/data");
                    }
                }
                int placement = builder.Resources.Single(resource => resource.Name == "dapr-placement-mtls").Annotations.OfType<EndpointAnnotation>().Single(endpoint => endpoint.Name == "grpc").Port!.Value;
                int scheduler = builder.Resources.Single(resource => resource.Name == "dapr-scheduler-mtls").Annotations.OfType<EndpointAnnotation>().Single(endpoint => endpoint.Name == "grpc").Port!.Value;
                if (plan is not null) { placement.ShouldBe(plan.Ports.Placement); scheduler.ShouldBe(plan.Ports.Scheduler); }
                foreach (var resource in servers)
                {
                    var sidecar = resource.Annotations.OfType<DaprSidecarAnnotation>().Single().Sidecar.Annotations.OfType<DaprSidecarOptionsAnnotation>().Single().Options;
                    foreach (int? port in new[] { sidecar.DaprHttpPort, sidecar.DaprGrpcPort, sidecar.DaprInternalGrpcPort, sidecar.MetricsPort })
                    {
                        port.ShouldNotBeNull(resource.Name);
                        listeners.ShouldNotContain(port.Value);
                        listeners.Add(port.Value);
                    }
                    sidecar.PlacementHostAddress.ShouldBe("localhost:" + placement);
                    sidecar.SchedulerHostAddress.ShouldBe("localhost:" + scheduler);
                    var configuration = JsonNode.Parse(File.ReadAllText(sidecar.Config!))!;
                    configuration["spec"]!["mtls"]!["enabled"]!.GetValue<bool>().ShouldBeTrue();
                    configuration["spec"]!["mtls"]!["sentryAddress"]!.GetValue<string>().ShouldBe("localhost:" + sentryPort);
                    configuration["spec"]!["accessControl"]!["defaultAction"]!.GetValue<string>().ShouldBe("deny");
                    string registry = configuration["spec"]!["nameResolution"]!["configuration"]!["connectionString"]!.GetValue<string>();
                    if (resource == servers[0])
                    {
                        registries.ShouldNotContain(registry);
                        registries.Add(registry);
                        File.WriteAllText(registry, "run-" + index);
                    }
                    else registry.ShouldBe(registries[^1]);
                }
                string rendered = Path.GetDirectoryName(servers[0].Annotations.OfType<DaprSidecarAnnotation>().Single().Sidecar.Annotations.OfType<DaprSidecarOptionsAnnotation>().Single().Options.Config)!;
                int redisComponents = 0;
                foreach (string path in Directory.GetFiles(rendered, "*.yaml"))
                {
                    string content = File.ReadAllText(path);
                    content.Contains("localhost:6379", StringComparison.Ordinal).ShouldBeFalse(path);
                    content.Contains("127.0.0.1:6379", StringComparison.Ordinal).ShouldBeFalse(path);
                    YamlStream yaml = new();
                    yaml.Load(new StringReader(content));
                    var document = (YamlMappingNode)yaml.Documents[0].RootNode;
                    if (document.Children[new YamlScalarNode("kind")].ToString() != "Component") continue;
                    var spec = (YamlMappingNode)document.Children[new YamlScalarNode("spec")];
                    if (!spec.Children[new YamlScalarNode("type")].ToString().EndsWith(".redis", StringComparison.Ordinal)) continue;
                    var metadata = (YamlSequenceNode)spec.Children[new YamlScalarNode("metadata")];
                    var host = metadata.Children.OfType<YamlMappingNode>().Single(item => item.Children[new YamlScalarNode("name")].ToString() == "redisHost");
                    host.Children[new YamlScalarNode("value")].ToString().ShouldBe("127.0.0.1:" + (Path.GetFileName(path) == "telemetry-state.yaml" ? vectorPort : redisPort), path);
                    redisComponents++;
                }
                redisComponents.ShouldBe(6); // Existing five Redis components plus this run's catalog authority.
            }
            foreach (string registry in registries) File.ReadAllText(registry).ShouldBe("run-" + registries.IndexOf(registry));
            File.ReadAllText(Path.Combine(writable[0], "issuer.key")).ShouldBe("run-0");
        }
        finally
        {
            foreach (string registry in registries.Where(path => !path.StartsWith(directory, StringComparison.Ordinal))) await CompositionWorkspace.TryDeleteAsync(Path.GetDirectoryName(registry)!, CancellationToken.None);
            await CompositionWorkspace.TryDeleteAsync(directory, CancellationToken.None);
        }
    }

    [Fact]
    public void SecondaryPortAllocationRetriesPersistedOverlapAndFailsClosed()
    {
        CompositionRunPorts persisted = CompositionPortAllocator.Allocate(1);
        CompositionRunPorts extra = PlatformAppModel.AllocateSecondaryPorts(1, persisted);
        extra.ToList().ShouldNotContain(port => persisted.ToList().Contains(port));
        int calls = 0;
        Should.Throw<InvalidOperationException>(() => PlatformAppModel.AllocateSecondaryPorts(1, persisted, _ => { calls++; return persisted; }))
            .Message.ShouldContain("overlap");
        calls.ShouldBe(64);
    }

    [Fact]
    public void SecondaryClaimsOnlyTheAcceptedNonOverlappingAllocation()
    {
        string directory = Path.Combine(Path.GetTempPath(), "platform-secondary-claims-" + Guid.NewGuid().ToString("N"));
        try
        {
            string owner = CompositionRunPlanFactory.NewRunId();
            CompositionRunPorts persisted = CompositionPortAllocator.AllocateOwned(1, owner, directory);
            CompositionRunPorts independent = CompositionPortAllocator.Allocate(1);
            CompositionRunPorts rejected = independent with { Redis = persisted.Scheduler };
            CompositionRunPlan plan = CompositionRunPlanFactory.Create(owner, Path.Combine(directory, "run"), directory, persisted, [], [], platformDeclarationPaths: [Path.Combine(directory, "manifest.json")]) with { ResourceClaimStateDirectory = directory };
            int attempts = 0;
            PlatformAppModel.AllocateOwnedSecondaryPorts(1, plan, _ => ++attempts == 1 ? rejected : independent).ShouldBe(independent);
            attempts.ShouldBe(2);
            string peer = CompositionRunPlanFactory.NewRunId();
            var claims = new CompositionResourceClaimStore(directory);
            Should.Throw<CompositionResourceClaimConflictException>(() => claims.Acquire(peer, ["tcp:127.0.0.1:" + persisted.Scheduler])).OwnerRunId.ShouldBe(owner);
            Should.Throw<CompositionResourceClaimConflictException>(() => claims.Acquire(peer, ["tcp:127.0.0.1:" + independent.Redis])).OwnerRunId.ShouldBe(owner);
        }
        finally { if (Directory.Exists(directory)) Directory.Delete(directory, true); }
    }

    [Fact]
    public void SecondaryAllocationRetriesAClaimedUnboundPeerPort()
    {
        string directory = Path.Combine(Path.GetTempPath(), "platform-peer-claims-" + Guid.NewGuid().ToString("N"));
        try
        {
            string owner = CompositionRunPlanFactory.NewRunId();
            string peer = CompositionRunPlanFactory.NewRunId();
            CompositionRunPorts primary = CompositionPortAllocator.AllocateOwned(1, owner, directory);
            CompositionRunPorts held = CompositionPortAllocator.AllocateOwned(1, peer, directory);
            CompositionRunPorts free = CompositionPortAllocator.Allocate(1);
            CompositionRunPlan plan = CompositionRunPlanFactory.Create(owner, Path.Combine(directory, "run"), directory, primary, [], [], platformDeclarationPaths: [Path.Combine(directory, "manifest.json")]) with { ResourceClaimStateDirectory = directory };
            int attempts = 0;
            PlatformAppModel.AllocateOwnedSecondaryPorts(1, plan, _ => ++attempts == 1 ? held : free).ShouldBe(free);
            attempts.ShouldBe(2);
            var claims = new CompositionResourceClaimStore(directory);
            Should.Throw<CompositionResourceClaimConflictException>(() => claims.Acquire(owner, ["tcp:127.0.0.1:" + held.Redis])).OwnerRunId.ShouldBe(peer);
            Should.Throw<CompositionResourceClaimConflictException>(() => claims.Acquire(peer, ["tcp:127.0.0.1:" + free.Redis])).OwnerRunId.ShouldBe(owner);
        }
        finally { if (Directory.Exists(directory)) Directory.Delete(directory, true); }
    }

    [Fact]
    public void SecondaryAllocationExhaustionWrapsFinalClaimConflict()
    {
        string directory = Path.Combine(Path.GetTempPath(), "platform-peer-exhaustion-" + Guid.NewGuid().ToString("N"));
        try
        {
            string owner = CompositionRunPlanFactory.NewRunId();
            string firstPeer = CompositionRunPlanFactory.NewRunId();
            string finalPeer = CompositionRunPlanFactory.NewRunId();
            CompositionRunPorts primary = CompositionPortAllocator.AllocateOwned(1, owner, directory);
            CompositionRunPorts firstHeld = CompositionPortAllocator.AllocateOwned(1, firstPeer, directory);
            CompositionRunPorts finalHeld = CompositionPortAllocator.AllocateOwned(1, finalPeer, directory);
            CompositionRunPlan plan = CompositionRunPlanFactory.Create(owner, Path.Combine(directory, "run"), directory, primary, [], [], platformDeclarationPaths: [Path.Combine(directory, "manifest.json")]) with { ResourceClaimStateDirectory = directory };
            int attempts = 0;
            InvalidOperationException failure = Should.Throw<InvalidOperationException>(() =>
                PlatformAppModel.AllocateOwnedSecondaryPorts(1, plan, _ => ++attempts < 64 ? firstHeld : finalHeld));
            attempts.ShouldBe(64);
            failure.Message.ShouldBe("No independent secondary runner port allocation is available.");
            CompositionResourceClaimConflictException conflict = failure.InnerException.ShouldBeOfType<CompositionResourceClaimConflictException>();
            conflict.OwnerRunId.ShouldBe(finalPeer);
            finalHeld.ToList()
                .Select(port => "tcp:127.0.0.1:" + port.ToString(System.Globalization.CultureInfo.InvariantCulture))
                .ShouldContain(conflict.ResourceId);
            var claims = new CompositionResourceClaimStore(directory);
            Should.Throw<CompositionResourceClaimConflictException>(() => claims.Acquire(owner, ["tcp:127.0.0.1:" + firstHeld.Redis])).OwnerRunId.ShouldBe(firstPeer);
            Should.Throw<CompositionResourceClaimConflictException>(() => claims.Acquire(owner, ["tcp:127.0.0.1:" + finalHeld.Redis])).OwnerRunId.ShouldBe(finalPeer);
        }
        finally { if (Directory.Exists(directory)) Directory.Delete(directory, true); }
    }

    [Fact]
    public void SecondaryAllocationSucceedsOnFinalRetryAttempt()
    {
        string directory = Path.Combine(Path.GetTempPath(), "platform-peer-final-retry-" + Guid.NewGuid().ToString("N"));
        try
        {
            string owner = CompositionRunPlanFactory.NewRunId();
            string peer = CompositionRunPlanFactory.NewRunId();
            CompositionRunPorts primary = CompositionPortAllocator.AllocateOwned(1, owner, directory);
            CompositionRunPorts held = CompositionPortAllocator.AllocateOwned(1, peer, directory);
            var claims = new CompositionResourceClaimStore(directory);
            CompositionRunPorts free = CompositionPortAllocator.Allocate(1, includeSecondEventStore: false, excludedPorts: claims.ClaimedPorts());
            CompositionRunPlan plan = CompositionRunPlanFactory.Create(owner, Path.Combine(directory, "run"), directory, primary, [], [], platformDeclarationPaths: [Path.Combine(directory, "manifest.json")]) with { ResourceClaimStateDirectory = directory };
            int attempts = 0;
            PlatformAppModel.AllocateOwnedSecondaryPorts(1, plan, _ => ++attempts < 64 ? held : free).ShouldBe(free);
            attempts.ShouldBe(64);
            Should.Throw<CompositionResourceClaimConflictException>(() => claims.Acquire(owner, ["tcp:127.0.0.1:" + held.Redis])).OwnerRunId.ShouldBe(peer);
            Should.Throw<CompositionResourceClaimConflictException>(() => claims.Acquire(peer, ["tcp:127.0.0.1:" + free.Redis])).OwnerRunId.ShouldBe(owner);
        }
        finally { if (Directory.Exists(directory)) Directory.Delete(directory, true); }
    }

    [Fact]
    public async Task TechnicalSuiteAttributesInfrastructureToItsActualPlatformDeclarationAsync()
    {
        string workspace = Path.Combine(Path.GetTempPath(), "platform-explicit-owner-" + Guid.NewGuid().ToString("N"));
        string? renderedDirectory = null;
        try
        {
            string manifest = Path.GetFullPath(Path.Combine(Root, PlatformDeclarationSet.CompleteManifest));
            Hexalith.Builds.Tooling.Workspace.SourceMapping resolved = await Hexalith.Builds.Tooling.Workspace.WorkspaceRootResolver
                .ResolveAsync(manifest, Hexalith.Builds.Tooling.Workspace.WorkspaceMode.Source, TestContext.Current.CancellationToken);
            resolved.IdentityFindings.ShouldAllBe(finding => finding.RuleId == "HXW010");
            Hexalith.Builds.Tooling.Workspace.SourceMapping mapping = resolved with { IdentityFindings = [] };
            string completeWorkspace = Path.Combine(workspace, "complete");
            string tenantsRoot = mapping.Entries.Single(entry => entry.Identity.Equals("Hexalith.Tenants", StringComparison.OrdinalIgnoreCase)).Path!;
            CompositionRunPlan plan = CompositionRunPlanFactory.Create(CompositionRunPlanFactory.NewRunId(), completeWorkspace, Path.Combine(completeWorkspace, "dapr-home"),
                CompositionPortAllocator.Allocate(1), [], [], mapping, [manifest], PlatformDeclarationSet.CompleteModule) with
            {
                StartupTasks = [new CompositionStartupTask("tenants", "create-synthetic-tenant",
                    Path.GetFullPath(Path.Combine(tenantsRoot, "module", "tasks", "create-synthetic-tenant.py")), [])
                {
                    Scope = CompositionStartupTasks.EnvironmentCreationScope,
                    InvocationPath = CompositionStartupTasks.InvocationPathFor(completeWorkspace, "tenants", "create-synthetic-tenant"),
                }],
            };
            await CompositionDaprComponentRenderer.WriteAsync(plan, TestContext.Current.CancellationToken);

            string nonRootPlatformManifest = Path.Combine(completeWorkspace, "non-root-platform-manifest.json");
            JsonNode nonRootDeclaration = JsonNode.Parse(File.ReadAllText(Path.Combine(Root, "eng", "test-environment-provisioning", "manifest.v2.json")))!;
            JsonObject nonRootModule = nonRootDeclaration["modules"]![0]!.AsObject();
            nonRootModule["identity"]!["moduleId"] = PlatformDeclarationSet.CompleteModule;
            nonRootModule["lifecycle"]!["tasks"] = new JsonArray();
            _ = nonRootModule.Remove("tests");
            File.WriteAllText(nonRootPlatformManifest, nonRootDeclaration.ToJsonString());

            CompositionRunPlan nonRootPlatform = plan with
            {
                PlatformDeclarationPaths = [nonRootPlatformManifest],
            };
            var nonRootBuilder = Builder();
            nonRootBuilder.Environment.EnvironmentName = "Development";
            Should.Throw<InvalidDataException>(() => PlatformAppModel.ComposeRun(nonRootBuilder, nonRootPlatform, CompositionSigningKey.Create(), null))
                .Message.ShouldContain(manifest);
            nonRootBuilder.Resources.ShouldBeEmpty();

            var builder = Builder();
            builder.Environment.EnvironmentName = "Development";
            PlatformAppModel.ComposeRun(builder, plan, CompositionSigningKey.Create(), null);
            builder.Resources.ShouldNotBeEmpty();
            renderedDirectory = builder.Resources.OfType<ContainerResource>()
                .Single(resource => resource.Name == "platform-local-realm")
                .Annotations.OfType<ContainerMountAnnotation>()
                .Single(mount => mount.Target == PlatformLocalRealm.ImportContainerDirectory + "hexalith-local-realm.json").Source is { } realmMount
                ? Path.GetDirectoryName(realmMount) : null;
            List<string> platformOwned = [];
            foreach (IResource resource in builder.Resources)
            {
                PlatformServerAnnotation? server = resource.Annotations.OfType<PlatformServerAnnotation>().SingleOrDefault()
                    ?? builder.Resources.FirstOrDefault(candidate => candidate.Annotations.OfType<DaprSidecarAnnotation>().Any(annotation => ReferenceEquals(annotation.Sidecar, resource)))?.Annotations.OfType<PlatformServerAnnotation>().SingleOrDefault();
                string expected = server is not null ? PlatformDeclarationSet.Id(server.Binding.Module.Declaration)
                    : resource.Name is "memories-vectors" or "memories-graph" or "memories-retention-postgresql" ? "memories"
                    : resource.Name == "projects-conversation-start-setup" ? "projects"
                    : PlatformDeclarationSet.CompleteModule;
                resource.Annotations.OfType<PlatformResourceOwnerAnnotation>().Single().ModuleId.ShouldBe(expected, resource.Name);
                if (expected == PlatformDeclarationSet.CompleteModule) platformOwned.Add(resource.Name);
            }
            platformOwned.ShouldContain("redis");
            platformOwned.ShouldContain("dapr-sentry");
            platformOwned.ShouldContain("platform-local-realm");
        }
        finally
        {
            if (renderedDirectory is not null && Directory.Exists(renderedDirectory)) Directory.Delete(renderedDirectory, recursive: true);
            if (Directory.Exists(workspace)) Directory.Delete(workspace, recursive: true);
        }
    }

    [Theory]
    [InlineData("tenants", false)]
    [InlineData("memories", false)]
    [InlineData("memories", true)]
    public async Task ComposeRunOwnersSurviveTheBuildsAnnotationLookupAsync(string module, bool selectedSuiteFallback)
    {
        string workspace = Path.Combine(Path.GetTempPath(), "platform-owner-lookup-" + Guid.NewGuid().ToString("N"));
        try
        {
            CompositionRunPlan initial = await BuildIsolationPlanAsync(workspace, selected: selectedSuiteFallback);
            CompositionRunPlan plan = initial with
            {
                PlatformDeclarationPaths = [Path.Combine(Root, "references", module == "tenants" ? "Hexalith.Tenants" : "Hexalith.Memories", "module", "hexalith.module-manifest.v2.json")],
                PlatformActiveModule = selectedSuiteFallback ? null : module,
            };
            var builder = Builder();
            builder.Environment.EnvironmentName = "Development";
            PlatformAppModel.ComposeRun(builder, plan, CompositionSigningKey.Create(), null);
            builder.Resources.ShouldNotBeEmpty();
            foreach (IResource resource in builder.Resources)
            {
                PlatformServerAnnotation? server = resource.Annotations.OfType<PlatformServerAnnotation>().SingleOrDefault()
                    ?? builder.Resources.FirstOrDefault(candidate => candidate.Annotations.OfType<DaprSidecarAnnotation>().Any(annotation => ReferenceEquals(annotation.Sidecar, resource)))?.Annotations.OfType<PlatformServerAnnotation>().SingleOrDefault();
                string expected = server is not null ? PlatformDeclarationSet.Id(server.Binding.Module.Declaration)
                    : resource.Name is "memories-vectors" or "memories-graph" or "memories-retention-postgresql" ? "memories" : module;
                // Match RunReadiness.OwningModule's cross-assembly name and property lookup.
                string name = resource.Name.EndsWith("-dapr-cli", StringComparison.Ordinal) ? resource.Name[..^"-dapr-cli".Length] : resource.Name;
                IResource owner = builder.Resources.FirstOrDefault(candidate => candidate.Name == name) ?? resource;
                IResourceAnnotation annotation = owner.Annotations.Single(candidate => candidate.GetType().Name == "PlatformResourceOwnerAnnotation");
                (annotation.GetType().GetProperty("ModuleId")?.GetValue(annotation) as string).ShouldBe(expected, resource.Name);
            }
        }
        finally { if (Directory.Exists(workspace)) Directory.Delete(workspace, recursive: true); }
    }

    [Fact]
    public void CertificateParentRejectsDanglingSymlinksIntoTheCheckoutBeforeAddingResources()
    {
        string directory = Path.Combine(Path.GetTempPath(), "platform-certificate-link-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(directory);
        string target = Path.Combine(Root, "uncreated-certificates-" + Guid.NewGuid().ToString("N"));
        try
        {
            string link = Path.Combine(directory, "link");
            Directory.CreateSymbolicLink(link, target);
            var builder = Builder();
            builder.Configuration["Dapr:Mtls:CertificateDirectory"] = Path.Combine(link, "parent");
            var failure = Should.Throw<InvalidOperationException>(() => DaprSelfHostedMtls.AddSentry(builder, "/unused/sentry.yaml", Root, directory, 24001));
            failure.Message.ShouldContain("must resolve outside the repository");
            failure.Message.ShouldContain(target);
            builder.Resources.ShouldBeEmpty();
            Directory.Exists(target).ShouldBeFalse();
        }
        finally { Directory.Delete(directory, recursive: true); }
    }

    [Fact]
    public void CertificateParentRejectsLinksThroughLinkedAncestorsIntoTheCheckout()
    {
        string directory = Path.Combine(Path.GetTempPath(), "platform-certificate-chain-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(directory);
        string name = "uncreated-certificates-" + Guid.NewGuid().ToString("N");
        try
        {
            // "outer" names a target that only reaches the checkout through the linked ancestor "checkout".
            string checkout = Path.Combine(directory, "checkout");
            Directory.CreateSymbolicLink(checkout, Root);
            string outer = Path.Combine(directory, "outer");
            Directory.CreateSymbolicLink(outer, Path.Combine(checkout, name));
            var builder = Builder();
            builder.Configuration["Dapr:Mtls:CertificateDirectory"] = Path.Combine(outer, "certs");
            var failure = Should.Throw<InvalidOperationException>(() => DaprSelfHostedMtls.AddSentry(builder, "/unused/sentry.yaml", Root, directory, 24001));
            failure.Message.ShouldContain("must resolve outside the repository");
            failure.Message.ShouldContain(Path.Combine(Root, name, "certs"));
            builder.Resources.ShouldBeEmpty();
            Directory.Exists(Path.Combine(Root, name)).ShouldBeFalse();
        }
        finally { Directory.Delete(directory, recursive: true); }
    }

    [Fact]
    public async Task MisplacedCertificateParentLeavesNoRunStateOrClaimsAsync()
    {
        string directory = Path.Combine(Path.GetTempPath(), "platform-misplaced-parent-" + Guid.NewGuid().ToString("N"));
        CompositionWorkspace.CreatePrivateDirectory(directory);
        string target = Path.Combine(Root, "uncreated-certificates-" + Guid.NewGuid().ToString("N"));
        try
        {
            var builder = Builder();
            builder.Configuration["Dapr:Mtls:CertificateDirectory"] = target;
            string workspace = Path.Combine(directory, "run");
            var mapping = Options().Mapping with { Entries = [.. Options().Mapping.Entries, new Hexalith.Builds.Tooling.Workspace.SourceMappingEntry("Hexalith.Platform", "source", Root)] };
            CompositionRunPlan plan = CompositionRunPlanFactory.Create(CompositionRunPlanFactory.NewRunId(), workspace, directory,
                CompositionPortAllocator.Allocate(1), [], [], mapping,
                [Path.Combine(Root, "references/Hexalith.Tenants/module/hexalith.module-manifest.v2.json")], "tenants", typeof(PlatformAppModel).Assembly.Location) with { ResourceClaimStateDirectory = Path.Combine(directory, "state") };
            await CompositionDaprComponentRenderer.WriteAsync(plan, TestContext.Current.CancellationToken);
            Should.Throw<InvalidOperationException>(() => PlatformAppModel.ComposeRun(builder, plan, CompositionSigningKey.Create(), null))
                .Message.ShouldContain("must resolve outside the repository");
            builder.Resources.ShouldBeEmpty();
            Directory.Exists(Path.Combine(workspace, "platform-components")).ShouldBeFalse();
            new CompositionResourceClaimStore(plan.ResourceClaimStateDirectory!).ClaimedPorts().ShouldBeEmpty();
            Directory.Exists(target).ShouldBeFalse();
        }
        finally { Directory.Delete(directory, recursive: true); }
    }
    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void CertificateChildRejectsSymlinksBeforeAddingResources(bool dangling)
    {
        string directory = Path.Combine(Path.GetTempPath(), "platform-certificate-child-" + Guid.NewGuid().ToString("N"));
        string parent = Path.Combine(directory, "parent");
        string run = Path.Combine(directory, "run");
        string target = Path.Combine(directory, "foreign");
        Directory.CreateDirectory(parent);
        if (!dangling)
        {
            Directory.CreateDirectory(target);
            File.WriteAllText(Path.Combine(target, "marker"), "untouched");
        }
        string identity = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(Path.GetFullPath(run))))[..32];
        string child = Path.Combine(parent, "dapr-credentials-" + identity);
        Directory.CreateSymbolicLink(child, target);
        try
        {
            var builder = Builder();
            builder.Configuration["Dapr:Mtls:CertificateDirectory"] = parent;
            Should.Throw<InvalidOperationException>(() => DaprSelfHostedMtls.AddSentry(builder, "/unused/sentry.yaml", Root, run, 24001))
                .Message.ShouldContain("must not be a symbolic link");
            builder.Resources.ShouldBeEmpty();
            new DirectoryInfo(child).LinkTarget.ShouldBe(target);
            if (dangling) Directory.Exists(target).ShouldBeFalse();
            else Directory.GetFiles(target).Select(Path.GetFileName).ShouldBe(["marker"]);
        }
        finally { Directory.Delete(directory, recursive: true); }
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void CertificateParentRejectsMappedOwnerCheckoutOutsidePlatformAsync(bool symlink)
    {
        using PlatformOwnerFixture owner = PlatformOwnerFixture.Copy(Root, "eventstore");
        string directory = Path.Combine(Path.GetTempPath(), "platform-external-owner-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(directory);
        try
        {
            string parent = Path.Combine(owner.Root, "private-certificates");
            if (symlink)
            {
                string link = Path.Combine(directory, "owner-link");
                Directory.CreateSymbolicLink(link, owner.Root);
                parent = Path.Combine(link, "private-certificates");
            }
            var builder = Builder();
            builder.Configuration["Dapr:Mtls:CertificateDirectory"] = parent;
            var options = Options(active: "eventstore");
            options = options with { Mapping = options.Mapping with { Entries = options.Mapping.Entries.Select(entry => entry.Identity == "Hexalith.EventStore" ? entry with { Path = owner.Root } : entry).ToArray() } };
            var failure = Should.Throw<InvalidOperationException>(() => PlatformAppModel.Compose(builder, options));
            failure.Message.ShouldContain("must resolve outside the repository");
            failure.Message.ShouldContain(owner.Root);
            builder.Resources.ShouldBeEmpty();
            Directory.Exists(Path.Combine(owner.Root, "private-certificates")).ShouldBeFalse();
        }
        finally { Directory.Delete(directory, recursive: true); }
    }

    [Fact]
    public async Task ConfiguredCertificateParentDisposalDeletesOnlyOwnedChildAsync()
    {
        string parent = Path.Combine(Path.GetTempPath(), "platform-certificate-parent-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(parent);
        string foreign = Path.Combine(parent, "foreign.txt");
        File.WriteAllText(foreign, "untouched");
        List<DistributedApplication> apps = [];
        List<string> credentials = [];
        try
        {
            for (int index = 0; index < 2; index++)
            {
                var builder = Builder();
                builder.Configuration["Dapr:Mtls:CertificateDirectory"] = parent;
                builder.Configuration["DcpPublisher:CliPath"] = Path.Combine(parent, "test-dcp-not-started");
                builder.Configuration["DcpPublisher:DashboardPath"] = Path.Combine(parent, "test-dashboard-not-started");
                PlatformAppModel.Compose(builder, Options(active: "eventstore"));
                credentials.Add(builder.Resources.Single(resource => resource.Name == "dapr-sentry").Annotations.OfType<ContainerMountAnnotation>().Single(mount => mount.Target == "/var/run/dapr/credentials").Source!);
                File.WriteAllText(Path.Combine(credentials[index], "issuer.key"), "owned-" + index);
                var app = builder.Build();
                apps.Add(app);
                app.Services.GetServices<IHostedService>().OfType<PlatformCompositionWorkspace>().Count().ShouldBe(2);
            }
            await apps[0].DisposeAsync();
            Directory.Exists(credentials[0]).ShouldBeFalse();
            Directory.Exists(parent).ShouldBeTrue();
            File.ReadAllText(foreign).ShouldBe("untouched");
            File.ReadAllText(Path.Combine(credentials[1], "issuer.key")).ShouldBe("owned-1");
            await apps[1].DisposeAsync();
            Directory.Exists(credentials[1]).ShouldBeFalse();
            Directory.Exists(parent).ShouldBeTrue();
            File.ReadAllText(foreign).ShouldBe("untouched");
        }
        finally
        {
            foreach (var app in apps) await app.DisposeAsync();
            Directory.Delete(parent, recursive: true);
        }
    }

    [Fact]
    public async Task OccupiedSentryPortReportsBindingFailureAndPreservesForeignListenerAsync()
    {
        if (Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_OCCUPIED_PORT_LIVE") != "1")
            Assert.Skip("Set HEXALITH_PLATFORM_OCCUPIED_PORT_LIVE=1 for the bounded Docker listener-conflict proof.");
        string runId = CompositionRunPlanFactory.NewRunId();
        string foreignRun = CompositionRunPlanFactory.NewRunId();
        string name = "platform-occupied-" + runId;
        string foreignName = "platform-foreign-listener-" + foreignRun;
        string workspace = Path.Combine(Path.GetTempPath(), name);
        string evidence = Path.Combine(Root, "_bmad-output/implementation-artifacts/evidence/2-3/occupied-port");
        CompositionWorkspace.CreatePrivateDirectory(workspace);
        Directory.CreateDirectory(evidence);
        int port = CompositionPortAllocator.Allocate(1).Redis;
        try
        {
            // Docker Desktop can publish in a different network namespace from the test process.
            // A separately owned Docker listener guarantees that the actual publish boundary is occupied.
            var foreign = await DockerAsync(["run", "--pull=never", "-d", "--name", foreignName, "--label", CompositionEnvironment.ContainerRunLabel + "=" + foreignRun,
                "--publish", $"127.0.0.1:{port}:6379", CompositionToolchainPins.RedisImageReference]);
            foreign.ExitCode.ShouldBe(0, foreign.Output + foreign.ErrorOutput);
            CompositionProcessResult marker = foreign;
            for (int attempt = 0; attempt < 10; attempt++)
            {
                marker = await DockerAsync(["exec", foreignName, "redis-cli", "SET", "foreign-marker", foreignRun]);
                if (marker.ExitCode == 0) break;
                await Task.Delay(TimeSpan.FromMilliseconds(200), TestContext.Current.CancellationToken);
            }
            marker.ExitCode.ShouldBe(0, marker.Output + marker.ErrorOutput);
            string config = Path.Combine(workspace, "sentry.yaml");
            File.WriteAllText(config, "apiVersion: dapr.io/v1alpha1\nkind: Configuration\nmetadata:\n  name: occupied-port-proof\nspec:\n  mtls:\n    enabled: true\n");
            var builder = Builder();
            var (sentry, _) = DaprSelfHostedMtls.AddSentry(builder, config, Root, workspace, port);
            var endpoint = sentry.Resource.Annotations.OfType<EndpointAnnotation>().Single(endpoint => endpoint.Name == "grpc");
            endpoint.Port.ShouldBe(port);
            List<object> arguments = [];
            foreach (var callback in sentry.Resource.Annotations.OfType<CommandLineArgsCallbackAnnotation>())
                await callback.Callback(new CommandLineArgsCallbackContext(arguments, TestContext.Current.CancellationToken));
            List<string> command = ["run", "--pull=never", "-d", "--name", name, "--label", CompositionEnvironment.ContainerRunLabel + "=" + runId,
                "--publish", $"127.0.0.1:{endpoint.Port}:{endpoint.TargetPort}", "--entrypoint", "/sentry"];
            foreach (var mount in sentry.Resource.Annotations.OfType<ContainerMountAnnotation>())
                command.AddRange(["--volume", mount.Source + ":" + mount.Target + (mount.IsReadOnly ? ":ro" : string.Empty)]);
            var image = sentry.Resource.Annotations.OfType<ContainerImageAnnotation>().Single();
            command.Add(image.Image + ":" + image.Tag);
            command.AddRange(arguments.Select(argument => argument.ToString()!));
            CompositionProcessResult started = await DockerAsync(command.ToArray());
            string diagnostic = started.Output + started.ErrorOutput;
            string diagnosticPath = Path.Combine(evidence, runId + "-startup.log");
            File.WriteAllText(diagnosticPath, diagnostic);
            started.TimedOut.ShouldBeFalse(diagnostic);
            started.ExitCode.ShouldNotBe(0, diagnostic);
            (diagnostic.Contains("address already in use", StringComparison.OrdinalIgnoreCase)
                || diagnostic.Contains("port is already allocated", StringComparison.OrdinalIgnoreCase)
                || diagnostic.Contains("failed to bind host port", StringComparison.OrdinalIgnoreCase)
                || diagnostic.Contains("ports are not available", StringComparison.OrdinalIgnoreCase)).ShouldBeTrue(diagnostic);
            diagnostic.ShouldContain(port.ToString(System.Globalization.CultureInfo.InvariantCulture));
            await RemoveOwnedAsync(name, runId);
            var retained = await DockerAsync(["exec", foreignName, "redis-cli", "GET", "foreign-marker"]);
            retained.ExitCode.ShouldBe(0, retained.Output + retained.ErrorOutput);
            retained.Output.Trim().ShouldBe(foreignRun);
            using CancellationTokenSource connectionBound = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
            connectionBound.CancelAfter(TimeSpan.FromSeconds(5));
            using TcpClient client = new();
            await client.ConnectAsync(IPAddress.Loopback, port, connectionBound.Token);
            await client.GetStream().WriteAsync(System.Text.Encoding.ASCII.GetBytes("PING\r\n"), connectionBound.Token);
            byte[] pong = new byte[32];
            int read = await client.GetStream().ReadAsync(pong, connectionBound.Token);
            System.Text.Encoding.ASCII.GetString(pong, 0, read).ShouldBe("+PONG\r\n");
            File.AppendAllText(diagnosticPath, "\nForeign listener accepted PING and retained its marker after failed startup and candidate-only cleanup.\n");
        }
        finally
        {
            await RemoveOwnedAsync(name, runId);
            await RemoveOwnedAsync(foreignName, foreignRun);
            await CompositionWorkspace.TryDeleteAsync(workspace, CancellationToken.None);
        }

        Task<CompositionProcessResult> DockerAsync(string[] arguments) => CompositionProcess.RunAsync(
            CompositionProcess.CreateStartInfo("docker", arguments, workspace, null), TimeSpan.FromSeconds(20), CancellationToken.None);

        async Task RemoveOwnedAsync(string container, string owner)
        {
            var owned = await DockerAsync(["inspect", "--format", "{{index .Config.Labels \"hexalith.g4.run\"}}", container]).ConfigureAwait(true);
            if (owned.ExitCode != 0) return;
            owned.Output.Trim().ShouldBe(owner);
            var cleanup = await DockerAsync(["rm", "--force", "--volumes", container]).ConfigureAwait(true);
            File.WriteAllText(Path.Combine(evidence, owner + "-cleanup.log"), cleanup.Output + cleanup.ErrorOutput);
            cleanup.ExitCode.ShouldBe(0, cleanup.Output + cleanup.ErrorOutput);
        }
    }
}
