"""Disposable Keycloak component. Only run with run-with-temp."""

import argparse
import html
import json
import os
import re
import secrets
import signal
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from urllib.parse import urljoin
from zipfile import ZipFile, ZipInfo

import psycopg
import requests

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


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def docker(*args, data=None):
    return (
        subprocess.run(
            ["docker", "--host=unix:///var/run/docker.sock", *args],
            input=data,
            capture_output=True,
            check=True,
            timeout=60,
        )
        .stdout.decode()
        .strip()
    )


def build(container, scratch):
    docker("cp", container + ":" + LIB.rstrip("/"), str(scratch / "main"))
    docker("cp", container + ":" + LIB + "../boot", str(scratch / "boot"))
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
            jar.writestr(ZipInfo("fixture/" + file.name), file.read_bytes())
    docker("cp", str(gate), container + ":/opt/keycloak/providers/gate.jar")
    manifest = (
        "Manifest-Version: 1.0\r\nPremain-Class: hx.Fence\r\n"
        f"Class-Path: file:{LIB}{ASM}\r\n  file:{LIB}{JDBC}\r\n\r\n"
    )
    artifact = scratch / "provider.jar"
    with ZipFile(artifact, "x") as jar:
        jar.writestr(ZipInfo("META-INF/MANIFEST.MF"), manifest)
        for file in sorted((scratch / "hx").glob("*.class")):
            jar.writestr(ZipInfo("hx/" + file.name), file.read_bytes())
    docker("cp", str(artifact), container + ":/opt/keycloak/fence.jar")
    return [
        sha256(f.read_bytes()).hexdigest()
        for f in (artifact, gate, scratch / "reader/Pages.class")
    ]


def configuration(realm, writer, password):
    return {
        "id": realm,
        "realm": realm,
        "enabled": True,
        "sslRequired": "none",
        **json.loads(BASE.read_bytes())["realmEventSettings"],
        "enabledEventTypes": FILTER,
        "eventsExpiration": 0,
        "groups": [{"name": "ordinary"}],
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


def wait_for(check, seconds=150):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if check():
                return
        except (requests.RequestException, psycopg.OperationalError):
            pass
        time.sleep(0.15)
    raise RuntimeError("deadline")


def port(container, number):
    value = docker("port", container, str(number))
    require(re.fullmatch(r"127\.0\.0\.1:[0-9]+", value), "foreign-port")
    return int(value.split(":")[1])


def client():
    http = requests.Session()
    http.trust_env = False
    return http


def remove_owned(label):
    """Recover IDs even if a create reply was lost. Defer signals through verification."""
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM, signal.SIGINT})
    try:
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
            ids = docker(*query).splitlines()
            if ids:
                docker(*removal, *ids)
            require(not docker(*query), "cleanup-residue")
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


@contextmanager
def components():
    scratch = Path(os.environ["TMPDIR"])
    require(
        scratch.name.startswith("hexalith-job.")
        and scratch.stat().st_mode & 0o077 == 0,
        "private-scratch-required",
    )
    require(
        not any(
            k in os.environ
            for k in (
                "KC_DB_URL",
                "KC_HOSTNAME",
                "PGHOST",
                "PGHOSTADDR",
                "PGSERVICE",
                "KEYCLOAK_URL",
                "DATABASE_URL",
                "DOCKER_HOST",
                "DOCKER_CONTEXT",
                "KC_REALM",
            )
        ),
        "target-override",
    )
    realm = "hx419-offline-" + secrets.token_hex(10)
    dbpass, observer, writer, password = [secrets.token_hex(24) for _ in range(4)]
    config = configuration(realm, writer, password)
    with ExitStack() as cleanup:
        label = "hexalith.identity-source.owner=" + secrets.token_hex(16)
        cleanup.callback(remove_owned, label)
        network = docker("network", "create", "--label", label, realm)

        def create(image, name, number, env, *args):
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
                "-p",
                f"127.0.0.1::{number}",
                image,
                *args,
                data="".join(f"{key}={value}\n" for key, value in env.items()).encode(),
            )
            require(
                docker("inspect", "-f", "{{.Image}}", cid) == image.split("@")[1],
                "image",
            )
            return cid

        pg = create(PG, "db", 5432, {"POSTGRES_PASSWORD": dbpass})
        kc = create(
            KC,
            "kc",
            8080,
            {
                "KC_DB": "postgres",
                "KC_DB_URL": "jdbc:postgresql://db:5432/kc",
                "KC_DB_USERNAME": "kc",
                "KC_DB_PASSWORD": dbpass,
                "JAVA_OPTS_APPEND": "-javaagent:/opt/keycloak/fence.jar",
            },
            "start-dev",
            "--import-realm",
        )
        docker("start", pg)
        artifact = build(kc, scratch)
        file = scratch / "data/import" / (realm + "-realm.json")
        file.parent.mkdir(parents=True)
        file.write_text(json.dumps(config))
        docker("cp", str(scratch / "data"), kc + ":/opt/keycloak/")
        pgport = port(pg, 5432)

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
                db.execute(f"create role kc login password '{dbpass}'")
                db.execute(f"create role witness login password '{observer}'")
                db.execute("alter role witness set default_transaction_read_only=true")
                db.execute("create database kc owner kc")
            return True

        print("starting database", flush=True)
        wait_for(ready, 60)
        print("starting server", flush=True)
        docker("start", kc)
        host = f"http://127.0.0.1:{port(kc, 8080)}"
        issuer = host + "/realms/" + realm
        http = cleanup.enter_context(client())
        wait_for(
            lambda: (
                http.get(issuer, timeout=2, allow_redirects=False).status_code == 200
            )
        )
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
        http.headers["Authorization"] = "Bearer " + result.json()["access_token"]
        with connect() as db:
            db.execute((ROOT / "schema.sql").read_text())
            db.execute(
                "insert into hx_fence(realm,epoch) values(%s,%s)",
                (realm, secrets.token_hex(12)),
            )
            with reader.jpa(scratch, pgport, realm, observer) as pages:
                yield db, connect, realm, host, http, password, kc, artifact, pages


class Driver:
    def __init__(self, db, connect, realm, host, writer, password, stack, pages):
        self.pages = pages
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
        db.execute("insert into hx_scope values(%s)", (self.member[len(host) :],))
        self.witnessed = None
        self.effects = {}
        self.entries = []

    def observe(self, path):
        member, sessions, tx = reader.witness(self.connect, self.subject, self.group)
        require(len(sessions) <= 1, "overlap")
        return {
            "tx": tx,
            "state": member
            if path in ("removal", "witnessed-re-add")
            else (sha256(sessions[0].encode()).hexdigest() if sessions else None),
        }

    def submit(self, op, path, method, url, **kwargs):
        require(
            url == self.member or url.startswith(self.oidc.split("protocol/")[0]),
            "foreign-target",
        )
        if path == "witnessed-re-add":
            require(self.witnessed, "absence-required")
        require(
            op in replay.CASES
            and replay.MAP[replay.CASES[op]][0] == path.removesuffix("-post"),
            "undeclared-operation",
        )
        before = self.observe(path)
        ticket = secrets.token_hex(24)
        self.db.execute(
            "insert into hx_request(ticket,op,path) values(%s,%s,%s)",
            (ticket, op, path),
        )
        # Model secure cookies on the loopback origin for this private HTTP
        # test client. No redirect, proxy or external target is followed.
        for cookie in self.browser.cookies:
            cookie.secure = False
        session = self.writer if url == self.member else self.browser
        task = self.pool.submit(
            session.request,
            method,
            url,
            headers={
                "X-Fixture-Ticket": ticket,
                "X-Fixture-Mode": "split" if op == "remove" else "direct",
            },
            timeout=45,
            allow_redirects=False,
            **kwargs,
        )
        with self.connect("witness") as observer:

            def enrolled():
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
                            "paused": self.observe(path),
                        }
                    )
                    return True
                if task.done():
                    print("unexpected status", task.result().status_code)
                    raise RuntimeError("no-registration")

            wait_for(enrolled, 20)
            require(
                before["state"] == self.entries[-1]["paused"]["state"], "early-mutation"
            )
        self.db.execute(
            "update hx_request set released=true where ticket=%s", (ticket,)
        )
        return task

    def finish(self, op, path, task):
        status = task.result().status_code
        self.effects[op] = {"status": status, "after": self.observe(path)}
        if path == "witnessed-re-add":
            self.effects[op]["reverses"] = self.witnessed
            self.witnessed = None
        if (
            path == "removal"
            and status == 204
            and self.entries[-1]["paused"]["state"] is True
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
        action = html.unescape(re.search(r'<form[^>]*action="([^"]+)"', page.text)[1])
        action = urljoin(self.oidc, action)
        if path == "login":
            fields = {
                "credentialId": "",
                "username": "subject",
                "password": "invalid" if error else self.password,
            }
        else:
            fields = {
                "session_code": re.search(
                    r'name="session_code" value="([^"]+)"', page.text
                )[1],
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

    def cut(self, label, rotate=True, **between):
        if rotate:
            self.db.execute("update hx_fence set generation=generation+1")
        item = {
            "label": label,
            "entries": deepcopy(self.d.entries),
            "effects": deepcopy(self.d.effects),
        }
        item.update(reader.snapshot(self.d, self.aliases, between))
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
            "insert into hx_fault values('remove','pause',null),('abort','abort',null)"
        )
        self.db.execute("select pg_advisory_lock(431)")
        try:
            task = d.submit("remove", "removal", "DELETE", d.member)
            wait_for(
                lambda: (
                    self.db.execute("""
                select count(*) from pg_locks where locktype='advisory'
                  and objid=431 and not granted""").fetchone()[0]
                    == 1
                ),
                15,
            )
            deadline_ms = 10
            try:
                task.result(timeout=deadline_ms / 1000)
            except TimeoutError:
                require(not task.done(), "unexpected-completion")
                self.cut("timeout")
                self.cuts[-1]["deadlineMs"] = deadline_ms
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
        d.effects["remove"]["status"] = task.result().status_code
        d.witnessed = "remove"
        self.cut("released", False)
        d.membership("no-change")
        d.membership("readd", "witnessed-re-add")
        d.membership("abort")
        self.cut("admin-only")
        timestamp = self.db.execute(
            "select floor(extract(epoch from clock_timestamp())*1000)::bigint"
        ).fetchone()[0]
        for op in ("tie-a", "tie-b", "tie-c", "logout", "error", "again"):
            self.db.execute("insert into hx_fault values(%s,'tie',%s)", (op, timestamp))
        d.membership("tie-a")
        d.membership("tie-b", "witnessed-re-add")
        d.membership("tie-c")
        d.flow("logout", "logout")
        d.flow("error", "login", True)
        d.flow("again", "login")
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
            (select native from hx_join where op in ('contradiction','remove'))""")
        self.db.execute("""delete from admin_event_entity where id in
            (select native from hx_join where op='contradiction')""")
        self.cut("missing")
        self.db.execute("""insert into admin_event_entity select * from saved_admin
            where id in (select native from hx_join where op='contradiction')""")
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
                           where id in (select native from hx_join where op='remove')""")
        self.cut("changed", False)
        self.db.execute(
            "delete from admin_event_entity where id in (select native from hx_join where op='remove')"
        )
        self.cut("retention", False)
        self.db.execute("""insert into admin_event_entity select * from saved_admin
            where id in (select native from hx_join where op='remove')""")
        self.db.execute("update hx_fence set epoch='reset'")
        self.cut("reset", False)


def inventory(d, kc, artifact):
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
              and bool_and(has_table_privilege(oid,'select')
                  and not has_table_privilege(oid,'insert,update,delete,truncate'))
            from pg_class where relname in ('offline_user_session','user_group_membership',
                 'admin_event_entity','event_entity','hx_op','hx_change','hx_join','hx_fence')""").fetchone()[
            0
        ]
        require(readonly, "witness-privileges")
    writer_roles = db.execute(
        """
        select r.name from keycloak_role r join user_role_mapping m on r.id=m.role_id
          join client c on c.id=r.client where c.client_id='realm-management' and m.user_id=%s""",
        (d.actor,),
    ).fetchall()
    require(writer_roles == [("manage-users",)], "writer-role")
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
    contract = (
        ROOT.parents[1]
        / "src/Hexalith.Platform.Composition/Declarations/realm-contract.v1.json"
    )
    require(
        sha256(contract.read_bytes()).hexdigest()
        == baseline["realmContract"]["declarationSha256"],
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
        "javac": subprocess.check_output(["javac", "-version"], text=True).strip(),
        "config": replay.canonical(configuration(d.realm, "<private>", "<private>")),
        "writerRoles": ["manage-users"],
        "writerListDenied": denial.status_code,
        "witnessReadOnly": readonly,
        "subject": "subject",
        "group": "ordinary",
        "client": "browser",
        "actor": "service-account-writer",
        "eventSettings": effective,
        "userFilter": types,
        "expiration": expiration,
        "source": {
            p: replay.digest((ROOT / p).read_bytes())
            for p in (
                "fixture.py",
                "reader.py",
                "schema.sql",
                "provider/Fence.java",
                "provider/Gate.java",
                "provider/Pages.java",
                "replay.py",
            )
        },
    }


def hooks(kc):
    records = re.findall(
        r"^HX-HOOK ([\w/]+) ([0-9a-f]{64}) ([0-9a-f]{64})$",
        docker("logs", kc),
        re.MULTILINE,
    )
    require(len(set(records)) == 7, "missing-hooks")
    return {
        name: {"original": before, "loaded": after} for name, before, after in records
    }


def run():
    with (
        components() as (db, connect, realm, host, http, password, kc, artifact, pages),
        ExitStack() as stack,
    ):
        driver = Driver(db, connect, realm, host, http, password, stack, pages)
        trial = Trial(driver)
        observed = inventory(driver, kc, artifact)
        trial.scope["inventory"] = replay.canonical(observed)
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    def cancel(*_):
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        raise SystemExit(143)

    signal.signal(signal.SIGTERM, cancel)
    try:
        packet = run()
    except Exception as exc:  # noqa: BLE001 - never disclose provider errors
        # Keep HTTP, SQL and process output private even on setup failure.
        import traceback

        frame = traceback.extract_tb(exc.__traceback__)[-1]
        raise SystemExit(
            f"fixture-failed {type(exc).__name__} {frame.name}:{frame.lineno}"
        ) from None
    replay.replay(packet)
    raw = (json.dumps(packet, sort_keys=True, separators=(",", ":")) + "\n").encode()
    with args.output.open("xb") as file:
        file.write(raw)
    print(replay.digest(raw))
