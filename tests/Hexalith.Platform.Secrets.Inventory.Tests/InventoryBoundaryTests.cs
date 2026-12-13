using System.Text.Json.Nodes;
using Hexalith.Platform.Custody;
using Hexalith.Platform.Secrets.Runtime;
using Shouldly;

namespace Hexalith.Platform.Secrets.Inventory.Tests;

public sealed class InventoryBoundaryTests
{
    internal static readonly PlatformHmacScope Scope = new("offline-native-tenant", PlatformHmacPurpose.TrustedEnvelope);
    internal static JsonArray Permitted() => [new JsonObject { ["tenantId"] = Scope.TenantId, ["purpose"] = Scope.Purpose.ToString(),
        ["secretReference"] = "exact-tenant-purpose-key", ["secretField"] = "hmac" }];
    internal static SecretsRuntimeConfiguration Configuration(PlatformSigningProfile profile) => new()
    { CurrentInventoryAuthorityReference = "inventory", ProviderBinding = "provider", HmacCredentialReference = "provider-read-reference",
        TenantInventoryReference = "native-registry", ProfileReference = "independent-profile", ExpectedProfile = profile,
        Issuer = profile.Issuer, Audience = profile.Audience, ProfileVersion = profile.Version, ProfileNotBefore = profile.NotBefore,
        ProfileValidUntil = profile.ValidUntil, CallTimeout = TimeSpan.FromSeconds(5), PublicTrustReference = "offline-trust-port", CurrentRevocationReference = "offline-revocation-port" };

    [Theory]
    [InlineData("ext-secrets-1-isolated/tenant/key")]
    [InlineData("../tenant/key")]
    [InlineData("tenant//key")]
    [InlineData("tenant/key?version=2")]
    [InlineData("/tenant/key")]
    public async Task QualifiedOrAmbiguousDaprNamesDenyBeforeMetadataRead(string name)
    {
        var profile = PlatformAcceptedEnvelopeTiming.Bind("p", "issuer", "audience", DateTimeOffset.UtcNow.AddMinutes(-1), DateTimeOffset.UtcNow.AddHours(1));
        JsonArray allowed = Permitted();
        allowed[0]!["secretReference"] = name;
        var sources = new InventoryTestSources(InventoryAuthorityTests.Metadata());
        var authority = new CurrentInventoryAuthority(Configuration(profile), new InventoryTestProfile(profile), sources, allowed, TimeProvider.System);
        (await authority.ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken)).ShouldBeNull();
        sources.MetadataReferences.ShouldBeEmpty();
    }

    [Theory]
    [InlineData(5, 20, 25, 5)]
    [InlineData(25, 5, 20, 5)]
    [InlineData(25, 20, 5, 5)]
    public async Task ProofCannotOutliveProfileTrustOrKey(int profileSeconds, int trustSeconds, int keySeconds, int expected)
    {
        var clock = new MutableInventoryClock(DateTimeOffset.UtcNow);
        PlatformSigningProfile profile = PlatformAcceptedEnvelopeTiming.Bind("p", "issuer", "audience", clock.Now.AddMinutes(-1), clock.Now.AddSeconds(profileSeconds));
        JsonObject metadata = InventoryAuthorityTests.Metadata();
        JsonObject map = JsonNode.Parse(metadata["custom_metadata"]!["ext-secrets-1.versionMappings"]!.GetValue<string>())!.AsObject();
        map["opaque-v7"]!["verifyUntil"] = clock.Now.AddSeconds(keySeconds).ToString("O");
        metadata["custom_metadata"]!["ext-secrets-1.versionMappings"] = map.ToJsonString();
        var config = Configuration(profile);
        var authority = new CurrentInventoryAuthority(config, new InventoryTestProfile(profile) { Clock = clock, Expires = clock.Now.AddSeconds(trustSeconds) }, new InventoryTestSources(metadata), Permitted(), clock);
        (await authority.ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken))!.ValidUntil.ShouldBe(clock.Now.AddSeconds(expected));
    }

    [Fact]
    public async Task KeyExpiryDuringFinalReadDeniesAtExclusiveBoundary()
    {
        var clock = new MutableInventoryClock(DateTimeOffset.UtcNow);
        PlatformSigningProfile profile = PlatformAcceptedEnvelopeTiming.Bind("p", "issuer", "audience", clock.Now.AddMinutes(-1), clock.Now.AddHours(1));
        JsonObject metadata = InventoryAuthorityTests.Metadata();
        var map = JsonNode.Parse(metadata["custom_metadata"]!["ext-secrets-1.versionMappings"]!.GetValue<string>())!;
        map["opaque-v7"]!["verifyUntil"] = clock.Now.AddSeconds(1).ToString("O");
        metadata["custom_metadata"]!["ext-secrets-1.versionMappings"] = map.ToJsonString();
        var sources = new InventoryTestSources(metadata) { OnMetadataRead = count => { if (count == 2) clock.Now = clock.Now.AddSeconds(1); } };
        var authority = new CurrentInventoryAuthority(Configuration(profile), new InventoryTestProfile(profile) { Clock = clock }, sources, Permitted(), clock);
        (await authority.ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken)).ShouldBeNull();
    }

    [Fact]
    public async Task EarlierTupleExpiryWhileResolvingLaterTupleKeepsReadinessUnavailable()
    {
        var clock = new MutableInventoryClock(DateTimeOffset.UtcNow);
        var profile = PlatformAcceptedEnvelopeTiming.Bind("p", "issuer", "audience", clock.Now.AddMinutes(-1), clock.Now.AddHours(1));
        JsonObject first = InventoryAuthorityTests.Metadata();
        var mapping = JsonNode.Parse(first["custom_metadata"]!["ext-secrets-1.versionMappings"]!.GetValue<string>())!;
        mapping["opaque-v7"]!["verifyUntil"] = clock.Now.AddSeconds(1).ToString("O");
        first["custom_metadata"]!["ext-secrets-1.versionMappings"] = mapping.ToJsonString();
        JsonObject second = InventoryAuthorityTests.Metadata();
        second["custom_metadata"]!["ext-secrets-1.purpose"] = "ContentDigest";
        JsonArray allowed = Permitted();
        allowed.Add(new JsonObject { ["tenantId"] = Scope.TenantId, ["purpose"] = "ContentDigest", ["secretReference"] = "second-key", ["secretField"] = "hmac" });
        var sources = new ReadinessExpirySources(clock, first, second);
        var authority = new CurrentInventoryAuthority(Configuration(profile), new InventoryTestProfile(profile) { Clock = clock }, sources, allowed, clock);
        var readiness = new InventoryReadiness(Configuration(profile), authority, allowed, () => true, clock);
        (await readiness.ReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        sources.SecondReadCount.ShouldBe(2);
    }

    private sealed class ReadinessExpirySources(MutableInventoryClock clock, JsonObject first, JsonObject second) : IInventorySources
    {
        public int SecondReadCount { get; private set; }
        public Task<NativeEnrollment?> EnrollmentAsync(string tenant, CancellationToken cancellationToken)
            => Task.FromResult<NativeEnrollment?>(new(tenant, "stable-native-revision", true));
        public Task<JsonObject?> MetadataAsync(string reference, CancellationToken cancellationToken)
        {
            bool later = reference.EndsWith("/second-key", StringComparison.Ordinal);
            if (later && ++SecondReadCount == 1) { clock.Now = clock.Now.AddSeconds(1); }
            return Task.FromResult((later ? second : first).DeepClone() as JsonObject);
        }
    }

    [Theory]
    [InlineData("missing")]
    [InlineData("null")]
    [InlineData("number")]
    public async Task NativeDeletionTimeMustBeExplicitEmptyString(string kind)
    {
        JsonObject metadata = InventoryAuthorityTests.Metadata();
        JsonObject version = metadata["versions"]!["1"]!.AsObject();
        if (kind == "missing") version.Remove("deletion_time"); else version["deletion_time"] = kind == "number" ? JsonValue.Create(0) : null;
        var clock = new MutableInventoryClock(DateTimeOffset.UtcNow);
        var profile = PlatformAcceptedEnvelopeTiming.Bind("p", "issuer", "audience", clock.Now.AddMinutes(-1), clock.Now.AddHours(1));
        var authority = new CurrentInventoryAuthority(Configuration(profile), new InventoryTestProfile(profile), new InventoryTestSources(metadata), Permitted(), clock);
        (await authority.ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken)).ShouldBeNull();
    }

    [Theory]
    [InlineData("at-not-before")]
    [InlineData("before-now")]
    [InlineData("at-now")]
    [InlineData("at-verify-until")]
    [InlineData("invalid-string")]
    public async Task ActiveMetadataWithRetiredAtIsRejectedByAuthorityAndReadiness(string retiredKind)
    {
        var clock = new MutableInventoryClock(new DateTimeOffset(2026, 12, 13, 12, 0, 0, TimeSpan.Zero));
        DateTimeOffset created = clock.Now.AddMinutes(-10);
        DateTimeOffset notBefore = clock.Now.AddMinutes(-5);
        DateTimeOffset verifyUntil = clock.Now.AddHours(1);
        DateTimeOffset? parsedRetiredAt = retiredKind switch
        {
            "at-not-before" => notBefore,
            "before-now" => clock.Now.AddMinutes(-1),
            "at-now" => clock.Now,
            "at-verify-until" => verifyUntil,
            _ => null,
        };
        JsonNode? retiredNode = retiredKind == "invalid-string"
            ? JsonValue.Create("not-a-timestamp")
            : JsonValue.Create(parsedRetiredAt!.Value.ToString("O"));

        PlatformSigningProfile profile = PlatformAcceptedEnvelopeTiming.Bind("p", "issuer", "audience", clock.Now.AddMinutes(-1), clock.Now.AddHours(1));
        SecretsRuntimeConfiguration config = Configuration(profile);
        JsonArray allowed = Permitted();

        JsonObject validMetadata = BuildMetadata(created, notBefore, verifyUntil, "Active", null, currentVersion: 1);
        var validAuthority = new CurrentInventoryAuthority(config, new InventoryTestProfile(profile) { Clock = clock }, new InventoryTestSources(validMetadata), allowed, clock);
        var validReadiness = new InventoryReadiness(config, validAuthority, allowed, () => true, clock);
        (await validReadiness.ReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();

        JsonObject invalidMetadata = BuildMetadata(created, notBefore, verifyUntil, "Active", retiredNode, currentVersion: 1);
        var invalidAuthority = new CurrentInventoryAuthority(config, new InventoryTestProfile(profile) { Clock = clock }, new InventoryTestSources(invalidMetadata), allowed, clock);
        var invalidReadiness = new InventoryReadiness(config, invalidAuthority, allowed, () => true, clock);
        (await invalidAuthority.ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken)).ShouldBeNull();
        (await invalidAuthority.ResolveAsync("inventory", Scope, "opaque-v7", TestContext.Current.CancellationToken)).ShouldBeNull();
        (await invalidReadiness.ReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();

        if (parsedRetiredAt is not null)
        {
            var snapshotMetadata = new PlatformHmacKeyMetadata("opaque-v7", PlatformHmacKeyState.Active, notBefore, verifyUntil, parsedRetiredAt);
            snapshotMetadata.IsValid.ShouldBeFalse();
            Should.Throw<ArgumentException>(() => new PlatformHmacKeySnapshot(Scope, snapshotMetadata, new byte[32]));
        }
    }

    [Theory]
    [InlineData("missing", false, false)]
    [InlineData("null", false, false)]
    [InlineData("before-not-before-tick", false, false)]
    [InlineData("before-not-before-minute", false, false)]
    [InlineData("at-verify-until", false, false)]
    [InlineData("after-verify-until", false, false)]
    [InlineData("after-now", false, true)]
    [InlineData("equal-window", false, false)]
    [InlineData("inverted-window", false, false)]
    [InlineData("at-not-before", true, true)]
    [InlineData("between-not-before-and-now", true, true)]
    [InlineData("at-now", true, true)]
    public async Task RetainedMetadataEnforcesExactSnapshotRetirementInvariants(string scenario, bool expectedResolved, bool expectedSnapshotValid)
    {
        var clock = new MutableInventoryClock(new DateTimeOffset(2026, 12, 13, 12, 0, 0, TimeSpan.Zero));
        DateTimeOffset created = clock.Now.AddMinutes(-10);
        DateTimeOffset notBefore = clock.Now.AddMinutes(-5);
        DateTimeOffset verifyUntil = scenario switch
        {
            "equal-window" => notBefore,
            "inverted-window" => notBefore.AddMinutes(-1),
            _ => clock.Now.AddHours(1),
        };
        DateTimeOffset? retiredAt = scenario switch
        {
            "missing" or "null" => null,
            "before-not-before-tick" => notBefore.AddTicks(-1),
            "before-not-before-minute" => notBefore.AddMinutes(-1),
            "at-verify-until" => verifyUntil,
            "after-verify-until" => verifyUntil.AddSeconds(1),
            "after-now" => clock.Now.AddTicks(1),
            "equal-window" or "inverted-window" => notBefore,
            "at-not-before" => notBefore,
            "between-not-before-and-now" => clock.Now.AddMinutes(-2),
            "at-now" => clock.Now,
            _ => throw new ArgumentOutOfRangeException(nameof(scenario), scenario, null),
        };

        var candidateMetadata = new PlatformHmacKeyMetadata("opaque-v7", PlatformHmacKeyState.Retained, notBefore, verifyUntil, retiredAt);
        candidateMetadata.IsValid.ShouldBe(expectedSnapshotValid);
        if (expectedSnapshotValid)
        {
            using var snapshot = new PlatformHmacKeySnapshot(Scope, candidateMetadata, new byte[32]);
            snapshot.Metadata.ShouldBe(candidateMetadata);
        }
        else
        {
            Should.Throw<ArgumentException>(() => new PlatformHmacKeySnapshot(Scope, candidateMetadata, new byte[32]));
        }

        JsonObject metadata = BuildMetadata(
            created,
            notBefore,
            verifyUntil,
            "Retained",
            retiredAt is { } instant ? JsonValue.Create(instant.ToString("O")) : null,
            currentVersion: 2,
            omitRetiredAt: scenario == "missing");
        PlatformSigningProfile profile = PlatformAcceptedEnvelopeTiming.Bind("p", "issuer", "audience", clock.Now.AddMinutes(-1), clock.Now.AddHours(1));
        var authority = new CurrentInventoryAuthority(Configuration(profile), new InventoryTestProfile(profile) { Clock = clock }, new InventoryTestSources(metadata), Permitted(), clock);

        DaprPlatformHmacInventory? resolved = await authority.ResolveAsync("inventory", Scope, "opaque-v7", TestContext.Current.CancellationToken);
        if (expectedResolved)
        {
            resolved.ShouldNotBeNull();
            resolved.Metadata.ShouldBe(candidateMetadata);
            using var snapshot = new PlatformHmacKeySnapshot(resolved.Scope, resolved.Metadata, new byte[32]);
            snapshot.Metadata.RetiredAt.ShouldBe(retiredAt);
        }
        else
        {
            resolved.ShouldBeNull();
        }
    }

    private static JsonObject BuildMetadata(
        DateTimeOffset created,
        DateTimeOffset notBefore,
        DateTimeOffset verifyUntil,
        string state,
        JsonNode? retiredAt,
        int currentVersion,
        bool omitRetiredAt = false)
    {
        var mapping = new JsonObject
        {
            ["secretVersion"] = "1",
            ["state"] = state,
            ["notBefore"] = notBefore.ToString("O"),
            ["verifyUntil"] = verifyUntil.ToString("O"),
        };
        if (!omitRetiredAt)
        {
            mapping["retiredAt"] = retiredAt;
        }

        var mappings = new JsonObject { ["opaque-v7"] = mapping };
        var metadata = new JsonObject
        {
            ["current_version"] = currentVersion,
            ["custom_metadata"] = new JsonObject
            {
                ["ext-secrets-1.tenantId"] = Scope.TenantId,
                ["ext-secrets-1.purpose"] = Scope.Purpose.ToString(),
                ["ext-secrets-1.secretField"] = "hmac",
                ["ext-secrets-1.versionMappings"] = mappings.ToJsonString(),
            },
            ["versions"] = new JsonObject
            {
                ["1"] = new JsonObject
                {
                    ["created_time"] = created.ToString("O"),
                    ["destroyed"] = false,
                    ["deletion_time"] = "",
                },
            },
        };
        return InventorySources.ParseObject(metadata.ToJsonString())!;
    }
}
