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
from unittest import mock

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import rancher_closeout_audit as audit
from rancher_image_scan_binding import BindingError


class CloseoutAuditTests(unittest.TestCase):
    def test_full_repo_offline_audit_passes_and_keeps_downstream_gates_held(self) -> None:
        report = audit.run_audit()
        self.assertEqual(report["status"], "story-4-28-accepted-downstream-gates-retained")
        self.assertTrue(report["predecessors"]["hop2"]["verified"])
        self.assertTrue(report["predecessors"]["retirement"]["verified"])
        self.assertEqual(report["story428Evidence"]["verifiedSignaturesCount"], 19)
        self.assertEqual(report["story428Evidence"]["verifiedLedgersCount"], 24)
        self.assertTrue(report["story428Evidence"]["p7bLegacyUidsMatch427"])
        self.assertTrue(report["story428Evidence"]["hop2StorageDigestReproduced"])
        self.assertTrue(report["story428Evidence"]["closeoutDispositionVerified"])
        self.assertEqual(
            report["story428Evidence"]["closeoutDispositionId"],
            audit.CLOSEOUT_DISPOSITION_FOLDER,
        )
        self.assertTrue(report["story428Evidence"]["preservationCloseoutVerified"])
        self.assertEqual(
            report["story428Evidence"]["preservationCloseoutId"],
            audit.PRESERVATION_CLOSEOUT_FOLDER,
        )
        self.assertTrue(report["story428Evidence"]["authOutageCloseoutVerified"])
        self.assertEqual(
            report["story428Evidence"]["authOutageCloseoutId"],
            audit.AUTH_OUTAGE_CLOSEOUT_FOLDER,
        )
        self.assertTrue(report["story428Evidence"]["runningRestoreVerified"])
        self.assertEqual(
            report["story428Evidence"]["runningRestoreId"],
            audit.RUNNING_RESTORE_FOLDER,
        )
        self.assertTrue(report["story428Evidence"]["story428CloseoutVerified"])
        self.assertEqual(
            report["story428Evidence"]["story428CloseoutId"],
            audit.STORY_428_CLOSEOUT_FOLDER,
        )
        self.assertTrue(report["story428Evidence"]["story428Accepted"])
        self.assertGreater(report["markdownLinks"]["localLinksVerified"], 40)

        readiness = report["readiness"]
        for verified_group in ("AC1-2", "AC3,AC5-6", "AC4,AC13", "AC7-8", "AC9", "AC10", "AC11-12"):
            self.assertEqual(readiness["criteria"][verified_group]["status"], "historical-evidence-verified")
            self.assertEqual(readiness["criteria"][verified_group]["remaining"], [])
        self.assertEqual(readiness["openCriteria"], [])
        self.assertTrue(readiness["story428ReadyForCloseout"])
        self.assertTrue(readiness["story428Accepted"])
        self.assertFalse(readiness["restoredManagerReconnectionReleased"])
        self.assertFalse(readiness["staging414Released"])
        self.assertFalse(readiness["g1Released"])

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
            adm_path.write_bytes(orig_adm)
            adm_ledger.write_text(orig_adm_ledger, encoding="utf-8")

            # 5. Tampering artifact-ledger.json + unsigned SHA256SUMS fails signed P3 binding check
            p3_ledger_json = copied / "s428-stage-p3-artifacts-20261206/artifact-ledger.json"
            p3_sums = copied / "s428-stage-p3-artifacts-20261206/SHA256SUMS"
            orig_p3_json = p3_ledger_json.read_bytes()
            orig_p3_sums = p3_sums.read_text(encoding="utf-8")
            tampered_p3 = orig_p3_json + b"\n"
            p3_ledger_json.write_bytes(tampered_p3)
            tampered_p3_sha = hashlib.sha256(tampered_p3).hexdigest()
            p3_sums.write_text(
                "\n".join(
                    f"{tampered_p3_sha}  artifact-ledger.json" if ln.endswith("  artifact-ledger.json") else ln
                    for ln in orig_p3_sums.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "p3-artifact-ledger-binding-mismatch"):
                audit.verify_428_signatures_and_ledgers(copied)
            p3_ledger_json.write_bytes(orig_p3_json)
            p3_sums.write_text(orig_p3_sums, encoding="utf-8")

            # 6. Tampering p5 result.json + unsigned SHA256SUMS fails signed downstream P6 prerequisite check
            p5_res = copied / "s428-stage-p5-auth-20261206/result.json"
            p5_sums = copied / "s428-stage-p5-auth-20261206/SHA256SUMS"
            orig_p5_res = p5_res.read_bytes()
            orig_p5_sums = p5_sums.read_text(encoding="utf-8")
            tampered_p5 = orig_p5_res + b"\n"
            p5_res.write_bytes(tampered_p5)
            tampered_p5_sha = hashlib.sha256(tampered_p5).hexdigest()
            p5_sums.write_text(
                "\n".join(
                    f"{tampered_p5_sha}  result.json" if ln.endswith("  result.json") else ln
                    for ln in orig_p5_sums.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "p5-result-prerequisite-mismatch"):
                audit.verify_428_signatures_and_ledgers(copied)
            p5_res.write_bytes(orig_p5_res)
            p5_sums.write_text(orig_p5_sums, encoding="utf-8")

            # 7. Tampering Dec 7 scope.json + unsigned SHA256SUMS fails signed approval scopeSha256 check
            scope_path = copied / "s428-rancher-admin-20261207t175214z/scope.json"
            orig_scope = scope_path.read_bytes()
            tampered_scope = orig_scope + b"\n"
            scope_path.write_bytes(tampered_scope)
            tampered_scope_sha = hashlib.sha256(tampered_scope).hexdigest()
            adm_ledger.write_text(
                "\n".join(
                    f"{tampered_scope_sha}  scope.json" if ln.endswith("  scope.json") else ln
                    for ln in orig_adm_ledger.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "access-scope-binding-mismatch"):
                audit.verify_428_signatures_and_ledgers(copied)
            scope_path.write_bytes(orig_scope)
            adm_ledger.write_text(orig_adm_ledger, encoding="utf-8")

            # 8. Deleting SHA256SUMS from an unsigned credited folder fails closed
            anon_sums = copied / "s428-rancher-anonymous-20261207t014019z/SHA256SUMS"
            orig_anon_sums = anon_sums.read_text(encoding="utf-8")
            anon_sums.unlink()
            with self.assertRaisesRegex(BindingError, "missing-credited-folder-ledger:s428-rancher-anonymous-20261207t014019z"):
                audit.verify_428_signatures_and_ledgers(copied)
            anon_sums.write_text(orig_anon_sums, encoding="utf-8")

            # 9. Non-dict nested JSON fails closed with BindingError (not AttributeError)
            nc_null = json.loads(orig_nc.decode("utf-8"))
            nc_null["nativeAccess"] = None
            nc_null_bytes = (json.dumps(nc_null, indent=2) + "\n").encode("utf-8")
            nc_path.write_bytes(nc_null_bytes)
            nc_null_sha = hashlib.sha256(nc_null_bytes).hexdigest()
            nc_ledger.write_text(
                "\n".join(
                    f"{nc_null_sha}  result.json" if ln.endswith("  result.json") else ln
                    for ln in orig_nc_ledger.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "workload-uid-mismatch:s428-native-closeout-20261206t212549z"):
                audit.verify_428_signatures_and_ledgers(copied)
            nc_path.write_bytes(orig_nc)
            nc_ledger.write_text(orig_nc_ledger, encoding="utf-8")

            # 10. Stage receipt timestamp outside signed decision window fails closed
            p4_res_path = copied / "s428-stage-p4-install-20261206/result.json"
            p4_ledger = copied / "s428-stage-p4-install-20261206/SHA256SUMS"
            orig_p4_res = p4_res_path.read_bytes()
            orig_p4_ledger = p4_ledger.read_text(encoding="utf-8")
            p4_bad = json.loads(orig_p4_res.decode("utf-8"))
            p4_bad["completedAtUtc"] = "2026-12-06T23:59:59Z"
            p4_bad_bytes = (json.dumps(p4_bad, indent=2) + "\n").encode("utf-8")
            p4_res_path.write_bytes(p4_bad_bytes)
            p4_bad_sha = hashlib.sha256(p4_bad_bytes).hexdigest()
            p4_ledger.write_text(
                "\n".join(
                    f"{p4_bad_sha}  result.json" if ln.endswith("  result.json") else ln
                    for ln in orig_p4_ledger.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "p4-result-prerequisite-mismatch"):
                audit.verify_428_signatures_and_ledgers(copied)
            p4_res_path.write_bytes(orig_p4_res)
            p4_ledger.write_text(orig_p4_ledger, encoding="utf-8")

            # 11. P8 receipt timestamp outside signed decision window fails closed
            p8_res_path = copied / "s428-stage-p8-backup-restore-20261206/result.json"
            p8_ledger = copied / "s428-stage-p8-backup-restore-20261206/SHA256SUMS"
            orig_p8_res = p8_res_path.read_bytes()
            orig_p8_ledger = p8_ledger.read_text(encoding="utf-8")
            p8_bad = json.loads(orig_p8_res.decode("utf-8"))
            p8_bad["completedAtUtc"] = "2026-12-06T23:59:59Z"
            p8_bad_bytes = (json.dumps(p8_bad, indent=2) + "\n").encode("utf-8")
            p8_res_path.write_bytes(p8_bad_bytes)
            p8_bad_sha = hashlib.sha256(p8_bad_bytes).hexdigest()
            p8_ledger.write_text(
                "\n".join(
                    f"{p8_bad_sha}  result.json" if ln.endswith("  result.json") else ln
                    for ln in orig_p8_ledger.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "stage-result-outside-signed-window:s428-stage-p8-backup-restore-20261206"):
                audit.verify_428_signatures_and_ledgers(copied)
            p8_res_path.write_bytes(orig_p8_res)
            p8_ledger.write_text(orig_p8_ledger, encoding="utf-8")

            # 12. Failed Dec 7 denial outcome fails closed even when bindings and status match
            pub_res_path = copied / "s428-rancher-denial-public-20261207t143656z/result.json"
            pub_ledger = copied / "s428-rancher-denial-public-20261207t143656z/SHA256SUMS"
            orig_pub_res = pub_res_path.read_bytes()
            orig_pub_ledger = pub_ledger.read_text(encoding="utf-8")
            pub_bad = json.loads(orig_pub_res.decode("utf-8"))
            pub_bad["targetOutcome"]["denialEstablished"] = False
            pub_bad_bytes = (json.dumps(pub_bad, indent=2) + "\n").encode("utf-8")
            pub_res_path.write_bytes(pub_bad_bytes)
            pub_bad_sha = hashlib.sha256(pub_bad_bytes).hexdigest()
            pub_ledger.write_text(
                "\n".join(
                    f"{pub_bad_sha}  result.json" if ln.endswith("  result.json") else ln
                    for ln in orig_pub_ledger.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "denial-target-outcome-failed:s428-rancher-denial-public-20261207t143656z"):
                audit.verify_428_signatures_and_ledgers(copied)
            pub_res_path.write_bytes(orig_pub_res)
            pub_ledger.write_text(orig_pub_ledger, encoding="utf-8")

            # 13. Failed Dec 7 admin access HTTP outcome fails closed
            adm_res_path = copied / "s428-rancher-admin-20261207t175214z/result.json"
            orig_adm_res = adm_res_path.read_bytes()
            adm_bad = json.loads(orig_adm_res.decode("utf-8"))
            adm_bad["outcomes"][0]["httpStatus"] = 403
            adm_bad_bytes = (json.dumps(adm_bad, indent=2) + "\n").encode("utf-8")
            adm_res_path.write_bytes(adm_bad_bytes)
            adm_bad_sha = hashlib.sha256(adm_bad_bytes).hexdigest()
            adm_ledger.write_text(
                "\n".join(
                    f"{adm_bad_sha}  result.json" if ln.endswith("  result.json") else ln
                    for ln in orig_adm_ledger.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "admin-outcome-http-failed:s428-rancher-admin-20261207t175214z"):
                audit.verify_428_signatures_and_ledgers(copied)
            adm_res_path.write_bytes(orig_adm_res)
            adm_ledger.write_text(orig_adm_ledger, encoding="utf-8")

            # 14. Dec 7 access receipt outside signed window, wrong vantage, acceptanceGranted=True, or mismatched procedureSha256 fails closed
            for mut_fn, err in (
                (lambda d: d.__setitem__("lastProbeUtc", "2026-12-07T23:59:59+00:00"), "access-receipt-outside-signed-window:s428-rancher-denial-public-20261207t143656z:lastProbeUtc"),
                (lambda d: d.__setitem__("acceptanceGranted", True), "access-receipt-identity-or-acceptance-mismatch:s428-rancher-denial-public-20261207t143656z"),
                (lambda d: d["bindings"].__setitem__("procedureSha256", "0" * 64), "access-receipt-approval-binding-mismatch:s428-rancher-denial-public-20261207t143656z"),
            ):
                mut = json.loads(orig_pub_res.decode("utf-8"))
                mut_fn(mut)
                mut_bytes = (json.dumps(mut, indent=2) + "\n").encode("utf-8")
                pub_res_path.write_bytes(mut_bytes)
                mut_sha = hashlib.sha256(mut_bytes).hexdigest()
                pub_ledger.write_text(
                    "\n".join(
                        f"{mut_sha}  result.json" if ln.endswith("  result.json") else ln
                        for ln in orig_pub_ledger.splitlines()
                    ) + "\n",
                    encoding="utf-8",
                )
                with self.assertRaisesRegex(BindingError, err):
                    audit.verify_428_signatures_and_ledgers(copied)
                pub_res_path.write_bytes(orig_pub_res)
                pub_ledger.write_text(orig_pub_ledger, encoding="utf-8")

            # 15. Tampered credited offline JSON files (anonymous, management inventory, sqlite lab, image reconciliation) fail closed
            anon_res = copied / "s428-rancher-anonymous-20261207t014019z/result.json"
            orig_anon_res = anon_res.read_bytes()
            anon_bad = json.loads(orig_anon_res.decode("utf-8"))
            anon_bad["outcomes"][0]["httpStatus"] = 200
            anon_bad_bytes = (json.dumps(anon_bad, indent=2) + "\n").encode("utf-8")
            anon_res.write_bytes(anon_bad_bytes)
            anon_bad_sha = hashlib.sha256(anon_bad_bytes).hexdigest()
            anon_sums.write_text(
                "\n".join(
                    f"{anon_bad_sha}  result.json" if ln.endswith("  result.json") else ln
                    for ln in orig_anon_sums.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "credited-anonymous-denial-failed"):
                audit.verify_428_signatures_and_ledgers(copied)
            anon_res.write_bytes(orig_anon_res)
            anon_sums.write_text(orig_anon_sums, encoding="utf-8")

            mgmt_res = copied / "s428-management-inventory-20261206t234610z/result.json"
            mgmt_sums = copied / "s428-management-inventory-20261206t234610z/SHA256SUMS"
            orig_mgmt_res = mgmt_res.read_bytes()
            orig_mgmt_sums = mgmt_sums.read_text(encoding="utf-8")
            mgmt_bad = json.loads(orig_mgmt_res.decode("utf-8"))
            mgmt_bad["reconcilers"]["plans"] = 1
            mgmt_bad_bytes = (json.dumps(mgmt_bad, indent=2) + "\n").encode("utf-8")
            mgmt_res.write_bytes(mgmt_bad_bytes)
            mgmt_bad_sha = hashlib.sha256(mgmt_bad_bytes).hexdigest()
            mgmt_sums.write_text(
                "\n".join(
                    f"{mgmt_bad_sha}  result.json" if ln.endswith("  result.json") else ln
                    for ln in orig_mgmt_sums.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "credited-management-inventory-failed"):
                audit.verify_428_signatures_and_ledgers(copied)
            mgmt_res.write_bytes(orig_mgmt_res)
            mgmt_sums.write_text(orig_mgmt_sums, encoding="utf-8")

            lab_res = copied / "s428-native-sqlite-lab-20261206/result.json"
            lab_sums = copied / "s428-native-sqlite-lab-20261206/SHA256SUMS"
            orig_lab_res = lab_res.read_bytes()
            orig_lab_sums = lab_sums.read_text(encoding="utf-8")
            lab_sums.unlink()
            with self.assertRaisesRegex(BindingError, "missing-credited-folder-ledger:s428-native-sqlite-lab-20261206"):
                audit.verify_428_signatures_and_ledgers(copied)
            lab_sums.write_text(orig_lab_sums, encoding="utf-8")

            lab_bad = json.loads(orig_lab_res.decode("utf-8"))
            lab_bad["postCutSyntheticRevocationHttp"] = 200
            lab_bad_bytes = (json.dumps(lab_bad, indent=2) + "\n").encode("utf-8")
            lab_res.write_bytes(lab_bad_bytes)
            lab_sums.write_text(f"{hashlib.sha256(lab_bad_bytes).hexdigest()}  result.json\n", encoding="utf-8")
            with self.assertRaisesRegex(BindingError, "credited-sqlite-lab-failed"):
                audit.verify_428_signatures_and_ledgers(copied)
            lab_res.write_bytes(orig_lab_res)
            lab_sums.write_text(orig_lab_sums, encoding="utf-8")

            # Deleting management-identity SHA256SUMS or tampering its result fails closed
            id_res = copied / "s428-management-identity-20261206t230524z/result.json"
            id_sums = copied / "s428-management-identity-20261206t230524z/SHA256SUMS"
            orig_id_res = id_res.read_bytes()
            orig_id_sums = id_sums.read_text(encoding="utf-8")
            id_sums.unlink()
            with self.assertRaisesRegex(
                BindingError, "missing-credited-folder-ledger:s428-management-identity-20261206t230524z"
            ):
                audit.verify_428_signatures_and_ledgers(copied)
            id_sums.write_text(orig_id_sums, encoding="utf-8")
            id_bad = json.loads(orig_id_res.decode("utf-8"))
            id_bad["distinctFromWorkloadCluster"] = False
            id_bad_bytes = (json.dumps(id_bad, indent=2) + "\n").encode("utf-8")
            id_res.write_bytes(id_bad_bytes)
            id_sums.write_text(f"{hashlib.sha256(id_bad_bytes).hexdigest()}  result.json\n", encoding="utf-8")
            with self.assertRaisesRegex(BindingError, "credited-management-identity-failed"):
                audit.verify_428_signatures_and_ledgers(copied)
            id_res.write_bytes(orig_id_res)
            id_sums.write_text(orig_id_sums, encoding="utf-8")

            # Tampering an immutable pinned checkout file or untracked reconciled drift fails closed
            fake_repo = Path(td_str) / "repo"
            shutil.copytree(audit.REPO_ROOT / "eng/cluster-management", fake_repo / "eng/cluster-management")
            pinned_file = fake_repo / "eng/cluster-management/stage_p1_kubelet.py"
            orig_pinned = pinned_file.read_bytes()
            pinned_file.write_bytes(orig_pinned + b"\n# tampered\n")
            with self.assertRaisesRegex(
                BindingError, "pinned-checkout-input-digest-mismatch:s428-stage-p1-kubelet-20261206:stage_p1_kubelet_py"
            ):
                audit.verify_428_signatures_and_ledgers(copied, repo_root=fake_repo)
            pinned_file.write_bytes(orig_pinned)

            reconciled_file = fake_repo / "eng/cluster-management/authority_lineage.py"
            orig_reconciled = reconciled_file.read_bytes()
            reconciled_file.write_bytes(orig_reconciled + b"\n# unreconciled\n")
            with self.assertRaisesRegex(
                BindingError, "reconciled-checkout-input-untracked:s428-stage-p8-backup-restore-20261206:authority_lineage_py"
            ):
                audit.verify_428_signatures_and_ledgers(copied, repo_root=fake_repo)
            reconciled_file.write_bytes(orig_reconciled)

            # Tampering Dec 7 approval-pinned checkout file, Placement doc, Calico script, or P2 launch-result fails closed
            for rel_path, expected_err in (
                (
                    "eng/cluster-management/rancher_network_denial_capture.py",
                    "pinned-checkout-input-digest-mismatch:s428-rancher-denial-public-20261207t143656z:entrypointSha256",
                ),
                (
                    "eng/cluster-management/rancher_admin_access_capture.py",
                    "pinned-checkout-input-digest-mismatch:s428-rancher-admin-20261207t175214z:entrypointSha256",
                ),
                (
                    "eng/cluster-management/RANCHER-CALICO-BASELINE-DECISION.md",
                    "pinned-checkout-input-digest-mismatch:s428-placement-policy-20261206:calico_baseline_decision_md",
                ),
                (
                    "eng/cluster-management/whisker_dns_timeout.py",
                    "pinned-checkout-input-digest-mismatch:s428-calico-baseline-20261206:whisker_dns_timeout_py",
                ),
            ):
                p = fake_repo / rel_path
                orig_p = p.read_bytes()
                p.write_bytes(orig_p + b"\n# drift\n")
                with self.assertRaisesRegex(BindingError, expected_err):
                    audit.verify_428_signatures_and_ledgers(copied, repo_root=fake_repo)
                p.write_bytes(orig_p)

            p2_launch = copied / "s428-stage-p2-vm-20261206/launch-result.json"
            orig_p2_launch = p2_launch.read_bytes()
            p2_launch.write_bytes(orig_p2_launch + b"\n")
            with self.assertRaisesRegex(BindingError, "p2-launch-result-digest-mismatch"):
                audit.verify_428_signatures_and_ledgers(copied)
            p2_launch.write_bytes(orig_p2_launch)

            cal_ev = copied / "s428-native-20261205t072931z/summary.md"
            orig_cal_ev = cal_ev.read_bytes()
            cal_ev.write_bytes(orig_cal_ev + b"\n")
            with self.assertRaisesRegex(BindingError, "calico-evidence-digest-mismatch:4_28_native_summary_md"):
                audit.verify_428_signatures_and_ledgers(copied)
            cal_ev.write_bytes(orig_cal_ev)

            # Tampering Stage P8 outcome fields + unsigned SHA256SUMS while keeping status=="passed" fails closed
            p8_res = copied / "s428-stage-p8-backup-restore-20261206/result.json"
            p8_sums = copied / "s428-stage-p8-backup-restore-20261206/SHA256SUMS"
            orig_p8_res = p8_res.read_bytes()
            orig_p8_sums = p8_sums.read_text(encoding="utf-8")
            p8_bad = json.loads(orig_p8_res.decode("utf-8"))
            p8_bad["rancherAppEncryptedBackup"]["s3ImmutableReadback"]["lockMode"] = "GOVERNANCE"
            p8_bad_bytes = (json.dumps(p8_bad, indent=2) + "\n").encode("utf-8")
            p8_res.write_bytes(p8_bad_bytes)
            p8_sums.write_text(
                "\n".join(
                    f"{hashlib.sha256(p8_bad_bytes).hexdigest()}  result.json"
                    if ln.endswith("  result.json")
                    else ln
                    for ln in orig_p8_sums.splitlines()
                )
                + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "p8-outcome-failed"):
                audit.verify_428_signatures_and_ledgers(copied)
            p8_res.write_bytes(orig_p8_res)
            p8_sums.write_text(orig_p8_sums, encoding="utf-8")

            # Tampering Stage P1 / P2 / P4 / P7A / P7B / P5 / P6 structured outcomes directly fails _verify_stage_outcomes
            signed_map = {
                folder: json.loads((copied / folder / fname).read_text(encoding="utf-8"))
                for folder, (fname, _) in audit.EXPECTED_428_SIGNATURES.items()
            }

            p1_res = copied / "s428-stage-p1-kubelet-20261206/result.json"
            orig_p1 = p1_res.read_bytes()
            p1_bad = json.loads(orig_p1.decode("utf-8"))
            p1_bad["postcheck"]["nodeReady"] = False
            p1_res.write_bytes((json.dumps(p1_bad, indent=2) + "\n").encode("utf-8"))
            with self.assertRaisesRegex(BindingError, "p1-outcome-failed"):
                audit._verify_stage_outcomes(copied, signed_map)
            p1_bad_uid = json.loads(orig_p1.decode("utf-8"))
            p1_bad_uid["kubeSystemUid"] = "00000000-0000-0000-0000-000000000000"
            p1_res.write_bytes((json.dumps(p1_bad_uid, indent=2) + "\n").encode("utf-8"))
            with self.assertRaisesRegex(BindingError, "workload-uid-mismatch:s428-stage-p1-kubelet-20261206"):
                audit._verify_structured_workload_uids(copied)
            p1_res.write_bytes(orig_p1)

            p2_res = copied / "s428-stage-p2-vm-20261206/result.json"
            orig_p2 = p2_res.read_bytes()
            p2_bad = json.loads(orig_p2.decode("utf-8"))
            p2_bad["connectivityAndDenial"]["internetEgressDenied"] = "failed"
            p2_res.write_bytes((json.dumps(p2_bad, indent=2) + "\n").encode("utf-8"))
            with self.assertRaisesRegex(BindingError, "p2-outcome-failed"):
                audit._verify_stage_outcomes(copied, signed_map)
            p2_bad_uid = json.loads(orig_p2.decode("utf-8"))
            p2_bad_uid["kubeSystemUid"] = "00000000-0000-0000-0000-000000000000"
            p2_res.write_bytes((json.dumps(p2_bad_uid, indent=2) + "\n").encode("utf-8"))
            with self.assertRaisesRegex(BindingError, "workload-uid-mismatch:s428-stage-p2-vm-20261206"):
                audit._verify_structured_workload_uids(copied)
            p2_res.write_bytes(orig_p2)

            p4_res = copied / "s428-stage-p4-install-20261206/result.json"
            orig_p4 = p4_res.read_bytes()
            p4_bad_out = json.loads(orig_p4.decode("utf-8"))
            p4_bad_out["httpsPingWithPrivateCa"] = "error"
            p4_res.write_bytes((json.dumps(p4_bad_out, indent=2) + "\n").encode("utf-8"))
            with self.assertRaisesRegex(BindingError, "p4-outcome-failed"):
                audit._verify_stage_outcomes(copied, signed_map)
            p4_res.write_bytes(orig_p4)

            p7a_res = copied / "s428-stage-p7a-native-cert-20261206/result.json"
            orig_p7a = p7a_res.read_bytes()
            p7a_bad = json.loads(orig_p7a.decode("utf-8"))
            p7a_bad["certificate"]["organizationFieldAbsent"] = False
            p7a_res.write_bytes((json.dumps(p7a_bad, indent=2) + "\n").encode("utf-8"))
            with self.assertRaisesRegex(BindingError, "p7a-outcome-failed"):
                audit._verify_stage_outcomes(copied, signed_map)
            p7a_res.write_bytes(orig_p7a)

            p7b_res = copied / "s428-stage-p7b-legacy-cleanup-20261206/result.json"
            orig_p7b = p7b_res.read_bytes()
            p7b_bad = json.loads(orig_p7b.decode("utf-8"))
            p7b_bad["danglingGrantReferencesRemaining"] = 1
            p7b_res.write_bytes((json.dumps(p7b_bad, indent=2) + "\n").encode("utf-8"))
            with self.assertRaisesRegex(BindingError, "p7b-outcome-failed"):
                audit._verify_stage_outcomes(copied, signed_map)
            p7b_res.write_bytes(orig_p7b)

            p5_res = copied / "s428-stage-p5-auth-20261206/result.json"
            orig_p5 = p5_res.read_bytes()
            p5_bad = json.loads(orig_p5.decode("utf-8"))
            p5_bad["localSignInAndRevocation"]["soleAdminInvariant"]["deputyPresent"] = True
            p5_res.write_bytes((json.dumps(p5_bad, indent=2) + "\n").encode("utf-8"))
            with self.assertRaisesRegex(BindingError, "p5-outcome-failed"):
                audit._verify_stage_outcomes(copied, signed_map)
            p5_res.write_bytes(orig_p5)

            p6_res = copied / "s428-stage-p6-import-20261206/result.json"
            orig_p6 = p6_res.read_bytes()
            for mutate in (
                lambda d: d["rancherImport"].__setitem__("continuousDeliveryEnabled", True),
                lambda d: d["rancherImport"]["clusterRoleTemplateBindings"][0].__setitem__("userId", "u-other"),
                lambda d: d["agentVerification"].__setitem__("imageID", "docker.io/rancher/rancher-agent@sha256:" + "0" * 64),
            ):
                p6_bad = json.loads(orig_p6.decode("utf-8"))
                mutate(p6_bad)
                p6_res.write_bytes((json.dumps(p6_bad, indent=2) + "\n").encode("utf-8"))
                with self.assertRaisesRegex(BindingError, "p6-outcome-failed"):
                    audit._verify_stage_outcomes(copied, signed_map)
            p6_res.write_bytes(orig_p6)

            # Tampering stage ID on P8 receipt fails unexpected-stage-result even when decisionId/status/window pass
            p8_stage_bad = json.loads(orig_p8_res.decode("utf-8"))
            p8_stage_bad["stage"] = "P9"
            p8_stage_bytes = (json.dumps(p8_stage_bad, indent=2) + "\n").encode("utf-8")
            p8_res.write_bytes(p8_stage_bytes)
            p8_stage_sha = hashlib.sha256(p8_stage_bytes).hexdigest()
            p8_sums.write_text(
                "\n".join(
                    f"{p8_stage_sha}  result.json" if ln.endswith("  result.json") else ln
                    for ln in orig_p8_sums.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "unexpected-stage-result:s428-stage-p8-backup-restore-20261206"):
                audit.verify_428_signatures_and_ledgers(copied)
            p8_res.write_bytes(orig_p8_res)
            p8_sums.write_text(orig_p8_sums, encoding="utf-8")

            # Dropping the Dec 7 network-denial procedure reconciliation row fails closed
            rev_md = copied / "closeout-evidence-review.md"
            orig_rev_md = rev_md.read_text(encoding="utf-8")
            rev_md.write_text(
                "\n".join(
                    ln for ln in orig_rev_md.splitlines()
                    if "7f2a29c21a7426e233b7d3e66db084fc2f59d32305528b8542bd5e105e468b98" not in ln
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                BindingError,
                "reconciled-checkout-input-untracked:s428-rancher-denial-public-20261207t143656z:procedureSha256",
            ):
                audit.verify_428_signatures_and_ledgers(copied)
            rev_md.write_text(orig_rev_md, encoding="utf-8")

            img_rec = copied / "management-image-archive-reconciliation.json"
            orig_img_rec = img_rec.read_bytes()
            img_bad = json.loads(orig_img_rec.decode("utf-8"))
            img_bad["managementArchiveManifestMatches"] = 8
            img_rec.write_bytes((json.dumps(img_bad, indent=2) + "\n").encode("utf-8"))
            with self.assertRaisesRegex(BindingError, "credited-image-reconciliation-failed"):
                audit.verify_428_signatures_and_ledgers(copied)
            img_rec.write_bytes(orig_img_rec)

            # Tampered native closeout preservation / read-only posture fails closed
            nc_path = copied / "s428-native-closeout-20261206t212549z/result.json"
            nc_sums = copied / "s428-native-closeout-20261206t212549z/SHA256SUMS"
            orig_nc_bytes = nc_path.read_bytes()
            orig_nc_sums = nc_sums.read_text(encoding="utf-8")
            for mut_fn, err in (
                (lambda d: d["requests"].__setitem__("mutations", 1), "credited-native-closeout-failed"),
                (lambda d: d["storage"].__setitem__("boundClaims", 27), "credited-native-closeout-failed"),
                (lambda d: d["nativeAccess"].__setitem__("anonymousHttp", 200), "credited-native-closeout-failed"),
                (lambda d: d["p6Additions"].__setitem__("changedPreExistingPodTemplatesAnnotationOnly", False), "credited-native-closeout-failed"),
                (lambda d: d["namespaceAndWorkloadDiff"]["namespaces"].__setitem__("removed", 1), "credited-native-closeout-diff-failed:namespaces"),
                (lambda d: d["namespaceAndWorkloadDiff"]["apiServices"].__setitem__("added", 7), "credited-native-closeout-diff-failed:apiServices"),
            ):
                nc_mut = json.loads(orig_nc_bytes.decode("utf-8"))
                mut_fn(nc_mut)
                nc_mut_bytes = (json.dumps(nc_mut, indent=2) + "\n").encode("utf-8")
                nc_path.write_bytes(nc_mut_bytes)
                nc_mut_sha = hashlib.sha256(nc_mut_bytes).hexdigest()
                nc_sums.write_text(
                    "\n".join(
                        f"{nc_mut_sha}  result.json" if ln.endswith("  result.json") else ln
                        for ln in orig_nc_sums.splitlines()
                    ) + "\n",
                    encoding="utf-8",
                )
                with self.assertRaisesRegex(BindingError, err):
                    audit.verify_428_signatures_and_ledgers(copied)
            nc_path.write_bytes(orig_nc_bytes)
            nc_sums.write_text(orig_nc_sums, encoding="utf-8")

            # Tampered immutable capture-bound checkout file fails closed
            fake_repo = Path(td_str) / "fake-repo"
            shutil.copytree(audit.HERE, fake_repo / "eng/cluster-management")
            cap_py = fake_repo / "eng/cluster-management/rancher_management_capture.py"
            cap_py.write_bytes(cap_py.read_bytes() + b"\n# drift\n")
            with self.assertRaisesRegex(
                BindingError,
                "pinned-checkout-input-digest-mismatch:s428-management-inventory-20261206t234610z:entrypointSha256",
            ):
                audit.verify_428_signatures_and_ledgers(copied, repo_root=fake_repo)

            # Untracked evolved capture procedure in closeout-evidence-review.md fails closed
            rev_md.write_text(
                "\n".join(
                    ln for ln in orig_rev_md.splitlines()
                    if "3a5fd22ba0928973bbc1590b0228728d0cd7f717579be9e0553994ff5e04f5b0" not in ln
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                BindingError,
                "reconciled-checkout-input-untracked:s428-native-closeout-20261206t212549z:procedureSha256",
            ):
                audit.verify_428_signatures_and_ledgers(copied)
            rev_md.write_text(orig_rev_md, encoding="utf-8")

    def test_rejects_p1_headroom_below_signed_min_non_finite_json_p3_ledger_replay_and_header_drift(self) -> None:
        with tempfile.TemporaryDirectory() as td_str:
            td = Path(td_str)
            copied = td / "4-28"
            shutil.copytree(audit.EVIDENCE_428, copied)

            # 1. Stage P1 preflight headroom in [15.0, 25.0) fails against signed minPreflightHeadroomPct (25.0)
            p1_res_path = copied / "s428-stage-p1-kubelet-20261206/result.json"
            orig_p1 = p1_res_path.read_text(encoding="utf-8")
            p1_doc = json.loads(orig_p1)
            p1_doc["preflightHeadroomPct"]["nodefsAvailable"] = 20.0
            p1_res_path.write_text(json.dumps(p1_doc, indent=2) + "\n", encoding="utf-8")
            p1_dec = json.loads(
                (copied / "s428-stage-p1-kubelet-20261206/decision.json").read_text(encoding="utf-8")
            )
            with self.assertRaisesRegex(BindingError, "p1-outcome-failed"):
                audit._verify_stage_outcomes(copied, {"s428-stage-p1-kubelet-20261206": p1_dec})

            # 2. Non-finite JSON constant Infinity is refused by _load_json
            p1_res_path.write_text(orig_p1.replace("85.38", "Infinity"), encoding="utf-8")
            with self.assertRaisesRegex(BindingError, "non-finite-json-constant:Infinity"):
                audit._load_json(p1_res_path)
            p1_res_path.write_text(orig_p1, encoding="utf-8")

            # 3. Tampered offline-artifact-replay.json fails closed in _verify_credited_offline_evidence
            replay_path = copied / "offline-artifact-replay.json"
            orig_replay = replay_path.read_text(encoding="utf-8")
            bad_replay = json.loads(orig_replay)
            bad_replay["p3ScanPairsMatchedSignedLedger"] = 13
            replay_path.write_text(json.dumps(bad_replay, indent=2) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(BindingError, "credited-offline-artifact-replay-failed"):
                audit._verify_credited_offline_evidence(copied)
            replay_path.write_text(orig_replay, encoding="utf-8")

            # 4. Tampered Stage P3 artifact-ledger.json fails closed in _verify_credited_offline_evidence
            p3_ledger_path = copied / "s428-stage-p3-artifacts-20261206/artifact-ledger.json"
            orig_p3_ledger = p3_ledger_path.read_text(encoding="utf-8")
            bad_p3_ledger = json.loads(orig_p3_ledger)
            bad_p3_ledger["images"].pop()
            p3_ledger_path.write_text(json.dumps(bad_p3_ledger, indent=2) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(BindingError, "credited-p3-artifact-ledger-failed"):
                audit._verify_credited_offline_evidence(copied)
            p3_ledger_path.write_text(orig_p3_ledger, encoding="utf-8")

            # 5. Tampered liveOperationsAuthorized header on offline P3 decision fails closed before signature step
            p3_dec_path = copied / "s428-stage-p3-artifacts-20261206/decision.json"
            orig_p3_dec = p3_dec_path.read_text(encoding="utf-8")
            bad_p3_dec = json.loads(orig_p3_dec)
            bad_p3_dec["liveOperationsAuthorized"] = True
            p3_dec_path.write_text(json.dumps(bad_p3_dec, indent=2) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(
                BindingError, "signed-decision-header-mismatch:s428-stage-p3-artifacts-20261206"
            ):
                audit.verify_428_signatures_and_ledgers(copied)
            p3_dec_path.write_text(orig_p3_dec, encoding="utf-8")

            # 6. Tampered Dec 7 approval operator or vantage fails closed before signature step
            pub_app_path = copied / "s428-rancher-denial-public-20261207t143656z/approval.json"
            orig_pub_app = pub_app_path.read_text(encoding="utf-8")
            for field, bad_val in (("operator", "other@example.com"), ("vantage", "private-non-allowlisted")):
                bad_app = json.loads(orig_pub_app)
                bad_app[field] = bad_val
                pub_app_path.write_text(json.dumps(bad_app, indent=2) + "\n", encoding="utf-8")
                with self.assertRaisesRegex(
                    BindingError, "signed-approval-header-mismatch:s428-rancher-denial-public-20261207t143656z"
                ):
                    audit.verify_428_signatures_and_ledgers(copied)
            pub_app_path.write_text(orig_pub_app, encoding="utf-8")

            # 7. Nested SHA256SUMS ledger with a tampered file is caught by recursive discovery
            nested_dir = copied / "s428-stage-p1-kubelet-20261206/nested-check"
            nested_dir.mkdir()
            (nested_dir / "payload.txt").write_text("tampered\n", encoding="utf-8")
            (nested_dir / "SHA256SUMS").write_text(f"{'0' * 64}  payload.txt\n", encoding="utf-8")
            with self.assertRaisesRegex(BindingError, "checksum-mismatch:nested-check/payload.txt"):
                audit.verify_428_signatures_and_ledgers(copied)
            shutil.rmtree(nested_dir)

            # 8. Predecessor retirement result containing non-finite JSON constant fails closed
            retire_copy = Path(td_str) / "retire-copy"
            shutil.copytree(audit.RETIRE_DIR, retire_copy)
            retire_res = retire_copy / "result.json"
            retire_text = retire_res.read_text(encoding="utf-8")
            retire_bad = retire_text[:-2] + ',\n  "badFloat": NaN\n}\n'
            retire_res.write_text(retire_bad, encoding="utf-8")
            retire_sha = hashlib.sha256(retire_res.read_bytes()).hexdigest()
            retire_sums = retire_copy / "SHA256SUMS"
            retire_sums.write_text(
                "\n".join(
                    f"{retire_sha}  result.json" if ln.endswith("  result.json") else ln
                    for ln in retire_sums.read_text(encoding="utf-8").splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with mock.patch.object(audit, "verify_detached_signature", return_value=audit.DEFAULT_PINNED_FP):
                with self.assertRaisesRegex(BindingError, "non-finite-json-constant:NaN"):
                    audit.verify_predecessors(retire_dir=retire_copy)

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

            # Symlink target pointing outside ledger directory fails closed
            outside = td / "outside.json"
            outside.write_bytes(b'{"ok":true}\n')
            sub = td / "folder"
            sub.mkdir()
            sym_target = sub / "data.json"
            sym_target.symlink_to(outside)
            sub_ledger = sub / "SHA256SUMS"
            sub_ledger.write_text(f"{digest}  data.json\n", encoding="utf-8")
            with self.assertRaisesRegex(BindingError, "symlink-in-checksummed-file"):
                audit.verify_checksum_ledger(sub_ledger)

            # Symlink intermediate directory fails closed
            sym_target.unlink()
            sym_dir = sub / "nested"
            sym_dir.symlink_to(td)
            sub_ledger.write_text(f"{digest}  nested/outside.json\n", encoding="utf-8")
            with self.assertRaisesRegex(BindingError, "symlink-in-checksummed-file"):
                audit.verify_checksum_ledger(sub_ledger)

            # Symlinked SHA256SUMS ledger fails closed
            sym_ledger = sub / "SHA256SUMS.sym"
            sym_ledger.symlink_to(sub_ledger)
            with self.assertRaisesRegex(BindingError, "symlink-in-checksum-ledger"):
                audit.verify_checksum_ledger(sym_ledger)

            # Symlinked ledger parent directory fails closed
            sym_parent = td / "sym-parent"
            sym_parent.symlink_to(sub)
            with self.assertRaisesRegex(BindingError, "symlink-in-checksum-ledger-dir"):
                audit.verify_checksum_ledger(sym_parent / "SHA256SUMS")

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

    def test_refuses_tampered_closeout_disposition_or_missing_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as td_str:
            copied = Path(td_str) / "4-28"
            shutil.copytree(audit.EVIDENCE_428, copied)

            disp_dir = copied / audit.CLOSEOUT_DISPOSITION_FOLDER
            disp_sums = disp_dir / "SHA256SUMS"
            orig_sums = disp_sums.read_text(encoding="utf-8")

            # Missing SHA256SUMS on closeout disposition folder fails closed
            disp_sums.unlink()
            with self.assertRaisesRegex(
                BindingError, f"missing-signed-folder-ledger:{audit.CLOSEOUT_DISPOSITION_FOLDER}"
            ):
                audit.verify_428_signatures_and_ledgers(copied)
            disp_sums.write_text(orig_sums, encoding="utf-8")

            # Tampered disposition outcome fails closed even if detached signature check is bypassed
            disp_json = disp_dir / "decision.json"
            orig_bytes = disp_json.read_bytes()
            tampered = json.loads(orig_bytes.decode("utf-8"))
            tampered["p2LaunchDiscrepancy"]["disposition"] = "require-remediation-before-closeout"
            tampered["p2LaunchDiscrepancy"]["successorProofRequired"] = ["recheck-p2"]
            tampered_bytes = (json.dumps(tampered, indent=2) + "\n").encode("utf-8")
            disp_json.write_bytes(tampered_bytes)
            tampered_sha = hashlib.sha256(tampered_bytes).hexdigest()
            disp_sums.write_text(
                "\n".join(
                    f"{tampered_sha}  decision.json" if ln.endswith("  decision.json") else ln
                    for ln in orig_sums.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with (
                mock.patch.object(audit, "verify_detached_signature", return_value=audit.DEFAULT_PINNED_FP),
                mock.patch(
                    "rancher_closeout_disposition.verify_detached_signature",
                    return_value=audit.DEFAULT_PINNED_FP,
                ),
            ):
                with self.assertRaisesRegex(BindingError, "closeout-disposition-outcome-mismatch"):
                    audit.verify_428_signatures_and_ledgers(copied)

    def test_refuses_tampered_preservation_closeout_result(self) -> None:
        with tempfile.TemporaryDirectory() as td_str:
            copied = Path(td_str) / "4-28"
            shutil.copytree(audit.EVIDENCE_428, copied)
            pdir = copied / audit.PRESERVATION_CLOSEOUT_FOLDER
            res_path = pdir / "result.json"
            sums_path = pdir / "SHA256SUMS"
            orig_res = res_path.read_bytes()
            orig_sums = sums_path.read_text(encoding="utf-8")

            tampered = json.loads(orig_res.decode("utf-8"))
            tampered["runtimeImagesAndOs"]["managementContainerd"]["unaccountedRancherImages"] = ["rancher/rogue:1"]
            tampered_bytes = (json.dumps(tampered, indent=2) + "\n").encode("utf-8")
            res_path.write_bytes(tampered_bytes)
            tampered_sha = hashlib.sha256(tampered_bytes).hexdigest()
            sums_path.write_text(
                "\n".join(
                    f"{tampered_sha}  result.json" if ln.endswith("  result.json") else ln
                    for ln in orig_sums.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "preservation-runtime-images-or-os-failed"):
                audit.verify_428_signatures_and_ledgers(copied)

    def test_refuses_tampered_auth_outage_closeout_result(self) -> None:
        with tempfile.TemporaryDirectory() as td_str:
            copied = Path(td_str) / "4-28"
            shutil.copytree(audit.EVIDENCE_428, copied)
            adir = copied / audit.AUTH_OUTAGE_CLOSEOUT_FOLDER
            res_path = adir / "result.json"
            sums_path = adir / "SHA256SUMS"
            orig_res = res_path.read_bytes()
            orig_sums = sums_path.read_text(encoding="utf-8")

            tampered = json.loads(orig_res.decode("utf-8"))
            tampered["ac13OutageDrill"]["keycloakUnreachableFromRancherPod"] = False
            tampered_bytes = (json.dumps(tampered, indent=2) + "\n").encode("utf-8")
            res_path.write_bytes(tampered_bytes)
            tampered_sha = hashlib.sha256(tampered_bytes).hexdigest()
            sums_path.write_text(
                "\n".join(
                    f"{tampered_sha}  result.json" if ln.endswith("  result.json") else ln
                    for ln in orig_sums.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BindingError, "auth-outage-ac13-outcome-failed"):
                audit.verify_428_signatures_and_ledgers(copied)

    def test_refuses_tampered_running_restore_qualification(self) -> None:
        with tempfile.TemporaryDirectory() as td_str:
            copied = Path(td_str) / "4-28"
            shutil.copytree(audit.EVIDENCE_428, copied)
            rdir = copied / audit.RUNNING_RESTORE_FOLDER
            qpath = rdir / "restore-qualification.json"
            sums_path = rdir / "SHA256SUMS"
            orig_q = qpath.read_bytes()
            orig_sums = sums_path.read_text(encoding="utf-8")

            tampered = json.loads(orig_q.decode("utf-8"))
            tampered["phase5NativeContinuityAndFinalFence"]["reconnected"] = True
            tampered_bytes = (json.dumps(tampered, indent=2) + "\n").encode("utf-8")
            qpath.write_bytes(tampered_bytes)
            tampered_sha = hashlib.sha256(tampered_bytes).hexdigest()
            sums_path.write_text(
                "\n".join(
                    f"{tampered_sha}  restore-qualification.json" if ln.endswith("  restore-qualification.json") else ln
                    for ln in orig_sums.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with mock.patch.object(audit, "verify_detached_signature", return_value=audit.DEFAULT_PINNED_FP):
                with self.assertRaisesRegex(BindingError, "restored-target-must-stay-disconnected"):
                    audit.verify_428_signatures_and_ledgers(copied)

    def test_refuses_tampered_story_428_final_closeout_decision(self) -> None:
        with tempfile.TemporaryDirectory() as td_str:
            copied = Path(td_str) / "4-28"
            shutil.copytree(audit.EVIDENCE_428, copied)
            cdir = copied / audit.STORY_428_CLOSEOUT_FOLDER
            dpath = cdir / "decision.json"
            sums_path = cdir / "SHA256SUMS"
            orig_d = dpath.read_bytes()
            orig_sums = sums_path.read_text(encoding="utf-8")

            # Tampering downstream gate fails closed at header check
            tampered_gate = json.loads(orig_d.decode("utf-8"))
            tampered_gate["releases"]["staging414"] = True
            dpath.write_bytes((json.dumps(tampered_gate, indent=2) + "\n").encode("utf-8"))
            with self.assertRaisesRegex(
                BindingError, f"signed-decision-header-mismatch:{audit.STORY_428_CLOSEOUT_FOLDER}"
            ):
                audit.verify_428_signatures_and_ledgers(copied)

            # Tampering bound evidence digest fails closed even if detached signature check is bypassed
            tampered_ev = json.loads(orig_d.decode("utf-8"))
            tampered_ev["signedEvidenceSha256"][audit.RUNNING_RESTORE_FOLDER]["payloadSha256"] = "0" * 64
            tampered_ev_bytes = (json.dumps(tampered_ev, indent=2) + "\n").encode("utf-8")
            dpath.write_bytes(tampered_ev_bytes)
            tampered_sha = hashlib.sha256(tampered_ev_bytes).hexdigest()
            sums_path.write_text(
                "\n".join(
                    f"{tampered_sha}  decision.json" if ln.endswith("  decision.json") else ln
                    for ln in orig_sums.splitlines()
                ) + "\n",
                encoding="utf-8",
            )
            with (
                mock.patch.object(audit, "verify_detached_signature", return_value=audit.DEFAULT_PINNED_FP),
                mock.patch(
                    "rancher_story_428_closeout.verify_detached_signature",
                    return_value=audit.DEFAULT_PINNED_FP,
                ),
            ):
                with self.assertRaisesRegex(BindingError, "prior-signed-evidence-digest-mismatch"):
                    audit.verify_428_signatures_and_ledgers(copied)

    def test_cli_outputs_valid_json_and_summary(self) -> None:
        json_buf = io.StringIO()
        with contextlib.redirect_stdout(json_buf):
            rc = audit.main(["--json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(json_buf.getvalue())
        self.assertEqual(parsed["story"], "4.28")
        self.assertEqual(parsed["status"], "story-4-28-accepted-downstream-gates-retained")
        self.assertEqual(parsed["story428Evidence"]["verifiedSignaturesCount"], 19)
        self.assertTrue(parsed["readiness"]["story428ReadyForCloseout"])
        self.assertTrue(parsed["readiness"]["story428Accepted"])
        self.assertFalse(parsed["readiness"]["restoredManagerReconnectionReleased"])
        self.assertFalse(parsed["readiness"]["staging414Released"])
        self.assertFalse(parsed["readiness"]["g1Released"])

        summary_buf = io.StringIO()
        with contextlib.redirect_stdout(summary_buf):
            rc_sum = audit.main([])
        self.assertEqual(rc_sum, 0)
        self.assertIn("Story 4.28 offline audit PASSED", summary_buf.getvalue())
        self.assertIn("Story 4.28 ACCEPTED", summary_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
