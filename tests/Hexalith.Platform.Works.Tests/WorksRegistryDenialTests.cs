#if HEXALITH_WORKS_REGISTRY
namespace Hexalith.Platform.Works.Tests;

using System.Security.Claims;
using System.Text.Json;

using Hexalith.EventStore.Contracts.Authorization;
using Hexalith.EventStore.ErrorHandling;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Shouldly;

public sealed class WorksRegistryDenialTests
{
    [Theory]
    [InlineData("surface")]
    [InlineData("unavailable")]
    [InlineData("tenant")]
    [InlineData("domain")]
    [InlineData("command")]
    [InlineData("reason")]
    [InlineData("anonymous")]
    [InlineData("service")]
    [InlineData("path")]
    [InlineData("method")]
    public async Task MapsOnlyTheAuthenticatedInternalSpawnRefusal(string scenario)
    {
        const string tenant = "sdk415-tree-example";
        var config = new ConfigurationBuilder().AddInMemoryCollection(new Dictionary<string, string?>
        {
            ["Platform:Works:SyntheticTenantId"] = tenant,
        }).Build();
        var handler = new WorksRegistryDenialHandler(config, NullLogger<WorksRegistryDenialHandler>.Instance);
        var context = new DefaultHttpContext();
        context.Request.Method = scenario == "method" ? "GET" : "POST";
        context.Request.Path = scenario == "path" ? "/api/v1/queries" : "/api/v1/commands";
        context.User = new ClaimsPrincipal(new ClaimsIdentity(
            [new Claim(RouteCatalogSurfacePolicy.ClaimType, scenario == "service" ? "service" : "ui")],
            scenario == "anonymous" ? null : "Bearer"));
        using var buffer = new MemoryStream();
        context.Response.Body = buffer;
        var error = new CommandAuthorizationException(scenario == "tenant" ? "other" : tenant,
            scenario == "domain" ? "other" : "work", scenario == "command" ? "CreateWorkItem" : "SpawnChild",
            scenario == "reason" ? "Not permitted." : "The authenticated surface cannot invoke this operation.",
            scenario == "unavailable" ? AuthorizationFailureReason.AuthorizationServiceUnavailable
                : AuthorizationFailureReason.InsufficientPermission);
        bool handled = await handler.TryHandleAsync(context, error, TestContext.Current.CancellationToken);
        handled.ShouldBe(scenario == "surface");
        if (!handled)
        {
            buffer.Length.ShouldBe(0);
            context.Response.StatusCode.ShouldBe(200);
            return;
        }
        context.Response.StatusCode.ShouldBe(403);
        context.Response.ContentType.ShouldStartWith("application/problem+json");
        using var body = JsonDocument.Parse(buffer.ToArray());
        body.RootElement.GetProperty("code").GetString().ShouldBe("authorization_denied");
        body.RootElement.GetProperty("details").GetProperty("boundary").GetString().ShouldBe("gateway");
        body.RootElement.GetRawText().ShouldNotContain(tenant);
    }
}
#endif
