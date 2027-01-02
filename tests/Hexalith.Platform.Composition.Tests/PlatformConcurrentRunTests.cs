namespace Hexalith.Platform.Composition.Tests;

using System.Text.Json;
using System.Text.Json.Nodes;
using Hexalith.Builds.Tooling.Diagnostics;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Shouldly;

/// <summary>Opt-in qualification of two real runner-owned reference environments.</summary>
public sealed class PlatformConcurrentRunTests
{
    private static readonly string[] _expectedTenantsServers =
    [
        "eventstore",
        "tenants",
        "tenants-api",
        "memories",
        "memories-domain-service",
        "memories-access-telemetry-clock",
        "memories-access-telemetry",
    ];

    [Fact]
    public async Task TwoBuildsReferenceRunsPersistIndependentlyAndSurvivePeerCleanupAsync()
    {
        if (Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_CONCURRENT_LIVE") != "1")
            Assert.Skip("Set HEXALITH_PLATFORM_CONCURRENT_LIVE=1 and HEXALITH_DAPR_HOME to qualify two real seven-server Builds sessions.");
        string root = PlatformTestRepository.Root;
        string evidence = Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_CONCURRENT_EVIDENCE")
            ?? Path.Combine(root, "_bmad-output/implementation-artifacts/evidence/2-3", "live-" + DateTimeOffset.UtcNow.ToString("yyyyMMddTHHmmssZ", System.Globalization.CultureInfo.InvariantCulture));
        Directory.CreateDirectory(evidence);
        string workspace = Path.Combine(Path.GetTempPath(), "platform-two-runs-" + Guid.NewGuid().ToString("N"));
        string manifest = Path.Combine(root, "references/Hexalith.Tenants/module/hexalith.module-manifest.v2.json");
        using PlatformPublishedValidationRuntime.LiveRunnerTooling runner = PlatformPublishedValidationRuntime.ResolveLiveRunner(root);
        List<(CompositionEngine Engine, CompositionRunSession Session)> runs = [];
        List<(CompositionEngine Engine, string RunId, CompositionRunSession? Session)> owners = [];
        SourceMapping? resolvedMapping = null;
        Exception? primaryFailure = null;
        try
        {
            foreach (string owner in new[] { root, Path.Combine(root, "references/Hexalith.Builds"), Path.Combine(root, "references/Hexalith.EventStore"), Path.Combine(root, "references/Hexalith.Tenants"), Path.Combine(root, "references/Hexalith.Memories") })
            {
                var revision = await CommandAsync("git", ["rev-parse", "HEAD"], owner);
                File.AppendAllText(Path.Combine(evidence, "revisions.txt"), owner + " " + revision.Output.Trim() + Environment.NewLine);
            }
            SourceMapping mapping = await WorkspaceRootResolver.ResolveAsync(manifest, WorkspaceMode.Source, TestContext.Current.CancellationToken);
            resolvedMapping = mapping;
            for (int index = 0; index < 2; index++)
            {
                var engine = new CompositionEngine(new CompositionEngineOptions(
                    runner.AppHostPath, typeof(CompositionEngine).Assembly.Location)
                {
                    AspireCommand = Environment.GetEnvironmentVariable("HEXALITH_ASPIRE_CLI") ?? "aspire",
                    SourceMapping = mapping,
                    DaprHome = Environment.GetEnvironmentVariable("HEXALITH_DAPR_HOME"),
                    StateDirectory = Path.Combine(workspace, "state"),
                    WorkspaceRoot = Path.Combine(workspace, "runs"),
                    AppHostLogPath = Path.Combine(evidence, "apphost-" + index + ".log"),
                    ReadinessTimeout = TimeSpan.FromMinutes(15),
                });
                CompositionStartResult started = await engine.StartAsync(manifest, TestContext.Current.CancellationToken);
                File.WriteAllText(Path.Combine(evidence, "startup-" + index + ".json"), JsonSerializer.Serialize(started.Result));
                if (started.RunId is { } ownedRunId) owners.Add((engine, ownedRunId, started.Session));
                if (started.Session is { } session) runs.Add((engine, session));
                started.IsReady.ShouldBeTrue(string.Join(Environment.NewLine, started.Result.Diagnostics.Select(diagnostic => diagnostic.RuleId + ": " + diagnostic.Message)));
                started.Session.ShouldNotBeNull();
                started.Session.Readiness.Resources.Where(resource => resource.Kind == "project").Select(resource => resource.Name).Order(StringComparer.Ordinal)
                    .ShouldBe(_expectedTenantsServers.Order(StringComparer.Ordinal));
                started.Session.Readiness.Resources.Where(resource => resource.Kind == "project").ShouldAllBe(resource => resource.State == "Healthy");
                File.WriteAllText(Path.Combine(evidence, "readiness-" + index + ".json"), JsonSerializer.Serialize(started.Session.Readiness));
            }
            runs[0].Session.Plan.Ports.ToList().Intersect(runs[1].Session.Plan.Ports.ToList()).ShouldBeEmpty();
            string[] discovery = runs.Select(run => Discovery(run.Session)).ToArray();
            discovery.Distinct().Count().ShouldBe(2);
            foreach (string registry in discovery) File.Exists(registry).ShouldBeTrue();
            // Run labels are the inventory boundary; no developer container or legacy dapr-init service is used.
            List<string[]> certificates = [];
            List<HashSet<string>> containerIds = [];
            List<string[]> stores = [];
            List<string> writableMounts = [];
            HashSet<int> observedPorts = [];
            for (int index = 0; index < runs.Count; index++)
            {
                string runId = runs[index].Session.RunId;
                var listing = await CommandAsync("docker", ["ps", "-q", "--filter", "label=" + CompositionEnvironment.ContainerRunLabel + "=" + runId], root);
                string[] ids = listing.Output.Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
                ids.ShouldNotBeEmpty();
                containerIds.Add(ids.ToHashSet(StringComparer.Ordinal));
                // Request only ownership and mount metadata: full inspect output includes environment
                // values and can exceed the process boundary's bounded output capture.
                var inspect = await CommandAsync("docker", ["inspect", "--format", "{\"Id\":{{json .Id}},\"Image\":{{json .Config.Image}},\"Mounts\":{{json .Mounts}},\"Ports\":{{json .NetworkSettings.Ports}}}", .. ids], root);
                string inventoryJson = "[" + string.Join(',', inspect.Output.Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)) + "]";
                using JsonDocument inventory = JsonDocument.Parse(inventoryJson);
                File.WriteAllText(Path.Combine(evidence, "resources-" + index + ".json"), inventoryJson);
                var native = NativeListenerInventory(runs[index].Session.Plan.Workspace,
                    runs[index].Session.Readiness.Resources.Where(resource => resource.Kind == "project").Select(resource => resource.Name));
                File.WriteAllText(Path.Combine(evidence, "native-listeners-" + index + ".json"), JsonSerializer.Serialize(native));
                CompositionResourceReadiness[] projects = runs[index].Session.Readiness.Resources.Where(resource => resource.Kind == "project").ToArray();
                projects.ShouldNotBeEmpty();
                projects.ShouldAllBe(project => project.Endpoints.Any(endpoint => (endpoint.Protocol == "http" || endpoint.Protocol == "https")));
                CompositionResourceEndpoint[] projectEndpoints = projects.SelectMany(project => project.Endpoints)
                    .Where(endpoint => (endpoint.Protocol == "http" || endpoint.Protocol == "https")).ToArray();
                projectEndpoints.ShouldAllBe(endpoint => endpoint.Uri.IsAbsoluteUri && (endpoint.Uri.Scheme == "http" || endpoint.Uri.Scheme == "https") && endpoint.Uri.Port >= 1 && endpoint.Uri.Port <= 65535);
                HashSet<int> boundPorts = runs[index].Session.Plan.Ports.ToList().Concat(native.Values.SelectMany(ports => ports.Values))
                    .Concat(projectEndpoints.Select(endpoint => endpoint.Uri.Port)).ToHashSet();
                foreach (var container in inventory.RootElement.EnumerateArray())
                foreach (var port in container.GetProperty("Ports").EnumerateObject().Where(port => port.Value.ValueKind == JsonValueKind.Array))
                foreach (var binding in port.Value.EnumerateArray())
                    boundPorts.Add(int.Parse(binding.GetProperty("HostPort").GetString()!, System.Globalization.CultureInfo.InvariantCulture));
                observedPorts.Intersect(boundPorts).ShouldBeEmpty();
                observedPorts.UnionWith(boundPorts);
                string[] mounts = inventory.RootElement.EnumerateArray().SelectMany(container => container.GetProperty("Mounts").EnumerateArray())
                    .Where(mount => mount.GetProperty("Destination").GetString() == "/var/run/dapr/credentials")
                    .Select(mount => mount.GetProperty("Source").GetString()!).Distinct().ToArray();
                mounts.Length.ShouldBe(1);
                certificates.Add(new[] { "ca.crt", "issuer.crt" }.Select(file => Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(Path.Combine(mounts[0], file))))).ToArray());
                foreach (var mount in inventory.RootElement.EnumerateArray().SelectMany(container => container.GetProperty("Mounts").EnumerateArray()).Where(mount => mount.GetProperty("RW").GetBoolean()))
                {
                    string path = mount.GetProperty("Source").GetString()!;
                    if (mount.GetProperty("Destination").GetString() == "/var/run/dapr/credentials") continue;
                    writableMounts.ShouldNotContain(path);
                    writableMounts.Add(path);
                }
                string StoreId(string image) => inventory.RootElement.EnumerateArray().Single(container =>
                    container.GetProperty("Image").GetString()!.Contains(image, StringComparison.Ordinal))
                    .GetProperty("Id").GetString()!;
                string[] runStores = [runs[index].Session.Plan.RedisContainerName, StoreId("redis-stack"), StoreId("falkordb")];
                stores.Add(runStores);
                foreach (string store in runStores)
                {
                    _ = await CommandAsync("docker", ["exec", store, "redis-cli", "SET", "platform-concurrent-same-key", "run-" + index], root);
                    var value = await CommandAsync("docker", ["exec", store, "redis-cli", "GET", "platform-concurrent-same-key"], root);
                    value.Output.Trim().ShouldBe("run-" + index);
                    _ = await CommandAsync("docker", ["exec", store, "redis-cli", "SAVE"], root);
                    var snapshot = await CommandAsync("docker", ["exec", store, "sh", "-c", "test -s /data/dump.rdb"], root);
                    snapshot.ExitCode.ShouldBe(0);
                    File.AppendAllText(Path.Combine(evidence, "persisted-values.txt"), runId + " " + store + " " + value.Output.Trim() + Environment.NewLine);
                }
            }
            for (int index = 0; index < stores.Count; index++)
            foreach (string store in stores[index])
            {
                var persisted = await CommandAsync("docker", ["exec", store, "redis-cli", "GET", "platform-concurrent-same-key"], root);
                persisted.Output.Trim().ShouldBe("run-" + index);
            }
            containerIds[0].Intersect(containerIds[1]).ShouldBeEmpty();
            certificates[0].Intersect(certificates[1]).ShouldBeEmpty();
            // The first session's startup snapshot predates its peer. Refresh both while they coexist.
            for (int index = 0; index < runs.Count; index++)
            {
                CompositionReadiness concurrent = await RefreshReadinessAsync(runs[index].Session);
                File.WriteAllText(Path.Combine(evidence, "concurrent-readiness-" + index + ".json"), JsonSerializer.Serialize(concurrent));
            }
            var stopped = await runs[0].Engine.DownAsync(runs[0].Session, CancellationToken.None);
            File.WriteAllText(Path.Combine(evidence, "peer-cleanup.json"), JsonSerializer.Serialize(stopped));
            stopped.Result.Outcome.ExitCode.ShouldBe(ToolExitCode.Success);
            stopped.Remaining.IsEmpty.ShouldBeTrue();
            var survivor = runs[1].Session;
            CompositionReadiness refreshed = await RefreshReadinessAsync(survivor);
            File.WriteAllText(Path.Combine(evidence, "survivor-readiness.json"), JsonSerializer.Serialize(refreshed));
            foreach (string store in stores[1])
            {
                var survivorValue = await CommandAsync("docker", ["exec", store, "redis-cli", "GET", "platform-concurrent-same-key"], root);
                survivorValue.Output.Trim().ShouldBe("run-1");
                File.AppendAllText(Path.Combine(evidence, "persisted-values.txt"), "survivor " + store + " " + survivorValue.Output.Trim() + Environment.NewLine);
            }
        }
        catch (Exception failure)
        {
            primaryFailure = failure;
            File.WriteAllText(Path.Combine(evidence, "failure.txt"), failure.ToString());
            ArchiveFailureDiagnostics(workspace, evidence, owners.Select(owner => owner.RunId));
            throw;
        }
        finally
        {
            CompositionEngine fallbackEngine = owners.Count > 0
                ? owners[0].Engine
                : new CompositionEngine(new CompositionEngineOptions(
                    runner.AppHostPath, typeof(CompositionEngine).Assembly.Location)
                {
                    AspireCommand = Environment.GetEnvironmentVariable("HEXALITH_ASPIRE_CLI") ?? "aspire",
                    SourceMapping = resolvedMapping,
                    DaprHome = Environment.GetEnvironmentVariable("HEXALITH_DAPR_HOME"),
                    StateDirectory = Path.Combine(workspace, "state"),
                    WorkspaceRoot = Path.Combine(workspace, "runs"),
                });
            try
            {
                await CleanupAllAsync(CleanupTargets(workspace, owners, fallbackEngine), evidence);
                if (Directory.Exists(workspace)) Directory.Delete(workspace, recursive: true);
            }
            catch (Exception cleanupFailure) when (primaryFailure is not null)
            {
                throw new AggregateException("Concurrent live proof failed and owned cleanup also reported errors.", primaryFailure, cleanupFailure);
            }
        }
    }

    [Fact]
    public void ArchiveFailureDiagnosticsCopiesProgressControlAndStateDiagnosticsBeforeCleanup()
    {
        string tempRoot = Path.Combine(Path.GetTempPath(), "platform-concurrent-archive-" + Guid.NewGuid().ToString("N"));
        string workspace = Path.Combine(tempRoot, "workspace");
        string evidence = Path.Combine(tempRoot, "evidence");
        string runId = "55555555555555555555555555555555";
        string persistedOnlyRunId = "66666666666666666666666666666666";
        try
        {
            string runDir = Path.Combine(workspace, "runs", runId);
            Directory.CreateDirectory(runDir);
            File.WriteAllText(CompositionReadinessProgress.PathFor(runDir), "{\"unready\":[\"eventstore\"]}");
            File.WriteAllText(CompositionControlRequest.PathFor(runDir), "{\"command\":\"refresh-readiness\"}");
            File.WriteAllText(CompositionControlResponse.PathFor(runDir), "{\"success\":false}");
            string persistedRunDir = Path.Combine(workspace, "runs", persistedOnlyRunId);
            Directory.CreateDirectory(persistedRunDir);
            File.WriteAllText(CompositionReadinessProgress.PathFor(persistedRunDir), "{\"unready\":[\"tenants\"]}");
            Directory.CreateDirectory(Path.Combine(workspace, "state"));
            File.WriteAllText(Path.Combine(workspace, "state", persistedOnlyRunId + ".json"), "{}");
            string diagFile = Path.Combine(workspace, "state", "diagnostics", runId, "test-environment.json");
            Directory.CreateDirectory(Path.GetDirectoryName(diagFile)!);
            File.WriteAllText(diagFile, "{\"ok\":true}");

            ArchiveFailureDiagnostics(workspace, evidence, [runId]);

            File.ReadAllText(Path.Combine(evidence, "failure-diagnostics", "runs", runId, Path.GetFileName(CompositionReadinessProgress.PathFor(runDir)))).ShouldBe("{\"unready\":[\"eventstore\"]}");
            File.ReadAllText(Path.Combine(evidence, "failure-diagnostics", "runs", runId, Path.GetFileName(CompositionControlRequest.PathFor(runDir)))).ShouldBe("{\"command\":\"refresh-readiness\"}");
            File.ReadAllText(Path.Combine(evidence, "failure-diagnostics", "runs", runId, Path.GetFileName(CompositionControlResponse.PathFor(runDir)))).ShouldBe("{\"success\":false}");
            File.ReadAllText(Path.Combine(evidence, "failure-diagnostics", "runs", persistedOnlyRunId, Path.GetFileName(CompositionReadinessProgress.PathFor(persistedRunDir)))).ShouldBe("{\"unready\":[\"tenants\"]}");
            File.ReadAllText(Path.Combine(evidence, "failure-diagnostics", "state-diagnostics", runId, "test-environment.json")).ShouldBe("{\"ok\":true}");
        }
        finally
        {
            if (Directory.Exists(tempRoot)) Directory.Delete(tempRoot, recursive: true);
        }
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task FinalCleanupAttemptsEveryOwnerAndSavesReceiptsBeforeReportingErrorsAsync(bool throws)
    {
        string directory = Path.Combine(Path.GetTempPath(), "platform-cleanup-proof-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(directory);
        List<string> attempted = [];
        try
        {
            CompositionDownResult Successful() => new(new ToolCommandResult("completed", ToolOutcome.Passed(), []), new CompositionRunResources([], []));
            Func<Task<CompositionDownResult>> first = () =>
            {
                attempted.Add("first");
                if (throws) throw new IOException("owned cleanup failed");
                return Task.FromResult(Successful() with { Remaining = new CompositionRunResources(["owned-leftover"], []) });
            };
            Func<Task<CompositionDownResult>> second = () => { attempted.Add("second"); return Task.FromResult(Successful()); };
            AggregateException failure = await Should.ThrowAsync<AggregateException>(() => CleanupAllAsync([("first", first), ("second", second)], directory));
            failure.InnerExceptions.Count.ShouldBe(1);
            attempted.ShouldBe(["first", "second"]);
            File.Exists(Path.Combine(directory, "cleanup-first.json")).ShouldBeTrue();
            File.Exists(Path.Combine(directory, "cleanup-second.json")).ShouldBeTrue();
            using var receipt = JsonDocument.Parse(File.ReadAllText(Path.Combine(directory, "cleanup-second.json")));
            receipt.RootElement.GetProperty("Remaining").GetProperty("IsEmpty").GetBoolean().ShouldBeTrue();
        }
        finally { Directory.Delete(directory, recursive: true); }
    }

    [Fact]
    public async Task NativeInventoryIncludesEverySecondaryListenerAndOmitsOtherArguments()
    {
        string directory = Path.Combine(Path.GetTempPath(), "platform-native-inventory-" + Guid.NewGuid().ToString("N"));
        string rendered = Path.Combine(directory, "platform-components");
        Directory.CreateDirectory(rendered);
        try
        {
            int port = 23000;
            foreach (string name in new[] { "eventstore", "secondary" })
            {
                List<object> arguments = ["--app-id", name, "--app-api-token", "must-not-be-recorded"];
                foreach (string flag in new[] { "--dapr-http-port", "--dapr-grpc-port", "--dapr-internal-grpc-port", "--metrics-port" }) arguments.AddRange([flag, port++]);
                File.WriteAllText(PlatformDaprEndpointSubscriber.ListenerInventoryPath(rendered, name), JsonSerializer.Serialize(new { Resource = name, Listeners = await PlatformDaprEndpointSubscriber.NativeListenerPortsAsync(arguments, TestContext.Current.CancellationToken) }));
            }
            var inventory = NativeListenerInventory(directory, ["eventstore", "secondary"]);
            inventory["secondary"].Values.Order().ShouldBe([23004, 23005, 23006, 23007]);
            inventory.Values.SelectMany(ports => ports.Values).Distinct().Count().ShouldBe(8);
            JsonSerializer.Serialize(inventory).ShouldNotContain("must-not-be-recorded");
            File.Delete(PlatformDaprEndpointSubscriber.ListenerInventoryPath(rendered, "secondary"));
            Should.Throw<FileNotFoundException>(() => NativeListenerInventory(directory, ["eventstore", "secondary"]));
        }
        finally { Directory.Delete(directory, recursive: true); }
    }

    private static async Task<CompositionReadiness> RefreshReadinessAsync(CompositionRunSession session)
    {
        using CancellationTokenSource bound = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
        bound.CancelAfter(TimeSpan.FromSeconds(90));
        string nonce = CompositionRunPlanFactory.NewRunId();
        await CompositionDocumentStore.WriteAsync(CompositionControlRequest.PathFor(session.Plan.Workspace),
            new CompositionControlRequest(CompositionControlRequest.SupportedSchema, session.RunId, nonce, "refresh-readiness"), bound.Token).ConfigureAwait(true);
        CompositionControlResponse? response;
        try
        {
            do
            {
                await Task.Delay(TimeSpan.FromMilliseconds(200), bound.Token).ConfigureAwait(true);
                response = await CompositionDocumentStore.TryReadAsync<CompositionControlResponse>(CompositionControlResponse.PathFor(session.Plan.Workspace), bound.Token).ConfigureAwait(true);
            } while (response?.Nonce != nonce);
        }
        catch (OperationCanceledException) when (bound.IsCancellationRequested && !TestContext.Current.CancellationToken.IsCancellationRequested)
        {
            string progressPath = CompositionReadinessProgress.PathFor(session.Plan.Workspace);
            string responsePath = CompositionControlResponse.PathFor(session.Plan.Workspace);
            string progress = File.Exists(progressPath) ? File.ReadAllText(progressPath) : "<missing>";
            string lastResponse = File.Exists(responsePath) ? File.ReadAllText(responsePath) : "<missing>";
            throw new TimeoutException(
                $"Timed out after 90s waiting for refresh-readiness response (runId='{session.RunId}', nonce='{nonce}'). " +
                $"readiness-progress={progress}; last-control-response={lastResponse}");
        }
        response.RunId.ShouldBe(session.RunId);
        response.Success.ShouldBeTrue(response.FailureStep);
        CompositionReadiness refreshed = (await CompositionDocumentStore.TryReadAsync<CompositionReadiness>(session.Plan.ReadinessPath, bound.Token).ConfigureAwait(true)).ShouldNotBeNull();
        refreshed.RunId.ShouldBe(session.RunId);
        refreshed.RefreshId.ShouldBe(nonce);
        refreshed.Resources.Where(resource => resource.Kind == "project").Select(resource => resource.Name).Order()
            .ShouldBe(session.Readiness.Resources.Where(resource => resource.Kind == "project").Select(resource => resource.Name).Order());
        refreshed.Resources.Where(resource => resource.Kind == "project").ShouldAllBe(resource => resource.State == "Healthy");
        return refreshed;
    }

    private static IEnumerable<(string RunId, Func<Task<CompositionDownResult>> Cleanup)> CleanupTargets(
        string workspace,
        IEnumerable<(CompositionEngine Engine, string RunId, CompositionRunSession? Session)> owners,
        CompositionEngine fallbackEngine)
    {
        List<(string RunId, Func<Task<CompositionDownResult>> Cleanup)> targets = [];
        HashSet<string> seen = new(StringComparer.Ordinal);
        foreach (var run in owners)
        {
            if (seen.Add(run.RunId))
            {
                targets.Add((run.RunId, () => run.Session is { } session
                    ? run.Engine.DownAsync(session, CancellationToken.None)
                    : run.Engine.DownAsync(run.RunId, CancellationToken.None)));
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
                if (seen.Add(persistedRunId))
                {
                    targets.Add((persistedRunId, () => fallbackEngine.DownAsync(persistedRunId, CancellationToken.None)));
                }
            }
        }

        return targets;
    }

    private static void ArchiveFailureDiagnostics(string workspace, string evidence, IEnumerable<string> runIds)
    {
        HashSet<string> allRunIds = new(runIds, StringComparer.Ordinal);
        string stateDirectory = Path.Combine(workspace, "state");
        if (Directory.Exists(stateDirectory))
        {
            foreach (string persistedRunId in Directory.GetFiles(stateDirectory, "*.json")
                .Select(Path.GetFileNameWithoutExtension)
                .OfType<string>()
                .Where(CompositionRunPlanFactory.IsRunId))
            {
                allRunIds.Add(persistedRunId);
            }
        }

        foreach (string runId in allRunIds.Order(StringComparer.Ordinal))
        {
            string runDir = Path.Combine(workspace, "runs", runId);
            if (!Directory.Exists(runDir)) continue;
            string destinationDir = Path.Combine(evidence, "failure-diagnostics", "runs", runId);
            foreach (string sourcePath in new[]
            {
                CompositionReadinessProgress.PathFor(runDir),
                CompositionControlRequest.PathFor(runDir),
                CompositionControlResponse.PathFor(runDir),
            })
            {
                if (!File.Exists(sourcePath)) continue;
                try
                {
                    Directory.CreateDirectory(destinationDir);
                    File.Copy(sourcePath, Path.Combine(destinationDir, Path.GetFileName(sourcePath)), overwrite: true);
                }
                catch (IOException)
                {
                    // Best-effort diagnostic retention must not hide the primary failure.
                }
            }
        }

        string diagnosticsRoot = Path.Combine(stateDirectory, "diagnostics");
        if (!Directory.Exists(diagnosticsRoot)) return;
        foreach (string sourcePath in Directory.GetFiles(diagnosticsRoot, "*", SearchOption.AllDirectories))
        {
            try
            {
                string relative = Path.GetRelativePath(diagnosticsRoot, sourcePath);
                string target = Path.Combine(evidence, "failure-diagnostics", "state-diagnostics", relative);
                Directory.CreateDirectory(Path.GetDirectoryName(target)!);
                File.Copy(sourcePath, target, overwrite: true);
            }
            catch (IOException)
            {
                // Best-effort diagnostic retention must not hide the primary failure.
            }
        }
    }

    private static IReadOnlyDictionary<string, IReadOnlyDictionary<string, int>> NativeListenerInventory(string workspace, IEnumerable<string> resources)
    {
        Dictionary<string, IReadOnlyDictionary<string, int>> inventory = [];
        foreach (string resource in resources)
        {
            using var document = JsonDocument.Parse(File.ReadAllText(PlatformDaprEndpointSubscriber.ListenerInventoryPath(Path.Combine(workspace, "platform-components"), resource)));
            document.RootElement.GetProperty("Resource").GetString().ShouldBe(resource);
            var ports = JsonSerializer.Deserialize<Dictionary<string, int>>(document.RootElement.GetProperty("Listeners")).ShouldNotBeNull();
            ports.Keys.Order().ShouldBe(new[] { "--dapr-http-port", "--dapr-grpc-port", "--dapr-internal-grpc-port", "--metrics-port" }.Order());
            ports.Values.ShouldAllBe(port => port >= 1 && port <= 65535);
            inventory.Add(resource, ports);
        }
        inventory.Values.SelectMany(ports => ports.Values).Distinct().Count().ShouldBe(inventory.Count * 4);
        return inventory;
    }

    private static async Task CleanupAllAsync(IEnumerable<(string RunId, Func<Task<CompositionDownResult>> Cleanup)> runs, string evidence)
    {
        List<Exception> failures = [];
        foreach (var run in runs)
        {
            string receipt = Path.Combine(evidence, "cleanup-" + run.RunId + ".json");
            try
            {
                var stopped = await run.Cleanup().ConfigureAwait(true);
                File.WriteAllText(receipt, JsonSerializer.Serialize(stopped));
                if (stopped.Result.Outcome.ExitCode != ToolExitCode.Success || !stopped.Remaining.IsEmpty)
                    throw new InvalidOperationException("Owned cleanup was incomplete for " + run.RunId);
            }
            catch (Exception failure)
            {
                failures.Add(failure);
                if (!File.Exists(receipt))
                {
                    try { File.WriteAllText(receipt, JsonSerializer.Serialize(new { run.RunId, Failure = failure.GetType().Name, failure.Message })); }
                    catch (Exception receiptFailure) { failures.Add(receiptFailure); }
                }
            }
        }
        if (failures.Count > 0) throw new AggregateException("Owned cleanup attempts completed with failures.", failures);
    }

    private static string Discovery(CompositionRunSession session)
    {
        var configuration = JsonNode.Parse(File.ReadAllText(Path.Combine(session.Plan.Workspace, "platform-components", "accesscontrol.eventstore.yaml")))!;
        return configuration["spec"]!["nameResolution"]!["configuration"]!["connectionString"]!.GetValue<string>();
    }

    private static async Task<CompositionProcessResult> CommandAsync(string command, string[] arguments, string root)
    {
        CompositionProcessResult result = await CompositionProcess.RunAsync(CompositionProcess.CreateStartInfo(command, arguments, root, null), TimeSpan.FromMinutes(2), TestContext.Current.CancellationToken).ConfigureAwait(true);
        result.ExitCode.ShouldBe(0, command + " " + string.Join(' ', arguments) + Environment.NewLine + result.Output + result.ErrorOutput);
        result.TimedOut.ShouldBeFalse();
        return result;
    }
}
