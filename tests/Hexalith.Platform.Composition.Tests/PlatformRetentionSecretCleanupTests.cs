namespace Hexalith.Platform.Composition.Tests;

using System.Diagnostics;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.Json;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using Aspire.Hosting.Eventing;
using Aspire.Hosting.Lifecycle;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Shouldly;

/// <summary>Verifies temporary private keys and credentials for a retention-profile run are removed once consumers stop.</summary>
public sealed class PlatformRetentionSecretCleanupTests
{
    private static string Root => PlatformTestRepository.Root;

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task RetentionComposeRunFailureAndConsumerStopRemovesTemporarySecretsWhilePreservingDiagnosticsAndSiblingRunAsync(bool useStateDirectory)
    {
        string tempRoot = CreateTempDirectory("retention-secret-cleanup-");
        try
        {
            string failedWorkspace = Path.Combine(tempRoot, "failed-run-workspace");
            string siblingWorkspace = Path.Combine(tempRoot, "sibling-run-workspace");
            string? failedState = useStateDirectory ? Path.Combine(tempRoot, "failed-state") : null;
            if (failedState is not null) Directory.CreateDirectory(failedState);

            CompositionRunPlan failedPlan = await CreateRetentionPlanAsync(failedWorkspace, failedState).ConfigureAwait(true);
            CompositionRunPlan siblingPlan = await CreateRetentionPlanAsync(siblingWorkspace, stateDirectory: null).ConfigureAwait(true);

            // Prepare an independent sibling retention run in its own workspace to verify isolation.
            PlatformRetentionProfile siblingProfile = PlatformRetentionProfile.Select(siblingPlan, Root).ShouldNotBeNull();
            string siblingRendered = Path.Combine(siblingWorkspace, "platform-components");
            string siblingRetention = Path.Combine(siblingRendered, "retention");
            string siblingCredentials = Path.Combine(siblingRendered, "dapr-credentials-sibling");
            Directory.CreateDirectory(siblingCredentials);
            siblingProfile.Prepare(siblingRendered, CompositionPortAllocator.Allocate(1).Redis);
            siblingProfile.BindCertificateDirectory(siblingCredentials);
            File.WriteAllText(Path.Combine(siblingRendered, "secrets.json"), "{\"access-telemetry-clock-key\":\"sibling-clock-key\"}");
            File.WriteAllText(Path.Combine(siblingRendered, "telemetry-state.yaml"), siblingProfile.RenderComponent(["memories-access-telemetry"]));
            File.WriteAllText(Path.Combine(siblingCredentials, "issuer.key"), "sibling-issuer-key");
            string siblingAccessPath = Path.Combine(siblingRetention, "access.json");
            File.WriteAllText(siblingAccessPath, "{\"memories\":{\"APP_API_TOKEN\":\"sibling-app-token\",\"DAPR_API_TOKEN\":\"sibling-dapr-token\"}}");

            IDistributedApplicationBuilder failedBuilder = CreateBuilder(failedWorkspace);
            PlatformAppModel.ComposeRun(failedBuilder, failedPlan, CompositionSigningKey.Create(), null, WithEventStoreManifestOverrides);
            string failedCredentials = SeedSentryAndDaprFixture(failedBuilder, failedPlan, 33100);

            string failedRendered = Path.Combine(failedWorkspace, "platform-components");
            string failedRetention = Path.Combine(failedRendered, "retention");
            string failedAccessPath = Path.Combine(failedRetention, "access.json");
            File.WriteAllText(failedAccessPath, "{\"memories\":{\"APP_API_TOKEN\":\"failed-app-token\",\"DAPR_API_TOKEN\":\"failed-dapr-token\"}}");

            string failedDiagnostics = failedState is not null
                ? Path.Combine(Path.GetFullPath(failedState), "diagnostics", failedPlan.RunId, "native-sidecars")
                : Path.Combine(Path.GetFullPath(failedWorkspace), "diagnostics", "native-sidecars");
            string failedRunDiagnosticNote = Path.Combine(failedWorkspace, "apphost-retained.log");
            File.WriteAllText(failedRunDiagnosticNote, "g4: failed startup diagnostic line\n");

            await using (DistributedApplication failedApp = failedBuilder.Build())
            {
                DistributedApplicationModel model = failedApp.Services.GetRequiredService<DistributedApplicationModel>();
                IDistributedApplicationEventing eventing = failedApp.Services.GetRequiredService<IDistributedApplicationEventing>();
                foreach (IDistributedApplicationEventingSubscriber subscriber in failedApp.Services.GetServices<IDistributedApplicationEventingSubscriber>())
                    await subscriber.SubscribeAsync(eventing, failedBuilder.ExecutionContext, TestContext.Current.CancellationToken).ConfigureAwait(true);
                await eventing.PublishAsync(new BeforeStartEvent(failedApp.Services, model), TestContext.Current.CancellationToken).ConfigureAwait(true);

                // Emit a real sidecar failure event and console line while consumers are active.
                ExecutableResource memoriesSidecar = model.Resources.OfType<ExecutableResource>().Single(resource => resource.Name == "memories-dapr-cli");
                ResourceLoggerService logs = failedApp.Services.GetRequiredService<ResourceLoggerService>();
                ResourceNotificationService notifications = failedApp.Services.GetRequiredService<ResourceNotificationService>();
                await notifications.PublishUpdateAsync(memoriesSidecar, snapshot => snapshot with
                {
                    State = new(KnownResourceStates.Running, null),
                    Properties = [new("executable.pid", 7101)],
                }).ConfigureAwait(true);
                logs.GetLogger(memoriesSidecar).LogError("retention-failure-diagnostic status=unhealthy");
                await notifications.PublishUpdateAsync(memoriesSidecar, snapshot => snapshot with
                {
                    State = new(KnownResourceStates.Exited, null),
                    ExitCode = 1,
                    Properties = [],
                }).ConfigureAwait(true);

                // While consumers are still active, every prepared credential must remain available.
                File.Exists(Path.Combine(failedRetention, "server.key")).ShouldBeTrue();
                File.Exists(Path.Combine(failedRetention, "password")).ShouldBeTrue();
                File.Exists(Path.Combine(failedRetention, "pgpass")).ShouldBeTrue();
                File.Exists(Path.Combine(failedRetention, "init.sql")).ShouldBeTrue();
                File.Exists(failedAccessPath).ShouldBeTrue();
                File.Exists(Path.Combine(failedRendered, "secrets.json")).ShouldBeTrue();
                File.Exists(Path.Combine(failedRendered, "telemetry-state.yaml")).ShouldBeTrue();
                File.Exists(Path.Combine(failedCredentials, "issuer.key")).ShouldBeTrue();

                await WaitForConditionAsync(() =>
                {
                    string consoleFile = Path.Combine(failedDiagnostics, "memories-dapr-cli.console.jsonl");
                    return File.Exists(consoleFile)
                        && File.ReadAllText(consoleFile).Contains("retention-failure-diagnostic status=unhealthy", StringComparison.Ordinal);
                }).ConfigureAwait(true);
            }

            // After consumers stop and the failed run host disposes, temporary private keys and credentials must be removed.
            File.Exists(Path.Combine(failedRetention, "server.key")).ShouldBeFalse();
            File.Exists(Path.Combine(failedRetention, "password")).ShouldBeFalse();
            File.Exists(Path.Combine(failedRetention, "pgpass")).ShouldBeFalse();
            File.Exists(Path.Combine(failedRetention, "init.sql")).ShouldBeFalse();
            File.Exists(failedAccessPath).ShouldBeFalse();
            File.Exists(Path.Combine(failedRendered, "secrets.json")).ShouldBeFalse();
            File.Exists(Path.Combine(failedRendered, "telemetry-state.yaml")).ShouldBeFalse();
            File.Exists(Path.Combine(failedCredentials, "issuer.key")).ShouldBeFalse();

            // Non-secret diagnostics and non-secret configuration/certificates must remain available for investigation.
            File.Exists(Path.Combine(failedRetention, "ca.pem")).ShouldBeTrue();
            File.Exists(Path.Combine(failedRetention, "server.crt")).ShouldBeTrue();
            File.Exists(Path.Combine(failedRetention, "pg_hba.conf")).ShouldBeTrue();
            File.Exists(Path.Combine(failedRetention, "gate.json")).ShouldBeTrue();
            File.Exists(Path.Combine(failedCredentials, "ca.crt")).ShouldBeTrue();
            File.Exists(Path.Combine(failedCredentials, "issuer.crt")).ShouldBeTrue();
            File.ReadAllText(failedRunDiagnosticNote).ShouldContain("g4: failed startup diagnostic line");
            File.Exists(Path.Combine(failedDiagnostics, "apphost.lifecycle.jsonl")).ShouldBeTrue();
            string memoriesConsole = File.ReadAllText(Path.Combine(failedDiagnostics, "memories-dapr-cli.console.jsonl"));
            memoriesConsole.ShouldContain("retention-failure-diagnostic status=unhealthy");
            memoriesConsole.ShouldNotContain("failed-app-token");
            memoriesConsole.ShouldNotContain("failed-dapr-token");

            // Another run's files must remain completely untouched.
            File.Exists(Path.Combine(siblingRetention, "server.key")).ShouldBeTrue();
            File.Exists(Path.Combine(siblingRetention, "password")).ShouldBeTrue();
            File.Exists(Path.Combine(siblingRetention, "pgpass")).ShouldBeTrue();
            File.Exists(Path.Combine(siblingRetention, "init.sql")).ShouldBeTrue();
            File.ReadAllText(siblingAccessPath).ShouldContain("sibling-app-token");
            File.Exists(Path.Combine(siblingRendered, "secrets.json")).ShouldBeTrue();
            File.Exists(Path.Combine(siblingRendered, "telemetry-state.yaml")).ShouldBeTrue();
            File.Exists(Path.Combine(siblingCredentials, "issuer.key")).ShouldBeTrue();
        }
        finally { CleanupDirectory(tempRoot); }
    }

    [Fact]
    public async Task RetentionComposeRunDisposedWithoutStartStillRemovesTemporarySecretsAsync()
    {
        string tempRoot = CreateTempDirectory("retention-dispose-no-start-");
        try
        {
            string workspace = Path.Combine(tempRoot, "workspace");
            CompositionRunPlan plan = await CreateRetentionPlanAsync(workspace, stateDirectory: null).ConfigureAwait(true);
            IDistributedApplicationBuilder builder = CreateBuilder(workspace);
            PlatformRetentionProfile? captured = null;
            PlatformAppModel.ComposeRun(builder, plan, CompositionSigningKey.Create(), null, options =>
            {
                PlatformCompositionOptions updated = WithEventStoreManifestOverrides(options);
                captured = updated.RetentionProfile;
                return updated;
            });
            string credentials = SeedSentryAndDaprFixture(builder, plan, 33300);

            string rendered = Path.Combine(workspace, "platform-components");
            string retention = Path.Combine(rendered, "retention");

            await using (DistributedApplication _ = builder.Build())
            {
                captured.ShouldNotBeNull().HasRegisteredProcessExitCleanup.ShouldBeTrue();
                File.Exists(Path.Combine(retention, "server.key")).ShouldBeTrue();
                File.Exists(Path.Combine(retention, "password")).ShouldBeTrue();
                File.Exists(Path.Combine(retention, "pgpass")).ShouldBeTrue();
                File.Exists(Path.Combine(retention, "init.sql")).ShouldBeTrue();
                File.Exists(Path.Combine(rendered, "secrets.json")).ShouldBeTrue();
                File.Exists(Path.Combine(rendered, "telemetry-state.yaml")).ShouldBeTrue();
                File.Exists(Path.Combine(credentials, "issuer.key")).ShouldBeTrue();
            }

            captured.ShouldNotBeNull().HasRegisteredProcessExitCleanup.ShouldBeFalse();

            File.Exists(Path.Combine(retention, "server.key")).ShouldBeFalse();
            File.Exists(Path.Combine(retention, "password")).ShouldBeFalse();
            File.Exists(Path.Combine(retention, "pgpass")).ShouldBeFalse();
            File.Exists(Path.Combine(retention, "init.sql")).ShouldBeFalse();
            File.Exists(Path.Combine(rendered, "secrets.json")).ShouldBeFalse();
            File.Exists(Path.Combine(rendered, "telemetry-state.yaml")).ShouldBeFalse();
            File.Exists(Path.Combine(credentials, "issuer.key")).ShouldBeFalse();

            File.Exists(Path.Combine(retention, "ca.pem")).ShouldBeTrue();
            File.Exists(Path.Combine(retention, "server.crt")).ShouldBeTrue();
            File.Exists(Path.Combine(retention, "pg_hba.conf")).ShouldBeTrue();
            File.Exists(Path.Combine(retention, "gate.json")).ShouldBeTrue();
        }
        finally { CleanupDirectory(tempRoot); }
    }

    [Fact]
    public async Task RetentionSecretCleanupRemovesSecretsOnApplicationStoppedBeforeHostDisposalAsync()
    {
        string tempRoot = CreateTempDirectory("retention-app-stopped-");
        try
        {
            string workspace = Path.Combine(tempRoot, "workspace");
            CompositionRunPlan plan = await CreateRetentionPlanAsync(workspace, stateDirectory: null).ConfigureAwait(true);
            PlatformRetentionProfile profile = PlatformRetentionProfile.Select(plan, Root).ShouldNotBeNull();
            string rendered = Path.Combine(workspace, "platform-components");
            string retention = Path.Combine(rendered, "retention");
            string certificates = Path.Combine(rendered, "dapr-credentials-stopped");
            Directory.CreateDirectory(certificates);
            profile.Prepare(rendered, CompositionPortAllocator.Allocate(1).Redis);
            profile.BindCertificateDirectory(certificates);
            profile.SensitiveValues.Count.ShouldBe(3);

            File.WriteAllText(Path.Combine(retention, "access.json"), "{\"memories\":{\"APP_API_TOKEN\":\"tok-a\",\"DAPR_API_TOKEN\":\"tok-b\"}}");
            File.WriteAllText(Path.Combine(rendered, "secrets.json"), "{\"access-telemetry-clock-key\":\"clock-key\"}");
            File.WriteAllText(Path.Combine(rendered, "telemetry-state.yaml"), profile.RenderComponent(["memories-access-telemetry"]));
            File.WriteAllText(Path.Combine(certificates, "ca.crt"), "ca-cert");
            File.WriteAllText(Path.Combine(certificates, "issuer.key"), "issuer-private-key");

            HostApplicationBuilder hostBuilder = Host.CreateApplicationBuilder();
            hostBuilder.Services.AddSingleton(services => new PlatformRetentionSecretCleanup(profile, services.GetService<IHostApplicationLifetime>()));
            hostBuilder.Services.AddSingleton<IHostedService>(services => services.GetRequiredService<PlatformRetentionSecretCleanup>());
            hostBuilder.Services.AddSingleton<Microsoft.Extensions.Options.IConfigureOptions<HostOptions>>(services => services.GetRequiredService<PlatformRetentionSecretCleanup>());

            using IHost host = hostBuilder.Build();
            await host.StartAsync(TestContext.Current.CancellationToken).ConfigureAwait(true);

            // Secrets stay intact while consumers are running.
            File.Exists(Path.Combine(retention, "server.key")).ShouldBeTrue();
            File.Exists(Path.Combine(retention, "password")).ShouldBeTrue();
            File.Exists(Path.Combine(retention, "pgpass")).ShouldBeTrue();
            File.Exists(Path.Combine(retention, "init.sql")).ShouldBeTrue();
            File.Exists(Path.Combine(retention, "access.json")).ShouldBeTrue();
            File.Exists(Path.Combine(rendered, "secrets.json")).ShouldBeTrue();
            File.Exists(Path.Combine(rendered, "telemetry-state.yaml")).ShouldBeTrue();
            File.Exists(Path.Combine(certificates, "issuer.key")).ShouldBeTrue();

            // Stopping the host triggers ApplicationStopped after all hosted consumers stop, before host.Dispose().
            await host.StopAsync(TestContext.Current.CancellationToken).ConfigureAwait(true);

            File.Exists(Path.Combine(retention, "server.key")).ShouldBeFalse();
            File.Exists(Path.Combine(retention, "password")).ShouldBeFalse();
            File.Exists(Path.Combine(retention, "pgpass")).ShouldBeFalse();
            File.Exists(Path.Combine(retention, "init.sql")).ShouldBeFalse();
            File.Exists(Path.Combine(retention, "access.json")).ShouldBeFalse();
            File.Exists(Path.Combine(rendered, "secrets.json")).ShouldBeFalse();
            File.Exists(Path.Combine(rendered, "telemetry-state.yaml")).ShouldBeFalse();
            File.Exists(Path.Combine(certificates, "issuer.key")).ShouldBeFalse();
            profile.SensitiveValues.ShouldBeEmpty();

            File.Exists(Path.Combine(retention, "ca.pem")).ShouldBeTrue();
            File.Exists(Path.Combine(retention, "server.crt")).ShouldBeTrue();
            File.Exists(Path.Combine(retention, "pg_hba.conf")).ShouldBeTrue();
            File.Exists(Path.Combine(retention, "gate.json")).ShouldBeTrue();
            File.Exists(Path.Combine(certificates, "ca.crt")).ShouldBeTrue();
        }
        finally { CleanupDirectory(tempRoot); }
    }

    [Fact]
    public async Task CleanupTemporarySecretsHandlesReadOnlyFilesSymlinksAndIdempotencyWithoutTouchingExternalTargetsAsync()
    {
        string tempRoot = CreateTempDirectory("retention-cleanup-edge-");
        try
        {
            string workspace = Path.Combine(tempRoot, "workspace");
            string externalDir = Path.Combine(tempRoot, "external");
            Directory.CreateDirectory(externalDir);
            string externalProtected = Path.Combine(externalDir, "other-run.key");
            File.WriteAllText(externalProtected, "do-not-delete-other-run-secret");

            CompositionRunPlan plan = await CreateRetentionPlanAsync(workspace, stateDirectory: null).ConfigureAwait(true);
            PlatformRetentionProfile profile = PlatformRetentionProfile.Select(plan, Root).ShouldNotBeNull();
            string rendered = Path.Combine(workspace, "platform-components");
            string retention = Path.Combine(rendered, "retention");
            profile.Prepare(rendered, CompositionPortAllocator.Allocate(1).Redis);

            // Read-only secret file must still be removed.
            string serverKey = Path.Combine(retention, "server.key");
            File.SetAttributes(serverKey, FileAttributes.ReadOnly);

            // Symlink at access.json must unlink only the link, leaving externalProtected intact.
            string accessLink = Path.Combine(retention, "access.json");
            if (!OperatingSystem.IsWindows())
                File.CreateSymbolicLink(accessLink, externalProtected);
            else
                File.WriteAllText(accessLink, "{\"memories\":{\"APP_API_TOKEN\":\"tok\",\"DAPR_API_TOKEN\":\"tok\"}}");

            profile.CleanupTemporarySecrets();
            // Calling cleanup repeatedly when files are already absent must remain idempotent.
            Should.NotThrow(() => profile.CleanupTemporarySecrets());

            File.Exists(serverKey).ShouldBeFalse();
            File.Exists(Path.Combine(retention, "password")).ShouldBeFalse();
            File.Exists(Path.Combine(retention, "pgpass")).ShouldBeFalse();
            File.Exists(Path.Combine(retention, "init.sql")).ShouldBeFalse();
            File.Exists(accessLink).ShouldBeFalse();
            new FileInfo(accessLink).LinkTarget.ShouldBeNull();
            File.ReadAllText(externalProtected).ShouldBe("do-not-delete-other-run-secret");

            // Symlinked retention directory must never be traversed.
            if (!OperatingSystem.IsWindows())
            {
                string externalRetentionTarget = Path.Combine(tempRoot, "external-retention-target");
                Directory.CreateDirectory(externalRetentionTarget);
                string externalTargetKey = Path.Combine(externalRetentionTarget, "server.key");
                File.WriteAllText(externalTargetKey, "foreign-target-key");

                Directory.Delete(retention, recursive: true);
                Directory.CreateSymbolicLink(retention, externalRetentionTarget);
                profile.CleanupTemporarySecrets();
                File.ReadAllText(externalTargetKey).ShouldBe("foreign-target-key");
                Directory.Delete(retention, recursive: false);
            }
        }
        finally { CleanupDirectory(tempRoot); }
    }

    [Fact]
    public async Task ObserveAsyncFailureBeforeReturnDoesNotLeaveAccessJsonOnDiskAsync()
    {
        OperatingSystem.IsLinux().ShouldBeTrue("PlatformRetentionProfile.ObserveAsync requires Linux.");

        string tempRoot = CreateTempDirectory("retention-observe-fail-access-");
        try
        {
            string workspace = Path.Combine(tempRoot, "workspace");
            string rendered = Path.Combine(workspace, "platform-components");
            CompositionRunPlan plan = await CreateRetentionPlanAsync(workspace, stateDirectory: null).ConfigureAwait(true);
            PlatformRetentionProfile profile = PlatformRetentionProfile.Select(plan, Root).ShouldNotBeNull();
            profile.Prepare(rendered, 54321);

            IDistributedApplicationBuilder builder = CreateBuilder(workspace);
            IResourceBuilder<ExecutableResource> memories = builder.AddExecutable("memories", "dotnet", workspace).WithHttpEndpoint(port: 34001, name: "http");
            EndpointAnnotation endpoint = memories.Resource.Annotations.OfType<EndpointAnnotation>().Single(annotation => annotation.Name == "http");
            endpoint.AllocatedEndpoint = new AllocatedEndpoint(endpoint, "127.0.0.1", 34001);
            profile.Track(memories.Resource, 35001, new Dictionary<string, string>(StringComparer.Ordinal)
            {
                ["APP_API_TOKEN"] = "observe-fail-app-token",
                ["DAPR_API_TOKEN"] = "observe-fail-dapr-token",
            });

            string unapprovedDigest = "sha256:" + new string('f', 64);
            string loadedImageId = "sha256:" + new string('2', 64);
            profile.ProcessRunner = (start, _, _) =>
            {
                string[] args = [.. start.ArgumentList];
                if (args[0] == "inspect")
                {
                    return Task.FromResult(new CompositionProcessResult(true, 0, JsonSerializer.Serialize(new[]
                    {
                        new
                        {
                            Id = new string('1', 64),
                            Image = loadedImageId,
                            Config = new
                            {
                                Image = PlatformRetentionProfile.PostgresImage,
                                Labels = new Dictionary<string, string>(StringComparer.Ordinal)
                                {
                                    [CompositionEnvironment.ContainerRunLabel] = plan.RunId,
                                },
                            },
                        },
                    }), false));
                }

                return Task.FromResult(new CompositionProcessResult(true, 0, JsonSerializer.Serialize(new[]
                {
                    new
                    {
                        Id = loadedImageId,
                        RepoDigests = new[] { "postgres@" + unapprovedDigest },
                    },
                }), false));
            };

            await using DistributedApplication app = builder.Build();
            InvalidDataException refusal = await Should.ThrowAsync<InvalidDataException>(
                () => profile.ObserveAsync(app.Services, TestContext.Current.CancellationToken)).ConfigureAwait(true);
            refusal.Message.ShouldBe("The loaded PostgreSQL image does not bind the approved digest.");

            File.Exists(Path.Combine(rendered, "retention", "access.json")).ShouldBeFalse();
        }
        finally { CleanupDirectory(tempRoot); }
    }

    [Fact]
    public async Task ObserveAsyncIncompleteObservationDoesNotWriteAccessJsonAsync()
    {
        OperatingSystem.IsLinux().ShouldBeTrue("PlatformRetentionProfile.ObserveAsync requires Linux.");

        string tempRoot = CreateTempDirectory("retention-observe-incomplete-access-");
        try
        {
            string workspace = Path.Combine(tempRoot, "workspace");
            string rendered = Path.Combine(workspace, "platform-components");
            CompositionRunPlan plan = await CreateRetentionPlanAsync(workspace, stateDirectory: null).ConfigureAwait(true);
            PlatformRetentionProfile profile = PlatformRetentionProfile.Select(plan, Root).ShouldNotBeNull();
            profile.Prepare(rendered, 54321);

            IDistributedApplicationBuilder builder = CreateBuilder(workspace);
            IResourceBuilder<ExecutableResource> memories = builder.AddExecutable("memories", "dotnet", workspace).WithHttpEndpoint(port: 34011, name: "http");
            EndpointAnnotation endpoint = memories.Resource.Annotations.OfType<EndpointAnnotation>().Single(annotation => annotation.Name == "http");
            endpoint.AllocatedEndpoint = new AllocatedEndpoint(endpoint, "127.0.0.1", 34011);
            profile.Track(memories.Resource, 35011, new Dictionary<string, string>(StringComparer.Ordinal)
            {
                ["APP_API_TOKEN"] = "incomplete-app-token",
                ["DAPR_API_TOKEN"] = "incomplete-dapr-token",
            });
            profile.ProcessRunner = (_, _, _) => Task.FromResult(new CompositionProcessResult(true, 1, string.Empty, false));

            await using DistributedApplication app = builder.Build();
            CompositionTestObservation observation = await profile.ObserveAsync(app.Services, TestContext.Current.CancellationToken).ConfigureAwait(true);

            observation.IsComplete.ShouldBeFalse();
            observation.AccessPath.ShouldBeNull();
            File.Exists(Path.Combine(rendered, "retention", "access.json")).ShouldBeFalse();
        }
        finally { CleanupDirectory(tempRoot); }
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task ObserveAsyncDoesNotRecreateAccessJsonAfterCleanupOrCancellationAsync(bool cancelInsteadOfCleanup)
    {
        OperatingSystem.IsLinux().ShouldBeTrue("PlatformRetentionProfile.ObserveAsync requires Linux.");

        string tempRoot = CreateTempDirectory("retention-observe-race-");
        try
        {
            string workspace = Path.Combine(tempRoot, "workspace");
            string rendered = Path.Combine(workspace, "platform-components");
            string procRoot = Path.Combine(tempRoot, "proc");
            string candidateRoot = Path.Combine(tempRoot, "platform", "references", "Hexalith.Memories");
            string candidateBin = Path.Combine(candidateRoot, "bin");
            Directory.CreateDirectory(procRoot);
            Directory.CreateDirectory(candidateBin);

            string platformRoot = Path.Combine(tempRoot, "platform");
            string daprHome = Path.Combine(tempRoot, "dapr-home");
            string daprBinDir = Path.Combine(daprHome, ".dapr", "bin");
            Directory.CreateDirectory(daprBinDir);
            string daprdPath = Path.Combine(daprBinDir, "daprd");
            await File.WriteAllBytesAsync(daprdPath, Encoding.UTF8.GetBytes("synthetic-daprd"), TestContext.Current.CancellationToken).ConfigureAwait(true);

            DateTimeOffset now = DateTimeOffset.UtcNow;
            SourceMapping mapping = new(WorkspaceMode.Source, platformRoot, "memories", [new SourceMappingEntry("Hexalith.Memories", "source", candidateRoot)], HasGit: false);
            CompositionRunPlan plan = CompositionRunPlanFactory.Create(
                CompositionRunPlanFactory.NewRunId(),
                workspace,
                daprHome,
                CompositionPortAllocator.Allocate(1),
                [],
                [],
                mapping,
                [Path.Combine(candidateRoot, "module", "hexalith.module-manifest.v2.json")],
                "memories",
                typeof(PlatformAppModel).Assembly.Location) with
            {
                SelectedTest = new("memories", "functional-retention", "python3", "tools/verify-access-telemetry-lifecycle.py", new string('a', 64), new string('b', 64), 14400, 900, now, now.AddHours(4), now.AddHours(4), "source")
                {
                    DaprRuntimeVersion = "1.18.1",
                },
            };

            PlatformRetentionProfile profile = PlatformRetentionProfile.Select(plan, platformRoot).ShouldNotBeNull();
            profile.Prepare(rendered, 54321);
            profile.ProcRoot = procRoot;

            IDistributedApplicationBuilder builder = CreateBuilder(workspace);
            (string Name, string EntryDll, int HttpPort, int DaprPort, int AppPid, int SidecarPid)[] services =
            [
                ("memories", "Hexalith.Memories.Server.dll", 34101, 35101, 1101, 2101),
                ("memories-access-telemetry-clock", "Hexalith.Memories.AccessTelemetry.Clock.dll", 34102, 35102, 1102, 2102),
                ("memories-access-telemetry", "Hexalith.Memories.AccessTelemetry.dll", 34103, 35103, 1103, 2103),
            ];
            Dictionary<string, ExecutableResource> appResources = new(StringComparer.Ordinal);
            Dictionary<string, ExecutableResource> sidecarResources = new(StringComparer.Ordinal);
            foreach (var service in services)
            {
                string dllPath = Path.Combine(candidateBin, service.EntryDll);
                await File.WriteAllBytesAsync(dllPath, Encoding.UTF8.GetBytes("dll-" + service.Name), TestContext.Current.CancellationToken).ConfigureAwait(true);

                IResourceBuilder<ExecutableResource> appRes = builder.AddExecutable(service.Name, "dotnet", candidateRoot).WithHttpEndpoint(port: service.HttpPort, name: "http");
                EndpointAnnotation ep = appRes.Resource.Annotations.OfType<EndpointAnnotation>().Single(annotation => annotation.Name == "http");
                ep.AllocatedEndpoint = new AllocatedEndpoint(ep, "127.0.0.1", service.HttpPort);
                profile.Track(appRes.Resource, service.DaprPort, new Dictionary<string, string>(StringComparer.Ordinal)
                {
                    ["APP_API_TOKEN"] = "race-app-" + service.Name,
                    ["DAPR_API_TOKEN"] = "race-dapr-" + service.Name,
                });
                appResources[service.Name] = appRes.Resource;
                sidecarResources[service.Name] = builder.AddExecutable(service.Name + "-dapr-cli", "daprd", tempRoot).Resource;

                WriteMinimalProc(procRoot, service.AppPid, FormatMapsLine(dllPath),
                [
                    "retentionSeconds=3600",
                    "AccessTelemetryLifecycle__Retention=01:00:00",
                    "AccessTelemetryLifecycle__ComponentProfileHash=" + profile.ProfileHash,
                ], exeTarget: null);
                WriteMinimalProc(procRoot, service.SidecarPid, mapsLine: null, environ: null, exeTarget: daprdPath);
            }

            string approvedDigest = PlatformRetentionProfile.PostgresImage.Split('@')[1];
            string loadedImageId = "sha256:" + new string('2', 64);
            profile.ProcessRunner = (start, _, _) =>
            {
                string[] args = [.. start.ArgumentList];
                if (args[0] == "inspect")
                {
                    return Task.FromResult(new CompositionProcessResult(true, 0, JsonSerializer.Serialize(new[]
                    {
                        new
                        {
                            Id = new string('1', 64),
                            Image = loadedImageId,
                            Config = new
                            {
                                Image = PlatformRetentionProfile.PostgresImage,
                                Labels = new Dictionary<string, string>(StringComparer.Ordinal)
                                {
                                    [CompositionEnvironment.ContainerRunLabel] = plan.RunId,
                                },
                            },
                        },
                    }), false));
                }

                if (args[0] == "image")
                {
                    return Task.FromResult(new CompositionProcessResult(true, 0, JsonSerializer.Serialize(new[]
                    {
                        new
                        {
                            Id = loadedImageId,
                            RepoDigests = new[] { "postgres@" + approvedDigest },
                        },
                    }), false));
                }

                return Task.FromResult(new CompositionProcessResult(true, 0, "180006|t|TLSv1.3|telemetry_observer|on\n", false));
            };

            using CancellationTokenSource cancellation = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
            profile.RuntimeArtifactVerifier = (_, _, _, _) =>
            {
                // Simulate AppHostRunner timing out its 3s drain and triggering cleanup or cancellation
                // while synchronous OCI runtime verification is still running.
                if (cancelInsteadOfCleanup)
                    cancellation.Cancel();
                else
                    profile.CleanupTemporarySecrets();
                return true;
            };

            await using DistributedApplication app = builder.Build();
            ResourceNotificationService notifications = app.Services.GetRequiredService<ResourceNotificationService>();
            foreach (var service in services)
            {
                await notifications.PublishUpdateAsync(appResources[service.Name], snapshot => snapshot with { Properties = [new("executable.pid", service.AppPid)] }).ConfigureAwait(true);
                await notifications.PublishUpdateAsync(sidecarResources[service.Name], snapshot => snapshot with { Properties = [new("executable.pid", service.SidecarPid)] }).ConfigureAwait(true);
            }

            if (cancelInsteadOfCleanup)
            {
                _ = await Should.ThrowAsync<OperationCanceledException>(
                    () => profile.ObserveAsync(app.Services, cancellation.Token)).ConfigureAwait(true);
            }
            else
            {
                CompositionTestObservation observation = await profile.ObserveAsync(app.Services, cancellation.Token).ConfigureAwait(true);
                observation.IsComplete.ShouldBeTrue();
                observation.AccessPath.ShouldBeNull();
            }

            File.Exists(Path.Combine(rendered, "retention", "access.json")).ShouldBeFalse();
        }
        finally { CleanupDirectory(tempRoot); }
    }

    [Fact]
    public async Task PreflightComposeWithoutHostBuildRegistersProcessExitFallbackClearedByCleanupAsync()
    {
        string tempRoot = CreateTempDirectory("retention-preflight-fallback-");
        try
        {
            string workspace = Path.Combine(tempRoot, "workspace");
            CompositionRunPlan plan = await CreateRetentionPlanAsync(workspace, stateDirectory: null).ConfigureAwait(true);
            IDistributedApplicationBuilder builder = CreateBuilder(workspace);
            PlatformRetentionProfile? captured = null;
            PlatformAppModel.ComposeRun(builder, plan, CompositionSigningKey.Create(), null, options =>
            {
                PlatformCompositionOptions updated = WithEventStoreManifestOverrides(options);
                captured = updated.RetentionProfile;
                return updated;
            });

            PlatformRetentionProfile profile = captured.ShouldNotBeNull();
            string rendered = Path.Combine(workspace, "platform-components");
            string retention = Path.Combine(rendered, "retention");

            // Mirror AppHostRunner --validate-platform returning 0 without building the host:
            // the ProcessExit fallback is armed and cleans up temporary secrets without leaking delegates.
            profile.HasRegisteredProcessExitCleanup.ShouldBeTrue();
            File.Exists(Path.Combine(retention, "server.key")).ShouldBeTrue();
            File.Exists(Path.Combine(rendered, "secrets.json")).ShouldBeTrue();
            File.Exists(Path.Combine(rendered, "telemetry-state.yaml")).ShouldBeTrue();

            profile.CleanupTemporarySecrets();

            profile.HasRegisteredProcessExitCleanup.ShouldBeFalse();
            File.Exists(Path.Combine(retention, "server.key")).ShouldBeFalse();
            File.Exists(Path.Combine(retention, "password")).ShouldBeFalse();
            File.Exists(Path.Combine(retention, "pgpass")).ShouldBeFalse();
            File.Exists(Path.Combine(retention, "init.sql")).ShouldBeFalse();
            File.Exists(Path.Combine(rendered, "secrets.json")).ShouldBeFalse();
            File.Exists(Path.Combine(rendered, "telemetry-state.yaml")).ShouldBeFalse();
        }
        finally { CleanupDirectory(tempRoot); }
    }

    private static void WriteMinimalProc(string procRoot, int pid, string? mapsLine, string[]? environ, string? exeTarget)
    {
        string pidText = pid.ToString(CultureInfo.InvariantCulture);
        string processDir = Path.Combine(procRoot, pidText);
        string taskDir = Path.Combine(processDir, "task", pidText);
        Directory.CreateDirectory(taskDir);
        File.WriteAllText(Path.Combine(taskDir, "children"), string.Empty);
        File.WriteAllLines(Path.Combine(processDir, "maps"), mapsLine is null ? [] : [mapsLine]);
        if (environ is not null)
            File.WriteAllBytes(Path.Combine(processDir, "environ"), Encoding.UTF8.GetBytes(string.Join('\0', environ) + "\0"));
        if (exeTarget is not null)
            File.CreateSymbolicLink(Path.Combine(processDir, "exe"), exeTarget);
    }

    private static string FormatMapsLine(string filePath)
    {
        using FileStream stream = new(filePath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);
        int statusCode = Statx(stream.SafeFileHandle.DangerousGetHandle().ToInt32(), string.Empty, 0x1000, 0x7ff, out StatxStatus status);
        statusCode.ShouldBe(0);
        return $"00400000-00401000 r-xp 00000000 {status.Major:x2}:{status.Minor:x2} {status.Inode.ToString(CultureInfo.InvariantCulture)} {filePath}";
    }

    [DefaultDllImportSearchPaths(DllImportSearchPath.SafeDirectories)]
    [System.Diagnostics.CodeAnalysis.SuppressMessage("Interoperability", "SYSLIB1054", Justification = "Explicit Linux statx layout mirrors PlatformMappedArtifact without unsafe code.")]
    [System.Diagnostics.CodeAnalysis.SuppressMessage("Security", "CA2101", Justification = "The fixed empty pathname is explicitly UTF-8.")]
    [DllImport("libc", EntryPoint = "statx", SetLastError = true)]
    private static extern int Statx(int descriptor, [MarshalAs(UnmanagedType.LPUTF8Str)] string path, int flags, uint mask, out StatxStatus status);

    [StructLayout(LayoutKind.Explicit, Size = 256)]
    private struct StatxStatus
    {
        [FieldOffset(32)] internal ulong Inode;
        [FieldOffset(136)] internal uint Major;
        [FieldOffset(140)] internal uint Minor;
    }

    private static IDistributedApplicationBuilder CreateBuilder(string workspace)
    {
        IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
        {
            Args = [],
            AssemblyName = typeof(PlatformRetentionSecretCleanupTests).Assembly.GetName().Name,
            DisableDashboard = true,
            AllowUnsecuredTransport = true,
        });
        builder.Environment.EnvironmentName = Environments.Development;
        builder.Configuration["DcpPublisher:CliPath"] = Path.Combine(workspace, "test-dcp-not-started");
        builder.Configuration["DcpPublisher:DashboardPath"] = Path.Combine(workspace, "test-dashboard-not-started");
        builder.AddDapr(options => options.EnableTelemetry = false);
        return builder;
    }

    private static async Task<CompositionRunPlan> CreateRetentionPlanAsync(string workspace, string? stateDirectory)
    {
        SourceMappingEntry[] entries = Directory.GetDirectories(Path.Combine(Root, "references"), "Hexalith.*")
            .Where(path => Path.GetFileName(path) != "Hexalith.Parties")
            .Select(path => new SourceMappingEntry(Path.GetFileName(path), "source", PlatformTestRepository.ReferenceRoot(Root, Path.GetFileName(path))))
            .Concat([new SourceMappingEntry("Hexalith.Platform", "source", Root)])
            .ToArray();
        SourceMapping mapping = new(WorkspaceMode.Source, Root, "Hexalith.Platform", entries, true);
        DateTimeOffset now = DateTimeOffset.UtcNow;
        CompositionRunPlan plan = CompositionRunPlanFactory.Create(
            CompositionRunPlanFactory.NewRunId(),
            workspace,
            workspace,
            CompositionPortAllocator.Allocate(3),
            [],
            [],
            mapping,
            [Path.Combine(Root, "references", "Hexalith.Memories", "module", "hexalith.module-manifest.v2.json")],
            "memories",
            typeof(PlatformAppModel).Assembly.Location) with
        {
            SelectedTest = new("memories", "functional-retention", "python3", "tools/verify-access-telemetry-lifecycle.py", new string('a', 64), new string('b', 64), 14400, 900, now, now.AddHours(4), now.AddHours(4), "source")
            {
                DaprRuntimeVersion = "1.18.1",
            },
            DaprHome = Path.Combine(workspace, "dapr-home"),
            ResourceClaimStateDirectory = stateDirectory,
        };
        await CompositionDaprComponentRenderer.WriteAsync(plan, TestContext.Current.CancellationToken).ConfigureAwait(true);
        return plan;
    }

    private static string SeedSentryAndDaprFixture(IDistributedApplicationBuilder builder, CompositionRunPlan plan, int baseAppPort)
    {
        string credentials = builder.Resources.Single(resource => resource.Name == "dapr-sentry")
            .Annotations.OfType<ContainerMountAnnotation>()
            .Single(mount => mount.Target == "/var/run/dapr/credentials").Source!;
        Directory.CreateDirectory(Path.Combine(plan.DaprHome, ".dapr", "bin"));
        File.WriteAllText(Path.Combine(plan.DaprHome, ".dapr", "bin", OperatingSystem.IsWindows() ? "daprd.exe" : "daprd"), "model fixture");
        foreach (string file in new[] { "ca.crt", "issuer.crt", "issuer.key" })
            File.WriteAllText(Path.Combine(credentials, file), "fixture-" + file);
        int port = baseAppPort;
        foreach (IResource application in builder.Resources.Where(resource => resource.Annotations.OfType<PlatformServerAnnotation>().Any()))
            foreach (EndpointAnnotation endpoint in application.Annotations.OfType<EndpointAnnotation>())
                endpoint.AllocatedEndpoint = new AllocatedEndpoint(endpoint, "127.0.0.1", endpoint.Port ?? port++);
        return credentials;
    }

    private static PlatformCompositionOptions WithEventStoreManifestOverrides(PlatformCompositionOptions options) =>
        options with
        {
            Configuration = new Dictionary<string, string>(options.Configuration, StringComparer.Ordinal)
            {
                ["eventstore/gateway/EventStore:OperationalStateStoreComponentPath"] = string.Empty,
                ["eventstore/gateway/EventStore:ResiliencyConfigPath"] = string.Empty,
            },
        };

    private static async Task WaitForConditionAsync(Func<bool> condition)
    {
        long start = Stopwatch.GetTimestamp();
        while (!condition())
        {
            if (Stopwatch.GetElapsedTime(start) > TimeSpan.FromSeconds(5))
                throw new TimeoutException("Expected retention diagnostic condition was not met.");
            await Task.Delay(10, TestContext.Current.CancellationToken).ConfigureAwait(true);
        }
    }

    private static string CreateTempDirectory(string prefix)
    {
        string path = Path.Combine(Path.GetTempPath(), prefix + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(path);
        return path;
    }

    private static void CleanupDirectory(string path)
    {
        if (!Directory.Exists(path)) return;
        foreach (string file in Directory.EnumerateFiles(path, "*", SearchOption.AllDirectories))
        {
            FileAttributes attributes = File.GetAttributes(file);
            if ((attributes & FileAttributes.ReparsePoint) == 0 && (attributes & FileAttributes.ReadOnly) != 0)
                File.SetAttributes(file, attributes & ~FileAttributes.ReadOnly);
        }

        Directory.Delete(path, recursive: true);
    }
}
