namespace Hexalith.Platform.Composition.Tests;

using System.Diagnostics;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Microsoft.Extensions.DependencyInjection;
using Shouldly;

public sealed class PlatformRetentionObservationTests
{
    private const string ApprovedDaprManifestDigest = "edbe3fc30d7efc90869411666fd03b70bb89eafed382bb37ff9a6de2fcab914b";
    private const string DefaultContainerId = "1111111111111111111111111111111111111111111111111111111111111111";
    private const string DefaultLoadedImageId = "sha256:2222222222222222222222222222222222222222222222222222222222222222";

    private static readonly (string Name, string EntryDll, int HttpPort, int DaprPort, int OwnerPid, int AppPid, int SidecarOwnerPid, int SidecarDaprdPid)[] MemoriesServices =
    [
        ("memories", "Hexalith.Memories.Server.dll", 32001, 35001, 1000, 1003, 4000, 4002),
        ("memories-access-telemetry-clock", "Hexalith.Memories.AccessTelemetry.Clock.dll", 32002, 35002, 2000, 2001, 5000, 5001),
        ("memories-access-telemetry", "Hexalith.Memories.AccessTelemetry.dll", 32003, 35003, 3000, 3001, 6000, 6001),
    ];

    [Fact]
    public void SelectedProfilePreservesProductionObservationDefaults()
    {
        string tempRoot = Path.Combine(Path.GetTempPath(), "retention-observe-defaults-" + Guid.NewGuid().ToString("N"));
        try
        {
            PlatformRetentionProfile profile = CreateProfile(tempRoot, out _);
            profile.ProcRoot.ShouldBe("/proc");
            profile.ProcessRunner.ShouldBe((Func<ProcessStartInfo, TimeSpan, CancellationToken, Task<CompositionProcessResult>>)CompositionProcess.RunAsync);
            profile.RuntimeArtifactVerifier.ShouldBe((Func<string, string, string, string, bool>)CompositionRuntimeArtifactVerifier.Verify);
            profile.IsSupportedHostOperatingSystem.ShouldBe((Func<bool>)OperatingSystem.IsLinux);
        }
        finally
        {
            if (Directory.Exists(tempRoot)) Directory.Delete(tempRoot, recursive: true);
        }
    }

    [Theory]
    [InlineData("tagged", "TLSv1.3")]
    [InlineData("digest-only", "TLSv1.2")]
    public async Task ObserveAsyncReturnsCompleteObservationAndPrivateAccessFileOnHappyPathAsync(string requestedForm, string tlsVersion)
    {
        OperatingSystem.IsLinux().ShouldBeTrue("PlatformRetentionProfile.ObserveAsync procfs and Linux statx tests require Linux.");

        await using RetentionObservationFixture fixture = await RetentionObservationFixture.CreateAsync(new ObservationScenario
        {
            RequestedImageForm = requestedForm,
            SqlOutput = $"180006|t|{tlsVersion}|telemetry_observer|on",
            IncludeExtraMapsNoise = true,
        }).ConfigureAwait(true);

        CompositionTestObservation observation = await fixture.ObserveAsync().ConfigureAwait(true);

        observation.IsComplete.ShouldBeTrue();
        observation.RunId.ShouldBe(fixture.Plan.RunId);
        observation.ModuleId.ShouldBe("memories");
        observation.ProfileHash.ShouldBe(fixture.Profile.ProfileHash);
        observation.ProfileJson.ShouldBe(fixture.Profile.CanonicalJson);
        observation.PostgresqlContainerId.ShouldBe(DefaultContainerId);
        observation.ObservedBackendIdentity.ShouldBe($"{PlatformRetentionProfile.PostgresImage}/180006|t|{tlsVersion}|telemetry_observer|on/{DefaultLoadedImageId}");
        observation.ObservedRuntimeHash.ShouldBe(fixture.ExpectedRuntimeHash);
        observation.RuntimeArtifactVerified.ShouldBeTrue();
        observation.GatePath.ShouldBe(Path.Combine(fixture.RenderedDirectory, "retention", "gate.json"));
        observation.AccessPath.ShouldBe(Path.Combine(fixture.RenderedDirectory, "retention", "access.json"));

        observation.Endpoints.Count.ShouldBe(6);
        foreach (var service in MemoriesServices)
        {
            observation.Endpoints[service.Name].ShouldBe(new Uri($"http://127.0.0.1:{service.HttpPort}"));
            observation.Endpoints[service.Name + "/dapr"].ShouldBe(new Uri($"http://127.0.0.1:{service.DaprPort}"));
            observation.ServiceRetentionSeconds[service.Name].ShouldBe(3600);
        }

        observation.ServiceRetentionSeconds.Count.ShouldBe(3);
        observation.LoadedArtifactHashes.Count.ShouldBe(4);
        foreach (KeyValuePair<string, string> expected in fixture.ExpectedLoadedArtifactHashes)
        {
            observation.LoadedArtifactHashes[expected.Key].ShouldBe(expected.Value);
        }

        observation.LoadedArtifactHashes.Keys.ShouldNotContain(key => key.Contains("Other.Library.dll", StringComparison.Ordinal));
        observation.LoadedArtifactHashes.Keys.ShouldNotContain(key => key.Contains(".pdb", StringComparison.Ordinal));
        observation.LoadedArtifactHashes.Keys.ShouldNotContain(key => key.Contains("Foreign", StringComparison.Ordinal));

        string expectedCandidateHash = Convert.ToHexStringLower(SHA256.HashData(
            JsonSerializer.SerializeToUtf8Bytes(fixture.ExpectedLoadedArtifactHashes.OrderBy(pair => pair.Key, StringComparer.Ordinal))));
        observation.ObservedCandidateHash.ShouldBe(expectedCandidateHash);

        // Verify exact Docker CLI invocations and arguments.
        fixture.DockerCalls.Count.ShouldBe(3);
        fixture.DockerCalls[0].FileName.ShouldBe("docker");
        fixture.DockerCalls[0].Arguments.ShouldBe(["inspect", "hexalith-retention-" + fixture.Plan.RunId]);
        fixture.DockerCalls[1].FileName.ShouldBe("docker");
        fixture.DockerCalls[1].Arguments.ShouldBe(["image", "inspect", DefaultLoadedImageId]);
        fixture.DockerCalls[2].FileName.ShouldBe("docker");
        fixture.DockerCalls[2].Arguments.ShouldBe([
            "exec",
            "--env", "PGSSLMODE=verify-full",
            "--env", "PGSSLROOTCERT=/run/retention/ca.pem",
            "--env", "PGPASSFILE=/run/retention/pgpass",
            DefaultContainerId,
            "psql",
            "-h", "127.0.0.1",
            "-U", "telemetry_observer",
            "-d", "telemetry",
            "-w", "-XAt", "-c",
            "SELECT current_setting('server_version_num'),ssl,version,current_user,current_setting('default_transaction_read_only') FROM pg_stat_ssl WHERE pid=pg_backend_pid()",
        ]);

        // Verify exact OCI runtime verifier arguments.
        fixture.RuntimeVerifierCalls.Count.ShouldBe(1);
        fixture.RuntimeVerifierCalls[0].ShouldBe((
            Path.Combine(fixture.Plan.DaprHome, ".dapr", "runtime-image.oci.tar"),
            PlatformRetentionProfile.DaprImage.Split("@sha256:")[1],
            ApprovedDaprManifestDigest,
            fixture.DaprdBinaryPath));

        // Verify access.json mode (0600) and token-only filtering.
        File.Exists(observation.AccessPath).ShouldBeTrue();
        if (!OperatingSystem.IsWindows())
        {
            File.GetUnixFileMode(observation.AccessPath!).ShouldBe(UnixFileMode.UserRead | UnixFileMode.UserWrite);
        }
        string accessJson = await File.ReadAllTextAsync(observation.AccessPath!, TestContext.Current.CancellationToken).ConfigureAwait(true);
        accessJson.ShouldNotContain("POSTGRES_PASSWORD");
        accessJson.ShouldNotContain("SECRET_KEY");
        accessJson.ShouldNotContain("retentionSeconds");
        using JsonDocument accessDocument = JsonDocument.Parse(accessJson);
        foreach (var service in MemoriesServices)
        {
            JsonElement entry = accessDocument.RootElement.GetProperty(service.Name);
            string[] keys = entry.EnumerateObject().Select(property => property.Name).OrderBy(name => name, StringComparer.Ordinal).ToArray();
            keys.ShouldBe(["APP_API_TOKEN", "DAPR_API_TOKEN"]);
            entry.GetProperty("APP_API_TOKEN").GetString().ShouldBe($"app-token-{service.Name}");
            entry.GetProperty("DAPR_API_TOKEN").GetString().ShouldBe($"dapr-token-{service.Name}");
        }
    }

    [Fact]
    public async Task ObserveAsyncThrowsWhenCandidateMappingIsDeletedAsync()
    {
        OperatingSystem.IsLinux().ShouldBeTrue("PlatformRetentionProfile.ObserveAsync procfs and Linux statx tests require Linux.");

        await using RetentionObservationFixture fixture = await RetentionObservationFixture.CreateAsync(new ObservationScenario
        {
            IncludeDeletedCandidateMapping = true,
        }).ConfigureAwait(true);

        InvalidDataException exception = await Should.ThrowAsync<InvalidDataException>(() => fixture.ObserveAsync()).ConfigureAwait(true);
        exception.Message.ShouldBe("A candidate mapping was deleted.");
        fixture.DockerCalls.ShouldBeEmpty();
    }

    [Fact]
    public async Task ObserveAsyncThrowsWhenMappedCandidateFileInodeDoesNotMatchStatxAsync()
    {
        OperatingSystem.IsLinux().ShouldBeTrue("PlatformRetentionProfile.ObserveAsync procfs and Linux statx tests require Linux.");

        await using RetentionObservationFixture fixture = await RetentionObservationFixture.CreateAsync(new ObservationScenario
        {
            CorruptCandidateMappingInode = true,
        }).ConfigureAwait(true);

        InvalidDataException exception = await Should.ThrowAsync<InvalidDataException>(() => fixture.ObserveAsync()).ConfigureAwait(true);
        exception.Message.ShouldBe("The mapped artifact pathname was replaced.");
        fixture.DockerCalls.ShouldBeEmpty();
    }

    [Theory]
    [InlineData("wrong-digest")]
    [InlineData("empty-repo-digests")]
    [InlineData("mismatched-id")]
    public async Task ObserveAsyncFailsClosedBeforeDockerExecWhenBoundBackendImageRejectsLoadedImageAsync(string scenario)
    {
        OperatingSystem.IsLinux().ShouldBeTrue("PlatformRetentionProfile.ObserveAsync procfs and Linux statx tests require Linux.");

        await using RetentionObservationFixture fixture = await RetentionObservationFixture.CreateAsync(new ObservationScenario
        {
            LoadedImageBindingFailure = scenario,
        }).ConfigureAwait(true);

        InvalidDataException exception = await Should.ThrowAsync<InvalidDataException>(() => fixture.ObserveAsync()).ConfigureAwait(true);
        exception.Message.ShouldBe("The loaded PostgreSQL image does not bind the approved digest.");
        fixture.DockerCalls.Count.ShouldBe(2);
        fixture.DockerCalls.Select(call => call.Arguments[0]).ShouldBe(["inspect", "image"]);
    }

    [Theory]
    [InlineData("malformed-image-id", "The loaded PostgreSQL image identity is unavailable.", 1)]
    [InlineData("uppercase-image-id", "The loaded PostgreSQL image identity is unavailable.", 1)]
    [InlineData("image-inspect-nonzero", "The loaded PostgreSQL image cannot be inspected locally.", 2)]
    [InlineData("image-inspect-timeout", "The loaded PostgreSQL image cannot be inspected locally.", 2)]
    public async Task ObserveAsyncFailsClosedBeforeDockerExecWhenLoadedImageIsInvalidOrUninspectableAsync(string scenario, string expectedMessage, int expectedDockerCalls)
    {
        OperatingSystem.IsLinux().ShouldBeTrue("PlatformRetentionProfile.ObserveAsync procfs and Linux statx tests require Linux.");

        await using RetentionObservationFixture fixture = await RetentionObservationFixture.CreateAsync(new ObservationScenario
        {
            UninspectableImageFailure = scenario,
        }).ConfigureAwait(true);

        InvalidDataException exception = await Should.ThrowAsync<InvalidDataException>(() => fixture.ObserveAsync()).ConfigureAwait(true);
        exception.Message.ShouldBe(expectedMessage);
        fixture.DockerCalls.Count.ShouldBe(expectedDockerCalls);
        fixture.DockerCalls.ShouldNotContain(call => call.Arguments[0] == "exec");
    }

    [Theory]
    [InlineData("inspect-nonzero", 1, false)]
    [InlineData("inspect-timeout", 1, false)]
    [InlineData("wrong-run-label", 1, false)]
    [InlineData("unapproved-requested-image", 1, false)]
    [InlineData("psql-nonzero", 3, true)]
    [InlineData("psql-timeout", 3, true)]
    [InlineData("psql-non-tls", 3, true)]
    [InlineData("psql-wrong-version", 3, true)]
    [InlineData("psql-writable", 3, true)]
    public async Task ObserveAsyncReturnsPartialObservationWithoutBackendIdentityWhenBackendIsUnavailableOrUnapprovedAsync(string scenario, int expectedDockerCalls, bool expectsContainerId)
    {
        OperatingSystem.IsLinux().ShouldBeTrue("PlatformRetentionProfile.ObserveAsync procfs and Linux statx tests require Linux.");

        await using RetentionObservationFixture fixture = await RetentionObservationFixture.CreateAsync(new ObservationScenario
        {
            BackendUnavailableScenario = scenario,
        }).ConfigureAwait(true);

        CompositionTestObservation observation = await fixture.ObserveAsync().ConfigureAwait(true);

        observation.ObservedBackendIdentity.ShouldBeNull();
        observation.IsComplete.ShouldBeFalse();
        observation.PostgresqlContainerId.ShouldBe(expectsContainerId ? DefaultContainerId : null);
        fixture.DockerCalls.Count.ShouldBe(expectedDockerCalls);
        if (expectedDockerCalls == 1)
        {
            fixture.DockerCalls.ShouldNotContain(call => call.Arguments[0] == "exec");
        }
    }

    [Theory]
    [InlineData("default-verifier-no-oci-tar", true)]
    [InlineData("verifier-returns-false", true)]
    [InlineData("missing-sidecar-state", false)]
    [InlineData("wrong-exe-link-target", false)]
    public async Task ObserveAsyncReturnsUnverifiedRuntimeObservationOnNegativeRuntimeCasesAsync(string scenario, bool expectsRuntimeHash)
    {
        OperatingSystem.IsLinux().ShouldBeTrue("PlatformRetentionProfile.ObserveAsync procfs and Linux statx tests require Linux.");

        await using RetentionObservationFixture fixture = await RetentionObservationFixture.CreateAsync(new ObservationScenario
        {
            RuntimeFailureScenario = scenario,
        }).ConfigureAwait(true);

        CompositionTestObservation observation = await fixture.ObserveAsync().ConfigureAwait(true);

        observation.RuntimeArtifactVerified.ShouldBeFalse();
        observation.IsComplete.ShouldBeFalse();
        observation.ObservedRuntimeHash.ShouldBe(expectsRuntimeHash ? fixture.ExpectedRuntimeHash : null);
        if (scenario == "verifier-returns-false")
        {
            fixture.RuntimeVerifierCalls.Count.ShouldBe(1);
        }
        else if (!expectsRuntimeHash)
        {
            fixture.RuntimeVerifierCalls.ShouldBeEmpty();
        }
    }

    [Theory]
    [InlineData("missing-retention-seconds")]
    [InlineData("wrong-profile-hash")]
    [InlineData("unallocated-http-endpoint")]
    [InlineData("zero-matching-app-pids")]
    [InlineData("two-matching-app-pids")]
    [InlineData("missing-resource-state")]
    public async Task ObserveAsyncOmitsIncompleteServiceOrArtifactEvidenceWithoutThrowingAsync(string scenario)
    {
        OperatingSystem.IsLinux().ShouldBeTrue("PlatformRetentionProfile.ObserveAsync procfs and Linux statx tests require Linux.");

        await using RetentionObservationFixture fixture = await RetentionObservationFixture.CreateAsync(new ObservationScenario
        {
            IncompleteServiceScenario = scenario,
        }).ConfigureAwait(true);

        CompositionTestObservation observation = await fixture.ObserveAsync().ConfigureAwait(true);

        observation.IsComplete.ShouldBeFalse();

        switch (scenario)
        {
            case "missing-retention-seconds":
            case "wrong-profile-hash":
                observation.ServiceRetentionSeconds.Count.ShouldBe(2);
                observation.ServiceRetentionSeconds.ContainsKey("memories").ShouldBeFalse();
                observation.ObservedCandidateHash.ShouldNotBeNull();
                break;

            case "unallocated-http-endpoint":
                observation.Endpoints.Count.ShouldBe(5);
                observation.Endpoints.ContainsKey("memories").ShouldBeFalse();
                observation.Endpoints.ContainsKey("memories/dapr").ShouldBeTrue();
                observation.ObservedCandidateHash.ShouldNotBeNull();
                break;

            case "zero-matching-app-pids":
            case "two-matching-app-pids":
            case "missing-resource-state":
                observation.ObservedCandidateHash.ShouldBeNull();
                observation.ServiceRetentionSeconds.Count.ShouldBe(2);
                observation.ServiceRetentionSeconds.ContainsKey("memories").ShouldBeFalse();
                observation.LoadedArtifactHashes.Keys.ShouldNotContain(key => key.StartsWith("memories/", StringComparison.Ordinal));
                break;

            default:
                throw new ArgumentOutOfRangeException(nameof(scenario), scenario, null);
        }
    }

    [Fact]
    public async Task ObserveAsyncRefusesUnsupportedHostOperatingSystemEvenWhenOciArtifactIsLinuxAmd64Async()
    {
        OperatingSystem.IsLinux().ShouldBeTrue("PlatformRetentionProfile.ObserveAsync procfs and Linux statx tests require Linux.");

        await using RetentionObservationFixture fixture = await RetentionObservationFixture.CreateAsync(new ObservationScenario()).ConfigureAwait(true);
        fixture.Profile.IsSupportedHostOperatingSystem = static () => false;

        PlatformNotSupportedException refusal = await Should.ThrowAsync<PlatformNotSupportedException>(() => fixture.ObserveAsync()).ConfigureAwait(true);
        refusal.Message.ShouldContain("Linux");
        refusal.Message.ShouldContain("/proc");
        fixture.DockerCalls.ShouldBeEmpty();
        fixture.RuntimeVerifierCalls.ShouldBeEmpty();
        File.Exists(Path.Combine(fixture.RenderedDirectory, "retention", "access.json")).ShouldBeFalse();
    }

    private static PlatformRetentionProfile CreateProfile(string tempRoot, out CompositionRunPlan plan)
    {
        string platformRoot = Path.Combine(tempRoot, "platform");
        string workspace = Path.Combine(tempRoot, "workspace");
        string daprHome = Path.Combine(tempRoot, "dapr-home");
        string candidateRoot = Path.Combine(platformRoot, "references", "Hexalith.Memories");
        Directory.CreateDirectory(candidateRoot);
        Directory.CreateDirectory(workspace);
        Directory.CreateDirectory(daprHome);

        DateTimeOffset now = DateTimeOffset.UtcNow;
        SourceMapping mapping = new(
            WorkspaceMode.Source,
            platformRoot,
            "memories",
            [new SourceMappingEntry("Hexalith.Memories", "source", candidateRoot)],
            HasGit: false);
        plan = CompositionRunPlanFactory.Create(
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
            SelectedTest = new(
                "memories",
                "functional-retention",
                "python3",
                "tools/verify-access-telemetry-lifecycle.py",
                new string('a', 64),
                new string('b', 64),
                14400,
                900,
                now,
                now.AddHours(4),
                now.AddHours(4),
                "source")
            {
                DaprRuntimeVersion = "1.18.1",
            },
        };
        return PlatformRetentionProfile.Select(plan, platformRoot).ShouldNotBeNull();
    }

    private static string FormatMapsLine(string filePath, string addressRange = "00400000-00401000", string permissions = "r-xp", ulong inodeOffset = 0)
    {
        using FileStream stream = new(filePath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);
        int statusCode = Statx(stream.SafeFileHandle.DangerousGetHandle().ToInt32(), string.Empty, 0x1000, 0x7ff, out StatxStatus status);
        statusCode.ShouldBe(0);
        ulong inode = status.Inode + inodeOffset;
        return $"{addressRange} {permissions} 00000000 {status.Major:x2}:{status.Minor:x2} {inode.ToString(CultureInfo.InvariantCulture)} {filePath}";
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

    private sealed record DockerCall(string FileName, string[] Arguments, TimeSpan Timeout);

    private sealed record ObservationScenario
    {
        public string RequestedImageForm { get; init; } = "tagged";
        public string SqlOutput { get; init; } = "180006|t|TLSv1.3|telemetry_observer|on";
        public bool IncludeExtraMapsNoise { get; init; }
        public bool IncludeDeletedCandidateMapping { get; init; }
        public bool CorruptCandidateMappingInode { get; init; }
        public string? LoadedImageBindingFailure { get; init; }
        public string? UninspectableImageFailure { get; init; }
        public string? BackendUnavailableScenario { get; init; }
        public string? RuntimeFailureScenario { get; init; }
        public string? IncompleteServiceScenario { get; init; }
    }

    private sealed class RetentionObservationFixture : IAsyncDisposable
    {
        private readonly string _root;
        private readonly DistributedApplication _app;

        private RetentionObservationFixture(
            string root,
            string renderedDirectory,
            string daprdBinaryPath,
            string expectedRuntimeHash,
            CompositionRunPlan plan,
            PlatformRetentionProfile profile,
            DistributedApplication app,
            Dictionary<string, string> expectedLoadedArtifactHashes,
            List<DockerCall> dockerCalls,
            List<(string Archive, string ImageDigest, string ManifestDigest, string Binary)> runtimeVerifierCalls)
        {
            _root = root;
            RenderedDirectory = renderedDirectory;
            DaprdBinaryPath = daprdBinaryPath;
            ExpectedRuntimeHash = expectedRuntimeHash;
            Plan = plan;
            Profile = profile;
            _app = app;
            ExpectedLoadedArtifactHashes = expectedLoadedArtifactHashes;
            DockerCalls = dockerCalls;
            RuntimeVerifierCalls = runtimeVerifierCalls;
        }

        public string RenderedDirectory { get; }
        public string DaprdBinaryPath { get; }
        public string ExpectedRuntimeHash { get; }
        public CompositionRunPlan Plan { get; }
        public PlatformRetentionProfile Profile { get; }
        public IReadOnlyDictionary<string, string> ExpectedLoadedArtifactHashes { get; }
        public IReadOnlyList<DockerCall> DockerCalls { get; }
        public IReadOnlyList<(string Archive, string ImageDigest, string ManifestDigest, string Binary)> RuntimeVerifierCalls { get; }

        public Task<CompositionTestObservation> ObserveAsync()
            => Profile.ObserveAsync(_app.Services, TestContext.Current.CancellationToken);

        public static async Task<RetentionObservationFixture> CreateAsync(ObservationScenario scenario)
        {
            string root = Path.Combine(Path.GetTempPath(), "retention-observe-" + Guid.NewGuid().ToString("N"));
            DistributedApplication? app = null;
            try
            {
                string procRoot = Path.Combine(root, "proc");
                string renderedDirectory = Path.Combine(root, "rendered");
                Directory.CreateDirectory(procRoot);
                Directory.CreateDirectory(renderedDirectory);

                PlatformRetentionProfile profile = CreateProfile(root, out CompositionRunPlan plan);
                profile.Prepare(renderedDirectory, 54321);
                profile.ProcRoot = procRoot;

                string candidateRoot = plan.SourceMapping!.Entries.Single(entry => entry.Identity == "Hexalith.Memories").Path!;
                string candidateBin = Path.Combine(candidateRoot, "bin");
                Directory.CreateDirectory(candidateBin);

                // Real daprd binary and alternative binary for negative symlink tests.
                string daprBinDir = Path.Combine(plan.DaprHome, ".dapr", "bin");
                Directory.CreateDirectory(daprBinDir);
                string daprdPath = Path.Combine(daprBinDir, "daprd");
                byte[] daprdBytes = Encoding.UTF8.GetBytes("synthetic-daprd-1.18.1-binary");
                await File.WriteAllBytesAsync(daprdPath, daprdBytes, TestContext.Current.CancellationToken).ConfigureAwait(true);
                string expectedRuntimeHash = Convert.ToHexStringLower(SHA256.HashData(daprdBytes));

                string decoyBinaryPath = Path.Combine(root, "other-runtime-binary");
                await File.WriteAllBytesAsync(decoyBinaryPath, Encoding.UTF8.GetBytes("decoy-binary"), TestContext.Current.CancellationToken).ConfigureAwait(true);

                // Create real candidate DLLs and optional noise files.
                Dictionary<string, string> expectedLoaded = new(StringComparer.Ordinal);
                string sharedDllPath = Path.Combine(candidateBin, "Hexalith.Memories.Shared.dll");
                byte[] sharedDllBytes = Encoding.UTF8.GetBytes("memories-shared-dll-content");
                await File.WriteAllBytesAsync(sharedDllPath, sharedDllBytes, TestContext.Current.CancellationToken).ConfigureAwait(true);

                string otherDllPath = Path.Combine(candidateBin, "Other.Library.dll");
                string pdbPath = Path.Combine(candidateBin, "Hexalith.Memories.Server.pdb");
                string foreignDir = Path.Combine(root, "foreign");
                Directory.CreateDirectory(foreignDir);
                string foreignDllPath = Path.Combine(foreignDir, "Hexalith.Memories.Foreign.dll");
                if (scenario.IncludeExtraMapsNoise)
                {
                    await File.WriteAllBytesAsync(otherDllPath, Encoding.UTF8.GetBytes("other-library"), TestContext.Current.CancellationToken).ConfigureAwait(true);
                    await File.WriteAllBytesAsync(pdbPath, Encoding.UTF8.GetBytes("memories-pdb"), TestContext.Current.CancellationToken).ConfigureAwait(true);
                    await File.WriteAllBytesAsync(foreignDllPath, Encoding.UTF8.GetBytes("foreign-memories-dll"), TestContext.Current.CancellationToken).ConfigureAwait(true);
                }

                IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
                {
                    Args = [],
                    AssemblyName = typeof(PlatformRetentionObservationTests).Assembly.GetName().Name,
                    DisableDashboard = true,
                    AllowUnsecuredTransport = true,
                });
                builder.Configuration["DcpPublisher:CliPath"] = Path.Combine(root, "test-dcp-not-started");
                builder.Configuration["DcpPublisher:DashboardPath"] = Path.Combine(root, "test-dashboard-not-started");

                Dictionary<string, ExecutableResource> appResources = new(StringComparer.Ordinal);
                Dictionary<string, ExecutableResource> sidecarResources = new(StringComparer.Ordinal);

                foreach (var service in MemoriesServices)
                {
                    string entryDllPath = Path.Combine(candidateBin, service.EntryDll);
                    byte[] entryBytes = Encoding.UTF8.GetBytes($"candidate-bytes-{service.Name}");
                    await File.WriteAllBytesAsync(entryDllPath, entryBytes, TestContext.Current.CancellationToken).ConfigureAwait(true);
                    string entryHash = Convert.ToHexStringLower(SHA256.HashData(entryBytes));
                    expectedLoaded[$"{service.Name}/bin/{service.EntryDll}"] = entryHash;

                    IResourceBuilder<ExecutableResource> appBuilder = builder
                        .AddExecutable(service.Name, "dotnet", candidateRoot)
                        .WithHttpEndpoint(port: service.HttpPort, name: "http");

                    bool allocateHttp = !(scenario.IncompleteServiceScenario == "unallocated-http-endpoint" && service.Name == "memories");
                    if (allocateHttp)
                    {
                        EndpointAnnotation endpoint = appBuilder.Resource.Annotations.OfType<EndpointAnnotation>().Single(annotation => annotation.Name == "http");
                        endpoint.AllocatedEndpoint = new AllocatedEndpoint(endpoint, "127.0.0.1", service.HttpPort);
                    }

                    Dictionary<string, string> environment = new(StringComparer.Ordinal)
                    {
                        ["APP_API_TOKEN"] = $"app-token-{service.Name}",
                        ["DAPR_API_TOKEN"] = $"dapr-token-{service.Name}",
                        ["POSTGRES_PASSWORD"] = "never-leak-postgres-password",
                        ["SECRET_KEY"] = "never-leak-secret-key",
                        ["retentionSeconds"] = "3600",
                    };
                    profile.Track(appBuilder.Resource, service.DaprPort, environment);
                    appResources[service.Name] = appBuilder.Resource;

                    IResourceBuilder<ExecutableResource> sidecarBuilder = builder.AddExecutable(service.Name + "-dapr-cli", "daprd", root);
                    sidecarResources[service.Name] = sidecarBuilder.Resource;

                    // Build procfs tree for application process.
                    if (service.Name == "memories")
                    {
                        int intermediatePid = 1001;
                        int unrelatedSiblingPid = 1002;
                        WriteProcProcess(procRoot, service.OwnerPid, children: [intermediatePid, unrelatedSiblingPid, service.OwnerPid], mapsLines: []);
                        WriteProcProcess(procRoot, unrelatedSiblingPid, children: [], mapsLines: []);

                        if (scenario.IncompleteServiceScenario == "two-matching-app-pids")
                        {
                            int duplicateAppPid = 1004;
                            WriteProcProcess(procRoot, intermediatePid, children: [service.AppPid, duplicateAppPid], mapsLines: []);
                            WriteProcProcess(procRoot, duplicateAppPid, children: [], mapsLines: [FormatMapsLine(entryDllPath)], environEntries: BuildValidEnviron(profile.ProfileHash));
                        }
                        else
                        {
                            WriteProcProcess(procRoot, intermediatePid, children: [service.AppPid], mapsLines: []);
                        }

                        List<string> mapsLines = [];
                        if (scenario.IncompleteServiceScenario != "zero-matching-app-pids")
                        {
                            ulong inodeOffset = scenario.CorruptCandidateMappingInode ? 999UL : 0UL;
                            mapsLines.Add("00300000-00301000 rw-p 00000000 00:00 0");
                            mapsLines.Add(FormatMapsLine(entryDllPath, "00400000-00401000", "r-xp", inodeOffset));
                            mapsLines.Add(FormatMapsLine(entryDllPath, "00401000-00402000", "r--p", inodeOffset));
                            if (scenario.IncludeExtraMapsNoise)
                            {
                                mapsLines.Add(FormatMapsLine(sharedDllPath, "00500000-00501000", "r-xp"));
                                expectedLoaded["memories/bin/Hexalith.Memories.Shared.dll"] = Convert.ToHexStringLower(SHA256.HashData(sharedDllBytes));
                                mapsLines.Add(FormatMapsLine(otherDllPath, "00600000-00601000", "r-xp"));
                                mapsLines.Add(FormatMapsLine(pdbPath, "00700000-00701000", "r--p"));
                                mapsLines.Add(FormatMapsLine(foreignDllPath, "00800000-00801000", "r-xp"));
                                mapsLines.Add("00900000-00901000 r-xp 00000000 08:01 12345 /tmp/unrelated.so (deleted)");
                            }
                        }

                        if (scenario.IncludeDeletedCandidateMapping)
                        {
                            mapsLines.Add($"00a00000-00a01000 r-xp 00000000 08:01 54321 {sharedDllPath} (deleted)");
                        }

                        string[] environ = scenario.IncompleteServiceScenario switch
                        {
                            "missing-retention-seconds" => ["AccessTelemetryLifecycle__Retention=01:00:00", "AccessTelemetryLifecycle__ComponentProfileHash=" + profile.ProfileHash],
                            "wrong-profile-hash" => ["retentionSeconds=3600", "AccessTelemetryLifecycle__Retention=01:00:00", "AccessTelemetryLifecycle__ComponentProfileHash=wrong-hash"],
                            _ => BuildValidEnviron(profile.ProfileHash),
                        };

                        WriteProcProcess(procRoot, service.AppPid, children: [], mapsLines: mapsLines, environEntries: environ);
                    }
                    else
                    {
                        WriteProcProcess(procRoot, service.OwnerPid, children: [service.AppPid], mapsLines: []);
                        WriteProcProcess(
                            procRoot,
                            service.AppPid,
                            children: [],
                            mapsLines: [FormatMapsLine(entryDllPath)],
                            environEntries: BuildValidEnviron(profile.ProfileHash));
                    }

                    // Build procfs tree for sidecar process.
                    if (service.Name == "memories")
                    {
                        int intermediateSidecarPid = 4001;
                        WriteProcProcess(procRoot, service.SidecarOwnerPid, children: [intermediateSidecarPid], mapsLines: [], exeTarget: decoyBinaryPath);
                        WriteProcProcess(procRoot, intermediateSidecarPid, children: [service.SidecarDaprdPid], mapsLines: [], exeTarget: decoyBinaryPath);
                    }
                    else
                    {
                        WriteProcProcess(procRoot, service.SidecarOwnerPid, children: [service.SidecarDaprdPid], mapsLines: [], exeTarget: decoyBinaryPath);
                    }

                    string sidecarExeTarget = scenario.RuntimeFailureScenario == "wrong-exe-link-target" && service.Name == "memories-access-telemetry"
                        ? decoyBinaryPath
                        : daprdPath;
                    WriteProcProcess(procRoot, service.SidecarDaprdPid, children: [], mapsLines: [], exeTarget: sidecarExeTarget);
                }

                List<DockerCall> dockerCalls = [];
                profile.ProcessRunner = (start, timeout, _) =>
                {
                    string[] args = [.. start.ArgumentList];
                    dockerCalls.Add(new DockerCall(start.FileName, args, timeout));
                    return Task.FromResult(ResolveDockerResponse(args, plan.RunId, scenario));
                };

                List<(string Archive, string ImageDigest, string ManifestDigest, string Binary)> verifierCalls = [];
                if (scenario.RuntimeFailureScenario != "default-verifier-no-oci-tar")
                {
                    profile.RuntimeArtifactVerifier = (archive, imageDigest, manifestDigest, binary) =>
                    {
                        verifierCalls.Add((archive, imageDigest, manifestDigest, binary));
                        return scenario.RuntimeFailureScenario != "verifier-returns-false";
                    };
                }

                app = builder.Build();
                ResourceNotificationService notifications = app.Services.GetRequiredService<ResourceNotificationService>();

                foreach (var service in MemoriesServices)
                {
                    if (!(scenario.IncompleteServiceScenario == "missing-resource-state" && service.Name == "memories"))
                    {
                        await notifications.PublishUpdateAsync(appResources[service.Name], snapshot => snapshot with
                        {
                            Properties = [new("executable.pid", service.OwnerPid)],
                        }).ConfigureAwait(true);
                    }

                    if (!(scenario.RuntimeFailureScenario == "missing-sidecar-state" && service.Name == "memories-access-telemetry"))
                    {
                        await notifications.PublishUpdateAsync(sidecarResources[service.Name], snapshot => snapshot with
                        {
                            Properties = [new("executable.pid", service.SidecarOwnerPid)],
                        }).ConfigureAwait(true);
                    }
                }

                return new RetentionObservationFixture(
                    root,
                    renderedDirectory,
                    daprdPath,
                    expectedRuntimeHash,
                    plan,
                    profile,
                    app,
                    expectedLoaded,
                    dockerCalls,
                    verifierCalls);
            }
            catch
            {
                try
                {
                    if (app is not null)
                    {
                        await app.DisposeAsync().ConfigureAwait(true);
                    }
                }
                finally
                {
                    if (Directory.Exists(root))
                    {
                        Directory.Delete(root, recursive: true);
                    }
                }

                throw;
            }
        }

        public async ValueTask DisposeAsync()
        {
            await _app.DisposeAsync().ConfigureAwait(true);
            if (Directory.Exists(_root))
            {
                Directory.Delete(_root, recursive: true);
            }
        }

        private static string[] BuildValidEnviron(string profileHash) =>
        [
            "ASPNETCORE_ENVIRONMENT=Development",
            "retentionSeconds=3600",
            "AccessTelemetryLifecycle__Retention=01:00:00",
            "AccessTelemetryLifecycle__ComponentProfileHash=" + profileHash,
        ];

        private static void WriteProcProcess(string procRoot, int pid, int[] children, IEnumerable<string> mapsLines, string[]? environEntries = null, string? exeTarget = null)
        {
            string pidText = pid.ToString(CultureInfo.InvariantCulture);
            string processDir = Path.Combine(procRoot, pidText);
            string taskDir = Path.Combine(processDir, "task", pidText);
            Directory.CreateDirectory(taskDir);
            File.WriteAllText(Path.Combine(taskDir, "children"), string.Join(' ', children.Select(child => child.ToString(CultureInfo.InvariantCulture))));
            File.WriteAllLines(Path.Combine(processDir, "maps"), mapsLines);
            if (environEntries is not null)
            {
                File.WriteAllBytes(Path.Combine(processDir, "environ"), Encoding.UTF8.GetBytes(string.Join('\0', environEntries) + "\0"));
            }

            if (exeTarget is not null)
            {
                File.CreateSymbolicLink(Path.Combine(processDir, "exe"), exeTarget);
            }
        }

        private static CompositionProcessResult ResolveDockerResponse(string[] args, string runId, ObservationScenario scenario)
        {
            string approvedDigest = PlatformRetentionProfile.PostgresImage.Split('@')[1];
            string requestedImage = scenario.BackendUnavailableScenario == "unapproved-requested-image"
                ? "docker.io/library/postgres:18.6-trixie"
                : scenario.RequestedImageForm == "digest-only"
                    ? "docker.io/library/postgres@" + approvedDigest
                    : PlatformRetentionProfile.PostgresImage;

            if (args.Length >= 2 && args[0] == "inspect")
            {
                if (scenario.BackendUnavailableScenario == "inspect-nonzero")
                {
                    return new CompositionProcessResult(true, 1, string.Empty, false);
                }

                if (scenario.BackendUnavailableScenario == "inspect-timeout")
                {
                    return new CompositionProcessResult(true, 0, string.Empty, true);
                }

                string labelRunId = scenario.BackendUnavailableScenario == "wrong-run-label" ? "wrong-run-id" : runId;
                string imageId = scenario.UninspectableImageFailure switch
                {
                    "malformed-image-id" => "sha256:not-a-valid-64-hex-digest",
                    "uppercase-image-id" => "sha256:" + new string('A', 64),
                    _ => DefaultLoadedImageId,
                };

                string inspectJson = JsonSerializer.Serialize(new[]
                {
                    new
                    {
                        Id = DefaultContainerId,
                        Image = imageId,
                        Config = new
                        {
                            Image = requestedImage,
                            Labels = new Dictionary<string, string>(StringComparer.Ordinal)
                            {
                                [CompositionEnvironment.ContainerRunLabel] = labelRunId,
                            },
                        },
                    },
                });
                return new CompositionProcessResult(true, 0, inspectJson, false);
            }

            if (args.Length >= 3 && args[0] == "image" && args[1] == "inspect")
            {
                if (scenario.UninspectableImageFailure == "image-inspect-nonzero")
                {
                    return new CompositionProcessResult(true, 1, string.Empty, false);
                }

                if (scenario.UninspectableImageFailure == "image-inspect-timeout")
                {
                    return new CompositionProcessResult(true, 0, string.Empty, true);
                }

                string actualImageId = scenario.LoadedImageBindingFailure == "mismatched-id"
                    ? "sha256:" + new string('9', 64)
                    : DefaultLoadedImageId;
                string[] repoDigests = scenario.LoadedImageBindingFailure switch
                {
                    "wrong-digest" => ["postgres@sha256:" + new string('f', 64)],
                    "empty-repo-digests" => [],
                    _ => [scenario.RequestedImageForm == "digest-only" ? "docker.io/library/postgres@" + approvedDigest : "postgres@" + approvedDigest],
                };

                string imageInspectJson = JsonSerializer.Serialize(new[]
                {
                    new
                    {
                        Id = actualImageId,
                        RepoDigests = repoDigests,
                    },
                });
                return new CompositionProcessResult(true, 0, imageInspectJson, false);
            }

            if (args.Length >= 1 && args[0] == "exec")
            {
                return scenario.BackendUnavailableScenario switch
                {
                    "psql-nonzero" => new CompositionProcessResult(true, 1, string.Empty, false),
                    "psql-timeout" => new CompositionProcessResult(true, 0, string.Empty, true),
                    "psql-non-tls" => new CompositionProcessResult(true, 0, "180006|f||telemetry_observer|on\n", false),
                    "psql-wrong-version" => new CompositionProcessResult(true, 0, "170006|t|TLSv1.3|telemetry_observer|on\n", false),
                    "psql-writable" => new CompositionProcessResult(true, 0, "180006|t|TLSv1.3|telemetry_observer|off\n", false),
                    _ => new CompositionProcessResult(true, 0, scenario.SqlOutput + "\n", false),
                };
            }

            throw new InvalidOperationException("Unexpected docker invocation: " + string.Join(' ', args));
        }
    }
}
