#if HEXALITH_WORKS_REGISTRY
using System.IdentityModel.Tokens.Jwt;
using System.IO.Pipes;

using Hexalith.EventStore.Authentication;
using Hexalith.EventStore.Client.Reminders;
using Hexalith.EventStore.Contracts.Effects;
using Hexalith.EventStore.Server.Commands;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.Platform.Works.Runtime;

using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;

using Microsoft.IdentityModel.Tokens;

/// <summary>Private Development issuer. Authentication is independent of the SDK's subsequent Dapr ingress checks.</summary>
internal sealed class WorksDelegationService(string pipe, string tenant, IServiceScopeFactory scopes,
    WorksDelegationAuthority authority, IOptionsMonitor<JwtBearerOptions> bearer,
    IOptionsMonitor<WorkloadAuthenticationOptions> workloads) : BackgroundService
{
    /// <inheritdoc/>
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        while (!stoppingToken.IsCancellationRequested)
        {
            await using var server = new NamedPipeServerStream(pipe, PipeDirection.InOut, 1, PipeTransmissionMode.Byte,
                PipeOptions.Asynchronous | PipeOptions.CurrentUserOnly);
            await server.WaitForConnectionAsync(stoppingToken).ConfigureAwait(false);
            using var deadline = CancellationTokenSource.CreateLinkedTokenSource(stoppingToken);
            deadline.CancelAfter(TimeSpan.FromSeconds(10));
            try
            {
                CancellationToken token = deadline.Token;
                string? assertion = await WorksDelegationChannel.ReadAsync<string>(server,
                    EventStoreWorkloadAuthenticationDefaults.MaximumAssertionLength + 2, token).ConfigureAwait(false);
                if (string.IsNullOrEmpty(assertion)) continue;
                string? caller = await AuthenticateAsync(assertion, token).ConfigureAwait(false);
                if (caller is null) continue;
                var request = await WorksDelegationChannel.ReadAsync<ReminderDelegationRequest>(server,
                    TrustedEffectSubmitRequest.MaximumBodyBytes, token).ConfigureAwait(false);
                if (request is null) continue;

                await using var scope = scopes.CreateAsyncScope();
                var provider = scope.ServiceProvider;
                var source = provider.GetRequiredService<WorksDelegationSource>();
                string? delegation = await authority.IssueAsync(caller, tenant, request, source.ReadAsync,
                    provider.GetRequiredService<IIdempotencyIntentAdapterRegistry>(), token).ConfigureAwait(false);
                await WorksDelegationChannel.WriteAsync(server, delegation,
                    JwtTrustedEffectDelegationVerifier.MaximumTokenSizeInBytes + 2, token).ConfigureAwait(false);
            }
            catch (Exception ex) when (ex is not OutOfMemoryException && !stoppingToken.IsCancellationRequested)
            {
                // Refuse the exchange. Never log assertions, source events, submitted payloads or provider exceptions.
            }
        }
    }

    /// <summary>Validates a Keycloak assertion independently of all caller-provided workload fields.</summary>
    internal async Task<string?> AuthenticateAsync(string assertion, CancellationToken token)
    {
        const string scheme = DaprInternalAuthenticationOptions.SchemeName;
        var options = bearer.Get(scheme);
        var policy = workloads.Get(scheme);
        if (!ConfigureWorkloadJwtBearerOptions.IsConfigured(options) || options.ConfigurationManager is null
            || policy.Audience != "eventstore" || !policy.AllowedCallers.Contains(WorksTrustedEffectPolicy.WorksWorkload))
            return null;
        var metadata = await options.ConfigurationManager.GetConfigurationAsync(token).ConfigureAwait(false);
        var validation = options.TokenValidationParameters.Clone();
        if (metadata.Issuer != validation.ValidIssuer || metadata.SigningKeys.Count == 0
            || metadata.SigningKeys.Any(k => k is SymmetricSecurityKey)) return null;
        validation.IssuerSigningKeys = metadata.SigningKeys;
        validation.IssuerSigningKey = null;
        validation.ValidAlgorithms = [SecurityAlgorithms.RsaSha256];
        validation.ValidateIssuerSigningKey = validation.RequireSignedTokens = true;
        validation.ValidateIssuer = validation.ValidateAudience = validation.ValidateLifetime = true;
        validation.ClockSkew = TimeSpan.Zero;
        var principal = new JwtSecurityTokenHandler { MapInboundClaims = false }
            .ValidateToken(assertion, validation, out SecurityToken validated);
        if (validated is not JwtSecurityToken jwt || !jwt.Audiences.SequenceEqual(["eventstore"])) return null;
        var result = WorkloadAssertionEvaluator.Evaluate(principal, scheme, policy, null, default,
            DateTimeOffset.UtcNow, TimeSpan.Zero);
        return result.Succeeded && result.Caller == WorksTrustedEffectPolicy.WorksWorkload
            && result.Operations.SequenceEqual([EventStoreWorkloadOperations.TrustedEffect])
            && result.Bindings.Count == 0 ? result.Caller : null;
    }
}
#endif
