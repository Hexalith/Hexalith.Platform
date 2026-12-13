using Dapr;

using Hexalith.EventStore;
using Hexalith.EventStore.Extensions;
using Hexalith.EventStore.HealthChecks;
using Hexalith.EventStore.Middleware;
using Hexalith.EventStore.OpenApi;
using Hexalith.EventStore.Server.Configuration;
using Hexalith.EventStore.ServiceDefaults;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.EventStore.SignalRHub;

using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Options;

WebApplicationBuilder builder = WebApplication.CreateBuilder(args);
builder.WebHost.ConfigureKestrel(options => options.Limits.MaxRequestBodySize = 1_048_576);

builder.AddServiceDefaults();
builder.Services.AddDaprClient();
builder.Services.AddHealthChecks()
    .AddEventStoreDaprHealthChecks("eventstore-statestore", "eventstore-pubsub", "eventstore-configstore")
    .AddEventStoreAppChannelTokenHealthCheck();
builder.Services.AddEventStore();
builder.Services.AddEventStoreServer(builder.Configuration);
builder.Services.AddEventStoreDomainQueryRouting();
builder.Services.AddEventStoreSignalR(builder.Configuration);

// The native placement health probe uses HTTP, independently of DaprClient. Give it
// this workload's own sidecar API credential; never disable sidecar authentication.
builder.Services.AddHttpClient<IDaprActorPlacementProbe, DaprActorPlacementProbe>(client =>
{
    string? apiToken = builder.Configuration["DAPR_API_TOKEN"];
    if (!string.IsNullOrWhiteSpace(apiToken))
    {
        client.DefaultRequestHeaders.Add("dapr-api-token", apiToken);
    }
});

WebApplication app = builder.Build();

// Middleware order per architecture: CorrelationIdMiddleware FIRST (before everything)
app.UseMiddleware<CorrelationIdMiddleware>();
app.UseExceptionHandler();
app.Use(async (context, next) =>
{
    try
    {
        await next(context).ConfigureAwait(false);
    }
    catch (BadHttpRequestException exception) when (
        exception.StatusCode == StatusCodes.Status413PayloadTooLarge && !context.Response.HasStarted)
    {
        context.Response.StatusCode = exception.StatusCode;
    }
});
app.MapDefaultEndpoints();
app.UseRouting();
app.UseAuthentication();
app.UseRateLimiter();

// OpenAPI/Swagger UI (gated by configuration, H13)
if (app.Configuration.GetValue("EventStore:OpenApi:Enabled", true)) {
    _ = app.MapOpenApi().RequireAuthorization(EventStoreHttpHostSecurityExtensions.HumanPolicy);
    _ = app.UseEventStoreHumanSurface("/swagger");
    _ = app.UseSwaggerUI(options => {
        options.SwaggerEndpoint("/openapi/v1.json", "Hexalith EventStore API v1");
        options.RoutePrefix = "swagger";
    });
}

app.UseEventStoreHttpHostSecurity();
app.UseAuthorization();
app.UseCloudEvents();

bool declarativeSubscriptions = app.Configuration.GetValue<bool>("Dapr:DeclarativeSubscriptions");
app.MapControllers().Add(endpoint =>
{
    for (int index = endpoint.Metadata.Count - 1; index >= 0; index--)
    {
        if (endpoint.Metadata[index] is not ITopicMetadata { Name: "*.*.projection-changed" } topic)
        {
            continue;
        }

        if (declarativeSubscriptions)
        {
            endpoint.Metadata.RemoveAt(index);
        }
        else
        {
            endpoint.Metadata[index] = new TopicAttribute(
                app.Services.GetRequiredService<IOptions<ProjectionChangeNotifierOptions>>().Value.PubSubName,
                topic.Name);
        }
    }
});
app.MapErrorReferences();
app.MapApiVersionFallback();
if (!declarativeSubscriptions)
{
    app.MapSubscribeHandler().RequireEventStoreChannel();
}
// Dapr transports an accepted command inside a larger actor envelope.
app.MapActorsHandlers()
    .WithMetadata(EventStoreActorCallbackEndpointMetadata.Instance, new RequestSizeLimitAttribute(30_000_000))
    .RequireEventStoreChannel();
app.MapApplicationRuntimeProofEndpoints();

// SignalR hub for real-time projection change notifications (conditional)
SignalROptions? signalROptions = app.Configuration
    .GetSection("EventStore:SignalR")
    .Get<SignalROptions>();

if (signalROptions?.Enabled == true) {
    _ = app.MapHub<ProjectionChangedHub>(ProjectionChangedHub.HubPath)
        .RequireAuthorization(EventStoreHttpHostSecurityExtensions.HumanPolicy);
    _ = app.MapSignalRRuntimeProofEndpoints();
}

app.Run();

/// <summary>
/// Entry point class, made partial for WebApplicationFactory test access.
/// </summary>
public partial class Program;
