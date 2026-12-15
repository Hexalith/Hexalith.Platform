using System.IdentityModel.Tokens.Jwt;
using System.Net;
using System.Net.Http.Headers;
using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;
using Hexalith.Platform.Custody;
using Hexalith.Platform.Secrets.Runtime;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Logging;
using Microsoft.IdentityModel.Protocols;
using Microsoft.IdentityModel.Protocols.OpenIdConnect;
using Microsoft.IdentityModel.Tokens;
using Shouldly;

namespace Hexalith.Platform.Secrets.Custody.Tests;

public sealed class CustodyTests
{
    private const string Issuer = "https://offline.example/authority";
    private static SecretsRuntimeConfiguration Runtime() => new() { ProviderBinding = "store", HmacCredentialReference = "credential",
        CurrentInventoryAuthorityReference = "inventory", ProfileReference = "authority", Issuer = Issuer, Audience = "ext-secrets-1-custody",
        ProfileVersion = "current", ProfileNotBefore = DateTimeOffset.UtcNow.AddHours(-1), ProfileValidUntil = DateTimeOffset.UtcNow.AddHours(1),
        CallTimeout = TimeSpan.FromSeconds(30), ExpectedProfile = PlatformAcceptedEnvelopeTiming.Bind("current", Issuer, "ext-secrets-1-custody",
            DateTimeOffset.UtcNow.AddHours(-1), DateTimeOffset.UtcNow.AddHours(1)) };
    private static JsonArray Allowed() => new(new JsonObject { ["tenantId"] = "tenant-a", ["purpose"] = "ContentDigest" });

    [Fact]
    public void MissingInputKeepsUnavailableDefaults()
    {
        var services = new ServiceCollection();
        CustodyBinding binding = CustodyBinding.Compose(services, new(), new DenyingInvoker(), Allowed(), () => true);
        using ServiceProvider provider = services.BuildServiceProvider();
        binding.MissingInput.ShouldBe("runtime.providerBinding");
        provider.GetRequiredService<IPlatformHmacKeyProvider>().ShouldBeOfType<UnavailablePlatformHmacKeyProvider>();
        provider.GetRequiredService<IPlatformSigningProfileProvider>().ShouldBeOfType<UnavailablePlatformSigningProfileProvider>();
        provider.GetRequiredService<TrustedEnvelopeAuthenticator>().ShouldNotBeNull();
        provider.GetService<ICustodyKeyLifecycleProvider>().ShouldBeNull();
        provider.GetService<IDeletionCapabilitySigningProvider>().ShouldBeNull();
    }

    [Fact]
    public void CompleteReferencesInstallTheShippedBinding()
    {
        var services = new ServiceCollection();
        services.AddSingleton(new Dapr.Client.DaprClientBuilder().Build());
        CustodyBinding binding = CustodyBinding.Compose(services, Runtime(), new DenyingInvoker(), Allowed(), () => true);
        using ServiceProvider provider = services.BuildServiceProvider();
        binding.MissingInput.ShouldBeNull();
        provider.GetRequiredService<IPlatformHmacKeyProvider>().ShouldBeOfType<DaprPlatformHmacKeyProvider>();
        provider.GetRequiredService<IPlatformSigningProfileProvider>().ShouldBeOfType<DaprPlatformSigningProfileProvider>();
        provider.GetRequiredService<IDaprPlatformHmacAuthority>().ShouldBeOfType<DaprHmacAuthorityAdapter>();
    }

    [Theory]
    [InlineData("current", true)]
    [InlineData("missing", false)]
    [InlineData("revoked", false)]
    [InlineData("stale", false)]
    [InlineData("foreign-store", false)]
    [InlineData("foreign-scope", false)]
    [InlineData("active-with-retired-at", false)]
    public async Task ReadinessRequiresAllFourCurrentExactProofs(string scenario, bool expected)
    {
        SecretsRuntimeConfiguration runtime = Runtime();
        JsonArray allowed = [];
        foreach (string tenant in new[] { "tenant-a", "tenant-b" })
        foreach (string purpose in new[] { "TrustedEnvelope", "ContentDigest" })
        { allowed.Add(new JsonObject { ["tenantId"] = tenant, ["purpose"] = purpose }); }
        var binding = new CustodyBinding(runtime, new ProofAuthority(runtime.ExpectedProfile!, scenario), allowed, null, () => true);
        (await binding.ReadyAsync(TestContext.Current.CancellationToken)).ShouldBe(expected);
    }

    [Theory]
    [InlineData(false, false)]
    [InlineData(true, false)]
    [InlineData(true, true)]
    public async Task ReadinessDeniesAbsentOrUntrustedCurrentFacts(bool transport, bool fullAllowlist)
    {
        JsonArray allowed = Allowed();
        if (fullAllowlist)
        {
            allowed.Add(new JsonObject { ["tenantId"] = "tenant-a", ["purpose"] = "TrustedEnvelope" });
            allowed.Add(new JsonObject { ["tenantId"] = "tenant-b", ["purpose"] = "TrustedEnvelope" });
            allowed.Add(new JsonObject { ["tenantId"] = "tenant-b", ["purpose"] = "ContentDigest" });
        }
        var services = new ServiceCollection();
        var invoker = new DenyingInvoker();
        CustodyBinding binding = CustodyBinding.Compose(services, Runtime(), invoker, allowed, () => transport);
        (await binding.ReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        invoker.Methods.ShouldNotContain("query-inventory");
        invoker.Methods.ShouldAllBe(method => method == "query-profile");
    }

    [Theory]
    [InlineData("missing-channel", 401)]
    [InlineData("wrong-channel", 401)]
    [InlineData("missing-bearer", 401)]
    [InlineData("wrong-issuer", 401)]
    [InlineData("wrong-audience", 401)]
    [InlineData("audience-trailing-slash", 401)]
    [InlineData("expired", 401)]
    [InlineData("wrong-signature", 401)]
    [InlineData("foreign-caller", 403)]
    [InlineData("missing-operation", 403)]
    [InlineData("wrong-tenant", 403)]
    [InlineData("valid-unbound", 503)]
    [InlineData("duplicate-fields", 400)]
    [InlineData("unknown-field", 400)]
    public async Task ActualReceiverAuthenticatesAndFailsClosed(string scenario, int status)
    {
        await using Fixture fixture = await Fixture.Start();
        using var request = new HttpRequestMessage(HttpMethod.Post, "/digest");
        if (scenario != "missing-channel") { request.Headers.Add("dapr-api-token", scenario == "wrong-channel" ? "wrong" : "offline-channel"); }
        if (scenario != "missing-bearer") { request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", fixture.Token(scenario)); }
        string json = scenario switch { "duplicate-fields" => "{\"tenantId\":\"tenant-a\",\"tenantId\":\"tenant-b\",\"components\":[]}",
            "unknown-field" => "{\"tenantId\":\"tenant-a\",\"components\":[],\"key\":\"forbidden\"}", _ => "{\"tenantId\":\"tenant-a\",\"components\":[\"public-test\"]}" };
        request.Content = new StringContent(json, Encoding.UTF8, "application/json");
        using HttpResponseMessage response = await fixture.Client.SendAsync(request, TestContext.Current.CancellationToken);
        ((int)response.StatusCode).ShouldBe(status);
        (await response.Content.ReadAsStringAsync(TestContext.Current.CancellationToken)).ShouldNotContain("public-test");
    }

    [Theory]
    [InlineData("[\"source-fixture-only\"]", "\u000119:source-fixture-only\u001f")]
    [InlineData("[\"different\",null,\"\"]", "\u00019:different\u001f\u00000:\u001f\u00010:\u001f")]
    public async Task AuthenticatedReceiverUsesExistingHmacServiceWithSourceFixtureKeys(string componentsJson, string canonicalSuffix)
    {
        await using Fixture fixture = await Fixture.Start(bound: true);
        using var request = new HttpRequestMessage(HttpMethod.Post, "/digest");
        request.Headers.Add("dapr-api-token", "offline-channel");
        request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", fixture.Token("valid"));
        request.Content = new StringContent("{\"tenantId\":\"tenant-a\",\"components\":" + componentsJson + "}", Encoding.UTF8, "application/json");
        using HttpResponseMessage response = await fixture.Client.SendAsync(request, TestContext.Current.CancellationToken);
        response.StatusCode.ShouldBe(HttpStatusCode.OK);
        JsonObject body = JsonNode.Parse(await response.Content.ReadAsStringAsync(TestContext.Current.CancellationToken))!.AsObject();
        body["keyVersion"]!.GetValue<string>().ShouldBe("offline-v1");
        // Independent AD-29 bytes: present marker, UTF-16 length, colon, text, U+001F.
        byte[] expectedBytes = Encoding.UTF8.GetBytes("\u000113:ContentDigest\u001f\u00018:tenant-a\u001f" + canonicalSuffix);
        string expected = Convert.ToHexStringLower(HMACSHA256.HashData(Enumerable.Repeat((byte)0x42, 32).ToArray(), expectedBytes));
        body["digest"]!.GetValue<string>().ShouldBe(expected);
    }

    [Fact]
    public async Task HealthIsMetadataOnlyAndCannotClaimAvailability()
    {
        await using Fixture fixture = await Fixture.Start();
        string health = await fixture.Client.GetStringAsync("/health", TestContext.Current.CancellationToken);
        health.ShouldContain("\"dependencyAvailable\":false");
        health.ShouldContain("\"decisionSignerInstalled\":false");
        (await fixture.Client.GetAsync("/ready", TestContext.Current.CancellationToken)).StatusCode.ShouldBe(HttpStatusCode.ServiceUnavailable);
    }

    [Theory]
    [InlineData("null")]
    [InlineData("zero")]
    [InlineData("negative")]
    [InlineData("over-30s")]
    public async Task Readiness_FailsClosedWhenCallTimeoutIsUnsetOrOutOfRange(string kind)
    {
        TimeSpan? timeout = kind switch
        {
            "null" => null,
            "zero" => TimeSpan.Zero,
            "negative" => TimeSpan.FromMilliseconds(-1),
            _ => TimeSpan.FromSeconds(31),
        };
        SecretsRuntimeConfiguration runtime = Runtime() with { CallTimeout = timeout };
        JsonArray allowed = FullAllowed();
        var authority = new HangingCustodyAuthority(runtime.ExpectedProfile!, hangOnProfile: true);
        var binding = new CustodyBinding(runtime, authority, allowed, null, () => true);
        (await binding.ReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        authority.Calls.ShouldBe(0);
    }

    [Fact]
    public async Task Readiness_EnforcesShorterConfiguredCallTimeoutAndPropagatesCallerCancellation()
    {
        JsonArray allowed = FullAllowed();
        SecretsRuntimeConfiguration shortRuntime = Runtime() with { CallTimeout = TimeSpan.FromMilliseconds(100) };
        SecretsRuntimeConfiguration longRuntime = Runtime() with { CallTimeout = TimeSpan.FromSeconds(30) };

        var hangingProfileAuthority = new HangingCustodyAuthority(shortRuntime.ExpectedProfile!, hangOnProfile: true);
        var hangingResolveAuthority = new HangingCustodyAuthority(shortRuntime.ExpectedProfile!, hangOnProfile: false);
        var hangingCancelAuthority = new HangingCustodyAuthority(longRuntime.ExpectedProfile!, hangOnProfile: true);
        try
        {
            var profileBinding = new CustodyBinding(shortRuntime, hangingProfileAuthority, allowed, null, () => true);
            var profileWatch = System.Diagnostics.Stopwatch.StartNew();
            (await profileBinding.ReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
            profileWatch.Stop();
            profileWatch.Elapsed.ShouldBeLessThan(TimeSpan.FromSeconds(5));
            (await hangingProfileAuthority.ObservedToken.WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken)).IsCancellationRequested.ShouldBeTrue();

            var resolveBinding = new CustodyBinding(shortRuntime, hangingResolveAuthority, allowed, null, () => true);
            var resolveWatch = System.Diagnostics.Stopwatch.StartNew();
            (await resolveBinding.ReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
            resolveWatch.Stop();
            resolveWatch.Elapsed.ShouldBeLessThan(TimeSpan.FromSeconds(5));
            (await hangingResolveAuthority.ObservedToken.WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken)).IsCancellationRequested.ShouldBeTrue();

            var cancelBinding = new CustodyBinding(longRuntime, hangingCancelAuthority, allowed, null, () => true);
            using var callerCts = new CancellationTokenSource();
            Task<bool> pending = cancelBinding.ReadyAsync(callerCts.Token);
            CancellationToken observed = await hangingCancelAuthority.ObservedToken.WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken);
            observed.IsCancellationRequested.ShouldBeFalse();
            callerCts.Cancel();
            await Should.ThrowAsync<OperationCanceledException>(() => pending.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken));
            observed.IsCancellationRequested.ShouldBeTrue();
        }
        finally
        {
            hangingProfileAuthority.Release();
            hangingResolveAuthority.Release();
            hangingCancelAuthority.Release();
        }
    }

    [Theory]
    [InlineData(0)]
    [InlineData(-1)]
    [InlineData(int.MinValue)]
    public void Readiness_RejectsNonPositiveMaxConcurrentReadyProbes(int maxConcurrent)
    {
        SecretsRuntimeConfiguration runtime = Runtime();
        JsonArray allowed = FullAllowed();
        var authority = new ProofAuthority(runtime.ExpectedProfile!, "current");
        Should.Throw<ArgumentOutOfRangeException>(() => new CustodyBinding(runtime, authority, allowed, null, () => true, maxConcurrent));

        var services = new ServiceCollection();
        Should.Throw<ArgumentOutOfRangeException>(() => CustodyBinding.Compose(services, runtime, new DenyingInvoker(), allowed, () => true, maxConcurrent));
        services.ShouldBeEmpty();
    }

    [Theory]
    [InlineData(true, CustodyBinding.DefaultMaxConcurrentReadyProbes)]
    [InlineData(true, 2)]
    [InlineData(false, 2)]
    public async Task Readiness_FailsFastWhenInFlightProbesSaturateAdmissionBound(bool hangOnProfile, int maxConcurrent)
    {
        SecretsRuntimeConfiguration runtime = Runtime() with { CallTimeout = TimeSpan.FromSeconds(30) };
        JsonArray allowed = FullAllowed();
        var authority = new HangingCustodyAuthority(runtime.ExpectedProfile!, hangOnProfile, expectedHangs: maxConcurrent, returnValidInventoryOnRelease: true);
        var binding = new CustodyBinding(runtime, authority, allowed, null, () => true, maxConcurrent);
        await using Fixture fixture = await Fixture.Start(bindingOverride: binding);

        Task<bool>[] inFlight = Enumerable.Range(0, maxConcurrent)
            .Select(_ => binding.ReadyAsync(TestContext.Current.CancellationToken))
            .ToArray();
        try
        {
            await authority.AllEntered.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);

            for (int i = 0; i < 4; i++)
            {
                Task<bool> excess = binding.ReadyAsync(TestContext.Current.CancellationToken);
                excess.IsCompletedSuccessfully.ShouldBeTrue();
                (await excess).ShouldBeFalse();

                using HttpResponseMessage response = await fixture.Client.GetAsync("/ready", TestContext.Current.CancellationToken)
                    .WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken);
                response.StatusCode.ShouldBe(HttpStatusCode.ServiceUnavailable);
            }

            authority.ProfileCalls.ShouldBe(maxConcurrent);
            authority.ResolveCalls.ShouldBe(hangOnProfile ? 0 : maxConcurrent);
        }
        finally
        {
            authority.StopHanging();
            authority.Release();
        }

        bool[] results = await Task.WhenAll(inFlight).WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);
        results.ShouldAllBe(ready => ready);

        using HttpResponseMessage recovered = await fixture.Client.GetAsync("/ready", TestContext.Current.CancellationToken);
        recovered.StatusCode.ShouldBe(HttpStatusCode.OK);
    }

    [Theory]
    [InlineData(true, false)]
    [InlineData(false, false)]
    [InlineData(true, true)]
    public async Task Readiness_RetainsAdmissionSlotsAfterCallerTimeoutOrCancellationUntilUnderlyingWorkCompletes(bool hangOnProfile, bool cancelCaller)
    {
        const int maxConcurrent = 2;
        SecretsRuntimeConfiguration runtime = Runtime() with { CallTimeout = cancelCaller ? TimeSpan.FromSeconds(30) : TimeSpan.FromMilliseconds(100) };
        JsonArray allowed = FullAllowed();
        var authority = new HangingCustodyAuthority(runtime.ExpectedProfile!, hangOnProfile, expectedHangs: maxConcurrent, returnValidInventoryOnRelease: true);
        int releasedSlots = 0;
        var allInitialSlotsReleased = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var binding = new CustodyBinding(runtime, authority, allowed, null, () => true, maxConcurrent,
            onSlotReleased: () =>
            {
                if (Interlocked.Increment(ref releasedSlots) == maxConcurrent) { allInitialSlotsReleased.TrySetResult(); }
            },
            onLateFaultObserved: null);
        await using Fixture fixture = await Fixture.Start(bindingOverride: binding);
        using var callerCts = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);

        Task<bool>[] initialProbes = Enumerable.Range(0, maxConcurrent)
            .Select(_ => binding.ReadyAsync(callerCts.Token))
            .ToArray();
        try
        {
            await authority.AllEntered.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);
            if (cancelCaller)
            {
                callerCts.Cancel();
                foreach (Task<bool> probe in initialProbes)
                {
                    await Should.ThrowAsync<OperationCanceledException>(() => probe.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken));
                }
            }
            else
            {
                bool[] timedOut = await Task.WhenAll(initialProbes).WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);
                timedOut.ShouldAllBe(ready => !ready);
            }

            // Underlying authority tasks are still hanging, so all slots must remain occupied.
            Volatile.Read(ref releasedSlots).ShouldBe(0);
            for (int i = 0; i < 4; i++)
            {
                Task<bool> saturated = binding.ReadyAsync(TestContext.Current.CancellationToken);
                saturated.IsCompletedSuccessfully.ShouldBeTrue();
                (await saturated).ShouldBeFalse();

                using HttpResponseMessage httpSaturated = await fixture.Client.GetAsync("/ready", TestContext.Current.CancellationToken)
                    .WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken);
                httpSaturated.StatusCode.ShouldBe(HttpStatusCode.ServiceUnavailable);
            }

            authority.ProfileCalls.ShouldBe(maxConcurrent);
            authority.ResolveCalls.ShouldBe(hangOnProfile ? 0 : maxConcurrent);
        }
        finally
        {
            authority.StopHanging();
            authority.Release();
        }

        await allInitialSlotsReleased.Task.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);
        Volatile.Read(ref releasedSlots).ShouldBe(maxConcurrent);

        (await binding.ReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
        using HttpResponseMessage recovered = await fixture.Client.GetAsync("/ready", TestContext.Current.CancellationToken);
        recovered.StatusCode.ShouldBe(HttpStatusCode.OK);
    }

    [Theory]
    [InlineData("sync-profile")]
    [InlineData("sync-resolve")]
    [InlineData("faulted-profile")]
    [InlineData("faulted-resolve")]
    [InlineData("late-fault-profile")]
    [InlineData("late-fault-resolve")]
    public async Task Readiness_ReleasesSlotOnSynchronousFailureFaultedTaskAndLateFault(string mode)
    {
        bool isLateFault = mode.StartsWith("late-fault-", StringComparison.Ordinal);
        SecretsRuntimeConfiguration runtime = Runtime() with { CallTimeout = isLateFault ? TimeSpan.FromMilliseconds(100) : TimeSpan.FromSeconds(5) };
        JsonArray allowed = FullAllowed();
        var authority = new FailingOnceAuthority(runtime.ExpectedProfile!, mode);
        int releasedSlots = 0;
        var firstSlotReleased = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var lateFaultObserved = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var binding = new CustodyBinding(runtime, authority, allowed, null, () => true, maxConcurrentReadyProbes: 1,
            onSlotReleased: () =>
            {
                if (Interlocked.Increment(ref releasedSlots) == 1) { firstSlotReleased.TrySetResult(); }
            },
            onLateFaultObserved: () => lateFaultObserved.TrySetResult());

        try
        {
            (await binding.ReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
            if (isLateFault)
            {
                Volatile.Read(ref releasedSlots).ShouldBe(0);
                Task<bool> saturated = binding.ReadyAsync(TestContext.Current.CancellationToken);
                saturated.IsCompletedSuccessfully.ShouldBeTrue();
                (await saturated).ShouldBeFalse();
                authority.ProfileCalls.ShouldBe(1);

                authority.FailPending(new InvalidOperationException("late-authority-fault"));
                await lateFaultObserved.Task.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);
                await firstSlotReleased.Task.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);
            }
            else
            {
                Volatile.Read(ref releasedSlots).ShouldBe(1);
            }
        }
        finally
        {
            authority.FailPending(new InvalidOperationException("cleanup"));
        }

        (await binding.ReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
        Volatile.Read(ref releasedSlots).ShouldBe(2);
    }

    private static JsonArray FullAllowed()
    {
        JsonArray allowed = [];
        foreach (string tenant in new[] { "tenant-a", "tenant-b" })
        foreach (string purpose in new[] { "TrustedEnvelope", "ContentDigest" })
        { allowed.Add(new JsonObject { ["tenantId"] = tenant, ["purpose"] = purpose }); }
        return allowed;
    }

    private sealed class HangingCustodyAuthority(PlatformSigningProfile profile, bool hangOnProfile, int expectedHangs = 1, bool returnValidInventoryOnRelease = false) : IDaprPlatformHmacAuthority
    {
        private readonly TaskCompletionSource _gate = new(TaskCreationOptions.RunContinuationsAsynchronously);
        private readonly TaskCompletionSource _allEntered = new(TaskCreationOptions.RunContinuationsAsynchronously);
        private readonly TaskCompletionSource<CancellationToken> _observed = new(TaskCreationOptions.RunContinuationsAsynchronously);
        private int _calls;
        private int _profileCalls;
        private int _resolveCalls;
        private int _enteredHangs;
        private volatile bool _stopHanging;

        public int Calls => Volatile.Read(ref _calls);

        public int ProfileCalls => Volatile.Read(ref _profileCalls);

        public int ResolveCalls => Volatile.Read(ref _resolveCalls);

        public Task AllEntered => _allEntered.Task;

        public Task<CancellationToken> ObservedToken => _observed.Task;

        public void StopHanging() => _stopHanging = true;

        public void Release() => _gate.TrySetResult();

        public PlatformSigningProfile? GetCurrentProfile(string profileReference)
        {
            Interlocked.Increment(ref _calls);
            Interlocked.Increment(ref _profileCalls);
            return profile;
        }

        public async ValueTask<PlatformSigningProfile?> GetCurrentProfileAsync(string profileReference, CancellationToken cancellationToken)
        {
            Interlocked.Increment(ref _calls);
            Interlocked.Increment(ref _profileCalls);
            if (hangOnProfile && !_stopHanging)
            {
                _observed.TrySetResult(cancellationToken);
                if (Interlocked.Increment(ref _enteredHangs) >= expectedHangs) { _allEntered.TrySetResult(); }
                await _gate.Task.ConfigureAwait(false);
            }

            return profile;
        }

        public async ValueTask<DaprPlatformHmacInventory?> ResolveAsync(string authorityReference, PlatformHmacScope scope, string? version, CancellationToken cancellationToken)
        {
            Interlocked.Increment(ref _calls);
            Interlocked.Increment(ref _resolveCalls);
            if (!hangOnProfile && !_stopHanging)
            {
                _observed.TrySetResult(cancellationToken);
                if (Interlocked.Increment(ref _enteredHangs) >= expectedHangs) { _allEntered.TrySetResult(); }
                await _gate.Task.ConfigureAwait(false);
            }

            return returnValidInventoryOnRelease ? ValidInventory(authorityReference, scope) : null;
        }
    }

    private sealed class FailingOnceAuthority(PlatformSigningProfile profile, string mode) : IDaprPlatformHmacAuthority
    {
        private readonly TaskCompletionSource _gate = new(TaskCreationOptions.RunContinuationsAsynchronously);
        private int _profileCalls;
        private int _injected;

        public int ProfileCalls => Volatile.Read(ref _profileCalls);

        public void FailPending(Exception error) => _gate.TrySetException(error);

        public PlatformSigningProfile? GetCurrentProfile(string profileReference) => profile;

        public ValueTask<PlatformSigningProfile?> GetCurrentProfileAsync(string profileReference, CancellationToken cancellationToken)
        {
            Interlocked.Increment(ref _profileCalls);
            if (mode.EndsWith("-profile", StringComparison.Ordinal) && Interlocked.Exchange(ref _injected, 1) == 0)
            {
                return mode switch
                {
                    "sync-profile" => throw new InvalidOperationException("sync-profile-failure"),
                    "faulted-profile" => ValueTask.FromException<PlatformSigningProfile?>(new InvalidOperationException("faulted-profile-failure")),
                    "late-fault-profile" => new ValueTask<PlatformSigningProfile?>(AwaitGateProfileAsync()),
                    _ => ValueTask.FromResult<PlatformSigningProfile?>(profile),
                };
            }

            return ValueTask.FromResult<PlatformSigningProfile?>(profile);
        }

        public ValueTask<DaprPlatformHmacInventory?> ResolveAsync(string authorityReference, PlatformHmacScope scope, string? version, CancellationToken cancellationToken)
        {
            if (mode.EndsWith("-resolve", StringComparison.Ordinal) && Interlocked.Exchange(ref _injected, 1) == 0)
            {
                return mode switch
                {
                    "sync-resolve" => throw new InvalidOperationException("sync-resolve-failure"),
                    "faulted-resolve" => ValueTask.FromException<DaprPlatformHmacInventory?>(new InvalidOperationException("faulted-resolve-failure")),
                    "late-fault-resolve" => new ValueTask<DaprPlatformHmacInventory?>(AwaitGateResolveAsync(authorityReference, scope)),
                    _ => ValueTask.FromResult<DaprPlatformHmacInventory?>(ValidInventory(authorityReference, scope)),
                };
            }

            return ValueTask.FromResult<DaprPlatformHmacInventory?>(ValidInventory(authorityReference, scope));
        }

        private async Task<PlatformSigningProfile?> AwaitGateProfileAsync()
        {
            await _gate.Task.ConfigureAwait(false);
            return profile;
        }

        private async Task<DaprPlatformHmacInventory?> AwaitGateResolveAsync(string authorityReference, PlatformHmacScope scope)
        {
            await _gate.Task.ConfigureAwait(false);
            return ValidInventory(authorityReference, scope);
        }
    }

    private static DaprPlatformHmacInventory ValidInventory(string authorityReference, PlatformHmacScope scope)
    {
        DateTimeOffset now = DateTimeOffset.UtcNow;
        return new(authorityReference, "stable-revision", scope,
            new("offline-v1", PlatformHmacKeyState.Active, now.AddHours(-1), now.AddHours(1), null),
            "store", "credential", "exact-reference", "2", "hmacKey", now.AddSeconds(-1), now.AddSeconds(20));
    }

    private sealed class DenyingInvoker : ISecretsDaprInvoker
    {
        public List<string> Methods { get; } = [];
        public Task<string?> InvokeAsync(string appId, string method, string jsonBody, CancellationToken cancellationToken)
        { Methods.Add(method); return Task.FromResult<string?>(null); }
    }

    private sealed class ProofAuthority(PlatformSigningProfile profile, string scenario) : IDaprPlatformHmacAuthority
    {
        public PlatformSigningProfile? GetCurrentProfile(string reference) => profile;
        public ValueTask<DaprPlatformHmacInventory?> ResolveAsync(string reference, PlatformHmacScope scope, string? version, CancellationToken token)
        {
            DateTimeOffset now = DateTimeOffset.UtcNow;
            return ValueTask.FromResult<DaprPlatformHmacInventory?>(scenario == "missing" ? null : new(reference, "stable-revision",
                scenario == "foreign-scope" ? new("foreign", scope.Purpose) : scope,
                new("offline-v1", scenario == "revoked" ? PlatformHmacKeyState.Revoked : PlatformHmacKeyState.Active, now.AddHours(-1), now.AddHours(1),
                    scenario == "active-with-retired-at" ? now.AddMinutes(-1) : null),
                scenario == "foreign-store" ? "foreign" : "store", "credential", "exact-reference", "2", "hmacKey", now.AddSeconds(-1),
                scenario == "stale" ? now.AddSeconds(-1) : now.AddSeconds(20)));
        }
    }

    private sealed class FixtureKeys : IPlatformHmacKeyProvider
    {
        public ValueTask<PlatformHmacKeyResolution> ResolveAsync(PlatformHmacScope scope, string? version = null, CancellationToken cancellationToken = default)
            => ValueTask.FromResult(new PlatformHmacKeyResolution(CustodyStatus.Succeeded, new(scope,
                new("offline-v1", PlatformHmacKeyState.Active, DateTimeOffset.UtcNow.AddHours(-1), DateTimeOffset.UtcNow.AddHours(1), null),
                Enumerable.Repeat((byte)0x42, 32).ToArray())));
    }

    private sealed class FixtureProfile(PlatformSigningProfile profile) : IPlatformSigningProfileProvider
    { public PlatformSigningProfile? GetCurrent() => profile; }

    private sealed class Fixture(WebApplication app, RSA signing, HttpClient client) : IAsyncDisposable
    {
        public HttpClient Client { get; } = client;
        public string Token(string scenario)
        {
            using RSA other = RSA.Create(2048);
            List<Claim> claims = [new("azp", scenario == "foreign-caller" ? "foreign" : "offline-caller"),
                new("eventstore:tenant", scenario == "wrong-tenant" ? "tenant-b" : "tenant-a")];
            if (scenario != "missing-operation") { claims.Add(new("eventstore:operation", "custody:digest")); }
            return new JwtSecurityTokenHandler().WriteToken(new JwtSecurityToken(scenario == "wrong-issuer" ? "https://foreign.example" : Issuer,
                scenario == "wrong-audience" ? "foreign" : scenario == "audience-trailing-slash" ? "ext-secrets-1-custody/" : "ext-secrets-1-custody", claims,
                DateTime.UtcNow.AddMinutes(-2), scenario == "expired" ? DateTime.UtcNow.AddMinutes(-1) : DateTime.UtcNow.AddMinutes(1),
                new SigningCredentials(new RsaSecurityKey(scenario == "wrong-signature" ? other : signing), SecurityAlgorithms.RsaSha256)));
        }
        public static async Task<Fixture> Start(bool bound = false, CustodyBinding? bindingOverride = null)
        {
            var builder = WebApplication.CreateBuilder();
            builder.Logging.ClearProviders();
            builder.WebHost.ConfigureKestrel(options => options.Listen(IPAddress.Loopback, 0));
            builder.Configuration.AddInMemoryCollection(new Dictionary<string, string?> { ["Custody:CallerIssuer"] = Issuer,
                ["Custody:EnrolledCallerIds:0"] = "offline-caller", ["APP_API_TOKEN"] = "offline-channel" });
            CustodyHttp.AddAuthentication(builder.Services, builder.Configuration);
            RSA signing = RSA.Create(2048);
            builder.Services.PostConfigure<JwtBearerOptions>(JwtBearerDefaults.AuthenticationScheme, options =>
            {
                var configuration = new OpenIdConnectConfiguration { Issuer = Issuer };
                configuration.SigningKeys.Add(new RsaSecurityKey(signing));
                options.ConfigurationManager = new StaticConfigurationManager<OpenIdConnectConfiguration>(configuration);
            });
            CustodyBinding binding = bindingOverride ?? CustodyBinding.Compose(builder.Services, new(), new DenyingInvoker(), Allowed(), () => false);
            if (bound)
            {
                builder.Services.Replace(ServiceDescriptor.Singleton<IPlatformHmacKeyProvider>(new FixtureKeys()));
                builder.Services.Replace(ServiceDescriptor.Singleton<IPlatformSigningProfileProvider>(new FixtureProfile(Runtime().ExpectedProfile!)));
            }
            WebApplication app = builder.Build();
            CustodyHttp.Map(app, binding);
            await app.StartAsync(TestContext.Current.CancellationToken);
            return new(app, signing, new HttpClient { BaseAddress = new Uri(app.Urls.Single()) });
        }
        public async ValueTask DisposeAsync() { Client.Dispose(); signing.Dispose(); await app.DisposeAsync(); }
    }
}
