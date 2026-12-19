using System.Globalization;
using System.Text.Json;

using Hexalith.EventStore.Client.Reminders;
using Hexalith.EventStore.DomainService;
using Hexalith.EventStore.ServiceDefaults.Authentication;

using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;

namespace Hexalith.Platform.Works.Runtime;

/// <summary>Observes completed SDK deliveries in one Registry writer, without reading any payload.</summary>
internal sealed class WorksRegistryCallbacks : IStartupFilter
{
    /// <inheritdoc/>
    public Action<IApplicationBuilder> Configure(Action<IApplicationBuilder> next)
        => app =>
        {
            Observe(app);
            next(app);
        };

    private static void Observe(IApplicationBuilder app)
    {
        IConfiguration config = app.ApplicationServices.GetRequiredService<IConfiguration>();
        // Check the final container as well as the initial hosting-startup registrations.
        // A later registration could otherwise replace the provider selected by Works.
        if (!config.GetValue<bool>("Platform:Works:RegistryAdmission")
            || config["Platform:Works:SyntheticTenantId"] is not { Length: > 0 } tenant
            || config["Platform:Works:DelegationDirectory"] is not { Length: > 0 } workspace
            || app.ApplicationServices.GetServices<IReminderDelegationTokenProvider>().SingleOrDefault() is not WorksDelegationProvider
            || app.ApplicationServices.GetServices<IWorkloadAssertionIssuer>().SingleOrDefault() is not JwtWorkloadAssertionIssuer)
            throw new InvalidOperationException("Works requires its exclusive Development delegation authority.");
        WorksRegistryObservation.Record("works", workspace, tenant, config);
        if (config["Platform:Works:RegistryCallbacks"] is not { Length: > 0 } directory) return;
        if (!Path.IsPathFullyQualified(directory) || !Directory.Exists(directory)
            || new DirectoryInfo(directory).LinkTarget is not null)
            throw new InvalidOperationException("Registry observations require an owned directory and tenant.");

        // Resolve only in this qualification lane until the published SDK contains the feature.
        // An HTTP 200 alone could also be a duplicate, replay, skip or poison retention.
        Type feature = typeof(EventStoreDomainEventsEndpointExtensions).Assembly
            .GetType("Hexalith.EventStore.DomainService.EventStoreSubscriptionProcessed")
            ?? throw new InvalidOperationException("DependencyNotAvailable: SDK delivery observations are required.");
        int seen = 0;
        app.Use(async (context, next) =>
        {
            await next(context).ConfigureAwait(false);
            if (context.Features[feature] is not { } processed
                || context.Response.StatusCode != StatusCodes.Status200OK || !HttpMethods.IsPost(context.Request.Method)
                || feature.GetProperty("Tenant")?.GetValue(processed) as string != tenant)
                return;
            string? topic = feature.GetProperty("Topic")?.GetValue(processed) as string;
            string? route = feature.GetProperty("Route")?.GetValue(processed) as string;
            int bit = (topic, route, context.Request.Path.Value) switch
            {
                ("work.events", "/work/events", "/work/events") => 1,
                ("work-tree.events", "/work-tree/events", "/work-tree/events") => 2,
                _ => 0,
            };
            if (bit == 0 || Interlocked.Or(ref seen, bit) != (3 ^ bit))
                return;

            string file = Environment.ProcessId.ToString(CultureInfo.InvariantCulture) + ".json";
            using var output = new FileStream(Path.Combine(directory, file), FileMode.CreateNew, FileAccess.Write, FileShare.None);
            JsonSerializer.Serialize(output, new
            {
                pid = Environment.ProcessId,
                tenant,
                topics = new[] { "work.events", "work-tree.events" },
                routes = new[] { "/work/events", "/work-tree/events" },
            });
        });
    }
}
