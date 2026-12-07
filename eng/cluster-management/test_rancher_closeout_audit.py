#!/usr/bin/env python3
"""Unit tests for rancher_closeout_audit.py."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import rancher_closeout_audit as audit
from rancher_image_scan_binding import BindingError


class CloseoutAuditTests(unittest.TestCase):
    def test_full_repo_offline_audit_passes_and_keeps_holds_closed(self) -> None:
        report = audit.run_audit()
        self.assertEqual(report["status"], "offline-evidence-verified-holds-retained")
        self.assertTrue(report["predecessors"]["hop2"]["verified"])
        self.assertTrue(report["predecessors"]["retirement"]["verified"])
        self.assertEqual(report["story428Evidence"]["verifiedSignaturesCount"], 14)
        self.assertEqual(report["story428Evidence"]["verifiedLedgersCount"], 18)
        self.assertTrue(report["story428Evidence"]["p7bLegacyUidsMatch427"])
        self.assertTrue(report["story428Evidence"]["hop2StorageDigestReproduced"])
        self.assertGreater(report["markdownLinks"]["localLinksVerified"], 40)

        readiness = report["readiness"]
        self.assertFalse(readiness["story428ReadyForCloseout"])
        self.assertFalse(readiness["restoredManagerReconnectionReleased"])
        self.assertFalse(readiness["staging414Released"])
        self.assertFalse(readiness["g1Released"])
        self.assertTrue(
            any("unattended workload upgrades" in s for s in readiness["criteria"]["AC3,AC5-6"]["remaining"])
        )
        self.assertTrue(
            any("runtime-only images" in s for s in readiness["criteria"]["AC10"]["remaining"])
        )

    def test_refuses_extra_nested_sig_missing_ledger_entry_and_structured_mismatches(self) -> None:
        with tempfile.TemporaryDirectory() as td_str:
            copied = Path(td_str) / "4-28"
            shutil.copytree(audit.EVIDENCE_428, copied)

            # 1. Extra nested .sig file fails closed
            nested_sig = copied / "s428-stage-p6-import-20261206/nested/rogue.json.sig"
            nested_sig.parent.mkdir(parents=True, exist_ok=True)
            nested_sig.write_text("rogue\n", encoding="ascii")
            with self.assertRaisesRegex(BindingError, "unexpected-signature-set"):
                audit.verify_428_signatures_and_ledgers(copied)
            nested_sig.unlink()
            nested_sig.parent.rmdir()

            # 2. Removing result.json from a signed folder's SHA256SUMS fails closed
            p5_ledger = copied / "s428-stage-p5-auth-20261206/SHA256SUMS"
            orig_p5_ledger = p5_ledger.read_text(encoding="utf-8")
            p5_ledger.write_text(
                "\n".join(ln for ln in orig_p5_ledger.splitlines() if "result.json" not in ln) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "ledger-missing-required-entry:s428-stage-p5-auth-20261206:result.json"):
                audit.verify_428_signatures_and_ledgers(copied)
            p5_ledger.write_text(orig_p5_ledger, encoding="utf-8")

            # 3. Structured Hop 2 storage mismatch (even when digest string appears elsewhere) fails closed
            nc_path = copied / "s428-native-closeout-20261206t212549z/result.json"
            nc_ledger = copied / "s428-native-closeout-20261206t212549z/SHA256SUMS"
            orig_nc = nc_path.read_bytes()
            orig_nc_ledger = nc_ledger.read_text(encoding="utf-8")
            nc_obj = json.loads(orig_nc.decode("utf-8"))
            nc_obj["storage"]["hop2StorageDigestReproduced"] = False
            new_nc_bytes = (json.dumps(nc_obj, indent=2) + "\n").encode("utf-8")
            nc_path.write_bytes(new_nc_bytes)
            new_nc_sha = hashlib.sha256(new_nc_bytes).hexdigest()
            nc_ledger.write_text(
                "\n".join(
                    f"{new_nc_sha}  result.json" if ln.endswith("  result.json") else ln
                    for ln in orig_nc_ledger.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "native-closeout-hop2-digest-mismatch"):
                audit.verify_428_signatures_and_ledgers(copied)
            nc_path.write_bytes(orig_nc)
            nc_ledger.write_text(orig_nc_ledger, encoding="utf-8")

            # 4. Tampered Dec 7 access receipt bindings fails closed
            adm_path = copied / "s428-rancher-admin-20261207t175214z/result.json"
            adm_ledger = copied / "s428-rancher-admin-20261207t175214z/SHA256SUMS"
            orig_adm = adm_path.read_bytes()
            orig_adm_ledger = adm_ledger.read_text(encoding="utf-8")
            adm_obj = json.loads(orig_adm.decode("utf-8"))
            adm_obj["bindings"]["approvalSha256"] = "0" * 64
            new_adm_bytes = (json.dumps(adm_obj, indent=2) + "\n").encode("utf-8")
            adm_path.write_bytes(new_adm_bytes)
            new_adm_sha = hashlib.sha256(new_adm_bytes).hexdigest()
            adm_ledger.write_text(
                "\n".join(
                    f"{new_adm_sha}  result.json" if ln.endswith("  result.json") else ln
                    for ln in orig_adm_ledger.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "access-receipt-approval-binding-mismatch"):
                audit.verify_428_signatures_and_ledgers(copied)

    def test_checksum_ledger_verifier_rejects_tampered_or_missing_file(self) -> None:
        with tempfile.TemporaryDirectory() as td_str:
            td = Path(td_str)
            sample = td / "data.json"
            sample.write_bytes(b'{"ok":true}\n')
            digest = hashlib.sha256(sample.read_bytes()).hexdigest()
            ledger = td / "SHA256SUMS"
            ledger.write_text(f"{digest}  data.json\n", encoding="utf-8")
            self.assertEqual(len(audit.verify_checksum_ledger(ledger)), 1)

            # Tamper file
            sample.write_bytes(b'{"ok":false}\n')
            with self.assertRaisesRegex(BindingError, "checksum-mismatch"):
                audit.verify_checksum_ledger(ledger)

            # Missing file
            sample.unlink()
            with self.assertRaisesRegex(BindingError, "missing-checksummed-file"):
                audit.verify_checksum_ledger(ledger)

    def test_markdown_link_checker_detects_broken_and_escaping_links(self) -> None:
        with tempfile.TemporaryDirectory() as td_str:
            repo = Path(td_str)
            target = repo / "existing.md"
            target.write_text("# ok\n", encoding="utf-8")
            doc = repo / "doc.md"
            doc.write_text(
                "Good [link](existing.md#section) and [web](https://example.com) and [anchor](#local).\n",
                encoding="utf-8",
            )
            res = audit.verify_local_markdown_links((doc,), repo_root=repo)
            self.assertEqual(res["localLinksVerified"], 1)

            doc.write_text("Broken [missing](nope.md).\n", encoding="utf-8")
            with self.assertRaisesRegex(BindingError, "broken-local-links"):
                audit.verify_local_markdown_links((doc,), repo_root=repo)

            doc.write_text("Escape [out](../../etc/passwd).\n", encoding="utf-8")
            with self.assertRaisesRegex(BindingError, "escapes-repo"):
                audit.verify_local_markdown_links((doc,), repo_root=repo)

    def test_cli_outputs_valid_json_and_summary(self) -> None:
        json_buf = io.StringIO()
        with contextlib.redirect_stdout(json_buf):
            rc = audit.main(["--json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(json_buf.getvalue())
        self.assertEqual(parsed["story"], "4.28")
        self.assertEqual(parsed["status"], "offline-evidence-verified-holds-retained")
        self.assertEqual(parsed["story428Evidence"]["verifiedSignaturesCount"], 14)
        self.assertFalse(parsed["readiness"]["story428ReadyForCloseout"])

        summary_buf = io.StringIO()
        with contextlib.redirect_stdout(summary_buf):
            rc_sum = audit.main([])
        self.assertEqual(rc_sum, 0)
        self.assertIn("Story 4.28 offline audit PASSED", summary_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
