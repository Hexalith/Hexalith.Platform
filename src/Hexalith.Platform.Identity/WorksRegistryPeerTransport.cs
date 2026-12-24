namespace Hexalith.Platform.Identity;

using System.Globalization;
using System.Net;
using System.Net.Security;
using System.Net.Sockets;
using System.Security.Authentication;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.Extensions.Configuration;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.Features;
using static WorksRegistryEnrollment;

/// <summary>One pinned identity and one protected run. No ambient trust, HTTP client, proxy or redirects.</summary>
public sealed class WorksRegistryPeerTransport : IDisposable
{
    internal sealed record Trust(Guid RunId, string OperatorOrigin, string ServerOrigin,
        string OperatorPin, string ServerPin, string GatewayPin, string? OperatorClientPin = null, string? RecoveryPin = null);

    internal sealed record Request(string Operation, Guid RequestId, long Deadline, Guid RunId,
        WorksRegistryResource? Resource, string? Value)
    {
        public override string ToString() => nameof(Request);
    }

    private sealed record Response<T>(string Operation, Guid RequestId, long Deadline, Guid RunId,
        WorksRegistryResource? Resource, T Result)
    {
        public override string ToString() => nameof(Response<T>);
    }

    private sealed record Bootstrap(WorksRegistryStart Selection, string Secret)
    {
        public override string ToString() => nameof(Bootstrap);
    }

    internal sealed record ServerBinding(WorksRegistryRunAuthority Authority, string Secret, WorksRegistryCleanup Cleanup)
    {
        public override string ToString() => nameof(ServerBinding);
    }

    private const int Maximum = 16384;
    private static readonly JsonSerializerOptions Codec = new()
    {
        MaxDepth = 8, AllowDuplicateProperties = false, RespectNullableAnnotations = true,
        RespectRequiredConstructorParameters = true, UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    };

    private static readonly AsyncLocal<long?> DecisionDeadline = new();
    private readonly Trust _trust;
    private readonly X509Certificate2 _ca;
    private readonly X509Certificate2 _local;
    private readonly bool _server;
    private readonly bool _recovery;
    private readonly int _operatorPort;
    private readonly int _serverPort;
    private readonly Func<int, CancellationToken, Task<Stream>> _connect;

    // Only the protected role directory is mounted in each process. No secret in RegistryUi settings.
    internal static WorksRegistryPeerTransport Load(bool server, bool recovery = false)
    {
        string path = "/run/hexalith/works-registry-" + (recovery ? "recovery/" : server ? "server/" : "gateway/");
        try
        {
            var trust = JsonSerializer.Deserialize<Trust>(File.ReadAllBytes(path + "trust.json"), Codec) ?? throw Denied();
            return new(trust, X509Certificate2.CreateFromPem(File.ReadAllText(path + "ca.pem")),
                X509Certificate2.CreateFromPemFile(path + "peer.pem", path + "peer.key"), server, recovery: recovery);
        }
        catch (Exception) { throw Denied(); }
    }

    internal WorksRegistryPeerTransport(Trust trust, X509Certificate2 ca, X509Certificate2 certificate,
        bool server, Func<int, CancellationToken, Task<Stream>>? connect = null, bool recovery = false)
    {
        _trust = trust;
        _ca = ca;
        _local = certificate;
        _server = server;
        _recovery = recovery;
        _connect = connect ?? ConnectAsync;
        _operatorPort = Port(trust.OperatorOrigin);
        _serverPort = Port(trust.ServerOrigin);
        string[] pins = [trust.OperatorPin, trust.ServerPin, trust.GatewayPin];
        // The operator's browser key is independent of the operator service's TLS key.
        if (server) pins = [.. pins, trust.OperatorClientPin ?? throw Denied()];
        if (recovery && (server || trust.RecoveryPin is null)) throw Denied();
        if (trust.RecoveryPin is not null) pins = [.. pins, trust.RecoveryPin];
        if (trust.RunId == Guid.Empty || _operatorPort == _serverPort
            || pins.Any(pin => pin.Length != 64 || !pin.All(char.IsAsciiHexDigitLower))
            || pins.Distinct(StringComparer.Ordinal).Count() != pins.Length || !certificate.HasPrivateKey
            || !Validate(certificate, recovery ? trust.RecoveryPin! : server ? trust.ServerPin : trust.GatewayPin, false)) throw Denied();
    }

    private static int Port(string origin) =>
        Uri.TryCreate(origin, UriKind.Absolute, out var uri) && uri.Port is > 0 and not 19090
        && origin == $"https://127.0.0.1:{uri.Port}" ? uri.Port : throw Denied();

    private static async Task<Stream> ConnectAsync(int port, CancellationToken cancellation)
    {
        var socket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);
        try
        {
            await socket.ConnectAsync(IPAddress.Loopback, port, cancellation).ConfigureAwait(false);
            return new NetworkStream(socket, ownsSocket: true);
        }
        catch { socket.Dispose(); throw; }
    }

    private X509ChainPolicy Policy(bool listener) => new()
    {
        TrustMode = X509ChainTrustMode.CustomRootTrust, CustomTrustStore = { _ca },
        DisableCertificateDownloads = true, RevocationMode = X509RevocationMode.NoCheck,
        ApplicationPolicy = { new Oid(listener ? "1.3.6.1.5.5.7.3.1" : "1.3.6.1.5.5.7.3.2") },
    };

    private bool Validate(X509Certificate2? certificate, string pin, bool listener)
    {
        string purpose = listener ? "1.3.6.1.5.5.7.3.1" : "1.3.6.1.5.5.7.3.2";
        if (certificate is null || Pin(certificate) != pin
            || certificate.Extensions.OfType<X509BasicConstraintsExtension>().Any(e => e.CertificateAuthority)
            || !certificate.Extensions.OfType<X509EnhancedKeyUsageExtension>()
                .Any(e => e.EnhancedKeyUsages.Cast<Oid>().Any(oid => oid.Value == purpose))) return false;
        using var chain = new X509Chain { ChainPolicy = Policy(listener) };
        return chain.Build(certificate) && chain.ChainElements.Count == 2 && chain.ChainElements[1].Certificate.Equals(_ca);
    }

    internal static string Pin(X509Certificate2 certificate) =>
        Convert.ToHexStringLower(SHA256.HashData(certificate.PublicKey.ExportSubjectPublicKeyInfo()));

    internal bool Operator(X509Certificate2? certificate) =>
        _server && Validate(certificate, _trust.OperatorClientPin!, false);

    /// <summary>Only direct TLS. Refuse forwarding signals even when the reported host and scheme are correct.</summary>
    public static bool Direct(HttpRequest request, Uri expected) =>
        request is not null && expected is not null
        && request.IsHttps && request.HttpContext.Features.Get<ITlsConnectionFeature>() is not null
        && request.Host.Value == expected.Authority && !request.PathBase.HasValue
        && !request.Headers.Keys.Any(name =>
        {
            string key = name.Replace('_', '-').ToLowerInvariant();
            return key.Contains("forwarded", StringComparison.Ordinal) || key.Contains("proxy", StringComparison.Ordinal)
                || key.Contains("client-cert", StringComparison.Ordinal) || key.Contains("clientcert", StringComparison.Ordinal)
                || key.StartsWith("x-original-", StringComparison.Ordinal)
                || key.StartsWith("x-ssl", StringComparison.Ordinal) || key.StartsWith("x-tls", StringComparison.Ordinal)
                || key is "via" or "x-real-ip" or "x-url-scheme" or "front-end-https";
        });

    private static long Now => DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();

    private static string Header(int? port) =>
        (port is null ? "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nCache-Control: no-store"
            : $"POST /registry HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nContent-Type: application/json")
        + "\r\nConnection: close\r\nContent-Length: ";

    internal static byte[] Frame<T>(int? port, T value)
    {
        byte[] body = JsonSerializer.SerializeToUtf8Bytes(value, Codec);
        if (body.Length > Maximum) throw Denied();
        return [.. Encoding.ASCII.GetBytes(Header(port) + body.Length.ToString(CultureInfo.InvariantCulture) + "\r\n\r\n"), .. body];
    }

    // One closed HTTP profile for both runtimes. No optional headers, compression, chunking or reuse.
    internal static async Task<byte[]> ReadAsync(Stream stream, int? port, CancellationToken token)
    {
        byte[] bytes = new byte[Maximum + 512];
        byte[] prefix = Encoding.ASCII.GetBytes(Header(port));
        int size = 0;
        while (true)
        {
            int read = await stream.ReadAsync(bytes.AsMemory(size), token).ConfigureAwait(false);
            if (read == 0) throw Denied();
            size += read;
            int end = bytes.AsSpan(0, size).IndexOf("\r\n\r\n"u8);
            if (end < 0 && size <= 512) continue;
            if (end <= prefix.Length || end > prefix.Length + 5 || !bytes.AsSpan().StartsWith(prefix)
                || bytes[prefix.Length] == '0'
                || bytes.AsSpan(prefix.Length, end - prefix.Length).ContainsAnyExceptInRange((byte)'0', (byte)'9')
                || !int.TryParse(bytes.AsSpan(prefix.Length, end - prefix.Length), NumberStyles.None,
                    CultureInfo.InvariantCulture, out int length)
                || length is <= 0 or > Maximum || size > end + 4 + length) throw Denied();
            await stream.ReadExactlyAsync(bytes.AsMemory(size, end + 4 + length - size), token).ConfigureAwait(false);
            return bytes[(end + 4)..(end + 4 + length)];
        }
    }

    internal static T Decode<T>(Request request, byte[] bytes)
    {
        try
        {
            if (bytes.Length > Maximum) throw Denied();
            var result = JsonSerializer.Deserialize<Response<T>>(bytes, Codec) ?? throw Denied();
            if (result.RequestId != request.RequestId || result.Deadline != request.Deadline || result.RunId != request.RunId
                || result.Operation != request.Operation || result.Resource != request.Resource || result.Result is null
                || request.Deadline <= Now) throw Denied();
            return result.Result;
        }
        catch (Exception) { throw Denied(); }
    }

    private async Task<T> SendAsync<T>(string operation, WorksRegistryResource? resource, string? value, CancellationToken cancellation)
    {
        bool decision = operation == "decision";
        bool teardown = operation is "remove-all" or "observe-all";
        if (_recovery != teardown || decision && _server || !_recovery && !_server && !decision && operation != "select")
            throw Denied();
        int port = decision ? _serverPort : _operatorPort;
        long deadline = Math.Min(DecisionDeadline.Value ?? long.MaxValue,
            Math.Min(WorksRegistryCleanup.WireDeadline, Now + 30000));
        long remaining = deadline - Now;
        if (remaining <= 0) throw Denied();
        var request = new Request(operation, Guid.NewGuid(), deadline, _trust.RunId, resource, value);
        using var limit = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        limit.CancelAfter(TimeSpan.FromMilliseconds(remaining));
        var token = limit.Token;
        try
        {
            token.ThrowIfCancellationRequested();
            var stream = await _connect(port, token).WaitAsync(token).ConfigureAwait(false);
            await using var streamLifetime = stream.ConfigureAwait(false);
            using var tls = new SslStream(stream, leaveInnerStreamOpen: true);
            await tls.AuthenticateAsClientAsync(new SslClientAuthenticationOptions
            {
                TargetHost = "127.0.0.1", ClientCertificates = new X509CertificateCollection { _local },
                EnabledSslProtocols = SslProtocols.Tls13, AllowTlsResume = false, CertificateChainPolicy = Policy(true),
                RemoteCertificateValidationCallback = (_, peer, _, errors) => errors == SslPolicyErrors.None
                    && Validate(peer as X509Certificate2, decision ? _trust.ServerPin : _trust.OperatorPin, true),
            }, token).ConfigureAwait(false);
            if (!tls.IsMutuallyAuthenticated) throw Denied();
            await tls.WriteAsync(Frame(port, request), token).ConfigureAwait(false);
            var result = Decode<T>(request, await ReadAsync(tls, null, token).ConfigureAwait(false));
            token.ThrowIfCancellationRequested();
            return result;
        }
        catch (Exception)
        {
            cancellation.ThrowIfCancellationRequested();
            throw Denied();
        }
    }

    internal async Task<WorksRegistryStart> SelectAsync(CancellationToken token)
    {
        var selected = await SendAsync<WorksRegistryStart>("select", null, null, token).ConfigureAwait(false);
        return selected.Run.RunId == _trust.RunId ? selected : throw Denied();
    }

    private WorksRegistryResource Resource(WorksRegistryStart start) =>
        new(_trust.RunId, start.EnrollmentId, start.RealmInstance);

    internal async Task<ServerBinding> ServerAsync(IConfiguration settings, WorksRegistryRunAuthority? previous,
        CancellationToken cancellation)
    {
        if (!_server) throw Denied();
        using var limit = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        limit.CancelAfter(TimeSpan.FromSeconds(30));
        var selected = await SelectAsync(limit.Token).ConfigureAwait(false);
        var resource = Resource(selected);
        var authority = WorksRegistryRunAuthority.ForServer(selected, async (id, realm, session, token) =>
            id == resource.EnrollmentId && realm == resource.RealmInstance
                ? await SendAsync<WorksRegistryObservation>("read", resource, session, token).ConfigureAwait(false) : null);
        RequireSettings(settings, authority);
        authority.RequireStart(previous);
        var cleanup = new WorksRegistryCleanup(resource, async (key, full, token) =>
        {
            if (full || !await SendAsync<bool>("remove", key, null, token).ConfigureAwait(false)) throw Denied();
        }, async (key, token) => await SendAsync<WorksRegistryRemoval>("observe", key, null, token).ConfigureAwait(false))
        { RevocationOnly = true };
        try
        {
            var bootstrap = await SendAsync<Bootstrap>("secret", resource, null, limit.Token).ConfigureAwait(false);
            if (bootstrap.Selection != selected || string.IsNullOrWhiteSpace(bootstrap.Secret)) throw Denied();
            return new(authority, bootstrap.Secret, cleanup);
        }
        catch
        {
            await WithdrawAsync(authority, cleanup).ConfigureAwait(false);
            throw;
        }
    }

    internal static async Task WithdrawAsync(WorksRegistryRunAuthority authority, WorksRegistryCleanup cleanup)
    {
        authority.Retire();
        if (!await cleanup.RevokeAndVerifyAsync(authority.EnrollmentId, authority.RealmInstance, CancellationToken.None)
            .ConfigureAwait(false))
            throw new InvalidOperationException(WorksRegistryCredentialFile.CleanupFailure);
    }

    internal async Task TrackAsync(WorksRegistryResource resource, string phase, string identity, CancellationToken token)
    {
        if (!_server || resource.RunId != _trust.RunId || phase is not ("stage" or "created" or "publish")
            || !await SendAsync<bool>(phase, resource, identity, token).ConfigureAwait(false)) throw Denied();
    }

    /// <summary>Only the separate recovery identity can request or observe full removal.</summary>
    internal WorksRegistryCleanup OperatorCleanup(WorksRegistryResource resource)
    {
        if (!_recovery || resource.RunId != _trust.RunId) throw Denied();
        return new(resource, async (key, full, token) =>
        {
            if (!full || !await SendAsync<bool>("remove-all", key, null, token).ConfigureAwait(false)) throw Denied();
        }, async (key, token) => await SendAsync<WorksRegistryRemoval>("observe-all", key, null, token)
            .ConfigureAwait(false));
    }

    /// <summary>Independent read-only selection. Check readiness immediately before installation.</summary>
    public static Task<WorksRegistryRunAuthority> ConnectGatewayAsync(CancellationToken cancellation) =>
        Load(false).GatewayAsync(cancellation);

    internal async Task<WorksRegistryRunAuthority> GatewayAsync(CancellationToken cancellation)
    {
        if (_server) throw Denied();
        using var limit = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        limit.CancelAfter(TimeSpan.FromSeconds(30));
        var start = await SelectAsync(limit.Token).ConfigureAwait(false);
        var resource = Resource(start);
        return WorksRegistryRunAuthority.ForGateway(start, async (id, realm, tokenId, token) =>
            id == resource.EnrollmentId && realm == resource.RealmInstance
                ? await SendAsync<WorksRegistryStart>("decision", resource, tokenId, token).ConfigureAwait(false) : null);
    }

    // Separate private transport. Never map this handler on the browser application.
    internal async Task ServeGatewayAsync(Stream stream, IPEndPoint local, IPEndPoint remote,
        WorksRegistryServer server, CancellationToken cancellation)
    {
        using var limit = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        limit.CancelAfter(TimeSpan.FromSeconds(30));
        var token = limit.Token;
        try
        {
            if (!_server || !local.Equals(new IPEndPoint(IPAddress.Loopback, _serverPort))
                || !remote.Address.Equals(IPAddress.Loopback)) throw Denied();
            using var tls = new SslStream(stream, leaveInnerStreamOpen: true);
            await tls.AuthenticateAsServerAsync(new SslServerAuthenticationOptions
            {
                ServerCertificate = _local, EnabledSslProtocols = SslProtocols.Tls13, AllowTlsResume = false,
                ClientCertificateRequired = true, CertificateChainPolicy = Policy(false),
                RemoteCertificateValidationCallback = (_, peer, _, errors) => errors == SslPolicyErrors.None
                    && Validate(peer as X509Certificate2, _trust.GatewayPin, false),
            }, token).ConfigureAwait(false);
            if (!tls.IsMutuallyAuthenticated) throw Denied();
            var request = JsonSerializer.Deserialize<Request>(
                await ReadAsync(tls, _serverPort, token).ConfigureAwait(false), Codec) ?? throw Denied();
            long remaining = request.Deadline - Now;
            if (remaining is <= 0 or > 30000 || request.RunId != _trust.RunId || request.RequestId == Guid.Empty
                || request.Operation != "decision" || request.Resource is not { } key || key.RunId != _trust.RunId
                || request.Value is { } id && (id.Length is 0 or > 256
                    || id.Any(c => !char.IsAsciiLetterOrDigit(c) && c is not ('-' or '_' or ':')))) throw Denied();
            using var budget = CancellationTokenSource.CreateLinkedTokenSource(token);
            budget.CancelAfter(TimeSpan.FromMilliseconds(remaining));
            // Nested operator reads inherit the absolute deadline as well as local cancellation.
            DecisionDeadline.Value = request.Deadline;
            var selected = await server.ReadForGatewayAsync(key.EnrollmentId, key.RealmInstance, request.Value, budget.Token)
                .ConfigureAwait(false);
            if (selected is null || Resource(selected) != key || selected.Run.RunId != key.RunId || Now >= request.Deadline)
                throw Denied();
            var response = new Response<WorksRegistryStart>("decision", request.RequestId,
                request.Deadline, request.RunId, key, selected);
            byte[] frame = Frame(null, response);
            using var write = server.LinkDecision(selected, request.Value, budget.Token);
            write.Token.ThrowIfCancellationRequested();
            await tls.WriteAsync(frame, write.Token).ConfigureAwait(false);
        }
        catch (Exception) { throw Denied(); }
    }

    /// <inheritdoc/>
    public void Dispose()
    {
        _local.Dispose();
        _ca.Dispose();
    }
}
