"""One fixed synthetic run. SQLite records only local simulation state."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "audit"))
from test_audit_model import fixture, model
from audit_model import digest, prep, require


class Interrupted(Exception):
    """Stop delivery. The journal must be inspected before any further work."""


@contextmanager
def transaction(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


def initialize(db):
    """An existing registry must be reopened, never initialized a second time."""
    run = fixture()
    with transaction(db):
        db.execute("""CREATE TABLE control (
            id INTEGER PRIMARY KEY CHECK(id=1), scope TEXT NOT NULL, generation INTEGER NOT NULL,
            primary_digest TEXT, disposition TEXT, final_digest TEXT)""")
        db.execute("INSERT INTO control VALUES (1, ?, ?, NULL, NULL, NULL)",
                   (run["scope_pin"], run["scope"]["generation"]))
        db.execute("""CREATE TABLE journal (
            n INTEGER PRIMARY KEY, intent TEXT NOT NULL UNIQUE,
            txid TEXT UNIQUE, version TEXT, result TEXT, acknowledged INTEGER NOT NULL DEFAULT 0,
            CHECK ((txid IS NULL) = (result IS NULL)),
            CHECK ((version IS NULL) = (result IS NULL)),
            CHECK (acknowledged=0 OR (acknowledged=1 AND result IS NOT NULL)))""")


def policy_change(db):
    """Synthetic independent monitor. Restoring an old policy still advances the generation."""
    with transaction(db):
        db.execute("UPDATE control SET generation=generation+1 WHERE id=1")


def held(state, count):
    return {"syntheticOutcome": state, "recordedOperations": count,
            "independentAuditCoverageVerified": False, "privilegedActivityVerified": False,
            "authorizationGranted": False, "storageChangesAuthorized": False,
            "issuanceAuthorized": False, "stage1Released": False}


class Rehearsal:
    def __init__(self, db):
        self.db = db
        self.run = fixture()
        self.plan = [(phase, path, action) for phase in model.PHASES
                     for path in self.run["files"][phase] for action in model.OPERATIONS]
        self.primary_count = sum(phase == "primary" for phase, _, _ in self.plan)
        self.calls = []
        self.objects = {}

    def _active(self):
        scope, generation, primary, disposition = self.db.execute(
            "SELECT scope,generation,primary_digest,disposition FROM control WHERE id=1").fetchone()
        require(scope == self.run["scope_pin"] == digest(self.run["scope"]))
        require(generation == self.run["scope"]["generation"] and disposition is None)
        return primary

    def _intent(self, n):
        require(type(n) is int and 0 <= n < len(self.plan))
        phase, path, action = self.plan[n]
        scope = self.run["scope"]
        category = scope["classes"][phase][path]
        raw = self.run["files"][phase][path]
        reader = "witnessReader" if phase == "primary" else "sealReader"
        role = "intake" if action == "PutObject" else reader
        # A create has no known response ID. Both reads use the recorded creation version.
        condition = {"ifNoneMatch": "*"}
        if action != "PutObject":
            create = n - model.OPERATIONS.index(action)
            row = self.db.execute("SELECT version,result FROM journal WHERE n=? AND acknowledged=1", (create,)).fetchone()
            require(row is not None)
            version, result = row
            require(result == digest(self._operation(create)))
            require(self._operation(create)["version"] == version == self.run["versions"][phase][path]["version"])
            condition = {"version": version}
        return {"index": n, "scopeSha256": self.run["scope_pin"], "runId": scope["runId"],
                "actor": scope["roles"][role]["principal"], "project": scope["project"],
                "bucket": scope["bucket"], "key": model.key_for(scope["runId"], category, path, raw),
                "action": action, "path": path, **condition}

    def _operation(self, n):
        phase = self.plan[n][0]
        offset = n if phase == "primary" else n - self.primary_count
        return self.run["evidence"][phase]["operations"][offset]

    def _simulate(self, n, intent):
        """No worker adapter or arbitrary callback. All bytes come from the public fixture."""
        self.calls.append(n)
        phase, path, action = self.plan[n]
        raw = self.run["files"][phase][path]
        op = self._operation(n)
        version = self.run["versions"][phase][path]
        require(all(op[k] == intent[k] for k in ("scopeSha256", "runId", "actor", "project", "bucket",
                                                 "key", "action", "path")))
        require(op["status"] == 200 and op["version"] == version["version"]
                and op["versionRecordSha256"] == digest(version))
        require(model.trust.identifier(op["txid"]))
        require(model.trust.identifier(op["version"]) and op["version"].lower() not in ("latest", "null"))
        require(prep.sha(raw) == version["sha256"] == version["readbackSha256"])
        key = intent["key"]
        if action == "PutObject":
            require(key not in self.objects and intent["ifNoneMatch"] == "*")
            self.objects[key] = (op["version"], raw, digest(version))
        else:
            require(intent["version"] == op["version"] == version["readbackVersion"])
            require(self.objects.get(key) == (intent["version"], raw, digest(version)))
        return op

    def _check_rows(self, count):
        rows = self.db.execute("SELECT n,intent,txid,version,result,acknowledged FROM journal ORDER BY n").fetchall()
        require(len(rows) == count)
        for n, row in enumerate(rows):
            op = self._operation(n)
            require(row == (n, digest(self._intent(n)), op["txid"], op["version"], digest(op), 1))
        return digest(rows)

    def perform(self, n, *, fault=None, at=None):
        require(fault in (None, "before_commit", "lost_intent_ack", "wrong_intent_ack",
                          "after_call", "during_result", "lost_result_ack"))
        with transaction(self.db):
            primary = self._active()
            require(type(n) is int and 0 <= n < len(self.plan))
            require((n >= self.primary_count) == (primary is not None))
            self._check_rows(n)
            intent = self._intent(n)
            phase, path, _ = self.plan[n]
            start, end = self.run["scope"]["intervals"][phase]
            when = self._operation(n)["atUtc"]
            require(at is None or at == when)
            require(prep.parse_utc(start) <= prep.parse_utc(when) < prep.parse_utc(end))
            if phase == "seal":
                require(primary == self._primary())
                require(all(prep.parse_utc(p["receivedAtUtc"]) <= prep.parse_utc(when)
                            for p in self.run["checkpoints"]["primary"].values()))
                if path in ("witness.json", "witness.sig"):
                    require(prep.parse_utc(self.run["scope"]["witnessAtUtc"]) <= prep.parse_utc(when))
            self.db.execute("INSERT INTO journal(n,intent) VALUES (?,?)", (n, digest(intent)))
            if fault == "before_commit":
                raise Interrupted()
        if fault == "lost_intent_ack":
            raise Interrupted()
        ack = self.db.execute("SELECT intent FROM journal WHERE n=?", (n,)).fetchone()[0]
        if fault == "wrong_intent_ack":
            ack = digest("other")
        require(ack == digest(intent))
        self._active()
        op = self._simulate(n, intent)
        if fault == "after_call":
            raise Interrupted()
        with transaction(self.db):
            self._active()
            require(not self.db.execute("SELECT 1 FROM journal WHERE txid=?", (op["txid"],)).fetchone())
            changed = self.db.execute(
                "UPDATE journal SET txid=?,version=?,result=? WHERE n=? AND intent=? AND result IS NULL",
                (op["txid"], op["version"], digest(op), n, ack))
            require(changed.rowcount == 1)
            if fault == "during_result":
                raise Interrupted()
        if fault == "lost_result_ack":
            raise Interrupted()
        self.confirm_recorded(n, digest(op))

    def confirm_recorded(self, n, result_pin):
        """Explicitly reconcile a committed result, without repeating the object operation."""
        with transaction(self.db):
            self._active()
            intent = self._intent(n)
            op = self._operation(n)
            require(digest(op) == result_pin)
            updated = self.db.execute(
                """UPDATE journal SET acknowledged=1 WHERE n=? AND intent=? AND txid=?
                   AND version=? AND result=? AND acknowledged=0""",
                (n, digest(intent), op["txid"], op["version"], result_pin))
            require(updated.rowcount == 1)

    def _primary(self):
        run = self.run
        return model.correlate(run["scope"], "primary", run["files"]["primary"], run["versions"]["primary"],
                               run["evidence"]["primary"], run["checkpoints"]["primary"], set())

    def close_primary(self):
        with transaction(self.db):
            require(self._active() is None)
            self._check_rows(self.primary_count)
            primary = self._primary()
            self.db.execute("UPDATE control SET primary_digest=? WHERE id=1", (primary,))

    def finish(self, *, simulated_coverage=None, at=None, fault=None):
        """Only this database participates in the atomic check. No real coverage is inferred."""
        require(fault in (None, "rollback", "lost_final_ack"))
        scope = self.run["scope"]
        audit = model.rehearse(**self.run)
        primary = self._primary()
        state = "held-missing-coverage"
        if simulated_coverage is not None:
            expected = {"source": scope["roles"]["policyMonitor"]["principal"],
                        "scopeSha256": self.run["scope_pin"], "generation": scope["generation"],
                        "fromUtc": scope["intervals"]["primary"][0], "throughUtc": scope["decisionAtUtc"],
                        "bindingSha256": audit["bindingSha256"], "simulatedComplete": True}
            model.trust.matches(simulated_coverage, expected, "synthetic coverage mismatch")
            state = "synthetic-only"
        with transaction(self.db):
            require(self._active() == primary)
            rows = self._check_rows(len(self.plan))
            require((scope["decisionAtUtc"] if at is None else at) == scope["decisionAtUtc"])
            commitment = digest({"rows": rows, "audit": audit["bindingSha256"], "coverage": simulated_coverage,
                                 "decisionAtUtc": scope["decisionAtUtc"], "outcome": state})
            changed = self.db.execute(
                """UPDATE control SET disposition=?,final_digest=? WHERE id=1 AND disposition IS NULL
                   AND generation=? AND primary_digest=?""", (state, commitment, scope["generation"], primary))
            require(changed.rowcount == 1)
            if fault == "rollback":
                raise Interrupted()
        if fault == "lost_final_ack":
            raise Interrupted()
        return held(state, len(self.plan))


def demo():
    db = sqlite3.connect(":memory:")
    try:
        initialize(db)
        rehearsal = Rehearsal(db)
        for n in range(len(rehearsal.plan)):
            if n == rehearsal.primary_count:
                rehearsal.close_primary()
            rehearsal.perform(n)
        return rehearsal.finish()
    finally:
        db.close()


if __name__ == "__main__":
    print(model.candidate.encoded(demo()).decode(), end="")
