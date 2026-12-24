namespace Hexalith.Platform.Composition;

using System.Net;
using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using Hexalith.Builds.Tooling.Manifest;
using Hexalith.Builds.Tooling.ReleaseRecords;
using Hexalith.EventStore.Contracts.Identity;
using Hexalith.EventStore.ServiceDefaults.Authentication;

/// <summary>Value-free initial staging import and create-only application registration.</summary>
public sealed partial class PlatformStagingRealm
{
    private readonly JsonElement _registration;

    private PlatformStagingRealm(JsonObject bootstrap, JsonArray clients, RecordReference release)
    {
        Release = release;
        _registration = JsonSerializer.SerializeToElement(clients);
        // Bind the selected workloads and their scopes as well as the later client requests.
        // Compute this over the templates, before adding the digest or resolving any secrets.
        byte[] digest = SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(new { bootstrap, clients }));
        bootstrap["attributes"]!["platform.registrationDigest"] = "sha256:" + Convert.ToHexStringLower(digest);
        Bootstrap = JsonSerializer.SerializeToElement(bootstrap);
    }

    /// <summary>Initial realm, workload grants and policies. Never replace an existing realm with this import.</summary>
    public JsonElement Bootstrap { get; }
    internal RecordReference Release { get; }
    internal JsonElement Registrations => _registration;

    /// <summary>Bind the selected module principals to the release's version of the shared contract.</summary>
    public static PlatformStagingRealm Prepare(VerifiedRecord<ReleaseRecord> release, IEnumerable<PlatformModuleDeclaration> declarations,
        Uri issuer, string syntheticTenantId, string syntheticUiCallback)
    {
        ArgumentNullException.ThrowIfNull(release);
        ArgumentNullException.ThrowIfNull(declarations);
        ArgumentNullException.ThrowIfNull(issuer);
        PlatformRealmContract contract = PlatformRealmContract.Load();
        if (release.Record.Payload.RealmContractVersion != contract.Model.Schema)
            throw new InvalidDataException("Staging requires the release-bound realm contract.");
        RequireIssuer(issuer);
        if (!TenantCanonicalizer.TryCanonicalize(syntheticTenantId, out string tenant) || tenant != syntheticTenantId)
            throw new InvalidDataException("Expected a canonical synthetic tenant.");
        string callback;
        try { callback = Identity.WorksRegistryRedirect.Require(syntheticUiCallback); }
        catch (InvalidDataException) { throw new InvalidDataException("Staging requires one canonical HTTPS synthetic UI callback."); }
        var selected = contract.SelectClients(PlatformRealmContract.SelectDeclarations(declarations));
        if (!selected.Any(c => c.Id == "eventstore" && c.TokenExchange)
            || selected.Any(c => c.BoundOperations is not null || c.Id != "eventstore" && c.TokenExchange))
            throw new InvalidDataException("Staging requires the gateway and cannot import Development binding grants.");

        var model = contract.Model with { Realm = issuer.Segments[^1] };
        JsonObject root = PlatformLocalRealm.BuildImport(model, selected, issuer, tenant);
        root["sslRequired"] = "all";
        JsonObject attributes = root["attributes"]!.AsObject();
        attributes["platform.realmContractVersion"] = model.Schema;
        attributes["platform.releaseDigest"] = release.Digest;
        attributes["platform.stagingTenantLifecycle"] = "true";

        // Keep service-account role and scope mappings together in the initial import.
        // The dedicated registration client needs no user or role administration.
        JsonArray bootstrapClients = root["clients"]!.AsArray();
        JsonObject agent = bootstrapClients.Single(c => c!["clientId"]!.GetValue<string>() == "mcpcli")!.AsObject();
        bootstrapClients.Remove(agent);
        foreach (JsonNode? item in bootstrapClients)
        {
            string id = item!["clientId"]!.GetValue<string>();
            item["secret"] = "${HEXALITH_STAGING_SECRET_" + id.ToUpperInvariant().Replace('-', '_') + "}";
        }

        JsonArray registrations = new(agent);
        foreach (string surface in model.Classes.Keys.Order(StringComparer.Ordinal))
        {
            // Derive from the grant-free PKCE client, never from a privileged workload or human UI.
            JsonObject client = agent.DeepClone().AsObject();
            client["clientId"] = "synthetic-" + surface;
            client["publicClient"] = model.Classes[surface] == "public";
            client["serviceAccountsEnabled"] = surface == "service";
            client["standardFlowEnabled"] = surface != "service";
            if (surface != "agent") client["clientAuthenticatorType"] = "client-secret";
            if (surface == "ui") client["redirectUris"] = new JsonArray(callback);
            if (surface == "service")
            {
                client["redirectUris"] = new JsonArray();
                client["attributes"]!.AsObject().Remove("pkce.code.challenge.method");
            }

            JsonArray mappers = client["protocolMappers"]!.AsArray();
            mappers.Single(m => m!["name"]!.GetValue<string>() == RouteCatalogSurfacePolicy.ClaimType)!
                ["config"]!["claim.value"] = surface;
            mappers.Add(PlatformOwnerServices.Claim("eventstore:synthetic", "true"));
            mappers.Add(PlatformOwnerServices.Claim("eventstore:tenant", tenant));
            registrations.Add(client);
        }

        return new(root, registrations, release.Reference);
    }

    internal static void RequireIssuer(Uri issuer)
    {
        if (!issuer.IsAbsoluteUri || issuer.Scheme != Uri.UriSchemeHttps || issuer.UserInfo.Length != 0
            || issuer.Port == 0 || !StagingPath().IsMatch(issuer.AbsolutePath)
            || issuer.OriginalString != issuer.GetLeftPart(UriPartial.Path))
            throw new InvalidDataException("Expected the canonical HTTPS staging issuer.");
    }

    [GeneratedRegex(@"\A/realms/(?:[a-z][a-z0-9]*-)*staging\z", RegexOptions.CultureInvariant)]
    private static partial Regex StagingPath();

    /// <summary>Register applications once with a dedicated, authenticated staging client.</summary>
    /// <remarks>The caller owns the private admin endpoint, no-redirect transport, staging lock and
    /// authorization. A partial failure requires explicit reconciliation. Never overwrite a client.</remarks>
    public async Task RegisterClientsAsync(HttpClient management, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(management);
        string path = "/admin/realms/" + Bootstrap.GetProperty("realm").GetString();
        if (management.BaseAddress is not { } address || address.Scheme != Uri.UriSchemeHttps
            || address.UserInfo.Length != 0 || address.Port == 0
            || address.OriginalString != address.GetLeftPart(UriPartial.Authority) + path + "/")
            throw new InvalidDataException("Expected a private HTTPS administration endpoint for this staging realm.");

        using HttpResponseMessage read = await management.GetAsync(path, cancellationToken).ConfigureAwait(false);
        if (read.StatusCode != HttpStatusCode.OK)
            throw new HttpRequestException("Staging realm readback refused.", null, read.StatusCode);
        using var realm = JsonDocument.Parse(await read.Content.ReadAsByteArrayAsync(cancellationToken).ConfigureAwait(false),
            new JsonDocumentOptions { AllowDuplicateProperties = false });
        foreach (var client in RegistrationFor(realm.RootElement).EnumerateArray())
        {
            using var created = await management.PostAsJsonAsync("clients", client, cancellationToken).ConfigureAwait(false);
            if (created.StatusCode != HttpStatusCode.Created)
                throw new HttpRequestException("Staging client creation refused. Reconcile before continuing.", null, created.StatusCode);
        }
    }

    /// <summary>Return individual create requests only after reading back the exact initial binding.</summary>
    public JsonElement RegistrationFor(JsonElement currentRealm)
    {
        if (currentRealm.ValueKind != JsonValueKind.Object
            || !currentRealm.TryGetProperty("attributes", out JsonElement actual) || actual.ValueKind != JsonValueKind.Object
            || actual.TryGetProperty("platform.closedBootstrap", out _)
            || !Bootstrap.GetProperty("attributes").EnumerateObject().All(p => actual.TryGetProperty(p.Name, out var value)
                && JsonElement.DeepEquals(p.Value, value))
            || !new[] { "realm", "enabled", "sslRequired", "registrationAllowed", "eventsEnabled", "adminEventsEnabled",
                "adminEventsDetailsEnabled", "revokeRefreshToken", "refreshTokenMaxReuse", "ssoSessionIdleTimeout", "ssoSessionMaxLifespan" }
                .All(name => currentRealm.TryGetProperty(name, out var value) && JsonElement.DeepEquals(Bootstrap.GetProperty(name), value)))
            throw new InvalidDataException("Staging realm readback does not match the initial release.");
        return _registration;
    }
}
