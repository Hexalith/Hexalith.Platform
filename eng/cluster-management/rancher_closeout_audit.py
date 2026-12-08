#!/usr/bin/env python3
"""Offline Story 4.28 evidence, signature, checksum ledger, link, and readiness auditor.

Makes zero network connections and performs zero live cluster operations.
Verifies:
  1. Both committed predecessor signatures (4.1 Hop 2, 4.27 Retirement) and SHA256SUMS ledgers.
  2. All committed Story 4.28 detached SSH signatures (scanning recursively for unexpected .sig files)
     and SHA256SUMS ledgers covering each signed folder's required artifacts.
  3. Structured cross-artifact UID, Hop 2 storage digest, Dec 7 access receipt bindings, and P1-P8 statuses.
  4. Local relative Markdown links across Story 4.28 runbooks, packet, and closeout evidence docs.
  5. Fail-closed AC1-AC13 closeout readiness matrix (never releases closeout, reconnection,
     Story 4.14 staging, or G1 while any live or Administrator-disposition gate remains open).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

from authority_lineage import (
    AuthorityLineageError,
    DEFAULT_PINNED_FP,
    DEFAULT_PRINCIPAL,
    verify_detached_signature,
)
from rancher_closeout_disposition import verify_signed_disposition
from rancher_image_scan_binding import BindingError, no_duplicates, require
from rancher_story_428_closeout import verify_signed_closeout_decision
from rancher_successor_qualification import validate_restore_qualification


HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
EVIDENCE_EPIC4 = REPO_ROOT / "_bmad-output/implementation-artifacts/evidence/epic-4"
EVIDENCE_428 = EVIDENCE_EPIC4 / "4-28"
PLAN_DOC = (
    REPO_ROOT
    / "_bmad-output/initiative-platform/tickets"
    / "epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets"
    / "story-deploy-rancher-and-register-the-existing-cluster-plan.md"
)

HOP2_DIR = EVIDENCE_EPIC4 / "4-1/20261202t1310z-hop2"
RETIRE_DIR = EVIDENCE_EPIC4 / "4-27/s427-accept-20261130t1623z"
HOP2_PVC_DIGEST = "b7cfe9b7f663fa10d03e51f09313feb1e3015f6bdcaa3079d64eb1f103fe260b"
WORKLOAD_KUBE_SYSTEM_UID = "b5860674-1d1e-4a3b-b413-e1bb3b9a4557"
P2_FINAL_RESULT_SHA256 = "263370ddb406ef0136b252b437d249247206a5f177841f958a83225f8825eefb"
P2_LAUNCH_RESULT_SHA256 = "2d05e380a52169604cd5e32956fdc78d32151cd41041791e67f2c5868bbb5a10"
LEGACY_UIDS = (
    "fe4fd46f-c040-4719-931f-b9af54cedcde",
    "95c50881-600d-42cf-8d66-52956fa34694",
    "0a138b8e-cd87-4d62-ae7e-0f73b194773d",
    "41fb8295-bee3-439c-8f9d-7dec999b87ae",
)

CLOSEOUT_DISPOSITION_FOLDER = "s428-closeout-disposition-20261208"
PRESERVATION_CLOSEOUT_FOLDER = "s428-preservation-closeout-20261208t104326z"
AUTH_OUTAGE_CLOSEOUT_FOLDER = "s428-auth-outage-closeout-20261208t113128z"
RUNNING_RESTORE_FOLDER = "s428-running-restore-20261208t140254z"
STORY_428_CLOSEOUT_FOLDER = "s428-closeout-20261208"

EXPECTED_428_SIGNATURES: dict[str, tuple[str, str]] = {
    "s428-calico-baseline-20261206": ("decision.json", "hexalith-calico-baseline"),
    "s428-placement-policy-20261206": ("decision.json", "hexalith-placement-policy"),
    "s428-stage-p1-kubelet-20261206": ("decision.json", "hexalith-stage-p1-kubelet"),
    "s428-stage-p2-vm-20261206": ("decision.json", "hexalith-stage-p2-vm"),
    "s428-stage-p3-artifacts-20261206": ("decision.json", "hexalith-stage-p3-artifacts"),
    "s428-stage-p4-install-20261206": ("decision.json", "hexalith-stage-p4-install"),
    "s428-stage-p5-auth-20261206": ("decision.json", "hexalith-stage-p5-auth"),
    "s428-stage-p6-import-20261206": ("decision.json", "hexalith-stage-p6-import"),
    "s428-stage-p7a-native-cert-20261206": ("decision.json", "hexalith-stage-p7a-native-cert"),
    "s428-stage-p7b-legacy-cleanup-20261206": ("decision.json", "hexalith-stage-p7b-legacy-cleanup"),
    "s428-stage-p8-backup-restore-20261206": ("decision.json", "hexalith-stage-p8-backup-restore"),
    "s428-rancher-denial-public-20261207t143656z": ("approval.json", "hexalith-rancher-network-denial"),
    "s428-rancher-denial-private-20261207t160037z": ("approval.json", "hexalith-rancher-network-denial"),
    "s428-rancher-admin-20261207t175214z": ("approval.json", "hexalith-rancher-admin-access"),
    CLOSEOUT_DISPOSITION_FOLDER: ("decision.json", "hexalith-rancher-closeout-disposition"),
    PRESERVATION_CLOSEOUT_FOLDER: ("approval.json", "hexalith-rancher-preservation-closeout"),
    AUTH_OUTAGE_CLOSEOUT_FOLDER: ("approval.json", "hexalith-rancher-auth-outage-closeout"),
    RUNNING_RESTORE_FOLDER: ("restore-qualification.json", "hexalith-rancher-running-restore"),
    STORY_428_CLOSEOUT_FOLDER: ("decision.json", "hexalith-rancher-story-4-28-closeout"),
}

# Signed folders whose committed SHA256SUMS ledger includes result.json directly.
# (P1 and P4 pre-execution ledgers covered decision.json+.sig and their result.json files
# are bound by downstream signed P2/P5 prerequisitesSha256; P2 final result.json is bound
# by P2_FINAL_RESULT_SHA256.)
SIGNED_FOLDERS_REQUIRING_RESULT_IN_LEDGER = frozenset({
    "s428-stage-p5-auth-20261206",
    "s428-stage-p6-import-20261206",
    "s428-stage-p7a-native-cert-20261206",
    "s428-stage-p7b-legacy-cleanup-20261206",
    "s428-stage-p8-backup-restore-20261206",
    "s428-rancher-denial-public-20261207t143656z",
    "s428-rancher-denial-private-20261207t160037z",
    "s428-rancher-admin-20261207t175214z",
    PRESERVATION_CLOSEOUT_FOLDER,
    AUTH_OUTAGE_CLOSEOUT_FOLDER,
})

STAGE_RESULT_FOLDERS = (
    "s428-stage-p1-kubelet-20261206",
    "s428-stage-p2-vm-20261206",
    "s428-stage-p4-install-20261206",
    "s428-stage-p5-auth-20261206",
    "s428-stage-p6-import-20261206",
    "s428-stage-p7a-native-cert-20261206",
    "s428-stage-p7b-legacy-cleanup-20261206",
    "s428-stage-p8-backup-restore-20261206",
)

DEC7_ACCESS_FOLDERS = (
    "s428-rancher-denial-public-20261207t143656z",
    "s428-rancher-denial-private-20261207t160037z",
    "s428-rancher-admin-20261207t175214z",
)

EXPECTED_DEC7_VANTAGES: dict[str, str] = {
    "s428-rancher-denial-public-20261207t143656z": "independent-public",
    "s428-rancher-denial-private-20261207t160037z": "private-non-allowlisted",
    "s428-rancher-admin-20261207t175214z": "allowlisted-workstation-administrator",
}

CREDITED_UNSIGNED_LEDGER_FOLDERS: dict[str, frozenset[str]] = {
    "s428-native-closeout-20261206t212549z": frozenset({"result.json", "summary.md"}),
    "s428-management-identity-20261206t230524z": frozenset({"result.json"}),
    "s428-management-inventory-20261206t234610z": frozenset({"result.json", "summary.md"}),
    "s428-rancher-anonymous-20261207t014019z": frozenset({"result.json", "summary.md"}),
    "s428-native-sqlite-lab-20261206": frozenset({"result.json"}),
}

# Signed decision/approval-pinned checkout files that must stay byte-identical to their signed digests
IMMUTABLE_PINNED_CHECKOUT_FILES: tuple[tuple[str, str, str], ...] = (
    ("s428-placement-policy-20261206", "calico_baseline_decision_md", "eng/cluster-management/RANCHER-CALICO-BASELINE-DECISION.md"),
    ("s428-placement-policy-20261206", "placement_assessment_md", "eng/cluster-management/RANCHER-PLACEMENT-ASSESSMENT.md"),
    ("s428-stage-p1-kubelet-20261206", "stage_p1_kubelet_py", "eng/cluster-management/stage_p1_kubelet.py"),
    ("s428-stage-p2-vm-20261206", "stage_p2_vm_py", "eng/cluster-management/stage_p2_vm.py"),
    ("s428-stage-p5-auth-20261206", "stage_p5_runbook_md", "eng/cluster-management/RANCHER-STAGE-P5-AUTH.md"),
    ("s428-stage-p5-auth-20261206", "stage_p5_runner_sh", "eng/cluster-management/run_stage_p5_auth.sh"),
    ("s428-stage-p5-auth-20261206", "node1_nft_keycloak_patch_sh", "eng/cluster-management/patch_node1_nft_keycloak_egress.sh"),
    ("s428-stage-p6-import-20261206", "stage_p6_runbook_md", "eng/cluster-management/RANCHER-STAGE-P6-IMPORT.md"),
    ("s428-stage-p6-import-20261206", "stage_p6_runner_sh", "eng/cluster-management/run_stage_p6_import.sh"),
    ("s428-stage-p7a-native-cert-20261206", "stage_p7a_runbook_md", "eng/cluster-management/RANCHER-STAGE-P7A-NATIVE-CERT.md"),
    ("s428-stage-p7a-native-cert-20261206", "stage_p7a_runner_sh", "eng/cluster-management/run_stage_p7a_native_cert.sh"),
    ("s428-stage-p7b-legacy-cleanup-20261206", "stage_p7b_runbook_md", "eng/cluster-management/RANCHER-STAGE-P7B-LEGACY-CLEANUP.md"),
    ("s428-stage-p7b-legacy-cleanup-20261206", "stage_p7b_runner_sh", "eng/cluster-management/run_stage_p7b_legacy_cleanup.sh"),
    ("s428-stage-p8-backup-restore-20261206", "s3_immutable_backup_py", "eng/cluster-management/s3_immutable_backup.py"),
    ("s428-stage-p8-backup-restore-20261206", "stage_p8_runbook_md", "eng/cluster-management/RANCHER-STAGE-P8-BACKUP-RESTORE.md"),
)

# Dec 7 approval-pinned checkout files (top-level approval fields)
IMMUTABLE_PINNED_APPROVAL_CHECKOUT_FILES: tuple[tuple[str, str, str], ...] = (
    ("s428-rancher-denial-public-20261207t143656z", "entrypointSha256", "eng/cluster-management/rancher_network_denial_capture.py"),
    ("s428-rancher-denial-private-20261207t160037z", "entrypointSha256", "eng/cluster-management/rancher_network_denial_capture.py"),
    ("s428-rancher-admin-20261207t175214z", "entrypointSha256", "eng/cluster-management/rancher_admin_access_capture.py"),
    ("s428-rancher-admin-20261207t175214z", "procedureSha256", "eng/cluster-management/RANCHER-ACCESS-CLOSEOUT-ATTEMPT.md"),
    (CLOSEOUT_DISPOSITION_FOLDER, "procedureSha256", "eng/cluster-management/RANCHER-CLOSEOUT-DISPOSITION.md"),
    (PRESERVATION_CLOSEOUT_FOLDER, "entrypointSha256", "eng/cluster-management/rancher_preservation_closeout_capture.py"),
    (PRESERVATION_CLOSEOUT_FOLDER, "procedureSha256", "eng/cluster-management/RANCHER-PRESERVATION-CLOSEOUT-ATTEMPT.md"),
    (AUTH_OUTAGE_CLOSEOUT_FOLDER, "entrypointSha256", "eng/cluster-management/rancher_auth_outage_closeout_capture.py"),
    (AUTH_OUTAGE_CLOSEOUT_FOLDER, "procedureSha256", "eng/cluster-management/RANCHER-AUTH-OUTAGE-CLOSEOUT-ATTEMPT.md"),
    (RUNNING_RESTORE_FOLDER, "procedureSha256", "eng/cluster-management/RANCHER-SUCCESSOR-QUALIFICATION.md"),
    (RUNNING_RESTORE_FOLDER, "recoveryRunbookSha256", "eng/cluster-management/RANCHER-RECOVERY.md"),
    (STORY_428_CLOSEOUT_FOLDER, "procedureSha256", "eng/cluster-management/RANCHER-STORY-4-28-CLOSEOUT.md"),
)

# Calico baseline decision evidenceSha256 committed files (relative to evidence_dir, except whisker_dns_timeout_py in repo_root)
CALICO_BASELINE_EVIDENCE_FILES: tuple[tuple[str, str], ...] = (
    ("4_28_native_summary_md", "s428-native-20261205t072931z/summary.md"),
    ("4_28_calico_followup_summary_md", "s428-calico-20261205t074752985310z/summary.md"),
    ("4_28_calico_order_summary_md", "s428-calico-order-20261205t083342z/summary.md"),
    ("4_28_calico_port_peer_review_md", "s428-calico-order-20261205t083342z/port-and-peer-review.md"),
    ("4_28_whisker_dns_proposal_md", "s428-calico-order-20261205t083342z/whisker-dns-proposal.md"),
    ("4_28_whisker_transport_summary_md", "s428-whisker-dig-timeout-20261205t161002832230z/summary.md"),
)

# Decision-pinned checkout files with post-decision updates reconciled in closeout-evidence-review.md
RECONCILED_EVOLVED_CHECKOUT_FILES: tuple[tuple[str, str, str], ...] = (
    ("s428-stage-p1-kubelet-20261206", "placement_decision_md", "eng/cluster-management/RANCHER-PLACEMENT-DECISION.md"),
    ("s428-stage-p8-backup-restore-20261206", "stage_p8_runner_sh", "eng/cluster-management/run_stage_p8_backup_restore.sh"),
    ("s428-stage-p8-backup-restore-20261206", "authority_lineage_py", "eng/cluster-management/authority_lineage.py"),
)

# Approval-pinned checkout files (top-level approval fields) with post-approval updates reconciled in closeout-evidence-review.md
RECONCILED_EVOLVED_APPROVAL_CHECKOUT_FILES: tuple[tuple[str, str, str], ...] = (
    ("s428-rancher-denial-public-20261207t143656z", "procedureSha256", "eng/cluster-management/RANCHER-ACCESS-CLOSEOUT-ATTEMPT.md"),
    ("s428-rancher-denial-private-20261207t160037z", "procedureSha256", "eng/cluster-management/RANCHER-ACCESS-CLOSEOUT-ATTEMPT.md"),
)

# Credited unsigned capture-receipt checkout files that must stay byte-identical to their bound digests
IMMUTABLE_PINNED_CAPTURE_CHECKOUT_FILES: tuple[tuple[str, str | None, str, str], ...] = (
    ("s428-management-identity-20261206t230524z", None, "procedureSha256", "eng/cluster-management/rancher_management_identity.py"),
    ("s428-management-inventory-20261206t234610z", "bindings", "procedureSha256", "eng/cluster-management/RANCHER-MANAGEMENT-INVENTORY-ATTEMPT.md"),
    ("s428-management-inventory-20261206t234610z", "bindings", "entrypointSha256", "eng/cluster-management/rancher_management_capture.py"),
    ("s428-rancher-anonymous-20261207t014019z", "bindings", "entrypointSha256", "eng/cluster-management/rancher_anonymous_access_capture.py"),
)

# Credited unsigned capture-receipt checkout files with post-capture updates reconciled in closeout-evidence-review.md
RECONCILED_EVOLVED_CAPTURE_CHECKOUT_FILES: tuple[tuple[str, str | None, str, str], ...] = (
    ("s428-native-closeout-20261206t212549z", "bindings", "procedureSha256", "eng/cluster-management/RANCHER-CLOSEOUT-ATTEMPT.md"),
    ("s428-rancher-anonymous-20261207t014019z", "bindings", "procedureSha256", "eng/cluster-management/RANCHER-ACCESS-CLOSEOUT-ATTEMPT.md"),
)

UID_RECEIPT_DIRS = (
    "s428-stage-p1-kubelet-20261206",
    "s428-stage-p2-vm-20261206",
    "s428-stage-p6-import-20261206",
    "s428-stage-p7a-native-cert-20261206",
    "s428-stage-p7b-legacy-cleanup-20261206",
    "s428-stage-p8-backup-restore-20261206",
    "s428-native-closeout-20261206t212549z",
    "s428-rancher-admin-20261207t175214z",
    PRESERVATION_CLOSEOUT_FOLDER,
    AUTH_OUTAGE_CLOSEOUT_FOLDER,
    RUNNING_RESTORE_FOLDER,
)

GOVERNANCE_DOCS = (
    PLAN_DOC,
    HERE / "RANCHER.md",
    HERE / "RANCHER-RECOVERY.md",
    HERE / "RANCHER-ACCESS-CLOSEOUT-ATTEMPT.md",
    HERE / "RANCHER-AUTH-OUTAGE-CLOSEOUT-ATTEMPT.md",
    HERE / "RANCHER-CLOSEOUT-DISPOSITION.md",
    HERE / "RANCHER-PRESERVATION-CLOSEOUT-ATTEMPT.md",
    HERE / "RANCHER-RUNNING-RESTORE-ATTEMPT.md",
    HERE / "RANCHER-STORY-4-28-CLOSEOUT.md",
    HERE / "RANCHER-SUCCESSOR-QUALIFICATION.md",
    EVIDENCE_428 / "closeout-evidence-review.md",
    EVIDENCE_428 / "closeout-readiness.md",
    EVIDENCE_428 / "management-image-archive-reconciliation.md",
)

OFFLINE_DECISION_FOLDERS = frozenset({
    "s428-calico-baseline-20261206",
    "s428-placement-policy-20261206",
    "s428-stage-p3-artifacts-20261206",
})

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
SHA256_DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
SHA_ROW_RE = re.compile(r"^([0-9a-f]{64})  ([^\s/][^\n]*)$")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_checksum_ledger(ledger_path: Path) -> dict[str, str]:
    require(not ledger_path.parent.is_symlink(), f"symlink-in-checksum-ledger-dir:{ledger_path.parent}")
    require(not ledger_path.is_symlink(), f"symlink-in-checksum-ledger:{ledger_path}")
    require(ledger_path.is_file(), f"missing-checksum-ledger:{ledger_path}")
    base_dir = ledger_path.parent.resolve()
    lines = [ln for ln in ledger_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    require(len(lines) > 0, f"empty-checksum-ledger:{ledger_path}")
    entries: dict[str, str] = {}
    for line in lines:
        m = SHA_ROW_RE.fullmatch(line)
        require(m is not None, f"malformed-checksum-row:{ledger_path.parent.name}")
        expected_hex, rel_name = m.groups()
        rel_path = Path(rel_name)
        require(
            rel_name not in entries
            and not rel_path.is_absolute()
            and ".." not in rel_path.parts,
            f"invalid-or-duplicate-ledger-entry:{ledger_path.parent.name}:{rel_name}",
        )
        cur = ledger_path.parent
        for part in rel_path.parts:
            cur = cur / part
            require(
                not cur.is_symlink(),
                f"symlink-in-checksummed-file:{ledger_path.parent.name}/{rel_name}",
            )
        target = ledger_path.parent / rel_path
        require(target.is_file(), f"missing-checksummed-file:{ledger_path.parent.name}/{rel_name}")
        require(
            target.resolve().is_relative_to(base_dir),
            f"checksummed-file-escapes-ledger-dir:{ledger_path.parent.name}/{rel_name}",
        )
        actual = sha256_file(target)
        require(actual == expected_hex,
                f"checksum-mismatch:{ledger_path.parent.name}/{rel_name}")
        entries[rel_name] = actual
    return entries


def verify_predecessors(
    *,
    hop2_dir: Path = HOP2_DIR,
    retire_dir: Path = RETIRE_DIR,
) -> dict[str, Any]:
    hop2_entries = verify_checksum_ledger(hop2_dir / "SHA256SUMS")
    require("summary.md" in hop2_entries and "summary.md.sig" in hop2_entries,
            "hop2-ledger-missing-signed-files")
    hop2_raw = (hop2_dir / "summary.md").read_bytes()
    hop2_fp = verify_detached_signature(
        hop2_raw,
        (hop2_dir / "summary.md.sig").read_text(encoding="ascii"),
        principal=DEFAULT_PRINCIPAL,
        pinned_fp=DEFAULT_PINNED_FP,
        namespace="hexalith-upgrade",
    )
    require(HOP2_PVC_DIGEST in hop2_raw.decode("utf-8"), "hop2-pvc-digest-missing")

    retire_entries = verify_checksum_ledger(retire_dir / "SHA256SUMS")
    require("result.json" in retire_entries and "result.json.sig" in retire_entries,
            "retirement-ledger-missing-signed-files")
    retire_raw = (retire_dir / "result.json").read_bytes()
    retire_fp = verify_detached_signature(
        retire_raw,
        (retire_dir / "result.json.sig").read_text(encoding="ascii"),
        principal=DEFAULT_PRINCIPAL,
        pinned_fp=DEFAULT_PINNED_FP,
        namespace="hexalith-retirement",
    )
    retire_doc = _require_dict(
        json.loads(
            retire_raw.decode("utf-8"),
            object_pairs_hook=no_duplicates,
            parse_constant=_reject_json_constant,
        ),
        "retirement-result-not-object",
    )
    retire_outcome = _require_dict(retire_doc.get("outcome"), "retirement-missing-outcome")
    retained_objects = retire_outcome.get("retainedObjects")
    require(isinstance(retained_objects, list), "retirement-missing-retained-objects")
    active_authority_uids: list[str] = []
    for item in retained_objects:
        if isinstance(item, dict) and item.get("disposition") == "active-authority-for-4.28":
            uid = item.get("uid")
            require(isinstance(uid, str) and bool(uid), "retirement-invalid-active-authority-uid")
            active_authority_uids.append(uid)
    require(
        len(active_authority_uids) == len(LEGACY_UIDS)
        and set(active_authority_uids) == set(LEGACY_UIDS),
        "retirement-active-authority-uids-mismatch",
    )

    return {
        "hop2": {
            "verified": True,
            "namespace": "hexalith-upgrade",
            "signerFingerprint": hop2_fp,
            "ledgerFiles": len(hop2_entries),
        },
        "retirement": {
            "verified": True,
            "namespace": "hexalith-retirement",
            "signerFingerprint": retire_fp,
            "ledgerFiles": len(retire_entries),
            "retainedLegacyUidsVerified": len(LEGACY_UIDS),
        },
    }


def _require_dict(value: Any, code: str) -> dict[str, Any]:
    require(isinstance(value, dict), code)
    return value


def _reject_json_constant(value: str) -> Any:
    raise BindingError(f"non-finite-json-constant:{value}")


def _load_json(path: Path) -> dict[str, Any]:
    parsed = json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=no_duplicates,
        parse_constant=_reject_json_constant,
    )
    return _require_dict(parsed, f"json-root-not-object:{path.name}")


def _verify_structured_workload_uids(evidence_dir: Path) -> None:
    p1 = _load_json(evidence_dir / "s428-stage-p1-kubelet-20261206/result.json")
    require(
        p1.get("kubeSystemUid") == WORKLOAD_KUBE_SYSTEM_UID,
        "workload-uid-mismatch:s428-stage-p1-kubelet-20261206",
    )
    p2 = _load_json(evidence_dir / "s428-stage-p2-vm-20261206/result.json")
    require(
        p2.get("kubeSystemUid") == WORKLOAD_KUBE_SYSTEM_UID,
        "workload-uid-mismatch:s428-stage-p2-vm-20261206",
    )
    p6 = _load_json(evidence_dir / "s428-stage-p6-import-20261206/result.json")
    p6_import = _require_dict(p6.get("rancherImport"), "workload-uid-mismatch:s428-stage-p6-import-20261206")
    p6_pres = _require_dict(p6.get("downstreamPreservation"), "workload-uid-mismatch:s428-stage-p6-import-20261206")
    require(
        p6_import.get("rancherProxyKubeSystemUid") == WORKLOAD_KUBE_SYSTEM_UID
        and p6_pres.get("kubeSystemUid") == WORKLOAD_KUBE_SYSTEM_UID,
        "workload-uid-mismatch:s428-stage-p6-import-20261206",
    )
    p7a = _load_json(evidence_dir / "s428-stage-p7a-native-cert-20261206/result.json")
    p7a_proof = _require_dict(
        p7a.get("directNativeAdministrationProof"),
        "workload-uid-mismatch:s428-stage-p7a-native-cert-20261206",
    )
    require(
        p7a_proof.get("kubeSystemUid") == WORKLOAD_KUBE_SYSTEM_UID,
        "workload-uid-mismatch:s428-stage-p7a-native-cert-20261206",
    )
    p7b = _load_json(evidence_dir / "s428-stage-p7b-legacy-cleanup-20261206/result.json")
    p7b_verified = _require_dict(
        p7b.get("replacementNativeAdminVerified"),
        "workload-uid-mismatch:s428-stage-p7b-legacy-cleanup-20261206",
    )
    require(
        p7b_verified.get("kubeSystemUid") == WORKLOAD_KUBE_SYSTEM_UID,
        "workload-uid-mismatch:s428-stage-p7b-legacy-cleanup-20261206",
    )
    p8 = _load_json(evidence_dir / "s428-stage-p8-backup-restore-20261206/result.json")
    p8_cont = _require_dict(
        p8.get("independentNativeContinuity"),
        "workload-uid-mismatch:s428-stage-p8-backup-restore-20261206",
    )
    require(
        p8_cont.get("kubeSystemUid") == WORKLOAD_KUBE_SYSTEM_UID,
        "workload-uid-mismatch:s428-stage-p8-backup-restore-20261206",
    )
    nc = _load_json(evidence_dir / "s428-native-closeout-20261206t212549z/result.json")
    nc_access = _require_dict(
        nc.get("nativeAccess"),
        "workload-uid-mismatch:s428-native-closeout-20261206t212549z",
    )
    require(
        nc_access.get("verifiedClusterUid") == WORKLOAD_KUBE_SYSTEM_UID,
        "workload-uid-mismatch:s428-native-closeout-20261206t212549z",
    )
    adm = _load_json(evidence_dir / "s428-rancher-admin-20261207t175214z/result.json")
    outcomes = adm.get("outcomes")
    require(
        isinstance(outcomes, list)
        and len(outcomes) >= 3
        and isinstance(outcomes[2], dict)
        and outcomes[2].get("kubeSystemUid") == WORKLOAD_KUBE_SYSTEM_UID,
        "workload-uid-mismatch:s428-rancher-admin-20261207t175214z",
    )
    pres = _load_json(evidence_dir / PRESERVATION_CLOSEOUT_FOLDER / "result.json")
    require(
        pres.get("verifiedWorkloadKubeSystemUid") == WORKLOAD_KUBE_SYSTEM_UID,
        f"workload-uid-mismatch:{PRESERVATION_CLOSEOUT_FOLDER}",
    )
    ao = _load_json(evidence_dir / AUTH_OUTAGE_CLOSEOUT_FOLDER / "result.json")
    require(
        ao.get("verifiedWorkloadKubeSystemUid") == WORKLOAD_KUBE_SYSTEM_UID,
        f"workload-uid-mismatch:{AUTH_OUTAGE_CLOSEOUT_FOLDER}",
    )
    rr = _load_json(evidence_dir / RUNNING_RESTORE_FOLDER / "restore-qualification.json")
    rr_p5 = _require_dict(rr.get("phase5NativeContinuityAndFinalFence"), f"workload-uid-mismatch:{RUNNING_RESTORE_FOLDER}")
    require(
        rr_p5.get("directWorkloadKubeSystemUid") == WORKLOAD_KUBE_SYSTEM_UID,
        f"workload-uid-mismatch:{RUNNING_RESTORE_FOLDER}",
    )


def _parse_utc(value: Any, code: str) -> dt.datetime:
    require(isinstance(value, str) and bool(value.strip()), code)
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise BindingError(code) from exc
    require(parsed.tzinfo is not None, code)
    return parsed.astimezone(dt.timezone.utc)


def _verify_dec7_outcomes(access_dir: str, rec: dict[str, Any]) -> None:
    if access_dir in (
        "s428-rancher-denial-public-20261207t143656z",
        "s428-rancher-denial-private-20261207t160037z",
    ):
        require(
            type(rec.get("mutations")) is int
            and rec.get("mutations") == 0
            and rec.get("sentCredentials") is False,
            f"unexpected-denial-posture:{access_dir}",
        )
        pos = _require_dict(rec.get("positiveControl"), f"missing-positive-control:{access_dir}")
        require(
            pos.get("passed") is True
            and type(pos.get("httpStatus")) is int
            and pos.get("httpStatus") == 200
            and pos.get("tlsOutcome") == "verified-system-ca",
            f"denial-positive-control-failed:{access_dir}",
        )
        tgt = _require_dict(rec.get("targetOutcome"), f"missing-target-outcome:{access_dir}")
        require(
            tgt.get("denialEstablished") is True
            and tgt.get("dnsOutcome") == "nxdomain"
            and tgt.get("targetHttpAttempted") is False
            and type(tgt.get("targetHttpRequests")) is int
            and tgt.get("targetHttpRequests") == 0,
            f"denial-target-outcome-failed:{access_dir}",
        )
        if access_dir == "s428-rancher-denial-public-20261207t143656z":
            require(
                rec.get("independentPublicVantageTested") is True,
                f"public-vantage-flag-missing:{access_dir}",
            )
        else:
            vnet = _require_dict(rec.get("vantageNetworkCheck"), f"missing-vantage-network-check:{access_dir}")
            require(
                rec.get("privateNonAllowlistedVantageTested") is True
                and vnet.get("privateRfc1918") is True
                and vnet.get("outsideAllowlistedLan") is True,
                f"private-vantage-check-failed:{access_dir}",
            )
    elif access_dir == "s428-rancher-admin-20261207t175214z":
        require(
            type(rec.get("mutations")) is int
            and rec.get("mutations") == 0
            and type(rec.get("requests")) is int
            and rec.get("requests") == 3
            and rec.get("verifiedPrivateCaAndHostname") is True
            and type(rec.get("windowsCurrentUserRootMatchCount")) is int
            and rec.get("windowsCurrentUserRootMatchCount") == 1
            and type(rec.get("windowsLocalMachineRootMatchCount")) is int
            and rec.get("windowsLocalMachineRootMatchCount") == 0
            and rec.get("exportedCredentials") is False
            and rec.get("proxySuccessIsNotNativeAccessProof") is True,
            f"admin-access-posture-failed:{access_dir}",
        )
        tls = _require_dict(rec.get("tlsHandshake"), f"missing-admin-tls-handshake:{access_dir}")
        require(
            tls.get("verifiedPrivateCaAndHostname") is True and tls.get("tlsVersion") == "TLSv1.3",
            f"admin-tls-handshake-failed:{access_dir}",
        )
        mfa = _require_dict(rec.get("browserMfa"), f"missing-admin-browser-mfa:{access_dir}")
        require(
            mfa.get("keycloakMfaCompleted") is True
            and type(mfa.get("administrativeMutations")) is int
            and mfa.get("administrativeMutations") == 0,
            f"admin-browser-mfa-failed:{access_dir}",
        )
        outcomes = rec.get("outcomes")
        require(isinstance(outcomes, list) and len(outcomes) == 3, f"admin-outcomes-count-failed:{access_dir}")
        expected_paths = (
            "/v3/clusters/c-ncwst",
            "/v3/clusters/c-ncwst/nodes",
            "/k8s/clusters/c-ncwst/api/v1/namespaces/kube-system",
        )
        for row, exp_path in zip(outcomes, expected_paths):
            row_d = _require_dict(row, f"admin-outcome-row-invalid:{access_dir}")
            require(
                row_d.get("path") == exp_path
                and type(row_d.get("httpStatus")) is int
                and row_d.get("httpStatus") == 200,
                f"admin-outcome-http-failed:{access_dir}:{exp_path}",
            )
            if exp_path == "/k8s/clusters/c-ncwst/api/v1/namespaces/kube-system":
                require(
                    row_d.get("kubeSystemUid") == WORKLOAD_KUBE_SYSTEM_UID,
                    f"admin-proxy-uid-mismatch:{access_dir}",
                )


def _verify_credited_offline_evidence(evidence_dir: Path) -> None:
    # 0. Signed native workload closeout preservation and read-only posture
    nc = _load_json(evidence_dir / "s428-native-closeout-20261206t212549z/result.json")
    nc_req = _require_dict(nc.get("requests"), "credited-native-closeout-failed")
    nc_sto = _require_dict(nc.get("storage"), "credited-native-closeout-failed")
    nc_acc = _require_dict(nc.get("nativeAccess"), "credited-native-closeout-failed")
    nc_diff = _require_dict(nc.get("namespaceAndWorkloadDiff"), "credited-native-closeout-failed")
    nc_p6 = _require_dict(nc.get("p6Additions"), "credited-native-closeout-failed")
    nc_ready = _require_dict(nc.get("workloadReadiness"), "credited-native-closeout-failed")
    nc_unready = _require_dict(nc_ready.get("unreadyControllers"), "credited-native-closeout-failed")
    require(
        nc.get("attemptId") == "s428-native-closeout-20261206t212549z"
        and nc.get("story") == "4.28"
        and nc.get("status") == "captured-with-open-findings"
        and type(nc_req.get("mutations")) is int
        and nc_req.get("mutations") == 0
        and type(nc_req.get("sshConnections")) is int
        and nc_req.get("sshConnections") == 0
        and type(nc_sto.get("boundClaims")) is int
        and nc_sto.get("boundClaims") == 28
        and nc_sto.get("erasedRunnerStorageAbsent") is True
        and nc_sto.get("hop2StorageDigestReproduced") is True
        and nc_sto.get("reconstructedHop2Digest") == HOP2_PVC_DIGEST
        and type(nc_acc.get("anonymousHttp")) is int
        and nc_acc.get("anonymousHttp") == 403
        and nc_acc.get("historicalLegacyClusterAdminBindingAbsent") is True
        and nc_acc.get("namedBindingMatchesP7A") is True
        and nc_acc.get("namedBindingOnlyDirectReferenceInObservedRbac") is True
        and nc_acc.get("readySchedulableWithoutPressure") is True
        and nc_acc.get("verifiedClusterUid") == WORKLOAD_KUBE_SYSTEM_UID
        and nc_p6.get("changedPreExistingPodTemplatesAnnotationOnly") is True
        and nc_p6.get("crdAndWebhookAdditionNamesMatchP6") is True
        and nc_p6.get("namespaceAdditionsRecordedByP6Found") is True
        and type(nc_unready.get("daemonSets")) is int
        and nc_unready.get("daemonSets") == 0
        and type(nc_unready.get("deployments")) is int
        and nc_unready.get("deployments") == 0
        and type(nc_unready.get("statefulSets")) is int
        and nc_unready.get("statefulSets") == 0,
        "credited-native-closeout-failed",
    )
    for diff_key in (
        "namespaces",
        "kubernetesNetworkPolicies",
        "calicoNetworkPolicies",
        "calicoGlobalPolicies",
        "calicoTiers",
        "persistentVolumeClaims",
        "persistentVolumes",
        "storageClasses",
        "statefulSets",
        "cronJobs",
        "apiServices",
        "customResourceDefinitions",
        "mutatingWebhooks",
        "validatingWebhooks",
    ):
        row = _require_dict(nc_diff.get(diff_key), f"credited-native-closeout-diff-failed:{diff_key}")
        require(
            type(row.get("changed")) is int
            and row.get("changed") == 0
            and type(row.get("removed")) is int
            and row.get("removed") == 0
            and type(row.get("replaced")) is int
            and row.get("replaced") == 0,
            f"credited-native-closeout-diff-failed:{diff_key}",
        )
    for diff_key in ("daemonSets", "deployments"):
        row = _require_dict(nc_diff.get(diff_key), f"credited-native-closeout-diff-failed:{diff_key}")
        require(
            type(row.get("removed")) is int
            and row.get("removed") == 0
            and type(row.get("replaced")) is int
            and row.get("replaced") == 0,
            f"credited-native-closeout-diff-failed:{diff_key}",
        )
    api_svcs = _require_dict(nc_diff.get("apiServices"), "credited-native-closeout-diff-failed:apiServices")
    require(
        type(api_svcs.get("added")) is int and api_svcs.get("added") == 8,
        "credited-native-closeout-diff-failed:apiServices",
    )

    # 1. Allowlisted anonymous 401/403 refusal
    anon = _load_json(evidence_dir / "s428-rancher-anonymous-20261207t014019z/result.json")
    require(
        anon.get("status") == "captured-and-verified"
        and type(anon.get("mutations")) is int
        and anon.get("mutations") == 0
        and anon.get("sentCredentials") is False
        and anon.get("verifiedPrivateCaAndHostname") is True
        and anon.get("acceptanceGranted") is False,
        "credited-anonymous-posture-failed",
    )
    anon_outcomes = anon.get("outcomes")
    require(isinstance(anon_outcomes, list) and len(anon_outcomes) == 3, "credited-anonymous-outcomes-invalid")
    by_surface = {
        _require_dict(row, "credited-anonymous-outcome-row-invalid").get("surface"): row
        for row in anon_outcomes
    }
    clusters_row = _require_dict(by_surface.get("private-rancher-clusters-api"), "credited-anonymous-clusters-missing")
    proxy_row = _require_dict(by_surface.get("imported-workload-proxy"), "credited-anonymous-proxy-missing")
    require(
        type(clusters_row.get("httpStatus")) is int
        and clusters_row.get("httpStatus") == 401
        and clusters_row.get("classification") == "anonymous-denied"
        and type(proxy_row.get("httpStatus")) is int
        and proxy_row.get("httpStatus") == 403
        and proxy_row.get("classification") == "anonymous-denied",
        "credited-anonymous-denial-failed",
    )

    # 2. Signed management K3s identity observation (precondition for management inventory)
    mgmt_id = _load_json(evidence_dir / "s428-management-identity-20261206t230524z/result.json")
    require(
        mgmt_id.get("status") == "observed"
        and mgmt_id.get("scope") == "management-k3s-kube-system-identity-only"
        and type(mgmt_id.get("httpStatus")) is int
        and mgmt_id.get("httpStatus") == 200
        and mgmt_id.get("verifiedDirectTls") is True
        and mgmt_id.get("distinctFromWorkloadCluster") is True
        and mgmt_id.get("remoteMutationRun") is False
        and mgmt_id.get("independentEncryptedReceiptReadback") is True,
        "credited-management-identity-failed",
    )

    # 3. Signed management inventory (0 Plan, 0 GitRepo, 0 HelmOp)
    mgmt_path = evidence_dir / "s428-management-inventory-20261206t234610z/result.json"
    mgmt = _load_json(mgmt_path)
    reconcilers = _require_dict(mgmt.get("reconcilers"), "credited-management-reconcilers-missing")
    require(
        mgmt.get("status") == "captured-and-replayed"
        and type(mgmt.get("mutations")) is int
        and mgmt.get("mutations") == 0
        and mgmt.get("verifiedDirectTls") is True
        and mgmt.get("matchedPriorManagementIdentity") is True
        and mgmt.get("acceptanceGranted") is False
        and reconcilers.get("continuousDeliverySpecValue") is False
        and type(reconcilers.get("plans")) is int
        and reconcilers.get("plans") == 0
        and type(reconcilers.get("gitRepos")) is int
        and reconcilers.get("gitRepos") == 0
        and type(reconcilers.get("helmOps")) is int
        and reconcilers.get("helmOps") == 0
        and reconcilers.get("bundleNamesMatchP6") is True,
        "credited-management-inventory-failed",
    )

    # 3. Synthetic pinned-binary K3s SQLite restore lab
    lab = _load_json(evidence_dir / "s428-native-sqlite-lab-20261206/result.json")
    require(
        lab.get("status") == "passed"
        and lab.get("scope") == "synthetic-native-k3s-sqlite-only"
        and lab.get("restoredApiReady") is True
        and lab.get("restoredCanaryUidAndDataMatched") is True
        and lab.get("restoredCaMatched") is True
        and type(lab.get("preCutSyntheticGrantHttp")) is int
        and lab.get("preCutSyntheticGrantHttp") == 200
        and type(lab.get("postCutSyntheticRevocationHttp")) is int
        and lab.get("postCutSyntheticRevocationHttp") == 403
        and lab.get("externalRouteAbsent") is True
        and lab.get("rancherStarted") is False
        and lab.get("productionInputsUsed") is False,
        "credited-sqlite-lab-failed",
    )

    # 4. Management image archive reconciliation
    rec_img = _load_json(evidence_dir / "management-image-archive-reconciliation.json")
    p6_wh = _require_dict(rec_img.get("p6WorkloadWebhook"), "credited-image-reconciliation-webhook-missing")
    obs = rec_img.get("observations")
    require(
        rec_img.get("status") == "image-content-bindings-verified"
        and rec_img.get("managementCaptureResultSha256") == sha256_file(mgmt_path)
        and type(rec_img.get("managementArchiveManifestMatches")) is int
        and rec_img.get("managementArchiveManifestMatches") == 9
        and type(rec_img.get("managementConfigOnlyMatches")) is int
        and rec_img.get("managementConfigOnlyMatches") == 1
        and type(rec_img.get("signedP3AndP4ArchiveMatches")) is int
        and rec_img.get("signedP3AndP4ArchiveMatches") == 4
        and type(rec_img.get("p4ReceiptOnlyArchiveContentMatches")) is int
        and rec_img.get("p4ReceiptOnlyArchiveContentMatches") == 5
        and rec_img.get("acceptanceGranted") is False
        and p6_wh.get("scanBinding") == "exact-runtime-index"
        and isinstance(obs, list)
        and len(obs) == 10
        and all(isinstance(row, dict) and row.get("status") == "verified" for row in obs)
        and any(
            row.get("repository") == "rancher/cluster-api-controller"
            and row.get("runtimeBinding") == "runtime-config-id-only"
            for row in obs
        ),
        "credited-image-reconciliation-failed",
    )

    # 5. Stage P3 signed artifact ledger (14 pinned amd64 images + tuple)
    p3_ledger = _load_json(evidence_dir / "s428-stage-p3-artifacts-20261206/artifact-ledger.json")
    p3_tuple = _require_dict(p3_ledger.get("tuple"), "credited-p3-ledger-tuple-missing")
    p3_images = p3_ledger.get("images")
    seen_p3_keys: set[str] = set()
    images_valid = isinstance(p3_images, list) and len(p3_images) == 14
    if images_valid:
        for row in p3_images:
            if not isinstance(row, dict):
                images_valid = False
                break
            key = row.get("key")
            idx_dig = row.get("indexDigest")
            amd_dig = row.get("amd64Digest")
            sbom_sha = row.get("sbomSha256")
            scan_sha = row.get("vulnScanSha256")
            if (
                not isinstance(key, str)
                or not key.strip()
                or key in seen_p3_keys
                or not isinstance(idx_dig, str)
                or not SHA256_DIGEST_RE.fullmatch(idx_dig)
                or not isinstance(amd_dig, str)
                or not SHA256_DIGEST_RE.fullmatch(amd_dig)
                or not isinstance(sbom_sha, str)
                or not HEX64_RE.fullmatch(sbom_sha)
                or not isinstance(scan_sha, str)
                or not HEX64_RE.fullmatch(scan_sha)
            ):
                images_valid = False
                break
            seen_p3_keys.add(key)
    require(
        type(p3_ledger.get("schemaVersion")) is int
        and p3_ledger.get("schemaVersion") == 1
        and p3_ledger.get("story") == "4.28"
        and p3_ledger.get("stage") == "P3"
        and p3_tuple.get("rancherEdition") == "Community"
        and p3_tuple.get("rancherVersion") == "v2.16.0"
        and p3_tuple.get("k3sVersion") == "v1.36.7+k3s1"
        and p3_tuple.get("k3sDatastore") == "sqlite-single-node"
        and p3_tuple.get("backupOperatorChartVersion") == "111.0.0+up12.0.0"
        and p3_tuple.get("helmVersion") == "v3.22.1"
        and images_valid,
        "credited-p3-artifact-ledger-failed",
    )

    # 6. Offline artifact replay summary (P3/P4 bundle and scan verification)
    replay = _load_json(evidence_dir / "offline-artifact-replay.json")
    replay_p6 = replay.get("p6Observations")
    replay_holds = replay.get("holds")
    require(
        replay.get("status") == "retained-subset-checked"
        and type(replay.get("bundleFilesMatchedSignedManifest")) is int
        and replay.get("bundleFilesMatchedSignedManifest") == 12
        and type(replay.get("bundleFilesAlsoMatchedP3")) is int
        and replay.get("bundleFilesAlsoMatchedP3") == 5
        and type(replay.get("p3ScanPairsMatchedSignedLedger")) is int
        and replay.get("p3ScanPairsMatchedSignedLedger") == 14
        and type(replay.get("p4ScanPairsMatchedReceipt")) is int
        and replay.get("p4ScanPairsMatchedReceipt") == 5
        and isinstance(replay_p6, list)
        and len(replay_p6) == 3
        and isinstance(replay_holds, list)
        and "story-4.28-acceptance" in replay_holds,
        "credited-offline-artifact-replay-failed",
    )


def _verify_stage_outcomes(
    evidence_dir: Path,
    signed_decisions: dict[str, dict[str, Any]],
) -> None:
    # Stage P1: node1 kubelet reservation and shared-root disk-eviction headroom
    p1 = _load_json(evidence_dir / "s428-stage-p1-kubelet-20261206/result.json")
    p1_dec = signed_decisions["s428-stage-p1-kubelet-20261206"]
    p1_mut = _require_dict(p1_dec.get("authorizedMutation"), "p1-outcome-failed")
    p1_min = _require_dict(p1_mut.get("minPreflightHeadroomPct"), "p1-outcome-failed")
    min_nodefs = p1_min.get("nodefsAvailable")
    min_inodes = p1_min.get("nodefsInodesFree")
    require(
        isinstance(min_nodefs, (int, float))
        and not isinstance(min_nodefs, bool)
        and math.isfinite(float(min_nodefs))
        and 0.0 < float(min_nodefs) <= 100.0
        and isinstance(min_inodes, (int, float))
        and not isinstance(min_inodes, bool)
        and math.isfinite(float(min_inodes))
        and 0.0 < float(min_inodes) <= 100.0,
        "p1-outcome-failed",
    )
    p1_headroom = _require_dict(p1.get("preflightHeadroomPct"), "p1-outcome-failed")
    p1_post = _require_dict(p1.get("postcheck"), "p1-outcome-failed")
    nodefs_avail = p1_headroom.get("nodefsAvailable")
    inodes_free = p1_headroom.get("nodefsInodesFree")
    require(
        p1.get("hostName") == "node1"
        and isinstance(nodefs_avail, (int, float))
        and not isinstance(nodefs_avail, bool)
        and math.isfinite(float(nodefs_avail))
        and float(min_nodefs) <= float(nodefs_avail) <= 100.0
        and isinstance(inodes_free, (int, float))
        and not isinstance(inodes_free, bool)
        and math.isfinite(float(inodes_free))
        and float(min_inodes) <= float(inodes_free) <= 100.0
        and p1_post.get("cpuAllocatableAfter") == "25100m"
        and p1_post.get("memoryAllocatableAfter") == "100391007951"
        and p1_post.get("nodeReady") is True
        and p1_post.get("pressureFree") is True
        and type(p1_post.get("boundPvcCount")) is int
        and p1_post.get("boundPvcCount") == 28,
        "p1-outcome-failed",
    )

    # Stage P2: isolated KVM guest, nftables firewall, private DNS, SSH key-only & egress denial
    p2 = _load_json(evidence_dir / "s428-stage-p2-vm-20261206/result.json")
    p2_k8s = _require_dict(p2.get("kubernetesHealth"), "p2-outcome-failed")
    p2_virt = _require_dict(p2.get("hostVirtualization"), "p2-outcome-failed")
    p2_conn = _require_dict(p2.get("connectivityAndDenial"), "p2-outcome-failed")
    require(
        p2.get("hostName") == "node1"
        and p2_k8s.get("nodeReady") is True
        and p2_k8s.get("pressureFree") is True
        and p2_k8s.get("allocatableCpu") == "25100m"
        and p2_k8s.get("allocatableMemoryBytes") == "100391007951"
        and type(p2_k8s.get("boundPvcCount")) is int
        and p2_k8s.get("boundPvcCount") == 28
        and p2_virt.get("domState") == "running"
        and p2_virt.get("netActive") == "yes"
        and p2_virt.get("netAutostart") == "yes"
        and p2_virt.get("nftTableLoaded") is True
        and p2_virt.get("diskFormat") == "qcow2"
        and p2_virt.get("unauthBridgeIpSshBlocked") is True
        and p2_virt.get("authLanIpSshBannerSeen") is True
        and p2_conn.get("directPrivateKeySsh") == "passed"
        and p2_conn.get("passwordSshRefused") == "passed"
        and p2_conn.get("internetEgressDenied") == "passed"
        and p2_conn.get("guestHostname") == "rancher-mgmt"
        and p2_conn.get("guestOsPrettyName") == "Ubuntu 24.04.5 LTS"
        and p2_conn.get("internalDnsFqdnStatus") == "resolved-matches-guest",
        "p2-outcome-failed",
    )

    # Stage P4: airgap K3s/Rancher/Backup install bound to signed target versions and TLS digests
    p4 = _load_json(evidence_dir / "s428-stage-p4-install-20261206/result.json")
    p4_dec = signed_decisions["s428-stage-p4-install-20261206"]
    p4_target = _require_dict(p4_dec.get("target"), "p4-outcome-failed")
    p4_prereqs = _require_dict(p4_dec.get("prerequisitesSha256"), "p4-outcome-failed")
    p4_imgs = p4.get("internalSystemImagesVerifiedAndScanned")
    require(
        p4.get("vmName") == p4_target.get("vmName")
        and p4.get("fqdn") == p4_target.get("fqdn")
        and p4.get("k3sVersion") == p4_target.get("k3sVersion")
        and p4.get("rancherVersion") == p4_target.get("rancherVersion")
        and p4.get("backupOperatorChart") == p4_target.get("backupOperatorChart")
        and p4.get("backupOperatorPullPolicy") == "IfNotPresent"
        and p4.get("helmVersion") == p4_target.get("helmVersion")
        and p4.get("privateCaCrtSha256") == p4_prereqs.get("private_ca_crt")
        and p4.get("serverTlsCrtSha256") == p4_prereqs.get("server_tls_crt")
        and p4.get("httpsPingWithPrivateCa") == "pong"
        and p4.get("independentNativeK3sApiVerified") is True
        and p4.get("downstreamWorkloadClusterUntouched") is True
        and type(p4.get("downstreamBoundPvcCount")) is int
        and p4.get("downstreamBoundPvcCount") == 28
        and isinstance(p4_imgs, list)
        and len(p4_imgs) == 5
        and all(
            isinstance(row, dict)
            and isinstance(row.get("severityCounts"), dict)
            and type(row["severityCounts"].get("CRITICAL")) is int
            and row["severityCounts"].get("CRITICAL") == 0
            and type(row["severityCounts"].get("HIGH")) is int
            and row["severityCounts"].get("HIGH") == 0
            for row in p4_imgs
        ),
        "p4-outcome-failed",
    )

    # Stage P5: restricted Keycloak MFA, local auth hidden/disabled, token revocation, sole-admin, outage drill
    p5 = _load_json(evidence_dir / "s428-stage-p5-auth-20261206/result.json")
    p5_loc = _require_dict(p5.get("localSignInAndRevocation"), "p5-outcome-failed")
    p5_sole = _require_dict(p5_loc.get("soleAdminInvariant"), "p5-outcome-failed")
    p5_rot = _require_dict(p5_loc.get("keycloakTokenRotationRevocation"), "p5-outcome-failed")
    p5_unauth = _require_dict(p5_loc.get("unauthenticatedApiDenials"), "p5-outcome-failed")
    p5_drill = _require_dict(p5.get("keycloakUnavailableDrill"), "p5-outcome-failed")
    p5_outage = _require_dict(p5_drill.get("rancherChecksDuringOutage"), "p5-outcome-failed")
    p5_n1 = _require_dict(p5_drill.get("independentNativeNode1Access"), "p5-outcome-failed")
    p5_mgmt = _require_dict(p5_drill.get("independentNativeMgmtK3sAccess"), "p5-outcome-failed")
    require(
        p5.get("oidcProvider") == "keycloakoidc"
        and p5.get("keycloakMfaFlowOverride") == "Browser with 2FA"
        and p5.get("downstreamWorkloadClusterUntouched") is True
        and p5_loc.get("hideLocalAuthProviderFlagEnabled") is True
        and p5_loc.get("bootstrapLocalAdminDisabled") is True
        and p5_loc.get("publicAuthProvidersFinal") == ["keycloakoidc"]
        and type(p5_loc.get("localApiLoginFinalHttp")) is int
        and p5_loc.get("localApiLoginFinalHttp") == 404
        and type(p5_loc.get("revokedUserLocalTokenCount")) is int
        and p5_loc.get("revokedUserLocalTokenCount") == 9
        and type(p5_loc.get("canaryLocalTokenAfterRevokeHttp")) is int
        and p5_loc.get("canaryLocalTokenAfterRevokeHttp") == 401
        and type(p5_loc.get("remainingUserLocalTokenCount")) is int
        and p5_loc.get("remainingUserLocalTokenCount") == 0
        and p5_loc.get("newLocalUserWebhookDenied") is True
        and type(p5_rot.get("rotatedTokenBeforeRevokeHttp")) is int
        and p5_rot.get("rotatedTokenBeforeRevokeHttp") == 200
        and type(p5_rot.get("rotatedTokenAfterRevokeHttp")) is int
        and p5_rot.get("rotatedTokenAfterRevokeHttp") == 401
        and all(type(v) is int and v == 401 for v in p5_unauth.values())
        and len(p5_unauth) >= 3
        and type(p5_sole.get("enabledHumanUserCount")) is int
        and p5_sole.get("enabledHumanUserCount") == 1
        and type(p5_sole.get("adminGlobalRoleBindingCount")) is int
        and p5_sole.get("adminGlobalRoleBindingCount") == 1
        and p5_sole.get("bootstrapLocalAdminEnabled") is False
        and p5_sole.get("keycloakOidcEnabled") is True
        and p5_sole.get("accessMode") == "restricted"
        and type(p5_sole.get("allowedPrincipalCount")) is int
        and p5_sole.get("allowedPrincipalCount") == 1
        and p5_sole.get("groupSearchEnabled") is False
        and p5_sole.get("deputyPresent") is False
        and p5_drill.get("keycloakUnreachableFromRancherPod") is True
        and type(p5_outage.get("localLoginHttp")) is int
        and p5_outage.get("localLoginHttp") == 404
        and type(p5_outage.get("unauthClustersHttp")) is int
        and p5_outage.get("unauthClustersHttp") == 401
        and p5_n1.get("kubeSystemUid") == WORKLOAD_KUBE_SYSTEM_UID
        and p5_n1.get("nodeReady") is True
        and p5_mgmt.get("nodeReady") is True
        and p5_drill.get("keycloakReachabilityRestored") is True,
        "p5-outcome-failed",
    )

    # Stage P6: generic import active, continuousDelivery disabled, agent verified, preservation projections
    p6 = _load_json(evidence_dir / "s428-stage-p6-import-20261206/result.json")
    p6_dec = signed_decisions["s428-stage-p6-import-20261206"]
    p6_prereqs = _require_dict(
        p6_dec.get("prerequisitesSha256"),
        "p6-outcome-failed",
    )
    p6_target = _require_dict(p6_dec.get("target"), "p6-outcome-failed")
    p6_agent_idx = p6_target.get("rancherAgentApprovedIndexDigest")
    p6_imp = _require_dict(p6.get("rancherImport"), "p6-outcome-failed")
    p6_agent = _require_dict(p6.get("agentVerification"), "p6-outcome-failed")
    p6_pres = _require_dict(p6.get("downstreamPreservation"), "p6-outcome-failed")
    p6_crtbs = p6_imp.get("clusterRoleTemplateBindings")
    require(
        p6.get("manifestSha256") == p6_prereqs.get("stage_p6_import_manifest_yaml")
        and p6_imp.get("state") == "active"
        and p6_imp.get("driver") == "imported"
        and type(p6_imp.get("rancherApiNodesHttp")) is int
        and p6_imp.get("rancherApiNodesHttp") == 200
        and type(p6_imp.get("rancherProxyKubeSystemHttp")) is int
        and p6_imp.get("rancherProxyKubeSystemHttp") == 200
        and p6_imp.get("continuousDeliveryEnabled") is False
        and type(p6_imp.get("fleetGitRepoCount")) is int
        and p6_imp.get("fleetGitRepoCount") == 0
        and type(p6_imp.get("fleetHelmOpCount")) is int
        and p6_imp.get("fleetHelmOpCount") == 0
        and isinstance(p6_crtbs, list)
        and len(p6_crtbs) == 1
        and isinstance(p6_crtbs[0], dict)
        and p6_crtbs[0].get("userId") == "u-bfz73pp7eg"
        and p6_crtbs[0].get("roleTemplateId") == "cluster-owner"
        and p6_crtbs[0].get("groupPrincipalId") is None
        and isinstance(p6_agent_idx, str)
        and p6_agent_idx.startswith("sha256:")
        and isinstance(p6_agent.get("imageID"), str)
        and p6_agent["imageID"].endswith(f"@{p6_agent_idx}")
        and p6_agent.get("matchesStageP3Ac10Digest") is True
        and p6_agent.get("ready") is True
        and p6_pres.get("nodeReady") is True
        and type(p6_pres.get("boundPvcCount")) is int
        and p6_pres.get("boundPvcCount") == 28
        and p6_pres.get("all28PvcsIdentical") is True
        and p6_pres.get("all23PreExistingNamespacesIdentical") is True
        and p6_pres.get("all18K8sNetworkPoliciesIdentical") is True
        and p6_pres.get("all6CalicoNetworkPoliciesIdentical") is True,
        "p6-outcome-failed",
    )

    # Stage P7A (AC11): named one-year cert with no O field, pre-grant & revocation denial, unowned CRB, direct native admin
    p7a = _load_json(evidence_dir / "s428-stage-p7a-native-cert-20261206/result.json")
    p7a_cert = _require_dict(p7a.get("certificate"), "p7a-outcome-failed")
    p7a_pre = _require_dict(p7a.get("preGrantZeroPrivilegeProof"), "p7a-outcome-failed")
    p7a_rev = _require_dict(p7a.get("revocationTestProof"), "p7a-outcome-failed")
    p7a_bind = _require_dict(p7a.get("finalBindingReadback"), "p7a-outcome-failed")
    p7a_role = _require_dict(p7a_bind.get("roleRef"), "p7a-outcome-failed")
    p7a_dir = _require_dict(p7a.get("directNativeAdministrationProof"), "p7a-outcome-failed")
    p7a_subjs = p7a_bind.get("subjects")
    p7a_val_days = p7a_cert.get("validityDays")
    require(
        p7a_cert.get("subject") == "CN=hexalith-admin-jpiquot-20261206"
        and p7a_cert.get("organizationFieldAbsent") is True
        and p7a_cert.get("caVerified") is True
        and isinstance(p7a_val_days, (int, float))
        and not isinstance(p7a_val_days, bool)
        and 364.0 <= float(p7a_val_days) <= 366.0
        and p7a_pre.get("authCanIAll") == "no"
        and p7a_pre.get("getKubeSystemForbidden") is True
        and p7a_rev.get("postDeleteAuthCanIAll") == "no"
        and p7a_rev.get("postDeleteGetKubeSystemForbidden") is True
        and p7a_rev.get("soleAdministrativeGrantProven") is True
        and p7a_bind.get("ownerReferences") is None
        and p7a_role.get("kind") == "ClusterRole"
        and p7a_role.get("name") == "cluster-admin"
        and isinstance(p7a_subjs, list)
        and len(p7a_subjs) == 1
        and isinstance(p7a_subjs[0], dict)
        and p7a_subjs[0].get("kind") == "User"
        and p7a_subjs[0].get("name") == "hexalith-admin-jpiquot-20261206"
        and p7a_bind.get("allMatchingClusterRoleBindings") == [p7a_bind.get("name")]
        and p7a_dir.get("nodeReady") is True
        and type(p7a_dir.get("boundPvcCount")) is int
        and p7a_dir.get("boundPvcCount") == 28
        and p7a_dir.get("authCanIAll") == "yes"
        and p7a_dir.get("independentOfRancherProxy") is True
        and p7a.get("legacyJpiquotObjectsUntouched") is True,
        "p7a-outcome-failed",
    )

    # Stage P7B (AC12): 4 legacy objects + LoginRecord NotFound, 0 dangling grants, legacy cert denied, explicit finalizers, replacement admin
    p7b = _load_json(evidence_dir / "s428-stage-p7b-legacy-cleanup-20261206/result.json")
    p7b_rem = _require_dict(p7b.get("removedObjectsAndLoginRecordReadback"), "p7b-outcome-failed")
    p7b_den = _require_dict(p7b.get("legacyJpiquotCertDeniedAfterCleanup"), "p7b-outcome-failed")
    p7b_rep = _require_dict(p7b.get("replacementNativeAdminVerified"), "p7b-outcome-failed")
    expected_removed_keys = {
        "clusterrolebinding/jpiquot-cluster-admin",
        "globalrolebinding/jpiquot-platform-admin",
        "user/jpiquot",
        "secret/kubesphere-system/kubeconfig-jpiquot",
        "loginrecord/jpiquot-dgjhn",
    }
    expected_finalizers = {
        "finalizers.kubesphere.io/globalrolebindings",
        "finalizers.kubesphere.io/users",
    }
    actual_finalizers = p7b.get("explicitFinalizersRemoved")
    require(
        set(p7b_rem.keys()) == expected_removed_keys
        and all(p7b_rem.get(k) == "NotFound" for k in expected_removed_keys)
        and type(p7b.get("danglingGrantReferencesRemaining")) is int
        and p7b.get("danglingGrantReferencesRemaining") == 0
        and p7b_den.get("authCanIAll") == "no"
        and p7b_den.get("getKubeSystemForbidden") is True
        and isinstance(actual_finalizers, list)
        and len(actual_finalizers) == len(expected_finalizers)
        and set(actual_finalizers) == expected_finalizers
        and p7b_rep.get("commonName") == "hexalith-admin-jpiquot-20261206"
        and p7b_rep.get("defaultKubeconfigPromoted") is True
        and p7b_rep.get("authCanIAll") == "yes"
        and p7b_rep.get("nodeReady") is True
        and type(p7b_rep.get("boundPvcCount")) is int
        and p7b_rep.get("boundPvcCount") == 28,
        "p7b-outcome-failed",
    )

    # Stage P8: COMPLIANCE S3 readbacks, SQLite restore integrity, fenced archive inspection, lineage reconciliation, native continuity
    p8 = _load_json(evidence_dir / "s428-stage-p8-backup-restore-20261206/result.json")
    p8_prereqs = _require_dict(
        signed_decisions["s428-stage-p8-backup-restore-20261206"].get("prerequisitesSha256"),
        "p8-outcome-failed",
    )
    p8_s3 = _require_dict(p8.get("s3BucketVerification"), "p8-outcome-failed")
    p8_app_rb = _require_dict(
        _require_dict(p8.get("rancherAppEncryptedBackup"), "p8-outcome-failed").get("s3ImmutableReadback"),
        "p8-outcome-failed",
    )
    p8_k3s = _require_dict(p8.get("k3sNativeSqliteConfigBackup"), "p8-outcome-failed")
    p8_k3s_rb = _require_dict(p8_k3s.get("s3ImmutableReadback"), "p8-outcome-failed")
    p8_k3s_int = _require_dict(p8_k3s.get("restoreIntegrity"), "p8-outcome-failed")
    p8_led_rb = _require_dict(p8.get("authorityLedgerOffsiteMirror"), "p8-outcome-failed")
    p8_fenced = _require_dict(p8.get("fencedIsolatedRestore"), "p8-outcome-failed")
    p8_cov = _require_dict(
        _require_dict(p8_fenced.get("details"), "p8-outcome-failed").get("restoredBackupCoverage"),
        "p8-outcome-failed",
    )
    p8_lin = _require_dict(
        _require_dict(p8_fenced.get("authorityLineageReconciliation"), "p8-outcome-failed").get("reconciledOffsiteLineage"),
        "p8-outcome-failed",
    )
    p8_cont = _require_dict(p8.get("independentNativeContinuity"), "p8-outcome-failed")
    for rb in (p8_app_rb, p8_k3s_rb, p8_led_rb):
        require(
            rb.get("lockMode") == "COMPLIANCE"
            and rb.get("readbackMatched") is True
            and type(rb.get("headHttp")) is int
            and rb.get("headHttp") == 200
            and type(rb.get("getHttp")) is int
            and rb.get("getHttp") == 200,
            "p8-outcome-failed",
        )
    require(
        p8.get("rancherMgmtRemainsAirgapped") is True
        and p8_s3.get("objectLockEnabled") == "Enabled"
        and type(p8_s3.get("headHttp")) is int
        and p8_s3.get("headHttp") == 200
        and type(p8_s3.get("objectLockHttp")) is int
        and p8_s3.get("objectLockHttp") == 200
        and p8_k3s_int.get("sqliteIntegrityCheck") == "ok"
        and p8_k3s_int.get("k3sConfigRestored") is True
        and p8_k3s_int.get("k3sTokenRestored") is True
        and p8_k3s_int.get("k3sTlsCaRestored") is True
        and p8_fenced.get("targetKeptFencedZeroReconnection") is True
        and p8_cov.get("hideLocalAuthProviderTrue") is True
        and p8_cov.get("continuousDeliveryFalse") is True
        and p8_cov.get("keycloakOidcRestrictedSoleAdmin") is True
        and p8_cov.get("bootstrapLocalAdminDisabled") is True
        and type(p8_cov.get("revivedUserLocalTokenCount")) is int
        and p8_cov.get("revivedUserLocalTokenCount") == 0
        and type(p8_cov.get("downstreamBusinessPvcsInRancherBackup")) is int
        and p8_cov.get("downstreamBusinessPvcsInRancherBackup") == 0
        and p8_lin.get("verified") is True
        and p8_lin.get("fencedPendingReconnectionApproval") is True
        and p8_lin.get("deputyPresent") is False
        and p8_lin.get("signedHeadSha256") == p8_prereqs.get("authority_ledger_signed_head_json")
        and p8_lin.get("postCutRevocationsApplied") == ["s428-p8-canary-grant"]
        and p8_cont.get("directNativeApiEndpoint") is True
        and p8_cont.get("rancherProxyBypassed") is True
        and p8_cont.get("nodeReady") is True
        and type(p8_cont.get("boundPvcCount")) is int
        and p8_cont.get("boundPvcCount") == 28
        and p8_cont.get("authCanIAll") == "yes"
        and p8_cont.get("veleroBackupStorageLocationPhase") == "Available",
        "p8-outcome-failed",
    )


def verify_428_signatures_and_ledgers(
    evidence_dir: Path = EVIDENCE_428,
    repo_root: Path = REPO_ROOT,
    hop2_dir: Path = HOP2_DIR,
    retire_dir: Path = RETIRE_DIR,
) -> dict[str, Any]:
    sig_files = sorted(evidence_dir.rglob("*.sig"))
    found_rel = {p.relative_to(evidence_dir).as_posix() for p in sig_files}
    expected_rel = {
        f"{folder}/{payload_name}.sig"
        for folder, (payload_name, _) in EXPECTED_428_SIGNATURES.items()
    }
    require(
        found_rel == expected_rel,
        f"unexpected-signature-set:missing={sorted(expected_rel - found_rel)}:"
        f"extra={sorted(found_rel - expected_rel)}",
    )

    verified_sigs: list[str] = []
    signed_decisions: dict[str, dict[str, Any]] = {}
    for folder, (payload_name, expected_ns) in sorted(EXPECTED_428_SIGNATURES.items()):
        payload_path = evidence_dir / folder / payload_name
        sig_path = payload_path.with_suffix(".json.sig")
        raw = payload_path.read_bytes()
        data = _require_dict(
            json.loads(
                raw.decode("utf-8"),
                object_pairs_hook=no_duplicates,
                parse_constant=_reject_json_constant,
            ),
            f"signed-payload-not-object:{folder}",
        )
        declared_ns = data.get("signatureNamespace") or data.get("namespace")
        require(declared_ns == expected_ns, f"namespace-mismatch:{folder}")
        require(data.get("story") == "4.28", f"signed-payload-story-mismatch:{folder}")
        if payload_name == "decision.json":
            if folder == CLOSEOUT_DISPOSITION_FOLDER:
                releases = _require_dict(data.get("releases"), f"signed-decision-header-mismatch:{folder}")
                require(
                    data.get("decisionId") == folder
                    and data.get("approver") == "Administrator"
                    and data.get("principal") == DEFAULT_PRINCIPAL
                    and data.get("pinnedKeyFingerprint") == DEFAULT_PINNED_FP
                    and releases.get("liveOperations") is False,
                    f"signed-decision-header-mismatch:{folder}",
                )
            elif folder == STORY_428_CLOSEOUT_FOLDER:
                releases = _require_dict(data.get("releases"), f"signed-decision-header-mismatch:{folder}")
                require(
                    data.get("decisionId") == folder
                    and data.get("approver") == "Administrator"
                    and data.get("principal") == DEFAULT_PRINCIPAL
                    and data.get("pinnedKeyFingerprint") == DEFAULT_PINNED_FP
                    and releases.get("liveOperations") is False
                    and releases.get("story428Acceptance") is True
                    and releases.get("restoredManagerReconnection") is False
                    and releases.get("staging414") is False
                    and releases.get("g1") is False,
                    f"signed-decision-header-mismatch:{folder}",
                )
            else:
                expected_live = folder not in OFFLINE_DECISION_FOLDERS
                require(
                    data.get("decisionId") == folder
                    and data.get("approver") == "Administrator"
                    and data.get("principal") == DEFAULT_PRINCIPAL
                    and data.get("pinnedKeyFingerprint") == DEFAULT_PINNED_FP
                    and data.get("liveOperationsAuthorized") is expected_live,
                    f"signed-decision-header-mismatch:{folder}",
                )
        elif payload_name == "approval.json":
            if folder in (PRESERVATION_CLOSEOUT_FOLDER, AUTH_OUTAGE_CLOSEOUT_FOLDER):
                releases = _require_dict(data.get("releases"), f"signed-approval-header-mismatch:{folder}")
                require(
                    data.get("attemptId") == f"{folder}-request"
                    and data.get("operator") == DEFAULT_PRINCIPAL
                    and data.get("pinnedKeyFingerprint") == DEFAULT_PINNED_FP
                    and releases.get("story428Acceptance") is False
                    and releases.get("restoredManagerReconnection") is False
                    and releases.get("staging414") is False
                    and releases.get("g1") is False,
                    f"signed-approval-header-mismatch:{folder}",
                )
            else:
                require(
                    data.get("attemptId") == f"{folder}-request"
                    and data.get("operator") == DEFAULT_PRINCIPAL
                    and folder in EXPECTED_DEC7_VANTAGES
                    and data.get("vantage") == EXPECTED_DEC7_VANTAGES[folder],
                    f"signed-approval-header-mismatch:{folder}",
                )
        verify_detached_signature(
            raw,
            sig_path.read_text(encoding="ascii"),
            principal=DEFAULT_PRINCIPAL,
            pinned_fp=DEFAULT_PINNED_FP,
            namespace=expected_ns,
        )
        signed_decisions[folder] = data
        verified_sigs.append(f"{folder}/{payload_name}")

    # Verify every SHA256SUMS ledger recursively under evidence_dir AND enforce required coverage per folder
    ledgers = sorted(evidence_dir.rglob("SHA256SUMS"))
    ledger_entries_by_folder: dict[str, dict[str, str]] = {}
    for ledger in ledgers:
        rel_dir = ledger.parent.relative_to(evidence_dir)
        cur = evidence_dir
        for part in rel_dir.parts:
            cur = cur / part
            require(not cur.is_symlink(), f"symlink-in-checksum-ledger-dir:{cur}")
        ledger_entries_by_folder[rel_dir.as_posix()] = verify_checksum_ledger(ledger)

    for folder, (payload_name, _) in sorted(EXPECTED_428_SIGNATURES.items()):
        require(folder in ledger_entries_by_folder, f"missing-signed-folder-ledger:{folder}")
        entries = ledger_entries_by_folder[folder]
        required_files = {payload_name, f"{payload_name}.sig"}
        if folder == "s428-stage-p3-artifacts-20261206":
            required_files.add("artifact-ledger.json")
        if folder in SIGNED_FOLDERS_REQUIRING_RESULT_IN_LEDGER:
            required_files.add("result.json")
        if folder in DEC7_ACCESS_FOLDERS:
            required_files.add("scope.json")
        if folder in (PRESERVATION_CLOSEOUT_FOLDER, AUTH_OUTAGE_CLOSEOUT_FOLDER, RUNNING_RESTORE_FOLDER):
            required_files.update({"scope.json", "summary.md"})
        if folder == STORY_428_CLOSEOUT_FOLDER:
            required_files.add("summary.md")
        missing = sorted(required_files - set(entries.keys()))
        require(not missing, f"ledger-missing-required-entry:{folder}:{','.join(missing)}")

    # Enforce SHA256SUMS ledger coverage for unsigned credited folders read by the audit
    for folder, required_files in CREDITED_UNSIGNED_LEDGER_FOLDERS.items():
        require(folder in ledger_entries_by_folder, f"missing-credited-folder-ledger:{folder}")
        entries = ledger_entries_by_folder[folder]
        missing = sorted(required_files - set(entries.keys()))
        require(not missing, f"ledger-missing-required-entry:{folder}:{','.join(missing)}")

    # Cross-check signed prerequisite and payload bindings against files on disk
    p1_prereqs = _require_dict(signed_decisions["s428-stage-p1-kubelet-20261206"].get("prerequisitesSha256"), "missing-p1-prereqs")
    p2_prereqs = _require_dict(signed_decisions["s428-stage-p2-vm-20261206"].get("prerequisitesSha256"), "missing-p2-prereqs")
    p4_prereqs = _require_dict(signed_decisions["s428-stage-p4-install-20261206"].get("prerequisitesSha256"), "missing-p4-prereqs")
    p5_prereqs = _require_dict(signed_decisions["s428-stage-p5-auth-20261206"].get("prerequisitesSha256"), "missing-p5-prereqs")
    p6_prereqs = _require_dict(signed_decisions["s428-stage-p6-import-20261206"].get("prerequisitesSha256"), "missing-p6-prereqs")
    p7a_prereqs = _require_dict(signed_decisions["s428-stage-p7a-native-cert-20261206"].get("prerequisitesSha256"), "missing-p7a-prereqs")
    p7b_prereqs = _require_dict(signed_decisions["s428-stage-p7b-legacy-cleanup-20261206"].get("prerequisitesSha256"), "missing-p7b-prereqs")
    p8_prereqs = _require_dict(signed_decisions["s428-stage-p8-backup-restore-20261206"].get("prerequisitesSha256"), "missing-p8-prereqs")

    calico_dec_sha = sha256_file(evidence_dir / "s428-calico-baseline-20261206/decision.json")
    placement_dec_sha = sha256_file(evidence_dir / "s428-placement-policy-20261206/decision.json")
    placement_prereqs = _require_dict(
        signed_decisions["s428-placement-policy-20261206"].get("prerequisitesSha256"),
        "missing-placement-prereqs",
    )
    require(
        calico_dec_sha == placement_prereqs.get("calico_baseline_decision_json")
        and calico_dec_sha == p1_prereqs.get("calico_baseline_decision_json")
        and calico_dec_sha == p2_prereqs.get("calico_baseline_decision_json")
        and placement_dec_sha == p1_prereqs.get("placement_policy_decision_json")
        and placement_dec_sha == p2_prereqs.get("placement_policy_decision_json"),
        "policy-decision-prerequisite-mismatch",
    )

    require(
        sha256_file(evidence_dir / "s428-stage-p1-kubelet-20261206/result.json")
        == p2_prereqs.get("stage_p1_result_json"),
        "p1-result-prerequisite-mismatch",
    )
    require(
        sha256_file(evidence_dir / "s428-stage-p2-vm-20261206/result.json") == P2_FINAL_RESULT_SHA256,
        "p2-final-result-digest-mismatch",
    )
    require(
        sha256_file(evidence_dir / "s428-stage-p2-vm-20261206/launch-result.json") == P2_LAUNCH_RESULT_SHA256,
        "p2-launch-result-digest-mismatch",
    )
    p3_decision_sha = sha256_file(evidence_dir / "s428-stage-p3-artifacts-20261206/decision.json")
    p3_ledger_sha = sha256_file(evidence_dir / "s428-stage-p3-artifacts-20261206/artifact-ledger.json")
    require(
        p3_ledger_sha == signed_decisions["s428-stage-p3-artifacts-20261206"].get("artifactLedgerSha256")
        and p3_ledger_sha == p4_prereqs.get("stage_p3_artifact_ledger_json")
        and p3_decision_sha == p4_prereqs.get("stage_p3_decision_json")
        and p3_ledger_sha == p6_prereqs.get("stage_p3_artifact_ledger_json"),
        "p3-artifact-ledger-binding-mismatch",
    )
    p4_result_sha = sha256_file(evidence_dir / "s428-stage-p4-install-20261206/result.json")
    require(
        p4_result_sha == p5_prereqs.get("stage_p4_result_json")
        and all(
            p4_result_sha == signed_decisions[access_dir].get("p4ResultSha256")
            for access_dir in DEC7_ACCESS_FOLDERS
        ),
        "p4-result-prerequisite-mismatch",
    )
    p5_result_sha = sha256_file(evidence_dir / "s428-stage-p5-auth-20261206/result.json")
    require(
        p5_result_sha == p6_prereqs.get("stage_p5_result_json")
        and p5_result_sha == signed_decisions["s428-rancher-admin-20261207t175214z"].get("p5ResultSha256"),
        "p5-result-prerequisite-mismatch",
    )
    p6_result_sha = sha256_file(evidence_dir / "s428-stage-p6-import-20261206/result.json")
    require(
        p6_result_sha == p7a_prereqs.get("stage_p6_result_json")
        and all(
            p6_result_sha == signed_decisions[access_dir].get("p6ResultSha256")
            for access_dir in DEC7_ACCESS_FOLDERS
        ),
        "p6-result-prerequisite-mismatch",
    )
    p7a_result_sha = sha256_file(evidence_dir / "s428-stage-p7a-native-cert-20261206/result.json")
    require(
        p7a_result_sha == p7b_prereqs.get("stage_p7a_result_json")
        and p7a_result_sha == p8_prereqs.get("stage_p7a_result_json"),
        "p7a-result-prerequisite-mismatch",
    )
    require(
        sha256_file(evidence_dir / "s428-stage-p7b-legacy-cleanup-20261206/result.json")
        == p8_prereqs.get("stage_p7b_result_json"),
        "p7b-result-prerequisite-mismatch",
    )

    # Verify all signed decision/approval-pinned checkout and committed evidence files
    for folder, key, rel_path in IMMUTABLE_PINNED_CHECKOUT_FILES:
        prereqs = _require_dict(signed_decisions[folder].get("prerequisitesSha256"), f"missing-prereqs:{folder}")
        target = repo_root / rel_path
        require(target.is_file(), f"missing-pinned-checkout-input:{folder}:{key}")
        require(
            sha256_file(target) == prereqs.get(key),
            f"pinned-checkout-input-digest-mismatch:{folder}:{key}",
        )

    for folder, key, rel_path in IMMUTABLE_PINNED_APPROVAL_CHECKOUT_FILES:
        target = repo_root / rel_path
        require(target.is_file(), f"missing-pinned-checkout-input:{folder}:{key}")
        require(
            sha256_file(target) == signed_decisions[folder].get(key),
            f"pinned-checkout-input-digest-mismatch:{folder}:{key}",
        )

    calico_ev = _require_dict(
        signed_decisions["s428-calico-baseline-20261206"].get("evidenceSha256"),
        "missing-calico-evidence-digests",
    )
    whisker_py = repo_root / "eng/cluster-management/whisker_dns_timeout.py"
    require(whisker_py.is_file(), "missing-pinned-checkout-input:s428-calico-baseline-20261206:whisker_dns_timeout_py")
    require(
        sha256_file(whisker_py) == calico_ev.get("whisker_dns_timeout_py"),
        "pinned-checkout-input-digest-mismatch:s428-calico-baseline-20261206:whisker_dns_timeout_py",
    )
    require(
        sha256_file(retire_dir / "result.json") == calico_ev.get("4_27_result_json")
        and sha256_file(hop2_dir / "summary.md") == calico_ev.get("4_1_hop2_summary_md"),
        "calico-predecessor-evidence-digest-mismatch",
    )
    for key, rel_ev_path in CALICO_BASELINE_EVIDENCE_FILES:
        ev_file = evidence_dir / rel_ev_path
        require(ev_file.is_file(), f"missing-calico-evidence-file:{key}")
        require(
            sha256_file(ev_file) == calico_ev.get(key),
            f"calico-evidence-digest-mismatch:{key}",
        )

    review_md_path = evidence_dir / "closeout-evidence-review.md"
    require(review_md_path.is_file(), "missing-closeout-evidence-review")
    review_lines = review_md_path.read_text(encoding="utf-8").splitlines()
    for folder, key, rel_path in RECONCILED_EVOLVED_CHECKOUT_FILES:
        prereqs = _require_dict(signed_decisions[folder].get("prerequisitesSha256"), f"missing-prereqs:{folder}")
        decision_sha = prereqs.get(key)
        require(isinstance(decision_sha, str) and bool(decision_sha), f"missing-prereq-digest:{folder}:{key}")
        target = repo_root / rel_path
        require(target.is_file(), f"missing-reconciled-checkout-input:{folder}:{key}")
        checkout_sha = sha256_file(target)
        reconciled_row = any(
            line.lstrip().startswith("|")
            and f"`{decision_sha}`" in line
            and f"`{checkout_sha}`" in line
            for line in review_lines
        )
        require(reconciled_row, f"reconciled-checkout-input-untracked:{folder}:{key}")

    for folder, key, rel_path in RECONCILED_EVOLVED_APPROVAL_CHECKOUT_FILES:
        approval_sha = signed_decisions[folder].get(key)
        require(isinstance(approval_sha, str) and bool(approval_sha), f"missing-approval-digest:{folder}:{key}")
        target = repo_root / rel_path
        require(target.is_file(), f"missing-reconciled-checkout-input:{folder}:{key}")
        checkout_sha = sha256_file(target)
        reconciled_row = any(
            line.lstrip().startswith("|")
            and f"`{approval_sha}`" in line
            and f"`{checkout_sha}`" in line
            for line in review_lines
        )
        require(reconciled_row, f"reconciled-checkout-input-untracked:{folder}:{key}")

    for folder, section, key, rel_path in IMMUTABLE_PINNED_CAPTURE_CHECKOUT_FILES:
        cap_doc = _load_json(evidence_dir / folder / "result.json")
        holder = _require_dict(cap_doc.get(section), f"missing-capture-section:{folder}:{section}") if section else cap_doc
        bound_sha = holder.get(key)
        require(isinstance(bound_sha, str) and bool(bound_sha), f"missing-capture-digest:{folder}:{key}")
        target = repo_root / rel_path
        require(target.is_file(), f"missing-pinned-checkout-input:{folder}:{key}")
        require(
            sha256_file(target) == bound_sha,
            f"pinned-checkout-input-digest-mismatch:{folder}:{key}",
        )

    for folder, section, key, rel_path in RECONCILED_EVOLVED_CAPTURE_CHECKOUT_FILES:
        cap_doc = _load_json(evidence_dir / folder / "result.json")
        holder = _require_dict(cap_doc.get(section), f"missing-capture-section:{folder}:{section}") if section else cap_doc
        bound_sha = holder.get(key)
        require(isinstance(bound_sha, str) and bool(bound_sha), f"missing-capture-digest:{folder}:{key}")
        target = repo_root / rel_path
        require(target.is_file(), f"missing-reconciled-checkout-input:{folder}:{key}")
        checkout_sha = sha256_file(target)
        reconciled_row = any(
            line.lstrip().startswith("|")
            and f"`{bound_sha}`" in line
            and f"`{checkout_sha}`" in line
            for line in review_lines
        )
        require(reconciled_row, f"reconciled-checkout-input-untracked:{folder}:{key}")

    # Verify P1-P8 execution receipts have status == "passed", matching decisionId/stage/story, and timestamp within signed window
    for folder in STAGE_RESULT_FOLDERS:
        rec = _load_json(evidence_dir / folder / "result.json")
        dec = signed_decisions[folder]
        require(
            rec.get("status") == "passed"
            and rec.get("decisionId") == folder
            and rec.get("story") == "4.28"
            and rec.get("stage") == dec.get("stage"),
            f"unexpected-stage-result:{folder}",
        )
        win_start = _parse_utc(dec.get("windowStartUtc"), f"invalid-decision-window-start:{folder}")
        win_end = _parse_utc(dec.get("windowEndUtc"), f"invalid-decision-window-end:{folder}")
        raw_ts = rec.get("completedAtUtc") or rec.get("verifiedAtUtc") or rec.get("executedAtUtc")
        rec_ts = _parse_utc(raw_ts, f"missing-stage-result-timestamp:{folder}")
        require(win_start <= rec_ts <= win_end, f"stage-result-outside-signed-window:{folder}")

    # Cross-artifact UID and Hop 2 storage digest consistency (structured JSON checks)
    p7b_targets = signed_decisions["s428-stage-p7b-legacy-cleanup-20261206"].get("exactRemovalTargets")
    require(
        isinstance(p7b_targets, list) and all(isinstance(item, dict) for item in p7b_targets),
        "p7b-legacy-uids-mismatch",
    )
    p7b_uids = tuple(item.get("uid") for item in p7b_targets)
    require(p7b_uids == LEGACY_UIDS, "p7b-legacy-uids-mismatch")

    _verify_structured_workload_uids(evidence_dir)
    _verify_stage_outcomes(evidence_dir, signed_decisions)

    nc = _load_json(evidence_dir / "s428-native-closeout-20261206t212549z/result.json")
    storage = _require_dict(nc.get("storage"), "native-closeout-hop2-digest-mismatch")
    require(
        storage.get("hop2StorageDigestReproduced") is True
        and storage.get("reconstructedHop2Digest") == HOP2_PVC_DIGEST,
        "native-closeout-hop2-digest-mismatch",
    )

    # Verify Dec 7 access receipts status, window bounds, identity, and cryptographic bindings to approval.json, .sig, and scope.json
    for access_dir in DEC7_ACCESS_FOLDERS:
        folder_path = evidence_dir / access_dir
        approval = signed_decisions[access_dir]
        scope_sha = sha256_file(folder_path / "scope.json")
        require(
            scope_sha == approval.get("scopeSha256"),
            f"access-scope-binding-mismatch:{access_dir}",
        )
        rec = _load_json(folder_path / "result.json")
        require(rec.get("status") == "captured-and-verified",
                f"unexpected-access-result-status:{access_dir}:{rec.get('status')}")
        require(
            rec.get("attemptId") == approval.get("attemptId")
            and rec.get("vantage") == approval.get("vantage")
            and rec.get("acceptanceGranted") is False,
            f"access-receipt-identity-or-acceptance-mismatch:{access_dir}",
        )
        win = _require_dict(approval.get("window"), f"missing-access-approval-window:{access_dir}")
        win_start = _parse_utc(win.get("beginUtc"), f"invalid-access-window-start:{access_dir}")
        win_end = _parse_utc(win.get("endUtc"), f"invalid-access-window-end:{access_dir}")
        ts_fields = (
            ("claimedAtUtc", "browserMfaConfirmedAtUtc", "firstRequestUtc", "lastRequestUtc")
            if access_dir == "s428-rancher-admin-20261207t175214z"
            else ("claimedAtUtc", "firstProbeUtc", "lastProbeUtc")
        )
        prev_ts: dt.datetime | None = None
        for field in ts_fields:
            ts = _parse_utc(rec.get(field), f"missing-access-timestamp:{access_dir}:{field}")
            require(
                win_start <= ts <= win_end,
                f"access-receipt-outside-signed-window:{access_dir}:{field}",
            )
            if prev_ts is not None:
                require(ts >= prev_ts, f"access-receipt-timestamp-order-invalid:{access_dir}:{field}")
            prev_ts = ts

        bindings = _require_dict(
            rec.get("bindings"),
            f"access-receipt-approval-binding-mismatch:{access_dir}",
        )
        require(
            bindings.get("approvalSha256") == sha256_file(folder_path / "approval.json")
            and bindings.get("signatureSha256") == sha256_file(folder_path / "approval.json.sig")
            and bindings.get("scopeSha256") == scope_sha
            and bindings.get("encryptedInputSha256") == approval.get("ciphertextSha256")
            and bindings.get("procedureSha256") == approval.get("procedureSha256")
            and bindings.get("entrypointSha256") == approval.get("entrypointSha256")
            and bindings.get("ageSha256") == approval.get("ageSha256"),
            f"access-receipt-approval-binding-mismatch:{access_dir}",
        )
        _verify_dec7_outcomes(access_dir, rec)

    _verify_credited_offline_evidence(evidence_dir)

    disp_dir = evidence_dir / CLOSEOUT_DISPOSITION_FOLDER
    disp_summary = verify_signed_disposition(
        disp_dir / "decision.json",
        disp_dir / "decision.json.sig",
        procedure_path=repo_root / "eng/cluster-management/RANCHER-CLOSEOUT-DISPOSITION.md",
        reconciliation_path=evidence_dir / "management-image-archive-reconciliation.json",
        p2_dir=evidence_dir / "s428-stage-p2-vm-20261206",
        p4_result_path=evidence_dir / "s428-stage-p4-install-20261206/result.json",
        p8_dir=evidence_dir / "s428-stage-p8-backup-restore-20261206",
        p8_runner_path=repo_root / "eng/cluster-management/run_stage_p8_backup_restore.sh",
        mgmt_capture_result_path=evidence_dir / "s428-management-inventory-20261206t234610z/result.json",
    )
    require(
        disp_summary.get("status") == "verified-signed-disposition"
        and disp_summary.get("decisionId") == CLOSEOUT_DISPOSITION_FOLDER
        and disp_summary.get("p2Disposition") == "credit-with-later-verified-final-state"
        and disp_summary.get("p8Disposition")
        == "credit-backup-and-archive-check-only-require-running-restore"
        and disp_summary.get("runningIsolatedRestoreStillRequired") is True
        and disp_summary.get("releasesGranted") == [],
        "closeout-disposition-outcome-mismatch",
    )

    pres_dir = evidence_dir / PRESERVATION_CLOSEOUT_FOLDER
    pres_app = signed_decisions[PRESERVATION_CLOSEOUT_FOLDER]
    pres_scope_sha = sha256_file(pres_dir / "scope.json")
    require(
        pres_scope_sha == pres_app.get("scopeSha256"),
        f"preservation-scope-binding-mismatch:{PRESERVATION_CLOSEOUT_FOLDER}",
    )
    pres_rec = _load_json(pres_dir / "result.json")
    require(
        pres_rec.get("status") == "captured-and-verified"
        and pres_rec.get("attemptId") == pres_app.get("attemptId")
        and pres_rec.get("persistedMutations") == 0
        and pres_rec.get("acceptanceGranted") is False
        and pres_rec.get("verifiedWorkloadVersion") == "v1.36.7"
        and pres_rec.get("verifiedManagementVersion") == "v1.36.7+k3s1",
        f"preservation-result-header-mismatch:{PRESERVATION_CLOSEOUT_FOLDER}",
    )
    pres_win = _require_dict(pres_app.get("window"), f"missing-preservation-window:{PRESERVATION_CLOSEOUT_FOLDER}")
    pres_start = _parse_utc(pres_win.get("beginUtc"), f"invalid-preservation-window-start:{PRESERVATION_CLOSEOUT_FOLDER}")
    pres_end = _parse_utc(pres_win.get("endUtc"), f"invalid-preservation-window-end:{PRESERVATION_CLOSEOUT_FOLDER}")
    pres_claimed = _parse_utc(pres_rec.get("claimedAtUtc"), f"missing-preservation-claimed:{PRESERVATION_CLOSEOUT_FOLDER}")
    pres_completed = _parse_utc(pres_rec.get("completedAtUtc"), f"missing-preservation-completed:{PRESERVATION_CLOSEOUT_FOLDER}")
    require(
        pres_start <= pres_claimed <= pres_completed <= pres_end,
        f"preservation-receipt-outside-signed-window:{PRESERVATION_CLOSEOUT_FOLDER}",
    )
    pres_bindings = _require_dict(pres_rec.get("bindings"), f"preservation-bindings-mismatch:{PRESERVATION_CLOSEOUT_FOLDER}")
    require(
        pres_bindings.get("approvalSha256") == sha256_file(pres_dir / "approval.json")
        and pres_bindings.get("signatureSha256") == sha256_file(pres_dir / "approval.json.sig")
        and pres_bindings.get("scopeSha256") == pres_scope_sha
        and pres_bindings.get("encryptedInputSha256") == pres_app.get("ciphertextSha256")
        and pres_bindings.get("procedureSha256") == pres_app.get("procedureSha256")
        and pres_bindings.get("entrypointSha256") == pres_app.get("entrypointSha256")
        and pres_bindings.get("ageSha256") == pres_app.get("ageSha256"),
        f"preservation-bindings-mismatch:{PRESERVATION_CLOSEOUT_FOLDER}",
    )
    for block_key in ("publicSmoke", "workloadSmoke", "rbacAndPsa", "controllersAndStacks", "coredns", "runtimeImagesAndOs"):
        block = _require_dict(pres_rec.get(block_key), f"preservation-block-failed:{block_key}")
        require(block.get("passed") is True, f"preservation-block-failed:{block_key}")
    rt_ac10 = pres_rec["runtimeImagesAndOs"]
    rt_os = _require_dict(rt_ac10.get("managementGuestOs"), "preservation-os-failed")
    rt_mg = _require_dict(rt_ac10.get("managementContainerd"), "preservation-mgmt-containerd-failed")
    rt_wl = _require_dict(rt_ac10.get("workloadContainerd"), "preservation-wl-containerd-failed")
    require(
        rt_os.get("osBaselineMatched") is True
        and rt_mg.get("unaccountedRancherImages") == []
        and rt_wl.get("unaccountedRancherImages") == [],
        "preservation-runtime-images-or-os-failed",
    )

    ao_dir = evidence_dir / AUTH_OUTAGE_CLOSEOUT_FOLDER
    ao_app = signed_decisions[AUTH_OUTAGE_CLOSEOUT_FOLDER]
    ao_scope_sha = sha256_file(ao_dir / "scope.json")
    require(
        ao_scope_sha == ao_app.get("scopeSha256"),
        f"auth-outage-scope-binding-mismatch:{AUTH_OUTAGE_CLOSEOUT_FOLDER}",
    )
    ao_rec = _load_json(ao_dir / "result.json")
    require(
        ao_rec.get("status") == "captured-and-verified"
        and ao_rec.get("attemptId") == ao_app.get("attemptId")
        and ao_rec.get("standingMutations") == 0
        and ao_rec.get("credentialsExported") == 0
        and ao_rec.get("acceptanceGranted") is False,
        f"auth-outage-result-header-mismatch:{AUTH_OUTAGE_CLOSEOUT_FOLDER}",
    )
    ao_win = _require_dict(ao_app.get("window"), f"missing-auth-outage-window:{AUTH_OUTAGE_CLOSEOUT_FOLDER}")
    ao_start = _parse_utc(ao_win.get("beginUtc"), f"invalid-auth-outage-window-start:{AUTH_OUTAGE_CLOSEOUT_FOLDER}")
    ao_end = _parse_utc(ao_win.get("endUtc"), f"invalid-auth-outage-window-end:{AUTH_OUTAGE_CLOSEOUT_FOLDER}")
    ao_claimed = _parse_utc(ao_rec.get("claimedAtUtc"), f"missing-auth-outage-claimed:{AUTH_OUTAGE_CLOSEOUT_FOLDER}")
    ao_completed = _parse_utc(ao_rec.get("completedAtUtc"), f"missing-auth-outage-completed:{AUTH_OUTAGE_CLOSEOUT_FOLDER}")
    require(
        ao_start <= ao_claimed <= ao_completed <= ao_end,
        f"auth-outage-receipt-outside-signed-window:{AUTH_OUTAGE_CLOSEOUT_FOLDER}",
    )
    ao_bindings = _require_dict(ao_rec.get("bindings"), f"auth-outage-bindings-mismatch:{AUTH_OUTAGE_CLOSEOUT_FOLDER}")
    require(
        ao_bindings.get("approvalSha256") == sha256_file(ao_dir / "approval.json")
        and ao_bindings.get("signatureSha256") == sha256_file(ao_dir / "approval.json.sig")
        and ao_bindings.get("scopeSha256") == ao_scope_sha
        and ao_bindings.get("encryptedInputSha256") == ao_app.get("ciphertextSha256")
        and ao_bindings.get("procedureSha256") == ao_app.get("procedureSha256")
        and ao_bindings.get("entrypointSha256") == ao_app.get("entrypointSha256")
        and ao_bindings.get("ageSha256") == ao_app.get("ageSha256"),
        f"auth-outage-bindings-mismatch:{AUTH_OUTAGE_CLOSEOUT_FOLDER}",
    )
    for block_key in ("soleAdminInvariant", "ac4UnentitledDenials", "ac13OutageDrill", "ac13PostOutageRecovery"):
        block = _require_dict(ao_rec.get(block_key), f"auth-outage-block-failed:{block_key}")
        require(block.get("passed") is True, f"auth-outage-block-failed:{block_key}")
    ao_principals = _require_dict(ao_rec["ac4UnentitledDenials"].get("principals"), "auth-outage-ac4-principals-failed")
    for cat in ("staging", "workload-service", "executor"):
        p_rec = _require_dict(ao_principals.get(cat), f"auth-outage-ac4-principal-failed:{cat}")
        require(
            p_rec.get("passed") is True
            and p_rec.get("rancherAllDenied401Or403") is True
            and p_rec.get("directK8sAuthenticated403Verified") is True
            and p_rec.get("mgmtSarAllDenied") is True,
            f"auth-outage-ac4-principal-failed:{cat}",
        )
    ao_drill = ao_rec["ac13OutageDrill"]
    ao_recov = ao_rec["ac13PostOutageRecovery"]
    require(
        ao_drill.get("preOutageKeycloakReachableFromRancherPod") is True
        and ao_drill.get("keycloakUnreachableFromRancherPod") is True
        and ao_drill.get("localUiSignInRefused") is True
        and ao_drill.get("localApiSignInRefused") is True
        and ao_drill.get("localCliSignInRefused") is True
        and ao_drill.get("unauthenticatedAccessDenied") is True
        and ao_drill.get("publicDnsAbsentDuringOutage") is True
        and ao_drill.get("directNativeMaintenancePassed") is True
        and ao_drill.get("independentNativeMgmtK3sPassed") is True
        and ao_recov.get("outageBlockRuleRemoved") is True
        and ao_recov.get("keycloakReachableAfterRestore") is True
        and ao_recov.get("postOutageKeycloakMfaVerified") is True
        and ao_recov.get("revokedCredentialsStillDenied") is True,
        "auth-outage-ac13-outcome-failed",
    )

    rr_dir = evidence_dir / RUNNING_RESTORE_FOLDER
    rr_rec = _load_json(rr_dir / "restore-qualification.json")
    rr_summary = validate_restore_qualification(
        rr_rec,
        procedure_path=repo_root / "eng/cluster-management/RANCHER-SUCCESSOR-QUALIFICATION.md",
        runbook_path=repo_root / "eng/cluster-management/RANCHER-RECOVERY.md",
    )
    require(
        rr_summary.get("status") == "valid-running-restore-qualification"
        and rr_summary.get("attemptId") == f"{RUNNING_RESTORE_FOLDER}-request"
        and rr_summary.get("targetRemainsDisconnected") is True
        and rr_summary.get("releasesGranted") == [],
        "running-restore-outcome-mismatch",
    )

    closeout_dir = evidence_dir / STORY_428_CLOSEOUT_FOLDER
    closeout_summary = verify_signed_closeout_decision(
        closeout_dir / "decision.json",
        closeout_dir / "decision.json.sig",
        evidence_dir=evidence_dir,
        repo_root=repo_root,
        hop2_dir=hop2_dir,
        retire_dir=retire_dir,
        procedure_path=repo_root / "eng/cluster-management/RANCHER-STORY-4-28-CLOSEOUT.md",
    )
    require(
        closeout_summary.get("status") == "verified-signed-story-4-28-closeout"
        and closeout_summary.get("decisionId") == STORY_428_CLOSEOUT_FOLDER
        and closeout_summary.get("story428Accepted") is True
        and closeout_summary.get("heldDownstreamGates")
        == ["liveOperations", "restoredManagerReconnection", "staging414", "g1"],
        "story-4-28-closeout-outcome-mismatch",
    )

    return {
        "verifiedSignaturesCount": len(verified_sigs),
        "verifiedSignatures": verified_sigs,
        "verifiedLedgersCount": len(ledger_entries_by_folder),
        "verifiedLedgerFilesTotal": sum(len(v) for v in ledger_entries_by_folder.values()),
        "workloadKubeSystemUidConsistentAcross": list(UID_RECEIPT_DIRS),
        "p7bLegacyUidsMatch427": True,
        "hop2StorageDigestReproduced": True,
        "closeoutDispositionVerified": True,
        "closeoutDispositionId": CLOSEOUT_DISPOSITION_FOLDER,
        "preservationCloseoutVerified": True,
        "preservationCloseoutId": PRESERVATION_CLOSEOUT_FOLDER,
        "authOutageCloseoutVerified": True,
        "authOutageCloseoutId": AUTH_OUTAGE_CLOSEOUT_FOLDER,
        "runningRestoreVerified": True,
        "runningRestoreId": RUNNING_RESTORE_FOLDER,
        "runningRestoreTimingsSeconds": rr_summary["timingsSeconds"],
        "story428CloseoutVerified": True,
        "story428CloseoutId": STORY_428_CLOSEOUT_FOLDER,
        "story428Accepted": True,
        "story428DecidedAtUtc": closeout_summary["decidedAtUtc"],
    }


def verify_local_markdown_links(docs: tuple[Path, ...] = GOVERNANCE_DOCS, repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    checked = 0
    broken: list[str] = []
    repo_resolved = repo_root.resolve()
    for doc in docs:
        require(doc.is_file(), f"missing-governance-doc:{doc}")
        text = doc.read_text(encoding="utf-8")
        for match in MD_LINK_RE.finditer(text):
            target = match.group(1).strip()
            if not target or target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            path_part = target.split("#", 1)[0]
            if not path_part:
                continue
            checked += 1
            resolved = (doc.parent / path_part).resolve()
            try:
                resolved.relative_to(repo_resolved)
            except ValueError:
                broken.append(f"{doc.name} -> {target} (escapes-repo)")
                continue
            if not resolved.exists():
                broken.append(f"{doc.name} -> {target}")
    require(not broken, f"broken-local-links:{';'.join(broken)}")
    return {"documentsChecked": len(docs), "localLinksVerified": checked}


def evaluate_acceptance_gates() -> dict[str, Any]:
    criteria = {
        "AC1-2": {
            "status": "historical-evidence-verified",
            "verifiedOffline": [
                "P2 final verification, P4 CA-verified HTTPS ping, P6 agent",
                "Allowlisted anonymous 401/403 refusal (s428-rancher-anonymous-20261207t014019z)",
                "Independent public cellular 5G NXDOMAIN + positive control (s428-rancher-denial-public-20261207t143656z)",
                "Private non-allowlisted Guest Wi-Fi NXDOMAIN + positive control (s428-rancher-denial-private-20261207t160037z)",
                "Allowlisted Windows CA trust, live TLSv1.3, fresh Keycloak MFA, 3 API/proxy GETs (s428-rancher-admin-20261207t175214z)",
                "Signed Administrator historical disposition crediting Stage P2 via signed P2 decision and verified final state without backdating (s428-closeout-disposition-20261208)",
            ],
            "remaining": [],
        },
        "AC3,AC5-6": {
            "status": "historical-evidence-verified",
            "verifiedOffline": [
                "P6 generic import active with matching kube-system UID and continuous-delivery=false",
                "Signed workload closeout reproducing Hop 2 30-PVC digest (28 live + 2 signed runner removals), 23 namespaces, 18 K8s + 6 Calico policies",
                "8 added APIServices linked to P6 CRDs and 3 later additions linked to downstream Fleet-agent BundleDeployment",
                "Signed management inventory confirming 0 Plan, 0 GitRepo, 0 HelmOp",
                "Signed preservation closeout (s428-preservation-closeout-20261208t104326z): Hop 2 public & workload smoke (7/7 public probes, CNPG 2/2, OpenBao 3/3, ext-secrets 8/8 with 5 daprd, Velero healthy, 6/6 TigeraStatus, 0 unready controllers), effective SAR/PSA dryRun=All (403 privileged denial) and sole human cluster-admin (0 deputies), 0 Plans/GitRepos/HelmOps and 0 optional catalog stacks, and CoreDNS single authorized host entry with explicit not-proven disposition for unrelated rules",
            ],
            "remaining": [],
        },
        "AC4,AC13": {
            "status": "historical-evidence-verified",
            "verifiedOffline": [
                "P5 restricted Keycloak MFA, local provider hidden, local admin disabled, 9 local tokens revoked, Keycloak token rotation/revocation",
                "Fresh allowlisted Administrator Keycloak MFA browser login (s428-rancher-admin-20261207t175214z)",
                "Signed AC4 & AC13 closeout (s428-auth-outage-closeout-20261208t113128z): sole-Administrator invariant (u-bfz73pp7eg, 0 deputies, 0 user local tokens), authenticated unentitled staging/workload-service/executor denial probes (401/403 + 5/5 management SAR false paired with live 200 positive controls), full Keycloak-unavailable nftables outage drill (pre-outage OIDC 200 -> unreachable -> local UI/API/CLI refused, unauth 401/403, public DNS NXDOMAIN, direct native node1 canary create/patch/delete/404 maintenance, independent mgmt K3s Ready=True -> atomic table deletion -> OIDC restored 200 -> fresh post-outage Keycloak MFA 200 active + revoked token 401)",
            ],
            "remaining": [],
        },
        "AC7-8": {
            "status": "historical-evidence-verified",
            "verifiedOffline": [
                "P8 immutable Scaleway S3 COMPLIANCE backups + off-site authority lineage verification",
                "Signed Administrator historical disposition crediting Stage P8 backup/archive verification only while keeping running isolated restore mandatory (s428-closeout-disposition-20261208)",
                "Synthetic pinned-binary K3s SQLite restore lab passing (s428-native-sqlite-lab-20261206)",
                "Signed running isolated operational restore qualification (s428-running-restore-20261208t140254z): two distinct bidirectionally fenced --network=none targets (192.0.2.10 native K3s restore in 2.8s; 192.0.2.20 clean K3s + pinned Backup Operator 111.0.0+up12.0.0 Restore CR + pinned Rancher v2.16.0 in 83.05s with zero SQLite inheritance, private CA TLS, local login 404, 0 revived local tokens, sole-admin Keycloak OIDC, continuous-delivery=false), fresh dual Scaleway S3 COMPLIANCE Object Lock backups (versions 1796738598109006 & 1796738599745618), off-site S3 authority-lineage reconciliation (seq 1..5, backupCutSeq 4, headSeq 5, 1.41s) with explicit HTTP 401/403 service-level denials paired with HTTP 200 positive controls on the same isolated surfaces for stale-manager, stale-agent, and post-cut-revoked credentials, direct native node1 canary maintenance while rancher-mgmt HTTPS was unreachable, and both targets destroyed disconnected (reconnected: false)",
            ],
            "remaining": [],
        },
        "AC9": {
            "status": "historical-evidence-verified",
            "verifiedOffline": [
                "Deployed profile, measured limits, initial backup timings, and sole Administrator ownership recorded in RANCHER-RECOVERY.md",
                "Pinned successor upgrade and operational restore verification procedures retained (RANCHER-SUCCESSOR-QUALIFICATION.md)",
                "All technical acceptance criteria (AC1-8, AC10 deployed tuple, AC11-13) and separate operational running-restore timings (2.8s native K3s, 83.05s clean Rancher Backup Operator, 1.41s authority reconciliation) verified under signed Administrator decisions",
                "Final Administrator Story 4.28 AC9 closeout decision signed under hexalith-rancher-story-4-28-closeout (s428-closeout-20261208), binding both predecessors, all 18 prior signed Story 4.28 folders, and all 8 pinned runbooks, accepting Story 4.28 ONLY while keeping restored-manager reconnection, Story 4.14 staging, and G1 strictly held",
            ],
            "remaining": [],
        },
        "AC10": {
            "status": "historical-evidence-verified",
            "verifiedOffline": [
                "Signed P3 ledger (14 images) and P4 bundle manifest verified offline",
                "All 9 management archive manifests, P6 webhook index, and cluster-api-controller config/layers reconciled to scans (management-image-archive-reconciliation.json)",
                "Signed Administrator historical and forward AC10 disposition for 5 P4 receipt-only images, P6 workload webhook OCI index, and rancher/cluster-api-controller with 90-day expiry 2027-03-08Z (s428-closeout-disposition-20261208)",
                "Signed preservation closeout (s428-preservation-closeout-20261208t104326z): 20/20 rancher-mgmt containerd images (including unrun kuberlr-kubectl and rancher/shell matched to signed P4 bundle config digests) and 5/5 node1 Rancher/Fleet containerd images (including removed rancher/shell) reconciled with 0 unaccounted images, plus installed guest OS media verified (Ubuntu-Server 24.04.5 LTS amd64 20260909); any future successor tuple reopens AC10 via rancher_successor_qualification.py",
            ],
            "remaining": [],
        },
        "AC11-12": {
            "status": "historical-evidence-verified",
            "verifiedOffline": [
                "P7A named one-year cert (zero O field, unowned CRB, tested revocation) and P7B exact 4-object cleanup + LoginRecord absence verified under signed decisions",
            ],
            "remaining": [],
        },
    }
    open_criteria = [k for k, v in criteria.items() if v["status"] != "historical-evidence-verified"]
    return {
        "criteria": criteria,
        "openCriteria": open_criteria,
        "story428ReadyForCloseout": len(open_criteria) == 0,
        "story428Accepted": len(open_criteria) == 0,
        "restoredManagerReconnectionReleased": False,
        "staging414Released": False,
        "g1Released": False,
    }


def run_audit() -> dict[str, Any]:
    predecessors = verify_predecessors()
    evidence = verify_428_signatures_and_ledgers()
    links = verify_local_markdown_links()
    readiness = evaluate_acceptance_gates()
    return {
        "schemaVersion": 1,
        "story": "4.28",
        "status": "story-4-28-accepted-downstream-gates-retained",
        "predecessors": predecessors,
        "story428Evidence": evidence,
        "markdownLinks": links,
        "readiness": readiness,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit full JSON audit report")
    args = parser.parse_args(argv)
    try:
        report = run_audit()
    except (BindingError, AuthorityLineageError) as exc:
        print(f"closeout audit failed: {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError) as exc:
        print(f"closeout audit failed: unreadable-evidence ({type(exc).__name__})", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        ev = report["story428Evidence"]
        lk = report["markdownLinks"]
        rd = report["readiness"]
        print(
            f"Story 4.28 offline audit PASSED: 2 predecessors + {ev['verifiedSignaturesCount']} "
            f"4.28 signatures verified, {ev['verifiedLedgersCount']} ledgers "
            f"({ev['verifiedLedgerFilesTotal']} files), {lk['localLinksVerified']} local links OK. "
            f"Story 4.28 ACCEPTED ({len(rd['openCriteria'])} criteria groups held; "
            f"reconnection, Story 4.14 staging, and G1 remain HELD)."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
