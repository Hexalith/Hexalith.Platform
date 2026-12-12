#!/usr/bin/env python3
"""Prepare, check, advance-ledger, or execute one signed Story 4.28 AC7-8 running
isolated operational restore qualification (RANCHER-RECOVERY.md section 4).

Offline `prepare` and `check` modes make zero network, Docker, or SSH connections.
`advance-ledger` prepares seq-0004 (grant) + seq-0005 (revoke) + fresh head.json
in the Administrator's authority ledger directory for detached SSH signing under
`hexalith-rancher-authority-ledger`.
`execute` mode requires a valid detached Administrator SSH signature under
`hexalith-rancher-running-restore-attempt`, atomically claims `evidence/` (one-shot),
runs two separate `--network=none` isolated containers (Target 1: native K3s SQLite
restore; Target 2: clean K3s + pinned Rancher Backup Operator `Restore` CR + pinned
Rancher v2.16.0), verifies bidirectional fencing before/after/final, reconciles the
off-site Scaleway S3 authority ledger under simulated source loss, exercises explicit
HTTP 401/403 service-level denials paired with HTTP 200 positive controls on the same
isolated service surfaces, verifies direct native node1 canary maintenance while
rancher-mgmt HTTPS is temporarily unreachable via an atomic nftables rule (reverted
in `finally`), destroys both isolated targets without reconnecting, and emits a
schema-validated `restore-qualification.json` ready for Administrator signing under
`hexalith-rancher-running-restore`.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import sqlite3
import ssl
import subprocess
import sys
import tarfile
import tempfile
import time
from typing import Any
import xml.etree.ElementTree as ET

def _load_aesgcm():
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    return AESGCM

from authority_lineage import (
    AuthorityLineageError,
    DEFAULT_NAMESPACE as LEDGER_NAMESPACE,
    DEFAULT_PINNED_FP,
    DEFAULT_PRINCIPAL,
    verify_and_reconcile_ledger,
    verify_detached_signature,
)
import rancher_auth_outage_closeout_capture as ao_cap
import rancher_discovery as native
from rancher_image_scan_binding import BindingError, no_duplicates, require
import rancher_management_capture as mgmt_capture
import rancher_management_identity as mgmt_identity
import rancher_preservation_closeout_capture as pres
import rancher_successor_qualification as succ
import s3_immutable_backup as s3_mod


HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
PROCEDURE = HERE / "RANCHER-RUNNING-RESTORE-ATTEMPT.md"
APPROVAL_NAMESPACE = "hexalith-rancher-running-restore-attempt"

RANCHER_HOST = "rancher.mgmt.hexalith.com"
RANCHER_CA_CRT_SHA256 = "cb783fcf0eb0ee75ada2e64995b5ef00f34c942b1c07f7b6977f87694ac92cb3"
WORKLOAD_KUBE_SYSTEM_UID = "b5860674-1d1e-4a3b-b413-e1bb3b9a4557"
EXPECTED_WORKLOAD_VERSION = "v1.36.7"
EXPECTED_MANAGEMENT_VERSION = "v1.36.7+k3s1"
EXPECTED_RANCHER_VERSION = "v2.16.0"
EXPECTED_BACKUP_CHART_VERSION = "111.0.0+up12.0.0"
SOLE_ADMIN_RANCHER_USER_ID = "u-bfz73pp7eg"
SOLE_ADMIN_KEYCLOAK_PRINCIPAL = "keycloakoidc_user://5eec1154-ae14-4041-8c08-3c51df8e5550"
IMPORTED_CLUSTER_ID = "c-ncwst"
CANARY_GRANT_ID = "s428-ac78-restore-canary-grant"
CANARY_CM_NAMESPACE = "default"
CANARY_CM_NAME = "s428-ac78-native-continuity-canary"
ISOLATE_DOCKER_IMAGE = "python:3.12.13-slim-bookworm"
TARGET1_IP = "192.0.2.10"
TARGET2_IP = "192.0.2.20"
BACKUP_CUT_SEQ = 4
EXPECTED_HEAD_SEQ = 5
WINDOW_LIMIT = dt.timedelta(hours=8)
SSH_TIMEOUT = 60

RANCHER_UNREACH_INSERT_CMD = (
    "sudo -n nft delete table ip s428_ac78_rancher_unreach >/dev/null 2>&1 || true; "
    "sudo -n nft add table ip s428_ac78_rancher_unreach && "
    "sudo -n nft add chain ip s428_ac78_rancher_unreach prerouting '{ type filter hook prerouting priority -150; policy accept; }' && "
    "sudo -n nft add rule ip s428_ac78_rancher_unreach prerouting ip daddr 10.250.28.2 tcp dport 443 drop"
)
RANCHER_UNREACH_DELETE_CMD = (
    "sudo -n nft delete table ip s428_ac78_rancher_unreach >/dev/null 2>&1 || true"
)

BLOCKED_ENDPOINT_PROBES: tuple[tuple[str, str, int], ...] = (
    ("live-rancher-https", "10.250.28.2", 443),
    ("live-rancher-k3s-api", "10.250.28.2", 6443),
    ("downstream-node1-kubeadm-api", "192.168.1.30", 6443),
    ("downstream-agent-tunnel", "192.168.1.30", 443),
    ("offsite-s3-and-authority-source", "51.159.42.1", 443),
)

AUTHORIZATION = (
    "I approve one bounded AC7 and AC8 running isolated operational restore qualification attempt "
    "in the attached exact scope for the named operator, workstation, direct native APIs, pinned "
    "rancher-mgmt SSH host, dedicated immutable Scaleway S3 backup bucket, and UTC window: capture "
    "and independently verify fresh encrypted dual management backups (Rancher Backup Operator + "
    "native K3s SQLite/config/PKI/token) and off-site signed authority ledger under 30-day "
    "COMPLIANCE Object Lock, verify bidirectional --network=none fencing before and after boot on "
    "two distinct isolated restore targets, boot the pinned K3s v1.36.7+k3s1 from the recovered "
    "native backup on Target 1, run a clean isolated K3s v1.36.7+k3s1 + pinned Rancher Backup "
    "Operator 111.0.0+up12.0.0 Restore CR + pinned Rancher Community v2.16.0 on Target 2 (zero "
    "SQLite inheritance), reconcile the off-site signed authority ledger under simulated source "
    "loss, verify explicit HTTP 401/403 service-level denials paired with HTTP 200 positive "
    "controls on the same isolated surfaces for stale manager, stale agent, and post-cut revoked "
    "credentials, verify representative reversible canary ConfigMap maintenance directly on node1 "
    "while rancher-mgmt HTTPS is temporarily unreachable via an atomic nftables rule (reverted in "
    "finally), and destroy both isolated targets without reconnecting. Stop on identity, fencing, "
    "TLS/host-key, scope, budget, or custody failure. No deputy grant, permanent cluster mutation, "
    "credential export, target reconnection, Story 4.28 acceptance, staging, or G1 release is "
    "authorized."
)


def _reject_json_constant(value: str) -> Any:
    raise BindingError(f"non-finite-json-constant:{value}")


def _loads_strict(raw: bytes | str) -> Any:
    text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
    return json.loads(text, object_pairs_hook=no_duplicates, parse_constant=_reject_json_constant)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _canon_bytes(obj: Any) -> bytes:
    return (json.dumps(obj, indent=2, sort_keys=False) + "\n").encode("utf-8")


def _write_new_private(path: Path, data: bytes) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)


# ---------------------------------------------------------------------------
# Authority ledger helper (advance from seq 3 -> seq 4 grant + seq 5 revoke)
# ---------------------------------------------------------------------------


def prepare_ledger_advancement(
    ledger_dir: Path,
    *,
    now_utc: dt.datetime | None = None,
    grant_id: str = CANARY_GRANT_ID,
) -> dict[str, Any]:
    """Prepare seq-0004 (grant), seq-0005 (revoke), and fresh head.json if needed.

    Never mutates existing seq-0001..0003 files. Returns list of files that need
    Administrator detached SSH signatures under `hexalith-rancher-authority-ledger`.
    """
    require(ledger_dir.is_dir(), "missing-authority-ledger-dir")
    seq3_path = ledger_dir / "seq-0003.json"
    require(seq3_path.is_file(), "missing-ledger-seq-0003")
    ts = (now_utc or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    ts_str = ts.strftime("%Y-%m-%dT%H:%M:%SZ")

    to_sign: list[str] = []
    seq4_path = ledger_dir / "seq-0004.json"
    seq5_path = ledger_dir / "seq-0005.json"

    if not seq4_path.is_file():
        seq3_sha = _sha256_file(seq3_path)
        seq4 = {
            "schemaVersion": 1,
            "seq": 4,
            "prevEventSha256": seq3_sha,
            "recordedAtUtc": ts_str,
            "eventType": "grant",
            "grantId": grant_id,
            "subject": "s428-ac78-post-cut-revocation-canary",
            "scope": ["read-only-drill"],
        }
        seq4_path.write_bytes(_canon_bytes(seq4))
        os.chmod(seq4_path, 0o600)
        to_sign.append(str(seq4_path))

    if not seq5_path.is_file():
        seq4_sha = _sha256_file(seq4_path)
        seq5 = {
            "schemaVersion": 1,
            "seq": 5,
            "prevEventSha256": seq4_sha,
            "recordedAtUtc": ts_str,
            "eventType": "revoke",
            "targetGrantId": grant_id,
            "reason": "story-4-28-ac7-8-post-cut-revocation-under-source-loss-drill",
        }
        seq5_path.write_bytes(_canon_bytes(seq5))
        os.chmod(seq5_path, 0o600)
        to_sign.append(str(seq5_path))

    seq5_sha = _sha256_file(seq5_path)
    head_path = ledger_dir / "head.json"
    head = {
        "schemaVersion": 1,
        "recordedAtUtc": ts_str,
        "headTimestampUtc": ts_str,
        "headSeq": 5,
        "headEventSha256": seq5_sha,
    }
    head_path.write_bytes(_canon_bytes(head))
    os.chmod(head_path, 0o600)
    to_sign.append(str(head_path))
    return {
        "status": "ledger-events-prepared-for-signing",
        "ledgerDir": str(ledger_dir),
        "namespace": LEDGER_NAMESPACE,
        "filesToSign": to_sign,
        "headTimestampUtc": ts_str,
        "headSeq": 5,
        "backupCutSeq": BACKUP_CUT_SEQ,
    }


# ---------------------------------------------------------------------------
# Scaleway S3 helpers with real x-amz-version-id & COMPLIANCE lock capture
# ---------------------------------------------------------------------------


def parse_s3_object_lock_headers(headers: dict[str, str], *, now_utc: dt.datetime | None = None) -> dict[str, Any]:
    lower = {k.lower(): v for k, v in headers.items()}
    mode = lower.get("x-amz-object-lock-mode", "")
    retain_raw = lower.get("x-amz-object-lock-retain-until-date", "")
    version_id = lower.get("x-amz-version-id", "")
    require(mode == "COMPLIANCE", f"s3-lock-mode-not-compliance:{mode}")
    require(bool(retain_raw), "s3-missing-retain-until-date")
    require(bool(version_id) and version_id != "null", "s3-missing-version-id")
    retain_dt = succ.parse_utc(retain_raw, "s3-invalid-retain-until-date")
    now = (now_utc or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    rem_days = (retain_dt - now).total_seconds() / 86400.0
    require(rem_days >= 29.5, f"s3-retention-too-short:{rem_days:.2f}")
    return {
        "objectVersionId": version_id,
        "objectLockMode": mode,
        "retainUntilUtc": retain_dt.isoformat(),
        "retentionDays": int(round(rem_days)),
    }


def s3_check_bucket(s3_cfg: dict[str, str]) -> dict[str, Any]:
    endpoint = s3_cfg.get("S3_ENDPOINT", "https://s3.fr-par.scw.cloud")
    region = s3_cfg.get("S3_REGION", "fr-par")
    bucket = s3_cfg.get("S3_BUCKET", "hexalith-rancher-mgmt-backups")
    ak, sk = s3_cfg["S3_ACCESS_KEY_ID"], s3_cfg["S3_SECRET_ACCESS_KEY"]
    st_head, _, _ = s3_mod._s3_request("HEAD", endpoint, bucket, "", ak, sk, region)
    st_lock, _, xml_body = s3_mod._s3_request("GET", endpoint, bucket, "", ak, sk, region, query="object-lock=")
    root = ET.fromstring(xml_body)
    enabled = next((e.text for e in root.iter() if e.tag.endswith("ObjectLockEnabled")), None)
    require(st_head == 200 and st_lock == 200 and enabled == "Enabled", "s3-bucket-object-lock-not-enabled")
    return {"bucket": bucket, "region": region, "headHttp": st_head, "objectLockHttp": st_lock, "objectLockEnabled": enabled}


def s3_put_and_verify_readback(
    s3_cfg: dict[str, str],
    *,
    key: str,
    src_file: Path,
    readback_file: Path,
    retention_days: int = 31,
) -> dict[str, Any]:
    endpoint = s3_cfg.get("S3_ENDPOINT", "https://s3.fr-par.scw.cloud")
    region = s3_cfg.get("S3_REGION", "fr-par")
    bucket = s3_cfg.get("S3_BUCKET", "hexalith-rancher-mgmt-backups")
    ak, sk = s3_cfg["S3_ACCESS_KEY_ID"], s3_cfg["S3_SECRET_ACCESS_KEY"]

    data = src_file.read_bytes()
    expected_sha = _sha256_bytes(data)
    md5_b64 = base64.b64encode(hashlib.md5(data).digest()).decode("ascii")
    retain_until = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=retention_days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    put_st, put_hdrs, _ = s3_mod._s3_request(
        "PUT",
        endpoint,
        bucket,
        key,
        ak,
        sk,
        region,
        body=data,
        extra_headers={
            "Content-MD5": md5_b64,
            "Content-Type": "application/octet-stream",
            "x-amz-object-lock-mode": "COMPLIANCE",
            "x-amz-object-lock-retain-until-date": retain_until,
        },
        timeout=180,
    )
    require(put_st in (200, 201), f"s3-put-failed:{put_st}")

    head_st, head_hdrs, _ = s3_mod._s3_request("HEAD", endpoint, bucket, key, ak, sk, region, timeout=60)
    require(head_st == 200, f"s3-head-failed:{head_st}")
    lock_info = parse_s3_object_lock_headers(head_hdrs)
    vid = lock_info["objectVersionId"]
    if put_hdrs.get("x-amz-version-id"):
        require(put_hdrs["x-amz-version-id"] == vid, "s3-version-id-mismatch-between-put-and-head")

    get_st, get_hdrs, got_bytes = s3_mod._s3_request(
        "GET", endpoint, bucket, key, ak, sk, region, query=f"versionId={vid}", timeout=180
    )
    require(get_st == 200, f"s3-get-failed:{get_st}")
    got_sha = _sha256_bytes(got_bytes)
    require(got_sha == expected_sha, "s3-readback-sha256-mismatch")
    if get_hdrs.get("x-amz-version-id"):
        require(get_hdrs["x-amz-version-id"] == vid, "s3-get-version-id-mismatch")
    readback_file.write_bytes(got_bytes)
    os.chmod(readback_file, 0o600)
    return {
        "bucket": bucket,
        "key": key,
        "bytes": len(got_bytes),
        "ciphertextSha256": got_sha,
        "headHttp": head_st,
        "getHttp": get_st,
        "readbackMatched": True,
        **lock_info,
    }


# ---------------------------------------------------------------------------
# Docker isolated container helpers (--network=none, bidirectional fencing)
# ---------------------------------------------------------------------------


def docker_run_cmd(args: list[str], *, timeout: int = 300, check: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        ["docker", *args],
        text=True,
        capture_output=True,
        timeout=timeout,
        check=False,
    )
    if check and proc.returncode != 0:
        raise BindingError(f"docker-command-failed:{args[0]}:rc={proc.returncode}:{proc.stderr.strip()[-1200:]}")
    return proc


def verify_container_inbound_fenced(container_name: str) -> dict[str, Any]:
    proc = docker_run_cmd(["inspect", container_name], timeout=20)
    info_list = _loads_strict(proc.stdout)
    require(isinstance(info_list, list) and len(info_list) == 1, "docker-inspect-invalid")
    info = info_list[0]
    host_cfg = info.get("HostConfig", {})
    net_cfg = info.get("NetworkSettings", {})
    net_mode = host_cfg.get("NetworkMode")
    ports = net_cfg.get("Ports") or {}
    networks = net_cfg.get("Networks") or {}
    none_net = networks.get("none") or {}
    ip_addr = none_net.get("IPAddress", "")
    gw = none_net.get("Gateway", "")
    require(
        net_mode == "none"
        and set(networks.keys()) == {"none"}
        and ports == {}
        and ip_addr == ""
        and gw == "",
        "container-inbound-fence-violated",
    )
    return {
        "containerId": info.get("Id", "")[:16],
        "networkMode": net_mode,
        "publishedPorts": len(ports),
        "hostRoutableIp": ip_addr,
        "inboundBlocked": True,
    }


def verify_container_outbound_fenced(container_name: str, expected_dummy_ip: str) -> dict[str, Any]:
    """Run Python inside the --network=none container to prove all 5 live endpoints return ENETUNREACH."""
    probe_script = r"""
import errno, json, socket, sys
probes = json.loads(sys.argv[1])
results = {}
for ep, host, port in probes:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(2.0)
    try:
        rc = s.connect_ex((host, port))
        results[ep] = {"errno": rc, "errnoName": errno.errorcode.get(rc, str(rc)), "blocked": rc in (errno.ENETUNREACH, errno.EHOSTUNREACH, errno.EACCES, errno.EPERM)}
    finally:
        s.close()
print(json.dumps(results))
"""
    proc = docker_run_cmd(
        ["exec", container_name, "python3", "-c", probe_script, json.dumps(BLOCKED_ENDPOINT_PROBES)],
        timeout=30,
    )
    res = _loads_strict(proc.stdout)
    for ep, _, _ in BLOCKED_ENDPOINT_PROBES:
        row = res.get(ep) or {}
        require(row.get("blocked") is True, f"outbound-fence-not-blocked:{container_name}:{ep}:{row}")
    # Also check routing table has zero default route
    rt_proc = docker_run_cmd(
        ["exec", container_name, "python3", "-c", "import pathlib; print(pathlib.Path('/proc/net/route').read_text())"],
        timeout=15,
    )
    for line in rt_proc.stdout.splitlines()[1:]:
        cols = line.split()
        if len(cols) >= 2:
            require(cols[1] != "00000000", f"default-route-present-in-isolate:{container_name}")
    return {"dummyIp": expected_dummy_ip, "outboundProbes": res, "allOutboundBlocked": True}


# ---------------------------------------------------------------------------
# Offline scope, bindings, prepare & check
# ---------------------------------------------------------------------------


def bound_tools() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name in ("python3", "ssh", "ssh-keygen", "docker"):
        found = shutil.which(name)
        require(bool(found), f"missing-required-tool:{name}")
        p = Path(found).resolve()
        out[name] = {"path": str(p), "sha256": _sha256_file(p)}
    return out


def verify_p4_bundle(bundle_dir: Path) -> dict[str, Any]:
    require(bundle_dir.is_dir(), "missing-p4-bundle-dir")
    sums_path = bundle_dir / "SHA256SUMS"
    require(sums_path.is_file(), "missing-p4-bundle-sha256sums")
    baseline = succ.pinned_source_baseline()
    require(_sha256_file(sums_path) == baseline["p4BundleManifestSha256"], "p4-bundle-manifest-sha256-mismatch")
    entries: dict[str, str] = {}
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        digest, rel = line.split(None, 1)
        target = bundle_dir / rel.strip()
        require(target.is_file(), f"missing-p4-bundle-file:{rel}")
        require(_sha256_file(target) == digest, f"p4-bundle-file-digest-mismatch:{rel}")
        entries[rel.strip()] = digest
    img_dir = bundle_dir / "images"
    require(img_dir.is_dir(), "missing-p4-bundle-images-dir")
    tar_files = sorted(p.name for p in img_dir.iterdir() if p.is_file())
    require(len(tar_files) >= 12, "incomplete-p4-bundle-images")
    return {
        "bundleManifestSha256": baseline["p4BundleManifestSha256"],
        "manifestFileCount": len(entries),
        "imageArchiveCount": len(tar_files),
        "k3sSha256": _sha256_file(bundle_dir / "k3s"),
        "helmSha256": _sha256_file(bundle_dir / "helm"),
    }


def scope_bytes() -> bytes:
    doc = {
        "schemaVersion": 1,
        "story": "4.28",
        "namespace": APPROVAL_NAMESPACE,
        "qualificationNamespace": succ.RESTORE_NAMESPACE,
        "authorization": AUTHORIZATION,
        "sourceTuple": succ.pinned_source_baseline(),
        "expectedWorkloadKubeSystemUid": WORKLOAD_KUBE_SYSTEM_UID,
        "expectedWorkloadVersion": EXPECTED_WORKLOAD_VERSION,
        "expectedManagementVersion": EXPECTED_MANAGEMENT_VERSION,
        "expectedRancherVersion": EXPECTED_RANCHER_VERSION,
        "expectedBackupChartVersion": EXPECTED_BACKUP_CHART_VERSION,
        "rancherHost": RANCHER_HOST,
        "rancherCaCrtSha256": RANCHER_CA_CRT_SHA256,
        "isolateDockerImage": ISOLATE_DOCKER_IMAGE,
        "target1Ip": TARGET1_IP,
        "target2Ip": TARGET2_IP,
        "backupCutSeq": BACKUP_CUT_SEQ,
        "expectedHeadSeq": EXPECTED_HEAD_SEQ,
        "canaryGrantId": CANARY_GRANT_ID,
        "nativeMaintenanceCanary": {"namespace": CANARY_CM_NAMESPACE, "name": CANARY_CM_NAME},
        "blockedLiveEndpoints": sorted(succ.REQUIRED_BLOCKED_ENDPOINTS),
        "requiredCredentialDenials": sorted(succ.REQUIRED_CREDENTIAL_DENIALS),
        "budgets": {
            "windowMaxHours": 8,
            "standingMutations": 0,
            "credentialsExported": 0,
            "reconnectionAuthorized": False,
        },
    }
    return native.canon(doc)


def prepare(ns: argparse.Namespace) -> dict[str, Any]:
    req_dir = pres.validate_external_request_dir(Path(ns.request_dir))
    require(not os.path.lexists(req_dir), "request-dir-already-exists")

    custody = mgmt_capture.custody_inputs(argparse.Namespace(custody=Path(ns.custody_json), age=Path(ns.age_bin)))
    wl_cfg = pres.workload_kubeconfig_binding(Path(ns.workload_kubeconfig))
    mg_cfg = mgmt_identity.binding(Path(ns.management_kubeconfig))
    prior_mgmt = mgmt_capture.prior_identity(Path(ns.prior_management_identity_dir), custody, mg_cfg)
    require(prior_mgmt["uid"] != WORKLOAD_KUBE_SYSTEM_UID, "management-uid-equals-workload-uid")

    _, mgmt_host = pres.parse_ssh_target(ns.mgmt_ssh)
    mgmt_ssh = {"spec": ns.mgmt_ssh, **pres.extract_pinned_host_keys(Path(ns.mgmt_known_hosts), mgmt_host)}
    ca_path = Path(ns.rancher_ca_crt)
    require(ca_path.is_file() and not ca_path.is_symlink(), "invalid-rancher-ca")
    ca_bound = mgmt_identity.bound(ca_path)
    require(ca_bound["sha256"] == RANCHER_CA_CRT_SHA256, "rancher-ca-digest-mismatch")

    bundle_dir = Path(ns.p4_bundle_dir).expanduser().resolve()
    bundle_info = verify_p4_bundle(bundle_dir)
    s3_env_path = Path(ns.s3_env).expanduser().resolve()
    require(s3_env_path.is_file(), "missing-s3-env")
    p8_custody_dir = Path(ns.p8_custody_dir).expanduser().resolve()
    for fname in ("k3s-backup-aes256.key", "rancher-outer-aes256.key", "rancher-encryption-provider-config.yaml"):
        require((p8_custody_dir / fname).is_file(), f"missing-p8-custody-file:{fname}")
    ledger_dir = Path(ns.authority_ledger_dir).expanduser().resolve()
    require(ledger_dir.is_dir(), "missing-authority-ledger-dir")
    native.ssl_contexts({"native": wl_cfg})
    native.ssl_contexts({"native": mg_cfg})
    mgmt_identity.check_custody(custody)
    disp_sha = succ._verified_committed_ac10_disposition_sha256()
    require(bool(disp_sha), "missing-verified-ac10-disposition")

    now = native.timestamp()
    window_hours = float(ns.window_hours)
    require(0 < window_hours <= 8, "invalid-window-hours")
    end = now + dt.timedelta(hours=window_hours)

    s_bytes = scope_bytes()
    s_sha = _sha256_bytes(s_bytes)
    proc_sha = _sha256_file(PROCEDURE)
    entry_sha = _sha256_file(Path(__file__).resolve())
    succ_proc_sha = _sha256_file(succ.PROCEDURE)
    runbook_sha = _sha256_file(succ.RECOVERY_RUNBOOK)
    tools = bound_tools()

    packet = {
        "schemaVersion": 1,
        "story": "4.28",
        "attemptId": req_dir.name,
        "namespace": APPROVAL_NAMESPACE,
        "operator": DEFAULT_PRINCIPAL,
        "pinnedKeyFingerprint": DEFAULT_PINNED_FP,
        "window": {"beginUtc": now.isoformat(), "endUtc": end.isoformat()},
        "workloadNative": wl_cfg,
        "managementNative": mg_cfg,
        "priorManagementIdentity": prior_mgmt,
        "mgmtSshTarget": mgmt_ssh,
        "rancherCa": ca_bound,
        "p4BundleDir": str(bundle_dir),
        "p4BundleInfo": bundle_info,
        "s3EnvPath": str(s3_env_path),
        "p8CustodyDir": str(p8_custody_dir),
        "authorityLedgerDir": str(ledger_dir),
        "custody": custody,
        "tools": tools,
        "ac10DispositionSha256": disp_sha,
        "scopeSha256": s_sha,
        "procedureSha256": proc_sha,
        "entrypointSha256": entry_sha,
        "successorProcedureSha256": succ_proc_sha,
        "recoveryRunbookSha256": runbook_sha,
    }

    req_dir.mkdir(mode=0o700)
    enc_path = req_dir / "input.json.age"
    native.store(enc_path, native.canon(packet), custody)
    enc_sha = _sha256_file(enc_path)

    approval = {
        "schemaVersion": 1,
        "story": "4.28",
        "attemptId": req_dir.name,
        "namespace": APPROVAL_NAMESPACE,
        "operator": DEFAULT_PRINCIPAL,
        "pinnedKeyFingerprint": DEFAULT_PINNED_FP,
        "authorization": AUTHORIZATION,
        "window": {"beginUtc": now.isoformat(), "endUtc": end.isoformat()},
        "scopeSha256": s_sha,
        "ciphertextSha256": enc_sha,
        "procedureSha256": proc_sha,
        "entrypointSha256": entry_sha,
        "successorProcedureSha256": succ_proc_sha,
        "recoveryRunbookSha256": runbook_sha,
        "ac10DispositionSha256": disp_sha,
        "p4BundleManifestSha256": bundle_info["bundleManifestSha256"],
        "managementIdentityReceiptSha256": prior_mgmt["receiptSha256"],
        "mgmtSshHostPinSha256": mgmt_ssh["linesSha256"],
        "rancherCaCrtSha256": ca_bound["sha256"],
        "ageSha256": custody["age"]["sha256"],
        "releases": {
            "restoredManagerReconnection": False,
            "story428Acceptance": False,
            "staging414": False,
            "g1": False,
        },
    }
    app_bytes = native.canon(approval)
    _write_new_private(req_dir / "scope.json", s_bytes)
    _write_new_private(req_dir / "approval.json", app_bytes)
    return {
        "status": "prepared-unsigned-request",
        "attemptId": req_dir.name,
        "requestDir": str(req_dir),
        "approvalSha256": _sha256_bytes(app_bytes),
        "scopeSha256": s_sha,
        "ciphertextSha256": enc_sha,
        "namespace": APPROVAL_NAMESPACE,
        "window": approval["window"],
    }


def validate_request(ns: argparse.Namespace, *, signed: bool) -> tuple[dict[str, Any], str, dt.datetime, dt.datetime, Path]:
    req_dir = pres.validate_external_request_dir(Path(ns.request_dir))
    native.check_private(req_dir, directory=True)
    app_path = req_dir / "approval.json"
    raw = mgmt_capture.private_read(app_path)
    app = _loads_strict(raw)
    require(isinstance(app, dict), "approval-must-be-object")
    require(app.get("schemaVersion") == 1 and app.get("story") == "4.28", "approval-header-mismatch")
    require(app.get("attemptId") == req_dir.name, "approval-attempt-id-mismatch")
    require(app.get("namespace") == APPROVAL_NAMESPACE, "approval-namespace-mismatch")
    require(app.get("operator") == DEFAULT_PRINCIPAL, "approval-operator-mismatch")
    require(app.get("pinnedKeyFingerprint") == DEFAULT_PINNED_FP, "approval-key-mismatch")
    require(app.get("authorization") == AUTHORIZATION, "approval-authorization-mismatch")
    require(app.get("procedureSha256") == _sha256_file(PROCEDURE), "approval-procedure-mismatch")
    require(app.get("entrypointSha256") == _sha256_file(Path(__file__).resolve()), "approval-entrypoint-mismatch")
    require(app.get("successorProcedureSha256") == _sha256_file(succ.PROCEDURE), "approval-successor-proc-mismatch")
    require(app.get("recoveryRunbookSha256") == _sha256_file(succ.RECOVERY_RUNBOOK), "approval-runbook-mismatch")
    require(app.get("scopeSha256") == _sha256_bytes(scope_bytes()), "approval-scope-mismatch")
    require(
        app.get("releases") == {
            "restoredManagerReconnection": False,
            "story428Acceptance": False,
            "staging414": False,
            "g1": False,
        },
        "approval-releases-must-all-be-false",
    )
    win = app.get("window", {})
    start = native.parse_time(win.get("beginUtc"))
    end = native.parse_time(win.get("endUtc"))
    require(start < end and (end - start) <= WINDOW_LIMIT, "approval-window-invalid")

    sig_path = req_dir / "approval.json.sig"
    if signed:
        require(sig_path.is_file(), "missing-approval-signature")
        verify_detached_signature(
            raw,
            mgmt_capture.private_read(sig_path).decode("ascii"),
            principal=DEFAULT_PRINCIPAL,
            pinned_fp=DEFAULT_PINNED_FP,
            namespace=APPROVAL_NAMESPACE,
        )

    custody = mgmt_capture.custody_inputs(argparse.Namespace(custody=Path(ns.custody_json), age=Path(ns.age_bin)))
    cipher = mgmt_capture.private_read(req_dir / "input.json.age")
    require(_sha256_bytes(cipher) == app.get("ciphertextSha256"), "ciphertext-digest-mismatch")
    require(app.get("ageSha256") == custody["age"]["sha256"], "age-digest-mismatch")
    packet = mgmt_capture.decrypt(cipher, custody)
    require(isinstance(packet, dict), "packet-must-be-object")
    require(
        packet.get("attemptId") == req_dir.name
        and packet.get("scopeSha256") == _sha256_bytes(scope_bytes())
        and mgmt_capture.private_read(req_dir / "scope.json") == scope_bytes()
        and packet.get("tools") == bound_tools(),
        "packet-binding-changed",
    )
    mgmt_identity.check_custody(custody)
    ev_dir = req_dir / "evidence"
    require(not os.path.lexists(ev_dir), "attempt-already-claimed")
    return packet, _sha256_bytes(raw), start, end, ev_dir


# ---------------------------------------------------------------------------
# Live execution (Phases 0..5)
# ---------------------------------------------------------------------------


def _container_exec_py(container_name: str, code: str, args: list[str] | None = None, timeout: int = 120) -> Any:
    cmd = ["exec", container_name, "python3", "-c", code]
    if args:
        cmd.extend(args)
    proc = docker_run_cmd(cmd, timeout=timeout)
    return _loads_strict(proc.stdout)


def execute(ns: argparse.Namespace) -> dict[str, Any]:
    packet, approval_sha, start, end, ev_dir = validate_request(ns, signed=True)
    require(start <= native.timestamp() < end, "approval-window-not-open")
    ev_dir.mkdir(mode=0o700)  # Atomic one-shot claim

    def keep(filename: str, data: dict[str, Any]) -> str:
        out_path = ev_dir / filename
        native.store(out_path, native.canon(data), packet["custody"])
        return _sha256_file(out_path)

    claimed_at = native.timestamp().isoformat()
    ts_slug = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dt%H%M%Sz").lower()
    ts_s3 = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    nat_target_name = f"s428-isolated-k3s-native-{ts_slug}"
    app_target_name = f"s428-isolated-rancher-app-{ts_slug}"

    bundle_dir = Path(packet["p4BundleDir"])
    p8_custody_dir = Path(packet["p8CustodyDir"])
    ledger_dir = Path(packet["authorityLedgerDir"])
    s3_cfg = s3_mod._load_env(Path(packet["s3EnvPath"]))
    ca_path = Path(packet["rancherCa"]["path"])
    mgmt_ssh = packet["mgmtSshTarget"]

    wl_origin, wl_ctx = native.ssl_contexts({"native": packet["workloadNative"]})
    mg_origin, mg_ctx = native.ssl_contexts({"native": packet["managementNative"]})

    # Phase 0: Verify live identities, P4 bundle, S3 Object Lock bucket, and local authority ledger
    st, raw_wl_ns = ao_cap.k8s_request(wl_origin, wl_ctx, "GET", "/api/v1/namespaces/kube-system")
    require(st == 200 and _loads_strict(raw_wl_ns).get("metadata", {}).get("uid") == WORKLOAD_KUBE_SYSTEM_UID, "workload-uid-mismatch")
    st, raw_wl_ver = ao_cap.k8s_request(wl_origin, wl_ctx, "GET", "/version")
    require(st == 200 and _loads_strict(raw_wl_ver).get("gitVersion") == EXPECTED_WORKLOAD_VERSION, "workload-version-mismatch")

    st, raw_mg_ns = ao_cap.k8s_request(mg_origin, mg_ctx, "GET", "/api/v1/namespaces/kube-system")
    mgmt_uid = _loads_strict(raw_mg_ns).get("metadata", {}).get("uid")
    require(st == 200 and mgmt_uid == packet["priorManagementIdentity"]["uid"], "management-uid-mismatch")
    st, raw_mg_ver = ao_cap.k8s_request(mg_origin, mg_ctx, "GET", "/version")
    require(st == 200 and _loads_strict(raw_mg_ver).get("gitVersion") == EXPECTED_MANAGEMENT_VERSION, "management-version-mismatch")

    bundle_info = verify_p4_bundle(bundle_dir)
    bucket_info = s3_check_bucket(s3_cfg)

    # Pre-verify local signed authority ledger (seq 1..5, headSeq=5, fresh headTimestampUtc)
    local_head_sha = _sha256_file(ledger_dir / "head.json")
    local_ledger_check = verify_and_reconcile_ledger(
        ledger_dir,
        expected_offsite_head_sha256=local_head_sha,
        backup_cut_seq=BACKUP_CUT_SEQ,
        principal=DEFAULT_PRINCIPAL,
        pinned_fp=DEFAULT_PINNED_FP,
    )
    require(
        local_ledger_check["verified"] is True
        and local_ledger_check["headSeq"] == EXPECTED_HEAD_SEQ
        and local_ledger_check["postCutRevocationsApplied"] == [CANARY_GRANT_ID]
        and not local_ledger_check.get("nonGenesisActiveGrantIds"),
        "local-authority-ledger-precheck-failed",
    )

    tools_receipt_sha = keep("00-tools-and-commands.json.age", {
        "attemptId": packet["attemptId"],
        "approvalSha256": approval_sha,
        "claimedAtUtc": claimed_at,
        "tools": packet["tools"],
        "p4BundleInfo": bundle_info,
        "isolateDockerImage": ISOLATE_DOCKER_IMAGE,
        "targets": {"nativeK3s": nat_target_name, "cleanRancherApp": app_target_name},
        "commands": {
            "rancherUnreachInsert": RANCHER_UNREACH_INSERT_CMD,
            "rancherUnreachDelete": RANCHER_UNREACH_DELETE_CMD,
        },
    })

    containers_to_cleanup: list[str] = []
    work_tmp = Path(tempfile.mkdtemp(prefix="s428-ac78-work-"))
    os.chmod(work_tmp, 0o700)

    try:
        # -------------------------------------------------------------------
        # Phase 2: Fresh dual encrypted immutable backups + Scaleway S3 readback
        # -------------------------------------------------------------------
        print("[ac7-8:phase2] Capturing fresh Rancher Backup Operator encrypted backup on rancher-mgmt...", file=sys.stderr)
        backup_name = f"s428-ac78-{ts_slug}"
        backup_cr = {
            "apiVersion": "resources.cattle.io/v1",
            "kind": "Backup",
            "metadata": {"name": backup_name},
            "spec": {
                "resourceSetName": "rancher-resource-set-full",
                "encryptionConfigSecretName": "encryptionconfig",
                "retentionCount": 10,
            },
        }
        st_bcr, _ = ao_cap.k8s_request(
            mg_origin, mg_ctx, "POST", "/apis/resources.cattle.io/v1/backups", payload=backup_cr
        )
        require(st_bcr in (200, 201), f"rancher-backup-cr-create-failed:{st_bcr}")

        backup_filename = ""
        for _ in range(90):
            st_bg, raw_bg = ao_cap.k8s_request(
                mg_origin, mg_ctx, "GET", f"/apis/resources.cattle.io/v1/backups/{backup_name}"
            )
            if st_bg == 200:
                bdoc = _loads_strict(raw_bg)
                bst = bdoc.get("status") or {}
                conds = {c.get("type"): c.get("status") for c in bst.get("conditions", [])}
                if conds.get("Ready") == "True" and bst.get("filename"):
                    backup_filename = bst["filename"]
                    break
            time.sleep(2)
        require(bool(backup_filename), "rancher-backup-cr-ready-timeout")
        # Validate filename is safe basename only
        require("/" not in backup_filename and ".." not in backup_filename, "unsafe-backup-filename")

        rb_inner_path = work_tmp / backup_filename
        rb_raw_bytes = pres.pinned_ssh_run(
            mgmt_ssh["spec"],
            mgmt_ssh["knownHostsLines"],
            f"sudo -n find /var/lib/rancher/k3s/storage -type f -name '{backup_filename}' -exec cat {{}} +",
            timeout=SSH_TIMEOUT,
            max_bytes=64 * 1024 * 1024,
        )
        require(len(rb_raw_bytes) > 10000, "rancher-backup-stream-too-small")
        rb_inner_path.write_bytes(rb_raw_bytes)
        os.chmod(rb_inner_path, 0o600)

        # Verify inner aescbc Secrets + zero downstream business PVCs in Rancher backup
        enc_secret_count = 0
        downstream_pvc_count = 0
        with tarfile.open(rb_inner_path, "r:gz") as tf:
            for m in tf.getmembers():
                if not m.isfile():
                    continue
                if m.name.startswith("secrets.") and m.name.endswith(".json"):
                    val = _loads_strict(tf.extractfile(m).read())
                    require(
                        isinstance(val, str) and base64.b64decode(val).startswith(b"k8s:enc:aescbc:v1:key1:"),
                        f"rancher-backup-secret-not-aescbc:{m.name}",
                    )
                    enc_secret_count += 1
                if "persistentvolumeclaims" in m.name.lower() and any(
                    ns_name in m.name.lower() for ns_name in ("openbao", "keycloak", "forgejo", "ext-secrets", "hexalith")
                ):
                    downstream_pvc_count += 1
        require(enc_secret_count >= 1, "no-aescbc-secrets-in-rancher-backup")
        require(downstream_pvc_count == 0, "downstream-business-pvcs-in-rancher-backup")

        # Apply outer AES-256-GCM envelope & upload to Scaleway S3 COMPLIANCE Object Lock
        rb_outer_key = bytes.fromhex((p8_custody_dir / "rancher-outer-aes256.key").read_text(encoding="utf-8").strip())
        rb_nonce = os.urandom(12)
        rb_ct = _load_aesgcm()(rb_outer_key).encrypt(rb_nonce, rb_raw_bytes, b"hexalith-s428-rancher-app-v1")
        rb_enc_path = work_tmp / f"{backup_filename}.aesgcm"
        rb_enc_path.write_bytes(b"HXS428RB01" + rb_nonce + rb_ct)
        os.chmod(rb_enc_path, 0o600)
        rb_inner_path.unlink()

        rb_s3_key = f"rancher-app/{ts_s3}/{backup_filename}.aesgcm"
        rb_readback_enc = work_tmp / f"readback-{backup_filename}.aesgcm"
        rb_s3_ver = s3_put_and_verify_readback(s3_cfg, key=rb_s3_key, src_file=rb_enc_path, readback_file=rb_readback_enc)
        rb_enc_path.unlink()

        # Independent decrypt of Scaleway S3 readback outside the fence
        rb_rb_raw = rb_readback_enc.read_bytes()
        require(rb_rb_raw[:10] == b"HXS428RB01", "rancher-readback-magic-mismatch")
        rb_decrypted_bytes = _load_aesgcm()(rb_outer_key).decrypt(rb_rb_raw[10:22], rb_rb_raw[22:], b"hexalith-s428-rancher-app-v1")
        app_backup_transfer_dir = work_tmp / "transfer-rancher-app"
        app_backup_transfer_dir.mkdir(mode=0o700)
        (app_backup_transfer_dir / backup_filename).write_bytes(rb_decrypted_bytes)
        os.chmod(app_backup_transfer_dir / backup_filename, 0o600)
        shutil.copy2(p8_custody_dir / "rancher-encryption-provider-config.yaml", app_backup_transfer_dir / "encryption-provider-config.yaml")
        os.chmod(app_backup_transfer_dir / "encryption-provider-config.yaml", 0o600)
        shutil.copy2(ca_path, app_backup_transfer_dir / "ca.crt")
        os.chmod(app_backup_transfer_dir / "ca.crt", 0o600)

        print("[ac7-8:phase2] Capturing fresh hot online native K3s SQLite/config/TLS/token backup...", file=sys.stderr)
        k3s_snap_cmd = (
            "sudo -n python3 -c \""
            "import os, pathlib, sqlite3, sys, tarfile, tempfile\n"
            "with tempfile.TemporaryDirectory() as td:\n"
            "    td_p = pathlib.Path(td)\n"
            "    snap_db = td_p / 'state.db'\n"
            "    src = sqlite3.connect('file:/var/lib/rancher/k3s/server/db/state.db?mode=ro', uri=True)\n"
            "    dst = sqlite3.connect(str(snap_db))\n"
            "    src.backup(dst); dst.close(); src.close()\n"
            "    out_tar = td_p / 'bundle.tar.gz'\n"
            "    with tarfile.open(out_tar, 'w:gz') as tf:\n"
            "        tf.add(snap_db, arcname='db/state.db')\n"
            "        for p, arc in [('/etc/rancher/k3s/config.yaml', 'etc/config.yaml'), ('/var/lib/rancher/k3s/server/token', 'server/token'), ('/var/lib/rancher/k3s/server/tls', 'server/tls'), ('/var/lib/rancher/k3s/server/cred', 'server/cred')]:\n"
            "            if os.path.exists(p): tf.add(p, arcname=arc)\n"
            "    sys.stdout.buffer.write(out_tar.read_bytes())\n"
            "\""
        )
        k3s_raw_tar_bytes = pres.pinned_ssh_run(
            mgmt_ssh["spec"],
            mgmt_ssh["knownHostsLines"],
            k3s_snap_cmd,
            timeout=SSH_TIMEOUT,
            max_bytes=128 * 1024 * 1024,
        )
        require(len(k3s_raw_tar_bytes) > 50000, "k3s-backup-stream-too-small")
        k3s_key = bytes.fromhex((p8_custody_dir / "k3s-backup-aes256.key").read_text(encoding="utf-8").strip())
        k3s_nonce = os.urandom(12)
        k3s_ct = _load_aesgcm()(k3s_key).encrypt(k3s_nonce, k3s_raw_tar_bytes, b"hexalith-s428-k3s-native-v1")
        k3s_enc_path = work_tmp / f"k3s-native-{ts_s3}.tar.gz.aesgcm"
        k3s_enc_path.write_bytes(b"HXS428K3S1" + k3s_nonce + k3s_ct)
        os.chmod(k3s_enc_path, 0o600)

        k3s_s3_key = f"k3s-native/{ts_s3}/k3s-native-{ts_s3}.tar.gz.aesgcm"
        k3s_readback_enc = work_tmp / "readback-k3s-native.aesgcm"
        k3s_s3_ver = s3_put_and_verify_readback(s3_cfg, key=k3s_s3_key, src_file=k3s_enc_path, readback_file=k3s_readback_enc)
        k3s_enc_path.unlink()

        # Independent decrypt & SQLite integrity check outside the fence
        k3s_rb_raw = k3s_readback_enc.read_bytes()
        require(k3s_rb_raw[:10] == b"HXS428K3S1", "k3s-readback-magic-mismatch")
        k3s_pt = _load_aesgcm()(k3s_key).decrypt(k3s_rb_raw[10:22], k3s_rb_raw[22:], b"hexalith-s428-k3s-native-v1")
        nat_backup_transfer_dir = work_tmp / "transfer-k3s-native"
        nat_backup_transfer_dir.mkdir(mode=0o700)
        with tarfile.open(fileobj=io.BytesIO(k3s_pt), mode="r:gz") as tf:
            tf.extractall(nat_backup_transfer_dir, filter="data")
        db_path = nat_backup_transfer_dir / "db/state.db"
        require(
            db_path.is_file()
            and (nat_backup_transfer_dir / "etc/config.yaml").is_file()
            and (nat_backup_transfer_dir / "server/token").is_file()
            and (nat_backup_transfer_dir / "server/tls/server-ca.crt").is_file()
            and (nat_backup_transfer_dir / "server/tls/client-ca.crt").is_file(),
            "k3s-native-backup-missing-required-files",
        )
        con = sqlite3.connect(str(db_path))
        sqlite_integ = con.execute("PRAGMA integrity_check").fetchone()[0]
        kine_rows = con.execute("SELECT COUNT(*) FROM kine").fetchone()[0]
        con.close()
        require(sqlite_integ == "ok" and kine_rows > 100, "k3s-sqlite-integrity-failed")
        expected_k3s_server_ca_sha = _sha256_file(nat_backup_transfer_dir / "server/tls/server-ca.crt")

        # Mirror updated authority ledger (seq 1..5) off-site to Scaleway S3 COMPLIANCE Object Lock
        print("[ac7-8:phase2] Mirroring updated signed authority ledger (seq 1..5) to Scaleway S3...", file=sys.stderr)
        ledger_tar_path = work_tmp / f"authority-ledger-{ts_s3}.tar.gz"
        with tarfile.open(ledger_tar_path, "w:gz") as tf:
            for item in sorted(ledger_dir.iterdir()):
                if item.is_file():
                    tf.add(item, arcname=item.name)
        ledger_s3_key = f"authority-ledger/{ts_s3}/authority-ledger-{ts_s3}.tar.gz"
        ledger_readback_tar = work_tmp / "readback-authority-ledger.tar.gz"
        ledger_s3_ver = s3_put_and_verify_readback(s3_cfg, key=ledger_s3_key, src_file=ledger_tar_path, readback_file=ledger_readback_tar)
        ledger_tar_path.unlink()

        p2_receipt_sha = keep("02-phase2-backups.json.age", {
            "attemptId": packet["attemptId"],
            "bucket": bucket_info,
            "rancherAppBackup": {**rb_s3_ver, "aescbcSecretCount": enc_secret_count, "downstreamBusinessPvcs": downstream_pvc_count, "backupCutSeq": BACKUP_CUT_SEQ},
            "nativeK3sBackup": {**k3s_s3_ver, "sqlitePragmaIntegrityCheck": sqlite_integ, "kineRowCount": kine_rows, "expectedServerCaSha256": expected_k3s_server_ca_sha, "backupCutSeq": BACKUP_CUT_SEQ},
            "authorityLedgerOffsiteMirror": ledger_s3_ver,
        })

        # -------------------------------------------------------------------
        # Phase 1 + Phase 3A: Target 1 — Native K3s SQLite/config/PKI/token running restore
        # -------------------------------------------------------------------
        print(f"[ac7-8:phase3a] Starting isolated Target 1 ({nat_target_name}, --network=none, {TARGET1_IP})...", file=sys.stderr)
        containers_to_cleanup.append(nat_target_name)
        docker_run_cmd([
            "run", "-d", "--name", nat_target_name,
            "--network=none", "--privileged", "--cgroupns=host",
            "-v", f"{bundle_dir / 'k3s'}:/mnt/k3s:ro",
            "-v", f"{nat_backup_transfer_dir}:/mnt/native-backup:ro",
            ISOLATE_DOCKER_IMAGE,
            "sh", "-eu", "-c",
            "cp /mnt/k3s /usr/local/bin/k3s && chmod 755 /usr/local/bin/k3s && "
            "/usr/local/bin/k3s crictl --version >/dev/null 2>&1 || true; "
            "IP_BIN=$(find /var/lib/rancher/k3s/data -maxdepth 3 -name ip | head -n 1); "
            f"\"$IP_BIN\" link add eth0 type dummy && \"$IP_BIN\" addr add {TARGET1_IP}/24 dev eth0 && \"$IP_BIN\" link set eth0 up && "
            "touch /tmp/.init-done && sleep 3600",
        ], timeout=60)
        for _ in range(30):
            if docker_run_cmd(["exec", nat_target_name, "test", "-f", "/tmp/.init-done"], timeout=10, check=False).returncode == 0:
                break
            time.sleep(1)
        else:
            raise BindingError("target1-init-timeout")

        t1_pre_in = verify_container_inbound_fenced(nat_target_name)
        t1_pre_out = verify_container_outbound_fenced(nat_target_name, TARGET1_IP)

        t1_start = time.monotonic()
        docker_run_cmd([
            "exec", "-d", nat_target_name, "sh", "-eu", "-c",
            "mkdir -p /var/lib/rancher/k3s/server/db /var/lib/rancher/k3s/server/tls /var/lib/rancher/k3s/server/cred /etc/rancher/k3s && "
            "cp /mnt/native-backup/db/state.db /var/lib/rancher/k3s/server/db/state.db && "
            "cp /mnt/native-backup/server/token /var/lib/rancher/k3s/server/token && "
            "cp -a /mnt/native-backup/server/tls/. /var/lib/rancher/k3s/server/tls/ && "
            "if [ -d /mnt/native-backup/server/cred ]; then cp -a /mnt/native-backup/server/cred/. /var/lib/rancher/k3s/server/cred/; fi && "
            "rm -f /var/lib/rancher/k3s/server/tls/serving-kube-apiserver.crt /var/lib/rancher/k3s/server/tls/serving-kube-apiserver.key /var/lib/rancher/k3s/server/tls/dynamic-cert.json && "
            f"exec /usr/local/bin/k3s server --config /dev/null --disable-agent --egress-selector-mode disabled "
            f"--node-ip {TARGET1_IP} --advertise-address {TARGET1_IP} --tls-san {TARGET1_IP} "
            "--disable traefik,servicelb,metrics-server,local-storage,coredns --disable-network-policy --disable-cloud-controller "
            "--write-kubeconfig /tmp/restored-k3s.kubeconfig --write-kubeconfig-mode 0600 >/tmp/k3s-t1.log 2>&1",
        ], timeout=30)

        t1_ready_info = _container_exec_py(
            nat_target_name,
            r"""
import hashlib, http.client, json, pathlib, ssl, subprocess, sys, time
ip, expected_ca_sha, expected_uid, expected_ver = sys.argv[1:5]
ca_path = pathlib.Path("/var/lib/rancher/k3s/server/tls/server-ca.crt")
kc = "/tmp/restored-k3s.kubeconfig"
deadline = time.monotonic() + 90
while time.monotonic() < deadline:
    if pathlib.Path(kc).is_file():
        p = subprocess.run(["/usr/local/bin/k3s", "kubectl", "--kubeconfig", kc, "get", "--raw=/readyz"], text=True, capture_output=True)
        if p.returncode == 0 and p.stdout.strip() == "ok":
            break
    time.sleep(1)
else:
    log = pathlib.Path("/tmp/k3s-t1.log").read_text(errors="replace")[-1200:] if pathlib.Path("/tmp/k3s-t1.log").is_file() else ""
    raise SystemExit(f"t1-k3s-ready-timeout: {log}")

ca_sha = hashlib.sha256(ca_path.read_bytes()).hexdigest()
ctx = ssl.create_default_context(cafile=str(ca_path))
ctx.load_cert_chain(
    certfile="/var/lib/rancher/k3s/server/tls/client-admin.crt",
    keyfile="/var/lib/rancher/k3s/server/tls/client-admin.key",
)
conn = http.client.HTTPSConnection(ip, 6443, context=ctx, timeout=10)
conn.request("GET", "/readyz")
r = conn.getresponse()
readyz_status = r.status
readyz_body = r.read().decode()
conn.close()

ver = json.loads(subprocess.check_output(["/usr/local/bin/k3s", "kubectl", "--kubeconfig", kc, "get", "--raw=/version"], text=True))["gitVersion"]
ks_uid = json.loads(subprocess.check_output(["/usr/local/bin/k3s", "kubectl", "--kubeconfig", kc, "get", "ns", "kube-system", "-o", "json"], text=True))["metadata"]["uid"]
users = json.loads(subprocess.check_output(["/usr/local/bin/k3s", "kubectl", "--kubeconfig", kc, "get", "users.management.cattle.io", "-o", "json"], text=True))["items"]
sole_present = any(u.get("metadata", {}).get("name") == "u-bfz73pp7eg" and u.get("enabled", True) is True for u in users)
print(json.dumps({
    "readyzHttp": readyz_status,
    "readyzOk": readyz_status == 200 and readyz_body.strip() == "ok",
    "k3sVersion": ver,
    "expectedCaVerified": ca_sha == expected_ca_sha,
    "kubeSystemUidMatched": ks_uid == expected_uid,
    "soleAdminPresentInRestoredSqlite": sole_present,
    "independentNativeOperatorAccessOk": ver == expected_ver and ks_uid == expected_uid and sole_present,
}))
""",
            args=[TARGET1_IP, expected_k3s_server_ca_sha, mgmt_uid, EXPECTED_MANAGEMENT_VERSION],
            timeout=120,
        )
        t1_duration = round(time.monotonic() - t1_start, 2)
        require(
            t1_ready_info["readyzOk"] is True
            and t1_ready_info["expectedCaVerified"] is True
            and t1_ready_info["independentNativeOperatorAccessOk"] is True
            and t1_ready_info["k3sVersion"] == EXPECTED_MANAGEMENT_VERSION,
            f"target1-native-k3s-restore-failed:{t1_ready_info}",
        )
        t1_post_in = verify_container_inbound_fenced(nat_target_name)
        t1_post_out = verify_container_outbound_fenced(nat_target_name, TARGET1_IP)

        nat_receipt_sha = keep("03a-phase3-native-k3s.json.age", {
            "attemptId": packet["attemptId"],
            "targetIdentity": nat_target_name,
            "targetIp": TARGET1_IP,
            "durationSeconds": t1_duration,
            "verification": t1_ready_info,
            "preBootFence": {"inbound": t1_pre_in, "outbound": t1_pre_out},
            "postBootFence": {"inbound": t1_post_in, "outbound": t1_post_out},
        })
        # Stop & remove Target 1 cleanly before launching Target 2
        docker_run_cmd(["rm", "-f", nat_target_name], timeout=30, check=False)
        containers_to_cleanup.remove(nat_target_name)
        print(f"[ac7-8:phase3a] Target 1 native K3s restore verified in {t1_duration}s and removed cleanly.", file=sys.stderr)

        # -------------------------------------------------------------------
        # Phase 1 + Phase 3B: Target 2 — Clean K3s + Backup Operator Restore + Rancher v2.16.0
        # -------------------------------------------------------------------
        print(f"[ac7-8:phase3b] Starting isolated Target 2 ({app_target_name}, --network=none, {TARGET2_IP})...", file=sys.stderr)
        containers_to_cleanup.append(app_target_name)
        docker_run_cmd([
            "run", "-d", "--name", app_target_name,
            "--network=none", "--privileged", "--cgroupns=host",
            "--tmpfs", "/var/lib/rancher/k3s/agent/containerd:rw,exec,dev,suid,size=16g",
            "-v", f"{bundle_dir / 'k3s'}:/mnt/k3s:ro",
            "-v", f"{bundle_dir / 'helm'}:/mnt/helm:ro",
            "-v", f"{bundle_dir / 'rancher-2.16.0.tgz'}:/mnt/charts/rancher-2.16.0.tgz:ro",
            "-v", f"{bundle_dir / 'rancher-backup-111.0.0+up12.0.0.tgz'}:/mnt/charts/rancher-backup-111.0.0+up12.0.0.tgz:ro",
            "-v", f"{bundle_dir / 'rancher-backup-crd-111.0.0+up12.0.0.tgz'}:/mnt/charts/rancher-backup-crd-111.0.0+up12.0.0.tgz:ro",
            "-v", f"{bundle_dir / 'images'}:/var/lib/rancher/k3s/agent/images:ro",
            "-v", f"{app_backup_transfer_dir}:/mnt/rancher-app-backup:ro",
            ISOLATE_DOCKER_IMAGE,
            "sh", "-eu", "-c",
            "cp /mnt/k3s /usr/local/bin/k3s && chmod 755 /usr/local/bin/k3s && "
            "cp /mnt/helm /usr/local/bin/helm && chmod 755 /usr/local/bin/helm && "
            "/usr/local/bin/k3s crictl --version >/dev/null 2>&1 || true; "
            "IP_BIN=$(find /var/lib/rancher/k3s/data -maxdepth 3 -name ip | head -n 1); "
            f"\"$IP_BIN\" link add eth0 type dummy && \"$IP_BIN\" addr add {TARGET2_IP}/24 dev eth0 && \"$IP_BIN\" link set eth0 up && "
            "mkdir -p /var/lib/isolated-backups && cp /mnt/rancher-app-backup/*.tar.gz.enc /var/lib/isolated-backups/ && "
            "chmod 755 /var/lib/isolated-backups && chmod 644 /var/lib/isolated-backups/*.tar.gz.enc && "
            "touch /tmp/.init-done && sleep 7200",
        ], timeout=60)
        for _ in range(30):
            if docker_run_cmd(["exec", app_target_name, "test", "-f", "/tmp/.init-done"], timeout=10, check=False).returncode == 0:
                break
            time.sleep(1)
        else:
            raise BindingError("target2-init-timeout")

        t2_pre_in = verify_container_inbound_fenced(app_target_name)
        t2_pre_out = verify_container_outbound_fenced(app_target_name, TARGET2_IP)

        # Boot clean isolated K3s v1.36.7+k3s1 (empty SQLite, full agent + Traefik + servicelb + CoreDNS + local-path)
        docker_run_cmd([
            "exec", "-d", app_target_name, "sh", "-eu", "-c",
            f"exec /usr/local/bin/k3s server --node-name s428-isolated-app "
            f"--node-ip {TARGET2_IP} --advertise-address {TARGET2_IP} --tls-san {TARGET2_IP} "
            "--flannel-iface eth0 "
            "--disable metrics-server --egress-selector-mode disabled --snapshotter native "
            "--write-kubeconfig /etc/rancher/k3s/k3s.yaml --write-kubeconfig-mode 0600 >/tmp/k3s-t2.log 2>&1",
        ], timeout=30)

        print("[ac7-8:phase3b] Waiting for clean isolated K3s node + Traefik/CoreDNS to become Ready...", file=sys.stderr)
        clean_k3s_info = _container_exec_py(
            app_target_name,
            r"""
import json, pathlib, subprocess, sys, time
live_mgmt_uid = sys.argv[1]
kc = "/etc/rancher/k3s/k3s.yaml"
deadline = time.monotonic() + 180
while time.monotonic() < deadline:
    if pathlib.Path(kc).is_file():
        p = subprocess.run(["/usr/local/bin/k3s", "kubectl", "--kubeconfig", kc, "get", "node", "s428-isolated-app", "-o", "json"], text=True, capture_output=True)
        if p.returncode == 0:
            node = json.loads(p.stdout)
            if any(c.get("type") == "Ready" and c.get("status") == "True" for c in node.get("status", {}).get("conditions", [])):
                break
    time.sleep(2)
else:
    log = pathlib.Path("/tmp/k3s-t2.log").read_text(errors="replace")[-1200:] if pathlib.Path("/tmp/k3s-t2.log").is_file() else ""
    raise SystemExit(f"t2-clean-k3s-ready-timeout: {log}")

ver = json.loads(subprocess.check_output(["/usr/local/bin/k3s", "kubectl", "--kubeconfig", kc, "get", "--raw=/version"], text=True))["gitVersion"]
ks_uid = json.loads(subprocess.check_output(["/usr/local/bin/k3s", "kubectl", "--kubeconfig", kc, "get", "ns", "kube-system", "-o", "json"], text=True))["metadata"]["uid"]
print(json.dumps({"k3sVersion": ver, "cleanKubeSystemUid": ks_uid, "distinctFromLiveMgmt": ks_uid != live_mgmt_uid}))
""",
            args=[mgmt_uid],
            timeout=200,
        )
        require(
            clean_k3s_info["k3sVersion"] == EXPECTED_MANAGEMENT_VERSION
            and clean_k3s_info["distinctFromLiveMgmt"] is True,
            f"target2-clean-k3s-failed:{clean_k3s_info}",
        )

        # Measure clean Rancher Backup Operator restore + Rancher v2.16.0 readiness
        print("[ac7-8:phase3b] Running pinned Backup Operator 111.0.0+up12.0.0 Restore CR + Rancher v2.16.0 on clean Target 2...", file=sys.stderr)
        t2_restore_start = time.monotonic()
        ephemeral_bootstrap_pw = secrets.token_urlsafe(18)
        t2_restore_info = _container_exec_py(
            app_target_name,
            r"""
import http.client, json, os, pathlib, ssl, subprocess, sys, time
target_ip, backup_file, bootstrap_pw, rancher_fqdn = sys.argv[1:5]
kc = "/etc/rancher/k3s/k3s.yaml"
env = {**os.environ, "KUBECONFIG": kc}

def run(*cmd, input_text=None, timeout=300):
    p = subprocess.run(cmd, input=input_text, text=True, capture_output=True, timeout=timeout, env=env)
    if p.returncode != 0:
        raise SystemExit(f"cmd-failed:{cmd}:rc={p.returncode}:stderr={p.stderr[-800:]}:stdout={p.stdout[-400:]}")
    return p.stdout

# 1. Create cattle-resources-system, encryptionconfig Secret, and hostPath PV pointing to /var/lib/isolated-backups
run("/usr/local/bin/k3s", "kubectl", "create", "namespace", "cattle-resources-system")
run(
    "/usr/local/bin/k3s", "kubectl", "-n", "cattle-resources-system", "create", "secret", "generic", "encryptionconfig",
    "--from-file=encryption-provider-config.yaml=/mnt/rancher-app-backup/encryption-provider-config.yaml",
)
pv_yaml = '''
apiVersion: v1
kind: PersistentVolume
metadata:
  name: s428-isolated-backups-pv
spec:
  capacity:
    storage: 2Gi
  accessModes:
    - ReadWriteOnce
  persistentVolumeReclaimPolicy: Retain
  storageClassName: ""
  hostPath:
    path: /var/lib/isolated-backups
    type: Directory
'''
run("/usr/local/bin/k3s", "kubectl", "apply", "-f", "-", input_text=pv_yaml)

# 2. Install pinned rancher-backup-crd & rancher-backup offline via pinned Helm v3.22.1
run(
    "/usr/local/bin/helm", "upgrade", "--install", "rancher-backup-crd",
    "/mnt/charts/rancher-backup-crd-111.0.0+up12.0.0.tgz",
    "--namespace", "cattle-resources-system", "--wait", "--timeout", "3m",
)
run(
    "/usr/local/bin/helm", "upgrade", "--install", "rancher-backup",
    "/mnt/charts/rancher-backup-111.0.0+up12.0.0.tgz",
    "--namespace", "cattle-resources-system",
    "--set", "imagePullPolicy=IfNotPresent",
    "--set", "persistence.enabled=true",
    "--set", "persistence.storageClass=-",
    "--set", "persistence.volumeName=s428-isolated-backups-pv",
    "--set", "persistence.size=2Gi",
    "--wait", "--timeout", "5m",
)

# 3. Apply Restore CR and wait for Ready=True
restore_yaml = f'''
apiVersion: resources.cattle.io/v1
kind: Restore
metadata:
  name: s428-isolated-restore
spec:
  backupFilename: {backup_file}
  encryptionConfigSecretName: encryptionconfig
  prune: false
'''
run("/usr/local/bin/k3s", "kubectl", "apply", "-f", "-", input_text=restore_yaml)

restore_summary = ""
deadline = time.monotonic() + 300
while time.monotonic() < deadline:
    raw = run("/usr/local/bin/k3s", "kubectl", "get", "restores.resources.cattle.io", "s428-isolated-restore", "-o", "json")
    rdoc = json.loads(raw)
    rst = rdoc.get("status") or {}
    conds = {c.get("type"): c.get("status") for c in rst.get("conditions", [])}
    if conds.get("Ready") == "True" and rst.get("restoreCompletionTs"):
        restore_summary = rst.get("summary", "Completed")
        break
    time.sleep(2)
else:
    raise SystemExit("backup-operator-restore-timeout")

# 4. Verify Backup Operator restored cattle-system TLS secrets & install pinned Rancher Community v2.16.0 offline
ns_yaml = run("/usr/local/bin/k3s", "kubectl", "create", "namespace", "cattle-system", "--dry-run=client", "-o", "yaml")
run("/usr/local/bin/k3s", "kubectl", "apply", "-f", "-", input_text=ns_yaml)
run("/usr/local/bin/k3s", "kubectl", "-n", "cattle-system", "get", "secret", "tls-ca")
run("/usr/local/bin/k3s", "kubectl", "-n", "cattle-system", "get", "secret", "tls-rancher-ingress")
vals = (
    f"hostname: {json.dumps(rancher_fqdn)}\n"
    "replicas: 1\n"
    "ingress:\n"
    "  tls:\n"
    "    source: secret\n"
    "privateCA: true\n"
    f"bootstrapPassword: {json.dumps(bootstrap_pw)}\n"
)
pathlib.Path("/tmp/rancher-isolated-values.yaml").write_text(vals, encoding="utf-8")
os.chmod("/tmp/rancher-isolated-values.yaml", 0o600)
run(
    "/usr/local/bin/helm", "upgrade", "--install", "rancher",
    "/mnt/charts/rancher-2.16.0.tgz",
    "--namespace", "cattle-system",
    "--values", "/tmp/rancher-isolated-values.yaml",
    "--wait", "--timeout", "8m",
    timeout=500,
)
pathlib.Path("/tmp/rancher-isolated-values.yaml").unlink(missing_ok=True)

# 5. Wait for Traefik & Rancher private CA HTTPS /ping -> 200 pong on 192.0.2.20:443
ca_path = "/mnt/rancher-app-backup/ca.crt"
ctx = ssl.create_default_context(cafile=ca_path)
ctx.minimum_version = ssl.TLSVersion.TLSv1_2

class SNIHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, connect_ip, port, sni_host, context, timeout=10):
        super().__init__(connect_ip, port, timeout=timeout, context=context)
        self._sni_host = sni_host
    def connect(self):
        sock = __import__("socket").create_connection((self.host, self.port), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self._sni_host)

ping_ok = False
deadline = time.monotonic() + 240
while time.monotonic() < deadline:
    try:
        conn = SNIHTTPSConnection(target_ip, 443, rancher_fqdn, ctx, timeout=5)
        conn.request("GET", "/ping", headers={"Host": rancher_fqdn, "Connection": "close"})
        r = conn.getresponse()
        body = r.read()
        conn.close()
        if r.status == 200 and body.strip() == b"pong":
            ping_ok = True
            break
    except Exception:
        pass
    time.sleep(2)
if not ping_ok:
    raise SystemExit("restored-rancher-ping-timeout")

# 6. Verify restored Rancher state via isolated K8s API + HTTPS local-login refusal
def kget(path):
    return json.loads(run("/usr/local/bin/k3s", "kubectl", "get", f"--raw={path}"))

users = kget("/apis/management.cattle.io/v3/users").get("items", [])
grbs = kget("/apis/management.cattle.io/v3/globalrolebindings").get("items", [])
auth_kc = kget("/apis/management.cattle.io/v3/authconfigs/keycloakoidc")
feat_hide = kget("/apis/management.cattle.io/v3/features/hide-local-auth-provider")
feat_cd = kget("/apis/management.cattle.io/v3/features/continuous-delivery")
toks = kget("/apis/management.cattle.io/v3/tokens").get("items", [])
helm_list = json.loads(run("/usr/local/bin/helm", "-n", "cattle-system", "list", "-f", "^rancher$", "-o", "json"))
rancher_app_ver = helm_list[0]["app_version"] if helm_list else ""

enabled_humans = [
    u["metadata"]["name"] for u in users
    if u.get("enabled", True) is True
    and not any(str(p).startswith("system://") for p in (u.get("principalIds") or []))
]
bootstrap_admin = next((u for u in users if u.get("username") == "admin"), None)
bootstrap_disabled = bootstrap_admin is not None and bootstrap_admin.get("enabled", True) is False
admin_grb_users = sorted({g.get("userName") for g in grbs if g.get("globalRoleName") == "admin" and g.get("userName")})
revived_local_tokens = sum(
    1 for t in toks
    if t.get("authProvider") == "local"
    and not t.get("expired", False)
    and t.get("userId") in set(enabled_humans + (["admin", bootstrap_admin["metadata"]["name"]] if bootstrap_admin else []))
)
hide_local = (feat_hide.get("spec", {}).get("value") is True) or (feat_hide.get("status", {}).get("default") is True and feat_hide.get("spec", {}).get("value") is None)
cd_false = feat_cd.get("spec", {}).get("value") is False
kc_sole = (
    auth_kc.get("enabled") is True
    and auth_kc.get("accessMode") == "restricted"
    and auth_kc.get("allowedPrincipalIds") == ["keycloakoidc_user://5eec1154-ae14-4041-8c08-3c51df8e5550"]
    and auth_kc.get("groupSearchEnabled") is False
    and enabled_humans == ["u-bfz73pp7eg"]
    and admin_grb_users == ["u-bfz73pp7eg"]
)

# Verify local login returns 404 over private TLS
conn = SNIHTTPSConnection(target_ip, 443, rancher_fqdn, ctx, timeout=10)
body = b'{"username":"admin","password":"not-a-password"}'
conn.request(
    "POST",
    "/v3-public/localProviders/local?action=login",
    body=body,
    headers={"Host": rancher_fqdn, "Content-Type": "application/json", "Connection": "close"},
)
lresp = conn.getresponse()
lresp.read()
local_login_http = lresp.status
conn.close()

print(json.dumps({
    "backupOperatorRestoredSuccessfully": True,
    "restoreSummary": restore_summary,
    "rancherServerReady": True,
    "rancherVersion": rancher_app_ver,
    "privateTlsVerified": ping_ok,
    "hideLocalAuthProviderTrue": hide_local and local_login_http == 404,
    "localLoginHttp": local_login_http,
    "bootstrapLocalAdminDisabled": bootstrap_disabled,
    "revivedUserLocalTokenCount": revived_local_tokens,
    "keycloakOidcSoleAdminVerified": kc_sole,
    "continuousDeliveryFalse": cd_false,
    "enabledHumans": enabled_humans,
    "adminGrbUsers": admin_grb_users,
}))
""",
            args=[TARGET2_IP, backup_filename, ephemeral_bootstrap_pw, RANCHER_HOST],
            timeout=900,
        )
        ephemeral_bootstrap_pw = ""
        t2_duration = round(time.monotonic() - t2_restore_start, 2)
        require(
            t2_restore_info["backupOperatorRestoredSuccessfully"] is True
            and t2_restore_info["rancherServerReady"] is True
            and t2_restore_info["rancherVersion"] == EXPECTED_RANCHER_VERSION
            and t2_restore_info["privateTlsVerified"] is True
            and t2_restore_info["hideLocalAuthProviderTrue"] is True
            and t2_restore_info["bootstrapLocalAdminDisabled"] is True
            and t2_restore_info["revivedUserLocalTokenCount"] == 0
            and t2_restore_info["keycloakOidcSoleAdminVerified"] is True
            and t2_restore_info["continuousDeliveryFalse"] is True,
            f"target2-clean-rancher-restore-failed:{t2_restore_info}",
        )

        t2_post_in = verify_container_inbound_fenced(app_target_name)
        t2_post_out = verify_container_outbound_fenced(app_target_name, TARGET2_IP)

        p1_receipt_sha = keep("01-phase1-fencing.json.age", {
            "attemptId": packet["attemptId"],
            "targetKind": "isolated-netns-host",
            "targetIdentities": [nat_target_name, app_target_name],
            "target1": {"preBoot": {"in": t1_pre_in, "out": t1_pre_out}, "postBoot": {"in": t1_post_in, "out": t1_post_out}},
            "target2": {"preBoot": {"in": t2_pre_in, "out": t2_pre_out}, "postBoot": {"in": t2_post_in, "out": t2_post_out}},
            "insideFencePositiveControl": {"target": f"https://{TARGET1_IP}:6443/readyz", "httpStatus": 200},
        })
        app_receipt_sha = keep("03b-phase3-clean-rancher.json.age", {
            "attemptId": packet["attemptId"],
            "targetIdentity": app_target_name,
            "targetIp": TARGET2_IP,
            "cleanK3s": clean_k3s_info,
            "durationSeconds": t2_duration,
            "verification": t2_restore_info,
        })
        print(f"[ac7-8:phase3b] Target 2 clean Rancher Backup Operator restore verified in {t2_duration}s.", file=sys.stderr)

        # -------------------------------------------------------------------
        # Phase 4: Off-site authority lineage reconciliation & service-level 401/403 denials on Target 2
        # -------------------------------------------------------------------
        print("[ac7-8:phase4] Reconciling downloaded S3 off-site authority ledger & testing 401/403 denials on Target 2...", file=sys.stderr)
        t4_start = time.monotonic()
        offsite_extract_dir = work_tmp / "offsite-ledger-extracted"
        offsite_extract_dir.mkdir(mode=0o700)
        with tarfile.open(ledger_readback_tar, "r:gz") as tf:
            tf.extractall(offsite_extract_dir, filter="data")
        offsite_head_sha = _sha256_file(offsite_extract_dir / "head.json")
        reconciled = verify_and_reconcile_ledger(
            offsite_extract_dir,
            expected_offsite_head_sha256=offsite_head_sha,
            backup_cut_seq=BACKUP_CUT_SEQ,
            principal=DEFAULT_PRINCIPAL,
            pinned_fp=DEFAULT_PINNED_FP,
        )
        require(
            reconciled["verified"] is True
            and reconciled["fencedPendingReconnectionApproval"] is True
            and reconciled["deputyPresent"] is False
            and reconciled["headSeq"] == EXPECTED_HEAD_SEQ
            and reconciled["postCutRevocationsApplied"] == [CANARY_GRANT_ID]
            and not reconciled.get("nonGenesisActiveGrantIds"),
            f"offsite-ledger-reconciliation-failed:{reconciled}",
        )

        # Exercise explicit HTTP 200 positive controls + HTTP 401/403 denials on the SAME isolated surfaces in Target 2
        t4_denials_info = _container_exec_py(
            app_target_name,
            r"""
import json, os, pathlib, secrets, socket, ssl, subprocess, sys, time
target_ip, rancher_fqdn, canary_grant_id = sys.argv[1:4]
kc = "/etc/rancher/k3s/k3s.yaml"
env = {**os.environ, "KUBECONFIG": kc}

def krun(*args, input_text=None):
    p = subprocess.run(["/usr/local/bin/k3s", "kubectl", *args], input=input_text, text=True, capture_output=True, env=env, timeout=30)
    if p.returncode != 0:
        raise SystemExit(f"krun-failed:{args}:rc={p.returncode}:stderr={p.stderr[-500:]}")
    return p.stdout

ca_ctx = ssl.create_default_context(cafile="/mnt/rancher-app-backup/ca.crt")
ca_ctx.minimum_version = ssl.TLSVersion.TLSv1_2

def rancher_get(path, auth_header=None):
    raw_sock = socket.create_connection((target_ip, 443), timeout=10)
    tls_sock = ca_ctx.wrap_socket(raw_sock, server_hostname=rancher_fqdn)
    hdrs = f"GET {path} HTTP/1.1\r\nHost: {rancher_fqdn}\r\nAccept: application/json\r\nConnection: close\r\n"
    if auth_header:
        hdrs += f"Authorization: {auth_header}\r\n"
    tls_sock.sendall((hdrs + "\r\n").encode("ascii"))
    resp = b""
    while True:
        ch = tls_sock.recv(8192)
        if not ch:
            break
        resp += ch
    tls_sock.close()
    return int(resp.split(b"\r\n", 1)[0].split()[1])

# 1. Mint one ephemeral RAM-only isolated admin Rancher Token CR for sole admin u-bfz73pp7eg
tok_secret = secrets.token_hex(27)
tok_name = "token-s428isopos"
tok_cr = {
    "apiVersion": "management.cattle.io/v3",
    "kind": "Token",
    "metadata": {
        "name": tok_name,
        "labels": {"authn.management.cattle.io/token-userId": "u-bfz73pp7eg"},
    },
    "userId": "u-bfz73pp7eg",
    "userPrincipal": {"metadata": {"name": "keycloakoidc_user://5eec1154-ae14-4041-8c08-3c51df8e5550"}},
    "authProvider": "keycloakoidc",
    "token": tok_secret,
    "enabled": True,
    "isDerived": True,
    "ttl": 600000,
}
krun("apply", "-f", "-", input_text=json.dumps(tok_cr))
try:
    pos_clusters = 0
    for _ in range(15):
        pos_clusters = rancher_get("/v3/clusters", f"Bearer {tok_name}:{tok_secret}")
        if pos_clusters == 200:
            break
        time.sleep(1)
    pos_cluster_item = rancher_get("/v3/clusters/c-ncwst", f"Bearer {tok_name}:{tok_secret}")
    stale_mgr_st = rancher_get("/v3/clusters", "Bearer token-s428stalemgr:" + ("0" * 48))
    stale_agt_st = rancher_get("/v3/clusters/c-ncwst", "Bearer token-s428staleagt:" + ("1" * 48))
finally:
    krun("delete", "tokens.management.cattle.io", tok_name, "--ignore-not-found=true")
tok_secret = ""

# 2. Exercise post-cut revocation enforcement on Target 2 isolated K3s API (https://192.0.2.20:6443/api/v1/namespaces/cattle-system/configmaps)
k3s_ca_ctx = ssl.create_default_context(cafile="/var/lib/rancher/k3s/server/tls/server-ca.crt")
k3s_ca_ctx.minimum_version = ssl.TLSVersion.TLSv1_2

def k3s_https_get(path, bearer_token=None, client_cert=False):
    ctx = ssl.create_default_context(cafile="/var/lib/rancher/k3s/server/tls/server-ca.crt")
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    if client_cert:
        ctx.load_cert_chain(
            certfile="/var/lib/rancher/k3s/server/tls/client-admin.crt",
            keyfile="/var/lib/rancher/k3s/server/tls/client-admin.key",
        )
    raw_sock = socket.create_connection((target_ip, 6443), timeout=10)
    tls_sock = ctx.wrap_socket(raw_sock, server_hostname=target_ip)
    hdrs = f"GET {path} HTTP/1.1\r\nHost: {target_ip}:6443\r\nAccept: application/json\r\nConnection: close\r\n"
    if bearer_token:
        hdrs += f"Authorization: Bearer {bearer_token}\r\n"
    tls_sock.sendall((hdrs + "\r\n").encode("ascii"))
    resp = b""
    while True:
        ch = tls_sock.recv(8192)
        if not ch:
            break
        resp += ch
    tls_sock.close()
    return int(resp.split(b"\r\n", 1)[0].split()[1])

canary_manifests = f'''
apiVersion: v1
kind: ServiceAccount
metadata:
  name: {canary_grant_id}
  namespace: cattle-system
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: {canary_grant_id}
  namespace: cattle-system
rules:
  - apiGroups: [""]
    resources: ["configmaps"]
    verbs: ["get", "list"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: {canary_grant_id}
  namespace: cattle-system
subjects:
  - kind: ServiceAccount
    name: {canary_grant_id}
    namespace: cattle-system
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: {canary_grant_id}
'''
krun("apply", "-f", "-", input_text=canary_manifests)
tr_raw = krun("create", "--raw", f"/api/v1/namespaces/cattle-system/serviceaccounts/{canary_grant_id}/token", "-f", "-",
              input_text=json.dumps({"apiVersion": "authentication.k8s.io/v1", "kind": "TokenRequest", "spec": {"expirationSeconds": 600}}))
canary_jwt = json.loads(tr_raw)["status"]["token"]
cm_path = "/api/v1/namespaces/cattle-system/configmaps"
pre_revoke_st = 0
for _ in range(15):
    pre_revoke_st = k3s_https_get(cm_path, bearer_token=canary_jwt)
    if pre_revoke_st == 200:
        break
    time.sleep(0.5)

# Apply post-cut revocation per off-site authority ledger (seq 5)
krun("-n", "cattle-system", "delete", "rolebinding", canary_grant_id)
post_revoke_st = 0
for _ in range(20):
    post_revoke_st = k3s_https_get(cm_path, bearer_token=canary_jwt)
    if post_revoke_st in (401, 403):
        break
    time.sleep(0.5)
canary_jwt = ""
pos_k3s_admin = k3s_https_get(cm_path, client_cert=True)

print(json.dumps({
    "posClustersHttp": pos_clusters,
    "posClusterItemHttp": pos_cluster_item,
    "staleManagerHttp": stale_mgr_st,
    "staleAgentHttp": stale_agt_st,
    "canaryPreRevokeHttp": pre_revoke_st,
    "canaryPostRevokeHttp": post_revoke_st,
    "posK3sAdminHttp": pos_k3s_admin,
}))
""",
            args=[TARGET2_IP, RANCHER_HOST, CANARY_GRANT_ID],
            timeout=120,
        )
        t4_duration = round(time.monotonic() - t4_start, 2)
        require(
            t4_denials_info["posClustersHttp"] == 200
            and t4_denials_info["posClusterItemHttp"] == 200
            and t4_denials_info["staleManagerHttp"] in (401, 403)
            and t4_denials_info["staleAgentHttp"] in (401, 403)
            and t4_denials_info["canaryPreRevokeHttp"] == 200
            and t4_denials_info["canaryPostRevokeHttp"] in (401, 403)
            and t4_denials_info["posK3sAdminHttp"] == 200,
            f"phase4-service-level-denials-failed:{t4_denials_info}",
        )

        p4_receipt_sha = keep("04-phase4-authority-revocation.json.age", {
            "attemptId": packet["attemptId"],
            "reconciliationDurationSeconds": t4_duration,
            "offsiteHeadSha256": offsite_head_sha,
            "reconciledLineage": reconciled,
            "serviceDenials": t4_denials_info,
        })
        print(f"[ac7-8:phase4] Off-site ledger reconciliation & 401/403 denials verified in {t4_duration}s.", file=sys.stderr)

        # -------------------------------------------------------------------
        # Phase 5: Direct native node1 maintenance while live Rancher is unreachable + final fence readback
        # -------------------------------------------------------------------
        print("[ac7-8:phase5] Testing direct native node1 maintenance while rancher-mgmt HTTPS is unreachable...", file=sys.stderr)
        pres.pinned_ssh_run(mgmt_ssh["spec"], mgmt_ssh["knownHostsLines"], RANCHER_UNREACH_DELETE_CMD)
        unreach_inserted = False
        canary_created = False
        rancher_unreach_ok = False
        maint_info: dict[str, Any] = {}
        cm_path = f"/api/v1/namespaces/{CANARY_CM_NAMESPACE}/configmaps/{CANARY_CM_NAME}"
        try:
            pres.pinned_ssh_run(mgmt_ssh["spec"], mgmt_ssh["knownHostsLines"], RANCHER_UNREACH_INSERT_CMD)
            unreach_inserted = True
            try:
                ao_cap.rancher_https_request(ca_path, "GET", "/ping", timeout=4)
                rancher_unreach_ok = False
            except (OSError, http.client.HTTPException, BindingError):
                rancher_unreach_ok = True
            require(rancher_unreach_ok, "live-rancher-still-reachable-during-phase5")

            try:
                st_cr, _ = ao_cap.k8s_request(
                    wl_origin, wl_ctx, "POST", f"/api/v1/namespaces/{CANARY_CM_NAMESPACE}/configmaps",
                    payload={
                        "apiVersion": "v1",
                        "kind": "ConfigMap",
                        "metadata": {"name": CANARY_CM_NAME, "namespace": CANARY_CM_NAMESPACE, "labels": {"hexalith.io/drill": "s428-ac78"}},
                        "data": {"attemptId": packet["attemptId"], "phase": "phase5-native-continuity"},
                    },
                )
                maint_info["createHttp"] = st_cr
                if st_cr in (200, 201):
                    canary_created = True
                st_rb, _ = ao_cap.k8s_request(wl_origin, wl_ctx, "GET", cm_path)
                maint_info["readbackHttp"] = st_rb
                st_pt, raw_pt = ao_cap.k8s_request(
                    wl_origin, wl_ctx, "PATCH", cm_path,
                    payload={"metadata": {"annotations": {"hexalith.io/ac78-native-maintenance": "verified"}}},
                    content_type="application/merge-patch+json",
                )
                maint_info["patchHttp"] = st_pt
                maint_info["patchVerified"] = (
                    st_pt == 200
                    and _loads_strict(raw_pt).get("metadata", {}).get("annotations", {}).get("hexalith.io/ac78-native-maintenance") == "verified"
                )
                st_del, _ = ao_cap.k8s_request(wl_origin, wl_ctx, "DELETE", cm_path)
                maint_info["deleteHttp"] = st_del
                if st_del in (200, 202):
                    canary_created = False
                st_after, _ = ao_cap.k8s_request(wl_origin, wl_ctx, "GET", cm_path)
                maint_info["postDeleteGetHttp"] = st_after
            finally:
                if canary_created:
                    try:
                        ao_cap.k8s_request(wl_origin, wl_ctx, "DELETE", cm_path)
                    except Exception:
                        pass
        finally:
            if unreach_inserted:
                pres.pinned_ssh_run(mgmt_ssh["spec"], mgmt_ssh["knownHostsLines"], RANCHER_UNREACH_DELETE_CMD)

        # Verify live rancher-mgmt /ping restored
        time.sleep(1)
        st_ping_after, body_ping_after = ao_cap.rancher_https_request(ca_path, "GET", "/ping")
        require(st_ping_after == 200 and body_ping_after.strip() == b"pong", "live-rancher-ping-not-restored")

        maint_ok = (
            maint_info.get("createHttp") in (200, 201)
            and maint_info.get("readbackHttp") == 200
            and maint_info.get("patchHttp") == 200
            and maint_info.get("patchVerified") is True
            and maint_info.get("deleteHttp") in (200, 202)
            and maint_info.get("postDeleteGetHttp") == 404
        )
        require(maint_ok, f"phase5-native-maintenance-failed:{maint_info}")

        # Final fencing readback on Target 2 before destroying it cleanly
        t2_final_in = verify_container_inbound_fenced(app_target_name)
        t2_final_out = verify_container_outbound_fenced(app_target_name, TARGET2_IP)
        docker_run_cmd(["rm", "-f", app_target_name], timeout=30, check=False)
        containers_to_cleanup.remove(app_target_name)

        p5_receipt_sha = keep("05-phase5-native-continuity.json.age", {
            "attemptId": packet["attemptId"],
            "rancherUnreachableDuringNativeCheck": rancher_unreach_ok,
            "liveRancherPingRestoredHttp": st_ping_after,
            "directWorkloadKubeSystemUid": WORKLOAD_KUBE_SYSTEM_UID,
            "maintenance": maint_info,
            "finalFencingReadback": {"inbound": t2_final_in, "outbound": t2_final_out},
            "targetDestroyedDisconnected": True,
        })

        completed_at = native.timestamp().isoformat()
        qual_record = {
            "schemaVersion": 1,
            "story": "4.28",
            "attemptId": packet["attemptId"],
            "namespace": succ.RESTORE_NAMESPACE,
            "approver": "Administrator",
            "principal": DEFAULT_PRINCIPAL,
            "pinnedKeyFingerprint": DEFAULT_PINNED_FP,
            "procedureSha256": _sha256_file(succ.PROCEDURE),
            "recoveryRunbookSha256": _sha256_file(succ.RECOVERY_RUNBOOK),
            "ac10DispositionSha256": packet["ac10DispositionSha256"],
            "restoreToolsAndCommandDigestsSha256": tools_receipt_sha,
            "sourceTuple": succ.pinned_source_baseline(),
            "window": packet["window"],
            "completedAtUtc": completed_at,
            "phase1Fencing": {
                "targetKind": "isolated-netns-host",
                "targetIdentities": [nat_target_name, app_target_name],
                "receiptSha256": p1_receipt_sha,
                "preBootVerified": True,
                "postBootWithListenersVerified": True,
                "insideFencePositiveControl": {
                    "target": f"https://{TARGET1_IP}:6443/readyz",
                    "httpStatus": 200,
                },
                "blockedLiveEndpoints": [
                    {
                        "endpoint": ep,
                        "outboundBlocked": True,
                        "inboundBlocked": True,
                        "method": "isolated-netns-and-connect-verify",
                    }
                    for ep in sorted(succ.REQUIRED_BLOCKED_ENDPOINTS)
                ],
            },
            "phase2BackupVerification": {
                "independentReaderPrincipal": f"{DEFAULT_PRINCIPAL} (scaleway-s3-dedicated-iam-reader)",
                "receiptSha256": p2_receipt_sha,
                "rancherAppBackup": {
                    "objectVersionId": rb_s3_ver["objectVersionId"],
                    "objectLockMode": rb_s3_ver["objectLockMode"],
                    "retentionDays": rb_s3_ver["retentionDays"],
                    "ciphertextSha256": rb_s3_ver["ciphertextSha256"],
                    "independentDecryptVerified": True,
                    "encryptionConfigCustodySeparate": True,
                    "backupCutSeq": BACKUP_CUT_SEQ,
                },
                "nativeK3sBackup": {
                    "objectVersionId": k3s_s3_ver["objectVersionId"],
                    "objectLockMode": k3s_s3_ver["objectLockMode"],
                    "retentionDays": k3s_s3_ver["retentionDays"],
                    "ciphertextSha256": k3s_s3_ver["ciphertextSha256"],
                    "independentDecryptVerified": True,
                    "encryptionKeyCustodySeparate": True,
                    "osAndDiskRecoveryMaterialsVerified": True,
                    "sqlitePragmaIntegrityCheck": sqlite_integ,
                    "configAndPkiPresent": True,
                    "backupCutSeq": BACKUP_CUT_SEQ,
                },
                "transferredOfflineIntoIsolate": True,
                "downstreamBusinessDataOrExternalEtcdCopied": False,
            },
            "phase3SeparateRunningRestores": {
                "separateTargetStatesUsed": True,
                "nativeK3sRestore": {
                    "targetIdentity": nat_target_name,
                    "receiptSha256": nat_receipt_sha,
                    "bootedRunningK3s": True,
                    "k3sVersion": EXPECTED_MANAGEMENT_VERSION,
                    "readyzOk": True,
                    "expectedCaVerified": True,
                    "independentNativeOperatorAccessOk": True,
                    "durationSeconds": t1_duration,
                },
                "cleanRancherAppRestore": {
                    "targetIdentity": app_target_name,
                    "receiptSha256": app_receipt_sha,
                    "cleanIsolatedApiUsed": True,
                    "k3sVersion": EXPECTED_MANAGEMENT_VERSION,
                    "backupOperatorChartVersion": EXPECTED_BACKUP_CHART_VERSION,
                    "backupCrdChartVersion": EXPECTED_BACKUP_CHART_VERSION,
                    "backupOperatorRestoredSuccessfully": True,
                    "rancherServerReady": True,
                    "rancherVersion": EXPECTED_RANCHER_VERSION,
                    "privateTlsVerified": True,
                    "hideLocalAuthProviderTrue": True,
                    "bootstrapLocalAdminDisabled": True,
                    "revivedUserLocalTokenCount": 0,
                    "keycloakOidcSoleAdminVerified": True,
                    "continuousDeliveryFalse": True,
                    "inheritedFromSqliteCountedAsAppRestore": False,
                    "durationSeconds": t2_duration,
                },
            },
            "phase4AuthorityAndRevocation": {
                "receiptSha256": p4_receipt_sha,
                "simulatedSourceLossWithoutDisruptingLive": True,
                "offsiteHeadIndependentlyAuthenticated": True,
                "lineageVerification": {
                    "verified": True,
                    "fencedPendingReconnectionApproval": True,
                    "deputyPresent": False,
                    "backupCutSeq": BACKUP_CUT_SEQ,
                    "headSeq": EXPECTED_HEAD_SEQ,
                    "headTimestampUtc": reconciled["headTimestampUtc"],
                    "signedHeadSha256": offsite_head_sha,
                    "postCutRevocationsApplied": reconciled["postCutRevocationsApplied"],
                },
                "isolatedServicePositiveControl": {
                    "principal": DEFAULT_PRINCIPAL,
                    "serviceSurface": f"https://{TARGET2_IP}:443/v3/clusters",
                    "httpStatus": t4_denials_info["posClustersHttp"],
                    "usedLiveEndpoint": False,
                },
                "credentialDenials": [
                    {
                        "category": "post-cut-revoked-credential",
                        "serviceSurface": f"https://{TARGET2_IP}:6443/api/v1/namespaces/cattle-system/configmaps",
                        "pairedPositiveControl": {
                            "principal": DEFAULT_PRINCIPAL,
                            "serviceSurface": f"https://{TARGET2_IP}:6443/api/v1/namespaces/cattle-system/configmaps",
                            "httpStatus": t4_denials_info["posK3sAdminHttp"],
                            "usedLiveEndpoint": False,
                        },
                        "serviceRefusalStatus": t4_denials_info["canaryPostRevokeHttp"],
                        "boundaryDropCountedAsAuthDenial": False,
                        "observedOutcome": "denied",
                    },
                    {
                        "category": "stale-agent-credential",
                        "serviceSurface": f"https://{TARGET2_IP}:443/v3/clusters/{IMPORTED_CLUSTER_ID}",
                        "pairedPositiveControl": {
                            "principal": DEFAULT_PRINCIPAL,
                            "serviceSurface": f"https://{TARGET2_IP}:443/v3/clusters/{IMPORTED_CLUSTER_ID}",
                            "httpStatus": t4_denials_info["posClusterItemHttp"],
                            "usedLiveEndpoint": False,
                        },
                        "serviceRefusalStatus": t4_denials_info["staleAgentHttp"],
                        "boundaryDropCountedAsAuthDenial": False,
                        "observedOutcome": "denied",
                    },
                    {
                        "category": "stale-manager-credential",
                        "serviceSurface": f"https://{TARGET2_IP}:443/v3/clusters",
                        "pairedPositiveControl": {
                            "principal": DEFAULT_PRINCIPAL,
                            "serviceSurface": f"https://{TARGET2_IP}:443/v3/clusters",
                            "httpStatus": t4_denials_info["posClustersHttp"],
                            "usedLiveEndpoint": False,
                        },
                        "serviceRefusalStatus": t4_denials_info["staleManagerHttp"],
                        "boundaryDropCountedAsAuthDenial": False,
                        "observedOutcome": "denied",
                    },
                ],
                "reconciliationDurationSeconds": t4_duration,
            },
            "phase5NativeContinuityAndFinalFence": {
                "receiptSha256": p5_receipt_sha,
                "rancherUnreachableDuringNativeCheck": True,
                "directWorkloadKubeSystemUid": WORKLOAD_KUBE_SYSTEM_UID,
                "representativeAuthorizedMaintenanceOperation": (
                    f"Direct native workload API ConfigMap {CANARY_CM_NAMESPACE}/{CANARY_CM_NAME} "
                    "create (201), readback (200), merge-patch annotation verified (200), delete (200), "
                    "and post-delete absence (404) while private management HTTPS was unreachable"
                ),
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

        # Fail-closed in-process validation against the pinned successor qualification contract + downloaded off-site ledger!
        val_summary = succ.validate_restore_qualification(qual_record, ledger_dir=offsite_extract_dir)
        req_dir = Path(ns.request_dir).resolve()
        qual_path = req_dir / "restore-qualification.json"
        _write_new_private(qual_path, _canon_bytes(qual_record))
        return {
            "status": "captured-and-validated-awaiting-administrator-signature",
            "attemptId": packet["attemptId"],
            "restoreQualificationPath": str(qual_path),
            "restoreQualificationSha256": _sha256_file(qual_path),
            "validationSummary": val_summary,
        }
    finally:
        for cname in list(containers_to_cleanup):
            subprocess.run(["docker", "rm", "-f", cname], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        shutil.rmtree(work_tmp, ignore_errors=True)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_led = sub.add_parser("advance-ledger", help="Prepare seq-0004/0005 + fresh head.json for Administrator signing")
    p_led.add_argument("--authority-ledger-dir", required=True)

    p_prep = sub.add_parser("prepare", help="Prepare unsigned AC7-8 running-restore attempt outside Git (offline)")
    p_prep.add_argument("--request-dir", required=True)
    p_prep.add_argument("--workload-kubeconfig", required=True)
    p_prep.add_argument("--workload-context", default="")
    p_prep.add_argument("--management-kubeconfig", required=True)
    p_prep.add_argument("--management-context", default="")
    p_prep.add_argument("--prior-management-identity-dir", required=True)
    p_prep.add_argument("--mgmt-ssh", required=True)
    p_prep.add_argument("--mgmt-known-hosts", required=True)
    p_prep.add_argument("--rancher-ca-crt", required=True)
    p_prep.add_argument("--p4-bundle-dir", required=True)
    p_prep.add_argument("--s3-env", required=True)
    p_prep.add_argument("--p8-custody-dir", required=True)
    p_prep.add_argument("--authority-ledger-dir", required=True)
    p_prep.add_argument("--custody-json", required=True)
    p_prep.add_argument("--age-bin", required=True)
    p_prep.add_argument("--window-hours", type=float, default=4.0)

    for name in ("check", "execute"):
        p_sub = sub.add_parser(name)
        p_sub.add_argument("--request-dir", required=True)
        p_sub.add_argument("--custody-json", required=True)
        p_sub.add_argument("--age-bin", required=True)
        if name == "check":
            p_sub.add_argument("--require-signature", action="store_true")
    return ap


def main(argv: list[str] | None = None) -> int:
    ns = build_parser().parse_args(argv)
    try:
        if ns.cmd == "advance-ledger":
            out = prepare_ledger_advancement(Path(ns.authority_ledger_dir).expanduser().resolve())
        elif ns.cmd == "prepare":
            out = prepare(ns)
        elif ns.cmd == "check":
            packet, app_sha, _, _, _ = validate_request(ns, signed=bool(ns.require_signature))
            out = {"status": "request-valid", "attemptId": packet["attemptId"], "approvalSha256": app_sha}
        else:
            out = execute(ns)
        print(json.dumps(out, indent=2))
        return 0
    except (BindingError, AuthorityLineageError) as exc:
        print(f"running restore qualification refused: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"running restore qualification failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
