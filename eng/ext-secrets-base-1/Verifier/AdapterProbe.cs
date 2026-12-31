using System.Text;
using System.Text.Json;
using Hexalith.Agents.Server.Ports;
using Hexalith.Platform.Custody;
using static SecretsVerifier.Checks;

namespace SecretsVerifier;

/// <summary>One ordered campaign. Holds only the delivery and recorded digests needed across rotations.</summary>
internal sealed class AdapterProbe(Plan plan)
{
    private readonly Dictionary<string, string> _handles = [];
    private TrustedEnvelope? _original;
    private readonly Dictionary<string, PlatformHmacResult> _digests = [];

    /// <summary>Runs a single reviewed operation using the actual scoped Platform services.</summary>
    internal async Task<JsonObject> RunAsync(JsonNode step, IServiceProvider scope, JsonNode vector, CancellationToken token)
    {
        string scenario = step.Text("scenario"), slot = step.Text("tenant"), operation = step.Text("operation");
        string tenant = plan.Slot("tenants", slot), expected = step.Text("expected");
        var auth = scope.GetRequiredService<TrustedEnvelopeAuthenticator>();
        var keys = scope.GetRequiredService<IPlatformHmacKeyProvider>();
        var hmac = scope.GetRequiredService<PlatformHmacService>();
        var clock = scope.GetRequiredService<TimeProvider>();
        var profile = plan.Profile;
        var identity = new TrustedEnvelopeIdentity(1, profile.Version, profile.Issuer,
            new(TrustedPrincipalKind.Administrator, tenant, "probe-subject", null, null, "admin", null, null, null, null),
            "command", "family", tenant, "resource", "correlation", "cause", ["first", "é😀"], "fingerprint", "digest-1", profile.Audience, "logical");
        var delivery = new PlatformHmacScope(tenant, PlatformHmacPurpose.TrustedEnvelope);
        var digest = new PlatformHmacScope(tenant, PlatformHmacPurpose.ContentDigest);
        var result = new JsonObject();
        var envelopeVersions = plan.Versions[slot + ".TrustedEnvelope"]!;
        var digestVersions = plan.Versions[slot + ".ContentDigest"]!;
        string actual;
        async Task<TrustedEnvelope> IssueAsync(bool rotated = false)
        {
            var issued = await auth.IssueAsync(identity, TimeSpan.FromSeconds(300), token);
            var d = issued.Envelope ?? throw new Refusal("issue");
            Require(issued.Status == CustodyStatus.Succeeded && d.SigningKeyVersion == envelopeVersions.Text(rotated ? "next" : "current")
                && d.ExpiresAt - d.IssuedAt == TimeSpan.FromSeconds(300) && Digest(d.Tag)
                && JsonSerializer.Serialize(d.Identity) == JsonSerializer.Serialize(identity)
                && (await auth.VerifyAsync(d, identity, token)).Status == CustodyStatus.Succeeded, "delivery");
            // Only a commitment to the delivery leaves the worker for independent comparison.
            result["delivery"] = Hash(JsonSerializer.Serialize(d));
            return d;
        }
        async Task<CustodyStatus> ResolveAsync(PlatformHmacScope keyScope, string version)
        {
            var resolution = await keys.ResolveAsync(keyScope, version, token);
            using var key = resolution.Key;
            if (resolution.Status == CustodyStatus.Succeeded)
            {
                Require(key != null && key.Scope == keyScope && key.Metadata.Version == version
                    && key.Metadata.State == PlatformHmacKeyState.Retained
                    && (int)(clock.GetUtcNow() - key.Metadata.RetiredAt!.Value).TotalSeconds == 599, "overlap");
            }
            return resolution.Status;
        }
        Task<PlatformHmacResult> ComputeAsync(PlatformHmacScope target, string? version = null)
            => hmac.DigestAsync(target, ["probe-content", null, "é"], version, token);

        switch (operation)
        {
            case "profile":
                if (scenario == "current") { _original = await IssueAsync(); actual = "Succeeded"; }
                else
                {
                    actual = (await auth.IssueAsync(identity, profile.MaximumLifetime, token)).Status.ToString();
                    Require((await auth.VerifyAsync(_original!, identity, token)).Status == CustodyStatus.StaleProfile, "verify-profile");
                }
                break;
            case "delivery":
                if (scenario == "lifetime300") { _original = await IssueAsync(); actual = "Succeeded"; break; }
                if (scenario is "lifetime301" or "lifetime0")
                {
                    actual = (await auth.IssueAsync(identity, TimeSpan.FromSeconds(scenario == "lifetime0" ? 0 : 301), token)).Status.ToString();
                    var invalid = Timed(vector, _original!, scenario, clock.GetUtcNow());
                    Require((await auth.VerifyAsync(invalid, identity, token)).Status == CustodyStatus.Invalid, "duration");
                    break;
                }
                var original = _original!;
                var altered = scenario switch
                {
                    "future30" or "future31" or "expiry" => Timed(vector, original, scenario, clock.GetUtcNow()),
                    "wrongAudience" => original with { Identity = identity with { Audience = "other" } },
                    "identity" => original with { Identity = identity with { IdempotencyTuple = ["é😀", "first"] } },
                    "fingerprint" => original with { Identity = identity with { PayloadFingerprint = "changed" } },
                    "issued" => original with { IssuedAt = original.IssuedAt.AddTicks(1) },
                    "expires" => original with { ExpiresAt = original.ExpiresAt.AddTicks(-1) },
                    "nonce" => original with { DeliveryNonce = "another" },
                    "first" => original with { Tag = Flip(original.Tag, 0) },
                    "last" => original with { Tag = Flip(original.Tag, 63) },
                    "truncated" => original with { Tag = original.Tag[..^2] },
                    _ => throw new Refusal("delivery-case"),
                };
                actual = (await auth.VerifyAsync(altered, identity, token)).Status.ToString();
                break;
            case "rotate-envelope":
                if (scenario == "rotate") { actual = (await auth.VerifyAsync(_original!, identity, token)).Status.ToString(); }
                else if (scenario == "redispatch")
                {
                    var prior = _original!;
                    var next = await IssueAsync(true);
                    Require(next.IssuedAt > prior.IssuedAt && next.IssuedAt - prior.IssuedAt < profile.RecoveryHorizon
                        && next.DeliveryNonce != prior.DeliveryNonce && next.Tag != prior.Tag
                        && next.SigningKeyVersion != prior.SigningKeyVersion, "redispatch");
                    actual = "Succeeded";
                }
                else { actual = (await ResolveAsync(delivery, _original!.SigningKeyVersion)).ToString(); }
                break;
            case "isolation":
                if (scenario == "tenant")
                {
                    await IssueAsync();
                    var recorded = await ComputeAsync(digest);
                    Require(recorded.KeyVersion == digestVersions.Text("current") && Digest(recorded.Digest!)
                        && _digests.Values.All(x => x.Digest != recorded.Digest), "digest");
                    _digests.Add(slot, recorded);
                    result["digest"] = Hash(recorded.Digest!);
                    actual = recorded.Status.ToString();
                    break;
                }
                var scopeToCheck = scenario switch
                {
                    "foreign" => digest with { TenantId = plan.Slot("tenants", slot == "A" ? "B" : "A") },
                    "private" => digest with { Purpose = PlatformHmacPurpose.PrivateOwnerOperation },
                    "nonSystem" => digest with { Purpose = PlatformHmacPurpose.SecurityObservation },
                    _ => digest,
                };
                actual = (await ResolveAsync(scopeToCheck, scenario == "unknown" ? "unknown" : digestVersions.Text("current"))).ToString();
                break;
            case "rotate-digest":
                var saved = _digests[slot];
                if (scenario == "rotated")
                {
                    var fresh = await ComputeAsync(digest);
                    Require(fresh.Status == CustodyStatus.Succeeded && fresh.KeyVersion == digestVersions.Text("next")
                        && fresh.Digest != saved.Digest && (await ComputeAsync(digest, saved.KeyVersion)) == saved, "retained");
                    result["digest"] = Hash(fresh.Digest!);
                    actual = "Succeeded";
                }
                else { actual = (await ComputeAsync(digest, saved.KeyVersion)).Status.ToString(); }
                break;
            case "observation":
                var observed = await ComputeAsync(new("system", PlatformHmacPurpose.SecurityObservation));
                if (observed.Status == CustodyStatus.Succeeded)
                {
                    Require(observed.KeyVersion == plan.Versions["system.SecurityObservation"]!.Text("current"), "system");
                    result["digest"] = Hash(observed.Digest!);
                }
                actual = observed.Status.ToString();
                break;
            case "manifest":
                string document = vector.Text("manifest");
                Require(Hash(document) == plan.Installation["manifestVectors"]!.Text(step.Text("id")), "manifest-vector");
                actual = (await scope.GetRequiredService<ReleaseManifestHmacVerifier>().VerifyAsync(Encoding.UTF8.GetBytes(document), token)).ToString();
                break;
            case "cancel":
            case "scan":
            case "observer":
            case "grants":
                if (operation == "observer" && scenario == "current") { _handles.Add(slot, Hash(vector.Text("handle"))); }
                if (scenario == "rotation") { Require(_handles[slot] == Hash(vector.Text("handle")), "handle-drift"); }
                var probe = new ProviderProbe(scope.GetRequiredService<IProviderSecretReferenceObserver>(), clock, tenant,
                    scenario == "provider" ? "other" : "provider", scenario == "model" ? "other" : "model",
                    scenario switch { "absent" => null, "handle" => "other", _ => vector.Text("handle") }, expected);
                if (operation != "cancel") { actual = await probe.CheckAsync(operation == "observer", token); }
                else
                {
                    using var cancel = CancellationTokenSource.CreateLinkedTokenSource(token);
                    cancel.CancelAfter(TimeSpan.FromMilliseconds(500));
                    try { await probe.CheckAsync(false, cancel.Token); throw new Refusal("cancellation"); }
                    catch (OperationCanceledException) when (cancel.IsCancellationRequested && !token.IsCancellationRequested)
                    { actual = "Cancelled"; }
                }
                break;
            default: throw new Refusal("operation");
        }
        Require(actual == expected, "outcome");
        result["outcome"] = actual;
        return result;
    }

    private static string Flip(string hex, int index) => hex.Remove(index, 1).Insert(index, hex[index] == '0' ? "1" : "0");

    private static TrustedEnvelope Timed(JsonNode vector, TrustedEnvelope original, string scenario, DateTimeOffset now)
    {
        var issued = vector.Utc("issued");
        int skew = scenario switch { "future30" => 30, "future31" => 31, "expiry" => -300, _ => 0 };
        Require(now >= issued.AddSeconds(-skew) && now - issued.AddSeconds(-skew) < TimeSpan.FromSeconds(1), "timing");
        int lifetime = scenario switch { "lifetime301" => 301, "lifetime0" => 0, _ => 300 };
        Require(Digest(vector.Text("tag")), "timed-tag");
        return original with { IssuedAt = issued, ExpiresAt = issued.AddSeconds(lifetime), DeliveryNonce = vector.Text("nonce"), Tag = vector.Text("tag") };
    }
}
