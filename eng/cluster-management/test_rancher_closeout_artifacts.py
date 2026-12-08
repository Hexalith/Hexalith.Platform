from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import rancher_closeout_artifacts as audit


class CloseoutArtifactsTests(unittest.TestCase):
    child = "sha256:" + "a" * 64
    index = "sha256:" + "b" * 64

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.p3 = [
            {"key": f"p3-{i}", "pinnedAmd64Ref": f"docker.io/rancher/p3-{i}@{self.child}",
             "amd64Digest": self.child, "indexDigest": self.index}
            for i in range(14)
        ]
        self.p4 = [{"key": key, "amd64Digest": self.child} for key in audit.P4_REPOS]

    def reconcile(self, *observed, indexes=None):
        with patch.object(audit, "scan_pair") as scan_pair:
            result = audit.reconcile(self.p3, self.p4, set(observed), self.root, indexes)
            self.assertGreaterEqual(scan_pair.call_count, 19)
            return {row["observed"]: (row["scanBinding"], row["approval"]) for row in result}

    def test_retained_decisions_check_in_their_own_namespaces(self):
        for stage in ("p3-artifacts", "p4-install", "p5-auth", "p6-import", "p7a-native-cert"):
            self.assertEqual(audit.signed_decision(stage)["signatureNamespace"], f"hexalith-stage-{stage}")

    def test_p3_and_p4_matches_do_not_imply_same_approval(self):
        observed = (
            ("rancher/p3-0", self.index),
            ("rancher/rancher-webhook", self.index),
            ("rancher/fleet", self.child),
            ("rancher/unlisted", self.child),
        )
        self.assertEqual(self.reconcile(*observed), {
            f"rancher/p3-0@{self.index}": ("signed-ledger-index-only", "exact-p3-identity"),
            f"rancher/rancher-webhook@{self.index}": ("exact-runtime-index-required", "not-established"),
            f"rancher/fleet@{self.child}": ("direct-amd64-digest", "not-established"),
            f"rancher/unlisted@{self.child}": ("no-retained-scan", "not-established"),
        })

    def test_exact_index_binding_does_not_authorize_unapproved_p3_index(self):
        different_index = "sha256:" + "c" * 64
        path = self.root / (different_index.removeprefix("sha256:") + ".json")
        path.touch()
        with patch.object(audit, "scan_pair") as pair:
            result = audit.reconcile(self.p3, self.p4, {("rancher/p3-0", different_index)}, self.root, self.root)
            pair.assert_called_with(self.root, self.p3[0], f"rancher/p3-0@{self.child}",
                                    f"rancher/p3-0@{different_index}", path)
        self.assertEqual(result[0]["scanBinding"], "exact-runtime-index")
        self.assertEqual(result[0]["approval"], "not-established")

    def test_incomplete_or_duplicate_scan_sets_are_refused(self):
        with patch.object(audit, "scan_pair"):
            with self.assertRaisesRegex(audit.BindingError, "incomplete-retained-scan-cohort"):
                audit.reconcile(self.p3[:-1], self.p4, set(), self.root, None)
            with self.assertRaisesRegex(audit.BindingError, "duplicate-p3-image"):
                audit.reconcile(self.p3 + self.p3[:1], self.p4, set(), self.root, None)

    def test_receipt_must_match_the_signed_next_decision(self):
        p5 = audit.signed_decision("p5-auth")
        digest = p5["prerequisitesSha256"]["stage_p4_result_json"]
        self.assertEqual(audit.read_receipt("p4-install", digest)["status"], "passed")
        with self.assertRaisesRegex(audit.BindingError, "receipt-digest-mismatch"):
            audit.read_receipt("p4-install", "0" * 64)

    def test_p6_partial_image_ids_are_not_a_match(self):
        p7a = audit.signed_decision("p7a-native-cert")
        receipt = audit.read_receipt("p6-import", p7a["prerequisitesSha256"]["stage_p6_result_json"])
        self.assertEqual(len(audit.p6_image_ids(receipt)), 3)
        receipt["addedSystemSurface"]["pods"][0]["imageIDs"] = []
        with self.assertRaisesRegex(audit.BindingError, "incomplete-p6-image-ids"):
            audit.p6_image_ids(receipt)

    def test_p4_manifest_must_match_p3_even_if_p4_file_matches(self):
        ledger, files = {}, []
        for name, (entry, field) in audit.BUNDLE_P3_KEYS.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"fixture")
            digest = sha256(path.read_bytes()).hexdigest()
            files.append(f"{digest}  {name}\n")
            ledger[entry] = {field: digest}
        manifest = "".join(files).encode()
        (self.root / "SHA256SUMS").write_bytes(manifest)
        digest = sha256(manifest).hexdigest()
        self.assertEqual(audit.bundle_files(self.root, digest, ledger), len(files))
        ledger["k3s_v1_36_7_k3s1_amd64_binary"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(audit.BindingError, "p3-p4-artifact-mismatch"):
            audit.bundle_files(self.root, digest, ledger)
        (self.root / "k3s").write_bytes(b"tampered")
        with self.assertRaisesRegex(audit.BindingError, "p4-bundle-file-digest-mismatch"):
            audit.bundle_files(self.root, digest, ledger)


if __name__ == "__main__":
    unittest.main()
