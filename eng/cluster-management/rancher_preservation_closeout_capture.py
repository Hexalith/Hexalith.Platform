#!/usr/bin/env python3
"""Prepare, check, or execute one signed Story 4.28 post-import preservation, smoke,
RBAC/admission, controller, CoreDNS, and containerd runtime-image/OS capture.

Offline `prepare` and `check` modes make zero network or SSH connections.
`execute` mode requires a valid detached Administrator SSH signature under
`hexalith-rancher-preservation-closeout`, atomically claims `evidence/` (one-shot),
runs strictly read-only HTTP/API/SSH checks with encrypted readback, and emits
sanitized `result.json` + `summary.md` with `acceptanceGranted: false`.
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
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import urllib.parse
from typing import Any

import yaml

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


HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
EVIDENCE_EPIC4 = REPO_ROOT / "_bmad-output/implementation-artifacts/evidence/epic-4"
EVIDENCE_428 = EVIDENCE_EPIC4 / "4-28"
PROCEDURE = HERE / "RANCHER-PRESERVATION-CLOSEOUT-ATTEMPT.md"
NAMESPACE = "hexalith-rancher-preservation-closeout"
WORKLOAD_KUBE_SYSTEM_UID = "b5860674-1d1e-4a3b-b413-e1bb3b9a4557"
EXPECTED_WORKLOAD_VERSION = "v1.36.7"
EXPECTED_MANAGEMENT_VERSION = "v1.36.7+k3s1"
EXPECTED_FORGEJO_VERSION = "16.0.5+gitea-1.22.0"
SOLE_ADMIN_CN = "hexalith-admin-jpiquot-20261206"
SOLE_ADMIN_RANCHER_USER_ID = "u-bfz73pp7eg"
IMPORTED_CLUSTER_ID = "c-ncwst"
IMPORTED_CLUSTER_NAME = "hexalith-node1"
ALLOWED_MGMT_SYSTEM_APPS = frozenset({
    "rancher",
    "rancher-webhook",
    "fleet-crd",
    "fleet",
    "fleet-agent",
    "fleet-agent-local",
    "rancher-backup-crd",
    "rancher-backup",
    "rancher-turtles",
    "rancher-turtles-crd",
    "system-upgrade-controller",
    "traefik",
    "traefik-crd",
})
# Config digests of unrun P3/P4 airgap Docker-save tarballs verified from signed P4 bundle
P4_SIGNED_BUNDLE_CONFIG_DIGESTS = frozenset({
    "sha256:bfaf2aa172074aff6a7e1f8fd7875122aec75e15eef4efe36aa2c673209ab07d",  # kuberlr-kubectl.tar
    "sha256:872d03fd261862fc58e673087ea87d33f4167fa276b4a5df2e0019d205ca6d04",  # rancher-shell.tar
})
ALLOWED_FLEET_TARGET_NAMESPACES = frozenset({
    "cattle-system",
    "cattle-fleet-system",
    "cattle-fleet-local-system",
})
SAR_SUBJECTS = (
    ("system:serviceaccount:cattle-system:cattle", "rancher-agent"),
    ("system:serviceaccount:cattle-fleet-system:fleet-agent", "downstream-fleet-agent"),
    ("system:serviceaccount:cattle-system:rancher-webhook", "rancher-webhook"),
    (SOLE_ADMIN_CN, "sole-administrator-positive-control"),
    ("system:serviceaccount:default:default", "unprivileged-negative-control"),
)
SAR_NAMESPACES = (
    "openbao",
    "ext-secrets-1-isolated",
    "hexalith-memories",
    "forgejo",
    "keycloak",
)
PSA_NAMESPACES = ("openbao", "ext-secrets-1-isolated")
PUBLIC_SMOKE_PROBES: tuple[dict[str, Any], ...] = (
    {
        "id": "keycloak-tache-oidc-discovery",
        "url": "https://auth.tache.ai/realms/tache/.well-known/openid-configuration",
        "expectedStatus": 200,
    },
    {
        "id": "keycloak-tache-jwks",
        "url": "https://auth.tache.ai/realms/tache/protocol/openid-connect/certs",
        "expectedStatus": 200,
    },
    {
        "id": "keycloak-master-realm-closed",
        "url": "https://auth.tache.ai/realms/master",
        "expectedStatus": 404,
    },
    {
        "id": "keycloak-master-discovery-closed",
        "url": "https://auth.tache.ai/realms/master/.well-known/openid-configuration",
        "expectedStatus": 404,
    },
    {
        "id": "forgejo-version",
        "url": "https://repository.tache.ai/api/v1/version",
        "expectedStatus": 200,
    },
    {
        "id": "registry-hexalith-v2-auth",
        "url": "https://registry.hexalith.com/v2/",
        "expectedStatus": 401,
    },
    {
        "id": "registry-tache-v2-auth",
        "url": "https://registry.tache.ai/v2/",
        "expectedStatus": 401,
    },
)

HTTP_TIMEOUT = 12
SSH_TIMEOUT = 20
MAX_API_BYTES = 8 * 1024 * 1024
MAX_PUBLIC_BYTES = 2 * 1024 * 1024
MAX_SSH_BYTES = 2 * 1024 * 1024
WINDOW_LIMIT = dt.timedelta(hours=2)
REQUEST_JSON = {"credential": True, "accept": "application/json"}

MGMT_SSH_COMMAND = (
    "set -eu; "
    "printf '__OS_RELEASE__\\n'; cat /etc/os-release; "
    "printf '\\n__UNAME__\\n'; uname -a; "
    "printf '\\n__MEDIA_INFO__\\n'; "
    "if [ -r /var/log/installer/media-info ]; then cat /var/log/installer/media-info; else printf 'ABSENT'; fi; "
    "printf '\\n__CRICTL_IMAGES__\\n'; sudo -n /usr/local/bin/k3s crictl images -o json"
)
NODE1_SSH_COMMAND = (
    "set -eu; "
    "printf '__CRICTL_IMAGES__\\n'; "
    "sudo -n /usr/bin/crictl --config /dev/null --runtime-endpoint unix:///run/containerd/containerd.sock --timeout 10s images -o json"
)
SSH_SPEC_RE = re.compile(r"^[A-Za-z0-9._-]+@[A-Za-z0-9.:_-]+$")
AUTHORIZATION = (
    "I approve one read-only preservation, smoke, RBAC/admission, controller, CoreDNS, and "
    "containerd runtime-image/OS capture attempt in the attached exact scope for the named "
    "operator, workstation, direct native API origins, pinned SSH hosts, and UTC window. "
    "Server-side dryRun=All PSA checks and SubjectAccessReview queries must persist zero objects. "
    "Stop on identity, TLS/host-key, scope, status, budget, or custody failure. No mutation, "
    "Rancher proxy call, credential export, or follow-on attempt is authorized."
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


def validate_external_request_dir(request_dir: Path, repo_root: Path = REPO_ROOT) -> Path:
    require(request_dir.is_absolute(), "request-dir-must-be-absolute")
    for part in (request_dir, *request_dir.parents):
        if part.is_symlink():
            raise BindingError("symlink-in-request-dir")
    resolved_repo = repo_root.resolve()
    resolved_dir = request_dir.resolve()
    if resolved_dir == resolved_repo or resolved_repo in resolved_dir.parents:
        raise BindingError("request-dir-must-be-outside-git")
    return request_dir


def scope() -> dict[str, Any]:
    return {
        "schemaVersion": 1,
        "story": "4.28",
        "namespace": NAMESPACE,
        "authorization": AUTHORIZATION,
        "expectedWorkloadKubeSystemUid": WORKLOAD_KUBE_SYSTEM_UID,
        "expectedWorkloadVersion": EXPECTED_WORKLOAD_VERSION,
        "expectedManagementVersion": EXPECTED_MANAGEMENT_VERSION,
        "expectedForgejoVersion": EXPECTED_FORGEJO_VERSION,
        "soleAdminCn": SOLE_ADMIN_CN,
        "importedClusterId": IMPORTED_CLUSTER_ID,
        "importedClusterName": IMPORTED_CLUSTER_NAME,
        "publicSmokeProbes": [dict(p) for p in PUBLIC_SMOKE_PROBES],
        "sarSubjects": [{"subject": s, "role": r} for s, r in SAR_SUBJECTS],
        "sarNamespaces": list(SAR_NAMESPACES),
        "psaDryRunNamespaces": list(PSA_NAMESPACES),
        "allowedManagementSystemApps": sorted(ALLOWED_MGMT_SYSTEM_APPS),
        "allowedFleetTargetNamespaces": sorted(ALLOWED_FLEET_TARGET_NAMESPACES),
        "sshCommands": {
            "rancherMgmt": MGMT_SSH_COMMAND,
            "node1": NODE1_SSH_COMMAND,
        },
        "budgets": {
            "windowMaxHours": 2,
            "httpTimeoutSeconds": HTTP_TIMEOUT,
            "sshTimeoutSeconds": SSH_TIMEOUT,
            "maxApiBytes": MAX_API_BYTES,
            "maxPublicBytes": MAX_PUBLIC_BYTES,
            "maxSshBytes": MAX_SSH_BYTES,
            "retries": 0,
            "redirects": 0,
            "persistedMutations": 0,
        },
    }


def scope_bytes() -> bytes:
    return native.canon(scope())


def workload_kubeconfig_binding(kubeconfig: Path) -> dict[str, Any]:
    native.check_private(kubeconfig)
    raw = kubeconfig.read_bytes()
    cfg = yaml.safe_load(raw)
    require(isinstance(cfg, dict), "invalid-workload-kubeconfig")
    require(
        all(isinstance(cfg.get(k), list) and len(cfg[k]) == 1 for k in ("clusters", "contexts", "users")),
        "ambiguous-workload-kubeconfig",
    )
    (ctx,), (cluster_entry,), (user_entry,) = (cfg[k] for k in ("contexts", "clusters", "users"))
    require(
        ctx.get("context") == {"cluster": cluster_entry.get("name"), "user": user_entry.get("name")},
        "unexpected-workload-context",
    )
    cluster = cluster_entry.get("cluster")
    user = user_entry.get("user")
    require(isinstance(cluster, dict) and isinstance(user, dict), "invalid-workload-cluster-or-user")
    server = cluster.get("server", "")
    parsed = urllib.parse.urlparse(server)
    require(
        parsed.scheme == "https"
        and bool(parsed.hostname)
        and set(cluster.keys()) == {"server", "certificate-authority-data"}
        and set(user.keys()) == native.CLIENT_FIELDS,
        "unexpected-workload-origin-or-auth",
    )
    return {
        "credentialRef": str(kubeconfig),
        "context": ctx["name"],
        "configurationSha256": native.digest(raw),
        "caSha256": native.digest(native.liquid(cluster["certificate-authority-data"])),
        "clientCertificateSha256": native.digest(native.liquid(user["client-certificate-data"])),
        "origin": server,
        "tlsServerName": parsed.hostname,
    }


def extract_pinned_host_keys(known_hosts: Path, host: str) -> dict[str, Any]:
    require(known_hosts.is_file() and not known_hosts.is_symlink(), "invalid-known-hosts")
    proc = subprocess.run(
        ["/usr/bin/ssh-keygen", "-F", host, "-f", str(known_hosts)],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    require(proc.returncode == 0, f"missing-pinned-ssh-host-key:{host}")
    lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    require(len(lines) >= 1, f"missing-pinned-ssh-host-key:{host}")
    fingerprints: list[str] = []
    for line in lines:
        fp_proc = subprocess.run(
            ["/usr/bin/ssh-keygen", "-lf", "-"],
            input=line + "\n",
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        require(fp_proc.returncode == 0, f"invalid-pinned-ssh-host-key:{host}")
        parts = fp_proc.stdout.strip().split()
        require(len(parts) >= 2 and parts[1].startswith("SHA256:"), f"invalid-ssh-host-fingerprint:{host}")
        fingerprints.append(parts[1])
    joined = "\n".join(lines) + "\n"
    return {
        "host": host,
        "knownHostsLines": lines,
        "fingerprints": sorted(set(fingerprints)),
        "linesSha256": _sha256_bytes(joined.encode("utf-8")),
    }


def parse_ssh_target(spec: str) -> tuple[str, str]:
    require(isinstance(spec, str) and bool(SSH_SPEC_RE.fullmatch(spec)), f"invalid-ssh-target:{spec}")
    user, host = spec.split("@", 1)
    return user, host


def comparison_inputs() -> list[dict[str, str]]:
    files = (
        EVIDENCE_EPIC4 / "4-1/20261202t1310z-hop2/summary.md",
        EVIDENCE_428 / "s428-stage-p3-artifacts-20261206/artifact-ledger.json",
        EVIDENCE_428 / "s428-stage-p4-install-20261206/result.json",
        EVIDENCE_428 / "s428-stage-p6-import-20261206/result.json",
        EVIDENCE_428 / "management-image-archive-reconciliation.json",
        EVIDENCE_428 / "s428-closeout-disposition-20261208/decision.json",
        EVIDENCE_428 / "s428-closeout-disposition-20261208/decision.json.sig",
    )
    return [mgmt_identity.bound(p) for p in files]


def bound_tools() -> list[dict[str, str]]:
    ssh_keygen = shutil.which("ssh-keygen")
    ssh_bin = shutil.which("ssh")
    require(
        ssh_keygen is not None and Path(ssh_keygen).resolve() == Path("/usr/bin/ssh-keygen"),
        "unexpected-ssh-keygen",
    )
    require(
        ssh_bin is not None and Path(ssh_bin).resolve() == Path("/usr/bin/ssh"),
        "unexpected-ssh-binary",
    )
    files = [
        Path(__file__),
        PROCEDURE,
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
        "sshHostPinsSha256": _sha256_bytes(native.canon(packet["sshTargets"])),
        "baselineCorefileSha256": packet["baselineCorefileSha256"],
        "releases": {
            "story428Acceptance": False,
            "restoredManagerReconnection": False,
            "staging414": False,
            "g1": False,
        },
    }


# ---------------------------------------------------------------------------
# Pure offline evaluators (unit-tested directly with positive/negative cases)
# ---------------------------------------------------------------------------


def evaluate_public_smoke(responses: dict[str, dict[str, Any]]) -> dict[str, Any]:
    results: dict[str, Any] = {}
    all_passed = True
    for probe in PUBLIC_SMOKE_PROBES:
        pid = probe["id"]
        rec = responses.get(pid)
        require(isinstance(rec, dict), f"missing-public-smoke-response:{pid}")
        status = rec.get("httpStatus")
        body = rec.get("body", b"")
        headers = {k.lower(): v for k, v in rec.get("headers", {}).items()}
        ok = status == probe["expectedStatus"]
        detail: dict[str, Any] = {"httpStatus": status, "expectedStatus": probe["expectedStatus"]}

        if pid == "keycloak-tache-oidc-discovery" and ok:
            doc = _loads_strict(body)
            ok = isinstance(doc, dict) and doc.get("issuer") == "https://auth.tache.ai/realms/tache"
            detail["issuerMatched"] = ok
        elif pid == "keycloak-tache-jwks" and ok:
            doc = _loads_strict(body)
            keys = doc.get("keys") if isinstance(doc, dict) else None
            ok = isinstance(keys, list) and len(keys) >= 1
            detail["keyCount"] = len(keys) if isinstance(keys, list) else 0
        elif pid == "forgejo-version" and ok:
            doc = _loads_strict(body)
            ver = doc.get("version") if isinstance(doc, dict) else None
            ok = ver == EXPECTED_FORGEJO_VERSION
            detail["observedVersion"] = ver
            detail["expectedVersion"] = EXPECTED_FORGEJO_VERSION
        elif pid in ("registry-hexalith-v2-auth", "registry-tache-v2-auth") and ok:
            has_challenge = bool(headers.get("www-authenticate"))
            ok = has_challenge
            detail["wwwAuthenticatePresent"] = has_challenge

        detail["passed"] = ok
        if not ok:
            all_passed = False
        results[pid] = detail
    return {"passed": all_passed, "probes": results}


def evaluate_workload_smoke(objects: dict[str, Any]) -> dict[str, Any]:
    cnpg = objects.get("cnpgClusters", [])
    kc_clusters = [c for c in cnpg if c.get("metadata", {}).get("name") == "keycloak-postgres"]
    kc_ok = (
        len(kc_clusters) == 1
        and kc_clusters[0].get("status", {}).get("readyInstances") == 2
        and kc_clusters[0].get("status", {}).get("instances") == 2
        and kc_clusters[0].get("status", {}).get("phase") == "Cluster in healthy state"
    )

    openbao = objects.get("openbaoStatefulSet") or {}
    ob_status = openbao.get("status", {}) if isinstance(openbao, dict) else {}
    ob_spec = openbao.get("spec", {}) if isinstance(openbao, dict) else {}
    openbao_ok = ob_spec.get("replicas") == 3 and ob_status.get("readyReplicas") == 3

    ext_pods = objects.get("extSecretsPods", [])
    ext_ready = 0
    daprd_pods = 0
    for pod in ext_pods:
        phase = pod.get("status", {}).get("phase")
        cstatuses = pod.get("status", {}).get("containerStatuses", [])
        if phase == "Running" and cstatuses and all(cs.get("ready") is True for cs in cstatuses):
            ext_ready += 1
        if any(cs.get("name") == "daprd" and cs.get("ready") is True for cs in cstatuses):
            daprd_pods += 1
    ext_ok = len(ext_pods) >= 1 and ext_ready == len(ext_pods) and daprd_pods >= 1

    bsls = objects.get("veleroBsls", [])
    repos = objects.get("veleroBackupRepos", [])
    velero_ok = (
        len(bsls) >= 1
        and all(b.get("status", {}).get("phase") == "Available" for b in bsls)
        and len(repos) >= 1
        and all(r.get("status", {}).get("phase") == "Ready" for r in repos)
    )

    tigera = objects.get("tigeraStatuses", [])
    tigera_avail = 0
    tigera_degraded = 0
    for ts in tigera:
        conds = {c.get("type"): c.get("status") for c in ts.get("status", {}).get("conditions", [])}
        if conds.get("Available") == "True":
            tigera_avail += 1
        if conds.get("Degraded") == "True":
            tigera_degraded += 1
    tigera_ok = len(tigera) >= 6 and tigera_avail == len(tigera) and tigera_degraded == 0

    unready: list[str] = []
    for kind_key in ("deployments", "statefulSets", "daemonSets"):
        for item in objects.get(kind_key, []):
            ns = item.get("metadata", {}).get("namespace", "")
            name = item.get("metadata", {}).get("name", "")
            st = item.get("status", {})
            if kind_key == "daemonSets":
                desired = st.get("desiredNumberScheduled", 0)
                ready = st.get("numberReady", 0)
            else:
                desired = item.get("spec", {}).get("replicas")
                if desired is None:
                    desired = 1
                ready = st.get("readyReplicas", 0)
            if desired > 0 and ready < desired:
                unready.append(f"{kind_key}:{ns}/{name}({ready}/{desired})")

    controllers_ok = len(unready) == 0
    passed = kc_ok and openbao_ok and ext_ok and velero_ok and tigera_ok and controllers_ok
    return {
        "passed": passed,
        "keycloakPostgresReady": kc_ok,
        "openbaoThreeOfThreeReady": openbao_ok,
        "extSecretsReady": ext_ok,
        "extSecretsReadyPods": ext_ready,
        "extSecretsDaprdSidecars": daprd_pods,
        "veleroHealthy": velero_ok,
        "tigeraAvailable": tigera_avail,
        "tigeraTotal": len(tigera),
        "tigeraDegraded": tigera_degraded,
        "tigeraHealthy": tigera_ok,
        "unreadyControllers": unready,
    }


def evaluate_rbac_and_psa(
    crbs: list[dict[str, Any]],
    validating_webhooks: list[dict[str, Any]],
    mutating_webhooks: list[dict[str, Any]],
    sar_results: list[dict[str, Any]],
    psa_results: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    human_cluster_admins: list[str] = []
    sa_cluster_admins: list[str] = []
    for crb in crbs:
        role_ref = crb.get("roleRef", {})
        if role_ref.get("kind") == "ClusterRole" and role_ref.get("name") == "cluster-admin":
            for subj in crb.get("subjects") or []:
                kind = subj.get("kind")
                name = subj.get("name", "")
                if kind == "User":
                    human_cluster_admins.append(name)
                elif kind == "ServiceAccount":
                    sa_cluster_admins.append(f"{subj.get('namespace', '')}/{name}")

    human_set = set(human_cluster_admins)
    sole_human_admin_ok = (
        SOLE_ADMIN_CN in human_set
        and human_set <= {SOLE_ADMIN_CN, SOLE_ADMIN_RANCHER_USER_ID}
    )

    sar_by_role: dict[str, dict[str, bool]] = {}
    for row in sar_results:
        role = row["role"]
        key = f"{row['namespace']}:{row['verb']}:{row['resource']}"
        sar_by_role.setdefault(role, {})[key] = bool(row["allowed"])

    pos_ok = bool(sar_by_role.get("sole-administrator-positive-control")) and all(
        sar_by_role["sole-administrator-positive-control"].values()
    )
    neg_ok = bool(sar_by_role.get("unprivileged-negative-control")) and not any(
        sar_by_role["unprivileged-negative-control"].values()
    )

    psa_summary: dict[str, Any] = {}
    psa_all_ok = True
    for ns in PSA_NAMESPACES:
        rec = psa_results.get(ns)
        require(isinstance(rec, dict), f"missing-psa-dryrun:{ns}")
        priv_denied = rec.get("privilegedPodStatus") == 403
        comp_allowed = rec.get("restrictedPodStatus") in (200, 201)
        ns_ok = priv_denied and comp_allowed
        if not ns_ok:
            psa_all_ok = False
        psa_summary[ns] = {
            "privilegedPodDenied403": priv_denied,
            "restrictedPodDryRunAdmitted": comp_allowed,
            "passed": ns_ok,
        }

    webhook_summary = {
        "validatingCount": len(validating_webhooks),
        "validatingNames": sorted(w.get("metadata", {}).get("name", "") for w in validating_webhooks),
        "mutatingCount": len(mutating_webhooks),
        "mutatingNames": sorted(w.get("metadata", {}).get("name", "") for w in mutating_webhooks),
        "rancherValidatingWebhooks": [
            {
                "name": w.get("metadata", {}).get("name", ""),
                "webhookCount": len(w.get("webhooks") or []),
                "rulesSummary": sorted({
                    f"{','.join(r.get('apiGroups') or [''])}/{','.join(r.get('resources') or [])}"
                    for wh in (w.get("webhooks") or [])
                    for r in (wh.get("rules") or [])
                }),
            }
            for w in validating_webhooks
            if "rancher" in w.get("metadata", {}).get("name", "")
        ],
    }

    return {
        "passed": sole_human_admin_ok and pos_ok and neg_ok and psa_all_ok,
        "soleHumanClusterAdminVerified": sole_human_admin_ok,
        "humanClusterAdminSubjects": sorted(set(human_cluster_admins)),
        "serviceAccountClusterAdminSubjects": sorted(set(sa_cluster_admins)),
        "sarPositiveControlPassed": pos_ok,
        "sarNegativeControlPassed": neg_ok,
        "sarEffectiveMatrix": sar_by_role,
        "psaDryRun": psa_summary,
        "webhooks": webhook_summary,
    }


def evaluate_controllers_and_stacks(
    mgmt_objects: dict[str, Any],
    workload_plans_count: int,
) -> dict[str, Any]:
    cluster = mgmt_objects.get("importedCluster") or {}
    spec = cluster.get("spec", {}) if isinstance(cluster, dict) else {}
    status = cluster.get("status", {}) if isinstance(cluster, dict) else {}
    driver = status.get("driver") or spec.get("driver")
    generic_imported_ok = (
        driver == "imported"
        and spec.get("rkeConfig") is None
        and spec.get("rke2Config") is None
        and spec.get("k3sConfig") is None
        and not bool(spec.get("enableClusterAlerting"))
        and not bool(spec.get("enableClusterMonitoring"))
    )

    features = mgmt_objects.get("features", [])
    feature_values = {
        f.get("metadata", {}).get("name", ""): f.get("spec", {}).get("value")
        for f in features
    }
    cd_disabled = feature_values.get("continuous-delivery") is False

    mgmt_plans = mgmt_objects.get("plans", [])
    gitrepos = mgmt_objects.get("gitrepos", [])
    helmops = mgmt_objects.get("helmops", [])
    bundles = mgmt_objects.get("bundles", [])
    bundle_deployments = mgmt_objects.get("bundleDeployments", [])
    apps = mgmt_objects.get("catalogApps", [])

    zero_plans_ok = len(mgmt_plans) == 0 and workload_plans_count == 0
    zero_fleet_cd_ok = len(gitrepos) == 0 and len(helmops) == 0

    non_system_bundles = [
        b.get("metadata", {}).get("name", "")
        for b in bundles
        if b.get("spec", {}).get("defaultNamespace", "") not in ALLOWED_FLEET_TARGET_NAMESPACES
        and not str(b.get("metadata", {}).get("name", "")).startswith("fleet-agent-")
    ]
    non_system_bds = [
        bd.get("metadata", {}).get("name", "")
        for bd in bundle_deployments
        if (bd.get("spec", {}).get("options", {}).get("defaultNamespace") or "")
        not in ALLOWED_FLEET_TARGET_NAMESPACES
    ]
    fleet_system_only_ok = len(non_system_bundles) == 0 and len(non_system_bds) == 0

    app_names = sorted(a.get("metadata", {}).get("name", "") for a in apps)
    unexpected_apps = [name for name in app_names if name not in ALLOWED_MGMT_SYSTEM_APPS]
    no_optional_stacks_ok = len(unexpected_apps) == 0

    passed = (
        generic_imported_ok
        and cd_disabled
        and zero_plans_ok
        and zero_fleet_cd_ok
        and fleet_system_only_ok
        and no_optional_stacks_ok
    )
    return {
        "passed": passed,
        "genericImportedNoAutoUpgrade": generic_imported_ok,
        "continuousDeliveryDisabled": cd_disabled,
        "managementPlanCount": len(mgmt_plans),
        "workloadPlanCount": workload_plans_count,
        "gitRepoCount": len(gitrepos),
        "helmOpCount": len(helmops),
        "bundleCount": len(bundles),
        "bundleDeploymentCount": len(bundle_deployments),
        "nonSystemBundles": non_system_bundles,
        "nonSystemBundleDeployments": non_system_bds,
        "catalogApps": app_names,
        "unexpectedOptionalApps": unexpected_apps,
    }


def _strip_authorized_rancher_hosts_block(corefile: str) -> tuple[str, int]:
    lines = corefile.splitlines()
    out: list[str] = []
    i = 0
    host_hits = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped.startswith("hosts {"):
            block = [lines[i]]
            i += 1
            while i < len(lines):
                block.append(lines[i])
                if lines[i].strip() == "}":
                    i += 1
                    break
                i += 1
            block_text = "\n".join(block)
            if "10.250.28.2" in block_text and "rancher.mgmt.hexalith.com" in block_text:
                host_hits += 1
                continue
            out.extend(block)
        else:
            if "rancher.mgmt.hexalith.com" in lines[i]:
                host_hits += 1
            out.append(lines[i])
            i += 1
    return "\n".join(out).strip(), host_hits


def evaluate_coredns(corefile_text: str, baseline_corefile_text: str | None) -> dict[str, Any]:
    require(isinstance(corefile_text, str) and bool(corefile_text.strip()), "empty-coredns-corefile")
    stripped_current, host_hits = _strip_authorized_rancher_hosts_block(corefile_text)
    single_host_entry_ok = host_hits == 1
    current_sha = _sha256_bytes(corefile_text.encode("utf-8"))

    if baseline_corefile_text is None:
        return {
            "singleAuthorizedHostEntryVerified": single_host_entry_ok,
            "hostEntryOccurrences": host_hits,
            "currentCorefileSha256": current_sha,
            "unrelatedRulesStatus": "not-proven",
            "baselineSupplied": False,
            "passed": single_host_entry_ok,
        }

    baseline_norm = baseline_corefile_text.strip()
    exact_match = stripped_current == baseline_norm
    return {
        "singleAuthorizedHostEntryVerified": single_host_entry_ok,
        "hostEntryOccurrences": host_hits,
        "currentCorefileSha256": current_sha,
        "baselineCorefileSha256": _sha256_bytes(baseline_corefile_text.encode("utf-8")),
        "unrelatedRulesStatus": "matched" if exact_match else "drift",
        "baselineSupplied": True,
        "passed": single_host_entry_ok and exact_match,
    }


def _known_ac10_digests(
    p3_ledger: dict[str, Any],
    reconciliation: dict[str, Any],
    disposition: dict[str, Any],
) -> dict[str, set[str]]:
    p3_digests: set[str] = set()
    for img in p3_ledger.get("images", []):
        for key in ("indexDigest", "amd64Digest"):
            val = img.get(key)
            if isinstance(val, str) and val.startswith("sha256:"):
                p3_digests.add(val)
    p3_digests.update(P4_SIGNED_BUNDLE_CONFIG_DIGESTS)

    disp_digests: set[str] = set()
    for obs in reconciliation.get("observations", []):
        for key in ("runtimeImageId", "scannedImage", "synthesizedManifestDigest", "configDigest"):
            val = obs.get(key)
            if isinstance(val, str):
                if "@sha256:" in val:
                    disp_digests.add("sha256:" + val.split("@sha256:", 1)[1])
                elif val.startswith("sha256:"):
                    disp_digests.add(val)

    wh = disposition.get("p6WorkloadWebhookDisposition", {})
    for key in ("observed", "retainedScanSubject"):
        val = wh.get(key, "")
        if "@sha256:" in val:
            disp_digests.add("sha256:" + val.split("@sha256:", 1)[1])

    return {"p3": p3_digests, "disposition": disp_digests}


def _classify_crictl_images(
    images: list[dict[str, Any]],
    known: dict[str, set[str]],
    *,
    scope_name: str,
) -> dict[str, Any]:
    classified: list[dict[str, Any]] = []
    unaccounted_rancher: list[str] = []
    for img in images:
        img_id = img.get("id", "")
        repo_tags = img.get("repoTags") or []
        repo_digests = img.get("repoDigests") or []
        all_refs = list(repo_tags) + list(repo_digests)
        digests = {img_id} if isinstance(img_id, str) and img_id.startswith("sha256:") else set()
        for rd in repo_digests:
            if "@sha256:" in rd:
                digests.add("sha256:" + rd.split("@sha256:", 1)[1])

        is_rancher_or_k3s = any(
            any(tok in ref for tok in ("rancher/", "fleet", "k3s", "mirrored-"))
            for ref in all_refs
        )
        if digests & known["p3"]:
            cat = "covered-by-signed-p3-ledger"
        elif digests & known["disposition"]:
            cat = "covered-by-signed-closeout-disposition"
        elif scope_name == "rancher-mgmt" and any("rancher/mirrored-" in ref or "rancher/klipper-" in ref or "rancher/local-path-" in ref for ref in all_refs):
            cat = "covered-by-p4-k3s-airgap-archive"
        elif scope_name == "node1" and not is_rancher_or_k3s:
            cat = "pre-existing-workload-image"
        else:
            cat = "unaccounted"
            if scope_name == "rancher-mgmt" or is_rancher_or_k3s:
                unaccounted_rancher.append(all_refs[0] if all_refs else str(img_id))

        if scope_name == "rancher-mgmt" or is_rancher_or_k3s:
            classified.append({
                "id": img_id,
                "repoTags": repo_tags,
                "repoDigests": repo_digests,
                "classification": cat,
            })

    return {
        "totalContainerdImages": len(images),
        "rancherAndManagementImageCount": len(classified),
        "unaccountedRancherImages": sorted(unaccounted_rancher),
        "rancherAndManagementImages": classified,
    }


def evaluate_runtime_images_and_os(
    mgmt_crictl: dict[str, Any],
    node1_crictl: dict[str, Any],
    os_release_text: str,
    uname_text: str,
    media_info_text: str,
    p3_ledger: dict[str, Any],
    reconciliation: dict[str, Any],
    disposition: dict[str, Any],
) -> dict[str, Any]:
    known = _known_ac10_digests(p3_ledger, reconciliation, disposition)
    mgmt_res = _classify_crictl_images(
        mgmt_crictl.get("images", []), known, scope_name="rancher-mgmt"
    )
    node1_res = _classify_crictl_images(
        node1_crictl.get("images", []), known, scope_name="node1"
    )

    os_fields: dict[str, str] = {}
    for line in os_release_text.splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            os_fields[k.strip()] = v.strip().strip('"')
    pretty_name = os_fields.get("PRETTY_NAME", "")
    os_ok = pretty_name.startswith("Ubuntu 24.04.") and "LTS" in pretty_name and "x86_64" in uname_text
    media_present = bool(media_info_text.strip()) and media_info_text.strip() != "ABSENT"

    all_accounted = (
        len(mgmt_res["unaccountedRancherImages"]) == 0
        and len(node1_res["unaccountedRancherImages"]) == 0
    )
    return {
        "passed": os_ok and all_accounted,
        "managementGuestOs": {
            "prettyName": pretty_name,
            "versionId": os_fields.get("VERSION_ID", ""),
            "uname": uname_text.strip(),
            "installerMediaInfoPresent": media_present,
            "installerMediaInfo": media_info_text.strip() if media_present else None,
            "osBaselineMatched": os_ok,
        },
        "managementContainerd": mgmt_res,
        "workloadContainerd": node1_res,
    }


# ---------------------------------------------------------------------------
# Direct TLS / SSH transport helpers
# ---------------------------------------------------------------------------


def wire_post_json(
    origin: urllib.parse.ParseResult,
    contexts: dict[bool, ssl.SSLContext],
    path: str,
    payload: dict[str, Any],
    timeout: float,
    limit: int,
) -> tuple[int, bytes]:
    body_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    conn = http.client.HTTPSConnection(
        origin.hostname,
        origin.port or 443,
        timeout=timeout,
        context=contexts[True],
    )
    try:
        conn.request(
            "POST",
            path,
            body=body_bytes,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Connection": "close",
            },
        )
        resp = conn.getresponse()
        data = resp.read(limit + 1)
        require(len(data) <= limit, f"k8s-post-response-over-limit:{path}")
        require(resp.status not in (301, 302, 303, 307, 308), "unexpected-redirect")
        return resp.status, data
    finally:
        conn.close()


def public_https_get(url: str, timeout: float = HTTP_TIMEOUT, limit: int = MAX_PUBLIC_BYTES) -> dict[str, Any]:
    parsed = urllib.parse.urlparse(url)
    require(parsed.scheme == "https" and bool(parsed.hostname), f"invalid-public-url:{url}")
    ctx = ssl.create_default_context()
    conn = http.client.HTTPSConnection(parsed.hostname, parsed.port or 443, timeout=timeout, context=ctx)
    try:
        target = parsed.path or "/"
        if parsed.query:
            target = f"{target}?{parsed.query}"
        conn.request("GET", target, headers={"Accept": "application/json", "Connection": "close"})
        resp = conn.getresponse()
        body = resp.read(limit + 1)
        require(len(body) <= limit, f"public-response-over-limit:{url}")
        return {
            "httpStatus": resp.status,
            "headers": {k.lower(): v for k, v in resp.getheaders()},
            "body": body,
            "responseSha256": _sha256_bytes(body),
        }
    finally:
        conn.close()


def pinned_ssh_run(
    target_spec: str,
    known_hosts_lines: list[str],
    remote_command: str,
    *,
    ssh_identity: str | None = None,
    timeout: int = SSH_TIMEOUT,
    max_bytes: int = MAX_SSH_BYTES,
) -> bytes:
    with tempfile.TemporaryDirectory(prefix="s428-ssh-pin-") as td_str:
        kh_path = Path(td_str) / "known_hosts"
        fd = os.open(kh_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.write(fd, ("\n".join(known_hosts_lines) + "\n").encode("utf-8"))
        finally:
            os.close(fd)
        cmd = [
            "/usr/bin/ssh",
            "-o", "BatchMode=yes",
            "-o", "StrictHostKeyChecking=yes",
            "-o", "GlobalKnownHostsFile=/dev/null",
            "-o", f"UserKnownHostsFile={kh_path}",
            "-o", "ConnectTimeout=10",
            "-o", "ForwardAgent=no",
            "-o", "ForwardX11=no",
            "-T",
        ]
        if ssh_identity:
            cmd.extend(["-o", "IdentitiesOnly=yes", "-i", ssh_identity])
        proc = subprocess.run(
            cmd + [target_spec, remote_command],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode != 0 and "sudo -n " in remote_command and sys.stdin.isatty():
            pw = getpass.getpass(f"Remote sudo password for {target_spec} (kept in RAM only): ")
            sudo_cmd = remote_command.replace("sudo -n ", "sudo -S -p '' ", 1)
            proc = subprocess.run(
                cmd + [target_spec, sudo_cmd],
                input=(pw + "\n").encode("utf-8"),
                capture_output=True,
                timeout=timeout,
                check=False,
            )
            pw = ""
        require(proc.returncode == 0, f"ssh-command-failed:{target_spec}:rc={proc.returncode}")
        require(len(proc.stdout) <= max_bytes, f"ssh-output-over-limit:{target_spec}")
        return proc.stdout


def parse_mgmt_ssh_output(raw: bytes) -> tuple[str, str, str, dict[str, Any]]:
    text = raw.decode("utf-8")
    markers = ("__OS_RELEASE__", "__UNAME__", "__MEDIA_INFO__", "__CRICTL_IMAGES__")
    positions: list[tuple[int, int, str]] = []
    search_from = 0
    for marker in markers:
        idx = text.find(marker, search_from)
        require(idx != -1, f"missing-ssh-marker:{marker}")
        positions.append((idx, idx + len(marker), marker))
        search_from = idx + len(marker)
    sections: dict[str, str] = {}
    for i, (_, end_pos, marker) in enumerate(positions):
        next_start = positions[i + 1][0] if i + 1 < len(positions) else len(text)
        sections[marker] = text[end_pos:next_start].strip()
    crictl_obj = _loads_strict(sections["__CRICTL_IMAGES__"])
    require(isinstance(crictl_obj, dict) and isinstance(crictl_obj.get("images"), list), "invalid-mgmt-crictl-json")
    return (
        sections["__OS_RELEASE__"],
        sections["__UNAME__"],
        sections["__MEDIA_INFO__"],
        crictl_obj,
    )


def parse_node1_ssh_output(raw: bytes) -> dict[str, Any]:
    text = raw.decode("utf-8")
    lines = text.splitlines()
    require(lines and lines[0] == "__CRICTL_IMAGES__", "missing-node1-crictl-marker")
    crictl_obj = _loads_strict("\n".join(lines[1:]))
    require(isinstance(crictl_obj, dict) and isinstance(crictl_obj.get("images"), list), "invalid-node1-crictl-json")
    return crictl_obj


# ---------------------------------------------------------------------------
# Prepare / Check / Execute lifecycle
# ---------------------------------------------------------------------------


def prepare(ns: argparse.Namespace) -> dict[str, Any]:
    req_dir = validate_external_request_dir(ns.request_dir)
    require(not os.path.lexists(req_dir), "request-dir-already-exists")

    custody = mgmt_capture.custody_inputs(ns)
    wl_cfg = workload_kubeconfig_binding(ns.workload_kubeconfig)
    mg_cfg = mgmt_identity.binding(ns.management_kubeconfig)
    prior_mgmt = mgmt_capture.prior_identity(ns.prior_management_identity, custody, mg_cfg)

    _, node1_host = parse_ssh_target(ns.node1_ssh)
    _, mgmt_host = parse_ssh_target(ns.mgmt_ssh)
    ssh_targets = {
        "node1": {
            "spec": ns.node1_ssh,
            **extract_pinned_host_keys(ns.known_hosts, node1_host),
        },
        "rancherMgmt": {
            "spec": ns.mgmt_ssh,
            **extract_pinned_host_keys(ns.known_hosts, mgmt_host),
        },
    }
    if ns.ssh_identity:
        native.check_private(ns.ssh_identity)
        ssh_targets["identityPath"] = str(ns.ssh_identity.resolve(strict=True))

    baseline_corefile_text: str | None = None
    baseline_corefile_sha: str | None = None
    if ns.baseline_corefile:
        native.check_private(ns.baseline_corefile)
        raw_cf = ns.baseline_corefile.read_bytes()
        baseline_corefile_text = raw_cf.decode("utf-8")
        baseline_corefile_sha = _sha256_bytes(raw_cf)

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
        "sshTargets": ssh_targets,
        "baselineCorefileSha256": baseline_corefile_sha,
        "baselineCorefileText": baseline_corefile_text,
        "custody": custody,
        "tools": bound_tools(),
        "baselines": comparison_inputs(),
        "scopeSha256": _sha256_bytes(scope_bytes()),
    }

    # Validate both TLS/CA/client-cert pairs and age custody round-trip offline (zero network)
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
    req_dir = validate_external_request_dir(ns.request_dir)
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

    wl_cfg = workload_kubeconfig_binding(ns.workload_kubeconfig)
    mg_cfg = mgmt_identity.binding(ns.management_kubeconfig)
    prior_mgmt = mgmt_capture.prior_identity(ns.prior_management_identity, custody, mg_cfg)
    packet = mgmt_capture.decrypt(cipher, custody)
    require(
        raw == native.canon(decision_for(packet, cipher))
        and packet.get("attemptId") == req_dir.name
        and packet.get("operator") == DEFAULT_PRINCIPAL
        and packet.get("vantage") == {"hostname": socket.gethostname(), "uid": os.getuid()}
        and packet.get("workloadNative") == wl_cfg
        and packet.get("managementNative") == mg_cfg
        and packet.get("priorManagementIdentity") == prior_mgmt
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


def _k8s_get_json(
    origin: urllib.parse.ParseResult,
    contexts: dict[str, ssl.SSLContext],
    path: str,
    keep: Any,
    receipt_name: str,
    *,
    allow_404: bool = False,
) -> tuple[int, dict[str, Any]]:
    status, body = native.wire_get(origin, contexts, REQUEST_JSON, path, HTTP_TIMEOUT, MAX_API_BYTES)
    require(len(body) <= MAX_API_BYTES, f"k8s-response-over-limit:{path}")
    keep(receipt_name, {
        "method": "GET",
        "path": path,
        "httpStatus": status,
        "responseSha256": _sha256_bytes(body),
        "bodyBase64": base64.b64encode(body).decode("ascii"),
    })
    if status == 404 and allow_404:
        return 404, {}
    require(status == 200, f"unexpected-k8s-status:{path}:{status}")
    return status, _loads_strict(body)


def execute(ns: argparse.Namespace) -> dict[str, Any]:
    packet, decision_sha, start, end, ev_dir = validate_request(ns, signed=True)
    require(start <= native.timestamp() < end, "approval-window-not-open")
    ev_dir.mkdir(mode=0o700)  # Atomic one-shot claim

    def keep(filename: str, data: dict[str, Any]) -> str:
        out_path = ev_dir / filename
        native.store(out_path, native.canon(data), packet["custody"])
        return _sha256_file(out_path)

    claimed_at = native.timestamp().isoformat()
    receipt_digests: dict[str, str] = {}
    receipt_digests["intent.json.age"] = keep("intent.json.age", {
        "attemptId": packet["attemptId"],
        "decisionSha256": decision_sha,
        "scopeSha256": packet["scopeSha256"],
        "claimedAtUtc": claimed_at,
    })

    try:
        wl_origin, wl_ctx = native.ssl_contexts({"native": packet["workloadNative"]})
        mg_origin, mg_ctx = native.ssl_contexts({"native": packet["managementNative"]})

        # Verify workload and management identities first before any deeper reads
        _, wl_ns = _k8s_get_json(wl_origin, wl_ctx, "/api/v1/namespaces/kube-system", keep, "01-wl-kube-system.json.age")
        require(wl_ns.get("metadata", {}).get("uid") == WORKLOAD_KUBE_SYSTEM_UID, "workload-uid-mismatch")
        _, wl_ver = _k8s_get_json(wl_origin, wl_ctx, "/version", keep, "02-wl-version.json.age")
        require(wl_ver.get("gitVersion") == EXPECTED_WORKLOAD_VERSION, "workload-version-mismatch")

        _, mg_ns = _k8s_get_json(mg_origin, mg_ctx, "/api/v1/namespaces/kube-system", keep, "03-mg-kube-system.json.age")
        require(mg_ns.get("metadata", {}).get("uid") == packet["priorManagementIdentity"]["uid"], "management-uid-mismatch")
        _, mg_ver = _k8s_get_json(mg_origin, mg_ctx, "/version", keep, "04-mg-version.json.age")
        require(mg_ver.get("gitVersion") == EXPECTED_MANAGEMENT_VERSION, "management-version-mismatch")

        # Block 1: Public smoke + direct workload status
        pub_responses: dict[str, dict[str, Any]] = {}
        for idx, probe in enumerate(PUBLIC_SMOKE_PROBES, start=1):
            resp = public_https_get(probe["url"])
            keep(f"10-pub-{idx:02d}-{probe['id']}.json.age", {
                "probe": probe["id"],
                "url": probe["url"],
                "httpStatus": resp["httpStatus"],
                "headers": resp["headers"],
                "responseSha256": resp["responseSha256"],
                "bodyBase64": base64.b64encode(resp["body"]).decode("ascii"),
            })
            pub_responses[probe["id"]] = resp
        public_smoke = evaluate_public_smoke(pub_responses)

        _, cnpg_list = _k8s_get_json(wl_origin, wl_ctx, "/apis/postgresql.cnpg.io/v1/clusters", keep, "11-wl-cnpg.json.age")
        _, openbao_sts = _k8s_get_json(wl_origin, wl_ctx, "/apis/apps/v1/namespaces/openbao/statefulsets/hexalith-keys", keep, "12-wl-openbao.json.age")
        _, ext_pods = _k8s_get_json(wl_origin, wl_ctx, "/api/v1/namespaces/ext-secrets-1-isolated/pods", keep, "13-wl-ext-pods.json.age")
        _, bsl_list = _k8s_get_json(wl_origin, wl_ctx, "/apis/velero.io/v1/backupstoragelocations", keep, "14-wl-velero-bsl.json.age")
        _, brepo_list = _k8s_get_json(wl_origin, wl_ctx, "/apis/velero.io/v1/backuprepositories", keep, "15-wl-velero-repos.json.age")
        _, tigera_list = _k8s_get_json(wl_origin, wl_ctx, "/apis/operator.tigera.io/v1/tigerastatuses", keep, "16-wl-tigera.json.age")
        _, wl_deps = _k8s_get_json(wl_origin, wl_ctx, "/apis/apps/v1/deployments", keep, "17-wl-deployments.json.age")
        _, wl_stss = _k8s_get_json(wl_origin, wl_ctx, "/apis/apps/v1/statefulsets", keep, "18-wl-statefulsets.json.age")
        _, wl_dss = _k8s_get_json(wl_origin, wl_ctx, "/apis/apps/v1/daemonsets", keep, "19-wl-daemonsets.json.age")
        workload_smoke = evaluate_workload_smoke({
            "cnpgClusters": cnpg_list.get("items", []),
            "openbaoStatefulSet": openbao_sts,
            "extSecretsPods": ext_pods.get("items", []),
            "veleroBsls": bsl_list.get("items", []),
            "veleroBackupRepos": brepo_list.get("items", []),
            "tigeraStatuses": tigera_list.get("items", []),
            "deployments": wl_deps.get("items", []),
            "statefulSets": wl_stss.get("items", []),
            "daemonSets": wl_dss.get("items", []),
        })

        # Block 2: Effective RBAC, webhooks & PSA dryRun=All
        _, crb_list = _k8s_get_json(wl_origin, wl_ctx, "/apis/rbac.authorization.k8s.io/v1/clusterrolebindings", keep, "20-wl-crbs.json.age")
        _, vwh_list = _k8s_get_json(wl_origin, wl_ctx, "/apis/admissionregistration.k8s.io/v1/validatingwebhookconfigurations", keep, "21-wl-vwh.json.age")
        _, mwh_list = _k8s_get_json(wl_origin, wl_ctx, "/apis/admissionregistration.k8s.io/v1/mutatingwebhookconfigurations", keep, "22-wl-mwh.json.age")

        sar_rows: list[dict[str, Any]] = []
        sar_ord = 0
        for subject, role_label in SAR_SUBJECTS:
            for target_ns in SAR_NAMESPACES:
                for verb, group, resource in (("create", "apps", "deployments"), ("get", "", "secrets")):
                    sar_ord += 1
                    sar_body = {
                        "apiVersion": "authorization.k8s.io/v1",
                        "kind": "SubjectAccessReview",
                        "spec": {
                            "user": subject,
                            "resourceAttributes": {
                                "namespace": target_ns,
                                "verb": verb,
                                "group": group,
                                "resource": resource,
                            },
                        },
                    }
                    st, raw_sar = wire_post_json(
                        wl_origin, wl_ctx, "/apis/authorization.k8s.io/v1/subjectaccessreviews",
                        sar_body, HTTP_TIMEOUT, MAX_API_BYTES,
                    )
                    require(st in (200, 201), f"sar-request-failed:{st}")
                    sar_doc = _loads_strict(raw_sar)
                    sar_rows.append({
                        "subject": subject,
                        "role": role_label,
                        "namespace": target_ns,
                        "verb": verb,
                        "resource": resource,
                        "allowed": bool(sar_doc.get("status", {}).get("allowed")),
                    })
        keep("23-wl-sar-matrix.json.age", {"rows": sar_rows})

        psa_results: dict[str, dict[str, Any]] = {}
        for psa_ns in PSA_NAMESPACES:
            priv_pod = {
                "apiVersion": "v1",
                "kind": "Pod",
                "metadata": {"name": "s428-psa-dryrun-priv"},
                "spec": {
                    "containers": [{
                        "name": "probe",
                        "image": "registry.k8s.io/pause:3.10",
                        "securityContext": {"privileged": True},
                    }]
                },
            }
            restr_pod = {
                "apiVersion": "v1",
                "kind": "Pod",
                "metadata": {"name": "s428-psa-dryrun-restricted"},
                "spec": {
                    "securityContext": {"runAsNonRoot": True, "seccompProfile": {"type": "RuntimeDefault"}},
                    "containers": [{
                        "name": "probe",
                        "image": "registry.k8s.io/pause:3.10",
                        "securityContext": {
                            "allowPrivilegeEscalation": False,
                            "capabilities": {"drop": ["ALL"]},
                        },
                    }],
                },
            }
            p_st, _ = wire_post_json(wl_origin, wl_ctx, f"/api/v1/namespaces/{psa_ns}/pods?dryRun=All", priv_pod, HTTP_TIMEOUT, MAX_API_BYTES)
            r_st, _ = wire_post_json(wl_origin, wl_ctx, f"/api/v1/namespaces/{psa_ns}/pods?dryRun=All", restr_pod, HTTP_TIMEOUT, MAX_API_BYTES)
            psa_results[psa_ns] = {"privilegedPodStatus": p_st, "restrictedPodStatus": r_st}
        keep("24-wl-psa-dryrun.json.age", {"results": psa_results})

        rbac_psa = evaluate_rbac_and_psa(
            crb_list.get("items", []),
            vwh_list.get("items", []),
            mwh_list.get("items", []),
            sar_rows,
            psa_results,
        )

        # Block 3: Management controllers, Plans, Fleet, optional stacks
        _, mg_cluster = _k8s_get_json(mg_origin, mg_ctx, f"/apis/management.cattle.io/v3/clusters/{IMPORTED_CLUSTER_ID}", keep, "30-mg-cluster.json.age")
        _, mg_features = _k8s_get_json(mg_origin, mg_ctx, "/apis/management.cattle.io/v3/features", keep, "31-mg-features.json.age")
        _, mg_apps = _k8s_get_json(mg_origin, mg_ctx, "/apis/catalog.cattle.io/v1/apps", keep, "32-mg-apps.json.age", allow_404=True)
        _, mg_plans = _k8s_get_json(mg_origin, mg_ctx, "/apis/upgrade.cattle.io/v1/plans", keep, "33-mg-plans.json.age", allow_404=True)
        _, wl_plans = _k8s_get_json(wl_origin, wl_ctx, "/apis/upgrade.cattle.io/v1/plans", keep, "34-wl-plans.json.age", allow_404=True)
        _, mg_gitrepos = _k8s_get_json(mg_origin, mg_ctx, "/apis/fleet.cattle.io/v1alpha1/gitrepos", keep, "35-mg-gitrepos.json.age", allow_404=True)
        _, mg_helmops = _k8s_get_json(mg_origin, mg_ctx, "/apis/fleet.cattle.io/v1alpha1/helmops", keep, "36-mg-helmops.json.age", allow_404=True)
        _, mg_bundles = _k8s_get_json(mg_origin, mg_ctx, "/apis/fleet.cattle.io/v1alpha1/bundles", keep, "37-mg-bundles.json.age", allow_404=True)
        _, mg_bds = _k8s_get_json(mg_origin, mg_ctx, "/apis/fleet.cattle.io/v1alpha1/bundledeployments", keep, "38-mg-bds.json.age", allow_404=True)
        controllers = evaluate_controllers_and_stacks(
            {
                "importedCluster": mg_cluster,
                "features": mg_features.get("items", []),
                "catalogApps": mg_apps.get("items", []),
                "plans": mg_plans.get("items", []),
                "gitrepos": mg_gitrepos.get("items", []),
                "helmops": mg_helmops.get("items", []),
                "bundles": mg_bundles.get("items", []),
                "bundleDeployments": mg_bds.get("items", []),
            },
            len(wl_plans.get("items", [])),
        )

        # Block 4: CoreDNS Corefile
        _, coredns_cm = _k8s_get_json(wl_origin, wl_ctx, "/api/v1/namespaces/kube-system/configmaps/coredns", keep, "40-wl-coredns.json.age")
        coredns = evaluate_coredns(
            coredns_cm.get("data", {}).get("Corefile", ""),
            packet.get("baselineCorefileText"),
        )

        # Block 5: Containerd runtime images & guest OS media via pinned SSH
        ssh_id = packet["sshTargets"].get("identityPath")
        mgmt_ssh_raw = pinned_ssh_run(
            packet["sshTargets"]["rancherMgmt"]["spec"],
            packet["sshTargets"]["rancherMgmt"]["knownHostsLines"],
            MGMT_SSH_COMMAND,
            ssh_identity=ssh_id,
        )
        keep("50-ssh-rancher-mgmt.json.age", {
            "host": "rancher-mgmt",
            "stdoutSha256": _sha256_bytes(mgmt_ssh_raw),
            "stdoutBase64": base64.b64encode(mgmt_ssh_raw).decode("ascii"),
        })
        node1_ssh_raw = pinned_ssh_run(
            packet["sshTargets"]["node1"]["spec"],
            packet["sshTargets"]["node1"]["knownHostsLines"],
            NODE1_SSH_COMMAND,
            ssh_identity=ssh_id,
        )
        keep("51-ssh-node1.json.age", {
            "host": "node1",
            "stdoutSha256": _sha256_bytes(node1_ssh_raw),
            "stdoutBase64": base64.b64encode(node1_ssh_raw).decode("ascii"),
        })

        os_rel, uname_out, media_out, mgmt_crictl = parse_mgmt_ssh_output(mgmt_ssh_raw)
        node1_crictl = parse_node1_ssh_output(node1_ssh_raw)
        p3_ledger = _loads_strict((EVIDENCE_428 / "s428-stage-p3-artifacts-20261206/artifact-ledger.json").read_bytes())
        reconciliation = _loads_strict((EVIDENCE_428 / "management-image-archive-reconciliation.json").read_bytes())
        disposition = _loads_strict((EVIDENCE_428 / "s428-closeout-disposition-20261208/decision.json").read_bytes())
        runtime_ac10 = evaluate_runtime_images_and_os(
            mgmt_crictl, node1_crictl, os_rel, uname_out, media_out,
            p3_ledger, reconciliation, disposition,
        )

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
            "verifiedWorkloadVersion": EXPECTED_WORKLOAD_VERSION,
            "verifiedManagementVersion": EXPECTED_MANAGEMENT_VERSION,
            "persistedMutations": 0,
            "bindings": {
                "approvalSha256": decision_sha,
                "signatureSha256": _sha256_file(ns.request_dir / "approval.json.sig"),
                "scopeSha256": packet["scopeSha256"],
                "encryptedInputSha256": _sha256_file(ns.request_dir / "input.json.age"),
                "procedureSha256": _sha256_file(PROCEDURE),
                "entrypointSha256": _sha256_file(Path(__file__)),
                "ageSha256": packet["custody"]["age"]["sha256"],
            },
            "publicSmoke": public_smoke,
            "workloadSmoke": workload_smoke,
            "rbacAndPsa": rbac_psa,
            "controllersAndStacks": controllers,
            "coredns": coredns,
            "runtimeImagesAndOs": runtime_ac10,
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
    p.add_argument("--custody", type=Path, required=True)
    p.add_argument("--age", type=Path, required=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_prep = sub.add_parser("prepare", help="prepare unsigned encrypted preservation/smoke/AC10 request offline")
    _add_common_args(p_prep)
    p_prep.add_argument("--node1-ssh", required=True)
    p_prep.add_argument("--mgmt-ssh", required=True)
    p_prep.add_argument("--known-hosts", type=Path, required=True)
    p_prep.add_argument("--ssh-identity", type=Path, default=None)
    p_prep.add_argument("--baseline-corefile", type=Path, default=None)
    p_prep.add_argument("--begin-utc", default=None)
    p_prep.add_argument("--end-utc", default=None)

    p_chk = sub.add_parser("check", help="verify unsigned or signed request bindings offline")
    _add_common_args(p_chk)
    p_chk.add_argument("--signed", action="store_true")

    p_exec = sub.add_parser("execute", help="execute one signed read-only preservation/smoke/AC10 attempt")
    _add_common_args(p_exec)

    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            out = prepare(args)
            print(json.dumps(out, indent=2))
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
                "publicSmokePassed": out["publicSmoke"]["passed"],
                "workloadSmokePassed": out["workloadSmoke"]["passed"],
                "rbacAndPsaPassed": out["rbacAndPsa"]["passed"],
                "controllersPassed": out["controllersAndStacks"]["passed"],
                "corednsPassed": out["coredns"]["passed"],
                "runtimeImagesAndOsPassed": out["runtimeImagesAndOs"]["passed"],
                "acceptanceGranted": False,
            }, indent=2))
            return 0
    except (BindingError, AuthorityLineageError, ValueError, OSError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as exc:
        print(f"preservation closeout refused: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
