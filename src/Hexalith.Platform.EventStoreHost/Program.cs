using Hexalith.EventStore;
using Hexalith.Platform.Identity;
using Hexalith.Platform.Protection;
using Hexalith.EventStore.Extensions;
using Hexalith.EventStore.HealthChecks;
using Hexalith.EventStore.Middleware;
using Hexalith.EventStore.OpenApi;
using Hexalith.EventStore.Server.Configuration;
using Hexalith.EventStore.ServiceDefaults;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.EventStore.SignalRHub;
using Dapr;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Options;

WebApplicationBuilder builder = WebApplication.CreateBuilder(args);
builder.WebHost.ConfigureKestrel(options => options.Limits.MaxRequestBodySize = 1_048_576);

builder.AddServiceDefaults();
builder.Services.AddDaprClient(options => ErasureRootDaprTransport.Configure(options));
builder.Services.AddHealthChecks()
    .AddEventStoreDaprHealthChecks()
    .AddEventStoreAppChannelTokenHealthCheck();
#if HEXALITH_PLATFORM_EXTENSION_SDK
if (builder.Configuration.GetSection("EventStore:Extensions:Packages").GetChildren()
    .Any(extension => extension["ExtensionId"] == "folders"))
{
    builder.Services.AddExceptionHandler<FoldersSafeDenialHandler>();
}
#endif
#if HEXALITH_WORKS_REGISTRY
if (builder.Environment.IsDevelopment() && builder.Configuration.GetValue<bool>("Platform:Works:RegistryAdmission"))
    builder.Services.AddExceptionHandler<WorksRegistryDenialHandler>();
#endif
builder.Services.AddEventStore();
// Declared extensions register before AddEventStoreServer, which can start the catalog bootstrap.
#if HEXALITH_PLATFORM_EXTENSION_SDK
Hexalith.EventStore.Server.Extensions.EventStoreExtensionServiceCollectionExtensions.AddEventStoreExtensions(builder.Services, builder.Configuration);
SignedFixtureObservation.Record(builder.Configuration);
#else
if (builder.Configuration.GetSection("EventStore:Extensions:Packages").GetChildren().Any())
    throw new InvalidOperationException("eventstore-extension-api-unavailable: Declared EventStore extensions require an EventStore server SDK that carries the extension API; package-mode qualification awaits its release.");
#endif

builder.Services.AddEventStoreServer(builder.Configuration);
builder.Services.AddEventStoreDomainQueryRouting();
builder.Services.AddEventStoreSignalR(builder.Configuration);
builder.Services.AddPlatformIdentity(builder.Configuration);
builder.Services.AddPlatformGatewayProtection(builder.Configuration, builder.Environment);

#if HEXALITH_PLATFORM_CATALOG_SDK
if (!string.IsNullOrEmpty(builder.Configuration["EventStore:RouteCatalog:DevelopmentBootstrap:CatalogPath"]))
    Hexalith.EventStore.Server.Routing.RunScopedRouteCatalogGateway.AddEventStoreRunScopedCatalogGateway(builder.Services, builder.Configuration);
#else
if (!string.IsNullOrEmpty(builder.Configuration["EventStore:RouteCatalog:DevelopmentBootstrap:Directory"]))
    throw new InvalidOperationException("Development catalog bootstrap requires the authoritative published owner SDK and adapters before package qualification.");
#endif

bool registryAdmission = builder.Configuration.GetValue<bool>("Platform:Works:RegistryAdmission");
#if HEXALITH_WORKS_REGISTRY
#if HEXALITH_WORKS_REGISTRY_UI
await WorksRegistryUiGateway.BootstrapAsync(builder, registryAdmission, WorksRegistryPeerTransport.ConnectGatewayAsync);
#endif
WorksRegistryActorServices.Register(builder, registryAdmission);
#else
if (registryAdmission)
    throw new InvalidOperationException("DependencyNotAvailable: Works Registry actor host bindings.");
#endif

WebApplication app = builder.Build();
#if HEXALITH_WORKS_REGISTRY
WorksRegistryActorServices.Verify(app.Services);
#endif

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
#if HEXALITH_PLATFORM_CATALOG_SDK
if (!string.IsNullOrEmpty(app.Configuration["EventStore:RouteCatalog:DevelopmentBootstrap:CatalogPath"]))
{
#if HEXALITH_PLATFORM_TECHNICAL_CATALOG_SDK
    if (Hexalith.EventStore.ServiceDefaults.Routing.TechnicalHttpRouteCatalogReceiver.IsEnabled(app.Configuration))
        Hexalith.EventStore.ServiceDefaults.Routing.TechnicalHttpRouteCatalogReceiver.UseDevelopmentTechnicalHttpCatalogReceiver(app,
            Hexalith.EventStore.Server.Routing.RunScopedRouteCatalogGateway.Operation);
    else
#endif
        Hexalith.EventStore.ServiceDefaults.Routing.FiniteRouteCatalogReceiver.UseFiniteDevelopmentRouteCatalogReceiver(app,
            Hexalith.EventStore.Server.Routing.RunScopedRouteCatalogGateway.Operation);
}
#endif
app.UseCloudEvents();


bool declarativeSubscriptions = app.Configuration.GetValue<bool>("Dapr:DeclarativeSubscriptions");
app.MapControllers().Add(endpoint =>
{
    for (int index = endpoint.Metadata.Count - 1; index >= 0; index--)
    {
        if (endpoint.Metadata[index] is not ITopicMetadata { Name: "*.*.projection-changed" } topic) continue;
        if (declarativeSubscriptions) endpoint.Metadata.RemoveAt(index);
        else endpoint.Metadata[index] = new TopicAttribute(app.Services.GetRequiredService<IOptions<ProjectionChangeNotifierOptions>>().Value.PubSubName, topic.Name);
    }
});
app.MapErrorReferences();
app.MapApiVersionFallback();
if (!declarativeSubscriptions) app.MapSubscribeHandler().RequireEventStoreChannel();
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
    _ = app.MapHub<ProjectionChangedHub>(ProjectionChangedHub.HubPath);
    _ = app.MapSignalRRuntimeProofEndpoints();
}

app.Run();

/// <summary>
/// Entry point class, made partial for WebApplicationFactory test access.
/// </summary>
public partial class Program;
