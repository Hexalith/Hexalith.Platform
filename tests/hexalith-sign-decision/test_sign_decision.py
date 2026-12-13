import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / ".git").exists() or (p / "_bmad").is_dir())
SCRIPT = ROOT / ".agents/skills/hexalith-sign-decision/scripts/sign_decision.py"


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    """Run the script as a subprocess, the way the agent does."""
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class SignDecisionTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / ".git").mkdir()

        self.ssh_dir = self.root / "ssh"
        self.ssh_dir.mkdir()
        self.key_path = self.ssh_dir / "id_ed25519_test_admin"
        subprocess.run(
            ["ssh-keygen", "-t", "ed25519", "-N", "", "-C", "admin@example.test", "-f", str(self.key_path)],
            capture_output=True,
            check=True,
        )
        fp_proc = subprocess.run(
            ["ssh-keygen", "-lf", str(self.key_path.with_suffix(".pub"))],
            capture_output=True,
            text=True,
            check=True,
        )
        self.fingerprint = fp_proc.stdout.strip().split()[1]
        pub_tokens = self.key_path.with_suffix(".pub").read_text(encoding="utf-8").strip().split()
        self.pub_key = f"{pub_tokens[0]} {pub_tokens[1]}"

        self.artifact = self.root / "scripts" / "target.sh"
        self.artifact.parent.mkdir(parents=True)
        self.artifact.write_text("#!/usr/bin/env bash\necho ok\n", encoding="utf-8")
        self.artifact_sha = hashlib.sha256(self.artifact.read_bytes()).hexdigest()

        self.decision_dir = self.root / "decisions" / "sample-20261213"
        self.decision_dir.mkdir(parents=True)
        self.namespace = "hexalith-test-decision"
        self.principal = "admin@example.test"

        self.signers_file = self.decision_dir / "allowed-signers"
        self.signers_file.write_text(
            f'{self.principal} namespaces="{self.namespace}" {self.pub_key}\n',
            encoding="utf-8",
        )
        self.signers_sha = hashlib.sha256(self.signers_file.read_bytes()).hexdigest()

        self.draft = {
            "schemaVersion": 1,
            "decisionId": "sample-20261213",
            "status": "draft-awaiting-administrator-signature",
            "authorizationGranted": False,
            "windowStartUtc": None,
            "windowEndUtc": None,
            "administratorSignatory": {
                "principal": self.principal,
                "signatureNamespace": self.namespace,
                "pinnedSshKeyFingerprint": self.fingerprint,
                "allowedSigners": {
                    "path": "decisions/sample-20261213/allowed-signers",
                    "sha256": self.signers_sha,
                },
            },
            "artifacts": {
                "targetScript": {
                    "path": "scripts/target.sh",
                    "sha256": self.artifact_sha,
                }
            },
        }
        (self.decision_dir / "authorization.draft.json").write_text(
            json.dumps(self.draft, indent=2) + "\n", encoding="utf-8"
        )

    def test_prepare_sign_and_verify_roundtrip(self) -> None:
        prep = run_cli(
            "prepare",
            str(self.decision_dir),
            "--ssh-dir",
            str(self.ssh_dir),
            "--project-root",
            str(self.root),
            "--window-hours",
            "2",
        )
        self.assertEqual(prep.returncode, 0, prep.stderr)
        data = json.loads(prep.stdout)
        self.assertTrue(data["ok"])
        self.assertEqual(len(data["decisions"]), 1)
        entry = data["decisions"][0]
        cmd = entry["signingCommand"]
        self.assertNotIn("\n", cmd)
        self.assertNotIn("<<", cmd)
        self.assertTrue(cmd.startswith("ssh-keygen -Y sign -f "))
        self.assertIn(f"-n {self.namespace}", cmd)
        self.assertEqual(entry["artifactsVerified"], 1)

        auth_path = self.decision_dir / "authorization.json"
        self.assertTrue(auth_path.is_file())
        auth_doc = json.loads(auth_path.read_text(encoding="utf-8"))
        self.assertTrue(auth_doc["authorizationGranted"])
        self.assertEqual(auth_doc["status"], "authorized-signed")

        # Execute the exact single-line signing command as the human Administrator would.
        sign_proc = subprocess.run(cmd, shell=True, cwd=self.root, capture_output=True, text=True, check=False)
        self.assertEqual(sign_proc.returncode, 0, sign_proc.stderr)

        ver = run_cli("verify", str(self.decision_dir), "--project-root", str(self.root))
        self.assertEqual(ver.returncode, 0, ver.stderr)
        ver_data = json.loads(ver.stdout)
        self.assertTrue(ver_data["ok"])
        v_entry = ver_data["decisions"][0]
        self.assertTrue(v_entry["signatureVerified"])
        self.assertTrue(v_entry["windowActive"])
        self.assertTrue(v_entry["authorizationGranted"])
        self.assertEqual(v_entry["artifactsVerified"], 1)

    def test_verify_refuses_expired_window_and_refresh_clears_stale_sig(self) -> None:
        prep = run_cli(
            "prepare",
            str(self.decision_dir),
            "--ssh-dir",
            str(self.ssh_dir),
            "--project-root",
            str(self.root),
        )
        self.assertEqual(prep.returncode, 0, prep.stderr)
        cmd = json.loads(prep.stdout)["decisions"][0]["signingCommand"]
        subprocess.run(cmd, shell=True, cwd=self.root, check=True, capture_output=True)

        expired = run_cli(
            "verify",
            str(self.decision_dir),
            "--project-root",
            str(self.root),
            "--now",
            "2099-01-01T00:00:00Z",
        )
        self.assertEqual(expired.returncode, 1)
        self.assertEqual(expired.stderr.count("\n"), 1, expired.stderr)
        self.assertIn("expired", expired.stderr)

        refreshed = run_cli(
            "prepare",
            str(self.decision_dir),
            "--refresh",
            "--ssh-dir",
            str(self.ssh_dir),
            "--project-root",
            str(self.root),
        )
        self.assertEqual(refreshed.returncode, 0, refreshed.stderr)
        self.assertFalse((self.decision_dir / "authorization.json.sig").exists())

    def test_prepare_refuses_artifact_digest_drift_with_one_line_error(self) -> None:
        self.artifact.write_text("#!/usr/bin/env bash\necho tampered\n", encoding="utf-8")
        res = run_cli(
            "prepare",
            str(self.decision_dir),
            "--ssh-dir",
            str(self.ssh_dir),
            "--project-root",
            str(self.root),
        )
        self.assertEqual(res.returncode, 1)
        self.assertEqual(res.stderr.count("\n"), 1, res.stderr)
        self.assertIn("artifact SHA-256 mismatch", res.stderr)

    def test_prepare_refuses_missing_matching_ssh_key(self) -> None:
        empty_ssh = self.root / "empty-ssh"
        empty_ssh.mkdir()
        res = run_cli(
            "prepare",
            str(self.decision_dir),
            "--ssh-dir",
            str(empty_ssh),
            "--project-root",
            str(self.root),
        )
        self.assertEqual(res.returncode, 1)
        self.assertEqual(res.stderr.count("\n"), 1, res.stderr)
        self.assertIn(self.fingerprint, res.stderr)


if __name__ == "__main__":
    unittest.main()
