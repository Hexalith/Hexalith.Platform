"""Offline retained projection of the Keycloak/PostgreSQL producer contract."""
from collections import Counter
import json
import re

from common import Refused, database, digest, encode, require


STREAMS = ("admin", "user")
PAGE_SIZE = 2
MAX_RECORDS = 256
ACTIONS = {
    "remove": ("admin", "GROUP_MEMBERSHIP_DELETE"),
    "restore": ("admin", "GROUP_MEMBERSHIP_CREATE"),
    "login": ("user", "LOGIN"),
    "logout": ("user", "LOGOUT"),
}
# The model allows one explicit error event per rolled-back operation.
OUTCOMES = ("committed", "no-effect", "rolled-back")


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", value)


def event_key(event):
    return digest(encode([event[name] for name in ("instance", "realm", "stream", "native")]))


def expected(operation, witness):
    stream, kind = ACTIONS[operation["action"]]
    if witness["outcome"] == "no-effect":
        return Counter()
    if witness["outcome"] == "rolled-back":
        kind += "_ERROR"
    return Counter({(stream, kind): 1})


def cut_proof(scope, horizon, operations, effects, pages):
    """Join independently read effects and events, then commit both stream ranges."""
    require(len(operations) <= MAX_RECORDS, "source-budget-exhausted")
    require(len(operations) == len({row["operation"] for row in operations}), "ambiguous-operation")
    require(len(effects) == len({row["operation"] for row in effects}), "ambiguous-effect")
    witnesses = {row["operation"]: row for row in effects}
    planned = {row["operation"]: row for row in operations}
    require(witnesses.keys() == planned.keys(), "effect-unresolved")
    records, ranges, actual = {}, {}, {}
    for stream in STREAMS:
        cursor = [-1, ""]
        ranges[stream] = {"first": None, "last": None, "count": 0}
        for page in pages[stream]:
            require(0 < len(page) <= PAGE_SIZE, "page-boundary-invalid")
            for event in page:
                key = event_key(event)
                require(key not in records, "ambiguous-source-key")
                require(len(records) < MAX_RECORDS, "source-budget-exhausted")
                position = [event["timestamp"], event["native"]]
                require(position > cursor and event["stream"] == stream, "invalid-source-cursor")
                cursor = position
                operation = planned.get(event["operation"])
                require(operation is not None, "event-without-operation")
                witness = witnesses[event["operation"]]
                require(event == projection(scope, operation, witness, stream,
                                            event["kind"], event["native"], event["timestamp"]),
                        "source-effect-join-mismatch")
                counts = actual.setdefault(event["operation"], Counter())
                counts[(stream, event["kind"])] += 1
                extent = ranges[stream]
                if extent["first"] is None:
                    extent["first"] = position
                extent["last"] = position
                extent["count"] += 1
                records[key] = event
    reversed_removals = set()
    for op, operation in planned.items():
        witness = witnesses[op]
        require(witness["outcome"] in OUTCOMES and witness["subject"] == operation["subject"]
                and witness["resource"] == operation["resource"]
                and witness["generation"] == operation["generation"]
                and witness["effectMs"] >= operation["startMs"]
                and 0 <= witness["generation"] <= horizon, "effect-join-mismatch")
        if operation["action"] in ("remove", "restore"):
            desired = operation["action"] == "restore"
            if witness["outcome"] == "committed":
                require(witness["before"] is (not desired) and witness["after"] is desired
                        and witness["observedMs"] is not None
                        and witness["observedMs"] >= witness["effectMs"], "effect-transition-unwitnessed")
            else:
                require(witness["before"] is witness["after"], "effect-transition-invalid")
        if operation["action"] == "restore":
            link = operation["reverses"]
            removal = planned.get(link)
            previous = witnesses.get(link)
            require(removal is not None and removal["action"] == "remove"
                    and previous["outcome"] == "committed"
                    and previous["observedMs"] is not None
                    and previous["observedMs"] <= operation["startMs"]
                    and removal["subject"] == operation["subject"]
                    and removal["resource"] == operation["resource"],
                    "reversal-removal-unwitnessed")
            if witness["outcome"] == "committed":
                require(link not in reversed_removals, "removal-already-reversed")
                reversed_removals.add(link)
        require(actual.get(op, Counter()) == expected(operation, witness), "mandatory-event-mismatch")
    vector = {"scope": scope, "horizon": horizon, "ranges": ranges,
              "recordsSha256": digest(encode(records)), "effectsSha256": digest(encode(effects)),
              "operationsSha256": digest(encode(operations))}
    return vector, records


def projection(scope, operation, witness, stream, kind, native, timestamp):
    return {"instance": scope["instance"], "realm": scope["realm"], "stream": stream,
            "native": native, "kind": kind, "timestamp": timestamp,
            "generation": operation["generation"], "operation": operation["operation"],
            "subject": operation["subject"], "resource": operation["resource"],
            "actor": operation["actor"], "effectMs": witness["effectMs"]}


class EffectReader:
    """Independent read of the authoritative fixture transaction ledger."""

    def __init__(self, path):
        self.path = path

    def through(self, horizon):
        with database(self.path, read_only=True) as db:
            return effect_rows(db, horizon)


class MembershipWitness:
    """Observe authoritative fixture state before permitting a subsequent mutation."""

    def __init__(self, path):
        self.path = path

    def observe(self, operation, at_ms):
        with database(self.path) as db:
            _, _, sealed = read_status(db)
            row = db.execute("SELECT body FROM effects WHERE operation = ?", (operation,)).fetchone()
            require(row is not None, "effect-unresolved")
            witness = json.loads(row["body"])
            require(witness["generation"] > sealed and witness["outcome"] == "committed"
                    and witness["observedMs"] is None and type(at_ms) is int
                    and at_ms >= witness["effectMs"], "effect-observation-invalid")
            member = db.execute("SELECT member FROM fixture WHERE subject = ? AND resource = ?",
                                (witness["subject"], witness["resource"])).fetchone()
            require(member is not None and bool(member[0]) is witness["after"], "effect-observation-mismatch")
            witness["observedMs"] = at_ms
            db.execute("UPDATE effects SET body = ? WHERE operation = ?", (encode(witness), operation))


def effect_rows(db, horizon):
    return [json.loads(row[0]) for row in db.execute(
        "SELECT body FROM effects WHERE generation <= ? ORDER BY operation LIMIT ?", (horizon, MAX_RECORDS + 1))]


class RetainedReader:
    """Read-only source capability. The effect ledger has its own read interface."""

    def __init__(self, path, effects):
        self.path = path
        self.effects = effects

    def status(self):
        with database(self.path, read_only=True) as db:
            scope, requested, sealed = read_status(db)
            return {"scope": scope, "requested": requested, "sealed": sealed}

    def observe(self, horizon):
        with database(self.path, read_only=True) as db:
            scope, _, sealed = read_status(db)
            require(0 <= horizon <= sealed, "common-cut-open")
            row = db.execute("SELECT proof FROM cuts WHERE horizon = ?", (horizon,)).fetchone()
            require(row is not None and json.loads(row[0])["scope"] == scope, "source-reset-or-retention-loss")
            return {
                "cut": json.loads(row[0]),
                "operations": operations_through(db, horizon),
                "effects": self.effects.through(horizon),
                "pages": pages_through(db, horizon),
            }

    def activity(self, status):
        """Bounded operation registrations and independently read outcomes, including the active generation."""
        with database(self.path, read_only=True) as db:
            scope, requested, sealed = read_status(db)
            require(status == {"scope": scope, "requested": requested, "sealed": sealed},
                    "observation-overlapped-change")
            return {"operations": operations_through(db, requested + 1),
                    "effects": self.effects.through(requested + 1)}

    def prove(self, horizon):
        return verify_observation(self.observe(horizon))


def verify_observation(observation):
    cut = observation["cut"]
    vector, records = cut_proof(cut["scope"], cut["horizon"], observation["operations"],
                                observation["effects"], observation["pages"])
    require(cut == vector, "source-reset-or-retention-loss")
    return vector, records


def read_status(db):
    row = db.execute("SELECT scope, active, sealed, breached FROM barrier").fetchone()
    require(not row["breached"], "source-producer-bypass")
    return json.loads(row["scope"]), row["active"] - 1, row["sealed"]


def operations_through(db, horizon):
    return [json.loads(row[0]) for row in db.execute(
        "SELECT body FROM operations WHERE generation <= ? ORDER BY operation LIMIT ?", (horizon, MAX_RECORDS + 1))]


def pages_through(db, horizon):
    streams = {}
    for stream in STREAMS:
        cursor = (-1, "")
        streams[stream] = []
        count = 0
        while True:
            rows = db.execute(
                """SELECT stamp, native, body FROM events
                   WHERE stream = ? AND generation <= ? AND (stamp, native) > (?, ?)
                   ORDER BY stamp, native LIMIT ?""",
                (stream, horizon, *cursor, PAGE_SIZE)).fetchall()
            if not rows:
                break
            count += len(rows)
            require(count <= MAX_RECORDS, "source-budget-exhausted")
            streams[stream].append([json.loads(row["body"]) for row in rows])
            cursor = (rows[-1]["stamp"], rows[-1]["native"])
    return streams


class Producer:
    """Durable local model of registration, effect completion and retained event commits."""

    def __init__(self, path):
        self.path = path

    @classmethod
    def initialize(cls, path, scope):
        require(set(scope) == {"instance", "realm", "epoch", "baseline"}
                and all(identifier(value) for value in scope.values()), "invalid-source-scope")
        with database(path) as db:
            db.execute("CREATE TABLE barrier (scope BLOB, active INTEGER, sealed INTEGER, breached INTEGER)")
            db.execute("INSERT INTO barrier VALUES (?, 0, -1, 0)", (encode(scope),))
            db.execute("CREATE TABLE operations (operation TEXT PRIMARY KEY, generation INTEGER, body BLOB, done INTEGER)")
            db.execute("CREATE TABLE effects (operation TEXT PRIMARY KEY, generation INTEGER, body BLOB)")
            db.execute("CREATE TABLE fixture (subject TEXT, resource TEXT, member INTEGER, PRIMARY KEY(subject, resource))")
            db.execute("CREATE TABLE sessions (subject TEXT, resource TEXT, PRIMARY KEY(subject, resource))")
            db.execute("""CREATE TABLE events (
                stream TEXT, native TEXT, stamp INTEGER, generation INTEGER, body BLOB, PRIMARY KEY(stream, native))""")
            db.execute("CREATE INDEX event_cursor ON events (stream, stamp, native)")
            db.execute("CREATE TABLE cuts (horizon INTEGER PRIMARY KEY, proof BLOB)")
        return cls(path)

    def enroll_fixture(self, subject, resource):
        require(identifier(subject) and identifier(resource), "invalid-fixture")
        with database(self.path) as db:
            require(db.execute("SELECT active FROM barrier").fetchone()[0] == 0
                    and not db.execute("SELECT 1 FROM operations LIMIT 1").fetchone(), "fixture-enrollment-closed")
            db.execute("INSERT INTO fixture VALUES (?, ?, 1)", (subject, resource))

    def register(self, operation, action, subject, resource, actor, start_ms, *, reverses=None):
        require(action in ACTIONS and all(map(identifier, (operation, subject, resource, actor)))
                and type(start_ms) is int and start_ms >= 0
                and (reverses is None if action != "restore" else identifier(reverses)), "invalid-operation")
        with database(self.path) as db:
            _, requested, _ = read_status(db)
            existing = db.execute("SELECT 1 FROM operations WHERE operation = ?", (operation,)).fetchone()
            require(existing is None, "ambiguous-operation")
            require(db.execute("SELECT COUNT(*) FROM operations").fetchone()[0] < MAX_RECORDS,
                    "source-budget-exhausted")
            row = {"operation": operation, "action": action, "subject": subject, "resource": resource,
                   "actor": actor, "startMs": start_ms, "generation": requested + 1, "reverses": reverses}
            if action == "restore":
                previous = db.execute("SELECT effects.body, operations.body FROM effects JOIN operations USING(operation) "
                                      "WHERE operation = ?", (reverses,)).fetchone()
                require(previous is not None, "reversal-removal-unwitnessed")
                witness, removal = map(json.loads, previous)
                require(removal["action"] == "remove" and witness["outcome"] == "committed"
                        and witness["observedMs"] is not None and witness["observedMs"] <= start_ms
                        and removal["subject"] == subject and removal["resource"] == resource,
                        "reversal-removal-unwitnessed")
                self._require_unused_reversal(db, reverses)
            db.execute("INSERT INTO operations VALUES (?, ?, ?, 0)", (operation, row["generation"], encode(row)))

    def effect(self, operation, outcome, effect_ms):
        """Mutate authoritative fixture state and record its transaction outcome together."""
        require(outcome in OUTCOMES and type(effect_ms) is int, "invalid-outcome")
        with database(self.path) as db:
            row = self._pending(db, operation)
            require(effect_ms >= row["startMs"], "effect-time-invalid")
            require(db.execute("SELECT 1 FROM effects WHERE operation = ?", (operation,)).fetchone() is None,
                    "ambiguous-effect")
            before = after = None
            if row["action"] in ("remove", "restore"):
                target = (row["subject"], row["resource"])
                pending = db.execute("""SELECT 1 FROM effects
                    WHERE json_extract(CAST(body AS TEXT), '$.subject') = ?
                    AND json_extract(CAST(body AS TEXT), '$.resource') = ?
                    AND json_extract(CAST(body AS TEXT), '$.before') IS NOT NULL
                    AND json_extract(CAST(body AS TEXT), '$.outcome') = 'committed'
                    AND json_extract(CAST(body AS TEXT), '$.observedMs') IS NULL LIMIT 1""", target).fetchone()
                require(pending is None, "preceding-effect-unwitnessed")
                member = db.execute("SELECT member FROM fixture WHERE subject = ? AND resource = ?", target).fetchone()
                require(member is not None, "fixture-not-enrolled")
                before = after = bool(member[0])
                desired = row["action"] == "restore"
                if outcome == "committed":
                    if desired:
                        self._require_unused_reversal(db, row["reverses"])
                    require(before is not desired, "effect-transition-invalid")
                    after = desired
                    db.execute("UPDATE fixture SET member = ? WHERE subject = ? AND resource = ?", (after, *target))
                elif outcome == "no-effect":
                    require(before is desired, "effect-transition-invalid")
            elif outcome == "committed":
                target = (row["subject"], row["resource"])
                active = db.execute("SELECT 1 FROM sessions WHERE subject = ? AND resource = ?", target).fetchone()
                require(bool(active) == (row["action"] == "logout"), "session-transition-invalid")
                if row["action"] == "login":
                    db.execute("INSERT INTO sessions VALUES (?, ?)", target)
                else:
                    db.execute("DELETE FROM sessions WHERE subject = ? AND resource = ?", target)
            witness = {"operation": operation, "generation": row["generation"], "subject": row["subject"],
                       "resource": row["resource"], "outcome": outcome, "effectMs": effect_ms,
                       "observedMs": None, "before": before, "after": after}
            db.execute("INSERT INTO effects VALUES (?, ?, ?)", (operation, row["generation"], encode(witness)))

    def finish(self, operation, events=()):
        """Resolve registered work. Delayed writes keep the registered generation."""
        with database(self.path) as db:
            scope, _, _ = read_status(db)
            row = self._pending(db, operation)
            effect = db.execute("SELECT body FROM effects WHERE operation = ?", (operation,)).fetchone()
            require(effect is not None, "effect-unresolved")
            witness = json.loads(effect[0])
            for stream, kind, native, stamp in events:
                require(stream in STREAMS and identifier(native) and type(stamp) is int and stamp >= 0
                        and kind in (ACTIONS[row["action"]][1], ACTIONS[row["action"]][1] + "_ERROR"),
                        "invalid-event")
                if db.execute("SELECT 1 FROM events WHERE stream = ? AND native = ?", (stream, native)).fetchone():
                    db.execute("UPDATE barrier SET breached = 1")
                    # Keep the barrier poisoned across restarts even though this write is refused.
                    db.commit()
                    raise Refused("ambiguous-source-key")
                event = projection(scope, row, witness, stream, kind, native, stamp)
                db.execute("INSERT INTO events VALUES (?, ?, ?, ?, ?)",
                           (stream, native, stamp, row["generation"], encode(event)))
            db.execute("UPDATE operations SET done = 1 WHERE operation = ?", (operation,))

    def rotate(self):
        with database(self.path) as db:
            _, requested, _ = read_status(db)
            require(requested + 1 < MAX_RECORDS, "source-budget-exhausted")
            db.execute("UPDATE barrier SET active = active + 1")
            return requested + 1

    def seal(self, horizon):
        with database(self.path) as db:
            scope, requested, sealed = read_status(db)
            require(horizon == sealed + 1 and horizon <= requested, "common-cut-open")
            require(not db.execute("SELECT 1 FROM operations WHERE generation <= ? AND done = 0 LIMIT 1",
                                   (horizon,)).fetchone(), "producer-pending")
            if sealed >= 0:
                stored = db.execute("SELECT proof FROM cuts WHERE horizon = ?", (sealed,)).fetchone()
                prior, _ = self._build_cut(db, scope, sealed)
                require(stored is not None and json.loads(stored[0]) == prior, "source-reset-or-retention-loss")
            proof, _ = self._build_cut(db, scope, horizon)
            db.execute("INSERT INTO cuts VALUES (?, ?)", (horizon, encode(proof)))
            db.execute("UPDATE barrier SET sealed = ?", (horizon,))
            return proof

    @staticmethod
    def _build_cut(db, scope, horizon):
        return cut_proof(scope, horizon, operations_through(db, horizon),
                         effect_rows(db, horizon), pages_through(db, horizon))

    @staticmethod
    def _require_unused_reversal(db, link):
        committed = db.execute("""SELECT 1 FROM operations JOIN effects USING(operation)
            WHERE json_extract(CAST(operations.body AS TEXT), '$.reverses') = ?
            AND json_extract(CAST(effects.body AS TEXT), '$.outcome') = 'committed' LIMIT 1""", (link,)).fetchone()
        require(committed is None, "removal-already-reversed")

    @staticmethod
    def _pending(db, operation):
        _, _, sealed = read_status(db)
        row = db.execute("SELECT body, generation, done FROM operations WHERE operation = ?", (operation,)).fetchone()
        require(row is not None and row["generation"] > sealed and not row["done"], "producer-not-pending")
        return json.loads(row["body"])
