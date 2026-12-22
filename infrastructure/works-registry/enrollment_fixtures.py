"""Simulated Admin REST, an ephemeral realm key and the inert 13.4 decisions."""
import base64
import copy
import os
import secrets
import stat
import subprocess
from contextlib import contextmanager
from dataclasses import asdict
from datetime import UTC, datetime
from functools import cache
from threading import Lock
from unittest.mock import patch

import decision_fixtures as signed
import enrollment
import recovery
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
def simulation(*, prepared=True, custody=None):
    with signed.fixture() as sample:
        boot, state = sample.base / "handoff", sample.base / "state"
        boot.mkdir(mode=0o700)
        state.mkdir(mode=0o700)
        first = Realm(sample, boot)
        second = Realm(sample, boot, 2)
        active = first
        journal = sample.base / "journal"
        journal.mkdir(mode=0o700)
        host = first.host = second.host = Facilities(sample.base, first, second)
        if custody is not None:
            host.custody = custody
            host.server_pid = os.getppid()

        def switch(*, prepared=True):
            nonlocal active
            recovery.transition(first.resource)
            active = second
            if prepared:
                for kind in recovery._LOCAL:
                    host.allocate(second.resource, kind)

        def read(run_id):
            return sample.read(run_id=run_id, clock=lambda: datetime.fromtimestamp(active.now, UTC))

        with (patch.object(decisions, "_ROOTS", sample.roots), patch.object(decisions, "read_run", read),
              patch.object(enrollment, "_BOOT", boot), patch.object(enrollment, "_STATE", state),
              patch.object(enrollment, "_OWNER", os.geteuid()), patch.object(enrollment, "_clock", lambda: active.now),
              patch.object(recovery, "_JOURNAL", journal), patch.object(recovery, "_OWNER", os.geteuid()),
              patch.object(recovery, "_CUSTODY", host.custody), patch.object(recovery, "_systemd", host.systemd),
              patch.object(recovery, "_now", lambda: int(datetime.fromisoformat(
                  decisions._utc(datetime.fromtimestamp(active.now, UTC))).timestamp())),
              patch.object(recovery, "_process", host.processes.get), patch.object(recovery, "_stop", host.stop),
              patch.object(recovery, "_call", host.call),
              patch.object(kc, "HTTPConnection", lambda *a, **kwargs: active.connect(*a, **kwargs))):
            try:
                if prepared:
                    recovery.arm(first.resource, second.resource, 700)
                    for kind in (*recovery._SHARED, *recovery._LOCAL):
                        host.allocate(first.resource, kind)
                yield first, second, switch
            finally:
                host.close()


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


class _CleanupRealm(kc.KeycloakAdmin):
    """Reuse the original realm and CREATE checks on a restricted in-memory view.

    No HTTP connection, admin token, boot handoff or enrollment operation.
    The observer cannot mutate even if a command is accidentally routed to it.
    """
    def __init__(self, realm, entry, command):
        self.realm, self.entry, self.command = realm, entry, command
        self.clock = lambda: realm.now
        self.kid, self.user, self.username, self.client = realm.kid, USER, realm.username, realm.ui
        self.fence()

    def _request(self, method, path, body=None, *, public=False, absent=False):
        decisions._remaining()
        realm = self.realm
        if method != "GET":
            _require(self.command and (method, path) in (("POST", USER + "/logout"), ("DELETE", USER)))
            realm.mutations.append((method, path))
        _require((method, path) not in realm.failures)
        if method == "GET":
            if absent and path == USER and path not in realm.records:
                return None
            return copy.deepcopy(realm.records[path])
        realm._mutate(method, path, None)
        if (method, path) in realm.after:
            realm.after[method, path]()


class Facilities:
    """Separate simulated host and observer. Inspect never calls a command."""
    def __init__(self, base, first, second):
        self.realms = (first, second)
        self.custody = base / "custody"
        self.live = {}
        self.boot = uid(918)
        self.processes = {700: self.process(700)}
        self.commands = []
        self.after = {}
        self.before = {}
        self.descriptors = {}
        self.server_pid = os.getpid()
        self.fences = set()
        self.gate = Lock()
        self.revocations = []
        self.enabled = True
        self.captured = {}
        self.probes = set()

    def process(self, pid):
        return {"pid": pid, "boot": self.boot, "start": pid + 100}

    def systemd(self):
        _require(self.enabled)

    def allocate(self, resource, kind):
        with recovery.allocation(resource, kind) as label:
            self.create(label)

    def create(self, label):
        with self.gate:
            nonce = label["allocation"]
            _require(nonce not in self.fences and nonce not in self.live)
            recovery.authorize_allocation(label)
            self._create(copy.deepcopy(label))

    def _create(self, label):
        index = 1 if label["resource"]["EnrollmentId"] == uid(501) else 2
        kind = label["kind"]
        identity = {"scope": uid(5 + index), "realm": uid(510 + index),
                    "client": uid(530 + index), "container": _digest(str(index).encode())}.get(kind, uid(800 + len(self.live)))
        if kind in recovery._PROCESSES:
            pid = 701 + len(self.live)
            identity = self.processes[pid] = self.process(pid)
        if kind in recovery._SECRETS:
            realm = self.realms[index - 1]
            if kind == "admin":
                realm.authorize()
            elif kind == "handoff":
                realm.publish()
            else:
                write(realm.boot / f"interactive-{index}", realm.password.encode())
            identity = recovery._secret(index - 1, kind)
            self.descriptors[label["allocation"]] = os.open(
                realm.boot / recovery._secret_names(index - 1)[kind], os.O_PATH | os.O_NOFOLLOW)
        if kind == "custody":
            self.custody.mkdir(mode=0o700)
            identity = recovery._file_id(self.custody.stat()) | {"uid": os.geteuid()}
        self.live[label["allocation"]] = {"label": label, "identity": identity, "state": "owned"}
        self.captured[index, kind] = self.live[label["allocation"]]

    def stop(self, identity):
        _require(self.processes[identity["pid"]] == identity)
        item, = [v for v in self.live.values() if v["identity"] == identity]
        kind = item["label"]["kind"]
        self.commands.append(kind)
        if kind in self.before:
            self.before[kind]()
        del self.processes[identity["pid"]]
        item["state"] = "removed"

    def _anonymous(self, label, identity):
        # Independently pin the unlinked inode in the registered server. Never
        # discover ownership from a name in the custody directory.
        _require(self.processes[label["server"]["pid"]] == label["server"])
        folder = f"/proc/{self.server_pid}/fd"
        for name in os.listdir(folder):
            try:
                fd = os.open(f"{folder}/{name}", os.O_PATH)
            except FileNotFoundError:
                continue
            info = os.fstat(fd)
            if (recovery._file_id(info) == identity and stat.S_ISREG(info.st_mode)
                    and info.st_uid == os.geteuid() and info.st_nlink == 0 and info.st_size == 0
                    and stat.S_IMODE(info.st_mode) == 0o600):
                self.descriptors[label["allocation"]] = fd
                return
            os.close(fd)
        raise ValueError("registry-unavailable")

    def _enrollment(self, action, label, identity):
        realm, = [r for r in self.realms if asdict(r.resource) == label["resource"]]
        with decisions._directory(enrollment._STATE, os.geteuid()) as directory:
            entry = enrollment._record(directory, f"{realm.number}.intent")
        _require(identity["intent"] == _digest(_canonical(entry)) and identity["subject"] == _digest(SUBJECT.encode())
                 and identity["realm"] == realm.resource.RealmInstance and identity["client"] == realm.client
                 and identity["principal"] == realm.handoff["principal"]
                 and identity["key"] == _digest(entry["key"].encode())
                 and label["allocation"] == self.captured[realm.number, "realm"]["label"]["allocation"])
        command = action == "revoke"
        self.revocations.append((realm.number, action))
        scoped = _CleanupRealm(realm, entry, command)
        actual = scoped.find()
        if actual is not None:
            _require(identity["importAttempted"])
            scoped._owned(actual)
        elif identity["importAttempted"] and ("POST", "/partialImport") in realm.mutations:
            # Deletion can have succeeded without a reply. The observer still
            # needs the original operator CREATE event to attribute it.
            scoped._owned({"createdTimestamp": entry["since"] * 1000})
        if command:
            scoped.remove()
            return
        _require(action == "inspect-enrollment")
        state = "owned"
        if actual is None:
            scoped.confirm_absence()
            state = "absent"
            try:
                scoped.confirm_sessions_revoked()
                state = "revoked"
            except Exception:
                pass
        return {"label": label, "identity": identity, "state": state}

    def close(self):
        for fd in self.descriptors.values():
            os.close(fd)

    def call(self, binding, action, label, identity=None):
        if action.startswith("probe-"):
            self.probes.add(action)
            return {"identity": binding["observerRef" if action == "probe-observer" else "recoveryAuthorityRef"],
                    "state": "ready"}
        kind = label["kind"]
        nonce = label["allocation"]
        if action in ("inspect-fence", "fence"):
            _require(identity == nonce)
            if action == "fence":
                if action in self.before:
                    self.before[action]()
                with self.gate:
                    self.fences.add(nonce)
                return
            return {"label": label, "identity": nonce, "state": "fenced" if nonce in self.fences else "open"}
        if kind == "enrollment":
            return self._enrollment(action, label, identity)
        item = self.live.get(nonce, {"label": label, "identity": None, "state": "unused"})
        if action == "inspect":
            if kind == "access" and nonce not in self.descriptors and identity is not None:
                self._anonymous(label, identity)
            if kind == "access" and nonce in self.descriptors:
                info = os.fstat(self.descriptors[nonce])
                if info.st_nlink:
                    self.live[nonce] = {"label": label, "identity": recovery._file_id(info), "state": "owned"}
                    state = "owned"
                else:
                    state = "removed" if nonce in self.live or label["server"]["pid"] not in self.processes else "anonymous"
                return {"label": label, "identity": recovery._file_id(info), "state": state}
            if kind in recovery._SECRETS and nonce in self.descriptors:
                info = os.fstat(self.descriptors[nonce])
                _require(recovery._file_id(info) == item["identity"]["file"])
                if not info.st_nlink:
                    return copy.deepcopy(item) | {"state": "removed"}
            return copy.deepcopy(item)
        _require(item["identity"] == identity and item["label"] == label and action in ("retire", "deactivate"))
        self.commands.append(kind)
        if kind in self.before:
            self.before[kind]()
        if kind in recovery._SECRETS:
            index = 0 if label["resource"] == asdict(self.realms[0].resource) else 1
            _require(recovery._secret(index, kind) == identity)
            (self.realms[index].boot / recovery._secret_names(index)[kind]).unlink()
        if kind == "custody":
            self.custody.rmdir()
        item["state"] = "inactive" if action == "deactivate" else "removed"
        if kind in self.after:
            self.after[kind]()
