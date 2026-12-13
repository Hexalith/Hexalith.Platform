#!/usr/bin/env python3
"""Story 4.14 sole-operator off-host recovery custody tool (Scaleway IAM + KMS + Object Lock S3).

Subcommands:
  preflight-readonly  Strictly read-only GET/HEAD inspection of Scaleway org/project
                      hexalith-recovery, IAM apps/policies, KMS keys, S3 bucket
                      versioning/Object Lock/policy, staging-storage/ emptiness,
                      and Audit Trail status (zero secrets, zero mutations).
  build-bucket-policy Deterministic additive bucket policy builder preserving all
                      Story 4.0 statements verbatim and adding scoped
                      hexalith-staging-recovery access + explicit Deny for all
                      seven non-recovery Scaleway IAM applications.
  rehearse-local      100% offline/local end-to-end cryptographic, negative-denial,
                      and fenced-restore rehearsal against a local loopback mock
                      Scaleway KMS + Object Lock S3 + Audit Trail service (zero
                      cloud/cluster/node1 contact).
  execute-authorized  Fail-closed live Scaleway executor requiring a verified
                      detached OpenSSH Administrator signature inside the exact
                      UTC window [windowStartUtc, windowEndUtc) before any
                      Scaleway API call.
"""

from __future__ import annotations

import argparse
import base64
import copy
import datetime
import hashlib
import hmac
import http.server
import json
import os
import pathlib
import re
import secrets
import socketserver
import subprocess
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any, Callable

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ORGANIZATION_ID = "473492ff-94c0-44dc-bc87-4f0bb3a463b7"
PROJECT_ID = "bed84924-0e48-4275-8b7c-5d9a1f57a8dd"
PROJECT_NAME = "hexalith-recovery"
REGION = "fr-par"
BUCKET = "hexalith-recovery-points"
S3_ENDPOINT = "https://s3.fr-par.scw.cloud"
SCW_API_ENDPOINT = "https://api.scaleway.com"
STAGING_PREFIX = "staging-storage/"
RECOVERY_APP_NAME = "hexalith-staging-recovery"
RECOVERY_AUTHORITY = "scaleway:iam:app/hexalith-staging-recovery"
KMS_KEY_NAME = "hexalith-staging-recovery-kek"
IAM_POLICY_NAME = "hexalith-staging-recovery-policy"
RETENTION_DAYS = 30

ALLOWED_IAM_PERMISSIONS = (
    "ObjectStorageBucketsRead",
    "ObjectStorageObjectsRead",
    "ObjectStorageObjectsWrite",
    "KeyManagerReadOnly",
    "KeyManagerKeyEncrypt",
    "KeyManagerKeyDecrypt",
)
FORBIDDEN_IAM_PERMISSIONS = (
    "ObjectStorageObjectsDelete",
    "ObjectStorageFullAccess",
    "IAMFullAccess",
    "IAMManager",
    "KeyManagerFullAccess",
    "KeyManagerKeyDelete",
    "AuditTrailFullAccess",
    "AllProductsFullAccess",
)

STORY_4_0_REQUIRED_SIDS = (
    "OwnerAdministration",
    "BackupWriterNoDelete",
    "IndependentValidatorReadOnly",
)

NON_RECOVERY_APP_NAMES = (
    "hexalith-recovery-writer",
    "hexalith-recovery-validator",
    "hexalith-velero",
    "hexalith-rancher",
    "hexalith-attempt-store-staging-writer",
    "hexalith-attempt-store-reader",
    "hexalith-velero-qualification-runner",
)

SIGNER_PRINCIPAL = "jpiquot@itaneo.com"
SIGNATURE_NAMESPACE = "hexalith-s414-scaleway-custody-rehearsal"
PINNED_ADMIN_SSH_PUBKEY = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIL0Kt34ByT8WvAx325SbxYRNLKBZ3ggbgWomqD1nCHq4"

PINNED_CLUSTER_UID = "b5860674-1d1e-4a3b-b413-e1bb3b9a4557"
PINNED_BACKING_DEVICE = "/dev/nvme0n1p2"
PINNED_LUKS_UUID = "41335311-f6f7-40a8-b904-4897a4b51142"
PINNED_XFS_UUID = "6b6997d2-fd66-46d5-a82d-8d7a6761cfdf"

RECOVERY_S3_ACTIONS = (
    "s3:ListBucket",
    "s3:ListBucketVersions",
    "s3:GetBucketLocation",
    "s3:GetBucketVersioning",
    "s3:GetBucketObjectLockConfiguration",
    "s3:GetObject",
    "s3:GetObjectVersion",
    "s3:GetObjectRetention",
    "s3:GetObjectLegalHold",
    "s3:PutObject",
    "s3:PutObjectRetention",
    "s3:AbortMultipartUpload",
    "s3:ListMultipartUploadParts",
)

FORBIDDEN_S3_ACTIONS_FOR_RECOVERY = (
    "s3:DeleteObject",
    "s3:DeleteObjectVersion",
    "s3:DeleteBucket",
    "s3:DeleteBucketPolicy",
    "s3:PutBucketPolicy",
    "s3:BypassGovernanceRetention",
    "s3:PutBucketObjectLockConfiguration",
    "s3:*",
)

SCW_ACCESS_KEY_RE = re.compile(r"SCW[A-Z0-9]{17}")
SENSITIVE_KEY_NAMES = frozenset(
    {
        "secret_key",
        "secretkey",
        "scw_secret_key",
        "scw_access_key",
        "aws_secret_access_key",
        "aws_access_key_id",
        "private_key",
        "privatekey",
        "passphrase",
        "plaintext_dek",
        "raw_dek",
        "x-auth-token",
        "authorization",
    }
)


class CustodyError(RuntimeError):
    """Fail-closed custody operation or validation refusal."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: pathlib.Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical_json_bytes(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")


def utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def iso_utc(dt: datetime.datetime) -> str:
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc(raw: Any, label: str) -> datetime.datetime:
    if not isinstance(raw, str) or not raw.endswith("Z"):
        raise CustodyError(f"{label} must be an ISO-8601 UTC string ending in Z")
    try:
        dt = datetime.datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise CustodyError(f"invalid {label}: {exc}") from exc
    if dt.tzinfo is None:
        raise CustodyError(f"{label} missing timezone")
    return dt.astimezone(datetime.timezone.utc)


def load_env_file(path: pathlib.Path) -> dict[str, str]:
    if not path.is_file() or path.is_symlink():
        raise CustodyError(f"credential env file must be a regular non-symlink file: {path}")
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "=" not in stripped:
            continue
        k, v = stripped.split("=", 1)
        k = k.strip()
        if k.startswith("export "):
            k = k[len("export "):].strip()
        v = v.strip().strip('"').strip("'")
        values[k] = v
    return values


def assert_no_secrets(obj: Any, forbidden_values: tuple[str, ...] = ()) -> None:
    """Fail closed if any secret key name, SCW access key, or forbidden value appears."""
    def _walk(node: Any, path: str) -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                if str(k).lower() in SENSITIVE_KEY_NAMES:
                    raise CustodyError(f"sensitive key name leaked at {path}.{k}")
                _walk(v, f"{path}.{k}")
        elif isinstance(node, list):
            for idx, item in enumerate(node):
                _walk(item, f"{path}[{idx}]")
        elif isinstance(node, str):
            if SCW_ACCESS_KEY_RE.search(node):
                raise CustodyError(f"Scaleway access key pattern leaked at {path}")
            for secret_val in forbidden_values:
                if secret_val and len(secret_val) >= 8 and secret_val in node:
                    raise CustodyError(f"forbidden secret material leaked at {path}")

    _walk(obj, "$")
    serialized = json.dumps(obj, sort_keys=True)
    if SCW_ACCESS_KEY_RE.search(serialized):
        raise CustodyError("Scaleway access key pattern detected in serialized output")
    for secret_val in forbidden_values:
        if secret_val and len(secret_val) >= 8 and secret_val in serialized:
            raise CustodyError("forbidden secret material detected in serialized output")


def write_sanitized_json(
    path: pathlib.Path | None,
    doc: dict[str, Any],
    forbidden_values: tuple[str, ...] = (),
) -> str:
    assert_no_secrets(doc, forbidden_values)
    text = json.dumps(doc, indent=2, sort_keys=True) + "\n"
    if path is not None:
        if path.is_symlink():
            raise CustodyError(f"refusing to write through symlink: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return text


# ---------------------------------------------------------------------------
# AWS SigV4 (Scaleway S3) + Scaleway REST API helpers
# ---------------------------------------------------------------------------


def _hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _canonical_query(query: str) -> str:
    if not query:
        return ""
    pairs = []
    for part in query.split("&"):
        if not part:
            continue
        if "=" in part:
            k, v = part.split("=", 1)
        else:
            k, v = part, ""
        pairs.append(
            (
                urllib.parse.quote(urllib.parse.unquote(k), safe="-_.~"),
                urllib.parse.quote(urllib.parse.unquote(v), safe="-_.~"),
            )
        )
    pairs.sort()
    return "&".join(f"{k}={v}" for k, v in pairs)


def build_sigv4_headers(
    method: str,
    host: str,
    canonical_uri: str,
    query: str,
    payload_sha256: str,
    access_key: str,
    secret_key: str,
    region: str = REGION,
    extra_headers: dict[str, str] | None = None,
    now: datetime.datetime | None = None,
) -> dict[str, str]:
    now_dt = now or utc_now()
    amz_date = now_dt.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now_dt.strftime("%Y%m%d")

    headers = {
        "host": host,
        "x-amz-content-sha256": payload_sha256,
        "x-amz-date": amz_date,
    }
    if extra_headers:
        for k, v in extra_headers.items():
            headers[k.lower()] = v.strip()

    sorted_keys = sorted(headers.keys())
    canonical_headers = "".join(f"{k}:{headers[k]}\n" for k in sorted_keys)
    signed_headers = ";".join(sorted_keys)
    canon_query = _canonical_query(query)
    canonical_request = "\n".join(
        [method, canonical_uri, canon_query, canonical_headers, signed_headers, payload_sha256]
    )
    credential_scope = f"{date_stamp}/{region}/s3/aws4_request"
    string_to_sign = "\n".join(
        [
            "AWS4-HMAC-SHA256",
            amz_date,
            credential_scope,
            hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
        ]
    )
    k_date = _hmac_sha256(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = _hmac_sha256(k_date, region)
    k_service = _hmac_sha256(k_region, "s3")
    k_signing = _hmac_sha256(k_service, "aws4_request")
    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    out = {k: v for k, v in headers.items() if k != "host"}
    out["Authorization"] = (
        f"AWS4-HMAC-SHA256 Credential={access_key}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    return out


def s3_request(
    method: str,
    endpoint: str,
    bucket: str,
    key: str,
    access_key: str,
    secret_key: str,
    region: str = REGION,
    query: str = "",
    body: bytes = b"",
    extra_headers: dict[str, str] | None = None,
    timeout: int = 30,
    read_only: bool = False,
) -> tuple[int, dict[str, str], bytes]:
    if read_only and method not in ("GET", "HEAD"):
        raise CustodyError(f"read-only S3 client refused method {method}")
    parsed = urllib.parse.urlparse(endpoint)
    host = parsed.netloc
    path = f"/{bucket}" + (f"/{urllib.parse.quote(key.lstrip('/'), safe='/')}" if key else "")
    canon_query = _canonical_query(query)
    url = f"{parsed.scheme}://{host}{path}" + (f"?{canon_query}" if canon_query else "")
    payload_sha = sha256_bytes(body)
    headers = build_sigv4_headers(
        method, host, path, canon_query, payload_sha, access_key, secret_key, region, extra_headers
    )
    req = urllib.request.Request(
        url,
        data=(body if method in ("PUT", "POST") else None),
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, resp_headers, resp.read()
    except urllib.error.HTTPError as exc:
        try:
            resp_headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
            return exc.code, resp_headers, exc.read()
        finally:
            exc.close()


def scw_api_request(
    method: str,
    api_endpoint: str,
    path: str,
    secret_key: str,
    body_obj: dict[str, Any] | None = None,
    timeout: int = 30,
    read_only: bool = False,
) -> tuple[int, dict[str, Any]]:
    if read_only and method not in ("GET", "HEAD"):
        raise CustodyError(f"read-only Scaleway API client refused method {method}")
    url = api_endpoint.rstrip("/") + path
    body = json.dumps(body_obj).encode("utf-8") if body_obj is not None else None
    headers = {
        "X-Auth-Token": secret_key,
        "Accept": "application/json",
    }
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw.decode("utf-8")) if raw else {})
    except urllib.error.HTTPError as exc:
        try:
            raw = exc.read()
            try:
                payload = json.loads(raw.decode("utf-8")) if raw else {}
            except ValueError:
                payload = {"rawError": raw.decode("utf-8", "replace")[:300]}
            return exc.code, payload
        finally:
            exc.close()


# ---------------------------------------------------------------------------
# Additive bucket policy builder (pure deterministic)
# ---------------------------------------------------------------------------


def _extract_scw_principals(stmt: dict[str, Any]) -> list[str]:
    scw = (stmt.get("Principal") or {}).get("SCW")
    if isinstance(scw, str):
        return [scw]
    if isinstance(scw, list):
        return [str(item) for item in scw if item]
    return []


def _canonicalize_policy(policy: dict[str, Any]) -> dict[str, Any]:
    """Normalize Scaleway bucket policy representation for semantic equality readback."""
    stmts = []
    for stmt in policy.get("Statement", []):
        if not isinstance(stmt, dict):
            continue
        principals = sorted(set(_extract_scw_principals(stmt)))
        actions = stmt.get("Action", [])
        if isinstance(actions, str):
            actions = [actions]
        resources = stmt.get("Resource", [])
        if isinstance(resources, str):
            resources = [resources]
        stmts.append(
            {
                "Sid": stmt.get("Sid"),
                "Effect": stmt.get("Effect"),
                "PrincipalSCW": principals,
                "Action": sorted(set(actions)),
                "Resource": sorted(set(resources)),
            }
        )
    stmts.sort(key=lambda s: str(s.get("Sid") or ""))
    return {
        "Version": policy.get("Version"),
        "Id": policy.get("Id"),
        "Statement": stmts,
    }


def build_bucket_policy(
    existing_policy: dict[str, Any],
    staging_recovery_app_id: str,
    non_recovery_app_ids: dict[str, str],
) -> dict[str, Any]:
    """Preserve all Story 4.0 statements verbatim and add scoped staging-storage statements."""
    if not isinstance(existing_policy, dict):
        raise CustodyError("existing_policy must be a JSON object")
    statements = existing_policy.get("Statement")
    if not isinstance(statements, list):
        raise CustodyError("existing_policy.Statement must be a list")
    if not staging_recovery_app_id or not isinstance(staging_recovery_app_id, str):
        raise CustodyError("staging_recovery_app_id must be a non-empty string")
    if not isinstance(non_recovery_app_ids, dict):
        raise CustodyError("non_recovery_app_ids must be a mapping")

    missing_apps = [name for name in NON_RECOVERY_APP_NAMES if not non_recovery_app_ids.get(name)]
    if missing_apps:
        raise CustodyError(f"missing non-recovery application IDs: {', '.join(missing_apps)}")

    for name in NON_RECOVERY_APP_NAMES:
        if non_recovery_app_ids[name] == staging_recovery_app_id:
            raise CustodyError(
                f"staging_recovery_app_id collides with non-recovery app {name}"
            )

    existing_by_sid = {stmt.get("Sid"): stmt for stmt in statements if isinstance(stmt, dict)}
    missing_sids = [sid for sid in STORY_4_0_REQUIRED_SIDS if sid not in existing_by_sid]
    if missing_sids:
        raise CustodyError(f"existing bucket policy missing Story 4.0 statements: {', '.join(missing_sids)}")

    preserved_statements = [
        copy.deepcopy(stmt)
        for stmt in statements
        if isinstance(stmt, dict)
        and stmt.get("Sid")
        not in ("StagingRecoveryAuthorityReadWriteNoDelete", "DenyNonRecoveryAppsStagingStorage")
    ]

    recovery_principal = f"application_id:{staging_recovery_app_id}"
    owner_principals = set(_extract_scw_principals(existing_by_sid["OwnerAdministration"]))

    staging_allow_stmt = {
        "Sid": "StagingRecoveryAuthorityReadWriteNoDelete",
        "Effect": "Allow",
        "Principal": {
            "SCW": recovery_principal,
        },
        "Action": list(RECOVERY_S3_ACTIONS),
        "Resource": [
            BUCKET,
            f"{BUCKET}/{STAGING_PREFIX}*",
        ],
    }

    # Deny all 7 non-recovery IAM applications PLUS every non-owner non-recovery SCW
    # principal referenced in preserved statements (e.g. validator user_id:97a06b64-...).
    deny_set = {f"application_id:{non_recovery_app_ids[name]}" for name in NON_RECOVERY_APP_NAMES}
    for stmt in preserved_statements:
        if stmt.get("Sid") == "OwnerAdministration":
            continue
        for scw_principal in _extract_scw_principals(stmt):
            if scw_principal not in owner_principals and scw_principal != recovery_principal:
                deny_set.add(scw_principal)

    deny_principals = sorted(deny_set)
    deny_non_recovery_stmt = {
        "Sid": "DenyNonRecoveryAppsStagingStorage",
        "Effect": "Deny",
        "Principal": {
            "SCW": deny_principals,
        },
        "Action": ["s3:*"],
        "Resource": [
            f"{BUCKET}/{STAGING_PREFIX}*",
        ],
    }

    result = copy.deepcopy(existing_policy)
    result["Statement"] = preserved_statements + [staging_allow_stmt, deny_non_recovery_stmt]

    # Verify invariants on the resulting policy before returning.
    out_by_sid = {s["Sid"]: s for s in result["Statement"]}
    for sid in STORY_4_0_REQUIRED_SIDS:
        if out_by_sid.get(sid) != existing_by_sid[sid]:
            raise CustodyError(f"Story 4.0 statement {sid} was not preserved verbatim")
    allow_actions = set(out_by_sid["StagingRecoveryAuthorityReadWriteNoDelete"]["Action"])
    for forbidden in FORBIDDEN_S3_ACTIONS_FOR_RECOVERY:
        if forbidden in allow_actions:
            raise CustodyError(f"forbidden action {forbidden} found in StagingRecoveryAuthorityReadWriteNoDelete")
    if f"{BUCKET}/*" in out_by_sid["StagingRecoveryAuthorityReadWriteNoDelete"]["Resource"]:
        raise CustodyError("StagingRecoveryAuthorityReadWriteNoDelete must not grant wildcard bucket access")
    if set(out_by_sid["DenyNonRecoveryAppsStagingStorage"]["Principal"]["SCW"]) != set(deny_principals):
        raise CustodyError("DenyNonRecoveryAppsStagingStorage must deny all non-owner non-recovery principals")

    return result


# ---------------------------------------------------------------------------
# Envelope encryption (KMS-wrapped DEK + AES-256-GCM + bound AAD)
# ---------------------------------------------------------------------------


def build_envelope_aad(
    *,
    cluster_uid: str,
    backing_device: str,
    luks_uuid: str,
    xfs_uuid: str,
    backup_version: str,
    bucket: str = BUCKET,
    object_key: str,
    recovery_authority: str = RECOVERY_AUTHORITY,
) -> dict[str, str]:
    return {
        "backingDevice": backing_device,
        "backupVersion": backup_version,
        "bucket": bucket,
        "clusterUid": cluster_uid,
        "luksUuid": luks_uuid,
        "objectKey": object_key,
        "recoveryAuthority": recovery_authority,
        "xfsUuid": xfs_uuid,
    }


def encrypt_envelope(
    plaintext: bytes,
    aad_dict: dict[str, str],
    kms_encrypt_fn: Callable[[str, bytes, bytes], str],
    kms_key_id: str,
    kms_region: str = REGION,
) -> dict[str, Any]:
    aad_bytes = canonical_json_bytes(aad_dict)
    dek = os.urandom(32)
    nonce = os.urandom(12)
    try:
        wrapped_dek_b64 = kms_encrypt_fn(kms_key_id, dek, aad_bytes)
        ciphertext = AESGCM(dek).encrypt(nonce, plaintext, aad_bytes)
    finally:
        dek = b"\x00" * len(dek)
    envelope = {
        "schemaVersion": 1,
        "kind": "hexalith-staging-custody-envelope-v1",
        "algorithm": "AES-256-GCM",
        "kmsKeyId": kms_key_id,
        "kmsRegion": kms_region,
        "aad": copy.deepcopy(aad_dict),
        "aadSha256": sha256_bytes(aad_bytes),
        "nonceB64": base64.b64encode(nonce).decode("ascii"),
        "wrappedDekB64": wrapped_dek_b64,
        "ciphertextB64": base64.b64encode(ciphertext).decode("ascii"),
        "plaintextByteLength": len(plaintext),
        "plaintextSha256": sha256_bytes(plaintext),
        "ciphertextSha256": sha256_bytes(ciphertext),
    }
    return envelope


def decrypt_envelope(
    envelope: dict[str, Any],
    expected_aad_dict: dict[str, str],
    kms_decrypt_fn: Callable[[str, str, bytes], bytes],
) -> bytes:
    if envelope.get("algorithm") != "AES-256-GCM":
        raise CustodyError(f"unsupported envelope algorithm: {envelope.get('algorithm')!r}")
    if envelope.get("aad") != expected_aad_dict:
        raise CustodyError("envelope AAD does not match expected target/device/volume binding")
    aad_bytes = canonical_json_bytes(expected_aad_dict)
    if envelope.get("aadSha256") != sha256_bytes(aad_bytes):
        raise CustodyError("envelope aadSha256 mismatch")

    nonce = base64.b64decode(envelope["nonceB64"])
    ciphertext = base64.b64decode(envelope["ciphertextB64"])
    if sha256_bytes(ciphertext) != envelope.get("ciphertextSha256"):
        raise CustodyError("envelope ciphertextSha256 mismatch")

    dek = kms_decrypt_fn(envelope["kmsKeyId"], envelope["wrappedDekB64"], aad_bytes)
    try:
        if len(dek) != 32:
            raise CustodyError(f"unwrapped DEK has invalid length {len(dek)}")
        try:
            plaintext = AESGCM(dek).decrypt(nonce, ciphertext, aad_bytes)
        except InvalidTag as exc:
            raise CustodyError("AES-256-GCM authentication tag verification failed") from exc
    finally:
        dek = b"\x00" * len(dek)

    if sha256_bytes(plaintext) != envelope.get("plaintextSha256"):
        raise CustodyError("decrypted plaintext SHA-256 does not match envelope baseline")
    return plaintext


# ---------------------------------------------------------------------------
# Subcommand 1: preflight-readonly
# ---------------------------------------------------------------------------


def _parse_xml_text(root: ET.Element, tag_suffix: str) -> str | None:
    for elem in root.iter():
        if elem.tag.endswith(tag_suffix):
            return elem.text
    return None


def run_preflight_readonly(
    admin_env_path: pathlib.Path,
    api_endpoint: str = SCW_API_ENDPOINT,
    s3_endpoint: str = S3_ENDPOINT,
) -> tuple[dict[str, Any], tuple[str, ...]]:
    env = load_env_file(admin_env_path)
    access_key = env.get("SCW_ACCESS_KEY", "")
    secret_key = env.get("SCW_SECRET_KEY", "")
    if not access_key or not secret_key:
        raise CustodyError(f"admin env must define SCW_ACCESS_KEY and SCW_SECRET_KEY: {admin_env_path}")
    forbidden = (access_key, secret_key)

    observed_at = iso_utc(utc_now())

    # 1. Scaleway project hexalith-recovery
    st_proj, proj_doc = scw_api_request(
        "GET", api_endpoint, f"/account/v3/projects/{PROJECT_ID}", secret_key, read_only=True
    )
    if st_proj != 200:
        raise CustodyError(f"failed GET project {PROJECT_ID}: HTTP {st_proj}")
    org_id = proj_doc.get("organization_id")
    if not org_id:
        raise CustodyError("project response missing organization_id")

    # 2. IAM applications (sanitized metadata only)
    st_apps, apps_doc = scw_api_request(
        "GET",
        api_endpoint,
        f"/iam/v1alpha1/applications?organization_id={urllib.parse.quote(org_id)}&page_size=100",
        secret_key,
        read_only=True,
    )
    if st_apps != 200:
        raise CustodyError(f"failed GET IAM applications: HTTP {st_apps}")
    raw_apps = apps_doc.get("applications", [])
    apps_sanitized = [
        {
            "createdAt": app.get("created_at"),
            "description": app.get("description"),
            "editable": app.get("editable"),
            "id": app.get("id"),
            "name": app.get("name"),
            "nbApiKeys": app.get("nb_api_keys"),
        }
        for app in sorted(raw_apps, key=lambda item: (str(item.get("name", "")), str(item.get("id", ""))))
    ]
    app_by_name = {a["name"]: a for a in apps_sanitized}

    # 3. IAM policies (sanitized metadata only)
    st_pols, pols_doc = scw_api_request(
        "GET",
        api_endpoint,
        f"/iam/v1alpha1/policies?organization_id={urllib.parse.quote(org_id)}&page_size=100",
        secret_key,
        read_only=True,
    )
    if st_pols != 200:
        raise CustodyError(f"failed GET IAM policies: HTTP {st_pols}")
    policies_sanitized = [
        {
            "applicationId": pol.get("application_id"),
            "createdAt": pol.get("created_at"),
            "editable": pol.get("editable"),
            "groupId": pol.get("group_id"),
            "id": pol.get("id"),
            "name": pol.get("name"),
            "nbRules": pol.get("nb_rules"),
            "noPrincipal": pol.get("no_principal"),
            "userId": pol.get("user_id"),
        }
        for pol in sorted(
            pols_doc.get("policies", []),
            key=lambda item: (str(item.get("name", "")), str(item.get("id", ""))),
        )
    ]

    # 4. KMS keys in fr-par for project hexalith-recovery
    st_kms, kms_doc = scw_api_request(
        "GET",
        api_endpoint,
        f"/key-manager/v1alpha1/regions/{REGION}/keys?project_id={PROJECT_ID}&page_size=100",
        secret_key,
        read_only=True,
    )
    kms_keys_sanitized = []
    if st_kms == 200:
        for k in sorted(kms_doc.get("keys", []), key=lambda item: str(item.get("name", ""))):
            kms_keys_sanitized.append(
                {
                    "createdAt": k.get("created_at"),
                    "id": k.get("id"),
                    "locked": k.get("locked"),
                    "name": k.get("name"),
                    "origin": k.get("origin"),
                    "projectId": k.get("project_id"),
                    "protected": k.get("protected"),
                    "region": k.get("region"),
                    "state": k.get("state"),
                    "usage": k.get("usage"),
                }
            )

    # 5. Audit Trail status in fr-par
    st_at_prod, at_prod_doc = scw_api_request(
        "GET",
        api_endpoint,
        f"/audit-trail/v1alpha1/regions/{REGION}/products?organization_id={urllib.parse.quote(org_id)}",
        secret_key,
        read_only=True,
    )
    st_at_ev, at_ev_doc = scw_api_request(
        "GET",
        api_endpoint,
        f"/audit-trail/v1alpha1/regions/{REGION}/events?organization_id={urllib.parse.quote(org_id)}&page_size=5",
        secret_key,
        read_only=True,
    )
    audit_events_sample = []
    if st_at_ev == 200:
        for ev in at_ev_doc.get("events", [])[:5]:
            audit_events_sample.append(
                {
                    "id": ev.get("id"),
                    "methodName": ev.get("method_name"),
                    "productName": ev.get("product_name"),
                    "recordedAt": ev.get("recorded_at"),
                    "statusCode": ev.get("status_code"),
                }
            )

    # 6. S3 bucket HEAD, versioning, Object Lock, bucket policy, staging-storage/ prefix
    st_head, _, _ = s3_request("HEAD", s3_endpoint, BUCKET, "", access_key, secret_key, read_only=True)
    st_ver, _, ver_body = s3_request(
        "GET", s3_endpoint, BUCKET, "", access_key, secret_key, query="versioning", read_only=True
    )
    versioning_status = None
    if st_ver == 200 and ver_body:
        versioning_status = _parse_xml_text(ET.fromstring(ver_body), "Status")

    st_lock, _, lock_body = s3_request(
        "GET", s3_endpoint, BUCKET, "", access_key, secret_key, query="object-lock", read_only=True
    )
    object_lock_info: dict[str, Any] = {"httpStatus": st_lock}
    if st_lock == 200 and lock_body:
        lock_root = ET.fromstring(lock_body)
        object_lock_info["enabled"] = _parse_xml_text(lock_root, "ObjectLockEnabled")
        object_lock_info["defaultMode"] = _parse_xml_text(lock_root, "Mode")
        days_text = _parse_xml_text(lock_root, "Days")
        object_lock_info["defaultDays"] = int(days_text) if days_text and days_text.isdigit() else days_text

    st_bpol, _, bpol_body = s3_request(
        "GET", s3_endpoint, BUCKET, "", access_key, secret_key, query="policy", read_only=True
    )
    bucket_policy_doc = json.loads(bpol_body.decode("utf-8")) if st_bpol == 200 and bpol_body else None
    bucket_policy_sha = sha256_bytes(bpol_body) if st_bpol == 200 and bpol_body else None

    st_list, _, list_body = s3_request(
        "GET",
        s3_endpoint,
        BUCKET,
        "",
        access_key,
        secret_key,
        query=f"list-type=2&prefix={urllib.parse.quote(STAGING_PREFIX, safe='')}&max-keys=10",
        read_only=True,
    )
    staging_keys: list[str] = []
    if st_list == 200 and list_body:
        list_root = ET.fromstring(list_body)
        for elem in list_root.iter():
            if elem.tag.endswith("Key") and elem.text:
                staging_keys.append(elem.text)

    non_recovery_resolved = {
        name: (app_by_name[name]["id"] if name in app_by_name else None)
        for name in NON_RECOVERY_APP_NAMES
    }

    receipt = {
        "kind": "story-4.14-scaleway-custody-preflight-readonly-v1",
        "observedAtUtc": observed_at,
        "readOnly": True,
        "cloudMutationPerformed": False,
        "kubernetesContacted": False,
        "node1Contacted": False,
        "approvalGranted": False,
        "liveAcceptance": False,
        "stage1Released": False,
        "scaleway": {
            "organizationId": org_id,
            "project": {
                "createdAt": proj_doc.get("created_at"),
                "id": proj_doc.get("id"),
                "name": proj_doc.get("name"),
            },
            "region": REGION,
            "iam": {
                "applicationCount": len(apps_sanitized),
                "applications": apps_sanitized,
                "policyCount": len(policies_sanitized),
                "policies": policies_sanitized,
                "stagingRecoveryAppPresent": RECOVERY_APP_NAME in app_by_name,
                "stagingRecoveryAppId": app_by_name.get(RECOVERY_APP_NAME, {}).get("id"),
                "nonRecoveryApplicationIds": non_recovery_resolved,
                "allSevenNonRecoveryAppsFound": all(non_recovery_resolved.values()),
            },
            "kms": {
                "httpStatus": st_kms,
                "region": REGION,
                "keyCount": len(kms_keys_sanitized),
                "keys": kms_keys_sanitized,
                "stagingRecoveryKeyPresent": any(k["name"] == KMS_KEY_NAME for k in kms_keys_sanitized),
            },
            "s3": {
                "bucket": BUCKET,
                "endpoint": s3_endpoint,
                "headHttpStatus": st_head,
                "versioningHttpStatus": st_ver,
                "versioningStatus": versioning_status,
                "objectLock": object_lock_info,
                "bucketPolicyHttpStatus": st_bpol,
                "bucketPolicySha256": bucket_policy_sha,
                "bucketPolicyStatementSids": [
                    s.get("Sid") for s in (bucket_policy_doc or {}).get("Statement", []) if isinstance(s, dict)
                ],
                "bucketPolicy": bucket_policy_doc,
                "stagingPrefix": STAGING_PREFIX,
                "stagingPrefixListHttpStatus": st_list,
                "stagingPrefixEmpty": len(staging_keys) == 0,
                "stagingPrefixKeys": staging_keys,
            },
            "auditTrail": {
                "region": REGION,
                "productsHttpStatus": st_at_prod,
                "productsCount": len(at_prod_doc.get("products", [])) if st_at_prod == 200 else None,
                "eventsHttpStatus": st_at_ev,
                "recentEventsAvailable": st_at_ev == 200 and len(audit_events_sample) > 0,
                "recentEventsSample": audit_events_sample,
            },
        },
    }
    return receipt, forbidden


# ---------------------------------------------------------------------------
# Local loopback mock Scaleway KMS + S3 Object Lock + Audit Trail server
# ---------------------------------------------------------------------------


class _MockScalewayState:
    """In-memory policy-enforcing Scaleway KMS + Object Lock S3 + Audit Trail backend."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.owner_user_id = "31877e57-5937-4688-b018-a741852bf03f"
        self.validator_user_id = "97a06b64-82d5-47bc-8642-06f84b86db99"
        self.recovery_app_id = "11111111-1111-4111-8111-111111111111"
        self.non_recovery_app_ids = {
            name: f"22222222-2222-4222-8222-{idx:012d}"
            for idx, name in enumerate(NON_RECOVERY_APP_NAMES, start=1)
        }
        # Map access_key / auth_token -> principal metadata
        self.principals: dict[str, dict[str, Any]] = {}
        self.creds_by_name: dict[str, tuple[str, str]] = {}

        def _reg(name: str, scw_principal: str, iam_perms: tuple[str, ...]) -> None:
            ak = f"LOCALMOCKAK{len(self.principals) + 1:09d}"
            sk = f"local-mock-sk-{name}-{secrets.token_hex(12)}"
            self.principals[ak] = {
                "name": name,
                "scwPrincipal": scw_principal,
                "secretKey": sk,
                "iamPermissions": set(iam_perms),
            }
            self.principals[sk] = self.principals[ak]
            self.creds_by_name[name] = (ak, sk)

        _reg(RECOVERY_APP_NAME, f"application_id:{self.recovery_app_id}", ALLOWED_IAM_PERMISSIONS)
        for name, app_id in self.non_recovery_app_ids.items():
            perms = (
                ("ObjectStorageBucketsRead", "ObjectStorageObjectsRead", "ObjectStorageObjectsWrite")
                if name == "hexalith-recovery-writer"
                else ("ObjectStorageBucketsRead", "ObjectStorageObjectsRead")
            )
            _reg(name, f"application_id:{app_id}", perms)
        _reg(
            "hexalith-recovery-validator-user",
            f"user_id:{self.validator_user_id}",
            ("ObjectStorageBucketsRead", "ObjectStorageObjectsRead"),
        )
        for k8s_name in (
            "hexalith-admin-jpiquot-20261206",
            "node1-host",
            "hexalith-staging-shared-20261212",
            "hexalith-staging-env-20261212",
            "hexalith-staging-app-20261212",
            "hexalith-staging-observer-20261212",
        ):
            _reg(k8s_name, f"external:{k8s_name}", ())

        base_policy = {
            "Version": "2023-04-17",
            "Id": "hexalith-recovery-points-story-4-0",
            "Statement": [
                {
                    "Sid": "OwnerAdministration",
                    "Effect": "Allow",
                    "Principal": {"SCW": f"user_id:{self.owner_user_id}"},
                    "Action": "s3:*",
                    "Resource": [BUCKET, f"{BUCKET}/*"],
                },
                {
                    "Sid": "BackupWriterNoDelete",
                    "Effect": "Allow",
                    "Principal": {"SCW": f"application_id:{self.non_recovery_app_ids['hexalith-recovery-writer']}"},
                    "Action": list(RECOVERY_S3_ACTIONS),
                    "Resource": [BUCKET, f"{BUCKET}/*"],
                },
                {
                    "Sid": "IndependentValidatorReadOnly",
                    "Effect": "Allow",
                    "Principal": {
                        "SCW": [
                            f"application_id:{self.non_recovery_app_ids['hexalith-recovery-validator']}",
                            f"user_id:{self.validator_user_id}",
                        ]
                    },
                    "Action": [
                        "s3:ListBucket",
                        "s3:ListBucketVersions",
                        "s3:GetObject",
                        "s3:GetObjectVersion",
                        "s3:GetObjectRetention",
                    ],
                    "Resource": [BUCKET, f"{BUCKET}/*"],
                },
            ],
        }
        self.bucket_policy = build_bucket_policy(base_policy, self.recovery_app_id, self.non_recovery_app_ids)
        self.kms_key_id = "33333333-3333-4333-8333-333333333333"
        self.kms_kek = os.urandom(32)
        self.kms_protected = True
        self.objects: dict[tuple[str, str], dict[str, Any]] = {}
        self.latest_version: dict[str, str] = {}
        self.version_seq = 1000
        self.audit_events: list[dict[str, Any]] = []

    def record_audit(self, product: str, method_name: str, actor: str, status_code: int, resource: str) -> None:
        self.audit_events.append(
            {
                "id": f"evt-{len(self.audit_events) + 1:04d}",
                "recordedAt": iso_utc(utc_now()),
                "productName": product,
                "methodName": method_name,
                "actor": actor,
                "statusCode": status_code,
                "resource": resource,
            }
        )

    def _matches_resource(self, pattern: str, target: str) -> bool:
        if pattern == target:
            return True
        if pattern.endswith("/*"):
            prefix = pattern[:-1]
            return target.startswith(prefix)
        return False

    def _matches_action(self, pattern: str, action: str) -> bool:
        return pattern == "s3:*" or pattern == action

    def evaluate_s3_access(self, principal: dict[str, Any], action: str, resource: str) -> tuple[bool, str]:
        iam_needed = {
            "s3:GetObject": "ObjectStorageObjectsRead",
            "s3:GetObjectVersion": "ObjectStorageObjectsRead",
            "s3:GetObjectRetention": "ObjectStorageObjectsRead",
            "s3:PutObject": "ObjectStorageObjectsWrite",
            "s3:PutObjectRetention": "ObjectStorageObjectsWrite",
            "s3:ListBucket": "ObjectStorageBucketsRead",
            "s3:DeleteObject": "ObjectStorageObjectsDelete",
            "s3:DeleteObjectVersion": "ObjectStorageObjectsDelete",
            "s3:PutBucketPolicy": "ObjectStorageFullAccess",
            "s3:DeleteBucketPolicy": "ObjectStorageFullAccess",
        }.get(action, "ObjectStorageFullAccess")
        if iam_needed not in principal["iamPermissions"]:
            return False, f"IAM missing {iam_needed}"

        scw_id = principal["scwPrincipal"]
        allowed = False
        for stmt in self.bucket_policy["Statement"]:
            principals_list = stmt.get("Principal", {}).get("SCW", [])
            if isinstance(principals_list, str):
                principals_list = [principals_list]
            if scw_id not in principals_list:
                continue
            actions_list = stmt.get("Action", [])
            if isinstance(actions_list, str):
                actions_list = [actions_list]
            if not any(self._matches_action(a, action) for a in actions_list):
                continue
            if not any(self._matches_resource(r, resource) for r in stmt.get("Resource", [])):
                continue
            if stmt["Effect"] == "Deny":
                return False, f"explicit bucket policy Deny ({stmt['Sid']})"
            if stmt["Effect"] == "Allow":
                allowed = True
        if not allowed:
            return False, "no matching bucket policy Allow"
        return True, "allowed"


def _make_mock_handler(state: _MockScalewayState):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, code: int, obj: dict[str, Any]) -> None:
            raw = json.dumps(obj).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _send_bytes(self, code: int, body: bytes, headers: dict[str, str] | None = None) -> None:
            self.send_response(code)
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _auth_scw_api(self) -> dict[str, Any] | None:
            token = self.headers.get("X-Auth-Token", "")
            return state.principals.get(token)

        def _auth_s3(self, body: bytes) -> dict[str, Any] | None:
            auth = self.headers.get("Authorization", "")
            match = re.search(r"Credential=([^/]+)/(\d{8})/([^/]+)/s3/aws4_request,\s*SignedHeaders=([^,]+),\s*Signature=([0-9a-f]+)", auth)
            if not match:
                return None
            ak, date_stamp, region, signed_hdrs_str, sig = match.groups()
            principal = state.principals.get(ak)
            if not principal:
                return None
            parsed = urllib.parse.urlsplit(self.path)
            signed_keys = signed_hdrs_str.split(";")
            hdr_map = {k.lower(): v.strip() for k, v in self.headers.items()}
            hdr_map["host"] = self.headers.get("Host", "")
            canonical_headers = "".join(f"{k}:{hdr_map.get(k, '')}\n" for k in signed_keys)
            payload_sha = hdr_map.get("x-amz-content-sha256", sha256_bytes(body))
            canonical_request = "\n".join(
                [
                    self.command,
                    parsed.path,
                    _canonical_query(parsed.query),
                    canonical_headers,
                    signed_hdrs_str,
                    payload_sha,
                ]
            )
            amz_date = hdr_map.get("x-amz-date", "")
            credential_scope = f"{date_stamp}/{region}/s3/aws4_request"
            string_to_sign = "\n".join(
                [
                    "AWS4-HMAC-SHA256",
                    amz_date,
                    credential_scope,
                    sha256_bytes(canonical_request.encode("utf-8")),
                ]
            )
            k_date = _hmac_sha256(("AWS4" + principal["secretKey"]).encode("utf-8"), date_stamp)
            k_region = _hmac_sha256(k_date, region)
            k_service = _hmac_sha256(k_region, "s3")
            k_signing = _hmac_sha256(k_service, "aws4_request")
            expected_sig = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(expected_sig, sig):
                return None
            return principal

        def _handle(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length) if length > 0 else b""
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)

            with state.lock:
                # 1. Scaleway Audit Trail API
                if path.startswith(f"/audit-trail/v1alpha1/regions/{REGION}/"):
                    principal = self._auth_scw_api()
                    actor = principal["name"] if principal else "anonymous"
                    if self.command == "GET" and path.endswith("/events"):
                        state.record_audit("audit-trail", "ListEvents", actor, 200, path)
                        self._send_json(200, {"events": list(state.audit_events)})
                        return
                    state.record_audit("audit-trail", f"{self.command}AuditTrail", actor, 403, path)
                    self._send_json(403, {"error": "AuditTrailWriteForbidden"})
                    return

                # 2. Scaleway KMS API
                kms_prefix = f"/key-manager/v1alpha1/regions/{REGION}/keys/{state.kms_key_id}"
                if path.startswith(kms_prefix):
                    principal = self._auth_scw_api()
                    actor = principal["name"] if principal else "anonymous"
                    if not principal:
                        state.record_audit("key-manager", self.command, actor, 403, path)
                        self._send_json(403, {"error": "Unauthorized"})
                        return
                    if self.command == "POST" and path == f"{kms_prefix}/encrypt":
                        if "KeyManagerKeyEncrypt" not in principal["iamPermissions"]:
                            state.record_audit("key-manager", "Encrypt", actor, 403, path)
                            self._send_json(403, {"error": "KeyManagerKeyEncryptDenied"})
                            return
                        req = json.loads(body.decode("utf-8"))
                        pt = base64.b64decode(req["plaintext"])
                        aad = base64.b64decode(req.get("associated_data", ""))
                        nonce = os.urandom(12)
                        ct = AESGCM(state.kms_kek).encrypt(nonce, pt, aad)
                        wrapped = base64.b64encode(nonce + ct).decode("ascii")
                        state.record_audit("key-manager", "Encrypt", actor, 200, path)
                        self._send_json(200, {"key_id": state.kms_key_id, "ciphertext": wrapped})
                        return
                    if self.command == "POST" and path == f"{kms_prefix}/decrypt":
                        if "KeyManagerKeyDecrypt" not in principal["iamPermissions"]:
                            state.record_audit("key-manager", "Decrypt", actor, 403, path)
                            self._send_json(403, {"error": "KeyManagerKeyDecryptDenied"})
                            return
                        req = json.loads(body.decode("utf-8"))
                        raw_blob = base64.b64decode(req["ciphertext"])
                        aad = base64.b64decode(req.get("associated_data", ""))
                        try:
                            pt = AESGCM(state.kms_kek).decrypt(raw_blob[:12], raw_blob[12:], aad)
                        except InvalidTag:
                            state.record_audit("key-manager", "Decrypt", actor, 400, path)
                            self._send_json(400, {"error": "InvalidCiphertextOrAAD"})
                            return
                        state.record_audit("key-manager", "Decrypt", actor, 200, path)
                        self._send_json(200, {"key_id": state.kms_key_id, "plaintext": base64.b64encode(pt).decode("ascii")})
                        return
                    # DELETE key or unprotect key -> always 403 (protected + no IAM permission)
                    state.record_audit("key-manager", f"{self.command}:{path.rsplit('/', 1)[-1]}", actor, 403, path)
                    self._send_json(403, {"error": "KeyProtectedAndMutationDenied"})
                    return

                # 3. Scaleway S3 Object Lock API
                if path.startswith(f"/{BUCKET}"):
                    principal = self._auth_s3(body)
                    actor = principal["name"] if principal else "anonymous"
                    if not principal:
                        state.record_audit("object-storage", self.command, actor, 403, path)
                        self._send_bytes(403, b"<Error><Code>AccessDenied</Code></Error>")
                        return

                    rel_key = path[len(f"/{BUCKET}"):].lstrip("/")
                    resource = f"{BUCKET}/{rel_key}" if rel_key else BUCKET

                    # Bucket policy mutation
                    if not rel_key and "policy" in qs:
                        action = "s3:PutBucketPolicy" if self.command == "PUT" else "s3:DeleteBucketPolicy"
                        ok, reason = state.evaluate_s3_access(principal, action, BUCKET)
                        state.record_audit("object-storage", action, actor, 200 if ok else 403, BUCKET)
                        if not ok:
                            self._send_bytes(403, f"<Error><Code>AccessDenied</Code><Message>{reason}</Message></Error>".encode())
                            return
                        self._send_bytes(204, b"")
                        return

                    # Retention modification
                    if rel_key and "retention" in qs and self.command == "PUT":
                        ver_id = (qs.get("versionId") or [state.latest_version.get(rel_key, "")])[0]
                        obj = state.objects.get((rel_key, ver_id))
                        if obj and obj["lockMode"] == "COMPLIANCE":
                            state.record_audit("object-storage", "PutObjectRetention", actor, 403, resource)
                            self._send_bytes(403, b"<Error><Code>AccessDenied</Code><Message>ComplianceRetentionImmutable</Message></Error>")
                            return
                        state.record_audit("object-storage", "PutObjectRetention", actor, 403, resource)
                        self._send_bytes(403, b"<Error><Code>AccessDenied</Code></Error>")
                        return

                    # Object PUT
                    if rel_key and self.command == "PUT":
                        ok, reason = state.evaluate_s3_access(principal, "s3:PutObject", resource)
                        if not ok:
                            state.record_audit("object-storage", "PutObject", actor, 403, resource)
                            self._send_bytes(403, f"<Error><Code>AccessDenied</Code><Message>{reason}</Message></Error>".encode())
                            return
                        lock_mode = self.headers.get("x-amz-object-lock-mode", "")
                        retain_until = self.headers.get("x-amz-object-lock-retain-until-date", "")
                        if lock_mode != "COMPLIANCE" or not retain_until:
                            state.record_audit("object-storage", "PutObject", actor, 400, resource)
                            self._send_bytes(400, b"<Error><Code>InvalidRequest</Code><Message>ComplianceLockRequired</Message></Error>")
                            return
                        state.version_seq += 1
                        ver_id = f"v{state.version_seq}"
                        state.objects[(rel_key, ver_id)] = {
                            "body": body,
                            "lockMode": lock_mode,
                            "retainUntil": retain_until,
                            "sse": self.headers.get("x-amz-server-side-encryption", "AES256"),
                            "sha256": sha256_bytes(body),
                        }
                        state.latest_version[rel_key] = ver_id
                        state.record_audit("object-storage", "PutObject", actor, 200, f"{resource}?versionId={ver_id}")
                        self._send_bytes(200, b"", {"x-amz-version-id": ver_id})
                        return

                    # Object HEAD / GET
                    if rel_key and self.command in ("GET", "HEAD"):
                        action = "s3:GetObjectVersion" if "versionId" in qs else "s3:GetObject"
                        ok, reason = state.evaluate_s3_access(principal, action, resource)
                        if not ok:
                            state.record_audit("object-storage", action, actor, 403, resource)
                            self._send_bytes(403, f"<Error><Code>AccessDenied</Code><Message>{reason}</Message></Error>".encode())
                            return
                        ver_id = (qs.get("versionId") or [state.latest_version.get(rel_key, "")])[0]
                        obj = state.objects.get((rel_key, ver_id))
                        if not obj:
                            state.record_audit("object-storage", action, actor, 404, resource)
                            self._send_bytes(404, b"<Error><Code>NoSuchKey</Code></Error>")
                            return
                        state.record_audit("object-storage", action, actor, 200, f"{resource}?versionId={ver_id}")
                        self._send_bytes(
                            200,
                            obj["body"],
                            {
                                "x-amz-version-id": ver_id,
                                "x-amz-object-lock-mode": obj["lockMode"],
                                "x-amz-object-lock-retain-until-date": obj["retainUntil"],
                                "x-amz-server-side-encryption": obj["sse"],
                            },
                        )
                        return

                    # Object DELETE
                    if rel_key and self.command == "DELETE":
                        action = "s3:DeleteObjectVersion" if "versionId" in qs else "s3:DeleteObject"
                        ok, reason = state.evaluate_s3_access(principal, action, resource)
                        state.record_audit("object-storage", action, actor, 403, resource)
                        self._send_bytes(
                            403,
                            f"<Error><Code>AccessDenied</Code><Message>{reason if not ok else 'ComplianceLocked'}</Message></Error>".encode(),
                        )
                        return

                self._send_json(404, {"error": "NotFound"})

        do_GET = _handle
        do_HEAD = _handle
        do_PUT = _handle
        do_POST = _handle
        do_DELETE = _handle

    return Handler


# ---------------------------------------------------------------------------
# Subcommand 3: rehearse-local (100% offline/local loopback)
# ---------------------------------------------------------------------------


def run_rehearse_local() -> tuple[dict[str, Any], tuple[str, ...]]:
    state = _MockScalewayState()
    server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _make_mock_handler(state))
    server.daemon_threads = True
    port = server.server_address[1]
    base_url = f"http://127.0.0.1:{port}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    forbidden_secrets: list[str] = []
    for ak, sk in state.creds_by_name.values():
        forbidden_secrets.extend([ak, sk])

    try:
        rec_ak, rec_sk = state.creds_by_name[RECOVERY_APP_NAME]
        rehearsal_id = f"local-rehearsal-{utc_now().strftime('%Y%m%dt%H%M%Sz')}"
        object_key = f"{STAGING_PREFIX}{rehearsal_id}/staging-volume-recovery-envelope.json"
        backup_version = f"v1-{rehearsal_id}"

        synthetic_payload = json.dumps(
            {
                "kind": "synthetic-staging-luks-recovery-fixture-v1",
                "clusterUid": PINNED_CLUSTER_UID,
                "backingDevice": PINNED_BACKING_DEVICE,
                "luksUuid": PINNED_LUKS_UUID,
                "xfsUuid": PINNED_XFS_UUID,
                "syntheticHeaderChecksum": sha256_bytes(b"synthetic-luks2-header-fixture-only"),
                "note": "Offline local loopback rehearsal fixture only; zero real secrets or live volume bytes.",
            },
            sort_keys=True,
        ).encode("utf-8")
        expected_plaintext_sha = sha256_bytes(synthetic_payload)

        aad_dict = build_envelope_aad(
            cluster_uid=PINNED_CLUSTER_UID,
            backing_device=PINNED_BACKING_DEVICE,
            luks_uuid=PINNED_LUKS_UUID,
            xfs_uuid=PINNED_XFS_UUID,
            backup_version=backup_version,
            bucket=BUCKET,
            object_key=object_key,
            recovery_authority=RECOVERY_AUTHORITY,
        )

        def _kms_encrypt(key_id: str, dek: bytes, aad_bytes: bytes) -> str:
            st, resp = scw_api_request(
                "POST",
                base_url,
                f"/key-manager/v1alpha1/regions/{REGION}/keys/{key_id}/encrypt",
                rec_sk,
                {
                    "plaintext": base64.b64encode(dek).decode("ascii"),
                    "associated_data": base64.b64encode(aad_bytes).decode("ascii"),
                },
            )
            if st != 200 or "ciphertext" not in resp:
                raise CustodyError(f"KMS encrypt failed HTTP {st}: {resp}")
            return resp["ciphertext"]

        def _kms_decrypt(key_id: str, wrapped_b64: str, aad_bytes: bytes) -> bytes:
            st, resp = scw_api_request(
                "POST",
                base_url,
                f"/key-manager/v1alpha1/regions/{REGION}/keys/{key_id}/decrypt",
                rec_sk,
                {
                    "ciphertext": wrapped_b64,
                    "associated_data": base64.b64encode(aad_bytes).decode("ascii"),
                },
            )
            if st != 200 or "plaintext" not in resp:
                raise CustodyError(f"KMS decrypt failed HTTP {st}: {resp}")
            return base64.b64decode(resp["plaintext"])

        envelope = encrypt_envelope(synthetic_payload, aad_dict, _kms_encrypt, state.kms_key_id, REGION)
        envelope_bytes = (json.dumps(envelope, indent=2, sort_keys=True) + "\n").encode("utf-8")
        envelope_sha = sha256_bytes(envelope_bytes)
        content_md5 = base64.b64encode(hashlib.md5(envelope_bytes).digest()).decode("ascii")
        retain_until_dt = utc_now() + datetime.timedelta(days=RETENTION_DAYS, minutes=5)
        retain_until_iso = iso_utc(retain_until_dt)

        # Positive 1: Upload with 30-day COMPLIANCE Object Lock
        st_put, put_hdrs, _ = s3_request(
            "PUT",
            base_url,
            BUCKET,
            object_key,
            rec_ak,
            rec_sk,
            body=envelope_bytes,
            extra_headers={
                "Content-MD5": content_md5,
                "Content-Type": "application/json",
                "x-amz-object-lock-mode": "COMPLIANCE",
                "x-amz-object-lock-retain-until-date": retain_until_iso,
                "x-amz-server-side-encryption": "AES256",
            },
        )
        if st_put != 200:
            raise CustodyError(f"local S3 PUT failed HTTP {st_put}")
        version_id = put_hdrs.get("x-amz-version-id", "")
        if not version_id:
            raise CustodyError("local S3 PUT missing VersionId")

        # Positive 2: Exact VersionId HEAD + GET readback
        st_head, head_hdrs, _ = s3_request(
            "HEAD", base_url, BUCKET, object_key, rec_ak, rec_sk, query=f"versionId={version_id}"
        )
        st_get, get_hdrs, get_body = s3_request(
            "GET", base_url, BUCKET, object_key, rec_ak, rec_sk, query=f"versionId={version_id}"
        )
        if st_head != 200 or st_get != 200:
            raise CustodyError(f"exact VersionId readback failed HEAD={st_head} GET={st_get}")
        if head_hdrs.get("x-amz-object-lock-mode") != "COMPLIANCE":
            raise CustodyError("readback lock mode is not COMPLIANCE")
        observed_retain = parse_utc(head_hdrs.get("x-amz-object-lock-retain-until-date"), "retainUntil")
        if (observed_retain - utc_now()).total_seconds() < (RETENTION_DAYS * 86400 - 60):
            raise CustodyError("readback COMPLIANCE retention is under 30 days")
        if sha256_bytes(get_body) != envelope_sha:
            raise CustodyError("readback envelope SHA-256 mismatch")

        # Negative HTTP 403 / refusal matrix
        denial_matrix: list[dict[str, Any]] = []

        def _check_s3_denied(principal_name: str, category: str, method: str, key: str, query: str = "", body: bytes = b"") -> None:
            ak, sk = state.creds_by_name[principal_name]
            st, _, _ = s3_request(method, base_url, BUCKET, key, ak, sk, query=query, body=body)
            denial_matrix.append(
                {
                    "category": category,
                    "principal": principal_name,
                    "operation": f"S3 {method} /{BUCKET}/{key}" + (f"?{query}" if query else ""),
                    "httpStatus": st,
                    "denied": st == 403,
                }
            )

        def _check_api_denied(principal_name: str, category: str, method: str, path: str, body_obj: dict[str, Any] | None = None) -> None:
            _, sk = state.creds_by_name[principal_name]
            st, _ = scw_api_request(method, base_url, path, sk, body_obj)
            denial_matrix.append(
                {
                    "category": category,
                    "principal": principal_name,
                    "operation": f"SCW {method} {path}",
                    "httpStatus": st,
                    "denied": st == 403,
                }
            )

        # (a) Routine K8s Administrator
        _check_s3_denied("hexalith-admin-jpiquot-20261206", "routine-k8s-administrator", "GET", object_key, f"versionId={version_id}")
        _check_s3_denied("hexalith-admin-jpiquot-20261206", "routine-k8s-administrator", "PUT", f"{STAGING_PREFIX}unauth.json", body=b"{}")
        _check_api_denied(
            "hexalith-admin-jpiquot-20261206",
            "routine-k8s-administrator",
            "POST",
            f"/key-manager/v1alpha1/regions/{REGION}/keys/{state.kms_key_id}/decrypt",
            {"ciphertext": envelope["wrappedDekB64"], "associated_data": base64.b64encode(canonical_json_bytes(aad_dict)).decode("ascii")},
        )

        # (b) node1 / deploy / observer principals
        for p_name in (
            "node1-host",
            "hexalith-staging-shared-20261212",
            "hexalith-staging-env-20261212",
            "hexalith-staging-app-20261212",
            "hexalith-staging-observer-20261212",
        ):
            _check_s3_denied(p_name, "node-or-k8s-staging-principal", "GET", object_key, f"versionId={version_id}")
            _check_api_denied(
                p_name,
                "node-or-k8s-staging-principal",
                "POST",
                f"/key-manager/v1alpha1/regions/{REGION}/keys/{state.kms_key_id}/decrypt",
                {"ciphertext": envelope["wrappedDekB64"], "associated_data": base64.b64encode(canonical_json_bytes(aad_dict)).decode("ascii")},
            )

        # (c) All 7 non-recovery Scaleway IAM applications + non-owner validator user
        for app_name in (*NON_RECOVERY_APP_NAMES, "hexalith-recovery-validator-user"):
            cat = (
                "non-recovery-scaleway-iam-user"
                if app_name == "hexalith-recovery-validator-user"
                else "non-recovery-scaleway-iam-app"
            )
            _check_s3_denied(app_name, cat, "GET", object_key, f"versionId={version_id}")
            _check_s3_denied(app_name, cat, "PUT", f"{STAGING_PREFIX}denied-{app_name}.json", body=b"{}")
            _check_s3_denied(app_name, cat, "DELETE", object_key, f"versionId={version_id}")
            _check_api_denied(
                app_name,
                cat,
                "POST",
                f"/key-manager/v1alpha1/regions/{REGION}/keys/{state.kms_key_id}/decrypt",
                {"ciphertext": envelope["wrappedDekB64"], "associated_data": base64.b64encode(canonical_json_bytes(aad_dict)).decode("ascii")},
            )

        # (d) Self-deletion, retention-shortening, policy-tampering, KMS-delete/unprotect, Audit-Trail-tampering by recovery app
        short_retain_iso = iso_utc(utc_now() + datetime.timedelta(days=1))
        short_ret_xml = (
            f'<Retention xmlns="http://s3.amazonaws.com/doc/2006-03-01/">'
            f"<Mode>GOVERNANCE</Mode><RetainUntilDate>{short_retain_iso}</RetainUntilDate></Retention>"
        ).encode("utf-8")
        _check_s3_denied(RECOVERY_APP_NAME, "recovery-app-self-delete", "DELETE", object_key)
        _check_s3_denied(RECOVERY_APP_NAME, "recovery-app-self-delete-version", "DELETE", object_key, f"versionId={version_id}")
        _check_s3_denied(
            RECOVERY_APP_NAME,
            "recovery-app-retention-shorten",
            "PUT",
            object_key,
            f"retention&versionId={version_id}",
            short_ret_xml,
        )
        _check_s3_denied(RECOVERY_APP_NAME, "recovery-app-policy-tamper-put", "PUT", "", "policy", b"{}")
        _check_s3_denied(RECOVERY_APP_NAME, "recovery-app-policy-tamper-delete", "DELETE", "", "policy")
        _check_api_denied(RECOVERY_APP_NAME, "recovery-app-kms-delete", "DELETE", f"/key-manager/v1alpha1/regions/{REGION}/keys/{state.kms_key_id}")
        _check_api_denied(RECOVERY_APP_NAME, "recovery-app-kms-unprotect", "POST", f"/key-manager/v1alpha1/regions/{REGION}/keys/{state.kms_key_id}/unprotect", {})
        _check_api_denied(
            RECOVERY_APP_NAME,
            "recovery-app-audit-trail-tamper",
            "POST",
            f"/audit-trail/v1alpha1/regions/{REGION}/export-jobs",
            {"organization_id": ORGANIZATION_ID, "name": "s414-denied-probe"},
        )

        if not all(row["denied"] for row in denial_matrix):
            failed = [r for r in denial_matrix if not r["denied"]]
            raise CustodyError(f"negative denial matrix had unexpected non-403 results: {failed}")

        # Fenced restore verification (original node and routine Administrator unavailable)
        downloaded_envelope = json.loads(get_body.decode("utf-8"))
        restored_plaintext = decrypt_envelope(downloaded_envelope, aad_dict, _kms_decrypt)
        restored_sha = sha256_bytes(restored_plaintext)
        if restored_sha != expected_plaintext_sha:
            raise CustodyError("fenced restore plaintext SHA-256 mismatch")

        # Tamper checks (ciphertext & AAD must both fail closed)
        tampered_ct = copy.deepcopy(downloaded_envelope)
        raw_ct = bytearray(base64.b64decode(tampered_ct["ciphertextB64"]))
        raw_ct[0] ^= 0xFF
        tampered_ct["ciphertextB64"] = base64.b64encode(bytes(raw_ct)).decode("ascii")
        tampered_ct["ciphertextSha256"] = sha256_bytes(bytes(raw_ct))
        ciphertext_tamper_refused = False
        try:
            decrypt_envelope(tampered_ct, aad_dict, _kms_decrypt)
        except CustodyError:
            ciphertext_tamper_refused = True

        wrong_aad = copy.deepcopy(aad_dict)
        wrong_aad["clusterUid"] = "00000000-0000-4000-8000-000000000000"
        aad_tamper_refused = False
        try:
            decrypt_envelope(downloaded_envelope, wrong_aad, _kms_decrypt)
        except CustodyError:
            aad_tamper_refused = True

        if not (ciphertext_tamper_refused and aad_tamper_refused):
            raise CustodyError("tamper refusal checks failed")

        # Fetch local mock Audit Trail events
        st_audit, audit_doc = scw_api_request(
            "GET", base_url, f"/audit-trail/v1alpha1/regions/{REGION}/events", rec_sk
        )
        if st_audit != 200:
            raise CustodyError(f"local Audit Trail query failed HTTP {st_audit}")

        receipt = {
            "kind": "story-4.14-staging-custody-local-rehearsal-v1",
            "rehearsalId": rehearsal_id,
            "completedAtUtc": iso_utc(utc_now()),
            "localLoopbackMockOnly": True,
            "liveCloudContacted": False,
            "liveClusterContacted": False,
            "node1Contacted": False,
            "liveClusterFenced": True,
            "originalNodeUnavailable": True,
            "routineAdministratorUnavailable": True,
            "approvalGranted": False,
            "liveAcceptance": False,
            "stage1Released": False,
            "targetBindings": {
                "clusterUid": PINNED_CLUSTER_UID,
                "backingDevice": PINNED_BACKING_DEVICE,
                "luksUuid": PINNED_LUKS_UUID,
                "xfsUuid": PINNED_XFS_UUID,
                "bucket": BUCKET,
                "region": REGION,
                "recoveryAuthority": RECOVERY_AUTHORITY,
                "kmsKeyId": state.kms_key_id,
                "kmsKeyProtected": state.kms_protected,
            },
            "envelopeEncryption": {
                "algorithm": "AES-256-GCM",
                "kmsWrappedDek": True,
                "aadBoundFields": sorted(aad_dict.keys()),
                "aadSha256": envelope["aadSha256"],
                "expectedPlaintextSha256": expected_plaintext_sha,
                "envelopeSha256": envelope_sha,
                "ciphertextTamperRefused": ciphertext_tamper_refused,
                "aadTamperRefused": aad_tamper_refused,
            },
            "objectLockUploadAndReadback": {
                "objectKey": object_key,
                "versionId": version_id,
                "lockMode": head_hdrs.get("x-amz-object-lock-mode"),
                "retainUntilUtc": head_hdrs.get("x-amz-object-lock-retain-until-date"),
                "serverSideEncryption": head_hdrs.get("x-amz-server-side-encryption"),
                "readbackSha256Matched": True,
            },
            "negativeDenialMatrix": {
                "totalChecks": len(denial_matrix),
                "deniedCount": sum(1 for r in denial_matrix if r["denied"]),
                "allDeniedWith403": all(r["denied"] for r in denial_matrix),
                "checks": denial_matrix,
            },
            "fencedRestoreVerification": {
                "liveClusterFenced": True,
                "restoredByPrincipal": RECOVERY_AUTHORITY,
                "restoredVersionId": version_id,
                "restoredPlaintextSha256": restored_sha,
                "integrityBaselineMatched": restored_sha == expected_plaintext_sha,
            },
            "bucketPolicyInvariants": {
                "story40StatementsPreservedVerbatim": list(STORY_4_0_REQUIRED_SIDS),
                "addedStatements": [
                    "StagingRecoveryAuthorityReadWriteNoDelete",
                    "DenyNonRecoveryAppsStagingStorage",
                ],
                "deniedNonRecoveryAppCount": len(NON_RECOVERY_APP_NAMES),
                "deniedNonOwnerPrincipalCount": len(
                    next(
                        s["Principal"]["SCW"]
                        for s in state.bucket_policy["Statement"]
                        if s["Sid"] == "DenyNonRecoveryAppsStagingStorage"
                    )
                ),
            },
            "auditTrailCapture": {
                "eventCount": len(audit_doc.get("events", [])),
                "sampleEvents": audit_doc.get("events", [])[:8],
            },
        }
        return receipt, tuple(forbidden_secrets)
    finally:
        server.shutdown()
        server.server_close()


# ---------------------------------------------------------------------------
# Subcommand 4: execute-authorized (fail-closed signed live executor)
# ---------------------------------------------------------------------------


def _extract_s3_keys(env: dict[str, str]) -> tuple[str, str]:
    ak = env.get("AWS_ACCESS_KEY_ID") or env.get("SCW_ACCESS_KEY") or ""
    sk = env.get("AWS_SECRET_ACCESS_KEY") or env.get("SCW_SECRET_KEY") or ""
    return ak, sk


def _verify_file_digest_ref(repo_root: pathlib.Path, ref: Any, label: str) -> pathlib.Path:
    if not isinstance(ref, dict):
        raise CustodyError(f"{label} must be an object with path and sha256")
    rel = ref.get("path")
    expected_sha = ref.get("sha256")
    if not isinstance(rel, str) or not rel or not isinstance(expected_sha, str) or len(expected_sha) != 64:
        raise CustodyError(f"{label} missing valid path or sha256")
    raw_candidate = repo_root / rel
    if raw_candidate.is_symlink():
        raise CustodyError(f"{label} file is a symlink: {rel}")
    candidate = raw_candidate.resolve()
    root_resolved = repo_root.resolve()
    if root_resolved not in candidate.parents:
        raise CustodyError(f"{label} path escapes repository root: {rel}")
    if not candidate.is_file():
        raise CustodyError(f"{label} file missing: {rel}")
    if sha256_file(candidate) != expected_sha:
        raise CustodyError(f"{label} sha256 mismatch for {rel}")
    return candidate


def verify_signed_authorization(
    auth_dir: pathlib.Path,
    now: datetime.datetime | None = None,
    repo_root: pathlib.Path | None = None,
) -> dict[str, Any]:
    if not auth_dir.is_dir() or auth_dir.is_symlink():
        raise CustodyError(f"auth-dir must be a regular non-symlink directory: {auth_dir}")

    auth_file = auth_dir / "authorization.json"
    sig_file = auth_dir / "authorization.json.sig"
    signers_file = auth_dir / "allowed-signers"
    for p in (auth_file, sig_file, signers_file):
        if not p.is_file() or p.is_symlink():
            raise CustodyError(f"required authorization artifact missing or symlink: {p}")

    # Step 0: Enforce that allowed-signers contains ONLY the single pinned Administrator key.
    expected_signers_line = f'{SIGNER_PRINCIPAL} namespaces="{SIGNATURE_NAMESPACE}" {PINNED_ADMIN_SSH_PUBKEY}'
    signers_lines = signers_file.read_text(encoding="utf-8").splitlines()
    if signers_lines != [expected_signers_line]:
        raise CustodyError("allowed-signers does not match pinned Administrator Ed25519 key")
    signers_sha = sha256_file(signers_file)

    # Step 1: Verify detached OpenSSH signature via ssh-keygen -Y verify
    auth_bytes = auth_file.read_bytes()
    proc = subprocess.run(
        [
            "ssh-keygen",
            "-Y",
            "verify",
            "-f",
            str(signers_file),
            "-I",
            SIGNER_PRINCIPAL,
            "-n",
            SIGNATURE_NAMESPACE,
            "-s",
            str(sig_file),
        ],
        input=auth_bytes,
        capture_output=True,
        check=False,
        timeout=15,
    )
    if proc.returncode != 0:
        raise CustodyError("detached OpenSSH signature verification failed")

    # Step 2: Validate schema, authorizationGranted, UTC window, script/artifact/prerequisite digests, and bindings
    try:
        doc = json.loads(auth_bytes.decode("utf-8"))
    except ValueError as exc:
        raise CustodyError(f"invalid authorization JSON: {exc}") from exc

    if doc.get("schemaVersion") != 1:
        raise CustodyError("authorization schemaVersion must be 1")
    if doc.get("story") != "4.14":
        raise CustodyError("authorization story must be 4.14")
    if doc.get("authorizationGranted") is not True:
        raise CustodyError("authorizationGranted is not true (unsigned/draft decision refused)")
    status = str(doc.get("status", ""))
    if not status or status.startswith("draft"):
        raise CustodyError(f"authorization status is not executable: {status!r}")

    sig_meta = doc.get("administratorSignatory") or {}
    if sig_meta.get("principal") != SIGNER_PRINCIPAL:
        raise CustodyError("administratorSignatory.principal mismatch")
    if sig_meta.get("signatureNamespace") != SIGNATURE_NAMESPACE:
        raise CustodyError("administratorSignatory.signatureNamespace mismatch")
    if (sig_meta.get("allowedSigners") or {}).get("sha256") != signers_sha:
        raise CustodyError("administratorSignatory.allowedSigners.sha256 mismatch")

    scw = doc.get("scalewayTarget") or {}
    if scw.get("organizationId") != ORGANIZATION_ID:
        raise CustodyError("scalewayTarget.organizationId mismatch")
    if scw.get("projectId") != PROJECT_ID:
        raise CustodyError("scalewayTarget.projectId mismatch")
    if scw.get("bucket") != BUCKET:
        raise CustodyError("scalewayTarget.bucket mismatch")
    if scw.get("region") != REGION:
        raise CustodyError("scalewayTarget.region mismatch")
    if scw.get("recoveryAuthority") != RECOVERY_AUTHORITY:
        raise CustodyError("scalewayTarget.recoveryAuthority mismatch")
    if scw.get("iamPermissions") != list(ALLOWED_IAM_PERMISSIONS):
        raise CustodyError("scalewayTarget.iamPermissions mismatch")
    if scw.get("kmsKeyName") != KMS_KEY_NAME:
        raise CustodyError("scalewayTarget.kmsKeyName mismatch")
    if scw.get("kmsKeyProtected") is not True:
        raise CustodyError("scalewayTarget.kmsKeyProtected must be true")
    if scw.get("objectLockMode") != "COMPLIANCE":
        raise CustodyError("scalewayTarget.objectLockMode must be COMPLIANCE")
    lock_days = scw.get("objectLockRetentionDays")
    if isinstance(lock_days, bool) or not isinstance(lock_days, int) or lock_days < RETENTION_DAYS:
        raise CustodyError(f"scalewayTarget.objectLockRetentionDays must be an integer >= {RETENTION_DAYS}")

    effective_root = repo_root or pathlib.Path(__file__).resolve().parents[2]
    artifacts = doc.get("artifacts") or {}
    script_sha = sha256_file(pathlib.Path(__file__).resolve())
    if (artifacts.get("custodyRehearsalScript") or {}).get("sha256") != script_sha:
        raise CustodyError("custodyRehearsalScript sha256 mismatch")
    _verify_file_digest_ref(effective_root, artifacts.get("proposedBucketPolicy"), "artifacts.proposedBucketPolicy")

    prereq = doc.get("prerequisiteEvidence") or {}
    _verify_file_digest_ref(
        effective_root, prereq.get("scalewayReadOnlyPreflight"), "prerequisiteEvidence.scalewayReadOnlyPreflight"
    )
    _verify_file_digest_ref(
        effective_root, prereq.get("localLoopbackCustodyRehearsal"), "prerequisiteEvidence.localLoopbackCustodyRehearsal"
    )

    start_dt = parse_utc(doc.get("windowStartUtc"), "windowStartUtc")
    end_dt = parse_utc(doc.get("windowEndUtc"), "windowEndUtc")
    if end_dt <= start_dt:
        raise CustodyError("windowEndUtc must be after windowStartUtc")
    if (end_dt - start_dt).total_seconds() > 86400:
        raise CustodyError("authorization window exceeds 24 hours")

    now_dt = now or utc_now()
    if not (start_dt <= now_dt < end_dt):
        raise CustodyError(
            f"current UTC time {iso_utc(now_dt)} outside [{iso_utc(start_dt)}, {iso_utc(end_dt)})"
        )

    return doc


def _write_restricted_custody_env(custody_dir: pathlib.Path, app_id: str, access_key: str, secret_key: str) -> pathlib.Path:
    if custody_dir.is_symlink():
        raise CustodyError(f"refusing symlink custody directory: {custody_dir}")
    custody_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(custody_dir, 0o700)
    cred_file = custody_dir / "credentials.env"
    if cred_file.is_symlink():
        raise CustodyError(f"refusing symlink credential file: {cred_file}")
    fd = os.open(str(cred_file), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        content = (
            f"# {RECOVERY_APP_NAME} ({app_id}) restricted off-host recovery custody\n"
            f"SCW_ACCESS_KEY={access_key}\n"
            f"SCW_SECRET_KEY={secret_key}\n"
            f"AWS_ACCESS_KEY_ID={access_key}\n"
            f"AWS_SECRET_ACCESS_KEY={secret_key}\n"
        )
        os.write(fd, content.encode("utf-8"))
    finally:
        os.close(fd)
    os.chmod(cred_file, 0o600)
    return cred_file


def _verify_custody_directory_boundary(custody_dir: pathlib.Path) -> dict[str, Any]:
    if not custody_dir.is_dir() or custody_dir.is_symlink():
        raise CustodyError(f"custody directory missing or symlink: {custody_dir}")
    dir_mode = os.stat(custody_dir).st_mode & 0o777
    if dir_mode != 0o700:
        raise CustodyError(f"custody directory mode must be 0700 (observed {oct(dir_mode)})")
    entries = sorted(p.name for p in custody_dir.iterdir())
    disallowed = [name for name in entries if name != "credentials.env"]
    if disallowed:
        raise CustodyError(
            f"custody directory contains unexpected files (kubeconfig/node1/foreign material forbidden): {disallowed}"
        )
    cred_file = custody_dir / "credentials.env"
    if not cred_file.is_file() or cred_file.is_symlink():
        raise CustodyError(f"custody credentials.env missing or symlink: {cred_file}")
    file_mode = os.stat(cred_file).st_mode & 0o777
    if file_mode != 0o600:
        raise CustodyError(f"custody credentials.env mode must be 0600 (observed {oct(file_mode)})")
    return {
        "directoryModeOctal": "0700",
        "credentialsFileModeOctal": "0600",
        "onlyCredentialsEnvPresent": True,
        "kubeconfigOrNode1MaterialPresent": False,
    }


def _verify_non_recovery_iam_rules_have_no_kms(
    api_endpoint: str,
    admin_sk: str,
    policies: list[dict[str, Any]],
    non_recovery_app_ids: dict[str, str],
) -> dict[str, Any]:
    app_id_to_name = {v: k for k, v in non_recovery_app_ids.items()}
    checked: list[dict[str, Any]] = []
    for pol in policies:
        pol_app_id = pol.get("applicationId")
        if pol_app_id not in app_id_to_name:
            continue
        st_rules, rules_doc = scw_api_request(
            "GET",
            api_endpoint,
            f"/iam/v1alpha1/rules?policy_id={urllib.parse.quote(str(pol['id']))}&page_size=100",
            admin_sk,
            read_only=True,
        )
        if st_rules != 200:
            raise CustodyError(f"failed inspecting IAM rules for non-recovery policy {pol['id']}: HTTP {st_rules}")
        perms: list[str] = []
        for rule in rules_doc.get("rules", []):
            perms.extend(rule.get("permission_set_names") or [])
        kms_perms = [p for p in perms if str(p).startswith("KeyManager")]
        if kms_perms:
            raise CustodyError(
                f"non-recovery app {app_id_to_name[pol_app_id]} holds forbidden KMS permissions: {kms_perms}"
            )
        checked.append(
            {
                "application": app_id_to_name[pol_app_id],
                "policyId": pol["id"],
                "permissionCount": len(perms),
                "hasKeyManagerPermission": False,
            }
        )
    return {
        "policiesInspected": len(checked),
        "zeroNonRecoveryKeyManagerPermissions": True,
        "details": checked,
    }


def run_execute_authorized(
    auth_dir: pathlib.Path,
    admin_env_path: pathlib.Path,
    output_path: pathlib.Path,
    custody_dir: pathlib.Path,
    api_endpoint: str = SCW_API_ENDPOINT,
    s3_endpoint: str = S3_ENDPOINT,
    repo_root: pathlib.Path | None = None,
) -> tuple[dict[str, Any], tuple[str, ...]]:
    effective_root = repo_root or pathlib.Path(__file__).resolve().parents[2]
    # Fail closed BEFORE any Scaleway API call or filesystem write!
    auth_doc = verify_signed_authorization(auth_dir, repo_root=effective_root)

    signed_preflight_path = effective_root / auth_doc["prerequisiteEvidence"]["scalewayReadOnlyPreflight"]["path"]
    signed_preflight = json.loads(signed_preflight_path.read_text(encoding="utf-8"))
    expected_prior_policy_sha = signed_preflight["scaleway"]["s3"]["bucketPolicySha256"]

    preflight, pre_forbidden = run_preflight_readonly(admin_env_path, api_endpoint, s3_endpoint)
    admin_env = load_env_file(admin_env_path)
    admin_ak = admin_env["SCW_ACCESS_KEY"]
    admin_sk = admin_env["SCW_SECRET_KEY"]
    forbidden: list[str] = list(pre_forbidden)

    scw_meta = preflight["scaleway"]
    org_id = scw_meta["organizationId"]
    if org_id != auth_doc["scalewayTarget"]["organizationId"]:
        raise CustodyError("live organizationId does not match signed authorization")
    if not scw_meta["iam"]["allSevenNonRecoveryAppsFound"]:
        raise CustodyError("not all seven non-recovery Scaleway IAM apps were observed during preflight")
    if scw_meta["kms"]["httpStatus"] != 200:
        raise CustodyError(f"preflight KMS check failed: HTTP {scw_meta['kms']['httpStatus']}")
    if scw_meta["s3"]["versioningStatus"] != "Enabled":
        raise CustodyError(f"bucket versioning must be Enabled (observed {scw_meta['s3']['versioningStatus']!r})")
    lock_cfg = scw_meta["s3"]["objectLock"]
    if lock_cfg.get("defaultMode") != "COMPLIANCE":
        raise CustodyError(f"bucket Object Lock default mode must be COMPLIANCE (observed {lock_cfg.get('defaultMode')!r})")
    if not isinstance(lock_cfg.get("defaultDays"), int) or lock_cfg["defaultDays"] < RETENTION_DAYS:
        raise CustodyError(f"bucket Object Lock defaultDays must be >= {RETENTION_DAYS}")
    if scw_meta["s3"]["bucketPolicySha256"] != expected_prior_policy_sha:
        raise CustodyError("live bucketPolicySha256 drifted from signed preflight receipt")

    # Inspect IAM rules of all 7 non-recovery apps confirming zero KeyManager* permissions.
    non_recovery_iam_audit = _verify_non_recovery_iam_rules_have_no_kms(
        api_endpoint, admin_sk, scw_meta["iam"]["policies"], scw_meta["iam"]["nonRecoveryApplicationIds"]
    )

    # 1. Create or verify IAM application hexalith-staging-recovery
    app_id = scw_meta["iam"]["stagingRecoveryAppId"]
    if not app_id:
        st_app, app_doc = scw_api_request(
            "POST",
            api_endpoint,
            "/iam/v1alpha1/applications",
            admin_sk,
            {
                "name": RECOVERY_APP_NAME,
                "organization_id": org_id,
                "description": "Story 4.14 dedicated off-host staging storage recovery authority",
            },
        )
        if st_app not in (200, 201) or not app_doc.get("id"):
            raise CustodyError(f"failed creating IAM application {RECOVERY_APP_NAME}: HTTP {st_app}")
        app_id = app_doc["id"]

    # 2. Ensure least-privilege IAM policy scoped ONLY to project hexalith-recovery
    existing_pol = next((p for p in scw_meta["iam"]["policies"] if p.get("name") == IAM_POLICY_NAME), None)
    if existing_pol:
        iam_policy_id = existing_pol["id"]
        if existing_pol.get("applicationId") != app_id:
            raise CustodyError("existing IAM policy is not bound to hexalith-staging-recovery application")
        st_rules, rules_doc = scw_api_request(
            "GET",
            api_endpoint,
            f"/iam/v1alpha1/rules?policy_id={urllib.parse.quote(str(iam_policy_id))}&page_size=100",
            admin_sk,
            read_only=True,
        )
        if st_rules != 200:
            raise CustodyError(f"failed reading rules for existing IAM policy {iam_policy_id}: HTTP {st_rules}")
        rules = rules_doc.get("rules", [])
        if len(rules) != 1:
            raise CustodyError(f"existing IAM policy {iam_policy_id} must have exactly 1 rule (found {len(rules)})")
        rule = rules[0]
        if rule.get("project_ids") != [PROJECT_ID] or set(rule.get("permission_set_names") or []) != set(
            ALLOWED_IAM_PERMISSIONS
        ):
            raise CustodyError(f"existing IAM policy {iam_policy_id} rules drifted from least-privilege contract")
    else:
        st_pol, pol_doc = scw_api_request(
            "POST",
            api_endpoint,
            "/iam/v1alpha1/policies",
            admin_sk,
            {
                "name": IAM_POLICY_NAME,
                "description": "Least-privilege Story 4.14 staging recovery custody policy (no delete, no IAM/AuditTrail write)",
                "organization_id": org_id,
                "application_id": app_id,
                "rules": [
                    {
                        "project_ids": [PROJECT_ID],
                        "permission_set_names": list(ALLOWED_IAM_PERMISSIONS),
                    }
                ],
            },
        )
        if st_pol not in (200, 201) or not pol_doc.get("id"):
            raise CustodyError(f"failed creating IAM policy {IAM_POLICY_NAME}: HTTP {st_pol}")
        iam_policy_id = pol_doc["id"]

    # 3. Provision API key and store ONLY in restricted custody directory (0700/0600)
    cred_file = custody_dir / "credentials.env"
    if cred_file.exists() or cred_file.is_symlink():
        _verify_custody_directory_boundary(custody_dir)
        rec_env = load_env_file(cred_file)
        rec_ak, rec_sk = _extract_s3_keys(rec_env)
        if not rec_ak or not rec_sk:
            raise CustodyError(f"existing custody credentials file incomplete: {cred_file}")
        st_kmeta, kmeta = scw_api_request(
            "GET",
            api_endpoint,
            f"/iam/v1alpha1/api-keys/{urllib.parse.quote(rec_ak)}",
            admin_sk,
            read_only=True,
        )
        if st_kmeta != 200 or kmeta.get("application_id") != app_id:
            raise CustodyError("existing custody API key does not belong to hexalith-staging-recovery")
    else:
        st_key, key_doc = scw_api_request(
            "POST",
            api_endpoint,
            "/iam/v1alpha1/api-keys",
            admin_sk,
            {
                "application_id": app_id,
                "default_project_id": PROJECT_ID,
                "description": "Story 4.14 staging recovery custody key",
            },
        )
        if st_key not in (200, 201) or not key_doc.get("access_key") or not key_doc.get("secret_key"):
            raise CustodyError(f"failed creating API key for {RECOVERY_APP_NAME}: HTTP {st_key}")
        rec_ak = key_doc["access_key"]
        rec_sk = key_doc["secret_key"]
        _write_restricted_custody_env(custody_dir, app_id, rec_ak, rec_sk)
    forbidden.extend([rec_ak, rec_sk])
    custody_boundary = _verify_custody_directory_boundary(custody_dir)

    # 4. Provision or verify protected KMS key in fr-par
    existing_kms = next((k for k in scw_meta["kms"]["keys"] if k.get("name") == KMS_KEY_NAME), None)
    if existing_kms:
        kms_key_id = existing_kms["id"]
        if not existing_kms.get("protected"):
            raise CustodyError(f"existing KMS key {kms_key_id} is not protected (protected must be true)")
    else:
        st_kms, kms_doc = scw_api_request(
            "POST",
            api_endpoint,
            f"/key-manager/v1alpha1/regions/{REGION}/keys",
            admin_sk,
            {
                "project_id": PROJECT_ID,
                "name": KMS_KEY_NAME,
                "usage": {"symmetric_encryption": "aes_256_gcm"},
                "description": "Story 4.14 protected KEK for staging storage recovery custody",
                "unprotected": False,
            },
        )
        if st_kms not in (200, 201) or not kms_doc.get("id"):
            raise CustodyError(f"failed creating protected KMS key: HTTP {st_kms}")
        if kms_doc.get("protected") is not True:
            raise CustodyError("created KMS key did not report protected=true")
        kms_key_id = kms_doc["id"]

    # 5. Apply additive bucket policy preserving all Story 4.0 statements verbatim and read back
    current_bpol = scw_meta["s3"]["bucketPolicy"]
    if not current_bpol:
        raise CustodyError("current bucket policy missing during execute-authorized")
    new_bpol = build_bucket_policy(current_bpol, app_id, scw_meta["iam"]["nonRecoveryApplicationIds"])
    bpol_bytes = json.dumps(new_bpol, indent=2, sort_keys=True).encode("utf-8")
    bpol_md5 = base64.b64encode(hashlib.md5(bpol_bytes).digest()).decode("ascii")
    st_put_pol, _, _ = s3_request(
        "PUT",
        s3_endpoint,
        BUCKET,
        "",
        admin_ak,
        admin_sk,
        query="policy",
        body=bpol_bytes,
        extra_headers={"Content-MD5": bpol_md5, "Content-Type": "application/json"},
    )
    if st_put_pol not in (200, 204):
        raise CustodyError(f"failed applying additive bucket policy: HTTP {st_put_pol}")

    st_rb_pol, _, rb_pol_body = s3_request(
        "GET", s3_endpoint, BUCKET, "", admin_ak, admin_sk, query="policy", read_only=True
    )
    if st_rb_pol != 200 or not rb_pol_body:
        raise CustodyError(f"failed reading back bucket policy after PUT: HTTP {st_rb_pol}")
    readback_bpol = json.loads(rb_pol_body.decode("utf-8"))
    if _canonicalize_policy(readback_bpol) != _canonicalize_policy(new_bpol):
        raise CustodyError("bucket policy readback does not match applied additive bucket policy")

    # 6. Live 30-day COMPLIANCE Object Lock rehearsal + fenced restore + negative denials
    rehearsal_id = f"live-rehearsal-{utc_now().strftime('%Y%m%dt%H%M%Sz')}"
    object_key = f"{STAGING_PREFIX}{rehearsal_id}/staging-custody-rehearsal-envelope.json"
    backup_version = f"v1-{rehearsal_id}"
    rehearsal_payload = json.dumps(
        {
            "kind": "story-4.14-live-custody-rehearsal-payload-v1",
            "decisionId": auth_doc.get("decisionId"),
            "clusterUid": PINNED_CLUSTER_UID,
            "backingDevice": PINNED_BACKING_DEVICE,
            "luksUuid": PINNED_LUKS_UUID,
            "xfsUuid": PINNED_XFS_UUID,
            "rehearsalId": rehearsal_id,
        },
        sort_keys=True,
    ).encode("utf-8")
    expected_sha = sha256_bytes(rehearsal_payload)
    aad_dict = build_envelope_aad(
        cluster_uid=PINNED_CLUSTER_UID,
        backing_device=PINNED_BACKING_DEVICE,
        luks_uuid=PINNED_LUKS_UUID,
        xfs_uuid=PINNED_XFS_UUID,
        backup_version=backup_version,
        bucket=BUCKET,
        object_key=object_key,
        recovery_authority=RECOVERY_AUTHORITY,
    )

    def _live_kms_encrypt(key_id: str, dek: bytes, aad_bytes: bytes) -> str:
        st, resp = scw_api_request(
            "POST",
            api_endpoint,
            f"/key-manager/v1alpha1/regions/{REGION}/keys/{key_id}/encrypt",
            rec_sk,
            {
                "plaintext": base64.b64encode(dek).decode("ascii"),
                "associated_data": base64.b64encode(aad_bytes).decode("ascii"),
            },
        )
        if st != 200 or "ciphertext" not in resp:
            raise CustodyError(f"live KMS encrypt failed HTTP {st}")
        return resp["ciphertext"]

    def _live_kms_decrypt(key_id: str, wrapped_b64: str, aad_bytes: bytes) -> bytes:
        st, resp = scw_api_request(
            "POST",
            api_endpoint,
            f"/key-manager/v1alpha1/regions/{REGION}/keys/{key_id}/decrypt",
            rec_sk,
            {
                "ciphertext": wrapped_b64,
                "associated_data": base64.b64encode(aad_bytes).decode("ascii"),
            },
        )
        if st != 200 or "plaintext" not in resp:
            raise CustodyError(f"live KMS decrypt failed HTTP {st}")
        return base64.b64decode(resp["plaintext"])

    envelope = encrypt_envelope(rehearsal_payload, aad_dict, _live_kms_encrypt, kms_key_id, REGION)
    env_bytes = (json.dumps(envelope, indent=2, sort_keys=True) + "\n").encode("utf-8")
    env_sha = sha256_bytes(env_bytes)
    retain_until = iso_utc(utc_now() + datetime.timedelta(days=RETENTION_DAYS, minutes=5))
    st_put, put_hdrs, _ = s3_request(
        "PUT",
        s3_endpoint,
        BUCKET,
        object_key,
        rec_ak,
        rec_sk,
        body=env_bytes,
        extra_headers={
            "Content-MD5": base64.b64encode(hashlib.md5(env_bytes).digest()).decode("ascii"),
            "Content-Type": "application/json",
            "x-amz-object-lock-mode": "COMPLIANCE",
            "x-amz-object-lock-retain-until-date": retain_until,
            "x-amz-server-side-encryption": "AES256",
        },
    )
    if st_put != 200 or not put_hdrs.get("x-amz-version-id"):
        raise CustodyError(f"live S3 COMPLIANCE upload failed HTTP {st_put}")
    version_id = put_hdrs["x-amz-version-id"]

    st_head, head_hdrs, _ = s3_request(
        "HEAD", s3_endpoint, BUCKET, object_key, rec_ak, rec_sk, query=f"versionId={version_id}"
    )
    st_get, _, get_body = s3_request(
        "GET", s3_endpoint, BUCKET, object_key, rec_ak, rec_sk, query=f"versionId={version_id}"
    )
    if st_head != 200 or st_get != 200 or sha256_bytes(get_body) != env_sha:
        raise CustodyError("live exact-VersionId readback verification failed")
    if head_hdrs.get("x-amz-object-lock-mode") != "COMPLIANCE":
        raise CustodyError(
            f"live uploaded object lock mode is not COMPLIANCE: {head_hdrs.get('x-amz-object-lock-mode')!r}"
        )
    live_retain_dt = parse_utc(head_hdrs.get("x-amz-object-lock-retain-until-date"), "live retainUntil")
    if live_retain_dt < utc_now() + datetime.timedelta(days=29, hours=12):
        raise CustodyError("live uploaded object COMPLIANCE retention is below 29.5 days")

    # Live negative denials (every check must return exact HTTP 403!)
    denials: list[dict[str, Any]] = []
    shortened_retain_iso = iso_utc(utc_now() + datetime.timedelta(days=1))
    shortened_ret_xml = (
        f'<Retention xmlns="http://s3.amazonaws.com/doc/2006-03-01/">'
        f"<Mode>GOVERNANCE</Mode><RetainUntilDate>{shortened_retain_iso}</RetainUntilDate></Retention>"
    ).encode("utf-8")
    shortened_ret_md5 = base64.b64encode(hashlib.md5(shortened_ret_xml).digest()).decode("ascii")

    for label, method, key, query, body, hdrs in (
        ("recovery-self-delete", "DELETE", object_key, f"versionId={version_id}", b"", None),
        (
            "recovery-retention-shorten",
            "PUT",
            object_key,
            f"retention&versionId={version_id}",
            shortened_ret_xml,
            {"Content-MD5": shortened_ret_md5, "Content-Type": "application/xml"},
        ),
        (
            "recovery-policy-put",
            "PUT",
            "",
            "policy",
            bpol_bytes,
            {"Content-MD5": bpol_md5, "Content-Type": "application/json"},
        ),
        ("recovery-policy-delete", "DELETE", "", "policy", b"", None),
    ):
        st, _, _ = s3_request(
            method, s3_endpoint, BUCKET, key, rec_ak, rec_sk, query=query, body=body, extra_headers=hdrs
        )
        denials.append({"check": label, "httpStatus": st, "denied": st == 403})

    for label, method, path, payload_obj in (
        ("recovery-kms-delete", "DELETE", f"/key-manager/v1alpha1/regions/{REGION}/keys/{kms_key_id}", None),
        ("recovery-kms-unprotect", "POST", f"/key-manager/v1alpha1/regions/{REGION}/keys/{kms_key_id}/unprotect", {}),
        (
            "recovery-audit-trail-write",
            "POST",
            f"/audit-trail/v1alpha1/regions/{REGION}/export-jobs",
            {"organization_id": org_id, "name": "s414-denied-probe"},
        ),
    ):
        st, _ = scw_api_request(method, api_endpoint, path, rec_sk, payload_obj)
        denials.append({"check": label, "httpStatus": st, "denied": st == 403})

    # Live non-recovery credentials: writer.env and validator.env are REQUIRED; optional rancher/attempt-store envs probed if present.
    non_recovery_cred_sources: list[tuple[pathlib.Path, str, bool]] = [
        (admin_env_path.parent / "writer.env", "hexalith-recovery-writer", True),
        (admin_env_path.parent / "validator.env", "hexalith-recovery-validator", True),
        (pathlib.Path.home() / ".config" / "hexalith" / "rancher-mgmt-s3.env", "hexalith-rancher", False),
    ]
    attempt_store_dir = pathlib.Path.home() / ".config" / "hexalith-attempt-store"
    if attempt_store_dir.is_dir() and not attempt_store_dir.is_symlink():
        for env_candidate in sorted(attempt_store_dir.glob("*.env")):
            if env_candidate.is_file() and not env_candidate.is_symlink():
                non_recovery_cred_sources.append((env_candidate, f"attempt-store:{env_candidate.stem}", False))

    kms_decrypt_probe_body = {
        "ciphertext": envelope["wrappedDekB64"],
        "associated_data": base64.b64encode(canonical_json_bytes(aad_dict)).decode("ascii"),
    }
    for role_file, role_name, required in non_recovery_cred_sources:
        if not role_file.is_file() or role_file.is_symlink():
            if required:
                raise CustodyError(f"required non-recovery credential file missing or symlink: {role_file}")
            continue
        r_env = load_env_file(role_file)
        r_ak, r_sk = _extract_s3_keys(r_env)
        if not r_ak or not r_sk:
            if required:
                raise CustodyError(f"required non-recovery credential file incomplete: {role_file}")
            continue
        forbidden.extend([r_ak, r_sk])
        put_probe_body = b"{}"
        put_probe_md5 = base64.b64encode(hashlib.md5(put_probe_body).digest()).decode("ascii")
        for op_label, method, key, query, body, hdrs in (
            ("get-staging-storage", "GET", object_key, f"versionId={version_id}", b"", None),
            (
                "put-staging-storage",
                "PUT",
                f"{STAGING_PREFIX}denied-{role_name.replace(':', '-')}.json",
                "",
                put_probe_body,
                {"Content-MD5": put_probe_md5, "Content-Type": "application/json"},
            ),
            ("delete-staging-storage", "DELETE", object_key, f"versionId={version_id}", b"", None),
        ):
            st_r, _, _ = s3_request(
                method, s3_endpoint, BUCKET, key, r_ak, r_sk, query=query, body=body, extra_headers=hdrs
            )
            denials.append({"check": f"{role_name}-{op_label}", "httpStatus": st_r, "denied": st_r == 403})
        st_kms_r, _ = scw_api_request(
            "POST",
            api_endpoint,
            f"/key-manager/v1alpha1/regions/{REGION}/keys/{kms_key_id}/decrypt",
            r_sk,
            kms_decrypt_probe_body,
        )
        denials.append({"check": f"{role_name}-kms-decrypt", "httpStatus": st_kms_r, "denied": st_kms_r == 403})

    if not all(d["denied"] for d in denials):
        failed = [d for d in denials if not d["denied"]]
        raise CustodyError(f"live negative denial matrix failed (expected HTTP 403 for all checks): {failed}")

    # Fenced local restore (zero node1 / cluster contact)
    restored = decrypt_envelope(json.loads(get_body.decode("utf-8")), aad_dict, _live_kms_decrypt)
    if sha256_bytes(restored) != expected_sha:
        raise CustodyError("live fenced restore integrity mismatch")

    # Audit Trail capture (must return HTTP 200)
    st_at, at_doc = scw_api_request(
        "GET",
        api_endpoint,
        f"/audit-trail/v1alpha1/regions/{REGION}/events?organization_id={urllib.parse.quote(org_id)}&page_size=20",
        admin_sk,
        read_only=True,
    )
    if st_at != 200:
        raise CustodyError(f"live Audit Trail capture failed: HTTP {st_at}")
    audit_events = [
        {
            "id": ev.get("id"),
            "methodName": ev.get("method_name"),
            "productName": ev.get("product_name"),
            "recordedAt": ev.get("recorded_at"),
            "statusCode": ev.get("status_code"),
        }
        for ev in at_doc.get("events", [])
    ]

    receipt = {
        "kind": "story-4.14-storage-custody-qualification-v1",
        "decisionId": auth_doc.get("decisionId"),
        "completedAtUtc": iso_utc(utc_now()),
        "kubernetesContacted": False,
        "node1Contacted": False,
        "liveClusterFenced": True,
        "approvalGranted": False,
        "liveAcceptance": False,
        "stage1Released": False,
        "scalewayResources": {
            "organizationId": org_id,
            "projectId": PROJECT_ID,
            "region": REGION,
            "bucket": BUCKET,
            "recoveryAuthority": RECOVERY_AUTHORITY,
            "applicationId": app_id,
            "iamPolicyId": iam_policy_id,
            "iamPermissions": list(ALLOWED_IAM_PERMISSIONS),
            "kmsKeyId": kms_key_id,
            "kmsKeyProtected": True,
            "bucketPolicySha256": sha256_bytes(bpol_bytes),
            "bucketPolicyReadbackVerified": True,
        },
        "custodyDirectoryBoundary": custody_boundary,
        "nonRecoveryIamRulesAudit": non_recovery_iam_audit,
        "rehearsalObject": {
            "objectKey": object_key,
            "versionId": version_id,
            "envelopeSha256": env_sha,
            "lockMode": head_hdrs.get("x-amz-object-lock-mode"),
            "retainUntilUtc": head_hdrs.get("x-amz-object-lock-retain-until-date"),
            "fencedRestorePlaintextSha256": sha256_bytes(restored),
            "integrityBaselineMatched": True,
        },
        "negativeDenials": {
            "total": len(denials),
            "allDenied": all(d["denied"] for d in denials),
            "checks": denials,
        },
        "auditTrailCapture": {
            "httpStatus": st_at,
            "eventCount": len(audit_events),
            "events": audit_events,
        },
    }
    write_sanitized_json(output_path, receipt, tuple(forbidden))
    return receipt, tuple(forbidden)


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Story 4.14 Scaleway off-host recovery custody tool.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_pre = sub.add_parser("preflight-readonly", help="Strictly read-only GET/HEAD Scaleway preflight.")
    p_pre.add_argument(
        "--admin-env",
        type=pathlib.Path,
        default=pathlib.Path.home() / ".config" / "hexalith-recovery" / "admin.env",
    )
    p_pre.add_argument("--output", type=pathlib.Path, default=None)

    p_pol = sub.add_parser("build-bucket-policy", help="Build deterministic additive bucket policy.")
    p_pol.add_argument("--existing-policy", type=pathlib.Path, required=True)
    p_pol.add_argument("--staging-recovery-app-id", required=True)
    p_pol.add_argument("--non-recovery-app-ids", type=pathlib.Path, required=True)
    p_pol.add_argument("--output", type=pathlib.Path, default=None)

    p_loc = sub.add_parser("rehearse-local", help="Run offline loopback KMS + Object Lock S3 rehearsal.")
    p_loc.add_argument("--output", type=pathlib.Path, default=None)

    p_exec = sub.add_parser("execute-authorized", help="Fail-closed signed live Scaleway custody executor.")
    p_exec.add_argument("--auth-dir", type=pathlib.Path, required=True)
    p_exec.add_argument(
        "--admin-env",
        type=pathlib.Path,
        default=pathlib.Path.home() / ".config" / "hexalith-recovery" / "admin.env",
    )
    p_exec.add_argument(
        "--custody-dir",
        type=pathlib.Path,
        default=pathlib.Path.home() / ".config" / "hexalith-staging-recovery",
    )
    p_exec.add_argument("--output", type=pathlib.Path, required=True)

    args = parser.parse_args(argv)
    try:
        if args.command == "preflight-readonly":
            receipt, forbidden = run_preflight_readonly(args.admin_env)
            text = write_sanitized_json(args.output, receipt, forbidden)
            if args.output is None:
                sys.stdout.write(text)
            return 0

        if args.command == "build-bucket-policy":
            existing = json.loads(args.existing_policy.read_text(encoding="utf-8"))
            non_rec = json.loads(args.non_recovery_app_ids.read_text(encoding="utf-8"))
            policy = build_bucket_policy(existing, args.staging_recovery_app_id, non_rec)
            text = write_sanitized_json(args.output, policy)
            if args.output is None:
                sys.stdout.write(text)
            return 0

        if args.command == "rehearse-local":
            receipt, forbidden = run_rehearse_local()
            text = write_sanitized_json(args.output, receipt, forbidden)
            if args.output is None:
                sys.stdout.write(text)
            return 0

        if args.command == "execute-authorized":
            receipt, forbidden = run_execute_authorized(
                args.auth_dir, args.admin_env, args.output, args.custody_dir
            )
            assert_no_secrets(receipt, forbidden)
            sys.stdout.write(f"Wrote sanitized receipt to {args.output}\n")
            return 0

        raise CustodyError(f"unknown command: {args.command}")
    except CustodyError as exc:
        sys.stderr.write(f"Refused: {exc}\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
