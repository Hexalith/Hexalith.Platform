"""Offline regression checks for the commissioned Story 4.14 independent archive authority package."""

import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_authority_package as authority


class IndependentArchiveAuthorityPackageTests(unittest.TestCase):
    def setUp(self):
        self.authority_map, _ = authority.read_json(authority.HERE / "principal-and-coverage-map.draft.json")
        self.checklist, _ = authority.read_json(authority.HERE / "verifier-review-checklist.draft.json")
        self.verification, _ = authority.read_json(authority.HERE.parent / "provisioning" / "verification.draft.json")
        self.role_review, _ = authority.read_json(authority.HERE.parent / "receipt-role-review-20261214.json")

    def test_commissioned_package_passes_offline_and_retains_all_holds(self):
        result = authority.check()
        self.assertEqual(result["status"], "offline-consistent-operationally-held")
        self.assertEqual(result["principalsChecked"], 18)
        self.assertEqual(result["effectPathRowsChecked"], 6)
        self.assertEqual(result["timingBudgetAllocatedSeconds"], 750)
        self.assertEqual(result["timingBudgetMaxSeconds"], 900)
        self.assertEqual(result["plannedDenialChecks"], 17)
        self.assertEqual(result["verifierReviewAreas"], 8)
        self.assertEqual(result["liveTestsRun"], 0)
        for flag in (
            "authorizationGranted",
            "provisioningAuthorized",
            "liveQualificationAuthorized",
            "credentialIssuanceAuthorized",
            "stage1Released",
        ):
            self.assertIs(result[flag], False)
        self.assertEqual(result["applicationDeploymentAuthority"], "withheld")

    def test_refuses_any_released_hold_flag(self):
        for flag in authority.REQUIRED_FALSE_HOLDS:
            mutated = copy.deepcopy(self.authority_map)
            mutated["holds"][flag] = True
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                authority.check_holds(mutated["holds"], authority.REQUIRED_FALSE_HOLDS)

        mutated = copy.deepcopy(self.authority_map)
        mutated["holds"]["applicationDeploymentAuthority"] = "granted"
        with self.assertRaises(ValueError):
            authority.check_holds(mutated["holds"], authority.REQUIRED_FALSE_HOLDS)

    def test_refuses_shared_custody_domain_or_execution_environment(self):
        for field in ("proposedPrincipal", "keyCustodyDomain", "executionEnvironment"):
            mutated = copy.deepcopy(self.authority_map)
            src = next(p for p in mutated["principals"] if p["id"] == "evidenceSource")
            custody = next(p for p in mutated["principals"] if p["id"] == "auditCustody")
            custody[field] = src[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                authority.check_principals(mutated, self.role_review)

    def test_refuses_weakened_custody_or_verifier_separation(self):
        for pid, forbidden in (
            ("evidenceSource", "audit-custody-admin"),
            ("evidenceSource", "audit-key-release"),
            ("auditCustody", "evidence-source-signing"),
            ("independentVerifier", "archive-object-write"),
            ("routineAdministrator", "archive-direct-object-access"),
            ("temporaryProvisioner", "qualification-run-participation"),
        ):
            mutated = copy.deepcopy(self.authority_map)
            entry = next(p for p in mutated["principals"] if p["id"] == pid)
            entry["forbiddenDomains"].remove(forbidden)
            with self.subTest(pid=pid, forbidden=forbidden), self.assertRaises(ValueError):
                authority.check_principals(mutated, self.role_review)

    def test_refuses_v1_signer_namespace_drift(self):
        mutated = copy.deepcopy(self.authority_map)
        signer = next(p for p in mutated["principals"] if p["id"] == "retentionWitness")
        signer["signingNamespace"] = "hexalith-s414-mutated-namespace"
        with self.assertRaises(ValueError):
            authority.check_principals(mutated, self.role_review)

    def test_refuses_missing_effect_path_family_or_live_claim(self):
        mutated = copy.deepcopy(self.authority_map)
        mutated["effectPathCoverageMap"] = [
            row for row in mutated["effectPathCoverageMap"]
            if row["family"] != "source-publishing-and-independent-custody"
        ]
        with self.assertRaises(ValueError):
            authority.check_effect_paths(mutated)

        mutated = copy.deepcopy(self.authority_map)
        mutated["effectPathCoverageMap"][0]["verifiedLive"] = True
        with self.assertRaises(ValueError):
            authority.check_effect_paths(mutated)

        mutated = copy.deepcopy(self.authority_map)
        mutated["effectPathCoverageMap"][1]["dispositionFence"] = ""
        with self.assertRaises(ValueError):
            authority.check_effect_paths(mutated)

    def test_refuses_weaker_retention_or_timing_budget_overflow(self):
        for domain_name, change in (
            ("archive", {"mode": "GOVERNANCE"}),
            ("archive", {"minimumRetentionSeconds": 2591999}),
            ("auditCustody", {"encryptedRequired": False}),
            ("auditCustody", {"separateKeyAndRecoveryBoundary": False}),
            ("auditCustody", {"independentReader": "archiveSealReader"}),
        ):
            mutated = copy.deepcopy(self.authority_map)
            mutated["retentionDomains"][domain_name].update(change)
            with self.subTest(domain=domain_name, change=change), self.assertRaises(ValueError):
                authority.check_retention_and_timing(mutated)

        mutated = copy.deepcopy(self.authority_map)
        mutated["timingBudget"]["segments"][0]["allocatedSeconds"] = 300
        with self.assertRaises(ValueError):
            authority.check_retention_and_timing(mutated)

        mutated = copy.deepcopy(self.authority_map)
        mutated["timingBudget"]["illustrativeNotMeasured"] = False
        with self.assertRaises(ValueError):
            authority.check_retention_and_timing(mutated)

    def test_refuses_dropped_denial_check_or_missing_conflict_control(self):
        mutated = copy.deepcopy(self.authority_map)
        mutated["carriedForwardQualificationControls"]["negativeCases"].pop()
        with self.assertRaises(ValueError):
            authority.check_qualification_controls(mutated, self.verification)

        mutated = copy.deepcopy(self.authority_map)
        mutated["carriedForwardQualificationControls"]["additionalRequiredControls"] = [
            item for item in mutated["carriedForwardQualificationControls"]["additionalRequiredControls"]
            if item["id"] != "CTRL-CONFLICT-01"
        ]
        with self.assertRaises(ValueError):
            authority.check_qualification_controls(mutated, self.verification)

        mutated = copy.deepcopy(self.authority_map)
        mutated["excludedScope"]["stores"] = ["hexalith-staging-attempt-store"]
        with self.assertRaises(ValueError):
            authority.check_qualification_controls(mutated, self.verification)

    def test_refuses_premature_verifier_signoff_or_live_evidence_claim(self):
        for key, value in (
            ("liveTestsRun", 1),
            ("verifierSignOff", "approved"),
            ("status", "live-qualified"),
        ):
            mutated = copy.deepcopy(self.checklist)
            mutated[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                authority.check_verifier_checklist(mutated)

        mutated = copy.deepcopy(self.checklist)
        mutated["reviewAreas"][0]["verifierOutcome"] = "pass"
        with self.assertRaises(ValueError):
            authority.check_verifier_checklist(mutated)

        mutated = copy.deepcopy(self.checklist)
        mutated["requiredLiveEvidenceReferences"]["measuredTimingBudgetReceipt"] = "synthetic.json"
        with self.assertRaises(ValueError):
            authority.check_verifier_checklist(mutated)


if __name__ == "__main__":
    unittest.main()
