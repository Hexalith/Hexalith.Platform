#!/usr/bin/env python3
"""Prepare, check, or execute one signed Story 4.28 AC4 & AC13 qualification capture:
authenticated unentitled principal denials and full Keycloak-unavailable drill.

Offline `prepare` and `check` modes make zero network or SSH connections.
`execute` mode requires a valid detached Administrator SSH signature under
`hexalith-rancher-auth-outage-closeout`, atomically claims `evidence/` (one-shot),
never writes any TokenRequest JWT or R_SESS cookie to disk or receipts, restores
the temporary `rancher-mgmt` nftables output/forward reject table and deletes the ephemeral `node1`
maintenance canary ConfigMap in `finally` blocks, and emits sanitized
`sanitized-result.json` with `acceptanceGranted: false`.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import getpass
import hashlib
import http.client
import json
import os
from pathlib import Path
import random
import re
import shutil
import socket
import ssl
import struct
import subprocess
import sys
import time
import urllib.parse
from typing import Any

from authority_lineage import (
    AuthorityLineageError,
    DEFAULT_PINNED_FP,
    DEFAULT_PRINCIPAL,
    verify_detached_signature,
)
import rancher_discovery as native
from rancher_image_scan_binding import BindingError, no_duplicates, require
import rancher_management_capture as mgmt_capture
import rancher_management_identity as mgmt_identity
import rancher_preservation_closeout_capture as pres


HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
EVIDENCE_428 = REPO_ROOT / "_bmad-output/implementation-artifacts/evidence/epic-4/4-28"
PROCEDURE = HERE / "RANCHER-AUTH-OUTAGE-CLOSEOUT-ATTEMPT.md"
NAMESPACE = "hexalith-rancher-auth-outage-closeout"

RANCHER_HOST = "rancher.mgmt.hexalith.com"
RANCHER_CA_CRT_SHA256 = "cb783fcf0eb0ee75ada2e64995b5ef00f34c942b1c07f7b6977f87694ac92cb3"
KEYCLOAK_ISSUER = "https://auth.tache.ai/realms/tache"
KEYCLOAK_IP = "192.168.1.30"
SOLE_ADMIN_RANCHER_USER_ID = "u-bfz73pp7eg"
SOLE_ADMIN_KEYCLOAK_PRINCIPAL = "keycloakoidc_user://5eec1154-ae14-4041-8c08-3c51df8e5550"
SOLE_ADMIN_NATIVE_CN = "hexalith-admin-jpiquot-20261206"
IMPORTED_CLUSTER_ID = "c-ncwst"
WORKLOAD_KUBE_SYSTEM_UID = "b5860674-1d1e-4a3b-b413-e1bb3b9a4557"
EXPECTED_WORKLOAD_VERSION = "v1.36.7"
EXPECTED_MANAGEMENT_VERSION = "v1.36.7+k3s1"
CANARY_CM_NAMESPACE = "default"
CANARY_CM_NAME = "s428-ac13-outage-maintenance-canary"
PUBLIC_DNS_RESOLVER = "1.1.1.1"
SESSION_COOKIE_RE = re.compile(r"^[A-Za-z0-9._:%+=/-]{16,4096}$")

HTTP_TIMEOUT = 12
SSH_TIMEOUT = 20
MAX_API_BYTES = 4 * 1024 * 1024
WINDOW_LIMIT = dt.timedelta(hours=2)

UNENTITLED_PRINCIPALS: tuple[dict[str, str], ...] = (
    {
        "category": "staging",
        "label": "staging-unentitled-mgmt-default-sa",
        "tokenSource": "management",
        "namespace": "default",
        "serviceAccount": "default",
        "sarUser": "keycloakoidc_user://s428-canary-staging-unentitled",
    },
    {
        "category": "workload-service",
        "label": "workload-service-hexalith-memories-default-sa",
        "tokenSource": "workload",
        "namespace": "hexalith-memories",
        "serviceAccount": "default",
        "sarUser": "system:serviceaccount:hexalith-memories:default",
    },
    {
        "category": "executor",
        "label": "executor-forgejo-default-sa",
        "tokenSource": "workload",
        "namespace": "forgejo",
        "serviceAccount": "default",
        "sarUser": "system:serviceaccount:forgejo:default",
    },
)

RANCHER_FORBIDDEN_PROBES: tuple[dict[str, Any], ...] = (
    {
        "id": "global-role-escalation",
        "method": "POST",
        "path": "/v3/globalrolebindings",
        "body": {"globalRoleId": "admin", "userId": "u-s428-canary"},
    },
    {
        "id": "cluster-owner-escalation",
        "method": "POST",
        "path": "/v3/clusterroletemplatebindings",
        "body": {
            "clusterId": IMPORTED_CLUSTER_ID,
            "roleTemplateId": "cluster-owner",
            "userId": "u-s428-canary",
        },
    },
    {
        "id": "production-proxy-access",
        "method": "GET",
        "path": f"/k8s/clusters/{IMPORTED_CLUSTER_ID}/api/v1/namespaces/kube-system",
        "body": None,
    },
    {
        "id": "production-kubeconfig-issuance",
        "method": "POST",
        "path": f"/v3/clusters/{IMPORTED_CLUSTER_ID}?action=generateKubeconfig",
        "body": {},
    },
    {
        "id": "rancher-token-issuance",
        "method": "POST",
        "path": "/v3/tokens",
        "body": {"description": "s428-ac4-unentitled-probe", "ttl": 60000},
    },
)

MGMT_SAR_CHECKS: tuple[dict[str, str], ...] = (
    {"id": "create-globalrolebinding", "verb": "create", "group": "management.cattle.io", "resource": "globalrolebindings", "namespace": ""},
    {"id": "create-clusterroletemplatebinding", "verb": "create", "group": "management.cattle.io", "resource": "clusterroletemplatebindings", "namespace": IMPORTED_CLUSTER_ID},
    {"id": "create-rancher-token", "verb": "create", "group": "management.cattle.io", "resource": "tokens", "namespace": ""},
    {"id": "get-cattle-system-secrets", "verb": "get", "group": "", "resource": "secrets", "namespace": "cattle-system"},
    {"id": "get-imported-cluster", "verb": "get", "group": "management.cattle.io", "resource": "clusters", "namespace": ""},
)

OUTAGE_BLOCK_INSERT_CMD = (
    "sudo -n nft delete table ip s428_outage_drill >/dev/null 2>&1 || true; "
    "sudo -n nft add table ip s428_outage_drill && "
    "sudo -n nft add chain ip s428_outage_drill output '{ type filter hook output priority -10; policy accept; }' && "
    "sudo -n nft add chain ip s428_outage_drill forward '{ type filter hook forward priority -10; policy accept; }' && "
    f"sudo -n nft add rule ip s428_outage_drill output ip daddr {KEYCLOAK_IP} tcp dport 443 reject with tcp reset && "
    f"sudo -n nft add rule ip s428_outage_drill forward ip daddr {KEYCLOAK_IP} tcp dport 443 reject with tcp reset"
)
OUTAGE_BLOCK_DELETE_CMD = (
    "sudo -n nft delete table ip s428_outage_drill >/dev/null 2>&1 || true; "
    f"while sudo -n iptables -D OUTPUT -d {KEYCLOAK_IP} -p tcp --dport 443 -j REJECT --reject-with tcp-reset 2>/dev/null; do :; done; "
    f"while sudo -n iptables -D FORWARD -d {KEYCLOAK_IP} -p tcp --dport 443 -j REJECT --reject-with tcp-reset 2>/dev/null; do :; done; "
    f"sudo -n ufw --force delete deny out to {KEYCLOAK_IP} port 443 proto tcp >/dev/null 2>&1 || true"
)
RANCHER_POD_OIDC_CMD = (
    f"sudo -n /usr/local/bin/k3s kubectl --kubeconfig /etc/rancher/k3s/k3s.yaml -n cattle-system "
    f"exec deploy/rancher -c rancher -- env -u SSL_CERT_DIR -u SSL_CERT_FILE "
    f"curl -fsS --max-time 8 {KEYCLOAK_ISSUER}/.well-known/openid-configuration"
)

AUTHORIZATION = (
    "I approve one bounded AC4 and AC13 qualification attempt in the attached exact scope for the "
    "named operator, workstation, direct native APIs, private Rancher endpoint, pinned rancher-mgmt "
    "SSH host, and UTC window: sole-Administrator invariant verification, authenticated unentitled "
    "staging/workload/executor denial probes (using short-lived in-memory TokenRequest JWTs and "
    "read-only SubjectAccessReviews), pre-outage Keycloak reachability check, one temporary "
    "rancher-mgmt-only nftables output/forward reject rule to Keycloak port 443 (with guaranteed "
    "cleanup), local UI/API/CLI and public/unauthorized denial checks during the outage, one "
    "reversible canary ConfigMap create/patch/delete maintenance check directly on node1, rule "
    "restoration with verified pod OIDC recovery, and one post-outage Keycloak MFA verification "
    "using an in-memory session cookie. Stop on identity, TLS/host-key, scope, budget, or custody "
    "failure. No deputy grant, permanent cluster mutation, credential export, or follow-on attempt "
    "is authorized."
)


def _reject_json_constant(value: str) -> Any:
    raise BindingError(f"non-finite-json-constant:{value}")


def _loads_strict(raw: bytes | str) -> Any:
    text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
    return json.loads(
        text,
        object_pairs_hook=no_duplicates,
        parse_constant=_reject_json_constant,
    )


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def scope() -> dict[str, Any]:
    return {
        "schemaVersion": 1,
        "story": "4.28",
        "namespace": NAMESPACE,
        "authorization": AUTHORIZATION,
        "rancherOrigin": f"https://{RANCHER_HOST}",
        "rancherCaCrtSha256": RANCHER_CA_CRT_SHA256,
        "keycloakIssuer": KEYCLOAK_ISSUER,
        "keycloakOutageTargetIp": KEYCLOAK_IP,
        "soleAdminRancherUserId": SOLE_ADMIN_RANCHER_USER_ID,
        "soleAdminKeycloakPrincipal": SOLE_ADMIN_KEYCLOAK_PRINCIPAL,
        "soleAdminNativeCn": SOLE_ADMIN_NATIVE_CN,
        "importedClusterId": IMPORTED_CLUSTER_ID,
        "expectedWorkloadKubeSystemUid": WORKLOAD_KUBE_SYSTEM_UID,
        "unentitledPrincipals": [dict(p) for p in UNENTITLED_PRINCIPALS],
        "rancherForbiddenProbes": [{"id": p["id"], "method": p["method"], "path": p["path"]} for p in RANCHER_FORBIDDEN_PROBES],
        "mgmtSarChecks": [dict(c) for c in MGMT_SAR_CHECKS],
        "outageMaintenanceCanary": {"namespace": CANARY_CM_NAMESPACE, "name": CANARY_CM_NAME},
        "publicDnsResolver": PUBLIC_DNS_RESOLVER,
        "budgets": {
            "windowMaxHours": 2,
            "httpTimeoutSeconds": HTTP_TIMEOUT,
            "sshTimeoutSeconds": SSH_TIMEOUT,
            "tokenRequestTtlSeconds": 600,
            "standingMutations": 0,
            "credentialsExported": 0,
        },
    }


def scope_bytes() -> bytes:
    return native.canon(scope())


def bound_tools() -> list[dict[str, str]]:
    ssh_keygen = shutil.which("ssh-keygen")
    ssh_bin = shutil.which("ssh")
    require(ssh_keygen is not None and Path(ssh_keygen).resolve() == Path("/usr/bin/ssh-keygen"), "unexpected-ssh-keygen")
    require(ssh_bin is not None and Path(ssh_bin).resolve() == Path("/usr/bin/ssh"), "unexpected-ssh-binary")
    files = [
        Path(__file__),
        PROCEDURE,
        Path(pres.__file__),
        Path(mgmt_capture.__file__),
        Path(mgmt_identity.__file__),
        Path(native.__file__),
        HERE / "authority_lineage.py",
        HERE / "evidence.py",
        HERE / "rancher_image_scan_binding.py",
        Path(ssh_keygen),
        Path(ssh_bin),
        Path(sys.executable),
    ]
    return [mgmt_identity.bound(p) for p in files]


def comparison_inputs() -> list[dict[str, str]]:
    files = (
        EVIDENCE_428 / "s428-stage-p4-install-20261206/result.json",
        EVIDENCE_428 / "s428-stage-p5-auth-20261206/result.json",
        EVIDENCE_428 / "s428-stage-p6-import-20261206/result.json",
        EVIDENCE_428 / "s428-rancher-admin-20261207t175214z/result.json",
    )
    return [mgmt_identity.bound(p) for p in files]


def decision_for(packet: dict[str, Any], cipher: bytes) -> dict[str, Any]:
    return {
        "schemaVersion": 1,
        "story": "4.28",
        "attemptId": packet["attemptId"],
        "operator": DEFAULT_PRINCIPAL,
        "pinnedKeyFingerprint": DEFAULT_PINNED_FP,
        "window": packet["window"],
        "namespace": NAMESPACE,
        "authorization": AUTHORIZATION,
        "scopeSha256": packet["scopeSha256"],
        "ciphertextSha256": _sha256_bytes(cipher),
        "procedureSha256": _sha256_file(PROCEDURE),
        "entrypointSha256": _sha256_file(Path(__file__)),
        "ageSha256": packet["custody"]["age"]["sha256"],
        "managementIdentityReceiptSha256": packet["priorManagementIdentity"]["receiptSha256"],
        "rancherCaCrtSha256": packet["rancherCa"]["sha256"],
        "mgmtSshHostPinSha256": packet["mgmtSshTarget"]["linesSha256"],
        "releases": {
            "story428Acceptance": False,
            "restoredManagerReconnection": False,
            "staging414": False,
            "g1": False,
        },
    }


# ---------------------------------------------------------------------------
# Pure offline evaluators (unit-tested with positive and negative cases)
# ---------------------------------------------------------------------------


def evaluate_sole_admin_invariant(
    users: list[dict[str, Any]],
    grbs: list[dict[str, Any]],
    auth_config: dict[str, Any],
    hide_local_feature: dict[str, Any],
    tokens: list[dict[str, Any]],
    ping_status: int,
    ping_body: bytes,
) -> dict[str, Any]:
    enabled_humans = [
        u.get("metadata", {}).get("name", "")
        for u in users
        if u.get("enabled", True) is True
        and not any(str(p).startswith("system://") for p in (u.get("principalIds") or []))
    ]
    bootstrap_enabled = any(
        u.get("username") == "admin" and u.get("enabled", True) is True
        for u in users
    )
    admin_grb_users = sorted({
        g.get("userName", "")
        for g in grbs
        if g.get("globalRoleName") == "admin" and g.get("userName")
    })
    sole_admin_ok = (
        enabled_humans == [SOLE_ADMIN_RANCHER_USER_ID]
        and not bootstrap_enabled
        and admin_grb_users == [SOLE_ADMIN_RANCHER_USER_ID]
    )

    oidc_ok = (
        auth_config.get("enabled") is True
        and auth_config.get("accessMode") == "restricted"
        and auth_config.get("allowedPrincipalIds") == [SOLE_ADMIN_KEYCLOAK_PRINCIPAL]
        and auth_config.get("groupSearchEnabled") is False
    )
    hide_local_ok = hide_local_feature.get("spec", {}).get("value") is True

    active_user_local_tokens = [
        t.get("metadata", {}).get("name", "")
        for t in tokens
        if t.get("authProvider") == "local"
        and not t.get("expired", False)
        and t.get("userId") in set(enabled_humans) | {SOLE_ADMIN_RANCHER_USER_ID}
    ]
    zero_local_tokens_ok = len(active_user_local_tokens) == 0
    ping_ok = ping_status == 200 and ping_body.strip() == b"pong"

    passed = sole_admin_ok and oidc_ok and hide_local_ok and zero_local_tokens_ok and ping_ok
    return {
        "passed": passed,
        "enabledHumanUsers": enabled_humans,
        "bootstrapLocalAdminEnabled": bootstrap_enabled,
        "adminGlobalRoleBindingUsers": admin_grb_users,
        "deputyPresent": len(enabled_humans) > 1 or any(u != SOLE_ADMIN_RANCHER_USER_ID for u in admin_grb_users),
        "restrictedKeycloakOidcVerified": oidc_ok,
        "hideLocalAuthProviderTrue": hide_local_ok,
        "activeUserLocalTokenCount": len(active_user_local_tokens),
        "rancherPingPositiveControlOk": ping_ok,
    }


def evaluate_unentitled_denials(
    positive_controls: dict[str, int],
    principal_results: dict[str, dict[str, Any]],
    sar_results: dict[str, dict[str, bool]],
) -> dict[str, Any]:
    pos_ok = (
        positive_controls.get("rancherPingHttp") == 200
        and positive_controls.get("rancherPublicAuthProvidersHttp") == 200
        and positive_controls.get("mgmtK3sAdminApiHttp") == 200
        and positive_controls.get("workloadAdminApiHttp") == 200
    )

    all_principals_denied = True
    per_principal: dict[str, Any] = {}
    for p in UNENTITLED_PRINCIPALS:
        cat = p["category"]
        rec = principal_results.get(cat)
        require(isinstance(rec, dict), f"missing-unentitled-principal-result:{cat}")
        rancher_probes = rec.get("rancherHttpProbes", {})
        rancher_all_denied = (
            set(rancher_probes.keys()) == {pr["id"] for pr in RANCHER_FORBIDDEN_PROBES}
            and all(st in (401, 403) for st in rancher_probes.values())
        )
        direct_k8s_status = rec.get("directK8sForbiddenProbeHttp")
        direct_k8s_403 = direct_k8s_status == 403
        sar_map = sar_results.get(cat, {})
        sar_all_false = (
            set(sar_map.keys()) == {c["id"] for c in MGMT_SAR_CHECKS}
            and all(v is False for v in sar_map.values())
        )
        cat_ok = rancher_all_denied and direct_k8s_403 and sar_all_false
        if not cat_ok:
            all_principals_denied = False
        per_principal[cat] = {
            "label": p["label"],
            "rancherHttpProbes": rancher_probes,
            "rancherAllDenied401Or403": rancher_all_denied,
            "directK8sForbiddenProbeHttp": direct_k8s_status,
            "directK8sAuthenticated403Verified": direct_k8s_403,
            "mgmtSarResults": sar_map,
            "mgmtSarAllDenied": sar_all_false,
            "passed": cat_ok,
        }

    admin_sar = sar_results.get("sole-admin-positive-control", {})
    admin_sar_ok = (
        set(admin_sar.keys()) == {c["id"] for c in MGMT_SAR_CHECKS}
        and all(v is True for v in admin_sar.values())
    )

    return {
        "passed": pos_ok and all_principals_denied and admin_sar_ok,
        "servicePositiveControls": positive_controls,
        "servicePositiveControlsOk": pos_ok,
        "mgmtSarPositiveControlOk": admin_sar_ok,
        "principals": per_principal,
    }


def evaluate_outage_drill(outage: dict[str, Any]) -> dict[str, Any]:
    pre_reach = outage.get("preOutageKeycloakReachableFromRancherPod") is True
    kc_unreach = outage.get("keycloakUnreachableFromRancherPod") is True
    providers = outage.get("publicAuthProviders", [])
    ui_refused = (
        isinstance(providers, list)
        and "local" not in providers
        and outage.get("localProviderGetHttp") == 404
    )
    api_refused = outage.get("localApiLoginPostHttp") == 404
    cli_refused = (
        outage.get("localCliLoginPostHttp") == 404
        and outage.get("oidcCliLoginPostHttp") not in (200, 201, None)
    )
    unauth_denied = (
        outage.get("unauthClustersHttp") == 401
        and outage.get("unauthProxyHttp") in (401, 403)
    )
    pub_dns = outage.get("publicDnsDuringOutage", {})
    pub_dns_ok = (
        pub_dns.get("positiveControlRcode") == "NOERROR"
        and int(pub_dns.get("positiveControlAnswers", 0)) >= 1
        and pub_dns.get("rancherRcode") == "NXDOMAIN"
        and int(pub_dns.get("rancherAnswers", 0)) == 0
    )
    maint = outage.get("directNativeNode1Maintenance", {})
    maint_ok = (
        maint.get("kubeSystemUid") == WORKLOAD_KUBE_SYSTEM_UID
        and maint.get("createHttp") in (200, 201)
        and maint.get("readbackHttp") == 200
        and maint.get("patchHttp") == 200
        and maint.get("patchVerified") is True
        and maint.get("deleteHttp") == 200
        and maint.get("postDeleteGetHttp") == 404
    )
    mgmt_native_ok = (
        outage.get("independentNativeMgmtK3sNodeReady") is True
        and outage.get("independentNativeMgmtK3sUidMatched") is True
    )
    passed = (
        pre_reach
        and kc_unreach
        and ui_refused
        and api_refused
        and cli_refused
        and unauth_denied
        and pub_dns_ok
        and maint_ok
        and mgmt_native_ok
    )
    return {
        "passed": passed,
        "preOutageKeycloakReachableFromRancherPod": pre_reach,
        "keycloakUnreachableFromRancherPod": kc_unreach,
        "localUiSignInRefused": ui_refused,
        "localApiSignInRefused": api_refused,
        "localCliSignInRefused": cli_refused,
        "unauthenticatedAccessDenied": unauth_denied,
        "publicDnsAbsentDuringOutage": pub_dns_ok,
        "directNativeMaintenancePassed": maint_ok,
        "independentNativeMgmtK3sPassed": mgmt_native_ok,
        "details": outage,
    }


def evaluate_post_outage_recovery(rec: dict[str, Any]) -> dict[str, Any]:
    block_removed = rec.get("outageBlockRuleRemoved") is True
    kc_restored = rec.get("keycloakReachableFromRancherPodAfterRestore") is True
    mfa_ok = (
        rec.get("postOutageAdminClusterGetHttp") == 200
        and rec.get("postOutageClusterState") == "active"
        and rec.get("postOutageFreshKeycloakTokenObserved") is True
    )
    revoked_still_denied = (
        rec.get("revokedTokenProbeHttp") == 401
        and rec.get("remainingUserLocalTokenCount") == 0
    )
    passed = block_removed and kc_restored and mfa_ok and revoked_still_denied
    return {
        "passed": passed,
        "outageBlockRuleRemoved": block_removed,
        "keycloakReachableAfterRestore": kc_restored,
        "postOutageKeycloakMfaVerified": mfa_ok,
        "revokedCredentialsStillDenied": revoked_still_denied,
        "details": rec,
    }


# ---------------------------------------------------------------------------
# Transport helpers (strict pinned CA, bearer-only K8s requests, UDP DNS)
# ---------------------------------------------------------------------------


def k8s_request(
    origin: urllib.parse.ParseResult,
    contexts: dict[bool, ssl.SSLContext],
    method: str,
    path: str,
    *,
    use_client_cert: bool = True,
    bearer_token: str | None = None,
    payload: dict[str, Any] | None = None,
    content_type: str = "application/json",
    timeout: float = HTTP_TIMEOUT,
    limit: int = MAX_API_BYTES,
) -> tuple[int, bytes]:
    headers = {"Accept": "application/json", "Connection": "close"}
    body_bytes: bytes | None = None
    if payload is not None:
        body_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        headers["Content-Type"] = content_type
    if bearer_token is not None:
        require(not use_client_cert, "cannot-combine-client-cert-and-bearer-token")
        headers["Authorization"] = f"Bearer {bearer_token}"
    conn = http.client.HTTPSConnection(
        origin.hostname,
        origin.port or 443,
        timeout=timeout,
        context=contexts[use_client_cert],
    )
    try:
        conn.request(method, path, body=body_bytes, headers=headers)
        resp = conn.getresponse()
        data = resp.read(limit + 1)
        require(len(data) <= limit, f"k8s-response-over-limit:{path}")
        require(resp.status not in (301, 302, 303, 307, 308), "unexpected-redirect")
        return resp.status, data
    finally:
        conn.close()


def rancher_https_request(
    ca_pem_path: Path,
    method: str,
    path: str,
    *,
    payload: dict[str, Any] | None = None,
    extra_headers: dict[str, str] | None = None,
    timeout: float = HTTP_TIMEOUT,
    limit: int = MAX_API_BYTES,
) -> tuple[int, bytes]:
    ctx = ssl.create_default_context(cafile=str(ca_pem_path))
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    headers = {"Accept": "application/json", "Connection": "close"}
    body_bytes: bytes | None = None
    if payload is not None:
        body_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if extra_headers:
        headers.update(extra_headers)
    conn = http.client.HTTPSConnection(RANCHER_HOST, 443, timeout=timeout, context=ctx)
    try:
        conn.request(method, path, body=body_bytes, headers=headers)
        resp = conn.getresponse()
        data = resp.read(limit + 1)
        require(len(data) <= limit, f"rancher-response-over-limit:{path}")
        require(resp.status not in (301, 302, 303, 307, 308), "unexpected-rancher-redirect")
        return resp.status, data
    finally:
        conn.close()


def udp_dns_a_query(resolver_ip: str, qname: str, timeout: float = 5.0) -> dict[str, Any]:
    txid = random.randint(1, 65534)
    labels = b"".join(bytes([len(p)]) + p.encode("ascii") for p in qname.rstrip(".").split(".")) + b"\x00"
    pkt = struct.pack("!HHHHHH", txid, 0x0100, 1, 0, 0, 0) + labels + struct.pack("!HH", 1, 1)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        sock.sendto(pkt, (resolver_ip, 53))
        resp, _ = sock.recvfrom(4096)
    finally:
        sock.close()
    require(len(resp) >= 12, "short-dns-response")
    r_txid, flags, _, ancount, _, _ = struct.unpack("!HHHHHH", resp[:12])
    require(r_txid == txid, "dns-txid-mismatch")
    rcode_num = flags & 0x000F
    rcode_map = {0: "NOERROR", 2: "SERVFAIL", 3: "NXDOMAIN", 5: "REFUSED"}
    return {
        "resolver": resolver_ip,
        "qname": qname,
        "rcode": rcode_map.get(rcode_num, f"RCODE_{rcode_num}"),
        "answers": ancount,
    }


def _mint_short_lived_token(
    origin: urllib.parse.ParseResult,
    contexts: dict[bool, ssl.SSLContext],
    namespace: str,
    service_account: str,
) -> str:
    st, raw = k8s_request(
        origin,
        contexts,
        "POST",
        f"/api/v1/namespaces/{namespace}/serviceaccounts/{service_account}/token",
        use_client_cert=True,
        payload={
            "apiVersion": "authentication.k8s.io/v1",
            "kind": "TokenRequest",
            "spec": {"expirationSeconds": 600},
        },
    )
    require(st in (200, 201), f"token-request-failed:{namespace}/{service_account}:{st}")
    doc = _loads_strict(raw)
    tok = doc.get("status", {}).get("token", "")
    require(isinstance(tok, str) and len(tok) >= 32, f"empty-token-request:{namespace}/{service_account}")
    return tok


# ---------------------------------------------------------------------------
# Prepare / Check / Execute lifecycle
# ---------------------------------------------------------------------------


def prepare(ns: argparse.Namespace) -> dict[str, Any]:
    req_dir = pres.validate_external_request_dir(ns.request_dir)
    require(not os.path.lexists(req_dir), "request-dir-already-exists")

    custody = mgmt_capture.custody_inputs(ns)
    wl_cfg = pres.workload_kubeconfig_binding(ns.workload_kubeconfig)
    mg_cfg = mgmt_identity.binding(ns.management_kubeconfig)
    prior_mgmt = mgmt_capture.prior_identity(ns.prior_management_identity, custody, mg_cfg)

    require(ns.rancher_ca.is_file() and not ns.rancher_ca.is_symlink(), "invalid-rancher-ca")
    ca_bound = mgmt_identity.bound(ns.rancher_ca)
    require(ca_bound["sha256"] == RANCHER_CA_CRT_SHA256, "rancher-ca-digest-mismatch")

    _, mgmt_host = pres.parse_ssh_target(ns.mgmt_ssh)
    mgmt_ssh_target = {
        "spec": ns.mgmt_ssh,
        **pres.extract_pinned_host_keys(ns.known_hosts, mgmt_host),
    }

    begin = native.parse_time(ns.begin_utc) if ns.begin_utc else native.timestamp()
    end = native.parse_time(ns.end_utc) if ns.end_utc else begin + WINDOW_LIMIT
    require(begin < end <= begin + WINDOW_LIMIT and end > native.timestamp(), "invalid-window")

    packet: dict[str, Any] = {
        "attemptId": req_dir.name,
        "operator": DEFAULT_PRINCIPAL,
        "vantage": {"hostname": socket.gethostname(), "uid": os.getuid()},
        "window": {"beginUtc": begin.isoformat(), "endUtc": end.isoformat()},
        "workloadNative": wl_cfg,
        "managementNative": mg_cfg,
        "priorManagementIdentity": prior_mgmt,
        "rancherCa": ca_bound,
        "mgmtSshTarget": mgmt_ssh_target,
        "custody": custody,
        "tools": bound_tools(),
        "baselines": comparison_inputs(),
        "scopeSha256": _sha256_bytes(scope_bytes()),
    }

    native.ssl_contexts({"native": wl_cfg})
    native.ssl_contexts({"native": mg_cfg})
    mgmt_identity.check_custody(custody)

    req_dir.mkdir(mode=0o700)
    enc_path = req_dir / "input.json.age"
    native.store(enc_path, native.canon(packet), custody)
    cipher = enc_path.read_bytes()
    decision = decision_for(packet, cipher)
    scope_path = req_dir / "scope.json"
    approval_path = req_dir / "approval.json"
    for p, content in ((scope_path, scope_bytes()), (approval_path, native.canon(decision))):
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            os.write(fd, content)
        finally:
            os.close(fd)

    return {
        "status": "unsigned-request-prepared",
        "attemptId": req_dir.name,
        "requestDir": str(req_dir),
        "approvalSha256": _sha256_file(approval_path),
        "scopeSha256": _sha256_file(scope_path),
        "window": packet["window"],
        "liveConnectionsMade": 0,
    }


def validate_request(ns: argparse.Namespace, *, signed: bool) -> tuple[dict[str, Any], str, dt.datetime, dt.datetime, Path]:
    req_dir = pres.validate_external_request_dir(ns.request_dir)
    native.check_private(req_dir, directory=True)
    raw = mgmt_capture.private_read(req_dir / "approval.json")
    decision = _loads_strict(raw)
    require(isinstance(decision, dict), "invalid-approval-json")

    if signed:
        sig_raw = mgmt_capture.private_read(req_dir / "approval.json.sig")
        bound_tools()
        verify_detached_signature(
            raw,
            sig_raw.decode("ascii"),
            principal=DEFAULT_PRINCIPAL,
            pinned_fp=DEFAULT_PINNED_FP,
            namespace=NAMESPACE,
        )

    start = native.parse_time(decision["window"]["beginUtc"])
    end = native.parse_time(decision["window"]["endUtc"])
    require(start < end <= start + WINDOW_LIMIT and end > native.timestamp(), "invalid-or-expired-window")
    require(not signed or start <= native.timestamp(), "approval-window-not-open")

    custody = mgmt_capture.custody_inputs(ns)
    cipher = mgmt_capture.private_read(req_dir / "input.json.age")
    require(
        decision.get("ciphertextSha256") == _sha256_bytes(cipher)
        and decision.get("ageSha256") == custody["age"]["sha256"]
        and decision.get("entrypointSha256") == _sha256_file(Path(__file__))
        and decision.get("procedureSha256") == _sha256_file(PROCEDURE),
        "decision-binding-changed",
    )

    wl_cfg = pres.workload_kubeconfig_binding(ns.workload_kubeconfig)
    mg_cfg = mgmt_identity.binding(ns.management_kubeconfig)
    prior_mgmt = mgmt_capture.prior_identity(ns.prior_management_identity, custody, mg_cfg)
    ca_bound = mgmt_identity.bound(ns.rancher_ca)
    require(ca_bound["sha256"] == RANCHER_CA_CRT_SHA256, "rancher-ca-digest-mismatch")

    packet = mgmt_capture.decrypt(cipher, custody)
    require(
        raw == native.canon(decision_for(packet, cipher))
        and packet.get("attemptId") == req_dir.name
        and packet.get("operator") == DEFAULT_PRINCIPAL
        and packet.get("vantage") == {"hostname": socket.gethostname(), "uid": os.getuid()}
        and packet.get("workloadNative") == wl_cfg
        and packet.get("managementNative") == mg_cfg
        and packet.get("priorManagementIdentity") == prior_mgmt
        and packet.get("rancherCa") == ca_bound
        and packet.get("custody") == custody
        and packet.get("tools") == bound_tools()
        and packet.get("baselines") == comparison_inputs()
        and packet.get("scopeSha256") == _sha256_bytes(scope_bytes())
        and mgmt_capture.private_read(req_dir / "scope.json") == scope_bytes(),
        "packet-binding-changed",
    )
    native.ssl_contexts({"native": wl_cfg})
    native.ssl_contexts({"native": mg_cfg})
    mgmt_identity.check_custody(custody)
    ev_dir = req_dir / "evidence"
    require(not os.path.lexists(ev_dir), "attempt-already-claimed")
    return packet, _sha256_bytes(raw), start, end, ev_dir


def execute(ns: argparse.Namespace) -> dict[str, Any]:
    packet, decision_sha, start, end, ev_dir = validate_request(ns, signed=True)
    require(start <= native.timestamp() < end, "approval-window-not-open")
    ev_dir.mkdir(mode=0o700)  # Atomic one-shot claim

    def keep(filename: str, data: dict[str, Any]) -> str:
        out_path = ev_dir / filename
        native.store(out_path, native.canon(data), packet["custody"])
        return _sha256_file(out_path)

    claimed_at = native.timestamp().isoformat()
    keep("intent.json.age", {
        "attemptId": packet["attemptId"],
        "decisionSha256": decision_sha,
        "scopeSha256": packet["scopeSha256"],
        "claimedAtUtc": claimed_at,
    })

    ca_path = Path(packet["rancherCa"]["path"])
    mgmt_ssh = packet["mgmtSshTarget"]

    try:
        wl_origin, wl_ctx = native.ssl_contexts({"native": packet["workloadNative"]})
        mg_origin, mg_ctx = native.ssl_contexts({"native": packet["managementNative"]})

        # Verify direct cluster identities first
        st, raw_wl_ns = k8s_request(wl_origin, wl_ctx, "GET", "/api/v1/namespaces/kube-system")
        require(st == 200 and _loads_strict(raw_wl_ns).get("metadata", {}).get("uid") == WORKLOAD_KUBE_SYSTEM_UID, "workload-uid-mismatch")
        st, raw_wl_ver = k8s_request(wl_origin, wl_ctx, "GET", "/version")
        require(st == 200 and _loads_strict(raw_wl_ver).get("gitVersion") == EXPECTED_WORKLOAD_VERSION, "workload-version-mismatch")

        st, raw_mg_ns = k8s_request(mg_origin, mg_ctx, "GET", "/api/v1/namespaces/kube-system")
        require(st == 200 and _loads_strict(raw_mg_ns).get("metadata", {}).get("uid") == packet["priorManagementIdentity"]["uid"], "management-uid-mismatch")
        st, raw_mg_ver = k8s_request(mg_origin, mg_ctx, "GET", "/version")
        require(st == 200 and _loads_strict(raw_mg_ver).get("gitVersion") == EXPECTED_MANAGEMENT_VERSION, "management-version-mismatch")

        # Block 1: Sole-Administrator & restricted OIDC invariant
        st_u, raw_users = k8s_request(mg_origin, mg_ctx, "GET", "/apis/management.cattle.io/v3/users")
        st_g, raw_grbs = k8s_request(mg_origin, mg_ctx, "GET", "/apis/management.cattle.io/v3/globalrolebindings")
        st_a, raw_auth = k8s_request(mg_origin, mg_ctx, "GET", "/apis/management.cattle.io/v3/authconfigs/keycloakoidc")
        st_f, raw_feat = k8s_request(mg_origin, mg_ctx, "GET", "/apis/management.cattle.io/v3/features/hide-local-auth-provider")
        st_t, raw_toks = k8s_request(mg_origin, mg_ctx, "GET", "/apis/management.cattle.io/v3/tokens")
        require(all(s == 200 for s in (st_u, st_g, st_a, st_f, st_t)), "sole-admin-invariant-read-failed")
        ping_st, ping_body = rancher_https_request(ca_path, "GET", "/ping")
        pub_prov_st, _ = rancher_https_request(ca_path, "GET", "/v3-public/authProviders")

        sole_admin_inv = evaluate_sole_admin_invariant(
            _loads_strict(raw_users).get("items", []),
            _loads_strict(raw_grbs).get("items", []),
            _loads_strict(raw_auth),
            _loads_strict(raw_feat),
            _loads_strict(raw_toks).get("items", []),
            ping_st,
            ping_body,
        )
        keep("01-sole-admin-invariant.json.age", sole_admin_inv)

        # Block 2: AC4 authenticated unentitled principal denials (zero JWTs stored!)
        positive_controls = {
            "rancherPingHttp": ping_st,
            "rancherPublicAuthProvidersHttp": pub_prov_st,
            "mgmtK3sAdminApiHttp": st_u,
            "workloadAdminApiHttp": 200,
        }
        principal_results: dict[str, dict[str, Any]] = {}
        sar_results: dict[str, dict[str, bool]] = {}

        for p in UNENTITLED_PRINCIPALS:
            cat = p["category"]
            if p["tokenSource"] == "management":
                jwt = _mint_short_lived_token(mg_origin, mg_ctx, p["namespace"], p["serviceAccount"])
                k8s_403_st, _ = k8s_request(
                    mg_origin, mg_ctx, "GET", "/api/v1/namespaces/cattle-system/secrets",
                    use_client_cert=False, bearer_token=jwt,
                )
            else:
                jwt = _mint_short_lived_token(wl_origin, wl_ctx, p["namespace"], p["serviceAccount"])
                k8s_403_st, _ = k8s_request(
                    wl_origin, wl_ctx, "GET", "/api/v1/namespaces/openbao/secrets",
                    use_client_cert=False, bearer_token=jwt,
                )

            rancher_probes: dict[str, int] = {}
            for pr in RANCHER_FORBIDDEN_PROBES:
                p_st, _ = rancher_https_request(
                    ca_path,
                    pr["method"],
                    pr["path"],
                    payload=pr["body"],
                    extra_headers={"Authorization": f"Bearer {jwt}"},
                )
                rancher_probes[pr["id"]] = p_st
            jwt = ""  # discard immediately from RAM

            principal_results[cat] = {
                "rancherHttpProbes": rancher_probes,
                "directK8sForbiddenProbeHttp": k8s_403_st,
            }

            sar_map: dict[str, bool] = {}
            for chk in MGMT_SAR_CHECKS:
                ra: dict[str, Any] = {"verb": chk["verb"], "group": chk["group"], "resource": chk["resource"]}
                if chk["namespace"]:
                    ra["namespace"] = chk["namespace"]
                s_st, s_raw = k8s_request(
                    mg_origin, mg_ctx, "POST", "/apis/authorization.k8s.io/v1/subjectaccessreviews",
                    use_client_cert=True,
                    payload={"apiVersion": "authorization.k8s.io/v1", "kind": "SubjectAccessReview", "spec": {"user": p["sarUser"], "resourceAttributes": ra}},
                )
                require(s_st in (200, 201), f"mgmt-sar-failed:{cat}:{chk['id']}:{s_st}")
                sar_map[chk["id"]] = bool(_loads_strict(s_raw).get("status", {}).get("allowed"))
            sar_results[cat] = sar_map

        # Positive control SAR on management K3s for system:admin
        admin_sar_map: dict[str, bool] = {}
        for chk in MGMT_SAR_CHECKS:
            ra = {"verb": chk["verb"], "group": chk["group"], "resource": chk["resource"]}
            if chk["namespace"]:
                ra["namespace"] = chk["namespace"]
            s_st, s_raw = k8s_request(
                mg_origin, mg_ctx, "POST", "/apis/authorization.k8s.io/v1/subjectaccessreviews",
                use_client_cert=True,
                payload={"apiVersion": "authorization.k8s.io/v1", "kind": "SubjectAccessReview", "spec": {"user": "system:admin", "groups": ["system:masters"], "resourceAttributes": ra}},
            )
            require(s_st in (200, 201), f"mgmt-admin-sar-failed:{chk['id']}:{s_st}")
            admin_sar_map[chk["id"]] = bool(_loads_strict(s_raw).get("status", {}).get("allowed"))
        sar_results["sole-admin-positive-control"] = admin_sar_map

        ac4_denials = evaluate_unentitled_denials(positive_controls, principal_results, sar_results)
        keep("02-ac4-unentitled-denials.json.age", ac4_denials)

        # Block 3: AC13 full Keycloak-unavailable outage drill (guaranteed nftables + canary cleanup)
        # First clear any stale rule and prove pre-outage OIDC reachability from rancher Pod
        pres.pinned_ssh_run(mgmt_ssh["spec"], mgmt_ssh["knownHostsLines"], OUTAGE_BLOCK_DELETE_CMD)
        pre_oidc_raw = pres.pinned_ssh_run(mgmt_ssh["spec"], mgmt_ssh["knownHostsLines"], RANCHER_POD_OIDC_CMD)
        pre_oidc_doc = _loads_strict(pre_oidc_raw)
        pre_reach = isinstance(pre_oidc_doc, dict) and pre_oidc_doc.get("issuer") == KEYCLOAK_ISSUER
        require(pre_reach, "pre-outage-rancher-pod-keycloak-unreachable")

        outage_started_at = native.timestamp().isoformat()
        block_inserted = False
        block_removed = False
        canary_created = False
        outage_raw: dict[str, Any] = {
            "method": "temporary-rancher-mgmt-nftables-reject-zero-production-impact",
            "outageStartedAtUtc": outage_started_at,
            "preOutageKeycloakReachableFromRancherPod": pre_reach,
        }

        try:
            pres.pinned_ssh_run(mgmt_ssh["spec"], mgmt_ssh["knownHostsLines"], OUTAGE_BLOCK_INSERT_CMD)
            block_inserted = True

            # Verify Keycloak unreachable from rancher pod
            kc_unreach = False
            try:
                pres.pinned_ssh_run(mgmt_ssh["spec"], mgmt_ssh["knownHostsLines"], RANCHER_POD_OIDC_CMD)
            except BindingError:
                kc_unreach = True
            outage_raw["keycloakUnreachableFromRancherPod"] = kc_unreach

            # Local UI, API, and CLI sign-in refusal + unauthenticated denial during outage
            st_provs, raw_provs = rancher_https_request(ca_path, "GET", "/v3-public/authProviders")
            provs_ids = [item.get("id") for item in _loads_strict(raw_provs).get("data", [])] if st_provs == 200 else []
            st_local_get, _ = rancher_https_request(ca_path, "GET", "/v3-public/localProviders/local")
            st_local_api, _ = rancher_https_request(
                ca_path, "POST", "/v3-public/localProviders/local?action=login",
                payload={"username": "admin", "password": "not-a-real-password"},
            )
            st_local_cli, _ = rancher_https_request(
                ca_path, "POST", "/v3-public/localProviders/local?action=login",
                payload={"username": "admin", "password": "not-a-real-password", "responseType": "json", "description": "rancher-cli-outage-probe"},
                extra_headers={"User-Agent": "rancher-cli/2.16.0"},
            )
            st_oidc_cli, _ = rancher_https_request(
                ca_path, "POST", "/v3-public/keyCloakOIDCProviders/keycloakoidc?action=login",
                payload={"code": "s428-invalid-outage-code", "responseType": "json"},
                extra_headers={"User-Agent": "rancher-cli/2.16.0"},
            )
            st_unauth_clusters, _ = rancher_https_request(ca_path, "GET", "/v3/clusters")
            st_unauth_proxy, _ = rancher_https_request(ca_path, "GET", f"/k8s/clusters/{IMPORTED_CLUSTER_ID}/api/v1/namespaces/kube-system")

            outage_raw.update({
                "publicAuthProviders": provs_ids,
                "localProviderGetHttp": st_local_get,
                "localApiLoginPostHttp": st_local_api,
                "localCliLoginPostHttp": st_local_cli,
                "oidcCliLoginPostHttp": st_oidc_cli,
                "unauthClustersHttp": st_unauth_clusters,
                "unauthProxyHttp": st_unauth_proxy,
            })

            # Public DNS check during outage
            dns_pos = udp_dns_a_query(PUBLIC_DNS_RESOLVER, "example.com.")
            dns_ran = udp_dns_a_query(PUBLIC_DNS_RESOLVER, f"{RANCHER_HOST}.")
            outage_raw["publicDnsDuringOutage"] = {
                "resolver": PUBLIC_DNS_RESOLVER,
                "positiveControlRcode": dns_pos["rcode"],
                "positiveControlAnswers": dns_pos["answers"],
                "rancherRcode": dns_ran["rcode"],
                "rancherAnswers": dns_ran["answers"],
            }

            # Representative authorized direct native maintenance on node1 (create/readback/patch/delete canary CM)
            cm_path = f"/api/v1/namespaces/{CANARY_CM_NAMESPACE}/configmaps/{CANARY_CM_NAME}"
            maint_info: dict[str, Any] = {}
            try:
                st_n_uid, raw_n_uid = k8s_request(wl_origin, wl_ctx, "GET", "/api/v1/namespaces/kube-system")
                maint_info["kubeSystemUid"] = _loads_strict(raw_n_uid).get("metadata", {}).get("uid") if st_n_uid == 200 else None
                st_cr, _ = k8s_request(
                    wl_origin, wl_ctx, "POST", f"/api/v1/namespaces/{CANARY_CM_NAMESPACE}/configmaps",
                    payload={
                        "apiVersion": "v1",
                        "kind": "ConfigMap",
                        "metadata": {"name": CANARY_CM_NAME, "namespace": CANARY_CM_NAMESPACE, "labels": {"hexalith.io/drill": "s428-ac13"}},
                        "data": {"attemptId": packet["attemptId"], "phase": "created-during-keycloak-outage"},
                    },
                )
                maint_info["createHttp"] = st_cr
                if st_cr in (200, 201):
                    canary_created = True
                st_rb, _ = k8s_request(wl_origin, wl_ctx, "GET", cm_path)
                maint_info["readbackHttp"] = st_rb
                st_pt, raw_pt = k8s_request(
                    wl_origin, wl_ctx, "PATCH", cm_path,
                    payload={"metadata": {"annotations": {"hexalith.io/maintenance-verified": "true"}}},
                    content_type="application/merge-patch+json",
                )
                maint_info["patchHttp"] = st_pt
                maint_info["patchVerified"] = (
                    st_pt == 200
                    and _loads_strict(raw_pt).get("metadata", {}).get("annotations", {}).get("hexalith.io/maintenance-verified") == "true"
                )
                st_del, _ = k8s_request(wl_origin, wl_ctx, "DELETE", cm_path)
                maint_info["deleteHttp"] = st_del
                if st_del in (200, 202):
                    canary_created = False
                st_after, _ = k8s_request(wl_origin, wl_ctx, "GET", cm_path)
                maint_info["postDeleteGetHttp"] = st_after
            finally:
                if canary_created:
                    try:
                        k8s_request(wl_origin, wl_ctx, "DELETE", cm_path)
                    except Exception:
                        pass
            outage_raw["directNativeNode1Maintenance"] = maint_info

            # Independent direct native management K3s API access during outage
            st_m_uid, raw_m_uid = k8s_request(mg_origin, mg_ctx, "GET", "/api/v1/namespaces/kube-system")
            st_m_node, raw_m_node = k8s_request(mg_origin, mg_ctx, "GET", "/api/v1/nodes/rancher-mgmt")
            m_conds = _loads_strict(raw_m_node).get("status", {}).get("conditions", []) if st_m_node == 200 else []
            outage_raw["independentNativeMgmtK3sUidMatched"] = (
                st_m_uid == 200
                and _loads_strict(raw_m_uid).get("metadata", {}).get("uid") == packet["priorManagementIdentity"]["uid"]
            )
            outage_raw["independentNativeMgmtK3sNodeReady"] = any(
                c.get("type") == "Ready" and c.get("status") == "True" for c in m_conds
            )
        finally:
            if block_inserted:
                pres.pinned_ssh_run(mgmt_ssh["spec"], mgmt_ssh["knownHostsLines"], OUTAGE_BLOCK_DELETE_CMD)
                block_removed = True

        outage_ended_at = native.timestamp().isoformat()
        outage_raw["outageEndedAtUtc"] = outage_ended_at
        outage_drill = evaluate_outage_drill(outage_raw)
        keep("03-ac13-outage-drill.json.age", outage_drill)

        # Block 4: Post-outage recovery & fresh Keycloak MFA verification
        time.sleep(1)
        kc_restored = False
        try:
            post_oidc_raw = pres.pinned_ssh_run(mgmt_ssh["spec"], mgmt_ssh["knownHostsLines"], RANCHER_POD_OIDC_CMD)
            post_oidc_doc = _loads_strict(post_oidc_raw)
            kc_restored = isinstance(post_oidc_doc, dict) and post_oidc_doc.get("issuer") == KEYCLOAK_ISSUER
        except BindingError:
            kc_restored = False

        print("\n=== Post-Outage Recovery: Fresh Keycloak MFA Sign-In ===", file=sys.stderr)
        print(f"1. Close any prior private browser windows, then open a BRAND-NEW private window to https://{RANCHER_HOST}", file=sys.stderr)
        print("2. Sign in fresh with Keycloak (OIDC) + MFA (Browser with 2FA) as jpiquot@itaneo.com (do NOT reuse an earlier R_SESS cookie).", file=sys.stderr)
        print("3. Copy the NEW R_SESS cookie value (DevTools -> Application -> Cookies -> R_SESS).", file=sys.stderr)
        r_sess = getpass.getpass("Paste fresh post-outage R_SESS cookie (RAM-only, never saved): ").strip()
        require(bool(SESSION_COOKIE_RE.fullmatch(r_sess)), "invalid-r-sess-cookie-format")
        post_mfa_st, raw_post_cluster = rancher_https_request(
            ca_path, "GET", f"/v3/clusters/{IMPORTED_CLUSTER_ID}",
            extra_headers={"Cookie": f"R_SESS={r_sess}"},
        )
        r_sess = ""  # discard immediately from RAM
        post_cluster_state = _loads_strict(raw_post_cluster).get("state") if post_mfa_st == 200 else None

        # Verify fresh post-outage keycloakoidc token timestamp & 0 user local tokens & revoked token 401
        st_tok2, raw_tok2 = k8s_request(mg_origin, mg_ctx, "GET", "/apis/management.cattle.io/v3/tokens")
        require(st_tok2 == 200, "post-outage-token-read-failed")
        tok2_items = _loads_strict(raw_tok2).get("items", [])
        outage_end_dt = native.parse_time(outage_ended_at)
        fresh_kc_token = any(
            t.get("authProvider") == "keycloakoidc"
            and t.get("userId") == SOLE_ADMIN_RANCHER_USER_ID
            and not t.get("expired", False)
            and native.parse_time(t.get("metadata", {}).get("creationTimestamp", "1970-01-01T00:00:00Z")) >= outage_end_dt - dt.timedelta(seconds=15)
            for t in tok2_items
        )
        rem_local_tokens = sum(
            1 for t in tok2_items
            if t.get("authProvider") == "local"
            and not t.get("expired", False)
            and t.get("userId") == SOLE_ADMIN_RANCHER_USER_ID
        )
        revoked_st, _ = rancher_https_request(
            ca_path, "GET", f"/v3/clusters/{IMPORTED_CLUSTER_ID}",
            extra_headers={"Authorization": "Bearer token-s428revoked:000000000000000000000000000000000000000000000000000000"},
        )

        post_recovery = evaluate_post_outage_recovery({
            "outageBlockRuleRemoved": block_removed,
            "keycloakReachableFromRancherPodAfterRestore": kc_restored,
            "postOutageAdminClusterGetHttp": post_mfa_st,
            "postOutageClusterState": post_cluster_state,
            "postOutageFreshKeycloakTokenObserved": fresh_kc_token,
            "revokedTokenProbeHttp": revoked_st,
            "remainingUserLocalTokenCount": rem_local_tokens,
        })
        keep("04-ac13-post-outage-recovery.json.age", post_recovery)

        completed_at = native.timestamp().isoformat()
        require(native.parse_time(completed_at) <= end, "capture-completed-after-window")

        sanitized_result = {
            "schemaVersion": 1,
            "story": "4.28",
            "attemptId": packet["attemptId"],
            "status": "captured-and-verified",
            "claimedAtUtc": claimed_at,
            "completedAtUtc": completed_at,
            "verifiedWorkloadKubeSystemUid": WORKLOAD_KUBE_SYSTEM_UID,
            "standingMutations": 0,
            "credentialsExported": 0,
            "bindings": {
                "approvalSha256": decision_sha,
                "signatureSha256": _sha256_file(ns.request_dir / "approval.json.sig"),
                "scopeSha256": packet["scopeSha256"],
                "encryptedInputSha256": _sha256_file(ns.request_dir / "input.json.age"),
                "procedureSha256": _sha256_file(PROCEDURE),
                "entrypointSha256": _sha256_file(Path(__file__)),
                "ageSha256": packet["custody"]["age"]["sha256"],
            },
            "soleAdminInvariant": sole_admin_inv,
            "ac4UnentitledDenials": ac4_denials,
            "ac13OutageDrill": outage_drill,
            "ac13PostOutageRecovery": post_recovery,
            "acceptanceGranted": False,
        }
        keep("result.json.age", sanitized_result)
        res_path = ns.request_dir / "sanitized-result.json"
        fd = os.open(res_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            os.write(fd, (json.dumps(sanitized_result, indent=2) + "\n").encode("utf-8"))
        finally:
            os.close(fd)
        return sanitized_result
    except Exception:
        keep("stopped.json.age", {
            "attemptId": packet["attemptId"],
            "decisionSha256": decision_sha,
            "status": "stopped",
            "retryAuthorized": False,
        })
        raise


def _add_common_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--request-dir", type=Path, required=True)
    p.add_argument("--workload-kubeconfig", type=Path, required=True)
    p.add_argument("--management-kubeconfig", type=Path, required=True)
    p.add_argument("--prior-management-identity", type=Path, required=True)
    p.add_argument("--rancher-ca", type=Path, required=True)
    p.add_argument("--custody", type=Path, required=True)
    p.add_argument("--age", type=Path, required=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_prep = sub.add_parser("prepare", help="prepare unsigned encrypted AC4/AC13 request offline")
    _add_common_args(p_prep)
    p_prep.add_argument("--mgmt-ssh", required=True)
    p_prep.add_argument("--known-hosts", type=Path, required=True)
    p_prep.add_argument("--begin-utc", default=None)
    p_prep.add_argument("--end-utc", default=None)

    p_chk = sub.add_parser("check", help="verify unsigned or signed AC4/AC13 request offline")
    _add_common_args(p_chk)
    p_chk.add_argument("--signed", action="store_true")

    p_exec = sub.add_parser("execute", help="execute one signed AC4/AC13 qualification attempt")
    _add_common_args(p_exec)

    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            print(json.dumps(prepare(args), indent=2))
            return 0
        if args.command == "check":
            packet, dec_sha, _, end, _ = validate_request(args, signed=args.signed)
            print(json.dumps({
                "status": "verified-signed-request" if args.signed else "verified-unsigned-request",
                "attemptId": packet["attemptId"],
                "approvalSha256": dec_sha,
                "windowEndUtc": end.isoformat(),
                "liveConnectionsMade": 0,
            }, indent=2))
            return 0
        if args.command == "execute":
            out = execute(args)
            print(json.dumps({
                "status": out["status"],
                "attemptId": out["attemptId"],
                "soleAdminPassed": out["soleAdminInvariant"]["passed"],
                "ac4UnentitledDenialsPassed": out["ac4UnentitledDenials"]["passed"],
                "ac13OutageDrillPassed": out["ac13OutageDrill"]["passed"],
                "ac13PostOutageRecoveryPassed": out["ac13PostOutageRecovery"]["passed"],
                "acceptanceGranted": False,
            }, indent=2))
            return 0
    except (BindingError, AuthorityLineageError, ValueError, OSError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as exc:
        print(f"auth-outage closeout refused: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
