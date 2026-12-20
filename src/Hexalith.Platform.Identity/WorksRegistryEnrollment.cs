namespace Hexalith.Platform.Identity;

using System.Text.Json;
using Hexalith.EventStore.Contracts.Identity;
using Microsoft.Extensions.Configuration;
using Microsoft.IdentityModel.JsonWebTokens;
using Microsoft.IdentityModel.Tokens;

/// <summary>One protected operator decision and one ready realm instance. Both consumers check the same authority.</summary>
internal sealed class WorksRegistryEnrollment
{
    internal const string Client = "works-registry-ui";
    private const string Audience = "hexalith-eventstore";
    private readonly TokenValidationParameters _validation;
    private readonly Func<Guid, Guid, string?, CancellationToken, Task<bool>> _current;
    internal Guid Realm { get; }
    private readonly DateTimeOffset _expires;
    private readonly TimeSpan _maximumLifetime;

    internal Guid Id { get; }
    internal string Subject { get; }
    internal string Tenant { get; }
    internal string Issuer { get; }
    internal IWorksRegistryAuthority? Source { get; private init; }

    internal static void RequireSettings(IConfiguration configuration, IWorksRegistryAuthority authority)
    {
        var ui = configuration.GetSection("Platform:Works:RegistryUi");
        if (ui.Value is not null || ui.GetChildren().Any(setting => setting.GetChildren().Any()
                || !(setting.Key.Equals("Enabled", StringComparison.OrdinalIgnoreCase)
                    || setting.Key.Equals("RedirectUri", StringComparison.OrdinalIgnoreCase)))
            || !ui.GetValue<bool>("Enabled") || ui["RedirectUri"] != authority.RedirectUri
            || !configuration.GetValue<bool>("Platform:Works:RegistryAdmission")
            || configuration["Platform:Works:SyntheticTenantId"] != authority.Tenant
            || configuration.GetSection("Platform:Works:ProductionProfile").Exists()
            || configuration.GetValue<bool>("Platform:FoldersProbe:Enabled")
            || configuration.GetValue<bool>("Platform:Identity:Enabled")
            || configuration.GetValue<bool>("Platform:Works:SyntheticIdentity"))
            throw Denied();
    }

    internal static WorksRegistryEnrollment FromAuthority(IWorksRegistryAuthority authority)
    {
        ArgumentNullException.ThrowIfNull(authority);
        if (authority.ExpiresAt <= DateTimeOffset.UtcNow || authority.VerificationKey is null) throw Denied();
        return new(authority.EnrollmentId, authority.RealmInstance, authority.Subject, authority.Tenant, authority.Issuer,
            authority.ExpiresAt, authority.MaximumAccessLifetime, authority.VerificationKey, authority.IsCurrentAsync)
            { Source = authority };
    }

    internal WorksRegistryEnrollment(Guid id, Guid realm, string subject, string tenant, string issuer,
        DateTimeOffset expires, TimeSpan maximumLifetime, SecurityKey signingKey, Func<Guid, Guid, string?, CancellationToken, Task<bool>> current)
    {
        if (maximumLifetime <= TimeSpan.Zero || id == Guid.Empty || realm == Guid.Empty || string.IsNullOrWhiteSpace(subject)
            || !TenantCanonicalizer.TryCanonicalize(tenant, out string canonical) || canonical != tenant
            || !tenant.StartsWith("sdk415-tree-", StringComparison.Ordinal)
            || !Uri.TryCreate(issuer, UriKind.Absolute, out Uri? uri) || uri.Scheme is not ("http" or "https")
            || uri.Host != "127.0.0.1" || uri.UserInfo.Length != 0 || uri.Port == 0
            || issuer != uri.GetLeftPart(UriPartial.Authority) + "/realms/hexalith-local")
            throw Denied();
        Id = id;
        Subject = subject;
        Tenant = tenant;
        Issuer = issuer;
        Realm = realm;
        _expires = expires;
        _maximumLifetime = maximumLifetime;
        _current = current ?? throw Denied();
        _validation = new TokenValidationParameters
        {
            ValidateIssuerSigningKey = true, IssuerSigningKey = signingKey, RequireSignedTokens = true,
            ValidAlgorithms = [SecurityAlgorithms.RsaSha256], ValidateIssuer = true, ValidIssuer = issuer,
            ValidateAudience = true, ValidAudience = Audience, IgnoreTrailingSlashWhenValidatingAudience = false,
            RequireExpirationTime = true, ValidateLifetime = true, ClockSkew = TimeSpan.Zero,
            IncludeTokenOnFailedValidation = false, LogValidationExceptions = false,
        };
    }

    internal static InvalidOperationException Denied() => new("Registry access unavailable.");

    internal async Task RequireCurrentAsync(string? tokenId, CancellationToken cancellation)
    {
        cancellation.ThrowIfCancellationRequested();
        if (_expires <= DateTimeOffset.UtcNow
            || !await _current(Id, Realm, tokenId, cancellation).WaitAsync(cancellation).ConfigureAwait(false)
            || _expires <= DateTimeOffset.UtcNow)
            throw Denied();
        cancellation.ThrowIfCancellationRequested();
    }

    // The gateway also checks against the run key. An older realm can have exactly the same issuer URL.
    internal async Task<bool> AcceptsAsync(JsonWebToken token, CancellationToken cancellation)
    {
        await ValidateAsync(token.EncodedToken, cancellation).ConfigureAwait(false);
        return true;
    }

    internal async Task<string> ValidateAsync(string value, CancellationToken cancellation)
    {
        var jwt = await ValidateClaimsAsync(value).ConfigureAwait(false);
        await RequireCurrentAsync(jwt.Id, cancellation).ConfigureAwait(false);
        if (jwt.ValidTo <= DateTime.UtcNow) throw Denied();
        return jwt.Id;
    }

    // The confidential exchange must validate a candidate before publishing its ID.
    // This check alone never authorizes an incoming request.
    internal async Task<JsonWebToken> ValidateClaimsAsync(string value)
    {
        if (value.Length is 0 or > 32768 || value.Any(c => !char.IsAsciiLetterOrDigit(c) && c is not ('.' or '-' or '_')))
            throw Denied();
        var result = await new JsonWebTokenHandler().ValidateTokenAsync(value, _validation).ConfigureAwait(false);
        if (!result.IsValid || result.SecurityToken is not JsonWebToken jwt || jwt.IsEncrypted
            || jwt.Issuer != Issuer || jwt.Subject != Subject || string.IsNullOrWhiteSpace(jwt.Id)
            || jwt.IssuedAt == DateTime.MinValue || jwt.IssuedAt > DateTime.UtcNow || jwt.ValidTo <= jwt.IssuedAt
            || jwt.ValidTo - jwt.IssuedAt > _maximumLifetime)
            throw Denied();

        using var document = JsonDocument.Parse(Base64UrlEncoder.DecodeBytes(jwt.EncodedPayload),
            new JsonDocumentOptions { AllowDuplicateProperties = false, MaxDepth = 8 });
        JsonElement claims = document.RootElement;
        foreach (var claim in claims.EnumerateObject())
        {
            // An unrecognized origin, privilege, alias or exchange claim requires a new review.
            if (claim.Name is not ("iss" or "sub" or "aud" or "azp" or "exp" or "iat" or "nbf" or "jti" or "typ"
                or "sid" or "session_state" or "auth_time" or "acr" or "nonce" or "scope" or "allowed-origins"
                or "eventstore:surface" or "eventstore:tenant" or "eventstore:domain" or "eventstore:permission"))
                throw Denied();
        }
        if (claims.GetProperty("typ").GetString() != "Bearer" || claims.GetProperty("azp").GetString() != Client
            || claims.GetProperty("eventstore:surface").GetString() != "ui"
            || claims.GetProperty("eventstore:tenant").GetString() != Tenant
            || claims.TryGetProperty("scope", out var scope) && scope.GetString() is not ("" or "openid")
            || !Exact(claims.GetProperty("aud"), Audience)
            || !Exact(claims.GetProperty("eventstore:domain"), "work", "work-tree")
            || !Exact(claims.GetProperty("eventstore:permission"),
                "CreateWorkItem", "AssignWorkItem", "ClaimWorkItem", "RequestChild", "StreamRead"))
            throw Denied();

        return jwt;
    }

    private static bool Exact(JsonElement claim, params string[] expected)
    {
        if (claim.ValueKind == JsonValueKind.String) return expected.Length == 1 && claim.GetString() == expected[0];
        return claim.ValueKind == JsonValueKind.Array && claim.GetArrayLength() == expected.Length
            && expected.ToHashSet(StringComparer.Ordinal).SetEquals(claim.EnumerateArray().Select(c => c.GetString()!));
    }
}
