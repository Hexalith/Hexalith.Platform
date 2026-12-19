using Hexalith.EventStore.Client.Reminders;
using Hexalith.EventStore.ServiceDefaults.Authentication;

using Microsoft.AspNetCore.Hosting;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;

[assembly: HostingStartup(typeof(Hexalith.Platform.Works.Runtime.WorksRecoveryHostingStartup))]

namespace Hexalith.Platform.Works.Runtime;

/// <summary>Platform-injected HTTP defaults and telemetry registration; production operator authority remains unconfigured.</summary>
public sealed class WorksRecoveryHostingStartup : IHostingStartup
{
    /// <inheritdoc/>
    public void Configure(IWebHostBuilder builder)
    {
        ArgumentNullException.ThrowIfNull(builder);
        if (Environment.GetEnvironmentVariable("WORKS_PLATFORM_RUNTIME") != "1")
            throw new InvalidOperationException("Platform Works hosting startup requires explicit host enablement.");
        builder.ConfigureServices((context, services) =>
        {
            services.AddWorksPlatformHosting();
            IConfiguration? config = context.Configuration;
            if (config?.GetValue<bool>("Platform:Works:RegistryAdmission") != true) return;
            if (!context.HostingEnvironment.IsDevelopment()
                || config["Platform:Works:DelegationDirectory"] is not { Length: > 0 } directory
                || config["Platform:Works:SyntheticTenantId"] is not { Length: > 0 } tenant
                || config["Authentication:WorkloadIssuer:Workload"] != WorksTrustedEffectPolicy.WorksWorkload
                || config["Authentication:WorkloadIssuer:ClientId"] != WorksTrustedEffectPolicy.WorksWorkload
                || !string.IsNullOrEmpty(config["Works:Authentication:DevSigningKey"])
                || !string.IsNullOrEmpty(config["Platform:Works:ProofRuntimeManifest"])
                || !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("DOTNET_STARTUP_HOOKS"))
                || services.Any(d => d.ServiceType == typeof(IReminderDelegationTokenProvider)))
                throw new InvalidOperationException("Works requires its exclusive Development delegation authority.");
            string pipe = WorksDelegationChannel.Name(directory);
            services.AddSingleton<IReminderDelegationTokenProvider>(provider =>
                new WorksDelegationProvider(provider.GetRequiredService<IWorkloadAssertionIssuer>(), pipe, tenant));
            services.AddSingleton<IStartupFilter, WorksRegistryCallbacks>();
        });
    }
}
