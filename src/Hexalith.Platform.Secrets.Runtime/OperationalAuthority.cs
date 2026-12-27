using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json.Nodes;

using Hexalith.Platform.Custody;

namespace Hexalith.Platform.Secrets.Runtime;

// One scope belongs to one authenticated invocation. No observation or permission is cached.
internal sealed class OperationalAuthority : IDaprPlatformHmacAuthority
{
    private readonly OperationalSecretsOptions _options;
    private readonly IOperationalCallerSource? _source;
    private readonly OperationalCaller? _caller;
    private readonly SecretsDaprSession _session;
    private readonly DaprHmacAuthorityAdapter _inventory;

    public OperationalAuthority(OperationalSecretsOptions options, ISecretsDaprInvoker invoker, TimeProvider clock,
        IOperationalCallerSource? source = null)
    {
        _options = options;
        _source = source;
        try { _caller = source?.Current; }
        catch (Exception) { _caller = null; }
        DaprPlatformHmacOptions h = options.Hmac;
        _session = new(invoker, h.CallTimeout, clock);
        _inventory = new(new SecretsRuntimeConfiguration
        {
            ProviderBinding = h.StoreName, HmacCredentialReference = h.CredentialReference,
            CurrentInventoryAuthorityReference = h.AuthorityReference, CallTimeout = h.CallTimeout,
        }, invoker, clock);
    }

    internal bool Current() => _caller is not null && _caller == _source?.Current && _caller.Host == _options.Host
        && SecretsProvisioning.IsReference(_caller.Tenant) && SecretsProvisioning.IsReference(_caller.Subject)
        && SecretsProvisioning.IsReference(_caller.Operation) && SecretsProvisioning.IsReference(_caller.Revision)
        && _options.IsValid(_session.Clock.GetUtcNow());

    public PlatformSigningProfile? GetCurrentProfile(string profileReference)
        => Task.Run(() => GetCurrentProfileAsync(profileReference, CancellationToken.None).AsTask()).GetAwaiter().GetResult();

    public async ValueTask<PlatformSigningProfile?> GetCurrentProfileAsync(string profileReference, CancellationToken cancellationToken)
    {
        if (!Current() || profileReference != _options.Hmac.ProfileReference) { return null; }
        PlatformSigningProfile p = _options.Hmac.ExpectedProfile;
        var request = new JsonObject { ["profileReference"] = profileReference, ["host"] = _options.Host };
        JsonObject? proof = await QueryAsync(profileReference, "query-profile", request, cancellationToken).ConfigureAwait(false);
        return proof is { Count: 10 } && SecretsProof.SameText(proof, "issuer", p.Issuer)
            && SecretsProof.SameText(proof, "audience", p.Audience) && SecretsProof.SameText(proof, "version", p.Version)
            && Utc(proof, "notBefore") == p.NotBefore && Utc(proof, "validUntil") == p.ValidUntil
            && SecretsProof.SameInteger(proof, "maximumLifetimeSeconds", (long)p.MaximumLifetime.TotalSeconds)
            && SecretsProof.SameInteger(proof, "clockSkewSeconds", (long)p.ClockSkew.TotalSeconds)
            && SecretsProof.SameInteger(proof, "rotationOverlapSeconds", (long)p.RotationOverlap.TotalSeconds)
            && SecretsProof.SameInteger(proof, "recoveryHorizonSeconds", (long)p.RecoveryHorizon.TotalSeconds)
            && SecretsProof.SameInteger(proof, "replayRetentionSeconds", (long)p.ReplayRetention.TotalSeconds)
            && Current() ? p : null;
    }

    public async ValueTask<DaprPlatformHmacInventory?> ResolveAsync(string authorityReference, PlatformHmacScope scope,
        string? version, CancellationToken cancellationToken)
    {
        if (!Current() || scope is null || !scope.IsValid || authorityReference != _options.Hmac.AuthorityReference
            || scope.Purpose switch
            {
                PlatformHmacPurpose.TrustedEnvelope or PlatformHmacPurpose.ContentDigest => scope.TenantId != _caller!.Tenant || scope.TenantId == "system",
                PlatformHmacPurpose.SecurityObservation => false,
                PlatformHmacPurpose.ReleaseManifest => version is null,
                _ => true,
            }) { return null; }

        JsonObject request = Target(scope.TenantId, scope.Purpose.ToString());
        request["requestedVersion"] = version;
        Access? access = await AuthorizeAsync(request, cancellationToken).ConfigureAwait(false);
        if (access is not { Denied: false, Binding: { Count: 10 } binding }
            || !binding.ContainsKey("retiredAt") || Utc(binding, "notBefore") is null || Utc(binding, "verifyUntil") is null
            || binding["retiredAt"] is not null && Utc(binding, "retiredAt") is null
            || SecretsProof.Text(binding, "materialSha256") is not { Length: 64 } hash || !hash.All(char.IsAsciiHexDigitLower))
        { return null; }

        var proof = (JsonObject)binding.DeepClone();
        proof["authorityReference"] = authorityReference;
        proof["tenantId"] = scope.TenantId;
        proof["purpose"] = scope.Purpose.ToString();
        proof["storeName"] = _options.Hmac.StoreName;
        proof["credentialReference"] = _options.Data.Identity;
        proof["observedAt"] = access.ObservedAt.UtcDateTime.ToString("O", CultureInfo.InvariantCulture);
        proof["validUntil"] = access.Until.UtcDateTime.ToString("O", CultureInfo.InvariantCulture);
        DaprPlatformHmacInventory? result = _inventory.Inventory(proof, scope, version);
        if (result is null) { return null; }

        // Bind both resolutions to the same immutable locator and grant without retaining the locator in the key.
        byte[] fields = PlatformCanonicalBytes.Identity([access.Revision, result.Revision, result.StoreName,
            result.CredentialReference, result.SecretReference, result.SecretVersion, result.SecretField]);
        try
        {
            string commitment = Convert.ToHexStringLower(SHA256.HashData(fields));
            return result with { Authorization = new(commitment, hash, Current) };
        }
        finally { CryptographicOperations.ZeroMemory(fields); }
    }

    internal async Task<Access?> ProviderAsync(string provider, string model, string handle, CancellationToken token)
    {
        if (!Current() || !SecretsProvisioning.IsReference(provider) || !SecretsProvisioning.IsReference(model)
            || !SecretsProvisioning.IsReference(handle)
            || await GetCurrentProfileAsync(_options.Hmac.ProfileReference, token).ConfigureAwait(false) is null)
        { return null; }
        JsonObject request = Target(_caller!.Tenant, "ProviderCredential");
        request["provider"] = provider;
        request["model"] = model;
        request["handle"] = handle;
        return await AuthorizeAsync(request, token).ConfigureAwait(false);
    }

    private JsonObject Target(string tenant, string purpose) => new()
    {
        ["host"] = _options.Host, ["caller"] = _caller!.Subject, ["callerTenant"] = _caller.Tenant,
        ["operation"] = _caller.Operation, ["callerRevision"] = _caller.Revision,
        ["tenantId"] = tenant, ["purpose"] = purpose, ["profileVersion"] = _options.Hmac.ExpectedProfile.Version,
        ["storeName"] = _options.Hmac.StoreName, ["authorityReference"] = _options.Hmac.AuthorityReference,
        ["data"] = Workload(_options.Data, "read"), ["metadata"] = Workload(_options.Metadata, "metadata-only"),
    };

    private static JsonObject Workload(OperationalWorkload workload, string permission) => new()
    {
        ["identity"] = workload.Identity, ["lease"] = workload.Lease, ["policy"] = workload.Policy, ["permission"] = permission,
    };

    // The access authority independently identifies the permitted binding. A successful inventory
    // read alone (including one made with metadata-only credentials) never confers data access.
    private async Task<Access?> AuthorizeAsync(JsonObject request, CancellationToken token)
    {
        JsonObject? grant = await QueryAsync(_options.AccessAuthority, "authorize-secret-read", request, token).ConfigureAwait(false);
        DateTimeOffset now = _session.Clock.GetUtcNow();
        if (!Current() || !Fresh(grant, now)) { return null; }
        if (grant is { Count: 3 } && SecretsProof.Text(grant, "status") is "denied" or "revoked")
        { return new(true, null, "", now, now); }
        if (grant is not { Count: 7 } || !SecretsProof.SameText(grant, "status", "authorized")
            || SecretsProof.Text(grant, "authorityRevision") is not { } revision || !SecretsProvisioning.IsReference(revision)
            || Utc(grant, "dataLeaseUntil") is not { } data || Utc(grant, "metadataLeaseUntil") is not { } metadata
            || data <= now || metadata <= now || grant["binding"] is not JsonObject expected)
        { return null; }

        JsonObject? inventory = await QueryAsync(_options.Hmac.AuthorityReference, "query-inventory", request, token).ConfigureAwait(false);
        now = _session.Clock.GetUtcNow();
        if (!Current() || !Fresh(grant, now) || !Fresh(inventory, now) || inventory is not { Count: 3 }
            || !JsonNode.DeepEquals(inventory["binding"], expected) || !SecretsProvisioning.IsReference(SecretsProof.Text(expected, "revision")))
        { return null; }
        DateTimeOffset until = new[] { data, metadata, Utc(grant, "validUntil")!.Value, Utc(inventory, "validUntil")!.Value }.Min();
        if (now >= until) { return null; }
        if (expected["secretReference"] is not null)
        {
            string? reference = SecretsProof.Text(expected, "secretReference");
            if (!SecretsProvisioning.IsReference(reference) || reference!.Split('/').Any(s => s is "" or "." or ".."
                    || s.Equals("latest", StringComparison.OrdinalIgnoreCase) || s.Equals("current", StringComparison.OrdinalIgnoreCase)
                    || !s.All(c => char.IsAsciiLetterOrDigit(c) || c is '-' or '_' or '.'))
                || !QualificationNativeVersion.IsPinned(SecretsProof.Text(expected, "secretVersion"))
                || !SecretsProvisioning.IsReference(SecretsProof.Text(expected, "secretField"))) { return null; }
        }
        return new(false, expected, revision, now, until);
    }

    private async Task<JsonObject?> QueryAsync(string app, string method, JsonObject target, CancellationToken token)
    {
        var request = (JsonObject)target.DeepClone();
        request["challenge"] = Guid.NewGuid().ToString("N");
        JsonObject? reply = (await _session.CallAsync(app, "runtime.operationalAuthority", method, request, token).ConfigureAwait(false)).Proof;
        return reply is { Count: 2 } && JsonNode.DeepEquals(reply["request"], request) ? reply["proof"] as JsonObject : null;
    }

    private static bool Fresh(JsonObject? proof, DateTimeOffset now)
        => proof is not null && Utc(proof, "observedAt") is { } at && Utc(proof, "validUntil") is { } until
            && at <= now && now < until && until - at <= TimeSpan.FromSeconds(30);

    private static DateTimeOffset? Utc(JsonObject proof, string field)
        => SecretsProof.Text(proof, field) is { } text && text.Length is 20 or >= 22 and <= 28
            && DateTimeOffset.TryParseExact(text, "yyyy-MM-dd'T'HH:mm:ss.FFFFFFF'Z'", CultureInfo.InvariantCulture,
                DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal, out DateTimeOffset value)
            && value != default ? value : null;

    internal sealed record Access(bool Denied, JsonObject? Binding, string Revision, DateTimeOffset ObservedAt, DateTimeOffset Until)
    {
        internal bool Matches(Access? other, DateTimeOffset now) => other is { Denied: false }
            && now >= ObservedAt && now >= other.ObservedAt && now < Until && now < other.Until
            && Revision == other.Revision && JsonNode.DeepEquals(Binding, other.Binding);
    }
}
