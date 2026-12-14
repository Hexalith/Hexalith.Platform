namespace Hexalith.Platform.Composition.Tests;

using System.Diagnostics;
using System.Text.Json;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using Aspire.Hosting.Eventing;
using Aspire.Hosting.Lifecycle;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Shouldly;

/// <summary>Exercises real public Aspire console and notification services without starting a topology.</summary>
public sealed class PlatformDaprDiagnosticsTests
{
    [Fact]
    public async Task ContainerOwnedSubscriberDrainsOnApplicationDisposalAsync()
    {
        string root = TemporaryDirectory();
        try
        {
            IDistributedApplicationBuilder builder = Builder();
            ExecutableResource native = builder.AddExecutable("memories-dapr-cli", "daprd", root).Resource;
            string directory = Path.Combine(root, "evidence");
            builder.Services.AddSingleton<PlatformDaprDiagnostics>(_ => new(directory, ["memories"], []));
            builder.Services.AddSingleton<IDistributedApplicationEventingSubscriber>(services => services.GetRequiredService<PlatformDaprDiagnostics>());
            await using DistributedApplication app = builder.Build();
            PlatformDaprDiagnostics capture = app.Services.GetRequiredService<PlatformDaprDiagnostics>();
            app.Services.GetServices<IDistributedApplicationEventingSubscriber>().ShouldContain(capture);
            await StartCaptureAsync(app, builder, capture);
            app.Services.GetRequiredService<ResourceLoggerService>().GetLogger(native).LogError("last line before container disposal");
            await app.Services.GetRequiredService<ResourceNotificationService>().PublishUpdateAsync(native, snapshot => snapshot with { ExitCode = 31 });
            await app.DisposeAsync();
            File.ReadAllText(Path.Combine(directory, native.Name + ".console.jsonl")).ShouldContain("last line before container disposal");
            JsonElement final = StateRecords(directory).Last();
            final.GetProperty("Kind").GetString().ShouldBe("capture-stopped");
            final.GetProperty("CaptureFailed").GetBoolean().ShouldBeFalse();
            bool observedExit = StateRecords(directory).Any(record => record.TryGetProperty("ExitCode", out JsonElement code) && code.ValueKind == JsonValueKind.Number && code.GetInt32() == 31);
            observedExit.ShouldBeTrue();
        }
        finally { Directory.Delete(root, recursive: true); }
    }

    [Fact]
    public async Task DisposalReconcilesPublishedAllocationWhileStateDeliveryIsBlockedAsync()
    {
        string root = TemporaryDirectory();
        try
        {
            IDistributedApplicationBuilder builder = Builder();
            ExecutableResource native = builder.AddExecutable("memories-dapr-cli", "daprd", root).Resource;
            ExecutableResource foreign = builder.AddExecutable("foreign-dapr-cli", "daprd", root).Resource;
            await using DistributedApplication app = builder.Build();
            string directory = Path.Combine(root, "evidence");
            PlatformDaprDiagnostics capture = new(directory, ["memories"], []);
            await using var captureDisposal = capture.ConfigureAwait(true);
            await StartCaptureAsync(app, builder, capture);
            ResourceLoggerService logs = app.Services.GetRequiredService<ResourceLoggerService>();
            ResourceNotificationService notifications = app.Services.GetRequiredService<ResourceNotificationService>();
            string allocated = native.Name + "-allocated";
            // Hold only the collector's admission gate, so its existing background consumer
            // cannot bind this new instance before disposal. Aspire publication/logging stay real.
            object admission = typeof(PlatformDaprDiagnostics).GetField("_watcherGate", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic)!.GetValue(capture)!;
            Task disposal;
            lock (admission)
            {
                logs.GetLogger(native).LogInformation("logical backlog before immediate disposal");
                logs.GetLogger(allocated).LogInformation("allocated backlog before immediate disposal");
                logs.GetLogger(foreign.Name + "-allocated").LogInformation("foreign backlog must stay excluded");
                notifications.PublishUpdateAsync(native, snapshot => snapshot with { State = new("Running", null) }).IsCompletedSuccessfully.ShouldBeTrue();
                notifications.PublishUpdateAsync(foreign, foreign.Name + "-allocated", snapshot => snapshot with { State = new("Exited", null), ExitCode = 99 }).IsCompletedSuccessfully.ShouldBeTrue();
                notifications.PublishUpdateAsync(native, allocated, snapshot => snapshot with { State = new("Exited", null), ExitCode = 23 }).IsCompletedSuccessfully.ShouldBeTrue();
                disposal = capture.DisposeAsync().AsTask();
            }
            await disposal.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);
            string console = File.ReadAllText(Path.Combine(directory, native.Name + ".console.jsonl"));
            console.ShouldContain("logical backlog before immediate disposal");
            console.ShouldContain("allocated backlog before immediate disposal");
            console.ShouldNotContain("foreign backlog must stay excluded");
            StateRecords(directory).Count(record => record.GetProperty("Kind").GetString() == "log-stream-completed").ShouldBe(2);
            JsonElement final = StateRecords(directory).Last();
            final.GetProperty("Kind").GetString().ShouldBe("capture-stopped");
            final.GetProperty("CaptureFailed").GetBoolean().ShouldBeFalse();
        }
        finally { Directory.Delete(root, recursive: true); }
    }

    [Fact]
    public async Task LateAllocatedPublicInstanceRetainsBacklogAndLiveOutputAndDrainsTheSubscribedKeyAsync()
    {
        string root = TemporaryDirectory();
        try
        {
            IDistributedApplicationBuilder builder = Builder();
            ExecutableResource native = builder.AddExecutable("memories-dapr-cli", "daprd", root).Resource;
            ExecutableResource foreign = builder.AddExecutable("foreign-dapr-cli", "daprd", root).Resource;
            await using DistributedApplication app = builder.Build();
            string directory = Path.Combine(root, "evidence");
            PlatformDaprDiagnostics capture = new(directory, ["memories"], []);
            await StartCaptureAsync(app, builder, capture);
            ResourceLoggerService logs = app.Services.GetRequiredService<ResourceLoggerService>();
            ResourceNotificationService notifications = app.Services.GetRequiredService<ResourceNotificationService>();
            string consolePath = Path.Combine(directory, native.Name + ".console.jsonl");
            logs.GetLogger(native).LogInformation("logical stream line one");
            await WaitForAsync(() => File.ReadAllText(consolePath).Contains("logical stream line one", StringComparison.Ordinal));

            // DCP assigns a distinct public ResourceId after BeforeStart. Its first log line
            // can already be in the real logger backlog when that notification is delivered.
            string instance = native.Name + "-allocated";
            ILogger allocated = logs.GetLogger(instance);
            allocated.LogInformation("allocated stream backlog line one");
            logs.GetLogger(foreign.Name + "-allocated").LogInformation("foreign allocated output");
            await notifications.PublishUpdateAsync(foreign, foreign.Name + "-allocated", snapshot => snapshot with { State = new(KnownResourceStates.Running, null) });
            await notifications.PublishUpdateAsync(native, instance, snapshot => snapshot with
            {
                State = new(KnownResourceStates.Running, null), Properties = [new("executable.pid", 1729)],
            });
            await WaitForAsync(() => StateRecords(directory).Any(record => record.TryGetProperty("ResourceId", out JsonElement id) && id.GetString() == instance));
            allocated.LogError("allocated stream live final line");
            await notifications.PublishUpdateAsync(native, instance, snapshot => snapshot with { State = new("Terminated", null), ExitCode = 23 });
            await WaitForAsync(() => StateRecords(directory).Any(record => record.TryGetProperty("ResourceId", out JsonElement id) && id.GetString() == instance
                && record.TryGetProperty("ExitCode", out JsonElement code) && code.ValueKind == JsonValueKind.Number && code.GetInt32() == 23));
            await capture.DisposeAsync().AsTask().WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);

            string console = File.ReadAllText(consolePath);
            console.ShouldContain("logical stream line one");
            console.ShouldContain("allocated stream backlog line one");
            console.ShouldContain("allocated stream live final line");
            console.ShouldContain(instance);
            console.ShouldNotContain("foreign allocated output");
            JsonElement final = StateRecords(directory).Last();
            final.GetProperty("Kind").GetString().ShouldBe("capture-stopped");
            final.GetProperty("CaptureFailed").GetBoolean().ShouldBeFalse();
            StateRecords(directory).Count(record => record.GetProperty("Kind").GetString() == "log-stream-completed").ShouldBe(2);
            final.GetProperty("TerminalStateObserved").GetBoolean().ShouldBeTrue();
            final.GetProperty("ExitCodeObserved").GetBoolean().ShouldBeTrue();
            final.GetProperty("TerminalEvidence").GetString().ShouldBe("reported-state-and-exit-code");
        }
        finally { Directory.Delete(root, recursive: true); }
    }

    [Theory]
    [InlineData("Exited")]
    [InlineData("Terminated")]
    public async Task PublicConsoleAndNotificationsRetainPrivateNativeEvidenceAfterStoppingAsync(string terminalState)
    {
        string root = TemporaryDirectory();
        string workspace = Path.Combine(root, "runtime-workspace");
        string evidence = Path.Combine(root, "retained-evidence");
        Directory.CreateDirectory(workspace);
        try
        {
            IDistributedApplicationBuilder builder = Builder();
            ExecutableResource native = builder.AddExecutable("memories-dapr-cli", "daprd", workspace).Resource;
            ExecutableResource foreign = builder.AddExecutable("foreign-dapr-cli", "daprd", workspace).Resource;
            await using DistributedApplication app = builder.Build();
            PlatformDaprDiagnostics capture = new(evidence, ["memories"], ["known-channel-value-123"]);
            await StartCaptureAsync(app, builder, capture);
            ResourceLoggerService logs = app.Services.GetRequiredService<ResourceLoggerService>();
            ResourceNotificationService notifications = app.Services.GetRequiredService<ResourceNotificationService>();
            ILogger logger = logs.GetLogger(native);
            logger.LogInformation("time=2026-10-23T12:00:00Z level=info msg=\"native sidecar running\" scope=dapr.runtime");
            logger.LogInformation("known-channel-value-123 https://user:secret@example.invalid/private");
            logger.LogInformation("DAPR_API_TOKEN=never-retain-env --config private-args");
            logger.LogInformation("-----BEGIN PRIVATE KEY-----\nprivate-key-material\n-----END PRIVATE KEY-----");
            logs.GetLogger(foreign).LogInformation("foreign output must not be captured");
            await notifications.PublishUpdateAsync(native, snapshot => snapshot with
            {
                State = new(KnownResourceStates.Running, null),
                Properties = [new("executable.pid", 1729), new("executable.args", "never-retain-arguments"), new("private", "never-retain-property")],
                EnvironmentVariables = [new("PRIVATE", "never-retain-environment", true)],
                StartTimeStamp = DateTime.UtcNow,
            });
            await WaitForAsync(() => StateRecords(evidence).Any(record => record.TryGetProperty("ReportedPid", out JsonElement pid) && pid.ValueKind == JsonValueKind.Number));
            // ApplicationStopping precedes native shutdown. Capture must remain subscribed through it.
            app.Services.GetRequiredService<IHostApplicationLifetime>().StopApplication();
            logger.LogError("native fatal: control plane connection refused");
            await notifications.PublishUpdateAsync(native, snapshot => snapshot with
            {
                State = new(terminalState, null), ExitCode = 17, Properties = [], StopTimeStamp = DateTime.UtcNow,
            });
            await capture.DisposeAsync();
            Directory.Delete(workspace, recursive: true);

            string console = File.ReadAllText(Path.Combine(evidence, native.Name + ".console.jsonl"));
            console.ShouldContain("native sidecar running");
            console.ShouldContain("native fatal: control plane connection refused");
            console.ShouldContain("redacted");
            foreach (string excluded in new[] { "known-channel-value-123", "example.invalid", "never-retain", "PRIVATE KEY", "private-key-material", "foreign output" }) console.ShouldNotContain(excluded);
            JsonElement terminal = StateRecords(evidence).Last(record => record.TryGetProperty("ExitCode", out JsonElement code) && code.ValueKind == JsonValueKind.Number);
            terminal.GetProperty("Resource").GetString().ShouldBe(native.Name);
            terminal.GetProperty("ExitCode").GetInt32().ShouldBe(17);
            terminal.GetProperty("State").GetString().ShouldBe(terminalState);
            terminal.GetProperty("LastObservedPid").GetInt32().ShouldBe(1729);
            terminal.GetProperty("ReportedPid").ValueKind.ShouldBe(JsonValueKind.Null);
            terminal.GetProperty("ExitReason").GetString().ShouldBe("unavailable-from-public-resource-snapshot");
            terminal.GetProperty("ReportedStopUtc").ValueKind.ShouldBe(JsonValueKind.String);
            terminal.GetProperty("ElapsedMilliseconds").GetDouble().ShouldBeGreaterThanOrEqualTo(0);
            string metadata = File.ReadAllText(Path.Combine(evidence, native.Name + ".state.jsonl"));
            metadata.ShouldContain("capture-stopped");
            JsonElement receipt = StateRecords(evidence).Last();
            receipt.GetProperty("TerminalStateObserved").GetBoolean().ShouldBeTrue();
            receipt.GetProperty("ExitCodeObserved").GetBoolean().ShouldBeTrue();
            metadata.ShouldNotContain("never-retain");
            Directory.GetFiles(evidence).Length.ShouldBe(3);
            string hostEvidence = File.ReadAllText(Path.Combine(evidence, "apphost.lifecycle.jsonl"));
            hostEvidence.ShouldContain("capture-started");
            hostEvidence.ShouldContain("unavailable-from-managed-lifetime-hooks");
            hostEvidence.ShouldNotContain("never-retain");
            if (!OperatingSystem.IsWindows())
            {
                File.GetUnixFileMode(evidence).ShouldBe(UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
                foreach (string file in Directory.GetFiles(evidence)) File.GetUnixFileMode(file).ShouldBe(UnixFileMode.UserRead | UnixFileMode.UserWrite);
            }
        }
        finally { Directory.Delete(root, recursive: true); }
    }

    [Fact]
    public async Task DrainedPublicStreamsDoNotInventTerminalEvidenceFromAStaleRunningSnapshotAsync()
    {
        string root = TemporaryDirectory();
        try
        {
            IDistributedApplicationBuilder builder = Builder();
            ExecutableResource native = builder.AddExecutable("memories-dapr-cli", "daprd", root).Resource;
            await using DistributedApplication app = builder.Build();
            string directory = Path.Combine(root, "evidence");
            PlatformDaprDiagnostics capture = new(directory, ["memories"], []);
            await StartCaptureAsync(app, builder, capture);
            await app.Services.GetRequiredService<ResourceNotificationService>().PublishUpdateAsync(native, snapshot => snapshot with
            {
                State = new(KnownResourceStates.Running, null), Properties = [new("executable.pid", 1729)],
            });
            await capture.DisposeAsync();
            JsonElement final = StateRecords(directory).Last();
            final.GetProperty("Kind").GetString().ShouldBe("capture-stopped");
            final.GetProperty("CaptureFailed").GetBoolean().ShouldBeFalse();
            final.GetProperty("TerminalStateObserved").GetBoolean().ShouldBeFalse();
            final.GetProperty("ExitCodeObserved").GetBoolean().ShouldBeFalse();
            final.GetProperty("TerminalEvidence").GetString().ShouldBe("unavailable-final-snapshot-nonterminal");
            StateRecords(directory).Any(record => record.TryGetProperty("State", out JsonElement state) && state.GetString() == "Running").ShouldBeTrue();
        }
        finally { Directory.Delete(root, recursive: true); }
    }

    [Fact]
    public async Task PublicLogTailIsBoundedAndDisclosesTruncationWhilePreservingTheLastNativeErrorAsync()
    {
        string root = TemporaryDirectory();
        try
        {
            IDistributedApplicationBuilder builder = Builder();
            ExecutableResource native = builder.AddExecutable("memories-dapr-cli", "daprd", root).Resource;
            await using DistributedApplication app = builder.Build();
            PlatformDaprDiagnostics capture = new(Path.Combine(root, "evidence"), ["memories"], []);
            await StartCaptureAsync(app, builder, capture);
            ResourceLoggerService logs = app.Services.GetRequiredService<ResourceLoggerService>();
            ILogger logger = logs.GetLogger(native);
            for (int index = 0; index < 160; index++) logger.LogInformation("native record {Index}: {Message}", index, string.Concat(Enumerable.Repeat("bounded native text ", 180)));
            logger.LogError("last native failure before process exit");
            logs.Complete(native);
            await capture.DisposeAsync();
            string path = Path.Combine(root, "evidence", native.Name + ".console.jsonl");
            new FileInfo(path).Length.ShouldBeLessThanOrEqualTo(PlatformDaprDiagnosticResource.LogByteLimit);
            string[] lines = File.ReadAllLines(path);
            JsonElement header = JsonDocument.Parse(lines[0]).RootElement;
            header.GetProperty("Truncated").GetBoolean().ShouldBeTrue();
            header.GetProperty("DroppedRecords").GetInt64().ShouldBeGreaterThan(0);
            string.Join('\n', lines).ShouldContain("last native failure before process exit");
            // Metadata has its own bound and remains available when the console budget is exhausted.
            new FileInfo(Path.Combine(root, "evidence", native.Name + ".state.jsonl")).Length.ShouldBeLessThanOrEqualTo(PlatformDaprDiagnosticResource.StateByteLimit);
        }
        finally { Directory.Delete(root, recursive: true); }
    }

    [Fact]
    public async Task DisposalCancelsIdlePublicReadersDrainsPendingEvidenceAndIsIdempotentAsync()
    {
        string root = TemporaryDirectory();
        try
        {
            IDistributedApplicationBuilder builder = Builder();
            ExecutableResource native = builder.AddExecutable("memories-dapr-cli", "daprd", root).Resource;
            await using DistributedApplication app = builder.Build();
            string directory = Path.Combine(root, "evidence");
            PlatformDaprDiagnostics capture = new(directory, ["memories"], []);
            await StartCaptureAsync(app, builder, capture);
            ResourceLoggerService logs = app.Services.GetRequiredService<ResourceLoggerService>();
            logs.GetLogger(native).LogError("pending final console line");
            await app.Services.GetRequiredService<ResourceNotificationService>().PublishUpdateAsync(native, snapshot => snapshot with { State = new(KnownResourceStates.Exited, null), ExitCode = 23 });
            await capture.DisposeAsync().AsTask().WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);
            await capture.DisposeAsync();
            byte[][] before = Directory.GetFiles(directory).Order().Select(File.ReadAllBytes).ToArray();
            logs.GetLogger(native).LogError("after disposal must be ignored");
            await app.Services.GetRequiredService<ResourceNotificationService>().PublishUpdateAsync(native, snapshot => snapshot with { ExitCode = 99 });
            byte[][] after = Directory.GetFiles(directory).Order().Select(File.ReadAllBytes).ToArray();
            after.Length.ShouldBe(before.Length);
            for (int index = 0; index < before.Length; index++) after[index].ShouldBe(before[index]);
            File.ReadAllText(Path.Combine(directory, native.Name + ".console.jsonl")).ShouldContain("pending final console line");
            File.ReadAllText(Path.Combine(directory, native.Name + ".state.jsonl")).ShouldContain("23");
            Directory.GetFiles(directory, "*.pending").ShouldBeEmpty();
        }
        finally { Directory.Delete(root, recursive: true); }
    }

    [Fact]
    public async Task ConsolePersistenceFailureIsExplicitAndDoesNotInventAnExitReasonAsync()
    {
        string root = TemporaryDirectory();
        try
        {
            IDistributedApplicationBuilder builder = Builder();
            ExecutableResource native = builder.AddExecutable("memories-dapr-cli", "daprd", root).Resource;
            await using DistributedApplication app = builder.Build();
            string directory = Path.Combine(root, "evidence");
            PlatformDaprDiagnostics capture = new(directory, ["memories"], []);
            await StartCaptureAsync(app, builder, capture);
            string console = Path.Combine(directory, native.Name + ".console.jsonl");
            File.Delete(console);
            Directory.CreateDirectory(console);
            app.Services.GetRequiredService<ResourceLoggerService>().GetLogger(native).LogInformation("force persistence failure");
            await WaitForAsync(() => File.ReadAllText(Path.Combine(directory, native.Name + ".state.jsonl")).Contains("console-capture-failed", StringComparison.Ordinal));
            await capture.DisposeAsync();
            string metadata = File.ReadAllText(Path.Combine(directory, native.Name + ".state.jsonl"));
            JsonElement stopped = StateRecords(directory).Last();
            stopped.GetProperty("Kind").GetString().ShouldBe("capture-stopped");
            stopped.GetProperty("CaptureFailed").GetBoolean().ShouldBeTrue();
            metadata.ShouldContain("unavailable-from-public-resource-snapshot");
            metadata.ShouldNotContain("Exception");
        }
        finally { Directory.Delete(root, recursive: true); }
    }

    [Fact]
    public async Task ExistingEvidenceIsRefusedWithoutOverwritingItAsync()
    {
        string root = TemporaryDirectory();
        try
        {
            IDistributedApplicationBuilder builder = Builder();
            builder.AddExecutable("memories-dapr-cli", "daprd", root);
            await using DistributedApplication app = builder.Build();
            string directory = Path.Combine(root, "evidence");
            Directory.CreateDirectory(directory);
            string existing = Path.Combine(directory, "memories-dapr-cli.console.jsonl");
            File.WriteAllText(existing, "original evidence");
            PlatformDaprDiagnostics capture = new(directory, ["memories"], []);
            await using var captureDisposal = capture.ConfigureAwait(true);
            await Should.ThrowAsync<IOException>(() => StartCaptureAsync(app, builder, capture));
            File.ReadAllText(existing).ShouldBe("original evidence");
        }
        finally { Directory.Delete(root, recursive: true); }
    }

    [Fact]
    public async Task MultilinePemBlocksAcrossSeparateLogLinesRedactShortBodyLinesAndResumeNormalLoggingAsync()
    {
        string root = TemporaryDirectory();
        try
        {
            IDistributedApplicationBuilder builder = Builder();
            ExecutableResource native = builder.AddExecutable("memories-dapr-cli", "daprd", root).Resource;
            await using DistributedApplication app = builder.Build();
            string directory = Path.Combine(root, "evidence");
            PlatformDaprDiagnostics capture = new(directory, ["memories"], []);
            await StartCaptureAsync(app, builder, capture);
            ILogger logger = app.Services.GetRequiredService<ResourceLoggerService>().GetLogger(native);

            logger.LogInformation("time=2026-10-23T12:00:00Z level=info msg=\"before multiline pem\"");
            logger.LogInformation("-----BEGIN PRIVATE KEY-----");
            logger.LogInformation("Proc-Type: 4,ENCRYPTED");
            logger.LogInformation("DEK-Info: AES-128-CBC,0123456789ABCDEF");
            logger.LogInformation(string.Empty);
            logger.LogInformation("MIIEvAIBADAN");
            logger.LogInformation("short==");
            logger.LogInformation("-----END PRIVATE KEY-----");
            logger.LogInformation("time=2026-10-23T12:00:01Z level=info msg=\"after bare pem\"");
            logger.LogInformation("time=2026-10-23T12:00:02Z level=error msg=\"-----BEGIN RSA PRIVATE KEY-----\"");
            logger.LogInformation("time=2026-10-23T12:00:02Z level=error msg=\"MIIEowIBAAKCAQEA\"");
            logger.LogInformation("time=2026-10-23T12:00:02Z level=error msg=\"tinyBody==\"");
            logger.LogInformation("time=2026-10-23T12:00:02Z level=error msg=\"-----END RSA PRIVATE KEY-----\"");
            logger.LogInformation("time=2026-10-23T12:00:03Z level=info msg=\"after prefixed pem\"");

            await capture.DisposeAsync().AsTask().WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);

            string consolePath = Path.Combine(directory, native.Name + ".console.jsonl");
            string console = File.ReadAllText(consolePath);
            console.ShouldContain("before multiline pem");
            console.ShouldContain("after bare pem");
            console.ShouldContain("after prefixed pem");
            foreach (string excluded in new[]
            {
                "PRIVATE KEY", "Proc-Type", "DEK-Info", "MIIEvAIBADAN", "short==",
                "RSA PRIVATE KEY", "MIIEowIBAAKCAQEA", "tinyBody==",
            })
            {
                console.ShouldNotContain(excluded);
            }

            string[] messages = ConsoleMessages(consolePath);
            messages.Length.ShouldBe(14);
            messages[0].ShouldContain("before multiline pem");
            for (int index = 1; index <= 7; index++) messages[index].ShouldBe("[redacted sensitive native log]");
            messages[8].ShouldContain("after bare pem");
            for (int index = 9; index <= 12; index++) messages[index].ShouldBe("[redacted sensitive native log]");
            messages[13].ShouldContain("after prefixed pem");
        }
        finally { Directory.Delete(root, recursive: true); }
    }

    [Fact]
    public async Task SingleLineCompletePemBlockDoesNotSuppressSubsequentNormalLinesAsync()
    {
        string root = TemporaryDirectory();
        try
        {
            IDistributedApplicationBuilder builder = Builder();
            ExecutableResource native = builder.AddExecutable("memories-dapr-cli", "daprd", root).Resource;
            await using DistributedApplication app = builder.Build();
            string directory = Path.Combine(root, "evidence");
            PlatformDaprDiagnostics capture = new(directory, ["memories"], []);
            await StartCaptureAsync(app, builder, capture);
            ILogger logger = app.Services.GetRequiredService<ResourceLoggerService>().GetLogger(native);

            logger.LogInformation("-----BEGIN PRIVATE KEY-----\nshort123\n-----END PRIVATE KEY-----");
            logger.LogInformation("normal line after embedded-newline pem");
            logger.LogInformation("time=2026-10-23T12:00:00Z level=info msg=\"-----BEGIN CERTIFICATE-----abc123-----END CERTIFICATE-----\"");
            logger.LogInformation("normal line after inline pem");

            await capture.DisposeAsync().AsTask().WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);

            string consolePath = Path.Combine(directory, native.Name + ".console.jsonl");
            string console = File.ReadAllText(consolePath);
            console.ShouldContain("normal line after embedded-newline pem");
            console.ShouldContain("normal line after inline pem");
            foreach (string excluded in new[] { "PRIVATE KEY", "short123", "CERTIFICATE", "abc123" })
                console.ShouldNotContain(excluded);
        }
        finally { Directory.Delete(root, recursive: true); }
    }

    [Fact]
    public async Task UnclosedPemBlockRemainsIsolatedPerResourceAndStreamAsync()
    {
        string root = TemporaryDirectory();
        try
        {
            IDistributedApplicationBuilder builder = Builder();
            ExecutableResource memories = builder.AddExecutable("memories-dapr-cli", "daprd", root).Resource;
            ExecutableResource tenants = builder.AddExecutable("tenants-dapr-cli", "daprd", root).Resource;
            await using DistributedApplication app = builder.Build();
            string directory = Path.Combine(root, "evidence");
            PlatformDaprDiagnostics capture = new(directory, ["memories", "tenants"], []);
            await StartCaptureAsync(app, builder, capture);
            ResourceLoggerService logs = app.Services.GetRequiredService<ResourceLoggerService>();
            ResourceNotificationService notifications = app.Services.GetRequiredService<ResourceNotificationService>();

            ILogger memoriesLogger = logs.GetLogger(memories);
            ILogger tenantsLogger = logs.GetLogger(tenants);
            string allocatedMemories = memories.Name + "-allocated";
            await notifications.PublishUpdateAsync(memories, allocatedMemories, snapshot => snapshot with { State = new(KnownResourceStates.Running, null) });
            await WaitForAsync(() => StateRecords(directory).Any(record => record.TryGetProperty("ResourceId", out JsonElement id) && id.GetString() == allocatedMemories));

            memoriesLogger.LogInformation("-----BEGIN PRIVATE KEY-----");
            memoriesLogger.LogInformation("shortKeyBody1");
            memoriesLogger.LogError("memories stderr remains visible while stdout pem is unclosed");
            memoriesLogger.LogInformation("shortKeyBody2StillSuppressed");
            logs.GetLogger(allocatedMemories).LogInformation("memories allocated stream unaffected by logical stream unclosed pem");

            tenantsLogger.LogInformation("tenants stdout unaffected by memories unclosed pem");
            tenantsLogger.LogError("-----BEGIN EC PRIVATE KEY-----");
            tenantsLogger.LogError("tenantsShortErrBody");
            tenantsLogger.LogInformation("tenants stdout remains visible while stderr pem is unclosed");
            tenantsLogger.LogError("tenantsShortErrBodyStillSuppressed");

            await capture.DisposeAsync().AsTask().WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);

            string memoriesConsole = File.ReadAllText(Path.Combine(directory, memories.Name + ".console.jsonl"));
            memoriesConsole.ShouldContain("memories stderr remains visible while stdout pem is unclosed");
            memoriesConsole.ShouldContain("memories allocated stream unaffected by logical stream unclosed pem");
            foreach (string excluded in new[] { "PRIVATE KEY", "shortKeyBody1", "shortKeyBody2StillSuppressed" })
                memoriesConsole.ShouldNotContain(excluded);

            string tenantsConsole = File.ReadAllText(Path.Combine(directory, tenants.Name + ".console.jsonl"));
            tenantsConsole.ShouldContain("tenants stdout unaffected by memories unclosed pem");
            tenantsConsole.ShouldContain("tenants stdout remains visible while stderr pem is unclosed");
            foreach (string excluded in new[] { "EC PRIVATE KEY", "tenantsShortErrBody", "tenantsShortErrBodyStillSuppressed" })
                tenantsConsole.ShouldNotContain(excluded);
        }
        finally { Directory.Delete(root, recursive: true); }
    }

    [Fact]
    public async Task MismatchedPemEndMarkerDoesNotCloseSuppressionBeforeMatchingEndAsync()
    {
        string root = TemporaryDirectory();
        try
        {
            IDistributedApplicationBuilder builder = Builder();
            ExecutableResource native = builder.AddExecutable("memories-dapr-cli", "daprd", root).Resource;
            await using DistributedApplication app = builder.Build();
            string directory = Path.Combine(root, "evidence");
            PlatformDaprDiagnostics capture = new(directory, ["memories"], []);
            await StartCaptureAsync(app, builder, capture);
            ILogger logger = app.Services.GetRequiredService<ResourceLoggerService>().GetLogger(native);

            logger.LogInformation("-----BEGIN PRIVATE KEY-----");
            logger.LogInformation("shortKeyLine1");
            logger.LogInformation("-----END CERTIFICATE-----");
            logger.LogInformation("shortKeyLine2AfterMismatch");
            logger.LogInformation("-----BEGIN PUBLIC KEY-----");
            logger.LogInformation("-----END PUBLIC KEY-----");
            logger.LogInformation("shortKeyLine3AfterNested");
            logger.LogInformation("-----end   private key-----");
            logger.LogInformation("normal line after matching end");

            await capture.DisposeAsync().AsTask().WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);

            string consolePath = Path.Combine(directory, native.Name + ".console.jsonl");
            string console = File.ReadAllText(consolePath);
            console.ShouldContain("normal line after matching end");
            foreach (string excluded in new[]
            {
                "PRIVATE KEY", "CERTIFICATE", "PUBLIC KEY",
                "shortKeyLine1", "shortKeyLine2AfterMismatch", "shortKeyLine3AfterNested",
            })
            {
                console.ShouldNotContain(excluded);
            }

            string[] messages = ConsoleMessages(consolePath);
            messages.Length.ShouldBe(9);
            for (int index = 0; index < 8; index++) messages[index].ShouldBe("[redacted sensitive native log]");
            messages[8].ShouldContain("normal line after matching end");
        }
        finally { Directory.Delete(root, recursive: true); }
    }

    [Fact]
    public void BackToBackPemBlocksAndEndFollowedByBeginOnSameLineSuppressBothBlocks()
    {
        PlatformDaprDiagnosticRedactor redactor = new(["known-channel-value-123"]);
        string? openPemLabel = null;

        // Back-to-back multiline PEM blocks on separate lines.
        redactor.Redact("-----BEGIN CERTIFICATE-----", ref openPemLabel).ShouldBe("[redacted sensitive native log]");
        openPemLabel.ShouldBe("CERTIFICATE");
        redactor.Redact("certBody1", ref openPemLabel).ShouldBe("[redacted sensitive native log]");
        openPemLabel.ShouldBe("CERTIFICATE");
        redactor.Redact("-----END CERTIFICATE-----", ref openPemLabel).ShouldBe("[redacted sensitive native log]");
        openPemLabel.ShouldBeNull();
        redactor.Redact("-----BEGIN PRIVATE KEY-----", ref openPemLabel).ShouldBe("[redacted sensitive native log]");
        openPemLabel.ShouldBe("PRIVATE KEY");
        redactor.Redact("keyBody1", ref openPemLabel).ShouldBe("[redacted sensitive native log]");
        openPemLabel.ShouldBe("PRIVATE KEY");
        redactor.Redact("-----END PRIVATE KEY-----", ref openPemLabel).ShouldBe("[redacted sensitive native log]");
        openPemLabel.ShouldBeNull();
        redactor.Redact("after back-to-back blocks", ref openPemLabel).ShouldBe("after back-to-back blocks");
        openPemLabel.ShouldBeNull();

        // END followed immediately or after whitespace by BEGIN on the same line keeps suppression active.
        redactor.Redact("-----BEGIN CERTIFICATE-----", ref openPemLabel).ShouldBe("[redacted sensitive native log]");
        openPemLabel.ShouldBe("CERTIFICATE");
        redactor.Redact("certShort", ref openPemLabel).ShouldBe("[redacted sensitive native log]");
        openPemLabel.ShouldBe("CERTIFICATE");
        redactor.Redact("-----END CERTIFICATE----------BEGIN PRIVATE KEY-----", ref openPemLabel).ShouldBe("[redacted sensitive native log]");
        openPemLabel.ShouldBe("PRIVATE KEY");
        redactor.Redact("keyShortAfterAdjacent", ref openPemLabel).ShouldBe("[redacted sensitive native log]");
        openPemLabel.ShouldBe("PRIVATE KEY");
        redactor.Redact("-----END PRIVATE KEY----- -----BEGIN EC PRIVATE KEY-----", ref openPemLabel).ShouldBe("[redacted sensitive native log]");
        openPemLabel.ShouldBe("EC PRIVATE KEY");
        redactor.Redact("ecShortAfterSpaced", ref openPemLabel).ShouldBe("[redacted sensitive native log]");
        openPemLabel.ShouldBe("EC PRIVATE KEY");
        redactor.Redact("-----end ec private key-----", ref openPemLabel).ShouldBe("[redacted sensitive native log]");
        openPemLabel.ShouldBeNull();
        redactor.Redact("normal log after chained blocks", ref openPemLabel).ShouldBe("normal log after chained blocks");
        openPemLabel.ShouldBeNull();

        // A five-dash non-PEM divider still redacts that single line without entering PEM block suppression.
        redactor.Redact("----- section divider -----", ref openPemLabel).ShouldBe("[redacted sensitive native log]");
        openPemLabel.ShouldBeNull();
        redactor.Redact("normal log after divider", ref openPemLabel).ShouldBe("normal log after divider");
        openPemLabel.ShouldBeNull();

        // Single-line stateless Redact(string) behavior remains intact.
        redactor.Redact("known-channel-value-123 https://example.invalid/private").ShouldBe("[redacted] [redacted endpoint]");
        redactor.Redact("-----BEGIN PRIVATE KEY-----").ShouldBe("[redacted sensitive native log]");
        redactor.Redact("plain status message").ShouldBe("plain status message");
    }

    private static IDistributedApplicationBuilder Builder()
    {
        IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
        {
            Args = [], AssemblyName = typeof(PlatformDaprDiagnostics).Assembly.GetName().Name, DisableDashboard = true, AllowUnsecuredTransport = true,
        });
        builder.Configuration["DcpPublisher:CliPath"] = Path.Combine(Path.GetTempPath(), "native-capture-dcp-not-started");
        builder.Configuration["DcpPublisher:DashboardPath"] = Path.Combine(Path.GetTempPath(), "native-capture-dashboard-not-started");
        return builder;
    }

    private static string TemporaryDirectory()
    {
        string root = Path.Combine(Path.GetTempPath(), "platform-native-diagnostics-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(root);
        return root;
    }

    private static async Task StartCaptureAsync(DistributedApplication app, IDistributedApplicationBuilder builder, PlatformDaprDiagnostics capture)
    {
        IDistributedApplicationEventing eventing = app.Services.GetRequiredService<IDistributedApplicationEventing>();
        await capture.SubscribeAsync(eventing, builder.ExecutionContext, TestContext.Current.CancellationToken).ConfigureAwait(true);
        await eventing.PublishAsync(new BeforeStartEvent(app.Services, app.Services.GetRequiredService<DistributedApplicationModel>()), TestContext.Current.CancellationToken).ConfigureAwait(true);
        // Real DCP allocation publishes a public instance notification after BeforeStart.
        ResourceNotificationService notifications = app.Services.GetRequiredService<ResourceNotificationService>();
        foreach (IResource resource in app.Services.GetRequiredService<DistributedApplicationModel>().Resources)
            await notifications.PublishUpdateAsync(resource, snapshot => snapshot).ConfigureAwait(true);
    }

    private static JsonElement[] StateRecords(string directory) => File.ReadAllLines(Path.Combine(directory, "memories-dapr-cli.state.jsonl"))
        .Select(line => JsonSerializer.Deserialize<JsonElement>(line)).ToArray();

    private static string[] ConsoleMessages(string consolePath) => File.ReadAllLines(consolePath)
        .Select(line => JsonSerializer.Deserialize<JsonElement>(line))
        .Where(record => record.GetProperty("Kind").GetString() == "native-console")
        .Select(record => record.GetProperty("Message").GetString()!)
        .ToArray();

    private static async Task WaitForAsync(Func<bool> condition)
    {
        long start = Stopwatch.GetTimestamp();
        while (!condition())
        {
            if (Stopwatch.GetElapsedTime(start) > TimeSpan.FromSeconds(5)) throw new TimeoutException("Public capture did not retain the expected observation.");
            await Task.Delay(10, TestContext.Current.CancellationToken).ConfigureAwait(true);
        }
    }
}
