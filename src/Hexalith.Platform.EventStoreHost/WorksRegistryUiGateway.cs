#if HEXALITH_WORKS_REGISTRY_UI
using Hexalith.EventStore.Authorization;
using Hexalith.Platform.Identity;
using Hexalith.Works.Server.Aggregates;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Configuration;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.Hosting;

/// <summary>One protected enrollment supplied by the approved server integration, never by configuration.</summary>
internal sealed class WorksRegistryUiGateway
{
    private readonly RestrictedHumanGateway _policy;

    internal WorksRegistryUiGateway(WorksRegistryEnrollment enrollment, IEnumerable<(string Domain, string Aggregate)> streams)
    {
        var targets = streams.ToArray();
        if (targets.Length == 0 || targets.Any(target => target is not ("work", _) and not ("work-tree", "registry")
            || string.IsNullOrWhiteSpace(target.Aggregate) || target.Aggregate.Contains('*')))
            throw WorksRegistryEnrollment.Denied();

        _policy = new(enrollment.Id, enrollment.Tenant, enrollment.Subject, enrollment.AcceptsAsync,
            RegistryUiCommandPolicy.Allows, RegistryUiCommandPolicy.AllowsAddress, targets);
    }

    // This host-only seam binds the driver to the installed policy. Old Gateway packages
    // without owner observation support must fail the requested joined build.
    internal RestrictedGatewayObservation EnableObservation(RestrictedGatewayRun run, int start,
        IEnumerable<RestrictedGatewayCase> cases, Dapr.Actors.Client.IActorProxyFactory actors)
        => _policy.EnableObservation(run, start, cases, actors);

    internal static async Task BootstrapAsync(WebApplicationBuilder builder, bool admission,
        Func<CancellationToken, Task<WorksRegistryRunAuthority>> connect)
    {
        var ui = builder.Configuration.GetSection("Platform:Works:RegistryUi");
        if (!ui.Exists() || ui.Value is null && ui.GetChildren().ToArray() is [var enabled]
            && enabled.Key.Equals("Enabled", StringComparison.OrdinalIgnoreCase) && !enabled.GetChildren().Any()
            && bool.TryParse(enabled.Value, out bool value) && !value) return;
        bool Installed() => builder.Services.Any(s => s.ServiceType == typeof(IWorksRegistryAuthority));
        if (!builder.Environment.IsDevelopment() || !admission || !ui.GetValue<bool>("Enabled") || Installed())
            throw WorksRegistryEnrollment.Denied();
        using var limit = new CancellationTokenSource(TimeSpan.FromSeconds(30));
        var authority = await connect(limit.Token).WaitAsync(limit.Token).ConfigureAwait(false);
        if (authority is not { IsGateway: true } || Installed()) throw WorksRegistryEnrollment.Denied();
        WorksRegistryEnrollment.RequireSettings(builder.Configuration, authority);
        if (!await authority.IsCurrentAsync(authority.EnrollmentId, authority.RealmInstance, null, limit.Token)
                .ConfigureAwait(false) || Installed() || limit.IsCancellationRequested)
            throw WorksRegistryEnrollment.Denied();
        builder.Services.AddSingleton<IWorksRegistryAuthority>(authority);
    }

    internal static void Register(IServiceCollection services, IConfiguration configuration)
    {
        IConfigurationSection ui = configuration.GetSection("Platform:Works:RegistryUi");
        if (!ui.Exists()) return;
        if (services.Where(d => d.ServiceType == typeof(IWorksRegistryAuthority)).ToArray()
            is not [{ ImplementationInstance: IWorksRegistryAuthority authority }])
            throw WorksRegistryEnrollment.Denied();
        WorksRegistryEnrollment.RequireSettings(configuration, authority);
        Uri origin = authority.GatewayOrigin;
        if (authority is not WorksRegistryRunAuthority { IsGateway: true }
            || origin is null || !origin.IsAbsoluteUri || origin.Scheme != Uri.UriSchemeHttps
            || origin.UserInfo.Length != 0 || origin.AbsoluteUri != origin.GetLeftPart(UriPartial.Authority) + "/")
            throw WorksRegistryEnrollment.Denied();
        if (services.Any(descriptor => descriptor.ServiceType == typeof(WorksRegistryUiGateway)))
            throw WorksRegistryEnrollment.Denied();
        services.PostConfigure<JwtBearerOptions>(JwtBearerDefaults.AuthenticationScheme, options =>
        {
            // Reject the wrong listener before extracting a bearer. The SDK must see
            // and bind the unchanged shared human validation callback.
            var previous = options.Events.OnMessageReceived;
            options.Events.OnMessageReceived = context =>
            {
                var request = context.Request;
                if (!WorksRegistryPeerTransport.Direct(request, origin))
                {
                    context.Fail("Registry requires the approved HTTPS listener.");
                    return Task.CompletedTask;
                }
                return previous(context);
            };
        });
        var binding = new WorksRegistryUiGateway(WorksRegistryEnrollment.FromAuthority(authority), authority.Streams);
        services.AddSingleton(binding);
        binding._policy.Register(services);
    }
}
#endif
