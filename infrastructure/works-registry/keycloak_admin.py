"""Private Keycloak 26.6.4 protocol for the disposable Development realm.

Only enrollment.py constructs a client, from the infrastructure owner's handoff.
There is no discovery-based routing, token acquisition or selectable admin URL.
"""
import base64
import hmac
import json
import re
import subprocess
import time
from contextlib import nullcontext
from http.client import HTTPConnection
from urllib.parse import urlsplit

from operator_service import (
    _PROPOSAL as POLICY, _canonical, _parse, _private_bytes, _reject, _require, _unique, _uuid,
    _deadline, _remaining,
)


CLIENT = POLICY["client"]
PREFIX = "hexalith-works-registry-"
PLACEHOLDER = "${HEXALITH_LOCAL_REALM_SECRET_WORKS_REGISTRY_UI}"
_REALM = "hexalith-local"
_ADMIN = "/admin/realms/" + _REALM
_PUBLIC = "/realms/" + _REALM
_OIDC = "/protocol/openid-connect"
_LIMIT = 256 * 1024
_ADMIN_ROLES = {
    "manage-realm", "manage-users", "view-realm", "view-users", "view-clients", "view-events",
    "view-identity-providers",
    "query-clients", "query-groups", "query-users",  # Effective composites of the two view roles.
}
_READ_ROLES = {"view-realm", "view-users", "view-clients", "view-events",
               "query-clients", "query-groups", "query-users"}
ADMIN_ROLES = {"operator": _ADMIN_ROLES, "observer": _READ_ROLES, "recovery": _READ_ROLES | {"manage-users"}}
GRANTS = {
    PREFIX + "tenant": [POLICY["tenant"]],
    PREFIX + "domain": POLICY["domains"],
    PREFIX + "permission": POLICY["permissions"],
}


class ImportConflict(Exception):
    """The proposed ID or username may belong to a different enrollment."""


def _match(record, **fields):
    _require(type(record) is dict and _canonical({k: record[k] for k in fields}) == _canonical(fields))


def _one(items):
    _require(type(items) is list and len(items) == 1 and type(items[0]) is dict)
    return items[0]


def _decode(value):
    _require(re.fullmatch("[a-zA-Z0-9_-]+", value))
    raw = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    _require(base64.urlsafe_b64encode(raw).rstrip(b"=").decode() == value)
    return raw


def _spki(jwk):
    """Canonical RSA SubjectPublicKeyInfo for comparison with the protected pin."""
    _match(jwk, use="sig", kty="RSA", alg="RS256")
    n, e = _decode(jwk["n"]), _decode(jwk["e"])
    _require(2048 <= int.from_bytes(n, "big").bit_length() <= 4096 and n[0] and e == b"\x01\x00\x01")

    def der(tag, data):
        length = len(data)
        size = bytes([length]) if length < 128 else b"\x82" + length.to_bytes(2, "big")
        return bytes([tag]) + size + data

    modulus = der(2, (b"\x00" if n[0] >= 128 else b"") + n)
    key = der(0x30, modulus + der(2, e))
    return der(0x30, bytes.fromhex("300d06092a864886f70d0101010500") + der(3, b"\x00" + key))


def _verify_admin(token, key, kid, principal, now, deadline, *, role="operator"):
    # The independent operator supplies a short-lived, realm-local capability.
    # Authenticate it before sending it anywhere, including over loopback.
    header, payload, signature = token.split(".")
    _match(_parse(_decode(header)), alg="RS256", kid=kid)
    with _private_bytes(key) as pin, _private_bytes(_decode(signature)) as sig:
        result = subprocess.run(
            ["/usr/bin/openssl", "dgst", "-sha256", "-keyform", "DER", "-verify",
             f"/proc/self/fd/{pin}", "-signature", f"/proc/self/fd/{sig}"],
            pass_fds=(pin, sig), input=(header + "." + payload).encode("ascii"),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={}, timeout=_remaining(3, deadline))
        _require(result.returncode == 0)
    claims = _parse(_decode(payload))
    expected = ADMIN_ROLES[role]
    _match(claims, iss=POLICY["issuer"], sub=principal, azp="works-registry-" + role,
           aud="realm-management", typ="Bearer")
    access = claims["resource_access"]
    roles = access["realm-management"]["roles"]
    _require(set(access) == {"realm-management"} and set(roles) == expected
             and len(roles) == len(expected) and not claims.get("realm_access")
             and claims.get("scope", "") in ("", "openid")
             and not {"act", "may_act", "impersonator", "client_id", "clientId"}.intersection(claims)
             and not claims.get("preferred_username", "").startswith("service-account-")
             and not any(k.startswith("eventstore:") for k in claims)
             and claims["iat"] <= now < claims["exp"] <= claims["iat"] + 300
             and claims.get("nbf", 0) <= now)
    return claims["exp"]


def _mapper(name, kind, **config):
    return dict(name=name, protocol="openid-connect", protocolMapper=kind, config=config)


_ACCESS = {"access.token.claim": "true", "id.token.claim": "false"}
_UI_MAPPERS = [
    _mapper("eventstore:surface", "oidc-hardcoded-claim-mapper", **_ACCESS, **{
        "claim.name": "eventstore:surface", "claim.value": "ui", "jsonType.label": "String",
        "userinfo.token.claim": "false"}),
    _mapper("audience-" + POLICY["audience"], "oidc-audience-mapper", **_ACCESS,
            **{"included.custom.audience": POLICY["audience"]}),
    *[_mapper(name, "oidc-usermodel-attribute-mapper", **_ACCESS, **{
        "user.attribute": name, "claim.name": "eventstore:" + name.removeprefix(PREFIX),
        "jsonType.label": "String", "multivalued": str(len(values) > 1).lower(),
        "aggregate.attrs": "false", "userinfo.token.claim": "false"})
      for name, values in GRANTS.items()],
]
_BASIC_MAPPERS = [_mapper("subject", "oidc-sub-mapper", **{"access.token.claim": "true"})]


def _mappers(actual, expected):
    normalized = []
    for item in actual:
        mapper = item.copy()
        mapper.pop("id", None)
        _require(mapper.pop("consentRequired", False) is False)
        normalized.append(mapper)
    _require(sorted(normalized, key=_canonical) == sorted(expected, key=_canonical))


def check_client(client, basic):
    """Shared by the actual placeholder-import check and Admin REST readback."""
    _match(client, clientId=CLIENT, enabled=True, protocol="openid-connect",
           clientAuthenticatorType="client-secret", publicClient=False, serviceAccountsEnabled=False,
           standardFlowEnabled=True, directAccessGrantsEnabled=False, implicitFlowEnabled=False,
           fullScopeAllowed=False, redirectUris=[POLICY["redirectUri"]],
           defaultClientScopes=["basic"], optionalClientScopes=[], attributes={
               "oauth2.device.authorization.grant.enabled": "false",
               "oidc.ciba.grant.enabled": "false",
               "standard.token.exchange.enabled": "false",
               "standard.token.exchange.enableRefreshRequestedTokenType": "NO",
               "access.token.signed.response.alg": "RS256",
               "pkce.code.challenge.method": "S256",
           })
    for name in ("bearerOnly", "authorizationServicesEnabled", "consentRequired"):
        _require(client.get(name, False) is False)
    redirect = urlsplit(POLICY["redirectUri"])
    _require(client.get("webOrigins", []) in ([], [f"{redirect.scheme}://{redirect.netloc}"]))
    _require(not any(client.get(name) for name in (
        "authenticationFlowBindingOverrides", "defaultRoles", "authorizationSettings")))
    _mappers(client["protocolMappers"], _UI_MAPPERS)
    _match(basic, name="basic", protocol="openid-connect", attributes={"include.in.token.scope": "false"})
    _mappers(basic["protocolMappers"], _BASIC_MAPPERS)


# The 26.6.4 declarative default. Never repair a changed or partial profile.
_STANDARD = {
    "username": {"length": {"min": 3, "max": 255}, "username-prohibited-characters": {},
                 "up-username-not-idn-homograph": {}},
    "email": {"email": {}, "length": {"max": 255}},
    "firstName": {"length": {"max": 255}, "person-name-prohibited-characters": {}},
    "lastName": {"length": {"max": 255}, "person-name-prohibited-characters": {}},
}
_MANAGED = [{"name": name, "multivalued": len(values) > 1,
             "permissions": {"edit": ["admin"], "view": ["admin"]}} for name, values in GRANTS.items()]


def _profile(profile, preparing=False):
    # /users/profile/metadata is the admin context. Read the actual permissions.
    _require(set(profile) == {"groups", "attributes"} and profile["groups"] == [{
        "name": "user-metadata", "displayHeader": "User metadata",
        "displayDescription": "Attributes, which refer to user metadata",
    }])
    attrs = profile["attributes"]
    _require(type(attrs) is list and len(attrs) in (4, 7))
    for attr, (name, validators) in zip(attrs[:4], _STANDARD.items(), strict=True):
        perms = {k: sorted(v) for k, v in attr["permissions"].items()}
        expected = {"name": name, "displayName": "${" + name + "}", "validations": validators,
                    "permissions": {"edit": ["admin", "user"], "view": ["admin", "user"]},
                    "multivalued": False}
        if name != "username":
            expected["required"] = {"roles": ["user"]}
        _require(_canonical({"multivalued": False} | attr | {"permissions": perms}) == _canonical(expected))
    if preparing and len(attrs) == 4:
        return profile | {"attributes": attrs + _MANAGED}
    _require(_canonical(attrs[4:]) == _canonical(_MANAGED))


# DefaultAuthenticationFlows.browserFlow, in Admin REST execution order.
# With no broker or organization enabled and only one password credential,
# the conditional subflows cannot substitute an alternate credential.
_BROWSER = [
    (0, "auth-cookie", "ALTERNATIVE"),
    (0, "auth-spnego", "DISABLED"),
    (0, "identity-provider-redirector", "ALTERNATIVE"),
    (0, "Organization", "ALTERNATIVE"),
    (1, "Browser - Conditional Organization", "CONDITIONAL"),
    (2, "conditional-user-configured", "REQUIRED"),
    (2, "organization", "ALTERNATIVE"),
    (0, "forms", "ALTERNATIVE"),
    (1, "auth-username-password-form", "REQUIRED"),
    (1, "Browser - Conditional 2FA", "CONDITIONAL"),
    (2, "conditional-user-configured", "REQUIRED"),
    (2, "conditional-credential", "REQUIRED"),
    (2, "auth-otp-form", "ALTERNATIVE"),
    (2, "webauthn-authenticator", "DISABLED"),
    (2, "auth-recovery-authn-code-form", "DISABLED"),
]


class KeycloakAdmin:
    _guard = nullcontext

    def __init__(self, entry, token, clock, guard=nullcontext, *, token_principal=None, role="operator"):
        self._guard = guard
        self.entry = entry
        self.clock = clock
        self.deadline = min(_deadline.get(), time.monotonic() + POLICY["operationSeconds"])
        self.token = token
        self.user = "/users/" + _uuid(entry["subject"])
        self.username = "registry-" + _uuid(entry["resource"]["EnrollmentId"])
        self.client = "/clients/" + _uuid(entry["client"])
        issuer = POLICY["issuer"]
        meta = self._request("GET", "/.well-known/openid-configuration", public=True)
        _match(meta, issuer=issuer, authorization_endpoint=issuer + _OIDC + "/auth",
               token_endpoint=issuer + _OIDC + "/token", jwks_uri=issuer + _OIDC + "/certs",
               introspection_endpoint=issuer + _OIDC + "/token/introspect")
        for value, name in (("RS256", "id_token_signing_alg_values_supported"),
                            ("S256", "code_challenge_methods_supported"), ("code", "response_types_supported"),
                            ("form_post", "response_modes_supported")):
            _require(type(meta[name]) is list and value in meta[name])
        keys = self._request("GET", _OIDC + "/certs", public=True)["keys"]
        jwk = _one([k for k in keys if k["use"] == "sig" and k["alg"] == "RS256"])
        self.kid = jwk["kid"]
        _require(self.kid and sum(k["kid"] == self.kid for k in keys) == 1)
        key = _spki(jwk)
        _require(base64.b64encode(key).decode("ascii") == entry["key"])
        _require((token_principal is None) == (role == "operator"))
        self.expires = _verify_admin(token, key, self.kid, token_principal or entry["principal"],
                                     clock(), self.deadline, role=role)
        self.fence()

    def _request(self, method, path, body=None, *, public=False, absent=False):
        _require(path == "" or (path.startswith("/") and ".." not in path and "//" not in path))
        headers = {"Accept": "application/json", "Cache-Control": "no-store"}
        if not public:
            _require(self.clock() < self.expires)
            headers["Authorization"] = "Bearer " + self.token
        if body is not None:
            headers["Content-Type"] = "application/json"
        data = None if body is None else _canonical(body)
        connection = HTTPConnection("127.0.0.1", 19090, timeout=_remaining(3, self.deadline))
        try:
            _remaining(end=self.deadline)
            connection.request(method, (_PUBLIC if public else _ADMIN) + path, data, headers)
            _remaining(end=self.deadline)
            reply = connection.getresponse()
            _remaining(end=self.deadline)
            if reply.status == 409 and path == "/partialImport":
                raise ImportConflict()
            data = reply.read(_LIMIT + 1)
            _require(len(data) <= _LIMIT and time.monotonic() < self.deadline
                     and reply.getheader("Content-Encoding") is None)
            length = reply.getheader("Content-Length")
            _require(length is None or length == str(len(data)))
            expects_json = method == "GET" or path in ("/partialImport", "/users/profile")
            if reply.status == 204:
                _require(not expects_json and not data)
                return None
            _require(reply.getheader("Content-Type", "").split(";")[0] == "application/json")
            if absent and reply.status == 404:
                _require(_parse(data).get("error") == "User not found")
                return None
            _require(reply.status == 200 and expects_json)
            result = json.loads(data.decode("utf-8"), object_pairs_hook=_unique,
                                parse_constant=_reject, parse_float=_reject)
            _require(type(result) in (dict, list))
            return result
        finally:
            connection.close()

    def get(self, path):
        return self._request("GET", path)

    def fence(self):
        realm = self.get("")
        with self._guard():
            _match(realm, id=self.entry["resource"]["RealmInstance"], realm=_REALM)
        keys = self.get("/keys")
        with self._guard():
            _require(keys["active"]["RS256"] == self.kid)
            active = _one([k for k in keys["keys"] if k["kid"] == self.kid])
            _match(active, status="ACTIVE", use="SIG", type="RSA", algorithm="RS256", publicKey=self.entry["key"])
        return realm

    def _not_before(self, *records):
        stamps = [r["notBefore"] for r in records]
        _require(all(type(t) is int and 0 <= t <= self.clock() for t in stamps))
        return max(stamps)

    def _client(self):
        match = _one(self.get("/clients?clientId=" + CLIENT))
        _match(match, id=self.entry["client"], clientId=CLIENT)
        return self.get(self.client)

    def administration(self, accounts):
        """Check the VM's realm-local bootstrap against live Keycloak records."""
        _match(self.fence(), eventsEnabled=True, adminEventsEnabled=True, adminEventsDetailsEnabled=True)
        management = _one(self.get("/clients?clientId=realm-management"))
        _match(management, clientId="realm-management")
        management_id = _uuid(management["id"])
        _require(set(accounts) == set(ADMIN_ROLES) and accounts["operator"]["principal"] == self.entry["principal"])
        for role, expected in ADMIN_ROLES.items():
            account = accounts[role]
            name = "works-registry-" + role
            client = _uuid(account["client"])
            principal = _uuid(account["principal"])
            _match(_one(self.get("/clients?clientId=" + name)), id=client, clientId=name)
            path = "/clients/" + client
            actual = self.get(path)
            _match(actual, id=client, clientId=name, enabled=True, protocol="openid-connect",
                   publicClient=False, serviceAccountsEnabled=False, directAccessGrantsEnabled=False,
                   standardFlowEnabled=True, implicitFlowEnabled=False, fullScopeAllowed=False, optionalClientScopes=[])
            _match(actual["attributes"], **{"standard.token.exchange.enabled": "false",
                   "oauth2.device.authorization.grant.enabled": "false", "oidc.ciba.grant.enabled": "false",
                   "pkce.code.challenge.method": "S256"})
            _require(not any(mapper.get("config", {}).get("claim.name", "").startswith("eventstore:")
                             for mapper in actual.get("protocolMappers", [])))
            user = "/users/" + principal
            human = self.get(user)
            _match(human, id=principal, enabled=True)
            _require(not human.get("serviceAccountClientId") and not human["username"].startswith("service-account-")
                     and not set(human.get("attributes", {})).intersection(GRANTS) and self.get(user + "/groups") == [])
            for mappings in (user + "/role-mappings", path + "/scope-mappings"):
                direct = self.get(mappings)
                _require(not direct.get("realmMappings") and set(direct["clientMappings"]) == {"realm-management"})
                _match(direct["clientMappings"]["realm-management"], id=management_id, client="realm-management")
                effective = self.get(mappings + "/clients/" + management_id + "/composite")
                _require(len(effective) == len(expected) and {r["name"] for r in effective} == expected
                         and all(r["containerId"] == management_id and r["clientRole"] is True for r in effective))
        self.fence()

    def _browser(self):
        flows = self.get("/authentication/flows")
        _match(_one([f for f in flows if f["alias"] == "browser"]),
               builtIn=True, topLevel=True, providerId="basic-flow")
        _require(self.get("/identity-provider/instances") == [])
        steps = self.get("/authentication/flows/browser/executions")
        for step, (level, name, requirement) in zip(steps, _BROWSER, strict=True):
            _match(step, level=level, requirement=requirement)
            if name in ("Organization", "Browser - Conditional Organization", "forms", "Browser - Conditional 2FA"):
                _match(step, authenticationFlow=True, displayName=name)
                _require(not step.get("providerId"))
            else:
                _match(step, providerId=name)
                _require(step.get("authenticationFlow", False) is False)
            if name != "conditional-credential":
                _require(not step.get("authenticationConfig"))

    def policy(self, secret, maximum, *, preparing=False):
        realm = self.fence()
        _match(realm, enabled=True, registrationAllowed=False, defaultSignatureAlgorithm="RS256",
               eventsEnabled=True, revokeRefreshToken=True, refreshTokenMaxReuse=0, rememberMe=False,
               adminEventsEnabled=True, adminEventsDetailsEnabled=True, browserFlow="browser", organizationsEnabled=False,
               ssoSessionIdleTimeout=1800, ssoSessionMaxLifespan=36000)
        _require(type(realm["accessTokenLifespan"]) is int and 0 < realm["accessTokenLifespan"] <= maximum)
        with self._guard():
            _match(realm["attributes"], syntheticTenantId=POLICY["tenant"], frontendUrl="http://127.0.0.1:19090")
            client = self._client()
            _match(client, id=self.entry["client"], clientId=CLIENT)
            credential = self.get(self.client + "/client-secret")
            _require(credential["type"] == "secret" and hmac.compare_digest(credential["value"], secret))
        default = _one(self.get(self.client + "/default-client-scopes"))
        _match(default, name="basic")
        scope = "/client-scopes/" + _uuid(default["id"])
        basic = self.get(scope)
        _match(basic, id=default["id"])
        check_client(client, basic)
        for link in (self.client, scope):
            _require(self.get(link + "/scope-mappings") == {})
        _require(self.get(self.client + "/optional-client-scopes") == [])
        self._browser()
        not_before = self._not_before(realm, client)
        update = _profile(self.get("/users/profile"), preparing)
        return update if preparing else not_before

    def install_profile(self, update, recheck):
        _require(_profile(self.get("/users/profile"), preparing=True) == update)
        recheck()
        _profile(self._request("PUT", "/users/profile", update))

    def find(self):
        actual = self._request("GET", self.user, absent=True)
        users = self.get("/users?username=" + self.username + "&exact=true&max=2")
        with self._guard():
            if actual is None:
                _require(users == [])
                return None
            for match in (_one(users), actual):
                _match(match, id=self.entry["subject"], username=self.username)
                _require(not any(match.get(k) for k in ("serviceAccountClientId", "federationLink", "federatedIdentities")))
        return actual

    def _import_record(self):
        return {"id": self.entry["subject"], "username": self.username, "enabled": True,
                "createdTimestamp": self.entry["since"] * 1000, "attributes": GRANTS,
                "realmRoles": [], "clientRoles": {}, "groups": []}

    def _owned(self, actual):
        # A journaled intent is not proof that partial import won a collision.
        path = self.user.removeprefix("/")
        event = _one(self.get("/admin-events?operationTypes=CREATE&resourcePath=" + path + "&max=2"))
        realm = self.entry["resource"]["RealmInstance"]
        _match(event, operationType="CREATE", resourcePath=path, realmId=realm)
        operator = _one(self.get("/clients?clientId=works-registry-operator"))
        _match(operator, clientId="works-registry-operator")
        _match(event["authDetails"], realmId=realm, userId=self.entry["principal"], clientId=_uuid(operator["id"]))
        expected = self._import_record()
        _match(actual, createdTimestamp=expected["createdTimestamp"])
        _require(event.get("error") is None and type(event["time"]) is int
                 and expected["createdTimestamp"] <= event["time"] <= self.clock() * 1000
                 and event["time"] - expected["createdTimestamp"] < 31000
                 and _canonical(_parse(event["representation"].encode())) == _canonical(expected))

    def import_user(self):
        result = self._request("POST", "/partialImport", {
            "ifResourceExists": "FAIL", "users": [self._import_record()]})
        if result.get("skipped") or result.get("overwritten"):
            raise ImportConflict()
        _match(result, added=1, skipped=0, overwritten=0)
        _require(not result.get("errorMessage"))
        _match(_one(result["results"]), action="ADDED", resourceType="USER",
               resourceName=self.username, id=self.entry["subject"])

    def set_interactive(self, password):
        # Keep the password out of partial import and its admin representation.
        self._request("PUT", self.user + "/reset-password",
                      {"type": "password", "value": password, "temporary": False})

    def grants(self, *, before_password=False):
        actual = self.find()
        with self._guard():
            _require(actual is not None)
            self._owned(actual)
        _match(actual, enabled=True, requiredActions=[])
        _require(not any(actual.get(k) for k in ("groups", "realmRoles", "clientRoles")))
        attrs = actual["attributes"]
        _require(set(attrs) == set(GRANTS))
        for name, values in GRANTS.items():
            _require(type(attrs[name]) is list and sorted(attrs[name]) == sorted(values))
        for link in ("/groups", "/federated-identity", "/consents", "/role-mappings/realm/composite",
                     "/role-mappings/clients/" + self.entry["client"] + "/composite",
                     "/offline-sessions/" + self.entry["client"]):
            _require(self.get(self.user + link) == [])
        _require(self.get(self.user + "/role-mappings") == {})
        credentials = self.get(self.user + "/credentials")
        if before_password:
            _require(credentials == [] and self.get(self.user + "/sessions") == [])
            return None
        with self._guard():
            credential = _one(credentials)
            _match(credential, type="password")
            return _uuid(credential["id"]), self._not_before(actual)

    def direct(self, session, not_before, credential):
        history = self.get("/events?type=LOGIN&user=" + self.entry["subject"] + "&max=33")
        _require(type(history) is list and len(history) < 33)
        event = _one([item for item in history if item["sessionId"] == session])
        _match(event, type="LOGIN", realmId=self.entry["resource"]["RealmInstance"],
               userId=self.entry["subject"], clientId=CLIENT, sessionId=_uuid(session))
        details = event["details"]
        _require(event.get("error") is None and set(details) <= {
            "auth_method", "auth_type", "response_type", "response_mode", "redirect_uri",
            "username", "code_id", "consent", "credential_type", "selected_credential_id"})
        _match(details, code_id=session, auth_method="openid-connect", auth_type="code", response_type="code",
               response_mode="form_post", redirect_uri=POLICY["redirectUri"], username=self.username)
        if "credential_type" in details:
            _require(details["credential_type"] == "password")
        if "selected_credential_id" in details:
            _require(details["selected_credential_id"] == credential)
        live = _one(self.get(self.user + "/sessions"))
        _match(live, id=session, username=self.username, userId=self.entry["subject"],
               clients={self.entry["client"]: CLIENT}, rememberMe=False, transientUser=False)
        now = self.clock() * 1000
        _require(max(self.entry["since"], not_before) * 1000 <= live["start"]
                 <= event["time"] <= now and live["start"] <= live["lastAccess"] <= now
                 and now - live["lastAccess"] < 1800000 and event["time"] - live["start"] < 30000)
        return live

    def remove(self):
        actual = self.find()
        if actual is not None:
            self._owned(actual)
            self.fence()
            self._request("POST", self.user + "/logout")
            _require(self.get(self.user + "/sessions") == [])
            self._owned(self.find())
            self.fence()
            self._request("DELETE", self.user)

    def confirm_absence(self):
        _require(self.find() is None)
        self.fence()

    def confirm_sessions_revoked(self):
        _match(self._client(), id=self.entry["client"], clientId=CLIENT)
        for link in ("/user-sessions", "/offline-sessions"):
            _require(self.get(self.client + link + "?first=0&max=1") == [])
        self.confirm_absence()
