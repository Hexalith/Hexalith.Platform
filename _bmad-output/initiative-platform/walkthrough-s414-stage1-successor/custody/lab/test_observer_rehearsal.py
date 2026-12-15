"""Regression tests for the disposable Story 4.14 observer rehearsal."""

import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import observer_rehearsal as lab


class ObserverRehearsalTests(unittest.TestCase):
    def setUp(self):
        self.good = {
            "apply": {lab.APPLY: "read", lab.KEY: "denied", lab.CONFIG: "denied"},
            "observer": {lab.APPLY: "denied", lab.KEY: "read", lab.CONFIG: "read"},
        }

    def test_isolation_requires_every_control(self):
        self.assertEqual(lab.classify(self.good), "isolated")
        for job in lab.JOBS:
            for marker in lab.MARKERS:
                for status in ("error", "missing", "wrong-marker", None):
                    with self.subTest(job=job, marker=marker, status=status):
                        altered = copy.deepcopy(self.good)
                        altered[job][marker] = status
                        self.assertEqual(lab.classify(altered), "inconclusive")

    def test_reject_incomplete_or_extra_results(self):
        for matrix in (None, {}, {"observer": self.good["observer"]},
                       {**self.good, "unknown": {}}, {**self.good, "observer": None},
                       {**self.good, "apply": {**self.good["apply"], "extra": "denied"}}):
            self.assertEqual(lab.classify(matrix), "inconclusive")

    def test_shared_read_is_visible_even_with_broken_control(self):
        self.good["observer"][lab.CONFIG] = "missing"
        self.good["apply"][lab.KEY] = "read"
        self.assertEqual(lab.classify(self.good), "shared-access")

    def test_disposable_jobs_and_cleanup(self):
        report = lab.rehearse()
        expected = {
            "separate": ("RDD", "DRR"), "shared": ("RRR", "RRR"),
            "key-only": ("RRD", "DRR"), "config-only": ("RDR", "DRR"),
            "reverse": ("RDD", "RRR"), "missing-config": ("RDM", "DRM"),
            "observer-blocked": ("RDD", "DDD"), "apply-blocked": ("DDD", "DRR"),
        }
        code = {"read": "R", "denied": "D", "missing": "M"}
        self.assertEqual(len(report["cases"]), len(expected))
        for case in report["cases"]:
            matrix = case["observations"]
            actual = tuple("".join(code[matrix[j][m]] for m in lab.MARKERS) for j in lab.JOBS)
            self.assertEqual(actual, expected.pop(case["case"]))
        self.assertFalse(expected)
        self.assertTrue(report["fixtureTreeRemoved"])
        for flag in ("independentObserverCustody", "effectiveFenceVerified", "liveAcceptance",
                     "authorizationGranted", "stage1Released"):
            self.assertIs(report[flag], False)


if __name__ == "__main__":
    unittest.main()
