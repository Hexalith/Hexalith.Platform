"""Registry failure experiments. Only test databases under the disposable workspace."""

from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import registry
from registry import Interrupted, Rehearsal, digest, model, prep
from test_audit_model import timestamp


def coverage(run):
    # Synthetic positive control, deliberately unavailable in the default demonstration.
    return {"source": "fixture-policyMonitor", "scopeSha256": run["scope_pin"], "generation": 7,
            "fromUtc": timestamp(0), "throughUtc": timestamp(65), "simulatedComplete": True,
            "bindingSha256": model.rehearse(**run)["bindingSha256"]}


class RegistryTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name) / "fixture.sqlite"
        self.db = self.connect()
        registry.initialize(self.db)
        self.r = Rehearsal(self.db)
        self.other = self.connect()

    def connect(self):
        db = sqlite3.connect(self.path, timeout=0)
        self.addCleanup(db.close)
        return db

    def advance(self, limit=24):
        for n in range(limit):
            if n == 12:
                self.r.close_primary()
            self.r.perform(n)

    def state(self):
        return self.other.execute("SELECT generation,disposition,final_digest FROM control").fetchone()

    def assert_held(self, result):
        self.assertEqual(result["recordedOperations"], 24)
        for key in ("authorizationGranted", "storageChangesAuthorized", "issuanceAuthorized", "stage1Released",
                    "independentAuditCoverageVerified", "privilegedActivityVerified"):
            self.assertIs(result[key], False)

    def test_synthetic_positive_control_still_withholds_authority(self):
        self.advance()
        result = self.r.finish(simulated_coverage=coverage(self.r.run))
        self.assertEqual(result["syntheticOutcome"], "synthetic-only")
        self.assert_held(result)
        self.assertEqual(self.r.calls, list(range(24)))
        self.assertEqual(len(self.r.objects), 8)
        self.assertEqual(self.other.execute("SELECT sum(acknowledged) FROM journal").fetchone(), (24,))

    def test_identical_visible_traces_without_independent_guarantee_stay_held(self):
        # A separate mock provider records the change but omits both events from its feed.
        def experiment(change):
            provider = ["approved"]
            db = sqlite3.connect(":memory:")
            self.addCleanup(db.close)
            registry.initialize(db)
            worker = Rehearsal(db)
            for n in range(24):
                if n == 12:
                    worker.close_primary()
                if n == 15 and change:
                    provider.extend(("changed-by-owner", "approved"))
                worker.perform(n)
            result = worker.finish()
            return provider, db.execute("SELECT * FROM journal ORDER BY n").fetchall(), result

        clean, first, baseline = experiment(False)
        changed, second, omitted = experiment(True)
        self.assertNotEqual(clean, changed)
        self.assertEqual(clean[-1], changed[-1])
        self.assertEqual(first, second)
        self.assertEqual(omitted, baseline)
        self.assertEqual(omitted["syntheticOutcome"], "held-missing-coverage")
        self.assert_held(omitted)

    def test_intent_rollback_prevents_operation(self):
        with self.assertRaises(Interrupted):
            self.r.perform(0, fault="before_commit")
        self.assertEqual(self.r.calls, [])
        self.assertEqual(self.other.execute("SELECT count(*) FROM journal").fetchone(), (0,))

    def test_wrong_ack_prevents_operation(self):
        with self.assertRaises(prep.Refusal):
            self.r.perform(0, fault="wrong_intent_ack")
        self.assertEqual(self.r.calls, [])

    def test_ack_loss_survives_reopen_and_blocks_replay(self):
        with self.assertRaises(Interrupted):
            self.r.perform(0, fault="lost_intent_ack")
        self.db.close()
        reopened = Rehearsal(self.connect())
        for n in (0, 1):
            with self.assertRaises(prep.Refusal):
                reopened.perform(n)
        self.assertEqual(reopened.calls, [])
        self.assertEqual(self.r.calls, [])
        self.assertEqual(self.other.execute("SELECT result,acknowledged FROM journal").fetchone(), (None, 0))

    def test_effect_without_receipt_quarantines_run(self):
        with self.assertRaises(Interrupted):
            self.r.perform(0, fault="after_call")
        self.assertEqual(len(self.r.objects), 1)
        with self.assertRaises(prep.Refusal):
            self.r.confirm_recorded(0, digest(self.r._operation(0)))
        for n in (0, 1):
            with self.assertRaises(prep.Refusal):
                self.r.perform(n)
        self.assertEqual(self.r.calls, [0])

    def test_interrupted_result_rolls_back_atomically(self):
        with self.assertRaises(Interrupted):
            self.r.perform(0, fault="during_result")
        self.assertEqual(self.other.execute("SELECT version,txid,result FROM journal").fetchone(), (None,)*3)
        with self.assertRaises(prep.Refusal):
            self.r.perform(1)

    def test_reconcile_lost_result_ack_without_repeating_creation(self):
        with self.assertRaises(Interrupted):
            self.r.perform(0, fault="lost_result_ack")
        self.assertEqual(self.other.execute("SELECT version,acknowledged FROM journal").fetchone(), ("primary-0", 0))
        with self.assertRaises(prep.Refusal):
            self.r.perform(1)
        with self.assertRaises(prep.Refusal):
            self.r.confirm_recorded(0, digest("other"))
        pin = digest(self.r._operation(0))
        self.r.confirm_recorded(0, pin)
        with self.assertRaises(prep.Refusal):
            self.r.confirm_recorded(0, pin)
        self.r.perform(1)
        self.assertEqual(self.r.calls, [0, 1])

    def test_duplicate_or_out_of_order_delivery_does_not_invoke_worker(self):
        self.r.perform(0)
        for n in (0, 2, -1, True):
            with self.assertRaises(prep.Refusal):
                self.r.perform(n)
        self.assertEqual(self.r.calls, [0])

    def test_provider_transaction_reuse_blocks_progress(self):
        self.r.perform(0)
        self.r._operation(1)["txid"] = self.r._operation(0)["txid"]
        with self.assertRaises(prep.Refusal):
            self.r.perform(1)
        with self.assertRaises(prep.Refusal):
            self.r.perform(2)

    def test_reader_requires_exact_committed_bytes_and_version(self):
        self.r.perform(0)
        key = self.r._operation(0)["key"]
        version, raw, record = self.r.objects[key]
        self.r.objects[key] = ("different", raw, record)
        with self.assertRaises(prep.Refusal):
            self.r.perform(1)
        self.assertEqual(version, "primary-0")
        with self.assertRaises(prep.Refusal):
            self.r.perform(2)

    def test_reader_detects_altered_content(self):
        self.r.perform(0)
        key = self.r._operation(0)["key"]
        version, _, record = self.r.objects[key]
        self.r.objects[key] = (version, b"changed", record)
        with self.assertRaises(prep.Refusal):
            self.r.perform(1)

    def test_primary_must_close_before_seal(self):
        self.advance(12)
        with self.assertRaises(prep.Refusal):
            self.r.perform(12)
        self.r.run["evidence"]["primary"]["requests"].pop()
        with self.assertRaises(prep.Refusal):
            self.r.close_primary()
        self.assertEqual(len(self.r.calls), 12)

    def test_late_operation_cannot_start(self):
        with self.assertRaises(prep.Refusal):
            self.r.perform(0, at=timestamp(70))
        self.assertEqual(self.r.calls, [])

    def test_primary_checkpoint_must_arrive_before_seal(self):
        self.advance(12)
        self.r.run["checkpoints"]["primary"]["policy"]["receivedAtUtc"] = timestamp(35)
        self.r.close_primary()
        with self.assertRaises(prep.Refusal):
            self.r.perform(12)
        self.assertEqual(len(self.r.calls), 12)

    def test_record_tampering_blocks_next_intent(self):
        self.r.perform(0)
        with self.other:
            self.other.execute("UPDATE journal SET version='different' WHERE n=0")
        with self.assertRaises(prep.Refusal):
            self.r.perform(1)
        self.assertEqual(self.r.calls, [0])

    def test_privileged_change_during_operation_blocks_commit(self):
        original = self.r._simulate
        def intervening_change(n, intent):
            op = original(n, intent)
            registry.policy_change(self.other)
            return op
        with patch.object(self.r, "_simulate", intervening_change), self.assertRaises(prep.Refusal):
            self.r.perform(0)
        self.assertEqual(self.other.execute("SELECT result FROM journal").fetchone(), (None,))

    def test_reversed_policy_change_before_final_transaction_still_blocks(self):
        self.advance()
        certificate = coverage(self.r.run)
        original = self.r._primary
        def after_validation():
            primary = original()
            registry.policy_change(self.other)
            registry.policy_change(self.other)
            return primary
        with patch.object(self.r, "_primary", after_validation), self.assertRaises(prep.Refusal):
            self.r.finish(simulated_coverage=certificate)
        self.assertEqual(self.state(), (9, None, None))

    def test_second_writer_cannot_change_generation_inside_commit(self):
        self.advance()
        original = self.r._check_rows
        attempts = []
        def inside_transaction(count):
            with self.assertRaises(sqlite3.OperationalError) as err:
                registry.policy_change(self.other)
            attempts.append(err.exception.sqlite_errorcode)
            return original(count)
        with patch.object(self.r, "_check_rows", inside_transaction):
            self.assert_held(self.r.finish(simulated_coverage=coverage(self.r.run)))
        self.assertEqual(attempts, [sqlite3.SQLITE_BUSY])
        self.assertEqual(self.state()[:2], (7, "synthetic-only"))

    def test_partial_late_or_wrong_source_evidence(self):
        self.advance()
        for change in ({"throughUtc": timestamp(64)}, {"source": "fixture-owner"},
                       {"bindingSha256": digest("other")}, {"simulatedComplete": 1}, {"generation": 8}):
            with self.subTest(change=change), self.assertRaises(prep.Refusal):
                self.r.finish(simulated_coverage={**coverage(self.r.run), **change})
        with self.assertRaises(prep.Refusal):
            self.r.finish(simulated_coverage=coverage(self.r.run), at=timestamp(70))
        self.r.run["checkpoints"]["seal"]["requests"]["receivedAtUtc"] = timestamp(66)
        with self.assertRaises(prep.Refusal):
            self.r.finish()
        self.assertEqual(self.state(), (7, None, None))

    def test_atomic_disposition_rollback(self):
        self.advance()
        with self.assertRaises(Interrupted):
            self.r.finish(fault="rollback")
        self.assertEqual(self.state(), (7, None, None))

    def test_lost_final_ack_cannot_replace_disposition(self):
        self.advance()
        with self.assertRaises(Interrupted):
            self.r.finish(fault="lost_final_ack")
        before = self.state()
        self.assertEqual(before[1], "held-missing-coverage")
        self.assertEqual(len(before[2]), 64)
        with self.assertRaises(prep.Refusal):
            self.r.finish(simulated_coverage=coverage(self.r.run))
        self.assertEqual(self.state(), before)


if __name__ == "__main__":
    unittest.main()
