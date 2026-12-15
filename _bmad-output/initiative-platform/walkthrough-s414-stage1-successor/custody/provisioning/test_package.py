"""Offline regression checks for the held Story 4.14 archive package."""

import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_package as package


class ArchivePlanTests(unittest.TestCase):
    def setUp(self):
        self.plan = package.read("store-plan.draft.json")
        self.policy = package.read("access-policy.draft.json")
        self.confirmed = package.read("../receipt-configuration-review-20261214.json")

    def test_complete_plan_stays_offline(self):
        result = package.check()
        self.assertEqual(result["checkedInputs"], 20)
        self.assertEqual(result["syntheticVersionCasesPassed"], 8)
        self.assertEqual(result["liveTestsRun"], 0)
        self.assertEqual(result["plannedDenialChecks"], 17)
        for flag in ("stage1Released", "providerConfigurationVerified", "authorizationGranted"):
            self.assertIs(result[flag], False)

    def test_require_complete_held_index(self):
        index = package.read("review-index.json")
        for change in ({"inputs": index["inputs"][:-1]}, {"inputs": index["inputs"] + index["inputs"][:1]},
                       {"storageChangesAuthorized": True}, {"stage1Released": True}):
            with self.subTest(field=next(iter(change))), self.assertRaises(ValueError):
                package.check_index({**index, **change})

    def test_reject_design_drift_and_authority(self):
        for parent, key, value in (
                (None, "excludedStores", []), ("keyLayout", "qualification", self.plan["keyLayout"]["run"]),
                ("confirmedDesign", "region", "other"), ("confirmedDesign", "minimumRetentionSeconds", 2591999),
                ("proposedResources", "bucketLabel", "hexalith-recovery-points"),
                ("proposedResources", "bucketLabel", "hexalith-staging-attempt-store"),
                ("proposedResources", "objectLockAtCreation", False), ("proposedResources", "versioning", "Suspended"),
                ("proposedResources", "publicAccess", True), ("proposedResources", "automaticDeletion", True),
                ("unresolved", "signedProvisioningDecision", "unreviewed"), (None, "authorizationGranted", True),
                (None, "stage1Released", True)):
            plan = copy.deepcopy(self.plan)
            (plan[parent] if parent else plan)[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                package.check_plan(plan, self.confirmed)

    def test_reject_shared_archive_access(self):
        for actor in ("apply", "observer", "retentionWitness", "routineAdministrator", "recoveryPrincipal"):
            policy = copy.deepcopy(self.policy)
            policy["archive"][actor] = policy["archive"]["witnessReader"]
            with self.subTest(actor=actor), self.assertRaises(ValueError):
                package.check_access(self.plan, policy)

    def test_reject_removed_restrictions(self):
        for field in ("runtimeProhibitions", "archiveNoDirectAccess"):
            for value in self.policy[field]:
                policy = copy.deepcopy(self.policy)
                policy[field].remove(value)
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    package.check_access(self.plan, policy)

    def test_reject_wider_grants_and_missing_conditions(self):
        for actor, change in (
                ("intake", {"actions": ["s3:PutObject", "s3:DeleteObject"]}),
                ("intake", {"conditions": {"registeredRun": True}}),
                ("witnessReader", {"actions": ["s3:GetObject"]}),
                ("sealReader", {"conditions": {}}),
                ("witnessReader", {"classes": ["inventory"]})):
            policy = copy.deepcopy(self.policy)
            policy["archive"][actor].update(change)
            with self.subTest(actor=actor), self.assertRaises(ValueError):
                package.check_access(self.plan, policy)


if __name__ == "__main__":
    unittest.main()
