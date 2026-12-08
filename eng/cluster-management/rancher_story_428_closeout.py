#!/usr/bin/env python3
"""Offline preparer and fail-closed verifier for the Story 4.28 AC9 final Administrator closeout decision.

Makes zero network connections and performs zero live cluster operations.
Binds:
  1. This procedure (RANCHER-STORY-4-28-CLOSEOUT.md) and all pinned operational/recovery/upgrade runbooks.
  2. Both committed predecessors (4.1 Hop 2, 4.27 Retirement) and all 18 prior signed Story 4.28 folders.
  3. Exact criterion outcomes (AC1-13), deployed profile & measured limits, sole Administrator ownership,
     renewal/expiry dates, separate initial backup/inspection/running-restore timings, and strict gate
     separation (releases story428Acceptance ONLY; keeps liveOperations, restoredManagerReconnection,
     staging414, and g1 strictly False).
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
import evidence
from rancher_image_scan_binding import BindingError, no_duplicates, require


HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
EVIDENCE_EPIC4 = REPO_ROOT / "_bmad-output/implementation-artifacts/evidence/epic-4"
EVIDENCE_428 = EVIDENCE_EPIC4 / "4-28"
HOP2_DIR = EVIDENCE_EPIC4 / "4-1/20261202t1310z-hop2"
RETIRE_DIR = EVIDENCE_EPIC4 / "4-27/s427-accept-20261130t1623z"
PROCEDURE = HERE / "RANCHER-STORY-4-28-CLOSEOUT.md"

NAMESPACE = "hexalith-rancher-story-4-28-closeout"
WORKLOAD_KUBE_SYSTEM_UID = "b5860674-1d1e-4a3b-b413-e1bb3b9a4557"
PRIVATE_CA_SHA256 = "cb783fcf0eb0ee75ada2e64995b5ef00f34c942b1c07f7b6977f87694ac92cb3"
RUNNING_RESTORE_FOLDER = "s428-running-restore-20261208t140254z"

PINNED_PROCEDURES: dict[str, str] = {
    "rancher_recovery_md": "eng/cluster-management/RANCHER-RECOVERY.md",
    "rancher_successor_qualification_md": "eng/cluster-management/RANCHER-SUCCESSOR-QUALIFICATION.md",
    "rancher_closeout_disposition_md": "eng/cluster-management/RANCHER-CLOSEOUT-DISPOSITION.md",
    "rancher_preservation_closeout_attempt_md": "eng/cluster-management/RANCHER-PRESERVATION-CLOSEOUT-ATTEMPT.md",
    "rancher_auth_outage_closeout_attempt_md": "eng/cluster-management/RANCHER-AUTH-OUTAGE-CLOSEOUT-ATTEMPT.md",
    "rancher_running_restore_attempt_md": "eng/cluster-management/RANCHER-RUNNING-RESTORE-ATTEMPT.md",
    "stage_p4_install_md": "eng/cluster-management/RANCHER-STAGE-P4-INSTALL.md",
    "stage_p8_backup_restore_md": "eng/cluster-management/RANCHER-STAGE-P8-BACKUP-RESTORE.md",
}

PRIOR_SIGNED_428_FOLDERS: dict[str, tuple[str, bool]] = {
    # folder -> (signed_payload_filename, has_result_json)
    "s428-calico-baseline-20261206": ("decision.json", False),
    "s428-placement-policy-20261206": ("decision.json", False),
    "s428-stage-p1-kubelet-20261206": ("decision.json", True),
    "s428-stage-p2-vm-20261206": ("decision.json", True),
    "s428-stage-p3-artifacts-20261206": ("decision.json", False),
    "s428-stage-p4-install-20261206": ("decision.json", True),
    "s428-stage-p5-auth-20261206": ("decision.json", True),
    "s428-stage-p6-import-20261206": ("decision.json", True),
    "s428-stage-p7a-native-cert-20261206": ("decision.json", True),
    "s428-stage-p7b-legacy-cleanup-20261206": ("decision.json", True),
    "s428-stage-p8-backup-restore-20261206": ("decision.json", True),
    "s428-rancher-denial-public-20261207t143656z": ("approval.json", True),
    "s428-rancher-denial-private-20261207t160037z": ("approval.json", True),
    "s428-rancher-admin-20261207t175214z": ("approval.json", True),
    "s428-closeout-disposition-20261208": ("decision.json", False),
    "s428-preservation-closeout-20261208t104326z": ("approval.json", True),
    "s428-auth-outage-closeout-20261208t113128z": ("approval.json", True),
    RUNNING_RESTORE_FOLDER: ("restore-qualification.json", False),
}

EXPECTED_CRITERIA_EVIDENCE: dict[str, list[str]] = {
    "AC1-2": [
        "s428-stage-p2-vm-20261206",
        "s428-stage-p4-install-20261206",
        "s428-stage-p6-import-20261206",
        "s428-rancher-denial-public-20261207t143656z",
        "s428-rancher-denial-private-20261207t160037z",
        "s428-rancher-admin-20261207t175214z",
        "s428-closeout-disposition-20261208",
    ],
    "AC3,AC5-6": [
        "s428-stage-p6-import-20261206",
        "s428-preservation-closeout-20261208t104326z",
    ],
    "AC4,AC13": [
        "s428-stage-p5-auth-20261206",
        "s428-rancher-admin-20261207t175214z",
        "s428-auth-outage-closeout-20261208t113128z",
    ],
    "AC7-8": [
        "s428-stage-p8-backup-restore-20261206",
        "s428-closeout-disposition-20261208",
        RUNNING_RESTORE_FOLDER,
    ],
    "AC10": [
        "s428-stage-p3-artifacts-20261206",
        "s428-stage-p4-install-20261206",
        "s428-stage-p6-import-20261206",
        "s428-closeout-disposition-20261208",
        "s428-preservation-closeout-20261208t104326z",
    ],
    "AC11-12": [
        "s428-stage-p7a-native-cert-20261206",
        "s428-stage-p7b-legacy-cleanup-20261206",
    ],
}

EXPECTED_OWNERSHIP_SCOPES = (
    "capacity",
    "access",
    "currency",
    "certificate-renewal",
    "monitoring",
    "backup",
    "recovery",
)

DECISION_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{3,80}$")


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _reject_json_constant(value: str) -> Any:
    raise BindingError(f"non-finite-json-constant:{value}")


def _load_json(path: Path) -> dict[str, Any]:
    parsed = json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=no_duplicates,
        parse_constant=_reject_json_constant,
    )
    require(isinstance(parsed, dict), f"json-root-not-object:{path.name}")
    return parsed


def parse_utc(value: Any, code: str) -> dt.datetime:
    require(isinstance(value, str) and bool(value.strip()), code)
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(text)
    except ValueError as exc:
        raise BindingError(code) from exc
    require(parsed.tzinfo is not None, code)
    return parsed.astimezone(dt.timezone.utc)


def validate_external_output_path(output: Path, repo_root: Path = REPO_ROOT) -> Path:
    abs_out = Path(output).absolute()
    for part in (abs_out, *abs_out.parents):
        if part.is_symlink():
            raise BindingError("symlink-in-output-path")
    resolved_repo = repo_root.resolve()
    resolved_out = abs_out.resolve()
    if resolved_out == resolved_repo or resolved_repo in resolved_out.parents:
        raise BindingError("output-path-must-be-outside-git")
    require(not abs_out.exists(), "refusing-to-overwrite-existing-output")
    return abs_out


def _expected_pinned_procedures(repo_root: Path) -> dict[str, str]:
    digests: dict[str, str] = {}
    for key, rel in PINNED_PROCEDURES.items():
        path = repo_root / rel
        require(path.is_file(), f"missing-pinned-procedure:{key}")
        digests[key] = file_sha256(path)
    return digests


def _expected_predecessors(hop2_dir: Path, retire_dir: Path) -> dict[str, str]:
    files = {
        "hop2_summary_md": hop2_dir / "summary.md",
        "hop2_summary_md_sig": hop2_dir / "summary.md.sig",
        "retirement_result_json": retire_dir / "result.json",
        "retirement_result_json_sig": retire_dir / "result.json.sig",
    }
    out: dict[str, str] = {}
    for key, path in files.items():
        require(path.is_file(), f"missing-predecessor-file:{key}")
        out[key] = file_sha256(path)
    return out


def _expected_prior_signed_evidence(evidence_dir: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for folder, (payload_name, has_result) in sorted(PRIOR_SIGNED_428_FOLDERS.items()):
        fdir = evidence_dir / folder
        payload_path = fdir / payload_name
        sig_path = fdir / f"{payload_name}.sig"
        sums_path = fdir / "SHA256SUMS"
        require(
            payload_path.is_file() and sig_path.is_file() and sums_path.is_file(),
            f"missing-prior-signed-evidence:{folder}",
        )
        entry: dict[str, Any] = {
            "payload": payload_name,
            "payloadSha256": file_sha256(payload_path),
            "signatureSha256": file_sha256(sig_path),
            "sha256sumsSha256": file_sha256(sums_path),
        }
        if has_result:
            res_path = fdir / "result.json"
            require(res_path.is_file(), f"missing-prior-signed-result:{folder}")
            entry["resultSha256"] = file_sha256(res_path)
        out[folder] = entry
    return out


def _expected_running_restore_timings(evidence_dir: Path) -> tuple[dt.datetime, dict[str, Any]]:
    rr = _load_json(evidence_dir / RUNNING_RESTORE_FOLDER / "restore-qualification.json")
    completed = parse_utc(rr.get("completedAtUtc"), "invalid-running-restore-completed-at")
    p3 = rr.get("phase3SeparateRunningRestores")
    p4 = rr.get("phase4AuthorityAndRevocation")
    require(isinstance(p3, dict) and isinstance(p4, dict), "invalid-running-restore-phases")
    native_dur = p3.get("nativeK3sRestore", {}).get("durationSeconds")
    app_dur = p3.get("cleanRancherAppRestore", {}).get("durationSeconds")
    auth_dur = p4.get("reconciliationDurationSeconds")
    for name, val in (("nativeK3s", native_dur), ("cleanRancherApp", app_dur), ("authority", auth_dur)):
        require(
            isinstance(val, (int, float))
            and not isinstance(val, bool)
            and math.isfinite(float(val))
            and float(val) > 0.0,
            f"invalid-running-restore-timing:{name}",
        )
    return completed, {
        "p8InitialRancherAppBackup": 5,
        "p8InitialNativeK3sBackup": 2,
        "p8ArchiveInspectionOnly": 1,
        "p8ArchiveInspectionIsNotRunningRestore": True,
        "ac78NativeK3sRunningRestore": native_dur,
        "ac78CleanRancherAppRunningRestore": app_dur,
        "ac78AuthorityReconciliation": auth_dur,
        "timingsAreInitialMeasurementsNotIntegratedRpoRto": True,
    }


def build_closeout_decision(
    *,
    decision_id: str,
    decided_at_utc: str | None = None,
    evidence_dir: Path = EVIDENCE_428,
    repo_root: Path = REPO_ROOT,
    hop2_dir: Path = HOP2_DIR,
    retire_dir: Path = RETIRE_DIR,
    procedure_path: Path = PROCEDURE,
    principal: str = DEFAULT_PRINCIPAL,
    pinned_fp: str = DEFAULT_PINNED_FP,
) -> dict[str, Any]:
    require(
        isinstance(decision_id, str) and bool(DECISION_ID_RE.fullmatch(decision_id)),
        "invalid-decision-id",
    )
    now_iso = (
        decided_at_utc
        if decided_at_utc is not None
        else dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    )
    rr_completed, timings = _expected_running_restore_timings(evidence_dir)
    decided_dt = parse_utc(now_iso, "invalid-decided-at-utc")
    require(decided_dt >= rr_completed, "decided-at-before-running-restore-completion")

    criteria_outcomes: dict[str, dict[str, Any]] = {
        crit: {"status": "accepted", "evidenceFolders": list(folders)}
        for crit, folders in EXPECTED_CRITERIA_EVIDENCE.items()
    }
    criteria_outcomes["AC9"] = {
        "status": "accepted-by-this-decision",
        "evidenceFolders": [decision_id],
    }

    return {
        "schemaVersion": 1,
        "story": "4.28",
        "decisionId": decision_id,
        "namespace": NAMESPACE,
        "approver": "Administrator",
        "principal": principal,
        "pinnedKeyFingerprint": pinned_fp,
        "decidedAtUtc": now_iso,
        "procedureSha256": file_sha256(procedure_path),
        "pinnedProceduresSha256": _expected_pinned_procedures(repo_root),
        "predecessorsSha256": _expected_predecessors(hop2_dir, retire_dir),
        "signedEvidenceSha256": _expected_prior_signed_evidence(evidence_dir),
        "criteriaOutcomes": criteria_outcomes,
        "deployedProfile": {
            "hostPlacement": "bare-metal node1 (192.168.1.30), KVM/QEMU/libvirt guest rancher-mgmt (10.250.28.2) on isolated routed virbr-mgmt (10.250.28.0/29, zero NAT, zero Internet egress)",
            "singleNodeNoHaAccepted": True,
            "sharedHostFailureDomainWithNode1Accepted": True,
            "guestAllocation": "4 vCPU / 16 GiB RAM / 80.01 GiB preallocated qcow2",
            "guestOs": 'Ubuntu-Server 24.04.5 LTS "Noble Numbat" - Release amd64 (20260909)',
            "node1KubeletReserved": "6700m CPU / 26250Mi RAM",
            "node1Allocatable": "25100m CPU / 100391007951 B RAM",
            "k3sVersion": "v1.36.7+k3s1",
            "k3sDatastore": "sqlite-single-node",
            "rancherEdition": "Community",
            "rancherVersion": "v2.16.0",
            "rancherReplicas": 1,
            "backupOperatorChart": "111.0.0+up12.0.0",
            "helmVersion": "v3.22.1",
            "privateEndpointFqdn": "rancher.mgmt.hexalith.com",
            "tlsMode": "privateCA",
            "privateCaSha256": PRIVATE_CA_SHA256,
            "importedClusterId": "c-ncwst",
            "importedClusterName": "hexalith-node1",
            "workloadKubeSystemUid": WORKLOAD_KUBE_SYSTEM_UID,
            "workloadK8sVersion": "v1.36.7",
            "continuousDeliveryEnabled": False,
            "hideLocalAuthProvider": True,
            "bootstrapLocalAdminDisabled": True,
            "namedNativeAdminCn": "hexalith-admin-jpiquot-20261206",
            "soleRancherAdminUserId": "u-bfz73pp7eg",
        },
        "ownership": {
            "soleOwner": principal,
            "deputyPresent": False,
            "scopesOwned": list(EXPECTED_OWNERSHIP_SCOPES),
            "privateTlsCertExpiresDate": "2027-12-06",
            "namedNativeAdminCertExpiresDate": "2027-12-06",
            "ac10ExtraImageDispositionExpiresAtUtc": "2027-03-08T00:00:00Z",
            "epic8OwnsIntegratedRetentionAndRpoRto": True,
            "epic9OwnsRecurringCurrency": True,
            "nativeWorkloadBackupsRemainIndependent": True,
        },
        "measuredTimingsSeconds": timings,
        "releases": {
            "liveOperations": False,
            "story428Acceptance": True,
            "restoredManagerReconnection": False,
            "staging414": False,
            "g1": False,
        },
    }


def validate_closeout_decision(
    payload: dict[str, Any],
    *,
    evidence_dir: Path = EVIDENCE_428,
    repo_root: Path = REPO_ROOT,
    hop2_dir: Path = HOP2_DIR,
    retire_dir: Path = RETIRE_DIR,
    procedure_path: Path = PROCEDURE,
    principal: str = DEFAULT_PRINCIPAL,
    pinned_fp: str = DEFAULT_PINNED_FP,
) -> dict[str, Any]:
    require(isinstance(payload, dict), "closeout-decision-must-be-object")
    require(type(payload.get("schemaVersion")) is int and payload.get("schemaVersion") == 1,
            "unsupported-schema-version")
    require(payload.get("story") == "4.28", "unexpected-story")
    decision_id = payload.get("decisionId")
    require(isinstance(decision_id, str) and bool(DECISION_ID_RE.fullmatch(decision_id)),
            "invalid-decision-id")
    require(payload.get("namespace") == NAMESPACE, "unexpected-namespace")
    require(payload.get("approver") == "Administrator", "unexpected-approver")
    require(payload.get("principal") == principal, "unexpected-principal")
    require(payload.get("pinnedKeyFingerprint") == pinned_fp, "unexpected-pinned-key")

    rr_completed, expected_timings = _expected_running_restore_timings(evidence_dir)
    decided_at = parse_utc(payload.get("decidedAtUtc"), "invalid-decided-at-utc")
    require(decided_at >= rr_completed, "decided-at-before-running-restore-completion")

    require(payload.get("procedureSha256") == file_sha256(procedure_path),
            "closeout-procedure-digest-mismatch")
    require(payload.get("pinnedProceduresSha256") == _expected_pinned_procedures(repo_root),
            "pinned-procedures-digest-mismatch")
    require(payload.get("predecessorsSha256") == _expected_predecessors(hop2_dir, retire_dir),
            "predecessors-digest-mismatch")
    require(payload.get("signedEvidenceSha256") == _expected_prior_signed_evidence(evidence_dir),
            "prior-signed-evidence-digest-mismatch")

    expected_criteria: dict[str, dict[str, Any]] = {
        crit: {"status": "accepted", "evidenceFolders": list(folders)}
        for crit, folders in EXPECTED_CRITERIA_EVIDENCE.items()
    }
    expected_criteria["AC9"] = {
        "status": "accepted-by-this-decision",
        "evidenceFolders": [decision_id],
    }
    require(payload.get("criteriaOutcomes") == expected_criteria, "criteria-outcomes-mismatch")

    expected_template = build_closeout_decision(
        decision_id=decision_id,
        decided_at_utc=payload["decidedAtUtc"],
        evidence_dir=evidence_dir,
        repo_root=repo_root,
        hop2_dir=hop2_dir,
        retire_dir=retire_dir,
        procedure_path=procedure_path,
        principal=principal,
        pinned_fp=pinned_fp,
    )
    require(payload.get("deployedProfile") == expected_template["deployedProfile"],
            "deployed-profile-mismatch")
    require(payload.get("ownership") == expected_template["ownership"],
            "ownership-mismatch")
    require(payload.get("measuredTimingsSeconds") == expected_timings,
            "measured-timings-mismatch")

    releases = payload.get("releases")
    require(isinstance(releases, dict), "missing-releases-block")
    expected_gates = {
        "liveOperations",
        "story428Acceptance",
        "restoredManagerReconnection",
        "staging414",
        "g1",
    }
    require(set(releases.keys()) == expected_gates, "unexpected-releases-keys")
    require(releases.get("story428Acceptance") is True, "closeout-must-accept-story-428")
    for held_gate in ("liveOperations", "restoredManagerReconnection", "staging414", "g1"):
        require(releases.get(held_gate) is False, f"closeout-cannot-release:{held_gate}")

    return {
        "status": "valid-story-4-28-closeout-decision",
        "decisionId": decision_id,
        "decidedAtUtc": decided_at.isoformat().replace("+00:00", "Z"),
        "boundPriorSignedFolders": len(PRIOR_SIGNED_428_FOLDERS),
        "boundPinnedProcedures": len(PINNED_PROCEDURES),
        "story428Accepted": True,
        "heldDownstreamGates": ["liveOperations", "restoredManagerReconnection", "staging414", "g1"],
    }


def verify_signed_closeout_decision(
    input_path: Path,
    signature_path: Path,
    *,
    evidence_dir: Path = EVIDENCE_428,
    repo_root: Path = REPO_ROOT,
    hop2_dir: Path = HOP2_DIR,
    retire_dir: Path = RETIRE_DIR,
    procedure_path: Path = PROCEDURE,
    principal: str = DEFAULT_PRINCIPAL,
    pinned_fp: str = DEFAULT_PINNED_FP,
) -> dict[str, Any]:
    raw = input_path.read_bytes()
    sig_raw = signature_path.read_bytes()
    sig_text = sig_raw.decode("ascii")
    fp = verify_detached_signature(
        raw,
        sig_text,
        principal=principal,
        pinned_fp=pinned_fp,
        namespace=NAMESPACE,
    )
    payload = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=no_duplicates,
        parse_constant=_reject_json_constant,
    )
    summary = validate_closeout_decision(
        payload,
        evidence_dir=evidence_dir,
        repo_root=repo_root,
        hop2_dir=hop2_dir,
        retire_dir=retire_dir,
        procedure_path=procedure_path,
        principal=principal,
        pinned_fp=pinned_fp,
    )
    summary["status"] = "verified-signed-story-4-28-closeout"
    summary["decisionSha256"] = hashlib.sha256(raw).hexdigest()
    summary["signatureSha256"] = hashlib.sha256(sig_raw).hexdigest()
    summary["verifiedSignerFingerprint"] = fp
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_prep = sub.add_parser("prepare", help="write unsigned AC9 final closeout decision with bound digests")
    p_prep.add_argument("--output", type=Path, required=True)
    p_prep.add_argument("--decision-id", required=True)

    p_chk = sub.add_parser("check", help="validate unsigned AC9 closeout decision offline")
    p_chk.add_argument("--input", type=Path, required=True)

    p_ver = sub.add_parser("verify", help="validate AC9 closeout decision and detached SSH signature offline")
    p_ver.add_argument("--input", type=Path, required=True)
    p_ver.add_argument("--signature", type=Path, required=True)

    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            out_path = validate_external_output_path(args.output)
            doc = build_closeout_decision(decision_id=args.decision_id)
            data = (json.dumps(doc, indent=2) + "\n").encode("utf-8")
            evidence.write_new(out_path, data)
            print(json.dumps({
                "status": "unsigned-closeout-decision-written",
                "output": str(out_path),
                "decisionId": doc["decisionId"],
                "sha256": file_sha256(out_path),
                "namespace": NAMESPACE,
                "boundPriorSignedFolders": len(doc["signedEvidenceSha256"]),
                "boundPinnedProcedures": len(doc["pinnedProceduresSha256"]),
            }, indent=2))
            return 0
        if args.command == "check":
            payload = _load_json(args.input)
            summary = validate_closeout_decision(payload)
            print(json.dumps(summary, indent=2))
            return 0
        if args.command == "verify":
            summary = verify_signed_closeout_decision(args.input, args.signature)
            print(json.dumps(summary, indent=2))
            return 0
    except (BindingError, AuthorityLineageError) as exc:
        print(f"story 4.28 closeout check refused: {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        print(f"story 4.28 closeout check refused: unreadable-input ({type(exc).__name__})", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
