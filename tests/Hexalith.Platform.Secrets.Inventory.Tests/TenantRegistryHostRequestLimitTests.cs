extern alias tenantregistryhost;

namespace Hexalith.Platform.Secrets.Inventory.Tests;

using System.Net;
using System.Net.Http.Headers;
using System.Text;

using Hexalith.EventStore.Extensions;
using Hexalith.EventStore.Indexes;
using Hexalith.EventStore.ServiceDefaults.Authentication;

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Hosting.Server;
using Microsoft.AspNetCore.Hosting.Server.Features;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.Metadata;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.Routing;
using Microsoft.AspNetCore.Server.Kestrel.Core;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;

using Shouldly;

public sealed class TenantRegistryHostRequestLimitTests
{
    private const int OneMib = 1_048_576;

    [Fact]
    public async Task HostConfiguresOneMiBKestrelRequestBodyLimitBeforeStartupAsync()
    {
        WebApplicationFactory<tenantregistryhost::Program> factory = CreateFactory();
        await using var factoryLifetime = factory.ConfigureAwait(true);
        using HttpClient client = factory.CreateClient();

        factory.Services.GetService<KestrelServerOptions>().ShouldBeNull();
        factory.Services.GetRequiredService<IOptions<KestrelServerOptions>>()
            .Value.Limits.MaxRequestBodySize.ShouldBe(OneMib);
    }

    [Fact]
    public async Task KestrelRejectsOverOneMiBRequestsWith413AndAllowsBoundaryPayloadsAsync()
    {
        WebApplicationFactory<tenantregistryhost::Program> factory = CreateFactory(useLoopbackEphemeralUrl: true);
        await using var factoryLifetime = factory.ConfigureAwait(true);
        factory.UseKestrel(0);
        factory.StartServer();
        ICollection<string> addresses = factory.Services.GetRequiredService<IServer>()
            .Features.Get<IServerAddressesFeature>()!.Addresses;
        string address = addresses.ShouldHaveSingleItem();
        Uri listenUri = new(address);
        listenUri.Host.ShouldBe("127.0.0.1");
        listenUri.Port.ShouldBeGreaterThan(0);

        using HttpClient client = factory.CreateClient();
        client.BaseAddress!.Host.ShouldBe("127.0.0.1");
        client.BaseAddress.Port.ShouldBe(listenUri.Port);
        client.DefaultRequestHeaders.Add("dapr-api-token", "tenant-registry-test-channel-token");
        CancellationToken cancellationToken = TestContext.Current.CancellationToken;

        using var smallPayload = new StringContent("{}", Encoding.UTF8, "application/json");
        using var boundaryPayload = new StringContent("{" + new string(' ', OneMib - 2) + "}", Encoding.UTF8, "application/json");
        using var overLimitPayload = new StringContent("{" + new string(' ', OneMib - 1) + "}", Encoding.UTF8, "application/json");

        using HttpResponseMessage small = await client.PostAsync("/tenant-registry-body-limit-probe", smallPayload, cancellationToken).ConfigureAwait(true);
        using HttpResponseMessage boundary = await client.PostAsync("/tenant-registry-body-limit-probe", boundaryPayload, cancellationToken).ConfigureAwait(true);
        using HttpResponseMessage overLimit = await client.PostAsync("/tenant-registry-body-limit-probe", overLimitPayload, cancellationToken).ConfigureAwait(true);

        small.StatusCode.ShouldBe(HttpStatusCode.OK);
        boundary.StatusCode.ShouldBe(HttpStatusCode.OK);
        overLimit.StatusCode.ShouldBe(HttpStatusCode.RequestEntityTooLarge);

        byte[] overLimitBytes = Encoding.UTF8.GetBytes("{" + new string(' ', OneMib - 1) + "}");
        using var chunkedRequest = new HttpRequestMessage(HttpMethod.Post, "/tenant-registry-body-limit-probe")
        {
            Content = new PushStreamContent(overLimitBytes),
        };
        chunkedRequest.Headers.TransferEncodingChunked = true;
        using HttpResponseMessage chunkedOverLimit = await client.SendAsync(chunkedRequest, cancellationToken).ConfigureAwait(true);
        chunkedOverLimit.StatusCode.ShouldBe(HttpStatusCode.RequestEntityTooLarge);

        Endpoint[] actorEndpoints = factory.Services.GetRequiredService<EndpointDataSource>().Endpoints
            .Where(endpoint => endpoint.Metadata.GetMetadata<EventStoreActorCallbackEndpointMetadata>() is not null)
            .ToArray();
        actorEndpoints.ShouldNotBeEmpty();
        actorEndpoints.ShouldAllBe(endpoint => endpoint.Metadata.GetMetadata<IRequestSizeLimitMetadata>()!.MaxRequestBodySize == 30_000_000);
    }

    private static WebApplicationFactory<tenantregistryhost::Program> CreateFactory(bool useLoopbackEphemeralUrl = false) =>
        new WebApplicationFactory<tenantregistryhost::Program>().WithWebHostBuilder(builder =>
        {
            builder.UseEnvironment("Production");
            if (useLoopbackEphemeralUrl)
            {
                builder.UseUrls("http://127.0.0.1:0");
            }

            builder.ConfigureAppConfiguration((_, configuration) => configuration.AddInMemoryCollection(new Dictionary<string, string?>
            {
                ["APP_API_TOKEN"] = "tenant-registry-test-channel-token",
                ["Dapr:DeclarativeSubscriptions"] = "true",
                ["EventStore:ProjectionChanges:PubSubName"] = "eventstore-pubsub",
                ["EventStore:OpenApi:Enabled"] = "false",
                ["Authentication:JwtBearer:Authority"] = "https://tenant-registry-identity.invalid",
                ["Authentication:JwtBearer:Issuer"] = "https://tenant-registry-identity.invalid",
                ["Authentication:JwtBearer:Audience"] = "hexalith-eventstore",
                ["Authentication:JwtBearer:AllowedAlgorithms:0"] = "RS256",
                ["Authentication:JwtBearer:RequireHttpsMetadata"] = "true",
                ["Authentication:WorkloadIssuer:ClientId"] = "eventstore",
                ["Authentication:WorkloadIssuer:ClientSecret"] = "not-a-real-client-secret",
            }));
            builder.ConfigureServices(services =>
            {
                services.AddControllers().AddApplicationPart(typeof(TenantRegistryBodyLimitProbeController).Assembly);

                // This offline HTTP fixture has no Dapr sidecar; retain the full host pipeline while
                // removing only the startup index writer's hosted alias.
                int index = services.ToList().FindIndex(service => service.ServiceType == typeof(AdminOperationalIndexHostedService));
                index.ShouldBeGreaterThanOrEqualTo(0);
                ServiceDescriptor hosted = services[index + 2];
                hosted.ServiceType.ShouldBe(typeof(IHostedService));
                hosted.ImplementationFactory.ShouldNotBeNull();
                services.Remove(hosted);
            });
        });

    private sealed class PushStreamContent : HttpContent
    {
        private readonly byte[] _payload;

        public PushStreamContent(byte[] payload)
        {
            _payload = payload;
            Headers.ContentType = new MediaTypeHeaderValue("application/json");
        }

        protected override Task SerializeToStreamAsync(Stream stream, TransportContext? context) =>
            stream.WriteAsync(_payload, 0, _payload.Length);

        protected override bool TryComputeLength(out long length)
        {
            length = -1;
            return false;
        }
    }
}

[Authorize(Policy = EventStoreWorkloadAuthenticationDefaults.SidecarChannelPolicy)]
public sealed class TenantRegistryBodyLimitProbeController : ControllerBase
{
    [HttpPost("/tenant-registry-body-limit-probe")]
    public async Task<IActionResult> ReadBodyAsync(CancellationToken cancellationToken)
    {
        await Request.Body.CopyToAsync(Stream.Null, cancellationToken).ConfigureAwait(false);
        return Ok();
    }
}
