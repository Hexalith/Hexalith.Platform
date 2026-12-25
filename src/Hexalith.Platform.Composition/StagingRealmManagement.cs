namespace Hexalith.Platform.Composition;

using System.Net;
using System.Net.Http.Headers;
using System.Text.Json;
using System.Text.Json.Nodes;
using Hexalith.Builds.Tooling.ReleaseRecords;
using Microsoft.IdentityModel.JsonWebTokens;
using Microsoft.IdentityModel.Tokens;

/// <summary>Private Administrator receipt. The issuer and private HTTPS origin may differ.</summary>
public sealed record StagingRealmTarget(Uri Issuer, Uri PrivateOrigin, string RealmId, string ManagerId, string ServiceAccountId);

/// <summary>Value-free proposal for at most one mutation. Null method means no pending change.</summary>
public sealed record StagingRealmReadback(StagingRealmTarget Target, string SettingsDigest, string? RegistrationDigest,
    string? Method, string? Path, string? BodyDigest);

/// <summary>Independent authorization of the exact proposal, including the current verified lock and effective fence.</summary>
public sealed record StagingRealmPermit(StagingRealmReadback Approved, VerifiedRecord<AttemptRecord> Holder,
    long Epoch, bool Fenced, DateTimeOffset ExpiresUtc);

/// <summary>One staging-only manager session. No realm creation, activation, deletion or credential delivery.</summary>
public sealed partial class StagingRealmManagement : IDisposable
{
    public const string Manager = "platform-staging-manager";
    public static IReadOnlyList<string> Roles { get; } =
        Array.AsReadOnly<string>(["manage-clients", "manage-realm", "manage-users", "view-identity-providers"]);
    private static readonly string[] BuiltIns = ["account", "account-console", "admin-cli", "broker", "security-admin-console"];
    private readonly StagingRealmTarget _target;
    private readonly HttpClient _client;
    private readonly string _admin;
    private int _writing;

    /// <summary>Human creation input only. Contains no manager, applications, credentials or grants.</summary>
    public static JsonElement ClosedSeed(Uri issuer)
    {
        ArgumentNullException.ThrowIfNull(issuer);
        PlatformStagingRealm.RequireIssuer(issuer);
        return JsonSerializer.SerializeToElement(new
        {
            realm = issuer.Segments[^1], enabled = false, registrationAllowed = false, sslRequired = "all",
            attributes = new { frontendUrl = issuer.GetLeftPart(UriPartial.Authority) },
            clients = BuiltIns.Select(clientId => new { clientId, enabled = false, standardFlowEnabled = false,
                directAccessGrantsEnabled = false, fullScopeAllowed = false }),
            clientScopes = new[] { PlatformLocalRealm.BasicScope() },
            defaultDefaultClientScopes = Array.Empty<string>(), defaultOptionalClientScopes = Array.Empty<string>(),
            eventsListeners = Array.Empty<string>(),
        });
    }

    /// <summary>Human enrollment input while the realm is disabled. Assign Roles on both sides separately.</summary>
    public static JsonElement ManagerClient => JsonSerializer.SerializeToElement(new
    {
        clientId = Manager, enabled = true, protocol = "openid-connect", clientAuthenticatorType = "client-secret",
        serviceAccountsEnabled = true, standardFlowEnabled = false, directAccessGrantsEnabled = false,
        implicitFlowEnabled = false, publicClient = false, fullScopeAllowed = false, redirectUris = Array.Empty<string>(),
        attributes = new JsonObject
        {
            ["backchannel.logout.session.required"] = "true",
            ["backchannel.logout.revoke.offline.tokens"] = "false",
        },
        defaultClientScopes = new[] { "basic" }, optionalClientScopes = Array.Empty<string>(),
        protocolMappers = new[]
        {
            ManagementAudience(),
            PlatformOwnerServices.Mapper("realm roles", "oidc-usermodel-client-role-mapper", new()
            {
                ["usermodel.clientRoleMapping.clientId"] = "realm-management",
                ["claim.name"] = "resource_access.realm-management.roles", ["jsonType.label"] = "String",
                ["multivalued"] = "true", ["access.token.claim"] = "true",
            }),
        },
    });

    private static JsonObject ManagementAudience()
    {
        var mapper = PlatformLocalRealm.AudienceMapper("realm-management", true);
        mapper["config"]!["userinfo.token.claim"] = "false";
        return mapper;
    }

    private StagingRealmManagement(StagingRealmTarget target, HttpMessageHandler handler)
    {
        PlatformStagingRealm.RequireIssuer(target.Issuer);
        var origin = target.PrivateOrigin;
        Require(origin.IsAbsoluteUri && origin.Scheme == Uri.UriSchemeHttps && origin.Port != 0 && origin.UserInfo.Length == 0
            && origin.OriginalString == origin.GetLeftPart(UriPartial.Authority) + "/"
            && IsId(target.RealmId) && IsId(target.ManagerId) && IsId(target.ServiceAccountId));
        _target = target;
        _admin = "/admin" + target.Issuer.AbsolutePath;
        _client = new(handler) { BaseAddress = origin, Timeout = TimeSpan.FromSeconds(10), MaxResponseContentBufferSize = 1024 * 1024 };
        _client.DefaultRequestHeaders.ConnectionClose = true;
    }

    /// <summary>Exchange the custodian's job credential only on the approved private TLS path.</summary>
    public static Task<StagingRealmManagement> ConnectAsync(StagingRealmTarget target, string secret, CancellationToken token)
    {
        ArgumentNullException.ThrowIfNull(target);
        return ConnectAsync(target, secret, new HttpClientHandler { AllowAutoRedirect = false, UseCookies = false, UseProxy = false }, token);
    }

    internal static async Task<StagingRealmManagement> ConnectAsync(StagingRealmTarget target, string secret,
        HttpMessageHandler handler, CancellationToken token)
    {
        var session = new StagingRealmManagement(target, handler);
        try
        {
            Require(!string.IsNullOrWhiteSpace(secret));
            string oidc = target.Issuer.AbsolutePath + "/protocol/openid-connect/";
            var keys = await session.ReadAsync(oidc + "certs", token).ConfigureAwait(false);
            using var form = new FormUrlEncodedContent(new Dictionary<string, string>
            {
                ["grant_type"] = "client_credentials", ["client_id"] = Manager, ["client_secret"] = secret,
            });
            using var response = await session._client.PostAsync(oidc + "token", form, token).ConfigureAwait(false);
            JsonElement result = await ReadJsonAsync(response, token).ConfigureAwait(false);
            // The management client uses client credentials and only the unadvertised basic scope.
            Require(!result.TryGetProperty("refresh_token", out _) && HasNoScope(result));
            string bearer = result.GetProperty("access_token").GetString()!;
            var validation = await new JsonWebTokenHandler().ValidateTokenAsync(bearer, new TokenValidationParameters
            {
                ValidIssuer = target.Issuer.AbsoluteUri, ValidAudience = "realm-management",
                IssuerSigningKeys = new JsonWebKeySet(keys.GetRawText()).GetSigningKeys(),
                ValidateIssuerSigningKey = true, ValidAlgorithms = [SecurityAlgorithms.RsaSha256], ClockSkew = TimeSpan.Zero,
            }).ConfigureAwait(false);
            Require(validation.IsValid);
            var claims = Parse(Base64UrlEncoder.DecodeBytes(bearer.Split('.')[1]));
            Require(claims.GetProperty("azp").GetString() == Manager && claims.GetProperty("sub").GetString() == target.ServiceAccountId
                && claims.GetProperty("aud").GetString() == "realm-management" && claims.GetProperty("typ").GetString() == "Bearer"
                && HasNoScope(claims) && !claims.TryGetProperty("realm_access", out _) && !claims.EnumerateObject().Any(p => p.Name.StartsWith("eventstore:", StringComparison.Ordinal))
                && claims.GetProperty("resource_access").EnumerateObject().Count() == 1
                && claims.GetProperty("resource_access").GetProperty("realm-management").GetProperty("roles").EnumerateArray()
                    .Select(v => v.GetString()).Order(StringComparer.Ordinal).SequenceEqual(Roles));
            session._client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", bearer);
            return session;
        }
        catch
        {
            session.Dispose();
            throw;
        }
    }

    /// <summary>With no plan, require the original, empty handoff. Always read only.</summary>
    public async Task<StagingRealmReadback> InspectAsync(PlatformStagingRealm? plan, CancellationToken token) =>
        (await ObserveAsync(plan, token).ConfigureAwait(false)).Receipt;

    /// <summary>Re-read before dispatch. The caller must consult the live attempt store and fence for this
    /// exact intent. A refusal or uncertain response ends this operation. Never retry automatically.</summary>
    public async Task<StagingRealmReadback> ApplyNextAsync(PlatformStagingRealm plan, StagingRealmReadback approved,
        RecordReference attempt, string operationsDefinitionsDigest,
        Func<StagingRealmReadback, CancellationToken, Task<StagingRealmPermit>> authorize, CancellationToken token)
    {
        ArgumentNullException.ThrowIfNull(plan);
        ArgumentNullException.ThrowIfNull(approved);
        ArgumentNullException.ThrowIfNull(authorize);
        Require(approved.Target == _target && approved.Method is not null);
        // A failed session remains read-only. Reconciliation needs a fresh grant.
        Require(Interlocked.Exchange(ref _writing, 1) == 0);
        var (current, body, completed, identities) = await ObserveAsync(plan, token).ConfigureAwait(false);
        Require(current == approved);
        using var request = new HttpRequestMessage(new HttpMethod(current.Method!), current.Path)
        {
            Content = new ByteArrayContent(body!) { Headers = { ContentType = new("application/json") } },
        };
        var permit = await authorize(current, token).ConfigureAwait(false);
        var now = DateTimeOffset.UtcNow;
        var signed = permit.Holder.Record;
        var operation = signed.Payload;
        Require(permit.Approved == current && permit.Fenced && permit.ExpiresUtc > now
            && permit.Holder.Reference == attempt && signed.Environment == "staging"
            && operation is { AttemptKind: "realm-contract", Outcome: "in-progress", RenderMode: "normal" }
            && operation.Release == plan.Release && operation.LockEpoch == permit.Epoch && permit.Epoch > 0
            && operation.EnvironmentCurrent.OperationsDefinitionsDigest == operationsDefinitionsDigest
            && operation.EnvironmentCurrent.Hostnames.Contains(_target.Issuer.Host, StringComparer.Ordinal)
            && signed.RecordedUtc <= now && now < operation.MaximumLifetimeUtc
            && operation.FirstMutationUtc is { } start && start < operation.PreMutationDeadlineUtc
            && operation.RolloutDeadlineUtc - start == TimeSpan.FromMinutes(10) && now < operation.RolloutDeadlineUtc);
        using var response = await _client.SendAsync(request, token).ConfigureAwait(false);
        bool mapping = current.Path!.Contains("-mappings/", StringComparison.Ordinal);
        CheckStatus(response, current.Method == "PUT" || mapping ? HttpStatusCode.NoContent : HttpStatusCode.Created);
        var (after, _, progress, observed) = await ObserveAsync(plan, token).ConfigureAwait(false);
        Require(progress == completed + 1 && identities.IsSubsetOf(observed));
        Volatile.Write(ref _writing, 0);
        return after;
    }

    public void Dispose() => _client.Dispose();

    private async Task<JsonElement> ReadAsync(string path, CancellationToken token)
    {
        using var response = await _client.GetAsync(path, token).ConfigureAwait(false);
        return await ReadJsonAsync(response, token).ConfigureAwait(false);
    }

    private static async Task<JsonElement> ReadJsonAsync(HttpResponseMessage response, CancellationToken token)
    {
        CheckStatus(response, HttpStatusCode.OK);
        return Parse(await response.Content.ReadAsByteArrayAsync(token).ConfigureAwait(false));
    }

    private static JsonElement Parse(byte[] bytes) =>
        JsonElement.Parse(bytes, new JsonDocumentOptions { AllowDuplicateProperties = false });

    private static void CheckStatus(HttpResponseMessage response, HttpStatusCode expected)
    {
        if (response.StatusCode != expected)
            throw new HttpRequestException("Staging operation refused. Reconcile before continuing.", null, response.StatusCode);
    }

    private static bool HasNoScope(JsonElement value) =>
        !value.TryGetProperty("scope", out var scope) || (scope.ValueKind == JsonValueKind.String && scope.GetString() == "");

    private static bool IsId(string id) => Guid.TryParseExact(id, "D", out var value) && value.ToString("D") == id && value != Guid.Empty;

    private static void Require(bool condition)
    {
        if (!condition) throw new InvalidDataException("Staging handoff or authority mismatch. Reconcile before continuing.");
    }
}
