"""Offline-only worksheet contract. No protected system, hosted API or permission path."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import works_policy_review as review


class Worksheets(unittest.TestCase):
    def setUp(self):
        self.selection = dict(product="a" * 40, tree="b" * 40, packages={"sample": "0.1.0"},
                              highestReachableStable={"tag": "v0.0.1"}, delivery="c" * 40)
        self.selection.update(dict.fromkeys("""testInventory independentConsumers retainedPlatform oldReaderExclusion
            dependencies manifestSha256 packageActionRevision packageVerifierRevision offlineComparison enforcingBuildsRevision enforcingBuildsTree enforcingPin
            releaseSwitchOwner trustedIssuerRefs artifactRouteRef localAcceptedDeliveryComparison proposedDelivery""".split()))
        self.current = review.worksheets(self.selection)
        self.roles = {"Works", "Builds", "CiCd"}
        self.cards = {f"{role.lower()}-release-request.json": role for role in self.roles}
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.write(self.current)

    def write(self, records):
        for name, value in records.items():
            (self.folder / name).write_bytes(review.render(value))

    def test_only_three_incomplete_unsigned_envelopes(self):
        self.assertEqual(set(self.current), set(self.cards) | {"proposal.json", "gaps.json"})
        review.compare(self.folder, self.current)
        fields = ("decisionId", "runId", "requestDigest", "selectionDigest", "decisionRef", "approverRef",
                  "decidedAtUtc", "validFromUtc", "expiresAtUtc", "revocationRef")
        for name, role in self.cards.items():
            card = self.current[name]
            self.assertIs(card["unsigned"], True)
            self.assertEqual(card["status"], "INCOMPLETE")
            self.assertTrue(card["ownerGaps"])
            self.assertEqual(card["envelope"], dict(role=role, schemaVersion=1, purpose="release",
                             dependencies=[], disposition="WITHHELD", allowedActions=[], **dict.fromkeys(fields)))
        for record in self.current.values():
            self.assertIs(record["qualifying"], False)
            self.assertEqual(record["allowedActions"], [])
            self.assertEqual(record["publication"], "withheld")
            self.assertEqual(record["offlineSelectionSha256"], review.fingerprint(self.selection))
            self.assertEqual(record["offlineRequestSha256"],
                             review.fingerprint(self.current["proposal.json"]["offlineRequest"]))

    def test_each_binding_change_invalidates_every_role_and_coherent_prior_set(self):
        for key in self.selection:
            prior = review.worksheets({**self.selection, key: "obsolete"})
            for name in self.cards:
                with self.subTest(key=key, card=name):
                    for binding in ("offlineSelectionSha256", "offlineRequestSha256"):
                        self.assertNotEqual(prior[name][binding], self.current[name][binding])
                    self.write({**self.current, name: prior[name]})
                    with self.assertRaises(ValueError):
                        review.compare(self.folder, self.current)
            self.write(prior)
            review.compare(self.folder, prior)
            with self.assertRaises(ValueError):
                review.compare(self.folder, self.current)

    def test_no_authority_marks_or_substitutes(self):
        for name in self.cards:
            for field, value in {"allowedActions": ["publish"], "schemaVersion": True,
                                 "role": "other", "disposition": "approved", "signature": "fixture",
                                 "purpose": "action", "dependencies": ["run"]}.items():
                with self.subTest(card=name, field=field):
                    records = deepcopy(self.current)
                    records[name]["envelope"][field] = value
                    self.write(records)
                    with self.assertRaises(ValueError):
                        review.compare(self.folder, self.current)

    def test_rejects_missing_extra_and_linked_copies(self):
        path = self.folder / "proposal.json"
        path.unlink()
        with self.assertRaises(ValueError):
            review.compare(self.folder, self.current)
        path.symlink_to(self.folder / "gaps.json")
        with self.assertRaises(ValueError):
            review.compare(self.folder, self.current)
        path.unlink()
        self.write(self.current)
        (self.folder / "extra.json").write_bytes(b"{}")
        with self.assertRaises(ValueError):
            review.compare(self.folder, self.current)

    def test_rejects_duplicate_keys_and_reserialized_copies(self):
        path = self.folder / "gaps.json"
        path.write_bytes(json.dumps(self.current[path.name]).encode())
        with self.assertRaises(ValueError):
            review.compare(self.folder, self.current)
        with self.assertRaises(ValueError):
            review.parse_report(b'{"x":true,"x":false}')

    def test_diagnostic_bindings_and_recording_are_distinct(self):
        comparison = {"diagnosticOnly": {"version": "99.0.1"}, "temporaryCreateOnly": {"version": "2.3.0"}}
        current = review.worksheets({**self.selection, "offlineComparison": comparison})
        for owner in ("works", "builds"):
            card = current[owner + "-release-request.json"]
            self.assertEqual(comparison, card["bindings"]["offlineComparison"])
        works = current["works-release-request.json"]
        self.assertIsNone(works["bindings"]["packageVerifierRevision"])
        self.assertTrue(any("immutable verifier" in item for item in works["ownerGaps"]))

    def test_joined_observation_changes_all_three_request_bindings(self):
        def files(digest):
            comparison = {"joinedConsumers": {"reportSha256": digest}}
            return review.worksheets({**self.selection, "offlineComparison": comparison})
        old, selected = files("1" * 64), files("2" * 64)
        for name in self.cards:
            with self.subTest(role=self.cards[name]):
                self.assertNotEqual(old[name]["offlineRequestSha256"], selected[name]["offlineRequestSha256"])
                self.assertNotEqual(old[name]["offlineSelectionSha256"], selected[name]["offlineSelectionSha256"])
        self.write(old)
        with self.assertRaises(ValueError):
            review.compare(self.folder, selected)

    def test_rejects_repeated_inputs_and_abbreviations_before_reading_any_fixture(self):
        for option in ("--inputs", "--inp", "--inputs=obsolete", "--in=obsolete"):
            with self.subTest(option=option):
                result = subprocess.run([sys.executable, "-IB", review.__file__, "--inputs", "current",
                                         option, *([] if "=" in option else ["obsolete"]), "--measure"],
                                        capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(result.stderr, b"Works policy review withheld. owner=Platform binding=arguments\n")

    def test_owner_gap_never_echoes_unknown_inputs(self):
        with self.assertRaisesRegex(review.Gap, "owner=Works binding=works.json$"):
            review.selection(self.folder)


if __name__ == "__main__":
    unittest.main()
