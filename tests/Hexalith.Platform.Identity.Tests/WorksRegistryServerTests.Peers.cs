namespace Hexalith.Platform.Identity.Tests;

using System.Collections.Concurrent;
using System.Diagnostics;
using System.IO.Pipelines;
using System.Net;
using System.Net.Security;
using System.Security.Authentication;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.Features;
using Microsoft.AspNetCore.Routing;
using Microsoft.AspNetCore.WebUtilities;
using Microsoft.Extensions.DependencyInjection;
using Shouldly;
using Host = Hexalith.Platform.WorksRegistryHost.Program;
using Peer = WorksRegistryPeerTransport;

public sealed partial class WorksRegistryServerTests
{
    [Fact]
    public void DirectRequiresBothRequestAndExpectedOrigin()
    {
        var request = new DefaultHttpContext().Request;
        var origin = new Uri("https://127.0.0.1:8123");
        request.Scheme = origin.Scheme;
        request.Host = new HostString(origin.Authority);
        request.HttpContext.Features.Set(NSubstitute.Substitute.For<ITlsConnectionFeature>());

        Peer.Direct(request, origin).ShouldBeTrue();
        Peer.Direct(null!, origin).ShouldBeFalse();
        Peer.Direct(request, null!).ShouldBeFalse();
    }

    private sealed class Duplex(Stream input, Stream output, bool leaveOpen = false) : Stream
    {
        internal Func<CancellationToken, Task>? BeforeWrite;
        public override bool CanRead => true;
        public override bool CanWrite => true;
        public override bool CanSeek => false;
        public override long Length => throw new NotSupportedException();
        public override long Position { get => throw new NotSupportedException(); set => throw new NotSupportedException(); }
        public override void Flush() => output.Flush();
        public override int Read(byte[] buffer, int offset, int count) => input.Read(buffer, offset, count);
        public override void Write(byte[] buffer, int offset, int count) => output.Write(buffer, offset, count);
        public override ValueTask<int> ReadAsync(Memory<byte> buffer, CancellationToken token = default) =>
            input.ReadAsync(buffer, token);
        public override async ValueTask WriteAsync(ReadOnlyMemory<byte> buffer, CancellationToken token = default)
        {
            if (BeforeWrite is not null) await BeforeWrite(token);
            await output.WriteAsync(buffer, token);
        }
        public override long Seek(long offset, SeekOrigin origin) => throw new NotSupportedException();
        public override void SetLength(long value) => throw new NotSupportedException();
        protected override void Dispose(bool disposing)
        {
            if (disposing && !leaveOpen) { input.Dispose(); output.Dispose(); }
            base.Dispose(disposing);
        }
    }

    private sealed class Peers : IAsyncDisposable
    {
        private const int OperatorPort = 19101;
        private const int ServerPort = 19102;
        private readonly ConcurrentBag<Task> _connections = [];
        private readonly WorksRegistryServerTests _test;
        private readonly ConcurrentDictionary<WorksRegistryResource, bool> _removed = new();
        private readonly X509Certificate2 _ca;
        internal readonly X509Certificate2 Operator;
        internal readonly X509Certificate2 OperatorClient;
        internal readonly X509Certificate2 ServerCertificate;
        internal readonly X509Certificate2 GatewayCertificate;
        internal readonly Peer.Trust Trust;
        internal readonly Peer Server;
        internal readonly Peer Gateway;
        internal WorksRegistryStart Selected;
        internal Func<WorksRegistryStart, WorksRegistryObservation>? ObserveRead { get; set; }
        internal Host? Application;
        internal int Decisions;
        internal int OperatorCalls;
        internal int Revocations;
        internal readonly ConcurrentQueue<(string Operation, long Deadline)> CleanupRequests = new();
        internal bool LoseCommandReply;
        internal bool BusyReadback;
        internal readonly ConcurrentQueue<string> Publications = new();
        internal bool DenyStaging;
        internal int SecretCalls;
        internal readonly ConcurrentQueue<WorksRegistryResource> AuthorityReads = new();
        internal Func<CancellationToken, Task>? PauseDecision;
        internal bool WrongSecretSelection;
        internal bool WrongListener;

        internal Peers(WorksRegistryServerTests test)
        {
            _test = test;
            test._sessionId = Guid.NewGuid().ToString();
            Selected = test.SelectedStart();
            _ca = Certificate(null);
            Operator = Certificate(_ca);
            OperatorClient = Certificate(_ca);
            ServerCertificate = Certificate(_ca);
            GatewayCertificate = Certificate(_ca);
            Trust = new(Selected.Run.RunId, $"https://127.0.0.1:{OperatorPort}", $"https://127.0.0.1:{ServerPort}",
                Peer.Pin(Operator), Peer.Pin(ServerCertificate), Peer.Pin(GatewayCertificate), Peer.Pin(OperatorClient));
            Server = new(Trust, _ca, ServerCertificate, true, ConnectAsync);
            Gateway = new(Trust, _ca, GatewayCertificate, false, ConnectAsync);
        }

        internal static X509Certificate2 Certificate(X509Certificate2? issuer, bool eku = true, bool ca = false)
        {
            using var key = ECDsa.Create();
            var request = new CertificateRequest("CN=" + Guid.NewGuid(), key, HashAlgorithmName.SHA256);
            request.CertificateExtensions.Add(new X509BasicConstraintsExtension(issuer is null || ca, false, 0, true));
            var now = DateTimeOffset.UtcNow;
            if (issuer is null) return request.CreateSelfSigned(now.AddMinutes(-2), now.AddHours(1));
            if (eku) request.CertificateExtensions.Add(new X509EnhancedKeyUsageExtension(
                new OidCollection { new("1.3.6.1.5.5.7.3.1"), new("1.3.6.1.5.5.7.3.2") }, false));
            var san = new SubjectAlternativeNameBuilder();
            san.AddIpAddress(IPAddress.Loopback);
            request.CertificateExtensions.Add(san.Build());
            using var leaf = request.Create(issuer, now.AddMinutes(-1), now.AddMinutes(30), RandomNumberGenerator.GetBytes(16));
            return leaf.CopyWithPrivateKey(key);
        }

        internal Task<Stream> ConnectAsync(int port, CancellationToken cancellation)
        {
            var sending = new Pipe();
            var receiving = new Pipe();
            var client = new Duplex(receiving.Reader.AsStream(), sending.Writer.AsStream());
            var listener = new Duplex(sending.Reader.AsStream(), receiving.Writer.AsStream());
            if (port == ServerPort && PauseDecision is { } pause)
            {
                int reads = OperatorCalls;
                listener.BeforeWrite = token => OperatorCalls > reads ? pause(token) : Task.CompletedTask;
            }
            _connections.Add(ServeAsync(listener, port, cancellation));
            return Task.FromResult<Stream>(client);
        }

        private async Task ServeAsync(Duplex stream, int port, CancellationToken cancellation)
        {
            using (stream)
            {
                try
                {
                    if (port == ServerPort)
                    {
                        Interlocked.Increment(ref Decisions);
                        await Application!.ServeGatewayAsync(stream, new(IPAddress.Loopback, port),
                            new(IPAddress.Loopback, 19103), cancellation);
                        return;
                    }
                    port.ShouldBe(OperatorPort);
                    Interlocked.Increment(ref OperatorCalls);
                    using var tls = new SslStream(stream, true);
                    await tls.AuthenticateAsServerAsync(new SslServerAuthenticationOptions
                    {
                        ServerCertificate = WrongListener ? ServerCertificate : Operator,
                        ClientCertificateRequired = true, EnabledSslProtocols = SslProtocols.Tls13,
                        CertificateChainPolicy = new()
                        {
                            TrustMode = X509ChainTrustMode.CustomRootTrust, CustomTrustStore = { _ca },
                            DisableCertificateDownloads = true, RevocationMode = X509RevocationMode.NoCheck,
                        },
                    }, cancellation);
                    var request = JsonSerializer.Deserialize<Peer.Request>(await Peer.ReadAsync(tls, port, cancellation))!;
                    var peer = Peer.Pin((X509Certificate2)tls.RemoteCertificate!);
                    (peer == Trust.ServerPin || peer == Trust.GatewayPin && request.Operation == "select").ShouldBeTrue();
                    var key = request.Resource.GetValueOrDefault();
                    bool removed = _removed.ContainsKey(key);
                    var current = Selected;
                    bool matched = key == new WorksRegistryResource(current.Run.RunId, current.EnrollmentId, current.RealmInstance);
                    if (request.Operation is "stage" or "created" or "publish")
                    {
                        Publications.Enqueue(request.Operation);
                        string nonce = Guid.Parse(request.Value!.Split(':')[0]).ToString("N");
                        string staging = _test.PathName + "." + nonce;
                        File.Exists(staging).ShouldBeFalse();
                        if (request.Operation == "publish") File.Exists(_test.PathName).ShouldBeTrue();
                    }
                    object? result = request.Operation switch
                    {
                        "select" => current,
                        "secret" when matched => new { Selection = WrongSecretSelection
                            ? current with { TaskId = "other" } : current, Secret = _test._expectedSecret },
                        "read" when matched && !removed && _test._current
                            && (request.Value is null || request.Value == _test._sessionId) => ObserveRead?.Invoke(current) ?? _test.Observe(current),
                        "observe" => new WorksRegistryRemoval(key, removed, removed, false, removed,
                            false, false, false, false, false),
                        "remove" => _removed.TryAdd(key, true),
                        "stage" or "created" or "publish" when matched && !removed => !DenyStaging,
                        _ => null,
                    };
                    if (request.Operation is "observe" or "remove")
                        CleanupRequests.Enqueue((request.Operation, request.Deadline));
                    if (request.Operation == "remove")
                    {
                        Revocations++;
                        if (LoseCommandReply) return;
                    }
                    if (request.Operation == "observe" && removed && BusyReadback)
                    {
                        BusyReadback = false;
                        return;
                    }
                    if (request.Operation == "secret") SecretCalls++;
                    if (request.Operation == "read") AuthorityReads.Enqueue(key);
                    if (result is not null)
                        await tls.WriteAsync(Peer.Frame(null, new { request.Operation, request.RequestId,
                            request.Deadline, request.RunId, request.Resource, Result = result }), cancellation);
                }
                catch (Exception error) when (error is IOException or AuthenticationException
                    or OperationCanceledException or InvalidOperationException { Message: "Registry access unavailable." }) { }
            }
        }

        internal async Task<bool> PrivateResponseAsync(X509Certificate2? certificate, string operation,
            bool expired = false, string? header = null)
        {
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(Token);
            timeout.CancelAfter(TimeSpan.FromSeconds(5));
            var token = timeout.Token;
            using var stream = await ConnectAsync(ServerPort, token);
            var request = new Peer.Request(operation, Guid.NewGuid(), DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()
                + (expired ? -1 : 5000), Trust.RunId, new(Trust.RunId, Selected.EnrollmentId, Selected.RealmInstance), null);
            var frame = Peer.Frame(ServerPort, request);
            if (header is not null)
                frame = Encoding.ASCII.GetBytes(Encoding.ASCII.GetString(frame).Replace("Host: ",
                    header + ": inert\r\nHost: ", StringComparison.Ordinal));
            try
            {
                if (certificate is null)
                {
                    await stream.WriteAsync(frame, token);
                    return await stream.ReadAsync(new byte[512], token) > 0;
                }
                using var tls = new SslStream(stream, true);
                await tls.AuthenticateAsClientAsync(new SslClientAuthenticationOptions
                {
                    TargetHost = "127.0.0.1",
                    ClientCertificates = new X509CertificateCollection { certificate },
                    CertificateChainPolicy = new()
                    {
                        TrustMode = X509ChainTrustMode.CustomRootTrust, CustomTrustStore = { _ca },
                        DisableCertificateDownloads = true, RevocationMode = X509RevocationMode.NoCheck,
                    },
                }, token);
                await tls.WriteAsync(frame, token);
                return await tls.ReadAsync(new byte[512], token) > 0;
            }
            catch (Exception error) when (error is IOException or AuthenticationException) { return false; }
        }

        internal async Task<Host> BindAsync(Func<HttpRequestMessage, Task<HttpResponseMessage>> send)
        {
            var builder = Settings();
            return Application = await Host.ComposeAsync(builder, Server, _test.PathName,
                [Directory.CreateDirectory(Path.Combine(_test._root, "source")).FullName],
                Directory.CreateDirectory(Path.Combine(_test._root, "evidence")).FullName, Token, new Transport(send));
        }

        public async ValueTask DisposeAsync()
        {
            await Task.WhenAll(_connections).WaitAsync(TimeSpan.FromSeconds(30), Token);
            Server.Dispose();
            Gateway.Dispose();
            Operator.Dispose();
            OperatorClient.Dispose();
        }
    }

    private static WebApplicationBuilder Settings()
    {
        var builder = WebApplication.CreateSlimBuilder(new WebApplicationOptions { EnvironmentName = "Development" });
        builder.Configuration["Platform:Works:RegistryAdmission"] = "true";
        builder.Configuration["Platform:Works:RegistryUi:Enabled"] = "true";
        builder.Configuration["Platform:Works:RegistryUi:RedirectUri"] = Redirect;
        builder.Configuration["Platform:Works:SyntheticTenantId"] = Tenant;
        return builder;
    }

    [Theory]
    [InlineData("prepare")]
    [InlineData("ordinary-restart")]
    [InlineData("login-started")]
    [InlineData("foreign-link")]
    [InlineData("same-realm")]
    [InlineData("stale-secret")]
    [InlineData("withdrawn")]
    public async Task PreparationAdvancesOnlyTheBoundPreLoginServer(string scenario)
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var peers = new Peers(this);
        var first = peers.Selected;
        int requests = 0;
        await using (var app = await peers.BindAsync(_ =>
        {
            requests++;
            throw new InvalidOperationException();
        }))
        {
            var server = app.Server;
            var original = new WorksRegistryResource(first.Run.RunId, first.EnrollmentId, first.RealmInstance);
            peers.AuthorityReads.ToArray().ShouldBe(new[] { original });
            if (scenario == "login-started") await server.BeginAsync(Token);
            if (scenario == "foreign-link") File.CreateSymbolicLink(PathName, "absent-target");
            if (scenario != "stale-secret") _expectedSecret = "inert-two";
            using var fresh = RSA.Create(2048);
            var next = peers.Selected = first with
            {
                Number = 2, EnrollmentId = Guid.NewGuid(),
                RealmInstance = scenario == "same-realm" ? first.RealmInstance : Guid.NewGuid(),
                TaskId = "second", ParentId = "next-parent", ChildId = "next-child",
                SigningKey = Convert.ToBase64String(fresh.ExportSubjectPublicKeyInfo()),
            };
            if (scenario == "withdrawn") _current = false;
            if (scenario == "prepare")
            {
                await app.PrepareNextAsync(Token);
                app.Server.ShouldBeSameAs(server);
                peers.AuthorityReads.ToArray().ShouldBe(new[] { original,
                    new WorksRegistryResource(next.Run.RunId, next.EnrollmentId, next.RealmInstance) });
                peers.Revocations.ShouldBe(1);
                peers.SecretCalls.ShouldBe(2);
                (await server.ReadForGatewayAsync(first.EnrollmentId, first.RealmInstance, null, Token)).ShouldBeNull();
                (await server.ReadForGatewayAsync(next.EnrollmentId, next.RealmInstance, "unpublished", Token)).ShouldBeNull();
                await RefusesAsync(() => app.PrepareNextAsync(Token));
            }
            else
            {
                await RefusesAsync(() => scenario == "ordinary-restart" ? app.RestartAsync(Token) : app.PrepareNextAsync(Token));
                peers.SecretCalls.ShouldBe(scenario is "stale-secret" or "withdrawn" ? 2 : 1);
                if (scenario == "foreign-link") new FileInfo(PathName).LinkTarget.ShouldBe("absent-target");
            }
        }
        if (scenario == "prepare") peers.Revocations.ShouldBe(2);
        peers.Publications.ShouldBeEmpty();
        requests.ShouldBe(0);
        if (scenario != "foreign-link") File.Exists(PathName).ShouldBeFalse();
    }

    [Fact]
    public async Task PrivatePeersAuthenticateTheBrowserAndRecheckRotationAndRestart()
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var peers = new Peers(this);
        WorksRegistryRunAuthority? gateway = null;
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var resume = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        bool pause = false;
        async Task<HttpResponseMessage> Send(HttpRequestMessage request)
        {
            if (request.RequestUri!.Host != "127.0.0.1")
                (await gateway!.IsCurrentAsync(gateway.EnrollmentId, gateway.RealmInstance, _lastId, Token)).ShouldBeTrue();
            if (pause && request.RequestUri.AbsolutePath.EndsWith("/introspect", StringComparison.Ordinal))
            {
                entered.TrySetResult();
                await resume.Task.WaitAsync(Token);
            }
            return await WithIntrospectionAsync(request);
        }
        await using (var app = await peers.BindAsync(Send))
        {
            var browser = app.Browser;
            var routes = ((IEndpointRouteBuilder)browser).DataSources.SelectMany(s => s.Endpoints).OfType<RouteEndpoint>();
            routes.Select(e => e.RoutePattern.RawText).Order().ShouldBe(new[] { "/callback", "/login", "/login" });
            browser.UseEndpoints(_ => { });
            var pipeline = ((IApplicationBuilder)browser).Build();
            async Task<DefaultHttpContext> Handle(DefaultHttpContext http, X509Certificate2? certificate, int status)
            {
                await using var scope = browser.Services.CreateAsyncScope();
                http.RequestServices = scope.ServiceProvider;
                http.Connection.ClientCertificate = certificate;
                await pipeline(http);
                http.Response.StatusCode.ShouldBe(status);
                http.Response.Headers.CacheControl.ToString().ShouldContain("no-store");
                http.Response.Headers["Referrer-Policy"].ToString().ShouldBe(status == 200 ? "same-origin" : "no-referrer");
                return http;
            }

            Task<bool> Current(WorksRegistryRunAuthority view, string? id) =>
                view.IsCurrentAsync(view.EnrollmentId, view.RealmInstance, id, Token);
            gateway = await peers.Gateway.GatewayAsync(Token);
            (await Current(gateway, null)).ShouldBeTrue();
            (await Current(gateway, "unknown")).ShouldBeFalse();
            var first = gateway;
            var selected = peers.Selected;
            peers.Selected = selected with { TaskId = "changed" };
            var mismatch = await peers.Gateway.GatewayAsync(Token);
            (await Current(mismatch, null)).ShouldBeFalse();
            peers.Selected = selected;
            await RefusesAsync(() => WorksRegistryServer.BindAsync(browser, "/login", Confidential(selected),
                "inert", PathName, [], _root, (_, _) => Task.FromResult(true), (_, _, _) => Task.FromResult(true), Token));

            for (int number = 1; number <= 2; number++)
            {
                var get = BrowserPost("/login");
                get.Request.Method = "GET";
                var denied = BrowserPost("/login");
                denied.Request.Method = "GET";
                await Handle(denied, null, 403);
                await Handle(get, peers.OperatorClient, 200);
                get.Response.Headers.ContentSecurityPolicy.ToString().ShouldBe("default-src 'none'; form-action 'self' "
                    + Issuer + "/protocol/openid-connect/auth; frame-ancestors 'none'");
                var html = Encoding.UTF8.GetString(((MemoryStream)get.Response.Body).ToArray());
                string field = html.Split("value=\"")[1].Split('"')[0];
                string protection = get.Response.Headers.SetCookie.ToString().Split(';')[0];
                DefaultHttpContext Begin() => BrowserPost("/login", protection, "__RequestVerificationToken=" + field);
                foreach (var cert in new[] { null, peers.ServerCertificate, peers.GatewayCertificate, peers.Operator })
                    await Handle(Begin(), cert, 403);
                var wrong = Begin();
                wrong.Request.Headers.Origin = "https://other.invalid";
                await Handle(wrong, peers.OperatorClient, 403);
                await Handle(BrowserPost("/login", protection, "other=inert"), peers.OperatorClient, 403);
                var post = await Handle(Begin(), peers.OperatorClient, 302);
                string cookie = post.Response.Headers.SetCookie.ToString().Split(';')[0];
                var query = QueryHelpers.ParseQuery(new Uri(post.Response.Headers.Location.ToString()).Query);
                query["code_challenge_method"].ToString().ShouldBe("S256");
                _challenge = query["code_challenge"].ToString();
                string form = $"iss={Uri.EscapeDataString(Issuer)}&state={query["state"]}&code=inert";
                await Handle(BrowserPost("/callback", cookie, form), null, 204);
                await Handle(BrowserPost("/callback", cookie, form), null, 403);
                await app.Server.WaitForLoginAsync(Token);
                var old = _lastId.ShouldNotBeNull();
                (await Current(gateway, old)).ShouldBeTrue();
                (await app.Server.StatusAsync("accepted", Token).WaitAsync(TimeSpan.FromSeconds(30), Token)).ShouldBe("Completed");
                if (number == 2)
                {
                    (await Current(first, null)).ShouldBeFalse();
                    _revoked = old;
                    (await Current(gateway, old)).ShouldBeFalse();
                    break;
                }

                pause = true;
                var rotation = app.Server.RenewAsync(Token);
                try
                {
                    await entered.Task.WaitAsync(TimeSpan.FromSeconds(10), Token);
                    (await Current(gateway, old)).ShouldBeFalse();
                }
                finally { pause = false; resume.TrySetResult(); }
                await rotation;
                (await Current(gateway, _lastId)).ShouldBeTrue();

                _expectedSecret = "inert-two";
                _key.Dispose();
                _key = RSA.Create(2048);
                peers.Selected = selected with { Number = 2, EnrollmentId = Guid.NewGuid(), RealmInstance = Guid.NewGuid(),
                    TaskId = "second", ParentId = "next-parent", ChildId = "next-child",
                    SigningKey = Convert.ToBase64String(_key.ExportSubjectPublicKeyInfo()) };
                await app.RestartAsync(Token);
                (await Current(first, null)).ShouldBeFalse();
                (await Current(first, _lastId)).ShouldBeFalse();
                gateway = await peers.Gateway.GatewayAsync(Token);
            }
        }
        peers.Publications.ToArray().ShouldBe(Enumerable.Repeat(new[] { "stage", "created", "publish" }, 3)
            .SelectMany(sequence => sequence).ToArray());
        peers.Revocations.ShouldBe(2);
        File.Exists(PathName).ShouldBeFalse();
    }

    [Fact]
    public async Task LostCreationAcknowledgementLeavesNoNamedFile()
    {
        if (!OperatingSystem.IsLinux()) return;
        using var file = new WorksRegistryCredentialFile(PathName,
            [Directory.CreateDirectory(Path.Combine(_root, "source")).FullName],
            Directory.CreateDirectory(Path.Combine(_root, "evidence")).FullName);
        var phases = new List<string>();
        await Should.ThrowAsync<IOException>(() => file.PublishAsync("inert"u8.ToArray(), _ => Task.CompletedTask,
            Token, track: (phase, _, _) =>
            {
                phases.Add(phase);
                Directory.EnumerateFiles(_root, "access*").ShouldBeEmpty();
                return phase == "created" ? throw new IOException() : Task.CompletedTask;
            }));
        phases.ShouldBe(new[] { "stage", "created" });
        Directory.EnumerateFiles(_root, "access*").ShouldBeEmpty();
    }

    [Fact]
    public async Task RestartRejectsAMovedOriginalInodeBeforeAnotherLogin()
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var server = Open(RespondAsync);
        await LoginAsync(server);
        var moved = PathName + ".other";
        File.Move(PathName, moved);
        try { await RefusesAsync(() => server.RestartAsync(Approval(), "inert-two", End, Token)); }
        finally { File.Move(moved, PathName); }
        await RefusesAsync(() => server.BeginAsync(Token));
    }

    [Fact]
    public async Task PrivateRevocationReservesReadbackTimeAndRetriesTheBusyObserver()
    {
        await using var peers = new Peers(this) { LoseCommandReply = true, BusyReadback = true };
        var binding = await peers.Server.ServerAsync(Settings().Configuration, null, Token);
        var selected = peers.Selected;
        long start = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
        (await binding.Cleanup.RevokeAndVerifyAsync(selected.EnrollmentId, selected.RealmInstance, Token))
            .ShouldBeTrue();
        var requests = peers.CleanupRequests.ToArray();
        requests.Select(r => r.Operation).ShouldBe(new[] { "observe", "remove", "observe", "observe" });
        requests[1].Deadline.ShouldBeLessThan(requests[0].Deadline);
        requests[1].Deadline.ShouldBeLessThanOrEqualTo(start + 16000);
        requests[2].Deadline.ShouldBe(requests[0].Deadline);
        requests[3].Deadline.ShouldBe(requests[0].Deadline);
        peers.Revocations.ShouldBe(1);
    }

    [Fact]
    public async Task PrivatePeersCannotRemoveAllAndNoFilePrecedesStageAcknowledgement()
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var peers = new Peers(this) { DenyStaging = true };
        var selected = peers.Selected;
        var resource = new WorksRegistryResource(selected.Run.RunId, selected.EnrollmentId, selected.RealmInstance);
        Should.Throw<InvalidOperationException>(() => peers.Server.OperatorCleanup(resource));
        Should.Throw<InvalidOperationException>(() => peers.Gateway.OperatorCleanup(resource));
        var binding = await peers.Server.ServerAsync(Settings().Configuration, null, Token);
        (await binding.Cleanup.RemoveAndVerifyAsync(Token)).ShouldBeFalse();
        await using var app = await peers.BindAsync(request => WithIntrospectionAsync(request));
        await RefusesAsync(() => LoginAsync(app.Server));
        peers.Publications.ToArray().ShouldBe(new[] { "stage" });
        Directory.EnumerateFiles(_root, "access*").ShouldBeEmpty();
    }

    [Fact]
    public void DisabledEntryRefusesWithoutComposing() => Host.Main().ShouldBe(1);

    [Fact]
    public async Task MismatchedStartAndSettingsNeverFetchASecret()
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var peers = new Peers(this);
        var selected = peers.Selected;
        peers.Selected = selected with { Number = 2 };
        await RefusesAsync(() => peers.BindAsync(RespondAsync));
        peers.Selected = selected with { Run = selected.Run with { RedirectUri = Redirect + "2" } };
        await RefusesAsync(() => peers.BindAsync(RespondAsync));
        peers.SecretCalls.ShouldBe(0);
        peers.Selected = selected;
        await using var app = await peers.BindAsync(request => WithIntrospectionAsync(request));
        await LoginAsync(app.Server);
        peers.SecretCalls.ShouldBe(1);
        await RefusesAsync(() => app.RestartAsync(Token));
        peers.SecretCalls.ShouldBe(1);
        peers.Revocations.ShouldBe(0);
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task WithdrawalCancelsPendingPrivateWrite(bool readiness)
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var peers = new Peers(this);
        await using var app = await peers.BindAsync(request => WithIntrospectionAsync(request));
        await LoginAsync(app.Server);
        var gateway = await peers.Gateway.GatewayAsync(Token);
        var writing = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var resume = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        peers.PauseDecision = async token =>
        {
            writing.TrySetResult();
            await resume.Task.WaitAsync(token);
        };
        var pending = gateway.IsCurrentAsync(gateway.EnrollmentId, gateway.RealmInstance, readiness ? null : _lastId, Token);
        try
        {
            await writing.Task.WaitAsync(TimeSpan.FromSeconds(5), Token);
            if (readiness) await app.Server.DisposeAsync();
            else await app.Server.RenewAsync(Token);
            (await pending.WaitAsync(TimeSpan.FromSeconds(5), Token)).ShouldBeFalse();
        }
        finally { resume.TrySetResult(); }
    }

    [Fact]
    public async Task PrivateHandlerDeniesBeforeAnyProtectedRead()
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var peers = new Peers(this);
        await using var app = await peers.BindAsync(RespondAsync);
        var gateway = peers.GatewayCertificate;
        (await peers.PrivateResponseAsync(gateway, "decision")).ShouldBeTrue();
        int reads = peers.OperatorCalls;
        foreach (var role in new[] { null, peers.ServerCertificate, peers.Operator, peers.OperatorClient })
            (await peers.PrivateResponseAsync(role, "decision")).ShouldBeFalse();
        foreach (var operation in new[] { "remove", "observe", "secret", "read", "select", "admin" })
            (await peers.PrivateResponseAsync(gateway, operation)).ShouldBeFalse();
        foreach (var header in new[] { "Forwarded", "X-Forwarded-Proto", "X-Client-Cert", "Authorization", "Cookie" })
            (await peers.PrivateResponseAsync(gateway, "decision", header: header)).ShouldBeFalse();
        (await peers.PrivateResponseAsync(gateway, "decision", expired: true)).ShouldBeFalse();
        peers.OperatorCalls.ShouldBe(reads);
        peers.Revocations.ShouldBe(0);
    }

    [Fact]
    public async Task WrongPinsRolesAndBootstrapCannotBind()
    {
        await using var peers = new Peers(this);
        using var root = Peers.Certificate(null);
        foreach (bool ca in new[] { false, true })
        {
            using var invalid = Peers.Certificate(root, eku: ca, ca: ca);
            var trust = peers.Trust with { ServerPin = Peer.Pin(invalid) };
            Should.Throw<InvalidOperationException>(() => new Peer(trust, root, invalid, true));
        }
        Should.Throw<InvalidOperationException>(() => new Peer(peers.Trust, root, peers.ServerCertificate, true));
        Should.Throw<InvalidOperationException>(() => new Peer(peers.Trust, root, peers.GatewayCertificate, true));
        foreach (var endpoint in new[] { "http://127.0.0.1:19101", "https://localhost:19101",
            "https://127.0.0.1:19101/path", "https://127.0.0.1:19090", "https://127.0.0.1:19101?x" })
            Should.Throw<InvalidOperationException>(() => new Peer(peers.Trust with { OperatorOrigin = endpoint },
                root, peers.ServerCertificate, true));
        await RefusesAsync(() => peers.Gateway.ServerAsync(Settings().Configuration, null, Token));
        await RefusesAsync(() => peers.Server.GatewayAsync(Token));
        peers.WrongListener = true;
        await RefusesAsync(() => peers.Server.ServerAsync(Settings().Configuration, null, Token));
        peers.WrongListener = false;
        peers.WrongSecretSelection = true;
        await RefusesAsync(() => peers.BindAsync(RespondAsync));
        peers.Revocations.ShouldBe(1);
        peers.CleanupRequests.Select(request => request.Operation)
            .ShouldBe(new[] { "observe", "remove", "observe" });
        peers.Decisions.ShouldBe(0);
    }

    [Fact]
    public async Task PythonPeerWireAndCorrelatedResponseAreStrict()
    {
        if (!OperatingSystem.IsLinux()) return;
        var info = new ProcessStartInfo("/usr/bin/python3")
        {
            WorkingDirectory = FixtureDirectory(), UseShellExecute = false,
            RedirectStandardInput = true, RedirectStandardOutput = true, RedirectStandardError = true,
            ArgumentList = { "-I", "-B", "-c",
                "import sys; sys.path.insert(0, '.'); import test_peers; test_peers.wire_fixture()", _root },
        };
        using var limit = CancellationTokenSource.CreateLinkedTokenSource(Token);
        limit.CancelAfter(TimeSpan.FromSeconds(30));
        using var process = Process.Start(info)!;
        var errors = process.StandardError.ReadToEndAsync(limit.Token);
        var run = Guid.Parse("00000000-0000-0000-0000-000000000001");
        WorksRegistryStart selection;
        try
        {
            var input = process.StandardOutput.BaseStream;
            await input.ReadExactlyAsync(new byte[1], limit.Token);
            X509Certificate2 Read(string name) =>
                X509Certificate2.CreateFromPem(File.ReadAllText(Path.Combine(_root, name)));
            using var server = X509Certificate2.CreateFromPemFile(Path.Combine(_root, "server"),
                Path.Combine(_root, "server.key"));
            using var recovery = X509Certificate2.CreateFromPemFile(Path.Combine(_root, "unknown"),
                Path.Combine(_root, "unknown.key"));
            using var client = Read("no-eku");
            using var op = Read("operator");
            using var certificate = X509Certificate2.CreateFromPemFile(Path.Combine(_root, "gateway"),
                Path.Combine(_root, "gateway.key"));
            var trust = new Peer.Trust(run, "https://127.0.0.1:19101", "https://127.0.0.1:19102",
                Peer.Pin(op), Peer.Pin(server), Peer.Pin(certificate), Peer.Pin(client), Peer.Pin(recovery));
            Task<Stream> Connect(int _, CancellationToken token) =>
                Task.FromResult<Stream>(new Duplex(input, process.StandardInput.BaseStream, leaveOpen: true));
            using var peer = new Peer(trust, Read("ca"), certificate, false, Connect);
            using var confidential = new Peer(trust, Read("ca"), server, true, Connect);
            selection = await peer.SelectAsync(limit.Token);
            var settings = Settings().Configuration;
            settings["Platform:Works:SyntheticTenantId"] = "sdk415-tree-q131-01";
            settings["Platform:Works:RegistryUi:RedirectUri"] = "https://registry-ui.works.test/oidc/callback";
            var binding = await confidential.ServerAsync(settings, null, limit.Token);
            binding.Authority.Selection.ShouldBe(selection);
            (binding.Secret.Length == 64).ShouldBeTrue();
            (await binding.Authority.InspectAsync("00000000-0000-0000-0000-000000000209", limit.Token)).ShouldBeTrue();
            var key = new WorksRegistryResource(run, selection.EnrollmentId, selection.RealmInstance);
            using (var file = new WorksRegistryCredentialFile(Path.Combine(_root, "custody", "access"),
                [Directory.CreateDirectory(Path.Combine(_root, "source")).FullName],
                Directory.CreateDirectory(Path.Combine(_root, "evidence")).FullName))
            {
                await file.PublishAsync("inert"u8.ToArray(), _ => Task.CompletedTask, limit.Token,
                    track: (phase, identity, token) => confidential.TrackAsync(key, phase, identity, token));
            }
            (await binding.Cleanup.RevokeAndVerifyAsync(selection.EnrollmentId, selection.RealmInstance, limit.Token))
                .ShouldBeTrue();
            using var owner = new Peer(trust, Read("ca"), recovery, false, Connect, recovery: true);
            var cleanup = owner.OperatorCleanup(key);
            (await cleanup.RemoveAndVerifyAsync(limit.Token)).ShouldBeTrue();
            (await cleanup.RemoveAndVerifyAsync(limit.Token)).ShouldBeTrue();
            await process.WaitForExitAsync(limit.Token);
        }
        finally
        {
            if (!process.HasExited)
            {
                process.Kill(entireProcessTree: true);
                await process.WaitForExitAsync(CancellationToken.None);
            }
        }
        process.ExitCode.ShouldBe(0);
        (await errors).Length.ShouldBe(0);
        var request = new Peer.Request("select", Guid.NewGuid(), DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() + 30000,
            run, null, null);
        string wire = Encoding.ASCII.GetString(Peer.Frame(null, new { request.Operation, request.RequestId,
            request.Deadline, request.RunId, request.Resource, Result = selection }));
        static Task<byte[]> Parse(string reply) => Peer.ReadAsync(new MemoryStream(Encoding.ASCII.GetBytes(reply)), null, Token);
        var data = await Parse(wire);
        Peer.Decode<WorksRegistryStart>(request, data).ShouldBe(selection);
        selection.Number.ShouldBe(1);
        selection.Run.RunId.ShouldBe(request.RunId);
        foreach (var invalid in new[] { request with { Operation = "decision" }, request with { RequestId = Guid.NewGuid() },
            request with { RunId = Guid.NewGuid() }, request with { Deadline = 1 },
            request with { Resource = new(request.RunId, selection.EnrollmentId, selection.RealmInstance) } })
            Should.Throw<InvalidOperationException>(() => Peer.Decode<WorksRegistryStart>(invalid, data));
        foreach (var field in new[] { "Secret", "RequestId", "ActiveDirectSession", "access_token" })
            Should.Throw<InvalidOperationException>(() => Peer.Decode<WorksRegistryStart>(request,
                [.. Encoding.ASCII.GetBytes("{\"" + field + "\":\"sensitive\","), .. data[1..]])).Message
                .ShouldBe("Registry access unavailable.");
        foreach (var invalid in new[] { "302 Found", "200 OK\r\nForwarded: inert", "200 OK\r\nLocation: /",
            "200 OK\r\nTraceparent: inert", "200 OK\r\nX-Client-Cert: inert" })
            await RefusesAsync(() => Parse(wire.Replace("200 OK", invalid, StringComparison.Ordinal)));
    }
}
