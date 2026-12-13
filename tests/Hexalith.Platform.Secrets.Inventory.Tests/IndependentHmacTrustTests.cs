using System.Diagnostics;
using System.Text.Json.Nodes;

using Hexalith.Platform.Custody;
using Hexalith.Platform.Secrets.Runtime;

using Shouldly;

namespace Hexalith.Platform.Secrets.Inventory.Tests;

public sealed class IndependentHmacTrustTests
{
    [Theory]
    [InlineData("authorityReference")]
    [InlineData("publicTrustReference")]
    [InlineData("profileReference")]
    [InlineData("inventoryAuthorityReference")]
    [InlineData("profileVersion")]
    [InlineData("issuer")]
    [InlineData("audience")]
    [InlineData("tenantId")]
    [InlineData("purpose")]
    [InlineData("version")]
    public async Task EveryIndependentProofEchoIsBound(string field)
    {
        SecretsRuntimeConfiguration config = Configuration();
        var trust = new DaprHmacCurrentTrust(config, new InventoryTestInvoker(config.ExpectedProfile!) { MutatedEcho = field }, TimeProvider.System);
        (await trust.ReadAsync(new("offline-tenant", PlatformHmacPurpose.TrustedEnvelope), "opaque-version", TestContext.Current.CancellationToken)).ShouldBeNull();
    }

    [Theory]
    [InlineData(true, false, true)]
    [InlineData(false, true, true)]
    [InlineData(false, false, false)]
    public async Task RevokedStaleOrUnenrolledIndependentProofDenies(bool revoked, bool stale, bool hostEnrolled)
    {
        SecretsRuntimeConfiguration configuration = Configuration();
        var invoker = new InventoryTestInvoker(configuration.ExpectedProfile!) { Revoked = revoked, Stale = stale, HostEnrolled = hostEnrolled };
        var trust = new DaprHmacCurrentTrust(configuration, invoker, TimeProvider.System);
        (await trust.ReadAsync(new("offline-tenant", PlatformHmacPurpose.TrustedEnvelope), "opaque-version", TestContext.Current.CancellationToken)).ShouldBeNull();
    }

    [Fact]
    public async Task CurrentIndependentProofIsRequiredInAdditionToConfiguredReferences()
    {
        SecretsRuntimeConfiguration configuration = Configuration();
        var trust = new DaprHmacCurrentTrust(configuration, new InventoryTestInvoker(configuration.ExpectedProfile!), TimeProvider.System);
        (await trust.ReadAsync(null, null, TestContext.Current.CancellationToken)).ShouldNotBeNull();
        var missing = new DaprHmacCurrentTrust(configuration with { CurrentRevocationReference = null }, new InventoryTestInvoker(configuration.ExpectedProfile!), TimeProvider.System);
        (await missing.ReadAsync(null, null, TestContext.Current.CancellationToken)).ShouldBeNull();
    }

    [Theory]
    [InlineData("null")]
    [InlineData("zero")]
    [InlineData("negative")]
    [InlineData("over-30s")]
    public async Task ReadAsync_FailsClosedWithoutInvokingWhenCallTimeoutIsUnsetOrOutOfRange(string kind)
    {
        TimeSpan? timeout = kind switch
        {
            "null" => null,
            "zero" => TimeSpan.Zero,
            "negative" => TimeSpan.FromMilliseconds(-1),
            _ => TimeSpan.FromSeconds(31),
        };
        SecretsRuntimeConfiguration configuration = Configuration() with { CallTimeout = timeout };
        var invoker = new CountingInvoker(configuration.ExpectedProfile!);
        var trust = new DaprHmacCurrentTrust(configuration, invoker, TimeProvider.System);
        (await trust.ReadAsync(new("offline-tenant", PlatformHmacPurpose.TrustedEnvelope), "opaque-version", TestContext.Current.CancellationToken)).ShouldBeNull();
        invoker.Methods.ShouldBeEmpty();
    }

    [Fact]
    public async Task ReadAsync_AcceptsInclusiveThirtySecondUpperBoundary()
    {
        SecretsRuntimeConfiguration configuration = Configuration() with { CallTimeout = TimeSpan.FromSeconds(30) };
        var trust = new DaprHmacCurrentTrust(configuration, new InventoryTestInvoker(configuration.ExpectedProfile!), TimeProvider.System);
        CurrentHmacTrust? current = await trust.ReadAsync(new("offline-tenant", PlatformHmacPurpose.TrustedEnvelope), "opaque-version", TestContext.Current.CancellationToken);
        current.ShouldNotBeNull();
        current.Profile.ShouldBe(configuration.ExpectedProfile);
    }

    [Fact]
    public async Task ReadAsync_EnforcesShorterConfiguredCallTimeoutAndSuppressesLateTrustProof()
    {
        SecretsRuntimeConfiguration configuration = Configuration() with { CallTimeout = TimeSpan.FromMilliseconds(100) };
        var hangingProfileInvoker = new HangingTrustInvoker(configuration.ExpectedProfile!, hangMethod: "query-profile");
        var hangingRevocationInvoker = new HangingTrustInvoker(configuration.ExpectedProfile!, hangMethod: "query-hmac-revocation");
        try
        {
            var profileTrust = new DaprHmacCurrentTrust(configuration, hangingProfileInvoker, TimeProvider.System);
            var profileWatch = Stopwatch.StartNew();
            CurrentHmacTrust? profileResult = await profileTrust.ReadAsync(new("offline-tenant", PlatformHmacPurpose.TrustedEnvelope), "opaque-version", TestContext.Current.CancellationToken);
            profileWatch.Stop();
            profileResult.ShouldBeNull();
            profileWatch.Elapsed.ShouldBeLessThan(TimeSpan.FromSeconds(5));
            (await hangingProfileInvoker.ObservedToken.WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken)).IsCancellationRequested.ShouldBeTrue();
            hangingProfileInvoker.Methods.ShouldBe(["query-profile"]);

            var revocationTrust = new DaprHmacCurrentTrust(configuration, hangingRevocationInvoker, TimeProvider.System);
            var revocationWatch = Stopwatch.StartNew();
            CurrentHmacTrust? revocationResult = await revocationTrust.ReadAsync(new("offline-tenant", PlatformHmacPurpose.TrustedEnvelope), "opaque-version", TestContext.Current.CancellationToken);
            revocationWatch.Stop();
            revocationResult.ShouldBeNull();
            revocationWatch.Elapsed.ShouldBeLessThan(TimeSpan.FromSeconds(5));
            (await hangingRevocationInvoker.ObservedToken.WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken)).IsCancellationRequested.ShouldBeTrue();
            hangingRevocationInvoker.Methods.ShouldBe(["query-profile", "query-hmac-revocation"]);

            // Release late valid revocation proof after the budget has expired; nothing was returned.
            hangingRevocationInvoker.Release();
        }
        finally
        {
            hangingProfileInvoker.Release();
            hangingRevocationInvoker.Release();
        }
    }

    [Fact]
    public async Task ReadAsync_PropagatesShorterCallerCancellationIntoProfileAndRevocationReads()
    {
        SecretsRuntimeConfiguration configuration = Configuration() with { CallTimeout = TimeSpan.FromSeconds(30) };
        var preCanceledInvoker = new CountingInvoker(configuration.ExpectedProfile!);
        using var preCanceled = new CancellationTokenSource();
        preCanceled.Cancel();
        await Should.ThrowAsync<OperationCanceledException>(() =>
            new DaprHmacCurrentTrust(configuration, preCanceledInvoker, TimeProvider.System)
                .ReadAsync(new("offline-tenant", PlatformHmacPurpose.TrustedEnvelope), "opaque-version", preCanceled.Token));
        preCanceledInvoker.Methods.ShouldBeEmpty();

        var hangingProfileInvoker = new HangingTrustInvoker(configuration.ExpectedProfile!, hangMethod: "query-profile");
        try
        {
            using var callerCts = new CancellationTokenSource();
            var trust = new DaprHmacCurrentTrust(configuration, hangingProfileInvoker, TimeProvider.System);
            Task<CurrentHmacTrust?> pending = trust.ReadAsync(new("offline-tenant", PlatformHmacPurpose.TrustedEnvelope), "opaque-version", callerCts.Token);
            CancellationToken observed = await hangingProfileInvoker.ObservedToken.WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken);
            observed.IsCancellationRequested.ShouldBeFalse();
            callerCts.Cancel();
            await Should.ThrowAsync<OperationCanceledException>(() => pending.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken));
            observed.IsCancellationRequested.ShouldBeTrue();
            hangingProfileInvoker.Methods.ShouldBe(["query-profile"]);
        }
        finally
        {
            hangingProfileInvoker.Release();
        }
    }

    private sealed class CountingInvoker(PlatformSigningProfile profile) : ISecretsDaprInvoker
    {
        private readonly InventoryTestInvoker _inner = new(profile);

        public List<string> Methods { get; } = [];

        public Task<string?> InvokeAsync(string appId, string method, string jsonBody, CancellationToken cancellationToken)
        {
            Methods.Add(method);
            return _inner.InvokeAsync(appId, method, jsonBody, cancellationToken);
        }
    }

    private sealed class HangingTrustInvoker(PlatformSigningProfile profile, string hangMethod) : ISecretsDaprInvoker
    {
        private readonly InventoryTestInvoker _inner = new(profile);
        private readonly TaskCompletionSource _gate = new(TaskCreationOptions.RunContinuationsAsynchronously);
        private readonly TaskCompletionSource<CancellationToken> _observed = new(TaskCreationOptions.RunContinuationsAsynchronously);

        public List<string> Methods { get; } = [];

        public Task<CancellationToken> ObservedToken => _observed.Task;

        public void Release() => _gate.TrySetResult();

        public async Task<string?> InvokeAsync(string appId, string method, string jsonBody, CancellationToken cancellationToken)
        {
            Methods.Add(method);
            if (method == hangMethod)
            {
                _observed.TrySetResult(cancellationToken);
                await _gate.Task.ConfigureAwait(false);
            }

            return await _inner.InvokeAsync(appId, method, jsonBody, cancellationToken).ConfigureAwait(false);
        }
    }

    private static SecretsRuntimeConfiguration Configuration()
    {
        DateTimeOffset now = DateTimeOffset.UtcNow;
        PlatformSigningProfile profile = PlatformAcceptedEnvelopeTiming.Bind("offline-profile", "offline-issuer", "offline-audience", now.AddMinutes(-1), now.AddHours(1));
        return new() { CurrentInventoryAuthorityReference = "offline-inventory", ProfileReference = "offline-profile-authority",
            Issuer = profile.Issuer, Audience = profile.Audience, ProfileVersion = profile.Version, ProfileNotBefore = profile.NotBefore,
            ProfileValidUntil = profile.ValidUntil, ExpectedProfile = profile, CallTimeout = TimeSpan.FromSeconds(5),
            PublicTrustReference = "offline-independent-trust", CurrentRevocationReference = "offline-independent-revocation" };
    }
}
