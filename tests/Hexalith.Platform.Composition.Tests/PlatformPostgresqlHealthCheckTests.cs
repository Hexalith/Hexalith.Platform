namespace Hexalith.Platform.Composition.Tests;

using System.Net;
using System.Net.Security;
using System.Net.Sockets;
using System.Security;
using System.Security.Authentication;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using Microsoft.Extensions.Diagnostics.HealthChecks;
using Shouldly;

public sealed class PlatformPostgresqlHealthCheckTests
{
    private static readonly byte[] ExpectedSslRequest = [0, 0, 0, 8, 4, 210, 22, 47];

    [Fact]
    public void ProductionConstructorPreservesFiveSecondBoundAndAsyncFileReader()
    {
        PlatformPostgresqlHealthCheck check = new(5432, "ca.pem");

        check.Timeout.ShouldBe(TimeSpan.FromSeconds(5));
        check.AuthorityReader.ShouldBe((Func<string, CancellationToken, Task<string>>)File.ReadAllTextAsync);
    }

    [Fact]
    public async Task TrustedLoopbackTlsServerReturnsHealthyAsync()
    {
        string directory = CreateTempDirectory();
        try
        {
            using EphemeralTlsMaterial material = EphemeralTlsMaterial.Create();
            string authorityPath = Path.Combine(directory, "ca.pem");
            await File.WriteAllTextAsync(authorityPath, material.AuthorityPem, TestContext.Current.CancellationToken).ConfigureAwait(true);

            using TcpListener listener = new(IPAddress.Loopback, 0);
            listener.Start();
            int port = ((IPEndPoint)listener.LocalEndpoint).Port;

            using CancellationTokenSource bound = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
            bound.CancelAfter(TimeSpan.FromSeconds(10));

            Task<HealthCheckResult> checking = new PlatformPostgresqlHealthCheck(port, authorityPath)
                .CheckHealthAsync(new HealthCheckContext(), bound.Token);

            using TcpClient accepted = await listener.AcceptTcpClientAsync(bound.Token).ConfigureAwait(true);
            NetworkStream stream = accepted.GetStream();
            byte[] sslRequest = new byte[ExpectedSslRequest.Length];
            await stream.ReadExactlyAsync(sslRequest, bound.Token).ConfigureAwait(true);
            sslRequest.ShouldBe(ExpectedSslRequest);

            await stream.WriteAsync("S"u8.ToArray(), bound.Token).ConfigureAwait(true);
            using SslStream serverTls = new(stream, leaveInnerStreamOpen: true);
            await serverTls.AuthenticateAsServerAsync(
                new SslServerAuthenticationOptions
                {
                    ServerCertificate = material.ServerCertificate,
                    EnabledSslProtocols = SslProtocols.Tls12 | SslProtocols.Tls13,
                },
                bound.Token).ConfigureAwait(true);

            HealthCheckResult result = await checking.ConfigureAwait(true);
            result.Status.ShouldBe(HealthStatus.Healthy);
            result.Description.ShouldBe("PostgreSQL run-CA and hostname verified; backend version still requires SQL observation.");
        }
        finally
        {
            CleanupDirectory(directory);
        }
    }

    [Fact]
    public async Task ServerDecliningTlsReturnsUnhealthyAsync()
    {
        string directory = CreateTempDirectory();
        try
        {
            using EphemeralTlsMaterial material = EphemeralTlsMaterial.Create();
            string authorityPath = Path.Combine(directory, "ca.pem");
            await File.WriteAllTextAsync(authorityPath, material.AuthorityPem, TestContext.Current.CancellationToken).ConfigureAwait(true);

            using TcpListener listener = new(IPAddress.Loopback, 0);
            listener.Start();
            int port = ((IPEndPoint)listener.LocalEndpoint).Port;

            using CancellationTokenSource bound = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
            bound.CancelAfter(TimeSpan.FromSeconds(10));

            Task<HealthCheckResult> checking = new PlatformPostgresqlHealthCheck(port, authorityPath)
                .CheckHealthAsync(new HealthCheckContext(), bound.Token);

            using TcpClient accepted = await listener.AcceptTcpClientAsync(bound.Token).ConfigureAwait(true);
            NetworkStream stream = accepted.GetStream();
            byte[] sslRequest = new byte[ExpectedSslRequest.Length];
            await stream.ReadExactlyAsync(sslRequest, bound.Token).ConfigureAwait(true);
            sslRequest.ShouldBe(ExpectedSslRequest);
            await stream.WriteAsync("N"u8.ToArray(), bound.Token).ConfigureAwait(true);

            HealthCheckResult result = await checking.ConfigureAwait(true);
            result.Status.ShouldBe(HealthStatus.Unhealthy);
            result.Description.ShouldBe("PostgreSQL TLS is unavailable.");
        }
        finally
        {
            CleanupDirectory(directory);
        }
    }

    [Fact]
    public async Task UnreadableAuthorityFileOnFilesystemReturnsUnhealthyWithoutLeakingPathAsync()
    {
        string directory = CreateTempDirectory();
        string authorityPath = Path.Combine(directory, "unreadable-ca.pem");
        try
        {
            using EphemeralTlsMaterial material = EphemeralTlsMaterial.Create();
            await File.WriteAllTextAsync(authorityPath, material.AuthorityPem, TestContext.Current.CancellationToken).ConfigureAwait(true);

            if (!OperatingSystem.IsWindows())
            {
                File.SetUnixFileMode(authorityPath, UnixFileMode.None);
                // Confirm the filesystem actually denies reads with UnauthorizedAccessException in this process.
                if (Environment.GetEnvironmentVariable("USER") != "root")
                {
                    _ = await Should.ThrowAsync<UnauthorizedAccessException>(
                        () => File.ReadAllTextAsync(authorityPath, TestContext.Current.CancellationToken)).ConfigureAwait(true);
                }
            }

            PlatformPostgresqlHealthCheck check = new(5432, authorityPath);
            HealthCheckResult result = await check.CheckHealthAsync(new HealthCheckContext(), TestContext.Current.CancellationToken).ConfigureAwait(true);

            result.Status.ShouldBe(HealthStatus.Unhealthy);
            string description = result.Description.ShouldNotBeNull();
            description.ShouldBe("PostgreSQL verify-full readiness failed.");
            description.ShouldNotContain("unreadable-ca.pem");
            description.ShouldNotContain(directory);
        }
        finally
        {
            if (!OperatingSystem.IsWindows() && File.Exists(authorityPath))
            {
                File.SetUnixFileMode(authorityPath, UnixFileMode.UserRead | UnixFileMode.UserWrite);
            }

            CleanupDirectory(directory);
        }
    }

    [Theory]
    [InlineData("unauthorized")]
    [InlineData("security")]
    [InlineData("not-supported")]
    [InlineData("io")]
    [InlineData("file-not-found")]
    [InlineData("directory-not-found")]
    [InlineData("argument")]
    [InlineData("argument-null")]
    [InlineData("format")]
    public async Task AuthorityReadAccessAndPathExceptionsReturnUnhealthyWithoutLeakingDetailsAsync(string exceptionKind)
    {
        const string secretMarker = "secret-path-token-do-not-leak";
        Exception injected = exceptionKind switch
        {
            "unauthorized" => new UnauthorizedAccessException(secretMarker),
            "security" => new SecurityException(secretMarker),
            "not-supported" => new NotSupportedException(secretMarker),
            "io" => new IOException(secretMarker),
            "file-not-found" => new FileNotFoundException(secretMarker),
            "directory-not-found" => new DirectoryNotFoundException(secretMarker),
            "argument" => new ArgumentException(secretMarker),
            "argument-null" => new ArgumentNullException(secretMarker),
            "format" => new FormatException(secretMarker),
            _ => throw new InvalidOperationException($"Unknown case '{exceptionKind}'."),
        };

        PlatformPostgresqlHealthCheck check = new(
            5432,
            "/private/" + secretMarker + "/ca.pem",
            TimeSpan.FromSeconds(5),
            (_, _) => Task.FromException<string>(injected));

        HealthCheckResult result = await check.CheckHealthAsync(new HealthCheckContext(), TestContext.Current.CancellationToken).ConfigureAwait(true);

        result.Status.ShouldBe(HealthStatus.Unhealthy);
        string description = result.Description.ShouldNotBeNull();
        description.ShouldBe("PostgreSQL verify-full readiness failed.");
        description.ShouldNotContain(secretMarker);
    }

    [Fact]
    public async Task DirectoryPathAsAuthorityReturnsUnhealthyAsync()
    {
        string directory = CreateTempDirectory();
        try
        {
            PlatformPostgresqlHealthCheck check = new(5432, directory);
            HealthCheckResult result = await check.CheckHealthAsync(new HealthCheckContext(), TestContext.Current.CancellationToken).ConfigureAwait(true);

            result.Status.ShouldBe(HealthStatus.Unhealthy);
            string description = result.Description.ShouldNotBeNull();
            description.ShouldBe("PostgreSQL verify-full readiness failed.");
            description.ShouldNotContain(directory);
        }
        finally
        {
            CleanupDirectory(directory);
        }
    }

    [Theory]
    [InlineData("missing-file")]
    [InlineData("missing-parent-directory")]
    public async Task MissingAuthorityPathReturnsUnhealthyAsync(string scenario)
    {
        string directory = CreateTempDirectory();
        try
        {
            string authorityPath = scenario == "missing-file"
                ? Path.Combine(directory, "missing-ca.pem")
                : Path.Combine(directory, "absent-subdir", "ca.pem");

            PlatformPostgresqlHealthCheck check = new(5432, authorityPath);
            HealthCheckResult result = await check.CheckHealthAsync(new HealthCheckContext(), TestContext.Current.CancellationToken).ConfigureAwait(true);

            result.Status.ShouldBe(HealthStatus.Unhealthy);
            string description = result.Description.ShouldNotBeNull();
            description.ShouldBe("PostgreSQL verify-full readiness failed.");
            description.ShouldNotContain(directory);
        }
        finally
        {
            CleanupDirectory(directory);
        }
    }

    [Theory]
    [InlineData("")]
    [InlineData(null)]
    public async Task EmptyOrNullAuthorityPathReturnsUnhealthyAsync(string? authorityPath)
    {
        PlatformPostgresqlHealthCheck check = new(5432, authorityPath!);
        HealthCheckResult result = await check.CheckHealthAsync(new HealthCheckContext(), TestContext.Current.CancellationToken).ConfigureAwait(true);

        result.Status.ShouldBe(HealthStatus.Unhealthy);
        result.Description.ShouldBe("PostgreSQL verify-full readiness failed.");
    }

    [Theory]
    [InlineData("malformed-der", "-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----\n")]
    [InlineData("plain-text", "not-a-valid-pem-certificate")]
    [InlineData("empty", "")]
    public async Task InvalidAuthorityPemReturnsUnhealthyAsync(string scenario, string pemContent)
    {
        string directory = CreateTempDirectory();
        try
        {
            string authorityPath = Path.Combine(directory, scenario + "-ca.pem");
            await File.WriteAllTextAsync(authorityPath, pemContent, TestContext.Current.CancellationToken).ConfigureAwait(true);

            PlatformPostgresqlHealthCheck check = new(5432, authorityPath);
            HealthCheckResult result = await check.CheckHealthAsync(new HealthCheckContext(), TestContext.Current.CancellationToken).ConfigureAwait(true);

            result.Status.ShouldBe(HealthStatus.Unhealthy);
            result.Description.ShouldBe("PostgreSQL verify-full readiness failed.");
        }
        finally
        {
            CleanupDirectory(directory);
        }
    }

    [Fact]
    public async Task SlowAuthorityReadCancelledByLinkedTimeoutReturnsUnhealthyAsync()
    {
        CancellationToken observedToken = default;
        string? observedPath = null;
        const string expectedPath = "/tmp/fake-slow-ca.pem";

        PlatformPostgresqlHealthCheck check = new(
            5432,
            expectedPath,
            TimeSpan.FromMilliseconds(100),
            async (path, token) =>
            {
                observedPath = path;
                observedToken = token;
                await Task.Delay(Timeout.InfiniteTimeSpan, token).ConfigureAwait(false);
                return string.Empty;
            });

        using CancellationTokenSource caller = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
        HealthCheckResult result = await check.CheckHealthAsync(new HealthCheckContext(), caller.Token).ConfigureAwait(true);

        observedPath.ShouldBe(expectedPath);
        observedToken.CanBeCanceled.ShouldBeTrue();
        observedToken.ShouldNotBe(caller.Token);
        observedToken.IsCancellationRequested.ShouldBeTrue();
        caller.IsCancellationRequested.ShouldBeFalse();

        result.Status.ShouldBe(HealthStatus.Unhealthy);
        result.Description.ShouldBe("PostgreSQL verify-full readiness exceeded its 5-second bound.");
    }

    [Fact]
    public async Task CallerCancellationDuringAuthorityReadPropagatesOperationCanceledExceptionAsync()
    {
        TaskCompletionSource readStarted = new(TaskCreationOptions.RunContinuationsAsynchronously);
        CancellationToken observedToken = default;

        PlatformPostgresqlHealthCheck check = new(
            5432,
            "/tmp/fake-ca.pem",
            TimeSpan.FromSeconds(5),
            async (_, token) =>
            {
                observedToken = token;
                readStarted.TrySetResult();
                await Task.Delay(Timeout.InfiniteTimeSpan, token).ConfigureAwait(false);
                return string.Empty;
            });

        using CancellationTokenSource caller = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
        Task<HealthCheckResult> checking = check.CheckHealthAsync(new HealthCheckContext(), caller.Token);

        await readStarted.Task.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken).ConfigureAwait(true);
        await caller.CancelAsync().ConfigureAwait(true);

        _ = await Should.ThrowAsync<OperationCanceledException>(() => checking).ConfigureAwait(true);
        observedToken.IsCancellationRequested.ShouldBeTrue();
    }

    [Fact]
    public async Task AlreadyCancelledCallerTokenPropagatesOperationCanceledExceptionAsync()
    {
        string directory = CreateTempDirectory();
        try
        {
            using EphemeralTlsMaterial material = EphemeralTlsMaterial.Create();
            string authorityPath = Path.Combine(directory, "ca.pem");
            await File.WriteAllTextAsync(authorityPath, material.AuthorityPem, TestContext.Current.CancellationToken).ConfigureAwait(true);

            using CancellationTokenSource caller = new();
            await caller.CancelAsync().ConfigureAwait(true);

            PlatformPostgresqlHealthCheck check = new(5432, authorityPath);
            _ = await Should.ThrowAsync<OperationCanceledException>(
                () => check.CheckHealthAsync(new HealthCheckContext(), caller.Token)).ConfigureAwait(true);
        }
        finally
        {
            CleanupDirectory(directory);
        }
    }

    [Fact]
    public async Task CallerCancellationRacingWithReaderIoExceptionPropagatesOperationCanceledExceptionAsync()
    {
        using CancellationTokenSource caller = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
        PlatformPostgresqlHealthCheck check = new(
            5432,
            "/tmp/fake-ca.pem",
            TimeSpan.FromSeconds(5),
            async (_, _) =>
            {
                await caller.CancelAsync().ConfigureAwait(false);
                throw new IOException("Read aborted during caller cancellation.");
            });

        _ = await Should.ThrowAsync<OperationCanceledException>(
            () => check.CheckHealthAsync(new HealthCheckContext(), caller.Token)).ConfigureAwait(true);
    }

    private static string CreateTempDirectory()
    {
        string path = Path.Combine(Path.GetTempPath(), "pg-healthcheck-" + Guid.NewGuid().ToString("N"));
        _ = Directory.CreateDirectory(path);
        return path;
    }

    private static void CleanupDirectory(string path)
    {
        if (Directory.Exists(path))
        {
            Directory.Delete(path, recursive: true);
        }
    }

    private sealed class EphemeralTlsMaterial : IDisposable
    {
        private EphemeralTlsMaterial(string authorityPem, X509Certificate2 serverCertificate)
        {
            AuthorityPem = authorityPem;
            ServerCertificate = serverCertificate;
        }

        public string AuthorityPem { get; }

        public X509Certificate2 ServerCertificate { get; }

        public static EphemeralTlsMaterial Create()
        {
            DateTimeOffset notBefore = DateTimeOffset.UtcNow.AddMinutes(-1);
            DateTimeOffset notAfter = DateTimeOffset.UtcNow.AddMinutes(10);

            using RSA caKey = RSA.Create(2048);
            CertificateRequest caRequest = new("CN=Hexalith Test CA", caKey, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
            caRequest.CertificateExtensions.Add(new X509BasicConstraintsExtension(true, false, 0, true));
            caRequest.CertificateExtensions.Add(new X509KeyUsageExtension(X509KeyUsageFlags.KeyCertSign, true));
            using X509Certificate2 ca = caRequest.CreateSelfSigned(notBefore, notAfter);

            using RSA serverKey = RSA.Create(2048);
            CertificateRequest serverRequest = new("CN=localhost", serverKey, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
            SubjectAlternativeNameBuilder san = new();
            san.AddDnsName("localhost");
            san.AddIpAddress(IPAddress.Loopback);
            serverRequest.CertificateExtensions.Add(san.Build());
            serverRequest.CertificateExtensions.Add(new X509BasicConstraintsExtension(false, false, 0, true));
            using X509Certificate2 signedServer = serverRequest.Create(ca, notBefore, notAfter, RandomNumberGenerator.GetBytes(16));

            string authorityPem = ca.ExportCertificatePem();
            X509Certificate2 serverWithKey = X509Certificate2.CreateFromPem(
                signedServer.ExportCertificatePem(),
                serverKey.ExportPkcs8PrivateKeyPem());

            return new EphemeralTlsMaterial(authorityPem, serverWithKey);
        }

        public void Dispose() => ServerCertificate.Dispose();
    }
}
