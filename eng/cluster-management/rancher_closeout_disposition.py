#!/usr/bin/env python3
"""Offline template, schema, digest, and signature verifier for Story 4.28 historical & AC10 dispositions.

Makes zero network connections and performs zero live cluster operations.
Reconciles:
  1. Historical Stage P2 launch timestamp / user-data mismatch.
  2. Historical Stage P8 post-start runner edit discrepancy.
  3. Historical and forward AC10 dispositions for the five P4 receipt-only system
     images plus rancher/cluster-api-controller and the P6 workload webhook index
     from management-image-archive-reconciliation.json.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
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
EVIDENCE = REPO_ROOT / "_bmad-output/implementation-artifacts/evidence/epic-4/4-28"
PROCEDURE = HERE / "RANCHER-CLOSEOUT-DISPOSITION.md"
RECONCILIATION = EVIDENCE / "management-image-archive-reconciliation.json"
P2_DIR = EVIDENCE / "s428-stage-p2-vm-20261206"
P3_DIR = EVIDENCE / "s428-stage-p3-artifacts-20261206"
P4_DIR = EVIDENCE / "s428-stage-p4-install-20261206"
P4_RESULT = P4_DIR / "result.json"
P6_DIR = EVIDENCE / "s428-stage-p6-import-20261206"
P8_DIR = EVIDENCE / "s428-stage-p8-backup-restore-20261206"
P8_RUNNER = HERE / "run_stage_p8_backup_restore.sh"
MGMT_CAPTURE_RESULT = EVIDENCE / "s428-management-inventory-20261206t234610z/result.json"

NAMESPACE = "hexalith-rancher-closeout-disposition"
RECONSTRUCTED_EARLIER_P2_DECISION_SHA256 = (
    "0d5e0b4f0e90c1cbb9320ad7470f7d92001a6a658361cee049b2fe98b154f61e"
)
P8_DECISION_BOUND_RUNNER_SHA256 = (
    "ba83366943062ba0c1d86b5465ffd8e7aa37ce1e0439f73022ba7908448a5c09"
)

P4_KEY_TO_REPO = {
    "rancher-webhook": "rancher/rancher-webhook",
    "rancher-fleet": "rancher/fleet",
    "rancher-fleet-agent": "rancher/fleet-agent",
    "rancher-system-upgrade-controller": "rancher/system-upgrade-controller",
    "rancher-turtles": "rancher/turtles",
}
CAPI_EXPECTED_FINDINGS = {
    "critical": 0,
    "high": 1,
    "medium": 3,
    "low": 0,
    "unknown": 1,
}

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
SHA256_DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
DIGEST_REF_RE = re.compile(r"^[a-z0-9./_-]+@sha256:[0-9a-f]{64}$")
PLACEHOLDER_PREFIX = "PENDING-"

P2_DISPOSITIONS = frozenset({
    "credit-with-later-verified-final-state",
    "require-remediation-before-closeout",
    "recovered-contemporaneous-signature",
})
P8_DISPOSITIONS = frozenset({
    "credit-backup-and-archive-check-only-require-running-restore",
    "require-full-p8-rerun",
    "recovered-signed-amendment",
})
FORWARD_IMAGE_ACTIONS = frozenset({
    "retain-with-accepted-residual-risk",
    "retain-with-equivalent-provenance",
    "replace-before-closeout",
})
CAPI_MANIFEST_RESOLUTIONS = frozenset({
    "accepted-at-config-and-layer-level",
    "resolved-via-runtime-manifest",
    "replace-before-closeout",
})
REQUIRED_SEVERITIES = ("critical", "high", "medium", "low", "unknown")


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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


def require_nonempty_text(value: Any, code: str) -> str:
    require(isinstance(value, str) and bool(value.strip()), code)
    text = value.strip()
    require(not text.startswith(PLACEHOLDER_PREFIX), f"unresolved-placeholder:{code}")
    return text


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


def _reject_json_constant(value: str) -> Any:
    raise BindingError(f"non-finite-json-constant:{value}")


def load_committed_scan_findings(p4_result_path: Path = P4_RESULT) -> dict[str, dict[str, int]]:
    data = json.loads(
        p4_result_path.read_text(encoding="utf-8"),
        object_pairs_hook=no_duplicates,
        parse_constant=_reject_json_constant,
    )
    require(isinstance(data, dict), "invalid-p4-result-document")
    rows = data.get("internalSystemImagesVerifiedAndScanned")
    require(isinstance(rows, list) and len(rows) == len(P4_KEY_TO_REPO),
            "invalid-p4-scan-cohort")
    findings_by_repo: dict[str, dict[str, int]] = {}
    for row in rows:
        require(isinstance(row, dict), "invalid-p4-scan-row")
        key = row.get("key")
        require(key in P4_KEY_TO_REPO, f"unexpected-p4-scan-key:{key}")
        repo = P4_KEY_TO_REPO[key]
        require(repo not in findings_by_repo, f"duplicate-p4-scan-key:{key}")
        counts = row.get("severityCounts")
        require(isinstance(counts, dict), f"missing-p4-severity-counts:{key}")
        normalized: dict[str, int] = {}
        for sev in REQUIRED_SEVERITIES:
            require(sev.upper() in counts, f"missing-p4-severity-count:{key}:{sev}")
            val = counts[sev.upper()]
            require(isinstance(val, int) and not isinstance(val, bool) and val >= 0,
                    f"invalid-p4-severity-count:{key}:{sev}")
            normalized[sev] = val
        findings_by_repo[repo] = normalized
    require(len(findings_by_repo) == len(P4_KEY_TO_REPO), "incomplete-p4-scan-cohort")
    findings_by_repo["rancher/cluster-api-controller"] = dict(CAPI_EXPECTED_FINDINGS)
    return findings_by_repo


def _committed_428_noncovering_digests(evidence_dir: Path = EVIDENCE) -> frozenset[str]:
    digests: set[str] = set()
    if evidence_dir.is_dir():
        for path in evidence_dir.rglob("*"):
            if path.is_file():
                digests.add(file_sha256(path))
    return frozenset(digests)


def _known_noncovering_ac10_digests(
    *,
    p3_dir: Path = P3_DIR,
    p4_dir: Path = P4_DIR,
    p4_result_path: Path | None = None,
    p6_dir: Path = P6_DIR,
    procedure_path: Path = PROCEDURE,
    reconciliation_path: Path = RECONCILIATION,
    evidence_dir: Path = EVIDENCE,
    extras: dict[str, dict[str, Any]] | None = None,
) -> frozenset[str]:
    candidates = [
        p3_dir / "decision.json",
        p3_dir / "decision.json.sig",
        p3_dir / "artifact-ledger.json",
        p4_dir / "decision.json",
        p4_dir / "decision.json.sig",
        p4_result_path if p4_result_path is not None else (p4_dir / "result.json"),
        p6_dir / "decision.json",
        p6_dir / "decision.json.sig",
        p6_dir / "result.json",
        procedure_path,
        reconciliation_path,
    ]
    digests = set(_committed_428_noncovering_digests(evidence_dir))
    digests.update(file_sha256(path) for path in candidates if path.is_file())
    if extras:
        for row in extras.values():
            for field in ("archiveSha256", "sbomSha256", "scanSha256"):
                val = row.get(field)
                if isinstance(val, str) and HEX64_RE.fullmatch(val):
                    digests.add(val)
    return frozenset(digests)


def load_extra_image_expectations(
    reconciliation_path: Path = RECONCILIATION,
) -> tuple[str, dict[str, dict[str, Any]], dict[str, Any]]:
    raw = reconciliation_path.read_bytes()
    rec_sha = hashlib.sha256(raw).hexdigest()
    data = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=no_duplicates,
        parse_constant=_reject_json_constant,
    )
    require(isinstance(data, dict), "invalid-reconciliation-input")
    require(data.get("story") == "4.28" and data.get("status") == "image-content-bindings-verified",
            "invalid-reconciliation-input")
    observations = data.get("observations")
    require(isinstance(observations, list), "invalid-reconciliation-input")
    extras: dict[str, dict[str, Any]] = {}
    for row in observations:
        require(isinstance(row, dict), "invalid-reconciliation-row")
        if row.get("retainedEvidence") == "signed-p3-scan-and-signed-p4-archive":
            continue
        repo = row["repository"]
        require(repo not in extras, "duplicate-reconciliation-image")
        extras[repo] = row
    require(len(extras) == 6 and "rancher/cluster-api-controller" in extras,
            "unexpected-extra-image-cohort")
    p6_webhook = data.get("p6WorkloadWebhook")
    require(isinstance(p6_webhook, dict), "missing-p6-workload-webhook-in-reconciliation")
    for field in ("observed", "retainedScanSubject", "scanBinding", "approval"):
        require(isinstance(p6_webhook.get(field), str) and bool(p6_webhook[field]),
                f"invalid-p6-workload-webhook-field:{field}")
    return rec_sha, extras, p6_webhook


def build_template(
    *,
    procedure_path: Path = PROCEDURE,
    reconciliation_path: Path = RECONCILIATION,
    p2_dir: Path = P2_DIR,
    p4_result_path: Path = P4_RESULT,
    p8_dir: Path = P8_DIR,
    p8_runner_path: Path = P8_RUNNER,
    principal: str = DEFAULT_PRINCIPAL,
    pinned_fp: str = DEFAULT_PINNED_FP,
) -> dict[str, Any]:
    rec_sha, extras, p6_webhook = load_extra_image_expectations(reconciliation_path)
    expected_findings = load_committed_scan_findings(p4_result_path)
    images = []
    for repo in sorted(extras):
        row = extras[repo]
        entry: dict[str, Any] = {
            "repository": repo,
            "retainedEvidence": row["retainedEvidence"],
            "scannedImage": row["scannedImage"],
            "archiveSha256": row["archiveSha256"],
            "runtimeImageId": row["runtimeImageId"],
            "runtimeBinding": row["runtimeBinding"],
            "sbomSha256": row["sbomSha256"],
            "scanSha256": row["scanSha256"],
            "historical": {
                "preUseApprovalEstablished": False,
                "contemporaneousApprovalSha256": None,
                "contemporaneousApprovalSignatureSha256": None,
                "omissionImpact": "PENDING-ADMINISTRATOR-HISTORICAL-ASSESSMENT",
            },
            "forward": {
                "action": "PENDING-ADMINISTRATOR-ACTION",
                "scannerImageDigest": "PENDING-SCANNER-IMAGE@sha256:0000",
                "vulnerabilityDbUpdatedAtUtc": "PENDING-ISO8601-UTC",
                "findings": dict(expected_findings[repo]),
                "provenanceBasis": "PENDING-ADMINISTRATOR-PROVENANCE-BASIS",
                "mitigation": "PENDING-ADMINISTRATOR-MITIGATION",
                "expiresAtUtc": "PENDING-ISO8601-UTC",
                "owner": principal,
            },
        }
        if repo == "rancher/cluster-api-controller":
            entry["forward"]["runtimeManifestResolution"] = "PENDING-ADMINISTRATOR-RESOLUTION"
            entry["forward"]["resolvedRuntimeManifestDigest"] = None
        images.append(entry)

    return {
        "schemaVersion": 1,
        "story": "4.28",
        "decisionId": "PENDING-DISPOSITION-ID",
        "namespace": NAMESPACE,
        "approver": "Administrator",
        "principal": principal,
        "pinnedKeyFingerprint": pinned_fp,
        "decidedAtUtc": "PENDING-ISO8601-UTC",
        "procedureSha256": file_sha256(procedure_path),
        "reconciliationSha256": rec_sha,
        "p2LaunchDiscrepancy": {
            "p2DecisionSha256": file_sha256(p2_dir / "decision.json"),
            "p2LaunchReceiptSha256": file_sha256(p2_dir / "launch-result.json"),
            "p2FinalResultSha256": file_sha256(p2_dir / "result.json"),
            "reconstructedEarlierDecisionSha256": RECONSTRUCTED_EARLIER_P2_DECISION_SHA256,
            "historicalGapAcknowledged": True,
            "backdatedApprovalClaimed": False,
            "disposition": "PENDING-P2-DISPOSITION",
            "contemporaneousDecisionSha256": None,
            "contemporaneousSignatureSha256": None,
            "rationale": "PENDING-ADMINISTRATOR-RATIONALE",
            "successorProofRequired": [
                "PENDING-SUCCESSOR-PROOF-OR-EMPTY-IF-RECOVERED"
            ],
        },
        "p8RunnerDiscrepancy": {
            "p8DecisionSha256": file_sha256(p8_dir / "decision.json"),
            "p8ResultSha256": file_sha256(p8_dir / "result.json"),
            "decisionBoundRunnerSha256": P8_DECISION_BOUND_RUNNER_SHA256,
            "executedCheckoutRunnerSha256": file_sha256(p8_runner_path),
            "historicalGapAcknowledged": True,
            "backdatedApprovalClaimed": False,
            "creditsArchiveVerificationOnly": True,
            "runningIsolatedRestoreStillRequired": True,
            "disposition": "PENDING-P8-DISPOSITION",
            "signedAmendmentSha256": None,
            "signedAmendmentSignatureSha256": None,
            "rationale": "PENDING-ADMINISTRATOR-RATIONALE",
        },
        "ac10ExtraImages": images,
        "p6WorkloadWebhookDisposition": {
            "observed": p6_webhook["observed"],
            "retainedScanSubject": p6_webhook["retainedScanSubject"],
            "scanBinding": p6_webhook["scanBinding"],
            "approval": p6_webhook["approval"],
            "historical": {
                "preUseApprovalEstablished": False,
                "contemporaneousApprovalSha256": None,
                "contemporaneousApprovalSignatureSha256": None,
                "omissionImpact": "PENDING-ADMINISTRATOR-HISTORICAL-ASSESSMENT",
            },
            "forward": {
                "action": "PENDING-ADMINISTRATOR-ACTION",
                "scannerImageDigest": "PENDING-SCANNER-IMAGE@sha256:0000",
                "vulnerabilityDbUpdatedAtUtc": "PENDING-ISO8601-UTC",
                "findings": dict(expected_findings["rancher/rancher-webhook"]),
                "provenanceBasis": "PENDING-ADMINISTRATOR-PROVENANCE-BASIS",
                "mitigation": "PENDING-ADMINISTRATOR-MITIGATION",
                "expiresAtUtc": "PENDING-ISO8601-UTC",
                "owner": principal,
            },
        },
        "releases": {
            "liveOperations": False,
            "story428Acceptance": False,
            "restoredManagerReconnection": False,
            "staging414": False,
            "g1": False,
        },
    }


def _validate_image_historical_and_forward(
    item: dict[str, Any],
    *,
    label: str,
    expected_findings: dict[str, int],
    decided_at: dt.datetime,
    principal: str,
    noncovering_digests: frozenset[str],
) -> str:
    hist = item.get("historical")
    require(isinstance(hist, dict), f"ac10-missing-historical:{label}")
    pre_use = hist.get("preUseApprovalEstablished")
    contemp = hist.get("contemporaneousApprovalSha256")
    contemp_sig = hist.get("contemporaneousApprovalSignatureSha256")
    require(isinstance(pre_use, bool), f"ac10-invalid-pre-use-flag:{label}")
    if pre_use:
        require(
            isinstance(contemp, str)
            and bool(HEX64_RE.fullmatch(contemp))
            and contemp not in noncovering_digests,
            f"ac10-pre-use-approval-requires-contemporaneous-sha256:{label}",
        )
        require(
            isinstance(contemp_sig, str)
            and bool(HEX64_RE.fullmatch(contemp_sig))
            and contemp_sig not in noncovering_digests
            and contemp_sig != contemp,
            f"ac10-pre-use-approval-requires-contemporaneous-signature-sha256:{label}",
        )
    else:
        require(contemp is None, f"ac10-unexpected-contemporaneous-approval:{label}")
        require(contemp_sig is None, f"ac10-unexpected-contemporaneous-approval-signature:{label}")
    require_nonempty_text(hist.get("omissionImpact"), f"ac10-historical-impact-required:{label}")

    fwd = item.get("forward")
    require(isinstance(fwd, dict), f"ac10-missing-forward:{label}")
    action = require_nonempty_text(fwd.get("action"), f"ac10-action-required:{label}")
    require(action in FORWARD_IMAGE_ACTIONS, f"ac10-unknown-action:{label}")
    scanner_ref = require_nonempty_text(fwd.get("scannerImageDigest"),
                                        f"ac10-scanner-digest-required:{label}")
    require(bool(DIGEST_REF_RE.fullmatch(scanner_ref)), f"ac10-invalid-scanner-digest:{label}")
    vuln_db_ts = parse_utc(fwd.get("vulnerabilityDbUpdatedAtUtc"), f"ac10-invalid-vuln-db-time:{label}")
    require(vuln_db_ts <= decided_at, f"ac10-vuln-db-time-in-future:{label}")

    findings = fwd.get("findings")
    require(isinstance(findings, dict) and set(findings.keys()) == set(REQUIRED_SEVERITIES),
            f"ac10-invalid-findings-schema:{label}")
    for sev in REQUIRED_SEVERITIES:
        val = findings[sev]
        require(isinstance(val, int) and not isinstance(val, bool) and val >= 0,
                f"ac10-invalid-finding-count:{label}:{sev}")
    require(findings == expected_findings, f"ac10-findings-mismatch:{label}")

    require_nonempty_text(fwd.get("provenanceBasis"), f"ac10-provenance-basis-required:{label}")
    require_nonempty_text(fwd.get("mitigation"), f"ac10-mitigation-required:{label}")
    expires_at = parse_utc(fwd.get("expiresAtUtc"), f"ac10-invalid-expiry:{label}")
    require(expires_at > decided_at, f"ac10-expiry-must-follow-decision:{label}")
    require(fwd.get("owner") == principal, f"ac10-owner-must-be-sole-admin:{label}")

    if findings["critical"] > 0 or findings["high"] > 0:
        require(action != "retain-with-equivalent-provenance",
                f"ac10-high-or-critical-requires-risk-acceptance-or-replacement:{label}")
    return action


def validate_disposition(
    payload: dict[str, Any],
    *,
    procedure_path: Path = PROCEDURE,
    reconciliation_path: Path = RECONCILIATION,
    p2_dir: Path = P2_DIR,
    p4_result_path: Path = P4_RESULT,
    p8_dir: Path = P8_DIR,
    p8_runner_path: Path = P8_RUNNER,
    mgmt_capture_result_path: Path = MGMT_CAPTURE_RESULT,
    principal: str = DEFAULT_PRINCIPAL,
    pinned_fp: str = DEFAULT_PINNED_FP,
) -> dict[str, Any]:
    require(isinstance(payload, dict), "disposition-must-be-object")
    schema_ver = payload.get("schemaVersion")
    require(type(schema_ver) is int and schema_ver == 1, "unsupported-schema-version")
    require(payload.get("story") == "4.28", "unexpected-story")
    decision_id = require_nonempty_text(payload.get("decisionId"), "invalid-decision-id")
    require(payload.get("namespace") == NAMESPACE, "unexpected-namespace")
    require(payload.get("approver") == "Administrator", "unexpected-approver")
    require(payload.get("principal") == principal, "unexpected-principal")
    require(payload.get("pinnedKeyFingerprint") == pinned_fp, "unexpected-pinned-key")
    decided_at = parse_utc(payload.get("decidedAtUtc"), "invalid-decided-at-utc")
    p8_result_doc = json.loads(
        (p8_dir / "result.json").read_text(encoding="utf-8"),
        object_pairs_hook=no_duplicates,
        parse_constant=_reject_json_constant,
    )
    require(isinstance(p8_result_doc, dict), "invalid-p8-result-document")
    p8_completed_at = parse_utc(p8_result_doc.get("completedAtUtc"), "invalid-p8-completed-at-utc")
    rec_doc = json.loads(
        reconciliation_path.read_text(encoding="utf-8"),
        object_pairs_hook=no_duplicates,
        parse_constant=_reject_json_constant,
    )
    require(isinstance(rec_doc, dict), "reconciliation-root-not-object")
    require(
        file_sha256(mgmt_capture_result_path) == rec_doc.get("managementCaptureResultSha256"),
        "management-capture-result-digest-mismatch",
    )
    mgmt_capture_doc = json.loads(
        mgmt_capture_result_path.read_text(encoding="utf-8"),
        object_pairs_hook=no_duplicates,
        parse_constant=_reject_json_constant,
    )
    require(isinstance(mgmt_capture_doc, dict), "invalid-management-capture-document")
    mgmt_completed_at = parse_utc(
        mgmt_capture_doc.get("lastRequestUtc"),
        "invalid-management-capture-timestamp",
    )
    min_decided_at = max(p8_completed_at, mgmt_completed_at)
    require(decided_at >= min_decided_at, "decided-at-before-historical-execution")

    procedure_sha = file_sha256(procedure_path)
    require(payload.get("procedureSha256") == procedure_sha,
            "procedure-digest-mismatch")
    rec_sha, extras, p6_webhook = load_extra_image_expectations(reconciliation_path)
    expected_findings = load_committed_scan_findings(p4_result_path)
    require(payload.get("reconciliationSha256") == rec_sha, "reconciliation-digest-mismatch")

    committed_noncovering = _committed_428_noncovering_digests()

    # P2 historical launch discrepancy
    p2 = payload.get("p2LaunchDiscrepancy")
    require(isinstance(p2, dict), "missing-p2-discrepancy")
    p2_decision_sha = file_sha256(p2_dir / "decision.json")
    p2_decision_sig_sha = file_sha256(p2_dir / "decision.json.sig")
    p2_launch_sha = file_sha256(p2_dir / "launch-result.json")
    p2_final_sha = file_sha256(p2_dir / "result.json")
    require(p2.get("p2DecisionSha256") == p2_decision_sha,
            "p2-decision-digest-mismatch")
    require(p2.get("p2LaunchReceiptSha256") == p2_launch_sha,
            "p2-launch-receipt-digest-mismatch")
    require(p2.get("p2FinalResultSha256") == p2_final_sha,
            "p2-final-result-digest-mismatch")
    require(p2.get("reconstructedEarlierDecisionSha256") == RECONSTRUCTED_EARLIER_P2_DECISION_SHA256,
            "p2-earlier-decision-digest-mismatch")
    require(p2.get("historicalGapAcknowledged") is True, "p2-gap-must-be-acknowledged")
    require(p2.get("backdatedApprovalClaimed") is False, "p2-backdated-approval-forbidden")
    p2_disp = require_nonempty_text(p2.get("disposition"), "p2-invalid-disposition")
    require(p2_disp in P2_DISPOSITIONS, "p2-unknown-disposition")
    require_nonempty_text(p2.get("rationale"), "p2-rationale-required")
    p2_contemp_dec = p2.get("contemporaneousDecisionSha256")
    p2_sig = p2.get("contemporaneousSignatureSha256")
    p8_exec_runner_sha = file_sha256(p8_runner_path)
    shared_noncovering = committed_noncovering | frozenset({
        RECONSTRUCTED_EARLIER_P2_DECISION_SHA256,
        P8_DECISION_BOUND_RUNNER_SHA256,
        p8_exec_runner_sha,
        procedure_sha,
        rec_sha,
    })
    p2_noncovering = shared_noncovering | frozenset({
        p2_decision_sha,
        p2_decision_sig_sha,
        p2_launch_sha,
        p2_final_sha,
    })
    p2_recovery_digests: frozenset[str] = frozenset()
    if p2_disp == "recovered-contemporaneous-signature":
        require(
            isinstance(p2_contemp_dec, str)
            and bool(HEX64_RE.fullmatch(p2_contemp_dec))
            and p2_contemp_dec not in p2_noncovering,
            "p2-contemporaneous-decision-sha256-required",
        )
        require(
            isinstance(p2_sig, str)
            and bool(HEX64_RE.fullmatch(p2_sig))
            and p2_sig not in p2_noncovering
            and p2_sig != p2_contemp_dec,
            "p2-contemporaneous-signature-sha256-required",
        )
        p2_recovery_digests = frozenset({p2_contemp_dec, p2_sig})
    else:
        require(p2_contemp_dec is None, "p2-unexpected-contemporaneous-decision")
        require(p2_sig is None, "p2-unexpected-contemporaneous-signature")
    p2_proofs = p2.get("successorProofRequired")
    require(isinstance(p2_proofs, list), "p2-successor-proof-must-be-list")
    if p2_disp == "require-remediation-before-closeout":
        require(len(p2_proofs) >= 1, "p2-remediation-requires-successor-proof")
    for item in p2_proofs:
        require_nonempty_text(item, "p2-successor-proof-item-invalid")

    # P8 historical runner discrepancy
    p8 = payload.get("p8RunnerDiscrepancy")
    require(isinstance(p8, dict), "missing-p8-discrepancy")
    p8_decision_sha = file_sha256(p8_dir / "decision.json")
    p8_decision_sig_sha = file_sha256(p8_dir / "decision.json.sig")
    p8_result_sha = file_sha256(p8_dir / "result.json")
    require(p8.get("p8DecisionSha256") == p8_decision_sha,
            "p8-decision-digest-mismatch")
    require(p8.get("p8ResultSha256") == p8_result_sha,
            "p8-result-digest-mismatch")
    require(p8.get("decisionBoundRunnerSha256") == P8_DECISION_BOUND_RUNNER_SHA256,
            "p8-bound-runner-digest-mismatch")
    require(p8.get("executedCheckoutRunnerSha256") == p8_exec_runner_sha,
            "p8-executed-runner-digest-mismatch")
    require(p8.get("historicalGapAcknowledged") is True, "p8-gap-must-be-acknowledged")
    require(p8.get("backdatedApprovalClaimed") is False, "p8-backdated-approval-forbidden")
    require(p8.get("runningIsolatedRestoreStillRequired") is True,
            "p8-running-isolated-restore-remains-mandatory")
    p8_disp = require_nonempty_text(p8.get("disposition"), "p8-invalid-disposition")
    require(p8_disp in P8_DISPOSITIONS, "p8-unknown-disposition")
    if p8_disp == "require-full-p8-rerun":
        require(p8.get("creditsArchiveVerificationOnly") is False,
                "p8-full-rerun-cannot-credit-archive-verification")
    else:
        require(p8.get("creditsArchiveVerificationOnly") is True,
                "p8-cannot-claim-running-restore")
    require_nonempty_text(p8.get("rationale"), "p8-rationale-required")
    p8_amend = p8.get("signedAmendmentSha256")
    p8_amend_sig = p8.get("signedAmendmentSignatureSha256")
    p8_noncovering = shared_noncovering | frozenset({
        p8_decision_sha,
        p8_decision_sig_sha,
        p8_result_sha,
    })
    p8_recovery_digests: frozenset[str] = frozenset()
    if p8_disp == "recovered-signed-amendment":
        require(
            isinstance(p8_amend, str)
            and bool(HEX64_RE.fullmatch(p8_amend))
            and p8_amend not in p8_noncovering
            and p8_amend not in p2_recovery_digests,
            "p8-signed-amendment-sha256-required",
        )
        require(
            isinstance(p8_amend_sig, str)
            and bool(HEX64_RE.fullmatch(p8_amend_sig))
            and p8_amend_sig not in p8_noncovering
            and p8_amend_sig not in p2_recovery_digests
            and p8_amend_sig != p8_amend,
            "p8-signed-amendment-signature-sha256-required",
        )
        p8_recovery_digests = frozenset({p8_amend, p8_amend_sig})
    else:
        require(p8_amend is None, "p8-unexpected-signed-amendment")
        require(p8_amend_sig is None, "p8-unexpected-signed-amendment-signature")

    noncovering_ac10 = (
        shared_noncovering
        | p2_recovery_digests
        | p8_recovery_digests
        | _known_noncovering_ac10_digests(
            p4_result_path=p4_result_path,
            procedure_path=procedure_path,
            reconciliation_path=reconciliation_path,
            extras=extras,
        )
    )

    # AC10 extra images (5 P4 receipt-only + cluster-api-controller)
    images = payload.get("ac10ExtraImages")
    require(isinstance(images, list) and len(images) == len(extras),
            "ac10-extra-image-count-mismatch")
    seen: set[str] = set()
    image_actions: dict[str, str] = {}
    for item in images:
        require(isinstance(item, dict), "ac10-image-entry-must-be-object")
        repo = item.get("repository")
        require(isinstance(repo, str) and repo in extras and repo not in seen,
                "ac10-unexpected-or-duplicate-image")
        seen.add(repo)
        expected = extras[repo]
        for field in (
            "retainedEvidence",
            "scannedImage",
            "archiveSha256",
            "runtimeImageId",
            "runtimeBinding",
            "sbomSha256",
            "scanSha256",
        ):
            require(item.get(field) == expected[field], f"ac10-binding-mismatch:{repo}:{field}")

        action = _validate_image_historical_and_forward(
            item,
            label=repo,
            expected_findings=expected_findings[repo],
            decided_at=decided_at,
            principal=principal,
            noncovering_digests=noncovering_ac10,
        )

        if repo == "rancher/cluster-api-controller":
            fwd = item["forward"]
            capi_res = require_nonempty_text(fwd.get("runtimeManifestResolution"),
                                             "capi-runtime-manifest-resolution-required")
            require(capi_res in CAPI_MANIFEST_RESOLUTIONS, "capi-unknown-manifest-resolution")
            require((capi_res == "replace-before-closeout") == (action == "replace-before-closeout"),
                    "capi-action-and-resolution-contradiction")
            resolved_digest = fwd.get("resolvedRuntimeManifestDigest")
            if capi_res == "resolved-via-runtime-manifest":
                require(
                    isinstance(resolved_digest, str)
                    and bool(SHA256_DIGEST_RE.fullmatch(resolved_digest))
                    and resolved_digest != item["runtimeImageId"],
                    "capi-resolved-runtime-manifest-digest-required",
                )
            else:
                require(resolved_digest is None, "capi-unexpected-resolved-runtime-manifest-digest")

        image_actions[repo] = action

    require(seen == set(extras.keys()), "ac10-incomplete-extra-images")

    # AC10 deployed P6 workload webhook OCI index
    wh = payload.get("p6WorkloadWebhookDisposition")
    require(isinstance(wh, dict), "missing-p6-workload-webhook-disposition")
    for field in ("observed", "retainedScanSubject", "scanBinding", "approval"):
        require(wh.get(field) == p6_webhook[field], f"p6-workload-webhook-mismatch:{field}")
    wh_action = _validate_image_historical_and_forward(
        wh,
        label="p6-workload-webhook",
        expected_findings=expected_findings["rancher/rancher-webhook"],
        decided_at=decided_at,
        principal=principal,
        noncovering_digests=noncovering_ac10,
    )

    # Fail-closed gate release invariants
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
    for gate in expected_gates:
        require(releases.get(gate) is False, f"disposition-cannot-release:{gate}")

    return {
        "status": "valid-disposition-schema-and-bindings",
        "decisionId": decision_id,
        "decidedAtUtc": decided_at.isoformat().replace("+00:00", "Z"),
        "p2Disposition": p2_disp,
        "p8Disposition": p8_disp,
        "ac10ImageCount": len(image_actions),
        "ac10ForwardActions": image_actions,
        "p6WorkloadWebhookAction": wh_action,
        "runningIsolatedRestoreStillRequired": True,
        "releasesGranted": [],
    }


def verify_signed_disposition(
    input_path: Path,
    signature_path: Path,
    *,
    procedure_path: Path = PROCEDURE,
    reconciliation_path: Path = RECONCILIATION,
    p2_dir: Path = P2_DIR,
    p4_result_path: Path = P4_RESULT,
    p8_dir: Path = P8_DIR,
    p8_runner_path: Path = P8_RUNNER,
    mgmt_capture_result_path: Path = MGMT_CAPTURE_RESULT,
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
    summary = validate_disposition(
        payload,
        procedure_path=procedure_path,
        reconciliation_path=reconciliation_path,
        p2_dir=p2_dir,
        p4_result_path=p4_result_path,
        p8_dir=p8_dir,
        p8_runner_path=p8_runner_path,
        mgmt_capture_result_path=mgmt_capture_result_path,
        principal=principal,
        pinned_fp=pinned_fp,
    )
    summary["status"] = "verified-signed-disposition"
    summary["decisionSha256"] = hashlib.sha256(raw).hexdigest()
    summary["signatureSha256"] = hashlib.sha256(sig_raw).hexdigest()
    summary["verifiedSignerFingerprint"] = fp
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_tpl = sub.add_parser("template", help="write unsigned disposition template with bound digests")
    p_tpl.add_argument("--output", type=Path, required=True)

    p_chk = sub.add_parser("check", help="validate unsigned disposition offline")
    p_chk.add_argument("--input", type=Path, required=True)

    p_ver = sub.add_parser("verify", help="validate disposition and verify detached SSH signature")
    p_ver.add_argument("--input", type=Path, required=True)
    p_ver.add_argument("--signature", type=Path, required=True)

    args = parser.parse_args(argv)
    try:
        if args.command == "template":
            out_path = validate_external_output_path(args.output)
            template = build_template()
            data = (json.dumps(template, indent=2) + "\n").encode("utf-8")
            evidence.write_new(out_path, data)
            print(json.dumps({
                "status": "unsigned-template-written",
                "output": str(out_path),
                "sha256": file_sha256(out_path),
                "extraImageCount": len(template["ac10ExtraImages"]),
            }, indent=2))
            return 0
        if args.command == "check":
            payload = json.loads(
                args.input.read_text(encoding="utf-8"),
                object_pairs_hook=no_duplicates,
                parse_constant=_reject_json_constant,
            )
            result = validate_disposition(payload)
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "verify":
            result = verify_signed_disposition(args.input, args.signature)
            print(json.dumps(result, indent=2))
            return 0
    except (BindingError, AuthorityLineageError) as exc:
        print(f"closeout disposition refused: {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError) as exc:
        print(f"closeout disposition refused: invalid-or-unreadable-input ({type(exc).__name__})",
              file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
