#if HEXALITH_WORKS_REGISTRY
using System.IdentityModel.Tokens.Jwt;
using System.Security.Cryptography;

using Hexalith.EventStore.Authentication;
using Hexalith.EventStore.Client.Reminders;
using Hexalith.EventStore.Contracts.Effects;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.EventStore.Server.Commands;
using Hexalith.EventStore.Server.Events;
using Hexalith.EventStore.Server.Pipeline.Commands;
using Hexalith.Platform.Works.Runtime;

using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.Extensions.Options;
using Microsoft.IdentityModel.Protocols;
using Microsoft.IdentityModel.Protocols.OpenIdConnect;
using Microsoft.IdentityModel.Tokens;

/// <summary>Development-only signing authority. Its ephemeral public key is scoped to the SDK delegation verifier.</summary>
internal sealed class WorksDelegationAuthority : IOptionsMonitor<JwtBearerOptions>, IDisposable
{
    private const string Issuer = "urn:hexalith:platform:works-delegation:development";
    private readonly RSA _key = RSA.Create(3072);
    private readonly SigningCredentials _credentials;
    private readonly JwtBearerOptions _verification;

    /// <summary>Creates a key for this actor host lifetime only. No human or workload bearer trusts it.</summary>
    internal WorksDelegationAuthority()
    {
        var key = new RsaSecurityKey(_key);
        key.KeyId = Base64UrlEncoder.Encode(key.ComputeJwkThumbprint());
        _credentials = new SigningCredentials(key, SecurityAlgorithms.RsaSha256);
        var metadata = new OpenIdConnectConfiguration { Issuer = Issuer };
        metadata.SigningKeys.Add(new RsaSecurityKey(_key.ExportParameters(false)) { KeyId = key.KeyId });
        _verification = new JwtBearerOptions
        {
            ConfigurationManager = new StaticConfigurationManager<OpenIdConnectConfiguration>(metadata),
        };
        // The SDK reconstructs resource validation from this shared profile. The static
        // manager above is the only key source and never performs network discovery.
        JwtBearerAuthenticationContract.Configure(_verification, new JwtBearerAuthenticationOptions
        {
            Authority = "https://works-delegation.invalid",
            Issuer = Issuer,
            Audience = JwtTrustedEffectDelegationVerifier.Audience,
            AllowedAlgorithms = [SecurityAlgorithms.RsaSha256],
        });
    }

    /// <inheritdoc/>
    JwtBearerOptions IOptionsMonitor<JwtBearerOptions>.CurrentValue => _verification;

    /// <inheritdoc/>
    JwtBearerOptions IOptionsMonitor<JwtBearerOptions>.Get(string? name)
        => name == JwtBearerDefaults.AuthenticationScheme ? _verification : throw new InvalidOperationException();

    /// <inheritdoc/>
    IDisposable? IOptionsMonitor<JwtBearerOptions>.OnChange(Action<JwtBearerOptions, string?> listener) => null;

    /// <inheritdoc/>
    public void Dispose() => _key.Dispose();

    /// <summary>Signs only an authenticated, freshly reconstructed and catalog-resolved occurrence.</summary>
    internal async Task<string?> IssueAsync(string? caller, string tenant, ReminderDelegationRequest request,
        Func<EffectIdentity, CancellationToken, Task<EventEnvelope[]>> read,
        IIdempotencyIntentAdapterRegistry adapters, CancellationToken token)
    {
        if (caller != WorksTrustedEffectPolicy.WorksWorkload || !WorksDelegationChannel.Allows(request, tenant))
            return null;
        var submission = request.Submission with { CommandPayload = [.. request.Submission.CommandPayload] };
        var history = await read(submission.Identity, token).ConfigureAwait(false);
        if (!WorksDelegationSource.Matches(history, request with { Submission = submission })) return null;

        var id = submission.Identity;
        var command = new SubmitCommand(submission.MessageId, tenant, id.TargetDomain, id.TargetAggregate,
            submission.CommandType, submission.CommandPayload, submission.MessageId, caller);
        var intent = await adapters.ResolveAsync(command, token).ConfigureAwait(false);
        token.ThrowIfCancellationRequested();
        DateTime now = DateTime.UtcNow;
        return new JwtSecurityTokenHandler().CreateEncodedJwt(new SecurityTokenDescriptor
        {
            Issuer = Issuer,
            Audience = JwtTrustedEffectDelegationVerifier.Audience,
            IssuedAt = now,
            NotBefore = now,
            Expires = now.AddSeconds(60),
            SigningCredentials = _credentials,
            TokenType = "WorkloadDelegation",
            Claims = new Dictionary<string, object>
            {
                ["jti"] = Convert.ToHexStringLower(RandomNumberGenerator.GetBytes(16)),
                ["workload"] = caller,
                ["tenant"] = tenant,
                ["purpose"] = request.Purpose,
                ["causation"] = request.CausationId,
                ["source_domain"] = id.SourceDomain,
                ["source_aggregate"] = id.SourceAggregate,
                ["source_envelope_sequence"] = id.SourceEnvelopeSequence,
                ["effect_kind"] = id.EffectKind,
                ["effect_ordinal"] = id.Ordinal,
                ["effect_id"] = EffectIdentityCodec.ComputeEffectId(id),
                ["receipt_key"] = submission.MessageId,
                ["target_domain"] = id.TargetDomain,
                ["target_aggregate"] = id.TargetAggregate,
                ["command_type"] = submission.CommandType,
                ["command_digest"] = EffectIdentityCodec.RenderDigest(SHA256.HashData(intent.CanonicalIntent)),
                ["command_payload_digest"] = EffectIdentityCodec.RenderDigest(SHA256.HashData(submission.CommandPayload)),
            },
        });
    }
}
#endif
