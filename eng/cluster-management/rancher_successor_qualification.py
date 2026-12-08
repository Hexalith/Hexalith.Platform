#!/usr/bin/env python3
"""Offline template, schema, digest, and signature verifier for Story 4.28 successor restore & upgrade qualification.

Makes zero network connections and performs zero live cluster operations.
Enforces RANCHER-RECOVERY.md section 4 contracts fail-closed for:
  - Running isolated operational restore qualification (AC7, AC8, AC9)
  - Pinned successor upgrade transition qualification (AC9, AC10)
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
    verify_and_reconcile_ledger,
    verify_detached_signature,
)
import evidence
from rancher_closeout_disposition import verify_signed_disposition
from rancher_image_scan_binding import BindingError, no_duplicates, require


HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
EVIDENCE = REPO_ROOT / "_bmad-output/implementation-artifacts/evidence/epic-4/4-28"
PROCEDURE = HERE / "RANCHER-SUCCESSOR-QUALIFICATION.md"
RECOVERY_RUNBOOK = HERE / "RANCHER-RECOVERY.md"
P3_DECISION = EVIDENCE / "s428-stage-p3-artifacts-20261206/decision.json"
P3_DECISION_SIG = EVIDENCE / "s428-stage-p3-artifacts-20261206/decision.json.sig"
P3_LEDGER = EVIDENCE / "s428-stage-p3-artifacts-20261206/artifact-ledger.json"
P4_DECISION = EVIDENCE / "s428-stage-p4-install-20261206/decision.json"
P4_DECISION_SIG = EVIDENCE / "s428-stage-p4-install-20261206/decision.json.sig"
P8_RESULT = EVIDENCE / "s428-stage-p8-backup-restore-20261206/result.json"
MGMT_CAPTURE_RESULT = EVIDENCE / "s428-management-inventory-20261206t234610z/result.json"
CLOSEOUT_DISPOSITION_DECISION = EVIDENCE / "s428-closeout-disposition-20261208/decision.json"
CLOSEOUT_DISPOSITION_SIG = EVIDENCE / "s428-closeout-disposition-20261208/decision.json.sig"

RESTORE_NAMESPACE = "hexalith-rancher-running-restore"
UPGRADE_NAMESPACE = "hexalith-rancher-upgrade-plan"
WORKLOAD_KUBE_SYSTEM_UID = "b5860674-1d1e-4a3b-b413-e1bb3b9a4557"
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
SEMVER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$", re.IGNORECASE)
K3S_VER_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)\+k3s(\d+)$")
BACKUP_CHART_VER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)\+up(\d+)\.(\d+)\.(\d+)$")
HELM_VER_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
OS_BASELINE_RE = re.compile(
    r"^Ubuntu Server (\d+)\.(\d+)(?:\.(\d+))? LTS amd64"
    r"(?:\s*\((\d{4})-(\d{2})-(\d{2})\s+patched\))?$"
)
PINNED_OS_BASELINE = "Ubuntu Server 24.04.5 LTS amd64"
PLACEHOLDER_PREFIX = "PENDING-"

REQUIRED_BLOCKED_ENDPOINTS = frozenset({
    "live-rancher-https",
    "live-rancher-k3s-api",
    "downstream-node1-kubeadm-api",
    "downstream-agent-tunnel",
    "offsite-s3-and-authority-source",
})
REQUIRED_CREDENTIAL_DENIALS = frozenset({
    "stale-manager-credential",
    "stale-agent-credential",
    "post-cut-revoked-credential",
})
ALLOWED_TARGET_KINDS = frozenset({"isolated-vm", "isolated-netns-host"})
ALLOWED_FENCE_METHODS = frozenset({
    "nftables-and-connect-verify",
    "isolated-netns-and-connect-verify",
    "firewall-and-socket-verify",
})
EXCLUDED_RANCHER_SEMVERS = frozenset({(2, 15, 2), (2, 15, 4)})
FORBIDDEN_LIVE_SURFACE_SUBSTRINGS = (
    "rancher.mgmt.hexalith.com",
    "10.250.28.1",
    "10.250.28.2",
    "192.168.1.30",
    "auth.tache.ai",
    "s3.fr-par.scw.cloud",
    "hexalith-rancher-mgmt-backups",
)
FORBIDDEN_LIVE_HOST_TOKEN_RE = re.compile(
    r"(?<![a-z0-9-])(?:node1|rancher-mgmt)(?![a-z0-9-])", re.IGNORECASE
)
MAX_DRILL_WINDOW = dt.timedelta(hours=8)
MAX_SUPPORT_FRESHNESS = dt.timedelta(hours=24)
MAX_HEAD_FRESHNESS = dt.timedelta(hours=24)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _reject_json_constant(value: str) -> Any:
    raise BindingError(f"non-finite-json-constant:{value}")


def _committed_428_noncovering_digests(evidence_dir: Path = EVIDENCE) -> frozenset[str]:
    digests: set[str] = set()
    if evidence_dir.is_dir():
        for path in evidence_dir.rglob("*"):
            if path.is_file() and not path.is_symlink():
                digests.add(file_sha256(path))
    return frozenset(digests)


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


def require_text(value: Any, code: str) -> str:
    require(isinstance(value, str) and bool(value.strip()), code)
    text = value.strip()
    require(not text.startswith(PLACEHOLDER_PREFIX), f"unresolved-placeholder:{code}")
    return text


def require_non_live_surface(value: Any, code: str) -> str:
    text = require_text(value, code)
    lowered = text.lower()
    for marker in FORBIDDEN_LIVE_SURFACE_SUBSTRINGS:
        require(marker not in lowered, f"live-endpoint-forbidden-in-isolated-surface:{code}")
    require(
        FORBIDDEN_LIVE_HOST_TOKEN_RE.search(lowered) is None,
        f"live-endpoint-forbidden-in-isolated-surface:{code}",
    )
    return text


def require_hex64(value: Any, code: str) -> str:
    text = require_text(value, code)
    require(bool(HEX64_RE.fullmatch(text)), code)
    return text


def require_positive_number(value: Any, code: str) -> float:
    require(
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value > 0,
        code,
    )
    return float(value)


def parse_semver(value: Any, code: str) -> tuple[int, int, int]:
    text = require_text(value, code)
    m = SEMVER_RE.fullmatch(text)
    require(m is not None, code)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def parse_k3s_version(value: Any, code: str) -> tuple[int, int, int, int]:
    text = require_text(value, code)
    m = K3S_VER_RE.fullmatch(text)
    require(m is not None, code)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)))


def parse_backup_chart_version(value: Any, code: str) -> tuple[int, int, int, int, int, int]:
    text = require_text(value, code)
    m = BACKUP_CHART_VER_RE.fullmatch(text)
    require(m is not None, code)
    return tuple(int(g) for g in m.groups())  # type: ignore[return-value]


def parse_helm_version(value: Any, code: str) -> tuple[int, int, int]:
    text = require_text(value, code)
    m = HELM_VER_RE.fullmatch(text)
    require(m is not None, code)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def parse_os_baseline(value: Any, code: str) -> tuple[int, int, int, tuple[int, int, int]]:
    text = require_text(value, code)
    m = OS_BASELINE_RE.fullmatch(text)
    require(m is not None, code)
    major = int(m.group(1))
    minor = int(m.group(2))
    point = int(m.group(3)) if m.group(3) is not None else 0
    if m.group(4) is not None:
        year, month, day = int(m.group(4)), int(m.group(5)), int(m.group(6))
        try:
            dt.date(year, month, day)
        except ValueError as exc:
            raise BindingError(code) from exc
        patch_date = (year, month, day)
    else:
        patch_date = (0, 0, 0)
    return (major, minor, point, patch_date)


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


def pinned_source_baseline(
    *,
    p3_decision_path: Path = P3_DECISION,
    p3_sig_path: Path = P3_DECISION_SIG,
    p3_ledger_path: Path = P3_LEDGER,
    p4_decision_path: Path = P4_DECISION,
    p4_sig_path: Path = P4_DECISION_SIG,
) -> dict[str, Any]:
    p3_dec_raw = p3_decision_path.read_bytes()
    verify_detached_signature(
        p3_dec_raw,
        p3_sig_path.read_text(encoding="ascii"),
        principal=DEFAULT_PRINCIPAL,
        pinned_fp=DEFAULT_PINNED_FP,
        namespace="hexalith-stage-p3-artifacts",
    )
    p3_decision = json.loads(
        p3_dec_raw.decode("utf-8"),
        object_pairs_hook=no_duplicates,
        parse_constant=_reject_json_constant,
    )

    p4_dec_raw = p4_decision_path.read_bytes()
    verify_detached_signature(
        p4_dec_raw,
        p4_sig_path.read_text(encoding="ascii"),
        principal=DEFAULT_PRINCIPAL,
        pinned_fp=DEFAULT_PINNED_FP,
        namespace="hexalith-stage-p4-install",
    )
    p4_decision = json.loads(
        p4_dec_raw.decode("utf-8"),
        object_pairs_hook=no_duplicates,
        parse_constant=_reject_json_constant,
    )

    ledger_raw = p3_ledger_path.read_bytes()
    ledger_sha = hashlib.sha256(ledger_raw).hexdigest()
    require(p3_decision.get("artifactLedgerSha256") == ledger_sha, "p3-decision-ledger-mismatch")
    require(
        p4_decision.get("prerequisitesSha256", {}).get("stage_p3_artifact_ledger_json") == ledger_sha,
        "p4-decision-ledger-mismatch",
    )
    ledger = json.loads(
        ledger_raw.decode("utf-8"),
        object_pairs_hook=no_duplicates,
        parse_constant=_reject_json_constant,
    )
    tup = ledger["tuple"]
    return {
        "osBaseline": PINNED_OS_BASELINE,
        "rancherEdition": tup["rancherEdition"],
        "rancherVersion": tup["rancherVersion"],
        "k3sVersion": tup["k3sVersion"],
        "k3sDatastore": tup["k3sDatastore"],
        "backupOperatorChartVersion": tup["backupOperatorChartVersion"],
        "helmVersion": tup["helmVersion"],
        "p3ArtifactLedgerSha256": ledger_sha,
        "p4BundleManifestSha256": p4_decision["prerequisitesSha256"]["stage_p4_bundle_sha256sums"],
    }


def _deployed_baseline_completed_at(p8_result_path: Path = P8_RESULT) -> dt.datetime:
    doc = json.loads(
        p8_result_path.read_text(encoding="utf-8"),
        object_pairs_hook=no_duplicates,
        parse_constant=_reject_json_constant,
    )
    require(isinstance(doc, dict), "invalid-p8-result-document")
    return parse_utc(doc.get("completedAtUtc"), "invalid-p8-completed-at-utc")


def _restore_earliest_start_at(
    p8_result_path: Path = P8_RESULT,
    mgmt_capture_result_path: Path = MGMT_CAPTURE_RESULT,
) -> dt.datetime:
    p8_ts = _deployed_baseline_completed_at(p8_result_path)
    mgmt_doc = json.loads(
        mgmt_capture_result_path.read_text(encoding="utf-8"),
        object_pairs_hook=no_duplicates,
        parse_constant=_reject_json_constant,
    )
    require(isinstance(mgmt_doc, dict), "invalid-management-capture-document")
    mgmt_ts = parse_utc(mgmt_doc.get("lastRequestUtc"), "invalid-management-capture-timestamp")
    return max(p8_ts, mgmt_ts)


def _verified_committed_ac10_disposition_sha256() -> str | None:
    if not (CLOSEOUT_DISPOSITION_DECISION.is_file() and CLOSEOUT_DISPOSITION_SIG.is_file()):
        return None
    summary = verify_signed_disposition(CLOSEOUT_DISPOSITION_DECISION, CLOSEOUT_DISPOSITION_SIG)
    return summary["decisionSha256"]


def build_restore_template(
    *,
    procedure_path: Path = PROCEDURE,
    runbook_path: Path = RECOVERY_RUNBOOK,
    principal: str = DEFAULT_PRINCIPAL,
    pinned_fp: str = DEFAULT_PINNED_FP,
) -> dict[str, Any]:
    baseline = pinned_source_baseline()
    committed_disp_sha = _verified_committed_ac10_disposition_sha256()
    return {
        "schemaVersion": 1,
        "story": "4.28",
        "attemptId": "PENDING-ATTEMPT-ID",
        "namespace": RESTORE_NAMESPACE,
        "approver": "Administrator",
        "principal": principal,
        "pinnedKeyFingerprint": pinned_fp,
        "procedureSha256": file_sha256(procedure_path),
        "recoveryRunbookSha256": file_sha256(runbook_path),
        "ac10DispositionSha256": committed_disp_sha or "PENDING-64-HEX-SHA256",
        "restoreToolsAndCommandDigestsSha256": "PENDING-64-HEX-SHA256",
        "sourceTuple": baseline,
        "window": {
            "beginUtc": "PENDING-ISO8601-UTC",
            "endUtc": "PENDING-ISO8601-UTC",
        },
        "completedAtUtc": "PENDING-ISO8601-UTC",
        "phase1Fencing": {
            "targetKind": "isolated-vm",
            "targetIdentities": [
                "PENDING-NATIVE-K3S-RESTORE-TARGET-ID",
                "PENDING-CLEAN-RANCHER-APP-RESTORE-TARGET-ID",
            ],
            "receiptSha256": "PENDING-64-HEX-SHA256",
            "preBootVerified": True,
            "postBootWithListenersVerified": True,
            "insideFencePositiveControl": {
                "target": "PENDING-ISOLATED-LOCAL-CONTROL-URL",
                "httpStatus": 200,
            },
            "blockedLiveEndpoints": [
                {
                    "endpoint": ep,
                    "outboundBlocked": True,
                    "inboundBlocked": True,
                    "method": "nftables-and-connect-verify",
                }
                for ep in sorted(REQUIRED_BLOCKED_ENDPOINTS)
            ],
        },
        "phase2BackupVerification": {
            "independentReaderPrincipal": "PENDING-READER-IDENTITY",
            "receiptSha256": "PENDING-64-HEX-SHA256",
            "rancherAppBackup": {
                "objectVersionId": "PENDING-S3-VERSION-ID",
                "objectLockMode": "COMPLIANCE",
                "retentionDays": 30,
                "ciphertextSha256": "PENDING-64-HEX-SHA256",
                "independentDecryptVerified": True,
                "encryptionConfigCustodySeparate": True,
                "backupCutSeq": 2,
            },
            "nativeK3sBackup": {
                "objectVersionId": "PENDING-S3-VERSION-ID",
                "objectLockMode": "COMPLIANCE",
                "retentionDays": 30,
                "ciphertextSha256": "PENDING-64-HEX-SHA256",
                "independentDecryptVerified": True,
                "encryptionKeyCustodySeparate": True,
                "osAndDiskRecoveryMaterialsVerified": True,
                "sqlitePragmaIntegrityCheck": "ok",
                "configAndPkiPresent": True,
                "backupCutSeq": 2,
            },
            "transferredOfflineIntoIsolate": True,
            "downstreamBusinessDataOrExternalEtcdCopied": False,
        },
        "phase3SeparateRunningRestores": {
            "separateTargetStatesUsed": True,
            "nativeK3sRestore": {
                "targetIdentity": "PENDING-NATIVE-K3S-RESTORE-TARGET-ID",
                "receiptSha256": "PENDING-64-HEX-SHA256",
                "bootedRunningK3s": True,
                "k3sVersion": baseline["k3sVersion"],
                "readyzOk": True,
                "expectedCaVerified": True,
                "independentNativeOperatorAccessOk": True,
                "durationSeconds": 0,
            },
            "cleanRancherAppRestore": {
                "targetIdentity": "PENDING-CLEAN-RANCHER-APP-RESTORE-TARGET-ID",
                "receiptSha256": "PENDING-64-HEX-SHA256",
                "cleanIsolatedApiUsed": True,
                "k3sVersion": baseline["k3sVersion"],
                "backupOperatorChartVersion": baseline["backupOperatorChartVersion"],
                "backupCrdChartVersion": baseline["backupOperatorChartVersion"],
                "backupOperatorRestoredSuccessfully": True,
                "rancherServerReady": True,
                "rancherVersion": baseline["rancherVersion"],
                "privateTlsVerified": True,
                "hideLocalAuthProviderTrue": True,
                "bootstrapLocalAdminDisabled": True,
                "revivedUserLocalTokenCount": 0,
                "keycloakOidcSoleAdminVerified": True,
                "continuousDeliveryFalse": True,
                "inheritedFromSqliteCountedAsAppRestore": False,
                "durationSeconds": 0,
            },
        },
        "phase4AuthorityAndRevocation": {
            "receiptSha256": "PENDING-64-HEX-SHA256",
            "simulatedSourceLossWithoutDisruptingLive": True,
            "offsiteHeadIndependentlyAuthenticated": True,
            "lineageVerification": {
                "verified": True,
                "fencedPendingReconnectionApproval": True,
                "deputyPresent": False,
                "backupCutSeq": 2,
                "headSeq": 3,
                "headTimestampUtc": "PENDING-ISO8601-UTC",
                "signedHeadSha256": "PENDING-64-HEX-SHA256",
                "postCutRevocationsApplied": ["PENDING-REVOKED-GRANT-ID"],
            },
            "isolatedServicePositiveControl": {
                "principal": principal,
                "serviceSurface": "PENDING-ISOLATED-SERVICE-URL",
                "httpStatus": 200,
                "usedLiveEndpoint": False,
            },
            "credentialDenials": [
                {
                    "category": cat,
                    "serviceSurface": "PENDING-ISOLATED-SERVICE-URL",
                    "pairedPositiveControl": {
                        "principal": principal,
                        "serviceSurface": "PENDING-ISOLATED-SERVICE-URL",
                        "httpStatus": 200,
                        "usedLiveEndpoint": False,
                    },
                    "serviceRefusalStatus": 401,
                    "boundaryDropCountedAsAuthDenial": False,
                    "observedOutcome": "denied",
                }
                for cat in sorted(REQUIRED_CREDENTIAL_DENIALS)
            ],
            "reconciliationDurationSeconds": 0,
        },
        "phase5NativeContinuityAndFinalFence": {
            "receiptSha256": "PENDING-64-HEX-SHA256",
            "rancherUnreachableDuringNativeCheck": True,
            "directWorkloadKubeSystemUid": WORKLOAD_KUBE_SYSTEM_UID,
            "representativeAuthorizedMaintenanceOperation": "PENDING-NATIVE-OPERATION-DESCRIPTION",
            "isHealthReadOnly": False,
            "succeeded": True,
            "finalFencingReadbackPassed": True,
            "targetRemainsDisconnected": True,
            "reconnected": False,
            "timingsSeparatedFromArchiveAndLab": True,
        },
        "releases": {
            "restoredManagerReconnection": False,
            "story428Acceptance": False,
            "staging414": False,
            "g1": False,
        },
    }


def validate_restore_qualification(
    payload: dict[str, Any],
    *,
    procedure_path: Path = PROCEDURE,
    runbook_path: Path = RECOVERY_RUNBOOK,
    principal: str = DEFAULT_PRINCIPAL,
    pinned_fp: str = DEFAULT_PINNED_FP,
    ledger_dir: Path | None = None,
) -> dict[str, Any]:
    require(isinstance(payload, dict), "restore-record-must-be-object")
    schema_ver = payload.get("schemaVersion")
    require(type(schema_ver) is int and schema_ver == 1, "unsupported-schema-version")
    require(payload.get("story") == "4.28", "unexpected-story")
    attempt_id = require_text(payload.get("attemptId"), "invalid-attempt-id")
    require(payload.get("namespace") == RESTORE_NAMESPACE, "unexpected-namespace")
    require(payload.get("approver") == "Administrator", "unexpected-approver")
    require(payload.get("principal") == principal, "unexpected-principal")
    require(payload.get("pinnedKeyFingerprint") == pinned_fp, "unexpected-pinned-key")
    proc_sha = file_sha256(procedure_path)
    runbook_sha = file_sha256(runbook_path)
    require(payload.get("procedureSha256") == proc_sha,
            "procedure-digest-mismatch")
    require(payload.get("recoveryRunbookSha256") == runbook_sha,
            "recovery-runbook-digest-mismatch")
    ac10_disp_sha = require_hex64(payload.get("ac10DispositionSha256"), "invalid-ac10-disposition-sha256")
    tools_sha = require_hex64(payload.get("restoreToolsAndCommandDigestsSha256"),
                              "invalid-restore-tools-digests-sha256")

    expected_baseline = pinned_source_baseline()
    require(payload.get("sourceTuple") == expected_baseline, "source-tuple-mismatch")

    window = payload.get("window")
    require(isinstance(window, dict), "missing-window")
    begin = parse_utc(window.get("beginUtc"), "invalid-window-begin")
    end = parse_utc(window.get("endUtc"), "invalid-window-end")
    require(begin < end and (end - begin) <= MAX_DRILL_WINDOW, "invalid-drill-window")
    baseline_ts = _restore_earliest_start_at()
    require(begin >= baseline_ts, "restore-window-before-deployed-baseline")
    completed = parse_utc(payload.get("completedAtUtc"), "invalid-completed-at-utc")
    require(begin <= completed <= end, "completed-outside-window")

    # Phase 1: Bidirectional fencing
    p1 = payload.get("phase1Fencing")
    require(isinstance(p1, dict), "missing-phase1-fencing")
    require(p1.get("targetKind") in ALLOWED_TARGET_KINDS, "invalid-fencing-target-kind")
    fenced_targets_raw = p1.get("targetIdentities")
    require(
        isinstance(fenced_targets_raw, list) and len(fenced_targets_raw) == 2,
        "invalid-fencing-target-identities",
    )
    fenced_targets = [
        require_non_live_surface(tid, "invalid-fencing-target-identity") for tid in fenced_targets_raw
    ]
    require(len(set(fenced_targets)) == 2, "duplicate-fencing-target-identity")
    p1_receipt = require_hex64(p1.get("receiptSha256"), "invalid-phase1-receipt-sha256")
    require(p1.get("preBootVerified") is True, "pre-boot-fencing-required")
    require(p1.get("postBootWithListenersVerified") is True, "post-boot-fencing-required")
    pos1 = p1.get("insideFencePositiveControl")
    require(
        isinstance(pos1, dict)
        and type(pos1.get("httpStatus")) is int
        and pos1.get("httpStatus") == 200,
        "invalid-phase1-positive-control",
    )
    require_non_live_surface(pos1.get("target"), "invalid-phase1-positive-control-target")

    blocked = p1.get("blockedLiveEndpoints")
    require(isinstance(blocked, list), "blocked-endpoints-must-be-list")
    seen_eps: set[str] = set()
    for row in blocked:
        require(isinstance(row, dict), "blocked-endpoint-row-invalid")
        ep = row.get("endpoint")
        require(isinstance(ep, str) and ep in REQUIRED_BLOCKED_ENDPOINTS and ep not in seen_eps,
                "unexpected-or-duplicate-blocked-endpoint")
        seen_eps.add(ep)
        require(row.get("outboundBlocked") is True and row.get("inboundBlocked") is True,
                f"bidirectional-fence-required:{ep}")
        require(row.get("method") in ALLOWED_FENCE_METHODS, f"invalid-fence-method:{ep}")
    require(seen_eps == REQUIRED_BLOCKED_ENDPOINTS, "incomplete-blocked-live-endpoints")

    # Phase 2: Dual backup verification
    p2 = payload.get("phase2BackupVerification")
    require(isinstance(p2, dict), "missing-phase2-backup")
    require_text(p2.get("independentReaderPrincipal"), "invalid-independent-reader")
    p2_receipt = require_hex64(p2.get("receiptSha256"), "invalid-phase2-receipt-sha256")
    app_b = p2.get("rancherAppBackup")
    k3s_b = p2.get("nativeK3sBackup")
    require(isinstance(app_b, dict) and isinstance(k3s_b, dict), "missing-dual-backup-records")
    app_ver_id = require_text(app_b.get("objectVersionId"), "invalid-app-backup-version")
    require(app_b.get("objectLockMode") == "COMPLIANCE", "app-backup-compliance-lock-required")
    require(isinstance(app_b.get("retentionDays"), int) and not isinstance(app_b.get("retentionDays"), bool)
            and app_b["retentionDays"] >= 30, "app-backup-retention-too-short")
    app_cipher_sha = require_hex64(app_b.get("ciphertextSha256"), "invalid-app-backup-ciphertext-sha256")
    require(app_b.get("independentDecryptVerified") is True, "app-backup-decrypt-required")
    require(app_b.get("encryptionConfigCustodySeparate") is True, "app-backup-separate-custody-required")
    cut_seq = app_b.get("backupCutSeq")
    require(isinstance(cut_seq, int) and not isinstance(cut_seq, bool) and cut_seq >= 1,
            "invalid-backup-cut-seq")

    k3s_ver_id = require_text(k3s_b.get("objectVersionId"), "invalid-k3s-backup-version")
    require(k3s_b.get("objectLockMode") == "COMPLIANCE", "k3s-backup-compliance-lock-required")
    require(isinstance(k3s_b.get("retentionDays"), int) and not isinstance(k3s_b.get("retentionDays"), bool)
            and k3s_b["retentionDays"] >= 30, "k3s-backup-retention-too-short")
    k3s_cipher_sha = require_hex64(k3s_b.get("ciphertextSha256"), "invalid-k3s-backup-ciphertext-sha256")
    require(k3s_b.get("independentDecryptVerified") is True, "k3s-backup-decrypt-required")
    require(k3s_b.get("encryptionKeyCustodySeparate") is True, "k3s-backup-separate-key-custody-required")
    require(k3s_b.get("osAndDiskRecoveryMaterialsVerified") is True,
            "k3s-os-and-disk-recovery-materials-required")
    require(k3s_b.get("sqlitePragmaIntegrityCheck") == "ok", "k3s-sqlite-integrity-required")
    require(k3s_b.get("configAndPkiPresent") is True, "k3s-config-and-pki-required")
    k3s_cut_seq = k3s_b.get("backupCutSeq")
    require(type(k3s_cut_seq) is int and k3s_cut_seq >= 1, "invalid-k3s-backup-cut-seq")
    require(k3s_cut_seq == cut_seq, "dual-backup-cut-seq-mismatch")
    require(app_ver_id != k3s_ver_id, "dual-backup-object-versions-must-be-distinct")
    require(app_cipher_sha != k3s_cipher_sha, "dual-backup-ciphertexts-must-be-distinct")
    require(p2.get("transferredOfflineIntoIsolate") is True, "offline-transfer-into-isolate-required")
    require(p2.get("downstreamBusinessDataOrExternalEtcdCopied") is False,
            "downstream-data-or-etcd-forbidden-in-manager-restore")

    # Phase 3: Separate running restores
    p3 = payload.get("phase3SeparateRunningRestores")
    require(isinstance(p3, dict), "missing-phase3-restores")
    require(p3.get("separateTargetStatesUsed") is True, "separate-target-states-required")
    nat_r = p3.get("nativeK3sRestore")
    app_r = p3.get("cleanRancherAppRestore")
    require(isinstance(nat_r, dict) and isinstance(app_r, dict), "missing-restore-subpaths")
    nat_target = require_non_live_surface(nat_r.get("targetIdentity"), "invalid-native-restore-target-identity")
    nat_receipt = require_hex64(nat_r.get("receiptSha256"), "invalid-native-restore-receipt-sha256")
    require(nat_r.get("bootedRunningK3s") is True, "running-k3s-boot-required")
    require(nat_r.get("k3sVersion") == expected_baseline["k3sVersion"], "restored-k3s-version-mismatch")
    require(nat_r.get("readyzOk") is True, "restored-k3s-readyz-required")
    require(nat_r.get("expectedCaVerified") is True, "restored-k3s-ca-required")
    require(nat_r.get("independentNativeOperatorAccessOk") is True, "restored-k3s-operator-access-required")
    native_dur = require_positive_number(nat_r.get("durationSeconds"), "invalid-native-restore-duration")

    app_target = require_non_live_surface(app_r.get("targetIdentity"), "invalid-app-restore-target-identity")
    require(app_target != nat_target, "restore-paths-must-use-distinct-target-identities")
    require(
        set(fenced_targets) == {nat_target, app_target},
        "phase1-fencing-target-identities-mismatch",
    )
    app_receipt = require_hex64(app_r.get("receiptSha256"), "invalid-app-restore-receipt-sha256")
    require(app_r.get("cleanIsolatedApiUsed") is True, "clean-isolated-api-required-for-app-restore")
    require(app_r.get("k3sVersion") == expected_baseline["k3sVersion"],
            "app-restore-k3s-version-mismatch")
    require(app_r.get("backupOperatorChartVersion") == expected_baseline["backupOperatorChartVersion"],
            "app-restore-backup-operator-chart-version-mismatch")
    require(app_r.get("backupCrdChartVersion") == expected_baseline["backupOperatorChartVersion"],
            "app-restore-backup-crd-chart-version-mismatch")
    require(app_r.get("backupOperatorRestoredSuccessfully") is True, "backup-operator-restore-required")
    require(app_r.get("rancherServerReady") is True, "restored-rancher-ready-required")
    require(app_r.get("rancherVersion") == expected_baseline["rancherVersion"],
            "restored-rancher-version-mismatch")
    require(app_r.get("privateTlsVerified") is True, "restored-rancher-tls-required")
    require(app_r.get("hideLocalAuthProviderTrue") is True, "restored-local-auth-must-stay-hidden")
    require(app_r.get("bootstrapLocalAdminDisabled") is True, "restored-bootstrap-admin-must-stay-disabled")
    revived_tokens = app_r.get("revivedUserLocalTokenCount")
    require(isinstance(revived_tokens, int) and not isinstance(revived_tokens, bool) and revived_tokens == 0,
            "restored-revived-local-tokens-must-be-zero")
    require(app_r.get("keycloakOidcSoleAdminVerified") is True,
            "restored-keycloak-sole-admin-required")
    require(app_r.get("continuousDeliveryFalse") is True, "restored-fleet-cd-must-stay-disabled")
    require(app_r.get("inheritedFromSqliteCountedAsAppRestore") is False,
            "cannot-count-sqlite-inheritance-as-app-restore")
    app_dur = require_positive_number(app_r.get("durationSeconds"), "invalid-app-restore-duration")

    # Phase 4: Authority lineage reconciliation & service-level denials
    p4 = payload.get("phase4AuthorityAndRevocation")
    require(isinstance(p4, dict), "missing-phase4-authority")
    p4_receipt = require_hex64(p4.get("receiptSha256"), "invalid-phase4-receipt-sha256")
    require(p4.get("simulatedSourceLossWithoutDisruptingLive") is True, "simulated-source-loss-required")
    require(p4.get("offsiteHeadIndependentlyAuthenticated") is True, "offsite-head-auth-required")
    lin = p4.get("lineageVerification")
    require(isinstance(lin, dict), "missing-lineage-verification")
    require(lin.get("verified") is True, "lineage-must-verify")
    require(lin.get("fencedPendingReconnectionApproval") is True, "lineage-must-keep-fenced")
    require(lin.get("deputyPresent") is False, "unauthorized-deputy-in-restored-authority")
    lin_cut_seq = lin.get("backupCutSeq")
    require(type(lin_cut_seq) is int and lin_cut_seq == cut_seq, "lineage-backup-cut-mismatch")
    head_seq = lin.get("headSeq")
    require(isinstance(head_seq, int) and not isinstance(head_seq, bool) and head_seq > cut_seq,
            "lineage-head-must-cover-post-cut-revocation")
    head_ts = parse_utc(lin.get("headTimestampUtc"), "invalid-lineage-head-timestamp")
    require(dt.timedelta(0) <= (completed - head_ts) <= MAX_HEAD_FRESHNESS,
            "lineage-head-stale-or-future")
    signed_head_sha = require_hex64(lin.get("signedHeadSha256"), "invalid-signed-head-sha256")
    revoked = lin.get("postCutRevocationsApplied")
    require(isinstance(revoked, list) and len(revoked) > 0, "post-cut-revocations-required")
    for gid in revoked:
        require_text(gid, "invalid-revoked-grant-id")
    require(len(set(revoked)) == len(revoked), "duplicate-post-cut-revocation-id")

    ledger_replayed = False
    if ledger_dir is not None:
        reconciled = verify_and_reconcile_ledger(
            ledger_dir,
            expected_offsite_head_sha256=signed_head_sha,
            backup_cut_seq=cut_seq,
            principal=principal,
            pinned_fp=pinned_fp,
        )
        require(reconciled["verified"] is True, "ledger-replay-not-verified")
        require(reconciled["fencedPendingReconnectionApproval"] is True, "ledger-replay-not-fenced")
        require(reconciled["deputyPresent"] is False, "ledger-replay-deputy-present")
        require(reconciled["headSeq"] == head_seq, "ledger-replay-head-seq-mismatch")
        reconciled_head_ts = parse_utc(
            reconciled.get("headTimestampUtc"), "ledger-replay-head-timestamp-missing"
        )
        require(reconciled_head_ts == head_ts, "ledger-replay-head-timestamp-mismatch")
        require(reconciled["postCutRevocationsApplied"] == sorted(revoked),
                "ledger-replay-post-cut-revocations-mismatch")
        require(
            not reconciled.get("nonGenesisActiveGrantIds")
            and reconciled.get("activeGrantIds") == [reconciled.get("genesisGrantId")],
            "ledger-replay-unexpected-active-grant",
        )
        ledger_replayed = True

    pos4 = p4.get("isolatedServicePositiveControl")
    require(isinstance(pos4, dict), "missing-phase4-positive-control")
    require(pos4.get("principal") == principal, "phase4-positive-principal-mismatch")
    require_non_live_surface(pos4.get("serviceSurface"), "phase4-positive-service-surface-required")
    require(type(pos4.get("httpStatus")) is int and pos4.get("httpStatus") == 200,
            "phase4-positive-control-must-return-200")
    require(pos4.get("usedLiveEndpoint") is False, "positive-control-cannot-use-live-endpoint")

    denials = p4.get("credentialDenials")
    require(isinstance(denials, list), "credential-denials-must-be-list")
    seen_cats: set[str] = set()
    for row in denials:
        require(isinstance(row, dict), "credential-denial-row-invalid")
        cat = row.get("category")
        require(isinstance(cat, str) and cat in REQUIRED_CREDENTIAL_DENIALS and cat not in seen_cats,
                "unexpected-or-duplicate-credential-denial")
        seen_cats.add(cat)
        denial_surface = require_non_live_surface(row.get("serviceSurface"), f"denial-service-surface-required:{cat}")
        paired_pos = row.get("pairedPositiveControl")
        require(isinstance(paired_pos, dict), f"missing-paired-positive-control:{cat}")
        require(paired_pos.get("principal") == principal, f"paired-positive-principal-mismatch:{cat}")
        paired_surface = require_non_live_surface(
            paired_pos.get("serviceSurface"),
            f"paired-positive-service-surface-required:{cat}",
        )
        require(paired_surface == denial_surface, f"paired-positive-service-surface-mismatch:{cat}")
        require(
            type(paired_pos.get("httpStatus")) is int and paired_pos.get("httpStatus") == 200,
            f"paired-positive-control-must-return-200:{cat}",
        )
        require(
            paired_pos.get("usedLiveEndpoint") is False,
            f"paired-positive-control-cannot-use-live-endpoint:{cat}",
        )
        refusal_status = row.get("serviceRefusalStatus")
        require(type(refusal_status) is int and refusal_status in (401, 403),
                f"explicit-http-service-refusal-required:{cat}")
        require(row.get("boundaryDropCountedAsAuthDenial") is False,
                f"boundary-drop-is-not-auth-denial:{cat}")
        require(row.get("observedOutcome") == "denied", f"credential-not-denied:{cat}")
    require(seen_cats == REQUIRED_CREDENTIAL_DENIALS, "incomplete-credential-denials")
    auth_dur = require_positive_number(p4.get("reconciliationDurationSeconds"),
                                       "invalid-reconciliation-duration")

    # Phase 5: Native continuity & final fence
    p5 = payload.get("phase5NativeContinuityAndFinalFence")
    require(isinstance(p5, dict), "missing-phase5-continuity")
    p5_receipt = require_hex64(p5.get("receiptSha256"), "invalid-phase5-receipt-sha256")
    phase_receipts = (p1_receipt, p2_receipt, nat_receipt, app_receipt, p4_receipt, p5_receipt)
    require(len(set(phase_receipts)) == len(phase_receipts), "phase-receipts-must-be-distinct")
    all_restore_digests = (
        expected_baseline["p3ArtifactLedgerSha256"],
        expected_baseline["p4BundleManifestSha256"],
        proc_sha,
        runbook_sha,
        ac10_disp_sha,
        tools_sha,
        app_cipher_sha,
        k3s_cipher_sha,
        signed_head_sha,
        *phase_receipts,
    )
    require(
        len(set(all_restore_digests)) == len(all_restore_digests),
        "restore-artifact-and-receipt-digests-must-be-distinct",
    )
    committed_noncovering = _committed_428_noncovering_digests()
    verified_disp_sha = _verified_committed_ac10_disposition_sha256()
    ac10_noncovering = (
        committed_noncovering - {verified_disp_sha}
        if verified_disp_sha is not None
        else committed_noncovering
    )
    require(
        ac10_disp_sha not in ac10_noncovering,
        "restore-digest-reuses-committed-noncovering-evidence",
    )
    restore_non_disp_digests = (
        tools_sha,
        app_cipher_sha,
        k3s_cipher_sha,
        signed_head_sha,
        *phase_receipts,
    )
    require(
        not (set(restore_non_disp_digests) & committed_noncovering),
        "restore-digest-reuses-committed-noncovering-evidence",
    )
    require(p5.get("rancherUnreachableDuringNativeCheck") is True,
            "rancher-must-be-unreachable-during-native-check")
    require(p5.get("directWorkloadKubeSystemUid") == WORKLOAD_KUBE_SYSTEM_UID,
            "workload-kube-system-uid-mismatch")
    require_text(p5.get("representativeAuthorizedMaintenanceOperation"),
                 "native-maintenance-operation-required")
    require(p5.get("isHealthReadOnly") is False, "native-maintenance-cannot-be-health-read-only")
    require(p5.get("succeeded") is True, "native-maintenance-must-succeed")
    require(p5.get("finalFencingReadbackPassed") is True, "final-fencing-readback-required")
    require(p5.get("targetRemainsDisconnected") is True and p5.get("reconnected") is False,
            "restored-target-must-stay-disconnected")
    require(p5.get("timingsSeparatedFromArchiveAndLab") is True,
            "timings-must-stay-separated-from-archive-and-lab")

    releases = payload.get("releases")
    require(isinstance(releases, dict), "missing-releases-block")
    expected_restore_gates = {"restoredManagerReconnection", "story428Acceptance", "staging414", "g1"}
    require(set(releases.keys()) == expected_restore_gates, "unexpected-releases-keys")
    for gate in expected_restore_gates:
        require(releases.get(gate) is False, f"restore-qualification-cannot-release:{gate}")

    return {
        "status": "valid-running-restore-qualification",
        "attemptId": attempt_id,
        "targetKind": p1["targetKind"],
        "authorityLedgerReplayed": ledger_replayed,
        "timingsSeconds": {
            "nativeK3sRestore": native_dur,
            "cleanRancherAppRestore": app_dur,
            "authorityReconciliation": auth_dur,
        },
        "targetRemainsDisconnected": True,
        "releasesGranted": [],
    }


def build_upgrade_template(
    *,
    procedure_path: Path = PROCEDURE,
    runbook_path: Path = RECOVERY_RUNBOOK,
    principal: str = DEFAULT_PRINCIPAL,
    pinned_fp: str = DEFAULT_PINNED_FP,
) -> dict[str, Any]:
    return {
        "schemaVersion": 1,
        "story": "4.28",
        "planId": "PENDING-UPGRADE-PLAN-ID",
        "namespace": UPGRADE_NAMESPACE,
        "approver": "Administrator",
        "principal": principal,
        "pinnedKeyFingerprint": pinned_fp,
        "decidedAtUtc": "PENDING-ISO8601-UTC",
        "procedureSha256": file_sha256(procedure_path),
        "recoveryRunbookSha256": file_sha256(runbook_path),
        "stopAndForwardRecoveryProcedureSha256": "PENDING-64-HEX-SHA256",
        "sourceTuple": pinned_source_baseline(),
        "preChangeRecoveryPoints": {
            "rancherAppBackupSha256": "PENDING-64-HEX-SHA256",
            "nativeK3sBackupSha256": "PENDING-64-HEX-SHA256",
        },
        "candidateTransitions": [
            {
                "order": 1,
                "osBaseline": "PENDING-OS-VERSION",
                "k3sVersion": "PENDING-K3S-VERSION",
                "rancherEdition": "Community",
                "rancherVersion": "PENDING-RANCHER-VERSION",
                "license": "Apache-2.0",
                "backupOperatorChartVersion": "PENDING-BACKUP-CHART-VERSION",
                "backupCrdChartVersion": "PENDING-BACKUP-CRD-CHART-VERSION",
                "helmVersion": "PENDING-HELM-VERSION",
                "artifactBundleSha256": "PENDING-64-HEX-SHA256",
                "renderedManifestsSha256": "PENDING-64-HEX-SHA256",
                "realizedImagesLedgerSha256": "PENDING-64-HEX-SHA256",
                "commandAndToolDigestsSha256": "PENDING-64-HEX-SHA256",
                "hostingSupportVerifiedAtUtc": "PENDING-ISO8601-UTC",
                "downstreamImportSupportVerifiedAtUtc": "PENDING-ISO8601-UTC",
                "advisoriesVerifiedAtUtc": "PENDING-ISO8601-UTC",
                "ac10ArtifactGateReopened": True,
                "renderedAndRealizedImagesBound": True,
                "scannerAndDbIdentityBound": True,
            }
        ],
        "preChangeRecoveryPointsVerified": True,
        "independentNativeAccessVerified": True,
        "fencedRehearsalRequiredBeforeLive": True,
        "downstreamCompatibilityUsesIsolatedFixtureOnly": True,
        "automaticDowngrade": False,
        "automaticReconnect": False,
        "downstreamAutoUpgrade": False,
        "releases": {
            "liveUpgradeWindow": False,
            "story428Acceptance": False,
            "staging414": False,
            "g1": False,
        },
    }


def validate_upgrade_plan(
    payload: dict[str, Any],
    *,
    procedure_path: Path = PROCEDURE,
    runbook_path: Path = RECOVERY_RUNBOOK,
    principal: str = DEFAULT_PRINCIPAL,
    pinned_fp: str = DEFAULT_PINNED_FP,
) -> dict[str, Any]:
    require(isinstance(payload, dict), "upgrade-plan-must-be-object")
    schema_ver = payload.get("schemaVersion")
    require(type(schema_ver) is int and schema_ver == 1, "unsupported-schema-version")
    require(payload.get("story") == "4.28", "unexpected-story")
    plan_id = require_text(payload.get("planId"), "invalid-plan-id")
    require(payload.get("namespace") == UPGRADE_NAMESPACE, "unexpected-namespace")
    require(payload.get("approver") == "Administrator", "unexpected-approver")
    require(payload.get("principal") == principal, "unexpected-principal")
    require(payload.get("pinnedKeyFingerprint") == pinned_fp, "unexpected-pinned-key")
    decided_at = parse_utc(payload.get("decidedAtUtc"), "invalid-decided-at-utc")
    require(decided_at >= _deployed_baseline_completed_at(), "upgrade-plan-before-deployed-baseline")
    proc_sha = file_sha256(procedure_path)
    runbook_sha = file_sha256(runbook_path)
    require(payload.get("procedureSha256") == proc_sha,
            "procedure-digest-mismatch")
    require(payload.get("recoveryRunbookSha256") == runbook_sha,
            "recovery-runbook-digest-mismatch")
    stop_proc_sha = require_hex64(
        payload.get("stopAndForwardRecoveryProcedureSha256"),
        "invalid-stop-forward-recovery-procedure-sha256",
    )
    baseline = pinned_source_baseline()
    require(payload.get("sourceTuple") == baseline, "source-tuple-mismatch")

    rec_pts = payload.get("preChangeRecoveryPoints")
    require(isinstance(rec_pts, dict), "missing-pre-change-recovery-points")
    app_rec_sha = require_hex64(rec_pts.get("rancherAppBackupSha256"), "invalid-pre-change-app-backup-sha256")
    k3s_rec_sha = require_hex64(rec_pts.get("nativeK3sBackupSha256"), "invalid-pre-change-k3s-backup-sha256")
    require(app_rec_sha != k3s_rec_sha, "pre-change-recovery-points-must-be-distinct")
    plan_level_digests = (
        baseline["p3ArtifactLedgerSha256"],
        baseline["p4BundleManifestSha256"],
        proc_sha,
        runbook_sha,
        stop_proc_sha,
        app_rec_sha,
        k3s_rec_sha,
    )
    require(
        len(set(plan_level_digests)) == len(plan_level_digests),
        "upgrade-plan-digests-must-be-distinct",
    )
    committed_noncovering = _committed_428_noncovering_digests()
    require(
        not ({stop_proc_sha, app_rec_sha, k3s_rec_sha} & committed_noncovering),
        "upgrade-plan-digest-reuses-committed-noncovering-evidence",
    )
    plan_level_digest_set = set(plan_level_digests)
    seen_transition_artifacts: set[str] = set()
    seen_transition_cmds: set[str] = set()

    transitions = payload.get("candidateTransitions")
    require(isinstance(transitions, list) and len(transitions) >= 1,
            "candidate-transitions-required")
    prev_os_ver = parse_os_baseline(baseline["osBaseline"], "invalid-baseline-os-baseline")
    prev_rancher_ver = parse_semver(baseline["rancherVersion"], "invalid-baseline-rancher-version")
    prev_k3s_ver = parse_k3s_version(baseline["k3sVersion"], "invalid-baseline-k3s-version")
    prev_backup_chart_ver = parse_backup_chart_version(
        baseline["backupOperatorChartVersion"], "invalid-baseline-backup-chart-version"
    )
    prev_backup_crd_ver = prev_backup_chart_ver
    prev_helm_ver = parse_helm_version(baseline["helmVersion"], "invalid-baseline-helm-version")
    baseline_date = _deployed_baseline_completed_at().date()
    decided_date = decided_at.date()
    for idx, step in enumerate(transitions, start=1):
        require(isinstance(step, dict), f"transition-invalid:{idx}")
        order = step.get("order")
        require(isinstance(order, int) and not isinstance(order, bool) and order == idx,
                f"transition-order-mismatch:{idx}")
        os_ver = parse_os_baseline(step.get("osBaseline"), f"invalid-os-baseline:{idx}")
        if os_ver[3] != (0, 0, 0):
            patch_dt = dt.date(*os_ver[3])
            require(
                baseline_date <= patch_dt <= decided_date,
                f"os-patch-date-out-of-bounds:{idx}",
            )
        require(os_ver >= prev_os_ver, f"os-version-downgrade:{idx}")
        k3s_ver = parse_k3s_version(step.get("k3sVersion"), f"invalid-k3s-version:{idx}")
        require(k3s_ver >= prev_k3s_ver, f"k3s-version-downgrade:{idx}")
        require(step.get("rancherEdition") == "Community", f"community-edition-required:{idx}")
        r_ver_tuple = parse_semver(step.get("rancherVersion"), f"invalid-rancher-semver:{idx}")
        require(r_ver_tuple not in EXCLUDED_RANCHER_SEMVERS,
                f"excluded-rancher-version:{step.get('rancherVersion')}")
        require(r_ver_tuple >= prev_rancher_ver, f"rancher-version-downgrade:{idx}")
        require(step.get("license") == "Apache-2.0", f"open-source-license-required:{idx}")
        bc_ver = parse_backup_chart_version(
            step.get("backupOperatorChartVersion"), f"invalid-backup-chart-version:{idx}"
        )
        require(
            bc_ver[:3] >= prev_backup_chart_ver[:3] and bc_ver[3:] >= prev_backup_chart_ver[3:],
            f"backup-chart-version-downgrade:{idx}",
        )
        bcrd_ver = parse_backup_chart_version(
            step.get("backupCrdChartVersion"), f"invalid-backup-crd-chart-version:{idx}"
        )
        require(
            bcrd_ver[:3] >= prev_backup_crd_ver[:3] and bcrd_ver[3:] >= prev_backup_crd_ver[3:],
            f"backup-crd-chart-version-downgrade:{idx}",
        )
        require(bc_ver == bcrd_ver, f"backup-chart-and-crd-version-mismatch:{idx}")
        helm_ver = parse_helm_version(step.get("helmVersion"), f"invalid-helm-version:{idx}")
        require(helm_ver >= prev_helm_ver, f"helm-version-downgrade:{idx}")
        advanced = (
            os_ver > prev_os_ver
            or k3s_ver > prev_k3s_ver
            or r_ver_tuple > prev_rancher_ver
            or bc_ver != prev_backup_chart_ver
            or bcrd_ver != prev_backup_crd_ver
            or helm_ver > prev_helm_ver
        )
        require(advanced, f"transition-must-advance-component:{idx}")
        prev_os_ver = os_ver
        prev_k3s_ver = k3s_ver
        prev_rancher_ver = r_ver_tuple
        prev_backup_chart_ver = bc_ver
        prev_backup_crd_ver = bcrd_ver
        prev_helm_ver = helm_ver
        art_sha = require_hex64(step.get("artifactBundleSha256"), f"artifact-bundle-sha256-required:{idx}")
        rend_sha = require_hex64(step.get("renderedManifestsSha256"), f"rendered-manifests-sha256-required:{idx}")
        img_sha = require_hex64(step.get("realizedImagesLedgerSha256"), f"realized-images-ledger-sha256-required:{idx}")
        cmd_sha = require_hex64(step.get("commandAndToolDigestsSha256"), f"command-tool-digests-sha256-required:{idx}")
        step_digests = (art_sha, rend_sha, img_sha, cmd_sha)
        require(
            len(set(step_digests)) == len(step_digests)
            and not (set(step_digests) & plan_level_digest_set),
            f"transition-digests-must-be-distinct:{idx}",
        )
        require(
            not (set(step_digests) & committed_noncovering),
            f"transition-digest-reuses-committed-noncovering-evidence:{idx}",
        )
        step_unique_artifacts = (art_sha, rend_sha, img_sha)
        require(
            not (set(step_unique_artifacts) & seen_transition_artifacts)
            and cmd_sha not in seen_transition_artifacts
            and not (set(step_unique_artifacts) & seen_transition_cmds),
            f"duplicate-transition-artifact-digest:{idx}",
        )
        seen_transition_artifacts.update(step_unique_artifacts)
        seen_transition_cmds.add(cmd_sha)

        host_ts = parse_utc(step.get("hostingSupportVerifiedAtUtc"), f"hosting-support-time-invalid:{idx}")
        imp_ts = parse_utc(step.get("downstreamImportSupportVerifiedAtUtc"),
                           f"import-support-time-invalid:{idx}")
        adv_ts = parse_utc(step.get("advisoriesVerifiedAtUtc"), f"advisories-time-invalid:{idx}")
        require(dt.timedelta(0) <= (decided_at - host_ts) <= MAX_SUPPORT_FRESHNESS,
                f"hosting-support-stale-or-future:{idx}")
        require(dt.timedelta(0) <= (decided_at - imp_ts) <= MAX_SUPPORT_FRESHNESS,
                f"import-support-stale-or-future:{idx}")
        require(dt.timedelta(0) <= (decided_at - adv_ts) <= MAX_SUPPORT_FRESHNESS,
                f"advisories-verification-stale-or-future:{idx}")
        require(step.get("ac10ArtifactGateReopened") is True, f"ac10-gate-must-reopen:{idx}")
        require(step.get("renderedAndRealizedImagesBound") is True, f"images-must-be-bound:{idx}")
        require(step.get("scannerAndDbIdentityBound") is True, f"scanner-db-must-be-bound:{idx}")

    require(payload.get("preChangeRecoveryPointsVerified") is True, "pre-change-recovery-required")
    require(payload.get("independentNativeAccessVerified") is True, "native-access-required")
    require(payload.get("fencedRehearsalRequiredBeforeLive") is True, "fenced-rehearsal-required")
    require(payload.get("downstreamCompatibilityUsesIsolatedFixtureOnly") is True,
            "downstream-compatibility-must-use-isolated-fixture")
    require(payload.get("automaticDowngrade") is False, "automatic-downgrade-forbidden")
    require(payload.get("automaticReconnect") is False, "automatic-reconnect-forbidden")
    require(payload.get("downstreamAutoUpgrade") is False, "downstream-auto-upgrade-forbidden")

    releases = payload.get("releases")
    require(isinstance(releases, dict), "missing-releases-block")
    expected_upgrade_gates = {"liveUpgradeWindow", "story428Acceptance", "staging414", "g1"}
    require(set(releases.keys()) == expected_upgrade_gates, "unexpected-releases-keys")
    for gate in expected_upgrade_gates:
        require(releases.get(gate) is False, f"upgrade-plan-cannot-release:{gate}")

    return {
        "status": "valid-successor-upgrade-plan",
        "planId": plan_id,
        "transitionCount": len(transitions),
        "releasesGranted": [],
    }


def verify_signed(
    input_path: Path,
    signature_path: Path,
    *,
    kind: str,
    procedure_path: Path = PROCEDURE,
    runbook_path: Path = RECOVERY_RUNBOOK,
    principal: str = DEFAULT_PRINCIPAL,
    pinned_fp: str = DEFAULT_PINNED_FP,
    ledger_dir: Path | None = None,
) -> dict[str, Any]:
    require(kind in ("restore", "upgrade"), "invalid-qualification-kind")
    namespace = RESTORE_NAMESPACE if kind == "restore" else UPGRADE_NAMESPACE
    raw = input_path.read_bytes()
    sig_raw = signature_path.read_bytes()
    sig_text = sig_raw.decode("ascii")
    fp = verify_detached_signature(
        raw, sig_text, principal=principal, pinned_fp=pinned_fp, namespace=namespace
    )
    payload = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=no_duplicates,
        parse_constant=_reject_json_constant,
    )
    if kind == "restore":
        require(ledger_dir is not None, "restore-verify-requires-ledger-dir")
        summary = validate_restore_qualification(
            payload,
            procedure_path=procedure_path,
            runbook_path=runbook_path,
            principal=principal,
            pinned_fp=pinned_fp,
            ledger_dir=ledger_dir,
        )
        summary["status"] = "verified-signed-running-restore-qualification"
    else:
        summary = validate_upgrade_plan(
            payload,
            procedure_path=procedure_path,
            runbook_path=runbook_path,
            principal=principal,
            pinned_fp=pinned_fp,
        )
        summary["status"] = "verified-signed-successor-upgrade-plan"
    summary["payloadSha256"] = hashlib.sha256(raw).hexdigest()
    summary["signatureSha256"] = hashlib.sha256(sig_raw).hexdigest()
    summary["verifiedSignerFingerprint"] = fp
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    for prefix in ("restore", "upgrade"):
        p_t = sub.add_parser(f"{prefix}-template")
        p_t.add_argument("--output", type=Path, required=True)
        p_c = sub.add_parser(f"{prefix}-check")
        p_c.add_argument("--input", type=Path, required=True)
        if prefix == "restore":
            p_c.add_argument("--ledger-dir", type=Path, default=None)
        p_v = sub.add_parser(f"{prefix}-verify")
        p_v.add_argument("--input", type=Path, required=True)
        p_v.add_argument("--signature", type=Path, required=True)
        if prefix == "restore":
            p_v.add_argument("--ledger-dir", type=Path, required=True)

    args = parser.parse_args(argv)
    try:
        if args.command == "restore-template":
            out_path = validate_external_output_path(args.output)
            tpl = build_restore_template()
            evidence.write_new(out_path, (json.dumps(tpl, indent=2) + "\n").encode("utf-8"))
            print(json.dumps({"status": "unsigned-restore-template-written", "output": str(out_path),
                              "sha256": file_sha256(out_path)}, indent=2))
            return 0
        if args.command == "upgrade-template":
            out_path = validate_external_output_path(args.output)
            tpl = build_upgrade_template()
            evidence.write_new(out_path, (json.dumps(tpl, indent=2) + "\n").encode("utf-8"))
            print(json.dumps({"status": "unsigned-upgrade-template-written", "output": str(out_path),
                              "sha256": file_sha256(out_path)}, indent=2))
            return 0
        if args.command == "restore-check":
            payload = json.loads(
                args.input.read_text(encoding="utf-8"),
                object_pairs_hook=no_duplicates,
                parse_constant=_reject_json_constant,
            )
            print(json.dumps(validate_restore_qualification(payload, ledger_dir=args.ledger_dir), indent=2))
            return 0
        if args.command == "upgrade-check":
            payload = json.loads(
                args.input.read_text(encoding="utf-8"),
                object_pairs_hook=no_duplicates,
                parse_constant=_reject_json_constant,
            )
            print(json.dumps(validate_upgrade_plan(payload), indent=2))
            return 0
        if args.command == "restore-verify":
            print(json.dumps(verify_signed(
                args.input, args.signature, kind="restore", ledger_dir=args.ledger_dir
            ), indent=2))
            return 0
        if args.command == "upgrade-verify":
            print(json.dumps(verify_signed(args.input, args.signature, kind="upgrade"), indent=2))
            return 0
    except (BindingError, AuthorityLineageError) as exc:
        print(f"successor qualification refused: {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError) as exc:
        print(f"successor qualification refused: invalid-or-unreadable-input ({type(exc).__name__})",
              file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
