namespace Hexalith.Platform.Composition.Tests;

using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text.Json;
using System.Text.Json.Nodes;
using Hexalith.Builds.Tooling.Runtime;
using Microsoft.IdentityModel.JsonWebTokens;
using Shouldly;

public sealed partial class PlatformLocalRealmLiveTests
{
    [Fact]
    public Task LiveStagingRegistrationUsesOnlyTheDisposableRealmAsync() => RunStagingAsync(closed: false);

    [Fact]
    public Task LiveClosedStagingHandoffAsync() => RunStagingAsync(closed: true);

    private const string Keycloak2674 = "quay.io/keycloak/keycloak@sha256:82a77884f3af238beab1e7afd63b5f530e1b5c0590bd7aa60b40a40463e29b2c";

    [Fact]
    public Task LiveClosedStagingHandoff2674Async() => RunStagingAsync(closed: true, clustered: true);

    private static async Task RunStagingAsync(bool closed, bool clustered = false)
    {
        if (Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_LIVE_SMOKE") != "1")
            Assert.Skip("Set HEXALITH_PLATFORM_LIVE_SMOKE=1 to start disposable Keycloak.");

        CancellationToken token = TestContext.Current.CancellationToken;
        using var workspace = new PlatformLocalRealmTests.TestRealmWorkspace();
        int port = CompositionPortAllocator.Allocate(1).UiHttp;
        var authority = new Uri($"https://127.0.0.1:{port}/realms/hexalith-staging");
        string container = "platform-staging-realm-" + Guid.NewGuid().ToString("N");
        var release = PlatformStagingRealmTests.Publication();
        var plan = PlatformStagingRealm.Prepare(release, [PlatformLocalRealmTests.PreviewDeclarations()[0]], authority,
            PlatformStagingRealmTests.Tenant, PlatformStagingRealmTests.Callback);
        var target = StagingRealmManagementTests.Target(authority);
        string import = Path.Combine(workspace.Path, "hexalith-staging-realm.json");
        var bootstrap = closed ? ManagerHandoff(target, true) : JsonObject.Create(plan.Bootstrap)!;
        if (!closed) AddStagingRegistrar(bootstrap);
        File.WriteAllText(import, bootstrap.ToJsonString());
        string policy = Path.Combine(workspace.Path, "platform-requester-audience.jar");
        PlatformLocalRealm.WriteAudiencePolicy(policy);

        using RSA key = RSA.Create(2048);
        var request = new CertificateRequest("CN=localhost", key, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
        var names = new SubjectAlternativeNameBuilder();
        names.AddIpAddress(IPAddress.Loopback);
        request.CertificateExtensions.Add(names.Build());
        using var certificate = request.CreateSelfSigned(DateTimeOffset.UtcNow.AddMinutes(-1), DateTimeOffset.UtcNow.AddHours(1));
        string cert = Path.Combine(workspace.Path, "cert.pem");
        string privateKey = Path.Combine(workspace.Path, "key.pem");
        File.WriteAllText(cert, certificate.ExportCertificatePem());
        File.WriteAllText(privateKey, key.ExportPkcs8PrivateKeyPem());
        foreach (string file in new[] { cert, privateKey, import }) PlatformLocalRealm.AllowContainerRead(file);
        Dictionary<string, string> environment = new()
        {
            ["KC_HOSTNAME"] = authority.GetLeftPart(UriPartial.Authority),
            ["KC_HTTPS_CERTIFICATE_FILE"] = "/opt/keycloak/conf/cert.pem",
            ["KC_HTTPS_CERTIFICATE_KEY_FILE"] = "/opt/keycloak/conf/key.pem",
            ["HEXALITH_STAGING_SECRET_EVENTSTORE"] = Convert.ToHexString(RandomNumberGenerator.GetBytes(32)),
            ["TEST_REGISTRAR"] = Convert.ToHexString(RandomNumberGenerator.GetBytes(32)),
        };
        List<string> args =
        [
            "run", "--pull=never", "--detach", "--name", container, "--publish", $"127.0.0.1:{port}:8443",
            "--volume", $"{import}:{PlatformLocalRealm.ImportContainerDirectory}{Path.GetFileName(import)}:ro",
            "--volume", $"{policy}:{PlatformLocalRealm.PolicyContainerPath}:ro",
            "--volume", $"{cert}:/opt/keycloak/conf/cert.pem:ro",
            "--volume", $"{privateKey}:/opt/keycloak/conf/key.pem:ro",
        ];
        if (closed)
        {
            string disabled = Path.Combine(workspace.Path, "disabled-staging-realm.json");
            var control = StagingRealmManagementTests.Target(new Uri(authority, "/realms/disabled-staging"));
            File.WriteAllText(disabled, ManagerHandoff(control, false).ToJsonString());
            PlatformLocalRealm.AllowContainerRead(disabled);
            args.AddRange(["--volume", $"{disabled}:{PlatformLocalRealm.ImportContainerDirectory}{Path.GetFileName(disabled)}:ro"]);
            environment["DISABLED_REGISTRAR"] = Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
            environment.Remove("HEXALITH_STAGING_SECRET_EVENTSTORE");
        }
        await using var cluster = clustered ? new StagingCluster(container, authority) : null;
        if (cluster is not null) await cluster.PrepareAsync(args, environment, workspace.Path, token);
        foreach (string variable in environment.Keys) args.AddRange(["--env", variable]);
        args.Add(clustered ? Keycloak2674 : PlatformLocalRealm.Image);
        if (clustered) args.AddRange(["start", "--import-realm"]);
        else args.AddRange(PlatformLocalRealm.StartupArguments);

        try
        {
            var start = await DockerAsync(args, environment, token);
            start.ExitCode.ShouldBe(0);
            using var handler = new HttpClientHandler
            {
                AllowAutoRedirect = false,
                UseCookies = false,
                UseProxy = false,
                ServerCertificateCustomValidationCallback = (_, peer, _, _) => peer is not null
                    && certificate.RawDataMemory.Span.SequenceEqual(peer.RawDataMemory.Span),
            };
            using HttpClient client = new(handler, disposeHandler: false)
            {
                BaseAddress = new Uri(authority.AbsoluteUri + "/protocol/openid-connect/"),
                Timeout = TimeSpan.FromSeconds(10),
            };
            await WaitForDiscoveryAsync(client, authority, container, token);
            if (cluster is not null)
            {
                await cluster.StartPeerAsync(args, environment, handler, token);
                await VerifyEnrollmentAsync(handler, authority, cluster.PeerOrigin, environment["FIXTURE_CUSTODIAN"], plan, token);
            }
            if (closed)
            {
                using var disabled = await client.PostAsync("/realms/disabled-staging/protocol/openid-connect/token",
                    new FormUrlEncodedContent(new Dictionary<string, string>
                    {
                        ["grant_type"] = "client_credentials", ["client_id"] = StagingRealmManagement.Manager,
                        ["client_secret"] = environment["DISABLED_REGISTRAR"],
                    }), token);
                disabled.StatusCode.ShouldBe(HttpStatusCode.Forbidden);
                var transport = new ClosedFixtureTransport(handler);
                using var session = await StagingRealmManagement.ConnectAsync(target, environment["TEST_REGISTRAR"], transport, token);
                var attempt = StagingRealmManagementTests.Attempt(release, host: authority.Host);
                var seed = await session.InspectAsync(null, token);
                using var peer = cluster is null ? null : await StagingRealmManagement.ConnectAsync(
                    target with { PrivateOrigin = cluster.PeerOrigin }, environment["TEST_REGISTRAR"], new ClosedFixtureTransport(handler), token);
                if (peer is not null)
                {
                    (await peer.InspectAsync(null, token)).SettingsDigest.ShouldBe(seed.SettingsDigest);
                    var intent = await peer.InspectAsync(plan, token);
                    await Should.ThrowAsync<InvalidDataException>(() => peer.ApplyNextAsync(plan, intent, attempt.Reference,
                        StagingRealmManagementTests.Operations,
                        (proposal, _) => Task.FromResult(new StagingRealmPermit(proposal, attempt, 6, true, DateTimeOffset.UtcNow.AddMinutes(1))), token));
                    (await session.InspectAsync(null, token)).ShouldBe(seed);
                }
                var next = await session.InspectAsync(plan, token);
                next.SettingsDigest.ShouldBe(seed.SettingsDigest);
                next.Path.ShouldBe("/admin/realms/hexalith-staging");
                List<string> writes = [];
                Task<StagingRealmReadback> Apply(StagingRealmManagement writer) =>
                    writer.ApplyNextAsync(plan, next, attempt.Reference, StagingRealmManagementTests.Operations,
                    (proposal, _) =>
                    {
                        writes.Add(proposal.Method + " " + proposal.Path);
                        return Task.FromResult(new StagingRealmPermit(proposal, attempt, 7, true, DateTimeOffset.UtcNow.AddMinutes(1)));
                    }, token);
                while (next.Path != "/admin/realms/hexalith-staging/clients")
                {
                    writes.Count.ShouldBeLessThan(35);
                    next = await Apply(session);
                }
                transport.LoseCreation = true;
                await Should.ThrowAsync<HttpRequestException>(() => Apply(session));
                var observed = await session.InspectAsync(plan, token);
                observed.BodyDigest.ShouldNotBe(next.BodyDigest);
                if (peer is not null)
                    ((await peer.InspectAsync(plan, token)) with { Target = target }).ShouldBe(observed);
                next = observed;
                int approved = writes.Count;
                await Should.ThrowAsync<InvalidDataException>(() => Apply(session));
                writes.Count.ShouldBe(approved);
                var resumedTransport = new ClosedFixtureTransport(handler);
                using var resumed = await StagingRealmManagement.ConnectAsync(target, environment["TEST_REGISTRAR"], resumedTransport, token);
                next = await resumed.InspectAsync(plan, token);
                next.ShouldBe(observed);
                while (next.Method is not null)
                {
                    writes.Count.ShouldBeLessThan(35);
                    next = await Apply(resumed);
                }
                (await resumed.InspectAsync(plan, token)).ShouldBe(next);
                if (peer is not null)
                {
                    var second = await peer.InspectAsync(plan, token);
                    (second with { Target = target }).ShouldBe(next);
                }
                resumedTransport.DisabledServices.Order().ShouldBe(["eventstore", "synthetic-service"]);
                var changed = PlatformStagingRealm.Prepare(release, [PlatformLocalRealmTests.PreviewDeclarations()[0]], authority,
                    PlatformStagingRealmTests.Tenant, PlatformStagingRealmTests.Callback + "/changed");
                await Should.ThrowAsync<InvalidDataException>(() => resumed.InspectAsync(changed, token));
                foreach (string fault in new[] { "membership", "group-role", "gap", "enabled" })
                {
                    resumedTransport.Drift = fault;
                    await Should.ThrowAsync<InvalidDataException>(() => resumed.InspectAsync(plan, token));
                }
                resumedTransport.Drift = null;
                writes.Count(w => w.EndsWith("/clients", StringComparison.Ordinal)).ShouldBe(5);
                writes.Count(w => w.EndsWith("/groups", StringComparison.Ordinal)).ShouldBe(2);
                writes.Count(w => w.Contains("-mappings/clients/", StringComparison.Ordinal)).ShouldBe(2);
                foreach (string id in new[] { "admin-cli", "account", "account-console", "security-admin-console", "broker",
                    "mcpcli", "synthetic-agent", "synthetic-ui", "synthetic-service", "eventstore" })
                {
                    string redirect = id == "synthetic-ui" ? PlatformStagingRealmTests.Callback : _loopback;
                    using var login = await client.GetAsync(AuthorizationPath(id, redirect, new string('a', 64), "openid"), token);
                    login.StatusCode.ShouldBe(HttpStatusCode.BadRequest);
                    (await login.Content.ReadAsStringAsync(token)).ShouldContain("Client disabled.");
                }
                var registration = AuthorizationPath("mcpcli", _loopback, new string('a', 64), "openid", "registrations");
                using var signUp = await client.GetAsync(registration, token);
                signUp.StatusCode.ShouldBe(HttpStatusCode.BadRequest);
                using var denied = await client.PostAsync("token", new FormUrlEncodedContent(new Dictionary<string, string>
                {
                    ["grant_type"] = "client_credentials", ["client_id"] = "synthetic-service", ["client_secret"] = "unused",
                }), token);
                denied.StatusCode.ShouldBe(HttpStatusCode.Unauthorized);
                var refusal = await denied.Content.ReadFromJsonAsync<JsonElement>(token);
                refusal.GetProperty("error").GetString().ShouldBe("invalid_client");
                refusal.TryGetProperty("access_token", out _).ShouldBeFalse();
                return;
            }
            string manager = await ClientToken("test-registrar", environment["TEST_REGISTRAR"]);
            new JsonWebToken(manager).Issuer.ShouldBe(authority.AbsoluteUri);
            const string admin = "/admin/realms/hexalith-staging";
            using HttpClient management = new(handler, disposeHandler: false)
            {
                BaseAddress = new Uri(authority, admin + "/"),
                Timeout = TimeSpan.FromSeconds(10),
            };
            management.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", manager);
            await plan.RegisterClientsAsync(management, token);
            var duplicate = await Should.ThrowAsync<HttpRequestException>(() => plan.RegisterClientsAsync(management, token));
            duplicate.StatusCode.ShouldBe(HttpStatusCode.Conflict);

            var clients = await management.GetFromJsonAsync<JsonElement>("clients", token);
            foreach (string name in new[] { "eventstore", "mcpcli", "synthetic-ui", "synthetic-agent", "synthetic-service" })
            {
                var app = clients.EnumerateArray().Single(c => c.GetProperty("clientId").GetString() == name);
                app.GetProperty("fullScopeAllowed").GetBoolean().ShouldBeFalse();
                app.GetProperty("attributes").GetProperty("standard.token.exchange.enabled").GetString()
                    .ShouldBe(name == "eventstore" ? "true" : "false");
            }

            // Exercise the new, run-owned account without storing its generated secret.
            var service = clients.EnumerateArray().Single(c => c.GetProperty("clientId").GetString() == "synthetic-service");
            var credential = await management.GetFromJsonAsync<JsonElement>(
                "clients/" + service.GetProperty("id").GetString() + "/client-secret", token);
            var access = new JsonWebToken(await ClientToken("synthetic-service", credential.GetProperty("value").GetString()!));
            access.Issuer.ShouldBe(authority.AbsoluteUri);
            access.GetClaim("eventstore:synthetic").Value.ShouldBe("true");
            access.GetClaim("eventstore:surface").Value.ShouldBe("service");
            access.GetClaim("eventstore:tenant").Value.ShouldBe(PlatformStagingRealmTests.Tenant);
            access.Audiences.ShouldBe(["hexalith-eventstore"]);
            access.Claims.Any(c => c.Type is "eventstore:permission" or "realm_access" or "resource_access").ShouldBeFalse();

            async Task<string> ClientToken(string id, string value) =>
                await AcquireAccessTokenAsync(client, new()
                {
                    ["grant_type"] = "client_credentials", ["client_id"] = id, ["client_secret"] = value,
                }, token);
        }
        finally
        {
            await RemoveOwnedContainerAsync(container);
        }
    }

    // Drop one acknowledgement and independently observe service-client closure.
    private sealed class ClosedFixtureTransport(HttpClientHandler handler) : HttpMessageHandler
    {
        internal bool LoseCreation { get; set; }
        internal string? Drift { get; set; }
        internal HashSet<string> DisabledServices { get; } = [];

        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken token)
        {
            using var invoker = new HttpMessageInvoker(handler, disposeHandler: false);
            var response = await invoker.SendAsync(request, token);
            string path = request.RequestUri!.AbsolutePath;
            if (request.Method == HttpMethod.Get && response.StatusCode == HttpStatusCode.OK)
            {
                if (Drift == "membership" && path.EndsWith("/members", StringComparison.Ordinal))
                    return Substitute(new[] { new { id = Guid.NewGuid().ToString() } });
                if (Drift == "group-role" && path.Contains("/groups/", StringComparison.Ordinal)
                    && path.EndsWith("/role-mappings", StringComparison.Ordinal))
                    return Substitute(new { realmMappings = new[] { new { name = "foreign" } } });
                if (Drift == "gap" && path.EndsWith("/profiles", StringComparison.Ordinal))
                    return Substitute(new { profiles = Array.Empty<object>() });
            }
            if (path != "/admin/realms/hexalith-staging/clients") return response;
            if (request.Method == HttpMethod.Post && LoseCreation && response.StatusCode == HttpStatusCode.Created)
            {
                response.Dispose();
                throw new HttpRequestException("Fixture lost creation response.");
            }
            if (request.Method == HttpMethod.Get && response.StatusCode == HttpStatusCode.OK)
            {
                await response.Content.LoadIntoBufferAsync(token);
                var inventory = (await response.Content.ReadFromJsonAsync<JsonArray>(token))!;
                DisabledServices.Clear();
                foreach (var item in inventory)
                {
                    item!.AsObject().Remove("secret");
                    if (Drift == "enabled" && item["clientId"]!.GetValue<string>() == "mcpcli") item["enabled"] = true;
                    if (!item!["enabled"]!.GetValue<bool>() && item["serviceAccountsEnabled"]!.GetValue<bool>())
                        DisabledServices.Add(item["clientId"]!.GetValue<string>());
                }
                if (Drift == "enabled") return Substitute(inventory);
            }
            return response;

            HttpResponseMessage Substitute(object replacement)
            {
                response.Dispose();
                return new(HttpStatusCode.OK) { Content = JsonContent.Create(replacement) };
            }
        }
    }

    private static JsonObject ManagerHandoff(StagingRealmTarget target, bool managementOnly, string id = StagingRealmManagement.Manager)
    {
        // Model the completed human handoff in an owned fixture. No master principal or realm update.
        var seed = JsonObject.Create(StagingRealmManagement.ClosedSeed(target.Issuer))!;
        seed["id"] = target.RealmId;
        seed["enabled"] = managementOnly;
        var manager = JsonObject.Create(StagingRealmManagement.ManagerClient)!;
        manager["id"] = target.ManagerId;
        manager["clientId"] = id;
        manager["secret"] = id == "fixture-custodian" ? "${FIXTURE_CUSTODIAN}"
            : managementOnly ? "${TEST_REGISTRAR}" : "${DISABLED_REGISTRAR}";
        seed["clients"]!.AsArray().Add(manager);
        var roles = StagingRealmManagement.Roles;
        seed["clientScopeMappings"] = new JsonObject
        {
            ["realm-management"] = JsonSerializer.SerializeToNode(new[] { new { client = id, roles } }),
        };
        seed["users"] = new JsonArray(new JsonObject
        {
            ["id"] = target.ServiceAccountId, ["username"] = "service-account-" + id, ["enabled"] = true,
            ["realmRoles"] = new JsonArray("default-roles-" + target.Issuer.Segments[^1]),
            ["serviceAccountClientId"] = id, ["clientRoles"] = new JsonObject { ["realm-management"] = JsonSerializer.SerializeToNode(roles) },
        });
        return seed;
    }

    private static void AddStagingRegistrar(JsonObject realm)
    {
        // Fixture enrollment only. No master user, realm creation or cross-realm role.
        const string id = "test-registrar";
        string[] roles = ["view-realm", "manage-clients"];
        realm["clients"]!.AsArray().Add(new JsonObject
        {
            ["clientId"] = id, ["enabled"] = true, ["protocol"] = "openid-connect",
            ["serviceAccountsEnabled"] = true, ["standardFlowEnabled"] = false, ["directAccessGrantsEnabled"] = false,
            ["publicClient"] = false, ["fullScopeAllowed"] = false, ["clientAuthenticatorType"] = "client-secret",
            ["secret"] = "${TEST_REGISTRAR}", ["defaultClientScopes"] = new JsonArray("basic"),
            ["protocolMappers"] = new JsonArray(PlatformOwnerServices.Mapper("realm roles", "oidc-usermodel-client-role-mapper", new()
            {
                ["usermodel.clientRoleMapping.clientId"] = "realm-management",
                ["claim.name"] = "resource_access.realm-management.roles", ["jsonType.label"] = "String",
                ["multivalued"] = "true", ["access.token.claim"] = "true",
            })),
        });
        realm["clientScopeMappings"]!["realm-management"] = new JsonArray(new JsonObject
        {
            ["client"] = id, ["roles"] = JsonSerializer.SerializeToNode(roles),
        });
        realm["users"]!.AsArray().Add(new JsonObject
        {
            ["username"] = "service-account-" + id, ["enabled"] = true, ["serviceAccountClientId"] = id,
            ["clientRoles"] = new JsonObject { ["realm-management"] = JsonSerializer.SerializeToNode(roles) },
        });
    }
}
