namespace Hexalith.Platform.Identity;

using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Hexalith.EventStore.Contracts.Commands;
using Hexalith.EventStore.Contracts.Identity;
using Hexalith.EventStore.Contracts.Streams;
using Microsoft.IdentityModel.Tokens;
using static WorksRegistryEnrollment;

/// <summary>
/// One confidential server session per approved login and realm start. The host binds the callback to
/// this session and supplies the trusted run endpoints. No caller-supplied transport, URL or headers.
/// </summary>
internal sealed class WorksRegistryServer : IAsyncDisposable
{
    private WorksRegistryEnrollment _approval;
    private readonly WorksRegistryCredentialFile _file;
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
    private readonly CancellationTokenSource _shutdown = new();
    private readonly TimeSpan _timeout;
    private CancellationTokenSource? _login;
    private bool _started;
    private bool _disposed;

    internal WorksRegistryServer(WorksRegistryEnrollment approval, string secret, string redirect, Uri gateway,
        string path, IReadOnlyCollection<string> sources, string evidence, Func<CancellationToken, Task> endSession,
        HttpMessageHandler? testTransport = null, TimeSpan? timeout = null)
    {
        if (string.IsNullOrWhiteSpace(secret) || !gateway.IsAbsoluteUri || gateway.Scheme != Uri.UriSchemeHttps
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

    private string Protocol => _approval.Issuer + "/protocol/openid-connect/";

    internal Task<Uri> BeginAsync(CancellationToken cancellation) => GuardAsync(async token =>
    {
        if (_started) throw Denied();
        _started = true;
        _login = new CancellationTokenSource(_timeout);
        await _approval.RequireCurrentAsync(null, token).ConfigureAwait(false);
        _state = Base64UrlEncoder.Encode(RandomNumberGenerator.GetBytes(32));
        _verifier = Base64UrlEncoder.Encode(RandomNumberGenerator.GetBytes(32));
        string challenge = Base64UrlEncoder.Encode(SHA256.HashData(Encoding.ASCII.GetBytes(_verifier)));
        return new Uri(Protocol + "auth?response_type=code&prompt=login&client_id=" + Client
            + "&redirect_uri=" + Uri.EscapeDataString(_redirect) + "&state=" + _state
            + "&code_challenge_method=S256&code_challenge=" + challenge);
    }, cancellation);

    // Keep ownership of the published inode. A previous refresh cannot cross this boundary.
    internal Task RestartAsync(WorksRegistryEnrollment next, string secret, Func<CancellationToken, Task> endSession,
        CancellationToken cancellation) => GuardAsync(async token =>
    {
        if (!_started || next.Realm == _approval.Realm || next.Subject != _approval.Subject || next.Tenant != _approval.Tenant
            || string.IsNullOrWhiteSpace(secret) || secret == _secret || endSession is null) throw Denied();
        ClearSession();
        await _endSession(token).WaitAsync(token).ConfigureAwait(false);
        _approval = next;
        _secret = secret;
        _endSession = endSession;
        _started = false;
        return true;
    }, cancellation);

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
            return await ExchangeAsync(new()
            {
                ["grant_type"] = "authorization_code", ["code"] = code,
                ["code_verifier"] = verifier, ["redirect_uri"] = _redirect,
            }, handoff.Token).ConfigureAwait(false);
        }, cancellation);

    internal Task RenewAsync(CancellationToken cancellation) => GuardAsync(async token =>
    {
        string refresh = _refresh ?? throw Denied();
        string active = _active ?? throw Denied();
        _refresh = null;
        _active = null;
        _file.Verify();
        await _approval.RequireCurrentAsync(active, token).ConfigureAwait(false);
        return await ExchangeAsync(new() { ["grant_type"] = "refresh_token", ["refresh_token"] = refresh }, token)
            .ConfigureAwait(false);
    }, cancellation);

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

        string id = await _approval.ValidateAsync(access, token).ConfigureAwait(false);
        if (!_issued.Add(id)) throw Denied();
        byte[] bytes = Encoding.ASCII.GetBytes(access);
        try
        {
            await _file.PublishAsync(bytes, ct => _approval.ValidateAsync(access, ct), token).ConfigureAwait(false);
            _active = id;
            _refresh = refresh;
            return true;
        }
        finally { CryptographicOperations.ZeroMemory(bytes); }
    }

    internal Task<string> SubmitAsync(SubmitCommandRequest command, CancellationToken cancellation) =>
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

    internal Task<string> StatusAsync(string messageId, CancellationToken cancellation) => GuardAsync(async token =>
    {
        if (!MessageIdGrammar.IsValid(messageId, 1)) throw Denied();
        using var request = new HttpRequestMessage(HttpMethod.Get, new Uri(_gateway, "api/v1/commands/status/" + messageId));
        request.Headers.Add("X-Hexalith-Tenant", _approval.Tenant);
        var status = await SendAsync<Hexalith.EventStore.Models.CommandStatusResponse>(request, HttpStatusCode.OK, token)
            .ConfigureAwait(false);
        return status.MessageId == messageId && status.TenantId == _approval.Tenant ? status.Status : throw Denied();
    }, cancellation);

    internal Task<StreamReadPage> ReadAsync(string domain, string aggregate, long cursor, CancellationToken cancellation) =>
        GuardAsync(async token =>
        {
            if (string.IsNullOrWhiteSpace(aggregate) || cursor < 0) throw Denied();
            using var request = new HttpRequestMessage(HttpMethod.Post, new Uri(_gateway, "api/v1/streams/read"))
                { Content = JsonContent.Create(new StreamReadRequest(_approval.Tenant, domain, aggregate, cursor)) };
            var page = await SendAsync<StreamReadPage>(request, HttpStatusCode.OK, token).ConfigureAwait(false);
            return page.Tenant == _approval.Tenant && page.Domain == domain && page.AggregateId == aggregate
                ? page : throw Denied();
        }, cancellation);

    private async Task<T> SendAsync<T>(HttpRequestMessage request, HttpStatusCode expected, CancellationToken token)
    {
        if (_active is null) throw Denied();
        string value = _file.ReadAccess();
        if (await _approval.ValidateAsync(value, token).ConfigureAwait(false) != _active) throw Denied();
        _file.Verify();
        request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", value);
        try
        {
            using var response = await _client.SendAsync(request, token).ConfigureAwait(false);
            if (response.StatusCode != expected) throw Denied();
            return await response.Content.ReadFromJsonAsync<T>(token).ConfigureAwait(false) ?? throw Denied();
        }
        finally { request.Headers.Authorization = null; }
    }

    private void ClearSession()
    {
        _login?.Dispose();
        _login = null;
        _state = _verifier = _active = _refresh = null;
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
                if (_disposed) throw Denied();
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
            if (_file.CleanupFailed) throw new InvalidOperationException(WorksRegistryCredentialFile.CleanupFailure);
            cancellation.ThrowIfCancellationRequested();
            throw !_shutdown.IsCancellationRequested && (deadline.IsCancellationRequested || error is TimeoutException)
                ? new TimeoutException("Registry readiness or renewal timed out.") : Denied();
        }
    }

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
