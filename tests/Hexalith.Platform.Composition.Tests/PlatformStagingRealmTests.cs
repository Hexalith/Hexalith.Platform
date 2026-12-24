namespace Hexalith.Platform.Composition.Tests;

using System.Collections.Immutable;
using System.Net;
using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Hexalith.Builds.Tooling.Manifest;
using Hexalith.Builds.Tooling.ReleaseRecords;
using Shouldly;

public sealed class PlatformStagingRealmTests
{
    internal const string Tenant = "test-staging-tenant";
    internal const string Callback = "https://checks.example.test/oidc/callback";
    private const string Issuer = "https://id.example.test/realms/hexalith-staging";

    internal static VerifiedRecord<ReleaseRecord> Publication(string version = "hexalith.realm-contract.v1")
    {
        const string digest = "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
        using var key = ECDsa.Create(ECCurve.NamedCurves.nistP256);
        var trust = new RecordTrustPolicy([new("publisher", "test-key", key.ExportSubjectPublicKeyInfoPem(),
            ["publication"], ["release"], [], false, false)]);
        var map = ImmutableDictionary<string, string>.Empty.Add("eventstore", digest);
        var payload = new ReleaseRecord("release-a", digest, map, digest, digest, digest, digest, "1.19.2",
            version, "recovery-v1", map, ["postgres"], ["kubernetes"], map.SetItem("eventstore", "compatible"), map);
        var time = DateTimeOffset.FromUnixTimeSeconds(1800000000);
        var envelope = new SignedRecord<ReleaseRecord>(ReleaseRecordCodec.SchemaFor<ReleaseRecord>(), "release",
            "record-a", "publisher", "test-key", "release-a", null, time, time, payload, "ES256", string.Empty);
        var bytes = ReleaseRecordCodec.Encode(ReleaseRecordCodec.Sign(envelope, key));
        return ReleaseRecordCodec.Verify<ReleaseRecord>(bytes, trust).Verified.ShouldNotBeNull();
    }

    internal static PlatformStagingRealm Prepare(string issuer = Issuer, string tenant = Tenant, string callback = Callback) =>
        PlatformStagingRealm.Prepare(Publication(), [PlatformLocalRealmTests.PreviewDeclarations()[0]], new(issuer), tenant, callback);

    [Fact]
    public void StagingBootstrapBindsTheReleaseAndKeepsDevelopmentOut()
    {
        var release = Publication();
        var plan = PlatformStagingRealm.Prepare(release, [PlatformLocalRealmTests.PreviewDeclarations()[0]], new(Issuer), Tenant, Callback);
        JsonElement realm = plan.Bootstrap;
        realm.GetProperty("realm").GetString().ShouldBe("hexalith-staging");
        realm.GetProperty("sslRequired").GetString().ShouldBe("all");
        var attributes = realm.GetProperty("attributes");
        attributes.GetProperty("platform.realmContractVersion").GetString().ShouldBe("hexalith.realm-contract.v1");
        attributes.GetProperty("platform.releaseDigest").GetString().ShouldBe(release.Digest);
        attributes.GetProperty("platform.stagingTenantLifecycle").GetString().ShouldBe("true");
        attributes.GetProperty("syntheticTenantId").GetString().ShouldBe(Tenant);
        realm.GetProperty("groups").EnumerateArray().Select(g => g.GetProperty("name").GetString())
            .ShouldBe(["hexalith-admission", "hexalith-synthetic-admission"]);
        realm.GetProperty("users").EnumerateArray().Single().GetProperty("serviceAccountClientId").GetString().ShouldBe("eventstore");
        JsonElement gateway = realm.GetProperty("clients").EnumerateArray().Single();
        gateway.GetProperty("clientId").GetString().ShouldBe("eventstore");
        gateway.GetProperty("secret").GetString().ShouldBe("${HEXALITH_STAGING_SECRET_EVENTSTORE}");
        gateway.GetProperty("attributes").GetProperty("standard.token.exchange.enabled").GetString().ShouldBe("true");
        realm.GetRawText().ShouldNotContain("hexalith-local");
        realm.GetRawText().ShouldNotContain("HEXALITH_LOCAL");
        PlatformRealmContract.Load().Model.Realm.ShouldBe("hexalith-local");
    }

    [Fact]
    public void RegistrationIsBoundToOneCallbackEvenForTheSameRelease()
    {
        var release = Publication();
        var gateway = PlatformLocalRealmTests.PreviewDeclarations()[0];
        var issuer = new Uri("https://id.example.test/realms/isolated-staging");
        var plan = PlatformStagingRealm.Prepare(release, [gateway], issuer, Tenant, Callback);
        plan.Bootstrap.GetProperty("realm").GetString().ShouldBe("isolated-staging");
        var changed = PlatformStagingRealm.Prepare(release, [gateway], issuer, Tenant, Callback + "/other");
        Should.Throw<InvalidDataException>(() => changed.RegistrationFor(plan.Bootstrap));
    }

    [Fact]
    public void RegistrationRefusesAChangeInSelectedWorkloadPrincipals()
    {
        var release = Publication();
        var gateway = PlatformLocalRealmTests.PreviewDeclarations()[0];
        string path = Path.Combine(PlatformTestRepository.Root, "src", "Hexalith.Platform.Composition", "Declarations", "conversations.json");
        using var manifest = JsonDocument.Parse(File.ReadAllText(path));
        var conversations = new PlatformModuleDeclaration(path, manifest.RootElement.GetProperty("modules")[0]);
        var original = PlatformStagingRealm.Prepare(release, [gateway], new(Issuer), Tenant, Callback);
        var changed = PlatformStagingRealm.Prepare(release, [gateway, conversations], new(Issuer), Tenant, Callback);
        changed.Bootstrap.GetProperty("clients").GetArrayLength().ShouldBe(2);
        Should.Throw<InvalidDataException>(() => changed.RegistrationFor(original.Bootstrap));
        var reordered = PlatformStagingRealm.Prepare(release, [conversations, gateway], new(Issuer), Tenant, Callback);
        reordered.RegistrationFor(changed.Bootstrap).GetArrayLength().ShouldBe(4);
    }

    [Fact]
    public void RegistrationIsCreateOnlyAndKeepsSyntheticSurfacesDistinct()
    {
        var plan = Prepare();
        JsonElement registration = plan.RegistrationFor(plan.Bootstrap);
        var clients = registration.EnumerateArray().ToDictionary(c => c.GetProperty("clientId").GetString()!);
        clients.Keys.Order().ShouldBe(["mcpcli", "synthetic-agent", "synthetic-service", "synthetic-ui"]);
        foreach ((string id, JsonElement client) in clients)
        {
            string surface = id == "mcpcli" ? "agent" : id["synthetic-".Length..];
            client.TryGetProperty("id", out _).ShouldBeFalse();
            client.GetProperty("publicClient").GetBoolean().ShouldBe(surface == "agent");
            client.GetProperty("serviceAccountsEnabled").GetBoolean().ShouldBe(surface == "service");
            client.GetProperty("standardFlowEnabled").GetBoolean().ShouldBe(surface != "service");
            client.GetProperty("fullScopeAllowed").GetBoolean().ShouldBeFalse();
            client.GetProperty("optionalClientScopes").GetArrayLength().ShouldBe(0);
            client.GetProperty("attributes").GetProperty("standard.token.exchange.enabled").GetString().ShouldBe("false");
            client.GetRawText().ShouldNotContain("realm-management");
            var claims = client.GetProperty("protocolMappers").EnumerateArray()
                .Where(m => m.GetProperty("protocolMapper").GetString() == "oidc-hardcoded-claim-mapper")
                .Select(m => m.GetProperty("config")).ToDictionary(m => m.GetProperty("claim.name").GetString()!);
            claims["eventstore:surface"].GetProperty("claim.value").GetString().ShouldBe(surface);
            claims.Count.ShouldBe(id == "mcpcli" ? 1 : 3);
            if (id == "mcpcli") continue;
            claims["eventstore:synthetic"].GetProperty("claim.value").GetString().ShouldBe("true");
            claims["eventstore:tenant"].GetProperty("claim.value").GetString().ShouldBe(Tenant);
        }
        clients["synthetic-ui"].GetProperty("redirectUris")[0].GetString().ShouldBe(Callback);
        clients["synthetic-service"].GetProperty("redirectUris").GetArrayLength().ShouldBe(0);
    }

    [Theory]
    [InlineData("realm")]
    [InlineData("eventsEnabled")]
    [InlineData("adminEventsEnabled")]
    [InlineData("sslRequired")]
    [InlineData("attributes.platform.realmContractVersion")]
    [InlineData("attributes.platform.releaseDigest")]
    [InlineData("attributes.platform.stagingTenantLifecycle")]
    [InlineData("attributes.syntheticTenantId")]
    public void RegistrationRefusesDrift(string field)
    {
        var plan = Prepare();
        JsonObject current = JsonObject.Create(plan.Bootstrap)!;
        if (field.StartsWith("attributes.", StringComparison.Ordinal))
            current["attributes"]![field["attributes.".Length..]] = "different";
        else current[field] = "false";
        Should.Throw<InvalidDataException>(() => plan.RegistrationFor(JsonSerializer.SerializeToElement(current)));
    }

    [Theory]
    [InlineData("http://id.example.test/realms/hexalith-staging")]
    [InlineData("https://id.example.test/realms/hexalith-local")]
    [InlineData("https://id.example.test/realms/master")]
    [InlineData("https://id.example.test/realms/tache")]
    [InlineData(Issuer + "?")]
    [InlineData("https://id.example.test/realms/other/../hexalith-staging")]
    public void RefusesWrongOrNormalizedIssuer(string issuer) =>
        Should.Throw<InvalidDataException>(() => Prepare(issuer));

    [Fact]
    public async Task StopsAtFirstRefusalAndNeverUpdatesAnExistingClient()
    {
        var plan = Prepare();
        using var handler = new Registrar(plan.Bootstrap);
        using var management = new HttpClient(handler) { BaseAddress = new("https://private.example.test/admin/realms/hexalith-staging/") };
        var failure = await Should.ThrowAsync<HttpRequestException>(() =>
            plan.RegisterClientsAsync(management, TestContext.Current.CancellationToken));
        failure.StatusCode.ShouldBe(HttpStatusCode.Conflict);
        handler.Requests.ShouldBe(["GET /admin/realms/hexalith-staging", "POST /admin/realms/hexalith-staging/clients",
            "POST /admin/realms/hexalith-staging/clients"]);
    }

    [Theory]
    [InlineData("https://private.example.test/admin/realms/master/")]
    [InlineData("http://private.example.test/admin/realms/hexalith-staging/")]
    [InlineData("https://private.example.test/admin/realms/tache/../hexalith-staging/")]
    public async Task RejectsWrongManagementTargetBeforeDispatch(string address)
    {
        var plan = Prepare();
        using var handler = new Registrar(plan.Bootstrap);
        using var management = new HttpClient(handler) { BaseAddress = new(address) };
        await Should.ThrowAsync<InvalidDataException>(() => plan.RegisterClientsAsync(management, TestContext.Current.CancellationToken));
        handler.Requests.ShouldBeEmpty();
    }

    private sealed class Registrar(JsonElement realm) : HttpMessageHandler
    {
        internal List<string> Requests { get; } = [];

        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            Requests.Add(request.Method + " " + request.RequestUri!.AbsolutePath);
            return Task.FromResult(Requests.Count switch
            {
                1 => new HttpResponseMessage(HttpStatusCode.OK) { Content = JsonContent.Create(realm) },
                2 => new HttpResponseMessage(HttpStatusCode.Created),
                _ => new HttpResponseMessage(HttpStatusCode.Conflict),
            });
        }
    }

    [Fact]
    public void RefusesUnboundReleaseOrInstance()
    {
        var selected = PlatformLocalRealmTests.PreviewDeclarations();
        Should.Throw<InvalidDataException>(() => PlatformStagingRealm.Prepare(Publication("hexalith.realm-contract.v2"),
            [selected[0]], new(Issuer), Tenant, Callback));
        Should.Throw<InvalidDataException>(() => PlatformStagingRealm.Prepare(Publication(), [], new(Issuer), Tenant, Callback));
        Should.Throw<InvalidDataException>(() => PlatformStagingRealm.Prepare(Publication(), selected, new(Issuer), Tenant, Callback));
        Should.Throw<InvalidDataException>(() => Prepare(tenant: " STAGING "));
        Should.Throw<InvalidDataException>(() => Prepare(callback: Callback + "/*"));
    }
}
