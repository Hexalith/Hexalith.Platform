namespace Hexalith.Platform.Identity.Tests;

using System.Net;
using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Hexalith.EventStore.Contracts.Commands;
using Hexalith.EventStore.Contracts.Streams;
using Microsoft.AspNetCore.WebUtilities;
using Microsoft.IdentityModel.JsonWebTokens;
using Microsoft.IdentityModel.Tokens;
using Shouldly;

public sealed partial class WorksRegistryServerTests : IDisposable
{
    private const string Issuer = "http://127.0.0.1:19090/realms/hexalith-local";
    private const string Tenant = "sdk415-tree-q131-01";
    private const string Redirect = "https://server.example.invalid/callback";
    private static CancellationToken Token => TestContext.Current.CancellationToken;
    private readonly string _root = Directory.CreateTempSubdirectory("registry-server-").FullName;
    private RSA _key = RSA.Create(2048);
    private string PathName => Path.Combine(_root, "access");
    private bool _current = true;
    private int _ended;
    private string? _challenge;
    private string? _rotation;
    private int _calls;
    private string? _lastId;

    private string _expectedSecret = "inert-one";
    private string? _revoked;
    private readonly TaskCompletionSource _checking = new(TaskCreationOptions.RunContinuationsAsynchronously);
    private bool _pause;

    private WorksRegistryEnrollment Approval()
    {
        Guid decision = Guid.NewGuid(), instance = Guid.NewGuid();
        return new(decision, instance, "human", Tenant, Issuer,
        DateTimeOffset.UtcNow.AddMinutes(10), TimeSpan.FromMinutes(3), new RsaSecurityKey(_key.ExportParameters(false)),
        async (id, realm, tokenId, cancellation) =>
        {
            if (_pause)
            {
                _checking.TrySetResult();
                await Task.Delay(Timeout.Infinite, cancellation);
            }
            return _current && id == decision && realm == instance && (tokenId is null || tokenId != _revoked);
        });
    }

    private string Signed(Action<Dictionary<string, object>>? change = null, int lifetimeMinutes = 2,
        DateTime? expires = null)
    {
        var claims = new Dictionary<string, object>
        {
            ["iss"] = Issuer, ["sub"] = "human", ["azp"] = "works-registry-ui", ["aud"] = "hexalith-eventstore",
            ["typ"] = "Bearer", ["jti"] = Guid.NewGuid().ToString("N"), ["eventstore:surface"] = "ui",
            ["eventstore:tenant"] = Tenant, ["eventstore:domain"] = new[] { "work", "work-tree" },
            ["eventstore:permission"] = new[] { "CreateWorkItem", "AssignWorkItem", "ClaimWorkItem", "RequestChild", "StreamRead" },
        };
        change?.Invoke(claims);
        return new JsonWebTokenHandler().CreateToken(new SecurityTokenDescriptor
        {
            Claims = claims, Expires = expires ?? DateTime.UtcNow.AddMinutes(lifetimeMinutes),
            NotBefore = expires < DateTime.UtcNow ? expires.Value.AddMinutes(-1) : null,
            IssuedAt = expires < DateTime.UtcNow ? expires.Value.AddMinutes(-1) : null,
            SigningCredentials = new SigningCredentials(new RsaSecurityKey(_key), SecurityAlgorithms.RsaSha256),
        });
    }

    private Task End(CancellationToken _) { _ended++; return Task.CompletedTask; }

    private WorksRegistryServer Open(Func<HttpRequestMessage, Task<HttpResponseMessage>> send, TimeSpan? timeout = null, WorksRegistryEnrollment? approval = null)
    {
        if (approval?.Source is WorksRegistryRunAuthority run) run.Claim(null);
        return new(approval ?? Approval(), "inert-one", Redirect, new Uri("https://gateway.invalid/"), PathName,
            [Directory.CreateDirectory(Path.Combine(_root, "source")).FullName],
            Directory.CreateDirectory(Path.Combine(_root, "evidence")).FullName, End, new Transport(send), timeout);
    }

    private async Task LoginAsync(WorksRegistryServer server)
    {
        var login = await server.BeginAsync(Token);
        var query = QueryHelpers.ParseQuery(login.Query);
        query["code_challenge_method"].ToString().ShouldBe("S256");
        query["redirect_uri"].ToString().ShouldBe(Redirect);
        _challenge = query["code_challenge"].ToString();
        await server.CompleteAsync(Issuer, query["state"].ToString(), "inert-code", Token);
    }

    private static HttpResponseMessage Reply(object data, HttpStatusCode code = HttpStatusCode.OK) =>
        new(code) { Content = JsonContent.Create(data) };

    private async Task<HttpResponseMessage> RespondAsync(HttpRequestMessage request)
    {
        if (request.RequestUri!.Host == "127.0.0.1")
        {
            var form = QueryHelpers.ParseQuery(await request.Content!.ReadAsStringAsync(Token));
            if (form["client_secret"] != _expectedSecret) throw new InvalidOperationException();
            if (form["grant_type"] == "authorization_code")
            {
                string verifier = form["code_verifier"].ToString();
                if (Base64UrlEncoder.Encode(SHA256.HashData(Encoding.ASCII.GetBytes(verifier))) != _challenge)
                    throw new InvalidOperationException();
            }
            else if (form["refresh_token"] != _rotation) throw new InvalidOperationException();

            _rotation = Guid.NewGuid().ToString("N");
            string value = Signed(claims => claims["sid"] = _sessionId);
            _lastId = new JsonWebToken(value).Id;
            return Reply(new { access_token = value, refresh_token = _rotation, token_type = "Bearer" });
        }
        if (request.RequestUri.Host != "gateway.invalid" || request.Headers.Authorization?.Scheme != "Bearer"
            || new JsonWebToken(request.Headers.Authorization.Parameter!).Id != _lastId) throw new InvalidOperationException();
        _calls++;
        return request.RequestUri.AbsolutePath switch
        {
            "/api/v1/commands" => Reply(new SubmitCommandResponse("trace", MessageId: "accepted"), HttpStatusCode.Accepted),
            "/api/v1/commands/status/accepted" when request.Headers.GetValues("X-Hexalith-Tenant").Single() == Tenant =>
                Reply(new { messageId = "accepted", tenantId = Tenant, status = "Completed", statusCode = 4 }),
            "/api/v1/streams/read" => Reply(new StreamReadPage(Tenant, "work", "root", [],
                new StreamReadMetadata(0, null, null, 0, 0, false, null))),
            _ => throw new InvalidOperationException(),
        };
    }

    [Fact]
    public async Task LoginRotateAndRestartKeepOnePrivatePathWithNoStaleFallback()
    {
        if (!OperatingSystem.IsLinux()) return;
        await using (var server = Open(RespondAsync))
        {
            for (int start = 1; start <= 2; start++)
            {
                await LoginAsync(server);
                File.GetUnixFileMode(PathName).ShouldBe(UnixFileMode.UserRead | UnixFileMode.UserWrite);
                var command = new SubmitCommandRequest("accepted", Tenant, "work", "root", "CreateWorkItem",
                    JsonSerializer.SerializeToElement(new { TenantId = new { Value = Tenant }, WorkItemId = new { Value = "root" },
                        Obligation = "Synthetic root", ProposedParentDepth = 1, MaxDepth = 32 }));
                (await server.SubmitAsync(command, Token)).ShouldBe("accepted");
                string? previous = _lastId;
                await server.RenewAsync(Token);
                (_lastId != previous).ShouldBeTrue();
                (await server.StatusAsync("accepted", Token)).ShouldBe("Completed");
                await server.ReadAsync("work", "root", 0, Token);
                if (start == 1)
                {
                    _current = false;
                    await RefusesAsync(() => server.StatusAsync("accepted", Token));
                    _current = true;
                    string old = Signed();
                    _key.Dispose();
                    _key = RSA.Create(2048);
                    var next = Approval();
                    await RefusesAsync(() => next.ValidateAsync(old, Token));
                    _expectedSecret = "inert-two";
                    await server.RestartAsync(next, _expectedSecret, End, Token);
                    await RefusesAsync(() => server.RenewAsync(Token));
                    await RefusesAsync(() => server.ReadAsync("work", "root", 1, Token));
                }
            }

            File.WriteAllText(PathName, "replaced");
            await RefusesAsync(() => server.ReadAsync("work", "root", 1, Token));
            _calls.ShouldBe(6);
        }
        _ended.ShouldBe(2);
        File.Exists(PathName).ShouldBeFalse();
    }

    [Theory]
    [InlineData("iss", "https://foreign.invalid")]
    [InlineData("sub", "other")]
    [InlineData("azp", "mcpcli")]
    [InlineData("aud", "other")]
    [InlineData("eventstore:tenant", "other")]
    [InlineData("eventstore:surface", "agent")]
    [InlineData("eventstore:surface", "service")]
    [InlineData("eventstore:domain", "*")]
    [InlineData("eventstore:permission", "AdmitChild")]
    [InlineData("scope", "offline_access")]
    [InlineData("act", "service")]
    [InlineData("roles", "admin")]
    [InlineData("global_admin", "true")]
    [InlineData("eventstore:surface", null)]
    [InlineData("duplicate", null)]
    [InlineData("foreign-key", null)]
    [InlineData("overlong", null)]
    public async Task WrongSignedAuthorityCannotPublish(string claim, string? value)
    {
        if (!OperatingSystem.IsLinux()) return;
        string access = Signed(claims =>
        {
            if (claim == "duplicate") claims["eventstore:surface"] = new[] { "ui", "ui" };
            else if (value is null) claims.Remove(claim);
            else claims[claim] = value;
        }, claim == "overlong" ? 5 : 2);
        if (claim == "foreign-key") access = access[..access.LastIndexOf('.')] + ".invalid";
        await using var server = Open(_ => Task.FromResult(Reply(new { access_token = access, refresh_token = "inert", token_type = "Bearer" })));
        await RefusesAsync(() => LoginAsync(server));
        File.Exists(PathName).ShouldBeFalse();
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task OnlyKeyedSubmissionsMayChangeExecutionId(bool keyed)
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var server = Open(RespondAsync);
        await LoginAsync(server);
        var command = new SubmitCommandRequest("submitted", Tenant, "work-tree", "registry", "RequestChild",
            JsonSerializer.SerializeToElement(new { }), IdempotencyKey: keyed ? "request" : null);
        if (keyed)
        {
            string id = await server.SubmitAsync(command, Token);
            id.ShouldBe("accepted");
            (await server.StatusAsync(id, Token)).ShouldBe("Completed");
        }
        else await RefusesAsync(() => server.SubmitAsync(command, Token));
    }

    [Fact]
    public async Task RepeatedPageCannotStandInForTheNextCursor()
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var server = Open(RespondAsync);
        await LoginAsync(server);
        await server.ReadAsync("work", "root", 0, Token);
        await RefusesAsync(() => server.ReadAsync("work", "root", 1, Token));
        await RefusesAsync(() => server.WaitForLoginAsync(Token));
    }

    [Fact]
    public async Task ActiveRestartRequiresFreshLoginBeforeRefresh()
    {
        if (!OperatingSystem.IsLinux()) return;
        int exchanges = 0;
        await using var server = Open(request => { exchanges++; return RespondAsync(request); });
        await LoginAsync(server);
        await server.RenewAsync(Token);
        _expectedSecret = "inert-two";
        await server.RestartAsync(Approval(), _expectedSecret, End, Token);
        await RefusesAsync(() => server.RenewAsync(Token));
        exchanges.ShouldBe(2);
        await LoginAsync(server);
        await server.WaitForLoginAsync(Token);
        (await server.StatusAsync("accepted", Token)).ShouldBe("Completed");
    }

    [Fact]
    public async Task FailedNewRealmReadinessCannotBeRetriedByBeginningLogin()
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var server = Open(RespondAsync);
        await LoginAsync(server);
        _current = false;
        await RefusesAsync(() => server.RestartAsync(Approval(), "inert-two", End, Token));
        _current = true;
        await RefusesAsync(() => server.BeginAsync(Token));
    }

    [Fact]
    public async Task RestartReportsUnverifiedRevocationAndDisposalRetriesIt()
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var server = Open(RespondAsync);
        await LoginAsync(server);
        _expectedSecret = "inert-two";
        var attempts = 0;
        await server.RestartAsync(Authority(), _expectedSecret, (_, _, _) => Task.FromResult(++attempts > 1), Token);
        await LoginAsync(server);
        var error = await Should.ThrowAsync<InvalidOperationException>(() =>
            server.RestartAsync(Approval(), "inert-three", End, Token));
        error.Message.ShouldBe(WorksRegistryCredentialFile.CleanupFailure);
        await server.DisposeAsync();
        attempts.ShouldBe(2);
        File.Exists(PathName).ShouldBeFalse();
    }

    [Fact]
    public async Task CallbackExchangeUsesTheRemainingInteractiveDeadline()
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var server = Open(RespondAsync, TimeSpan.FromSeconds(1));
        var challenge = await server.BeginAsync(Token);
        await Task.Delay(350, Token);
        _pause = true;
        var error = await Should.ThrowAsync<TimeoutException>(() => server.CompleteAsync(Issuer,
            QueryHelpers.ParseQuery(challenge.Query)["state"].ToString(), "inert", Token));
        error.Message.ShouldBe("Registry readiness or renewal timed out.");
        File.Exists(PathName).ShouldBeFalse();
    }

    [Fact]
    public async Task CallbackMismatchNeverExchangesTheCode()
    {
        if (!OperatingSystem.IsLinux()) return;
        int calls = 0;
        await using var server = Open(request => { calls++; return RespondAsync(request); });
        var login = await server.BeginAsync(Token);
        var state = QueryHelpers.ParseQuery(login.Query)["state"].ToString();
        await RefusesAsync(() => server.CompleteAsync(Issuer, "wrong", "inert-code", Token));
        await RefusesAsync(() => server.CompleteAsync(Issuer, state, "inert-code", Token));
        calls.ShouldBe(0);
        File.Exists(PathName).ShouldBeFalse();
    }

    [Fact]
    public async Task FailedTeardownStillRemovesAccessAndRedactsTheCause()
    {
        if (!OperatingSystem.IsLinux()) return;
        var server = Open(RespondAsync);
        await LoginAsync(server);
        _expectedSecret = "inert-two";
        await server.RestartAsync(Approval(), _expectedSecret, _ => throw new InvalidOperationException("sensitive"), Token);
        await LoginAsync(server);
        var failure = await Should.ThrowAsync<InvalidOperationException>(() => server.DisposeAsync().AsTask());
        failure.Message.ShouldBe(WorksRegistryCredentialFile.CleanupFailure);
        failure.InnerException.ShouldBeNull();
        File.Exists(PathName).ShouldBeFalse();
    }

    [Fact]
    public async Task RotatingRefreshCannotBeReusedOrRecoveredAfterFailure()
    {
        if (!OperatingSystem.IsLinux()) return;
        int exchanges = 0;
        await using var server = Open(_ =>
        {
            exchanges++;
            return Task.FromResult(Reply(new { access_token = Signed(), refresh_token = "same", token_type = "Bearer" }));
        });
        await LoginAsync(server);
        await RefusesAsync(() => server.RenewAsync(Token));
        await RefusesAsync(() => server.RenewAsync(Token));
        await RefusesAsync(() => server.StatusAsync("accepted", Token));
        exchanges.ShouldBe(2);
    }

    [Fact]
    public async Task RepeatedRealmCannotStandInForARecreatedRealm()
    {
        if (!OperatingSystem.IsLinux()) return;
        var approval = Approval();
        await using var server = Open(RespondAsync, approval: approval);
        await LoginAsync(server);
        await RefusesAsync(() => server.RestartAsync(approval, "inert-two", End, Token));
        await RefusesAsync(() => server.StatusAsync("accepted", Token));
    }

    [Fact]
    public async Task RevokedSessionStopsBeforeRefreshEvenWhenEnrollmentIsCurrent()
    {
        if (!OperatingSystem.IsLinux()) return;
        int exchanges = 0;
        await using var server = Open(request => { exchanges++; return RespondAsync(request); });
        await LoginAsync(server);
        _revoked = _lastId.ShouldNotBeNull();
        await RefusesAsync(() => server.RenewAsync(Token));
        await RefusesAsync(() => server.StatusAsync("accepted", Token));
        exchanges.ShouldBe(1);
    }

    [Fact]
    public async Task LateCallbackDoesNotReceiveAnotherLoginWindow()
    {
        if (!OperatingSystem.IsLinux()) return;
        int exchanges = 0;
        await using var server = Open(request => { exchanges++; return RespondAsync(request); }, TimeSpan.FromMilliseconds(150));
        var login = await server.BeginAsync(Token);
        var state = QueryHelpers.ParseQuery(login.Query)["state"].ToString();
        await Task.Delay(300, Token);
        await Should.ThrowAsync<TimeoutException>(() => server.CompleteAsync(Issuer, state, "inert", Token));
        exchanges.ShouldBe(0);
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task CancelledRenewalRetiresTheSessionEvenBeforeLockAcquisition(bool queued)
    {
        if (!OperatingSystem.IsLinux()) return;
        await using (var server = Open(RespondAsync))
        {
            await LoginAsync(server);
            using var cancel = CancellationTokenSource.CreateLinkedTokenSource(Token);
            _pause = queued;
            Task? pending = queued ? server.StatusAsync("accepted", Token) : null;
            if (queued) await _checking.Task.WaitAsync(Token);
            else cancel.Cancel();
            Task renewal = server.RenewAsync(cancel.Token);
            cancel.Cancel();
            await Should.ThrowAsync<OperationCanceledException>(() => renewal);
            if (pending is not null) await RefusesAsync(() => pending);
            await RefusesAsync(() => server.RenewAsync(Token));
            await RefusesAsync(() => server.ReadAsync("work", "root", 1, Token));
            _calls.ShouldBe(0);
        }
        File.Exists(PathName).ShouldBeFalse();
    }

    [Fact]
    public async Task DisposalCancelsAnInFlightAuthorityCheck()
    {
        if (!OperatingSystem.IsLinux()) return;
        var server = Open(RespondAsync);
        await LoginAsync(server);
        _pause = true;
        var pending = server.StatusAsync("accepted", Token);
        await _checking.Task.WaitAsync(Token);
        await server.DisposeAsync().AsTask().WaitAsync(TimeSpan.FromSeconds(3), Token);
        await RefusesAsync(() => pending);
        File.Exists(PathName).ShouldBeFalse();
        _ended.ShouldBe(1);
    }

    [Fact]
    public void ExcludesEveryOwnerSourceFromCustody()
    {
        if (!OperatingSystem.IsLinux()) return;
        string[] sources = [.. new[] { "Platform", "Works", "EventStore" }
            .Select(name => Directory.CreateDirectory(Path.Combine(_root, name)).FullName)];
        string evidence = Directory.CreateDirectory(Path.Combine(_root, "evidence")).FullName;
        foreach (var root in sources.Append(evidence))
            Should.Throw<InvalidOperationException>(() => new WorksRegistryCredentialFile(Path.Combine(root, "access"), sources, evidence));
    }

    private static async Task RefusesAsync(Func<Task> call)
    {
        var failure = await Should.ThrowAsync<InvalidOperationException>(call);
        failure.Message.ShouldBe("Registry access unavailable.");
        failure.InnerException.ShouldBeNull();
    }

    private sealed class Transport(Func<HttpRequestMessage, Task<HttpResponseMessage>> send) : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken) =>
            send(request);
    }

    public void Dispose()
    {
        _key.Dispose();
        Directory.Delete(_root, recursive: true);
    }
}
