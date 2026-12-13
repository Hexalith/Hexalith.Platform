using System.Security.Claims;
using System.Security.Cryptography;
using NSubstitute;
using Shouldly;

namespace Hexalith.Platform.Custody.Tests;

/// <summary>Actual private candidate credential canonical HMAC/current machine boundary with synthetic independent enrollment/custody; no installed ACL or live identity proof.</summary>
public sealed class PrivateOwnerOperationAuthenticatorTests
{
    private static PrivateOwnerOperationScope Scope() => new("system", "replay/issuer/nonce", "RegisterTrustedEnvelopeFirstSeen", "TrustedEnvelopeFirstSeenV1", new string('A', 64), "digest-v1", "tenant-a");
    private static ClaimsPrincipal Caller(string subject = "dedicated-machine", string client = "private-verifier", string audience = "private-owner")
        => new(new ClaimsIdentity(new[] { new Claim("iss", "machine-issuer"), new Claim("sub", subject), new Claim("azp", client), new Claim("aud", audience) }, "independently-authenticated-jwt"));
    private static PrivateOwnerOperationGrant Grant(CustodyFixtureClock clock) => new("machine-issuer", "dedicated-machine", "private-verifier", "private-owner", Scope(),
        "independent-enrollment/acl", 4, true, clock.Now.AddDays(-1), clock.Now.AddDays(1));

    /// <summary>Actual custody tag permits only the authenticated dedicated exact machine and immutable owner operation; it is a separate candidate format.</summary>
    [Fact]
    public async Task ExactPrivateCredentialBindsAuthenticatedMachineAndOperation()
    {
        var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock); var keys = new CustodyFixtureKeyProvider(clock);
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>(); grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(Grant(clock));
        var authorizer = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants);
        var credential = (await authorizer.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken))!;
        credential.ShouldNotBeNull(); (await authorizer.AuthorizeAsync(Caller(), Scope(), credential, TestContext.Current.CancellationToken)).ShouldBeTrue();
        var second = (await authorizer.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken))!; second.DeliveryNonce.ShouldNotBe(credential.DeliveryNonce);
        keys.Snapshots.ShouldAllBe(key => key.IsDisposed && key.Scope.Purpose == PlatformHmacPurpose.PrivateOwnerOperation);
    }

    [Fact]
    public async Task PrivateCredentialCannotUseEnvelopeKeysOrTheGenericDigest()
    {
        var clock = new CustodyFixtureClock();
        var profiles = new CustodyFixtureProfileProvider(clock);
        var keys = new CustodyFixtureKeyProvider(clock);
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>();
        var scope = Scope();
        var expectedKey = new PlatformHmacScope(scope.TenantId, PlatformHmacPurpose.PrivateOwnerOperation);
        var envelopeKey = expectedKey with { Purpose = PlatformHmacPurpose.TrustedEnvelope };
        CancellationToken token = TestContext.Current.CancellationToken;
        grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", scope, Arg.Any<CancellationToken>()).Returns(Grant(clock));
        var authenticator = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants);
        var credential = (await authenticator.IssueAsync(Caller(), scope, token)).ShouldNotBeNull();
        var requests = new List<PlatformHmacScope>();
        keys.Hook = (_, requested, version, _) =>
        {
            requests.Add(requested);
            return ValueTask.FromResult(keys.Create(envelopeKey, version));
        };

        (await authenticator.IssueAsync(Caller(), scope, token)).ShouldBeNull();
        (await authenticator.AuthorizeAsync(Caller(), scope, credential, token)).ShouldBeFalse();
        requests.ShouldBe([expectedKey, expectedKey]);
        (await new PlatformHmacService(keys, profiles, clock).DigestAsync(expectedKey, ["private"], cancellationToken: token))
            .Status.ShouldBe(CustodyStatus.Invalid);
        requests.Count.ShouldBe(2);
        keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    /// <summary>Wrong service/subject/audience, public unauthenticated caller, human classification, or operation substitution cannot release owner evidence.</summary>
    [Theory]
    [InlineData("subject")][InlineData("client")][InlineData("audience")][InlineData("unauthenticated")][InlineData("duplicate-sub")][InlineData("mixed-identities")]
    [InlineData("human")][InlineData("tenant")][InlineData("target-tenant")][InlineData("resource")][InlineData("method")][InlineData("contract")][InlineData("payload")]
    public async Task WrongCallerOrExactRequestAlwaysDenies(string vector)
    {
        var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock); var keys = new CustodyFixtureKeyProvider(clock);
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>();
        grants.ResolveCurrentAsync(Arg.Any<string>(), Arg.Any<string>(), Arg.Any<string>(), Arg.Any<PrivateOwnerOperationScope>(), Arg.Any<CancellationToken>()).Returns(Grant(clock));
        var authorizer = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants); var credential = (await authorizer.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken))!;
        var caller = vector switch { "subject" => Caller("human-or-other-service"), "client" => Caller(client: "workflow-or-public"), "audience" => Caller(audience: "public-api"),
            "unauthenticated" => new ClaimsPrincipal(new ClaimsIdentity()), _ => Caller() };
        if (vector == "mixed-identities") { caller = new ClaimsPrincipal(new[] { new ClaimsIdentity(authenticationType: "authenticated-unrelated-machine"), new ClaimsIdentity(Caller().Claims) }); }
        if (vector == "duplicate-sub") { ((ClaimsIdentity)caller.Identity!).AddClaim(new("sub", "other")); }
        if (vector == "human") { grants.ResolveCurrentAsync(Arg.Any<string>(), Arg.Any<string>(), Arg.Any<string>(), Arg.Any<PrivateOwnerOperationScope>(), Arg.Any<CancellationToken>()).Returns(Grant(clock) with { IsDedicatedServiceAccount = false }); }
        var scope = vector switch { "tenant" => Scope() with { TenantId = "tenant-a" }, "target-tenant" => Scope() with { AuthenticatedTargetTenantId = "tenant-b" },
            "resource" => Scope() with { ResourceId = "target/general-command" }, "method" => Scope() with { Method = "ExecuteTargetCommand" },
            "contract" => Scope() with { Contract = "GeneralCommandV1" }, "payload" => Scope() with { PayloadFingerprint = new string('B', 64) }, _ => Scope() };
        (await authorizer.AuthorizeAsync(caller, scope, credential, TestContext.Current.CancellationToken)).ShouldBeFalse(); keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }
    /// <summary>Changed tag/header/profile or current enrollment/key revocation and exclusive expiry deny; no credential manufactures private grant authority.</summary>
    [Theory]
    [InlineData("tag")][InlineData("profile")][InlineData("issuer")][InlineData("nonce")][InlineData("binding")][InlineData("revocation")][InlineData("expiry")]
    public async Task ForgedOrStaleCredentialCannotAuthorize(string vector)
    {
        var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock); var keys = new CustodyFixtureKeyProvider(clock);
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>(); grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(Grant(clock));
        var authorizer = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants); var credential = (await authorizer.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken))!;
        credential = vector switch { "tag" => credential with { Tag = new string('0', 64) }, "profile" => credential with { ProfileVersion = "changed" },
            "issuer" => credential with { Issuer = "self-issued" }, "nonce" => credential with { DeliveryNonce = new string('0', 64) }, "binding" => credential with { BindingRevision = 5 }, _ => credential };
        if (vector == "revocation") { keys.RevokedVersion = credential.SigningKeyVersion; }
        if (vector == "expiry") { clock.Now = credential.ExclusiveExpiry; }
        (await authorizer.AuthorizeAsync(Caller(), Scope(), credential, TestContext.Current.CancellationToken)).ShouldBeFalse();
    }
    /// <summary>Missing configuration/current grant denies before key resolution; withdrawal during final grant read withholds an otherwise valid tag.</summary>
    [Fact]
    public async Task MissingOrWithdrawnCurrentGrantFailsClosed()
    {
        var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock); var keys = new CustodyFixtureKeyProvider(clock);
        (await new PrivateOwnerOperationAuthenticator(keys, profiles, clock).IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldBeNull(); keys.Calls.ShouldBe(0);
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>(); int reads = 0;
        grants.ResolveCurrentAsync(Arg.Any<string>(), Arg.Any<string>(), Arg.Any<string>(), Arg.Any<PrivateOwnerOperationScope>(), Arg.Any<CancellationToken>()).Returns(_ => ++reads == 1 ? Grant(clock) : null);
        (await new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants).IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldBeNull(); keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }
    /// <summary>Cancellation after private provider entry completes independently and disposes the actual late owned key.</summary>
    [Fact]
    public async Task CancellationDuringPrivateKeyReadPreservesOriginalTokenAndClearsLateKey()
    {
        var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock); var keys = new CustodyFixtureKeyProvider(clock);
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>(); grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(Grant(clock));
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously); var pending = new TaskCompletionSource<PlatformHmacKeyResolution>(TaskCreationOptions.RunContinuationsAsynchronously);
        keys.Hook = (_, _, _, _) => { entered.TrySetResult(); return new(pending.Task); }; using var cancellation = new CancellationTokenSource();
        var read = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants).IssueAsync(Caller(), Scope(), cancellation.Token);
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken); cancellation.Cancel();
        var exception = await Should.ThrowAsync<OperationCanceledException>(() => read.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken)); exception.CancellationToken.ShouldBe(cancellation.Token);
        var late = keys.Create(new("system", PlatformHmacPurpose.PrivateOwnerOperation), null); pending.SetResult(late);
        using var watchdog = new CancellationTokenSource(TimeSpan.FromSeconds(5)); while (!late.Key!.IsDisposed) { await Task.Delay(10, watchdog.Token); }
        late.Key.IsDisposed.ShouldBeTrue();
    }
    /// <summary>Both synchronous profile observations stay within the original caller/budget and cannot release a late credential.</summary>
    [Theory]
    [InlineData(false, false)]
    [InlineData(false, true)]
    [InlineData(true, false)]
    [InlineData(true, true)]
    public async Task SuspendedProfileReadIsBounded(bool finalRead, bool deadlineExpires)
    {
        var (clock, advance) = PrivateOwnerDeadlineTestClock.Create();
        var fixture = new CustodyFixtureClock { Now = clock.GetUtcNow() };
        var keys = new CustodyFixtureKeyProvider(fixture);
        var profile = new CustodyFixtureProfileProvider(fixture).Profile;
        var profiles = Substitute.For<IPlatformSigningProfileProvider>();
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>();
        grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(Grant(fixture));
        using var release = new ManualResetEventSlim();
        using var cancellation = new CancellationTokenSource();
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var finished = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        int reads = 0;
        profiles.GetCurrent().Returns(_ =>
        {
            if (Interlocked.Increment(ref reads) != (finalRead ? 2 : 1)) { return profile; }
            entered.SetResult(); release.Wait(); finished.SetResult(); return profile;
        });
        var authenticator = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants);
        var operation = Task.Run(() => authenticator.IssueAsync(Caller(), Scope(), cancellation.Token), TestContext.Current.CancellationToken);
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken);
        try
        {
            if (deadlineExpires)
            {
                advance(TimeSpan.FromSeconds(30));
                (await operation.WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken)).ShouldBeNull();
            }
            else
            {
                cancellation.Cancel();
                var error = await Should.ThrowAsync<OperationCanceledException>(() => operation.WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken));
                error.CancellationToken.ShouldBe(cancellation.Token);
            }
            keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
            int calls = keys.Calls;
            release.Set(); await finished.Task.WaitAsync(TimeSpan.FromSeconds(2), TestContext.Current.CancellationToken);
            keys.Calls.ShouldBe(calls);
            if (!finalRead) { calls.ShouldBe(0); }
        }
        finally { release.Set(); }
    }

    /// <summary>A final completed profile cannot release credentials after elapsed time exhausts the original budget.</summary>
    [Fact]
    public async Task FinalProfileCompletingAfterBudgetCannotReleaseCredential()
    {
        var (clock, advance) = PrivateOwnerDeadlineTestClock.Create();
        var fixture = new CustodyFixtureClock { Now = clock.GetUtcNow() };
        var keys = new CustodyFixtureKeyProvider(fixture);
        var profile = new CustodyFixtureProfileProvider(fixture).Profile;
        var profiles = Substitute.For<IPlatformSigningProfileProvider>(); int reads = 0;
        profiles.GetCurrent().Returns(_ => { if (++reads == 2) { advance(TimeSpan.FromSeconds(30)); } return profile; });
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>();
        grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(Grant(fixture));
        (await new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants).IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldBeNull();
        keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    /// <summary>A key that expires during the final authority reads cannot release a credential.</summary>
    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task KeyExpiringDuringFinalAuthorityReadCannotReleaseCredential(bool expireDuringGrant)
    {
        var (clock, advance) = PrivateOwnerDeadlineTestClock.Create();
        var fixture = new CustodyFixtureClock { Now = clock.GetUtcNow() };
        TimeSpan lifetime = TimeSpan.FromSeconds(1);
        var metadata = new PlatformHmacKeyMetadata("key-v1", PlatformHmacKeyState.Active,
            fixture.Now.AddMinutes(-1), fixture.Now.Add(lifetime), null);
        var keys = new CustodyFixtureKeyProvider(fixture);
        keys.Hook = (_, scope, _, _) =>
        {
            var snapshot = new PlatformHmacKeySnapshot(scope, metadata, new byte[32]);
            keys.Snapshots.Add(snapshot);
            return ValueTask.FromResult(new PlatformHmacKeyResolution(CustodyStatus.Succeeded, snapshot));
        };

        var profile = new CustodyFixtureProfileProvider(fixture).Profile;
        var profiles = Substitute.For<IPlatformSigningProfileProvider>();
        var grant = Grant(fixture);
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>();
        int profileReads = 0, grantReads = 0;
        profiles.GetCurrent().Returns(_ =>
        {
            if (Interlocked.Increment(ref profileReads) == 2 && !expireDuringGrant) { advance(lifetime); }
            return profile;
        });
        grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(_ =>
        {
            if (Interlocked.Increment(ref grantReads) == 2 && expireDuringGrant) { advance(lifetime); }
            return grant;
        });

        var authenticator = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants);
        (await authenticator.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldBeNull();
        keys.Calls.ShouldBe(2);
        profileReads.ShouldBe(2);
        grantReads.ShouldBe(2);
        clock.GetUtcNow().ShouldBe(metadata.VerifyUntil);
        keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    /// <summary>Private authorization accepts the exact retained signing version within rotation overlap.</summary>
    [Fact]
    public async Task CredentialIssuedBeforeRotationAuthorizesOnlyWithinOverlap()
    {
        var clock = new CustodyFixtureClock();
        var profiles = new CustodyFixtureProfileProvider(clock);
        var keys = new CustodyFixtureKeyProvider(clock);
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>();
        grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(Grant(clock));
        var authenticator = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants);
        CancellationToken token = TestContext.Current.CancellationToken;

        PrivateOwnerOperationCredential credential = (await authenticator.IssueAsync(Caller(), Scope(), token)).ShouldNotBeNull();
        keys.RetiredAt = clock.Now;
        keys.CurrentVersion = "key-v2";
        clock.Now += TimeSpan.FromSeconds(1);

        (await authenticator.AuthorizeAsync(Caller(), Scope(), credential, token)).ShouldBeTrue();
        keys.Snapshots.Count.ShouldBe(4);
        keys.Snapshots.Skip(2).ShouldAllBe(key => key.Metadata.Version == credential.SigningKeyVersion
            && key.Metadata.State == PlatformHmacKeyState.Retained);

        clock.Now = keys.RetiredAt.Value + profiles.Profile!.RotationOverlap;
        credential.ExclusiveExpiry.ShouldBeGreaterThan(clock.Now);
        (await authenticator.AuthorizeAsync(Caller(), Scope(), credential, token)).ShouldBeFalse();
        keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    /// <summary>Every caller identity carrier rejects strict malformed UTF-8 or more than 2048 encoded bytes before grant or key invocation.</summary>
    [Theory]
    [InlineData("tenant", false)][InlineData("tenant", true)]
    [InlineData("resource", false)][InlineData("resource", true)]
    [InlineData("method", false)][InlineData("method", true)]
    [InlineData("contract", false)][InlineData("contract", true)]
    [InlineData("digest", false)][InlineData("digest", true)]
    [InlineData("target", false)][InlineData("target", true)]
    [InlineData("iss", false)][InlineData("iss", true)]
    [InlineData("sub", false)][InlineData("sub", true)]
    [InlineData("azp", false)][InlineData("azp", true)]
    [InlineData("aud", false)][InlineData("aud", true)]
    public async Task InvalidIdentityCarrierDeniesBeforeGrantAndKey(string field, bool malformed)
    {
        string text = malformed ? "\uD800" : new string('é', 1025); var scope = Scope(); var caller = Caller();
        scope = field switch { "tenant" => scope with { TenantId = text }, "resource" => scope with { ResourceId = text }, "method" => scope with { Method = text },
            "contract" => scope with { Contract = text }, "digest" => scope with { DigestKeyVersion = text }, "target" => scope with { AuthenticatedTargetTenantId = text }, _ => scope };
        if (field is "iss" or "sub" or "azp" or "aud")
        { var identity = (ClaimsIdentity)caller.Identity!; identity.RemoveClaim(identity.FindFirst(field)!); identity.AddClaim(new(field, text)); }
        var clock = new CustodyFixtureClock(); var keys = new CustodyFixtureKeyProvider(clock); var grants = Substitute.For<IPrivateOwnerOperationGrantSource>();
        grants.ResolveCurrentAsync(Arg.Any<string>(), Arg.Any<string>(), Arg.Any<string>(), Arg.Any<PrivateOwnerOperationScope>(), Arg.Any<CancellationToken>())
            .Returns(call => Grant(clock) with { Scope = call.Arg<PrivateOwnerOperationScope>(), MachineIssuer = caller.FindFirst("iss")!.Value,
                MachineSubject = caller.FindFirst("sub")!.Value, MachineClient = caller.FindFirst("azp")!.Value, MachineAudience = caller.FindFirst("aud")!.Value });
        (await new PrivateOwnerOperationAuthenticator(keys, new CustodyFixtureProfileProvider(clock), clock, grants).IssueAsync(caller, scope, TestContext.Current.CancellationToken)).ShouldBeNull();
        grants.ReceivedCalls().ShouldBeEmpty(); keys.Calls.ShouldBe(0);
        grants.ResolveCurrentAsync(Arg.Any<string>(), Arg.Any<string>(), Arg.Any<string>(), Arg.Any<PrivateOwnerOperationScope>(), Arg.Any<CancellationToken>()).Returns(Grant(clock));
        var authorizer = new PrivateOwnerOperationAuthenticator(keys, new CustodyFixtureProfileProvider(clock), clock, grants);
        var credential = (await authorizer.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken))!; credential.ShouldNotBeNull();
        int keyCalls = keys.Calls; grants.ClearReceivedCalls();
        (await authorizer.AuthorizeAsync(caller, scope, credential, TestContext.Current.CancellationToken)).ShouldBeFalse();
        grants.ReceivedCalls().ShouldBeEmpty(); keys.Calls.ShouldBe(keyCalls); keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    /// <summary>Returned profile/grant/key identifiers are validated before canonical credential construction, and every acquired key is retired.</summary>
    [Theory]
    [InlineData("profile", false)][InlineData("profile", true)][InlineData("issuer", false)][InlineData("issuer", true)]
    [InlineData("audience", false)][InlineData("audience", true)][InlineData("grant", false)][InlineData("grant", true)][InlineData("key", false)][InlineData("key", true)]
    public async Task InvalidReturnedIdentityCannotReleaseCredential(string field, bool malformed)
    {
        string text = malformed ? "\uD800" : new string('é', 1025); var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock);
        profiles.Profile = field switch { "profile" => profiles.Profile! with { Version = text }, "issuer" => profiles.Profile! with { Issuer = text }, "audience" => profiles.Profile! with { Audience = text }, _ => profiles.Profile };
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>(); grants.ResolveCurrentAsync(Arg.Any<string>(), Arg.Any<string>(), Arg.Any<string>(), Arg.Any<PrivateOwnerOperationScope>(), Arg.Any<CancellationToken>())
            .Returns(Grant(clock) with { AuthorityReference = field == "grant" ? text : Grant(clock).AuthorityReference });
        var keys = Substitute.For<IPlatformHmacKeyProvider>(); var snapshots = new List<PlatformHmacKeySnapshot>();
        keys.ResolveAsync(Arg.Any<PlatformHmacScope>(), Arg.Any<string?>(), Arg.Any<CancellationToken>()).Returns(call =>
        {
            var snapshot = new PlatformHmacKeySnapshot(call.Arg<PlatformHmacScope>(), new(field == "key" ? text : "key-v1", PlatformHmacKeyState.Active, clock.Now.AddDays(-1), clock.Now.AddDays(1), null), new byte[32]);
            snapshots.Add(snapshot); return ValueTask.FromResult(new PlatformHmacKeyResolution(CustodyStatus.Succeeded, snapshot));
        });
        (await new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants).IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldBeNull();
        if (field != "key") { keys.ReceivedCalls().ShouldBeEmpty(); }
        snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    /// <summary>Exactly 2048 strict UTF-8 bytes remain usable across scope, machine, profile, independent grant and signing-key carriers.</summary>
    [Fact]
    public async Task ValidMaximumIdentityCarrierStillIssuesAndAuthorizes()
    {
        string text = new('é', 1024); var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock);
        profiles.Profile = profiles.Profile! with { Version = text, Issuer = text, Audience = text };
        var scope = new PrivateOwnerOperationScope(text, text, text, text, new string('A', 64), text, text);
        var caller = new ClaimsPrincipal(new ClaimsIdentity(new[] { new Claim("iss", text), new Claim("sub", text), new Claim("azp", text), new Claim("aud", text) }, "independent-machine"));
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>(); grants.ResolveCurrentAsync(text, text, text, scope, Arg.Any<CancellationToken>())
            .Returns(new PrivateOwnerOperationGrant(text, text, text, text, scope, text, 1, true, clock.Now.AddDays(-1), clock.Now.AddDays(1)));
        var keys = Substitute.For<IPlatformHmacKeyProvider>(); var snapshots = new List<PlatformHmacKeySnapshot>();
        keys.ResolveAsync(Arg.Any<PlatformHmacScope>(), Arg.Any<string?>(), Arg.Any<CancellationToken>()).Returns(call =>
        { var key = new PlatformHmacKeySnapshot(call.Arg<PlatformHmacScope>(), new(text, PlatformHmacKeyState.Active, clock.Now.AddDays(-1), clock.Now.AddDays(1), null), new byte[32]); snapshots.Add(key); return ValueTask.FromResult(new PlatformHmacKeyResolution(CustodyStatus.Succeeded, key)); });
        var authenticator = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants);
        var credential = (await authenticator.IssueAsync(caller, scope, TestContext.Current.CancellationToken))!; credential.ShouldNotBeNull();
        (await authenticator.AuthorizeAsync(caller, scope, credential, TestContext.Current.CancellationToken)).ShouldBeTrue(); snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    /// <summary>Grant bounds are instants: an offset-equivalent non-UTC representation of a current grant still issues and authorizes.</summary>
    [Theory]
    [InlineData(120)]
    [InlineData(-300)]
    [InlineData(330)]
    public async Task GrantBoundsWithEquivalentOffsetIssueAndAuthorize(int offsetMinutes)
    {
        var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock); var keys = new CustodyFixtureKeyProvider(clock);
        TimeSpan offset = TimeSpan.FromMinutes(offsetMinutes); var utc = Grant(clock);
        var grant = utc with { NotBefore = utc.NotBefore.ToOffset(offset), ValidUntil = utc.ValidUntil.ToOffset(offset) };
        grant.NotBefore.Offset.ShouldBe(offset); grant.ValidUntil.Offset.ShouldBe(offset);
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>(); grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(grant);
        var authenticator = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants);
        var credential = (await authenticator.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldNotBeNull();
        (await authenticator.AuthorizeAsync(Caller(), Scope(), credential, TestContext.Current.CancellationToken)).ShouldBeTrue();
        keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    /// <summary>Grant bounds that exclude the current instant deny before key resolution whatever offset expresses them.</summary>
    [Theory]
    [InlineData("expired", 120)]
    [InlineData("expired", -300)]
    [InlineData("not-yet-valid", 120)]
    [InlineData("not-yet-valid", -300)]
    public async Task GrantOutsideCurrentInstantIsRefusedWhateverOffset(string vector, int offsetMinutes)
    {
        var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock); var keys = new CustodyFixtureKeyProvider(clock);
        TimeSpan offset = TimeSpan.FromMinutes(offsetMinutes);
        var grant = vector == "expired"
            ? Grant(clock) with { NotBefore = clock.Now.AddDays(-2).ToOffset(offset), ValidUntil = clock.Now.ToOffset(offset) }
            : Grant(clock) with { NotBefore = clock.Now.AddTicks(1).ToOffset(offset), ValidUntil = clock.Now.AddDays(1).ToOffset(offset) };
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>(); grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(grant);
        (await new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants).IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldBeNull();
        keys.Calls.ShouldBe(0);
    }

    /// <summary>The canonical tag covers instants, not their representation: re-expressing a credential with equivalent offsets still authorizes.</summary>
    [Theory]
    [InlineData(120, 120)]
    [InlineData(-420, -420)]
    [InlineData(330, -180)]
    public async Task CredentialReExpressedWithEquivalentOffsetStillAuthorizes(int issuedOffsetMinutes, int expiryOffsetMinutes)
    {
        var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock); var keys = new CustodyFixtureKeyProvider(clock);
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>(); grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(Grant(clock));
        var authenticator = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants);
        var credential = (await authenticator.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldNotBeNull();
        var shifted = credential with { IssuedAt = credential.IssuedAt.ToOffset(TimeSpan.FromMinutes(issuedOffsetMinutes)), ExclusiveExpiry = credential.ExclusiveExpiry.ToOffset(TimeSpan.FromMinutes(expiryOffsetMinutes)) };
        shifted.IssuedAt.Offset.ShouldNotBe(TimeSpan.Zero); shifted.ExclusiveExpiry.Offset.ShouldNotBe(TimeSpan.Zero);
        (await authenticator.AuthorizeAsync(Caller(), Scope(), shifted, TestContext.Current.CancellationToken)).ShouldBeTrue();
        keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    /// <summary>An offset-shifted credential keeps its exact instant window: refused at its exclusive expiry and before its issue instant minus clock skew.</summary>
    [Theory]
    [InlineData("expiry")]
    [InlineData("not-yet-valid")]
    public async Task CredentialReExpressedWithOffsetIsRefusedOutsideItsInstantWindow(string vector)
    {
        var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock); var keys = new CustodyFixtureKeyProvider(clock);
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>(); grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(Grant(clock));
        var authenticator = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants);
        var credential = (await authenticator.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldNotBeNull();
        TimeSpan offset = TimeSpan.FromHours(2);
        var shifted = credential with { IssuedAt = credential.IssuedAt.ToOffset(offset), ExclusiveExpiry = credential.ExclusiveExpiry.ToOffset(offset) };
        DateTimeOffset edge = vector == "expiry" ? credential.ExclusiveExpiry : credential.IssuedAt - profiles.Profile!.ClockSkew;
        clock.Now = vector == "expiry" ? edge.AddTicks(-1) : edge;
        (await authenticator.AuthorizeAsync(Caller(), Scope(), shifted, TestContext.Current.CancellationToken)).ShouldBeTrue();
        clock.Now = vector == "expiry" ? edge : edge.AddTicks(-1);
        (await authenticator.AuthorizeAsync(Caller(), Scope(), shifted, TestContext.Current.CancellationToken)).ShouldBeFalse();
        keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    /// <summary>A clock reporting the current instant with a non-zero offset still issues a credential whose instants are expressed in UTC.</summary>
    [Fact]
    public async Task OffsetClockIssuesUtcCredential()
    {
        var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock); var keys = new CustodyFixtureKeyProvider(clock);
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>(); grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(Grant(clock));
        DateTimeOffset instant = clock.Now; clock.Now = instant.ToOffset(TimeSpan.FromHours(3));
        var authenticator = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants);
        var credential = (await authenticator.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldNotBeNull();
        credential.IssuedAt.Offset.ShouldBe(TimeSpan.Zero); credential.ExclusiveExpiry.Offset.ShouldBe(TimeSpan.Zero); credential.IssuedAt.ShouldBe(instant);
        (await authenticator.AuthorizeAsync(Caller(), Scope(), credential, TestContext.Current.CancellationToken)).ShouldBeTrue();
        keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    /// <summary>UTC credentials keep the exact pre-existing canonical bytes and tag: instants are signed as UTC round-trip text.</summary>
    [Fact]
    public async Task UtcCredentialTagMatchesGoldenCanonicalBytes()
    {
        var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock); var keys = new CustodyFixtureKeyProvider(clock);
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>(); grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(Grant(clock));
        var credential = (await new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants).IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldNotBeNull();
        var scope = Scope();
        string scopeHex = Convert.ToHexString(PlatformCanonicalBytes.Components([scope.TenantId, scope.ResourceId, scope.Method, scope.Contract, scope.PayloadFingerprint, scope.DigestKeyVersion, scope.AuthenticatedTargetTenantId]));
        byte[] canonical = PlatformCanonicalBytes.Components(["PrivateOwnerOperation.candidate.v1", "fixture-r1", "fixture-issuer", "fixture-audience", "machine-issuer", "dedicated-machine",
            "private-verifier", "private-owner", "independent-enrollment/acl", "4", scopeHex, "2026-10-06T12:00:00.0000000+00:00", "2026-10-06T12:05:00.0000000+00:00", credential.DeliveryNonce, "key-v1"]);
        byte[] expected = HMACSHA256.HashData(Enumerable.Repeat((byte)11, 32).ToArray(), canonical);
        credential.Tag.ShouldBe(Convert.ToHexStringLower(expected));
    }

    /// <summary>A missing, expired or not-yet-valid signing profile at the initial read refuses issue and authorize before any grant read or key resolution.</summary>
    [Theory]
    [InlineData("missing")]
    [InlineData("expired")]
    [InlineData("not-yet-valid")]
    public async Task InvalidInitialProfileRefusesBeforeGrantAndKey(string vector)
    {
        var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock); var keys = new CustodyFixtureKeyProvider(clock);
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>(); grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(Grant(clock));
        var authenticator = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants);
        var credential = (await authenticator.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldNotBeNull();
        var valid = profiles.Profile!;
        profiles.Profile = vector switch { "missing" => null, "expired" => valid with { ValidUntil = clock.Now }, _ => valid with { NotBefore = clock.Now.AddTicks(1) } };
        int keyCalls = keys.Calls; grants.ClearReceivedCalls();
        (await authenticator.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldBeNull();
        (await authenticator.AuthorizeAsync(Caller(), Scope(), credential, TestContext.Current.CancellationToken)).ShouldBeFalse();
        grants.ReceivedCalls().ShouldBeEmpty(); keys.Calls.ShouldBe(keyCalls); keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    /// <summary>A profile that expires or disappears by the final read withholds an otherwise valid credential after key resolution; the same setup first issues successfully as a baseline.</summary>
    [Theory]
    [InlineData("expired", false)]
    [InlineData("expired", true)]
    [InlineData("missing", false)]
    [InlineData("missing", true)]
    public async Task ProfileInvalidAtFinalReadCannotReleaseCredential(string vector, bool authorize)
    {
        var clock = new CustodyFixtureClock(); var keys = new CustodyFixtureKeyProvider(clock);
        var profile = new CustodyFixtureProfileProvider(clock).Profile! with { ValidUntil = clock.Now.AddMinutes(1) };
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>(); grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(Grant(clock));
        var profiles = Substitute.For<IPlatformSigningProfileProvider>(); bool invalidateAtFinalRead = false; int reads = 0;
        profiles.GetCurrent().Returns(_ =>
        {
            if (!invalidateAtFinalRead || Interlocked.Increment(ref reads) == 1) { return profile; }
            if (vector == "expired") { clock.Now = profile.ValidUntil; return profile; }
            return null;
        });
        var authenticator = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants);
        var credential = (await authenticator.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldNotBeNull();
        invalidateAtFinalRead = true; int keyCalls = keys.Calls;
        if (authorize) { (await authenticator.AuthorizeAsync(Caller(), Scope(), credential, TestContext.Current.CancellationToken)).ShouldBeFalse(); }
        else { (await authenticator.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldBeNull(); }
        reads.ShouldBe(2); keys.Calls.ShouldBe(keyCalls + 2); keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
        clock.Now.ShouldBeLessThan(credential.ExclusiveExpiry);
    }

    /// <summary>Profile validity is inclusive at NotBefore and exclusive at ValidUntil: both edges still issue and authorize.</summary>
    [Theory]
    [InlineData("not-before")]
    [InlineData("valid-until")]
    public async Task ProfileValidityEdgesStillIssueAndAuthorize(string edge)
    {
        var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock); var keys = new CustodyFixtureKeyProvider(clock);
        profiles.Profile = edge == "not-before" ? profiles.Profile! with { NotBefore = clock.Now } : profiles.Profile! with { ValidUntil = clock.Now.AddTicks(1) };
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>(); grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(Grant(clock));
        var authenticator = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants);
        var credential = (await authenticator.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldNotBeNull();
        (await authenticator.AuthorizeAsync(Caller(), Scope(), credential, TestContext.Current.CancellationToken)).ShouldBeTrue();
        keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    /// <summary>A second grant read returning a different still-valid grant withholds issue and authorize before the final profile read; the same setup first issues successfully as a baseline.</summary>
    [Theory]
    [InlineData("authority-reference", false)]
    [InlineData("authority-reference", true)]
    [InlineData("binding-revision", false)]
    [InlineData("binding-revision", true)]
    [InlineData("not-before", false)]
    [InlineData("not-before", true)]
    [InlineData("valid-until", false)]
    [InlineData("valid-until", true)]
    public async Task DifferentStillValidGrantAtFinalReadCannotReleaseCredential(string vector, bool authorize)
    {
        var clock = new CustodyFixtureClock(); var keys = new CustodyFixtureKeyProvider(clock);
        var profile = new CustodyFixtureProfileProvider(clock).Profile!;
        var profiles = Substitute.For<IPlatformSigningProfileProvider>(); int profileReads = 0;
        profiles.GetCurrent().Returns(_ => { Interlocked.Increment(ref profileReads); return profile; });
        var initial = Grant(clock);
        var replacement = vector switch
        {
            "authority-reference" => initial with { AuthorityReference = "independent-enrollment/acl-v2" },
            "binding-revision" => initial with { BindingRevision = initial.BindingRevision + 1 },
            "not-before" => initial with { NotBefore = initial.NotBefore.AddMinutes(1) },
            "valid-until" => initial with { ValidUntil = initial.ValidUntil.AddMinutes(1) },
            _ => throw new ArgumentOutOfRangeException(nameof(vector), vector, null),
        };
        replacement.ShouldNotBe(initial);
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>();
        int phase = 0; int grantReads = 0;
        grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>())
            .Returns(_ => phase switch
            {
                0 => initial,
                1 => Interlocked.Increment(ref grantReads) == 1 ? initial : replacement,
                _ => replacement,
            });
        var authenticator = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants);
        var credential = (await authenticator.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldNotBeNull();
        phase = 1; int keyCalls = keys.Calls; profileReads = 0;
        if (authorize) { (await authenticator.AuthorizeAsync(Caller(), Scope(), credential, TestContext.Current.CancellationToken)).ShouldBeFalse(); }
        else { (await authenticator.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldBeNull(); }
        grantReads.ShouldBe(2); profileReads.ShouldBe(1); keys.Calls.ShouldBe(keyCalls + 2);
        clock.Now.ShouldBeLessThan(credential.ExclusiveExpiry);
        phase = 2;
        (await authenticator.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldNotBeNull();
        keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    /// <summary>A freshly constructed value-equal grant on the second read (including offset-equivalent instant bounds) still issues and authorizes.</summary>
    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task ValueEqualFreshGrantAtFinalReadStillIssuesAndAuthorizes(bool offsetEquivalent)
    {
        var clock = new CustodyFixtureClock(); var profiles = new CustodyFixtureProfileProvider(clock); var keys = new CustodyFixtureKeyProvider(clock);
        var returned = new List<PrivateOwnerOperationGrant>();
        var grants = Substitute.For<IPrivateOwnerOperationGrantSource>();
        grants.ResolveCurrentAsync("machine-issuer", "dedicated-machine", "private-verifier", Scope(), Arg.Any<CancellationToken>()).Returns(_ =>
        {
            var freshScope = Scope();
            DateTimeOffset notBefore = offsetEquivalent && returned.Count % 2 == 1 ? clock.Now.AddDays(-1).ToOffset(TimeSpan.FromHours(2)) : clock.Now.AddDays(-1);
            DateTimeOffset validUntil = offsetEquivalent && returned.Count % 2 == 1 ? clock.Now.AddDays(1).ToOffset(TimeSpan.FromHours(-3)) : clock.Now.AddDays(1);
            var fresh = new PrivateOwnerOperationGrant("machine-issuer", "dedicated-machine", "private-verifier", "private-owner", freshScope,
                "independent-enrollment/acl", 4, true, notBefore, validUntil);
            returned.Add(fresh);
            return fresh;
        });
        var authenticator = new PrivateOwnerOperationAuthenticator(keys, profiles, clock, grants);
        var credential = (await authenticator.IssueAsync(Caller(), Scope(), TestContext.Current.CancellationToken)).ShouldNotBeNull();
        (await authenticator.AuthorizeAsync(Caller(), Scope(), credential, TestContext.Current.CancellationToken)).ShouldBeTrue();
        returned.Count.ShouldBe(4);
        ReferenceEquals(returned[0], returned[1]).ShouldBeFalse();
        ReferenceEquals(returned[0].Scope, returned[1].Scope).ShouldBeFalse();
        returned[1].ShouldBe(returned[0]);
        ReferenceEquals(returned[2], returned[3]).ShouldBeFalse();
        ReferenceEquals(returned[2].Scope, returned[3].Scope).ShouldBeFalse();
        returned[3].ShouldBe(returned[2]);
        if (offsetEquivalent)
        {
            returned[1].NotBefore.Offset.ShouldBe(TimeSpan.FromHours(2));
            returned[1].ValidUntil.Offset.ShouldBe(TimeSpan.FromHours(-3));
            returned[3].NotBefore.Offset.ShouldBe(TimeSpan.FromHours(2));
            returned[3].ValidUntil.Offset.ShouldBe(TimeSpan.FromHours(-3));
        }
        keys.Calls.ShouldBe(4);
        keys.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

}
