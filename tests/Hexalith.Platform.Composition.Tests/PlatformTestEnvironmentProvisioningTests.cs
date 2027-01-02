namespace Hexalith.Platform.Composition.Tests;

using System.Reflection;
using System.Runtime.Loader;
using System.Text.Json;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using Hexalith.Builds.Tooling.Diagnostics;
using Hexalith.Builds.Tooling.Manifest;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.TestEnvironment;
using Hexalith.Builds.Tooling.Workspace;
using Hexalith.Platform.Composition;
using Shouldly;

/// <summary>Opt-in real-service proof using declared test commands and descriptor-only infrastructure access.</summary>
public sealed class PlatformTestEnvironmentProvisioningTests
{
    [Fact]
    public async Task ProvisioningManifestResolvesNonCompleteClosureAndStartupTaskAsync()
    {
        string root = PlatformTestRepository.Root;
        string manifest = Path.Combine(root, "eng/test-environment-provisioning/manifest.v2.json");
        PlatformManifestValidationResult validation = PlatformManifestValidator.Validate([manifest], TestContext.Current.CancellationToken);
        validation.IsValid.ShouldBeTrue(string.Join(Environment.NewLine, validation.Diagnostics.Select(diagnostic => diagnostic.RuleId + ": " + diagnostic.Message)));
        PlatformModuleDeclaration declaration = validation.Declarations!.Single();
        string moduleId = CompositionDeclarationClosure.Id(declaration.Declaration);
        moduleId.ShouldBe("platform-provisioning");
        moduleId.ShouldNotBe(PlatformManifestCommand.CompleteEnvironmentModule);

        SourceMapping mapping = await WorkspaceRootResolver.ResolveAsync(manifest, WorkspaceMode.Source, TestContext.Current.CancellationToken);
        IReadOnlyList<PlatformModuleDeclaration> closure = await CompositionDeclarationClosure.LoadForConsumerAsync(
            new CompositionDeclarationOptions(mapping, [manifest]) { ActiveModule = moduleId },
            TestContext.Current.CancellationToken);
        closure.Select(item => CompositionDeclarationClosure.Id(item.Declaration)).ShouldContain(moduleId);
        closure.Select(item => CompositionDeclarationClosure.Id(item.Declaration)).ShouldContain("eventstore");

        IReadOnlyList<CompositionStartupTask> tasks = CompositionStartupTasks.Select(manifest, closure);
        CompositionStartupTask verifier = tasks.Single(task => task.ModuleId == moduleId && task.Name == "verify-run-owner");
        verifier.ExecutableError.ShouldBeNull();
        verifier.ExecutablePath.ShouldBe(Path.GetFullPath(Path.Combine(root, "eng", "test-environment-provisioning", "startup-verify.sh")));
        File.Exists(verifier.ExecutablePath).ShouldBeTrue();

        string workspace = Path.Combine(Path.GetTempPath(), "platform-provisioning-offline-" + Guid.NewGuid().ToString("N"));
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
                moduleId);
            await CompositionDaprComponentRenderer.WriteAsync(plan, TestContext.Current.CancellationToken);
            IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions { DisableDashboard = true, AllowUnsecuredTransport = true });
            builder.Environment.EnvironmentName = "Development";
            PlatformAppModel.ComposeRun(builder, plan, CompositionSigningKey.Create(), null);
            builder.Resources.Single(resource => resource.Name == "redis")
                .Annotations.OfType<PlatformResourceOwnerAnnotation>().Single().ModuleId.ShouldBe(moduleId);
        }
        finally
        {
            if (Directory.Exists(workspace)) Directory.Delete(workspace, recursive: true);
        }
    }

    [Fact]
    public void LiveRunnerResolutionEnforcesPairingPrecedenceVersionAgreementAndDisposal()
    {
        const string Framework = "net11.0";
        const string ToolVersion = "6.28.0";
        const string Range = "[6.28.0, 7.0.0-0)";
        const string CurrentCommit = "50bc1e26ce3771775bb7be1ad49bb38692de382a";
        const string StaleAppHostCommit = "7f73f9b1b5930f1dd14db682aabde5a09117af94";
        const string StaleCliCommit = "29b3dcba9735912b0e321dc5b2287313eb6d490e";
        const string SiblingCommit = "abcdef0123456789abcdef0123456789abcdef01";
        string publishedCurrent = ToolVersion + "+" + CurrentCommit;
        string debugCurrent = "1.0.0-20270102123647+" + CurrentCommit;

        string fixtureRoot = Path.Combine(Path.GetTempPath(), "platform-live-runner-resolution-" + Guid.NewGuid().ToString("N"));
        try
        {
            Dictionary<string, string?> versions = new(StringComparer.Ordinal);
            string Touch(string path, string? version)
            {
                Directory.CreateDirectory(Path.GetDirectoryName(path)!);
                File.WriteAllText(path, "stub");
                string full = Path.GetFullPath(path);
                versions[full] = version;
                return full;
            }

            string? ReadVersion(string path) => versions.GetValueOrDefault(Path.GetFullPath(path));

            // 1. Published Release precedence: explicit PublishedToolRoot beats NuGet package cache.
            string publishedRoot = Path.Combine(fixtureRoot, "published");
            string publishedAppHost = Touch(Path.Combine(publishedRoot, "g4-host", "Hexalith.Builds.Module.AppHost.dll"), publishedCurrent);
            string publishedCli = Touch(Path.Combine(publishedRoot, "Hexalith.Builds.Module.Cli.dll"), publishedCurrent);
            string packageRoot = Path.Combine(fixtureRoot, "nuget");
            string nugetToolRoot = Path.Combine(packageRoot, "hexalith.builds.module.cli", ToolVersion, "tools", Framework, "any");
            string nugetAppHost = Touch(Path.Combine(nugetToolRoot, "g4-host", "Hexalith.Builds.Module.AppHost.dll"), publishedCurrent);
            string nugetCli = Touch(Path.Combine(nugetToolRoot, "Hexalith.Builds.Module.Cli.dll"), publishedCurrent);

            (string resolvedAppHost, string resolvedCli) = PlatformPublishedValidationRuntime.ResolveLiveRunnerPaths(
                new PlatformPublishedValidationRuntime.LiveRunnerResolutionOptions(
                    BuildsRoot: Path.Combine(fixtureRoot, "missing-builds"),
                    Framework: Framework,
                    SourceMode: false,
                    PublishedToolRoot: publishedRoot,
                    ToolingDirectory: null,
                    PackageRoot: packageRoot,
                    ToolVersion: ToolVersion,
                    ToolVersionRange: Range,
                    LoadedToolingVersion: publishedCurrent,
                    ConfiguredAppHost: null,
                    ReadProductVersion: ReadVersion));
            resolvedAppHost.ShouldBe(publishedAppHost);
            resolvedCli.ShouldBe(publishedCli);

            // 2. Release never falls back to Debug source binaries even when commit matches.
            string releaseBuildsRoot = Path.Combine(fixtureRoot, "release-builds");
            _ = Touch(Path.Combine(releaseBuildsRoot, "src", "hosts", "Hexalith.Builds.Module.AppHost", "bin", "Debug", Framework, "Hexalith.Builds.Module.AppHost.dll"), "1.0.0+" + CurrentCommit);
            _ = Touch(Path.Combine(releaseBuildsRoot, "src", "libraries", "Hexalith.Builds.Module.Cli", "bin", "Debug", Framework, "Hexalith.Builds.Module.Cli.dll"), "1.0.0+" + CurrentCommit);
            Should.Throw<InvalidOperationException>(() => PlatformPublishedValidationRuntime.ResolveLiveRunnerPaths(
                new PlatformPublishedValidationRuntime.LiveRunnerResolutionOptions(
                    BuildsRoot: releaseBuildsRoot,
                    Framework: Framework,
                    SourceMode: false,
                    PublishedToolRoot: null,
                    ToolingDirectory: null,
                    PackageRoot: Path.Combine(fixtureRoot, "empty-nuget"),
                    ToolVersion: ToolVersion,
                    ToolVersionRange: Range,
                    LoadedToolingVersion: "1.0.0+" + CurrentCommit,
                    ConfiguredAppHost: null,
                    ReadProductVersion: ReadVersion)));

            // 3. Debug skips stale source binaries and falls back to commit-matched NuGet published pair.
            string staleBuildsRoot = Path.Combine(fixtureRoot, "stale-builds");
            _ = Touch(Path.Combine(staleBuildsRoot, "src", "hosts", "Hexalith.Builds.Module.AppHost", "bin", "Debug", Framework, "Hexalith.Builds.Module.AppHost.dll"), "1.0.0+" + StaleAppHostCommit);
            _ = Touch(Path.Combine(staleBuildsRoot, "src", "libraries", "Hexalith.Builds.Module.Cli", "bin", "Debug", Framework, "Hexalith.Builds.Module.Cli.dll"), "1.0.0-20261227221618+" + StaleCliCommit);
            (resolvedAppHost, resolvedCli) = PlatformPublishedValidationRuntime.ResolveLiveRunnerPaths(
                new PlatformPublishedValidationRuntime.LiveRunnerResolutionOptions(
                    BuildsRoot: staleBuildsRoot,
                    Framework: Framework,
                    SourceMode: true,
                    PublishedToolRoot: null,
                    ToolingDirectory: null,
                    PackageRoot: packageRoot,
                    ToolVersion: ToolVersion,
                    ToolVersionRange: Range,
                    LoadedToolingVersion: debugCurrent,
                    ConfiguredAppHost: null,
                    ReadProductVersion: ReadVersion));
            resolvedAppHost.ShouldBe(nugetAppHost);
            resolvedCli.ShouldBe(nugetCli);

            // 4. Debug prefers matching fresh source pair from resolved sibling BuildsRoot over NuGet.
            string siblingBuildsRoot = Path.Combine(fixtureRoot, "sibling-builds");
            string siblingAppHost = Touch(Path.Combine(siblingBuildsRoot, "src", "hosts", "Hexalith.Builds.Module.AppHost", "bin", "Debug", Framework, "Hexalith.Builds.Module.AppHost.dll"), "1.0.0-20270102123640+" + SiblingCommit);
            string siblingCli = Touch(Path.Combine(siblingBuildsRoot, "src", "libraries", "Hexalith.Builds.Module.Cli", "bin", "Debug", Framework, "Hexalith.Builds.Module.Cli.dll"), "1.0.0-20270102123645+" + SiblingCommit);
            (resolvedAppHost, resolvedCli) = PlatformPublishedValidationRuntime.ResolveLiveRunnerPaths(
                new PlatformPublishedValidationRuntime.LiveRunnerResolutionOptions(
                    BuildsRoot: siblingBuildsRoot,
                    Framework: Framework,
                    SourceMode: true,
                    PublishedToolRoot: null,
                    ToolingDirectory: null,
                    PackageRoot: packageRoot,
                    ToolVersion: ToolVersion,
                    ToolVersionRange: Range,
                    LoadedToolingVersion: "1.0.0-20270102123647+" + SiblingCommit,
                    ConfiguredAppHost: null,
                    ReadProductVersion: ReadVersion));
            resolvedAppHost.ShouldBe(siblingAppHost);
            resolvedCli.ShouldBe(siblingCli);

            // 5. HEXALITH_G4_APPHOST resolves its own paired CLI in a clean environment with no other roots.
            string customRoot = Path.Combine(fixtureRoot, "custom-tool");
            string customAppHost = Touch(Path.Combine(customRoot, "g4-host", "Hexalith.Builds.Module.AppHost.dll"), publishedCurrent);
            string customCli = Touch(Path.Combine(customRoot, "Hexalith.Builds.Module.Cli.dll"), publishedCurrent);
            (resolvedAppHost, resolvedCli) = PlatformPublishedValidationRuntime.ResolveLiveRunnerPaths(
                new PlatformPublishedValidationRuntime.LiveRunnerResolutionOptions(
                    BuildsRoot: Path.Combine(fixtureRoot, "absent"),
                    Framework: Framework,
                    SourceMode: false,
                    PublishedToolRoot: null,
                    ToolingDirectory: null,
                    PackageRoot: null,
                    ToolVersion: ToolVersion,
                    ToolVersionRange: Range,
                    LoadedToolingVersion: publishedCurrent,
                    ConfiguredAppHost: customAppHost,
                    ReadProductVersion: ReadVersion));
            resolvedAppHost.ShouldBe(customAppHost);
            resolvedCli.ShouldBe(customCli);

            // 6. HEXALITH_G4_APPHOST resolves paired source sibling CLI in Debug mode.
            (resolvedAppHost, resolvedCli) = PlatformPublishedValidationRuntime.ResolveLiveRunnerPaths(
                new PlatformPublishedValidationRuntime.LiveRunnerResolutionOptions(
                    BuildsRoot: Path.Combine(fixtureRoot, "absent"),
                    Framework: Framework,
                    SourceMode: true,
                    PublishedToolRoot: null,
                    ToolingDirectory: null,
                    PackageRoot: null,
                    ToolVersion: ToolVersion,
                    ToolVersionRange: Range,
                    LoadedToolingVersion: "1.0.0-20270102123647+" + SiblingCommit,
                    ConfiguredAppHost: siblingAppHost,
                    ReadProductVersion: ReadVersion));
            resolvedAppHost.ShouldBe(siblingAppHost);
            resolvedCli.ShouldBe(siblingCli);

            // 7. HEXALITH_G4_APPHOST fails fast naming the variable when target is missing.
            InvalidOperationException missingOverride = Should.Throw<InvalidOperationException>(() => PlatformPublishedValidationRuntime.ResolveLiveRunnerPaths(
                new PlatformPublishedValidationRuntime.LiveRunnerResolutionOptions(
                    BuildsRoot: siblingBuildsRoot,
                    Framework: Framework,
                    SourceMode: false,
                    PublishedToolRoot: publishedRoot,
                    ToolingDirectory: null,
                    PackageRoot: packageRoot,
                    ToolVersion: ToolVersion,
                    ToolVersionRange: Range,
                    LoadedToolingVersion: publishedCurrent,
                    ConfiguredAppHost: Path.Combine(fixtureRoot, "does-not-exist", "Hexalith.Builds.Module.AppHost.dll"),
                    ReadProductVersion: ReadVersion)));
            missingOverride.Message.ShouldContain("HEXALITH_G4_APPHOST");

            // 8. HEXALITH_G4_APPHOST never crosses with an unrelated CLI from publishedRoot/packageRoot.
            string orphanAppHost = Touch(Path.Combine(fixtureRoot, "orphan-override", "g4-host", "Hexalith.Builds.Module.AppHost.dll"), publishedCurrent);
            InvalidOperationException orphanOverride = Should.Throw<InvalidOperationException>(() => PlatformPublishedValidationRuntime.ResolveLiveRunnerPaths(
                new PlatformPublishedValidationRuntime.LiveRunnerResolutionOptions(
                    BuildsRoot: siblingBuildsRoot,
                    Framework: Framework,
                    SourceMode: false,
                    PublishedToolRoot: publishedRoot,
                    ToolingDirectory: null,
                    PackageRoot: packageRoot,
                    ToolVersion: ToolVersion,
                    ToolVersionRange: Range,
                    LoadedToolingVersion: publishedCurrent,
                    ConfiguredAppHost: orphanAppHost,
                    ReadProductVersion: ReadVersion)));
            orphanOverride.Message.ShouldContain("HEXALITH_G4_APPHOST");

            // 9. HEXALITH_G4_APPHOST refuses a version-mismatched paired CLI.
            string mismatchedRoot = Path.Combine(fixtureRoot, "mismatched-override");
            string mismatchedAppHost = Touch(Path.Combine(mismatchedRoot, "g4-host", "Hexalith.Builds.Module.AppHost.dll"), publishedCurrent);
            _ = Touch(Path.Combine(mismatchedRoot, "Hexalith.Builds.Module.Cli.dll"), "6.27.1+" + StaleCliCommit);
            InvalidOperationException mismatchedOverride = Should.Throw<InvalidOperationException>(() => PlatformPublishedValidationRuntime.ResolveLiveRunnerPaths(
                new PlatformPublishedValidationRuntime.LiveRunnerResolutionOptions(
                    BuildsRoot: siblingBuildsRoot,
                    Framework: Framework,
                    SourceMode: false,
                    PublishedToolRoot: publishedRoot,
                    ToolingDirectory: null,
                    PackageRoot: packageRoot,
                    ToolVersion: ToolVersion,
                    ToolVersionRange: Range,
                    LoadedToolingVersion: publishedCurrent,
                    ConfiguredAppHost: mismatchedAppHost,
                    ReadProductVersion: ReadVersion)));
            mismatchedOverride.Message.ShouldContain("HEXALITH_G4_APPHOST");

            // 10. Split published pair in default candidates is refused.
            string splitRoot = Path.Combine(fixtureRoot, "split-published");
            _ = Touch(Path.Combine(splitRoot, "g4-host", "Hexalith.Builds.Module.AppHost.dll"), publishedCurrent);
            _ = Touch(Path.Combine(splitRoot, "Hexalith.Builds.Module.Cli.dll"), "6.27.1+" + CurrentCommit);
            Should.Throw<InvalidOperationException>(() => PlatformPublishedValidationRuntime.ResolveLiveRunnerPaths(
                new PlatformPublishedValidationRuntime.LiveRunnerResolutionOptions(
                    BuildsRoot: Path.Combine(fixtureRoot, "absent"),
                    Framework: Framework,
                    SourceMode: false,
                    PublishedToolRoot: splitRoot,
                    ToolingDirectory: null,
                    PackageRoot: null,
                    ToolVersion: ToolVersion,
                    ToolVersionRange: Range,
                    LoadedToolingVersion: publishedCurrent,
                    ConfiguredAppHost: null,
                    ReadProductVersion: ReadVersion)));

            // 11. LiveRunnerTooling scopes resolution to Hexalith.Builds.Module.Cli and cleanly unhooks on idempotent Dispose().
            AssemblyLoadContext isolatedContext = new("live-runner-tooling-test", isCollectible: true);
            try
            {
                using (PlatformPublishedValidationRuntime.LiveRunnerTooling tooling = new(customAppHost, customCli, isolatedContext))
                {
                    Should.Throw<BadImageFormatException>(() => isolatedContext.LoadFromAssemblyName(new AssemblyName("Hexalith.Builds.Module.Cli")));
                    Should.Throw<FileNotFoundException>(() => isolatedContext.LoadFromAssemblyName(new AssemblyName("Hexalith.Platform.NonExistent.Probe")));
                    tooling.Dispose();
                    tooling.Dispose();
                    Should.Throw<FileNotFoundException>(() => isolatedContext.LoadFromAssemblyName(new AssemblyName("Hexalith.Builds.Module.Cli")));
                }
            }
            finally
            {
                isolatedContext.Unload();
            }
        }
        finally
        {
            if (Directory.Exists(fixtureRoot)) Directory.Delete(fixtureRoot, recursive: true);
        }
    }

    [Fact]
    public async Task DeclaredSuitesPersistIdenticalKeysWithoutObservingPeerDataAsync()
    {
        if (Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_PROVISIONING_LIVE") != "1")
            Assert.Skip("Set HEXALITH_PLATFORM_PROVISIONING_LIVE=1 and HEXALITH_DAPR_HOME for two owned real-service suite commands.");
        string root = PlatformTestRepository.Root;
        string evidence = Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_PROVISIONING_EVIDENCE")
            ?? Path.Combine(root, "_bmad-output/implementation-artifacts/evidence/2-4", "live-" + DateTimeOffset.UtcNow.ToString("yyyyMMddTHHmmssZ", System.Globalization.CultureInfo.InvariantCulture));
        Directory.CreateDirectory(evidence);
        string workspace = Path.Combine(Path.GetTempPath(), "platform-suite-provisioning-" + Guid.NewGuid().ToString("N"));
        string manifest = Path.Combine(root, "eng/test-environment-provisioning/manifest.v2.json");
        using PlatformPublishedValidationRuntime.LiveRunnerTooling runner = PlatformPublishedValidationRuntime.ResolveLiveRunner(root);
        string appHost = runner.AppHostPath;
        List<CompositionEngineOptions> owners = [];
        HashSet<string> allocatedRunIds = [];
        try
        {
            foreach (string owner in new[] { root, Path.Combine(root, "references/Hexalith.Builds"), Path.Combine(root, "references/Hexalith.EventStore"), Path.Combine(root, "references/Hexalith.Tenants"), Path.Combine(root, "references/Hexalith.Memories") })
            {
                CompositionProcessResult revision = await CompositionProcess.RunAsync(CompositionProcess.CreateStartInfo("git", ["rev-parse", "HEAD"], owner, null), TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken);
                revision.ExitCode.ShouldBe(0);
                File.AppendAllText(Path.Combine(evidence, "revisions.txt"), owner + " " + revision.Output.Trim() + Environment.NewLine);
            }
            SourceMapping mapping = await WorkspaceRootResolver.ResolveAsync(manifest, WorkspaceMode.Source, TestContext.Current.CancellationToken);
            async Task<int> RunAsync(int index)
            {
                CompositionEngineOptions options = new(appHost, typeof(CompositionEngine).Assembly.Location)
                {
                    AspireCommand = Environment.GetEnvironmentVariable("HEXALITH_ASPIRE_CLI") ?? "aspire",
                    SourceMapping = mapping,
                    DaprHome = Environment.GetEnvironmentVariable("HEXALITH_DAPR_HOME"),
                    StateDirectory = Path.Combine(workspace, "state"),
                    WorkspaceRoot = Path.Combine(workspace, "runs"),
                    AppHostLogPath = Path.Combine(evidence, "apphost-" + index + ".log"),
                };
                lock (owners) owners.Add(options);
                StringWriter output = new();
                await using var outputDisposal = output.ConfigureAwait(true);
                int exit = await ModuleCommandExecutionService.ExecuteAsync(ModuleInvocationCommand.Test, manifest, "descriptor-isolation", null, null, ToolOutputFormat.Json, output, TestContext.Current.CancellationToken, typeof(CompositionEngine).Assembly.Location, compositionOptions: options).ConfigureAwait(true);
                string commandOutput = output.ToString();
                File.WriteAllText(Path.Combine(evidence, "command-" + index + ".json"), commandOutput);
                using JsonDocument result = JsonDocument.Parse(commandOutput);
                if (result.RootElement.TryGetProperty("runId", out JsonElement identity) && identity.GetString() is string runId)
                {
                    lock (allocatedRunIds) allocatedRunIds.Add(runId);
                }
                return exit;
            }
            int[] exits = await Task.WhenAll(RunAsync(0), RunAsync(1));
            string proofDirectory = Path.Combine(workspace, "suite-proof");
            if (Directory.Exists(proofDirectory))
            {
                foreach (string receipt in Directory.GetFiles(proofDirectory))
                    File.Copy(receipt, Path.Combine(evidence, Path.GetFileName(receipt)), overwrite: false);
            }
            exits.ShouldAllBe(exit => exit == 0);
            string[] descriptors = allocatedRunIds.Select(runId =>
            {
                string archived = Path.Combine(workspace, "state", "diagnostics", runId, "test-environment.json");
                File.Exists(archived).ShouldBeTrue("The runner must retain its validated descriptor snapshot.");
                string retained = Path.Combine(evidence, runId + ".archived-descriptor.json");
                File.Copy(archived, retained);
                string diagnostics = Path.Combine(evidence, "diagnostics", runId);
                Directory.CreateDirectory(diagnostics);
                foreach (string name in new[] { "test-environment.json", "execution-timing.json", "native.trx", "selected-test.json", "selected-readiness.json", "startup-task-results.json", "selected-plan.json", "selected-source-mapping.json" })
                {
                    string source = Path.Combine(Path.GetDirectoryName(archived)!, name);
                    File.Exists(source).ShouldBeTrue("The runner must retain its validated provisioning observations.");
                    File.Copy(source, Path.Combine(diagnostics, name));
                }
                return retained;
            }).ToArray();
            descriptors.Length.ShouldBe(2);
            foreach (string descriptor in descriptors)
            {
                TestEnvironmentContractReader.ReadDescriptor(descriptor, TestContext.Current.CancellationToken).IsValid.ShouldBeTrue();
                using JsonDocument document = JsonDocument.Parse(File.ReadAllText(descriptor));
                string runId = document.RootElement.GetProperty("bindings").GetProperty("run").GetProperty("runId").GetString()!;
                using JsonDocument data = JsonDocument.Parse(File.ReadAllText(Path.Combine(evidence, runId + ".data.json")));
                data.RootElement.GetProperty("observedValue").GetString().ShouldBe(runId);
                data.RootElement.GetProperty("peerKeyVisible").GetBoolean().ShouldBeFalse();
                data.RootElement.GetProperty("persisted").GetBoolean().ShouldBeTrue();
            }
        }
        finally
        {
            List<string> failures = [];
            // Even an assertion or one failed command must attempt cleanup of every identity allocated by this proof.
            foreach (CompositionEngineOptions options in owners.Take(1))
            {
                if (!Directory.Exists(options.StateDirectory)) continue;
                IEnumerable<string> persistedRunIds = Directory.GetFiles(options.StateDirectory, "*.json").Select(Path.GetFileNameWithoutExtension).OfType<string>();
                foreach (string runId in persistedRunIds.Concat(allocatedRunIds).Where(CompositionRunPlanFactory.IsRunId).Distinct(StringComparer.Ordinal))
                {
                    try
                    {
                        CompositionDownResult? stopped = null;
                        // Preserve a first stop diagnostic and verify the existing idempotent owned retry.
                        for (int attempt = 1; attempt <= 2; attempt++)
                        {
                            stopped = await new CompositionEngine(options).DownAsync(runId, CancellationToken.None);
                            File.WriteAllText(Path.Combine(evidence, "cleanup-" + runId + ".attempt-" + attempt + ".json"), JsonSerializer.Serialize(stopped));
                            if (stopped.Result.Outcome.ExitCode == ToolExitCode.Success && stopped.Remaining.IsEmpty) break;
                        }
                        File.WriteAllText(Path.Combine(evidence, "cleanup-" + runId + ".json"), JsonSerializer.Serialize(stopped));
                        if (stopped!.Result.Outcome.ExitCode != ToolExitCode.Success || !stopped.Remaining.IsEmpty) failures.Add(runId);
                    }
                    catch (Exception failure)
                    {
                        failures.Add(runId);
                        File.WriteAllText(Path.Combine(evidence, "cleanup-" + runId + ".json"), JsonSerializer.Serialize(new { runId, failure = failure.GetType().Name }));
                    }
                }
            }
            string claimsDirectory = Path.Combine(workspace, "state", "claims");
            string[] remainingClaims = Directory.Exists(claimsDirectory) ? Directory.GetFiles(claimsDirectory, "*.json") : [];
            string[] remainingWorkspaces = Directory.Exists(Path.Combine(workspace, "runs")) ? Directory.GetDirectories(Path.Combine(workspace, "runs")) : [];
            File.WriteAllText(Path.Combine(evidence, "cleanup-audit.json"), JsonSerializer.Serialize(new { completed = failures.Count == 0 && remainingClaims.Length == 0 && remainingWorkspaces.Length == 0, workspace, failures, remainingClaims, remainingWorkspaces }));
            failures.ShouldBeEmpty("Every owned environment must have verified cleanup.");
            remainingClaims.ShouldBeEmpty();
            remainingWorkspaces.ShouldBeEmpty();
            if (Directory.Exists(workspace)) Directory.Delete(workspace, recursive: true);
        }
    }
}
