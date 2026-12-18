"""Separate read-only effect authority and repeatable-read inventory."""

import base64
import os
import select
import subprocess
import time
from contextlib import contextmanager
from hashlib import sha256


@contextmanager
def jpa(scratch, port, realm, password):
    classpath = f"{scratch}:{scratch}/main/*:{scratch}/boot/*"
    with (
        (scratch / "jpa.log").open("w") as log,
        subprocess.Popen(
            ["java", "-cp", classpath, "reader.Pages", str(port), realm],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
            bufsize=0,
        ) as process,
    ):
        try:
            process.stdin.write((password + "\n").encode())
            yield process
            process.stdin.close()
            if process.wait(timeout=15):
                raise ValueError("jpa-exit")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


def compare_keys(process, rows):
    process.stdin.write(b"next\n")
    deadline = time.monotonic() + 20
    frame = bytearray()
    while not frame.endswith(b"\n"):
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([process.stdout], [], [], remaining)[0]:
            raise ValueError("jpa-timeout")
        chunk = os.read(process.stdout.fileno(), 4096)
        if not chunk or len(frame) + len(chunk) > 4096:
            raise ValueError("jpa-frame")
        frame.extend(chunk)
    fields = bytes(frame[:-1]).split(b" ")
    keys = []
    for field in fields[1:]:
        stamp, encoded = field.split(b":", 1)
        keys.append((int(stamp), base64.b64decode(encoded, validate=True).decode()))
    if fields[0] != b"page" or keys != [row[:2] for row in rows]:
        raise ValueError("jpa-page-disagreement")
    return keys


def witness(db, subject, group, realm):
    return db.execute(
        """
            select exists(select from user_group_membership where user_id=%s and group_id=%s),
                   array(select user_session_id from offline_user_session
                         where user_id=%s and realm_id=%s and offline_flag='0' order by user_session_id),
                   txid_current()
            """,
        (subject, group, subject, realm),
    ).fetchone()


class Aliases:
    """Insert ranks between prior neighbours without ever renumbering a sealed key."""

    def __init__(self):
        self.ids = {}

    def rank(self, native):
        if native not in self.ids:
            lower = max((v for k, v in self.ids.items() if k < native), default=0)
            upper = min((v for k, v in self.ids.items() if k > native), default=2**513)
            if not native or upper - lower < 2:
                raise ValueError("alias-exhausted")
            self.ids[native] = (lower + upper) // 2
        return f"{self.ids[native]:0129x}"


def operations(db):
    return [
        {
            "op": op,
            "path": path,
            "generation": generation,
            "started": started,
            "tx": tx,
            "requestTx": request_tx,
        }
        for op, path, generation, started, tx, request_tx in db.execute(
            """select o.*, r.request_tx from hx_op o
               left join hx_request r on r.op=o.op and r.path in ('login-post','logout-post') order by o.tx"""
        )
    ]


def alias(value):
    return sha256(value.encode()).hexdigest() if value else None


def audit(driver, db):
    return [
        {
            "verb": verb,
            "category": category,
            "subject": "subject" if subject == driver.subject else "other",
            "target": ("ordinary" if target == driver.group else alias(target)),
            "tx": tx,
        }
        for verb, category, subject, target, tx in db.execute(
            "select verb,category,subject,target,tx from hx_change order by id"
        )
    ]


def read_stream(db, driver, stream, aliases, between):
    admin = stream == "admin"
    table, stamp = (
        ("admin_event_entity", "admin_event_time")
        if admin
        else ("event_entity", "event_time")
    )
    fields = (
        """resource_type||'_'||operation_type, auth_realm_id=%s and auth_user_id=%s, auth_client_id=%s,
                resource_path=%s, representation is not null, null"""
        if admin
        else """
                type,user_id=%s,client_id='browser',realm_id=%s and (session_id is not null or type='LOGIN_ERROR'),coalesce(details_json,details_json_long_value) is not null,session_id"""
    )
    params = (
        (driver.realm, driver.actor, driver.client_id, driver.resource)
        if admin
        else (driver.subject, driver.realm)
    )
    sql = f"""
        select {stamp},id,op,hx_insert_tx,case when error is null then null when error='invalid_user_credentials' then error else 'other' end,{fields},
               encode(sha256(convert_to(to_jsonb({table})::text,'UTF8')),'hex')
        from {table} left join hx_join on id=native and realm=realm_id and stream='{stream}'
        where realm_id=%s and ({stamp},id collate "C")>(%s,%s)
        order by {stamp},id collate "C" limit 2"""
    count = db.execute(
        f"select count(*) from {table} where realm_id=%s", (driver.realm,)
    ).fetchone()[0]
    if count > 256:
        raise ValueError("record-budget")
    pages = []
    jpa_keys = []
    interleave = None
    cursor = (-1, "")
    while True:
        page = []
        rows = db.execute(sql, (*params, driver.realm, *cursor)).fetchall()
        jpa_keys.append(
            [[t, aliases.rank(n)] for t, n in compare_keys(driver.pages, rows)]
        )
        for (
            ts,
            native,
            op,
            tx,
            error,
            kind,
            actor,
            client,
            resource,
            details,
            session,
            row_digest,
        ) in rows:
            page.append(
                {
                    "time": ts,
                    "native": aliases.rank(native),
                    "op": op,
                    "tx": tx,
                    "error": error,
                    "kind": kind,
                    "actor": actor,
                    "client": client,
                    "resource": resource,
                    "details": details,
                    "session": alias(session),
                    "rowDigest": "sha256:" + row_digest,
                }
            )
            cursor = ts, native
        pages.append(page)
        if not rows:
            break
        if between and len(pages) == (2 if admin else 1):
            before = db.execute("select txid_current()").fetchone()[0]
            between()
            marker = db.execute("select txid_current()").fetchone()[0]
            with driver.connect("witness") as second:
                committed = second.execute(
                    f"select count(*) from {table} where realm_id=%s", (driver.realm,)
                ).fetchone()[0]
            interleave = {
                "afterPage": len(pages),
                "readerBefore": before,
                "readerAfter": marker,
                "concurrentCount": committed,
            }
    return {
        "count": count,
        "pages": pages,
        "jpaPagesMatched": len(jpa_keys),
        "jpaKeys": jpa_keys,
        "interleave": interleave,
    }


def snapshot(driver, aliases, between):
    with driver.connect("witness") as db, db.transaction():
        db.execute("set transaction isolation level repeatable read read only")
        realm, epoch, gen = db.execute(
            "select * from hx_fence where realm=%s", (driver.realm,)
        ).fetchone()
        isolation, readonly, tx, now = db.execute("""
            select current_setting('transaction_isolation'),current_setting('transaction_read_only'),
              txid_current(),floor(extract(epoch from clock_timestamp())*1000)::bigint""").fetchone()
        changes = audit(driver, db)
        waits = db.execute("""
            select x.transactionid::text::bigint from pg_locks x join pg_locks a using (pid)
            where a.locktype='advisory' and a.objid=431 and a.classid=0 and a.objsubid=1
                and a.database=(select oid from pg_database where datname=current_database()) and not a.granted
                and x.locktype='transactionid' and x.granted order by 1""").fetchall()
        rollback = db.execute("""
            select last_value,pg_xact_status(last_value::text::xid8)
            from hx_rollback where is_called""").fetchone()
        ops = operations(db)
        seals = [
            [g, d] for g, d in db.execute("select * from hx_seal order by generation")
        ]
        joins = sorted(
            [
                [aliases.rank(n), op, t, r, stream]
                for n, op, t, r, stream in db.execute(
                    "select * from hx_join where realm=%s", (realm,)
                )
            ]
        )
        snapshot_id = db.execute("select pg_export_snapshot()").fetchone()[0]
        driver.pages.stdin.write((snapshot_id + "\n").encode())
        ranges = {
            stream: read_stream(db, driver, stream, aliases, between.get(stream))
            for stream in ("admin", "user")
        }
        return {
            "realm": realm,
            "epoch": epoch,
            "horizon": gen - 1,
            "snapshotTx": tx,
            "observedMs": now,
            "pendingAgeMs": {
                o["op"]: now - o["started"]
                for o in ops
                if driver.effects.get(o["op"], {}).get("status") is None
            },
            "blocked": [x[0] for x in waits],
            "isolation": isolation,
            "readonly": readonly,
            "operations": ops,
            "rollback": list(rollback) if rollback else None,
            "changes": changes,
            "seals": seals,
            "joins": joins,
            "ranges": ranges,
        }
