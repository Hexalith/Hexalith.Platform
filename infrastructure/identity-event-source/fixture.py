"""Disposable Keycloak component. Only run with run-with-temp."""

import argparse
import html
import json
import os
import re
import secrets
import shutil
import signal
import stat
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from zipfile import ZipFile, ZipInfo

import reader
import replay

ROOT = Path(__file__).resolve().parent
KC = "quay.io/keycloak/keycloak@sha256:0aae0de7fca85525f727d3354df17896092de8bb26ae4c12d89c77e5df8cbce4"
PG = "docker.io/library/postgres@sha256:86d2fe3ed4d43250d2865b551fca46478361c4cd7e359939ad6e8663be274f3a"
BASE = ROOT.parent / "identity-event-exporter/evidence/staging-intended.json"
FILTER = ["LOGIN", "LOGIN_ERROR", "LOGOUT"]
LIB = "/opt/keycloak/lib/lib/main/"
ASM = "org.ow2.asm.asm-9.9.1.jar"
JDBC = "org.postgresql.postgresql-42.7.11.jar"


COMPILER = "javac 21.0.13.1"
BUILD_REVISION = "f93c0d159bb63543dc2cd1ab5b9ea0f72e9c4a95"
BUILD_REPORT = "sha256:732802e417625126235340c79845109caea2b8129a38a7bab938012db69d1a18"


def sources():
    return {
        p: replay.digest((ROOT / p).read_bytes())
        for p in (
            "fixture.py",
            "reader.py",
            "schema.sql",
            "provider/Fence.java",
            "provider/Gate.java",
            "provider/Pages.java",
            "replay.py",
            "test_source.py",
            "handoff.py",
            "relay.pl",
        )
    }


class Refusal(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Refusal(reason)


def docker(*args, data=None):
    return (
        subprocess.run(
            ["docker", "--host=unix:///var/run/docker.sock", *args],
            input=data,
            start_new_session=True,
            capture_output=True,
            check=True,
            timeout=60,
        )
        .stdout.decode()
        .strip()
    )


def entry(name):
    info = ZipInfo(name)
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    return info


def provider_libraries(container, scratch):
    docker("cp", container + ":" + LIB.rstrip("/"), str(scratch / "main"))
    docker("cp", container + ":" + LIB + "../boot", str(scratch / "boot"))


def retained_build():
    """Only reuse the reviewed Java 21 build with its exact Java inputs."""
    raw = subprocess.check_output(
        ["git", "show", BUILD_REVISION + ":infrastructure/identity-event-source/evidence/report.json"],
        cwd=ROOT, timeout=15,
    )
    require(replay.digest(raw) == BUILD_REPORT, "build-report")
    inv = replay.parse(raw)["inventory"]
    require(inv["javac"] == COMPILER and inv["keycloakImage"] == KC, "build-input")
    current = sources()
    require(
        {k: v for k, v in current.items() if k.startswith("provider/")}
        == {k: v for k, v in inv["source"].items() if k.startswith("provider/")},
        "provider-source",
    )
    return inv["provider"]


def install_retained(container, scratch):
    pins = retained_build()
    files = ("provider.jar", "gate.jar", "reader/Pages.class")
    (scratch / "reader").mkdir()
    for name, path in zip(("agent", "gate", "reader"), files, strict=True):
        raw = (ROOT / "evidence" / Path(path).name).read_bytes()
        require(replay.digest(raw) == pins[name], "provider-artifact")
        (scratch / path).write_bytes(raw)
    provider_libraries(container, scratch)
    docker("cp", str(scratch / "gate.jar"), container + ":/opt/keycloak/providers/gate.jar")
    docker("cp", str(scratch / "provider.jar"), container + ":/opt/keycloak/fence.jar")
    return [pins[k].removeprefix("sha256:") for k in ("agent", "gate", "reader")]


def build(container, scratch):
    require(
        subprocess.check_output(["javac", "-version"], text=True).strip() == COMPILER,
        "compiler",
    )
    provider_libraries(container, scratch)
    subprocess.run(
        [
            "javac",
            "-g:none",
            "--release",
            "21",
            "-cp",
            str(scratch / "main/*"),
            "-d",
            scratch,
            ROOT / "provider/Fence.java",
            ROOT / "provider/Gate.java",
            ROOT / "provider/Pages.java",
        ],
        check=True,
        timeout=60,
    )
    gate = scratch / "gate.jar"
    with ZipFile(gate, "x") as jar:
        for file in sorted((scratch / "fixture").glob("*.class")):
            jar.writestr(entry("fixture/" + file.name), file.read_bytes())
    docker("cp", str(gate), container + ":/opt/keycloak/providers/gate.jar")
    manifest = (
        "Manifest-Version: 1.0\r\nPremain-Class: hx.Fence\r\n"
        f"Class-Path: file:{LIB}{ASM}\r\n  file:{LIB}{JDBC}\r\n\r\n"
    )
    artifact = scratch / "provider.jar"
    with ZipFile(artifact, "x") as jar:
        jar.writestr(entry("META-INF/MANIFEST.MF"), manifest)
        for file in sorted((scratch / "hx").glob("*.class")):
            jar.writestr(entry("hx/" + file.name), file.read_bytes())
    docker("cp", str(artifact), container + ":/opt/keycloak/fence.jar")
    return [
        sha256(f.read_bytes()).hexdigest()
        for f in (artifact, gate, scratch / "reader/Pages.class")
    ]


def configuration(realm, writer, password):
    settings = {
        "eventsEnabled": True,
        "adminEventsEnabled": True,
        "adminEventsDetailsEnabled": True,
        "eventsListeners": [],
    }
    require(
        replay.canonical(replay.load(BASE)["realmEventSettings"]) == replay.canonical(settings),
        "target-override",
    )
    return {
        "id": realm,
        "realm": realm,
        "enabled": True,
        "sslRequired": "none",
        **settings,
        "enabledEventTypes": FILTER,
        "eventsExpiration": 0,
        "groups": [{"name": "ordinary"}],
        "scopeMappings": [{"client": "writer", "roles": []}],
        "clientScopeMappings": {
            "realm-management": [{"client": "writer", "roles": ["manage-users"]}]
        },
        "clients": [
            {
                "clientId": "browser",
                "publicClient": True,
                "fullScopeAllowed": False,
                "redirectUris": ["http://127.0.0.1/callback"],
                "standardFlowEnabled": True,
                "directAccessGrantsEnabled": False,
            },
            {
                "clientId": "writer",
                "secret": writer,
                "fullScopeAllowed": False,
                "serviceAccountsEnabled": True,
                "standardFlowEnabled": False,
                "directAccessGrantsEnabled": False,
            },
        ],
        "users": [
            {
                "username": "subject",
                "enabled": True,
                "email": "example@example.invalid",
                "firstName": "Test",
                "lastName": "Subject",
                "groups": ["/ordinary"],
                "credentials": [{"type": "password", "value": password}],
            },
            {
                "username": "service-account-writer",
                "serviceAccountClientId": "writer",
                "enabled": True,
                "clientRoles": {"realm-management": ["manage-users"]},
            },
        ],
    }


def wait_for(check, seconds=150, retry=()):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if check():
                return
        except retry:
            pass
        time.sleep(0.15)
    raise RuntimeError("deadline")


def port(container, number):
    value = docker("port", container, str(number))
    require(re.fullmatch(r"127\.0\.0\.1:[0-9]+", value), "foreign-port")
    number = int(value.split(":")[1])
    require(0 < number <= 65535, "foreign-port")
    return number


def client():
    import requests

    http = requests.Session()
    http.trust_env = False
    return http


def remove_owned(label):
    """Recover IDs even if a create reply was lost. Defer signals through verification."""
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM, signal.SIGINT})
    try:
        failed = False
        for resource, flags, removal in (
            ("container", ["--all"], ["rm", "-fv"]),
            ("network", [], ["network", "rm"]),
        ):
            query = [
                resource,
                "ls",
                *flags,
                "--quiet",
                "--no-trunc",
                "--filter",
                "label=" + label,
            ]
            try:
                ids = docker(*query).splitlines()
                if ids:
                    docker(*removal, *ids)
                failed |= bool(docker(*query))
            except (subprocess.SubprocessError, OSError):
                failed = True
        require(not failed, "cleanup-residue")
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


def workspace():
    scratch = Path(os.environ.get("TMPDIR", ""))
    require(
        scratch.is_absolute()
        and scratch.name.startswith("hexalith-job.")
        and scratch.resolve() == scratch
        and scratch.is_dir(),
        "private-scratch-required",
    )
    meta = scratch.lstat()
    require(
        stat.S_ISDIR(meta.st_mode)
        and meta.st_uid == os.getuid()
        and meta.st_mode & 0o077 == 0,
        "private-scratch-required",
    )
    require(
        not any(
            k.startswith(("KC_", "KEYCLOAK_", "PG", "DOCKER", "JAVA", "_JAVA", "JDK_"))
            or k in ("DATABASE_URL", "CLASSPATH")
            for k in os.environ
        ),
        "target-override",
    )
    return scratch


@contextmanager
def components(build_only=False, reuse_build=False):
    root = workspace()
    realm = "hx419-offline-" + secrets.token_hex(10)
    dbpass, observer, writer, password = [secrets.token_hex(24) for _ in range(4)]
    config = configuration(realm, writer, password)
    with ExitStack() as cleanup:
        scratch = Path(cleanup.enter_context(tempfile.TemporaryDirectory(dir=root)))
        label = "hexalith.identity-source.owner=" + secrets.token_hex(16)
        cleanup.callback(remove_owned, label)
        if build_only:
            kc = docker(
                "create", "--pull=never", "--network", "none", "--label", label, KC
            )
            build(kc, scratch)
            yield scratch
            return
        network = docker("network", "create", "--internal", "--label", label, realm)

        def create(image, name, env, *args):
            cid = docker(
                "create",
                "--pull=never",
                "--label",
                label,
                "--network",
                network,
                "--network-alias",
                name,
                "--env-file",
                "/dev/stdin",
                image,
                *args,
                data="".join(f"{key}={value}\n" for key, value in env.items()).encode(),
            )
            require(
                docker("inspect", "-f", "{{.Image}}", cid)
                == docker("image", "inspect", "-f", "{{.Id}}", image),
                "image",
            )
            return cid

        pg = create(PG, "db", {"POSTGRES_PASSWORD": dbpass})
        kc = create(
            KC,
            "kc",
            {
                "KC_DB": "postgres",
                "KC_DB_URL": "jdbc:postgresql://db:5432/kc?socketTimeout=40&connectTimeout=3",
                "KC_DB_USERNAME": "kc",
                "KC_DB_PASSWORD": dbpass,
                "JAVA_OPTS_APPEND": "-javaagent:/opt/keycloak/fence.jar",
            },
            "start-dev",
            "--import-realm",
        )
        # Docker does not publish ports on internal networks. Only this
        # credential-free, fixed-destination relay has a host-facing bridge.
        bridge = docker("network", "create", "--label", label, realm + "-ports")
        relay = docker(
            "create",
            "--pull=never",
            "--label",
            label,
            "--network",
            bridge,
            "-p",
            "127.0.0.1::5432",
            "-p",
            "127.0.0.1::8080",
            "--user",
            "65534",
            "--cap-drop=ALL",
            "--dns=127.0.0.1",
            "--read-only",
            "--entrypoint",
            "perl",
            PG,
            "-e",
            (ROOT / "relay.pl").read_text(),
        )
        docker("network", "connect", network, relay)
        docker("start", pg, relay)
        import psycopg
        import requests

        artifact = install_retained(kc, scratch) if reuse_build else build(kc, scratch)
        file = scratch / "data/import" / (realm + "-realm.json")
        file.parent.mkdir(parents=True)
        file.write_text(json.dumps(config))
        docker("cp", str(scratch / "data"), kc + ":/opt/keycloak/")
        file.unlink()
        pgport = port(relay, 5432)

        def connect(user="kc"):
            return psycopg.connect(
                host="127.0.0.1",
                hostaddr="127.0.0.1",
                port=pgport,
                user=user,
                connect_timeout=3,
                dbname="postgres" if user == "postgres" else "kc",
                password=observer if user == "witness" else dbpass,
                autocommit=True,
            )

        def ready():
            with connect("postgres") as db:
                return db.execute("select 1").fetchone() == (1,)

        print("starting database", flush=True)
        wait_for(ready, 60, (psycopg.OperationalError,))
        with connect("postgres") as db:
            db.execute(f"create role kc login password '{dbpass}'")
            db.execute(f"create role witness login password '{observer}'")
            db.execute("alter role witness set default_transaction_read_only=true")
            db.execute("create database kc owner kc")
        print("starting server", flush=True)
        docker("start", kc)
        host = f"http://127.0.0.1:{port(relay, 8080)}"
        issuer = host + "/realms/" + realm
        http = cleanup.enter_context(client())
        wait_for(
            lambda: (
                http.get(issuer, timeout=2, allow_redirects=False).status_code == 200
            ),
            retry=(requests.RequestException,),
        )

        def refresh():
            result = http.post(
                issuer + "/protocol/openid-connect/token",
                data={
                    "grant_type": "client_credentials",
                    "client_id": "writer",
                    "client_secret": writer,
                },
                timeout=10,
                allow_redirects=False,
            )
            require(result.status_code == 200, "writer")
            token = result.json()
            http.headers["Authorization"] = "Bearer " + token["access_token"]
            http.refresh_at = time.monotonic() + token["expires_in"] - 15

        http.refresh = refresh
        refresh()
        with connect() as db:
            db.execute((ROOT / "schema.sql").read_text())
            db.execute(
                "insert into hx_fence(realm,epoch) values(%s,%s)",
                (realm, secrets.token_hex(12)),
            )

            def open_reader():
                return reader.jpa(scratch, pgport, realm, observer)

            yield db, connect, realm, host, http, password, kc, artifact, open_reader


class Driver:
    def __init__(self, db, connect, realm, host, writer, password, stack, pages):
        self.open_reader = pages
        self.readers = stack.enter_context(ExitStack())
        self.reopen()
        self.db = db
        self.connect = connect
        self.realm = realm
        self.writer = writer
        self.password = password
        self.pool = stack.enter_context(ThreadPoolExecutor(2))
        self.browser = stack.enter_context(client())
        self.oidc = host + "/realms/" + realm + "/protocol/openid-connect/"
        self.subject, self.group = db.execute(
            """
            select u.id,g.id from user_entity u join keycloak_group g on g.realm_id=u.realm_id
            where u.realm_id=%s and username='subject' and g.name='ordinary'
            """,
            (realm,),
        ).fetchone()
        self.actor, self.client_id = db.execute(
            "select u.id,c.id from user_entity u join client c on c.id=u.service_account_client_link where c.realm_id=%s and c.client_id='writer'",
            (realm,),
        ).fetchone()
        self.resource = f"users/{self.subject}/groups/{self.group}"
        self.member = host + "/admin/realms/" + realm + "/" + self.resource
        db.execute(
            "insert into hx_scope values(%s,%s,%s)",
            (self.member[len(host) :], self.subject, self.group),
        )
        self.witnessed = None
        self.effects = {}
        self.entries = []

    def reopen(self):
        self.readers.close()
        self.pages = self.readers.enter_context(self.open_reader())

    def observe(self, path):
        with self.connect("witness") as db:
            return self.observation(db, path)

    def observation(self, db, path):
        member, sessions, tx = reader.witness(db, self.subject, self.group, self.realm)
        require(len(sessions) <= 1, "overlap")
        return {
            "tx": tx,
            "state": member
            if path in ("removal", "witnessed-re-add")
            else (sha256(sessions[0].encode()).hexdigest() if sessions else None),
        }

    def submit(self, op, path, method, url, **kwargs):
        target = urlsplit(url)
        origin = urlsplit(self.oidc)
        base = origin.path.split("protocol/")[0]
        paths = {
            "login": ("GET", origin.path + "auth"),
            "logout": ("GET", origin.path + "logout"),
            "login-post": ("POST", base + "login-actions/authenticate"),
            "logout-post": ("POST", origin.path + "logout/logout-confirm"),
            "removal": ("DELETE", urlsplit(self.member).path),
            "witnessed-re-add": ("PUT", urlsplit(self.member).path),
        }
        require(
            (target.scheme, target.netloc) == (origin.scheme, origin.netloc)
            and not target.fragment
            and paths.get(path) == (method, target.path)
            and (path not in replay.PRODUCERS[:2] or url == self.member),
            "foreign-target",
        )
        if path == "witnessed-re-add":
            require(self.witnessed, "absence-required")
        require(
            op in replay.CASES
            and replay.MAP[replay.CASES[op]][0] == path.removesuffix("-post"),
            "undeclared-operation",
        )
        for cookie in self.browser.cookies:
            require(cookie.domain == origin.hostname, "foreign-cookie")
            cookie.secure = False
        session = self.writer if url == self.member else self.browser
        if session is self.writer and time.monotonic() >= self.writer.refresh_at:
            self.writer.refresh()
        before = self.observe(path)
        ticket = secrets.token_hex(24)
        self.db.execute(
            "insert into hx_request(ticket,op,path) values(%s,%s,%s)",
            (ticket, op, path),
        )

        def request():
            try:
                return session.request(
                    method,
                    url,
                    headers={"X-Fixture-Ticket": ticket},
                    timeout=45,
                    allow_redirects=False,
                    **kwargs,
                )
            finally:
                self.db.execute(
                    "update hx_request set finished=true where ticket=%s", (ticket,)
                )

        task = self.pool.submit(request)
        try:
            with self.connect("witness") as observer:

                def enrolled():
                    with observer.transaction():
                        observer.execute(
                            "set transaction isolation level repeatable read read only"
                        )
                        row = observer.execute(
                            """
                            select generation,started,entered from hx_op join hx_request using(op)
                            where op=%s and hx_request.path=%s""",
                            (op, path),
                        ).fetchone()
                        if row and row[-1]:
                            self.entries.append(
                                {
                                    "op": op,
                                    "path": path,
                                    "generation": row[0],
                                    "started": row[1],
                                    "entered": row[2],
                                    "before": before,
                                    "paused": self.observation(observer, path),
                                }
                            )
                            return True
                    if task.done():
                        task.result()
                        raise RuntimeError("no-registration")

                wait_for(enrolled, 20)
                require(
                    before["state"] == self.entries[-1]["paused"]["state"],
                    "early-mutation",
                )
        finally:
            self.db.execute(
                "update hx_request set released=true where ticket=%s", (ticket,)
            )
        return task

    def finish(self, op, path, task, *, delayed=False):
        status = task.result().status_code
        if delayed:
            require(status == 204, "split-status")
            self.effects[op]["status"] = status
        else:
            self.effects[op] = {"status": status, "after": self.observe(path)}
        if path == "witnessed-re-add":
            self.effects[op]["reverses"] = self.witnessed
            self.witnessed = None
        if (
            path == "removal"
            and status == 204
            and next(e for e in self.entries if e["op"] == op and e["path"] == path)[
                "paused"
            ]["state"]
            is True
            and self.effects[op]["after"]["state"] is False
        ):
            self.witnessed = op

    def membership(self, op, path="removal"):
        self.finish(
            op,
            path,
            self.submit(
                op, path, "DELETE" if path == "removal" else "PUT", self.member
            ),
        )

    def flow(self, op, path, error=False):
        if path == "login":
            self.browser.cookies.clear()
        params = {"client_id": "browser"}
        if path == "login":
            params.update(
                response_type="code",
                scope="openid",
                redirect_uri="http://127.0.0.1/callback",
            )
        page = self.submit(
            op,
            path,
            "GET",
            self.oidc + ("auth" if path == "login" else "logout"),
            params=params,
        ).result()
        require(page.status_code == 200, "form")
        form = re.search(r'<form[^>]*action="([^"]+)"', page.text)
        require(form, "form-action")
        action = html.unescape(form[1])
        action = urljoin(self.oidc, action)
        if path == "login":
            fields = {
                "credentialId": "",
                "username": "subject",
                "password": "invalid" if error else self.password,
            }
        else:
            code = re.search(r'name="session_code" value="([^"]+)"', page.text)
            require(code, "form-code")
            fields = {
                "session_code": code[1],
                "confirmLogout": "Logout",
            }
        self.finish(
            op, path, self.submit(op, path + "-post", "POST", action, data=fields)
        )


class Trial:
    def __init__(self, driver):
        self.d = driver
        self.db = driver.db
        self.aliases = reader.Aliases()
        self.cuts = []
        self.seals = []
        self.scope = {
            "realm": driver.realm,
            "epoch": self.db.execute("select epoch from hx_fence").fetchone()[0],
            "baseline": 1,
        }

    def cut(self, label, rotate=True, deadline=None, **between):
        if rotate:
            self.db.execute(
                "update hx_fence set generation=generation+1 where realm=%s",
                (self.d.realm,),
            )
        item = {
            "label": label,
            "entries": deepcopy(self.d.entries),
            "effects": deepcopy(self.d.effects),
        }
        item.update(reader.snapshot(self.d, self.aliases, between))
        if deadline is not None:
            item["deadlineMs"] = deadline
        decision = replay.decide(self.scope, item, self.seals)
        if decision["seal"]:
            seal = [item["horizon"], decision["seal"]]
            self.db.execute("insert into hx_seal values (%s,%s)", seal)
            self.seals.append(seal)
        item["decision"] = decision
        self.cuts.append(item)
        print(label, decision["status"], decision["frontier"], flush=True)

    def exercise(self):
        d = self.d
        before = d.observe("removal")
        self.cut("baseline")
        self.baseline_membership = [before, d.observe("removal")]
        self.db.execute(
            "insert into hx_fault values('remove','pause'),('abort','abort')"
        )
        self.db.execute("select pg_advisory_lock(431)")
        try:
            task = d.submit("remove", "removal", "DELETE", d.member)
            wait_for(
                lambda: (
                    self.db.execute("""
                select count(*) from pg_locks where locktype='advisory'
                  and objid=431 and classid=0 and objsubid=1 and not granted
                  and database=(select oid from pg_database where datname=current_database())""").fetchone()[
                        0
                    ]
                    == 1
                ),
                15,
            )
            deadline_ms = 10
            try:
                task.result(timeout=deadline_ms / 1000)
            except TimeoutError:
                require(not task.done(), "unexpected-completion")
                self.cut("timeout", deadline=deadline_ms)
            else:
                raise RuntimeError("missed-timeout")
            try:
                d.membership("premature", "witnessed-re-add")
            except ValueError as exc:
                require(str(exc) == "absence-required", "wrong-refusal")
                self.premature = str(exc)
            else:
                raise RuntimeError("unwitnessed-reversal")
            d.effects["remove"] = {"after": d.observe("removal"), "status": None}
            require(
                d.effects["remove"]["after"]["state"] is False, "effect-before-write"
            )
            d.flow("login", "login")
            self.cut("held")
        finally:
            self.db.execute("select pg_advisory_unlock(431)")
        d.finish("remove", "removal", task, delayed=True)
        self.db.execute("delete from hx_fault where op='remove'")
        d.reopen()
        self.cut("released", False)
        d.membership("no-change")
        d.membership("readd", "witnessed-re-add")
        d.membership("abort")
        self.cut("admin-only")
        d.membership("tie-a")
        d.membership("tie-b", "witnessed-re-add")
        d.membership("tie-c")
        d.flow("logout", "logout")
        d.flow("error", "login", True)
        d.flow("again", "login")
        # Assign synthetic ties only to the six unsealed rows, after the last
        # operation starts. Sealed timestamps are never moved by this step.
        timestamp = self.db.execute(
            "select floor(extract(epoch from clock_timestamp())*1000)::bigint"
        ).fetchone()[0]
        for stream, table, stamp in (
            ("admin", "admin_event_entity", "admin_event_time"),
            ("user", "event_entity", "event_time"),
        ):
            result = self.db.execute(
                f"""update {table} e set {stamp}=%s from hx_join j
                join hx_op o using(op) where j.realm=e.realm_id and j.native=e.id
                and j.stream=%s and o.generation=5 and o.started<=%s""",
                (timestamp, stream, timestamp),
            )
            require(result.rowcount == 3, "tie-clock")
        self.cut(
            "paged",
            admin=lambda: d.membership("later-admin", "witnessed-re-add"),
            user=lambda: d.flow("later-user", "logout"),
        )
        self.cut("deferred")
        self.cut("quiet")
        d.membership("contradiction")
        # Keep raw rows private to this connection. Restore the exact retained
        # image between faults, including its original insert transaction.
        self.db.execute("""create temp table saved_admin as
            select * from admin_event_entity where id in
            (select native from hx_join where stream='admin' and op in ('contradiction','remove'))""")
        self.db.execute("""delete from admin_event_entity where id in
            (select native from hx_join where stream='admin' and op='contradiction')""")
        self.cut("missing")
        self.db.execute("""insert into admin_event_entity select * from saved_admin
            where id in (select native from hx_join where stream='admin' and op='contradiction')""")
        self.db.execute(
            """insert into event_entity(id,realm_id,event_time,type)
                           values('unknown',%s,1,'LOGIN')""",
            (d.realm,),
        )
        self.cut("bypass", False)
        self.db.execute(
            "delete from event_entity where id='unknown' and realm_id=%s", (d.realm,)
        )
        self.db.execute("""update admin_event_entity set admin_event_time=admin_event_time+1
                           where id in (select native from hx_join where stream='admin' and op='remove')""")
        self.cut("changed", False)
        self.db.execute(
            "delete from admin_event_entity where id in (select native from hx_join where stream='admin' and op='remove')"
        )
        self.cut("retention", False)
        self.db.execute("""insert into admin_event_entity select * from saved_admin
            where id in (select native from hx_join where stream='admin' and op='remove')""")
        self.db.execute("update hx_fence set epoch='reset' where realm=%s", (d.realm,))
        self.cut("reset", False)


def inventory(d, kc, artifact, reuse_build):
    baseline = json.loads(BASE.read_bytes())
    db = d.db
    user, admin, details, expiration, listeners, types = db.execute(
        """
        select events_enabled,admin_events_enabled,admin_events_details_enabled,events_expiration,
          array(select value from realm_events_listeners where realm_id=r.id),
          array(select value from realm_enabled_event_types where realm_id=r.id order by value)
        from realm r where id=%s""",
        (d.realm,),
    ).fetchone()
    effective = {
        "eventsEnabled": user,
        "adminEventsEnabled": admin,
        "adminEventsDetailsEnabled": details,
        "eventsListeners": listeners,
    }
    require(
        effective == baseline["realmEventSettings"]
        and expiration == 0
        and types == FILTER,
        "configuration",
    )
    metadata = db.execute(
        "select current_setting('server_version_num'),current_setting('fsync'),current_setting('synchronous_commit')"
    ).fetchone()
    require(
        metadata == ("150015", "on", "on") and PG == baseline["postgresImage"],
        "postgres",
    )
    with d.connect("witness") as conn:
        readonly = conn.execute("""
            select current_setting('transaction_read_only')='on'
              and count(*)=9 and current_user='witness'
              and not exists(select from pg_roles where rolname=current_user and
                 (rolsuper or rolcreaterole or rolcreatedb or rolreplication or rolbypassrls))
              and not exists(select from pg_auth_members where member=current_user::regrole)
              and not exists(select from pg_class where relnamespace='public'::regnamespace
                and relkind='r' and has_any_column_privilege(oid,'insert,update,references'))
              and not has_table_privilege('hx_request','insert,update,delete,truncate')
              and not has_column_privilege('hx_request','ticket','select')
              and has_column_privilege('hx_request','request_tx','select')
              and has_sequence_privilege('hx_rollback','select')
              and not has_sequence_privilege('hx_rollback','usage,update')
              and bool_and(has_table_privilege(oid,'select')
                  and not has_table_privilege(oid,'insert,update,delete,truncate'))
            from pg_class where relnamespace='public'::regnamespace and relname in ('offline_user_session','user_group_membership',
                 'admin_event_entity','event_entity','hx_op','hx_change','hx_join','hx_fence','hx_seal')""").fetchone()[
            0
        ]
        require(readonly, "witness-privileges")
    writer_roles = db.execute(
        """
        with recursive effective(id) as (
          select role_id::text from user_role_mapping where user_id=%s
          union select c.child_role::text from composite_role c join effective e on c.composite=e.id)
        select r.id,c.id,c.client_id,r.name from effective e join keycloak_role r on r.id=e.id
          join client c on c.id=r.client where c.client_id='realm-management' or c.client_id='realm-admin' """,
        (d.actor,),
    ).fetchall()
    require(
        len(writer_roles) == 1
        and writer_roles[0][2:] == ("realm-management", "manage-users")
        and not db.execute(
            "select 1 from user_group_membership where user_id=%s", (d.actor,)
        ).fetchone(),
        "writer-role",
    )
    grants = db.execute(
        """select r.id,c.id,c.client_id,r.name from scope_mapping m join keycloak_role r on m.role_id=r.id
        join client c on c.id=r.client join client w on w.id=m.client_id
        where w.id=%s and not w.full_scope_allowed and c.realm_id=w.realm_id
        and c.client_id='realm-management'""",
        (d.client_id,),
    ).fetchall()
    require(grants == writer_roles, "writer-scope")
    # Use an otherwise-valid ticket to isolate each denial predicate.
    probe = secrets.token_hex(24)
    db.execute(
        "insert into hx_request(ticket,op,path) values(%s,'probe','removal')", (probe,)
    )
    for reason, method, target in (
        ("route", "DELETE", d.member + "/other"),
        ("verb", "PUT", d.member),
        ("reuse", "DELETE", d.member),
    ):
        if reason == "reuse":
            db.execute(
                "update hx_request set entered=txid_current(),released=true where ticket=%s",
                (probe,),
            )
        response = d.writer.request(
            method,
            target,
            headers={"X-Fixture-Ticket": probe},
            timeout=10,
            allow_redirects=False,
        )
        require(response.status_code == 403, "gate-denial")
    db.execute("delete from hx_request where ticket=%s", (probe,))
    denial = d.writer.get(
        d.member.split("/users/")[0] + "/users", timeout=10, allow_redirects=False
    )
    require(denial.status_code == 403, "scope")
    logs = docker("logs", kc)
    require(
        "Keycloak 26.6.4" in logs
        and "HX-LOADED " + artifact[0] in logs
        and "HX-GATE " + artifact[1] in logs,
        "loaded-provider",
    )
    declaration = (
        "src/Hexalith.Platform.Composition/Declarations/realm-contract.v1.json"
    )
    contract = subprocess.check_output(
        ["git", "show", baseline["candidate"]["baselineRevision"] + ":" + declaration],
        cwd=ROOT.parents[1],
    )
    require(
        sha256(contract).hexdigest() == baseline["realmContract"]["declarationSha256"]
        and json.loads(contract)["events"]
        == json.loads((ROOT.parents[1] / declaration).read_bytes())["events"],
        "declaration",
    )
    return {
        "instance": d.realm + "-server",
        "issuer": "loopback/realms/" + d.realm,
        "realm": d.realm,
        "replicas": 1,
        "keycloakImage": KC,
        "version": "26.6.4",
        "postgresImage": PG,
        "postgres": list(metadata),
        "historical2674": baseline["keycloakImage"],
        "comparator": replay.digest(BASE.read_bytes()),
        "provider": {
            "agent": "sha256:" + artifact[0],
            "gate": "sha256:" + artifact[1],
            "reader": "sha256:" + artifact[2],
        },
        "javac": COMPILER,
        "retainedBuildReport": BUILD_REPORT if reuse_build else None,
        "readerRuntime": subprocess.check_output(
            ["java", "--version"], text=True, timeout=10
        ).splitlines()[0],
        "config": replay.canonical(configuration(d.realm, "<private>", "<private>")),
        "writerRoles": ["manage-users"],
        "writerListDenied": denial.status_code,
        "writerGateDenied": ["route", "verb", "reuse"],
        "witnessReadOnly": readonly,
        "subject": "subject",
        "group": "ordinary",
        "client": "browser",
        "actor": "service-account-writer",
        "eventSettings": effective,
        "userFilter": types,
        "expiration": expiration,
        "source": sources(),
    }


def hooks(kc):
    records = re.findall(
        r"^HX-HOOK ([\w/]+) ([0-9a-f]{64}) ([0-9a-f]{64})$",
        docker("logs", kc),
        re.MULTILINE,
    )
    receipts = {}
    for name, before, after in records:
        require(name not in receipts, "duplicate-hook")
        receipts[name] = {"original": "sha256:" + before, "loaded": "sha256:" + after}
    replay.validate_hooks(receipts)
    return receipts


def run(reuse_build=False):
    with (
        components(reuse_build=reuse_build) as (db, connect, realm, host, http, password, kc, artifact, pages),
        ExitStack() as stack,
    ):
        driver = Driver(db, connect, realm, host, http, password, stack, pages)
        trial = Trial(driver)
        observed = inventory(driver, kc, artifact, reuse_build)
        trial.scope["inventory"] = replay.canonical(observed)
        trial.scope["hooks"] = replay.validate_hooks(hooks(kc))
        trial.exercise()
        return {
            "schema": replay.SCHEMA,
            "scope": trial.scope,
            "inventory": observed,
            "hooks": hooks(kc),
            "outcomes": replay.MAP,
            "cases": replay.CASES,
            "cuts": trial.cuts,
            "premature": trial.premature,
            "baselineMembership": trial.baseline_membership,
        }


def publish(output, raw):
    with tempfile.NamedTemporaryFile(dir=output.parent) as tmp:
        tmp.write(raw)
        tmp.flush()
        os.link(tmp.name, output)


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--output", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--build-only", action="store_true")
    mode.add_argument("--reuse-build", action="store_true")
    args = parser.parse_args()
    output = args.output
    require(
        not os.path.lexists(output)
        and output.parent.is_dir()
        and os.access(output.parent, os.W_OK),
        "output",
    )
    if args.build_only:
        with components(True) as scratch:
            output.mkdir()
            for artifact in ("provider.jar", "gate.jar", "reader/Pages.class"):
                shutil.copyfile(scratch / artifact, output / Path(artifact).name)
        return
    packet = run(args.reuse_build)
    replay.replay(packet)
    raw = (
        json.dumps(packet, sort_keys=True, separators=(",", ":"), allow_nan=False)
        + "\n"
    ).encode()
    publish(output, raw)
    print(replay.digest(raw))


if __name__ == "__main__":

    def cancel(*_):
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        raise SystemExit(143)

    signal.signal(signal.SIGTERM, cancel)
    try:
        main()
    except Refusal as exc:
        raise SystemExit("fixture-failed " + str(exc)) from None
    except Exception as exc:  # noqa: BLE001 - conceal raw provider errors
        import traceback

        frame = traceback.extract_tb(exc.__traceback__)[-1]
        raise SystemExit(
            f"fixture-failed {type(exc).__name__} {frame.name}:{frame.lineno}"
        ) from None
