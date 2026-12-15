"""Offline tests with isolated custody fixtures only."""

from contextlib import redirect_stderr, redirect_stdout
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import staging_stage1_custody as custody
import staging_stage1_prep as prep


class OriginalCredentialTests(unittest.TestCase):
    def setUp(self):
        home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.dict(os.environ, {"HOME": str(home)}))
        self.folder = Path(custody.DIRECTORY).expanduser()
        self.folder.mkdir(parents=True, mode=0o700)
        self.native = self.enterContext(mock.patch.object(prep, "NativeClient", side_effect=AssertionError))
        self.addCleanup(self.native.assert_not_called)

    def test_public_inventory_never_opens_custody(self):
        with mock.patch.object(custody, "local_check", side_effect=AssertionError):
            report = custody.inventory()
        self.assertFalse(report["localFilesChecked"])
        self.assertEqual(len(report["credentials"]), 4)
        self.assertTrue(all(c["notAfterUtc"] == "2027-12-08T20:21:46Z" for c in report["credentials"]))

    def test_untrusted_signature_refused_before_local_check(self):
        with mock.patch.object(prep, "verify_signature", side_effect=prep.Refusal("invalid signature")), \
                mock.patch.object(custody, "local_check", side_effect=AssertionError):
            with self.assertRaises(prep.Refusal):
                custody.inventory(True)

    def fixture_keys(self):
        for user in custody.ORIGINAL_USERS:
            path = self.folder / (user + ".key.pem")
            path.write_bytes(b"fixture-only")
            path.chmod(0o600)
        return path

    def test_matching_local_observation_keeps_all_holds(self):
        self.fixture_keys()
        certificate = self.folder / (custody.ORIGINAL_USERS[0] + ".crt.pem")
        certificate.write_bytes(b"fixture-only")
        certificate.chmod(0o600)
        expected = [item["publicKeySpkiDerSha256"] for item in custody.inventory()["credentials"]]
        with mock.patch.object(custody, "public_digest", side_effect=expected):
            report = custody.inventory(True)
        self.assertTrue(report["localFilesChecked"])
        self.assertEqual([x["authorizedCertificateFilePresent"] for x in report["credentials"]],
                         [True, False, False, False])
        for field in ("custodyVerified", "effectiveFenceVerified", "independentObserverCustody",
                      "inventoryComplete", "stage1Released", "authorizationGranted", "approvalGranted"):
            self.assertIs(report[field], False)
        self.assertNotIn("fixture-only", str(report))
        self.assertNotIn(str(self.folder), str(report))

    def test_missing_unsafe_or_mismatched_keys_emit_no_partial_inventory(self):
        key = self.fixture_keys()
        expected = [item["publicKeySpkiDerSha256"] for item in custody.inventory()["credentials"]]
        for reason in ("mismatch", "permissions", "hardlink", "symlink", "missing"):
            with self.subTest(reason=reason):
                if reason == "permissions":
                    key.chmod(0o644)
                elif reason == "hardlink":
                    key.chmod(0o600)
                    os.link(key, self.folder / "duplicate")
                elif reason == "symlink":
                    key.unlink()
                    key.symlink_to(self.folder / "duplicate")
                elif reason == "missing":
                    key.unlink()
                stdout, stderr = io.StringIO(), io.StringIO()
                with mock.patch.object(custody, "public_digest", side_effect=expected[:3] + ["0" * 64]) as digest, \
                        redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(custody.main(["--check-local-keys"]), 2)
                self.assertEqual(digest.call_count, 4 if reason == "mismatch" else 3)
                self.assertEqual(stdout.getvalue(), "")
                self.assertNotIn(str(self.folder), stderr.getvalue())

    def test_openssl_uses_only_public_output_and_refuses_malformed_input(self):
        key = self.fixture_keys()
        with key.open("rb") as stream, self.assertRaises(prep.Refusal):
            custody.public_digest(stream.fileno())


if __name__ == "__main__":
    unittest.main()
