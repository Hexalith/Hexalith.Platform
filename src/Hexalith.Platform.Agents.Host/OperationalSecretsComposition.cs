namespace Hexalith.Platform.Agents.Host;

using Hexalith.Agents.Server.Ports;
using Hexalith.Platform.Secrets.Runtime;

using Microsoft.Extensions.DependencyInjection.Extensions;

/// <summary>Explicit adapter registration. The ordinary Agents composition retains its unavailable observer.</summary>
public static class OperationalSecretsComposition
{
    /// <summary>Uses the authenticated scope supplied by the owning invocation, never an observer argument.</summary>
    public static IServiceCollection AddAgentsOperationalSecrets(this IServiceCollection services, OperationalSecretsOptions options)
    {
        services.AddOperationalSecrets(options);
        services.RemoveAll<IProviderSecretReferenceObserver>();
        services.AddScoped<IProviderSecretReferenceObserver, Observer>();
        return services;
    }

    private sealed class Observer(OperationalProviderLookup lookup) : IProviderSecretReferenceObserver
    {
        public async Task<ProviderSecretReferenceObservation> ObserveAsync(string providerId, string modelId,
            string configurationReferenceId, CancellationToken cancellationToken)
        {
            var (status, at) = await lookup.ObserveAsync(providerId, modelId, configurationReferenceId, cancellationToken).ConfigureAwait(false);
            cancellationToken.ThrowIfCancellationRequested();
            return status switch
            {
                OperationalReferenceStatus.Resolvable => ProviderSecretReferenceObservation.Resolvable(at),
                OperationalReferenceStatus.Missing => ProviderSecretReferenceObservation.Missing(at),
                OperationalReferenceStatus.Denied => ProviderSecretReferenceObservation.Denied(at),
                OperationalReferenceStatus.Unresolved => ProviderSecretReferenceObservation.Unresolved(at),
                _ => ProviderSecretReferenceObservation.Unavailable(at),
            };
        }
    }
}
