namespace Hexalith.Platform.Composition.Tests;

using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Hexalith.Builds.Tooling.Runtime;
using Microsoft.IdentityModel.JsonWebTokens;
using Shouldly;

public sealed partial class PlatformLocalRealmLiveTests
{
    // Only the test owns this network and the non-persistent database. No master principal.
    private sealed class StagingCluster(string name, Uri issuer) : IAsyncDisposable
    {
        private const string Postgres = "postgres@sha256:86d2fe3ed4d43250d2865b551fca46478361c4cd7e359939ad6e8663be274f3a";
        private string Database => name + "-db";
        private string Peer => name + "-peer";
        private string NetworkLabel => "hexalith.staging-test=" + name;
        internal Uri PeerOrigin { get; private set; } = null!;

        internal async Task PrepareAsync(List<string> args, Dictionary<string, string> environment, string directory,
            CancellationToken token)
        {
            var network = await DockerAsync(["network", "create", "--label", NetworkLabel, name], null, token);
            network.ExitCode.ShouldBe(0);
            string password = Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
            var db = await DockerAsync(["run", "--pull=never", "--detach", "--name", Database, "--network", name,
                "--tmpfs", "/var/lib/postgresql/data", "--env", "POSTGRES_PASSWORD", Postgres],
                new Dictionary<string, string> { ["POSTGRES_PASSWORD"] = password }, token);
            db.ExitCode.ShouldBe(0);
            environment["KC_DB"] = "postgres";
            environment["KC_DB_URL"] = $"jdbc:postgresql://{Database}:5432/postgres";
            environment["KC_DB_USERNAME"] = "postgres";
            environment["KC_DB_PASSWORD"] = password;
            args.AddRange(["--network", name]);

            // Exact disabled input without preassigned UUIDs, plus an independent enrollment
            // control. Its bootstrap service account has authority only in that control.
            Mount("seed-staging", StagingRealmManagement.ClosedSeed(new Uri(issuer, "/realms/seed-staging")).GetRawText());
            var target = StagingRealmManagementTests.Target(new Uri(issuer, "/realms/enrollment-staging"));
            var control = ManagerHandoff(target, true, "fixture-custodian");
            control["accessTokenLifespan"] = 20;
            control["clients"]!.AsArray().Single(c => c!["clientId"]!.GetValue<string>() == "fixture-custodian")!
                ["attributes"]!["access.token.lifespan"] = "300";
            environment["FIXTURE_CUSTODIAN"] = Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
            Mount("enrollment-staging", control.ToJsonString());

            void Mount(string realm, string contents)
            {
                string file = Path.Combine(directory, realm + "-realm.json");
                File.WriteAllText(file, contents);
                PlatformLocalRealm.AllowContainerRead(file);
                args.AddRange(["--volume", $"{file}:{PlatformLocalRealm.ImportContainerDirectory}{Path.GetFileName(file)}:ro"]);
            }
        }

        internal async Task StartPeerAsync(List<string> args, Dictionary<string, string> environment,
            HttpClientHandler handler, CancellationToken token)
        {
            // The first node alone imports. Node two must see committed state via PostgreSQL.
            int port = CompositionPortAllocator.Allocate(1, includeSecondEventStore: false, excludedPorts: new HashSet<int> { issuer.Port }).UiHttp;
            PeerOrigin = new Uri($"https://127.0.0.1:{port}/");
            List<string> peer = [.. args];
            peer[peer.IndexOf("--name") + 1] = Peer;
            peer[peer.IndexOf("--publish") + 1] = $"127.0.0.1:{port}:8443";
            peer.Remove("--import-realm");
            var started = await DockerAsync(peer, environment, token);
            started.ExitCode.ShouldBe(0);
            using var client = new HttpClient(handler, disposeHandler: false);
            await WaitForDiscoveryAsync(client, issuer, Peer, token, PeerOrigin);
            var view = await DockerAsync(["logs", Peer], null, token);
            view.ExitCode.ShouldBe(0);
            (view.Output + view.ErrorOutput).Split('\n').Any(line => line.Contains("ISPN000094", StringComparison.Ordinal)
                && line.Contains("(2) [", StringComparison.Ordinal)).ShouldBeTrue();

            // Observe only generated metadata in the disposable database, never a master API,
            // credential or user record. Include the empty, disabled creation control.
            const string query = """
                BEGIN READ ONLY;
                SHOW server_version_num;
                SELECT r.name, r.enabled, c.bearer_only, c.service_accounts_enabled,
                       count(DISTINCT k.id), count(a.id), count(*) FILTER (WHERE k.name = 'impersonation')
                  FROM realm r JOIN client c ON c.id = r.master_admin_client AND c.client_id = r.name || '-realm'
                  JOIN realm m ON m.id = c.realm_id AND m.name = 'master'
                  JOIN keycloak_role k ON k.client = c.id
                  LEFT JOIN composite_role cr ON cr.child_role = k.id
                  LEFT JOIN keycloak_role a ON a.id = cr.composite AND a.realm_id = m.id AND a.name = 'admin'
                 WHERE r.name IN ('hexalith-staging', 'seed-staging')
                 GROUP BY r.name, r.enabled, c.bearer_only, c.service_accounts_enabled ORDER BY r.name;
                COMMIT;
                """;
            var metadata = await DockerAsync(["exec", Database, "psql", "-XqAt", "-U", "postgres", "-v", "ON_ERROR_STOP=1",
                "-c", query], null, token);
            metadata.ExitCode.ShouldBe(0, metadata.ErrorOutput);
            metadata.Output.Trim().Split('\n').ShouldBe(["150015", "hexalith-staging|t|t|f|21|21|1", "seed-staging|f|t|f|21|21|1"]);
        }

        public async ValueTask DisposeAsync()
        {
            // Creation can commit even if the Docker CLI loses the acknowledgement.
            var network = await DockerAsync(["network", "ls", "--quiet", "--no-trunc", "--filter", "label=" + NetworkLabel],
                null, CancellationToken.None);
            network.ExitCode.ShouldBe(0);
            if (string.IsNullOrWhiteSpace(network.Output)) return;
            try { await RemoveOwnedContainerAsync(Peer); }
            finally
            {
                try { await RemoveOwnedContainerAsync(Database); }
                finally
                {
                    var removed = await DockerAsync(["network", "rm", network.Output.Trim()], null, CancellationToken.None);
                    removed.ExitCode.ShouldBe(0);
                }
            }
        }
    }

    // A separate enabled control exercises the REST bodies a startup import skips.
    // Its realm-local custodian never authenticates in the handoff realm.
    private static async Task VerifyEnrollmentAsync(HttpClientHandler handler, Uri issuer, Uri peer, string secret,
        PlatformStagingRealm plan, CancellationToken token)
    {
        const string realm = "enrollment-staging";
        const string manager = StagingRealmManagement.Manager;
        const string admin = "/admin/realms/" + realm + "/";
        const string endpoint = "/realms/" + realm + "/protocol/openid-connect/token";
        using var client = new HttpClient(handler, disposeHandler: false) { BaseAddress = issuer };
        using var custody = new HttpClient(handler, disposeHandler: false) { BaseAddress = new Uri(issuer, admin) };
        async Task<string> Authenticate(string id, string credential, Uri origin, HttpStatusCode expected = HttpStatusCode.OK)
        {
            using var response = await PostAsync(client, new Uri(origin, endpoint).AbsoluteUri, new()
            {
                ["grant_type"] = "client_credentials", ["client_id"] = id, ["client_secret"] = credential,
            }, token);
            response.StatusCode.ShouldBe(expected);
            var result = await response.Content.ReadFromJsonAsync<JsonElement>(token);
            result.TryGetProperty("refresh_token", out _).ShouldBeFalse();
            if (expected == HttpStatusCode.OK) return result.GetProperty("access_token").GetString()!;
            result.GetProperty("error").GetString().ShouldBe(id == manager ? "unauthorized_client" : "invalid_client");
            result.TryGetProperty("access_token", out _).ShouldBeFalse();
            return string.Empty;
        }

        custody.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer",
            await Authenticate("fixture-custodian", secret, issuer));
        async Task<JsonElement> Get(string path) => await custody.GetFromJsonAsync<JsonElement>(path, token);
        async Task<string> Lookup(string path) => (await Get(path)).EnumerateArray().Single().GetProperty("id").GetString()!;
        string managementId = await Lookup("clients?clientId=realm-management");
        using var created = await custody.PostAsJsonAsync("clients", StagingRealmManagement.ManagerClient, token);
        created.StatusCode.ShouldBe(HttpStatusCode.Created);
        string clientId = await Lookup("clients?clientId=" + manager);
        string userId = await Lookup("users?username=service-account-" + manager + "&exact=true");
        string credentialPath = $"clients/{clientId}/client-secret";
        string initial = (await Get(credentialPath)).GetProperty("value").GetString()!;
        var grants = new List<JsonElement>();
        foreach (string role in StagingRealmManagement.Roles)
        {
            var grant = await Get($"clients/{managementId}/roles/{role}");
            grant.GetProperty("composite").GetBoolean().ShouldBeFalse();
            grant.GetProperty("containerId").GetString().ShouldBe(managementId);
            grants.Add(grant);
        }
        foreach (var route in new[] { $"clients/{clientId}/scope-mappings", $"users/{userId}/role-mappings" })
        {
            string path = $"{route}/clients/{managementId}";
            (await Get(path)).GetArrayLength().ShouldBe(0);
            using var assigned = await custody.PostAsJsonAsync(path, grants, token);
            assigned.StatusCode.ShouldBe(HttpStatusCode.NoContent);
            foreach (var suffix in new[] { "", "/composite" })
                (await Get(path + suffix)).EnumerateArray().Select(v => v.GetProperty("name").GetString())
                    .Order(StringComparer.Ordinal).ShouldBe(StagingRealmManagement.Roles);
        }
        (await Get($"users/{userId}/role-mappings/realm")).EnumerateArray().Single()
            .GetProperty("name").GetString().ShouldBe("default-roles-enrollment-staging");
        var inherited = await Get($"users/{userId}/role-mappings/realm/composite");
        inherited.EnumerateArray().Select(v => v.GetProperty("name").GetString()).Order(StringComparer.Ordinal)
            .ShouldBe(["default-roles-enrollment-staging", "offline_access", "uma_authorization"]);
        var target = new StagingRealmTarget(new Uri(issuer, "/realms/" + realm), peer,
            (await Get("")).GetProperty("id").GetString()!, clientId, userId);
        using var before = await StagingRealmManagement.ConnectAsync(target, initial, new ClosedFixtureTransport(handler), token);
        // The extra custodian must make the real control fail the closed inventory check.
        await Should.ThrowAsync<InvalidDataException>(() => before.InspectAsync(null, token));
        using var normalized = await StagingRealmManagement.ConnectAsync(target, initial, new EnrollmentView(handler), token);
        var baseline = await normalized.InspectAsync(null, token);
        string bearer = await Authenticate(manager, initial, issuer);
        using var oldJob = new HttpClient(handler, disposeHandler: false) { BaseAddress = new Uri(peer, admin) };
        oldJob.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", bearer);
        using var rotated = await custody.PostAsync(credentialPath, null, token);
        rotated.StatusCode.ShouldBe(HttpStatusCode.OK);
        var replacement = (await rotated.Content.ReadFromJsonAsync<JsonElement>(token)).GetProperty("value").GetString()!;
        (replacement != initial).ShouldBeTrue();
        // Regeneration blocks fresh authentication but leaves the issued token alive.
        using var outstanding = await oldJob.GetAsync("", token);
        outstanding.StatusCode.ShouldBe(HttpStatusCode.OK);

        using var foreign = await oldJob.GetAsync("/admin/realms/hexalith-staging", token);
        foreign.StatusCode.ShouldBe(HttpStatusCode.Forbidden);

        foreach (var origin in new[] { issuer, peer })
        {
            await Authenticate(manager, initial, origin, HttpStatusCode.Unauthorized);
            using var successor = await StagingRealmManagement.ConnectAsync(target with { PrivateOrigin = new Uri(origin, "/") },
                replacement, new EnrollmentView(handler), token);
            (await successor.InspectAsync(null, token)).SettingsDigest.ShouldBe(baseline.SettingsDigest);
        }

        var service = JsonArray.Create(plan.Registrations)!.Single(c => c!["clientId"]!.GetValue<string>() == "synthetic-service")!;
        service["enabled"] = false;
        using var disabled = await custody.PostAsJsonAsync("clients", service, token);
        disabled.StatusCode.ShouldBe(HttpStatusCode.Created);
        string serviceId = await Lookup("clients?clientId=synthetic-service");
        string runSecret = (await Get($"clients/{serviceId}/client-secret")).GetProperty("value").GetString()!;
        string.IsNullOrWhiteSpace(runSecret).ShouldBeFalse();
        foreach (var origin in new[] { issuer, peer })
            await Authenticate("synthetic-service", runSecret, origin, HttpStatusCode.Unauthorized);

        var deadline = new JsonWebToken(bearer).ValidTo;
        deadline.ShouldBeLessThanOrEqualTo(DateTime.UtcNow.AddSeconds(21));
        if (deadline >= DateTime.UtcNow) await Task.Delay(deadline - DateTime.UtcNow + TimeSpan.FromSeconds(2), token);
        using var retired = await oldJob.GetAsync("", token);
        retired.StatusCode.ShouldBe(HttpStatusCode.Unauthorized);
    }

    // Test only. Drop precisely the extra custodian from the two control inventories.
    // The production reader sees the actual REST-created manager, account and mappings.
    private sealed class EnrollmentView(HttpClientHandler handler) : HttpMessageHandler
    {
        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken token)
        {
            using var invoker = new HttpMessageInvoker(handler, disposeHandler: false);
            var response = await invoker.SendAsync(request, token);
            if (request.Method != HttpMethod.Get || response.StatusCode != HttpStatusCode.OK) return response;
            var (field, name) = request.RequestUri!.PathAndQuery switch
            {
                "/admin/realms/enrollment-staging/clients?max=1000" => ("clientId", "fixture-custodian"),
                "/admin/realms/enrollment-staging/users?username=service-account-&max=1000" => ("username", "service-account-fixture-custodian"),
                _ => ("", ""),
            };
            if (field.Length == 0) return response;
            using (response)
            {
                var inventory = (await response.Content.ReadFromJsonAsync<JsonArray>(token))!;
                inventory.Remove(inventory.Single(c => c![field]!.GetValue<string>() == name));
                foreach (var item in inventory) item!.AsObject().Remove("secret");
                return new(HttpStatusCode.OK) { Content = JsonContent.Create(inventory) };
            }
        }
    }
}
