namespace Hexalith.Platform.WorksRegistryHost;

using System.Net;
using System.Security.Claims;
using System.Text.Encodings.Web;
using Hexalith.Platform.Identity;
using Microsoft.AspNetCore.Antiforgery;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.AspNetCore.Http.Features;
using Microsoft.Extensions.Options;
using static Hexalith.Platform.Identity.WorksRegistryEnrollment;

/// <summary>One dedicated Development application. Listener activation belongs to the protected run.</summary>
internal sealed class Program : IAsyncDisposable
{
    private const string Scheme = "RegistryOperator";
    private readonly WorksRegistryPeerTransport _peers;
    internal WebApplication Browser { get; }
    internal WorksRegistryServer Server { get; }

    private Program(WebApplication browser, WorksRegistryServer server, WorksRegistryPeerTransport peers)
    {
        Browser = browser;
        Server = server;
        _peers = peers;
    }

    // Preparation only. No listener or browser launch. The integration owns independent
    // operator provisioning, the approved custody roots and the two-start lifecycle.
    internal static int Main()
    {
        Console.Error.WriteLine("Registry activation unavailable.");
        return 1;
    }

    internal static async Task<Program> ComposeAsync(WebApplicationBuilder builder, WorksRegistryPeerTransport peers,
        string path, IReadOnlyCollection<string> sources, string evidence, CancellationToken cancellation,
        HttpMessageHandler? testTransport = null)
    {
        if (!builder.Environment.IsDevelopment()
            || !builder.Configuration.GetValue<bool>("Platform:Works:RegistryAdmission")
            || !builder.Configuration.GetValue<bool>("Platform:Works:RegistryUi:Enabled")) throw Denied();

        builder.Logging.ClearProviders();
        builder.WebHost.ConfigureKestrel(options =>
        {
            options.AddServerHeader = false;
            options.Limits.MaxRequestBodySize = 8192;
            options.ConfigureHttpsDefaults(https =>
            {
                https.ClientCertificateMode = Microsoft.AspNetCore.Server.Kestrel.Https.ClientCertificateMode.AllowCertificate;
                https.ClientCertificateValidation = (certificate, _, _) => peers.Operator(certificate);
            });
        });
        builder.Services.AddDataProtection().UseEphemeralDataProtectionProvider();
        builder.Services.AddSingleton(peers);
        builder.Services.AddAuthentication(Scheme).AddScheme<AuthenticationSchemeOptions, OperatorHandler>(Scheme, _ => { });
        builder.Services.AddAuthorization();
        builder.Services.AddAntiforgery(options =>
        {
            options.Cookie.Name = "__Host-WorksRegistryAntiforgery";
            options.Cookie.SecurePolicy = CookieSecurePolicy.Always;
            options.Cookie.Path = "/";
            options.Cookie.HttpOnly = true;
            options.Cookie.SameSite = SameSiteMode.Strict;
            options.HeaderName = null;
        });
        var browser = builder.Build();
        WorksRegistryServer? server = null;
        WorksRegistryPeerTransport.ServerBinding? binding = null;
        try
        {
            using var bound = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
            bound.CancelAfter(TimeSpan.FromSeconds(30));
            binding = await peers.ServerAsync(browser.Configuration, null, bound.Token);
            var (authority, secret, cleanup) = binding;
            var callback = new Uri(authority.RedirectUri);
            browser.Use(async (http, next) =>
            {
                http.Response.Headers.CacheControl = "no-store";
                http.Response.Headers["Referrer-Policy"] = "no-referrer";
                var request = http.Request;
                if (!WorksRegistryPeerTransport.Direct(request, callback) || request.QueryString.HasValue
                    || request.Path.Value != "/login" && request.Path.Value != callback.AbsolutePath
                    || http.Features.Get<IHttpRequestFeature>()?.RawTarget is { Length: > 0 } raw && raw != request.Path.Value)
                {
                    http.Response.StatusCode = 403;
                    return;
                }
                await next(http);
            });
            browser.UseRouting();
            browser.UseAuthentication();
            browser.UseAuthorization();
            server = await WorksRegistryServer.BindAsync(browser, "/login", authority, secret, path, sources, evidence,
                (principal, _) => Task.FromResult(principal.Identity?.AuthenticationType == Scheme && principal.IsInRole("operator")),
                cleanup.RevokeAndVerifyAsync, bound.Token, testTransport, peers.TrackAsync);
            browser.MapGet("/login", (HttpContext http, IAntiforgery antiforgery) =>
            {
                var tokens = antiforgery.GetAndStoreTokens(http);
                http.Response.Headers["Referrer-Policy"] = "same-origin";
                http.Response.Headers.ContentSecurityPolicy = "default-src 'none'; form-action 'self' "
                    + authority.Issuer + "/protocol/openid-connect/auth; frame-ancestors 'none'";
                return Results.Content("<form method=\"post\" action=\"/login\"><input type=\"hidden\" name=\""
                    + HtmlEncoder.Default.Encode(tokens.FormFieldName) + "\" value=\""
                    + HtmlEncoder.Default.Encode(tokens.RequestToken ?? throw Denied())
                    + "\"><button>Sign in</button></form>", "text/html");
            }).RequireAuthorization();
            return new(browser, server, peers);
        }
        catch
        {
            try
            {
                if (server is not null) await server.DisposeAsync();
                else if (binding is not null)
                    await WorksRegistryPeerTransport.WithdrawAsync(binding.Authority, binding.Cleanup);
            }
            finally { await browser.DisposeAsync(); }
            throw;
        }
    }

    internal Task RestartAsync(CancellationToken cancellation) => Server.RestartAsync(_peers, Browser.Configuration, cancellation);

    internal Task ServeGatewayAsync(Stream stream, IPEndPoint local, IPEndPoint remote, CancellationToken cancellation) =>
        _peers.ServeGatewayAsync(stream, local, remote, Server, cancellation);

    public async ValueTask DisposeAsync()
    {
        try { await Server.DisposeAsync(); }
        finally { await Browser.DisposeAsync(); }
    }

    private sealed class OperatorHandler(IOptionsMonitor<AuthenticationSchemeOptions> options, ILoggerFactory logger,
        UrlEncoder encoder, WorksRegistryPeerTransport peers) : AuthenticationHandler<AuthenticationSchemeOptions>(options, logger, encoder)
    {
        protected override Task<AuthenticateResult> HandleAuthenticateAsync()
        {
            if (!peers.Operator(Context.Connection.ClientCertificate))
                return Task.FromResult(AuthenticateResult.NoResult());
            var identity = new ClaimsIdentity([new Claim(ClaimTypes.NameIdentifier, "operator"),
                new Claim(ClaimTypes.Role, "operator")], Program.Scheme);
            return Task.FromResult(AuthenticateResult.Success(
                new AuthenticationTicket(new ClaimsPrincipal(identity), Program.Scheme)));
        }

        protected override Task HandleChallengeAsync(AuthenticationProperties properties)
        {
            Response.StatusCode = StatusCodes.Status403Forbidden;
            return Task.CompletedTask;
        }
    }
}
