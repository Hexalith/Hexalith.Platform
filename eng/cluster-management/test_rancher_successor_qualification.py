#!/usr/bin/env python3
"""Unit tests for rancher_successor_qualification.py."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from authority_lineage import AuthorityLineageError, DEFAULT_NAMESPACE as LEDGER_NS, canonical_bytes
from rancher_image_scan_binding import BindingError
import rancher_successor_qualification as sq


HEX_A = "a" * 64
HEX_B = "b" * 64
HEX_C = "c" * 64
HEX_D = "d" * 64
HEX_E = "e" * 64
HEX_F = "f" * 64
HEX_1 = "1" * 64
HEX_2 = "2" * 64
HEX_3 = "3" * 64
HEX_4 = "4" * 64
HEX_5 = "5" * 64
HEX_6 = "6" * 64
HEX_7 = "7" * 64
HEX_8 = "8" * 64
HEX_9 = "9" * 64


def completed_restore(
    *,
    principal: str = sq.DEFAULT_PRINCIPAL,
    pinned_fp: str = sq.DEFAULT_PINNED_FP,
) -> dict:
    rec = sq.build_restore_template(principal=principal, pinned_fp=pinned_fp)
    rec["attemptId"] = "s428-running-restore-20261208t120000z"
    rec["ac10DispositionSha256"] = HEX_A
    rec["restoreToolsAndCommandDigestsSha256"] = HEX_8
    rec["window"] = {
        "beginUtc": "2026-12-08T12:00:00Z",
        "endUtc": "2026-12-08T16:00:00Z",
    }
    rec["completedAtUtc"] = "2026-12-08T13:15:00Z"

    p1 = rec["phase1Fencing"]
    p1["targetIdentities"] = ["rancher-restore-iso-k3s-01", "rancher-restore-iso-app-01"]
    p1["receiptSha256"] = HEX_1
    p1["insideFencePositiveControl"]["target"] = "https://192.0.2.10:6443/readyz"

    p2 = rec["phase2BackupVerification"]
    p2["independentReaderPrincipal"] = "scw-rancher-restore-reader"
    p2["receiptSha256"] = HEX_2
    p2["rancherAppBackup"]["objectVersionId"] = "ver-app-001"
    p2["rancherAppBackup"]["ciphertextSha256"] = HEX_B
    p2["nativeK3sBackup"]["objectVersionId"] = "ver-k3s-001"
    p2["nativeK3sBackup"]["ciphertextSha256"] = HEX_C

    p3 = rec["phase3SeparateRunningRestores"]
    p3["nativeK3sRestore"]["targetIdentity"] = "rancher-restore-iso-k3s-01"
    p3["nativeK3sRestore"]["receiptSha256"] = HEX_3
    p3["nativeK3sRestore"]["durationSeconds"] = 18.4
    p3["cleanRancherAppRestore"]["targetIdentity"] = "rancher-restore-iso-app-01"
    p3["cleanRancherAppRestore"]["receiptSha256"] = HEX_4
    p3["cleanRancherAppRestore"]["durationSeconds"] = 94.2

    p4 = rec["phase4AuthorityAndRevocation"]
    p4["receiptSha256"] = HEX_5
    p4["lineageVerification"]["headTimestampUtc"] = "2026-12-08T12:30:00Z"
    p4["lineageVerification"]["signedHeadSha256"] = HEX_D
    p4["lineageVerification"]["postCutRevocationsApplied"] = ["s428-p8-canary-grant"]
    p4["isolatedServicePositiveControl"]["serviceSurface"] = "https://192.0.2.20/v3/users"
    for row in p4["credentialDenials"]:
        row["serviceSurface"] = "https://192.0.2.20/v3/users"
        row["pairedPositiveControl"]["serviceSurface"] = "https://192.0.2.20/v3/users"
    p4["reconciliationDurationSeconds"] = 4.1

    p5 = rec["phase5NativeContinuityAndFinalFence"]
    p5["receiptSha256"] = HEX_6
    p5["representativeAuthorizedMaintenanceOperation"] = (
        "Direct native kubectl annotate/readback on dedicated maintenance canary ConfigMap while Rancher unreachable"
    )
    return rec


def completed_upgrade(
    *,
    principal: str = sq.DEFAULT_PRINCIPAL,
    pinned_fp: str = sq.DEFAULT_PINNED_FP,
) -> dict:
    plan = sq.build_upgrade_template(principal=principal, pinned_fp=pinned_fp)
    plan["planId"] = "s428-upgrade-plan-20261215"
    plan["decidedAtUtc"] = "2026-12-15T10:00:00Z"
    plan["stopAndForwardRecoveryProcedureSha256"] = HEX_7
    plan["preChangeRecoveryPoints"] = {
        "rancherAppBackupSha256": HEX_A,
        "nativeK3sBackupSha256": HEX_B,
    }
    t1 = plan["candidateTransitions"][0]
    t1["osBaseline"] = "Ubuntu Server 24.04.5 LTS amd64 (2026-12-15 patched)"
    t1["k3sVersion"] = "v1.36.8+k3s1"
    t1["rancherVersion"] = "v2.16.1"
    t1["license"] = "Apache-2.0"
    t1["backupOperatorChartVersion"] = "111.0.1+up12.0.1"
    t1["backupCrdChartVersion"] = "111.0.1+up12.0.1"
    t1["helmVersion"] = "v3.22.2"
    t1["artifactBundleSha256"] = HEX_C
    t1["renderedManifestsSha256"] = HEX_D
    t1["realizedImagesLedgerSha256"] = HEX_E
    t1["commandAndToolDigestsSha256"] = HEX_F
    t1["hostingSupportVerifiedAtUtc"] = "2026-12-15T06:00:00Z"
    t1["downstreamImportSupportVerifiedAtUtc"] = "2026-12-15T06:15:00Z"
    t1["advisoriesVerifiedAtUtc"] = "2026-12-15T06:30:00Z"
    return plan


def make_temp_key(td: Path) -> tuple[Path, str]:
    td.mkdir(parents=True, exist_ok=True)
    key_path = td / "id_ed25519"
    subprocess.run(
        ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key_path)],
        stdin=subprocess.DEVNULL,
        check=True,
    )
    fp = (
        subprocess.check_output(["ssh-keygen", "-lf", str(key_path.with_suffix(".pub"))])
        .decode("ascii")
        .split()[1]
    )
    return key_path, fp


def ssh_sign_file(path: Path, key_path: Path, namespace: str) -> Path:
    subprocess.run(
        ["ssh-keygen", "-q", "-Y", "sign", "-f", str(key_path), "-n", namespace, str(path)],
        stdin=subprocess.DEVNULL,
        check=True,
    )
    return path.with_suffix(path.suffix + ".sig")


def build_signed_temp_ledger(
    ledger_dir: Path,
    key_path: Path,
    principal: str,
    *,
    head_timestamp_utc: str = "2026-12-08T12:30:00Z",
) -> str:
    ledger_dir.mkdir(parents=True, exist_ok=True)
    events = [
        {
            "seq": 1,
            "prevEventSha256": None,
            "eventType": "genesis-sole-admin",
            "grantId": "sole-admin-grant",
            "subject": principal,
            "scope": "cluster-admin",
            "deputyAuthorized": False,
        },
        {
            "seq": 2,
            "prevEventSha256": None,  # filled below
            "eventType": "grant",
            "grantId": "s428-p8-canary-grant",
            "subject": "canary-session",
            "scope": "read-only",
            "role": "canary",
        },
        {
            "seq": 3,
            "prevEventSha256": None,  # filled below
            "eventType": "revoke",
            "targetGrantId": "s428-p8-canary-grant",
        },
    ]
    prev_sha = None
    for ev in events:
        ev["prevEventSha256"] = prev_sha
        ev_bytes = canonical_bytes(ev)
        ev_file = ledger_dir / f"seq-{ev['seq']:04d}.json"
        ev_file.write_bytes(ev_bytes)
        ssh_sign_file(ev_file, key_path, LEDGER_NS)
        prev_sha = hashlib.sha256(ev_bytes).hexdigest()

    head_obj = {
        "headSeq": 3,
        "headEventSha256": prev_sha,
        "headTimestampUtc": head_timestamp_utc,
    }
    head_bytes = canonical_bytes(head_obj)
    head_file = ledger_dir / "head.json"
    head_file.write_bytes(head_bytes)
    ssh_sign_file(head_file, key_path, LEDGER_NS)
    return hashlib.sha256(head_bytes).hexdigest()


class SuccessorQualificationTests(unittest.TestCase):
    def test_restore_template_binds_signed_baseline_and_completed_validates(self) -> None:
        tpl = sq.build_restore_template()
        self.assertEqual(tpl["sourceTuple"]["rancherVersion"], "v2.16.0")
        self.assertEqual(tpl["sourceTuple"]["k3sVersion"], "v1.36.7+k3s1")
        with self.assertRaisesRegex(BindingError, "unresolved-placeholder"):
            sq.validate_restore_qualification(tpl)

        ok = sq.validate_restore_qualification(completed_restore())
        self.assertEqual(ok["status"], "valid-running-restore-qualification")
        self.assertTrue(ok["targetRemainsDisconnected"])
        self.assertFalse(ok["authorityLedgerReplayed"])
        self.assertEqual(ok["releasesGranted"], [])

    def test_restore_refuses_inf_duration_missing_controls_and_same_target_id(self) -> None:
        base = completed_restore()

        bad_inf = copy.deepcopy(base)
        bad_inf["phase3SeparateRunningRestores"]["nativeK3sRestore"]["durationSeconds"] = float("inf")
        with self.assertRaisesRegex(BindingError, "invalid-native-restore-duration"):
            sq.validate_restore_qualification(bad_inf)

        bad_same_target = copy.deepcopy(base)
        bad_same_target["phase3SeparateRunningRestores"]["cleanRancherAppRestore"]["targetIdentity"] = (
            bad_same_target["phase3SeparateRunningRestores"]["nativeK3sRestore"]["targetIdentity"]
        )
        with self.assertRaisesRegex(BindingError, "restore-paths-must-use-distinct-target-identities"):
            sq.validate_restore_qualification(bad_same_target)

        bad_tokens = copy.deepcopy(base)
        bad_tokens["phase3SeparateRunningRestores"]["cleanRancherAppRestore"]["revivedUserLocalTokenCount"] = 1
        with self.assertRaisesRegex(BindingError, "restored-revived-local-tokens-must-be-zero"):
            sq.validate_restore_qualification(bad_tokens)

        bad_tokens_bool = copy.deepcopy(base)
        bad_tokens_bool["phase3SeparateRunningRestores"]["cleanRancherAppRestore"]["revivedUserLocalTokenCount"] = False
        with self.assertRaisesRegex(BindingError, "restored-revived-local-tokens-must-be-zero"):
            sq.validate_restore_qualification(bad_tokens_bool)

        bad_kc = copy.deepcopy(base)
        bad_kc["phase3SeparateRunningRestores"]["cleanRancherAppRestore"]["keycloakOidcSoleAdminVerified"] = False
        with self.assertRaisesRegex(BindingError, "restored-keycloak-sole-admin-required"):
            sq.validate_restore_qualification(bad_kc)

        bad_k3s_key = copy.deepcopy(base)
        bad_k3s_key["phase2BackupVerification"]["nativeK3sBackup"]["encryptionKeyCustodySeparate"] = False
        with self.assertRaisesRegex(BindingError, "k3s-backup-separate-key-custody-required"):
            sq.validate_restore_qualification(bad_k3s_key)

        bad_k3s_os = copy.deepcopy(base)
        bad_k3s_os["phase2BackupVerification"]["nativeK3sBackup"]["osAndDiskRecoveryMaterialsVerified"] = False
        with self.assertRaisesRegex(BindingError, "k3s-os-and-disk-recovery-materials-required"):
            sq.validate_restore_qualification(bad_k3s_os)

        bad_pos_principal = copy.deepcopy(base)
        bad_pos_principal["phase4AuthorityAndRevocation"]["isolatedServicePositiveControl"]["principal"] = "other@example.com"
        with self.assertRaisesRegex(BindingError, "phase4-positive-principal-mismatch"):
            sq.validate_restore_qualification(bad_pos_principal)

        # Boolean schemaVersion=True and lineage backupCutSeq=True refused
        bad_bool_ver = copy.deepcopy(base)
        bad_bool_ver["schemaVersion"] = True
        with self.assertRaisesRegex(BindingError, "unsupported-schema-version"):
            sq.validate_restore_qualification(bad_bool_ver)

        bad_bool_cut = copy.deepcopy(base)
        bad_bool_cut["phase2BackupVerification"]["rancherAppBackup"]["backupCutSeq"] = 1
        bad_bool_cut["phase2BackupVerification"]["nativeK3sBackup"]["backupCutSeq"] = 1
        bad_bool_cut["phase4AuthorityAndRevocation"]["lineageVerification"]["backupCutSeq"] = True
        with self.assertRaisesRegex(BindingError, "lineage-backup-cut-mismatch"):
            sq.validate_restore_qualification(bad_bool_cut)

        # Stale/future lineage headTimestampUtc refused
        bad_stale_head = copy.deepcopy(base)
        bad_stale_head["phase4AuthorityAndRevocation"]["lineageVerification"]["headTimestampUtc"] = "2026-12-07T13:14:59Z"
        with self.assertRaisesRegex(BindingError, "lineage-head-stale-or-future"):
            sq.validate_restore_qualification(bad_stale_head)

        # Identical dual backup ciphertexts or mismatched backupCutSeq refused
        bad_same_cipher = copy.deepcopy(base)
        bad_same_cipher["phase2BackupVerification"]["nativeK3sBackup"]["ciphertextSha256"] = (
            bad_same_cipher["phase2BackupVerification"]["rancherAppBackup"]["ciphertextSha256"]
        )
        with self.assertRaisesRegex(BindingError, "dual-backup-ciphertexts-must-be-distinct"):
            sq.validate_restore_qualification(bad_same_cipher)

        bad_cut_mismatch = copy.deepcopy(base)
        bad_cut_mismatch["phase2BackupVerification"]["nativeK3sBackup"]["backupCutSeq"] = 1
        with self.assertRaisesRegex(BindingError, "dual-backup-cut-seq-mismatch"):
            sq.validate_restore_qualification(bad_cut_mismatch)

        # Reused phase receiptSha256 refused
        bad_dup_receipt = copy.deepcopy(base)
        bad_dup_receipt["phase5NativeContinuityAndFinalFence"]["receiptSha256"] = (
            bad_dup_receipt["phase1Fencing"]["receiptSha256"]
        )
        with self.assertRaisesRegex(BindingError, "phase-receipts-must-be-distinct"):
            sq.validate_restore_qualification(bad_dup_receipt)

        # Unbound Phase 1 fencing targets refused
        bad_fencing_targets = copy.deepcopy(base)
        bad_fencing_targets["phase1Fencing"]["targetIdentities"] = ["other-a", "other-b"]
        with self.assertRaisesRegex(BindingError, "phase1-fencing-target-identities-mismatch"):
            sq.validate_restore_qualification(bad_fencing_targets)

        # Backdated restore window prior to Stage P8 completion refused
        bad_early_win = copy.deepcopy(base)
        bad_early_win["window"] = {
            "beginUtc": "2026-12-06T12:00:00Z",
            "endUtc": "2026-12-06T16:00:00Z",
        }
        bad_early_win["completedAtUtc"] = "2026-12-06T13:00:00Z"
        with self.assertRaisesRegex(BindingError, "restore-window-before-deployed-baseline"):
            sq.validate_restore_qualification(bad_early_win)

        # Duplicate postCutRevocationsApplied IDs refused
        bad_dup_rev = copy.deepcopy(base)
        bad_dup_rev["phase4AuthorityAndRevocation"]["lineageVerification"]["postCutRevocationsApplied"] = [
            "s428-p8-canary-grant",
            "s428-p8-canary-grant",
        ]
        with self.assertRaisesRegex(BindingError, "duplicate-post-cut-revocation-id"):
            sq.validate_restore_qualification(bad_dup_rev)

        # Mismatched paired positive control serviceSurface on credential denial refused
        bad_paired_surface = copy.deepcopy(base)
        bad_paired_surface["phase4AuthorityAndRevocation"]["credentialDenials"][0]["pairedPositiveControl"]["serviceSurface"] = (
            "https://192.0.2.20/v3/other"
        )
        with self.assertRaisesRegex(BindingError, "paired-positive-service-surface-mismatch"):
            sq.validate_restore_qualification(bad_paired_surface)

        # Live management/workload/IdP/S3 endpoints forbidden on isolated positive-control and denial surfaces
        for live_surface in (
            "https://rancher.mgmt.hexalith.com/v3/users",
            "https://10.250.28.1:6443/readyz",
            "https://10.250.28.2:6443/readyz",
            "https://192.168.1.30:6443/readyz",
            "https://node1.internal/readyz",
            "https://rancher-mgmt:443/v3/users",
            "https://s3.fr-par.scw.cloud/hexalith-rancher-mgmt-backups/head.json",
            "s3://hexalith-rancher-mgmt-backups/head.json",
        ):
            bad_p1 = copy.deepcopy(base)
            bad_p1["phase1Fencing"]["insideFencePositiveControl"]["target"] = live_surface
            with self.assertRaisesRegex(BindingError, "live-endpoint-forbidden-in-isolated-surface"):
                sq.validate_restore_qualification(bad_p1)

            bad_p4 = copy.deepcopy(base)
            bad_p4["phase4AuthorityAndRevocation"]["isolatedServicePositiveControl"]["serviceSurface"] = live_surface
            with self.assertRaisesRegex(BindingError, "live-endpoint-forbidden-in-isolated-surface"):
                sq.validate_restore_qualification(bad_p4)

            bad_den = copy.deepcopy(base)
            bad_den["phase4AuthorityAndRevocation"]["credentialDenials"][0]["serviceSurface"] = live_surface
            bad_den["phase4AuthorityAndRevocation"]["credentialDenials"][0]["pairedPositiveControl"]["serviceSurface"] = live_surface
            with self.assertRaisesRegex(BindingError, "live-endpoint-forbidden-in-isolated-surface"):
                sq.validate_restore_qualification(bad_den)

    def test_restore_replays_real_signed_authority_ledger_and_rejects_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as td_str:
            td = Path(td_str)
            alt_principal = "admin-replay@example.com"
            key_path, fp = make_temp_key(td / "keys")
            ledger_dir = td / "ledger"
            head_sha = build_signed_temp_ledger(ledger_dir, key_path, alt_principal)

            rec = completed_restore(principal=alt_principal, pinned_fp=fp)
            rec["phase4AuthorityAndRevocation"]["lineageVerification"]["signedHeadSha256"] = head_sha
            rec_file = td / "restore.json"
            rec_file.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
            sig_file = ssh_sign_file(rec_file, key_path, sq.RESTORE_NAMESPACE)

            verified = sq.verify_signed(
                rec_file,
                sig_file,
                kind="restore",
                principal=alt_principal,
                pinned_fp=fp,
                ledger_dir=ledger_dir,
            )
            self.assertEqual(verified["status"], "verified-signed-running-restore-qualification")
            self.assertTrue(verified["authorityLedgerReplayed"])

            # Mismatched post-cut revocation list fails closed against ledger replay
            bad_rec = copy.deepcopy(rec)
            bad_rec["phase4AuthorityAndRevocation"]["lineageVerification"]["postCutRevocationsApplied"] = ["wrong-grant"]
            with self.assertRaisesRegex(BindingError, "ledger-replay-post-cut-revocations-mismatch"):
                sq.validate_restore_qualification(
                    bad_rec, principal=alt_principal, pinned_fp=fp, ledger_dir=ledger_dir
                )

            # verify_signed(kind="restore") requires --ledger-dir (no self-asserted signed restore verification)
            with self.assertRaisesRegex(BindingError, "restore-verify-requires-ledger-dir"):
                sq.verify_signed(
                    rec_file,
                    sig_file,
                    kind="restore",
                    principal=alt_principal,
                    pinned_fp=fp,
                    ledger_dir=None,
                )

            # Unrevoked non-genesis grant (even with non-admin role/scope) fails closed on ledger replay
            extra_ledger = td / "ledger-unrevoked"
            build_signed_temp_ledger(extra_ledger, key_path, alt_principal)
            h3 = hashlib.sha256((extra_ledger / "seq-0003.json").read_bytes()).hexdigest()
            ev4 = {
                "seq": 4,
                "prevEventSha256": h3,
                "eventType": "grant",
                "grantId": "stray-operator-grant",
                "subject": "stray@example.com",
                "role": "operator",
                "scope": ["cluster-write"],
            }
            ev4_bytes = canonical_bytes(ev4)
            ev4_file = extra_ledger / "seq-0004.json"
            ev4_file.write_bytes(ev4_bytes)
            ssh_sign_file(ev4_file, key_path, LEDGER_NS)
            h4 = hashlib.sha256(ev4_bytes).hexdigest()
            head4_bytes = canonical_bytes({
                "headSeq": 4,
                "headEventSha256": h4,
                "headTimestampUtc": "2026-12-08T12:30:00Z",
            })
            (extra_ledger / "head.json").write_bytes(head4_bytes)
            (extra_ledger / "head.json.sig").unlink()
            ssh_sign_file(extra_ledger / "head.json", key_path, LEDGER_NS)
            rec_extra = copy.deepcopy(rec)
            rec_extra["phase4AuthorityAndRevocation"]["lineageVerification"]["headSeq"] = 4
            rec_extra["phase4AuthorityAndRevocation"]["lineageVerification"]["signedHeadSha256"] = (
                hashlib.sha256(head4_bytes).hexdigest()
            )
            with self.assertRaisesRegex(BindingError, "ledger-replay-unexpected-active-grant"):
                sq.validate_restore_qualification(
                    rec_extra, principal=alt_principal, pinned_fp=fp, ledger_dir=extra_ledger
                )

            # Outer headTimestampUtc mismatch against signed head.json fails closed
            bad_ts = copy.deepcopy(rec)
            bad_ts["phase4AuthorityAndRevocation"]["lineageVerification"]["headTimestampUtc"] = "2026-12-08T13:00:00Z"
            with self.assertRaisesRegex(BindingError, "ledger-replay-head-timestamp-mismatch"):
                sq.validate_restore_qualification(
                    bad_ts, principal=alt_principal, pinned_fp=fp, ledger_dir=ledger_dir
                )

            # Stage P8-schema head.json using recordedAtUtc (instead of headTimestampUtc) replays cleanly
            p8_ledger = td / "ledger-p8-schema"
            build_signed_temp_ledger(p8_ledger, key_path, alt_principal)
            h3 = hashlib.sha256((p8_ledger / "seq-0003.json").read_bytes()).hexdigest()
            p8_head_bytes = canonical_bytes({
                "schemaVersion": 1,
                "recordedAtUtc": "2026-12-08T12:30:00Z",
                "headSeq": 3,
                "headEventSha256": h3,
            })
            (p8_ledger / "head.json").write_bytes(p8_head_bytes)
            (p8_ledger / "head.json.sig").unlink()
            ssh_sign_file(p8_ledger / "head.json", key_path, LEDGER_NS)
            rec_p8_head = copy.deepcopy(rec)
            rec_p8_head["phase4AuthorityAndRevocation"]["lineageVerification"]["signedHeadSha256"] = (
                hashlib.sha256(p8_head_bytes).hexdigest()
            )
            ok_p8_head = sq.validate_restore_qualification(
                rec_p8_head, principal=alt_principal, pinned_fp=fp, ledger_dir=p8_ledger
            )
            self.assertTrue(ok_p8_head["authorityLedgerReplayed"])

    def test_upgrade_enforces_no_future_support_ts_strict_int_order_and_ascending_semver(self) -> None:
        ok = sq.validate_upgrade_plan(completed_upgrade())
        self.assertEqual(ok["status"], "valid-successor-upgrade-plan")

        # Future support verification timestamp refused
        bad_future = completed_upgrade()
        bad_future["candidateTransitions"][0]["hostingSupportVerifiedAtUtc"] = "2026-12-15T10:05:00Z"
        with self.assertRaisesRegex(BindingError, "hosting-support-stale-or-future"):
            sq.validate_upgrade_plan(bad_future)

        # Stale (>24h old) support verification timestamp refused
        bad_stale = completed_upgrade()
        bad_stale["candidateTransitions"][0]["downstreamImportSupportVerifiedAtUtc"] = "2026-12-14T09:59:59Z"
        with self.assertRaisesRegex(BindingError, "import-support-stale-or-future"):
            sq.validate_upgrade_plan(bad_stale)

        # Bool order=True refused
        bad_bool_order = completed_upgrade()
        bad_bool_order["candidateTransitions"][0]["order"] = True
        with self.assertRaisesRegex(BindingError, "transition-order-mismatch"):
            sq.validate_upgrade_plan(bad_bool_order)

        # Excluded versions (case-insensitive) and downgrades below v2.16.0 refused
        for bad_ver, err in (
            ("V2.15.2", "excluded-rancher-version"),
            ("v2.15.4", "excluded-rancher-version"),
            ("v2.15.9", "rancher-version-downgrade"),
        ):
            bad = completed_upgrade()
            bad["candidateTransitions"][0]["rancherVersion"] = bad_ver
            with self.assertRaisesRegex(BindingError, err):
                sq.validate_upgrade_plan(bad)

        # Intermediate K3s-first transition keeping Rancher at v2.16.0 followed by Rancher upgrade succeeds
        two_step = completed_upgrade()
        step1 = copy.deepcopy(two_step["candidateTransitions"][0])
        step1["rancherVersion"] = "v2.16.0"
        step1["k3sVersion"] = "v1.36.8+k3s1"
        step2 = copy.deepcopy(two_step["candidateTransitions"][0])
        step2["order"] = 2
        step2["k3sVersion"] = "v1.36.8+k3s1"
        step2["rancherVersion"] = "v2.16.1"
        step2["artifactBundleSha256"] = HEX_1
        step2["renderedManifestsSha256"] = HEX_2
        step2["realizedImagesLedgerSha256"] = HEX_3
        step2["commandAndToolDigestsSha256"] = HEX_4
        two_step["candidateTransitions"] = [step1, step2]
        ok_two = sq.validate_upgrade_plan(two_step)
        self.assertEqual(ok_two["transitionCount"], 2)

        # No-op transition that advances zero components is refused
        noop = completed_upgrade()
        b = noop["sourceTuple"]
        self.assertEqual(b["osBaseline"], sq.PINNED_OS_BASELINE)
        t0 = noop["candidateTransitions"][0]
        t0["osBaseline"] = b["osBaseline"]
        t0["k3sVersion"] = b["k3sVersion"]
        t0["rancherVersion"] = b["rancherVersion"]
        t0["backupOperatorChartVersion"] = b["backupOperatorChartVersion"]
        t0["backupCrdChartVersion"] = b["backupOperatorChartVersion"]
        t0["helmVersion"] = b["helmVersion"]
        with self.assertRaisesRegex(BindingError, "transition-must-advance-component"):
            sq.validate_upgrade_plan(noop)

        # OS-only patch advancement succeeds, while OS downgrades and non-canonical wording fail closed
        os_patch_only = copy.deepcopy(noop)
        os_patch_only["candidateTransitions"][0]["osBaseline"] = "Ubuntu Server 24.04.5 LTS amd64 (2026-12-15 patched)"
        self.assertEqual(sq.validate_upgrade_plan(os_patch_only)["transitionCount"], 1)

        for bad_os, err in (
            ("Ubuntu Server 22.04 LTS amd64", "os-version-downgrade"),
            ("Ubuntu Server 24.04.1 LTS amd64", "os-version-downgrade"),
            ("Ubuntu 24.04.5 LTS", "invalid-os-baseline"),
            ("Ubuntu Server 24.04.5 LTS amd64 (2026-02-31 patched)", "invalid-os-baseline"),
        ):
            bad_os_plan = copy.deepcopy(noop)
            bad_os_plan["candidateTransitions"][0]["osBaseline"] = bad_os
            with self.assertRaisesRegex(BindingError, err):
                sq.validate_upgrade_plan(bad_os_plan)

        # Multi-step OS patch-date downgrade is refused
        bad_patch_down = copy.deepcopy(os_patch_only)
        step2_down = copy.deepcopy(os_patch_only["candidateTransitions"][0])
        step2_down["order"] = 2
        step2_down["osBaseline"] = "Ubuntu Server 24.04.5 LTS amd64 (2026-12-10 patched)"
        step2_down["rancherVersion"] = "v2.16.1"
        bad_patch_down["candidateTransitions"].append(step2_down)
        with self.assertRaisesRegex(BindingError, "os-version-downgrade:2"):
            sq.validate_upgrade_plan(bad_patch_down)

        # Missing required artifact digest binding refused
        bad_digest = completed_upgrade()
        bad_digest["candidateTransitions"][0]["renderedManifestsSha256"] = "not-hex"
        with self.assertRaisesRegex(BindingError, "rendered-manifests-sha256-required"):
            sq.validate_upgrade_plan(bad_digest)

        # Boolean schemaVersion=True refused
        bad_bool_ver = completed_upgrade()
        bad_bool_ver["schemaVersion"] = True
        with self.assertRaisesRegex(BindingError, "unsupported-schema-version"):
            sq.validate_upgrade_plan(bad_bool_ver)

        # Backdated upgrade plan decidedAtUtc prior to Stage P8 completion refused
        bad_early_plan = completed_upgrade()
        bad_early_plan["decidedAtUtc"] = "2026-12-06T12:00:00Z"
        with self.assertRaisesRegex(BindingError, "upgrade-plan-before-deployed-baseline"):
            sq.validate_upgrade_plan(bad_early_plan)

        # Stale/future advisories verification timestamp refused
        bad_adv = completed_upgrade()
        bad_adv["candidateTransitions"][0]["advisoriesVerifiedAtUtc"] = "2026-12-14T09:59:59Z"
        with self.assertRaisesRegex(BindingError, "advisories-verification-stale-or-future"):
            sq.validate_upgrade_plan(bad_adv)

        # Missing stop/forward-recovery procedure digest refused
        bad_stop = completed_upgrade()
        bad_stop["stopAndForwardRecoveryProcedureSha256"] = "not-a-digest"
        with self.assertRaisesRegex(BindingError, "invalid-stop-forward-recovery-procedure-sha256"):
            sq.validate_upgrade_plan(bad_stop)

        # Identical pre-change recovery point digests refused
        bad_same_rec = completed_upgrade()
        bad_same_rec["preChangeRecoveryPoints"]["nativeK3sBackupSha256"] = (
            bad_same_rec["preChangeRecoveryPoints"]["rancherAppBackupSha256"]
        )
        with self.assertRaisesRegex(BindingError, "pre-change-recovery-points-must-be-distinct"):
            sq.validate_upgrade_plan(bad_same_rec)

        # Component version downgrades and non-version strings refused
        for field, val, err in (
            ("k3sVersion", "v1.36.6+k3s1", "k3s-version-downgrade"),
            ("k3sVersion", "not-k3s", "invalid-k3s-version"),
            ("backupOperatorChartVersion", "110.9.0+up11.9.0", "backup-chart-version-downgrade"),
            ("backupCrdChartVersion", "110.9.0+up11.9.0", "backup-crd-chart-version-downgrade"),
            ("helmVersion", "v3.22.0", "helm-version-downgrade"),
            ("helmVersion", "helm-latest", "invalid-helm-version"),
        ):
            bad_comp = completed_upgrade()
            bad_comp["candidateTransitions"][0][field] = val
            with self.assertRaisesRegex(BindingError, err):
                sq.validate_upgrade_plan(bad_comp)

    def test_signed_upgrade_and_invalid_kind_refusal(self) -> None:
        with tempfile.TemporaryDirectory() as td_str:
            td = Path(td_str)
            alt_principal = "upgrade-admin@example.com"
            key_path, fp = make_temp_key(td / "keys")
            u_rec = completed_upgrade(principal=alt_principal, pinned_fp=fp)
            u_file = td / "upgrade.json"
            u_file.write_text(json.dumps(u_rec, indent=2) + "\n", encoding="utf-8")
            u_sig = ssh_sign_file(u_file, key_path, sq.UPGRADE_NAMESPACE)

            res = sq.verify_signed(
                u_file, u_sig, kind="upgrade", principal=alt_principal, pinned_fp=fp
            )
            self.assertEqual(res["status"], "verified-signed-successor-upgrade-plan")
            self.assertEqual(res["signatureSha256"], hashlib.sha256(u_sig.read_bytes()).hexdigest())

            # CRLF signature file hashes raw bytes, not newline-normalized text
            crlf_sig = td / "upgrade.crlf.sig"
            crlf_bytes = u_sig.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            crlf_sig.write_bytes(crlf_bytes)
            res_crlf = sq.verify_signed(
                u_file, crlf_sig, kind="upgrade", principal=alt_principal, pinned_fp=fp
            )
            self.assertEqual(res_crlf["signatureSha256"], hashlib.sha256(crlf_bytes).hexdigest())

            with self.assertRaisesRegex(BindingError, "invalid-qualification-kind"):
                sq.verify_signed(u_file, u_sig, kind="invalid", principal=alt_principal, pinned_fp=fp)

            with self.assertRaises(AuthorityLineageError):
                sq.verify_signed(u_file, u_sig, kind="restore", principal=alt_principal, pinned_fp=fp)

    def test_cli_templates_enforce_outside_repo_no_symlink_and_0600_mode(self) -> None:
        inside_repo = sq.REPO_ROOT / "should-never-write-successor.json"
        self.assertEqual(sq.main(["restore-template", "--output", str(inside_repo)]), 1)
        self.assertEqual(sq.main(["upgrade-template", "--output", str(inside_repo)]), 1)
        self.assertFalse(inside_repo.exists())

        with tempfile.TemporaryDirectory() as td_str:
            td = Path(td_str)
            r_tpl = td / "r_tpl.json"
            u_tpl = td / "u_tpl.json"
            self.assertEqual(sq.main(["restore-template", "--output", str(r_tpl)]), 0)
            self.assertEqual(sq.main(["upgrade-template", "--output", str(u_tpl)]), 0)
            self.assertEqual(stat.S_IMODE(r_tpl.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(u_tpl.stat().st_mode), 0o600)

            sym_dir = td / "sym"
            sym_dir.symlink_to(td)
            self.assertEqual(sq.main(["restore-template", "--output", str(sym_dir / "x.json")]), 1)

            r_done = td / "r_done.json"
            u_done = td / "u_done.json"
            r_done.write_text(json.dumps(completed_restore(), indent=2) + "\n", encoding="utf-8")
            u_done.write_text(json.dumps(completed_upgrade(), indent=2) + "\n", encoding="utf-8")
            self.assertEqual(sq.main(["restore-check", "--input", str(r_done)]), 0)
            self.assertEqual(sq.main(["upgrade-check", "--input", str(u_done)]), 0)

    def test_restore_refuses_live_target_identities_and_unpinned_app_restore_versions(self) -> None:
        for live_id in ("rancher-mgmt", "node1", "10.250.28.2", "192.168.1.30"):
            bad_p1 = completed_restore()
            bad_p1["phase1Fencing"]["targetIdentities"][0] = live_id
            bad_p1["phase3SeparateRunningRestores"]["nativeK3sRestore"]["targetIdentity"] = live_id
            with self.assertRaisesRegex(BindingError, "live-endpoint-forbidden-in-isolated-surface"):
                sq.validate_restore_qualification(bad_p1)

            bad_app = completed_restore()
            bad_app["phase1Fencing"]["targetIdentities"][1] = live_id
            bad_app["phase3SeparateRunningRestores"]["cleanRancherAppRestore"]["targetIdentity"] = live_id
            with self.assertRaisesRegex(BindingError, "live-endpoint-forbidden-in-isolated-surface"):
                sq.validate_restore_qualification(bad_app)

        for field, val, err in (
            ("k3sVersion", "v1.36.8+k3s1", "app-restore-k3s-version-mismatch"),
            ("backupOperatorChartVersion", "111.0.1+up12.0.1", "app-restore-backup-operator-chart-version-mismatch"),
            ("backupCrdChartVersion", "111.0.1+up12.0.1", "app-restore-backup-crd-chart-version-mismatch"),
        ):
            bad_ver = completed_restore()
            bad_ver["phase3SeparateRunningRestores"]["cleanRancherAppRestore"][field] = val
            with self.assertRaisesRegex(BindingError, err):
                sq.validate_restore_qualification(bad_ver)

    def test_upgrade_refuses_out_of_bounds_os_patch_date_non_apache_license_and_crd_mismatch(self) -> None:
        # Pre-deployment and future OS patch dates are refused
        for bad_os in (
            "Ubuntu Server 24.04.5 LTS amd64 (2020-01-01 patched)",
            "Ubuntu Server 24.04.5 LTS amd64 (2026-12-05 patched)",
            "Ubuntu Server 24.04.5 LTS amd64 (2099-12-31 patched)",
            "Ubuntu Server 24.04.5 LTS amd64 (2026-12-16 patched)",
        ):
            bad_date = completed_upgrade()
            bad_date["candidateTransitions"][0]["osBaseline"] = bad_os
            with self.assertRaisesRegex(BindingError, "os-patch-date-out-of-bounds:1"):
                sq.validate_upgrade_plan(bad_date)

        # Commercial / non-Apache-2.0 license refused
        for bad_lic in ("SUSE Prime Commercial", "Proprietary", "MIT"):
            bad_license = completed_upgrade()
            bad_license["candidateTransitions"][0]["license"] = bad_lic
            with self.assertRaisesRegex(BindingError, "open-source-license-required:1"):
                sq.validate_upgrade_plan(bad_license)

        # Backup Operator chart advancing ahead of Backup CRD chart refused
        bad_pair = completed_upgrade()
        bad_pair["candidateTransitions"][0]["backupOperatorChartVersion"] = "111.0.2+up12.0.2"
        bad_pair["candidateTransitions"][0]["backupCrdChartVersion"] = "111.0.1+up12.0.1"
        with self.assertRaisesRegex(BindingError, "backup-chart-and-crd-version-mismatch:1"):
            sq.validate_upgrade_plan(bad_pair)

        # Backup Operator/CRD upstream app downgrade masked by chart semver increment refused
        bad_up_down = completed_upgrade()
        bad_up_down["candidateTransitions"][0]["backupOperatorChartVersion"] = "111.0.1+up11.0.3"
        bad_up_down["candidateTransitions"][0]["backupCrdChartVersion"] = "111.0.1+up11.0.3"
        with self.assertRaisesRegex(BindingError, "backup-chart-version-downgrade:1"):
            sq.validate_upgrade_plan(bad_up_down)

        # Cross-field duplicate digests refused in restore qualification and upgrade plans
        bad_restore_dup = completed_restore()
        bad_restore_dup["restoreToolsAndCommandDigestsSha256"] = (
            bad_restore_dup["phase2BackupVerification"]["rancherAppBackup"]["ciphertextSha256"]
        )
        with self.assertRaisesRegex(BindingError, "restore-artifact-and-receipt-digests-must-be-distinct"):
            sq.validate_restore_qualification(bad_restore_dup)

        bad_plan_dup = completed_upgrade()
        bad_plan_dup["stopAndForwardRecoveryProcedureSha256"] = (
            bad_plan_dup["preChangeRecoveryPoints"]["rancherAppBackupSha256"]
        )
        with self.assertRaisesRegex(BindingError, "upgrade-plan-digests-must-be-distinct"):
            sq.validate_upgrade_plan(bad_plan_dup)

        bad_step_dup = completed_upgrade()
        bad_step_dup["candidateTransitions"][0]["renderedManifestsSha256"] = (
            bad_step_dup["candidateTransitions"][0]["artifactBundleSha256"]
        )
        with self.assertRaisesRegex(BindingError, "transition-digests-must-be-distinct:1"):
            sq.validate_upgrade_plan(bad_step_dup)

        bad_cross_step = completed_upgrade()
        s2 = copy.deepcopy(bad_cross_step["candidateTransitions"][0])
        s2["order"] = 2
        s2["rancherVersion"] = "v2.16.2"
        s2["renderedManifestsSha256"] = HEX_2
        s2["realizedImagesLedgerSha256"] = HEX_3
        s2["commandAndToolDigestsSha256"] = HEX_4
        bad_cross_step["candidateTransitions"].append(s2)
        with self.assertRaisesRegex(BindingError, "duplicate-transition-artifact-digest:2"):
            sq.validate_upgrade_plan(bad_cross_step)

        # Reusing committed sourceTuple P3/P4 baseline hashes in restore or upgrade fields is refused
        bad_restore_p3 = completed_restore()
        bad_restore_p3["ac10DispositionSha256"] = bad_restore_p3["sourceTuple"]["p3ArtifactLedgerSha256"]
        with self.assertRaisesRegex(BindingError, "restore-artifact-and-receipt-digests-must-be-distinct"):
            sq.validate_restore_qualification(bad_restore_p3)

        bad_upgrade_p4 = completed_upgrade()
        bad_upgrade_p4["stopAndForwardRecoveryProcedureSha256"] = bad_upgrade_p4["sourceTuple"]["p4BundleManifestSha256"]
        with self.assertRaisesRegex(BindingError, "upgrade-plan-digests-must-be-distinct"):
            sq.validate_upgrade_plan(bad_upgrade_p4)

        # Cross-transition collision between commandAndToolDigestsSha256 and another step's artifact digest is refused
        bad_cmd_vs_art = completed_upgrade()
        s2_cmd = copy.deepcopy(bad_cmd_vs_art["candidateTransitions"][0])
        s2_cmd["order"] = 2
        s2_cmd["rancherVersion"] = "v2.16.2"
        s2_cmd["artifactBundleSha256"] = HEX_1
        s2_cmd["renderedManifestsSha256"] = HEX_2
        s2_cmd["realizedImagesLedgerSha256"] = HEX_3
        s2_cmd["commandAndToolDigestsSha256"] = bad_cmd_vs_art["candidateTransitions"][0]["artifactBundleSha256"]
        bad_cmd_vs_art["candidateTransitions"].append(s2_cmd)
        with self.assertRaisesRegex(BindingError, "duplicate-transition-artifact-digest:2"):
            sq.validate_upgrade_plan(bad_cmd_vs_art)

        bad_art_vs_cmd = completed_upgrade()
        s2_art = copy.deepcopy(bad_art_vs_cmd["candidateTransitions"][0])
        s2_art["order"] = 2
        s2_art["rancherVersion"] = "v2.16.2"
        s2_art["artifactBundleSha256"] = bad_art_vs_cmd["candidateTransitions"][0]["commandAndToolDigestsSha256"]
        s2_art["renderedManifestsSha256"] = HEX_2
        s2_art["realizedImagesLedgerSha256"] = HEX_3
        s2_art["commandAndToolDigestsSha256"] = HEX_4
        bad_art_vs_cmd["candidateTransitions"].append(s2_art)
        with self.assertRaisesRegex(BindingError, "duplicate-transition-artifact-digest:2"):
            sq.validate_upgrade_plan(bad_art_vs_cmd)

        # Extra unknown gate flags inside releases are refused for both restore and upgrade
        extra_restore_rel = completed_restore()
        extra_restore_rel["releases"]["unexpectedGate"] = True
        with self.assertRaisesRegex(BindingError, "unexpected-releases-keys"):
            sq.validate_restore_qualification(extra_restore_rel)

        extra_upgrade_rel = completed_upgrade()
        extra_upgrade_rel["releases"]["unexpectedGate"] = True
        with self.assertRaisesRegex(BindingError, "unexpected-releases-keys"):
            sq.validate_upgrade_plan(extra_upgrade_rel)

    def test_refuses_pre_mgmt_capture_restore_window_committed_digests_and_non_finite_json(self) -> None:
        # Restore window after P8 (17:22:31Z) but before management-inventory capture (2026-12-07T01:03:38Z) is refused
        early_restore = completed_restore()
        early_restore["window"] = {
            "beginUtc": "2026-12-06T20:00:00Z",
            "endUtc": "2026-12-06T23:00:00Z",
        }
        early_restore["completedAtUtc"] = "2026-12-06T21:00:00Z"
        early_restore["phase4AuthorityAndRevocation"]["lineageVerification"]["headTimestampUtc"] = "2026-12-06T20:30:00Z"
        with self.assertRaisesRegex(BindingError, "restore-window-before-deployed-baseline"):
            sq.validate_restore_qualification(early_restore)

        # Reusing committed non-covering 4.28 evidence digests fails closed in restore and upgrade plans
        p8_result_sha = sq.file_sha256(sq.P8_RESULT)
        lab_result_sha = sq.file_sha256(sq.EVIDENCE / "s428-native-sqlite-lab-20261206/result.json")

        bad_restore_ac10 = completed_restore()
        bad_restore_ac10["ac10DispositionSha256"] = p8_result_sha
        with self.assertRaisesRegex(BindingError, "restore-digest-reuses-committed-noncovering-evidence"):
            sq.validate_restore_qualification(bad_restore_ac10)

        bad_restore_receipt = completed_restore()
        bad_restore_receipt["phase1Fencing"]["receiptSha256"] = lab_result_sha
        with self.assertRaisesRegex(BindingError, "restore-digest-reuses-committed-noncovering-evidence"):
            sq.validate_restore_qualification(bad_restore_receipt)

        # Committed signed AC10 closeout disposition is accepted for ac10DispositionSha256,
        # pre-populated in build_restore_template, and still forbidden as a receipt/tool digest
        committed_disp_sha = sq.file_sha256(sq.CLOSEOUT_DISPOSITION_DECISION)
        committed_disp_sig_sha = sq.file_sha256(sq.CLOSEOUT_DISPOSITION_SIG)
        self.assertEqual(sq.build_restore_template()["ac10DispositionSha256"], committed_disp_sha)

        ok_with_committed_disp = completed_restore()
        ok_with_committed_disp["ac10DispositionSha256"] = committed_disp_sha
        self.assertEqual(
            sq.validate_restore_qualification(ok_with_committed_disp)["status"],
            "valid-running-restore-qualification",
        )

        bad_disp_as_receipt = completed_restore()
        bad_disp_as_receipt["phase1Fencing"]["receiptSha256"] = committed_disp_sha
        with self.assertRaisesRegex(BindingError, "restore-digest-reuses-committed-noncovering-evidence"):
            sq.validate_restore_qualification(bad_disp_as_receipt)

        bad_sig_as_disp = completed_restore()
        bad_sig_as_disp["ac10DispositionSha256"] = committed_disp_sig_sha
        with self.assertRaisesRegex(BindingError, "restore-digest-reuses-committed-noncovering-evidence"):
            sq.validate_restore_qualification(bad_sig_as_disp)

        bad_upgrade_plan = completed_upgrade()
        bad_upgrade_plan["stopAndForwardRecoveryProcedureSha256"] = p8_result_sha
        with self.assertRaisesRegex(BindingError, "upgrade-plan-digest-reuses-committed-noncovering-evidence"):
            sq.validate_upgrade_plan(bad_upgrade_plan)

        bad_upgrade_step = completed_upgrade()
        bad_upgrade_step["candidateTransitions"][0]["artifactBundleSha256"] = lab_result_sha
        with self.assertRaisesRegex(BindingError, "transition-digest-reuses-committed-noncovering-evidence:1"):
            sq.validate_upgrade_plan(bad_upgrade_step)

        # Non-finite JSON constants (NaN / Infinity) fail closed in CLI check and verify_signed
        with tempfile.TemporaryDirectory() as td_str:
            td = Path(td_str)
            r_nan = completed_restore()
            r_nan["extraNote"] = "SENTINEL_NAN"
            r_path = td / "restore-nan.json"
            r_path.write_text(json.dumps(r_nan).replace('"SENTINEL_NAN"', "NaN") + "\n", encoding="utf-8")
            self.assertEqual(sq.main(["restore-check", "--input", str(r_path)]), 1)

            u_inf = completed_upgrade()
            u_inf["extraNote"] = "SENTINEL_INF"
            u_path = td / "upgrade-inf.json"
            u_path.write_text(json.dumps(u_inf).replace('"SENTINEL_INF"', "Infinity") + "\n", encoding="utf-8")
            self.assertEqual(sq.main(["upgrade-check", "--input", str(u_path)]), 1)

            key_path, fp = make_temp_key(td / "keys")
            u_sig_inf = completed_upgrade(principal="nan-admin@example.com", pinned_fp=fp)
            u_sig_inf["extraNote"] = "SENTINEL_INF"
            u_sig_path = td / "signed-upgrade-inf.json"
            u_sig_path.write_text(json.dumps(u_sig_inf).replace('"SENTINEL_INF"', "Infinity") + "\n", encoding="utf-8")
            sig_path = ssh_sign_file(u_sig_path, key_path, sq.UPGRADE_NAMESPACE)
            with self.assertRaisesRegex(BindingError, "non-finite-json-constant:Infinity"):
                sq.verify_signed(
                    u_sig_path, sig_path, kind="upgrade", principal="nan-admin@example.com", pinned_fp=fp
                )


if __name__ == "__main__":
    unittest.main()
