extern alias platformseed;
extern alias buildsseed;

#if HEXALITH_PLATFORM_EXTENSION_SDK
// Let the real gateway register its Folders handler without requiring a released Folders extension.
[assembly: Hexalith.EventStore.DomainService.EventStoreExtension("folders", 1)]
#endif

namespace Hexalith.Platform.Composition.Tests;

using System.Net;
using System.Text.Json;
using System.Net.Http.Headers;
using System.Security.Claims;
using System.Text;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Microsoft.IdentityModel.JsonWebTokens;
using Microsoft.IdentityModel.Tokens;
using Dapr;
using Hexalith.EventStore.Extensions;
using Hexalith.EventStore.Indexes;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http.Metadata;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.Routing;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Shouldly;

[Collection("Platform file entry")]
public sealed class GatewaySeedSubscriptionTests
{
    private const string ProjectionCallbackPath = "/projections/changed";
    private const string ProjectionTopic = "*.*.projection-changed";

    private static bool ProjectionCallbackRetired =>
        Version.Parse(PlatformTestPins.CatalogVersion("EventStore").Split('-', '+')[0]).Major >= 7;

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public Task PlatformSeedHonorsConfiguredAndDeclarativeSubscriptionsAsync(bool declarative) => AssertSeedAsync<platformseed::Program>(declarative);

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public Task BuildsPackageSeedHonorsConfiguredAndDeclarativeSubscriptionsAsync(bool declarative) => AssertSeedAsync<buildsseed::Program>(declarative);

    [Fact]
    public async Task PlatformSeedEnforcesRequestBodyBoundaryWithKestrelAsync()
    {
        using var installation = new GatewaySeedProtectionInstallation();
        await using var seed = CreateFactory<platformseed::Program>(installation, true, "Production");
        await using var factory = seed.WithWebHostBuilder(builder => builder.ConfigureServices(services =>
            services.AddControllers().AddApplicationPart(typeof(GatewaySeedRequestBodyProbeController).Assembly)));
        factory.UseKestrel(0);
        using HttpClient client = factory.CreateClient();
        client.DefaultRequestHeaders.Add("dapr-api-token", "seed-channel-token");
        CancellationToken token = TestContext.Current.CancellationToken;
        const int limit = 1_048_576;
        using var acceptedByTransport = new StringContent("{}", Encoding.UTF8, "application/json");
        using var exactlyAtLimit = new StringContent("{" + new string(' ', limit - 2) + "}", Encoding.UTF8, "application/json");
        using var overLimit = new StringContent("{" + new string(' ', limit - 1) + "}", Encoding.UTF8, "application/json");
        using HttpResponseMessage small = await client.PostAsync(GatewaySeedRequestBodyProbeController.Path, acceptedByTransport, token);
        using HttpResponseMessage boundary = await client.PostAsync(GatewaySeedRequestBodyProbeController.Path, exactlyAtLimit, token);
        using HttpResponseMessage over = await client.PostAsync(GatewaySeedRequestBodyProbeController.Path, overLimit, token);
        small.StatusCode.ShouldBe(HttpStatusCode.BadRequest);
        boundary.StatusCode.ShouldBe(small.StatusCode);
        over.StatusCode.ShouldBe(HttpStatusCode.RequestEntityTooLarge);

        var actors = factory.Services.GetRequiredService<EndpointDataSource>().Endpoints
            .Where(endpoint => endpoint.Metadata.GetMetadata<EventStoreActorCallbackEndpointMetadata>() is not null)
            .ToArray();
        actors.ShouldNotBeEmpty();
        actors.ShouldAllBe(endpoint => endpoint.Metadata.GetMetadata<IRequestSizeLimitMetadata>()!.MaxRequestBodySize == 30_000_000);
    }

    [Fact]
    public async Task PlatformSeedStartsADevelopmentRunCompositionWithoutAProtectionInstallationAsync()
    {
        string directory = Path.Combine(Path.GetTempPath(), "gateway-seed-run-catalog-" + Guid.NewGuid().ToString("N"));
        string catalogPath = Path.Combine(directory, "run-catalog", "catalog.json");
        Directory.CreateDirectory(Path.GetDirectoryName(catalogPath)!);
        await File.WriteAllTextAsync(catalogPath, "{}", TestContext.Current.CancellationToken);
        // The entry point registers protection at CreateBuilder time, before deferred factory configuration runs.
        using var environment = new EnvironmentScope(new Dictionary<string, string?>
        {
            ["ASPNETCORE_ENVIRONMENT"] = "Development",
            ["EventStore__RouteCatalog__DevelopmentBootstrap__CatalogPath"] = catalogPath,
            ["EventStore__PayloadProtection__Enabled"] = null,
        });
        try
        {
            WebApplicationFactory<platformseed::Program> factory = CreateFactory<platformseed::Program>(null, false, "Development");
            await using var factoryLifetime = factory.ConfigureAwait(true);
            // Without the Development exemption the host refuses at startup with EXT-PROTECTION-1.
            using HttpClient client = factory.CreateClient();
            client.DefaultRequestHeaders.Add("dapr-api-token", "seed-channel-token");
            using HttpResponseMessage response = await client.GetAsync("/dapr/subscribe", TestContext.Current.CancellationToken).ConfigureAwait(true);
            response.StatusCode.ShouldBe(HttpStatusCode.OK);
        }
        finally
        {
            Directory.Delete(directory, recursive: true);
        }
    }

    internal static WebApplicationFactory<TEntryPoint> CreateFactory<TEntryPoint>(
        GatewaySeedProtectionInstallation? installation, bool declarative, string environment) where TEntryPoint : class =>
        new WebApplicationFactory<TEntryPoint>().WithWebHostBuilder(builder =>
        {
            bool production = environment == "Production";
            builder.UseEnvironment(environment);
            builder.ConfigureAppConfiguration((_, configuration) => configuration.AddInMemoryCollection(installation?.Configuration).AddInMemoryCollection(new Dictionary<string, string?>
            {
                ["APP_API_TOKEN"] = "seed-channel-token",
                ["Dapr:DeclarativeSubscriptions"] = declarative.ToString(),
                ["EventStore:ProjectionChanges:PubSubName"] = "configured-seed-events",
                ["EventStore:OpenApi:Enabled"] = "true",
                ["Authentication:JwtBearer:Issuer"] = production ? "https://seed-identity.invalid" : "hexalith-test",
                ["Authentication:JwtBearer:Audience"] = "hexalith-eventstore",
                ["Authentication:JwtBearer:Authority"] = production ? "https://seed-identity.invalid" : null,
                ["Authentication:JwtBearer:SigningKey"] = production ? null : "test-only-seed-subscription-signing-key-at-least-32-bytes",
                ["Authentication:JwtBearer:AllowedAlgorithms:0"] = production ? "RS256" : "HS256",
                ["Authentication:JwtBearer:RequireHttpsMetadata"] = production ? "true" : "false",
                ["Authentication:WorkloadIssuer:ClientId"] = production ? "seed-test" : null,
                ["Authentication:WorkloadIssuer:ClientSecret"] = production ? "not-a-real-client-secret" : null,
            }));
            builder.ConfigureServices(services =>
            {
                // This HTTP metadata fixture has no sidecar; retain the gateway pipeline while removing only
                // the startup index writer's hosted alias (the same override used by owner HTTP tests).
                int index = services.ToList().FindIndex(service => service.ServiceType == typeof(AdminOperationalIndexHostedService));
                index.ShouldBeGreaterThanOrEqualTo(0);
                ServiceDescriptor hosted = services[index + 2];
                hosted.ServiceType.ShouldBe(typeof(IHostedService));
                hosted.ImplementationFactory.ShouldNotBeNull();
                services.Remove(hosted);
            });
        });

    private static async Task AssertSeedAsync<TEntryPoint>(bool declarative) where TEntryPoint : class
    {
        using var installation = new GatewaySeedProtectionInstallation();
        WebApplicationFactory<TEntryPoint> factory = CreateFactory<TEntryPoint>(installation, declarative, "Development");
        await using var factoryLifetime = factory.ConfigureAwait(true);
        using HttpClient client = factory.CreateClient();
        CancellationToken cancellationToken = TestContext.Current.CancellationToken;
        bool projectionCallbackRetired = ProjectionCallbackRetired;
        using var anonymous = await client.GetAsync("/dapr/subscribe", cancellationToken).ConfigureAwait(false);
        anonymous.StatusCode.ShouldBe(declarative ? HttpStatusCode.NotFound : HttpStatusCode.Unauthorized);
        if (projectionCallbackRetired)
        {
            using var body = new StringContent("{", Encoding.UTF8, "application/json");
            using var anonymousCallback = await client.PostAsync(ProjectionCallbackPath, body, cancellationToken).ConfigureAwait(true);
            anonymousCallback.StatusCode.ShouldBe(HttpStatusCode.Unauthorized);
        }
        client.DefaultRequestHeaders.Add("dapr-api-token", "seed-channel-token");
        using HttpResponseMessage response = await client.GetAsync("/dapr/subscribe", cancellationToken).ConfigureAwait(true);
        RouteEndpoint receiver = factory.Services.GetRequiredService<EndpointDataSource>().Endpoints.OfType<RouteEndpoint>()
            .Single(endpoint => endpoint.RoutePattern.RawText == ProjectionCallbackPath.TrimStart('/'));
        if (declarative)
        {
            response.StatusCode.ShouldBe(HttpStatusCode.NotFound);
        }
        else
        {
            response.StatusCode.ShouldBe(HttpStatusCode.OK);
            using JsonDocument subscriptions = JsonDocument.Parse(await response.Content.ReadAsStringAsync(cancellationToken).ConfigureAwait(true));
            var projectionSubscriptions = subscriptions.RootElement.EnumerateArray()
                .Where(subscription => subscription.GetProperty("topic").GetString() == ProjectionTopic);
            if (projectionCallbackRetired)
            {
                projectionSubscriptions.ShouldBeEmpty();
            }
            else
            {
                projectionSubscriptions.Single().EnumerateObject().Single(property => property.Name.Equals("pubsubname", StringComparison.OrdinalIgnoreCase))
                    .Value.GetString().ShouldBe("configured-seed-events");
                receiver.Metadata.GetMetadata<ITopicMetadata>()!.PubsubName.ShouldBe("configured-seed-events");
            }
        }
        if (declarative || projectionCallbackRetired)
        {
            receiver.Metadata.GetMetadata<ITopicMetadata>().ShouldBeNull();
        }
        if (projectionCallbackRetired)
        {
            using var malformedBody = new StringContent("{", Encoding.UTF8, "application/json");
            using var retired = await client.PostAsync(ProjectionCallbackPath, malformedBody, cancellationToken).ConfigureAwait(true);
            retired.StatusCode.ShouldBe(HttpStatusCode.NotFound);
            (await retired.Content.ReadAsStringAsync(cancellationToken).ConfigureAwait(true)).ShouldBeEmpty();
        }
        client.DefaultRequestHeaders.Remove("dapr-api-token");
        using var anonymousSwagger = await client.GetAsync("/swagger/index.html", TestContext.Current.CancellationToken).ConfigureAwait(false);
        using var anonymousOpenApi = await client.GetAsync("/openapi/v1.json", TestContext.Current.CancellationToken).ConfigureAwait(false);
        bool platform = typeof(TEntryPoint).Assembly.GetName().Name == "Hexalith.Platform.EventStoreHost";
        anonymousSwagger.StatusCode.ShouldBe(platform ? HttpStatusCode.Unauthorized : HttpStatusCode.NotFound);
        anonymousOpenApi.StatusCode.ShouldBe(platform ? HttpStatusCode.Unauthorized : HttpStatusCode.NotFound);
        string token = new JsonWebTokenHandler().CreateToken(new SecurityTokenDescriptor
        {
            Issuer = "hexalith-test", Audience = "hexalith-eventstore", Expires = DateTime.UtcNow.AddMinutes(5),
            SigningCredentials = new(new SymmetricSecurityKey(Encoding.UTF8.GetBytes("test-only-seed-subscription-signing-key-at-least-32-bytes")), SecurityAlgorithms.HmacSha256),
            Subject = new ClaimsIdentity([new("sub", "seed-human"), new(RouteCatalogSurfacePolicy.ClaimType, "ui")]),
        });
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", token);
        using var bearerSubscription = await client.GetAsync("/dapr/subscribe", TestContext.Current.CancellationToken).ConfigureAwait(false);
        bearerSubscription.StatusCode.ShouldBe(declarative ? HttpStatusCode.NotFound : HttpStatusCode.Unauthorized);
        if (platform)
        {
            using var swagger = await client.GetAsync("/swagger/index.html", TestContext.Current.CancellationToken).ConfigureAwait(false);
            swagger.StatusCode.ShouldBe(HttpStatusCode.OK);
            (await swagger.Content.ReadAsStringAsync(TestContext.Current.CancellationToken).ConfigureAwait(false)).ShouldContain("swagger-ui");
            using var openApi = await client.GetAsync("/openapi/v1.json", TestContext.Current.CancellationToken).ConfigureAwait(false);
            openApi.StatusCode.ShouldBe(HttpStatusCode.OK);
            client.DefaultRequestHeaders.Add(EventStoreWorkloadAuthenticationDefaults.AssertionHeaderName, "unverified-workload-proof");
            using var mixed = await client.GetAsync("/swagger/index.html", TestContext.Current.CancellationToken).ConfigureAwait(false);
            mixed.StatusCode.ShouldBe(HttpStatusCode.Forbidden);
        }
    }
}

#if HEXALITH_PLATFORM_EXTENSION_SDK
[Collection("Platform file entry")]
public sealed class PlatformGatewayDenialTests
{
    [Fact]
    public async Task PlatformGatewayReturnsMetadataOnlyWhenFoldersDeniesAnHttpRequest()
    {
        using var installation = new GatewaySeedProtectionInstallation();
        using var environment = new EnvironmentScope(new Dictionary<string, string?>
        {
            ["EventStore__Extensions__Packages__0__PackageId"] = typeof(FoldersDenialProbeController).Assembly.GetName().Name!,
            ["EventStore__Extensions__Packages__0__ExtensionId"] = "folders",
            ["EventStore__Extensions__Packages__0__ApiMajor"] = "1",
        });
        WebApplicationFactory<platformseed::Program> factory = GatewaySeedSubscriptionTests.CreateFactory<platformseed::Program>(installation, true, "Development");
        await using var factoryLifetime = factory.ConfigureAwait(true);
        WebApplicationFactory<platformseed::Program> probe = factory.WithWebHostBuilder(builder =>
            builder.ConfigureServices(services => services.AddControllers().AddApplicationPart(typeof(FoldersDenialProbeController).Assembly)));
        await using var probeLifetime = probe.ConfigureAwait(true);
        using HttpClient client = probe.CreateClient();
        client.DefaultRequestHeaders.Add("dapr-api-token", "seed-channel-token");
        CancellationToken cancellationToken = TestContext.Current.CancellationToken;
        using HttpResponseMessage response = await client.GetAsync("/folders-denial-probe", cancellationToken);
        response.StatusCode.ShouldBe(HttpStatusCode.Forbidden);
        response.Content.Headers.ContentType!.MediaType.ShouldBe("application/problem+json");
        using JsonDocument problem = JsonDocument.Parse(await response.Content.ReadAsStringAsync(cancellationToken));
        JsonElement body = problem.RootElement;
        body.EnumerateObject().Select(property => property.Name).ShouldBe(
            ["type", "title", "status", "category", "code", "retryable", "details", "traceId"], ignoreOrder: true);
        body.GetProperty("type").GetString().ShouldBe("https://hexalith.io/problems/authorization_denied");
        body.GetProperty("title").GetString().ShouldBe("Authorization denied");
        body.GetProperty("status").GetInt32().ShouldBe(403);
        body.GetProperty("code").GetString().ShouldBe("authorization_denied");
        body.GetProperty("category").GetString().ShouldBe("authorization_denied");
        body.GetProperty("retryable").GetBoolean().ShouldBeFalse();
        body.GetProperty("details").EnumerateObject().ShouldHaveSingleItem().ShouldSatisfyAllConditions(
            detail => detail.Name.ShouldBe("visibility"),
            detail => detail.Value.GetString().ShouldBe("metadata_only"));
    }
}

[Authorize(Policy = EventStoreWorkloadAuthenticationDefaults.SidecarChannelPolicy)]
public sealed class FoldersDenialProbeController : ControllerBase
{
    [HttpGet("/folders-denial-probe")]
    public IActionResult Deny() => throw new Hexalith.EventStore.Server.DomainServices.DomainServiceSafeDenialException(403);
}
#endif
