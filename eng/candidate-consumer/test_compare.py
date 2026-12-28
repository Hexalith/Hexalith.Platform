"""Offline cross-language vectors and full retained diagnostic comparison."""
import json
import unittest

import compare


class MatrixTests(unittest.TestCase):
    def test_reproduce(self):
        fixture, report = compare.report()
        self.assertEqual(report, json.loads((compare.HERE / "comparison.v1.json").read_bytes()))
        self.assertEqual(compare.digest(fixture), report["syntheticFixtureSha256"])
        self.assertEqual(fixture["digests"]["required"], "a95686633dd1b572df7c0f68ace377f57ea41d5c4ea06bbcd773d03870237a51")

    def test_every_consumer_is_indispensable(self):
        design = json.loads((compare.HERE / "inventory.v1.json").read_bytes())
        history = json.loads(compare.OBSERVATIONS.read_bytes())
        for name in history["finalSignedRuns"]:
            run = history["signedFixtures"][name]
            for entry, members in run["runnerObserver"].items():
                for member in list(members):
                    with self.subTest(name=name, entry=entry, member=member):
                        old = members.pop(member)
                        with self.assertRaisesRegex(ValueError, member):
                            compare.compare(design, history)
                        members[member] = old

    def test_foreign_entry_and_container(self):
        design = json.loads((compare.HERE / "inventory.v1.json").read_bytes())
        for fault in ("entry", "image", "trx", "archive", "replay"):
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                history = json.loads(compare.OBSERVATIONS.read_bytes())
                run = history["signedFixtures"]["services32"]
                if fault == "entry":
                    entry = "Hexalith.Builds.Module.EventStoreHost"
                    run["diagnosticProcessMaps"][entry][entry] = ""
                elif fault == "image":
                    next(iter(run["containers"].values()))["runLabel"] = "foreign"
                elif fault == "trx":
                    run["trx"][history["requiredNativeIds"][0]] = "Skipped"
                elif fault == "archive":
                    run["producerInputs"]["archiveSha512"].popitem()
                else:
                    run["producerInputs"]["attemptId"] = history["signedFixtures"]["services31"]["producerInputs"]["attemptId"]
                compare.compare(design, history)

    def test_same_version_wrong_bytes(self):
        design = json.loads((compare.HERE / "inventory.v1.json").read_bytes())
        history = json.loads(compare.OBSERVATIONS.read_bytes())
        for row in design["released"]:
            with self.subTest(package=row["id"]):
                old = row["assemblySha256"]
                row["assemblySha256"] = "0"*64
                with self.assertRaisesRegex(ValueError, row["id"]):
                    compare.compare(design, history)
                row["assemblySha256"] = old
