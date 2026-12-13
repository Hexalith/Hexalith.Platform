using System.Diagnostics;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

using Hexalith.Platform.Custody;
using Hexalith.Platform.Secrets.Runtime;
using Hexalith.Tenants.Contracts.Events;

using Shouldly;

namespace Hexalith.Platform.Secrets.Inventory.Tests;

public sealed class InventoryAuthorityTests
{
    private static readonly PlatformHmacScope Scope = new("offline-native-tenant", PlatformHmacPurpose.TrustedEnvelope);

    [Fact]
    public async Task MissingIndependentTrustDeniesWithoutReadingTheProvider()
    {
        var sources = new InventoryTestSources(Metadata());
        CurrentInventoryAuthority authority = Authority(sources, trusted: false);
        (await authority.ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken)).ShouldBeNull();
        sources.EnrollmentReads.ShouldBe(0);
    }

    [Fact]
    public async Task ExactCurrentMappingPreservesOpaqueAndNativeNumericVersions()
    {
        var sources = new InventoryTestSources(Metadata());
        DaprPlatformHmacInventory? result = await Authority(sources).ResolveAsync("inventory", Scope, "opaque-v7", TestContext.Current.CancellationToken);
        result.ShouldNotBeNull();
        result.Metadata.Version.ShouldBe("opaque-v7");
        result.SecretVersion.ShouldBe("1");
        result.SecretReference.ShouldBe("exact-tenant-purpose-key");
        sources.EnrollmentReads.ShouldBe(2);
        sources.MetadataReferences.ShouldBe(["ext-secrets-1-isolated/exact-tenant-purpose-key", "ext-secrets-1-isolated/exact-tenant-purpose-key"]);
    }

    [Fact]
    public async Task SuccessorSelectionPreservesExpiredOriginalMapping()
    {
        JsonObject metadata = Metadata();
        JsonObject mappings = JsonNode.Parse(metadata["custom_metadata"]!["ext-secrets-1.versionMappings"]!.GetValue<string>())!.AsObject();
        JsonObject original = mappings["opaque-v7"]!.DeepClone().AsObject();
        mappings["opaque-v7"]!["notBefore"] = DateTimeOffset.UtcNow.AddDays(-10).ToString("O");
        mappings["opaque-v7"]!["verifyUntil"] = DateTimeOffset.UtcNow.AddDays(-3).ToString("O");
        original["secretVersion"] = "2";
        mappings["opaque-successor"] = original;
        metadata["custom_metadata"]!["ext-secrets-1.versionMappings"] = mappings.ToJsonString();
        metadata["current_version"] = 2;
        metadata["versions"]!["2"] = metadata["versions"]!["1"]!.DeepClone();
        var authority = Authority(new InventoryTestSources(InventorySources.ParseObject(metadata.ToJsonString())));
        DaprPlatformHmacInventory? current = await authority.ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken);
        current.ShouldNotBeNull();
        current.Metadata.Version.ShouldBe("opaque-successor");
        current.SecretVersion.ShouldBe("2");
        (await authority.ResolveAsync("inventory", Scope, "opaque-v7", TestContext.Current.CancellationToken)).ShouldBeNull();
    }

    [Fact]
    public async Task ExactNativeNanosecondCreationIsNotTruncatedBeforeMapping()
    {
        JsonObject metadata = Metadata();
        string native = DateTimeOffset.UtcNow.AddMinutes(-2).ToString("yyyy-MM-ddTHH:mm:ss.fffffff") + "89Z";
        metadata["versions"]!["1"]!["created_time"] = native;
        JsonObject mappings = JsonNode.Parse(metadata["custom_metadata"]!["ext-secrets-1.versionMappings"]!.GetValue<string>())!.AsObject();
        mappings["opaque-v7"]!["notBefore"] = native;
        metadata["custom_metadata"]!["ext-secrets-1.versionMappings"] = mappings.ToJsonString();
        (await Authority(new InventoryTestSources(metadata)).ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken)).ShouldNotBeNull();
    }

    [Fact]
    public async Task MissingProviderMappingNeverBecomesSyntheticMetadata()
    {
        (await Authority(new InventoryTestSources(null)).ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken)).ShouldBeNull();
    }

    [Fact]
    public async Task TenantDisableDuringTheReadDeniesThePreviouslyCurrentMapping()
    {
        var sources = new InventoryTestSources(Metadata()) { DisableAfterFirstRead = true };
        (await Authority(sources).ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken)).ShouldBeNull();
    }

    [Fact]
    public async Task ChangedProviderMetadataDeniesThePreviouslyCurrentMapping()
    {
        var sources = new InventoryTestSources(Metadata()) { ChangeMetadata = true };
        (await Authority(sources).ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken)).ShouldBeNull();
    }

    [Fact]
    public async Task WrongOpaqueVersionCannotSelectAnExistingNumericVersion()
        => (await Authority(new InventoryTestSources(Metadata())).ResolveAsync("inventory", Scope, "opaque-foreign-version", TestContext.Current.CancellationToken)).ShouldBeNull();

    [Fact]
    public async Task ChangedIndependentRevocationRevisionDenies()
        => (await Authority(new InventoryTestSources(Metadata()), changingTrust: true).ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken)).ShouldBeNull();

    [Theory]
    [InlineData("01", false, "")]
    [InlineData("1", true, "")]
    [InlineData("1", false, "2026-01-01T00:00:00Z")]
    public async Task NoncanonicalDestroyedOrDeletedBackendVersionsDeny(string version, bool destroyed, string deleted)
    {
        (await Authority(new InventoryTestSources(Metadata(version, destroyed, deleted)))
            .ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken)).ShouldBeNull();
    }

    [Fact]
    public void DuplicateProviderMappingPropertiesAreRejected()
        => InventorySources.ParseObject("{\"opaque\":1,\"opaque\":2}").ShouldBeNull();

    [Fact]
    public void NativeTenantDisableIsFoldedFromPersistedEvents()
    {
        JsonObject page = Page(new TenantCreated(Scope.TenantId, "Offline native event", null, DateTimeOffset.UtcNow));
        InventorySources.Fold(InventorySources.ParseObject(page.ToJsonString()), Scope.TenantId)!.Active.ShouldBeTrue();
        AddEvent(page, new TenantDisabled(Scope.TenantId, DateTimeOffset.UtcNow));
        InventorySources.Fold(InventorySources.ParseObject(page.ToJsonString()), Scope.TenantId)!.Active.ShouldBeFalse();
        page["metadata"]!["latestSequence"] = 3;
        InventorySources.Fold(InventorySources.ParseObject(page.ToJsonString()), Scope.TenantId).ShouldBeNull();
    }

    [Theory]
    [InlineData("null")]
    [InlineData("zero")]
    [InlineData("negative")]
    [InlineData("over-30s")]
    public async Task GetCurrentProfileAndResolveAsync_FailClosedWhenCallTimeoutIsUnsetOrOutOfRange(string kind)
    {
        TimeSpan? timeout = kind switch
        {
            "null" => null,
            "zero" => TimeSpan.Zero,
            "negative" => TimeSpan.FromSeconds(-1),
            _ => TimeSpan.FromSeconds(31),
        };
        var sources = new InventoryTestSources(Metadata());
        var trust = new CountingTrust(CreateProfile());
        CurrentInventoryAuthority authority = AuthorityWithTimeout(sources, timeout, trust);
        authority.GetCurrentProfile("independent-profile").ShouldBeNull();
        (await authority.ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken)).ShouldBeNull();
        trust.Reads.ShouldBe(0);
        sources.EnrollmentReads.ShouldBe(0);
    }

    [Fact]
    public async Task GetCurrentProfileAndResolveAsync_AcceptInclusiveThirtySecondUpperBoundary()
    {
        PlatformSigningProfile profile = CreateProfile();
        CurrentInventoryAuthority authority = AuthorityWithTimeout(new InventoryTestSources(Metadata()), TimeSpan.FromSeconds(30), profile: profile);
        authority.GetCurrentProfile("independent-profile").ShouldBe(profile);
        DaprPlatformHmacInventory? resolved = await authority.ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken);
        resolved.ShouldNotBeNull();
        resolved.Metadata.Version.ShouldBe("opaque-v7");
    }

    [Fact]
    public async Task GetCurrentProfileAndResolveAsync_ClampBudgetToConfiguredShorterCallTimeout()
    {
        PlatformSigningProfile profile = CreateProfile();
        TimeSpan configuredTimeout = TimeSpan.FromSeconds(1);

        var hangingTrust = new HangingTrust();
        var hangingResolveTrust = new HangingTrust();
        var hangingSources = new HangingSources();
        try
        {
            CurrentInventoryAuthority profileAuthority = AuthorityWithTimeout(new InventoryTestSources(Metadata()), configuredTimeout, hangingTrust, profile: profile);
            var profileWatch = Stopwatch.StartNew();
            PlatformSigningProfile? resolvedProfile = profileAuthority.GetCurrentProfile("independent-profile");
            profileWatch.Stop();
            resolvedProfile.ShouldBeNull();
            profileWatch.Elapsed.ShouldBeLessThan(TimeSpan.FromSeconds(5));
            (await hangingTrust.ObservedToken.WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken)).IsCancellationRequested.ShouldBeTrue();

            CurrentInventoryAuthority resolveTrustAuthority = AuthorityWithTimeout(new InventoryTestSources(Metadata()), configuredTimeout, hangingResolveTrust, profile: profile);
            var resolveTrustWatch = Stopwatch.StartNew();
            DaprPlatformHmacInventory? resolvedByTrust = await resolveTrustAuthority.ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken);
            resolveTrustWatch.Stop();
            resolvedByTrust.ShouldBeNull();
            resolveTrustWatch.Elapsed.ShouldBeLessThan(TimeSpan.FromSeconds(5));
            (await hangingResolveTrust.ObservedToken.WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken)).IsCancellationRequested.ShouldBeTrue();

            CurrentInventoryAuthority resolveSourceAuthority = AuthorityWithTimeout(hangingSources, configuredTimeout, profile: profile);
            var resolveSourceWatch = Stopwatch.StartNew();
            DaprPlatformHmacInventory? resolvedBySource = await resolveSourceAuthority.ResolveAsync("inventory", Scope, null, TestContext.Current.CancellationToken);
            resolveSourceWatch.Stop();
            resolvedBySource.ShouldBeNull();
            resolveSourceWatch.Elapsed.ShouldBeLessThan(TimeSpan.FromSeconds(5));
            (await hangingSources.ObservedToken.WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken)).IsCancellationRequested.ShouldBeTrue();

            using var canceled = new CancellationTokenSource();
            canceled.Cancel();
            await Should.ThrowAsync<OperationCanceledException>(() =>
                AuthorityWithTimeout(new InventoryTestSources(Metadata()), configuredTimeout, profile: profile)
                    .ResolveAsync("inventory", Scope, null, canceled.Token).AsTask());
        }
        finally
        {
            hangingTrust.Release();
            hangingResolveTrust.Release();
            hangingSources.Release();
        }
    }

    [Fact]
    public async Task GetCurrentProfileAsync_EnforcesShorterCallTimeoutAndPropagatesCallerCancellation()
    {
        PlatformSigningProfile profile = CreateProfile();
        var invalidTrust = new CountingTrust(profile);
        CurrentInventoryAuthority invalidAuthority = AuthorityWithTimeout(new InventoryTestSources(Metadata()), TimeSpan.FromSeconds(31), invalidTrust, profile: profile);
        (await invalidAuthority.GetCurrentProfileAsync("independent-profile", TestContext.Current.CancellationToken)).ShouldBeNull();
        invalidTrust.Reads.ShouldBe(0);

        var hangingTimeoutTrust = new HangingTrust();
        var hangingCancelTrust = new HangingTrust();
        try
        {
            CurrentInventoryAuthority shortAuthority = AuthorityWithTimeout(new InventoryTestSources(Metadata()), TimeSpan.FromMilliseconds(100), hangingTimeoutTrust, profile: profile);
            var watch = Stopwatch.StartNew();
            (await shortAuthority.GetCurrentProfileAsync("independent-profile", TestContext.Current.CancellationToken)).ShouldBeNull();
            watch.Stop();
            watch.Elapsed.ShouldBeLessThan(TimeSpan.FromSeconds(5));
            (await hangingTimeoutTrust.ObservedToken.WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken)).IsCancellationRequested.ShouldBeTrue();

            CurrentInventoryAuthority longAuthority = AuthorityWithTimeout(new InventoryTestSources(Metadata()), TimeSpan.FromSeconds(30), hangingCancelTrust, profile: profile);
            using var callerCts = new CancellationTokenSource();
            Task<PlatformSigningProfile?> pending = longAuthority.GetCurrentProfileAsync("independent-profile", callerCts.Token).AsTask();
            CancellationToken observed = await hangingCancelTrust.ObservedToken.WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken);
            observed.IsCancellationRequested.ShouldBeFalse();
            callerCts.Cancel();
            await Should.ThrowAsync<OperationCanceledException>(() => pending.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken));
            observed.IsCancellationRequested.ShouldBeTrue();
        }
        finally
        {
            hangingTimeoutTrust.Release();
            hangingCancelTrust.Release();
        }
    }

    private static PlatformSigningProfile CreateProfile()
    {
        DateTimeOffset now = DateTimeOffset.UtcNow;
        return PlatformAcceptedEnvelopeTiming.Bind("offline-profile", "offline-issuer", "offline-audience", now.AddMinutes(-1), now.AddHours(1));
    }

    private static CurrentInventoryAuthority Authority(IInventorySources sources, bool trusted = true, bool changingTrust = false)
        => AuthorityWithTimeout(sources, TimeSpan.FromSeconds(5), null, trusted, changingTrust);

    private static CurrentInventoryAuthority AuthorityWithTimeout(IInventorySources sources, TimeSpan? callTimeout, IHmacCurrentTrust? customTrust = null, bool trusted = true, bool changingTrust = false, PlatformSigningProfile? profile = null)
    {
        PlatformSigningProfile expected = profile ?? CreateProfile();
        var configuration = new SecretsRuntimeConfiguration
        {
            CurrentInventoryAuthorityReference = "inventory", ProviderBinding = "provider", HmacCredentialReference = "provider-read-reference",
            ProfileReference = "independent-profile", ExpectedProfile = expected, PublicTrustReference = trusted ? "offline-trust-port" : null,
            CurrentRevocationReference = "offline-revocation-port", CallTimeout = callTimeout,
        };
        JsonArray permitted = [new JsonObject { ["tenantId"] = Scope.TenantId, ["purpose"] = Scope.Purpose.ToString(),
            ["secretReference"] = "exact-tenant-purpose-key", ["secretField"] = "hmac" }];
        return new(configuration, customTrust ?? new InventoryTestProfile(expected) { ChangeRevision = changingTrust }, sources, permitted, TimeProvider.System);
    }

    private sealed class CountingTrust(PlatformSigningProfile profile) : IHmacCurrentTrust
    {
        public int Reads { get; private set; }

        public Task<CurrentHmacTrust?> ReadAsync(PlatformHmacScope? scope, string? version, CancellationToken cancellationToken)
        {
            Reads++;
            DateTimeOffset now = DateTimeOffset.UtcNow;
            return Task.FromResult<CurrentHmacTrust?>(new(profile, "rev-1", now, now.AddSeconds(20)));
        }
    }

    private sealed class HangingTrust : IHmacCurrentTrust
    {
        private readonly TaskCompletionSource _gate = new(TaskCreationOptions.RunContinuationsAsynchronously);
        private readonly TaskCompletionSource<CancellationToken> _observed = new(TaskCreationOptions.RunContinuationsAsynchronously);

        public Task<CancellationToken> ObservedToken => _observed.Task;

        public void Release() => _gate.TrySetResult();

        public async Task<CurrentHmacTrust?> ReadAsync(PlatformHmacScope? scope, string? version, CancellationToken cancellationToken)
        {
            _observed.TrySetResult(cancellationToken);
            await _gate.Task.ConfigureAwait(false);
            return null;
        }
    }

    private sealed class HangingSources : IInventorySources
    {
        private readonly TaskCompletionSource _gate = new(TaskCreationOptions.RunContinuationsAsynchronously);
        private readonly TaskCompletionSource<CancellationToken> _observed = new(TaskCreationOptions.RunContinuationsAsynchronously);

        public Task<CancellationToken> ObservedToken => _observed.Task;

        public void Release() => _gate.TrySetResult();

        public async Task<NativeEnrollment?> EnrollmentAsync(string tenantId, CancellationToken cancellationToken)
        {
            _observed.TrySetResult(cancellationToken);
            await _gate.Task.ConfigureAwait(false);
            return null;
        }

        public Task<JsonObject?> MetadataAsync(string secretReference, CancellationToken cancellationToken)
            => Task.FromResult<JsonObject?>(null);
    }

    internal static JsonObject Metadata(string version = "1", bool destroyed = false, string deleted = "")
    {
        DateTimeOffset created = DateTimeOffset.UtcNow.AddMinutes(-2);
        JsonObject mappings = new() { ["opaque-v7"] = new JsonObject { ["secretVersion"] = version, ["state"] = "Active",
            ["notBefore"] = created.AddSeconds(1).ToString("O"), ["verifyUntil"] = created.AddHours(2).ToString("O"), ["retiredAt"] = null } };
        JsonObject metadata = new() { ["current_version"] = 1, ["custom_metadata"] = new JsonObject
            { ["ext-secrets-1.tenantId"] = Scope.TenantId, ["ext-secrets-1.purpose"] = Scope.Purpose.ToString(),
              ["ext-secrets-1.secretField"] = "hmac", ["ext-secrets-1.versionMappings"] = mappings.ToJsonString() },
            ["versions"] = new JsonObject { ["1"] = new JsonObject { ["created_time"] = created.ToString("O"), ["destroyed"] = destroyed, ["deletion_time"] = deleted } } };
        return InventorySources.ParseObject(metadata.ToJsonString())!;
    }

    internal static JsonObject Page(object first)
    {
        var page = new JsonObject { ["tenant"] = "system", ["domain"] = "tenants", ["aggregateId"] = Scope.TenantId,
            ["events"] = new JsonArray(), ["metadata"] = new JsonObject { ["fromSequence"] = 0, ["isTruncated"] = false, ["nextContinuationToken"] = null } };
        AddEvent(page, first);
        return page;
    }

    internal static void AddEvent(JsonObject page, object value)
    {
        var events = (JsonArray)page["events"]!;
        events.Add(new JsonObject { ["eventTypeName"] = value.GetType().FullName, ["sequenceNumber"] = events.Count + 1,
            ["serializationFormat"] = "json", ["payload"] = Convert.ToBase64String(Encoding.UTF8.GetBytes(JsonSerializer.Serialize(value))) });
        page["metadata"]!["latestSequence"] = events.Count;
        page["metadata"]!["eventCount"] = events.Count;
    }
}
