namespace Hexalith.Platform.Identity;

using System.Diagnostics;
using System.Security.Claims;
using System.Security.Cryptography;
using Microsoft.AspNetCore.Antiforgery;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.Features;
using Microsoft.AspNetCore.Routing;
using Microsoft.IdentityModel.Tokens;

/// <summary>One protected host and one pending browser handoff for a run-owned confidential server.</summary>
internal sealed class WorksRegistryBrowserLogin
{
    private const string Cookie = "__Host-WorksRegistryLogin";
    private readonly WorksRegistryServer _server;
    private readonly Func<ClaimsPrincipal, CancellationToken, Task<bool>> _operator;
    private readonly IAntiforgery _antiforgery;
    private sealed class Binding(string value)
    {
        internal string Value => value;
        internal CancellationToken Lifetime { get; set; }
    }

    private Binding? _pending;
    private string _loginPath = "/login";

    internal WorksRegistryBrowserLogin(WorksRegistryServer server, IAntiforgery antiforgery,
        Func<ClaimsPrincipal, CancellationToken, Task<bool>> authorizeOperator)
    {
        _server = server ?? throw WorksRegistryEnrollment.Denied();
        _antiforgery = antiforgery ?? throw WorksRegistryEnrollment.Denied();
        _operator = authorizeOperator ?? throw WorksRegistryEnrollment.Denied();
    }

    /// <summary>Only the approved HTTPS host maps these two endpoints. No gateway forwarding is exposed.</summary>
    internal void Map(IEndpointRouteBuilder endpoints, string loginPath)
    {
        string callback = _server.Callback.AbsolutePath;
        if (string.IsNullOrEmpty(loginPath) || !loginPath.StartsWith('/') || loginPath.Contains("//", StringComparison.Ordinal)
            || loginPath.TrimEnd('/').Equals(callback.TrimEnd('/'), StringComparison.OrdinalIgnoreCase)
            || loginPath.Any(c => !char.IsAsciiLetterOrDigit(c) && c is not ('/' or '-' or '_')))
            throw WorksRegistryEnrollment.Denied();

        _loginPath = loginPath;
        endpoints.MapPost(loginPath, BeginAsync).RequireAuthorization();
        // The authority posts across origins. The one-use host cookie, state and PKCE bind this request.
        endpoints.MapPost(callback, CompleteAsync).AllowAnonymous();
    }

    internal async Task BeginAsync(HttpContext context)
    {
        long started = Stopwatch.GetTimestamp();
        Prepare(context.Response);
        if (!ValidOrigin(context.Request, _loginPath) || context.User.Identity?.IsAuthenticated != true
            || context.Request.Headers.Origin.ToString() != _server.Callback.GetLeftPart(UriPartial.Authority)) return;
        try
        {
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(context.RequestAborted);
            timeout.CancelAfter(TimeSpan.FromSeconds(30));
            await _antiforgery.ValidateRequestAsync(context).WaitAsync(timeout.Token).ConfigureAwait(false);
            if (!await _operator(context.User, timeout.Token).WaitAsync(timeout.Token).ConfigureAwait(false)) return;

            var binding = new Binding(Base64UrlEncoder.Encode(RandomNumberGenerator.GetBytes(32)));
            if (Interlocked.CompareExchange(ref _pending, binding, null) is not null) return;
            try
            {
                Uri challenge = await _server.BeginAsync(timeout.Token, lifetime =>
                {
                    binding.Lifetime = lifetime;
                    lifetime.Register(() => Interlocked.CompareExchange(ref _pending, null, binding));
                }, started).ConfigureAwait(false);
                binding.Lifetime.ThrowIfCancellationRequested();
                context.Response.Cookies.Append(Cookie, binding.Value, Options());
                context.Response.Redirect(challenge.AbsoluteUri);
            }
            catch
            {
                Interlocked.CompareExchange(ref _pending, null, binding);
                throw;
            }
        }
        catch (Exception) { context.Response.StatusCode = StatusCodes.Status403Forbidden; }
    }

    internal async Task CompleteAsync(HttpContext context)
    {
        Prepare(context.Response);
        HttpRequest request = context.Request;
        if (!ValidOrigin(request, _server.Callback.AbsolutePath)
            || request.ContentLength is not (> 0 and <= 8192)
            || !string.Equals(request.ContentType, "application/x-www-form-urlencoded", StringComparison.OrdinalIgnoreCase))
            return;

        var pending = Volatile.Read(ref _pending);
        if (pending is null || request.Headers.Cookie.ToString().Split(';').Count(
                item => item.TrimStart().StartsWith(Cookie + "=", StringComparison.OrdinalIgnoreCase)) != 1
            || request.Cookies[Cookie] != pending.Value
            || Interlocked.CompareExchange(ref _pending, null, pending) != pending) return;

        context.Response.Cookies.Delete(Cookie, Options());
        try
        {
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(context.RequestAborted, pending.Lifetime);
            IFormCollection form = await request.ReadFormAsync(timeout.Token).WaitAsync(timeout.Token).ConfigureAwait(false);
            if (form.Any(pair => pair.Key is not ("iss" or "state" or "code" or "session_state")
                || pair.Value.Count != 1 || string.IsNullOrWhiteSpace(pair.Value[0]))
                || !form.ContainsKey("iss") || !form.ContainsKey("state") || !form.ContainsKey("code")) return;
            await _server.CompleteAsync(form["iss"].ToString(), form["state"].ToString(),
                form["code"].ToString(), timeout.Token).ConfigureAwait(false);
            context.Response.StatusCode = StatusCodes.Status204NoContent;
        }
        catch (Exception) { context.Response.StatusCode = StatusCodes.Status403Forbidden; }
    }

    private bool ValidOrigin(HttpRequest request, string path) =>
        HttpMethods.IsPost(request.Method) && WorksRegistryPeerTransport.Direct(request, _server.Callback)
        && request.Path.Value == path && !request.QueryString.HasValue
        && (request.HttpContext.Features.Get<IHttpRequestFeature>()?.RawTarget is not { Length: > 0 } raw || raw == path);

    private static CookieOptions Options() => new()
    {
        Path = "/", HttpOnly = true, Secure = true, SameSite = SameSiteMode.None,
        MaxAge = TimeSpan.FromSeconds(30), IsEssential = true,
    };

    private static void Prepare(HttpResponse response)
    {
        response.StatusCode = StatusCodes.Status403Forbidden;
        response.Headers.CacheControl = "no-store";
        response.Headers["Referrer-Policy"] = "no-referrer";
    }
}
