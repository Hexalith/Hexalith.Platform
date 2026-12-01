namespace Hexalith.Platform.Composition.Tests;

using System.Text.Json.Nodes;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using CommunityToolkit.Aspire.Hosting.Dapr;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Shouldly;

/// <summary>
/// Verifies EXT-HOST-1 composed Agents host wiring (Platform.Agents.Host, runnable Platform.Agents.UiHost,
/// Dapr/mTLS/ACLs, declarative subscriptions, EventStore/Parties/Conversations/Tenants/Workflow/provider/safety/protection)
/// and digest-pinned immutable .NET bundle verification.
/// </summary>
public sealed class AgentsComposedHostWiringTests
{
    private static string PlatformRoot
    {
        get
        {
            DirectoryInfo? directory = new(AppContext.BaseDirectory);
            while (directory is not null && !File.Exists(Path.Combine(directory.FullName, "apphost.cs")))
            {
                directory = directory.Parent;
            }

            return directory!.FullName;
        }
    }

    [Fact]
    public async Task ValidAgentsProfileComposesPlatformHostWrappersDaprMtlsAclsAndServiceBindings()
    {
        string siblingRoot = Path.Combine(Path.GetTempPath(), "agents-wiring-" + Guid.NewGuid().ToString("N"));
        string profilePath = Path.GetTempFileName();
        IDistributedApplicationBuilder? builder = null;
        try
        {
            WriteDummySiblings(siblingRoot);
            File.WriteAllText(profilePath, CompleteProfile(siblingRoot).ToJsonString());

            builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
            {
                Args = [],
                AssemblyName = typeof(PlatformAppModel).Assembly.GetName().Name,
                ProjectDirectory = PlatformRoot,
                DisableDashboard = true,
                AllowUnsecuredTransport = true,
            });
            builder.Environment.EnvironmentName = "Development";
            builder.Configuration["Platform:Agents:Enabled"] = "true";
            builder.Configuration[AgentsHostComposition.ProfilePathKey] = profilePath;
            builder.Configuration["Platform:Agents:Setup:AgentId"] = "hexa-1";

            PlatformAppModel.ComposeEntry(builder);

            // Exact 7 ProjectResources with Platform host wrappers for agents and agents-ui.
            ProjectResource[] projects = builder.Resources.OfType<ProjectResource>().ToArray();
            projects.Select(static r => r.Name).Order(StringComparer.Ordinal)
                .ShouldBe(["agents", "agents-ui", "conversations", "eventstore", "parties", "tenants", "tenants-api"]);

            ProjectResource agents = projects.Single(static r => r.Name == "agents");
            ProjectResource agentsUi = projects.Single(static r => r.Name == "agents-ui");
            ProjectResource eventStore = projects.Single(static r => r.Name == "eventstore");

            agents.GetProjectMetadata().ProjectPath.Replace('\\', '/')
                .ShouldEndWith(AgentsHostComposition.AgentsHostProjectRelativePath);
            agentsUi.GetProjectMetadata().ProjectPath.Replace('\\', '/')
                .ShouldEndWith(AgentsHostComposition.AgentsUiHostProjectRelativePath);

            // Dapr mTLS control plane, Redis, and components are composed.
            builder.Resources.Select(static r => r.Name).ShouldContain("redis");
            builder.Resources.Select(static r => r.Name).ShouldContain("dapr-sentry");
            builder.Resources.Select(static r => r.Name).ShouldContain("dapr-placement-mtls");
            builder.Resources.Select(static r => r.Name).ShouldContain("dapr-scheduler-mtls");
            builder.Resources.Select(static r => r.Name).ShouldContain("statestore");
            builder.Resources.Select(static r => r.Name).ShouldContain("pubsub");
            builder.Resources.Select(static r => r.Name).ShouldContain("configstore");

            // Every composed service has a Dapr sidecar with deny-default ACL config and mTLS.
            foreach (ProjectResource project in projects)
            {
                DaprSidecarAnnotation sidecarAnnotation = project.Annotations.OfType<DaprSidecarAnnotation>().Single();
                DaprSidecarOptions options = sidecarAnnotation.Sidecar.Annotations.OfType<DaprSidecarOptionsAnnotation>().Single().Options;
                options.AppId.ShouldBe(project.Name);
                options.Config.ShouldNotBeNullOrWhiteSpace();
                File.Exists(options.Config!).ShouldBeTrue();
                string aclYaml = await File.ReadAllTextAsync(options.Config!, TestContext.Current.CancellationToken);
                aclYaml.ShouldContain("defaultAction: deny");
                aclYaml.ShouldContain("enabled: true");
                if (project.Name == "agents")
                {
                    aclYaml.ShouldContain("/api/v1/agents/**");
                    aclYaml.ShouldContain("\"PUT\"");
                }
                else if (project.Name == "eventstore")
                {
                    aclYaml.ShouldContain("/api/v1/commands/status/*");
                }
            }

            // Declarative subscriptions directory is mounted on agents sidecar.
            DaprSidecarOptions agentsDapr = agents.Annotations.OfType<DaprSidecarAnnotation>().Single()
                .Sidecar.Annotations.OfType<DaprSidecarOptionsAnnotation>().Single().Options;
            agentsDapr.ResourcesPaths.ShouldNotBeNull();
            agentsDapr.ResourcesPaths.Count.ShouldBe(1);
            File.Exists(Path.Combine(agentsDapr.ResourcesPaths.Single(), "subscription.agents.events.yaml")).ShouldBeTrue();

            // Environment wiring on EventStore, Agents Host, and Agents UI Host.
            Dictionary<string, object> eventStoreEnv = await EvaluateEnvironmentAsync(builder, eventStore);
            eventStoreEnv["EventStore__DomainServices__Registrations__wildcard_agent_v1__AppId"].ShouldBe("agents");
            eventStoreEnv["EventStore__DomainServices__Registrations__wildcard_agent_interaction_v1__AppId"].ShouldBe("agents");
            eventStoreEnv["EventStore__Publisher__TopicOverrides__agent"].ShouldBe("agent.events");
            eventStoreEnv["Authentication__DaprInternal__AllowedCallers__4"].ShouldBe("tenants-api");
            eventStoreEnv["Dapr__DeclarativeSubscriptions"].ShouldBe("true");

            Dictionary<string, object> agentsEnv = await EvaluateEnvironmentAsync(builder, agents);
            agentsEnv["Agents__EventStore__AppId"].ShouldBe("eventstore");
            agentsEnv.ContainsKey("Agents__EventStore__BaseUrl").ShouldBeTrue();
            agentsEnv.ContainsKey("Parties__BaseUrl").ShouldBeTrue();
            agentsEnv.ContainsKey("Conversations__BaseUrl").ShouldBeTrue();
            agentsEnv.ContainsKey("Tenants__BaseUrl").ShouldBeTrue();
            agentsEnv["Agents__ReadModel__StateStoreName"].ShouldBe("statestore");
            agentsEnv["Agents__Dapr__PubSubName"].ShouldBe("pubsub");
            agentsEnv["Agents__Workflow__Enabled"].ShouldBe("false");
            agentsEnv["Agents__Protection__Fr34__Enabled"].ShouldBe("true");
            agentsEnv["Agents__Provider__AdapterReference"].ShouldBe("uncommitted:EXT-PROVIDER-1");
            agentsEnv["Agents__Safety__AdapterReference"].ShouldBe("uncommitted:EXT-SAFETY-1");

            Dictionary<string, object> uiEnv = await EvaluateEnvironmentAsync(builder, agentsUi);
            uiEnv.ContainsKey("Agents__Server__BaseUrl").ShouldBeTrue();
            uiEnv.ContainsKey("Agents__EventStore__BaseUrl").ShouldBeTrue();
            uiEnv["Agents__Ui__AgentId"].ShouldBe("hexa-1");
            uiEnv["Agents__UiHost__CompositionMode"].ShouldBe("PlatformFrontComposer");
        }
        finally
        {
            DisposeCompositionWorkspaces(builder);
            File.Delete(profilePath);
            if (Directory.Exists(siblingRoot))
            {
                Directory.Delete(siblingRoot, recursive: true);
            }
        }
    }

    [Fact]
    public void BundleImmutabilityVerifierAcceptsExactBundleAndRejectsTamperingBeforeComposition()
    {
        string siblingRoot = Path.Combine(Path.GetTempPath(), "agents-bundle-comp-" + Guid.NewGuid().ToString("N"));
        string bundleDir = Path.Combine(siblingRoot, "published-bundle");
        string profilePath = Path.GetTempFileName();
        string manifestPath = Path.GetTempFileName();
        IDistributedApplicationBuilder? validBuilder = null;
        IDistributedApplicationBuilder? tamperedBuilder = null;
        try
        {
            WriteDummySiblings(siblingRoot);
            Directory.CreateDirectory(bundleDir);
            File.WriteAllText(Path.Combine(bundleDir, "Hexalith.Platform.Agents.Host.dll"), "exact-host-binary");
            File.WriteAllText(Path.Combine(bundleDir, "appsettings.json"), "{\"env\":\"composed\"}");

            AgentsBundleManifest manifest = AgentsBundleImmutabilityVerifier.CreateManifest(
                bundleDir,
                "Hexalith.Platform.Agents.Host.dll",
                "agents",
                TestContext.Current.CancellationToken);
            File.WriteAllText(manifestPath, AgentsBundleImmutabilityVerifier.SerializeManifest(manifest));
            File.WriteAllText(profilePath, CompleteProfile(siblingRoot).ToJsonString());

            // Valid bundle succeeds.
            validBuilder = CreateBuilder(profilePath, bundleDir, manifestPath);
            AgentsHostComposition.TryCompose(validBuilder).ShouldBeTrue();

            // Tampered bundle fails closed before adding any resource!
            File.WriteAllText(Path.Combine(bundleDir, "appsettings.json"), "{\"env\":\"tampered\"}");
            tamperedBuilder = CreateBuilder(profilePath, bundleDir, manifestPath);
            AgentsHostComposition.TryCompose(tamperedBuilder).ShouldBeFalse();
            tamperedBuilder.Resources.ShouldBeEmpty();
        }
        finally
        {
            DisposeCompositionWorkspaces(validBuilder);
            DisposeCompositionWorkspaces(tamperedBuilder);
            File.Delete(profilePath);
            File.Delete(manifestPath);
            if (Directory.Exists(siblingRoot))
            {
                Directory.Delete(siblingRoot, recursive: true);
            }
        }
    }

    private static void DisposeCompositionWorkspaces(IDistributedApplicationBuilder? builder)
    {
        if (builder is null)
        {
            return;
        }

        foreach (ServiceDescriptor descriptor in builder.Services.Where(static d => d.ServiceType == typeof(IHostedService)))
        {
            object? instance = descriptor.ImplementationInstance;
            if (instance is null && descriptor.ImplementationFactory is not null)
            {
                try
                {
                    instance = descriptor.ImplementationFactory(null!);
                }
                catch
                {
                    continue;
                }
            }

            if (instance is PlatformCompositionWorkspace workspace)
            {
                workspace.Dispose();
            }
        }
    }

    private static IDistributedApplicationBuilder CreateBuilder(string profilePath, string bundleDir, string manifestPath)
    {
        IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
        {
            Args = [],
            AssemblyName = typeof(PlatformAppModel).Assembly.GetName().Name,
            ProjectDirectory = PlatformRoot,
            DisableDashboard = true,
            AllowUnsecuredTransport = true,
        });
        builder.Environment.EnvironmentName = "Development";
        builder.Configuration[AgentsHostComposition.ProfilePathKey] = profilePath;
        builder.Configuration[AgentsHostComposition.BundleRootKey] = bundleDir;
        builder.Configuration[AgentsHostComposition.BundleManifestPathKey] = manifestPath;
        return builder;
    }

    private static async Task<Dictionary<string, object>> EvaluateEnvironmentAsync(IDistributedApplicationBuilder builder, IResource resource)
    {
        Dictionary<string, object> env = new(StringComparer.Ordinal);
        foreach (EnvironmentCallbackAnnotation callback in resource.Annotations.OfType<EnvironmentCallbackAnnotation>())
        {
            await callback.Callback(new EnvironmentCallbackContext(builder.ExecutionContext, resource, env, TestContext.Current.CancellationToken)).ConfigureAwait(true);
        }

        return env;
    }

    private static void WriteDummySiblings(string root)
    {
        foreach ((string dir, string name) in new (string, string)[]
        {
            ("src/Hexalith.EventStore", "Hexalith.EventStore.csproj"),
            ("src/Hexalith.Tenants", "Hexalith.Tenants.csproj"),
            ("src/Hexalith.Tenants.Api", "Hexalith.Tenants.Api.csproj"),
            ("src/Hexalith.Parties", "Hexalith.Parties.csproj"),
            ("src/Hexalith.Conversations.Server", "Hexalith.Conversations.Server.csproj"),
            ("src/Hexalith.Agents.Server", "Hexalith.Agents.Server.csproj"),
            ("src/Hexalith.Agents.UI", "Hexalith.Agents.UI.csproj"),
        })
        {
            string folder = Path.Combine(root, dir);
            Directory.CreateDirectory(folder);
            File.WriteAllText(Path.Combine(folder, name), "<Project Sdk=\"Microsoft.NET.Sdk.Web\" />");
        }
    }

    private static JsonObject CompleteProfile(string root) => new()
    {
        ["host"] = "192.168.1.30",
        ["integrationDate"] = "2026-10-08",
        ["partiesBranch"] = "B",
        ["timing"] = new JsonObject { ["L"] = 300, ["S"] = 30, ["O"] = 600, ["H"] = 86400, ["R"] = 604800 },
        ["services"] = new JsonObject
        {
            ["eventStore"] = root,
            ["tenants"] = root,
            ["parties"] = root,
            ["conversations"] = root,
            ["agents"] = root,
        },
        ["currentTenant"] = "ref:current-tenant",
        ["globalAdministrator"] = "ref:global-administrator",
        ["humanIdentity"] = "ref:human-identity",
        ["approverEvidence"] = "ref:approver-evidence",
        ["replay"] = "ref:replay",
        ["recorder"] = "ref:recorder",
        ["worker"] = "ref:worker",
        ["spoolBackend"] = "ref:spool-backend",
        ["replicaCount"] = 3,
        ["failureModel"] = "ref:failure-model",
        ["protectionEngine"] = "ref:protection-engine",
        ["protectionObserver"] = "ref:protection-observer",
        ["partiesBinding"] = "ref:parties-binding",
        ["conversationsBinding"] = "ref:conversations-binding",
    };
}
