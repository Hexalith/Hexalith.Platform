using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;

using Microsoft.Extensions.DependencyInjection;

using Shouldly;

namespace Hexalith.Platform.Custody.Tests;

/// <summary>Offline authentication through the public operation, using only synthetic authority.</summary>
public sealed class ReleaseManifestHmacTests
{
    private const string Body = """
        {"AssuranceProfile":"SoloOperatorV1","DecisionPins":[{"AffectedEvaluations":["A","B"],"DecisionId":"fixture","DecisionVersion":"1","Outcome":"fixture"}],"DigestKeyVersion":"fixture-1","IssuedAt":"2026-12-27T00:00:00Z","ManifestVersion":"fixture-v1","OperationGateMatrixVersion":9,"ReleaseProfile":"RQ-R0","TopologyPosture":"SingleNodePilot"}
        """;
    private const string Tag = "2961168e356831f4d058ea45ad0b25ba29607909df38ef2a0ec5651337096c4c";
    private const string Version = "fixture-1";
    private static readonly byte[] Key = Enumerable.Range(0, 32).Select(i => (byte)i).ToArray();
    private static readonly PlatformHmacScope Scope = new("system", PlatformHmacPurpose.ReleaseManifest);
    private static readonly DateTimeOffset Now = new(2026, 12, 27, 12, 0, 0, TimeSpan.Zero);
    private static readonly PlatformHmacKeyMetadata Active = new(Version, PlatformHmacKeyState.Active, Now.AddHours(-1), Now.AddHours(1), null);
    private static readonly PlatformSigningProfile Profile = PlatformAcceptedEnvelopeTiming.Bind(
        "fixture-r1", "fixture-issuer", "fixture-audience", Now.AddDays(-1), Now.AddDays(1));

    private readonly CustodyFixtureClock _clock = new() { Now = Now };
    private readonly Authority _authority = new();

    private static string Document(string body = Body, string tag = Tag)
        => body[..^1] + ",\"HmacTag\":\"" + tag + "\"}";

    private static string TestTag(string canonical, byte[] key)
        => Convert.ToHexStringLower(HMACSHA256.HashData(key, Encoding.UTF8.GetBytes(canonical)));

    private Task<CustodyStatus> VerifyAsync(string document)
        => new ReleaseManifestHmacVerifier(_authority, _authority, _clock)
            .VerifyAsync(Encoding.UTF8.GetBytes(document), TestContext.Current.CancellationToken);

    [Fact]
    public async Task M1_KnownAnswerAndReorderedMembersUseOnlyExactSystemVersion()
    {
        (TestTag(Body, Key) == Tag).ShouldBeTrue();
        (await VerifyAsync(Document())).ShouldBe(CustodyStatus.Succeeded);
        (await VerifyAsync($$"""
            { "HmacTag": "{{Tag}}", "TopologyPosture": "SingleNodePilot",
              "ReleaseProfile": "RQ-R0", "OperationGateMatrixVersion": 9,
              "ManifestVersion": "fixture-v1", "IssuedAt": "2026-12-27T00:00:00Z",
              "DigestKeyVersion": "fixture-1", "DecisionPins": [
                { "Outcome": "fixture", "DecisionVersion": "1", "DecisionId": "fixture",
                  "AffectedEvaluations": [ "A", "B" ] } ], "AssuranceProfile": "SoloOperatorV1" }
            """)).ShouldBe(CustodyStatus.Succeeded);

        _authority.Lookups.Count.ShouldBe(4);
        _authority.Lookups.ShouldAllBe(request => request.Scope == Scope && request.Version == Version);
        _authority.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    [Theory]
    [InlineData("RQ-R1a")]
    [InlineData("RQ-R1b")]
    public async Task M1_OpaqueVersionAndTimestampAreAuthenticatedWithoutRewriting(string profile)
    {
        const string version = "Fixture-Key.2";
        string body = Body.Replace("RQ-R0", profile).Replace("SingleNodePilot", "OffNodeResilient")
            .Replace("00:00:00Z", "00:00:00.100Z").Replace(Version, version);
        _authority.Resolve = _ => Resolution(metadata: Active with { Version = version });
        (await VerifyAsync(Document(body, TestTag(body, Key)))).ShouldBe(CustodyStatus.Succeeded);
        _authority.Lookups.Count.ShouldBe(2);
        _authority.Lookups.ShouldAllBe(request => request.Scope == Scope && request.Version == version);
    }

    [Fact]
    public async Task M2_EveryBodyMemberArrayPositionAndBothEndsOfTagAreAuthenticated()
    {
        foreach (string changed in new[]
        {
            Document(Body.Replace("\"Outcome\":\"fixture\"", "\"Outcome\":\"changed\"")),
            Document(Body.Replace("\"A\",\"B\"", "\"B\",\"A\"")),
            Document(Body[..^1] + ",\"Extra\":true}"),
            Document(tag: "28" + Tag[2..]),
            Document(tag: Tag[..^2] + "4d"),
        })
        {
            (await VerifyAsync(changed)).ShouldBe(CustodyStatus.InvalidTag);
        }
    }

    [Fact]
    public async Task M2_IndependentUnicodeEscapesAndNumberVectorIncludesNestedTag()
    {
        // Independent Node.js vector from UTF-16 key sorting, JSON.stringify and createHmac.
        const string expected = "3b6fb10f1fc33827ea60eb02568cd42128157a26678ce1247efc80c38c510fad";
        string body = Body.Replace("\"Outcome\":\"fixture\"",
            """
            "Outcome":"caf\u00e9\ud83d\ude00\n\"\\\/\u000F\u2028","HmacTag":"nested"
            """);
        body = body[..^1] + """
            ,"Extra":{"\uE000":true,"😀":[null,false,-0,1e-6,1e-7,1e21,1e20,333333333.33333329,5e-324]}}
            """;
        (await VerifyAsync(Document(body, expected))).ShouldBe(CustodyStatus.Succeeded);
        (await VerifyAsync(Document(body.Replace("nested", "changed"), expected))).ShouldBe(CustodyStatus.InvalidTag);
    }

    [Theory]
    [InlineData("AssuranceProfile")]
    [InlineData("DecisionPins")]
    [InlineData("DigestKeyVersion")]
    [InlineData("IssuedAt")]
    [InlineData("ManifestVersion")]
    [InlineData("OperationGateMatrixVersion")]
    [InlineData("ReleaseProfile")]
    [InlineData("TopologyPosture")]
    [InlineData("DecisionId")]
    [InlineData("DecisionVersion")]
    [InlineData("Outcome")]
    [InlineData("AffectedEvaluations")]
    public async Task M3_RetaggingCannotRestoreAMissingMandatoryField(string field)
    {
        // Removing a member preserves the known body's canonical ordering and ASCII formatting.
        JsonObject root = JsonNode.Parse(Body)!.AsObject();
        (root.Remove(field) || root["DecisionPins"]![0]!.AsObject().Remove(field)).ShouldBeTrue();
        string changed = root.ToJsonString();
        (await VerifyAsync(Document(changed, TestTag(changed, Key)))).ShouldBe(CustodyStatus.Invalid);
        _authority.Lookups.ShouldBeEmpty();
    }

    [Fact]
    public async Task M3_MissingMalformedOrAmbiguousInputsFailBeforeResolution()
    {
        foreach (string invalid in new[]
        {
            "", "null", "[]", "{}", "{", Document() + "{}", Document() + "// trailing",
            Document().Replace("\"DigestKeyVersion\"", "\"DigestKeyVersion\":\"other\",\"DigestKey\\u0056ersion\""),
            Document().Replace("\"DecisionId\"", "\"DecisionId\":\"other\",\"DecisionId\""),
            Document().Replace("\"HmacTag\"", "\"HmacTag\":\"bad\",\"HmacTag\""),
            Document(Body[..^1] + ",\"Extra\":{\"x\":1,\"x\":2}}"),
            Document(Body[..^1] + ",\"Extra\":\"\\ud800\"}"),
            Document(Body[..^1] + ",\"Extra\":1e999}"),
            Body, Document().Replace("\"HmacTag\"", "\"hmacTag\""),
            Document().Replace('"' + Tag + '"', "null"),
            Document(tag: ""), Document(tag: Tag[..^2]), Document(tag: Tag + "00"),
            Document(tag: "zz" + Tag[2..]), Document(tag: " " + Tag[1..]),
        })
        {
            (await VerifyAsync(invalid)).ShouldBe(CustodyStatus.Invalid);
        }

        byte[] malformed = Encoding.UTF8.GetBytes(Document());
        malformed[Array.IndexOf(malformed, (byte)'f')] = 0xff;
        var verifier = new ReleaseManifestHmacVerifier(_authority, _authority, _clock);
        (await verifier.VerifyAsync(malformed, TestContext.Current.CancellationToken)).ShouldBe(CustodyStatus.Invalid);
        _authority.Lookups.ShouldBeEmpty();
    }

    [Fact]
    public async Task M3_RetaggedIllTypedAndOutOfProfileFieldsFailClosed()
    {
        foreach (string invalid in new[]
        {
            Body.Replace("SoloOperatorV1", "Other"), Body.Replace("RQ-R0", "Other"),
            Body.Replace("SingleNodePilot", "Other"), Body.Replace("fixture-v1", " "),
            Body.Replace("2026-12-27T00:00:00Z", "2026-02-30T00:00:00Z"),
            Body.Replace("T00:00:00Z", ""), Body.Replace("T00:00:00Z", "T00:00:00"),
            Body.Replace(Version, ""), Body.Replace(Version, "fixture\\n"),
            Body.Replace(":9,", ":8,"), Body.Replace(":9,", ":\"9\","),
            Body.Replace("[\"A\",\"B\"]", "[]"), Body.Replace("[\"A\",\"B\"]", "[null]"),
            Body.Replace("\"Outcome\":\"fixture\"", "\"Outcome\":false"),
            Body.Replace("\"DecisionVersion\":\"1\"", "\"DecisionVersion\":1"),
            Body.Replace("\"DecisionId\":\"fixture\"", "\"DecisionId\":\"\""),
            Body[..Body.IndexOf('[')] + "[]" + Body[(Body.LastIndexOf(']') + 1)..],
        })
        {
            (invalid != Body).ShouldBeTrue();
            (await VerifyAsync(Document(invalid, TestTag(invalid, Key)))).ShouldBe(CustodyStatus.Invalid);
        }
        _authority.Lookups.ShouldBeEmpty();
    }

    [Fact]
    public async Task M4_UnknownVersionCannotFallBackToAValidCurrentKey()
    {
        string changed = Body.Replace(Version, "unknown");
        _authority.Resolve = _ => _authority.Lookups[^1].Version == "unknown" ? new(CustodyStatus.UnknownKey) : Resolution();
        (await VerifyAsync(Document(changed, TestTag(changed, Key)))).ShouldBe(CustodyStatus.UnknownKey);
        _authority.Lookups.ShouldHaveSingleItem().ShouldBe((Scope, "unknown"));
    }

    [Theory]
    [InlineData("tenant-a", PlatformHmacPurpose.ContentDigest)]
    [InlineData("tenant-b", PlatformHmacPurpose.ContentDigest)]
    [InlineData("system", PlatformHmacPurpose.SecurityObservation)]
    [InlineData("system", PlatformHmacPurpose.TrustedEnvelope)]
    [InlineData("system", PlatformHmacPurpose.ContentDigest)]
    [InlineData("system", PlatformHmacPurpose.PrivateOwnerOperation)]
    [InlineData("system", PlatformHmacPurpose.ReleaseManifest, "different")]
    public async Task M4_MatchingTagUnderSubstitutedScopeOrVersionIsInsufficient(
        string tenant, PlatformHmacPurpose purpose, string version = Version)
    {
        byte[] other = SHA256.HashData(Encoding.UTF8.GetBytes($"{tenant}/{purpose}/{version}"));
        _authority.Resolve = _ => Resolution(new(tenant, purpose), Active with { Version = version }, other);
        (await VerifyAsync(Document(tag: TestTag(Body, other)))).ShouldBe(CustodyStatus.ScopeMismatch);
        _authority.Lookups.ShouldHaveSingleItem().ShouldBe((Scope, Version));
        _authority.Snapshots.ShouldHaveSingleItem().IsDisposed.ShouldBeTrue();
    }

    [Fact]
    public async Task M4_TenantManifestAndExportKeysCannotBecomeHmacCapabilities()
    {
        // Export keys exist only in the separate inventory. Even their numeric IDs are invalid HMAC purposes.
        foreach (PlatformHmacScope invalid in new[]
        {
            Scope with { TenantId = "tenant-a" }, Scope with { TenantId = "tenant-b" }, Scope with { TenantId = "System" },
            new("system", (PlatformHmacPurpose)PlatformKeyPurpose.ExportEnvelopeKey),
            new("system", (PlatformHmacPurpose)PlatformKeyPurpose.ExportManifestSigningKey),
        })
        {
            invalid.IsValid.ShouldBeFalse();
            byte[] other = SHA256.HashData(Encoding.UTF8.GetBytes(invalid.ToString()));
            _authority.Resolve = _ => Resolution(invalid, material: other);
            (await VerifyAsync(Document(tag: TestTag(Body, other)))).ShouldBe(CustodyStatus.Unavailable);
        }
        _authority.Lookups.Count.ShouldBe(5);
        _authority.Lookups.ShouldAllBe(request => request.Scope == Scope && request.Version == Version);
        _authority.Snapshots.ShouldBeEmpty();
    }

    [Fact]
    public async Task M4_ExistingOperationsCannotUseManifestKeys()
    {
        ((int)PlatformHmacPurpose.TrustedEnvelope).ShouldBe(0);
        ((int)PlatformHmacPurpose.ContentDigest).ShouldBe(1);
        ((int)PlatformHmacPurpose.SecurityObservation).ShouldBe(2);
        ((int)PlatformHmacPurpose.PrivateOwnerOperation).ShouldBe(3);
        var digests = new PlatformHmacService(_authority, _authority, _clock);
        CancellationToken token = TestContext.Current.CancellationToken;
        (await digests.DigestAsync(Scope, ["value"], Version, token)).Status.ShouldBe(CustodyStatus.Invalid);
        _authority.Lookups.ShouldBeEmpty();
        foreach (PlatformHmacPurpose purpose in new[] { PlatformHmacPurpose.ContentDigest, PlatformHmacPurpose.SecurityObservation })
        {
            (await digests.DigestAsync(new("system", purpose), ["value"], Version, token)).Status.ShouldBe(CustodyStatus.ScopeMismatch);
        }

        var envelopes = new TrustedEnvelopeAuthenticator(_authority, _authority, _clock);
        var identity = new TrustedEnvelopeIdentity(1, Profile.Version, Profile.Issuer,
            new(TrustedPrincipalKind.Platform, "system", "actor", null, null, "global", null, null, null, null),
            "Fixture.Command", "Command", "system", "target", "correlation", "cause",
            ["tuple"], "fingerprint", "digest", Profile.Audience, "logical");
        (await envelopes.IssueAsync(identity, TimeSpan.FromMinutes(1), token)).Status.ShouldBe(CustodyStatus.ScopeMismatch);
        var envelope = new TrustedEnvelope(identity, Now, Now.AddMinutes(1), "nonce", Version, Tag);
        (await envelopes.VerifyAsync(envelope, identity, token)).Status.ShouldBe(CustodyStatus.ScopeMismatch);
        _authority.Snapshots.Count.ShouldBe(4);
        _authority.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    [Theory]
    [InlineData("missing")]
    [InlineData("expired")]
    [InlineData("future")]
    [InlineData("changed")]
    [InlineData("withdrawn")]
    [InlineData("expiry-at-decision")]
    public async Task M5_OnlyTheSameCurrentProfileCanAuthorizeVerification(string condition)
    {
        _authority.ReadProfile = read => condition switch
        {
            "missing" => null,
            "expired" => Profile with { ValidUntil = Now },
            "future" => Profile with { NotBefore = Now.AddTicks(1) },
            "changed" when read == 2 => Profile with { Audience = "different" },
            "withdrawn" when read == 2 => null,
            "expiry-at-decision" => Profile with { ValidUntil = Now.AddMinutes(1) },
            _ => Profile,
        };
        _authority.Resolve = read =>
        {
            if (read == 2 && condition == "expiry-at-decision") { _clock.Now = Now.AddMinutes(1); }
            return Resolution();
        };

        (await VerifyAsync(Document())).ShouldBe(CustodyStatus.StaleProfile);
        _authority.Lookups.Count.ShouldBe(condition is "missing" or "expired" or "future" ? 0 : 2);
        _authority.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    [Theory]
    [InlineData("inside", CustodyStatus.Succeeded)]
    [InlineData("inclusive-start", CustodyStatus.Succeeded)]
    [InlineData("missing", CustodyStatus.Unavailable)]
    [InlineData("missing-snapshot", CustodyStatus.ScopeMismatch)]
    [InlineData("before", CustodyStatus.OutsideKeyWindow)]
    [InlineData("exclusive-end", CustodyStatus.OutsideKeyWindow)]
    [InlineData("revoked", CustodyStatus.RevokedKey)]
    [InlineData("revoked-at-refresh", CustodyStatus.RevokedKey)]
    [InlineData("missing-at-refresh", CustodyStatus.Unavailable)]
    [InlineData("reused-snapshot", CustodyStatus.Unavailable)]
    [InlineData("changed-scope", CustodyStatus.ScopeMismatch)]
    [InlineData("changed-version", CustodyStatus.ScopeMismatch)]
    [InlineData("changed-window", CustodyStatus.Unavailable)]
    [InlineData("changed-state", CustodyStatus.Unavailable)]
    [InlineData("changed-material", CustodyStatus.Unavailable)]
    [InlineData("padded-material", CustodyStatus.Unavailable)]
    [InlineData("expiry-at-decision", CustodyStatus.OutsideKeyWindow)]
    public async Task M5_KeyEvidenceMustRemainValidThroughFinalDecision(string condition, CustodyStatus expected)
    {
        var revoked = Active with { State = PlatformHmacKeyState.Revoked, RetiredAt = Now.AddSeconds(-1) };
        _authority.Resolve = read => condition switch
        {
            "missing" => new(CustodyStatus.Unavailable),
            "missing-snapshot" => new(CustodyStatus.Succeeded),
            "inclusive-start" => Resolution(metadata: Active with { NotBefore = Now }),
            "before" => Resolution(metadata: Active with { NotBefore = Now.AddTicks(1) }),
            "exclusive-end" => Resolution(metadata: Active with { VerifyUntil = Now }),
            "revoked" => Resolution(metadata: revoked),
            "revoked-at-refresh" when read == 2 => Resolution(metadata: revoked),
            "missing-at-refresh" when read == 2 => new(CustodyStatus.Unavailable),
            "reused-snapshot" when read == 2 => new(CustodyStatus.Succeeded, _authority.Snapshots[0]),
            "changed-scope" when read == 2 => Resolution(new("system", PlatformHmacPurpose.SecurityObservation)),
            "changed-version" when read == 2 => Resolution(metadata: Active with { Version = "different" }),
            "changed-window" when read == 2 => Resolution(metadata: Active with { VerifyUntil = Now.AddMinutes(5) }),
            "changed-state" when read == 2 => Resolution(metadata: Active with { State = PlatformHmacKeyState.Retained, RetiredAt = Now }),
            "changed-material" when read == 2 => Resolution(material: SHA256.HashData(Key)),
            "padded-material" when read == 2 => Resolution(material: [.. Key, 0]),
            _ => Resolution(),
        };
        _authority.ReadProfile = read =>
        {
            if (read == 2 && condition == "expiry-at-decision") { _clock.Now = Active.VerifyUntil; }
            return Profile;
        };

        (await VerifyAsync(Document())).ShouldBe(expected);
        _authority.Lookups.ShouldAllBe(request => request.Scope == Scope && request.Version == Version);
        _authority.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    [Fact]
    public async Task M5_DefaultRegistrationHasNoAuthority()
    {
        using ServiceProvider services = new ServiceCollection().AddSingleton<TimeProvider>(_clock).AddPlatformCustody().BuildServiceProvider();
        services.GetRequiredService<IPlatformHmacKeyProvider>().ShouldBeOfType<UnavailablePlatformHmacKeyProvider>();
        var verifier = services.GetRequiredService<ReleaseManifestHmacVerifier>();
        (await verifier.VerifyAsync(Encoding.UTF8.GetBytes(Document()), TestContext.Current.CancellationToken))
            .ShouldBe(CustodyStatus.StaleProfile);
    }

    [Theory]
    [InlineData("key")]
    [InlineData("profile")]
    public async Task M6_AuthorityFailureExposesOnlyAConstantStatus(string provider)
    {
        const string privateMarker = "synthetic-private-canary";
        const string locationMarker = "synthetic-vault-canary";
        var failure = new InvalidOperationException($"{privateMarker} {locationMarker} {Document()} {Convert.ToHexString(Key)}");
        if (provider == "key") { _authority.Resolve = read => read == 2 ? throw failure : Resolution(); }
        else { _authority.ReadProfile = read => read == 2 ? throw failure : Profile; }

        CustodyStatus result = await VerifyAsync(Document());
        result.ShouldBe(CustodyStatus.Unavailable);
        result.ToString().ShouldBe("Unavailable");
        _authority.Lookups.Count.ShouldBe(2);
        _authority.Snapshots.ShouldAllBe(key => key.IsDisposed);
    }

    private sealed class Authority : IPlatformHmacKeyProvider, IPlatformSigningProfileProvider
    {
        public List<(PlatformHmacScope Scope, string? Version)> Lookups { get; } = [];
        public List<PlatformHmacKeySnapshot> Snapshots { get; } = [];
        public Func<int, PlatformSigningProfile?> ReadProfile { get; set; } = _ => Profile;
        public Func<int, PlatformHmacKeyResolution> Resolve { get; set; } = _ => Resolution();
        private int _profileReads;

        public PlatformSigningProfile? GetCurrent() => ReadProfile(++_profileReads);

        public ValueTask<PlatformHmacKeyResolution> ResolveAsync(PlatformHmacScope scope, string? version = null,
            CancellationToken cancellationToken = default)
        {
            Lookups.Add((scope, version));
            PlatformHmacKeyResolution result = Resolve(Lookups.Count);
            if (result.Key is { } key) { Snapshots.Add(key); }
            return ValueTask.FromResult(result);
        }
    }

    private static PlatformHmacKeyResolution Resolution(PlatformHmacScope? scope = null,
        PlatformHmacKeyMetadata? metadata = null, byte[]? material = null)
        => new(CustodyStatus.Succeeded, new(scope ?? Scope, metadata ?? Active, material ?? Key));
}
