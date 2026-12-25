namespace Hexalith.Platform.Composition.Tests;

using System.Collections.Immutable;
using System.Net;
using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Hexalith.Builds.Tooling.ReleaseRecords;
using Microsoft.IdentityModel.JsonWebTokens;
using Microsoft.IdentityModel.Tokens;
using Shouldly;

public sealed class StagingRealmManagementTests
{
    internal const string Operations = "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
    private const string Issuer = "https://id.example.test/realms/hexalith-staging";

    internal static StagingRealmTarget Target(Uri issuer) =>
        new(issuer, new Uri(issuer, "/"), Guid.NewGuid().ToString(), Guid.NewGuid().ToString(), Guid.NewGuid().ToString());

    internal static VerifiedRecord<AttemptRecord> Attempt(VerifiedRecord<ReleaseRecord> release, string kind = "realm-contract",
        string? fault = null, string host = "id.example.test")
    {
        using var key = ECDsa.Create(ECCurve.NamedCurves.nistP256);
        var trust = new RecordTrustPolicy([new("executor", "test-key", key.ExportSubjectPublicKeyInfoPem(),
            ["executor"], ["attempt"], ["staging"], false, false)]);
        var map = ImmutableDictionary<string, string>.Empty.Add("manager", "test-reference");
        EnvironmentCurrent current = new(map, map, 1, 1, Operations, Operations, "unconfigured", Operations, Operations,
            [fault == "hostname" ? "other.example.test" : host], map);
        var now = DateTimeOffset.UtcNow.AddMinutes(fault switch { "late" => -10.2, "phase" => -6, "future" => 1, _ => 0 });
        AttemptRecord payload = new(release.Reference, kind, current, "normal", 7, now, fault == "phase" ? null : now,
            null, now.AddMinutes(5), now.AddMinutes(10), null, now.AddMinutes(10.5), 30, 30, 0, 0, null,
            "restricted", "in-progress", null, null);
        var record = new SignedRecord<AttemptRecord>(ReleaseRecordCodec.SchemaFor<AttemptRecord>(), "attempt",
            "attempt-a", "executor", "test-key", release.Record.Payload.ReleaseId, "staging", now, now, payload, "ES256", "");
        return ReleaseRecordCodec.Verify<AttemptRecord>(ReleaseRecordCodec.Encode(ReleaseRecordCodec.Sign(record, key)), trust)
            .Verified.ShouldNotBeNull();
    }

    [Fact]
    public void SeedIsDisabledAndHasNoApplicationOrAdministrator()
    {
        var seed = StagingRealmManagement.ClosedSeed(new(Issuer));
        seed.GetProperty("enabled").GetBoolean().ShouldBeFalse();
        seed.GetProperty("registrationAllowed").GetBoolean().ShouldBeFalse();
        seed.GetProperty("sslRequired").GetString().ShouldBe("all");
        seed.GetProperty("clients").EnumerateArray().All(c => !c.GetProperty("enabled").GetBoolean()).ShouldBeTrue();
        seed.GetRawText().ShouldNotContain("secret");
        seed.TryGetProperty("users", out _).ShouldBeFalse();
        var manager = StagingRealmManagement.ManagerClient;
        manager.GetProperty("fullScopeAllowed").GetBoolean().ShouldBeFalse();
        manager.GetProperty("standardFlowEnabled").GetBoolean().ShouldBeFalse();
        manager.GetProperty("serviceAccountsEnabled").GetBoolean().ShouldBeTrue();
        StagingRealmManagement.Roles.ShouldBe(["manage-clients", "manage-realm", "manage-users", "view-identity-providers"]);
    }

    [Theory]
    [InlineData("https://id.example.test/realms/master")]
    [InlineData("https://id.example.test/realms/tache")]
    [InlineData("https://id.example.test/realms/x/../hexalith-staging")]
    [InlineData("http://id.example.test/realms/hexalith-staging")]
    public void RefusesNonStagingOrNormalizedSeed(string uri) =>
        Should.Throw<InvalidDataException>(() => StagingRealmManagement.ClosedSeed(new(uri)));

    [Fact]
    public void OldRegistrationStillRefusesBothDisabledCasesAndTheClosedHandoff()
    {
        var plan = PlatformStagingRealmTests.Prepare();
        var copy = JsonObject.Create(plan.Bootstrap)!;
        copy["enabled"] = false;
        Should.Throw<InvalidDataException>(() => plan.RegistrationFor(JsonSerializer.SerializeToElement(copy)));
        Should.Throw<InvalidDataException>(() => plan.RegistrationFor(StagingRealmManagement.ClosedSeed(new(Issuer))));
        copy["enabled"] = true;
        copy["attributes"]!["platform.closedBootstrap"] = Guid.NewGuid().ToString();
        Should.Throw<InvalidDataException>(() => plan.RegistrationFor(JsonSerializer.SerializeToElement(copy)));
    }

    [Theory]
    [InlineData("http://private.example.test/")]
    [InlineData("https://private.example.test/admin/realms/master/")]
    [InlineData("https://private.example.test/../")]
    [InlineData("https://private.example.test/?")]
    [InlineData("https://user@private.example.test/")]
    public async Task RefusesWrongOriginBeforeAuthentication(string uri)
    {
        using var server = new SeedServer();
        var target = server.Target with { PrivateOrigin = new(uri) };
        await Should.ThrowAsync<InvalidDataException>(() =>
            StagingRealmManagement.ConnectAsync(target, "unused", server, TestContext.Current.CancellationToken));
        server.Requests.ShouldBeEmpty();
    }

    [Theory]
    [InlineData("wrong-realm")]
    [InlineData("registration")]
    [InlineData("manager")]
    [InlineData("built-in")]
    [InlineData("standardFlowEnabled")]
    [InlineData("directAccessGrantsEnabled")]
    [InlineData("fullScopeAllowed")]
    [InlineData("implicitFlowEnabled")]
    [InlineData("serviceAccountsEnabled")]
    [InlineData("management-scope")]
    [InlineData("inherited-role")]
    [InlineData("inherited-client-role")]
    [InlineData("users")]
    [InlineData("default-group")]
    [InlineData("broker")]
    [InlineData("foreign-client")]
    [InlineData("disabled")]
    [InlineData("role")]
    [InlineData("realm-mapping")]
    [InlineData("registration-token")]
    [InlineData("scope")]
    [InlineData("unowned-release")]
    [InlineData("foreign-policy")]
    [InlineData("subject")]
    public async Task RefusesChangedSeedBeforeMutation(string fault)
    {
        using var server = new SeedServer();
        server.Fault = fault;
        var token = TestContext.Current.CancellationToken;
        using var session = await server.ConnectAsync(token);
        await Should.ThrowAsync<InvalidDataException>(() => session.InspectAsync(PlatformStagingRealmTests.Prepare(), token));
        server.Writes.ShouldBe(0);
    }

    [Theory]
    [InlineData("token-roles")]
    [InlineData("token-offline")]
    [InlineData("response-scope")]
    [InlineData("response-array")]
    [InlineData("refresh-token")]
    [InlineData("token-subject")]
    [InlineData("token-client")]
    [InlineData("token-issuer")]
    public async Task RefusesForeignManagementTokenBeforeAdminRead(string fault)
    {
        using var server = new SeedServer { Fault = fault };
        await Should.ThrowAsync<InvalidDataException>(() => server.ConnectAsync(TestContext.Current.CancellationToken));
        server.Requests.Count.ShouldBe(2);
    }

    [Theory]
    [InlineData("epoch")]
    [InlineData("fence")]
    [InlineData("attempt")]
    [InlineData("kind")]
    [InlineData("operations")]
    [InlineData("digest")]
    [InlineData("expired")]
    [InlineData("phase")]
    [InlineData("late")]
    [InlineData("future")]
    [InlineData("hostname")]
    [InlineData("release")]
    [InlineData("approval")]
    [InlineData("drift")]
    public async Task RechecksApprovalAndFencingAtDispatch(string fault)
    {
        using var server = new SeedServer();
        var token = TestContext.Current.CancellationToken;
        using var session = await server.ConnectAsync(token);
        var release = PlatformStagingRealmTests.Publication();
        var plan = PlatformStagingRealm.Prepare(release, [PlatformLocalRealmTests.PreviewDeclarations()[0]], new(Issuer),
            PlatformStagingRealmTests.Tenant, PlatformStagingRealmTests.Callback);
        var attempt = Attempt(fault == "release" ? PlatformStagingRealmTests.Publication("hexalith.realm-contract.v2") : release,
            fault == "kind" ? "configuration" : "realm-contract", fault);
        var intent = await session.InspectAsync(plan, token);
        if (fault == "digest") intent = intent with { SettingsDigest = Operations };
        if (fault == "drift") server.Fault = "registration";
        var permit = new StagingRealmPermit(fault == "approval" ? intent with { BodyDigest = Operations } : intent,
            attempt, fault == "epoch" ? 6 : 7, fault != "fence", DateTimeOffset.UtcNow.AddMinutes(fault == "expired" ? -1 : 1));
        await Should.ThrowAsync<InvalidDataException>(() => session.ApplyNextAsync(plan, intent,
            fault == "attempt" ? release.Reference : attempt.Reference, fault == "operations" ? release.Digest : Operations,
            (_, _) => Task.FromResult(permit), token));
        server.Writes.ShouldBe(0);
    }

    [Fact]
    public async Task MissingInputsAreRejectedBeforeAnyRequest()
    {
        var token = TestContext.Current.CancellationToken;
        Should.Throw<ArgumentNullException>(() => StagingRealmManagement.ClosedSeed(null!)).ParamName.ShouldBe("issuer");
        (await Should.ThrowAsync<ArgumentNullException>(async () =>
            await StagingRealmManagement.ConnectAsync(null!, "unused", token))).ParamName.ShouldBe("target");

        using var server = new SeedServer();
        using var session = await server.ConnectAsync(token);
        var release = PlatformStagingRealmTests.Publication();
        var attempt = Attempt(release);
        var plan = PlatformStagingRealm.Prepare(release, [PlatformLocalRealmTests.PreviewDeclarations()[0]], new(Issuer),
            PlatformStagingRealmTests.Tenant, PlatformStagingRealmTests.Callback);
        var intent = await session.InspectAsync(plan, token);
        int requests = server.Requests.Count;
        (await Should.ThrowAsync<ArgumentNullException>(() => session.ApplyNextAsync(plan, null!, attempt.Reference,
            Operations, (_, _) => throw new InvalidOperationException(), token))).ParamName.ShouldBe("approved");
        (await Should.ThrowAsync<ArgumentNullException>(() => session.ApplyNextAsync(plan, intent, attempt.Reference,
            Operations, null!, token))).ParamName.ShouldBe("authorize");
        server.Requests.Count.ShouldBe(requests);
        server.Writes.ShouldBe(0);
    }

    [Fact]
    public async Task ServerOrderingAndManagerRotationPreserveTheSettingsReceipt()
    {
        using var server = new SeedServer();
        var token = TestContext.Current.CancellationToken;
        using var session = await server.ConnectAsync(token);
        var initial = await session.InspectAsync(null, token);
        server.Fault = "reordered";
        (await session.InspectAsync(null, token)).ShouldBe(initial);
        server.Fault = "rotation";
        (await session.InspectAsync(null, token)).ShouldBe(initial);
        server.Fault = "secret";
        (await session.InspectAsync(null, token)).ShouldBe(initial);
    }

    [Fact]
    public async Task AcknowledgementCannotSkipAheadOfTheApprovedStep()
    {
        using var server = new SeedServer { Fault = "jump" };
        var token = TestContext.Current.CancellationToken;
        using var session = await server.ConnectAsync(token);
        var release = PlatformStagingRealmTests.Publication();
        var attempt = Attempt(release);
        var plan = PlatformStagingRealm.Prepare(release, [PlatformLocalRealmTests.PreviewDeclarations()[0]], new(Issuer),
            PlatformStagingRealmTests.Tenant, PlatformStagingRealmTests.Callback);
        server.Jump = plan.Bootstrap.GetProperty("clientProfiles");
        var first = await session.InspectAsync(plan, token);
        await Should.ThrowAsync<InvalidDataException>(() => session.ApplyNextAsync(plan, first, attempt.Reference, Operations,
            (change, _) => Task.FromResult(new StagingRealmPermit(change, attempt, 7, true, DateTimeOffset.UtcNow.AddMinutes(1))), token));
        server.Writes.ShouldBe(1);
    }

    [Theory]
    [InlineData("lost")]
    [InlineData("conflict")]
    [InlineData("redirect")]
    public async Task ReconcileBeforeContinuingAfterAmbiguousOrRefusedWrite(string outcome)
    {
        using var server = new SeedServer { Fault = outcome };
        var token = TestContext.Current.CancellationToken;
        using var session = await server.ConnectAsync(token);
        var release = PlatformStagingRealmTests.Publication();
        var attempt = Attempt(release);
        var plan = PlatformStagingRealm.Prepare(release, [PlatformLocalRealmTests.PreviewDeclarations()[0]], new(Issuer),
            PlatformStagingRealmTests.Tenant, PlatformStagingRealmTests.Callback);
        var first = await session.InspectAsync(plan, token);
        first.Method.ShouldBe("PUT");
        Task<StagingRealmReadback> Apply() => session.ApplyNextAsync(plan, first, attempt.Reference, Operations,
            (change, _) => Task.FromResult(new StagingRealmPermit(change, attempt, 7, true, DateTimeOffset.UtcNow.AddMinutes(1))), token);
        await Should.ThrowAsync<HttpRequestException>(Apply);
        server.Writes.ShouldBe(1);
        var actual = await session.InspectAsync(plan, token);
        if (outcome == "lost")
        {
            actual.Path.ShouldBe("/admin/realms/hexalith-staging/client-policies/profiles");
            await Should.ThrowAsync<InvalidDataException>(() => session.InspectAsync(null, token));
        }
        else actual.ShouldBe(first);
        int requests = server.Requests.Count;
        first = actual;
        await Should.ThrowAsync<InvalidDataException>(Apply);
        server.Requests.Count.ShouldBe(requests);
        server.Writes.ShouldBe(1);
    }

    private sealed class SeedServer : HttpMessageHandler
    {
        private readonly RSA _key = RSA.Create(2048);
        private readonly string _management = Guid.NewGuid().ToString();
        private readonly string _scope = Guid.NewGuid().ToString();
        private readonly JsonObject _realm;
        internal readonly StagingRealmTarget Target = StagingRealmManagementTests.Target(new(Issuer)) with
        {
            PrivateOrigin = new("https://private.example.test/"),
        };
        internal List<string> Requests { get; } = [];
        internal string? Fault { get; set; }
        internal int Writes { get; private set; }
        internal JsonElement Jump { get; set; }

        internal SeedServer()
        {
            _realm = JsonObject.Create(StagingRealmManagement.ClosedSeed(Target.Issuer))!;
            _realm.Remove("clients");
            _realm["id"] = Target.RealmId;
            _realm["enabled"] = true;
            _realm["defaultSignatureAlgorithm"] = "RS256";
        }

        internal Task<StagingRealmManagement> ConnectAsync(CancellationToken token) =>
            StagingRealmManagement.ConnectAsync(Target, "fixture", this, token);

        protected override void Dispose(bool disposing)
        {
            if (disposing) _key.Dispose();
            base.Dispose(disposing);
        }

        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            request.RequestUri!.Host.ShouldBe("private.example.test");
            string path = request.RequestUri.PathAndQuery;
            Requests.Add(path);
            const string oidc = "/realms/hexalith-staging/protocol/openid-connect/";
            const string admin = "/admin/realms/hexalith-staging";
            var key = new RsaSecurityKey(_key) { KeyId = "test" };
            string[] roles = ["manage-clients", "manage-realm", "manage-users", "view-identity-providers"];
            if (path == oidc + "certs")
                return Ok(new { keys = new[] { JsonWebKeyConverter.ConvertFromRSASecurityKey(new RsaSecurityKey(_key.ExportParameters(false)) { KeyId = "test" }) } });
            if (path == oidc + "token")
            {
                var claims = new SecurityTokenDescriptor
                {
                    Issuer = Fault == "token-issuer" ? Issuer + "-other" : Issuer, Audience = "realm-management",
                    SigningCredentials = new(key, SecurityAlgorithms.RsaSha256),
                    Claims = new Dictionary<string, object>
                    {
                        ["typ"] = "Bearer", ["azp"] = Fault == "token-client" ? "other" : StagingRealmManagement.Manager,
                        ["sub"] = Fault == "token-subject" ? "other" : Target.ServiceAccountId,
                        ["resource_access"] = new Dictionary<string, object>
                        {
                            ["realm-management"] = JsonSerializer.SerializeToElement(new { roles = Fault == "token-roles" ? roles.Append("realm-admin").ToArray() : roles }),
                        },
                    },
                };
                if (Fault == "token-offline") claims.Claims["scope"] = "offline_access";
                var access = new JsonWebTokenHandler().CreateToken(claims);
                if (Fault == "response-scope") return Ok(new { access_token = access, scope = "offline_access" });
                if (Fault == "response-array") return Ok(new { access_token = access, scope = Array.Empty<string>() });
                if (Fault == "refresh-token") return Ok(new { access_token = access, refresh_token = "unexpected" });
                return Ok(new { access_token = access });
            }
            path.ShouldStartWith(admin);
            request.Headers.Authorization!.Scheme.ShouldBe("Bearer");
            if (request.Method != HttpMethod.Get)
            {
                Writes++;
                path.ShouldBe(admin);
                request.Method.ShouldBe(HttpMethod.Put);
                if (Fault is "lost" or "jump")
                {
                    var patch = await request.Content!.ReadFromJsonAsync<JsonObject>(cancellationToken);
                    foreach (var (name, value) in patch!) _realm[name] = value!.DeepClone();
                    if (Fault == "jump") return new(HttpStatusCode.NoContent);
                    throw new HttpRequestException("Acknowledgement lost.");
                }
                return new(Fault == "redirect" ? HttpStatusCode.TemporaryRedirect : HttpStatusCode.Conflict);
            }
            var manager = JsonObject.Create(StagingRealmManagement.ManagerClient)!;
            manager["id"] = Target.ManagerId;
            if (Fault == "secret") manager["secret"] = "unexpected";
            if (Fault == "registration-token") manager["registrationAccessToken"] = "unexpected";
            if (Fault == "rotation") manager["attributes"]!["client.secret.creation.time"] = "1800000001";
            manager["authenticationFlowBindingOverrides"] = new JsonObject();
            manager["webOrigins"] = new JsonArray();
            manager["bearerOnly"] = false;
            manager["fullScopeAllowed"] = Fault == "manager";
            var clients = StagingRealmManagement.ClosedSeed(Target.Issuer).GetProperty("clients").EnumerateArray()
                .Select(c => JsonObject.Create(c)!).ToList();
            clients[0]["enabled"] = Fault == "built-in";
            foreach (var builtin in clients)
            {
                builtin["serviceAccountsEnabled"] = false;
                builtin["implicitFlowEnabled"] = false;
            }
            if (Fault is "directAccessGrantsEnabled" or "standardFlowEnabled" or "fullScopeAllowed"
                or "implicitFlowEnabled" or "serviceAccountsEnabled") clients[0][Fault] = true;
            clients.Add(new JsonObject { ["clientId"] = "realm-management", ["id"] = _management,
                ["bearerOnly"] = true, ["serviceAccountsEnabled"] = false, ["fullScopeAllowed"] = Fault == "management-scope" });
            clients.Add(manager);
            if (Fault == "reordered")
            {
                clients.Reverse();
                Array.Reverse(roles);
            }
            if (Fault == "foreign-client") clients.Add(new JsonObject { ["clientId"] = "foreign" });
            _realm["id"] = Fault == "wrong-realm" ? Guid.NewGuid().ToString() : Target.RealmId;
            _realm["enabled"] = Fault != "disabled";
            _realm["registrationAllowed"] = Fault == "registration";
            if (Fault == "unowned-release") _realm["attributes"]!["platform.releaseDigest"] = Operations;
            var scope = PlatformLocalRealm.BasicScope();
            scope["id"] = _scope;
            if (Fault == "scope") scope["protocolMappers"]!.AsArray().Clear();
            var mappings = new Dictionary<string, object>
            {
                ["realm-management"] = new
                {
                    id = _management,
                    mappings = (Fault == "role" ? roles.Append("realm-admin") : roles)
                        .Select(name => new { name, composite = false, clientRole = true, containerId = _management }),
                },
            };
            return Ok(path[admin.Length..] switch
            {
                "" => _realm,
                "/users/count" => Fault == "users" ? 1 : 0,
                "/client-policies/profiles" when Fault == "jump" && Writes > 0 => Jump,
                "/client-policies/profiles" => new { profiles = Array.Empty<object>() },
                "/client-policies/policies" => new { policies = Fault == "foreign-policy" ? new[] { new { name = "other" } } : [] },
                "/clients?max=1000" => clients,
                "/client-scopes" => new[] { scope },
                "/users?username=service-account-&max=1000" => new[] { new { enabled = true, username = "service-account-platform-staging-manager",
                    id = Fault == "subject" ? Guid.NewGuid().ToString() : Target.ServiceAccountId } },
                var p when p == "/clients/" + Target.ManagerId + "/scope-mappings" && Fault == "realm-mapping"
                    => new { clientMappings = mappings, realmMappings = new[] { new { name = "foreign" } } },
                var p when p == "/clients/" + Target.ManagerId + "/scope-mappings"
                    || p == "/users/" + Target.ServiceAccountId + "/role-mappings" => new { clientMappings = mappings },
                var p when p == "/clients/" + Target.ManagerId + "/roles?max=1000" => Array.Empty<object>(),
                var p when p == "/client-scopes/" + _scope + "/scope-mappings" => new { },
                "/roles/default-roles-hexalith-staging/composites" when Fault is "inherited-role" or "inherited-client-role"
                    => new[] { new { name = Fault == "inherited-role" ? "admin" : "offline_access",
                        composite = false, clientRole = Fault == "inherited-client-role" } },
                "/default-groups" when Fault == "default-group" => new[] { new { name = "unexpected" } },
                "/identity-provider/instances" when Fault == "broker" => new[] { new { alias = "unexpected" } },
                "/default-groups" or "/identity-provider/instances" or "/groups?max=1000" or "/default-default-client-scopes"
                    or "/default-optional-client-scopes" or "/components?type=org.keycloak.storage.UserStorageProvider"
                    or "/roles/default-roles-hexalith-staging/composites" => Array.Empty<object>(),
                _ => throw new InvalidOperationException("Unexpected operation."),
            });
        }

        private static HttpResponseMessage Ok(object value) => new(HttpStatusCode.OK) { Content = JsonContent.Create(value) };
    }
}
