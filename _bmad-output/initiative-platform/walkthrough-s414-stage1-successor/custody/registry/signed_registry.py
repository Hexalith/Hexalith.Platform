"""One disposable SQLite effect plane and disposition guard for signed fixture evidence."""

from dataclasses import dataclass
from datetime import datetime

import registry
from registry import Interrupted, Rehearsal, digest, prep, require, transaction
import signed_audit as audit


@dataclass(frozen=True)
class Guard:
    authority: str
    valid_from: datetime
    expires: datetime


def initialize(db, pins, clock):
    registry.initialize(db)
    controls = next(stream for stream in pins.source_streams if stream.name == "policy")
    with transaction(db):
        db.execute("""CREATE TABLE authority (
            id INTEGER PRIMARY KEY CHECK(id=1), role TEXT NOT NULL, position INTEGER NOT NULL,
            head TEXT NOT NULL, configuration TEXT NOT NULL, primary_proof TEXT,
            clock_identity TEXT NOT NULL)""")
        db.execute("INSERT INTO authority VALUES(1, ?, ?, ?, ?, NULL, ?)",
                   (controls.signer.role, controls.position, controls.head, "approved", clock.identity))
        db.execute("""CREATE TABLE provider_objects (
            object_key TEXT PRIMARY KEY, version TEXT NOT NULL, raw BLOB NOT NULL,
            version_record TEXT NOT NULL)""")
        db.execute("""CREATE TABLE terminal_hold (
            id INTEGER PRIMARY KEY CHECK(id=1), phase TEXT NOT NULL, reason TEXT NOT NULL,
            proof BLOB NOT NULL)""")
        db.execute("""CREATE TABLE disposition (
            id INTEGER PRIMARY KEY CHECK(id=1), commitment TEXT NOT NULL UNIQUE,
            payload BLOB NOT NULL, acknowledgement_checked_at TEXT)""")


def change_control(db, actor, path, configuration, when):
    """A committed change advances the authoritative head even when it restores earlier state."""
    with transaction(db):
        pending = db.execute(
            "SELECT payload FROM disposition WHERE acknowledgement_checked_at IS NULL").fetchone()
        if pending is not None:
            expires = prep.parse_utc(prep.object_json(pending[0])["acknowledgeBeforeUtc"])
            prep.require(expires <= when, "fixture control change fenced while awaiting durable acknowledgement")
        position, head, before = db.execute(
            "SELECT position,head,configuration FROM authority WHERE id=1").fetchone()
        generation = db.execute("SELECT generation FROM control WHERE id=1").fetchone()[0] + 1
        event = {"position": position + 1, "record": {"actor": actor, "path": path, "before": before,
                 "after": configuration, "generation": generation, "atUtc": prep.utc(when)}}
        db.execute("UPDATE authority SET position=?,head=?,configuration=? WHERE id=1",
                   (position + 1, audit.advance(head, [event]), configuration))
        db.execute("UPDATE control SET generation=? WHERE id=1", (generation,))
    return event


class SignedRehearsal(Rehearsal):
    def __init__(self, db, pins, clock):
        super().__init__(db)
        self.pins = pins
        self.clock = clock
        self._inline_confirmation = None

    def _active(self):
        self._check_run()
        return super()._active()

    def _check_run(self):
        (identity,) = self.db.execute("SELECT clock_identity FROM authority WHERE id=1").fetchone()
        prep.require(identity == self.clock.identity, "fixture clock identity changed")
        prep.require(self.db.execute("SELECT 1 FROM terminal_hold WHERE id=1").fetchone() is None,
                     "fixture run held by authenticated control contradiction")

    def _progress_time(self):
        self._check_run()
        now = self.clock.read(self.pins.max_uncertainty)
        require(now + self.clock.uncertainty < audit.deadline(self.run, self.pins))
        return now

    def _simulate(self, n, intent):
        # The provider effect commits separately and survives loss of its journal outcome.
        with transaction(self.db):
            self._active()
            self.objects = {key: (version, raw, record) for key, version, raw, record in self.db.execute(
                "SELECT object_key,version,raw,version_record FROM provider_objects")}
            op = super()._simulate(n, intent)
            if op["action"] == "PutObject":
                key = intent["key"]
                self.db.execute("INSERT INTO provider_objects VALUES (?, ?, ?, ?)", (key, *self.objects[key]))
        return op

    def _latch_hold(self, contradiction):
        with transaction(self.db):
            self.db.execute("INSERT INTO terminal_hold VALUES (1, ?, ?, ?) ON CONFLICT(id) DO NOTHING",
                            (contradiction.phase, str(contradiction), audit.candidate.encoded(contradiction.proof)))

    def perform(self, n, *, fault=None):
        now = self._progress_time()
        self._inline_confirmation = n
        try:
            super().perform(n, fault=fault, at=prep.utc(now))
        finally:
            self._inline_confirmation = None

    def confirm_recorded(self, n, result_pin):
        require(self._inline_confirmation is not None and n == self._inline_confirmation)
        super().confirm_recorded(n, result_pin)

    def close_primary(self, challenges, evidence):
        self._progress_time()
        try:
            signed = audit.verify_primary(self.run, self.pins, challenges, evidence, self.clock)
        except audit.ControlContradiction as contradiction:
            self._latch_hold(contradiction)
            raise
        with transaction(self.db):
            require(self._active() is None)
            self._check_rows(self.primary_count)
            self.db.execute("UPDATE authority SET primary_proof=? WHERE id=1", (signed,))
            self.db.execute("UPDATE control SET primary_digest=? WHERE id=1", (self._primary(),))

    def recover_outcome(self, n, source, custody):
        """Authenticate an exact already committed outcome before marking it acknowledged."""
        now = self._progress_time()
        signers = audit.checked_sources(self.run, self.pins)
        intent, op = self._intent(n), self._operation(n)
        observed = prep.parse_utc(op["atUtc"])
        expected = {**audit.scope_binding(self.run, self.pins), "intent": digest(intent),
                    "protectedId": dict(self.pins.operation_ids)[op["txid"]], "txid": op["txid"],
                    "version": op["version"], "outcome": digest(op), "observedAtUtc": op["atUtc"]}
        audit.trust.matches(audit.authenticate(source, signers["operations"].signer, "outcome", observed, now),
                            expected, "protected outcome mismatch")
        try:
            durable = prep.parse_utc(custody["payload"]["durableAtUtc"])
        except (KeyError, TypeError):
            require(False)
        require(observed <= durable and durable - observed <= self.pins.max_lag)
        audit.trust.matches(audit.authenticate(custody, self.pins.custody, "outcome-custody", durable, now),
                            {"sourceSha256": digest(source), "store": self.pins.audit_store,
                             "durableAtUtc": prep.utc(durable)}, "outcome acknowledgement mismatch")
        super().confirm_recorded(n, digest(op))

    def _check_guard(self, guard, evidence):
        role, position, head = self.db.execute("SELECT role,position,head FROM authority WHERE id=1").fetchone()
        now = self.clock.read(self.pins.max_uncertainty)
        margin = self.clock.uncertainty
        require(guard is not None and guard.authority == role and (position, head) == evidence["controlHead"])
        require(guard.valid_from <= prep.parse_utc(evidence["controlThroughUtc"]) <= now - margin)
        require(now + margin < min(guard.expires, audit.deadline(self.run, self.pins)))
        return now

    def finish(self, *, challenges=None, proofs=None, audit_version=None, guard=None, fault=None):
        require(fault in (None, "rollback", "lost-disposition-ack"))
        self._check_run()
        if proofs is None:
            count = self.db.execute("SELECT count(*) FROM journal WHERE acknowledged=1").fetchone()[0]
            return {**registry.held("held-missing-coverage", count), "liveAcceptance": False}
        self._progress_time()
        try:
            evidence = audit.verify(self.run, self.pins, challenges, proofs, audit_version, self.clock)
        except audit.ControlContradiction as contradiction:
            self._latch_hold(contradiction)
            raise
        with transaction(self.db):
            require(self._active() == self._primary())
            (primary,) = self.db.execute("SELECT primary_proof FROM authority WHERE id=1").fetchone()
            require(primary == evidence["primaryProofSha256"])
            rows = self._check_rows(len(self.plan))
            checked_at = self._check_guard(guard, evidence)
            acknowledge_before = min(guard.expires, audit.deadline(self.run, self.pins))
            payload = {**audit.scope_binding(self.run, self.pins), "rowsSha256": rows,
                       "proofSha256": evidence["signedProofSha256"],
                       "controlHead": list(evidence["controlHead"]), "preCommitCheckedAtUtc": prep.utc(checked_at),
                       "acknowledgeBeforeUtc": prep.utc(acknowledge_before)}
            commitment = digest(payload)
            self.db.execute("INSERT INTO disposition (id, commitment, payload) VALUES (1, ?, ?)",
                            (commitment, audit.candidate.encoded(payload)))
            changed = self.db.execute(
                """UPDATE control SET disposition='synthetic-only', final_digest=?
                   WHERE id=1 AND disposition IS NULL AND generation=?""",
                (commitment, self.run["scope"]["generation"]))
            require(changed.rowcount == 1)
            if fault == "rollback":
                raise Interrupted()
            require(self._check_guard(guard, evidence) == checked_at)
        if fault == "lost-disposition-ack":
            raise Interrupted(commitment)
        return self._result(commitment, acknowledge=True)

    def recover_disposition(self, commitment):
        """Read the exact protected commit for incident review without reissuing any effect."""
        return self._result(commitment)

    def _result(self, commitment, *, acknowledge=False):
        row = self.db.execute(
            """SELECT d.payload FROM disposition d JOIN control c ON c.final_digest=d.commitment
               WHERE d.id=1 AND d.commitment=? AND c.disposition='synthetic-only'""", (commitment,)).fetchone()
        require(row is not None)
        payload = prep.object_json(row[0])
        require(digest(payload) == commitment and
                all(payload[key] == value for key, value in audit.scope_binding(self.run, self.pins).items()))
        eligible = acknowledge and self._acknowledge(commitment, payload)
        state = "synthetic-only" if eligible else "held-acknowledgement-unavailable"
        return {**registry.held(state, len(self.plan)), "liveAcceptance": False,
                "dispositionSha256": commitment, "protectedCommit": payload}

    def _acknowledge(self, commitment, payload):
        expires = prep.parse_utc(payload["acknowledgeBeforeUtc"])
        observed = self.clock.read(self.pins.max_uncertainty)
        if observed + self.clock.uncertainty >= expires:
            return False
        with transaction(self.db):
            self._check_run()
            checked = self.clock.read(self.pins.max_uncertainty)
            head = self.db.execute("SELECT position, head FROM authority WHERE id=1").fetchone()
            if checked + self.clock.uncertainty >= expires or list(head) != payload["controlHead"]:
                return False
            changed = self.db.execute("""UPDATE disposition SET acknowledgement_checked_at=?
                WHERE id=1 AND commitment=? AND acknowledgement_checked_at IS NULL""", (prep.utc(checked), commitment))
            require(changed.rowcount == 1)
        durable = self.clock.read(self.pins.max_uncertainty)
        return durable + self.clock.uncertainty < expires
