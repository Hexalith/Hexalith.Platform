namespace Hexalith.Platform.Composition;

using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;

public sealed partial class StagingRealmManagement
{
    // Match a prefix of one frozen instance. Gaps, unrelated objects and changed values
    // are conflicts, even when the realm's digest attributes still match.
    private async Task<(StagingRealmReadback Receipt, byte[]? Body, int Completed, HashSet<string> Identities)> ObserveAsync(
        PlatformStagingRealm? plan, CancellationToken token)
    {
        JsonObject desired = plan is null ? new() : JsonObject.Create(plan.Bootstrap)!;
        string realm = _target.Issuer.Segments[^1];
        string origin = _target.Issuer.GetLeftPart(UriPartial.Authority);
        if (plan is not null)
            Require(Text(desired, "realm") == realm && Text(desired["attributes"]!, "frontendUrl") == origin);

        var snapshot = new SortedDictionary<string, JsonNode?>(StringComparer.Ordinal);
        HashSet<string> identities = new(StringComparer.Ordinal);
        async Task<JsonNode> Get(string path)
        {
            var value = JsonSerializer.SerializeToNode(await ReadAsync(_admin + path, token).ConfigureAwait(false))!;
            if (value is JsonArray items)
            {
                foreach (var item in items)
                {
                    var fields = item!.AsObject();
                    fields.Remove("access"); // Caller-dependent management UI hints.
                    if (path == "/clients?max=1000")
                    {
                        // Keycloak may include this field even on inventory GETs. Never
                        // dereference it, hash it or pass it to the caller.
                        fields.Remove("secret");
                        Require(!fields.ContainsKey("registrationAccessToken"));
                        if (Text(item, "clientId") == Manager) fields["attributes"]!.AsObject().Remove("client.secret.creation.time");
                    }
                    if (fields["id"] is not null)
                        identities.Add(path + "/" + Id(item) + "/" + (item["clientId"] ?? item["username"] ?? item["name"]));
                }
            }
            snapshot.Add(path, Canonical(value, unordered: true));
            return value;
        }

        int completed = 0;
        string? method = null, path = null;
        JsonNode? body = null;
        void Step(bool exists, string route, JsonNode content, string verb = "POST")
        {
            if (exists)
            {
                Require(method is null);
                completed++;
            }
            else if (method is null) (method, path, body) = (verb, _admin + route, content);
        }

        var current = await Get("").ConfigureAwait(false);
        var attributes = current["attributes"]!.AsObject();
        Require(Text(current, "id") == _target.RealmId && Text(current, "realm") == realm
            && Flag(current, "enabled") && !Flag(current, "registrationAllowed")
            && Text(current, "sslRequired") == "all" && Text(attributes, "frontendUrl") == origin
            && Text(current, "defaultSignatureAlgorithm") == "RS256"
            && current["eventsListeners"]!.AsArray().Count == 0);
        bool bound = attributes.ContainsKey("platform.closedBootstrap");
        var expectedAttributes = desired["attributes"]?.AsObject() ?? new();
        foreach (var (name, value) in attributes)
        {
            if (name.StartsWith("platform.", StringComparison.Ordinal) || name == "syntheticTenantId")
                Require(bound && plan is not null && (name == "platform.closedBootstrap"
                    ? value!.GetValue<string>() == _target.RealmId
                    : expectedAttributes.ContainsKey(name) && JsonNode.DeepEquals(value, expectedAttributes[name])));
        }

        if (plan is not null)
        {
            JsonObject settings = new();
            foreach (string key in new[] { "eventsEnabled", "adminEventsEnabled", "adminEventsDetailsEnabled",
                "revokeRefreshToken", "refreshTokenMaxReuse", "ssoSessionIdleTimeout", "ssoSessionMaxLifespan" })
            {
                settings[key] = desired[key]!.DeepClone();
                if (bound) Require(JsonNode.DeepEquals(current[key], desired[key]));
            }
            var merged = attributes.DeepClone().AsObject();
            foreach (var (key, value) in expectedAttributes)
            {
                if (bound) Require(JsonNode.DeepEquals(attributes[key], value));
                merged[key] = value!.DeepClone();
            }
            merged["platform.closedBootstrap"] = _target.RealmId;
            settings["attributes"] = merged;
            Step(bound, "", settings, "PUT");
        }

        foreach (string endpoint in new[] { "profiles", "policies" })
        {
            string route = "/client-policies/" + endpoint;
            var actual = await Get(route).ConfigureAwait(false);
            var expected = desired[endpoint == "profiles" ? "clientProfiles" : "clientPolicies"];
            bool exists = actual[endpoint]!.AsArray().Count != 0;
            if (exists) Require(JsonNode.DeepEquals(actual, expected));
            if (expected is not null) Step(exists, route, expected, "PUT");
        }

        Require((await Get("/users/count").ConfigureAwait(false)).GetValue<int>() == 0);
        foreach (string route in new[] { "/default-groups", "/identity-provider/instances",
            "/components?type=org.keycloak.storage.UserStorageProvider", "/default-default-client-scopes" })
            Require((await Get(route).ConfigureAwait(false)).AsArray().Count == 0);
        foreach (var item in (await Get("/default-optional-client-scopes").ConfigureAwait(false)).AsArray())
            Require(Text(item!, "name") == "offline_access");
        foreach (var item in (await Get("/roles/default-roles-" + realm + "/composites").ConfigureAwait(false)).AsArray())
            Require(Text(item!, "name") is "offline_access" or "uma_authorization" && !Flag(item!, "clientRole") && !Flag(item!, "composite"));

        var groups = Named(await Get("/groups?max=1000").ConfigureAwait(false));
        foreach (var spec in desired["groups"]?.AsArray() ?? [])
        {
            bool exists = groups.Remove(Text(spec!, "name"), out var group);
            Step(exists, "/groups", spec!);
            if (!exists) continue;
            Require(group!["subGroupCount"]!.GetValue<int>() == 0
                && (await Get("/groups/" + Id(group) + "/members?max=1").ConfigureAwait(false)).AsArray().Count == 0
                && (await Get("/groups/" + Id(group) + "/role-mappings").ConfigureAwait(false)).AsObject().Count == 0);
        }
        Require(groups.Count == 0);

        var scopes = Named(await Get("/client-scopes").ConfigureAwait(false));
        var extra = new HashSet<string>(scopes.Keys, StringComparer.Ordinal);
        extra.Remove("offline_access");
        foreach (var spec in desired["clientScopes"]?.AsArray() ?? new JsonArray(PlatformLocalRealm.BasicScope()))
        {
            string name = Text(spec!, "name");
            PinAudienceMappers(spec!);
            bool exists = extra.Remove(name);
            if (name == "basic") Require(exists);
            else Step(exists, "/client-scopes", spec!);
            if (exists) CheckTemplate(scopes[name], spec!.AsObject());
        }
        Require(extra.Count == 0);

        var clients = Named(await Get("/clients?max=1000").ConfigureAwait(false), "clientId");
        extra = new(clients.Keys, StringComparer.Ordinal);
        foreach (var name in BuiltIns)
        {
            Require(extra.Remove(name));
            var builtin = clients[name];
            Require(!Flag(builtin, "enabled") && !Flag(builtin, "standardFlowEnabled")
                && !Flag(builtin, "directAccessGrantsEnabled") && !Flag(builtin, "implicitFlowEnabled")
                && !Flag(builtin, "serviceAccountsEnabled") && !Flag(builtin, "fullScopeAllowed"));
        }
        Require(extra.Remove("realm-management") && Flag(clients["realm-management"], "bearerOnly")
            && !Flag(clients["realm-management"], "serviceAccountsEnabled")
            && !Flag(clients["realm-management"], "fullScopeAllowed"));
        Require(extra.Remove(Manager) && Id(clients[Manager]) == _target.ManagerId);
        CheckTemplate(clients[Manager], JsonObject.Create(ManagerClient)!);
        if (plan is not null)
        {
            foreach (var template in desired["clients"]!.AsArray().Concat(JsonArray.Create(plan.Registrations)!))
            {
                var app = template!.AsObject();
                PinAudienceMappers(app);
                string name = Text(app, "clientId");
                // Never send a placeholder or an operator credential. Keycloak generates
                // confidential credentials. Custody and any activation are separate.
                app.Remove("secret");
                app["enabled"] = false;
                app["webOrigins"] = new JsonArray();
                app["attributes"]!["backchannel.logout.session.required"] = "true";
                app["attributes"]!["backchannel.logout.revoke.offline.tokens"] = "false";
                bool exists = extra.Remove(name);
                Step(exists, "/clients", app);
                if (exists) CheckTemplate(clients[name], app);
            }
        }
        Require(extra.Count == 0);

        var definitions = desired["roles"]?["client"]?.AsObject() ?? new();
        var roles = new Dictionary<(string Client, string Name), JsonNode>();
        var subjects = Named(await Get("/users?username=service-account-&max=1000").ConfigureAwait(false), "username");
        var assignments = (desired["users"]?.AsArray() ?? []).ToDictionary(u => Text(u!, "serviceAccountClientId"),
            u => u!["clientRoles"]!.AsObject(), StringComparer.Ordinal);
        var accountPaths = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach (var (name, client) in clients.OrderBy(c => c.Key, StringComparer.Ordinal))
        {
            if (BuiltIns.Contains(name) || name == "realm-management") continue;
            string clientPath = "/clients/" + Id(client);
            var found = Named(await Get(clientPath + "/roles?max=1000").ConfigureAwait(false));
            foreach (var role in definitions[name]?.AsArray() ?? [])
            {
                string key = Text(role!, "name");
                bool exists = found.Remove(key, out var actual);
                Step(exists, clientPath + "/roles", role!);
                if (!exists) continue;
                Require(!Flag(actual!, "composite") && Flag(actual!, "clientRole") && Text(actual!, "containerId") == Id(client));
                roles.Add((name, key), actual!);
            }
            Require(found.Count == 0);
            var clientGrants = await Get(clientPath + "/scope-mappings").ConfigureAwait(false);
            if (name == Manager)
            {
                Require((clientGrants["realmMappings"]?.AsArray().Count ?? 0) == 0);
                CheckManagementRoles(clientGrants, Id(clients["realm-management"]));
            }
            else Require(clientGrants.AsObject().Count == 0);

            if (!Flag(client, "serviceAccountsEnabled")) continue;
            // GET clients/{id}/service-account-user can create a missing account in Keycloak.
            // Query existing users instead. users/count excludes service accounts.
            Require(subjects.Remove("service-account-" + name, out var subject) && Flag(subject!, "enabled"));
            string accountId = Id(subject!);
            if (name == Manager) Require(accountId == _target.ServiceAccountId);
            accountPaths.Add(name, "/users/" + accountId + "/role-mappings");
        }
        Require(subjects.Count == 0);

        async Task Mappings(string route, JsonObject expected, bool account, bool manager = false)
        {
            var actual = await Get(route).ConfigureAwait(false);
            foreach (var role in actual["realmMappings"]?.AsArray() ?? [])
                Require(account && Text(role!, "name") == "default-roles-" + realm && Text(role!, "containerId") == _target.RealmId);
            if (manager)
            {
                CheckManagementRoles(actual, Id(clients["realm-management"]));
                return;
            }
            var mappings = actual["clientMappings"]?.AsObject() ?? new();
            Require(mappings.All(m => expected.ContainsKey(m.Key)));
            foreach (var (audience, names) in expected)
            {
                var wanted = names!.AsArray().Select(n => (audience, n!.GetValue<string>())).ToArray();
                var existing = mappings[audience]?["mappings"]?.AsArray();
                if (!wanted.All(roles.ContainsKey))
                {
                    Require(existing is null);
                    continue;
                }
                var grants = new JsonArray(wanted.Select(k => roles[k].DeepClone()).ToArray());
                Step(existing is not null, route + "/clients/" + Id(clients[audience]), grants);
                if (existing is not null) Require(SameSet(existing, grants));
            }
        }

        foreach (var (name, route) in accountPaths)
            await Mappings(route, assignments.GetValueOrDefault(name) ?? new(), true, name == Manager).ConfigureAwait(false);
        var scopeGrants = new Dictionary<string, JsonObject>(StringComparer.Ordinal);
        foreach (var (audience, mappings) in desired["clientScopeMappings"]?.AsObject() ?? new())
        {
            foreach (var mapping in mappings!.AsArray())
                scopeGrants.Add(Text(mapping!, "clientScope"), new JsonObject { [audience] = mapping!["roles"]!.DeepClone() });
        }
        foreach (var (name, scope) in scopes.OrderBy(s => s.Key, StringComparer.Ordinal))
        {
            if (name == "offline_access") continue;
            await Mappings("/client-scopes/" + Id(scope) + "/scope-mappings",
                scopeGrants.GetValueOrDefault(name) ?? new(), false).ConfigureAwait(false);
        }

        string? digest = plan is null ? null : Text(expectedAttributes, "platform.registrationDigest");
        var bytes = body is null ? null : JsonSerializer.SerializeToUtf8Bytes(Canonical(body));
        return (new(_target, Digest(JsonSerializer.SerializeToUtf8Bytes(snapshot)), digest, method, path,
            bytes is null ? null : Digest(bytes)), bytes, completed, identities);
    }

    private static void PinAudienceMappers(JsonNode template)
    {
        // Keycloak materializes this default on create. Include it in both the
        // approved payload and the exact readback comparison.
        foreach (var mapper in template["protocolMappers"]!.AsArray())
            if (Text(mapper!, "protocolMapper") == "oidc-audience-mapper")
                mapper!["config"]!["userinfo.token.claim"] = "false";
    }

    private static void CheckManagementRoles(JsonNode value, string id)
    {
        var mappings = value["clientMappings"]!.AsObject();
        Require(mappings.Count == 1 && Text(mappings["realm-management"]!, "id") == id);
        var grants = mappings["realm-management"]!["mappings"]!.AsArray();
        Require(grants.All(g => !Flag(g!, "composite") && Flag(g!, "clientRole") && Text(g!, "containerId") == id)
            && grants.Select(g => Text(g!, "name")).Order(StringComparer.Ordinal).SequenceEqual(Roles));
    }

    private static void CheckTemplate(JsonNode actual, JsonObject template)
    {
        foreach (var (key, value) in template)
        {
            if (key == "protocolMappers")
            {
                var mappers = actual[key]!.DeepClone().AsArray();
                foreach (var mapper in mappers) mapper!.AsObject().Remove("id");
                Require(SameSet(mappers, value!.AsArray()));
            }
            else if (key is "optionalClientScopes" or "defaultClientScopes")
                Require(SameSet(actual[key]!.AsArray(), value!.AsArray()));
            else if (key != "attributes") Require(JsonNode.DeepEquals(actual[key], value));
        }
        var attributes = actual["attributes"]!.DeepClone().AsObject();
        attributes.Remove("client.secret.creation.time");
        if (attributes["realm_client"]?.GetValue<string>() == "false") attributes.Remove("realm_client");
        if (attributes["post.logout.redirect.uris"]?.GetValue<string>() == "+") attributes.Remove("post.logout.redirect.uris");
        Require(JsonNode.DeepEquals(attributes, template["attributes"] ?? new JsonObject()));
        if (template.ContainsKey("clientId"))
            Require(!Flag(actual, "bearerOnly") && actual["authorizationServicesEnabled"]?.GetValue<bool>() != true
                && actual["authenticationFlowBindingOverrides"]!.AsObject().Count == 0
                && actual["webOrigins"]!.AsArray().Count == 0);
    }

    private static Dictionary<string, JsonNode> Named(JsonNode items, string key = "name")
    {
        var result = new Dictionary<string, JsonNode>(StringComparer.Ordinal);
        foreach (var item in items.AsArray()) Require(result.TryAdd(Text(item!, key), item!));
        return result;
    }

    private static bool SameSet(JsonArray actual, JsonArray expected) => actual.Count == expected.Count
        && expected.All(e => actual.Count(a => JsonNode.DeepEquals(a, e)) == 1);

    private static string Text(JsonNode item, string field) => item[field]!.GetValue<string>();
    private static bool Flag(JsonNode item, string field) => item[field]!.GetValue<bool>();

    private static string Id(JsonNode item)
    {
        string id = Text(item, "id");
        Require(IsId(id));
        return id;
    }

    // Keycloak returns maps and inventory sets in replica-dependent order.
    // Preserve ordered policy conditions, profiles and executors.
    private static JsonNode? Canonical(JsonNode? value, bool unordered = false)
    {
        if (value is JsonObject fields)
        {
            JsonObject result = new();
            foreach (var (key, item) in fields.OrderBy(p => p.Key, StringComparer.Ordinal))
                result[key] = Canonical(item, key is "protocolMappers" or "defaultClientScopes" or "optionalClientScopes"
                    or "mappings" or "realmMappings" or "enabledEventTypes");
            return result;
        }
        if (value is JsonArray array)
        {
            var items = array.Select(item => Canonical(item));
            if (unordered) items = items.OrderBy(item => item?.ToJsonString(), StringComparer.Ordinal);
            return new JsonArray(items.ToArray());
        }
        return value?.DeepClone();
    }

    private static string Digest(byte[] bytes) => "sha256:" + Convert.ToHexStringLower(SHA256.HashData(bytes));
}
