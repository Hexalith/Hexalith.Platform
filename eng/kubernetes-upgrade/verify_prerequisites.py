#!/usr/bin/env python3
"""Verify Story 4.1 post-retirement prerequisites, signatures, freshness, and per-hop compatibility.

Read-only verifier: performs no cluster, network, SSH-host, signing, or mutation operations.
Always fails closed on missing, tampered, unsigned, mismatched, or expired evidence.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from method_ticket_status import BREAKDOWN, plan_paths, story_statuses


STORY_40 = "4-0-prove-off-node-backups-and-isolated-restores"
STORY_41 = "4-1-upgrade-the-cluster-off-kubernetes-1-34-after-verified-backu"
STORY_427 = "4-27-retire-kubesphere-without-changing-workload-data"

PINNED_ADMIN_PRINCIPAL = "jpiquot@itaneo.com"
PINNED_ADMIN_KEY_FINGERPRINT = "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk"

HISTORICAL_MAINTENANCE_SHA256 = (
    "834be8225ca05175e7cbf7c6d4ee35324401c196002002269223b9000a97d8b5"
)
DETACHED_APPROVAL_MAINTENANCE_SHA256 = (
    "da7b0074131c6caea2759e0e4e974f5dbe1414b4b92ec0d773e3ee8e1460f1e7"
)
DETACHED_APPROVAL_MAINTENANCE_V3_SHA256 = (
    "4bcfa059224dce6d94ac6d666e06c4282e322f8d75a0a27715b09458a3227f7b"
)
STORY_427_ACCEPTED_RESULT_SHA256 = (
    "4f3e49c841bd9d5fc48c7c461ee21f8afde680a782c4581fd497e23c668997c1"
)
HOP_1_OUTCOME_SHA256 = "dc2d66ed33c6586c5526f69e748a040d83b19f75db26c016d1aaa4b8f6fd58fb"
HOP_1_HEALTH_SHA256 = "a8b9b582557b17386076c92d146dd8001bd2ae84e6ed7f9a73741bdd821fa317"

STORY_40_SIGNED_FILES = (
    "policy/recovery-policy.json",
    "cleanup/restore-target-cleanup.json",
    "manifest/evidence-manifest.json",
    "keycloak/keycloak-restore-proof.json",
    "openbao/openbao-restore-proof.json",
    "memories/memories-restore-proof.json",
    "gate/backup-gate.json",
    "validation/validation.json",
)

STORY_427_POSTFLIGHT_FILES = (
    "retirement-acceptance.json",
    "native-access.json",
    "external-etcd-recovery-point.json",
    "external-etcd-isolated-restore.json",
    "node-recovery-bundle.json",
    "post-retirement-health.json",
    "external-console-denial.json",
)

STORY_427_POSTFLIGHT_INPUT_FILES = (
    "external-console-denial.json",
    "external-etcd-recovery-point.json",
    "node-recovery-bundle.json",
    "post-retirement-health.json",
)

STORY_427_CLUSTER_UID_FILES = (
    "native-access.json",
    "external-etcd-recovery-point.json",
    "external-etcd-isolated-restore.json",
    "node-recovery-bundle.json",
    "post-retirement-health.json",
    "external-console-denial.json",
)

VALID_KUBE_PROXY_MODES = ("iptables", "nftables", "ipvs")

DEFAULT_POST_RETIREMENT_COMPONENTS = {
    "kubesphereRuntimePods": 0,
    "kubesphereWebhooks": 0,
    "containerd": "2.3.3",
    "calico": "3.31.3",
    "coredns": "1.12.1",
    "kubeProxyMode": "ipvs",
    "openebsLocalpv": "4.4.0",
    "cloudnativePg": "1.30.0",
    "dapr": "1.19.2",
    "traefik": "3.7.6",
    "certManager": "1.21.2",
    "velero": "1.18.1",
    "metricsServer": "0.9.0",
}


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _read_regular_file(path: Path) -> bytes | None:
    try:
        if path.is_symlink() or not path.is_file():
            return None
        return path.read_bytes()
    except OSError:
        return None


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _load_json_object(raw: bytes) -> dict[str, Any] | None:
    try:
        parsed = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    except (ValueError, UnicodeError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _require_aware_utc(now: datetime) -> datetime:
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be a timezone-aware datetime")
    return now.astimezone(timezone.utc)


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and len(value) > 0


def _is_strict_int(value: Any) -> bool:
    return type(value) is int


def _is_sha256_hex(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def parse_timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            return None
        return parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


def parse_semver(value: Any) -> tuple[int, int, int] | None:
    if not isinstance(value, str):
        return None
    match = re.fullmatch(
        r"(?:[a-zA-Z0-9._-]+://)?v?(\d+)\.(\d+)\.(\d+)",
        value.strip(),
    )
    if not match:
        return None
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


def read_story_status(project_root: Path, story_key: str) -> str:
    try:
        plans = plan_paths(project_root)
    except (OSError, ValueError):
        return "unresolved"
    raw = _read_regular_file(project_root / BREAKDOWN)
    if raw is None:
        return "missing"
    try:
        inputs = [_read_regular_file(project_root / plan) for plan in plans]
        if any(value is None for value in inputs):
            return "unresolved"
        return story_statuses(raw, inputs).get(story_key, "unresolved")
    except (UnicodeError, ValueError):
        return "unresolved"


def _ssh_public_key_fingerprint(key_type: str, key_b64: str) -> str | None:
    try:
        proc = subprocess.run(
            ["ssh-keygen", "-lf", "-"],
            input=f"{key_type} {key_b64}\n",
            capture_output=True,
            text=True,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    parts = proc.stdout.strip().split()
    return parts[1] if len(parts) >= 2 and parts[1].startswith("SHA256:") else None


def read_pinned_allowed_signers(
    allowed_signers: Path,
    principal: str,
    namespace: str,
    expected_fingerprint: str,
) -> tuple[bytes | None, str]:
    raw = _read_regular_file(allowed_signers)
    if raw is None:
        return None, "trust-root-missing-or-symlink"
    try:
        lines = raw.decode("utf-8").splitlines()
    except UnicodeError:
        return None, "trust-root-invalid-encoding"

    # OpenSSH can also match wildcard entries. Give it only the entries checked here.
    matched: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        tokens = stripped.split(None, 4)
        if len(tokens) < 3:
            return None, "trust-root-malformed-line"
        principals = tokens[0].split(",")
        if principal not in principals:
            continue
        options = tokens[1]
        namespace_option = re.search(r'(?:^|,)namespaces="([^"]+)"(?=,|$)', options)
        if namespace_option is None:
            return None, "trust-root-missing-namespaces-constraint"
        if namespace not in namespace_option.group(1).split(","):
            continue
        if re.search(r"(?:^|,)cert-authority(?=,|$)", options, re.IGNORECASE | re.ASCII):
            return None, "trust-root-certificate-authority-not-permitted"
        if len(tokens) < 4:
            return None, "trust-root-missing-key"
        _, _, key_type, key_b64 = tokens[:4]
        fp = _ssh_public_key_fingerprint(key_type, key_b64)
        if fp != expected_fingerprint:
            return None, "trust-root-fingerprint-mismatch"
        matched.append(" ".join(tokens[:4]))

    if not matched:
        return None, "trust-root-no-matching-entry"
    return ("\n".join(matched) + "\n").encode("utf-8"), "verified"


def verify_ssh_signature_bytes(
    pinned_signers: bytes,
    principal: str,
    namespace: str,
    payload_bytes: bytes,
    signature: bytes | None,
) -> tuple[bool, str]:
    if signature is None:
        return False, "signature-missing-or-unreadable"
    try:
        with TemporaryDirectory(prefix="hexalith-upgrade-verify-") as temporary:
            allowed_signers = Path(temporary) / "allowed_signers"
            sig_path = Path(temporary) / "evidence.sig"
            allowed_signers.write_bytes(pinned_signers)
            sig_path.write_bytes(signature)
            proc = subprocess.run(
                [
                    "ssh-keygen", "-Y", "verify", "-f", str(allowed_signers),
                    "-I", principal, "-n", namespace, "-s", str(sig_path),
                ],
                input=payload_bytes,
                capture_output=True,
                timeout=15,
            )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"ssh-keygen-error:{type(exc).__name__}"
    if proc.returncode != 0:
        return False, "signature-verification-failed"
    return True, "verified"


def verify_story_40(
    bundle_dir: Path,
    allowed_signers: Path,
    now: datetime,
    principal: str = PINNED_ADMIN_PRINCIPAL,
    namespace: str = "hexalith-recovery",
    expected_fingerprint: str = PINNED_ADMIN_KEY_FINGERPRINT,
) -> dict[str, Any]:
    now = _require_aware_utc(now)
    reasons: list[str] = []
    pinned_signers, trust_msg = read_pinned_allowed_signers(
        allowed_signers, principal, namespace, expected_fingerprint
    )
    trust_ok = pinned_signers is not None
    if not trust_ok:
        reasons.append(f"story-4.0-trust-root-invalid:{trust_msg}")

    records: dict[str, dict[str, Any]] = {}
    parsed_docs: dict[str, dict[str, Any]] = {}
    all_signatures_valid = trust_ok

    for rel in STORY_40_SIGNED_FILES:
        data_path = bundle_dir / rel
        sig_path = Path(f"{data_path}.sig")
        raw = _read_regular_file(data_path)
        sig_raw = _read_regular_file(sig_path)

        entry: dict[str, Any] = {
            "present": raw is not None,
            "signatureValid": False,
            "signatureStatus": "missing-or-unreadable",
        }
        if raw is None:
            all_signatures_valid = False
            reasons.append(f"story-4.0-missing:{rel}")
            reasons.append(f"story-4.0-signature-failed:{rel}")
            records[rel] = entry
            continue

        entry["sha256"] = sha256_bytes(raw)
        if sig_raw is not None:
            entry["signatureSha256"] = sha256_bytes(sig_raw)
        if pinned_signers is not None:
            sig_ok, sig_msg = verify_ssh_signature_bytes(
                pinned_signers, principal, namespace, raw, sig_raw
            )
        else:
            sig_ok, sig_msg = False, f"trust-root-rejected:{trust_msg}"
        entry["signatureValid"] = sig_ok
        entry["signatureStatus"] = sig_msg
        if not sig_ok:
            all_signatures_valid = False
            reasons.append(f"story-4.0-signature-failed:{rel}")

        doc = _load_json_object(raw)
        if doc is None:
            reasons.append(f"story-4.0-malformed:{rel}")
        else:
            parsed_docs[rel] = doc
            if "verificationResult" in doc:
                entry["verificationResult"] = doc["verificationResult"]
            if "expiresAt" in doc:
                entry["expiresAt"] = doc["expiresAt"]
            if "validatedAt" in doc:
                entry["validatedAt"] = doc["validatedAt"]
        records[rel] = entry

    bindings_ok = False
    freshness: dict[str, Any] = {
        "gateUnexpired": False,
        "policyWindowUnexpired": False,
        "allProofsUnexpired": False,
        "policyAgeWithinLimit": False,
        "validationNotFuture": False,
        "overallFresh": False,
    }

    val_doc = parsed_docs.get("validation/validation.json")
    gate_doc = parsed_docs.get("gate/backup-gate.json")
    policy_doc = parsed_docs.get("policy/recovery-policy.json")
    cleanup_doc = parsed_docs.get("cleanup/restore-target-cleanup.json")

    if val_doc and gate_doc and policy_doc and cleanup_doc:
        recovery_id = policy_doc.get("recoveryId")
        val_inputs = val_doc.get("inputs") if isinstance(val_doc.get("inputs"), dict) else {}
        policy_sha = records["policy/recovery-policy.json"].get("sha256")
        gate_sha = records["gate/backup-gate.json"].get("sha256")
        manifest_sha = records["manifest/evidence-manifest.json"].get("sha256")

        binding_checks: dict[str, bool] = {
            "validationPass": val_doc.get("verificationResult") == "pass",
            "validationNotDryRun": val_doc.get("dryRun") is False,
            "cleanupPass": cleanup_doc.get("verificationResult") == "pass",
            "gatePass": gate_doc.get("verificationResult") == "pass",
            "recoveryIdNonEmpty": _is_nonempty_str(recovery_id),
            "validationPolicySha256Matches": _is_nonempty_str(policy_sha)
            and val_doc.get("policySha256") == policy_sha,
            "validationGateSha256Matches": _is_nonempty_str(gate_sha)
            and val_doc.get("gateSha256") == gate_sha,
            "validationManifestSha256Matches": _is_nonempty_str(manifest_sha)
            and val_doc.get("evidenceManifestSha256") == manifest_sha,
            "gatePolicySha256Matches": _is_nonempty_str(policy_sha)
            and gate_doc.get("policySha256") == policy_sha,
            "gateManifestSha256Matches": _is_nonempty_str(manifest_sha)
            and gate_doc.get("evidenceManifestSha256") == manifest_sha,
        }
        for rel in STORY_40_SIGNED_FILES:
            doc = parsed_docs.get(rel)
            binding_checks[f"recoveryId:{rel}"] = (
                _is_nonempty_str(recovery_id)
                and doc is not None
                and doc.get("recoveryId") == recovery_id
            )
            if rel == "validation/validation.json":
                continue
            inp = val_inputs.get(rel)
            inp_hash = inp.get("sha256") if isinstance(inp, dict) else inp
            actual_hash = records[rel].get("sha256")
            binding_checks[f"input:{rel}"] = (
                _is_nonempty_str(inp_hash)
                and _is_nonempty_str(actual_hash)
                and inp_hash == actual_hash
            )

        bindings_ok = all(binding_checks.values())
        for check_name, passed_check in binding_checks.items():
            if not passed_check:
                reasons.append(f"story-4.0-binding-failed:{check_name}")

        gate_exp = parse_timestamp(gate_doc.get("expiresAt"))
        freshness["gateExpiresAt"] = gate_doc.get("expiresAt")
        freshness["gateUnexpired"] = gate_exp is not None and gate_exp > now
        if not freshness["gateUnexpired"]:
            reasons.append("story-4.0-backup-gate-expired")

        mw = policy_doc.get("maintenanceWindow")
        mw_end = parse_timestamp(mw.get("exclusiveEnd")) if isinstance(mw, dict) else None
        freshness["policyWindowExclusiveEnd"] = (
            mw.get("exclusiveEnd") if isinstance(mw, dict) else None
        )
        freshness["policyWindowUnexpired"] = mw_end is not None and mw_end > now
        if not freshness["policyWindowUnexpired"]:
            reasons.append("story-4.0-policy-window-expired")

        proof_unexpired = []
        for proof_rel in (
            "keycloak/keycloak-restore-proof.json",
            "openbao/openbao-restore-proof.json",
            "memories/memories-restore-proof.json",
        ):
            pdoc = parsed_docs.get(proof_rel, {})
            pexp = parse_timestamp(pdoc.get("expiresAt"))
            ok = pdoc.get("verificationResult") == "pass" and pexp is not None and pexp > now
            proof_unexpired.append(ok)
            if not ok:
                reasons.append(f"story-4.0-proof-expired-or-failed:{proof_rel}")
        freshness["allProofsUnexpired"] = len(proof_unexpired) == 3 and all(proof_unexpired)

        prepared_at = parse_timestamp(policy_doc.get("preparedAt"))
        max_age = gate_doc.get("maximumProofAgeSeconds")
        if prepared_at is not None and _is_strict_int(max_age) and max_age > 0:
            age_seconds = (now - prepared_at).total_seconds()
            freshness["policyAgeSeconds"] = int(age_seconds)
            freshness["maximumProofAgeSeconds"] = max_age
            freshness["policyAgeWithinLimit"] = 0 <= age_seconds < max_age
        if not freshness["policyAgeWithinLimit"]:
            reasons.append("story-4.0-policy-age-exceeded")

        validated_at = parse_timestamp(val_doc.get("validatedAt"))
        freshness["validatedAt"] = val_doc.get("validatedAt")
        freshness["validationNotFuture"] = validated_at is not None and validated_at <= now
        if not freshness["validationNotFuture"]:
            reasons.append("story-4.0-validation-timestamp-invalid")

        freshness["overallFresh"] = all(
            (
                freshness["gateUnexpired"],
                freshness["policyWindowUnexpired"],
                freshness["allProofsUnexpired"],
                freshness["policyAgeWithinLimit"],
                freshness["validationNotFuture"],
            )
        )
    else:
        reasons.append("story-4.0-core-records-incomplete")

    rid_value = policy_doc.get("recoveryId") if policy_doc else None
    passed = all_signatures_valid and bindings_ok and freshness["overallFresh"] and not reasons
    return {
        "bundleId": rid_value if _is_nonempty_str(rid_value) else bundle_dir.name,
        "recoveryId": rid_value if _is_nonempty_str(rid_value) else None,
        "trustRootValid": trust_ok,
        "allSignaturesValid": all_signatures_valid,
        "bindingsValid": bindings_ok,
        "freshness": freshness,
        "records": records,
        "passed": passed,
        "blockingReasons": reasons,
    }


def verify_story_427(
    accept_result_path: Path,
    postflight_dir: Path,
    allowed_signers: Path,
    now: datetime,
    principal: str = PINNED_ADMIN_PRINCIPAL,
    namespace: str = "hexalith-retirement",
    expected_fingerprint: str = PINNED_ADMIN_KEY_FINGERPRINT,
    historical_acceptance: bool = False,
) -> dict[str, Any]:
    now = _require_aware_utc(now)
    reasons: list[str] = []
    pinned_signers, trust_msg = read_pinned_allowed_signers(
        allowed_signers, principal, namespace, expected_fingerprint
    )
    trust_ok = pinned_signers is not None
    if not trust_ok:
        reasons.append(f"story-4.27-trust-root-invalid:{trust_msg}")

    records: dict[str, dict[str, Any]] = {}
    parsed_docs: dict[str, dict[str, Any]] = {}
    all_signatures_valid = trust_ok

    all_targets: list[tuple[str, Path]] = [("accept-result.json", accept_result_path)]
    for rel in STORY_427_POSTFLIGHT_FILES:
        all_targets.append((rel, postflight_dir / rel))

    for label, data_path in all_targets:
        sig_path = Path(f"{data_path}.sig")
        raw = _read_regular_file(data_path)
        sig_raw = _read_regular_file(sig_path)

        entry: dict[str, Any] = {
            "present": raw is not None,
            "signatureValid": False,
            "signatureStatus": "missing-or-unreadable",
        }
        if raw is None:
            all_signatures_valid = False
            reasons.append(f"story-4.27-missing:{label}")
            reasons.append(f"story-4.27-signature-failed:{label}")
            records[label] = entry
            continue

        entry["sha256"] = sha256_bytes(raw)
        if sig_raw is not None:
            entry["signatureSha256"] = sha256_bytes(sig_raw)
        if pinned_signers is not None:
            sig_ok, sig_msg = verify_ssh_signature_bytes(
                pinned_signers, principal, namespace, raw, sig_raw
            )
        else:
            sig_ok, sig_msg = False, f"trust-root-rejected:{trust_msg}"
        entry["signatureValid"] = sig_ok
        entry["signatureStatus"] = sig_msg
        if not sig_ok:
            all_signatures_valid = False
            reasons.append(f"story-4.27-signature-failed:{label}")

        doc = _load_json_object(raw)
        if doc is None:
            reasons.append(f"story-4.27-malformed:{label}")
        else:
            parsed_docs[label] = doc
            if "verificationResult" in doc:
                entry["verificationResult"] = doc["verificationResult"]
            if "state" in doc:
                entry["state"] = doc["state"]
            if "expiresAt" in doc:
                entry["expiresAt"] = doc["expiresAt"]
        records[label] = entry

    expected_postflight_inputs: dict[str, str] = {}
    postflight_hashes_complete = True
    for rel in STORY_427_POSTFLIGHT_INPUT_FILES:
        h = records.get(rel, {}).get("sha256")
        if _is_nonempty_str(h):
            expected_postflight_inputs[rel] = h
        else:
            postflight_hashes_complete = False

    accept_doc = parsed_docs.get("accept-result.json", {})
    if historical_acceptance:
        finished_at = parse_timestamp(accept_doc.get("finishedAt"))
        if (
            all_signatures_valid
            and records["accept-result.json"].get("sha256") == STORY_427_ACCEPTED_RESULT_SHA256
            and finished_at is not None
            and finished_at <= now
        ):
            now = finished_at
        else:
            reasons.append("story-4.27-pinned-historical-acceptance-invalid")

    ret_acc = parsed_docs.get("retirement-acceptance.json", {})
    ret_acc_sha = records.get("retirement-acceptance.json", {}).get("sha256")
    ret_acc_exp = parse_timestamp(ret_acc.get("expiresAt"))
    ret_exec_id = ret_acc.get("executionAttemptId")
    ret_inputs = ret_acc.get("postflightInputs")
    ret_inputs_ok = (
        postflight_hashes_complete
        and isinstance(ret_inputs, dict)
        and all(
            _is_nonempty_str(ret_inputs.get(k)) and ret_inputs.get(k) == v
            for k, v in expected_postflight_inputs.items()
        )
    )
    ret_acceptance_ok = (
        ret_acc.get("accepted") is True
        and _is_nonempty_str(ret_exec_id)
        and ret_inputs_ok
        and ret_acc_exp is not None
        and ret_acc_exp > now
    )
    if not ret_acceptance_ok:
        reasons.append("story-4.27-retirement-acceptance-invalid-or-expired")

    outcome = accept_doc.get("outcome") if isinstance(accept_doc.get("outcome"), dict) else {}
    out_inputs = outcome.get("postflightInputs")
    out_inputs_ok = (
        postflight_hashes_complete
        and isinstance(out_inputs, dict)
        and all(
            _is_nonempty_str(out_inputs.get(k)) and out_inputs.get(k) == v
            for k, v in expected_postflight_inputs.items()
        )
    )
    retirement_accepted = (
        accept_doc.get("state") == "accepted"
        and accept_doc.get("productionRetirementAccepted") is True
        and accept_doc.get("incidentDecisionRequired") is False
        and outcome.get("managerAndAdmissionAbsent") is True
        and outcome.get("namespaceStorageAndRetainedContentPreserved") is True
        and outcome.get("authenticatedPostflight") == "passed"
        and _is_nonempty_str(ret_acc_sha)
        and outcome.get("acceptanceSha256") == ret_acc_sha
        and _is_nonempty_str(ret_exec_id)
        and outcome.get("executionAttemptId") == ret_exec_id
        and out_inputs_ok
    )
    if not retirement_accepted:
        reasons.append("story-4.27-retirement-not-accepted")

    etcd_pt = parsed_docs.get("external-etcd-recovery-point.json", {})
    cluster_uid = etcd_pt.get("sourceClusterUid")
    cluster_uid_valid = _is_nonempty_str(cluster_uid) and all(
        parsed_docs.get(name, {}).get("sourceClusterUid") == cluster_uid
        for name in STORY_427_CLUSTER_UID_FILES
    )
    if not cluster_uid_valid:
        reasons.append("story-4.27-source-cluster-uid-mismatch")

    native_doc = parsed_docs.get("native-access.json", {})
    native_exp = parse_timestamp(native_doc.get("expiresAt"))
    native_ok = (
        native_doc.get("verificationResult") == "pass"
        and native_doc.get("administratorAccessVerified") is True
        and native_doc.get("directPrivateAccess") is True
        and cluster_uid_valid
        and native_exp is not None
        and native_exp > now
    )
    if not native_ok:
        reasons.append("story-4.27-native-access-invalid-or-expired")

    etcd_iso = parsed_docs.get("external-etcd-isolated-restore.json", {})
    node_bnd = parsed_docs.get("node-recovery-bundle.json", {})
    etcd_pt_sha = records.get("external-etcd-recovery-point.json", {}).get("sha256")
    etcd_pt_exp = parse_timestamp(etcd_pt.get("expiresAt"))
    etcd_iso_exp = parse_timestamp(etcd_iso.get("expiresAt"))
    node_bnd_exp = parse_timestamp(node_bnd.get("expiresAt"))

    etcd_rev = etcd_pt.get("revision")
    etcd_key_count = etcd_pt.get("keyCount")
    etcd_key_hash = etcd_pt.get("keyHash")
    etcd_cfg_sha = etcd_pt.get("configurationSha256")

    etcd_point_ok = (
        etcd_pt.get("verificationResult") == "pass"
        and etcd_pt.get("snapshotIntegrityVerified") is True
        and etcd_pt.get("independentReadbackVerified") is True
        and etcd_pt.get("encrypted") is True
        and _is_nonempty_str(etcd_pt_sha)
        and _is_nonempty_str(etcd_cfg_sha)
        and _is_strict_int(etcd_rev)
        and _is_strict_int(etcd_key_count)
        and _is_nonempty_str(etcd_key_hash)
        and cluster_uid_valid
        and etcd_pt_exp is not None
        and etcd_pt_exp > now
    )
    if not etcd_point_ok:
        reasons.append("post-retirement-etcd-point-invalid-or-expired")

    actual_etcd = etcd_iso.get("actualEtcdRestoration")
    rest = (
        actual_etcd.get("restoration")
        if isinstance(actual_etcd, dict) and isinstance(actual_etcd.get("restoration"), dict)
        else {}
    )
    etcd_iso_ok = (
        etcd_iso.get("verificationResult") == "pass"
        and etcd_iso.get("isolated") is True
        and etcd_iso.get("sourceFenced") is True
        and etcd_iso.get("memberHealthy") is True
        and etcd_iso.get("cleanupVerified") is True
        and _is_nonempty_str(etcd_pt_sha)
        and etcd_iso.get("recoveryPointSha256") == etcd_pt_sha
        and cluster_uid_valid
        and _is_strict_int(etcd_rev)
        and _is_strict_int(etcd_iso.get("revision"))
        and etcd_iso.get("revision") == etcd_rev
        and _is_strict_int(etcd_key_count)
        and _is_strict_int(etcd_iso.get("keyCount"))
        and etcd_iso.get("keyCount") == etcd_key_count
        and _is_nonempty_str(etcd_key_hash)
        and etcd_iso.get("keyHash") == etcd_key_hash
        and rest.get("sourceAndTargetVisibleStateEqual") is True
        and rest.get("nativeHashkvEqual") is True
        and etcd_iso_exp is not None
        and etcd_iso_exp > now
    )
    if not etcd_iso_ok:
        reasons.append("post-retirement-etcd-isolated-restore-invalid-or-expired")

    actual_file = node_bnd.get("actualFileRestoration")
    file_rest = (
        actual_file.get("restoration")
        if isinstance(actual_file, dict) and isinstance(actual_file.get("restoration"), dict)
        else {}
    )
    node_bundle_ok = (
        node_bnd.get("verificationResult") == "pass"
        and node_bnd.get("encrypted") is True
        and node_bnd.get("independentReadbackVerified") is True
        and node_bnd.get("ownerModesPreserved") is True
        and node_bnd.get("testedRecoveryProcedure") is True
        and _is_nonempty_str(etcd_pt_sha)
        and node_bnd.get("recoveryPointSha256") == etcd_pt_sha
        and _is_nonempty_str(etcd_cfg_sha)
        and node_bnd.get("configurationSha256") == etcd_cfg_sha
        and cluster_uid_valid
        and file_rest.get("allIncludedDiscoveredCertificateKeyPairsMatch") is True
        and node_bnd_exp is not None
        and node_bnd_exp > now
    )
    if not node_bundle_ok:
        reasons.append("post-retirement-node-bundle-invalid-or-expired")

    health_doc = parsed_docs.get("post-retirement-health.json", {})
    health_exp = parse_timestamp(health_doc.get("expiresAt"))
    health_ok = (
        health_doc.get("verificationResult") == "pass"
        and cluster_uid_valid
        and health_exp is not None
        and health_exp > now
    )
    if not health_ok:
        reasons.append("story-4.27-post-retirement-health-invalid-or-expired")

    console_doc = parsed_docs.get("external-console-denial.json", {})
    console_exp = parse_timestamp(console_doc.get("expiresAt"))
    console_ok = (
        console_doc.get("verificationResult") == "pass"
        and cluster_uid_valid
        and console_exp is not None
        and console_exp > now
    )
    if not console_ok:
        reasons.append("story-4.27-external-console-denial-invalid-or-expired")

    all_expiries = [
        ts
        for ts in (
            ret_acc_exp,
            native_exp,
            etcd_pt_exp,
            etcd_iso_exp,
            node_bnd_exp,
            health_exp,
            console_exp,
        )
        if ts is not None
    ]
    earliest_expiry = (
        min(all_expiries).isoformat().replace("+00:00", "Z")
        if len(all_expiries) == len(STORY_427_POSTFLIGHT_FILES)
        else None
    )

    passed = (
        all_signatures_valid
        and ret_acceptance_ok
        and retirement_accepted
        and cluster_uid_valid
        and native_ok
        and health_ok
        and console_ok
        and etcd_point_ok
        and etcd_iso_ok
        and node_bundle_ok
        and not reasons
    )
    return {
        "acceptAttemptId": accept_doc.get("attemptId"),
        "sourceClusterUid": cluster_uid if cluster_uid_valid else None,
        "trustRootValid": trust_ok,
        "allSignaturesValid": all_signatures_valid,
        "retirementAccepted": retirement_accepted and ret_acceptance_ok,
        "nativeAccessValidAndFresh": native_ok,
        "postRetirementRecovery": {
            "etcdPointValidAndFresh": etcd_point_ok,
            "etcdRevision": etcd_rev if _is_strict_int(etcd_rev) else None,
            "etcdKeyCount": etcd_key_count if _is_strict_int(etcd_key_count) else None,
            "etcdS3VersionId": etcd_pt.get("immutableOffNodeVersion"),
            "etcdIsolatedRestoreValidAndFresh": etcd_iso_ok,
            "nodeBundleValidAndFresh": node_bundle_ok,
            "nodeBundleS3VersionId": node_bnd.get("immutableOffNodeVersion"),
            "earliestExpiry": earliest_expiry,
        },
        "records": records,
        "passed": passed,
        "blockingReasons": reasons,
    }


def _parse_yaml_frontmatter(text: str) -> dict[str, str] | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return None
    fm: dict[str, str] = {}
    for line in lines[1:end_idx]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" not in stripped:
            return None
        key, value = stripped.split(":", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key in fm:
            return None
        fm[key] = value
    return fm


def verify_procedures(
    project_root: Path,
    allowed_signers: Path | None = None,
    principal: str = PINNED_ADMIN_PRINCIPAL,
    namespace: str = "hexalith-upgrade",
    expected_fingerprint: str = PINNED_ADMIN_KEY_FINGERPRINT,
    expected_story427_accept_sha256: str = STORY_427_ACCEPTED_RESULT_SHA256,
    procedure_signature: Path | None = None,
    hop2: bool = False,
) -> dict[str, Any]:
    reasons: list[str] = []
    hist_path = project_root / "eng/kubernetes-upgrade/MAINTENANCE.md"
    v2_path = hist_path.with_name("MAINTENANCE-V2.md")
    succ_path = hist_path.with_name("MAINTENANCE-V3.md") if hop2 else v2_path

    hist_raw = _read_regular_file(hist_path)
    hist_sha = sha256_bytes(hist_raw) if hist_raw is not None else None
    hist_preserved = hist_sha == HISTORICAL_MAINTENANCE_SHA256
    if not hist_preserved:
        reasons.append("historical-maintenance-digest-drifted")

    succ_raw = _read_regular_file(succ_path)
    succ_sha = sha256_bytes(succ_raw) if succ_raw is not None else None
    succ_binds_hist = False
    succ_binds_s427 = False
    succ_frontmatter_approved = False
    succ_sig_valid = False
    hop2_lineage_bound = False

    if succ_raw is None:
        reasons.append("successor-procedure-missing")
    else:
        try:
            text = succ_raw.decode("utf-8")
        except UnicodeError:
            fm = None
        else:
            fm = _parse_yaml_frontmatter(text)
        if fm is None:
            reasons.append("successor-procedure-frontmatter-invalid")
        else:
            succ_binds_hist = (
                fm.get("historical_proposal_sha256") == HISTORICAL_MAINTENANCE_SHA256
            )
            succ_binds_s427 = (
                fm.get("bound_story_427_acceptance_sha256") == expected_story427_accept_sha256
            )
            succ_frontmatter_approved = fm.get("procedure_approved") == "true"
            if not succ_binds_hist:
                reasons.append("successor-procedure-missing-historical-digest")
            if not succ_binds_s427:
                reasons.append("successor-procedure-missing-story-4.27-acceptance-digest")
            if hop2:
                v2_raw = _read_regular_file(v2_path)
                hop2_lineage_bound = (
                    v2_raw is not None
                    and sha256_bytes(v2_raw) == DETACHED_APPROVAL_MAINTENANCE_SHA256
                    and fm.get("previous_procedure_sha256") == DETACHED_APPROVAL_MAINTENANCE_SHA256
                    and fm.get("bound_previous_hop_sha256") == HOP_1_OUTCOME_SHA256
                    and fm.get("bound_previous_health_sha256") == HOP_1_HEALTH_SHA256
                    and fm.get("source_minor") == "1.35"
                    and fm.get("target_minor") == "1.36"
                )
                if not hop2_lineage_bound:
                    reasons.append("successor-procedure-missing-hop-1-lineage")

        sig_path = procedure_signature or Path(f"{succ_path}.sig")
        if allowed_signers is not None:
            pinned_signers, _ = read_pinned_allowed_signers(
                allowed_signers, principal, namespace, expected_fingerprint
            )
            if pinned_signers is not None:
                succ_sig_valid, _ = verify_ssh_signature_bytes(
                    pinned_signers, principal, namespace, succ_raw, _read_regular_file(sig_path)
                )

    # An external approval is valid only for the immutable runbook approved in the
    # incident channel. Keep normal signed-frontmatter approval for later runbooks.
    if hop2:
        approval_bound = hop2_lineage_bound and (
            succ_sha == DETACHED_APPROVAL_MAINTENANCE_V3_SHA256
            or succ_frontmatter_approved
        )
    else:
        approval_bound = succ_sha == DETACHED_APPROVAL_MAINTENANCE_SHA256 or (
            procedure_signature is None and succ_frontmatter_approved
        )
    succ_approved = (
        hist_preserved
        and succ_binds_hist
        and succ_binds_s427
        and approval_bound
        and succ_sig_valid
    )
    if not succ_approved:
        reasons.append("successor-procedure-not-approved-by-administrator")

    return {
        "historicalMaintenanceSha256": hist_sha,
        "historicalMaintenancePreserved": hist_preserved,
        "successorMaintenanceSha256": succ_sha,
        "successorBindsHistoricalDigest": succ_binds_hist,
        "successorBindsStory427AcceptanceDigest": succ_binds_s427,
        "successorSignatureValid": succ_sig_valid,
        "successorApproved": succ_approved,
        "blockingReasons": reasons,
    }


def verify_hop1_closeout(
    directory: Path | None,
    allowed_signers: Path,
    now: datetime,
    expected_fingerprint: str = PINNED_ADMIN_KEY_FINGERPRINT,
) -> dict[str, Any]:
    now = _require_aware_utc(now)
    records: dict[str, dict[str, Any]] = {}
    reasons: list[str] = []
    outcome: dict[str, Any] | None = None
    if directory is None:
        reasons.append("signed-hop-1-closeout-directory-required")
    else:
        principal = PINNED_ADMIN_PRINCIPAL
        namespace = "hexalith-upgrade"
        pinned_signers, _ = read_pinned_allowed_signers(
            allowed_signers, principal, namespace, expected_fingerprint
        )
        if pinned_signers is None:
            reasons.append("hop-1-closeout-trust-root-invalid")
        for name, pinned_digest in (
            ("minor-hop-1.34-to-1.35.json", HOP_1_OUTCOME_SHA256),
            ("post-upgrade-health.json", HOP_1_HEALTH_SHA256),
        ):
            raw = _read_regular_file(directory / name)
            digest = sha256_bytes(raw) if raw is not None else None
            signature_valid = False
            recorded = None
            document = None
            if raw is not None:
                document = _load_json_object(raw)
                if document is not None:
                    recorded = parse_timestamp(document.get("recordedAt"))
                if pinned_signers is not None:
                    signature_valid, _ = verify_ssh_signature_bytes(
                        pinned_signers, principal, namespace, raw,
                        _read_regular_file(directory / f"{name}.sig"),
                    )
            accepted = (
                signature_valid and digest == pinned_digest
                and recorded is not None and recorded <= now
            )
            if not accepted:
                reasons.append(f"hop-1-closeout-record-invalid:{name}")
            elif name == "minor-hop-1.34-to-1.35.json" and document is not None:
                outcome = {
                    "recordedAt": document.get("recordedAt"),
                    "targetVersion": document.get("targetVersion"),
                    "versions": document.get("versions"),
                }
            records[name] = {"sha256": digest, "signatureValid": signature_valid}
    return {
        "passed": not reasons,
        "records": records,
        "acceptedOutcome": outcome if not reasons else None,
        "blockingReasons": reasons,
    }


HOP_2_REQUIRED_COMPONENTS = (
    "apiServer",
    "controllerManager",
    "scheduler",
    "kubeadm",
    "kubelet",
    "kubectl",
    "kubeProxy",
)
HOP_2_REQUIRED_WORKLOAD_OUTCOMES = (
    "keycloak",
    "openbao",
    "memories",
    "forgejoAndRunner",
)


def verify_hop2_closeout(
    directory: Path | None,
    allowed_signers: Path,
    now: datetime,
    expected_fingerprint: str = PINNED_ADMIN_KEY_FINGERPRINT,
    summary_path: Path | None = None,
    summary_signature: Path | None = None,
) -> dict[str, Any]:
    now = _require_aware_utc(now)
    records: dict[str, dict[str, Any]] = {}
    parsed_docs: dict[str, dict[str, Any]] = {}
    parsed_ts: dict[str, datetime] = {}
    reasons: list[str] = []
    principal = PINNED_ADMIN_PRINCIPAL
    namespace = "hexalith-upgrade"

    if directory is None:
        reasons.append("signed-hop-2-closeout-directory-required")
        return {
            "passed": False,
            "storyCompletionEligible": False,
            "records": records,
            "summaryVerified": False,
            "acceptedResult": None,
            "blockingReasons": reasons,
        }
    if directory.is_symlink() or not directory.is_dir():
        reasons.append("signed-hop-2-closeout-directory-invalid")
        return {
            "passed": False,
            "storyCompletionEligible": False,
            "records": records,
            "summaryVerified": False,
            "acceptedResult": None,
            "blockingReasons": reasons,
        }

    pinned_signers, trust_msg = read_pinned_allowed_signers(
        allowed_signers, principal, namespace, expected_fingerprint
    )
    if pinned_signers is None:
        reasons.append(f"hop-2-closeout-trust-root-invalid:{trust_msg}")

    required_files = (
        ("minor-hop-1.35-to-1.36.json", "recordedAt"),
        ("post-upgrade-health.json", "recordedAt"),
        ("upgrade-result.json", "completedAt"),
    )
    for name, ts_field in required_files:
        data_path = directory / name
        sig_path = directory / f"{name}.sig"
        raw = _read_regular_file(data_path)
        sig_raw = _read_regular_file(sig_path)
        digest = sha256_bytes(raw) if raw is not None else None
        sig_valid = False
        sig_status = "missing-or-unreadable"
        if raw is None:
            reasons.append(f"hop-2-closeout-missing:{name}")
        else:
            if pinned_signers is not None:
                sig_valid, sig_status = verify_ssh_signature_bytes(
                    pinned_signers, principal, namespace, raw, sig_raw
                )
            else:
                sig_status = f"trust-root-rejected:{trust_msg}"
            if not sig_valid:
                reasons.append(f"hop-2-closeout-signature-failed:{name}")
            doc = _load_json_object(raw)
            if doc is None:
                reasons.append(f"hop-2-closeout-malformed:{name}")
            else:
                parsed_docs[name] = doc
                if not (_is_strict_int(doc.get("schemaVersion")) and doc.get("schemaVersion") == 1):
                    reasons.append(f"hop-2-closeout-schema-invalid:{name}")
                ts = parse_timestamp(doc.get(ts_field))
                if ts is None or ts > now:
                    reasons.append(f"hop-2-closeout-timestamp-invalid:{name}")
                else:
                    parsed_ts[name] = ts
                if doc.get("story") != "4.1" or doc.get("verificationResult") != "pass":
                    reasons.append(f"hop-2-closeout-result-failed:{name}")
        entry: dict[str, Any] = {
            "present": raw is not None,
            "sha256": digest,
            "signatureValid": sig_valid,
            "signatureStatus": sig_status,
        }
        if sig_raw is not None:
            entry["signatureSha256"] = sha256_bytes(sig_raw)
        records[name] = entry

    hop2_ts = parsed_ts.get("minor-hop-1.35-to-1.36.json")
    health_ts = parsed_ts.get("post-upgrade-health.json")
    result_ts = parsed_ts.get("upgrade-result.json")
    if hop2_ts is not None and health_ts is not None and result_ts is not None:
        if result_ts < max(hop2_ts, health_ts):
            reasons.append("hop-2-closeout-timestamp-order-invalid")

    hop2_doc = parsed_docs.get("minor-hop-1.35-to-1.36.json")
    health_doc = parsed_docs.get("post-upgrade-health.json")
    result_doc = parsed_docs.get("upgrade-result.json")

    hop2_sha = records.get("minor-hop-1.35-to-1.36.json", {}).get("sha256")
    health_sha = records.get("post-upgrade-health.json", {}).get("sha256")
    result_sha = records.get("upgrade-result.json", {}).get("sha256")
    target_version: str | None = None

    if hop2_doc is not None:
        tv = hop2_doc.get("targetVersion")
        if isinstance(tv, str) and re.fullmatch(r"v1\.36\.\d+", tv) is not None:
            target_version = tv
        else:
            reasons.append("hop-2-closeout-target-version-invalid")
        if hop2_doc.get("sourceVersion") != "v1.35.11":
            reasons.append("hop-2-closeout-source-version-mismatch")
        if hop2_doc.get("nodeReady") is not True or hop2_doc.get("nodeUnschedulable") is not False:
            reasons.append("hop-2-closeout-node-not-ready-and-schedulable")
        versions = hop2_doc.get("versions")
        if not isinstance(versions, dict):
            reasons.append("hop-2-closeout-versions-missing")
        else:
            for comp in HOP_2_REQUIRED_COMPONENTS:
                if target_version is None or versions.get(comp) != target_version:
                    reasons.append(f"hop-2-closeout-component-version-mismatch:{comp}")
            for extra in ("coreDNS", "containerd", "externalEtcd"):
                val = versions.get(extra)
                if not (isinstance(val, str) and re.fullmatch(r"v?\d+\.\d+\.\d+", val) is not None):
                    reasons.append(f"hop-2-closeout-component-missing-or-invalid:{extra}")
        lineage = hop2_doc.get("hop1LineageSha256")
        if (
            not isinstance(lineage, dict)
            or lineage.get("minor-hop-1.34-to-1.35.json") != HOP_1_OUTCOME_SHA256
            or lineage.get("post-upgrade-health.json") != HOP_1_HEALTH_SHA256
        ):
            reasons.append("hop-2-closeout-hop1-lineage-mismatch")
        rec_hashes = hop2_doc.get("recordSha256")
        if (
            not isinstance(rec_hashes, dict)
            or not _is_nonempty_str(health_sha)
            or rec_hashes.get("post-upgrade-health.json") != health_sha
        ):
            reasons.append("hop-2-closeout-health-binding-mismatch")

    if health_doc is not None:
        if (
            health_doc.get("readyAndSchedulable") is not True
            or health_doc.get("restoredWorkloadScope") is not True
            or not _is_strict_int(health_doc.get("preservedWorkloadPvcs"))
            or health_doc.get("preservedWorkloadPvcs") <= 0
            or (target_version is not None and health_doc.get("kubernetesVersion") != target_version)
        ):
            reasons.append("hop-2-closeout-post-upgrade-health-invalid")

    if result_doc is not None:
        if result_doc.get("sourceVersion") != "v1.34.9":
            reasons.append("upgrade-result-source-version-mismatch")
        if target_version is None or result_doc.get("targetVersion") != target_version:
            reasons.append("upgrade-result-target-version-mismatch")
        final_versions = result_doc.get("finalClusterVersions")
        if hop2_doc is not None:
            if not (isinstance(final_versions, dict) and final_versions == hop2_doc.get("versions")):
                reasons.append("upgrade-result-final-versions-mismatch")
        elif not (isinstance(final_versions, dict) and len(final_versions) > 0):
            reasons.append("upgrade-result-final-versions-mismatch")
        if not _is_strict_int(result_doc.get("pvcCount")) or result_doc.get("pvcCount") <= 0:
            reasons.append("upgrade-result-pvc-count-invalid")
        if health_doc is not None and result_doc.get("pvcCount") != health_doc.get("preservedWorkloadPvcs"):
            reasons.append("upgrade-result-pvc-count-mismatch")
        h1 = result_doc.get("hop1")
        if (
            not isinstance(h1, dict)
            or h1.get("result") != "pass"
            or h1.get("outcomeSha256") != HOP_1_OUTCOME_SHA256
            or h1.get("healthSha256") != HOP_1_HEALTH_SHA256
        ):
            reasons.append("upgrade-result-hop1-binding-mismatch")
        h2 = result_doc.get("hop2")
        if (
            not isinstance(h2, dict)
            or h2.get("result") != "pass"
            or not _is_nonempty_str(hop2_sha)
            or h2.get("outcomeSha256") != hop2_sha
            or not _is_nonempty_str(health_sha)
            or h2.get("healthSha256") != health_sha
        ):
            reasons.append("upgrade-result-hop2-binding-mismatch")
        w_out = result_doc.get("workloadOutcomes")
        if not isinstance(w_out, dict):
            reasons.append("upgrade-result-workload-outcomes-missing")
        else:
            checked_keys: set[str] = set()
            for wk in HOP_2_REQUIRED_WORKLOAD_OUTCOMES:
                checked_keys.add(wk)
                entry_w = w_out.get(wk)
                if not isinstance(entry_w, dict) or entry_w.get("result") != "pass":
                    reasons.append(f"upgrade-result-workload-outcome-failed:{wk}")
            for wk, entry_w in sorted(w_out.items()):
                if wk in checked_keys:
                    continue
                if not isinstance(entry_w, dict) or entry_w.get("result") != "pass":
                    reasons.append(f"upgrade-result-workload-outcome-failed:{wk}")

    if health_doc is not None or result_doc is not None:
        health_pvc_digest = health_doc.get("pvcIdentityDigest") if health_doc is not None else None
        result_pvc_digest = result_doc.get("pvcIdentityDigest") if result_doc is not None else None
        if not (
            _is_sha256_hex(health_pvc_digest)
            and _is_sha256_hex(result_pvc_digest)
            and health_pvc_digest == result_pvc_digest
        ):
            reasons.append("upgrade-result-pvc-identity-digest-mismatch")

    summary_verified = False
    summary_binding_failed = False
    summary_entry: dict[str, Any] = {
        "present": False,
        "sha256": None,
        "signatureValid": False,
        "signatureStatus": "missing-or-unprovided",
        "bindingsValid": False,
    }
    if summary_path is not None:
        s_raw = _read_regular_file(summary_path)
        s_sig_path = summary_signature or Path(f"{summary_path}.sig")
        s_sig_raw = _read_regular_file(s_sig_path)
        summary_entry["present"] = s_raw is not None
        if s_raw is not None:
            summary_entry["sha256"] = sha256_bytes(s_raw)
        if s_sig_raw is not None:
            summary_entry["signatureSha256"] = sha256_bytes(s_sig_raw)
        if s_raw is not None and pinned_signers is not None:
            s_ok, s_msg = verify_ssh_signature_bytes(
                pinned_signers, principal, namespace, s_raw, s_sig_raw
            )
            summary_entry["signatureValid"] = s_ok
            summary_entry["signatureStatus"] = s_msg
            if s_ok:
                try:
                    summary_text = s_raw.decode("utf-8", errors="strict")
                except UnicodeDecodeError:
                    summary_binding_failed = True
                else:
                    if all(
                        _is_nonempty_str(d) and d in summary_text
                        for d in (hop2_sha, health_sha, result_sha)
                    ):
                        summary_entry["bindingsValid"] = True
                        summary_verified = True
                    else:
                        summary_binding_failed = True
        elif s_raw is not None:
            summary_entry["signatureStatus"] = f"trust-root-rejected:{trust_msg}"
    if summary_binding_failed:
        reasons.append("signed-sanitized-summary-binding-mismatch")
    elif not summary_verified:
        reasons.append("signed-sanitized-summary-required")
    records["summary.md"] = summary_entry

    passed = not reasons
    accepted_result = None
    if passed and result_doc is not None:
        accepted_result = {
            "completedAt": result_doc.get("completedAt"),
            "sourceVersion": result_doc.get("sourceVersion"),
            "targetVersion": result_doc.get("targetVersion"),
            "finalClusterVersions": result_doc.get("finalClusterVersions"),
            "pvcCount": result_doc.get("pvcCount"),
        }
    return {
        "passed": passed,
        "storyCompletionEligible": passed,
        "records": records,
        "summaryVerified": summary_verified,
        "acceptedResult": accepted_result,
        "blockingReasons": reasons,
    }


def evaluate_hop_compatibility(
    target_minor: str,
    components: dict[str, Any],
) -> dict[str, Any]:
    if target_minor not in ("1.35", "1.36"):
        raise ValueError(f"Unsupported target minor: {target_minor}")

    blockers: list[str] = []
    warnings: list[str] = []
    matrix: dict[str, dict[str, Any]] = {}

    ks_pods = components.get("kubesphereRuntimePods")
    ks_hooks = components.get("kubesphereWebhooks")
    ks_cleared = (
        _is_strict_int(ks_pods)
        and ks_pods == 0
        and _is_strict_int(ks_hooks)
        and ks_hooks == 0
    )
    if not ks_cleared:
        blockers.append("kubesphere-runtime-or-webhooks-present")
    matrix["KubeSphere"] = {
        "installed": f"pods={ks_pods},webhooks={ks_hooks}",
        "status": "cleared-retired" if ks_cleared else "blocked",
    }

    containerd_v = parse_semver(components.get("containerd"))
    containerd_ok = containerd_v is not None and containerd_v >= (2, 0, 0)
    if not containerd_ok:
        blockers.append(f"containerd-2.x-required-for-{target_minor}")
    matrix["containerd"] = {
        "installed": components.get("containerd"),
        "status": "compatible" if containerd_ok else "blocked",
    }

    calico_v = parse_semver(components.get("calico"))
    if target_minor == "1.35":
        calico_ok = calico_v is not None and calico_v >= (3, 31, 0)
    else:
        calico_ok = calico_v is not None and calico_v >= (3, 32, 0)
    if not calico_ok:
        blockers.append(f"calico-upgrade-required-for-{target_minor}")
    if calico_v is None:
        calico_range = "unknown"
    elif calico_v < (3, 31, 0):
        calico_range = "<1.35"
    elif calico_v < (3, 32, 0):
        calico_range = "1.32-1.35"
    else:
        calico_range = "1.36+"
    matrix["Calico/CNI"] = {
        "installed": components.get("calico"),
        "supportedRange": calico_range,
        "status": "compatible" if calico_ok else "blocked",
    }

    velero_v = parse_semver(components.get("velero"))
    if target_minor == "1.35":
        velero_ok = velero_v is not None and velero_v >= (1, 18, 0)
    else:
        velero_ok = velero_v is not None and velero_v >= (1, 19, 0)
    if not velero_ok:
        blockers.append(f"velero-upgrade-required-for-{target_minor}")
    if velero_v is None:
        velero_range = "unknown"
    elif velero_v < (1, 18, 0):
        velero_range = "<1.35"
    elif velero_v < (1, 19, 0):
        velero_range = "1.33-1.35"
    else:
        velero_range = "1.36+"
    matrix["Velero"] = {
        "installed": components.get("velero"),
        "supportedRange": velero_range,
        "status": "compatible" if velero_ok else "blocked",
    }

    openebs_v = parse_semver(components.get("openebsLocalpv"))
    if target_minor == "1.35":
        openebs_ok = openebs_v is not None and openebs_v >= (4, 4, 0)
        openebs_status = "compatible" if openebs_ok else "blocked"
        if not openebs_ok:
            blockers.append("openebs-localpv-incompatible-for-1.35")
    else:
        openebs_ok = openebs_v is not None and openebs_v >= (4, 6, 0)
        openebs_status = "compatible" if openebs_ok else "requires-verification"
        if not openebs_ok:
            blockers.append("openebs-localpv-1.36-verification-or-upgrade-required")
    matrix["OpenEBS/LocalPV"] = {
        "installed": components.get("openebsLocalpv"),
        "status": openebs_status,
    }

    cnpg_v = parse_semver(components.get("cloudnativePg"))
    cnpg_ok = cnpg_v is not None and cnpg_v >= (1, 30, 0)
    if not cnpg_ok:
        blockers.append(f"cloudnativepg-incompatible-for-{target_minor}")
    matrix["CloudNativePG"] = {
        "installed": components.get("cloudnativePg"),
        "status": "compatible" if cnpg_ok else "blocked",
    }

    cm_v = parse_semver(components.get("certManager"))
    cm_ok = cm_v is not None and cm_v >= (1, 21, 0)
    if not cm_ok:
        blockers.append(f"cert-manager-incompatible-for-{target_minor}")
    matrix["cert-manager"] = {
        "installed": components.get("certManager"),
        "status": "compatible" if cm_ok else "blocked",
    }

    dapr_v = parse_semver(components.get("dapr"))
    dapr_ok = dapr_v is not None and dapr_v >= (1, 19, 0)
    if not dapr_ok:
        blockers.append(f"dapr-incompatible-for-{target_minor}")
    matrix["Dapr"] = {
        "installed": components.get("dapr"),
        "status": "compatible" if dapr_ok else "blocked",
    }

    traefik_v = parse_semver(components.get("traefik"))
    traefik_ok = traefik_v is not None and traefik_v >= (3, 7, 0)
    if not traefik_ok:
        blockers.append(f"traefik-incompatible-for-{target_minor}")
    matrix["Traefik"] = {
        "installed": components.get("traefik"),
        "status": "compatible" if traefik_ok else "blocked",
    }

    ms_v = parse_semver(components.get("metricsServer"))
    ms_ok = ms_v is not None and ms_v >= (0, 9, 0)
    if not ms_ok:
        blockers.append(f"metrics-server-incompatible-for-{target_minor}")
    matrix["metrics-server"] = {
        "installed": components.get("metricsServer"),
        "status": "compatible" if ms_ok else "blocked",
    }

    coredns_v = parse_semver(components.get("coredns"))
    coredns_ok = coredns_v is not None and coredns_v >= (1, 12, 0)
    if not coredns_ok:
        blockers.append(f"coredns-incompatible-for-{target_minor}")
    matrix["CoreDNS"] = {
        "installed": components.get("coredns"),
        "status": "compatible" if coredns_ok else "blocked",
    }

    proxy_mode = components.get("kubeProxyMode")
    if proxy_mode not in VALID_KUBE_PROXY_MODES:
        blockers.append(f"kube-proxy-mode-unsupported:{proxy_mode}")
        proxy_status = "blocked"
    elif proxy_mode == "ipvs":
        warnings.append(
            "kube-proxy-ipvs-deprecated-in-1.35: functional in 1.35/1.36; plan future nftables migration"
        )
        proxy_status = "compatible-with-deprecation-warning"
    else:
        proxy_status = "compatible"
    matrix["kube-proxy"] = {
        "mode": proxy_mode,
        "status": proxy_status,
    }

    return {
        "targetMinor": target_minor,
        "compatible": len(blockers) == 0,
        "componentMatrix": matrix,
        "warnings": warnings,
        "blockingReasons": blockers,
    }


def evaluate_all(
    project_root: Path,
    story40_bundle: Path,
    story40_trust: Path,
    story427_accept: Path,
    story427_postflight: Path,
    story427_trust: Path,
    now: datetime,
    components: dict[str, Any] | None = None,
    expected_fingerprint: str = PINNED_ADMIN_KEY_FINGERPRINT,
    procedure_signature: Path | None = None,
    procedure_trust: Path | None = None,
    hop2_procedure_signature: Path | None = None,
    hop1_closeout: Path | None = None,
    hop2_closeout: Path | None = None,
    summary_path: Path | None = None,
    summary_signature: Path | None = None,
) -> dict[str, Any]:
    now = _require_aware_utc(now)
    s40_status = read_story_status(project_root, STORY_40)
    s427_status = read_story_status(project_root, STORY_427)

    s40_res = verify_story_40(
        story40_bundle,
        story40_trust,
        now,
        expected_fingerprint=expected_fingerprint,
    )
    s427_res = verify_story_427(
        story427_accept,
        story427_postflight,
        story427_trust,
        now,
        expected_fingerprint=expected_fingerprint,
    )
    accept_sha = s427_res["records"].get("accept-result.json", {}).get("sha256")
    proc_res = verify_procedures(
        project_root,
        allowed_signers=procedure_trust or story427_trust,
        expected_fingerprint=expected_fingerprint,
        expected_story427_accept_sha256=(
            accept_sha if _is_nonempty_str(accept_sha) else STORY_427_ACCEPTED_RESULT_SHA256
        ),
        procedure_signature=procedure_signature,
    )
    hop2_retirement = verify_story_427(
        story427_accept,
        story427_postflight,
        story427_trust,
        now,
        expected_fingerprint=expected_fingerprint,
        historical_acceptance=True,
    )
    hop2_proc = verify_procedures(
        project_root,
        allowed_signers=procedure_trust or story427_trust,
        expected_fingerprint=expected_fingerprint,
        expected_story427_accept_sha256=(
            accept_sha if _is_nonempty_str(accept_sha) else STORY_427_ACCEPTED_RESULT_SHA256
        ),
        procedure_signature=hop2_procedure_signature,
        hop2=True,
    )
    hop1_closeout_res = verify_hop1_closeout(
        hop1_closeout,
        procedure_trust or story427_trust,
        now,
        expected_fingerprint=expected_fingerprint,
    )
    hop2_closeout_res = (
        verify_hop2_closeout(
            hop2_closeout,
            procedure_trust or story427_trust,
            now,
            expected_fingerprint=expected_fingerprint,
            summary_path=summary_path,
            summary_signature=summary_signature,
        )
        if (
            hop2_closeout is not None
            or summary_path is not None
            or summary_signature is not None
        )
        else None
    )
    if hop2_closeout_res is not None:
        prereq_blockers: list[str] = []
        if s40_status != "done":
            prereq_blockers.append(f"story-4.0-sprint-status:{s40_status}")
        if s427_status != "done":
            prereq_blockers.append(f"story-4.27-sprint-status:{s427_status}")
        if not hop1_closeout_res["passed"]:
            prereq_blockers.append("hop-1-closeout-not-verified")
        if not hop2_retirement["passed"]:
            prereq_blockers.append("story-4.27-historical-acceptance-not-verified")
        if not hop2_proc["successorApproved"]:
            prereq_blockers.append("hop-2-procedure-not-approved")
        hop2_closeout_res["prerequisiteBlockingReasons"] = prereq_blockers
        if prereq_blockers:
            hop2_closeout_res["blockingReasons"] = [
                *hop2_closeout_res["blockingReasons"],
                *prereq_blockers,
            ]
        hop2_closeout_res["storyCompletionEligible"] = (
            hop2_closeout_res["passed"] and not prereq_blockers
        )

    comp = components if components is not None else dict(DEFAULT_POST_RETIREMENT_COMPONENTS)
    hop1_compat = evaluate_hop_compatibility("1.35", comp)
    hop2_compat = evaluate_hop_compatibility("1.36", comp)

    common_blocking: list[str] = []
    if s40_status != "done":
        common_blocking.append(f"story-4.0-sprint-status:{s40_status}")
    if s427_status != "done":
        common_blocking.append(f"story-4.27-sprint-status:{s427_status}")
    common_blocking.extend(s40_res["blockingReasons"])
    blocking = common_blocking.copy()
    blocking.extend(s427_res["blockingReasons"])
    blocking.extend(proc_res["blockingReasons"])
    blocking.extend([f"hop-1.35:{r}" for r in hop1_compat["blockingReasons"]])
    # Always require live per-hop operational gates that this offline verifier cannot establish.
    blocking.extend(
        [
            "live-hop-1-kubeadm-plan-and-cgroup-v2-pending",
            "fresh-pre-hop-dynamic-storage-probes-pending",
            "forgejo-5-orphaned-objects-disposition-and-authenticated-smoke-approval-pending",
            "administrator-signed-hop-gate-pending",
        ]
    )
    hop2_blocking = [
        *common_blocking,
        *hop2_retirement["blockingReasons"],
        *hop2_proc["blockingReasons"],
        *hop1_closeout_res["blockingReasons"],
        *hop2_compat["blockingReasons"],
        "fresh-post-hop-1-story-4.0-recovery-and-independent-readback-required",
        "current-private-native-access-and-retirement-clearance-required",
        "fresh-post-hop-1-etcd-isolated-restore-and-node-recovery-required",
        "live-hop-2-target-preflight-and-complete-api-addon-qualification-required",
        "fresh-pre-hop-2-storage-and-workload-health-required",
        "approved-hop-2-outage-owners-and-signed-hop-gate-required",
    ]
    if components is None:
        hop2_blocking.append("fresh-post-hop-1-component-inventory-required")

    result: dict[str, Any] = {
        "schemaVersion": 1,
        "storyId": STORY_41,
        "evaluatedAt": now.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "gateState": "closed",
        "mutationAuthorized": False,
        "sprintStatus": {
            "story40": s40_status,
            "story427": s427_status,
        },
        "story40Verification": s40_res,
        "story427Verification": s427_res,
        "procedureVerification": proc_res,
        "hop1CloseoutVerification": hop1_closeout_res,
        "hop2Story427HistoricalAcceptanceVerified": hop2_retirement["passed"],
        "hop2ProcedureVerification": hop2_proc,
        "compatibility": {
            "hop1_1_34_to_1_35": hop1_compat,
            "hop2_1_35_to_1_36": hop2_compat,
        },
        "hop1BlockingReasons": blocking,
        "hop2AdditionalBlockers": hop2_compat["blockingReasons"],
        "hop2BlockingReasons": hop2_blocking,
    }
    if hop2_closeout_res is not None:
        result["hop2CloseoutVerification"] = hop2_closeout_res
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
    )
    parser.add_argument(
        "--story40-bundle",
        type=Path,
        default=Path.home() / "hexalith-recovery-evidence/4-0/20261129t163256z",
    )
    parser.add_argument(
        "--story40-trust",
        type=Path,
        default=Path.home() / "hexalith-management-evidence/trust/allowed_signers",
    )
    parser.add_argument(
        "--story427-accept",
        type=Path,
        default=None,
    )
    parser.add_argument(
        "--story427-postflight",
        type=Path,
        default=Path.home()
        / "hexalith-management-evidence/postflight/s427-exec-20261130t160426z",
    )
    parser.add_argument(
        "--story427-trust",
        type=Path,
        default=Path.home() / "hexalith-management-evidence/trust/allowed_signers",
    )
    parser.add_argument(
        "--components",
        type=Path,
        default=None,
        help="Optional JSON file overriding the component compatibility inventory",
    )
    parser.add_argument(
        "--now",
        type=str,
        default=None,
        help="Optional ISO-8601 timezone-aware timestamp override for deterministic verification",
    )
    parser.add_argument(
        "--procedure-signature",
        type=Path,
        help="Detached approval of the pinned MAINTENANCE-V2.md bytes, kept outside Git",
    )
    parser.add_argument(
        "--procedure-trust",
        type=Path,
        help="Administrator allowed_signers file for the hexalith-upgrade namespace",
    )
    parser.add_argument(
        "--hop2-procedure-signature",
        type=Path,
        help="Detached signature for the exact approved MAINTENANCE-V3.md bytes",
    )
    parser.add_argument(
        "--hop1-closeout",
        type=Path,
        help="Local directory containing the signed Hop 1 outcome and workload closeout",
    )
    parser.add_argument(
        "--hop2-closeout",
        type=Path,
        help="Local directory containing the signed Hop 2 outcome, workload closeout, and final upgrade-result.json",
    )
    parser.add_argument(
        "--summary",
        type=Path,
        help="Optional sanitized summary Markdown file to verify against the pinned Administrator signature",
    )
    parser.add_argument(
        "--summary-signature",
        type=Path,
        help="Optional detached signature path for --summary (defaults to <summary>.sig)",
    )
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args(argv)

    project_root = args.project_root.resolve()
    accept_path = args.story427_accept or (
        project_root
        / "_bmad-output/implementation-artifacts/evidence/epic-4/4-27/s427-accept-20261130t1623z/result.json"
    )
    if args.now is not None:
        now = parse_timestamp(args.now)
        if now is None:
            parser.exit(2, "Invalid --now timestamp\n")
    else:
        now = datetime.now(timezone.utc)

    components: dict[str, Any] | None = None
    if args.components is not None:
        comp_raw = _read_regular_file(args.components)
        if comp_raw is None:
            parser.exit(2, "Invalid --components path (missing, unreadable, or symlink)\n")
        components = _load_json_object(comp_raw)
        if components is None:
            parser.exit(2, "Invalid --components JSON object\n")

    if args.output is not None and args.output.is_symlink():
        parser.exit(2, "Refusing to write to symlink --output\n")

    report = evaluate_all(
        project_root=project_root,
        story40_bundle=args.story40_bundle,
        story40_trust=args.story40_trust,
        story427_accept=accept_path,
        story427_postflight=args.story427_postflight,
        story427_trust=args.story427_trust,
        now=now,
        components=components,
        procedure_signature=args.procedure_signature,
        procedure_trust=args.procedure_trust,
        hop2_procedure_signature=args.hop2_procedure_signature,
        hop1_closeout=args.hop1_closeout,
        hop2_closeout=args.hop2_closeout,
        summary_path=args.summary,
        summary_signature=args.summary_signature,
    )
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        if args.output.is_symlink():
            parser.exit(2, "Refusing to write to symlink --output\n")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
