namespace Hexalith.Platform.Composition.Tests;

using System.Globalization;
using System.Text.Json.Nodes;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using CommunityToolkit.Aspire.Hosting.Dapr;
using Hexalith.EventStore.ServiceDefaults.Authentication;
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
            AssertAuditQueryEnrollmentAndWorkloadConfig(eventStoreEnv, isEventStore: true);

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
            AssertAuditQueryEnrollmentAndWorkloadConfig(agentsEnv, isEventStore: false);

            Dictionary<string, object> uiEnv = await EvaluateEnvironmentAsync(builder, agentsUi);
            uiEnv.ContainsKey("Agents__Server__BaseUrl").ShouldBeTrue();
            uiEnv.ContainsKey("Agents__EventStore__BaseUrl").ShouldBeTrue();
            uiEnv["Agents__Ui__AgentId"].ShouldBe("hexa-1");
            uiEnv["Agents__UiHost__CompositionMode"].ShouldBe("PlatformFrontComposer");

            foreach (ProjectResource other in projects.Where(static r => r.Name is not ("eventstore" or "agents")))
            {
                Dictionary<string, object> otherEnv = await EvaluateEnvironmentAsync(builder, other);
                AssertNonAuditTargetOmitsQueryAuthorityAndAgentsWorkloadKeys(otherEnv);
            }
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

    [Fact]
    public async Task AcceptedLaunchAgentsCompositionEnrollsAuditQueriesAndWorkloadAssertionConfig()
    {
        string root = Path.Combine(Path.GetTempPath(), "agents-accepted-audit-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(root);
        try
        {
            string service = Path.Combine(root, "agents");
            Directory.CreateDirectory(service);
            foreach (string name in new[] { "Program.cs", "app.csproj", "dependency.dll" })
            {
                await File.WriteAllTextAsync(Path.Combine(service, name), "exact accepted fixture " + name, TestContext.Current.CancellationToken);
            }

            var input = AcceptedLaunchFixture.Enroll(AgentsAcceptedDeploymentContextTests.Inputs(root));
            AgentsDeploymentProfileModel accepted = AgentsDeploymentProfile.ValidateAcceptedContext(input.Json, input.Register, input.Packet);
            AcceptedLaunchArtifactLease.KernelProofOverride = static (_, _) => true;

            IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
            {
                Args = [],
                AssemblyName = typeof(PlatformAppModel).Assembly.GetName().Name,
                ProjectDirectory = root,
                DisableDashboard = true,
                AllowUnsecuredTransport = true,
            });
            builder.Environment.EnvironmentName = "Production";
            using AcceptedLaunchLifetime launchLifetime = AgentsHostComposition.OwnLaunch(builder);
            AgentsHostComposition.Compose(builder, accepted, capabilities: null);

            ExecutableResource eventStore = builder.Resources.OfType<ExecutableResource>().Single(static r => r.Name == "eventstore");
            ExecutableResource agents = builder.Resources.OfType<ExecutableResource>().Single(static r => r.Name == "agents");

            Dictionary<string, object> eventStoreEnv = await EvaluateEnvironmentAsync(builder, eventStore);
            Dictionary<string, object> agentsEnv = await EvaluateEnvironmentAsync(builder, agents);

            AssertAuditQueryEnrollmentAndWorkloadConfig(eventStoreEnv, isEventStore: true);
            AssertAuditQueryEnrollmentAndWorkloadConfig(agentsEnv, isEventStore: false);

            foreach (ExecutableResource other in builder.Resources.OfType<ExecutableResource>().Where(static r => r.Name is not ("eventstore" or "agents")))
            {
                Dictionary<string, object> otherEnv = await EvaluateEnvironmentAsync(builder, other);
                AssertNonAuditTargetOmitsQueryAuthorityAndAgentsWorkloadKeys(otherEnv);
            }
        }
        finally
        {
            AcceptedLaunchArtifactLease.KernelProofOverride = null;
            if (Directory.Exists(root))
            {
                Directory.Delete(root, recursive: true);
            }
        }
    }

    private static void AssertAuditQueryEnrollmentAndWorkloadConfig(Dictionary<string, object> environment, bool isEventStore)
    {
        string[] expectedQueries =
        [
            "get-agent-audit-availability",
            "get-agent-generation-evidence",
            "get-agent-interaction-context-evidence",
            "get-agent-interaction-gate-evidence",
            "get-agent-interaction-status",
            "get-agent-posting-evidence",
            "get-agent-proposal-approval-evidence",
            "get-agent-proposal-edit-evidence",
            "get-agent-proposal-regeneration-evidence",
        ];

        AgentsHostComposition.AuditQueryDomain.ShouldBe("agent-interaction");
        AgentsHostComposition.EnrolledAuditQueryTypes.ShouldBe(expectedQueries);

        environment.ContainsKey("Authentication__WorkloadIssuer__ClientSecret").ShouldBeFalse();
        environment.ContainsKey("Authentication__WorkloadIssuer__TokenEndpoint").ShouldBeFalse();
        environment.ContainsKey("Authentication__JwtBearer__SigningKey").ShouldBeFalse();
        environment.ContainsKey("Authentication__JwtBearer__Authority").ShouldBeFalse();
        environment.ContainsKey("Authentication__WorkloadJwtBearer__SigningKey").ShouldBeFalse();
        environment.ContainsKey("Authentication__WorkloadJwtBearer__Authority").ShouldBeFalse();
        environment.Keys.ShouldNotContain(static k => k.StartsWith("Authentication__BoundOwnerQuery__", StringComparison.Ordinal));

        if (isEventStore)
        {
            environment["Authentication__DaprInternal__Audience"].ShouldBe("eventstore");
            environment["Authentication__Workload__Audience"].ShouldBe("eventstore");
            environment["Authentication__QueryAuthority__GatewayWorkloadId"].ShouldBe("eventstore");
            environment["Authentication__WorkloadIssuer__Workload"].ShouldBe("eventstore");
            environment["Authentication__WorkloadIssuer__ClientId"].ShouldBe("eventstore");
            environment["Authentication__WorkloadIssuer__AudienceScopePrefix"].ShouldBe(WorkloadAssertionIssuerOptions.DefaultAudienceScopePrefix);
            environment["Authentication__WorkloadIssuer__OperationScopePrefix"].ShouldBe(WorkloadAssertionIssuerOptions.DefaultOperationScopePrefix);
            environment["Authentication__WorkloadIssuer__EnableResourceBindingRequests"].ShouldBe("true");
            for (int index = 0; index < expectedQueries.Length; index++)
            {
                environment[$"Authentication__QueryAuthority__RequiredQueries__agent-interaction__{index.ToString(CultureInfo.InvariantCulture)}"]
                    .ShouldBe(expectedQueries[index]);
            }

            environment.ContainsKey("Authentication__QueryAuthority__RequiredQueries__agent-interaction__9").ShouldBeFalse();
        }
        else
        {
            environment["EventStore__DomainService__AppId"].ShouldBe("agents");
            environment["Authentication__Workload__Audience"].ShouldBe("agents");
            environment["Authentication__Workload__AllowedCallers__0"].ShouldBe("eventstore");
            environment["Authentication__QueryAuthority__GatewayWorkloadId"].ShouldBe("eventstore");
        }
    }

    private static void AssertNonAuditTargetOmitsQueryAuthorityAndAgentsWorkloadKeys(Dictionary<string, object> environment)
    {
        environment.Keys.ShouldNotContain(static k => k.StartsWith("Authentication__QueryAuthority__", StringComparison.Ordinal));
        environment.Keys.ShouldNotContain(static k => k.StartsWith("Authentication__WorkloadIssuer__", StringComparison.Ordinal));
        environment.Keys.ShouldNotContain(static k => k.StartsWith("Authentication__Workload__", StringComparison.Ordinal));
        environment.Keys.ShouldNotContain(static k => k.StartsWith("Authentication__BoundOwnerQuery__", StringComparison.Ordinal));
        environment.ContainsKey("EventStore__DomainService__AppId").ShouldBeFalse();
        environment.ContainsKey("Authentication__DaprInternal__Audience").ShouldBeFalse();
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
