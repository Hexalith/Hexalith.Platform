#if HEXALITH_WORKS_REGISTRY
using System.IdentityModel.Tokens.Jwt;
using System.Security.Cryptography;

using Hexalith.EventStore.Authentication;
using Hexalith.EventStore.Client.Reminders;
using Hexalith.EventStore.Contracts.Effects;
using Hexalith.EventStore.Server.Commands;
using Hexalith.Platform.Works.Runtime;

using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.Extensions.Options;

/// <summary>Requires exact signed command bytes on every Registry leg in addition to SDK semantic verification.</summary>
internal sealed class WorksDelegationVerifier(IOptionsMonitor<JwtBearerOptions> authority, string tenant)
    : ITrustedEffectDelegationVerifier
{
    private readonly JwtTrustedEffectDelegationVerifier _sdk = new(authority);

    /// <inheritdoc/>
    public async Task VerifyAsync(TrustedEffectSubmission submission, TrustedEffectContext context,
        string semanticDigest, CancellationToken cancellationToken = default)
    {
        await _sdk.VerifyAsync(submission, context, semanticDigest, cancellationToken).ConfigureAwait(false);

        // Only inspect the exact JWT already authenticated by the SDK. Its semantic intent may
        // normalize distinct JSON encodings. The issuer authorized only the reconstructed bytes.
        var request = new ReminderDelegationRequest(submission, context.Workload, context.Purpose, context.CausationId);
        var jwt = new JwtSecurityTokenHandler().ReadJwtToken(context.DelegationToken);
        string digest = EffectIdentityCodec.RenderDigest(SHA256.HashData(submission.CommandPayload));
        if (!WorksDelegationChannel.Allows(request, tenant) || jwt.Header.Typ != "WorkloadDelegation"
            || !jwt.Audiences.SequenceEqual([JwtTrustedEffectDelegationVerifier.Audience])
            || jwt.ValidTo <= DateTime.UtcNow
            || !jwt.Claims.Where(c => c.Type == "command_payload_digest").Select(c => c.Value).SequenceEqual([digest]))
            throw new InvalidOperationException("Works Registry delegation differs from the authorized occurrence.");
    }
}
#endif
