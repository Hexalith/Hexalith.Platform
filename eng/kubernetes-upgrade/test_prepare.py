"""Local safety checks for the Story 4.1 diagnostic recorder."""

import importlib.util
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
import warnings
import zipfile


SPEC = importlib.util.spec_from_file_location("upgrade_prepare", Path(__file__).with_name("prepare.py"))
prepare = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prepare)


class PreparationTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name)
        self.project = self.root / "project"
        self.project.mkdir()
        for name in prepare.SOURCE_FILES:
            target = self.project / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("sanitized fixture\n")
        self.status = self.project / prepare.ARTIFACTS / "sprint-status.yaml"
        self.status.write_text(f"development_status:\n  {prepare.STORY_40}: in-progress\n")
        self.target_review = self.project / prepare.TARGET_REVIEW
        self.target_review.write_text(json.dumps({
            "checkedAt": "2026-10-04T09:52:00Z", "acceptedExecutionPins": True,
            "workloadHop": {"tag": "v1.35.9"}, "workloadTarget": {"tag": "v1.36.5"},
        }))
        self.evidence = self.root / "evidence"

    def run_preparation(self, bundle=None):
        return prepare.prepare(self.project, self.evidence, "test-attempt", "test operator", bundle)

    def test_no_operational_or_network_call_and_closed_gate(self):
        with patch("subprocess.run", side_effect=AssertionError("external command")), \
             patch("socket.socket", side_effect=AssertionError("network")), \
             patch("os.system", side_effect=AssertionError("shell")):
            directory = self.run_preparation()
        gate = json.loads((directory / "gate-validation.json").read_text())
        self.assertEqual(gate["gateState"], "closed")
        self.assertEqual(gate["checks"][0]["result"], "fail")
        self.assertFalse(gate["mutationAuthorized"])
        self.assertFalse(gate["liveEvidenceCollected"])
        result = json.loads((directory / "upgrade-result.json").read_text())
        self.assertFalse(result["complete"])
        self.assertEqual(result["executedMinorHops"], [])
        self.assertEqual(set(result["workloadOutcomes"]),
                         {"keycloak", "openbao", "memories", "forgejo", "forgejo-runner"})
        self.assertTrue(all(value == "not-run" for value in result["workloadOutcomes"].values()))
        self.assertIsNone(result["additionalWorkloadOutcomesFromFreshCensus"])
        self.assertIsNone(result["collectionRequirements"]["signedSanitizedSummarySha256"])

    def test_both_dated_hops_have_separate_closed_gates_and_hashed_lineage(self):
        before = {str(name): prepare.sha256(self.project / name) for name in prepare.SOURCE_FILES}
        directory = self.run_preparation()
        attempt = json.loads((directory / "attempt.json").read_text())
        self.assertEqual([(v["from"], v["to"], v["targetPatch"]) for v in attempt["intendedMinorHops"]],
                         [("1.34", "1.35", "v1.35.9"), ("1.35", "1.36", "v1.36.5")])
        self.assertIsNone(attempt["liveSourceVersion"])
        self.assertEqual(attempt["evidenceHashes"], before)
        for suffix, target, field in (("1.34-to-1.35", "v1.35.9", "workloadHop.tag"),
                                      ("1.35-to-1.36", "v1.36.5", "workloadTarget.tag")):
            with self.subTest(hop=suffix):
                hop = json.loads((directory / f"hop-gate-{suffix}.json").read_text())
                self.assertEqual(hop["exactTargetPatch"], target)
                self.assertEqual(hop["gateState"], "closed")
                self.assertFalse(hop["signed"])
                self.assertFalse(hop["mutationAuthorized"])
                self.assertEqual(hop["evidenceHashes"], before)
                self.assertEqual(hop["targetLineage"]["selectionField"], field)
                self.assertEqual(hop["targetLineage"]["sha256"], before[str(prepare.TARGET_REVIEW)])
                self.assertEqual(hop["targetLineage"]["checkedAt"], "2026-10-04T09:52:00Z")
                self.assertEqual(hop["targetLineage"]["currencyValidation"], "not-validated")
                self.assertEqual(hop["targetLineage"]["compatibilityValidation"], "not-validated")
                self.assertFalse(hop["targetLineage"]["executionPinsAccepted"])
                self.assertEqual(set(hop["refreshRequirements"]), set(hop["prerequisites"]))
                self.assertIsNone(hop["freshPrerequisiteRecordHashes"])
                self.assertEqual(hop["prerequisites"]["fresh-authenticated-protected-workload-health"], "not-run")
                self.assertIn("fresh-authenticated-protected-workload-health", hop["refreshRequirements"])
                self.assertEqual(hop["preUpgradeHealth"], {"record": f"pre-upgrade-health-{suffix}.json", "sha256": None,
                                                         "verificationResult": "not-run"})
                self.assertEqual(
                    hop["preHopStorage"],
                    {
                        "record": f"dynamic-storage-proof-{suffix}-before-hop.json",
                        "fromMinor": hop["fromMinor"],
                        "toMinor": hop["toMinor"],
                        "phase": "before-hop",
                        "evidenceSha256": None,
                        "verificationResult": "not-run",
                    },
                )
                lineage = hop["procedureLineage"]
                self.assertEqual(lineage["historicalMaintenance"]["sha256"], before[str(prepare.MAINTENANCE)])
                self.assertEqual(lineage["retirementProcedure"]["sha256"], before[str(prepare.RETIREMENT_PROCEDURE)])
                self.assertEqual(lineage["successorMaintenance"]["state"],
                                 "blocked-until-accepted-retirement-and-fresh-census")
                self.assertIsNone(lineage["successorMaintenance"]["sha256"])
                outcome = json.loads((directory / f"minor-hop-{suffix}.json").read_text())
                self.assertEqual(outcome["exactTargetPatch"], target)
                self.assertEqual(outcome["commands"], [])
                self.assertIsNone(outcome["resultingComponentVersions"])
                self.assertEqual(outcome["verificationResult"], "not-run")
                self.assertFalse(outcome["mutationAuthorized"])
                self.assertEqual(outcome["approvedGateRecord"], f"hop-gate-{suffix}.json")
                self.assertIsNone(outcome["approvedGateSha256"])
                self.assertIsNone(outcome["approvedSuccessorMaintenanceSha256"])
                self.assertEqual(
                    outcome["postflightEvidenceHashes"],
                    {
                        f"post-upgrade-health-{suffix}.json": None,
                        f"dynamic-storage-proof-{suffix}-after-hop-before-uncordon.json": None,
                    },
                )
                self.assertEqual(
                    outcome["postHopStorage"],
                    {
                        "record": f"dynamic-storage-proof-{suffix}-after-hop-before-uncordon.json",
                        "fromMinor": outcome["fromMinor"],
                        "toMinor": outcome["toMinor"],
                        "phase": "after-hop-before-uncordon",
                        "evidenceSha256": None,
                        "verificationResult": "not-run",
                    },
                )
                postflight = outcome["preUncordonRequirements"]
                self.assertTrue(postflight["instructionsOnly"])
                self.assertFalse(postflight["uncordonAuthorized"])
                self.assertEqual(postflight["verificationResult"], "not-run")
                self.assertIsNone(postflight["acceptedEvidenceSha256"])
        result = json.loads((directory / "upgrade-result.json").read_text())
        self.assertIsNone(result["actualFinalComponentVersions"])
        self.assertEqual(before, {str(name): prepare.sha256(self.project / name) for name in prepare.SOURCE_FILES})

    def test_missing_required_source_refuses_before_publishing_attempt(self):
        for name in prepare.SOURCE_FILES:
            with self.subTest(source=name):
                source = self.project / name
                original = source.read_bytes()
                source.unlink()
                with self.assertRaises(FileNotFoundError):
                    self.run_preparation()
                self.assertFalse(self.evidence.exists())
                source.write_bytes(original)

    def test_invalid_or_nonsequential_target_review_refuses_before_publication(self):
        for review in ([], {}, {"checkedAt": "undated"},
                       {"checkedAt": "2026-10-04T09:52:00Z", "workloadHop": {"tag": "v1.36.5"}},
                       {"checkedAt": "2026-10-04T09:52:00Z", "workloadHop": {"tag": "v1.35.9"},
                        "workloadTarget": {"tag": "v1.37.1"}}):
            with self.subTest(review=review):
                self.target_review.write_text(json.dumps(review))
                with self.assertRaises(ValueError):
                    self.run_preparation()
                self.assertFalse(self.evidence.exists())

    def test_targets_are_read_from_retained_selection_not_independent_literals(self):
        review = json.loads(self.target_review.read_text())
        review["workloadHop"]["tag"] = "v1.35.10"
        review["workloadTarget"]["tag"] = "v1.36.6"
        self.target_review.write_text(json.dumps(review))
        directory = self.run_preparation()
        attempt = json.loads((directory / "attempt.json").read_text())
        self.assertEqual([v["targetPatch"] for v in attempt["intendedMinorHops"]], ["v1.35.10", "v1.36.6"])

    def test_noncanonical_patch_tags_in_either_correct_minor_refuse_before_publication(self):
        for field, minor in (("workloadHop", "1.35"), ("workloadTarget", "1.36")):
            for suffix in (".*", "", ".", ".9-rc.1", ".09", ".00"):
                with self.subTest(field=field, suffix=suffix):
                    review = {"checkedAt": "2026-10-04T09:52:00Z", "workloadHop": {"tag": "v1.35.9"},
                              "workloadTarget": {"tag": "v1.36.5"}}
                    review[field]["tag"] = f"v{minor}{suffix}"
                    self.target_review.write_text(json.dumps(review))
                    with self.assertRaises(ValueError):
                        self.run_preparation()
                    self.assertFalse(self.evidence.exists())

    def test_duplicate_review_keys_refuse_before_publication(self):
        for review in (
            '{"checkedAt":"2026-10-04T09:52:00Z","checkedAt":"2026-10-04T09:52:00Z",'
            '"workloadHop":{"tag":"v1.35.9"},"workloadTarget":{"tag":"v1.36.5"}}',
            '{"checkedAt":"2026-10-04T09:52:00Z","workloadHop":{"tag":"v1.35.9","tag":"v1.35.10"},'
            '"workloadTarget":{"tag":"v1.36.5"}}',
            '{"checkedAt":"2026-10-04T09:52:00Z","workloadHop":{"tag":"v1.35.9"},'
            '"workloadTarget":{"tag":"v1.36.5","tag":"v1.36.6"}}',
        ):
            with self.subTest(review=review):
                self.target_review.write_text(review)
                with self.assertRaisesRegex(ValueError, "duplicate JSON keys"):
                    self.run_preparation()
                self.assertFalse(self.evidence.exists())

    def test_future_and_utc_overflow_review_dates_refuse_before_publication(self):
        captured_at = datetime(2026, 10, 14, 6, 43, 46, tzinfo=timezone.utc)
        for checked_at in ("2026-10-14T06:43:47Z", "9999-12-31T23:59:59-01:00", "0001-01-01T00:00:00+01:00"):
            with self.subTest(checked_at=checked_at):
                review = json.loads(self.target_review.read_text())
                review["checkedAt"] = checked_at
                self.target_review.write_text(json.dumps(review))
                with patch.object(prepare, "datetime") as clock:
                    clock.now.return_value = captured_at
                    clock.fromisoformat.side_effect = datetime.fromisoformat
                    with self.assertRaisesRegex(ValueError, "checkedAt no later than preparation"):
                        self.run_preparation()
                self.assertFalse(self.evidence.exists())

    def test_target_selection_hash_binds_consumed_snapshot_despite_source_replacement(self):
        original = prepare.sha256(self.target_review)
        select = prepare.selected_hops

        def replace_after_capture(review_bytes, captured_at):
            changed = json.loads(review_bytes)
            changed["workloadHop"]["tag"] = "v1.35.10"
            changed["workloadTarget"]["tag"] = "v1.36.6"
            self.target_review.write_text(json.dumps(changed))
            return select(review_bytes, captured_at)

        with patch.object(prepare, "selected_hops", side_effect=replace_after_capture):
            directory = self.run_preparation()
        attempt = json.loads((directory / "attempt.json").read_text())
        self.assertEqual([v["targetPatch"] for v in attempt["intendedMinorHops"]], ["v1.35.9", "v1.36.5"])
        self.assertEqual(attempt["targetLineage"]["sha256"], original)
        self.assertNotEqual(prepare.sha256(self.target_review), original)

    def test_second_hop_requires_accepted_first_outcome_and_new_fresh_gates(self):
        directory = self.run_preparation()
        first = json.loads((directory / "hop-gate-1.34-to-1.35.json").read_text())
        second = json.loads((directory / "hop-gate-1.35-to-1.36.json").read_text())
        self.assertIsNone(first["previousHop"])
        self.assertEqual(second["prerequisites"]["accepted-first-hop-outcome"], "not-accepted")
        self.assertEqual(second["prerequisites"]["new-recovery-preflight-and-approval-after-first-hop"], "not-run")
        self.assertEqual(second["previousHop"]["outcomeRecord"], "minor-hop-1.34-to-1.35.json")
        self.assertEqual(second["previousHop"]["acceptance"], "not-validated")
        self.assertIsNone(second["previousHop"]["acceptedOutcomeSha256"])
        self.assertIsNone(second["previousHop"]["actualResultingComponentVersions"])
        self.assertFalse(second["mutationAuthorized"])

    def test_hop2_only_preparation_binds_verified_closeout_without_reusing_its_proofs(self):
        procedure = self.project / prepare.HOP_2_PROCEDURE
        procedure.write_text("candidate Hop 2 procedure\n")
        verifier_source = self.project / prepare.HOP_1_CLOSEOUT_VERIFIER
        verifier_source.write_text("# closeout verifier\n")
        self.target_review.unlink()
        outcome_record = "minor-hop-1.34-to-1.35.json"
        health_record = "post-upgrade-health.json"
        closeout = self.root / "hop-1"
        trust = self.root / "allowed_signers"
        verified = {
            "passed": True,
            "records": {outcome_record: {"sha256": "a" * 64}, health_record: {"sha256": "b" * 64}},
            "acceptedOutcome": {"recordedAt": "2026-11-30T19:12:17Z", "targetVersion": "v1.35.11",
                                "versions": {"kubelet": "v1.35.11"}},
        }
        with patch.object(prepare, "verify_hop1_closeout", return_value=verified) as verifier:
            directory = prepare.prepare(
                self.project, self.evidence, "hop-2", "test",
                hop1_closeout=closeout, procedure_trust=trust, candidate_target="v1.36.7",
            )
        self.assertEqual(verifier.call_args.args[:2], (closeout, trust))
        self.assertFalse((directory / "hop-gate-1.34-to-1.35.json").exists())
        self.assertFalse((directory / outcome_record).exists())
        attempt = json.loads((directory / "attempt.json").read_text())
        self.assertEqual(attempt["intendedMinorHops"], [
            {"from": "1.35", "to": "1.36", "candidateTargetPatch": "v1.36.7"},
        ])
        self.assertEqual(attempt["baseline"]["version"], "v1.35.11")
        self.assertFalse(attempt["baseline"]["fresh"])
        self.assertIsNone(attempt["liveSourceVersion"])
        self.assertNotIn(str(prepare.TARGET_REVIEW), attempt["evidenceHashes"])
        self.assertEqual(attempt["evidenceHashes"][str(prepare.HOP_1_CLOSEOUT_VERIFIER)],
                         prepare.sha256(verifier_source))
        self.assertEqual(attempt["procedureLineage"]["successorMaintenance"]["sha256"], prepare.sha256(procedure))
        gate = json.loads((directory / "hop-gate-1.35-to-1.36.json").read_text())
        self.assertEqual(gate["candidateTargetPatch"], "v1.36.7")
        self.assertIsNone(gate["exactTargetPatch"])
        self.assertEqual(gate["previousHop"]["acceptedOutcomeSha256"], "a" * 64)
        self.assertEqual(gate["previousHop"]["acceptedHealthSha256"], "b" * 64)
        self.assertEqual(gate["prerequisites"]["accepted-first-hop-outcome"], "verified-historical-closeout")
        self.assertEqual(gate["prerequisites"]["new-recovery-preflight-and-approval-after-first-hop"], "not-run")
        self.assertEqual(gate["prerequisites"]["qualified-production-calico-and-velero-postflight"], "not-run")
        self.assertEqual(gate["gateState"], "closed")
        self.assertFalse(gate["signed"])
        self.assertFalse(gate["mutationAuthorized"])
        result = json.loads((directory / "upgrade-result.json").read_text())
        self.assertEqual(result["previousHop"], gate["previousHop"])
        self.assertEqual(result["executedMinorHops"], [])
        self.assertFalse(result["complete"])
        transition = json.loads((directory / "maintenance-transition.json").read_text())
        self.assertEqual([entry["toMinor"] for entry in transition["perHopTransitions"]], ["1.36"])
        for line in (directory / "SHA256SUMS").read_text().splitlines():
            digest, name = line.split("  ")
            self.assertEqual(prepare.sha256(directory / name), digest)

    def test_hop2_refuses_incomplete_inputs_and_unverified_closeout_before_publishing(self):
        (self.project / prepare.HOP_2_PROCEDURE).write_text("candidate procedure\n")
        (self.project / prepare.HOP_1_CLOSEOUT_VERIFIER).write_text("# closeout verifier\n")
        options = {
            "hop1_closeout": self.root / "hop-1",
            "procedure_trust": self.root / "allowed_signers",
            "candidate_target": "v1.36.7",
        }
        for invalid in (
            {"hop1_closeout": None}, {"procedure_trust": None}, {"candidate_target": None},
            {"candidate_target": "v1.36.7-rc.1"}, {"candidate_target": "v1.37.1"},
        ):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "requires the signed Hop 1 closeout"):
                    prepare.prepare(
                        self.project, self.evidence, "hop-2", "test", **(options | invalid),
                    )
                self.assertFalse(self.evidence.exists())
        with self.assertRaisesRegex(ValueError, "Signed Hop 1 closeout refused"):
            prepare.prepare(self.project, self.evidence, "hop-2", "test", **options)
        self.assertFalse(self.evidence.exists())
        with self.assertRaisesRegex(ValueError, "must not write into a source evidence directory"):
            prepare.prepare(
                self.project, options["hop1_closeout"] / "outputs", "hop-2", "test", **options,
            )

    def test_done_and_claimed_passing_files_cannot_authorize_mutation(self):
        self.status.write_text(f"development_status:\n  {prepare.STORY_40}: done\n  {prepare.STORY_427}: done\n")
        bundle = self.root / "bundle"
        for name in (*prepare.PROOF_FILES, prepare.VALIDATION_FILE, "retirement-acceptance.json",
                     "successor-maintenance.json", "minor-hop-1.34-to-1.35.json"):
            path = bundle / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"verificationResult": "pass", "expiresAt": "2999-01-01T00:00:00Z"}))
            Path(str(path) + ".sig").write_text("not a valid signature")
        directory = self.run_preparation(bundle)
        gate = json.loads((directory / "gate-validation.json").read_text())
        self.assertEqual(gate["checks"][0]["result"], "pass")
        self.assertEqual(gate["gateState"], "closed")
        proof_check = gate["checks"][1]
        self.assertEqual(proof_check["result"], "not-validated")
        self.assertTrue(all(item["signatureValidation"] == "not-performed"
                            for item in proof_check["localInputInventory"]))
        validation_check = gate["checks"][2]
        self.assertEqual(validation_check["localInputInventory"]["relativePath"], prepare.VALIDATION_FILE)
        hop = json.loads((directory / "hop-gate-1.34-to-1.35.json").read_text())
        self.assertEqual(hop["prerequisites"][validation_check["condition"]], "not-validated")
        for suffix in ("1.34-to-1.35", "1.35-to-1.36"):
            hop = json.loads((directory / f"hop-gate-{suffix}.json").read_text())
            self.assertEqual(hop["gateState"], "closed")
            self.assertFalse(hop["mutationAuthorized"])
            self.assertEqual(hop["prerequisites"]["accepted-4.27-signed-retirement-preservation-and-private-native-access"],
                             "not-validated")
            self.assertEqual(hop["prerequisites"]["fresh-post-retirement-recovery-and-configuration-census"], "not-run")
            self.assertEqual(hop["prerequisites"]["exact-successor-maintenance-procedure-and-outage-approval"], "not-approved")
            self.assertEqual(hop["prerequisites"]["fresh-per-hop-target-currency-and-compatibility"], "not-validated")
            self.assertEqual(hop["procedureLineage"]["successorMaintenance"]["approval"], "not-approved")

    def test_collection_scope_requires_fresh_complete_evidence_for_both_hops(self):
        directory = self.run_preparation()
        for name in prepare.OPERATIONAL_FILES:
            with self.subTest(record=name):
                record = json.loads((directory / name).read_text())
                plan = record["collectionRequirements"]
                self.assertTrue(plan["instructionsOnly"])
                self.assertTrue(plan["freshEvidenceRequiredForEveryHop"])
                self.assertEqual([(item["fromMinor"], item["toMinor"]) for item in plan["perHopEvidence"]],
                                 [("1.34", "1.35"), ("1.35", "1.36")])
                # A retained review claiming accepted pins never supplies live target or proof acceptance.
                for item in plan["perHopEvidence"]:
                    self.assertIsNone(item["acceptedTargetPatch"])
                    self.assertIsNone(item["evidenceSha256"])
                    self.assertEqual(item["verificationResult"], "not-run")
                self.assertEqual(record["verificationResult"], "not-run")
                self.assertFalse(record["mutationAuthorized"])
        for name, required_bindings in (
                ("preflight.json", ("liveComponentVersions", "acceptedExecutionIdentitiesSha256")),
                ("external-etcd-recovery-point.json", ("sourceMemberCensusSha256", "snapshotIntegrityEvidenceSha256",
                                                      "immutableValidatorReadbackSha256", "signedSourceComparisonSha256")),
                ("external-etcd-isolated-restore.json", ("sourceRecoveryPointSha256", "isolationEvidenceSha256",
                                                       "comparisonEvidenceSha256", "signedCleanupEvidenceSha256")),
                ("node-recovery-bundle.json", ("sourceRecoveryPointSha256", "matchingConfigurationCensusSha256",
                                              "immutableValidatorReadbackSha256", "testedRecoveryProcedureSha256"))):
            with self.subTest(recovery_or_preflight=name):
                plan = json.loads((directory / name).read_text())["collectionRequirements"]
                self.assertTrue(plan["requiredChecks"])
                for binding in required_bindings:
                    self.assertIsNone(plan[binding])
        preflight = json.loads((directory / "preflight.json").read_text())["collectionRequirements"]
        self.assertEqual(preflight["versionSkewResult"], "not-run")
        self.assertEqual(preflight["kubeadmPlanResult"], "not-run")
        compatibility = json.loads((directory / "api-addon-compatibility.json").read_text())["collectionRequirements"]
        self.assertFalse(compatibility["completeLiveAndDesiredInventoryEstablished"])
        self.assertIsNone(compatibility["additionalInstalledOperatorsAddonsAndWebhooks"])
        self.assertEqual(set(compatibility["componentResults"]),
                         {"Calico/CNI", "CoreDNS", "kube-proxy", "OpenEBS/CSI/storage",
                          "CloudNativePG", "Dapr", "Traefik", "cert-manager"})
        for legacy in prepare.SHARED_LEGACY_EVIDENCE_FILES:
            self.assertFalse((directory / legacy).exists())
        for from_minor, to_minor in (("1.34", "1.35"), ("1.35", "1.36")):
            suffix = f"{from_minor}-to-{to_minor}"
            for phase_prefix, health_phase in (("pre", "pre-upgrade"), ("post", "post-upgrade")):
                record_name = f"{phase_prefix}-upgrade-health-{suffix}.json"
                with self.subTest(record=record_name):
                    record = json.loads((directory / record_name).read_text())
                    self.assertEqual((record["fromMinor"], record["toMinor"]), (from_minor, to_minor))
                    self.assertEqual(record["phase"], health_phase)
                    self.assertEqual(record["verificationResult"], "not-run")
                    self.assertFalse(record["mutationAuthorized"])
                    health = record["collectionRequirements"]
                    self.assertTrue(health["instructionsOnly"])
                    self.assertTrue(health["freshEvidenceRequiredForEveryHop"])
                    self.assertEqual(health["phase"], health_phase)
                    self.assertEqual(
                        [(item["fromMinor"], item["toMinor"]) for item in health["perHopEvidence"]],
                        [(from_minor, to_minor)],
                    )
                    self.assertIsNone(health["perHopEvidence"][0]["acceptedTargetPatch"])
                    self.assertIsNone(health["perHopEvidence"][0]["evidenceSha256"])
                    self.assertEqual(health["perHopEvidence"][0]["verificationResult"], "not-run")
                    self.assertEqual(set(health["workloads"]), {"keycloak", "openbao", "memories", "forgejo", "forgejo-runner"})
                    self.assertIsNone(health["additionalWorkloadsFromFreshOutageCensus"])
                    self.assertTrue(all(item["verificationResult"] == "not-run" and
                                        item["ownerApprovedExpectationSha256"] is None
                                        for item in health["workloads"].values()))
            for storage_phase in prepare.STORAGE_PHASES:
                record_name = f"dynamic-storage-proof-{suffix}-{storage_phase}.json"
                with self.subTest(record=record_name):
                    record = json.loads((directory / record_name).read_text())
                    self.assertEqual((record["fromMinor"], record["toMinor"]), (from_minor, to_minor))
                    self.assertEqual(record["phase"], storage_phase)
                    self.assertEqual(record["verificationResult"], "not-run")
                    self.assertFalse(record["mutationAuthorized"])
                    storage = record["collectionRequirements"]
                    self.assertTrue(storage["instructionsOnly"])
                    self.assertTrue(storage["freshEvidenceRequiredForEveryHop"])
                    self.assertEqual(storage["phase"], storage_phase)
                    self.assertEqual(
                        [(item["fromMinor"], item["toMinor"]) for item in storage["perHopEvidence"]],
                        [(from_minor, to_minor)],
                    )
                    self.assertEqual(set(storage["perHopEvidence"][0]["phases"]), {storage_phase})
                    self.assertIsNone(storage["requiredDynamicStorageClassesFromFreshCensus"])
        transition = json.loads((directory / "maintenance-transition.json").read_text())
        self.assertTrue(all(entry["quiesce"]["state"] == "not-started"
                            for entry in transition["perHopTransitions"]))
        self.assertIsNone(transition["collectionRequirements"]["approvedSuccessorProcedureSha256"])
        self.assertIsNone(transition["collectionRequirements"]["accountableStopRecoveryDecisionSha256"])

    def test_each_hop_requires_its_own_ordered_terminal_transition(self):
        directory = self.run_preparation()
        transition = json.loads((directory / "maintenance-transition.json").read_text())
        self.assertTrue(transition["collectionRequirements"]["freshEvidenceRequiredForEveryHop"])
        entries = transition["perHopTransitions"]
        self.assertEqual([(entry["fromMinor"], entry["toMinor"]) for entry in entries],
                         [("1.34", "1.35"), ("1.35", "1.36")])
        for entry in entries:
            suffix = f"{entry['fromMinor']}-to-{entry['toMinor']}"
            outcome = json.loads((directory / f"minor-hop-{suffix}.json").read_text())
            binding = outcome["maintenanceTransition"]
            self.assertEqual(entry["approvedGateRecord"], outcome["approvedGateRecord"])
            self.assertEqual((binding["fromMinor"], binding["toMinor"]),
                             (entry["fromMinor"], entry["toMinor"]))
            self.assertEqual(binding["record"], "maintenance-transition.json")
            for key in ("recordSha256", "entrySha256"):
                self.assertIsNone(binding[key])
            for key in ("acceptedTargetPatch", "approvedGateSha256", "approvedSuccessorProcedureSha256",
                        "accountableStopRecoveryDecisionSha256"):
                self.assertIsNone(entry[key])
            self.assertFalse(entry["terminalSuccessEstablished"])
            self.assertFalse(binding["terminalSuccessEstablished"])
            self.assertEqual(binding["verificationResult"], "not-run")
            self.assertEqual(len(entry["requiredOrder"]), 5)
            for phase in ("quiesce", "cordon", "drain"):
                self.assertEqual(entry[phase]["state"], "not-started")
                self.assertTrue(all(entry[phase][key] is None
                                    for key in ("startedAt", "finishedAt", "evidenceSha256")))
            self.assertIsNone(entry["quiesce"]["allTrackedWorkflowsTerminal"])
            self.assertIsNone(entry["cordon"]["observedUnschedulable"])
            self.assertIsNone(entry["drain"]["exitCode"])
            self.assertIsNone(entry["drain"]["approvedExceptions"])
        # A first-hop declaration cannot populate the independent later-hop placeholder.
        entries[0]["quiesce"]["state"] = "succeeded"
        self.assertEqual(entries[1]["quiesce"]["state"], "not-started")

    def test_storage_requires_distinct_before_and_after_proofs_for_each_hop(self):
        directory = self.run_preparation()
        for legacy in prepare.SHARED_LEGACY_EVIDENCE_FILES:
            self.assertFalse((directory / legacy).exists())
        seen_storage_records = []
        loaded_storage = {}
        for from_minor, to_minor in (("1.34", "1.35"), ("1.35", "1.36")):
            suffix = f"{from_minor}-to-{to_minor}"
            for file, key, phase in (
                (f"hop-gate-{suffix}.json", "preHopStorage", "before-hop"),
                (f"minor-hop-{suffix}.json", "postHopStorage", "after-hop-before-uncordon"),
            ):
                expected_record = f"dynamic-storage-proof-{suffix}-{phase}.json"
                seen_storage_records.append(expected_record)
                storage_doc = json.loads((directory / expected_record).read_text())
                loaded_storage[(suffix, phase)] = storage_doc
                self.assertEqual((storage_doc["fromMinor"], storage_doc["toMinor"]), (from_minor, to_minor))
                self.assertEqual(storage_doc["phase"], phase)
                storage = storage_doc["collectionRequirements"]
                self.assertEqual(storage["phase"], phase)
                self.assertEqual(len(storage["perHopEvidence"]), 1)
                entry = storage["perHopEvidence"][0]
                self.assertEqual((entry["fromMinor"], entry["toMinor"]), (from_minor, to_minor))
                self.assertIsNone(entry["requiredDynamicStorageClassesFromFreshCensus"])
                self.assertEqual(set(entry["phases"]), {phase})
                binding = json.loads((directory / file).read_text())[key]
                self.assertEqual((binding["fromMinor"], binding["toMinor"]), (from_minor, to_minor))
                self.assertEqual(binding["phase"], phase)
                self.assertEqual(binding["record"], expected_record)
                self.assertIsNone(binding["evidenceSha256"])
                self.assertEqual(binding["verificationResult"], "not-run")
                self.assertIsNone(entry["phases"][phase]["capturedAt"])
                self.assertIsNone(entry["phases"][phase]["evidenceSha256"])
                self.assertFalse(entry["phases"][phase]["providerCleanupEstablished"])
        self.assertEqual(len(seen_storage_records), 4)
        self.assertEqual(len(set(seen_storage_records)), 4)
        loaded_storage[("1.34-to-1.35", "before-hop")]["collectionRequirements"]["perHopEvidence"][0]["phases"]["before-hop"]["verificationResult"] = "pass"
        self.assertEqual(
            loaded_storage[("1.34-to-1.35", "after-hop-before-uncordon")]["collectionRequirements"]["perHopEvidence"][0]["phases"]["after-hop-before-uncordon"]["verificationResult"],
            "not-run",
        )
        loaded_storage[("1.34-to-1.35", "after-hop-before-uncordon")]["collectionRequirements"]["perHopEvidence"][0]["phases"]["after-hop-before-uncordon"]["verificationResult"] = "pass"
        self.assertEqual(
            loaded_storage[("1.35-to-1.36", "before-hop")]["collectionRequirements"]["perHopEvidence"][0]["phases"]["before-hop"]["verificationResult"],
            "not-run",
        )

    def test_malformed_and_expired_inputs_do_not_expose_values(self):
        bundle = self.root / "bundle"
        path = bundle / "gate/backup-gate.json"
        path.parent.mkdir(parents=True)
        path.write_text('{"secret":"DO-NOT-RETAIN", broken}')
        path = bundle / "keycloak/keycloak-restore-proof.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"verificationResult": "pass", "expiresAt": "2000-01-01T00:00:00Z",
                                    "privateData": "DO-NOT-RETAIN"}))
        directory = self.run_preparation(bundle)
        gate_text = (directory / "gate-validation.json").read_text()
        self.assertNotIn("DO-NOT-RETAIN", gate_text)
        proofs = json.loads(gate_text)["checks"][1]["localInputInventory"]
        self.assertEqual(proofs[0]["state"], "malformed")
        self.assertFalse(proofs[1]["unexpiredTimestamp"])
        self.assertFalse(proofs[1]["signaturePresent"])

    def test_private_modes_and_checksums_under_permissive_umask(self):
        old = os.umask(0)
        try:
            directory = self.run_preparation()
        finally:
            os.umask(old)
        for path in [directory, *directory.parents]:
            if path == self.root:
                break
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o700)
        for path in directory.iterdir():
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        for line in (directory / "SHA256SUMS").read_text().splitlines():
            digest, name = line.split("  ")
            self.assertEqual(prepare.sha256(directory / name), digest)

    def test_refuse_reuse_unsafe_id_and_repository_output(self):
        directory = self.run_preparation()
        hashes = {path.name: prepare.sha256(path) for path in directory.iterdir()}
        with self.assertRaises(ValueError):
            self.run_preparation()
        self.assertEqual(hashes, {path.name: prepare.sha256(path) for path in directory.iterdir()})
        with self.assertRaises(ValueError):
            prepare.prepare(self.project, self.evidence, "../escape", "test")
        with self.assertRaises(ValueError):
            prepare.prepare(self.project, self.project / "evidence", "safe", "test")
        escaped = self.project / "escaped-attempt"
        (directory.parent / "escape").symlink_to(escaped, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "must stay inside the evidence root"):
            prepare.prepare(self.project, self.evidence, "escape", "test")
        self.assertFalse(escaped.exists())

    def test_duplicate_story_status_is_unresolved(self):
        self.status.write_text(f"development_status:\n  {prepare.STORY_40}: done\n  {prepare.STORY_40}: done\n")
        self.assertEqual(prepare.story_status(self.status), "unresolved")

    def test_refuse_shared_evidence_directory(self):
        self.evidence.mkdir(mode=0o755)
        self.evidence.chmod(0o755)
        with self.assertRaises(ValueError):
            self.run_preparation()

    def test_recovery_bundle_is_read_only_and_cannot_be_output(self):
        bundle = self.root / "bundle"
        bundle.mkdir()
        source = bundle / "unchanged.json"
        source.write_text('{"mustRemain":"unchanged"}')
        before = {path.relative_to(bundle): prepare.sha256(path) for path in bundle.rglob("*") if path.is_file()}
        for output in (bundle, bundle / "descendant"):
            with self.assertRaises(ValueError):
                prepare.prepare(self.project, output, "test", "test", bundle)
        self.run_preparation(bundle)
        after = {path.relative_to(bundle): prepare.sha256(path) for path in bundle.rglob("*") if path.is_file()}
        self.assertEqual(before, after)

    def _rewrite_attempt_checksums(self, directory):
        targets = sorted(
            (path for path in directory.iterdir() if path.name != "SHA256SUMS"),
            key=lambda item: item.name,
        )
        lines = [f"{prepare.sha256(path)}  {path.name}\n" for path in targets]
        sums = directory / "SHA256SUMS"
        sums.write_text("".join(lines), encoding="utf-8")
        os.chmod(sums, 0o600)

    def _rebind_archive_digest(self, directory, new_zip_bytes):
        archive_path = directory / prepare.SOURCE_ARCHIVE
        archive_path.write_bytes(new_zip_bytes)
        os.chmod(archive_path, 0o600)
        new_digest = prepare.sha256_bytes(new_zip_bytes)
        for name in ("attempt.json", "hop-gate-1.34-to-1.35.json", "hop-gate-1.35-to-1.36.json"):
            record_path = directory / name
            if record_path.exists():
                record = json.loads(record_path.read_text(encoding="utf-8"))
                record["sourceArchiveSha256"] = new_digest
                record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
                os.chmod(record_path, 0o600)
        self._rewrite_attempt_checksums(directory)

    def test_source_archive_is_deterministic_stored_owner_only_and_bound(self):
        expected_bytes = {str(path): (self.project / path).read_bytes() for path in prepare.SOURCE_FILES}
        dir_a = prepare.prepare(self.project, self.evidence, "attempt-a", "test operator")
        dir_b = prepare.prepare(self.project, self.evidence, "attempt-b", "test operator")
        archive_a = dir_a / prepare.SOURCE_ARCHIVE
        archive_b = dir_b / prepare.SOURCE_ARCHIVE
        self.assertEqual(stat.S_IMODE(archive_a.stat().st_mode), 0o600)
        self.assertEqual(archive_a.read_bytes(), archive_b.read_bytes())
        archive_sha = prepare.sha256(archive_a)

        with zipfile.ZipFile(archive_a, "r") as zf:
            infos = zf.infolist()
            self.assertEqual(len(infos), 13)
            self.assertEqual(
                [info.filename for info in infos],
                [prepare.archive_member_name(name) for name in sorted(expected_bytes)],
            )
            for info in infos:
                self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
                self.assertEqual(info.date_time, prepare.ARCHIVE_EPOCH)
                self.assertEqual(info.create_system, 3)
                self.assertEqual(info.external_attr, (stat.S_IFREG | 0o600) << 16)
                source_key = info.filename.removeprefix("project/")
                self.assertEqual(zf.read(info), expected_bytes[source_key])

        attempt = json.loads((dir_a / "attempt.json").read_text(encoding="utf-8"))
        self.assertEqual(attempt["sourceArchive"], prepare.SOURCE_ARCHIVE)
        self.assertEqual(attempt["sourceArchiveSha256"], archive_sha)
        self.assertEqual(len(attempt["sourceArchiveMembers"]), 13)
        self.assertEqual(set(attempt["sourceArchiveMembers"]), set(attempt["evidenceHashes"]))
        for source_key, content in expected_bytes.items():
            self.assertEqual(
                attempt["sourceArchiveMembers"][source_key],
                {
                    "archiveMember": prepare.archive_member_name(source_key),
                    "sha256": prepare.sha256_bytes(content),
                    "bytes": len(content),
                },
            )
        self.assertEqual(
            attempt["targetLineage"]["archiveMember"],
            prepare.archive_member_name(prepare.TARGET_REVIEW),
        )
        self.assertEqual(
            attempt["procedureLineage"]["historicalMaintenance"]["archiveMember"],
            prepare.archive_member_name(prepare.MAINTENANCE),
        )
        self.assertEqual(
            attempt["procedureLineage"]["retirementProcedure"]["archiveMember"],
            prepare.archive_member_name(prepare.RETIREMENT_PROCEDURE),
        )
        self.assertIsNone(attempt["procedureLineage"]["successorMaintenance"]["archiveMember"])

        for suffix in ("1.34-to-1.35", "1.35-to-1.36"):
            gate = json.loads((dir_a / f"hop-gate-{suffix}.json").read_text(encoding="utf-8"))
            self.assertEqual(gate["gateState"], "closed")
            self.assertFalse(gate["signed"])
            self.assertFalse(gate["mutationAuthorized"])
            self.assertEqual(gate["sourceArchive"], prepare.SOURCE_ARCHIVE)
            self.assertEqual(gate["sourceArchiveSha256"], archive_sha)
            self.assertEqual(gate["sourceArchiveMembers"], attempt["sourceArchiveMembers"])
            self.assertEqual(
                gate["targetLineage"]["archiveMember"],
                prepare.archive_member_name(prepare.TARGET_REVIEW),
            )
            self.assertEqual(gate["procedureLineage"], attempt["procedureLineage"])

        sums = dict(
            line.split("  ", 1)[::-1]
            for line in (dir_a / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
        )
        self.assertIn(prepare.SOURCE_ARCHIVE, sums)
        self.assertEqual(sums[prepare.SOURCE_ARCHIVE], archive_sha)
        self.assertEqual(
            set(sums),
            {path.name for path in dir_a.iterdir() if path.name != "SHA256SUMS"},
        )
        verified = prepare.verify_source_archive(dir_a)
        self.assertEqual(verified["sourceArchiveSha256"], archive_sha)
        self.assertEqual(verified["memberCount"], 13)

    def test_hop2_only_source_archive_retains_hop2_sources_and_excludes_target_review(self):
        procedure = self.project / prepare.HOP_2_PROCEDURE
        procedure.write_text("candidate Hop 2 procedure\n", encoding="utf-8")
        verifier_source = self.project / prepare.HOP_1_CLOSEOUT_VERIFIER
        verifier_source.write_text("# closeout verifier\n", encoding="utf-8")
        self.target_review.unlink()
        outcome_record = "minor-hop-1.34-to-1.35.json"
        health_record = "post-upgrade-health.json"
        closeout = self.root / "hop-1"
        trust = self.root / "allowed_signers"
        verified_closeout = {
            "passed": True,
            "records": {outcome_record: {"sha256": "a" * 64}, health_record: {"sha256": "b" * 64}},
            "acceptedOutcome": {
                "recordedAt": "2026-11-30T19:12:17Z",
                "targetVersion": "v1.35.11",
                "versions": {"kubelet": "v1.35.11"},
            },
        }
        with patch.object(prepare, "verify_hop1_closeout", return_value=verified_closeout):
            directory = prepare.prepare(
                self.project, self.evidence, "hop-2-archive", "test",
                hop1_closeout=closeout, procedure_trust=trust, candidate_target="v1.36.7",
            )
        attempt = json.loads((directory / "attempt.json").read_text(encoding="utf-8"))
        gate = json.loads((directory / "hop-gate-1.35-to-1.36.json").read_text(encoding="utf-8"))
        self.assertEqual(len(attempt["sourceArchiveMembers"]), 14)
        self.assertNotIn(str(prepare.TARGET_REVIEW), attempt["sourceArchiveMembers"])
        self.assertIn(str(prepare.HOP_2_PROCEDURE), attempt["sourceArchiveMembers"])
        self.assertIn(str(prepare.HOP_1_CLOSEOUT_VERIFIER), attempt["sourceArchiveMembers"])
        self.assertEqual(attempt["sourceArchiveSha256"], gate["sourceArchiveSha256"])
        self.assertEqual(attempt["sourceArchiveMembers"], gate["sourceArchiveMembers"])
        self.assertEqual(
            attempt["procedureLineage"]["successorMaintenance"]["archiveMember"],
            prepare.archive_member_name(prepare.HOP_2_PROCEDURE),
        )
        with zipfile.ZipFile(directory / prepare.SOURCE_ARCHIVE, "r") as zf:
            names = zf.namelist()
            self.assertEqual(len(names), 14)
            self.assertNotIn(prepare.archive_member_name(prepare.TARGET_REVIEW), names)
            self.assertEqual(
                zf.read(prepare.archive_member_name(prepare.HOP_2_PROCEDURE)),
                b"candidate Hop 2 procedure\n",
            )
            self.assertEqual(
                zf.read(prepare.archive_member_name(prepare.HOP_1_CLOSEOUT_VERIFIER)),
                b"# closeout verifier\n",
            )
        sums = dict(
            line.split("  ", 1)[::-1]
            for line in (directory / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
        )
        self.assertEqual(sums[prepare.SOURCE_ARCHIVE], attempt["sourceArchiveSha256"])
        self.assertEqual(prepare.verify_source_archive(directory)["memberCount"], 14)

    def test_source_archive_reproduces_exact_consumed_bytes_after_replacement_and_deletion(self):
        original_bytes = {str(path): (self.project / path).read_bytes() for path in prepare.SOURCE_FILES}
        select = prepare.selected_hops

        def mutate_after_capture(review_bytes, captured_at):
            changed = json.loads(review_bytes)
            changed["workloadHop"]["tag"] = "v1.35.99"
            self.target_review.write_text(json.dumps(changed), encoding="utf-8")
            return select(review_bytes, captured_at)

        with patch.object(prepare, "selected_hops", side_effect=mutate_after_capture):
            directory = self.run_preparation()

        for path in prepare.SOURCE_FILES:
            (self.project / path).unlink()

        verified = prepare.verify_source_archive(directory)
        self.assertEqual(verified["memberCount"], 13)
        attempt = json.loads((directory / "attempt.json").read_text(encoding="utf-8"))
        with zipfile.ZipFile(directory / prepare.SOURCE_ARCHIVE, "r") as zf:
            for source_key, expected in original_bytes.items():
                member = attempt["sourceArchiveMembers"][source_key]["archiveMember"]
                extracted = zf.read(member)
                self.assertEqual(extracted, expected)
                self.assertEqual(prepare.sha256_bytes(extracted), attempt["evidenceHashes"][source_key])

    def test_symlink_and_non_regular_preparation_sources_refuse_before_publication(self):
        outside = self.root / "outside-review.json"
        outside.write_text(self.target_review.read_text(encoding="utf-8"), encoding="utf-8")

        with self.subTest("leaf-symlink"):
            original = self.target_review.read_bytes()
            self.target_review.unlink()
            self.target_review.symlink_to(outside)
            with self.assertRaises(ValueError):
                self.run_preparation()
            self.assertFalse(self.evidence.exists())
            self.target_review.unlink()
            self.target_review.write_bytes(original)

        with self.subTest("broken-symlink"):
            original = self.target_review.read_bytes()
            self.target_review.unlink()
            self.target_review.symlink_to(self.root / "does-not-exist")
            with self.assertRaises(ValueError):
                self.run_preparation()
            self.assertFalse(self.evidence.exists())
            self.target_review.unlink()
            self.target_review.write_bytes(original)

        with self.subTest("intermediate-directory-symlink"):
            real_dir = self.root / "real-upgrade-dir"
            real_dir.mkdir()
            upgrade_dir = self.project / "eng/kubernetes-upgrade"
            saved = {}
            for child in list(upgrade_dir.iterdir()):
                saved[child.name] = child.read_bytes()
                (real_dir / child.name).write_bytes(saved[child.name])
                child.unlink()
            upgrade_dir.rmdir()
            upgrade_dir.symlink_to(real_dir, target_is_directory=True)
            with self.assertRaises(ValueError):
                self.run_preparation()
            self.assertFalse(self.evidence.exists())
            upgrade_dir.unlink()
            upgrade_dir.mkdir()
            for name, data in saved.items():
                (upgrade_dir / name).write_bytes(data)

        with self.subTest("directory-as-source"):
            original = self.target_review.read_bytes()
            self.target_review.unlink()
            self.target_review.mkdir()
            with self.assertRaises(ValueError):
                self.run_preparation()
            self.assertFalse(self.evidence.exists())
            self.target_review.rmdir()
            self.target_review.write_bytes(original)

        with self.subTest("fifo-as-source"):
            original = self.target_review.read_bytes()
            self.target_review.unlink()
            os.mkfifo(self.target_review)
            with self.assertRaises(ValueError):
                self.run_preparation()
            self.assertFalse(self.evidence.exists())
            self.target_review.unlink()
            self.target_review.write_bytes(original)

        with self.subTest("mid-read-stat-change"):
            real_fstat = os.fstat
            calls = {"count": 0}

            def mutated_fstat(fd):
                st = real_fstat(fd)
                calls["count"] += 1
                if calls["count"] == 2:
                    values = list(st)
                    values[8] = st.st_mtime + 10
                    return os.stat_result(values)
                return st

            with patch.object(prepare.os, "fstat", side_effect=mutated_fstat):
                with self.assertRaisesRegex(ValueError, "changed during read"):
                    self.run_preparation()
            self.assertFalse(self.evidence.exists())

    def test_inspect_record_single_read_and_private_bundle_excluded_from_archive(self):
        bundle = self.root / "bundle"
        secret_marker = "PRIVATE-BACKUP-CONTENT-NEVER-ARCHIVE"
        for name in (*prepare.PROOF_FILES, prepare.VALIDATION_FILE):
            path = bundle / name
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "verificationResult": "pass",
                "expiresAt": "2999-01-01T00:00:00Z",
                "validatedAt": "2026-10-01T00:00:00Z",
                "privateNote": secret_marker,
            }
            path.write_text(json.dumps(payload), encoding="utf-8")
            Path(str(path) + ".sig").write_text(f"SIGNATURE-{secret_marker}\n", encoding="utf-8")

        # Mutate the record on disk right after hashing; single-read inspect_record must parse the hashed bytes.
        target_proof = bundle / prepare.PROOF_FILES[0]
        original_sha = prepare.sha256(target_proof)
        real_sha256_bytes = prepare.sha256_bytes
        mutated = {"done": False}

        def mutate_on_hash(data):
            digest = real_sha256_bytes(data)
            if not mutated["done"] and digest == original_sha:
                mutated["done"] = True
                target_proof.write_text('{"verificationResult":"fail","expiresAt":"2000-01-01T00:00:00Z"}', encoding="utf-8")
            return digest

        now = datetime(2026, 10, 14, 12, 0, 0, tzinfo=timezone.utc)
        with patch.object(prepare, "sha256_bytes", side_effect=mutate_on_hash):
            inspected = prepare.inspect_record(bundle, prepare.PROOF_FILES[0], now)
        self.assertTrue(mutated["done"])
        self.assertEqual(inspected["sha256"], original_sha)
        self.assertEqual(inspected["state"], "local-metadata-only")
        self.assertTrue(inspected["declaresPass"])
        self.assertTrue(inspected["unexpiredTimestamp"])
        self.assertTrue(inspected["signaturePresent"])

        # Intermediate symlink and non-regular files in bundle are refused without traversal.
        symlink_bundle = self.root / "symlink-bundle"
        symlink_bundle.mkdir()
        (symlink_bundle / "gate").symlink_to(bundle / "gate", target_is_directory=True)
        sym_result = prepare.inspect_record(symlink_bundle, "gate/backup-gate.json", now)
        self.assertEqual(sym_result["state"], "missing-or-not-regular")
        self.assertFalse(sym_result["present"])

        fifo_dir = symlink_bundle / "keycloak"
        fifo_dir.mkdir()
        os.mkfifo(fifo_dir / "keycloak-restore-proof.json")
        fifo_result = prepare.inspect_record(symlink_bundle, "keycloak/keycloak-restore-proof.json", now)
        self.assertEqual(fifo_result["state"], "missing-or-not-regular")
        self.assertFalse(fifo_result["present"])

        # Private bundle records and .sig files are never copied into preparation-sources.zip.
        directory = self.run_preparation(bundle)
        archive_raw = (directory / prepare.SOURCE_ARCHIVE).read_bytes()
        self.assertNotIn(secret_marker.encode("utf-8"), archive_raw)
        with zipfile.ZipFile(directory / prepare.SOURCE_ARCHIVE, "r") as zf:
            names = zf.namelist()
            self.assertEqual(len(names), 13)
            self.assertTrue(all(name.startswith("project/") for name in names))
            self.assertFalse(any(name.endswith(".sig") for name in names))
            for rel in (*prepare.PROOF_FILES, prepare.VALIDATION_FILE):
                self.assertFalse(any(rel in name for name in names))
        for path in directory.glob("*.json"):
            self.assertNotIn(secret_marker, path.read_text(encoding="utf-8"))
        prepare.verify_source_archive(directory)

    def test_staging_failure_leaves_no_published_attempt_or_staging_remnants(self):
        with patch.object(prepare, "verify_source_archive", side_effect=ValueError("forced staging verification error")):
            with self.assertRaisesRegex(ValueError, "forced staging verification error"):
                self.run_preparation()
        self.assertFalse(self.evidence.exists())

        existing = prepare.prepare(self.project, self.evidence, "attempt-good", "test operator")
        parent = existing.parent
        with patch.object(prepare, "verify_source_archive", side_effect=ValueError("forced second failure")):
            with self.assertRaisesRegex(ValueError, "forced second failure"):
                prepare.prepare(self.project, self.evidence, "attempt-bad", "test operator")
        self.assertFalse((parent / "attempt-bad").exists())
        self.assertEqual([item.name for item in parent.iterdir()], ["attempt-good"])
        prepare.verify_source_archive(existing)

    def test_verify_source_archive_rejects_tampering(self):
        def fresh_attempt(name):
            return prepare.prepare(self.project, self.evidence, name, "test operator")

        with self.subTest("tampered-zip-bytes"):
            directory = fresh_attempt("tamper-zip-bytes")
            archive_path = directory / prepare.SOURCE_ARCHIVE
            raw = bytearray(archive_path.read_bytes())
            raw[-1] ^= 0xFF
            archive_path.write_bytes(bytes(raw))
            os.chmod(archive_path, 0o600)
            with self.assertRaises(ValueError):
                prepare.verify_source_archive(directory)

        with self.subTest("trailing-polyglot-bytes-even-after-rebind"):
            directory = fresh_attempt("tamper-trailing")
            raw = (directory / prepare.SOURCE_ARCHIVE).read_bytes() + b"trailing-garbage"
            self._rebind_archive_digest(directory, raw)
            with self.assertRaises(ValueError):
                prepare.verify_source_archive(directory)

        with self.subTest("missing-member"):
            directory = fresh_attempt("tamper-missing-member")
            source_bytes = {str(path): (self.project / path).read_bytes() for path in prepare.SOURCE_FILES}
            source_bytes.pop(str(prepare.MAINTENANCE))
            self._rebind_archive_digest(directory, prepare._build_archive_bytes(source_bytes))
            with self.assertRaises(ValueError):
                prepare.verify_source_archive(directory)

        with self.subTest("extra-member"):
            directory = fresh_attempt("tamper-extra-member")
            source_bytes = {str(path): (self.project / path).read_bytes() for path in prepare.SOURCE_FILES}
            source_bytes["extra/rogue.txt"] = b"rogue\n"
            self._rebind_archive_digest(directory, prepare._build_archive_bytes(source_bytes))
            with self.assertRaises(ValueError):
                prepare.verify_source_archive(directory)

        with self.subTest("duplicate-member"):
            directory = fresh_attempt("tamper-duplicate-member")
            source_bytes = {str(path): (self.project / path).read_bytes() for path in prepare.SOURCE_FILES}
            buf = prepare.io.BytesIO()
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
                    for key in sorted(source_bytes):
                        info = zipfile.ZipInfo(prepare.archive_member_name(key), date_time=prepare.ARCHIVE_EPOCH)
                        info.compress_type = zipfile.ZIP_STORED
                        info.create_system = 3
                        info.external_attr = prepare.ARCHIVE_MEMBER_EXTERNAL_ATTR
                        zf.writestr(info, source_bytes[key], compress_type=zipfile.ZIP_STORED)
                    dup_key = sorted(source_bytes)[0]
                    dup = zipfile.ZipInfo(prepare.archive_member_name(dup_key), date_time=prepare.ARCHIVE_EPOCH)
                    dup.compress_type = zipfile.ZIP_STORED
                    dup.create_system = 3
                    dup.external_attr = prepare.ARCHIVE_MEMBER_EXTERNAL_ATTR
                    zf.writestr(dup, source_bytes[dup_key], compress_type=zipfile.ZIP_STORED)
            self._rebind_archive_digest(directory, buf.getvalue())
            with self.assertRaisesRegex(ValueError, "duplicate members"):
                prepare.verify_source_archive(directory)

        with self.subTest("non-stored-compression"):
            directory = fresh_attempt("tamper-deflated")
            source_bytes = {str(path): (self.project / path).read_bytes() for path in prepare.SOURCE_FILES}
            buf = prepare.io.BytesIO()
            with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for key in sorted(source_bytes):
                    info = zipfile.ZipInfo(prepare.archive_member_name(key), date_time=prepare.ARCHIVE_EPOCH)
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info.create_system = 3
                    info.external_attr = prepare.ARCHIVE_MEMBER_EXTERNAL_ATTR
                    zf.writestr(info, source_bytes[key], compress_type=zipfile.ZIP_DEFLATED)
            self._rebind_archive_digest(directory, buf.getvalue())
            with self.assertRaisesRegex(ValueError, "ZIP_STORED"):
                prepare.verify_source_archive(directory)

        with self.subTest("non-0600-member-mode"):
            directory = fresh_attempt("tamper-member-mode")
            source_bytes = {str(path): (self.project / path).read_bytes() for path in prepare.SOURCE_FILES}
            buf = prepare.io.BytesIO()
            with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
                for key in sorted(source_bytes):
                    info = zipfile.ZipInfo(prepare.archive_member_name(key), date_time=prepare.ARCHIVE_EPOCH)
                    info.compress_type = zipfile.ZIP_STORED
                    info.create_system = 3
                    info.external_attr = (stat.S_IFREG | 0o644) << 16
                    zf.writestr(info, source_bytes[key], compress_type=zipfile.ZIP_STORED)
            self._rebind_archive_digest(directory, buf.getvalue())
            with self.assertRaisesRegex(ValueError, "0600"):
                prepare.verify_source_archive(directory)

        with self.subTest("non-epoch-member-timestamp"):
            directory = fresh_attempt("tamper-timestamp")
            source_bytes = {str(path): (self.project / path).read_bytes() for path in prepare.SOURCE_FILES}
            buf = prepare.io.BytesIO()
            with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
                for key in sorted(source_bytes):
                    info = zipfile.ZipInfo(prepare.archive_member_name(key), date_time=(2026, 12, 13, 0, 0, 0))
                    info.compress_type = zipfile.ZIP_STORED
                    info.create_system = 3
                    info.external_attr = prepare.ARCHIVE_MEMBER_EXTERNAL_ATTR
                    zf.writestr(info, source_bytes[key], compress_type=zipfile.ZIP_STORED)
            self._rebind_archive_digest(directory, buf.getvalue())
            with self.assertRaisesRegex(ValueError, "timestamp"):
                prepare.verify_source_archive(directory)

        with self.subTest("member-hash-mismatch"):
            directory = fresh_attempt("tamper-member-hash")
            source_bytes = {str(path): (self.project / path).read_bytes() for path in prepare.SOURCE_FILES}
            source_bytes[str(prepare.MAINTENANCE)] = b"tampered fixture!\n"[:len(source_bytes[str(prepare.MAINTENANCE)])]
            self._rebind_archive_digest(directory, prepare._build_archive_bytes(source_bytes))
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                prepare.verify_source_archive(directory)

        with self.subTest("member-size-mismatch"):
            directory = fresh_attempt("tamper-member-size")
            for name in ("attempt.json", "hop-gate-1.34-to-1.35.json", "hop-gate-1.35-to-1.36.json"):
                record_path = directory / name
                record = json.loads(record_path.read_text(encoding="utf-8"))
                record["sourceArchiveMembers"][str(prepare.MAINTENANCE)]["bytes"] += 1
                record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
                os.chmod(record_path, 0o600)
            self._rewrite_attempt_checksums(directory)
            with self.assertRaisesRegex(ValueError, "byte length mismatch"):
                prepare.verify_source_archive(directory)

        with self.subTest("sha256sums-omits-archive"):
            directory = fresh_attempt("tamper-sums-omit")
            sums_path = directory / "SHA256SUMS"
            lines = [
                line for line in sums_path.read_text(encoding="utf-8").splitlines()
                if not line.endswith(f"  {prepare.SOURCE_ARCHIVE}")
            ]
            sums_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            os.chmod(sums_path, 0o600)
            with self.assertRaisesRegex(ValueError, "SHA256SUMS"):
                prepare.verify_source_archive(directory)

        with self.subTest("sha256sums-wrong-digest"):
            directory = fresh_attempt("tamper-sums-digest")
            sums_path = directory / "SHA256SUMS"
            lines = [
                ("0" * 64 + "  attempt.json") if line.endswith("  attempt.json") else line
                for line in sums_path.read_text(encoding="utf-8").splitlines()
            ]
            sums_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            os.chmod(sums_path, 0o600)
            with self.assertRaisesRegex(ValueError, "SHA256SUMS digest mismatch"):
                prepare.verify_source_archive(directory)

        with self.subTest("hop-gate-archive-drift"):
            directory = fresh_attempt("tamper-hop-gate")
            gate_path = directory / "hop-gate-1.35-to-1.36.json"
            gate = json.loads(gate_path.read_text(encoding="utf-8"))
            gate["sourceArchiveSha256"] = "0" * 64
            gate_path.write_text(json.dumps(gate, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            os.chmod(gate_path, 0o600)
            self._rewrite_attempt_checksums(directory)
            with self.assertRaisesRegex(ValueError, "hop-gate-1.35-to-1.36.json sourceArchiveSha256"):
                prepare.verify_source_archive(directory)

        with self.subTest("lineage-archive-member-drift"):
            directory = fresh_attempt("tamper-lineage")
            for name in ("attempt.json", "hop-gate-1.34-to-1.35.json", "hop-gate-1.35-to-1.36.json"):
                record_path = directory / name
                record = json.loads(record_path.read_text(encoding="utf-8"))
                record["targetLineage"]["archiveMember"] = "project/wrong/path.json"
                record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
                os.chmod(record_path, 0o600)
            self._rewrite_attempt_checksums(directory)
            with self.assertRaisesRegex(ValueError, "targetLineage archiveMember"):
                prepare.verify_source_archive(directory)

        with self.subTest("archive-disk-mode-drift"):
            directory = fresh_attempt("tamper-disk-mode")
            os.chmod(directory / prepare.SOURCE_ARCHIVE, 0o644)
            with self.assertRaisesRegex(ValueError, "0600"):
                prepare.verify_source_archive(directory)

    def test_verify_source_archive_rejects_gate_lineage_role_id_and_key_tampering(self):
        def write_json(path, record):
            path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            os.chmod(path, 0o600)

        def fresh_standard(name):
            return prepare.prepare(self.project, self.evidence, name, "test operator")

        def fresh_hop2(name):
            procedure = self.project / prepare.HOP_2_PROCEDURE
            procedure.write_text("candidate Hop 2 procedure\n", encoding="utf-8")
            verifier_source = self.project / prepare.HOP_1_CLOSEOUT_VERIFIER
            verifier_source.write_text("# closeout verifier\n", encoding="utf-8")
            outcome_record = "minor-hop-1.34-to-1.35.json"
            health_record = "post-upgrade-health.json"
            verified_closeout = {
                "passed": True,
                "records": {outcome_record: {"sha256": "a" * 64}, health_record: {"sha256": "b" * 64}},
                "acceptedOutcome": {
                    "recordedAt": "2026-11-30T19:12:17Z",
                    "targetVersion": "v1.35.11",
                    "versions": {"kubelet": "v1.35.11"},
                },
            }
            with patch.object(prepare, "verify_hop1_closeout", return_value=verified_closeout):
                return prepare.prepare(
                    self.project, self.evidence, name, "test operator",
                    hop1_closeout=self.root / "hop-1",
                    procedure_trust=self.root / "allowed_signers",
                    candidate_target="v1.36.7",
                )

        # 1. Per-gate targetLineage drift in standard mode and Hop 2-only mode
        for label, mutate in (
            ("standard-checked-at-drift", lambda tl: tl.update(checkedAt="2026-10-05T00:00:00Z")),
            ("standard-selection-field-drift", lambda tl: tl.update(selectionField="workloadHop.tag")),
            ("standard-missing-selection-field", lambda tl: tl.pop("selectionField")),
        ):
            with self.subTest(label):
                directory = fresh_standard(f"gate-{label}")
                gate_path = directory / "hop-gate-1.35-to-1.36.json"
                gate = json.loads(gate_path.read_text(encoding="utf-8"))
                mutate(gate["targetLineage"])
                write_json(gate_path, gate)
                self._rewrite_attempt_checksums(directory)
                with self.assertRaisesRegex(ValueError, "targetLineage disagrees with attempt.json"):
                    prepare.verify_source_archive(directory)

        with self.subTest("hop2-gate-targetLineage-drift"):
            directory = fresh_hop2("gate-hop2-tl-drift")
            gate_path = directory / "hop-gate-1.35-to-1.36.json"
            gate = json.loads(gate_path.read_text(encoding="utf-8"))
            gate["targetLineage"]["candidateTargetPatch"] = "v1.36.99"
            write_json(gate_path, gate)
            self._rewrite_attempt_checksums(directory)
            with self.assertRaisesRegex(ValueError, "targetLineage disagrees with attempt.json"):
                prepare.verify_source_archive(directory)

        # 2. Lineage omission/nulling/repointing/forgery
        with self.subTest("standard-targetLineage-omitted-sha256"):
            directory = fresh_standard("lineage-omit-target-sha")
            for name in ("attempt.json", "hop-gate-1.34-to-1.35.json", "hop-gate-1.35-to-1.36.json"):
                record = json.loads((directory / name).read_text(encoding="utf-8"))
                record["targetLineage"].pop("sha256")
                write_json(directory / name, record)
            self._rewrite_attempt_checksums(directory)
            with self.assertRaisesRegex(ValueError, "targetLineage sha256"):
                prepare.verify_source_archive(directory)

        with self.subTest("standard-historicalMaintenance-nulled-sha256"):
            directory = fresh_standard("lineage-null-hist")
            for name in ("attempt.json", "hop-gate-1.34-to-1.35.json", "hop-gate-1.35-to-1.36.json"):
                record = json.loads((directory / name).read_text(encoding="utf-8"))
                record["procedureLineage"]["historicalMaintenance"]["sha256"] = None
                record["procedureLineage"]["historicalMaintenance"]["archiveMember"] = None
                write_json(directory / name, record)
            self._rewrite_attempt_checksums(directory)
            with self.assertRaisesRegex(ValueError, "historicalMaintenance sha256"):
                prepare.verify_source_archive(directory)

        with self.subTest("standard-historicalMaintenance-repointed-source"):
            directory = fresh_standard("lineage-repoint-hist")
            for name in ("attempt.json", "hop-gate-1.34-to-1.35.json", "hop-gate-1.35-to-1.36.json"):
                record = json.loads((directory / name).read_text(encoding="utf-8"))
                other = str(prepare.RETIREMENT_PROCEDURE)
                record["procedureLineage"]["historicalMaintenance"].update(
                    source=other,
                    sha256=record["sourceArchiveMembers"][other]["sha256"],
                    archiveMember=record["sourceArchiveMembers"][other]["archiveMember"],
                )
                write_json(directory / name, record)
            self._rewrite_attempt_checksums(directory)
            with self.assertRaisesRegex(ValueError, "historicalMaintenance source must bind"):
                prepare.verify_source_archive(directory)

        with self.subTest("standard-retirementProcedure-nulled-sha256"):
            directory = fresh_standard("lineage-null-retire")
            for name in ("attempt.json", "hop-gate-1.34-to-1.35.json", "hop-gate-1.35-to-1.36.json"):
                record = json.loads((directory / name).read_text(encoding="utf-8"))
                record["procedureLineage"]["retirementProcedure"]["sha256"] = None
                record["procedureLineage"]["retirementProcedure"]["archiveMember"] = None
                write_json(directory / name, record)
            self._rewrite_attempt_checksums(directory)
            with self.assertRaisesRegex(ValueError, "retirementProcedure sha256"):
                prepare.verify_source_archive(directory)

        with self.subTest("standard-successorMaintenance-forged-sha256"):
            directory = fresh_standard("lineage-forged-succ")
            for name in ("attempt.json", "hop-gate-1.34-to-1.35.json", "hop-gate-1.35-to-1.36.json"):
                record = json.loads((directory / name).read_text(encoding="utf-8"))
                other = str(prepare.MAINTENANCE)
                record["procedureLineage"]["successorMaintenance"].update(
                    source=other,
                    sha256=record["sourceArchiveMembers"][other]["sha256"],
                    archiveMember=record["sourceArchiveMembers"][other]["archiveMember"],
                )
                write_json(directory / name, record)
            self._rewrite_attempt_checksums(directory)
            with self.assertRaisesRegex(ValueError, "successorMaintenance sha256 and archiveMember must be null"):
                prepare.verify_source_archive(directory)

        with self.subTest("hop2-forged-targetLineage-archiveMember"):
            directory = fresh_hop2("lineage-hop2-forged-tl")
            for name in ("attempt.json", "hop-gate-1.35-to-1.36.json"):
                record = json.loads((directory / name).read_text(encoding="utf-8"))
                record["targetLineage"]["archiveMember"] = "project/forged.json"
                write_json(directory / name, record)
            self._rewrite_attempt_checksums(directory)
            with self.assertRaisesRegex(ValueError, "must not carry sha256 or archiveMember"):
                prepare.verify_source_archive(directory)

        with self.subTest("hop2-nulled-successorMaintenance"):
            directory = fresh_hop2("lineage-hop2-null-succ")
            for name in ("attempt.json", "hop-gate-1.35-to-1.36.json"):
                record = json.loads((directory / name).read_text(encoding="utf-8"))
                record["procedureLineage"]["successorMaintenance"]["sha256"] = None
                record["procedureLineage"]["successorMaintenance"]["archiveMember"] = None
                write_json(directory / name, record)
            self._rewrite_attempt_checksums(directory)
            with self.assertRaisesRegex(ValueError, "successorMaintenance sha256"):
                prepare.verify_source_archive(directory)

        # 3. Invalid attemptId across attempt.json and hop gates
        for bad_id in (None, "", "UPPER-CASE", "../escape"):
            with self.subTest(bad_attempt_id=bad_id):
                safe_name = "bad-id-" + ("none" if bad_id is None else str(len(str(bad_id))))
                directory = fresh_standard(safe_name)
                for name in ("attempt.json", "hop-gate-1.34-to-1.35.json", "hop-gate-1.35-to-1.36.json"):
                    record = json.loads((directory / name).read_text(encoding="utf-8"))
                    record["attemptId"] = bad_id
                    write_json(directory / name, record)
                self._rewrite_attempt_checksums(directory)
                with self.assertRaisesRegex(ValueError, "attemptId must be a valid attempt ID"):
                    prepare.verify_source_archive(directory)

        # 4. Non-canonical sourceArchiveMembers keys
        for idx, bad_key in enumerate((".", "./eng/foo.md", "eng//foo.md", "eng\\foo.md")):
            with self.subTest(bad_source_key=bad_key):
                directory = fresh_standard(f"bad-key-{idx}")
                bad_digest = prepare.sha256_bytes(b"bad\n")
                for name in ("attempt.json", "hop-gate-1.34-to-1.35.json", "hop-gate-1.35-to-1.36.json"):
                    record = json.loads((directory / name).read_text(encoding="utf-8"))
                    record["evidenceHashes"][bad_key] = bad_digest
                    record["sourceArchiveMembers"][bad_key] = {
                        "archiveMember": prepare.archive_member_name(bad_key),
                        "sha256": bad_digest,
                        "bytes": 4,
                    }
                    write_json(directory / name, record)
                self._rewrite_attempt_checksums(directory)
                with self.assertRaisesRegex(ValueError, "Invalid source key in sourceArchiveMembers"):
                    prepare.verify_source_archive(directory)

    def _prepare_hop2_attempt(self, attempt_id):
        procedure = self.project / prepare.HOP_2_PROCEDURE
        procedure.write_text("candidate Hop 2 procedure\n", encoding="utf-8")
        verifier_source = self.project / prepare.HOP_1_CLOSEOUT_VERIFIER
        verifier_source.write_text("# closeout verifier\n", encoding="utf-8")
        outcome_record = "minor-hop-1.34-to-1.35.json"
        health_record = "post-upgrade-health.json"
        verified_closeout = {
            "passed": True,
            "records": {outcome_record: {"sha256": "a" * 64}, health_record: {"sha256": "b" * 64}},
            "acceptedOutcome": {
                "recordedAt": "2026-11-30T19:12:17Z",
                "targetVersion": "v1.35.11",
                "versions": {"kubelet": "v1.35.11"},
            },
        }
        with patch.object(prepare, "verify_hop1_closeout", return_value=verified_closeout):
            return prepare.prepare(
                self.project, self.evidence, attempt_id, "test operator",
                hop1_closeout=self.root / "hop-1",
                procedure_trust=self.root / "allowed_signers",
                candidate_target="v1.36.7",
            )

    def test_per_hop_evidence_paths_are_distinct_and_cover_standard_and_hop2_modes(self):
        # S1: Standard two-hop mode
        standard_dir = prepare.prepare(self.project, self.evidence, "per-hop-standard", "test operator")
        expected_standard_per_hop = {
            "pre-upgrade-health-1.34-to-1.35.json",
            "post-upgrade-health-1.34-to-1.35.json",
            "dynamic-storage-proof-1.34-to-1.35-before-hop.json",
            "dynamic-storage-proof-1.34-to-1.35-after-hop-before-uncordon.json",
            "pre-upgrade-health-1.35-to-1.36.json",
            "post-upgrade-health-1.35-to-1.36.json",
            "dynamic-storage-proof-1.35-to-1.36-before-hop.json",
            "dynamic-storage-proof-1.35-to-1.36-after-hop-before-uncordon.json",
        }
        standard_files = {path.name for path in standard_dir.iterdir()}
        self.assertTrue(expected_standard_per_hop.issubset(standard_files))
        for legacy in prepare.SHARED_LEGACY_EVIDENCE_FILES:
            self.assertNotIn(legacy, standard_files)
        for name in expected_standard_per_hop:
            path = standard_dir / name
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            doc = json.loads(path.read_text(encoding="utf-8"))
            self.assertFalse(doc["signed"])
            self.assertFalse(doc["mutationAuthorized"])
        all_bound_paths = []
        for suffix in ("1.34-to-1.35", "1.35-to-1.36"):
            gate = json.loads((standard_dir / f"hop-gate-{suffix}.json").read_text(encoding="utf-8"))
            outcome = json.loads((standard_dir / f"minor-hop-{suffix}.json").read_text(encoding="utf-8"))
            self.assertEqual(gate["gateState"], "closed")
            self.assertFalse(gate["signed"])
            self.assertFalse(gate["mutationAuthorized"])
            all_bound_paths.extend((
                gate["preUpgradeHealth"]["record"],
                gate["preHopStorage"]["record"],
                outcome["postHopStorage"]["record"],
                *sorted(outcome["postflightEvidenceHashes"]),
            ))
        # postHopStorage appears once in postHopStorage.record and once in postflightEvidenceHashes per hop.
        self.assertEqual(set(all_bound_paths), expected_standard_per_hop)
        standard_audit = prepare.verify_source_archive(standard_dir)
        self.assertEqual(set(standard_audit["perHopEvidencePaths"]), {"1.34-to-1.35", "1.35-to-1.36"})
        self.assertTrue(expected_standard_per_hop.issubset(set(standard_audit["verifiedFiles"])))

        # S2: Hop 2-only mode
        hop2_dir = self._prepare_hop2_attempt("per-hop-hop2-only")
        hop2_files = {path.name for path in hop2_dir.iterdir()}
        expected_hop2_per_hop = {
            "pre-upgrade-health-1.35-to-1.36.json",
            "post-upgrade-health-1.35-to-1.36.json",
            "dynamic-storage-proof-1.35-to-1.36-before-hop.json",
            "dynamic-storage-proof-1.35-to-1.36-after-hop-before-uncordon.json",
        }
        self.assertTrue(expected_hop2_per_hop.issubset(hop2_files))
        for legacy in prepare.SHARED_LEGACY_EVIDENCE_FILES:
            self.assertNotIn(legacy, hop2_files)
        for name in hop2_files:
            self.assertNotIn("1.34-to-1.35", name)
        gate = json.loads((hop2_dir / "hop-gate-1.35-to-1.36.json").read_text(encoding="utf-8"))
        outcome = json.loads((hop2_dir / "minor-hop-1.35-to-1.36.json").read_text(encoding="utf-8"))
        self.assertEqual(gate["previousHop"]["outcomeRecord"], "minor-hop-1.34-to-1.35.json")
        self.assertEqual(gate["previousHop"]["healthRecord"], "post-upgrade-health.json")
        self.assertEqual(gate["preUpgradeHealth"]["record"], "pre-upgrade-health-1.35-to-1.36.json")
        self.assertEqual(gate["preHopStorage"]["record"], "dynamic-storage-proof-1.35-to-1.36-before-hop.json")
        self.assertEqual(
            outcome["postflightEvidenceHashes"],
            {
                "post-upgrade-health-1.35-to-1.36.json": None,
                "dynamic-storage-proof-1.35-to-1.36-after-hop-before-uncordon.json": None,
            },
        )
        self.assertEqual(
            outcome["postHopStorage"]["record"],
            "dynamic-storage-proof-1.35-to-1.36-after-hop-before-uncordon.json",
        )
        hop2_audit = prepare.verify_source_archive(hop2_dir)
        self.assertEqual(set(hop2_audit["perHopEvidencePaths"]), {"1.35-to-1.36"})
        self.assertTrue(expected_hop2_per_hop.issubset(set(hop2_audit["verifiedFiles"])))

        # Invalid storage phase fails closed
        with self.assertRaisesRegex(ValueError, "Unsupported storage proof phase"):
            prepare.collection_requirements(
                "dynamic-storage-proof",
                [{"from": "1.34", "to": "1.35", "targetPatch": "v1.35.9"}],
                phase="during-hop",
            )

    def test_verify_source_archive_rejects_legacy_shared_and_misbound_per_hop_evidence(self):
        def write_json(path, record):
            path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            os.chmod(path, 0o600)

        def fresh_standard(name):
            return prepare.prepare(self.project, self.evidence, name, "test operator")

        # S3: Legacy shared filenames refused even when re-checksummed in SHA256SUMS
        for idx, legacy in enumerate(prepare.SHARED_LEGACY_EVIDENCE_FILES):
            with self.subTest(s3_standard_legacy=legacy):
                directory = fresh_standard(f"s3-std-{idx}")
                write_json(directory / legacy, {"attemptId": f"s3-std-{idx}"})
                self._rewrite_attempt_checksums(directory)
                with self.assertRaisesRegex(ValueError, "Legacy shared evidence filename is forbidden"):
                    prepare.verify_source_archive(directory)
            with self.subTest(s3_hop2_legacy=legacy):
                directory = self._prepare_hop2_attempt(f"s3-hop2-{idx}")
                write_json(directory / legacy, {"attemptId": f"s3-hop2-{idx}"})
                self._rewrite_attempt_checksums(directory)
                with self.assertRaisesRegex(ValueError, "Legacy shared evidence filename is forbidden"):
                    prepare.verify_source_archive(directory)

        # S4: Wrong-hop, cross-phase, legacy, or unphased bindings refused even when re-checksummed
        s4_cases = (
            (
                "gate-prehealth-other-hop",
                "hop-gate-1.34-to-1.35.json",
                lambda doc: doc["preUpgradeHealth"].update(record="pre-upgrade-health-1.35-to-1.36.json"),
                "preUpgradeHealth must bind",
            ),
            (
                "gate-prehealth-legacy",
                "hop-gate-1.34-to-1.35.json",
                lambda doc: doc["preUpgradeHealth"].update(record="pre-upgrade-health.json"),
                "preUpgradeHealth must bind",
            ),
            (
                "gate-prestorage-other-hop",
                "hop-gate-1.34-to-1.35.json",
                lambda doc: doc["preHopStorage"].update(record="dynamic-storage-proof-1.35-to-1.36-before-hop.json"),
                "preHopStorage must bind",
            ),
            (
                "gate-prestorage-cross-phase",
                "hop-gate-1.34-to-1.35.json",
                lambda doc: doc["preHopStorage"].update(
                    record="dynamic-storage-proof-1.34-to-1.35-after-hop-before-uncordon.json",
                ),
                "preHopStorage must bind",
            ),
            (
                "gate-prestorage-unphased",
                "hop-gate-1.34-to-1.35.json",
                lambda doc: doc["preHopStorage"].update(record="dynamic-storage-proof-1.34-to-1.35.json"),
                "preHopStorage must bind",
            ),
            (
                "gate-prestorage-legacy",
                "hop-gate-1.34-to-1.35.json",
                lambda doc: doc["preHopStorage"].update(record="dynamic-storage-proof.json"),
                "preHopStorage must bind",
            ),
            (
                "gate-prestorage-phase-drift",
                "hop-gate-1.34-to-1.35.json",
                lambda doc: doc["preHopStorage"].update(phase="after-hop-before-uncordon"),
                "preHopStorage must bind",
            ),
            (
                "outcome-postflight-other-hop",
                "minor-hop-1.34-to-1.35.json",
                lambda doc: doc.update(postflightEvidenceHashes={
                    "post-upgrade-health-1.35-to-1.36.json": None,
                    "dynamic-storage-proof-1.34-to-1.35-after-hop-before-uncordon.json": None,
                }),
                "postflightEvidenceHashes must bind",
            ),
            (
                "outcome-postflight-before-hop-storage",
                "minor-hop-1.34-to-1.35.json",
                lambda doc: doc.update(postflightEvidenceHashes={
                    "post-upgrade-health-1.34-to-1.35.json": None,
                    "dynamic-storage-proof-1.34-to-1.35-before-hop.json": None,
                }),
                "postflightEvidenceHashes must bind",
            ),
            (
                "outcome-postflight-legacy",
                "minor-hop-1.34-to-1.35.json",
                lambda doc: doc.update(postflightEvidenceHashes={
                    "post-upgrade-health.json": None,
                    "dynamic-storage-proof.json": None,
                }),
                "postflightEvidenceHashes must bind",
            ),
            (
                "outcome-postflight-unphased-storage",
                "minor-hop-1.34-to-1.35.json",
                lambda doc: doc.update(postflightEvidenceHashes={
                    "post-upgrade-health-1.34-to-1.35.json": None,
                    "dynamic-storage-proof-1.34-to-1.35.json": None,
                }),
                "postflightEvidenceHashes must bind",
            ),
            (
                "outcome-poststorage-other-hop",
                "minor-hop-1.34-to-1.35.json",
                lambda doc: doc["postHopStorage"].update(
                    record="dynamic-storage-proof-1.35-to-1.36-after-hop-before-uncordon.json",
                ),
                "postHopStorage must bind",
            ),
            (
                "outcome-poststorage-cross-phase",
                "minor-hop-1.34-to-1.35.json",
                lambda doc: doc["postHopStorage"].update(
                    record="dynamic-storage-proof-1.34-to-1.35-before-hop.json",
                ),
                "postHopStorage must bind",
            ),
            (
                "outcome-poststorage-unphased",
                "minor-hop-1.34-to-1.35.json",
                lambda doc: doc["postHopStorage"].update(record="dynamic-storage-proof-1.34-to-1.35.json"),
                "postHopStorage must bind",
            ),
            (
                "outcome-poststorage-legacy",
                "minor-hop-1.34-to-1.35.json",
                lambda doc: doc["postHopStorage"].update(record="dynamic-storage-proof.json"),
                "postHopStorage must bind",
            ),
            (
                "outcome-poststorage-phase-drift",
                "minor-hop-1.34-to-1.35.json",
                lambda doc: doc["postHopStorage"].update(phase="before-hop"),
                "postHopStorage must bind",
            ),
            (
                "outcome-approved-gate-other-hop",
                "minor-hop-1.35-to-1.36.json",
                lambda doc: doc.update(approvedGateRecord="hop-gate-1.34-to-1.35.json"),
                "approvedGateRecord must bind",
            ),
        )
        for idx, (label, target_file, mutate, pattern) in enumerate(s4_cases):
            with self.subTest(s4=label):
                directory = fresh_standard(f"s4-{idx}")
                path = directory / target_file
                doc = json.loads(path.read_text(encoding="utf-8"))
                mutate(doc)
                write_json(path, doc)
                self._rewrite_attempt_checksums(directory)
                with self.assertRaisesRegex(ValueError, pattern):
                    prepare.verify_source_archive(directory)

        # S5a: Missing per-hop file refused even when re-checksummed
        for idx, missing_file in enumerate((
            "minor-hop-1.35-to-1.36.json",
            "pre-upgrade-health-1.34-to-1.35.json",
            "post-upgrade-health-1.35-to-1.36.json",
            "dynamic-storage-proof-1.34-to-1.35-before-hop.json",
            "dynamic-storage-proof-1.35-to-1.36-after-hop-before-uncordon.json",
        )):
            with self.subTest(s5_missing=missing_file):
                directory = fresh_standard(f"s5-miss-{idx}")
                (directory / missing_file).unlink()
                self._rewrite_attempt_checksums(directory)
                with self.assertRaisesRegex(ValueError, "file set disagrees"):
                    prepare.verify_source_archive(directory)

        # S5b: Stray 1.34-to-1.35 file in Hop 2-only attempt or extra unphased storage file refused
        for idx, stray_file in enumerate((
            "minor-hop-1.34-to-1.35.json",
            "pre-upgrade-health-1.34-to-1.35.json",
            "post-upgrade-health-1.34-to-1.35.json",
            "dynamic-storage-proof-1.34-to-1.35-before-hop.json",
            "dynamic-storage-proof-1.35-to-1.36.json",
        )):
            with self.subTest(s5_hop2_stray=stray_file):
                directory = self._prepare_hop2_attempt(f"s5-stray-{idx}")
                write_json(directory / stray_file, {"attemptId": f"s5-stray-{idx}"})
                self._rewrite_attempt_checksums(directory)
                with self.assertRaisesRegex(ValueError, "file set disagrees"):
                    prepare.verify_source_archive(directory)

        # S5c: Per-hop record metadata/scope drift refused even when re-checksummed
        s5_scope_cases = (
            (
                "health-attempt-id-drift",
                "pre-upgrade-health-1.34-to-1.35.json",
                lambda doc: doc.update(attemptId="other-attempt"),
                "attemptId disagrees",
            ),
            (
                "health-from-minor-drift",
                "pre-upgrade-health-1.34-to-1.35.json",
                lambda doc: doc.update(fromMinor="1.35", toMinor="1.36"),
                "fromMinor/toMinor disagrees",
            ),
            (
                "health-phase-swapped",
                "post-upgrade-health-1.34-to-1.35.json",
                lambda doc: doc.update(phase="pre-upgrade"),
                "phase must be post-upgrade",
            ),
            (
                "health-req-phase-swapped",
                "pre-upgrade-health-1.35-to-1.36.json",
                lambda doc: doc["collectionRequirements"].update(phase="post-upgrade"),
                "collectionRequirements phase disagrees",
            ),
            (
                "health-req-wrong-hop",
                "post-upgrade-health-1.35-to-1.36.json",
                lambda doc: doc["collectionRequirements"]["perHopEvidence"][0].update(
                    fromMinor="1.34", toMinor="1.35",
                ),
                "collectionRequirements hop disagrees",
            ),
            (
                "health-req-multiple-hops",
                "pre-upgrade-health-1.34-to-1.35.json",
                lambda doc: doc["collectionRequirements"]["perHopEvidence"].append(
                    dict(doc["collectionRequirements"]["perHopEvidence"][0]),
                ),
                "perHopEvidence must scope only this hop",
            ),
            (
                "health-req-target-drift",
                "pre-upgrade-health-1.34-to-1.35.json",
                lambda doc: doc["collectionRequirements"]["perHopEvidence"][0].update(
                    datedSelectedTargetPatch="v1.36.5",
                ),
                "datedSelectedTargetPatch disagrees",
            ),
            (
                "storage-attempt-id-drift",
                "dynamic-storage-proof-1.34-to-1.35-before-hop.json",
                lambda doc: doc.update(attemptId="other-attempt"),
                "attemptId disagrees",
            ),
            (
                "storage-hop-drift",
                "dynamic-storage-proof-1.35-to-1.36-after-hop-before-uncordon.json",
                lambda doc: doc.update(fromMinor="1.34", toMinor="1.35"),
                "fromMinor/toMinor disagrees",
            ),
            (
                "storage-phase-swapped",
                "dynamic-storage-proof-1.34-to-1.35-before-hop.json",
                lambda doc: doc.update(phase="after-hop-before-uncordon"),
                "phase must be before-hop",
            ),
            (
                "storage-req-phase-swapped",
                "dynamic-storage-proof-1.35-to-1.36-after-hop-before-uncordon.json",
                lambda doc: doc["collectionRequirements"].update(phase="before-hop"),
                "collectionRequirements phase disagrees",
            ),
            (
                "storage-req-both-phases",
                "dynamic-storage-proof-1.34-to-1.35-before-hop.json",
                lambda doc: doc["collectionRequirements"]["perHopEvidence"][0]["phases"].update({
                    "after-hop-before-uncordon": {
                        "evidenceSha256": None, "capturedAt": None,
                        "verificationResult": "not-run", "providerCleanupEstablished": False,
                    },
                }),
                "collectionRequirements phases must scope only before-hop",
            ),
            (
                "outcome-attempt-id-drift",
                "minor-hop-1.34-to-1.35.json",
                lambda doc: doc.update(attemptId="other-attempt"),
                "attemptId disagrees",
            ),
        )
        for idx, (label, target_file, mutate, pattern) in enumerate(s5_scope_cases):
            with self.subTest(s5_scope=label):
                directory = fresh_standard(f"s5-scope-{idx}")
                path = directory / target_file
                doc = json.loads(path.read_text(encoding="utf-8"))
                mutate(doc)
                write_json(path, doc)
                self._rewrite_attempt_checksums(directory)
                with self.assertRaisesRegex(ValueError, pattern):
                    prepare.verify_source_archive(directory)

        # S5d: Deleting exactTargetPatch (expected None) in Hop 2-only health/storage records is refused
        for idx, target_file in enumerate((
            "pre-upgrade-health-1.35-to-1.36.json",
            "post-upgrade-health-1.35-to-1.36.json",
            "dynamic-storage-proof-1.35-to-1.36-before-hop.json",
            "dynamic-storage-proof-1.35-to-1.36-after-hop-before-uncordon.json",
        )):
            with self.subTest(s5_hop2_missing_exact_target_patch=target_file):
                directory = self._prepare_hop2_attempt(f"s5-hop2-missing-etp-{idx}")
                path = directory / target_file
                doc = json.loads(path.read_text(encoding="utf-8"))
                doc["collectionRequirements"]["perHopEvidence"][0].pop("exactTargetPatch")
                write_json(path, doc)
                self._rewrite_attempt_checksums(directory)
                with self.assertRaisesRegex(ValueError, "exactTargetPatch disagrees"):
                    prepare.verify_source_archive(directory)


if __name__ == "__main__":
    unittest.main()
