namespace Hexalith.Platform.Composition;

using System.Net.Security;
using System.Net.Sockets;
using System.Security;
using System.Security.Authentication;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using Microsoft.Extensions.Diagnostics.HealthChecks;

/// <summary>Negotiates PostgreSQL TLS and validates the run CA and host; an open port is insufficient.</summary>
internal sealed class PlatformPostgresqlHealthCheck : IHealthCheck
{
    internal static readonly TimeSpan DefaultTimeout = TimeSpan.FromSeconds(5);

    private static readonly byte[] SslRequestMessage = [0, 0, 0, 8, 4, 210, 22, 47];
    private static readonly Func<string, CancellationToken, Task<string>> DefaultAuthorityReader = File.ReadAllTextAsync;

    private readonly int _port;
    private readonly string _authorityPath;
    private readonly TimeSpan _timeout;
    private readonly Func<string, CancellationToken, Task<string>> _readAuthorityTextAsync;

    public PlatformPostgresqlHealthCheck(int port, string authorityPath)
        : this(port, authorityPath, DefaultTimeout, DefaultAuthorityReader)
    {
    }

    internal PlatformPostgresqlHealthCheck(
        int port,
        string authorityPath,
        TimeSpan timeout,
        Func<string, CancellationToken, Task<string>>? readAuthorityTextAsync = null)
    {
        ArgumentOutOfRangeException.ThrowIfLessThanOrEqual(timeout, TimeSpan.Zero);
        _port = port;
        _authorityPath = authorityPath;
        _timeout = timeout;
        _readAuthorityTextAsync = readAuthorityTextAsync ?? DefaultAuthorityReader;
    }

    internal TimeSpan Timeout => _timeout;

    internal Func<string, CancellationToken, Task<string>> AuthorityReader => _readAuthorityTextAsync;

    /// <inheritdoc/>
    public async Task<HealthCheckResult> CheckHealthAsync(HealthCheckContext context, CancellationToken cancellationToken = default)
    {
        try
        {
            using CancellationTokenSource bound = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
            bound.CancelAfter(_timeout);
            string authorityPem = await _readAuthorityTextAsync(_authorityPath, bound.Token).ConfigureAwait(false);
            using X509Certificate2 authority = X509Certificate2.CreateFromPem(authorityPem);
            using TcpClient client = new();
            await client.ConnectAsync("127.0.0.1", _port, bound.Token).ConfigureAwait(false);
            NetworkStream stream = client.GetStream();
            await stream.WriteAsync(SslRequestMessage.AsMemory(), bound.Token).ConfigureAwait(false);
            byte[] response = new byte[1];
            await stream.ReadExactlyAsync(response, bound.Token).ConfigureAwait(false);
            if (response[0] != (byte)'S') return HealthCheckResult.Unhealthy("PostgreSQL TLS is unavailable.");
            using SslStream tls = new(stream, false);
            await tls.AuthenticateAsClientAsync(new SslClientAuthenticationOptions
            {
                TargetHost = "127.0.0.1",
                EnabledSslProtocols = SslProtocols.Tls12 | SslProtocols.Tls13,
                CertificateChainPolicy = new X509ChainPolicy
                {
                    TrustMode = X509ChainTrustMode.CustomRootTrust,
                    CustomTrustStore = { authority },
                    RevocationMode = X509RevocationMode.NoCheck,
                },
            }, bound.Token).ConfigureAwait(false);
            return HealthCheckResult.Healthy("PostgreSQL run-CA and hostname verified; backend version still requires SQL observation.");
        }
        catch (Exception error) when (error is IOException
            or SocketException
            or AuthenticationException
            or CryptographicException
            or UnauthorizedAccessException
            or SecurityException
            or NotSupportedException
            or ArgumentException
            or FormatException)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return HealthCheckResult.Unhealthy("PostgreSQL verify-full readiness failed.");
        }
        catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
        {
            return HealthCheckResult.Unhealthy("PostgreSQL verify-full readiness exceeded its 5-second bound.");
        }
    }
}
