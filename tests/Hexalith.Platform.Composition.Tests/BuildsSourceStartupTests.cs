namespace Hexalith.Platform.Composition.Tests;

using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using Hexalith.Builds.Tooling.Diagnostics;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Hexalith.Platform.Composition;
using Shouldly;

public sealed class BuildsSourceStartupTests
{
    private static readonly string[] _eventStoreServers = ["eventstore"];
    private static readonly string[] _memoriesServers =
    [
        "eventstore",
        "memories",
        "memories-domain-service",
        "memories-access-telemetry-clock",
        "memories-access-telemetry",
    ];
    private static readonly string[] _tenantsServers =
    [
        "eventstore",
        "tenants",
        "tenants-api",
        "memories",
        "memories-domain-service",
        "memories-access-telemetry-clock",
        "memories-access-telemetry",
    ];

    [Theory]
    [InlineData("eventstore")]
    [InlineData("memories")]
    [InlineData("mcpcli")]
    [InlineData("tenants")]
    public async Task ReferenceSelectionsComposeExpectedProjectResourcesOfflineAsync(string activeModule)
    {
        string root = PlatformTestRepository.Root;
        string manifest = Path.Combine(root, "references", PlatformServerBindings.Repository(activeModule), "module", "hexalith.module-manifest.v2.json");
        SourceMapping mapping = await WorkspaceRootResolver.ResolveAsync(manifest, WorkspaceMode.Source, TestContext.Current.CancellationToken).ConfigureAwait(true);
        string workspace = Path.Combine(Path.GetTempPath(), "platform-builds-smoke-offline-" + Guid.NewGuid().ToString("N"));
        try
        {
            CompositionRunPlan plan = CompositionRunPlanFactory.Create(
                CompositionRunPlanFactory.NewRunId(),
                workspace,
                Path.Combine(workspace, "dapr-home"),
                CompositionPortAllocator.Allocate(1),
                [],
                [],
                mapping,
                [manifest],
                activeModule);
            await CompositionDaprComponentRenderer.WriteAsync(plan, TestContext.Current.CancellationToken).ConfigureAwait(true);
            IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions { DisableDashboard = true, AllowUnsecuredTransport = true });
            builder.Environment.EnvironmentName = "Development";
            PlatformAppModel.ComposeRun(builder, plan, CompositionSigningKey.Create(), null);
            builder.Resources.OfType<ProjectResource>().Select(resource => resource.Name).Order(StringComparer.Ordinal)
                .ShouldBe(ExpectedServers(activeModule).Order(StringComparer.Ordinal));
            builder.Resources.ShouldNotContain(resource => resource.Name.Contains("admin", StringComparison.Ordinal));
        }
        finally
        {
            if (Directory.Exists(workspace)) Directory.Delete(workspace, recursive: true);
        }
    }

    [Fact]
    public async Task CleanupPreservesWorkspaceAndPrimaryFailureOnErrorAndDeletesOnSuccessAsync()
    {
        static CompositionDownResult Ok() => new(new ToolCommandResult("completed", ToolOutcome.Passed(), []), new CompositionRunResources([], []));
        static CompositionDownResult Incomplete() => new(new ToolCommandResult("completed", ToolOutcome.Passed(), []), new CompositionRunResources(["leftover-container"], []));

        // 1. Success path deletes workspace completely.
        string successWorkspace = Path.Combine(Path.GetTempPath(), "platform-smoke-cleanup-ok-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(Path.Combine(successWorkspace, "state"));
        List<string> cleaned = [];
        try
        {
            await CleanupAfterRunAsync(
                successWorkspace,
                session: null,
                runId: "11111111111111111111111111111111",
                primaryFailure: null,
                downSessionAsync: _ => Task.FromResult(Ok()),
                downRunIdAsync: id => { cleaned.Add(id); return Task.FromResult(Ok()); });
            cleaned.ShouldBe(["11111111111111111111111111111111"]);
            Directory.Exists(successWorkspace).ShouldBeFalse();
        }
        finally
        {
            if (Directory.Exists(successWorkspace)) Directory.Delete(successWorkspace, recursive: true);
        }

        // 2. Startup failure preserves workspace diagnostics and tears down both returned and persisted run IDs.
        string failedWorkspace = Path.Combine(Path.GetTempPath(), "platform-smoke-cleanup-fail-" + Guid.NewGuid().ToString("N"));
        string returnedRunId = "22222222222222222222222222222222";
        string persistedRunId = "33333333333333333333333333333333";
        string diagnosticsFile = Path.Combine(failedWorkspace, "state", "diagnostics", returnedRunId, "readiness-progress.json");
        Directory.CreateDirectory(Path.GetDirectoryName(diagnosticsFile)!);
        File.WriteAllText(diagnosticsFile, "{\"unready\":[\"eventstore\"]}");
        File.WriteAllText(Path.Combine(failedWorkspace, "apphost.log"), "observed");
        File.WriteAllText(Path.Combine(failedWorkspace, "state", persistedRunId + ".json"), "{}");
        cleaned.Clear();
        try
        {
            await CleanupAfterRunAsync(
                failedWorkspace,
                session: null,
                runId: returnedRunId,
                primaryFailure: new InvalidOperationException("HXR021 startup unready"),
                downSessionAsync: _ => Task.FromResult(Ok()),
                downRunIdAsync: id => { cleaned.Add(id); return Task.FromResult(Ok()); });
            cleaned.ShouldBe([returnedRunId, persistedRunId]);
            File.Exists(diagnosticsFile).ShouldBeTrue();
            File.Exists(Path.Combine(failedWorkspace, "apphost.log")).ShouldBeTrue();
        }
        finally
        {
            if (Directory.Exists(failedWorkspace)) Directory.Delete(failedWorkspace, recursive: true);
        }

        // 3. Startup failure plus cleanup error preserves both exceptions (never masking primaryFailure) and retains workspace.
        string doubleFailWorkspace = Path.Combine(Path.GetTempPath(), "platform-smoke-cleanup-both-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(Path.Combine(doubleFailWorkspace, "state"));
        string maskedRunId = "44444444444444444444444444444444";
        File.WriteAllText(Path.Combine(doubleFailWorkspace, "state", maskedRunId + ".json"), "{}");
        InvalidOperationException primary = new("primary startup failure");
        try
        {
            AggregateException combined = await Should.ThrowAsync<AggregateException>(() => CleanupAfterRunAsync(
                doubleFailWorkspace,
                session: null,
                runId: null,
                primaryFailure: primary,
                downSessionAsync: _ => Task.FromResult(Ok()),
                downRunIdAsync: _ => Task.FromResult(Incomplete())));
            combined.InnerExceptions.ShouldContain(primary);
            combined.InnerExceptions.Count.ShouldBe(2);
            Directory.Exists(doubleFailWorkspace).ShouldBeTrue();
        }
        finally
        {
            if (Directory.Exists(doubleFailWorkspace)) Directory.Delete(doubleFailWorkspace, recursive: true);
        }
    }

    [Fact]
    public Task TechnicalEventStoreStartsThroughTheRealBuildsEngineAsync() => StartSelectionAsync("eventstore", _eventStoreServers);

    [Fact]
    public Task TechnicalMemoriesStartsThroughTheRealBuildsEngineAsync() => StartSelectionAsync("memories", _memoriesServers);

    [Fact]
    public Task TechnicalMcpCliStartsThroughTheRealBuildsEngineAsync() => StartSelectionAsync("mcpcli", _eventStoreServers);

    [Fact]
    public Task DomainTenantsStartsThroughTheRealBuildsEngineAsync() => StartSelectionAsync("tenants", _tenantsServers);

    private static string[] ExpectedServers(string activeModule) => activeModule switch
    {
        "eventstore" => _eventStoreServers,
        "mcpcli" => _eventStoreServers,
        "memories" => _memoriesServers,
        "tenants" => _tenantsServers,
        _ => throw new ArgumentOutOfRangeException(nameof(activeModule), activeModule, "Unknown Builds source startup selection."),
    };

    private static async Task StartSelectionAsync(string activeModule, string[] expectedServers)
    {
        if (Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_BUILDS_LIVE_SMOKE") != "1") Assert.Skip("Set HEXALITH_PLATFORM_BUILDS_LIVE_SMOKE=1 and HEXALITH_DAPR_HOME to run the real Builds v2 source path.");
        string root = PlatformTestRepository.Root;
        string manifest = Path.Combine(root, "references", PlatformServerBindings.Repository(activeModule), "module", "hexalith.module-manifest.v2.json");
        SourceMapping mapping = await WorkspaceRootResolver.ResolveAsync(manifest, WorkspaceMode.Source, TestContext.Current.CancellationToken).ConfigureAwait(true);
        string workspace = Path.Combine(Path.GetTempPath(), "platform-builds-smoke-" + Guid.NewGuid().ToString("N"));
        string log = Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_BUILDS_SMOKE_LOG") ?? Path.Combine(workspace, "apphost.log");
        using PlatformPublishedValidationRuntime.LiveRunnerTooling runner = PlatformPublishedValidationRuntime.ResolveLiveRunner(root);
        CompositionEngine engine = new(new CompositionEngineOptions(
            runner.AppHostPath,
            typeof(CompositionEngine).Assembly.Location)
        {
            AspireCommand = Environment.GetEnvironmentVariable("HEXALITH_ASPIRE_CLI") ?? "aspire",
            SourceMapping = mapping,
            DaprHome = Environment.GetEnvironmentVariable("HEXALITH_DAPR_HOME"),
            StateDirectory = Path.Combine(workspace, "state"),
            WorkspaceRoot = Path.Combine(workspace, "runs"),
            AppHostLogPath = log,
        });
        CompositionRunSession? session = null;
        string? runId = null;
        Exception? primaryFailure = null;
        try
        {
            CompositionStartResult started = await engine.StartAsync(manifest, TestContext.Current.CancellationToken).ConfigureAwait(true);
            session = started.Session;
            runId = started.RunId;
            string diagnostics = string.Join(Environment.NewLine, started.Result.Diagnostics.Select(diagnostic => diagnostic.RuleId + ": " + diagnostic.Message));
            if (!started.IsReady && File.Exists(log)) diagnostics += Environment.NewLine + string.Join(Environment.NewLine, File.ReadLines(log).TakeLast(80));
            started.IsReady.ShouldBeTrue(diagnostics);
            session.ShouldNotBeNull();
            session.Plan.IsPlatformComposition.ShouldBeTrue();
            session.Plan.PlatformActiveModule.ShouldBe(activeModule);
            session.Plan.SourceMapping!.ContentHash.ShouldBe(mapping.ContentHash);
            session.Plan.Modules.ShouldBeEmpty();
            File.Exists(session.Plan.PlatformModelAssemblyPath).ShouldBeTrue();
            session.Readiness.Resources.Where(resource => resource.Kind == "project").Select(resource => resource.Name).OrderBy(name => name, StringComparer.Ordinal)
                .ShouldBe(expectedServers.OrderBy(name => name, StringComparer.Ordinal));
            foreach (string server in expectedServers)
            {
                session.Readiness.Resources.ShouldContain(resource => resource.Name == server && resource.State == "Healthy");
            }
            session.Readiness.Resources.ShouldNotContain(resource => resource.Name.Contains("admin", StringComparison.Ordinal));
            if (activeModule == "mcpcli")
            {
                // McpCli declares no server: the run builds the mapped checkout in Debug into the run workspace instead.
                session.Plan.McpCliToolPath.ShouldBe(Path.Combine(session.Plan.Workspace, "tools", "mcpcli", "bin", "Hexalith.McpCli", "debug", "Hexalith.McpCli.dll"));
                File.Exists(session.Plan.McpCliToolPath).ShouldBeTrue();
                started.Result.Diagnostics.ShouldContain(diagnostic => diagnostic.RuleId == "HXI010" && diagnostic.Field == "mcpcli" && diagnostic.Message.Contains(session.Plan.McpCliToolPath!, StringComparison.Ordinal));
            }
            else
            {
                session.Plan.McpCliToolPath.ShouldBeNull();
            }
        }
        catch (Exception failure)
        {
            primaryFailure = failure;
            throw;
        }
        finally
        {
            await CleanupAfterRunAsync(
                workspace,
                session,
                runId,
                primaryFailure,
                activeSession => engine.DownAsync(activeSession, CancellationToken.None),
                activeRunId => engine.DownAsync(activeRunId, CancellationToken.None)).ConfigureAwait(true);
        }
    }

    private static async Task CleanupAfterRunAsync(
        string workspace,
        CompositionRunSession? session,
        string? runId,
        Exception? primaryFailure,
        Func<CompositionRunSession, Task<CompositionDownResult>> downSessionAsync,
        Func<string, Task<CompositionDownResult>> downRunIdAsync)
    {
        List<Exception> cleanupFailures = [];
        HashSet<string> cleanedRunIds = new(StringComparer.Ordinal);

        if (session is not null)
        {
            cleanedRunIds.Add(session.RunId);
            try
            {
                CompositionDownResult stopped = await downSessionAsync(session).ConfigureAwait(true);
                VerifyCleanupResult(session.RunId, stopped, session.Plan.Workspace);
            }
            catch (Exception cleanupFailure)
            {
                cleanupFailures.Add(cleanupFailure);
            }
        }
        else if (runId is not null)
        {
            cleanedRunIds.Add(runId);
            try
            {
                CompositionDownResult stopped = await downRunIdAsync(runId).ConfigureAwait(true);
                VerifyCleanupResult(runId, stopped, sessionWorkspace: null);
            }
            catch (Exception cleanupFailure)
            {
                cleanupFailures.Add(cleanupFailure);
            }
        }

        string stateDirectory = Path.Combine(workspace, "state");
        if (Directory.Exists(stateDirectory))
        {
            foreach (string persistedRunId in Directory.GetFiles(stateDirectory, "*.json")
                .Select(Path.GetFileNameWithoutExtension)
                .OfType<string>()
                .Where(CompositionRunPlanFactory.IsRunId)
                .Order(StringComparer.Ordinal))
            {
                if (!cleanedRunIds.Add(persistedRunId))
                {
                    continue;
                }

                try
                {
                    CompositionDownResult stopped = await downRunIdAsync(persistedRunId).ConfigureAwait(true);
                    VerifyCleanupResult(persistedRunId, stopped, sessionWorkspace: null);
                }
                catch (Exception cleanupFailure)
                {
                    cleanupFailures.Add(cleanupFailure);
                }
            }
        }

        if (primaryFailure is null && cleanupFailures.Count == 0 && Directory.Exists(workspace))
        {
            Directory.Delete(workspace, recursive: true);
        }

        if (cleanupFailures.Count > 0)
        {
            if (primaryFailure is not null)
            {
                throw new AggregateException("Builds source startup failed and owned cleanup also reported errors.", [primaryFailure, .. cleanupFailures]);
            }

            if (cleanupFailures.Count == 1)
            {
                System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(cleanupFailures[0]).Throw();
            }

            throw new AggregateException("Owned cleanup completed with failures.", cleanupFailures);
        }
    }

    private static void VerifyCleanupResult(string runId, CompositionDownResult stopped, string? sessionWorkspace)
    {
        if (stopped.Result.Outcome.ExitCode != ToolExitCode.Success || !stopped.Remaining.IsEmpty)
        {
            string details = string.Join(Environment.NewLine, stopped.Result.Diagnostics.Select(diagnostic => diagnostic.Message));
            throw new InvalidOperationException($"Owned cleanup was incomplete for run '{runId}' (exit={stopped.Result.Outcome.ExitCode}, remainingEmpty={stopped.Remaining.IsEmpty}). {details}");
        }

        if (sessionWorkspace is not null && Directory.Exists(sessionWorkspace))
        {
            throw new InvalidOperationException($"Owned run workspace still exists after cleanup for run '{runId}': '{sessionWorkspace}'.");
        }
    }
}
