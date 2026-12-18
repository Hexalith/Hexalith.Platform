"""Signed evidence decisions at a disposable SQLite transaction boundary."""

from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import registry
from registry import Interrupted, digest, prep
import signed_registry as signed
from signed_fixture import Fixture, at


class SignedRegistryTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture(self)
        self.f.clock.now = self.f.clock.last = at(0)
        work = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(work) / "registry.sqlite"
        self.db = self.connect()
        signed.initialize(self.db, self.f.pins, self.f.clock)
        self.other = self.connect()
        self.r = signed.SignedRehearsal(self.db, self.f.pins, self.f.clock)
        self.guard = signed.Guard("control-source", at(64), at(69))

    def connect(self):
        db = sqlite3.connect(self.path, timeout=0)
        self.addCleanup(db.close)
        return db

    def perform(self, index, **kwargs):
        self.f.clock.now = prep.parse_utc(self.r._operation(index)["atUtc"])
        self.r.perform(index, **kwargs)

    def advance(self):
        for index in range(len(self.r.plan)):
            if index == self.r.primary_count:
                self.f.clock.now = at(32)
                self.r.close_primary(self.f.challenges["primary"], self.f.proofs["primary"])
            self.perform(index)
        self.f.clock.now = at(67)

    def finish(self, **kwargs):
        arguments = {"challenges": self.f.challenges, "proofs": self.f.proofs,
                     "audit_version": self.f.audit_version, "guard": self.guard, **kwargs}
        return self.r.finish(**arguments)

    def control_change(self, configuration="changed"):
        return signed.change_control(self.other, "fixture-owner", "bucket-policy", configuration, self.f.clock.now)

    def count_dispositions(self):
        return self.other.execute("SELECT count(*) FROM disposition").fetchone()[0]

    def assert_flags(self, result):
        for name in ("independentAuditCoverageVerified", "privilegedActivityVerified", "authorizationGranted",
                     "storageChangesAuthorized", "issuanceAuthorized", "stage1Released", "liveAcceptance"):
            self.assertIs(result[name], False)

    def test_signed_clean_disposition_exactly_once(self):
        self.advance()
        result = self.finish()
        self.assertEqual(result["syntheticOutcome"], "synthetic-only")
        self.assertEqual(digest(result["protectedCommit"]), result["dispositionSha256"])
        self.assertEqual(self.r.calls, list(range(24)))
        self.assert_flags(result)
        with self.assertRaises(prep.Refusal):
            self.finish()
        self.assertEqual(self.count_dispositions(), 1)

    def test_hidden_reversal_yields_same_trace_and_ending_state_without_coverage(self):
        self.advance()
        existing_rows = self.other.execute("SELECT * FROM journal ORDER BY n").fetchall()
        def legacy_run(reversal):
            with sqlite3.connect(":memory:") as db:
                self.addCleanup(db.close)
                registry.initialize(db)
                worker = registry.Rehearsal(db)
                external = ["approved"]
                for n in range(24):
                    if n == 12:
                        worker.close_primary()
                    if reversal and n == 15:
                        external.extend(("owner-change", "approved"))
                    worker.perform(n)
                return external, db.execute("SELECT * FROM journal ORDER BY n").fetchall(), worker.finish()

        normal, reversed_run = legacy_run(False), legacy_run(True)
        self.assertNotEqual(normal[0], reversed_run[0])
        self.assertEqual(normal[0][-1], reversed_run[0][-1])
        self.assertEqual(normal[1], reversed_run[1])
        self.assertEqual(existing_rows, normal[1])
        self.assertEqual(normal[2], reversed_run[2])
        result = self.r.finish()
        self.assertEqual(result["syntheticOutcome"], "held-missing-coverage")
        self.assert_flags(result)
        self.assertEqual(self.count_dispositions(), 0)

    def test_verified_primary_required_before_audit_deposit(self):
        for n in range(self.r.primary_count):
            self.perform(n)
        self.f.clock.now = at(31)
        with self.assertRaises(prep.Refusal):
            self.r.close_primary(self.f.challenges["primary"], self.f.proofs["primary"])
        with self.assertRaises(prep.Refusal):
            self.perform(self.r.primary_count)
        self.assertEqual(self.r.calls, list(range(self.r.primary_count)))

    def test_change_and_reversal_after_verification_before_guard_blocks(self):
        self.advance()
        verify = signed.audit.verify
        def intervening(*args):
            evidence = verify(*args)
            self.control_change()
            self.control_change("approved")
            return evidence
        with patch.object(signed.audit, "verify", intervening), self.assertRaises(prep.Refusal):
            self.finish()
        self.assertEqual(self.other.execute("SELECT configuration FROM authority").fetchone(), ("approved",))
        self.assertEqual(self.other.execute("SELECT generation FROM control").fetchone(), (9,))
        self.assertEqual(self.count_dispositions(), 0)

    def test_competing_change_while_disposition_is_written_waits_until_after_commit(self):
        self.advance()
        check = self.r._check_guard
        attempts = []
        def inside(guard, evidence):
            if self.db.execute("SELECT count(*) FROM disposition").fetchone() == (1,):
                with self.assertRaises(sqlite3.OperationalError) as err:
                    self.control_change()
                attempts.append(err.exception.sqlite_errorcode)
            return check(guard, evidence)
        with patch.object(self.r, "_check_guard", inside):
            result = self.finish()
        self.assertEqual(attempts, [sqlite3.SQLITE_BUSY])
        self.control_change()
        self.assertEqual(self.other.execute("SELECT configuration FROM authority").fetchone(), ("changed",))
        self.assertEqual(self.r.recover_disposition(result["dispositionSha256"])["protectedCommit"],
                         result["protectedCommit"])
        with self.assertRaises(prep.Refusal):
            self.finish()
        self.assertEqual(self.count_dispositions(), 1)

    def test_control_changes_stay_fenced_between_commit_and_acknowledgement(self):
        self.advance()
        read = self.f.clock.read
        attempts = []

        def during_acknowledgement(limit):
            if not self.db.in_transaction and self.count_dispositions() and not attempts:
                for path in ("bucket-policy", "emergency-recovery"):
                    with self.assertRaisesRegex(prep.Refusal, "awaiting durable acknowledgement"):
                        signed.change_control(self.other, "fixture-owner", path, "changed", self.f.clock.now)
                    attempts.append(path)
            return read(limit)

        with patch.object(self.f.clock, "read", during_acknowledgement):
            result = self.finish()

        self.assertEqual(attempts, ["bucket-policy", "emergency-recovery"])
        self.assertEqual(result["syntheticOutcome"], "synthetic-only")
        self.assertEqual(self.other.execute("SELECT acknowledgement_checked_at FROM disposition").fetchone(),
                         (prep.utc(at(67)),))
        self.assert_flags(result)
        self.control_change()
        self.assertEqual(self.other.execute("SELECT configuration FROM authority").fetchone(), ("changed",))

    def test_lost_ack_keeps_control_fenced_after_reopen_until_expiry(self):
        self.advance()
        with self.assertRaises(Interrupted) as interrupted:
            self.finish(fault="lost-disposition-ack")

        self.db.close()
        reopened = signed.SignedRehearsal(self.connect(), self.f.pins, self.f.clock)
        self.f.clock.now = at(68)
        result = reopened.recover_disposition(interrupted.exception.args[0])
        self.assertEqual(result["syntheticOutcome"], "held-acknowledgement-unavailable")
        self.assert_flags(result)
        with self.assertRaisesRegex(prep.Refusal, "awaiting durable acknowledgement"):
            self.control_change()

        self.f.clock.now = at(69)
        self.control_change()
        self.assertEqual(self.other.execute("SELECT acknowledgement_checked_at FROM disposition").fetchone(), (None,))
        self.assertEqual(self.count_dispositions(), 1)

    def test_acknowledgement_commit_crossing_expiry_stays_held(self):
        self.advance()
        transaction = signed.transaction

        @contextmanager
        def delayed_acknowledgement_commit(db):
            with transaction(db):
                yield
                row = db.execute("SELECT acknowledgement_checked_at FROM disposition").fetchone()
                if row == (prep.utc(at(67)),):
                    self.assertEqual(self.other.execute(
                        "SELECT acknowledgement_checked_at FROM disposition").fetchone(), (None,))
                    self.f.clock.now = at(69)

        with patch.object(signed, "transaction", delayed_acknowledgement_commit):
            result = self.finish()

        self.assertEqual(self.f.clock.now, at(69))
        self.assertEqual(result["syntheticOutcome"], "held-acknowledgement-unavailable")
        self.assertEqual(result["protectedCommit"]["acknowledgeBeforeUtc"], prep.utc(at(69)))
        self.assertEqual(self.count_dispositions(), 1)
        self.assert_flags(result)

    def test_missing_wrong_or_insufficient_guard_lease(self):
        self.advance()
        for guard in (None, replace(self.guard, authority="fixture-owner"),
                      replace(self.guard, expires=at(67)), replace(self.guard, valid_from=at(66))):
            with self.subTest(guard=guard), self.assertRaises(prep.Refusal):
                self.finish(guard=guard)
        self.assertEqual(self.count_dispositions(), 0)

    def test_rollback_leaves_no_disposition_and_retry_has_one(self):
        self.advance()
        with self.assertRaises(Interrupted):
            self.finish(fault="rollback")
        self.assertEqual(self.count_dispositions(), 0)
        self.finish()
        self.assertEqual(self.count_dispositions(), 1)
        self.assertEqual(self.r.calls, list(range(24)))

    def test_signer_or_clock_deadline_while_writing_rolls_back(self):
        self.advance()
        check = self.r._check_guard
        for reason in ("signer", "clock"):
            pins = self.r.pins
            if reason == "signer":
                self.r.pins = replace(pins, custody=replace(pins.custody, expires=at(68)))
            def late(guard, evidence):
                if self.db.execute("SELECT count(*) FROM disposition").fetchone() == (1,):
                    self.f.clock.now = at(69 if reason == "clock" else 68)
                return check(guard, evidence)
            with self.subTest(reason=reason), patch.object(self.r, "_check_guard", late):
                with self.assertRaises(prep.Refusal):
                    self.finish()
            self.assertEqual(self.count_dispositions(), 0)
            self.r.pins = pins

    def test_lost_disposition_ack_recovers_exact_commit_after_expiry_without_retry(self):
        self.advance()
        with self.assertRaises(Interrupted) as lost:
            self.finish(fault="lost-disposition-ack")
        self.assertEqual(self.count_dispositions(), 1)
        self.f.clock.now = at(75)
        reopened = signed.SignedRehearsal(self.connect(), self.f.pins, signed.audit.Clock(at(1)))
        commitment = lost.exception.args[0]
        with self.assertRaises(prep.Refusal):
            reopened.recover_disposition(digest("different"))
        result = reopened.recover_disposition(commitment)
        self.assertEqual(result["syntheticOutcome"], "held-acknowledgement-unavailable")
        self.assertEqual(digest(result["protectedCommit"]), commitment)
        self.assertEqual(reopened.calls, [])
        self.assertEqual(self.r.calls, list(range(24)))
        self.assert_flags(result)

    def outcome_documents(self, **changes):
        op = self.r._operation(0)
        payload = {**signed.audit.scope_binding(self.r.run, self.f.pins), "intent": digest(self.r._intent(0)),
                   "txid": op["txid"], "version": op["version"], "outcome": digest(op),
                   "observedAtUtc": op["atUtc"], "protectedId": self.f.ids[op["txid"]], **changes}
        source = self.f.sign("protected-observer", "outcome", payload)
        custody = self.f.sign("audit-custody", "outcome-custody", {
            "sourceSha256": digest(source), "store": self.f.pins.audit_store, "durableAtUtc": prep.utc(at(3))})
        return source, custody

    def test_recover_exact_committed_outcome_without_reissuing_effect(self):
        with self.assertRaises(Interrupted):
            self.perform(0, fault="lost_result_ack")
        self.db.close()
        self.f.clock.now = at(3)
        reopened = signed.SignedRehearsal(self.connect(), self.f.pins, self.f.clock)
        for instance in (self.r, reopened):
            with self.assertRaises(prep.Refusal):
                instance.confirm_recorded(0, digest(instance._operation(0)))
        for field in ("version", "txid", "intent", "outcome", "protectedId"):
            with self.subTest(field=field), self.assertRaises(prep.Refusal):
                reopened.recover_outcome(0, *self.outcome_documents(**{field: "different"}))
        reopened.recover_outcome(0, *self.outcome_documents())
        with self.assertRaises(prep.Refusal):
            reopened.recover_outcome(0, *self.outcome_documents())
        self.assertEqual(self.other.execute("SELECT acknowledged FROM journal").fetchone(), (1,))
        self.assertEqual(reopened.calls, [])
        self.assertEqual(self.r.calls, [0])
        self.assertEqual(self.other.execute("SELECT count(*) FROM provider_objects").fetchone(), (1,))
        reopened.perform(1)
        self.assertEqual(reopened.calls, [1])
        self.assertEqual(self.other.execute("SELECT version,acknowledged FROM journal WHERE n=1").fetchone(),
                         ("primary-0", 1))
        self.assertEqual(self.other.execute("SELECT count(*) FROM provider_objects").fetchone(), (1,))

    def test_lost_intent_ack_and_external_effect_without_committed_outcome_are_quarantined(self):
        for fault in ("lost_intent_ack", "after_call", "during_result"):
            with self.subTest(fault=fault):
                db = sqlite3.connect(":memory:")
                self.addCleanup(db.close)
                clock = signed.audit.Clock(at(2))
                signed.initialize(db, self.f.pins, clock)
                worker = signed.SignedRehearsal(db, self.f.pins, clock)
                with self.assertRaises(Interrupted):
                    worker.perform(0, fault=fault)
                reopened = signed.SignedRehearsal(db, self.f.pins, clock)
                with self.assertRaises(prep.Refusal):
                    reopened.perform(0)
                clock.now = at(3)
                with self.assertRaises(prep.Refusal):
                    reopened.recover_outcome(0, *self.outcome_documents())
                clock.now = at(4)
                with self.assertRaises(prep.Refusal):
                    reopened.perform(1)
                self.assertEqual(reopened.calls, [])
                self.assertEqual(worker.calls, [] if fault == "lost_intent_ack" else [0])
                self.assertEqual(db.execute("SELECT result,acknowledged FROM journal").fetchone(), (None, 0))

    def test_late_commit_acknowledgement_stays_held_with_protected_commit(self):
        self.advance()
        read = self.f.clock.read
        def late_read(limit):
            if not self.db.in_transaction and self.count_dispositions():
                self.f.clock.now = at(69)
            return read(limit)
        with patch.object(self.f.clock, "read", late_read):
            result = self.finish()
        self.assertEqual(result["syntheticOutcome"], "held-acknowledgement-unavailable")
        self.assert_flags(result)
        self.assertEqual(self.count_dispositions(), 1)

    def test_reopening_with_replacement_clock_cannot_resume_expired_run(self):
        self.advance()
        self.f.clock.now = at(69)
        with self.assertRaises(prep.Refusal):
            self.finish()
        reopened = signed.SignedRehearsal(self.connect(), self.f.pins, signed.audit.Clock(at(67)))
        for progress in (lambda: reopened.perform(0),
                         lambda: reopened.close_primary(self.f.challenges["primary"], self.f.proofs["primary"]),
                         lambda: reopened.recover_outcome(0, *self.outcome_documents()),
                         lambda: reopened.finish(challenges=self.f.challenges, proofs=self.f.proofs,
                                                 audit_version=self.f.audit_version, guard=self.guard)):
            with self.assertRaisesRegex(prep.Refusal, "fixture clock identity changed"):
                progress()
        self.assertEqual(reopened.calls, [])
        self.assertEqual(self.count_dispositions(), 0)

    def test_commit_crossing_shorter_guard_expiry_while_other_deadlines_are_live(self):
        self.advance()
        transaction = signed.transaction
        @contextmanager
        def delayed_commit(db):
            with transaction(db):
                yield
                self.assertEqual(db.execute("SELECT count(*) FROM disposition").fetchone(), (1,))
                self.assertEqual(self.count_dispositions(), 0)
                self.f.clock.now = at(68)

        with patch.object(signed, "transaction", delayed_commit):
            result = self.finish(guard=replace(self.guard, expires=at(68)))
        self.assertLess(self.f.clock.now, signed.audit.deadline(self.r.run, self.f.pins))
        self.assertEqual(result["syntheticOutcome"], "held-acknowledgement-unavailable")
        self.assertEqual(result["protectedCommit"]["preCommitCheckedAtUtc"], prep.utc(at(67)))
        self.assertEqual(self.r.recover_disposition(result["dispositionSha256"])["protectedCommit"],
                         result["protectedCommit"])
        self.assertEqual(self.count_dispositions(), 1)
        self.assert_flags(result)

    def test_authenticated_contradiction_is_retained_and_latches_terminal_hold(self):
        self.advance()
        def reverse_policy(rows):
            rows.extend({"position": 23 + i, "record": {"actor": "fixture-owner", "path": "bucket-policy",
                         "generation": 7 + i, "atUtc": prep.utc(at(50 + i)), "after": state}}
                        for i, state in ((1, "intervening"), (2, "approved")))

        contradictory = self.f.build({("seal", "policy"): reverse_policy})
        with self.assertRaises(signed.audit.ControlContradiction) as exception:
            self.finish(proofs=contradictory)
        phase, reason, raw = self.other.execute("SELECT phase,reason,proof FROM terminal_hold").fetchone()
        self.assertEqual((phase, reason), ("seal", str(exception.exception)))
        self.assertEqual(raw, signed.audit.candidate.encoded(contradictory["seal"]["policy"]))

        reopened = signed.SignedRehearsal(self.connect(), self.f.pins, self.f.clock)
        with self.assertRaisesRegex(prep.Refusal, "held by authenticated control contradiction"):
            reopened.finish(challenges=self.f.challenges, proofs=self.f.proofs,
                            audit_version=self.f.audit_version, guard=self.guard)
        self.assertEqual(self.other.execute("SELECT phase,reason,proof FROM terminal_hold").fetchone(),
                         (phase, reason, raw))
        self.assertEqual(self.count_dispositions(), 0)
