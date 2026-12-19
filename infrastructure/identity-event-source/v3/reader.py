"""Read-only PostgreSQL observations and private, restartable reader state."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import reader as original
from replay import load

from . import replay


def operations(db, aliases):
    result = []
    for op, path, generation, started, tx in db.execute(
        "select * from hx_op order by tx"
    ):
        requests = {}
        for route, entered, current, proof, released, phase, xid, status in db.execute(
            """select path,entered,current_gen,binding,released,phase,tx,status from hx_receipts
               where op=%s order by entered,tx,phase""",
            (op,),
        ):
            row = requests.setdefault(
                route,
                {
                    "entered": entered,
                    "current": current,
                    "binding": proof,
                    "released": released,
                    "attempts": [],
                },
            )
            if phase:
                row["attempts"].append([phase, xid, status])
        continuation = db.execute(
            "select binding,generation,started,issued,spent from hx_continuation where op=%s",
            (op,),
        ).fetchone()
        pending = db.execute(
            "select created,delivered,digest,native from hx_pending where op=%s", (op,)
        ).fetchone()
        result.append(
            {
                "op": op,
                "path": path,
                "generation": generation,
                "started": started,
                "tx": tx,
                "requests": requests,
                "continuation": list(continuation) if continuation else None,
                "outbox": [*pending[:3], aliases.rank(pending[3])] if pending else None,
            }
        )
    return result


def snapshot(driver, aliases, between):
    with driver.connect("witness") as db, db.transaction():
        db.execute("set transaction isolation level repeatable read read only")
        realm, epoch, gen = db.execute(
            "select * from hx_fence where realm=%s", (driver.realm,)
        ).fetchone()
        isolation, readonly, tx, now = db.execute("""
            select current_setting('transaction_isolation'),current_setting('transaction_read_only'),
              txid_current(),floor(extract(epoch from clock_timestamp())*1000)::bigint""").fetchone()
        changes = original.audit(driver, db)
        member, sessions, _ = original.witness(db, driver.subject, driver.group, realm)
        waits = db.execute("""
            select x.transactionid::text::bigint from pg_locks x join pg_locks a using (pid)
            where a.locktype='advisory' and a.objid=431 and a.classid=0 and a.objsubid=1
                and a.database=(select oid from pg_database where datname=current_database()) and not a.granted
                and x.locktype='transactionid' and x.granted order by 1""").fetchall()
        ops = operations(db, aliases)
        joins = sorted(
            [
                [aliases.rank(n), op, t, r, stream]
                for n, op, t, r, stream in db.execute("select * from hx_join")
            ]
        )
        snapshot_id = db.execute("select pg_export_snapshot()").fetchone()[0]
        driver.pages.stdin.write((snapshot_id + "\n").encode())
        ranges = {
            stream: original.read_stream(
                db, driver, stream, aliases, between.get(stream)
            )
            for stream in ("admin", "user")
        }
        # The older projection collapses all other errors. Confirm the
        # precise RP failure on the same snapshot before exposing its code.
        for page in ranges["user"]["pages"]:
            for event in page:
                if event["kind"] == "LOGOUT_ERROR":
                    matches = db.execute(
                        """
                        select id from event_entity where realm_id=%s and hx_insert_tx=%s
                        and type='LOGOUT_ERROR' and error='invalid_request'
                    """,
                        (realm, event["tx"]),
                    ).fetchall()
                    if (
                        len(matches) == 1
                        and aliases.rank(matches[0][0]) == event["native"]
                    ):
                        event["error"] = "invalid_request"
        return {
            "realm": realm,
            "epoch": epoch,
            "horizon": gen - 1,
            "snapshotTx": tx,
            "observedMs": now,
            "pendingAgeMs": {
                o["op"]: now - o["started"]
                for o in ops
                if o["outbox"] and o["outbox"][1] is None
            },
            "blocked": [x[0] for x in waits],
            "isolation": isolation,
            "readonly": readonly,
            "operations": ops,
            "changes": changes,
            "joins": joins,
            "ranges": ranges,
            "state": [member, [original.alias(s) for s in sessions]],
            "refusals": [
                t for (t,) in db.execute("select tx from hx_refusal order by tx")
            ],
        }


def persist(path, state):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        out.write(json.dumps(state, allow_nan=False).encode())
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, path)
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class SafeAliases(original.Aliases):
    """Preserve malformed empty native keys so replay can record sealed-row loss."""

    def rank(self, native):
        if native == "":
            return ""
        if not isinstance(native, str):
            raise TypeError("native-id")
        return super().rank(native)


def read(path, scope, driver, label, fresh=False, renewal=None, **between):
    """The driver holds no decision history. Each decision uses a new interpreter."""
    if label == "baseline":
        with path.open("x") as initial:
            json.dump(replay.initial(scope), initial)
    state = load(path)
    aliases = SafeAliases()
    aliases.ids = state["aliases"]
    item = {
        "label": label,
        "scope": scope,
        "seals": state["seals"],
        "invalidated": state["invalidated"],
        "fresh": fresh,
        "renewal": renewal,
        "entries": driver.entries.copy(),
        "effects": driver.effects.copy(),
        "reader": driver.pages.pid,
    }
    item.update(snapshot(driver, aliases, between))
    # Alias keys are native IDs. Keep this table exclusively in private scratch.
    reply = subprocess.run(
        [sys.executable, "-B", "-m", "v3.reader", str(path)],
        cwd=Path(__file__).resolve().parents[1],
        check=True,
        timeout=30,
        input=json.dumps([item, aliases.ids]).encode(),
        capture_output=True,
    )
    item["decision"] = replay.parse(reply.stdout)
    return item


if __name__ == "__main__":
    path = Path(sys.argv[1])
    item, aliases = replay.parse(sys.stdin.buffer.read())
    state = load(path)
    decision = replay.decide(state, item)
    state["aliases"] = aliases
    persist(path, state)
    print(json.dumps(decision))
