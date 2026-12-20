#if HEXALITH_WORKS_REGISTRY_UI
using Hexalith.EventStore.Authorization;
using Hexalith.Platform.Identity;
using Hexalith.Works.Server.Aggregates;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Configuration;

/// <summary>One protected enrollment supplied by the approved server integration, never by configuration.</summary>
internal sealed class WorksRegistryUiGateway
{
    private readonly RestrictedHumanGateway _policy;
    private readonly string _tenant;

    internal WorksRegistryUiGateway(WorksRegistryEnrollment enrollment, IEnumerable<(string Domain, string Aggregate)> streams)
    {
        var targets = streams.ToArray();
        if (targets.Length == 0 || targets.Any(target => target is not ("work", _) and not ("work-tree", "registry")
            || string.IsNullOrWhiteSpace(target.Aggregate) || target.Aggregate.Contains('*')))
            throw WorksRegistryEnrollment.Denied();

        _tenant = enrollment.Tenant;
        _policy = new(enrollment.Id, enrollment.Tenant, enrollment.Subject, enrollment.AcceptsAsync,
            RegistryUiCommandPolicy.Allows, targets);
    }

    internal static void Register(IServiceCollection services, IConfiguration configuration)
    {
        IConfigurationSection ui = configuration.GetSection("Platform:Works:RegistryUi");
        if (!ui.Exists()) return;
        if (ui.Value is not null || !ui.GetValue<bool>("Enabled")
            || configuration.GetValue<bool>("Platform:Identity:Enabled")
            || configuration.GetValue<bool>("Platform:Works:SyntheticIdentity"))
            throw WorksRegistryEnrollment.Denied();
        string? tenant = configuration["Platform:Works:SyntheticTenantId"];
        if (services.Where(d => d.ServiceType == typeof(WorksRegistryUiGateway)).ToArray()
            is not [{ ImplementationInstance: WorksRegistryUiGateway binding }] || binding._tenant != tenant)
            throw WorksRegistryEnrollment.Denied();
        binding._policy.Register(services);
    }
}
#endif
