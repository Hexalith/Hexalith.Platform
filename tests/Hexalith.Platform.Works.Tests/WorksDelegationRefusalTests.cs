#if HEXALITH_WORKS_REGISTRY
namespace Hexalith.Platform.Works.Tests;

using System.IdentityModel.Tokens.Jwt;
using System.Security.Cryptography;

using Hexalith.EventStore.Authentication;
using Hexalith.EventStore.Contracts.Effects;

using Hexalith.EventStore.ServiceDefaults.Authentication;

using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Options;
using Microsoft.IdentityModel.Protocols;
using Microsoft.IdentityModel.Protocols.OpenIdConnect;
using Microsoft.IdentityModel.Tokens;
using Shouldly;

/// <summary>Negative-only SDK tests. No fixture key, token or options instance enters a host or the local pipe.</summary>
public sealed class WorksDelegationRefusalTests
{
    [Theory]
    [InlineData("wrong-audience")]
    [InlineData("expired")]
    [InlineData("missing-authority")]
    public async Task DeniesIndependentlySignedInvalidDelegation(string defect)
    {
        const string issuer = "urn:isolated:negative";
        using RSA rsa = RSA.Create(2048);
        var publicKey = new RsaSecurityKey(rsa.ExportParameters(false)) { KeyId = "negative" };
        var metadata = new OpenIdConnectConfiguration { Issuer = issuer };
        metadata.SigningKeys.Add(publicKey);
        var services = new ServiceCollection();
        services.Configure<JwtBearerOptions>(JwtBearerDefaults.AuthenticationScheme, options =>
        {
            if (defect != "missing-authority")
                options.ConfigurationManager = new StaticConfigurationManager<OpenIdConnectConfiguration>(metadata);
            JwtBearerAuthenticationContract.Configure(options, new JwtBearerAuthenticationOptions
            {
                Authority = "https://negative.invalid",
                Issuer = issuer,
                Audience = JwtTrustedEffectDelegationVerifier.Audience,
                AllowedAlgorithms = [SecurityAlgorithms.RsaSha256],
            });
        });
        using var provider = services.BuildServiceProvider();
        var verifier = new JwtTrustedEffectDelegationVerifier(provider.GetRequiredService<IOptionsMonitor<JwtBearerOptions>>());
        var id = new EffectIdentity("tenant-alpha", "work-tree", "registry", 1, EffectKindCatalog.Registry, "work", "work-001", 0);
        string receipt = EffectIdentityCodec.ComputeMessageId(id);
        var submission = new TrustedEffectSubmission(id, "AdmitChild", [], receipt, receipt);
        DateTime issued = DateTime.UtcNow.AddMinutes(defect == "expired" ? -5 : 0);
        string token = new JwtSecurityTokenHandler().CreateEncodedJwt(new SecurityTokenDescriptor
        {
            Issuer = issuer,
            Audience = defect == "wrong-audience" ? "eventstore" : JwtTrustedEffectDelegationVerifier.Audience,
            IssuedAt = issued,
            NotBefore = issued,
            Expires = issued.AddSeconds(60),
            SigningCredentials = new SigningCredentials(new RsaSecurityKey(rsa) { KeyId = "negative" }, SecurityAlgorithms.RsaSha256),
            TokenType = "WorkloadDelegation",
            Claims = new Dictionary<string, object>
            {
                ["workload"] = "works", ["tenant"] = id.Tenant, ["purpose"] = "works.registry-admit",
                ["causation"] = "message-1", ["source_domain"] = id.SourceDomain, ["source_aggregate"] = id.SourceAggregate,
                ["source_envelope_sequence"] = id.SourceEnvelopeSequence, ["effect_kind"] = id.EffectKind,
                ["effect_ordinal"] = id.Ordinal, ["effect_id"] = EffectIdentityCodec.ComputeEffectId(id),
                ["receipt_key"] = receipt, ["target_domain"] = id.TargetDomain, ["target_aggregate"] = id.TargetAggregate,
                ["command_type"] = submission.CommandType, ["command_digest"] = "digest",
            },
        });
        var context = new TrustedEffectContext("works", "works.registry-admit", "message-1", token);
        Task Verify() => verifier.VerifyAsync(submission, context, "digest", TestContext.Current.CancellationToken);
        if (defect == "wrong-audience") await Should.ThrowAsync<SecurityTokenInvalidAudienceException>(Verify);
        else if (defect == "expired") await Should.ThrowAsync<SecurityTokenExpiredException>(Verify);
        else (await Should.ThrowAsync<InvalidOperationException>(Verify)).Message.ShouldContain("authority is not configured");
    }
}
#endif
