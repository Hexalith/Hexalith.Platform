"""Fresh offline components only. Run as python -B -m v3.fixture."""

import argparse
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import tempfile
import time
from contextlib import ExitStack, contextmanager
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

import fixture as old
import reader as original
from fixture import (
    ASM,
    BASE,
    COMPILER,
    JDBC,
    KC,
    LIB,
    PG,
    Refusal,
    client,
    docker,
    entry,
    port,
    provider_libraries,
    publish,
    remove_owned,
    require,
    wait_for,
    workspace,
)

from . import reader, replay

ROOT = Path(__file__).resolve().parent
FILTER = [*old.FILTER, "LOGOUT_ERROR"]
# Detect the producer disconnect while the deferred trigger still holds up
# COMMIT. Otherwise releasing the advisory lock can commit an orphaned write.
CONNECTION_CHECK = "200ms"
PG_OPTIONS = ("-c", f"client_connection_check_interval={CONNECTION_CHECK}")


def sources():
    files = [
        "fixture.py",
        "reader.py",
        "replay.py",
        "relay.pl",
        "provider/Pages.java",
        "v3/fixture.py",
        "v3/check_schema.py",
        "handoff.py",
        "v3/reader.py",
        "v3/replay.py",
        "v3/test_source.py",
        "v3/handoff.py",
        "v3/schema.sql",
        "v3/provider/Fence.java",
        "v3/provider/Gate.java",
    ]
    return {f: replay.digest((ROOT.parent / f).read_bytes()) for f in files}


def configuration(realm, writer, password):
    return dict(old.configuration(realm, writer, password), enabledEventTypes=FILTER)


def compiler():
    require(
        subprocess.check_output(["javac", "-version"], text=True, timeout=10).strip()
        == COMPILER,
        "compiler",
    )
    runtime = subprocess.check_output(["java", "--version"], text=True, timeout=10)
    require(runtime.split()[:2] == ["openjdk", COMPILER.split()[1]], "reader-runtime")


def build(container, scratch):
    compiler()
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
            old.ROOT / "provider/Pages.java",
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


@contextmanager
def components(build_only=False):
    root = workspace()
    compiler()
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

        pg = create(PG, "db", {"POSTGRES_PASSWORD": dbpass}, *PG_OPTIONS)
        kc = create(
            KC,
            "kc",
            {
                "KC_DB": "postgres",
                "KC_DB_URL": "jdbc:postgresql://db:5432/kc?socketTimeout=110&connectTimeout=3",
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
            (old.ROOT / "relay.pl").read_text(),
        )
        docker("network", "connect", network, relay)
        docker("start", pg, relay)
        import psycopg
        import requests

        artifact = build(kc, scratch)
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
                return original.jpa(scratch, pgport, realm, observer)

            yield (
                db,
                connect,
                realm,
                host,
                http,
                password,
                kc,
                artifact,
                open_reader,
                scratch,
                label,
            )


class Driver(old.Driver):
    def check_target(self, path, method, url):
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

    def submit(self, op, path, method, url, **kwargs):
        self.check_target(path, method, url)
        origin = urlsplit(self.oidc)
        if path == "witnessed-re-add":
            require(self.witnessed, "absence-required")
        for cookie in self.browser.cookies:
            require(cookie.domain == origin.hostname, "foreign-cookie")
            cookie.secure = False
        session = self.writer if url == self.member else self.browser
        if session is self.writer and time.monotonic() >= self.writer.refresh_at:
            self.writer.refresh()
        before = self.observe(path)
        index = int(op[1:]) - 1
        require(
            op == f"o{index + 1}"
            and 0 <= index < len(self.cases)
            and replay.MAP[self.cases[index]][0] == path.removesuffix("-post"),
            "declaration",
        )
        headers = self.permit(method) if session is self.writer else {}
        if session is self.writer:
            self.spent_permit = (method, url, headers)
        if (
            path == "login-post"
            and self.trial.case in ("recovery", "permanent", "invalid")
            and index <= 1
        ):
            self.trial.rotate()
            if self.trial.case == "invalid":
                self.invalid(url, kwargs["data"])
        task = self.pool.submit(
            session.request,
            method,
            url,
            headers=headers,
            timeout=115,
            allow_redirects=False,
            **kwargs,
        )
        with self.connect("witness") as observer:

            def enrolled():
                with observer.transaction():
                    observer.execute(
                        "set transaction isolation level repeatable read read only"
                    )
                    rows = observer.execute(
                        """
                        select o.generation,o.started,r.entered,r.current_gen
                        from hx_op o join hx_receipts r using(op) cross join hx_fence f
                        where r.op=%s and r.path=%s and not r.released and r.phase is null
                          and f.realm=%s and r.current_gen=f.generation
                          and ((o.path=r.path and o.tx=r.entered and o.generation=r.current_gen)
                            or (o.path||'-post'=r.path and exists (
                              select from hx_continuation c where c.op=o.op
                                and c.binding=r.binding and c.generation=o.generation
                                and c.started=o.started and c.spent=r.entered)))
                    """,
                        (op, path, self.realm),
                    ).fetchall()
                    if rows:
                        (row,) = rows
                        self.entries.append(
                            {
                                "op": op,
                                "path": path,
                                "generation": row[0],
                                "started": row[1],
                                "entered": row[2],
                                "current": row[3],
                                "before": before,
                                "paused": self.observation(observer, path),
                            }
                        )
                        return True
                if task.done():
                    task.result()
                    raise Refusal("registration")

            wait_for(enrolled, 20)
        require(
            self.entries[-1]["paused"]["state"] == before["state"], "early-mutation"
        )
        mode = {
            "interrupted": "pause",
            "secondary": "secondary",
            "admin-error": "deny",
            "rollback": "abort",
            "login-rollback": "abort",
        }.get(self.cases[index])
        if mode and path not in ("login", "logout"):
            self.db.execute("insert into hx_fault values(%s,%s)", (op, mode))
        require(
            self.db.execute(
                "update hx_request set released=true where op=%s and path=%s and not released",
                (op, path),
            ).rowcount
            == 1,
            "release",
        )
        return task

    def permit(self, method):
        secret = secrets.token_hex(24)
        self.db.execute("insert into hx_permit values(%s,%s)", (secret, method))
        return {"X-Fixture-Permit": secret}

    def invalid(self, url, data):
        from urllib.parse import parse_qsl, urlencode

        target = urlsplit(url)
        params = parse_qsl(target.query, keep_blank_values=True)
        other = [p for p in params if p[0] != "session_code"]
        self.reuse = (url, data)
        for label, query in [
            ("missing", other),
            ("substitute", other + [("session_code", "wrong")]),
            ("ambiguous", params + [("session_code", "wrong")]),
        ]:
            self.refuse(target._replace(query=urlencode(query)).geturl(), data, label)

    def refuse(self, url, data, label):
        self.check_target("login-post", "POST", url)
        before = self.observe("login")
        result = self.browser.post(url, data=data, allow_redirects=False, timeout=10)
        after = self.observe("login")
        require(
            result.status_code == 403 and before["state"] == after["state"],
            "invalid-continuation",
        )
        self.trial.denials.append([label, result.status_code, before, after])

    def reuse_permit(self):
        method, url, headers = self.spent_permit
        self.check_target(
            "removal" if method == "DELETE" else "witnessed-re-add", method, url
        )
        if time.monotonic() >= self.writer.refresh_at:
            self.writer.refresh()
        before_ops, before_reqs, permits = self.db.execute(
            "select (select count(*) from hx_op), (select count(*) from hx_request), (select count(*) from hx_permit)"
        ).fetchone()
        before = self.observe("removal")
        result = self.writer.request(
            method, url, headers=headers, timeout=10, allow_redirects=False
        )
        after = self.observe("removal")
        after_ops, after_reqs = self.db.execute(
            "select (select count(*) from hx_op), (select count(*) from hx_request)"
        ).fetchone()
        require(
            permits == 0
            and result.status_code == 403
            and before["state"] is after["state"]
            and before_ops == after_ops
            and before_reqs == after_reqs,
            "permit-reuse",
        )
        self.trial.permit_reuses.append([method, result.status_code, before, after])


def hooks(kc, starts, provider):
    # docker logs includes previous JVM starts. Check every boot independently.
    logs = [
        log for log in docker("logs", kc).split("HX-LOADED ")[1:] if "HX-HOOK " in log
    ]
    require(len(logs) == starts, "producer-starts")
    receipts = []
    for log in logs:
        require(
            provider["agent"] == "sha256:" + log.splitlines()[0]
            and "HX-GATE " + provider["gate"].removeprefix("sha256:") in log
            and "Keycloak 26.6.4" in log,
            "loaded-provider",
        )
        records = re.findall(
            r"^HX-HOOK ([\w/]+) ([0-9a-f]{64}) ([0-9a-f]{64})$", log, re.MULTILINE
        )
        current = {
            name: {"original": "sha256:" + before, "loaded": "sha256:" + after}
            for name, before, after in records
        }
        require(len(records) == len(current), "duplicate-hook")
        replay.validate_hooks(current)
        receipts.append(current)
    require(all(x == receipts[0] for x in receipts), "hook-drift")
    return receipts[0]


class Trial:
    def __init__(self, d, case, kc, label, scratch, inventory):
        self.d = d
        self.db = d.db
        d.trial = self
        d.cases = replay.CASES[case]
        self.case = case
        self.kc = kc
        self.owner = label
        self.path = scratch / "history.json"
        self.inventory = inventory
        self.hooks = hooks(kc, 1, inventory["provider"])
        self.scope = {
            "case": case,
            "realm": d.realm,
            "epoch": self.db.execute("select epoch from hx_fence").fetchone()[0],
            "baseline": secrets.token_hex(16),
            "inventory": replay.canonical(inventory),
            "hooks": replay.validate_hooks(self.hooks),
        }
        self.cuts = []
        self.denials = []
        self.permit_reuses = []
        self.starts = 1

    def rotate(self):
        require(
            self.db.execute(
                "update hx_fence set generation=generation+1 where realm=%s",
                (self.d.realm,),
            ).rowcount
            == 1,
            "rotation",
        )

    def cut(self, label, rotate=True, fresh=False, **between):
        if rotate:
            self.rotate()
        renewal = None
        if fresh:
            self.scope = dict(self.scope, baseline=secrets.token_hex(16))
            provider = self.inventory["provider"]
            artifacts = [
                provider[k].removeprefix("sha256:") for k in ("agent", "gate", "reader")
            ]
            renewal = {
                "inventory": inventory(self.d, self.kc, artifacts),
                "hooks": hooks(self.kc, self.starts, provider),
            }
        item = reader.read(
            self.path, self.scope, self.d, label, fresh, renewal, **between
        )
        item["producer"] = self.starts
        self.cuts.append(item)
        print(self.case, label, item["decision"]["status"], flush=True)

    def exercise(self):
        self.cut("baseline")
        d = self.d
        if self.case == "invalid":
            d.flow("o1", "login")
            d.refuse(*d.reuse, "reuse")
            self.cut("refused")
        elif self.case in replay.FAULTS:
            self.breach()
        else:
            self.interrupt()
            if self.case == "recovery":
                self.account()
        require(
            hooks(self.kc, self.starts, self.inventory["provider"]) == self.hooks,
            "restart-hooks",
        )
        return {
            "inventory": self.inventory,
            "hooks": self.hooks,
            "cuts": self.cuts,
            "denials": self.denials,
            "permitReuse": self.permit_reuses,
        }

    def interrupt(self):
        import requests

        d = self.d
        self.db.execute("select pg_advisory_lock(431)")
        try:
            task = d.submit("o1", "removal", "DELETE", d.member)
            wait_for(
                lambda: (
                    self.db.execute("""
                select count(*) from pg_locks where locktype='advisory' and objid=431 and classid=0
                and objsubid=1 and not granted and database=(select oid from pg_database where datname=current_database())
                """).fetchone()
                    == (1,)
                ),
                20,
            )
            try:
                d.membership("premature", "witnessed-re-add")
            except Refusal as exc:
                require(str(exc) == "absence-required", "guard")
            else:
                raise Refusal("reversal")
            after = d.observe("removal")
            require(after["state"] is False, "removal")
            d.effects["o1"] = {"after": after, "status": None}
            d.witnessed = "o1"
            self.cut("blocked")
            d.flow("o2", "login")
            self.cut("later")
            require(
                docker(
                    "inspect",
                    "-f",
                    '{{index .Config.Labels "hexalith.identity-source.owner"}}',
                    self.kc,
                )
                == self.owner.split("=")[1],
                "ownership",
            )
            docker("kill", "--signal=KILL", self.kc)
            require(
                docker("inspect", "-f", "{{.State.Running}}", self.kc) == "false",
                "stop",
            )
            try:
                task.result(timeout=15)
            except requests.RequestException:
                pass
            else:
                raise Refusal("worker-not-interrupted")
            wait_for(
                lambda: (
                    self.db.execute(
                        "select status from hx_receipts where phase='delivery'"
                    ).fetchall()
                    == [("aborted",)]
                ),
                20,
            )
            self.cut("aborted", False)
        finally:
            self.db.execute("select pg_advisory_unlock(431)")
        docker("start", self.kc)
        self.starts += 1
        wait_for(
            lambda: (
                d.browser.get(
                    d.oidc.split("/protocol/")[0], timeout=2, allow_redirects=False
                ).status_code
                == 200
            ),
            retry=(requests.RequestException,),
        )
        d.writer.refresh()
        denial = d.writer.get(d.member, allow_redirects=False, timeout=10)
        require(denial.status_code == 403, "restart-gate")
        d.reuse_permit()
        require(
            hooks(self.kc, self.starts, self.inventory["provider"]) == self.hooks,
            "restart-hooks",
        )
        self.cut("producer", False)
        d.reopen()
        self.cut("reader", False)
        if self.case == "permanent":
            self.cut("lost")
            return
        response = d.writer.get(
            d.member, headers=d.permit("GET"), allow_redirects=False, timeout=30
        )
        require(response.status_code == 204, "retry")
        self.cut("retry", False)

    def account(self):
        d = self.d
        d.membership("o3")
        d.membership("o4", "witnessed-re-add")
        d.reuse_permit()
        d.membership("o5")
        self.cut("admin-only")
        d.membership("o6")
        d.membership("o7", "witnessed-re-add")
        d.membership("o8")
        d.flow("o9", "logout")
        d.flow("o10", "login", True)
        d.flow("o11", "login")
        timestamp = self.db.execute(
            "select floor(extract(epoch from clock_timestamp())*1000)::bigint"
        ).fetchone()[0]
        for stream, table, stamp in [
            ("admin", "admin_event_entity", "admin_event_time"),
            ("user", "event_entity", "event_time"),
        ]:
            result = self.db.execute(
                f"""update {table} e set {stamp}=%s from hx_join j join hx_op o using(op)
                where j.realm=e.realm_id and j.native=e.id and j.stream=%s and o.op in ('o6','o7','o8','o9','o10','o11')
                and o.started<=%s""",
                (timestamp, stream, timestamp),
            )
            require(result.rowcount == 3, "tie")
        self.cut(
            "paged",
            admin=lambda: d.membership("o12", "witnessed-re-add"),
            user=lambda: d.flow("o13", "logout"),
        )
        self.cut("deferred")
        self.cut("quiet")
        d.flow("o14", "login")
        d.membership("o15")
        d.finish(
            "o16",
            "logout",
            d.submit(
                "o16",
                "logout",
                "GET",
                d.oidc + "logout",
                params={"post_logout_redirect_uri": "http://127.0.0.1/callback"},
            ),
        )
        d.membership("o17")
        d.membership("o18", "witnessed-re-add")
        self.cut("transactions")
        d.membership("o19")
        self.db.execute(
            "delete from admin_event_entity where id in (select native from hx_join where op='o19')"
        )
        self.cut("contradiction")

    def breach(self):
        d = self.d
        d.membership("o1")
        d.reuse_permit()
        d.membership("o2", "witnessed-re-add")
        self.cut("sealed")
        self.db.execute(
            "create temp table saved as select * from admin_event_entity where id in (select native from hx_join where op='o1')"
        )
        if self.case == "reset":
            self.db.execute("update hx_fence set epoch=%s", (secrets.token_hex(12),))
        elif self.case == "changed":
            self.db.execute(
                "update admin_event_entity set admin_event_time=admin_event_time+1 where id in (select id from saved)"
            )
        else:
            self.db.execute(
                "delete from admin_event_entity where id in (select id from saved)"
            )
        self.cut("breach")
        if self.case == "reset":
            self.db.execute("update hx_fence set epoch=%s", (self.scope["epoch"],))
        else:
            self.db.execute(
                "delete from admin_event_entity where id in (select id from saved)"
            )
            self.db.execute("insert into admin_event_entity select * from saved")
        d.reopen()
        self.cut("restored", False)
        self.cut("fresh", False, fresh=True)
        self.cut("resumed")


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
        """select current_setting('server_version_num'), current_setting('fsync'),
                  current_setting('synchronous_commit'), current_setting('client_connection_check_interval')"""
    ).fetchone()
    require(
        metadata == ("150015", "on", "on", CONNECTION_CHECK)
        and PG == baseline["postgresImage"],
        "postgres",
    )
    with d.connect("witness") as conn:
        readonly = conn.execute("""
            select current_setting('transaction_read_only')='on'
              and count(*)=8 and current_user='witness'
              and not exists(select from pg_roles where rolname=current_user and
                 (rolsuper or rolcreaterole or rolcreatedb or rolreplication or rolbypassrls))
              and not exists(select from pg_auth_members where member=current_user::regrole)
              and not exists(select from pg_class where relnamespace='public'::regnamespace
                and relkind='r' and has_any_column_privilege(oid,'insert,update,references'))
              and not has_table_privilege('hx_request','select,insert,update,delete,truncate')
              and not has_table_privilege('hx_retry','select,insert,update,delete,truncate')
              and has_table_privilege('hx_receipts','select') and has_table_privilege('hx_pending','select')
              and bool_and(has_table_privilege(oid,'select')
                  and not has_table_privilege(oid,'insert,update,delete,truncate'))
            from pg_class where relnamespace='public'::regnamespace and relname in ('offline_user_session','user_group_membership',
                 'admin_event_entity','event_entity','hx_op','hx_change','hx_join','hx_fence')""").fetchone()[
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
    probe = d.permit("DELETE")
    deleted = 0
    try:
        for method, target in (
            ("DELETE", d.member + "/other"),
            ("PUT", d.member),
        ):
            response = d.writer.request(
                method, target, headers=probe, timeout=10, allow_redirects=False
            )
            require(response.status_code == 403, "gate-denial")
    finally:
        deleted = db.execute(
            "delete from hx_permit where secret=%s", (probe["X-Fixture-Permit"],)
        ).rowcount
    require(deleted == 1, "gate-denial")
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
        cwd=old.ROOT.parents[1],
    )
    require(
        sha256(contract).hexdigest() == baseline["realmContract"]["declarationSha256"]
        and json.loads(contract)["events"]
        == json.loads((old.ROOT.parents[1] / declaration).read_bytes())["events"],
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
        "declaration": replay.digest(contract),
        "readerRuntime": subprocess.check_output(
            ["java", "--version"], text=True, timeout=10
        ).splitlines()[0],
        "config": replay.canonical(configuration(d.realm, "<private>", "<private>")),
        "writerRoles": ["manage-users"],
        "writerListDenied": denial.status_code,
        "writerGateDenied": ["route", "verb"],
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


def run():
    source = sources()
    runs = {}
    for case in replay.CASES:
        with (
            components() as (
                db,
                connect,
                realm,
                host,
                http,
                password,
                kc,
                artifact,
                pages,
                scratch,
                label,
            ),
            ExitStack() as stack,
        ):
            driver = Driver(db, connect, realm, host, http, password, stack, pages)
            observed = inventory(driver, kc, artifact)
            require(observed["source"] == source, "source-drift")
            runs[case] = Trial(driver, case, kc, label, scratch, observed).exercise()
        replay.verify_run(case, runs[case])
    require(sources() == source, "source-drift")
    return {
        "schema": replay.SCHEMA,
        "runs": runs,
        "cases": replay.CASES,
        "outcomes": replay.MAP,
    }


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--build-only", action="store_true")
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
    packet = run()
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
