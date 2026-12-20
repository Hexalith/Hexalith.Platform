"""Simulated Admin REST, an ephemeral realm key and the inert 13.4 decisions."""
import base64
import copy
import os
import secrets
import subprocess
from contextlib import contextmanager
from datetime import UTC, datetime
from functools import cache
from unittest.mock import patch

import decision_fixtures as signed
import enrollment
import keycloak_admin as kc
import operator_service as decisions
from decision_fixtures import RUN, SUBJECT, uid, write
from operator_service import _canonical, _digest, _parse, _require


USER = "/users/" + SUBJECT
ISSUER = "http://127.0.0.1:19090/realms/hexalith-local"
CLIENT = "works-registry-ui"
SPI = "KC_SPI_USER_PROFILE__DECLARATIVE_USER_PROFILE__READ_ONLY_ATTRIBUTES"
PREFIX = "hexalith-works-registry-"
DISCOVERY = "/.well-known/openid-configuration"
CERTS = "/protocol/openid-connect/certs"
CREATE = "/admin-events?operationTypes=CREATE&resourcePath=users/" + SUBJECT + "&max=2"
EXECUTIONS = "/authentication/flows/browser/executions"


def _standard_profile():
    attributes = []
    for name in ("username", "email", "firstName", "lastName"):
        attribute = {
            "name": name, "displayName": "${" + name + "}", "multivalued": False,
            "permissions": {"view": ["admin", "user"], "edit": ["admin", "user"]},
            "validations": {"length": {"max": 255}},
        }
        if name == "username":
            attribute["validations"].update({
                "length": {"min": 3, "max": 255}, "username-prohibited-characters": {},
                "up-username-not-idn-homograph": {}})
        else:
            attribute["required"] = {"roles": ["user"]}
            attribute["validations"]["email" if name == "email" else "person-name-prohibited-characters"] = {}
        attributes.append(attribute)
    return {"attributes": attributes, "groups": [{"name": "user-metadata", "displayHeader": "User metadata",
                                                  "displayDescription": "Attributes, which refer to user metadata"}]}


def check_import(raw):
    """Compare only the generated value-free template, never a run secret."""
    payload = _parse(raw)
    realm = payload["realm"]
    _require(realm["realm"] == "hexalith-local" and realm["attributes"]["syntheticTenantId"] == "sdk415-tree-q131-01"
             and realm["attributes"]["frontendUrl"] == "http://127.0.0.1:19090"
             and payload["prefix"] == PREFIX + "*")
    client, = [c for c in realm["clients"] if c["clientId"] == CLIENT]
    basic, = [s for s in realm["clientScopes"] if s["name"] == "basic"]
    _require(client["secret"] == kc.PLACEHOLDER and all("serviceAccountClientId" in u for u in realm["users"]))
    kc.check_client(client, basic)


def _openssl(*args, data=b""):
    return subprocess.run(["/usr/bin/openssl", *args], input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, env={}, check=True, timeout=5).stdout


def _url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


@cache
def _key(number):
    private = _openssl("genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048")
    public = _openssl("pkey", "-pubout", "-outform", "DER", data=private)
    modulus = _openssl("rsa", "-noout", "-modulus", data=private).split(b"=")[1]
    return private, base64.b64encode(public).decode(), _url(bytes.fromhex(modulus.decode()))


class _Reply:
    def __init__(self, value=None, status=200):
        self.status = status
        self.body = value if type(value) is bytes else _canonical(value)

    def read(self, length):
        return self.body[:length]

    def getheader(self, name, default=None):
        return "application/json" if name == "Content-Type" else default


class Realm:
    def __init__(self, sample, boot, number=1):
        self.sample, self.boot, self.number = sample, boot, number
        self.now = int(signed.NOW.timestamp())
        self.resource = enrollment.WorksRegistryResource(RUN, uid(500 + number), uid(510 + number))
        self.username = "registry-" + self.resource.EnrollmentId
        self.session = uid(520 + number)
        self.client = uid(530 + number)
        self.ui = "/clients/" + self.client
        self.basic = "/client-scopes/" + uid(540 + number)
        self.kid = "inert-" + str(number)
        self.private, public, modulus = _key(number)
        self.password = secrets.token_urlsafe(32)
        selection = sample.selection
        self.handoff = {
            "version": "26.6.4", "runDigest": _digest(sample.read().serialize()),
            "selectionDigest": _digest(_canonical(selection)), "number": number,
            "realm": self.resource.RealmInstance, "enrollment": self.resource.EnrollmentId,
            "issuer": ISSUER, "subjectRef": selection["ordinarySubjectRef"], "subject": SUBJECT,
            "inventoryRef": selection["inventoryRef"], "enrollmentRef": selection["enrollmentRef"],
            "scopeRef": selection["scopeRefs"][number - 1], "operatorRef": selection["operatorRef"],
            "principal": uid(570 + number), "clientId": self.client, "client": CLIENT,
            "placeholder": "${HEXALITH_LOCAL_REALM_SECRET_WORKS_REGISTRY_UI}",
            "secret": secrets.token_hex(32), "signingKey": public,
            "interactiveDigest": _digest(self.password.encode()), SPI: PREFIX + "*",
        }
        self.publish()
        write(boot / f"interactive-{number}", self.password.encode())
        self.authorize()
        self.requests = []
        self.mutations = []
        self.failures = {}
        self.after = {}
        self.reply = None
        self.records = {
            DISCOVERY: {
                "issuer": ISSUER, "authorization_endpoint": ISSUER + "/protocol/openid-connect/auth",
                "token_endpoint": ISSUER + "/protocol/openid-connect/token",
                "introspection_endpoint": ISSUER + "/protocol/openid-connect/token/introspect",
                "jwks_uri": ISSUER + CERTS, "id_token_signing_alg_values_supported": ["RS256", "RS512"],
                "code_challenge_methods_supported": ["S256"], "response_types_supported": ["code"],
                "response_modes_supported": ["query", "form_post"],
            },
            CERTS: {"keys": [{"kid": self.kid, "alg": "RS256", "use": "sig", "kty": "RSA", "n": modulus, "e": "AQAB"}]},
            "": {
                "id": self.resource.RealmInstance, "realm": "hexalith-local", "enabled": True,
                "registrationAllowed": False, "defaultSignatureAlgorithm": "RS256", "notBefore": 0,
                "rememberMe": False, "ssoSessionIdleTimeout": 1800, "ssoSessionMaxLifespan": 36000,
                "accessTokenLifespan": 300, "eventsEnabled": True, "revokeRefreshToken": True,
                "adminEventsEnabled": True, "adminEventsDetailsEnabled": True,
                "browserFlow": "browser", "organizationsEnabled": False,
                "refreshTokenMaxReuse": 0, "attributes": {"syntheticTenantId": "sdk415-tree-q131-01",
                                                         "frontendUrl": "http://127.0.0.1:19090"},
            },
            "/keys": {"active": {"RS256": self.kid}, "keys": [{
                "kid": self.kid, "status": "ACTIVE", "use": "SIG", "algorithm": "RS256",
                "type": "RSA", "publicKey": public}]},
            "/clients?clientId=" + CLIENT: [{"clientId": CLIENT, "id": self.client}],
            "/clients?clientId=works-registry-operator": [{"id": uid(600 + number), "clientId": "works-registry-operator"}],
            "/identity-provider/instances": [],
            "/authentication/flows": [{"alias": "browser", "builtIn": True, "topLevel": True, "providerId": "basic-flow"}],
            EXECUTIONS: [
                {"level": level, "requirement": requirement} |
                ({"authenticationFlow": True, "displayName": name} if name == "forms" or name[0].isupper()
                 else {"providerId": name})
                for level, name, requirement in kc._BROWSER
            ],
            self.ui: {
                "id": self.client, "clientId": CLIENT, "enabled": True, "protocol": "openid-connect",
                "clientAuthenticatorType": "client-secret", "publicClient": False, "standardFlowEnabled": True,
                "serviceAccountsEnabled": False, "implicitFlowEnabled": False, "fullScopeAllowed": False,
                "directAccessGrantsEnabled": False, "defaultClientScopes": ["basic"], "optionalClientScopes": [],
                "redirectUris": ["https://registry-ui.works.test/oidc/callback"], "notBefore": 0,
                "webOrigins": ["https://registry-ui.works.test"],
                "attributes": {"oauth2.device.authorization.grant.enabled": "false", "oidc.ciba.grant.enabled": "false",
                               "standard.token.exchange.enabled": "false", "pkce.code.challenge.method": "S256",
                               "standard.token.exchange.enableRefreshRequestedTokenType": "NO",
                               "access.token.signed.response.alg": "RS256"},
                "protocolMappers": copy.deepcopy(kc._UI_MAPPERS),
            },
            self.ui + "/client-secret": {"type": "secret", "value": self.handoff["secret"]},
            self.ui + "/default-client-scopes": [{"id": uid(540 + number), "name": "basic"}],
            self.ui + "/optional-client-scopes": [],
            self.ui + "/scope-mappings": {},
            self.ui + "/user-sessions?first=0&max=1": [],
            self.ui + "/offline-sessions?first=0&max=1": [],
            self.basic: {"id": uid(540 + number), "name": "basic", "protocol": "openid-connect",
                         "attributes": {"include.in.token.scope": "false"},
                         "protocolMappers": copy.deepcopy(kc._BASIC_MAPPERS)},
            self.basic + "/scope-mappings": {},
            "/users/profile": _standard_profile(), CREATE: [],
            self.search: [],
            USER + "/groups": [], USER + "/role-mappings": {}, USER + "/role-mappings/realm/composite": [],
            USER + "/role-mappings/clients/" + self.client + "/composite": [],
            USER + "/federated-identity": [], USER + "/consents": [], USER + "/credentials": [],
            USER + "/offline-sessions/" + self.client: [], USER + "/sessions": [], self.events: [],
        }

    @property
    def search(self):
        return "/users?username=" + self.username + "&exact=true&max=2"

    @property
    def events(self):
        return "/events?type=LOGIN&user=" + SUBJECT + "&max=33"

    def publish(self):
        write(self.boot / f"handoff-{self.number}.json", self.handoff)

    def authorize(self, **overrides):
        claims = {
            "iss": ISSUER, "azp": "works-registry-operator", "aud": "realm-management",
            "sub": self.handoff["principal"], "typ": "Bearer", "iat": self.now, "exp": self.now + 300,
            "resource_access": {"realm-management": {"roles": sorted(kc._ADMIN_ROLES)}},
        } | overrides
        header = _url(_canonical({"alg": "RS256", "kid": self.kid}))
        payload = header + "." + _url(_canonical(claims))
        with decisions._private_bytes(self.private) as key:
            signature = subprocess.run(
                ["/usr/bin/openssl", "dgst", "-sha256", "-sign", f"/proc/self/fd/{key}"],
                pass_fds=(key,), input=payload.encode(), capture_output=True, env={}, check=True, timeout=5).stdout
        self.token = payload + "." + _url(signature)
        write(self.boot / f"admin-{self.number}", self.token.encode())

    def login(self):
        self.now += 2
        self.session = uid(520 + self.number + 100 * len(self.records[self.events]))
        self.records[USER + "/sessions"] = [{
            "id": self.session, "username": self.username, "userId": SUBJECT,
            "clients": {self.client: CLIENT}, "start": self.now * 1000, "lastAccess": self.now * 1000,
            "rememberMe": False, "transientUser": False,
        }]
        self.records[self.events].insert(0, {
            "type": "LOGIN", "userId": SUBJECT, "clientId": CLIENT, "sessionId": self.session,
            "realmId": self.resource.RealmInstance, "time": self.now * 1000,
            "details": {"code_id": self.session, "username": self.username, "auth_method": "openid-connect", "auth_type": "code",
                        "response_type": "code", "response_mode": "form_post",
                        "redirect_uri": "https://registry-ui.works.test/oidc/callback"},
        })

    def connect(self, host, port, timeout):
        _require(host == "127.0.0.1" and port == 19090 and 0 < timeout <= 3)
        return self

    def request(self, method, url, data, headers):
        public = url.startswith("/realms/hexalith-local/")
        base = "/realms/hexalith-local" if public else "/admin/realms/hexalith-local"
        _require(url.startswith(base) and headers.get("Authorization") == (None if public else "Bearer " + self.token))
        path = url.removeprefix(base)
        _require(public == (path in (DISCOVERY, CERTS)))
        self.requests.append((method, path))
        if method != "GET":
            self.mutations.append((method, path))
        failure = self.failures.get((method, path))
        if failure is not None:
            self.reply = _Reply(*failure)
        elif method == "GET":
            if path == USER and path not in self.records:
                self.reply = _Reply({"error": "User not found"}, 404)
            else:
                self.reply = _Reply(self.records[path])
        else:
            self.reply = self._mutate(method, path, data)
        action = self.after.get((method, path))
        if action:
            action()

    def _mutate(self, method, path, data):
        _require((enrollment._STATE / f"{self.number}.intent").is_file())
        if (method, path) == ("PUT", "/users/profile"):
            self.records[path] = _parse(data)
            return _Reply(self.records[path])
        if (method, path) == ("POST", "/partialImport"):
            user, = _parse(data)["users"]
            _require(_parse(data)["ifResourceExists"] == "FAIL" and user["id"] == SUBJECT
                     and user["username"] == self.username and "credentials" not in user and USER not in self.records)
            self.records[USER] = user | {"requiredActions": [], "notBefore": 0}
            self.records[self.search] = [{"id": SUBJECT, "username": self.username}]
            self.records[CREATE].append({
                "operationType": "CREATE", "resourcePath": "users/" + SUBJECT,
                "time": self.now * 1000, "realmId": self.resource.RealmInstance,
                "authDetails": {"realmId": self.resource.RealmInstance, "userId": self.handoff["principal"],
                                "clientId": uid(600 + self.number)},
                "representation": _canonical(user).decode(),
            })
            return _Reply({"added": 1, "skipped": 0, "overwritten": 0, "results": [{
                "action": "ADDED", "resourceType": "USER", "resourceName": self.username, "id": SUBJECT}]})
        if (method, path) == ("PUT", USER + "/reset-password"):
            _require(_parse(data) == {"type": "password", "value": self.password, "temporary": False})
            self.records[USER + "/credentials"] = [{"id": uid(590 + self.number), "type": "password"}]
        elif (method, path) == ("POST", USER + "/logout"):
            self.records[USER + "/sessions"] = []
        elif (method, path) == ("DELETE", USER):
            del self.records[USER]
            self.records[self.search] = []
        else:
            raise ValueError("unexpected-request")
        return _Reply(b"", 204)

    def getresponse(self):
        return self.reply

    def close(self):
        pass

    def read(self, direct=True):
        return enrollment.read_registry_start(self.resource.EnrollmentId, self.resource.RealmInstance,
                                              self.session if direct else None)


@contextmanager
def simulation():
    with signed.fixture() as sample:
        boot, state = sample.base / "handoff", sample.base / "state"
        boot.mkdir(mode=0o700)
        state.mkdir(mode=0o700)
        first = Realm(sample, boot)
        second = Realm(sample, boot, 2)
        active = first

        def switch():
            nonlocal active
            active = second

        def read(run_id):
            return sample.read(run_id=run_id, clock=lambda: datetime.fromtimestamp(active.now, UTC))

        with (patch.object(decisions, "_ROOTS", sample.roots), patch.object(decisions, "read_run", read),
              patch.object(enrollment, "_BOOT", boot), patch.object(enrollment, "_STATE", state),
              patch.object(enrollment, "_OWNER", os.geteuid()), patch.object(enrollment, "_clock", lambda: active.now),
              patch.object(kc, "HTTPConnection", lambda *a, **kwargs: active.connect(*a, **kwargs))):
            yield first, second, switch


def fixture_check():
    observations = []
    with simulation() as (first, second, switch):
        for realm in (first, second):
            _require(enrollment.enroll(RUN, realm.number))
            realm.login()
            observations.append(realm.read().serialize())
            _require(enrollment.remove(realm.resource) and enrollment.observe(realm.resource).SessionsRevoked)
            if realm is first:
                switch()
    return b"[" + b",".join(observations) + b"]"
