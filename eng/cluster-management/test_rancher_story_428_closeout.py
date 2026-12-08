#!/usr/bin/env python3
"""Unit tests for rancher_story_428_closeout.py."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from authority_lineage import AuthorityLineageError
from rancher_image_scan_binding import BindingError
import rancher_story_428_closeout as closeout


def _make_keypair(td: Path, name: str = "admin") -> tuple[Path, str]:
    key = td / f"id_{name}"
    subprocess.run(
        ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)],
        check=True,
    )
    fp = subprocess.run(
        ["ssh-keygen", "-lf", f"{key}.pub"],
        check=True,
        text=True,
        capture_output=True,
    ).stdout.split()[1]
    return key, fp


def _sign_file(key: Path, target: Path, namespace: str) -> Path:
    subprocess.run(
        ["ssh-keygen", "-q", "-Y", "sign", "-f", str(key), "-n", namespace, str(target)],
        check=True,
    )
    return Path(f"{target}.sig")


class Story428CloseoutTests(unittest.TestCase):
    def test_build_and_validate_against_repo_passes(self) -> None:
        doc = closeout.build_closeout_decision(decision_id="s428-closeout-20261208")
        summary = closeout.validate_closeout_decision(doc)
        self.assertEqual(summary["status"], "valid-story-4-28-closeout-decision")
        self.assertEqual(summary["decisionId"], "s428-closeout-20261208")
        self.assertEqual(summary["boundPriorSignedFolders"], 18)
        self.assertEqual(summary["boundPinnedProcedures"], 8)
        self.assertTrue(summary["story428Accepted"])
        self.assertEqual(
            summary["heldDownstreamGates"],
            ["liveOperations", "restoredManagerReconnection", "staging414", "g1"],
        )

    def test_signed_roundtrip_and_negative_signature_checks(self) -> None:
        with tempfile.TemporaryDirectory() as td_str:
            td = Path(td_str)
            key, fp = _make_keypair(td, "admin")
            other_key, _ = _make_keypair(td, "other")
            doc = closeout.build_closeout_decision(
                decision_id="s428-closeout-20261208",
                pinned_fp=fp,
            )
            payload_path = td / "decision.json"
            payload_path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
            sig_path = _sign_file(key, payload_path, closeout.NAMESPACE)

            verified = closeout.verify_signed_closeout_decision(
                payload_path,
                sig_path,
                pinned_fp=fp,
            )
            self.assertEqual(verified["status"], "verified-signed-story-4-28-closeout")
            self.assertEqual(verified["verifiedSignerFingerprint"], fp)

            # Wrong namespace signature rejected
            wrong_ns_payload = td / "wrong-ns.json"
            wrong_ns_payload.write_bytes(payload_path.read_bytes())
            wrong_ns_sig = _sign_file(key, wrong_ns_payload, "hexalith-rancher-closeout-disposition")
            with self.assertRaises(AuthorityLineageError):
                closeout.verify_signed_closeout_decision(
                    wrong_ns_payload,
                    wrong_ns_sig,
                    pinned_fp=fp,
                )

            # Wrong signer key rejected
            wrong_key_payload = td / "wrong-key.json"
            wrong_key_payload.write_bytes(payload_path.read_bytes())
            wrong_key_sig = _sign_file(other_key, wrong_key_payload, closeout.NAMESPACE)
            with self.assertRaises(AuthorityLineageError):
                closeout.verify_signed_closeout_decision(
                    wrong_key_payload,
                    wrong_key_sig,
                    pinned_fp=fp,
                )

    def test_gate_separation_and_tamper_refusals(self) -> None:
        base = closeout.build_closeout_decision(decision_id="s428-closeout-20261208")

        for gate in ("liveOperations", "restoredManagerReconnection", "staging414", "g1"):
            mut = copy.deepcopy(base)
            mut["releases"][gate] = True
            with self.assertRaisesRegex(BindingError, f"closeout-cannot-release:{gate}"):
                closeout.validate_closeout_decision(mut)

        mut_unacc = copy.deepcopy(base)
        mut_unacc["releases"]["story428Acceptance"] = False
        with self.assertRaisesRegex(BindingError, "closeout-must-accept-story-428"):
            closeout.validate_closeout_decision(mut_unacc)

        mut_early = copy.deepcopy(base)
        mut_early["decidedAtUtc"] = "2026-12-08T14:00:00Z"
        with self.assertRaisesRegex(BindingError, "decided-at-before-running-restore-completion"):
            closeout.validate_closeout_decision(mut_early)

        mut_proc = copy.deepcopy(base)
        mut_proc["pinnedProceduresSha256"]["rancher_recovery_md"] = "0" * 64
        with self.assertRaisesRegex(BindingError, "pinned-procedures-digest-mismatch"):
            closeout.validate_closeout_decision(mut_proc)

        mut_ev = copy.deepcopy(base)
        mut_ev["signedEvidenceSha256"]["s428-running-restore-20261208t140254z"]["payloadSha256"] = "0" * 64
        with self.assertRaisesRegex(BindingError, "prior-signed-evidence-digest-mismatch"):
            closeout.validate_closeout_decision(mut_ev)

        mut_dep = copy.deepcopy(base)
        mut_dep["ownership"]["deputyPresent"] = True
        with self.assertRaisesRegex(BindingError, "ownership-mismatch"):
            closeout.validate_closeout_decision(mut_dep)

        mut_timing = copy.deepcopy(base)
        mut_timing["measuredTimingsSeconds"]["timingsAreInitialMeasurementsNotIntegratedRpoRto"] = False
        with self.assertRaisesRegex(BindingError, "measured-timings-mismatch"):
            closeout.validate_closeout_decision(mut_timing)

    def test_validate_external_output_path_refuses_git_symlink_and_overwrite(self) -> None:
        with self.assertRaisesRegex(BindingError, "output-path-must-be-outside-git"):
            closeout.validate_external_output_path(closeout.REPO_ROOT / "tmp-decision.json")

        with tempfile.TemporaryDirectory() as td_str:
            td = Path(td_str)
            existing = td / "existing.json"
            existing.write_text("{}\n", encoding="utf-8")
            with self.assertRaisesRegex(BindingError, "refusing-to-overwrite-existing-output"):
                closeout.validate_external_output_path(existing)

            real_dir = td / "real"
            real_dir.mkdir()
            link_dir = td / "link"
            link_dir.symlink_to(real_dir)
            with self.assertRaisesRegex(BindingError, "symlink-in-output-path"):
                closeout.validate_external_output_path(link_dir / "decision.json")


if __name__ == "__main__":
    unittest.main()
