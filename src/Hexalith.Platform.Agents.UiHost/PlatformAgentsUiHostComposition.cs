namespace Hexalith.Platform.Agents.UiHost;

using System.Security.Claims;
using System.Text.Encodings.Web;
using Hexalith.Agents.Client;
using Hexalith.Agents.UI;
using Hexalith.Agents.UI.Composition;
using Hexalith.FrontComposer.Shell.Components.Layout;
using Hexalith.FrontComposer.Shell.Extensions;
using Hexalith.Platform.Agents.UiHost.BundleVerification;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Diagnostics.HealthChecks;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Diagnostics.HealthChecks;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;
using Microsoft.FluentUI.AspNetCore.Components;

/// <summary>
/// Platform-owned runnable FrontComposer UI host composition for <c>Hexalith.Agents.UI</c>.
/// Registers <see cref="AgentsFrontComposerRegistration"/>, all five fail-closed <c>Agents.*</c>
/// authorization policies, and gateway bindings without domain logic.
/// </summary>
public static class PlatformAgentsUiHostComposition
{
    /// <summary>Default fail-closed authentication scheme registered when no external scheme is configured.</summary>
    public const string FailClosedAuthenticationScheme = "PlatformAgentsUiFailClosed";

    /// <summary>The five Agents authorization policies enforced by the FrontComposer UI host.</summary>
    public static IReadOnlyList<string> RequiredPolicies { get; } =
    [
        AgentsFrontComposerRegistration.AgentsAdministratorPolicy,
        AgentsFrontComposerRegistration.PlatformOperatorPolicy,
        AgentsFrontComposerRegistration.AgentsApproverPolicy,
        AgentsFrontComposerRegistration.AgentsOperatorPolicy,
        AgentsFrontComposerRegistration.AgentsAuditOperatorPolicy,
    ];

    /// <summary>Registers FrontComposer Shell, Agents UI domain, fail-closed Agents.* policies, and gateway bindings.</summary>
    public static WebApplicationBuilder AddPlatformAgentsUiHost(this WebApplicationBuilder builder)
    {
        ArgumentNullException.ThrowIfNull(builder);

        VerifyConfiguredBundleImmutability(builder.Configuration);

        builder.Services.AddPlatformAgentsUiServices(builder.Configuration, builder.Environment);
        return builder;
    }

    /// <summary>Registers all FrontComposer, Agents UI, authorization, and gateway services into <paramref name="services"/>.</summary>
    public static IServiceCollection AddPlatformAgentsUiServices(
        this IServiceCollection services,
        IConfiguration configuration,
        IHostEnvironment? environment = null)
    {
        ArgumentNullException.ThrowIfNull(services);
        ArgumentNullException.ThrowIfNull(configuration);

        services.AddRazorComponents().AddInteractiveServerComponents();
        services.AddHttpClient();
        services.AddFluentUIComponents();
        services.AddHttpContextAccessor();
        services.AddHealthChecks()
            .AddCheck("agents-ui-host", static () => HealthCheckResult.Healthy("Agents UI host ready."), tags: ["ready"]);

        services.AddHexalithFrontComposerQuickstart(options =>
            options.ScanAssemblies(typeof(AgentsFrontComposerDomain).Assembly));
        if (environment is not null)
        {
            services.AddFrontComposerDevMode(environment);
        }

        services.AddHexalithDomain<AgentsFrontComposerDomain>();

        services.AddAuthentication(options =>
        {
            options.DefaultAuthenticateScheme ??= FailClosedAuthenticationScheme;
            options.DefaultChallengeScheme ??= FailClosedAuthenticationScheme;
            options.DefaultForbidScheme ??= FailClosedAuthenticationScheme;
        }).AddScheme<AuthenticationSchemeOptions, FailClosedAuthenticationHandler>(FailClosedAuthenticationScheme, static _ => { });
        services.AddAuthorization(AddAgentsAuthorizationPolicies);

        // Fail-closed default client when no live server gateway binding is supplied.
        services.TryAddSingleton<IAgentsClient>(_ => AgentsClient.Unavailable());
        services.AddAgentsUiSetup(configuration);

        return services;
    }

    /// <summary>Registers the five fail-closed <c>Agents.*</c> authorization policies.</summary>
    public static void AddAgentsAuthorizationPolicies(AuthorizationOptions options)
    {
        ArgumentNullException.ThrowIfNull(options);

        foreach (string policyName in RequiredPolicies)
        {
            options.AddPolicy(policyName, policy =>
            {
                policy.RequireAuthenticatedUser();
                policy.RequireAssertion(context => HasExactRole(context.User, policyName));
            });
        }
    }

    /// <summary>Maps FrontComposer shell static assets, localization, auth, health endpoints, and Agents Blazor routes.</summary>
    public static WebApplication UsePlatformAgentsUiHost(this WebApplication app)
    {
        ArgumentNullException.ThrowIfNull(app);

        app.MapStaticAssets();
        app.UseStaticFiles();
        app.UseRequestLocalization();
        app.UseAuthentication();
        app.UseAuthorization();
        app.UseAntiforgery();

        app.MapHealthChecks("/alive", new HealthCheckOptions { Predicate = static _ => false });
        app.MapHealthChecks("/ready", new HealthCheckOptions { Predicate = static check => check.Tags.Contains("ready") });

        app.MapRazorComponents<Components.App>()
            .AddInteractiveServerRenderMode()
            .AddAdditionalAssemblies(
                typeof(FcModuleLandingPage).Assembly,
                typeof(AgentsFrontComposerDomain).Assembly);

        return app;
    }

    internal static void VerifyConfiguredBundleImmutability(IConfiguration configuration)
    {
        string? bundleRoot = configuration["Agents:Bundle:Root"];
        string? manifestPath = configuration["Agents:Bundle:ManifestPath"];
        if (string.IsNullOrWhiteSpace(bundleRoot) && string.IsNullOrWhiteSpace(manifestPath))
        {
            return;
        }

        if (string.IsNullOrWhiteSpace(bundleRoot) || string.IsNullOrWhiteSpace(manifestPath))
        {
            throw new InvalidDataException("Agents UI bundle immutability verification requires both Agents:Bundle:Root and Agents:Bundle:ManifestPath.");
        }

        string manifestJson = AgentsBundleImmutabilityVerifier.ReadManifestFile(manifestPath);
        _ = AgentsBundleImmutabilityVerifier.Verify(bundleRoot, manifestJson);
    }

    private static bool HasExactRole(ClaimsPrincipal user, string requiredRole)
        => user.Identities.Any(identity =>
            identity.IsAuthenticated
            && identity.Claims.Any(claim =>
                claim.Type is ClaimTypes.Role or "role" or "roles"
                && string.Equals(claim.Value, requiredRole, StringComparison.Ordinal)));

    private sealed class FailClosedAuthenticationHandler(
        IOptionsMonitor<AuthenticationSchemeOptions> options,
        ILoggerFactory logger,
        UrlEncoder encoder) : AuthenticationHandler<AuthenticationSchemeOptions>(options, logger, encoder)
    {
        protected override Task<AuthenticateResult> HandleAuthenticateAsync()
            => Task.FromResult(AuthenticateResult.NoResult());
    }
}
