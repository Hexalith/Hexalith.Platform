"""Authenticated cutoff, delivery, correlation and retention checks on public fixtures."""

from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
import unittest
from unittest.mock import patch

import signed_audit as proof
from audit_model import prep
from signed_fixture import Fixture, at, timestamp
from test_audit_model import checkpoint, make_scope


class SignedAuditTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture(self)

    def rejected(self):
        self.f.audit_version = self.f.audit_record()
        with self.assertRaises(prep.Refusal):
            self.f.verify()

    def resign(self, phase, name, field, value):
        f = self.f
        stream = next(s for s in f.pins.source_streams if s.name == name)
        item = f.proofs[phase][name]
        changed = {**item["source"]["payload"], field: value}
        item["source"] = f.sign(stream.signer.role, "cutoff", changed)
        ack = item["custody"]["payload"]
        ack = proof.acknowledgement_payload(item["source"], item["records"], f.pins.audit_store,
                                            prep.parse_utc(ack["receivedAtUtc"]),
                                            prep.parse_utc(ack["durableAtUtc"]))
        item["custody"] = f.sign(f.pins.custody.role, "custody", ack)

    def test_complete_run_and_signed_quiet_intervals(self):
        result = self.f.verify()
        self.assertTrue(result["syntheticConsistency"])
        self.assertEqual(result["transactions"], 24)
        self.assertEqual(result["controlHead"][0], 23)
        for phase in proof.legacy.PHASES:
            entry = self.f.proofs[phase]["policy"]["source"]["payload"]
            self.assertEqual(entry["eventCount"], 0)
            self.assertEqual(entry["startHead"], entry["endHead"])
        for flag, value in result.items():
            if flag.endswith(("Verified", "Authorized", "Granted", "Released", "Acceptance")):
                self.assertIs(value, False)

    def test_proof_pins_bind_scope_partition_epoch_continuity_nonce_digest_and_timing(self):
        original = deepcopy(self.f.proofs)
        entry = original["seal"]["policy"]["source"]["payload"]
        for field, value in (("nonce", "stale"), ("epoch", 6), ("stream", "requests"),
                             ("partition", "unregistered"), ("startPosition", 0), ("endPosition", 0),
                             ("startHead", "wrong"), ("endHead", "wrong"), ("eventsSha256", "wrong"),
                             ("eventCount", 1), ("run", "fixture-other"), ("target", "fixture-other"),
                             ("policy", "wrong"), ("generation", 8), ("scopeSha256", "wrong"),
                             ("fromUtc", timestamp(31)), ("throughUtc", timestamp(64)),
                             ("challengeAtUtc", timestamp(20)), ("drainedThroughCutoff", False)):
            self.assertNotEqual(entry[field], value)
            with self.subTest(field=field):
                self.f.proofs = deepcopy(original)
                self.resign("seal", "policy", field, value)
                self.rejected()

    def test_fresh_challenge_defeats_replay_of_zero_event_interval(self):
        challenge = self.f.challenges["primary"]["policy"]
        self.f.challenges["primary"]["policy"] = replace(challenge, nonce="new-verifier-nonce")
        self.rejected()

    def test_no_unsigned_or_wrong_role_cutoff_or_acknowledgement(self):
        baseline = deepcopy(self.f.proofs)
        for role, part, purpose in (("protected-observer", "source", "cutoff"),
                                    ("control-source", "custody", "custody"),
                                    ("audit-custody", "custody", "outcome-custody")):
            with self.subTest(role=role, part=part, purpose=purpose):
                self.f.proofs = deepcopy(baseline)
                item = self.f.proofs["primary"]["policy"]
                item[part] = self.f.sign(role, purpose, item[part]["payload"])
                self.rejected()
        self.f.proofs = deepcopy(baseline)
        del self.f.proofs["primary"]["policy"]["custody"]
        self.rejected()

    def test_no_gaps_duplicates_last_event_loss_or_omitted_partition(self):
        baseline = deepcopy(self.f.proofs)
        for phase in proof.legacy.PHASES:
            for index in (3, -1):
                with self.subTest(phase=phase, index=index):
                    self.f.proofs = deepcopy(baseline)
                    self.f.proofs[phase]["requests"]["records"].pop(index)
                    self.rejected()
            self.f.proofs = self.f.build({(phase, "operations"): lambda rows: rows.insert(1, rows[1])})
            self.rejected()
            self.f.proofs = deepcopy(baseline)
            del self.f.proofs[phase]["policy"]
            self.rejected()

    def test_delivery_delay_interruption_unexpected_destination_and_false_ack(self):
        baseline = deepcopy(self.f.proofs)
        for phase, end in (("primary", 30), ("seal", 60)):
            for change in ({"receivedAtUtc": timestamp(end + 5), "durableAtUtc": timestamp(end + 6)},
                           {"durableAtUtc": timestamp(end)}, {"store": "redirected"},
                           {"cutoffSha256": "wrong"}, {"eventsSha256": "wrong"}):
                with self.subTest(phase=phase, change=change):
                    self.f.proofs = deepcopy(baseline)
                    item = self.f.proofs[phase]["requests"]
                    item["custody"] = self.f.sign("audit-custody", "custody",
                                                  {**item["custody"]["payload"], **change})
                    self.rejected()

    def test_signed_late_and_unexpected_actor_or_version_records_fail(self):
        for phase, late in (("primary", 31), ("seal", 61)):
            for field, value in (("atUtc", timestamp(late)), ("authenticatedActor", "wrong"),
                                 ("immutableVersion", "other"), ("protectedId", "protected-duplicate"),
                                 ("ifNoneMatch", "missing"), ("generation", 8)):
                with self.subTest(phase=phase, field=field):
                    def replace_record(rows):
                        rows[0]["record"][field] = value
                    self.f.proofs = self.f.build({(phase, "requests"): replace_record})
                    self.rejected()

    def test_signed_hidden_reversals_fail_even_with_original_ending_configuration(self):
        for phase in proof.legacy.PHASES:
            for actor, path in (("owner", "bucket-policy"), ("delegate", "audit-routing"),
                                ("signer-admin", "signer-policy"), ("job-admin", "job-control"),
                                ("emergency", "registry-restore")):
                with self.subTest(phase=phase, actor=actor):
                    start = 0 if phase == "primary" else 30
                    def change(rows):
                        rows.extend({"position": 23 + i, "record": {"actor": actor, "path": path,
                                     "generation": 7 + i, "atUtc": timestamp(start + i),
                                     "after": state}}
                                    for i, state in ((1, "intervening"), (2, "approved")))
                    self.f.proofs = self.f.build({(phase, "policy"): change})
                    self.rejected()

    def test_exact_bytes_and_each_archive_and_audit_version_guarantee(self):
        baseline = deepcopy(self.f.run)
        for path, version in baseline["versions"]["seal"].items():
            for field, value in (("readbackVersion", "other"), ("bytes", version["bytes"] + 1),
                                 ("readbackSha256", "wrong"), ("encrypted", False), ("mode", "GOVERNANCE"),
                                 ("retainUntilUtc", prep.utc(prep.parse_utc(version["retainUntilUtc"])
                                                            - timedelta(seconds=1)))):
                with self.subTest(path=path, field=field):
                    self.f.run = deepcopy(baseline)
                    self.f.run["versions"]["seal"][path][field] = value
                    # Recompute the legacy operation commitment to exercise the exact-version validator.
                    for row in self.f.run["evidence"]["seal"]["operations"]:
                        if row["path"] == path:
                            row["versionRecordSha256"] = proof.digest(self.f.run["versions"]["seal"][path])
                    self.f.run["checkpoints"]["seal"] = checkpoint(
                        self.f.run["scope"], "seal", self.f.run["evidence"]["seal"])
                    self.f.proofs = self.f.build()
                    self.rejected()
        self.f.run = baseline
        self.f.proofs = self.f.build()
        original = self.f.audit_record()["payload"]
        for field, value in (("readbackVersion", "other"), ("bytes", 0), ("readbackSha256", "wrong"),
                             ("encrypted", False), ("mode", "GOVERNANCE"),
                             ("retainUntilUtc", timestamp(67 + 2592000 - 1))):
            with self.subTest(path="separate-audit-proof", field=field):
                record = {**original["versionRecord"], field: value}
                self.f.audit_version = self.f.sign("audit-reader", "audit-version-readback",
                                                  {**original, "versionRecord": record})
                with self.assertRaises(prep.Refusal):
                    self.f.verify()

    def test_audit_version_pair_requires_original_signature_and_pinned_version(self):
        original = self.f.audit_version
        payload = original["payload"]
        record = {**payload["versionRecord"], "version": "another-version", "readbackVersion": "another-version"}
        substitute = {**payload, "versionRecord": record}
        for envelope in ({**original, "payload": substitute},
                         self.f.sign("audit-reader", "audit-version-readback", substitute)):
            with self.subTest(original_signature=envelope["signature"] == original["signature"]):
                self.f.audit_version = envelope
                with self.assertRaises(prep.Refusal):
                    self.f.verify()

    def test_malformed_nested_event_records_refuse_as_evidence_errors(self):
        for phase in proof.legacy.PHASES:
            for stream in ("requests", "operations"):
                for mutate in (lambda rows: rows[0].update(record=[]),
                               lambda rows: rows[0]["record"].update(record=None),
                               lambda rows: rows[0]["record"]["record"].pop("txid"),
                               lambda rows: rows[0]["record"]["record"].update(txid=[])):
                    with self.subTest(phase=phase, stream=stream, mutate=mutate):
                        self.f.proofs = self.f.build({(phase, stream): mutate})
                        self.rejected()
        self.f.proofs = self.f.build()
        del self.f.run["evidence"]["seal"]["operations"][0]["txid"]
        self.rejected()

    def test_primary_before_deposit_and_witness_and_final_readback_required(self):
        scope = self.f.run["scope"]
        for name, write in (("audit.json", 31), ("inventory.json", 31), ("witness.json", 39)):
            original = self.f.run["versions"]["seal"][name]["writtenAtUtc"]
            with self.subTest(name=name):
                self.f.run["versions"]["seal"][name]["writtenAtUtc"] = timestamp(write)
                self.rejected()
            self.f.run["versions"]["seal"][name]["writtenAtUtc"] = original
        self.f.proofs["seal"]["operations"]["records"].pop()
        self.rejected()

    def test_clock_expiry_uncertainty_and_restart(self):
        self.f.verify()
        for now, uncertainty in ((at(66), timedelta()), (at(67), timedelta(seconds=2)),
                                 (at(68), timedelta(seconds=1)), (at(900), timedelta())):
            with self.subTest(now=now, uncertainty=uncertainty):
                self.f.clock.now = now
                self.f.clock.uncertainty = uncertainty
                self.rejected()

    def test_hard_ceiling_is_900_seconds_even_with_later_evidence_deadlines(self):
        scope = make_scope()
        scope["deadlineUtc"] = timestamp(1000)
        with patch("test_audit_model.make_scope", return_value=scope):
            self.f = Fixture(self)
        pins = self.f.pins
        self.f.pins = replace(pins, deadlines=(at(1000),), custody=replace(pins.custody, expires=at(1000)),
                              audit_reader=replace(pins.audit_reader, expires=at(1000)),
                              source_streams=tuple(replace(s, signer=replace(s.signer, expires=at(1000)))
                                                   for s in pins.source_streams))
        self.f.clock.now = at(899)
        self.assertTrue(self.f.verify()["syntheticConsistency"])
        self.f.clock.now = at(900)
        self.rejected()
