namespace Hexalith.Platform.Composition.Tests;

using System.Security.Cryptography;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using Aspire.Hosting.Eventing;
using CommunityToolkit.Aspire.Hosting.Dapr;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Shouldly;

/// <summary>Verifies local composition failure diagnostics are sanitized and generated credentials are purged.</summary>
[Collection("Platform file entry")]
public sealed class PlatformCompositionWorkspaceFailureDiagnosticsTests
{
    private static string Root => PlatformTestRepository.Root;

    [Fact]
    public void MarkFailedRedactsCredentialsAndSecretsWhilePreservingBenignDiagnostics()
    {
        string workspace = CreateTempWorkspace("platform-sanitize-");
        try
        {
            using ECDsa clockKey = ECDsa.Create(ECCurve.NamedCurves.nistP256);
            string pkcs8Pem = clockKey.ExportPkcs8PrivateKeyPem();
            string markerKey = Convert.ToBase64String(RandomNumberGenerator.GetBytes(32));
            string hexPassword = Convert.ToHexStringLower(RandomNumberGenerator.GetBytes(32));
            string opaqueSigningKey = "UnitTestSigningKeyOfAtLeast32Characters987654";
            string jwt = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U";
            string customShortSecret = "run-secret-91";

            string rawMessage =
                "Composition failed:\n"
                + "PEM: " + pkcs8Pem + "\n"
                + "Bearer " + jwt + "\n"
                + "URL: https://admin:top-secret-pass@keycloak.local/token?client_secret=url-secret&access_token=tok-abc\n"
                + "Conn: host=127.0.0.1 port=5432 user=telemetry password=pg-secret-value dbname=telemetry\n"
                + "JSON: {\"access-telemetry-clock-key\": \"raw-clock-secret\", \"SigningKey\": \"raw-signing-secret\"}\n"
                + "SQL: CREATE ROLE telemetry LOGIN PASSWORD 'sql-secret-pass';\n"
                + "CLI: --client-secret cli-secret-value --dapr-api-token=dapr-tok-value --dapr-http-port 3500\n"
                + "RawBase64: " + markerKey + "\n"
                + "RawHex: " + hexPassword + "\n"
                + "Opaque: " + opaqueSigningKey + "\n"
                + "Jwt: " + jwt + "\n"
                + "Explicit: " + customShortSecret;

            PlatformCompositionWorkspace.MarkFailed(workspace, rawMessage, [customShortSecret]);

            string markerPath = Path.Combine(workspace, PlatformCompositionWorkspace.FailureMarker);
            File.Exists(markerPath).ShouldBeTrue();
            if (!OperatingSystem.IsWindows())
                File.GetUnixFileMode(markerPath).ShouldBe(UnixFileMode.UserRead | UnixFileMode.UserWrite);

            string written = File.ReadAllText(markerPath);
            written.ShouldNotContain("\n");
            written.ShouldNotContain("\r");
            written.ShouldNotContain("BEGIN PRIVATE KEY");
            written.ShouldNotContain("END PRIVATE KEY");
            written.ShouldNotContain(jwt);
            written.ShouldNotContain("top-secret-pass");
            written.ShouldNotContain("url-secret");
            written.ShouldNotContain("tok-abc");
            written.ShouldNotContain("pg-secret-value");
            written.ShouldNotContain("raw-clock-secret");
            written.ShouldNotContain("raw-signing-secret");
            written.ShouldNotContain("sql-secret-pass");
            written.ShouldNotContain("cli-secret-value");
            written.ShouldNotContain("dapr-tok-value");
            written.ShouldNotContain(markerKey);
            written.ShouldNotContain(hexPassword);
            written.ShouldNotContain(opaqueSigningKey);
            written.ShouldNotContain(customShortSecret);
            written.ShouldContain("--dapr-http-port 3500");
            written.ShouldContain("[redacted pem]");
            written.ShouldContain("[redacted]");
            written.ShouldContain("[redacted opaque value]");

            // Sanitization must be idempotent so re-sanitizing on Dispose never mutates retained diagnostics.
            PlatformCompositionWorkspace.SanitizeFailureMessage(written).ShouldBe(written);
        }
        finally { CleanupDirectory(workspace); }
    }

    [Theory]
    [InlineData("projects: /ready timed out")]
    [InlineData("cutover-operator-token-unavailable;operator=platform-operator")]
    [InlineData("fixture startup failure")]
    [InlineData("/tmp/platform-missing-runtime-0123456789abcdef0123456789abcdef/missing-runtime/.dapr/bin/daprd: unavailable")]
    [InlineData("/tmp/platform-owner-0123456789abcdef0123456789abcdef/appsettings.json: appsettings: JSON is invalid.")]
    public void SanitizeFailureMessagePreservesBenignDiagnosticsVerbatim(string benignMessage)
    {
        PlatformCompositionWorkspace.SanitizeFailureMessage(benignMessage).ShouldBe(benignMessage);
    }

    [Fact]
    public void SanitizeFailureMessageBoundsLongMessagesAndHandlesEmptyInput()
    {
        PlatformCompositionWorkspace.SanitizeFailureMessage(null).ShouldBe("Composition failed.");
        PlatformCompositionWorkspace.SanitizeFailureMessage("   \r\n ").ShouldBe("Composition failed.");

        string oversized = string.Concat(Enumerable.Repeat("composition diagnostic detail ", 200));
        string sanitized = PlatformCompositionWorkspace.SanitizeFailureMessage(oversized);
        sanitized.Length.ShouldBe(PlatformCompositionWorkspace.MaxFailureMessageLength + "[truncated message]".Length);
        sanitized.ShouldEndWith("[truncated message]");
    }

    [Fact]
    public void MarkFailedAndDisposePurgeGeneratedCredentialsAndNestedDirectoriesWhileRetainingSanitizedMarker()
    {
        string parent = CreateTempWorkspace("platform-purge-");
        string workspace = Path.Combine(parent, "workspace");
        string externalTarget = Path.Combine(parent, "external-target");
        Directory.CreateDirectory(workspace);
        Directory.CreateDirectory(externalTarget);
        string externalFile = Path.Combine(externalTarget, "untouched.txt");
        File.WriteAllText(externalFile, "preserve-me");
        try
        {
            string secretsFile = Path.Combine(workspace, "secrets.json");
            File.WriteAllText(secretsFile, "{\"access-telemetry-clock-key\":\"secret\"}");
            File.SetAttributes(secretsFile, FileAttributes.ReadOnly);

            string mtlsDir = Path.Combine(workspace, "dapr-credentials-0123456789abcdef");
            Directory.CreateDirectory(mtlsDir);
            File.WriteAllText(Path.Combine(mtlsDir, "issuer.key"), "-----BEGIN PRIVATE KEY-----\nabc\n-----END PRIVATE KEY-----");
            File.WriteAllText(Path.Combine(mtlsDir, "ca.crt"), "cert");

            string retentionDir = Path.Combine(workspace, "retention");
            Directory.CreateDirectory(retentionDir);
            File.WriteAllText(Path.Combine(retentionDir, "server.key"), "private-key");
            File.WriteAllText(Path.Combine(retentionDir, "pgpass"), "127.0.0.1:5432:telemetry:user:pass");
            File.WriteAllText(Path.Combine(retentionDir, "init.sql"), "CREATE ROLE telemetry LOGIN PASSWORD 'pass';");

            File.WriteAllText(Path.Combine(workspace, "telemetry-state.yaml"), "password=supersecret");
            File.WriteAllText(Path.Combine(workspace, "accesscontrol.eventstore.yaml"), "apiVersion: dapr.io/v1alpha1");
            File.WriteAllText(Path.Combine(workspace, "cert.pfx"), "pkcs12");

            if (!OperatingSystem.IsWindows())
                Directory.CreateSymbolicLink(Path.Combine(workspace, "linked-outside"), externalTarget);

            PlatformCompositionWorkspace.MarkFailed(workspace, "startup failed with password=my-secret-pass");

            // MarkFailed immediately purges generated credentials and retains only the sanitized marker.
            Directory.GetFileSystemEntries(workspace).Select(Path.GetFileName).ShouldBe([PlatformCompositionWorkspace.FailureMarker]);
            File.ReadAllText(Path.Combine(workspace, PlatformCompositionWorkspace.FailureMarker))
                .ShouldBe("startup failed with password=[redacted]");
            File.ReadAllText(externalFile).ShouldBe("preserve-me");

            // Even if late credentials appear before Dispose (e.g., Sentry flushing issuer.key during shutdown),
            // Dispose purges them and re-sanitizes the failure marker if needed.
            Directory.CreateDirectory(mtlsDir);
            File.WriteAllText(Path.Combine(mtlsDir, "issuer.key"), "late-issuer-key");
            File.WriteAllText(Path.Combine(workspace, PlatformCompositionWorkspace.FailureMarker), "late Bearer secret-bearer-token-123");

            using (new PlatformCompositionWorkspace(workspace)) { }

            Directory.Exists(workspace).ShouldBeTrue();
            Directory.GetFileSystemEntries(workspace).Select(Path.GetFileName).ShouldBe([PlatformCompositionWorkspace.FailureMarker]);
            File.ReadAllText(Path.Combine(workspace, PlatformCompositionWorkspace.FailureMarker))
                .ShouldBe("late Bearer [redacted]");
            File.ReadAllText(externalFile).ShouldBe("preserve-me");
        }
        finally { CleanupDirectory(parent); }
    }

    [Fact]
    public void NonFailedWorkspaceDisposalDeletesEntireDirectoryCleanly()
    {
        string workspace = CreateTempWorkspace("platform-clean-dispose-");
        try
        {
            File.WriteAllText(Path.Combine(workspace, "secrets.json"), "{\"k\":\"v\"}");
            string sub = Path.Combine(workspace, "dapr-credentials-clean");
            Directory.CreateDirectory(sub);
            File.WriteAllText(Path.Combine(sub, "issuer.key"), "key");

            using (new PlatformCompositionWorkspace(workspace)) { }

            Directory.Exists(workspace).ShouldBeFalse();
        }
        finally { CleanupDirectory(workspace); }
    }

    [Fact]
    public void MarkFailedWithCollidingMarkerDirectoryPreservesWorkspaceAndPurgesEntriesOnRepeatedDispose()
    {
        string workspace = CreateTempWorkspace("platform-colliding-marker-");
        try
        {
            string collidingMarkerDirectory = Path.Combine(workspace, PlatformCompositionWorkspace.FailureMarker);
            Directory.CreateDirectory(collidingMarkerDirectory);
            File.WriteAllText(Path.Combine(collidingMarkerDirectory, "nested.txt"), "collision");
            File.WriteAllText(Path.Combine(workspace, "secrets.json"), "{\"access-telemetry-clock-key\":\"secret\"}");
            string mtlsDir = Path.Combine(workspace, "dapr-credentials-colliding");
            Directory.CreateDirectory(mtlsDir);
            File.WriteAllText(Path.Combine(mtlsDir, "issuer.key"), "private-key");

            Should.NotThrow(() => PlatformCompositionWorkspace.MarkFailed(
                workspace + Path.DirectorySeparatorChar,
                "startup failed with colliding marker directory"));

            Directory.Exists(workspace).ShouldBeTrue();
            File.Exists(collidingMarkerDirectory).ShouldBeFalse();
            Directory.Exists(collidingMarkerDirectory).ShouldBeFalse();
            Directory.GetFileSystemEntries(workspace).ShouldBeEmpty();

            // Late non-diagnostic entries must still be purged while preserving the failed workspace across repeated Dispose calls.
            File.WriteAllText(Path.Combine(workspace, "late-secrets.json"), "{\"token\":\"late\"}");
            PlatformCompositionWorkspace owned = new(workspace);
            owned.Dispose();
            owned.Dispose();
            using (new PlatformCompositionWorkspace(workspace + Path.DirectorySeparatorChar)) { }

            Directory.Exists(workspace).ShouldBeTrue();
            Directory.GetFileSystemEntries(workspace).ShouldBeEmpty();
        }
        finally { CleanupDirectory(workspace); }
    }

    [Fact]
    public void MarkFailedOnReadOnlyExistingWorkspacePreservesWorkspaceDuringDispose()
    {
        string parent = CreateTempWorkspace("platform-readonly-fail-");
        string workspace = Path.Combine(parent, "workspace");
        Directory.CreateDirectory(workspace);
        try
        {
            if (OperatingSystem.IsWindows() || Environment.IsPrivilegedProcess)
                return;

            File.SetUnixFileMode(workspace, UnixFileMode.UserRead | UnixFileMode.UserExecute);
            Should.NotThrow(() => PlatformCompositionWorkspace.MarkFailed(workspace, "read-only workspace failure"));

            File.Exists(Path.Combine(workspace, PlatformCompositionWorkspace.FailureMarker)).ShouldBeFalse();

            // Even though the parent directory is writable and the workspace is empty, Dispose must retain the failed workspace.
            using (new PlatformCompositionWorkspace(workspace)) { }
            Directory.Exists(workspace).ShouldBeTrue();

            // Once writable again, late non-diagnostic entries are purged while still retaining the workspace.
            File.SetUnixFileMode(workspace, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
            File.WriteAllText(Path.Combine(workspace, "late-secrets.json"), "{\"secret\":\"late\"}");
            using (new PlatformCompositionWorkspace(workspace)) { }

            Directory.Exists(workspace).ShouldBeTrue();
            Directory.GetFileSystemEntries(workspace).ShouldBeEmpty();
        }
        finally
        {
            if (!OperatingSystem.IsWindows() && Directory.Exists(workspace))
                File.SetUnixFileMode(workspace, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
            CleanupDirectory(parent);
        }
    }

    [Fact]
    public void MarkFailedOnMissingOrSymlinkWorkspaceDoesNotLeakFailureState()
    {
        string parent = CreateTempWorkspace("platform-nonexistent-symlink-");
        string missing = Path.Combine(parent, "not-yet-created");
        try
        {
            Should.NotThrow(() => PlatformCompositionWorkspace.MarkFailed(missing, "missing workspace"));
            Directory.Exists(missing).ShouldBeFalse();

            // Creating a normal non-failed workspace later at the same path must still delete cleanly on Dispose.
            Directory.CreateDirectory(missing);
            File.WriteAllText(Path.Combine(missing, "secrets.json"), "{\"k\":\"v\"}");
            using (new PlatformCompositionWorkspace(missing)) { }
            Directory.Exists(missing).ShouldBeFalse();

            if (!OperatingSystem.IsWindows())
            {
                string realTarget = Path.Combine(parent, "real-target");
                Directory.CreateDirectory(realTarget);
                string targetFile = Path.Combine(realTarget, "untouched.txt");
                File.WriteAllText(targetFile, "preserve-me");
                string symlinkWorkspace = Path.Combine(parent, "linked-workspace");
                Directory.CreateSymbolicLink(symlinkWorkspace, realTarget);

                Should.NotThrow(() => PlatformCompositionWorkspace.MarkFailed(
                    symlinkWorkspace + Path.DirectorySeparatorChar,
                    "symlink workspace failure"));

                File.Exists(Path.Combine(realTarget, PlatformCompositionWorkspace.FailureMarker)).ShouldBeFalse();
                File.ReadAllText(targetFile).ShouldBe("preserve-me");

                Directory.Delete(symlinkWorkspace, recursive: false);
                Directory.CreateDirectory(symlinkWorkspace);
                using (new PlatformCompositionWorkspace(symlinkWorkspace)) { }
                Directory.Exists(symlinkWorkspace).ShouldBeFalse();
            }
        }
        finally { CleanupDirectory(parent); }
    }

    [Fact]
    public void EndToEndPlatformAppModelComposeFailureAfterSecretsWritePurgesCredentialsAndRetainsOnlySanitizedMarker()
    {
        using PlatformOwnerFixture fixture = PlatformOwnerFixture.Copy(Root, "eventstore");
        string directory = fixture.Root;
        string tempRoot = Path.Combine(Path.GetTempPath(), "hexalith-platform");
        string[] before = Directory.Exists(tempRoot) ? Directory.GetDirectories(tempRoot).Order(StringComparer.Ordinal).ToArray() : [];
        try
        {
            // Invalid gateway appsettings.json fails inside PlatformGatewayConfiguration.Create,
            // which runs AFTER PlatformAppModel writes secrets.json and rendered Dapr YAML files.
            File.WriteAllText(Path.Combine(directory, "gateway.csproj"), "<Project Sdk=\"Microsoft.NET.Sdk.Web\" />");
            File.WriteAllText(Path.Combine(directory, "appsettings.json"), "invalid JSON");
            PlatformCompositionOptions original = Options(active: "eventstore");
            PlatformCompositionOptions options = original with
            {
                Mapping = original.Mapping with
                {
                    Entries = original.Mapping.Entries
                        .Select(entry => entry.Identity == "Hexalith.EventStore" ? entry with { Path = directory } : entry)
                        .ToArray(),
                },
                Projects = new Dictionary<string, string>(original.Projects) { ["eventstore/gateway"] = "gateway.csproj" },
            };

            IDistributedApplicationBuilder builder = Builder();
            InvalidDataException failure = Should.Throw<InvalidDataException>(() => PlatformAppModel.Compose(builder, options));
            failure.Message.ShouldContain("appsettings: JSON is invalid");

            string[] created = Directory.GetDirectories(tempRoot).Except(before)
                .Where(path => File.Exists(Path.Combine(path, PlatformCompositionWorkspace.FailureMarker)))
                .ToArray();
            created.Length.ShouldBe(1);
            string failedWorkspace = created[0];
            try
            {
                string[] remaining = Directory.GetFileSystemEntries(failedWorkspace).Select(Path.GetFileName).ToArray()!;
                remaining.ShouldBe([PlatformCompositionWorkspace.FailureMarker]);
                File.Exists(Path.Combine(failedWorkspace, "secrets.json")).ShouldBeFalse();
                File.ReadAllText(Path.Combine(failedWorkspace, PlatformCompositionWorkspace.FailureMarker))
                    .ShouldContain("appsettings: JSON is invalid");
            }
            finally { CleanupDirectory(failedWorkspace); }
        }
        finally { File.Delete(Path.Combine(directory, "appsettings.json")); }
    }

    [Fact]
    public async Task BeforeStartFailureWithExternalCertificateDirectoryPurgesBothWorkspaceAndExternalCredentialsAsync()
    {
        string temp = CreateTempWorkspace("platform-external-cert-fail-");
        string externalParent = Path.Combine(temp, "external-certs");
        Directory.CreateDirectory(externalParent);
        string foreign = Path.Combine(externalParent, "foreign.txt");
        File.WriteAllText(foreign, "untouched");
        string? previousDaprHome = Environment.GetEnvironmentVariable("HEXALITH_DAPR_HOME");
        string? rendered = null;
        try
        {
            Environment.SetEnvironmentVariable("HEXALITH_DAPR_HOME", Path.Combine(temp, "missing-dapr-home"));
            IDistributedApplicationBuilder builder = Builder();
            builder.Configuration["Dapr:Mtls:CertificateDirectory"] = externalParent;
            builder.Configuration["DcpPublisher:CliPath"] = Path.Combine(temp, "test-dcp-not-started");
            builder.Configuration["DcpPublisher:DashboardPath"] = Path.Combine(temp, "test-dashboard-not-started");
            builder.AddDapr(daprOptions => daprOptions.EnableTelemetry = false);

            PlatformAppModel.Compose(builder, Options(active: "eventstore"));

            string config = builder.Resources.Single(resource => resource.Name == "eventstore")
                .Annotations.OfType<DaprSidecarAnnotation>().Single()
                .Sidecar.Annotations.OfType<DaprSidecarOptionsAnnotation>().Single().Options.Config!;
            rendered = Path.GetDirectoryName(config)!;
            string externalCredentials = builder.Resources.Single(resource => resource.Name == "dapr-sentry")
                .Annotations.OfType<ContainerMountAnnotation>()
                .Single(mount => mount.Target == "/var/run/dapr/credentials").Source!;
            Path.GetDirectoryName(externalCredentials).ShouldBe(externalParent);
            File.Exists(Path.Combine(rendered, "secrets.json")).ShouldBeTrue();
            File.WriteAllText(Path.Combine(externalCredentials, "issuer.key"), "owned-external-issuer");

            await using (DistributedApplication app = builder.Build())
            {
                InvalidDataException failure = await Should.ThrowAsync<InvalidDataException>(
                    async () => await app.StartAsync(TestContext.Current.CancellationToken).ConfigureAwait(true));
                failure.Message.ShouldContain("selected Dapr native runtime is unavailable");
            }

            Directory.Exists(rendered).ShouldBeTrue();
            Directory.GetFileSystemEntries(rendered).Select(Path.GetFileName).ShouldBe([PlatformCompositionWorkspace.FailureMarker]);
            File.Exists(Path.Combine(rendered, "secrets.json")).ShouldBeFalse();
            File.ReadAllText(Path.Combine(rendered, PlatformCompositionWorkspace.FailureMarker))
                .ShouldContain("selected Dapr native runtime is unavailable");
            Directory.Exists(externalCredentials).ShouldBeFalse("external owned mTLS credentials must be purged on BeforeStart failure");
            File.ReadAllText(foreign).ShouldBe("untouched");
        }
        finally
        {
            Environment.SetEnvironmentVariable("HEXALITH_DAPR_HOME", previousDaprHome);
            if (rendered is not null) CleanupDirectory(rendered);
            CleanupDirectory(temp);
        }
    }

    [Fact]
    public async Task EndpointSubscriberFailureSanitizesDiagnosticsAndPurgesWorkspaceAndCertificatesAsync()
    {
        string temp = CreateTempWorkspace("platform-subscriber-sanitize-");
        string workspace = Path.Combine(temp, "workspace");
        string externalCerts = Path.Combine(temp, "external-dapr-credentials");
        Directory.CreateDirectory(workspace);
        Directory.CreateDirectory(externalCerts);
        try
        {
            File.WriteAllText(Path.Combine(workspace, "secrets.json"), "{\"access-telemetry-clock-key\":\"secret\"}");
            File.WriteAllText(Path.Combine(externalCerts, "issuer.key"), "-----BEGIN PRIVATE KEY-----\nabc\n-----END PRIVATE KEY-----");

            IDistributedApplicationBuilder builder = Builder();
            builder.AddExecutable("orphan", "sleep", workspace).WithDaprSidecar();
            DistributedApplicationModel model = new(builder.Resources);
            await using ServiceProvider services = new ServiceCollection().BuildServiceProvider();
            DistributedApplicationEventing eventing = new();
            await new PlatformDaprEndpointSubscriber([], certificateDirectory: externalCerts, workspace: workspace)
                .SubscribeAsync(eventing, builder.ExecutionContext, TestContext.Current.CancellationToken);

            InvalidOperationException failure = await Should.ThrowAsync<InvalidOperationException>(
                async () => await eventing.PublishAsync(new BeforeStartEvent(services, model), TestContext.Current.CancellationToken).ConfigureAwait(true));

            Directory.GetFileSystemEntries(workspace).Select(Path.GetFileName).ShouldBe([PlatformCompositionWorkspace.FailureMarker]);
            File.ReadAllText(Path.Combine(workspace, PlatformCompositionWorkspace.FailureMarker)).ShouldBe(failure.Message);
            File.Exists(Path.Combine(workspace, "secrets.json")).ShouldBeFalse();
            Directory.Exists(externalCerts).ShouldBeFalse();

            using (new PlatformCompositionWorkspace(workspace)) { }
            Directory.Exists(workspace).ShouldBeTrue();
            Directory.GetFileSystemEntries(workspace).Select(Path.GetFileName).ShouldBe([PlatformCompositionWorkspace.FailureMarker]);
        }
        finally { CleanupDirectory(temp); }
    }

    private static IDistributedApplicationBuilder Builder()
    {
        IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
        {
            Args = [],
            AssemblyName = typeof(PlatformAppModel).Assembly.GetName().Name,
            DisableDashboard = true,
            AllowUnsecuredTransport = true,
        });
        builder.Environment.EnvironmentName = Environments.Development;
        return builder;
    }

    private static PlatformCompositionOptions Options(string? active = null)
    {
        SourceMappingEntry[] entries = Directory.GetDirectories(Path.Combine(Root, "references"), "Hexalith.*")
            .Where(path => Path.GetFileName(path) != "Hexalith.Parties")
            .Select(path => new SourceMappingEntry(Path.GetFileName(path), "source", PlatformTestRepository.ReferenceRoot(Root, Path.GetFileName(path))))
            .ToArray();
        return new PlatformCompositionOptions
        {
            PlatformRoot = Root,
            Mapping = new SourceMapping(WorkspaceMode.Source, Root, "Hexalith.Platform", entries, true),
            ActiveModule = active,
            Configuration = new Dictionary<string, string>(StringComparer.Ordinal)
            {
                ["eventstore/gateway/EventStore:OperationalStateStoreComponentPath"] = string.Empty,
                ["eventstore/gateway/EventStore:ResiliencyConfigPath"] = string.Empty,
            },
            EventStoreSeedProject = Path.Combine(
                PlatformTestRepository.ReferenceRoot(Root, "Hexalith.Builds"),
                "src", "hosts", "Hexalith.Builds.Module.EventStoreHost", "Hexalith.Builds.Module.EventStoreHost.csproj"),
        };
    }

    private static string CreateTempWorkspace(string prefix)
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
            if ((attributes & FileAttributes.ReadOnly) != 0)
                File.SetAttributes(file, attributes & ~FileAttributes.ReadOnly);
        }

        Directory.Delete(path, recursive: true);
    }
}
