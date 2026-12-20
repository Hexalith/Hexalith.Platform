namespace Hexalith.Platform.Identity.Tests;

using System.Security.Claims;
using System.Text;
using Microsoft.AspNetCore.Antiforgery;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Routing;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.IdentityModel.Tokens;
using Microsoft.AspNetCore.WebUtilities;
using NSubstitute;
using NSubstitute.ExceptionExtensions;
using Shouldly;

public sealed partial class WorksRegistryServerTests
{
    private IWorksRegistryAuthority Authority()
    {
        var owner = Substitute.For<IWorksRegistryAuthority>();
        var id = Guid.NewGuid();
        var realm = Guid.NewGuid();
        owner.EnrollmentId.Returns(id);
        owner.RealmInstance.Returns(realm);
        owner.Subject.Returns("human");
        owner.Tenant.Returns(Tenant);
        owner.Issuer.Returns(Issuer);
        owner.RedirectUri.Returns(Redirect);
        owner.GatewayOrigin.Returns(new Uri("https://gateway.invalid/"));
        owner.ExpiresAt.Returns(DateTimeOffset.UtcNow.AddMinutes(10));
        owner.MaximumAccessLifetime.Returns(TimeSpan.FromMinutes(3));
        owner.VerificationKey.Returns(new RsaSecurityKey(_key.ExportParameters(false)));
        owner.Streams.Returns(new[] { ("work", "root"), ("work-tree", "registry") });
        owner.IsCurrentAsync(id, realm, Arg.Any<string?>(), Arg.Any<CancellationToken>())
            .Returns(call => Task.FromResult(_current && (call.ArgAt<string?>(2) is not string value || value != _revoked)));
        return owner;
    }

    [Theory]
    [InlineData("ready")]
    [InlineData("production")]
    [InlineData("admission")]
    [InlineData("profile")]
    [InlineData("folders")]
    [InlineData("tenant")]
    [InlineData("unknown")]
    [InlineData("ambiguous")]
    [InlineData("disabled")]
    [InlineData("redirect")]
    [InlineData("gateway")]
    [InlineData("file")]
    [InlineData("unprotected")]
    [InlineData("synthetic")]
    [InlineData("identity")]
    [InlineData("revoked")]
    [InlineData("cleanup")]
    public async Task HostMapsOnlyApprovedRoutesAndRequiresConfirmedCleanup(string scenario)
    {
        if (!OperatingSystem.IsLinux()) return;
        var builder = WebApplication.CreateSlimBuilder(new WebApplicationOptions
        {
            EnvironmentName = scenario == "production" ? "Production" : "Development",
        });
        builder.Services.AddSingleton(Substitute.For<IAntiforgery>());
        builder.Services.AddAuthorization();
        builder.Configuration["Platform:Works:RegistryAdmission"] = (scenario != "admission").ToString();
        builder.Configuration["Platform:Works:SyntheticTenantId"] = scenario == "tenant" ? "other" : Tenant;
        if (scenario == "profile") builder.Configuration["Platform:Works:ProductionProfile"] = "production";
        if (scenario == "unknown") builder.Configuration["Platform:Works:RegistryUi:Extra"] = "unexpected";
        if (scenario == "folders") builder.Configuration["Platform:FoldersProbe:Enabled"] = "true";
        builder.Configuration["Platform:Works:RegistryUi:Enabled"] = (scenario != "disabled").ToString();
        builder.Configuration["Platform:Works:RegistryUi:RedirectUri"] = scenario == "redirect" ? Redirect + "2" : Redirect;
        builder.Configuration["Platform:Works:SyntheticIdentity"] = (scenario == "synthetic").ToString();
        builder.Configuration["Platform:Identity:Enabled"] = (scenario == "identity").ToString();
        await using var host = builder.Build();
        IWorksRegistryAuthority authority = scenario is "gateway" or "unprotected" ? Authority() : Confidential(SelectedStart());
        if (scenario == "gateway") authority.GatewayOrigin.Returns(new Uri("https://gateway.invalid/other"));
        _current = scenario != "revoked";
        var ended = new List<(Guid, Guid)>();
        Task<bool> EndRealm(Guid decision, Guid instance, CancellationToken token)
        {
            token.ThrowIfCancellationRequested();
            ended.Add((decision, instance));
            return Task.FromResult(scenario != "cleanup");
        }
        Task<WorksRegistryServer> Bind() => WorksRegistryServer.BindAsync(host, scenario == "ambiguous" ? "/CALLBACK/" : "/login", authority,
            "inert-one", scenario == "file" ? "relative" : PathName,
            [Directory.CreateDirectory(Path.Combine(_root, "source")).FullName],
            Directory.CreateDirectory(Path.Combine(_root, "evidence")).FullName,
            (_, _) => Task.FromResult(false), EndRealm, Token);
        var routes = (IEndpointRouteBuilder)host;
        if (scenario is "ready" or "cleanup")
        {
            var server = await Bind();
            var endpoints = routes.DataSources.SelectMany(s => s.Endpoints).OfType<RouteEndpoint>().ToArray();
            endpoints.Select(e => e.RoutePattern.RawText).Order().ShouldBe(new[] { "/callback", "/login" });
            foreach (var endpoint in endpoints)
                endpoint.Metadata.GetMetadata<HttpMethodMetadata>().ShouldNotBeNull().HttpMethods.ShouldBe(new[] { "POST" });
            if (scenario == "cleanup")
            {
                var error = await Should.ThrowAsync<InvalidOperationException>(() => server.DisposeAsync().AsTask());
                error.Message.ShouldBe(WorksRegistryCredentialFile.CleanupFailure);
            }
            else await server.DisposeAsync();
        }
        else
        {
            await RefusesAsync(Bind);
            routes.DataSources.ShouldBeEmpty();
        }
        if (scenario is "ready" or "cleanup" or "revoked" or "ambiguous" or "file")
            ended.Single().ShouldBe((authority.EnrollmentId, authority.RealmInstance));
        else ended.ShouldBeEmpty();
        File.Exists(PathName).ShouldBeFalse();
    }

    private static DefaultHttpContext BrowserPost(string path, string? cookie = null, string? form = null)
    {
        var http = new DefaultHttpContext { RequestAborted = Token };
        http.Features.Set(Substitute.For<Microsoft.AspNetCore.Http.Features.ITlsConnectionFeature>());
        if (path == "/login") http.Request.Headers.Origin = new Uri(Redirect).GetLeftPart(UriPartial.Authority);
        http.Request.Scheme = "https";
        http.Request.Method = "POST";
        http.Request.Host = new HostString(new Uri(Redirect).Authority);
        http.Request.Path = path;
        if (cookie is not null) http.Request.Headers.Cookie = cookie;
        if (form is not null)
        {
            byte[] data = Encoding.UTF8.GetBytes(form);
            http.Request.ContentType = "application/x-www-form-urlencoded";
            http.Request.ContentLength = data.Length;
            http.Request.Body = new MemoryStream(data);
        }
        http.Response.Body = new MemoryStream();
        return http;
    }

    private async Task<(string Cookie, string Form)> StartBrowserLoginAsync(WorksRegistryBrowserLogin login)
    {
        var begin = BrowserPost("/login");
        begin.User = new ClaimsPrincipal(new ClaimsIdentity("operator"));
        await login.BeginAsync(begin);
        begin.Response.StatusCode.ShouldBe(302);
        begin.Response.Headers.CacheControl.ToString().ShouldBe("no-store");
        var cookie = begin.Response.Headers.SetCookie.ToString();
        cookie.ShouldStartWith("__Host-WorksRegistryLogin=");
        cookie.ShouldContain("secure", Case.Insensitive);
        cookie.ShouldContain("httponly", Case.Insensitive);
        cookie.ShouldContain("samesite=none", Case.Insensitive);
        var query = QueryHelpers.ParseQuery(new Uri(begin.Response.Headers.Location.ToString()).Query);
        query["response_mode"].ToString().ShouldBe("form_post");
        _challenge = query["code_challenge"].ToString();
        return (cookie.Split(';')[0], $"iss={Uri.EscapeDataString(Issuer)}&state={query["state"]}&code=inert");
    }

    [Fact]
    public async Task CallbackBodyCannotExtendTheLoginWindow()
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var server = Open(RespondAsync, TimeSpan.FromMilliseconds(500));
        var login = new WorksRegistryBrowserLogin(server, Substitute.For<IAntiforgery>(), (_, _) => Task.FromResult(true));
        var (cookie, form) = await StartBrowserLoginAsync(login);
        var http = BrowserPost("/callback", cookie, form);
        var delayed = new System.IO.Pipelines.Pipe();
        http.Request.Body = delayed.Reader.AsStream();
        try { await login.CompleteAsync(http).WaitAsync(TimeSpan.FromSeconds(3), Token); }
        finally { await delayed.Writer.CompleteAsync(); }
        http.Response.StatusCode.ShouldBe(403);
        File.Exists(PathName).ShouldBeFalse();
    }

    [Fact]
    public async Task BrowserBindingIsOneUseAndFreshAcrossStarts()
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var server = Open(RespondAsync);
        var login = new WorksRegistryBrowserLogin(server, Substitute.For<IAntiforgery>(), (_, _) => Task.FromResult(true));
        string? previous = null;
        for (int start = 1; start <= 2; start++)
        {
            var ready = server.WaitForLoginAsync(Token);
            var (cookie, form) = await StartBrowserLoginAsync(login);
            ready.IsCompleted.ShouldBeFalse();
            var unbound = BrowserPost("/callback", previous, form);
            await login.CompleteAsync(unbound);
            unbound.Response.StatusCode.ShouldBe(403);
            var valid = BrowserPost("/callback", cookie, form);
            await login.CompleteAsync(valid);
            valid.Response.StatusCode.ShouldBe(204);
            await ready;
            valid.Response.Body.Length.ShouldBe(0);
            valid.Response.Headers.Location.Count.ShouldBe(0);
            valid.Response.Headers.CacheControl.ToString().ShouldBe("no-store");
            var replay = BrowserPost("/callback", cookie, form);
            await login.CompleteAsync(replay);
            replay.Response.StatusCode.ShouldBe(403);
            await server.RenewAsync(Token);
            (await server.StatusAsync("accepted", Token)).ShouldBe("Completed");
            previous = cookie;
            if (start == 1)
            {
                _expectedSecret = "inert-two";
                await server.RestartAsync(Authority(), _expectedSecret, (_, _, _) => Task.FromResult(true), Token);
            }
        }
        _calls.ShouldBe(2);
    }

    [Fact]
    public async Task RestartRetiresAnAbandonedBrowserBinding()
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var server = Open(RespondAsync);
        var login = new WorksRegistryBrowserLogin(server, Substitute.For<IAntiforgery>(), (_, _) => Task.FromResult(true));
        var pending = server.WaitForLoginAsync(Token);
        var old = await StartBrowserLoginAsync(login);
        _expectedSecret = "inert-two";
        await server.RestartAsync(Authority(), _expectedSecret, (_, _, _) => Task.FromResult(true), Token);
        await RefusesAsync(() => pending);
        var next = await StartBrowserLoginAsync(login);
        var stale = BrowserPost("/callback", old.Cookie, old.Form);
        await login.CompleteAsync(stale);
        stale.Response.StatusCode.ShouldBe(403);
        var current = BrowserPost("/callback", next.Cookie, next.Form);
        await login.CompleteAsync(current);
        current.Response.StatusCode.ShouldBe(204);
        await server.WaitForLoginAsync(Token);
    }

    [Theory]
    [InlineData("issuer-decision-expired")]
    [InlineData("redirect")]
    [InlineData("gateway")]
    public async Task ChangedOrExpiredDecisionStopsThePriorSession(string change)
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var server = Open(RespondAsync);
        await LoginAsync(server);
        var next = Authority();
        if (change == "redirect") next.RedirectUri.Returns(Redirect + "2");
        if (change == "gateway") next.GatewayOrigin.Returns(new Uri("https://other.invalid/"));
        if (change == "issuer-decision-expired") next.ExpiresAt.Returns(DateTimeOffset.UtcNow);
        await RefusesAsync(() => server.RestartAsync(next, "inert-two", (_, _, _) => Task.FromResult(true), Token));
        await RefusesAsync(() => server.StatusAsync("accepted", Token));
        _calls.ShouldBe(0);
    }

    [Theory]
    [InlineData("anonymous")]
    [InlineData("operator")]
    [InlineData("antiforgery")]
    [InlineData("origin")]
    [InlineData("plaintext")]
    [InlineData("path")]
    [InlineData("encoded")]
    [InlineData("Forwarded")]
    [InlineData("X-Forwarded-Proto")]
    [InlineData("X-Forwarded-Client-Cert")]
    [InlineData("X-Client-Cert")]
    [InlineData("X-Original-Proto")]
    [InlineData("X-SSL-CERT")]
    [InlineData("Via")]
    public async Task InitiationRequiresAnApprovedOperatorAndProtectedPost(string reason)
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var server = Open(RespondAsync);
        var protection = Substitute.For<IAntiforgery>();
        if (reason == "antiforgery")
            protection.ValidateRequestAsync(Arg.Any<HttpContext>()).ThrowsAsync(new AntiforgeryValidationException("inert"));
        var login = new WorksRegistryBrowserLogin(server, protection, (_, _) => Task.FromResult(reason != "operator"));
        var http = BrowserPost("/login");
        if (reason == "path") http.Request.Path = "/LOGIN/";
        if (reason == "encoded")
            http.Features.Get<Microsoft.AspNetCore.Http.Features.IHttpRequestFeature>()!.RawTarget = "/%6cogin";
        if (reason.StartsWith("X-", StringComparison.Ordinal) || reason is "Forwarded" or "Via")
            http.Request.Headers[reason] = "inert";
        if (reason == "origin") http.Request.Headers.Origin = "https://other.invalid";
        if (reason == "plaintext") http.Features.Set<Microsoft.AspNetCore.Http.Features.ITlsConnectionFeature>(null);
        if (reason != "anonymous") http.User = new ClaimsPrincipal(new ClaimsIdentity("operator"));
        await login.BeginAsync(http);
        http.Response.StatusCode.ShouldBe(403);
        http.Response.Headers.SetCookie.Count.ShouldBe(0);
        http.Response.Headers.Location.Count.ShouldBe(0);
        File.Exists(PathName).ShouldBeFalse();
    }

    [Theory]
    [InlineData("host")]
    [InlineData("http")]
    [InlineData("path")]
    [InlineData("encoded-path")]
    [InlineData("forwarding")]
    [InlineData("query")]
    [InlineData("state")]
    [InlineData("issuer")]
    [InlineData("duplicate")]
    [InlineData("error")]
    [InlineData("oversize")]
    public async Task InvalidFormPostIsRefusedWithoutExchangeOrDisclosure(string reason)
    {
        if (!OperatingSystem.IsLinux()) return;
        int exchanges = 0;
        await using var server = Open(request => { exchanges++; return RespondAsync(request); });
        var login = new WorksRegistryBrowserLogin(server, Substitute.For<IAntiforgery>(), (_, _) => Task.FromResult(true));
        var (cookie, form) = await StartBrowserLoginAsync(login);
        form = reason switch
        {
            "state" => form.Replace("state=", "state=stale", StringComparison.Ordinal),
            "issuer" => form.Replace("iss=", "iss=stale", StringComparison.Ordinal),
            "duplicate" => form + "&code=second",
            "error" => form + "&error=denied",
            "oversize" => form + new string('x', 8192),
            _ => form,
        };
        var http = BrowserPost("/callback", cookie, form);
        if (reason == "host") http.Request.Host = new HostString("another.invalid");
        if (reason == "http") http.Request.Scheme = "http";
        if (reason == "path") http.Request.Path = "/another";
        if (reason == "forwarding") http.Request.Headers["X-Forwarded-Proto"] = "https";
        if (reason == "encoded-path")
            http.Features.Get<Microsoft.AspNetCore.Http.Features.IHttpRequestFeature>()!.RawTarget = "/%63allback";
        if (reason == "query") http.Request.QueryString = new QueryString("?code=inert");
        await login.CompleteAsync(http);
        http.Response.StatusCode.ShouldBe(403);
        http.Response.Body.Length.ShouldBe(0);
        http.Response.Headers.Location.Count.ShouldBe(0);
        exchanges.ShouldBe(0);
        File.Exists(PathName).ShouldBeFalse();
    }
}
