namespace Hexalith.Platform.Identity;

using System.Diagnostics;
using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Security.Claims;
using Microsoft.AspNetCore.Antiforgery;
using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Hexalith.EventStore.Contracts.Commands;
using Hexalith.EventStore.Contracts.Identity;
using Hexalith.EventStore.Contracts.Streams;
using Microsoft.IdentityModel.JsonWebTokens;
using Microsoft.IdentityModel.Tokens;
using static WorksRegistryEnrollment;

/// <summary>
/// One confidential server session per approved login and realm start. The host binds the callback to
/// this session and supplies the trusted run endpoints. No caller-supplied transport, URL or headers.
/// </summary>
public sealed partial class WorksRegistryServer : IAsyncDisposable
{
    private static readonly System.Runtime.CompilerServices.ConditionalWeakTable<WebApplication, object> Bindings = new();
    private WorksRegistryRunAuthority? _readyAuthority;
    private WorksRegistryEnrollment _approval;
    private readonly WorksRegistryCredentialFile _file;
    private Func<WorksRegistryResource, string, string, CancellationToken, Task>? _track;
    private string _secret;
    private readonly string _redirect;
    private readonly Uri _gateway;
    private readonly HttpClient _client;
    private Func<CancellationToken, Task> _endSession;
    private readonly SemaphoreSlim _gate = new(1, 1);
    private readonly HashSet<string> _rotations = new(StringComparer.Ordinal);
    private readonly HashSet<string> _issued = new(StringComparer.Ordinal);
    private string? _state;
    private string? _verifier;
    private string? _refresh;
    private string? _active;
    private string? _session;
    private DateTime _renewAt = DateTime.MaxValue;
    private WorksRegistryRunAuthority? RunAuthority => _approval.Source as WorksRegistryRunAuthority;
    private readonly CancellationTokenSource _shutdown = new();
    private readonly TimeSpan _timeout;
    private CancellationTokenSource? _login;
    private volatile TaskCompletionSource<bool> _ready = new(TaskCreationOptions.RunContinuationsAsynchronously);
    private bool _revocationFailed;
    private bool _started;
    private bool _disposed;

    /// <summary>
    /// Binds one dedicated Development server to an approved host. The owner supplies protected
    /// decisions and teardown. No client secret, token or subject is read from configuration.
    /// Publication requires the protected operator's staging and inode registration callback.
    /// The caller must dispose the returned server on every exit.
    /// </summary>
    public static Task<WorksRegistryServer> BindAsync(WebApplication host, string loginPath,
        IWorksRegistryAuthority authority, string secret,
        string path, IReadOnlyCollection<string> sources, string evidence,
        Func<ClaimsPrincipal, CancellationToken, Task<bool>> authorizeOperator,
        Func<Guid, Guid, CancellationToken, Task<bool>> revokeAndVerify, CancellationToken cancellation,
        Func<WorksRegistryResource, string, string, CancellationToken, Task>? track = null)
        => BindAsync(host, loginPath, authority, secret, path, sources, evidence, authorizeOperator,
            revokeAndVerify, cancellation, null, track);

    internal static async Task<WorksRegistryServer> BindAsync(WebApplication host, string loginPath,
        IWorksRegistryAuthority authority, string secret,
        string path, IReadOnlyCollection<string> sources, string evidence,
        Func<ClaimsPrincipal, CancellationToken, Task<bool>> authorizeOperator,
        Func<Guid, Guid, CancellationToken, Task<bool>> revokeAndVerify, CancellationToken cancellation,
        HttpMessageHandler? testTransport, Func<WorksRegistryResource, string, string, CancellationToken, Task>? track)
    {
        ArgumentNullException.ThrowIfNull(host);
        ArgumentNullException.ThrowIfNull(authority);
        string redirect = authority.RedirectUri;
        Uri gateway = authority.GatewayOrigin;
        ArgumentNullException.ThrowIfNull(revokeAndVerify);
        if (!host.Environment.IsDevelopment() || authority is not WorksRegistryRunAuthority { IsGateway: false } run)
            throw Denied();
        RequireSettings(host.Configuration, authority);

        var approval = WorksRegistryEnrollment.FromAuthority(authority);
        var protection = host.Services.GetRequiredService<IAntiforgery>();
        var teardown = Teardown(approval, revokeAndVerify);
        lock (Bindings)
        {
            if (Bindings.TryGetValue(host, out _)) throw Denied();
            run.Claim(null);
            Bindings.Add(host, new object());
        }
        WorksRegistryServer? server = null;
        try
        {
            server = new WorksRegistryServer(approval, secret, redirect, gateway, path, sources, evidence, teardown, testTransport);
            server._file.VerifyHandoff();
            server._track = track ?? ((_, _, _, _) => throw Denied());
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
            timeout.CancelAfter(server._timeout);
            await approval.RequireCurrentAsync(null, timeout.Token).ConfigureAwait(false);
            new WorksRegistryBrowserLogin(server, protection, authorizeOperator).Map(host, loginPath);
            Volatile.Write(ref server._readyAuthority, run);
            return server;
        }
        catch
        {
            if (server is not null) await server.DisposeAsync().ConfigureAwait(false);
            else
            {
                run.Retire();
                using var cleanup = new CancellationTokenSource(TimeSpan.FromSeconds(30));
                try { await teardown(cleanup.Token).WaitAsync(cleanup.Token).ConfigureAwait(false); }
                catch (Exception) { throw new InvalidOperationException(WorksRegistryCredentialFile.CleanupFailure); }
            }
            cancellation.ThrowIfCancellationRequested();
            throw Denied();
        }
    }

    private static Func<CancellationToken, Task> Teardown(WorksRegistryEnrollment approval,
        Func<Guid, Guid, CancellationToken, Task<bool>> revokeAndVerify) => async token =>
    {
        if (!await revokeAndVerify(approval.Id, approval.Realm, token).ConfigureAwait(false))
            throw new InvalidOperationException(WorksRegistryCredentialFile.CleanupFailure);
    };

    internal Task RestartAsync(WorksRegistryPeerTransport peers, IConfiguration settings, CancellationToken cancellation) =>
        GuardAsync(async token =>
        {
            if (!_started || RunAuthority is not { } previous) throw Denied();
            ClearSession();
            var (authority, secret, cleanup) = await peers.ServerAsync(settings, previous, token).ConfigureAwait(false);
            var next = WorksRegistryEnrollment.FromAuthority(authority);
            await ChangeRealmAsync(next, secret, Teardown(next, cleanup.RevokeAndVerifyAsync), token)
                .ConfigureAwait(false);
            // The same gate protects BeginAsync. No new login can overwrite the pinned
            // access until the new realm has rejected it.
            await RejectStaleAsync(token).ConfigureAwait(false);
            return true;
        }, cancellation);

    // Only the retained, successfully bound first start can advance without
    // a login. There is no browser route or caller-supplied authority here.
    internal Task PrepareNextAsync(WorksRegistryPeerTransport peers, IConfiguration settings, CancellationToken cancellation) =>
        GuardAsync(async token =>
        {
            if (_started || RunAuthority is not { Selection.Number: 1 } previous
                || !ReferenceEquals(Volatile.Read(ref _readyAuthority), previous)) throw Denied();
            _file.VerifyHandoff();
            ClearSession();
            _ready.TrySetResult(false);
            var (authority, secret, cleanup) = await peers.ServerAsync(settings, previous, token).ConfigureAwait(false);
            var next = WorksRegistryEnrollment.FromAuthority(authority);
            return await InstallRealmAsync(next, secret, Teardown(next, cleanup.RevokeAndVerifyAsync), token)
                .ConfigureAwait(false);
        }, cancellation);

    /// <summary>Retires the prior realm and requires a fresh protected login on the same host.</summary>
    public Task RestartAsync(IWorksRegistryAuthority authority, string secret,
        Func<Guid, Guid, CancellationToken, Task<bool>> revokeAndVerify, CancellationToken cancellation)
        => GuardAsync(async token =>
        {
            if (authority.RedirectUri != _redirect || authority.GatewayOrigin?.AbsoluteUri != _gateway.AbsoluteUri)
                throw Denied();
            var next = WorksRegistryEnrollment.FromAuthority(authority);
            ArgumentNullException.ThrowIfNull(revokeAndVerify);
            return await ChangeRealmAsync(next, secret, Teardown(next, revokeAndVerify), token).ConfigureAwait(false);
        }, cancellation);

    internal WorksRegistryServer(WorksRegistryEnrollment approval, string secret, string redirect, Uri gateway,
        string path, IReadOnlyCollection<string> sources, string evidence, Func<CancellationToken, Task> endSession,
        HttpMessageHandler? testTransport = null, TimeSpan? timeout = null)
    {
        if (string.IsNullOrWhiteSpace(secret) || gateway is null || !gateway.IsAbsoluteUri || gateway.Scheme != Uri.UriSchemeHttps
            || gateway.UserInfo.Length != 0 || gateway.AbsoluteUri != gateway.GetLeftPart(UriPartial.Authority) + "/")
            throw Denied();
        _timeout = timeout ?? TimeSpan.FromSeconds(30);
        if (_timeout <= TimeSpan.Zero || _timeout > TimeSpan.FromSeconds(30)) throw Denied();
        _approval = approval;
        _redirect = WorksRegistryRedirect.Require(redirect);
        _gateway = gateway;
        _secret = secret;
        _endSession = endSession ?? throw Denied();
        _file = new(path, sources, evidence);
        _client = new HttpClient(testTransport ?? new SocketsHttpHandler
        {
            AllowAutoRedirect = false, UseCookies = false, UseProxy = false, ActivityHeadersPropagator = null,
        }) { MaxResponseContentBufferSize = 4 * 1024 * 1024 };
    }

    // Gateway checks may be nested inside a request holding _gate. Read the bound start once
    // and recheck identity after the asynchronous operator and issuer calls.
    internal async Task<WorksRegistryStart?> ReadForGatewayAsync(Guid enrollment, Guid realm, string? tokenId,
        CancellationToken cancellation)
    {
        var current = Volatile.Read(ref _readyAuthority);
        if (current is null || _shutdown.IsCancellationRequested) return null;
        using var limit = CancellationTokenSource.CreateLinkedTokenSource(cancellation, _shutdown.Token);
        var decision = await current.ReadForGatewayAsync(enrollment, realm, tokenId, limit.Token).ConfigureAwait(false);
        return !limit.IsCancellationRequested && ReferenceEquals(current, Volatile.Read(ref _readyAuthority))
            ? decision : null;
    }

    internal CancellationTokenSource LinkDecision(WorksRegistryStart selected, string? tokenId, CancellationToken token)
    {
        var authority = Volatile.Read(ref _readyAuthority);
        if (authority is null || !ReferenceEquals(authority.Selection, selected)) throw Denied();
        return CancellationTokenSource.CreateLinkedTokenSource(
            token, _shutdown.Token, authority.DecisionLifetime(tokenId));
    }

    internal Uri Callback => new(_redirect);

    private string Protocol => _approval.Issuer + "/protocol/openid-connect/";

    /// <summary>Waits for the current start's protected callback and publication before making requests.</summary>
    public async Task WaitForLoginAsync(CancellationToken cancellation)
    {
        var ready = _ready;
        try
        {
            cancellation.ThrowIfCancellationRequested();
            if (!await ready.Task.WaitAsync(_timeout, cancellation).ConfigureAwait(false)
                || ready != _ready || _shutdown.IsCancellationRequested)
                throw Denied();
        }
        catch (TimeoutException)
        {
            await _shutdown.CancelAsync().ConfigureAwait(false);
            throw new TimeoutException("Registry readiness or renewal timed out.");
        }
        catch (OperationCanceledException)
        {
            await _shutdown.CancelAsync().ConfigureAwait(false);
            throw;
        }
    }

    internal Task<Uri> BeginAsync(CancellationToken cancellation, Action<CancellationToken>? bind = null, long? started = null) =>
        GuardAsync(async token =>
    {
        if (_started) throw Denied();
        _started = true;
        var remaining = _timeout - (started.HasValue ? Stopwatch.GetElapsedTime(started.Value) : TimeSpan.Zero);
        if (remaining <= TimeSpan.Zero) throw new TimeoutException();
        _login = new CancellationTokenSource(remaining);
        bind?.Invoke(_login.Token);
        await _approval.RequireCurrentAsync(null, token).ConfigureAwait(false);
        _state = Base64UrlEncoder.Encode(RandomNumberGenerator.GetBytes(32));
        _verifier = Base64UrlEncoder.Encode(RandomNumberGenerator.GetBytes(32));
        string challenge = Base64UrlEncoder.Encode(SHA256.HashData(Encoding.ASCII.GetBytes(_verifier)));
        return new Uri(Protocol + "auth?response_type=code&response_mode=form_post&prompt=login&client_id=" + Client
            + "&redirect_uri=" + Uri.EscapeDataString(_redirect) + "&state=" + _state
            + "&code_challenge_method=S256&code_challenge=" + challenge);
    }, cancellation);

    // Keep ownership of the published inode. A previous refresh cannot cross this boundary.
    internal Task RestartAsync(WorksRegistryEnrollment next, string secret, Func<CancellationToken, Task> endSession,
        CancellationToken cancellation) => GuardAsync(token => ChangeRealmAsync(next, secret, endSession, token), cancellation);

    private Task<bool> ChangeRealmAsync(WorksRegistryEnrollment next, string secret,
        Func<CancellationToken, Task> endSession, CancellationToken token)
    {
        if (!_started) throw Denied();
        return InstallRealmAsync(next, secret, endSession, token);
    }

    private async Task<bool> InstallRealmAsync(WorksRegistryEnrollment next, string secret,
        Func<CancellationToken, Task> endSession, CancellationToken token)
    {
        if (next.Realm == _approval.Realm || next.Subject != _approval.Subject || next.Tenant != _approval.Tenant
            || string.IsNullOrWhiteSpace(secret) || secret == _secret || endSession is null) throw Denied();
        var upcoming = next.Source as WorksRegistryRunAuthority;
        if ((RunAuthority is null) != (upcoming is null)) throw Denied();
        upcoming?.Claim(RunAuthority);
        ClearSession();
        try { await _endSession(token).WaitAsync(token).ConfigureAwait(false); }
        catch
        {
            _revocationFailed = true;
            throw;
        }
        _approval = next;
        _secret = secret;
        _endSession = endSession;
        _file.VerifyHandoff();
        await next.RequireCurrentAsync(null, token).ConfigureAwait(false);
        _file.VerifyHandoff();
        _ready = new(TaskCreationOptions.RunContinuationsAsynchronously);
        _started = false;
        Volatile.Write(ref _readyAuthority, upcoming);
        return true;
    }

    internal Task CompleteAsync(string issuer, string state, string code, CancellationToken cancellation) =>
        GuardAsync(async token =>
        {
            if (_state is null || state != _state || issuer != _approval.Issuer || string.IsNullOrWhiteSpace(code))
                throw Denied();
            using var login = _login ?? throw Denied();
            _login = null;
            using var handoff = CancellationTokenSource.CreateLinkedTokenSource(token, login.Token);
            if (login.IsCancellationRequested) throw new TimeoutException();
            string verifier = _verifier ?? throw Denied();
            _state = _verifier = null;
            try
            {
                await ExchangeAsync(new()
                {
                    ["grant_type"] = "authorization_code", ["code"] = code,
                    ["code_verifier"] = verifier, ["redirect_uri"] = _redirect,
                }, handoff.Token).ConfigureAwait(false);
                handoff.Token.ThrowIfCancellationRequested();
                _ready.TrySetResult(true);
                return true;
            }
            catch (OperationCanceledException) when (login.IsCancellationRequested)
            {
                throw new TimeoutException();
            }
        }, cancellation);

    /// <summary>Rotates access for the current authorized session without reusing refresh material.</summary>
    public Task RenewAsync(CancellationToken cancellation) => GuardAsync(RenewCoreAsync, cancellation);

    private async Task<bool> RenewCoreAsync(CancellationToken token)
    {
        string refresh = _refresh ?? throw Denied();
        string active = _active ?? throw Denied();
        _refresh = null;
        _active = null;
        var authority = RunAuthority;
        var publication = authority?.Detach();
        string value = _file.ReadAccess();
        if (authority is null)
        {
            if (await _approval.ValidateAsync(value, token).ConfigureAwait(false) != active) throw Denied();
        }
        else
        {
            var jwt = await _approval.ValidateClaimsAsync(value).ConfigureAwait(false);
            if (publication is null || jwt.Id != active || publication.Id != active
                || publication.Session != _session || jwt.GetPayloadValue<string>("sid") != publication.Session
                || !await authority.ValidatePublicationAsync(publication, token, detached: true).ConfigureAwait(false)
                || jwt.ValidTo <= DateTime.UtcNow) throw Denied();
        }
        _file.Verify();
        return await ExchangeAsync(new() { ["grant_type"] = "refresh_token", ["refresh_token"] = refresh }, token)
            .ConfigureAwait(false);
    }

    private async Task<bool> ExchangeAsync(Dictionary<string, string> fields, CancellationToken token)
    {
        await _approval.RequireCurrentAsync(null, token).ConfigureAwait(false);
        fields["client_id"] = Client;
        fields["client_secret"] = _secret;
        using var form = new FormUrlEncodedContent(fields);
        using var response = await _client.PostAsync(Protocol + "token", form, token).ConfigureAwait(false);
        if (response.StatusCode != HttpStatusCode.OK) throw Denied();
        using var body = JsonDocument.Parse(await response.Content.ReadAsByteArrayAsync(token).ConfigureAwait(false),
            new JsonDocumentOptions { AllowDuplicateProperties = false, MaxDepth = 8 });
        var result = body.RootElement;
        string access = result.GetProperty("access_token").GetString() ?? throw Denied();
        string refresh = result.GetProperty("refresh_token").GetString() ?? throw Denied();
        if (result.GetProperty("token_type").GetString() != "Bearer" || string.IsNullOrWhiteSpace(refresh)
            || refresh == access || !_rotations.Add(Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(refresh)))))
            throw Denied();

        var authority = RunAuthority;
        JsonWebToken? candidate = null;
        string id;
        if (authority is null)
            id = await _approval.ValidateAsync(access, token).ConfigureAwait(false);
        else
        {
            candidate = await _approval.ValidateClaimsAsync(access).ConfigureAwait(false);
            id = candidate.Id;
            string session = candidate.GetPayloadValue<string>("sid");
            if (string.IsNullOrWhiteSpace(session) || (_session is not null && session != _session)) throw Denied();
            _session = session;
        }
        if (!_issued.Add(id)) throw Denied();
        // Capture the original start. A late gateway check must never use the next realm's secret.
        string secret = _secret;
        async Task RevalidateAsync(CancellationToken ct)
        {
            if (authority is null)
                await _approval.ValidateAsync(access, ct).ConfigureAwait(false);
            else if (!await authority.InspectAsync(_session, ct).ConfigureAwait(false)
                || !await IntrospectAsync(authority, candidate!, secret, ct).ConfigureAwait(false)) throw Denied();
        }
        if (authority is not null) await RevalidateAsync(token).ConfigureAwait(false);
        byte[] bytes = Encoding.ASCII.GetBytes(access);
        try
        {
            var track = _track;
            await _file.PublishAsync(bytes, RevalidateAsync, token, track: track is null ? null :
                (phase, identity, ct) => track(new(authority!.Selection.Run.RunId, _approval.Id, _approval.Realm),
                    phase, identity, ct)).ConfigureAwait(false);
            token.ThrowIfCancellationRequested();
            authority?.Publish(id, _session!, ct => IntrospectAsync(authority, candidate!, secret, ct));
            _renewAt = candidate?.ValidTo.Subtract(_timeout) ?? DateTime.MaxValue;
            _active = id;
            _refresh = refresh;
            return true;
        }
        finally { CryptographicOperations.ZeroMemory(bytes); }
    }

    private async Task<bool> IntrospectAsync(WorksRegistryRunAuthority authority, JsonWebToken access,
        string secret, CancellationToken token)
    {
        if (access.ValidTo <= DateTime.UtcNow || _shutdown.IsCancellationRequested) return false;
        using var form = new FormUrlEncodedContent(new Dictionary<string, string>
        {
            ["client_id"] = Client, ["client_secret"] = secret,
            ["token"] = access.EncodedToken, ["token_type_hint"] = "access_token",
        });
        using var response = await _client.PostAsync(authority.Issuer + "/protocol/openid-connect/token/introspect",
            form, token).ConfigureAwait(false);
        if (response.StatusCode != HttpStatusCode.OK
            || response.Content.Headers.ContentType?.MediaType != "application/json") return false;
        using var body = JsonDocument.Parse(await response.Content.ReadAsByteArrayAsync(token).ConfigureAwait(false),
            new JsonDocumentOptions { AllowDuplicateProperties = false, MaxDepth = 8 });
        var data = body.RootElement;
        return data.GetProperty("active").ValueKind == JsonValueKind.True
            && data.GetProperty("iss").GetString() == authority.Issuer
            && data.GetProperty("sub").GetString() == authority.Subject
            && data.GetProperty("client_id").GetString() == Client
            && data.GetProperty("jti").GetString() == access.Id
            && data.GetProperty("sid").GetString() == access.GetPayloadValue<string>("sid")
            && data.GetProperty("exp").GetInt64() == access.GetPayloadValue<long>("exp")
            && !data.TryGetProperty("act", out _) && access.ValidTo > DateTime.UtcNow
            && !_shutdown.IsCancellationRequested;
    }

    /// <summary>Submits a command from the protected host to the restricted gateway.</summary>
    public Task<string> SubmitAsync(SubmitCommandRequest command, CancellationToken cancellation) =>
        GuardAsync(async token =>
        {
            if (command.Tenant != _approval.Tenant || command.Extensions is not null) throw Denied();
            using var request = new HttpRequestMessage(HttpMethod.Post, new Uri(_gateway, "api/v1/commands"))
                { Content = JsonContent.Create(command) };
            var accepted = await SendAsync<SubmitCommandResponse>(request, HttpStatusCode.Accepted, token).ConfigureAwait(false);
            return MessageIdGrammar.IsValid(accepted.MessageId, 1)
                && (command.IdempotencyKey is not null || accepted.MessageId == command.MessageId)
                ? accepted.MessageId : throw Denied();
        }, cancellation);

    /// <summary>Reads the status of an enrolled command from the restricted gateway.</summary>
    public Task<string> StatusAsync(string messageId, CancellationToken cancellation) => GuardAsync(async token =>
    {
        if (!MessageIdGrammar.IsValid(messageId, 1)) throw Denied();
        using var request = new HttpRequestMessage(HttpMethod.Get, new Uri(_gateway, "api/v1/commands/status/" + messageId));
        request.Headers.Add("X-Hexalith-Tenant", _approval.Tenant);
        var status = await SendAsync<Hexalith.EventStore.Models.CommandStatusResponse>(request, HttpStatusCode.OK, token)
            .ConfigureAwait(false);
        return status.MessageId == messageId && status.TenantId == _approval.Tenant
            && Enum.IsDefined((CommandStatus)status.StatusCode) && ((CommandStatus)status.StatusCode).ToString() == status.Status
            ? status.Status : throw Denied();
    }, cancellation);

    /// <summary>Reads one authorized stream page with freshly checked access.</summary>
    public Task<StreamReadPage> ReadAsync(string domain, string aggregate, long cursor, CancellationToken cancellation) =>
        GuardAsync(token => PageAsync(domain, aggregate, cursor, 100, token), cancellation);

    private async Task<StreamReadPage> PageAsync(string domain, string aggregate, long cursor, int size, CancellationToken token)
    {
        if (string.IsNullOrWhiteSpace(aggregate) || cursor < 0) throw Denied();
        var read = new StreamReadRequest(_approval.Tenant, domain, aggregate, cursor, PageSize: size);
        using var request = new HttpRequestMessage(HttpMethod.Post, new Uri(_gateway, "api/v1/streams/read"))
            { Content = JsonContent.Create(read) };
        var page = await SendAsync<StreamReadPage>(request, HttpStatusCode.OK, token).ConfigureAwait(false);
        _ = StreamReadPageValidator.ValidateAndGetNextSequence(read, page);
        return page;
    }

    private async Task<HttpResponseMessage> SendCurrentAsync(HttpRequestMessage request, CancellationToken token)
    {
        if (_active is null) throw Denied();
        // Keep renewal under the same lock and deadline. Never retry a request after dispatch.
        if (DateTime.UtcNow >= _renewAt)
            await RenewCoreAsync(token).ConfigureAwait(false);
        string value = _file.ReadAccess();
        if (await _approval.ValidateAsync(value, token).ConfigureAwait(false) != _active) throw Denied();
        _file.Verify();
        request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", value);
        try { return await _client.SendAsync(request, token).ConfigureAwait(false); }
        finally { request.Headers.Authorization = null; }
    }

    private async Task<T> SendAsync<T>(HttpRequestMessage request, HttpStatusCode expected, CancellationToken token)
    {
        using var response = await SendCurrentAsync(request, token).ConfigureAwait(false);
        if (response.StatusCode != expected) throw Denied();
        using var body = JsonDocument.Parse(await response.Content.ReadAsByteArrayAsync(token).ConfigureAwait(false),
            new JsonDocumentOptions { AllowDuplicateProperties = false });
        var result = body.RootElement;
        if (expected == HttpStatusCode.Accepted && result.TryGetProperty("outcome", out var outcome))
        {
            if (outcome.GetString() == "accepted-status-unavailable") throw new OwnershipUnavailable();
            throw Denied();
        }
        return result.Deserialize<T>(JsonSerializerOptions.Web) ?? throw Denied();
    }

    private void ClearSession()
    {
        Interlocked.Exchange(ref _readyAuthority, null);
        RunAuthority?.Retire();
        if (_ready.Task.IsCompletedSuccessfully && _ready.Task.Result)
            _ready = new(TaskCreationOptions.RunContinuationsAsynchronously);
        if (_started || _disposed) _ready.TrySetResult(false);
        _login?.Cancel();
        _login?.Dispose();
        _login = null;
        _state = _verifier = _active = _refresh = _session = null;
        _renewAt = DateTime.MaxValue;
    }

    private async Task<T> GuardAsync<T>(Func<CancellationToken, Task<T>> action, CancellationToken cancellation)
    {
        using var deadline = CancellationTokenSource.CreateLinkedTokenSource(cancellation, _shutdown.Token);
        deadline.CancelAfter(_timeout);
        bool acquired = false;
        try
        {
            await _gate.WaitAsync(deadline.Token).ConfigureAwait(false);
            acquired = true;
            try
            {
                deadline.Token.ThrowIfCancellationRequested();
                if (_disposed || _revocationFailed) throw Denied();
                T result = await action(deadline.Token).ConfigureAwait(false);
                deadline.Token.ThrowIfCancellationRequested();
                return result;
            }
            catch
            {
                ClearSession();
                throw;
            }
            finally { _gate.Release(); }
        }
        catch (Exception error)
        {
            // A cancelled waiter cannot safely clear state owned by the current operation.
            // Retire this server and cancel any in-flight use before surfacing cancellation.
            if (!acquired) await _shutdown.CancelAsync().ConfigureAwait(false);
            if (_file.CleanupFailed || _revocationFailed) throw new InvalidOperationException(WorksRegistryCredentialFile.CleanupFailure);
            cancellation.ThrowIfCancellationRequested();
            if (error is OwnershipUnavailable) throw new OwnershipUnavailable();
            throw !_shutdown.IsCancellationRequested && (deadline.IsCancellationRequested || error is TimeoutException)
                ? new TimeoutException("Registry readiness or renewal timed out.") : Denied();
        }
    }

    /// <inheritdoc/>
    public async ValueTask DisposeAsync()
    {
        await _shutdown.CancelAsync().ConfigureAwait(false);
        await _gate.WaitAsync().ConfigureAwait(false);
        try
        {
            if (_disposed) return;
            _disposed = true;
            ClearSession();
            _secret = string.Empty;
            _client.Dispose();
            using var deadline = new CancellationTokenSource(TimeSpan.FromSeconds(30));
            try { await _endSession(deadline.Token).WaitAsync(deadline.Token).ConfigureAwait(false); }
            catch (Exception) { throw new InvalidOperationException(WorksRegistryCredentialFile.CleanupFailure); }
            finally { _file.Dispose(); }
        }
        finally { _gate.Release(); }
    }
}
