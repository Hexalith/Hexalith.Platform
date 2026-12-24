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
    public async Task LiveStagingRegistrationUsesOnlyTheDisposableRealmAsync()
    {
        if (Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_LIVE_SMOKE") != "1")
            Assert.Skip("Set HEXALITH_PLATFORM_LIVE_SMOKE=1 to start Keycloak 26.6.4.");

        CancellationToken token = TestContext.Current.CancellationToken;
        using var workspace = new PlatformLocalRealmTests.TestRealmWorkspace();
        int port = CompositionPortAllocator.Allocate(1).UiHttp;
        var authority = new Uri($"https://127.0.0.1:{port}/realms/hexalith-staging");
        string container = "platform-staging-realm-" + Guid.NewGuid().ToString("N");
        var plan = PlatformStagingRealmTests.Prepare(authority.AbsoluteUri);
        string import = Path.Combine(workspace.Path, "hexalith-staging-realm.json");
        var bootstrap = JsonObject.Create(plan.Bootstrap)!;
        AddStagingRegistrar(bootstrap);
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
            "run", "--detach", "--name", container, "--publish", $"127.0.0.1:{port}:8443",
            "--volume", $"{import}:{PlatformLocalRealm.ImportContainerDirectory}{Path.GetFileName(import)}:ro",
            "--volume", $"{policy}:{PlatformLocalRealm.PolicyContainerPath}:ro",
            "--volume", $"{cert}:/opt/keycloak/conf/cert.pem:ro",
            "--volume", $"{privateKey}:/opt/keycloak/conf/key.pem:ro",
        ];
        foreach (string variable in environment.Keys) args.AddRange(["--env", variable]);
        args.Add(PlatformLocalRealm.Image);
        args.AddRange(PlatformLocalRealm.StartupArguments);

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
