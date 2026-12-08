#!/usr/bin/env python3
"""Prepare or execute one signed, TLS-verified GET for the management cluster UID."""

import argparse
import base64
import datetime as dt
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
from uuid import UUID

import yaml

import rancher_discovery as native
from authority_lineage import AuthorityLineageError, verify_detached_signature


NAMESPACE = "hexalith-rancher-management-identity"
ORIGIN = "https://10.250.28.2:6443"
EXPECTED_PATH = "/api/v1/namespaces/kube-system"
TIMEOUT = 10
MAX_BYTES = 256 * 1024
REQUEST = {"credential": True, "accept": "application/json"}
AUTHORIZATION = ("I approve one TLS-verified GET for the management K3s kube-system UID "
                 "within the stated UTC window. No other request, retry, or mutation is authorized.")
HERE = Path(__file__).resolve().parent


def bound(path):
    p = Path(path).resolve(strict=True)
    return {"path": str(p), "sha256": native.digest(p.read_bytes())}


def binding(kubeconfig):
    native.check_private(kubeconfig)
    raw = kubeconfig.read_bytes()
    cfg = yaml.safe_load(raw)
    native.require(all(len(cfg[k]) == 1 for k in ("clusters", "contexts", "users")), "ambiguous-config")
    (ctx,), (cluster,), (user,) = (cfg[k] for k in ("contexts", "clusters", "users"))
    native.require(ctx["context"] == {"cluster": cluster["name"], "user": user["name"]},
                   "unexpected-context")
    cluster, user = cluster["cluster"], user["user"]
    native.require(cluster["server"] == ORIGIN and set(cluster) == {"server", "certificate-authority-data"}
                   and set(user) == native.CLIENT_FIELDS, "unexpected-management-origin-or-auth")
    return {
        "credentialRef": str(kubeconfig), "context": ctx["name"],
        "configurationSha256": native.digest(raw),
        "caSha256": native.digest(native.liquid(cluster["certificate-authority-data"])),
        "clientCertificateSha256": native.digest(native.liquid(user["client-certificate-data"])),
        "origin": ORIGIN, "tlsServerName": "10.250.28.2",
    }


def identify(raw):
    obj = json.loads(raw)
    native.require(obj["apiVersion"] == "v1" and obj["kind"] == "Namespace"
                   and obj["metadata"]["name"] == "kube-system", "bad-management-identity")
    uid = obj["metadata"]["uid"]
    native.require(str(UUID(uid)) == uid and UUID(uid).int != 0 and uid != native.CLUSTER_UID,
                   "wrong-management-identity")
    return uid


def check_custody(custody):
    native.check_private(Path(custody["readbackIdentity"]))
    with tempfile.TemporaryDirectory(prefix="s428-management-custody-") as directory:
        native.store(Path(directory) / "fixture.age", b"4.28 management identity custody check", custody)


def build(ns, request_dir):
    native_config = binding(ns.kubeconfig)
    wall = native.timestamp()
    native.check_private(ns.custody)
    raw = json.loads(ns.custody.read_bytes())
    custody = {"ownerRecipient": raw["recipient"].strip(), "readbackRecipient": raw["readbackRecipient"].strip(),
               "readbackIdentity": raw["readbackIdentity"], "age": bound(ns.age)}
    baselines = HERE.parent.parent / "_bmad-output/implementation-artifacts/evidence/epic-4/4-28"
    p4_dir = baselines / "s428-stage-p4-install-20261206"
    p5_dir = baselines / "s428-stage-p5-auth-20261206"
    p5 = (p5_dir / "decision.json").read_bytes()
    verify_detached_signature(p5, (p5_dir / "decision.json.sig").read_text(encoding="ascii"),
                              namespace="hexalith-stage-p5-auth")
    p4 = (p4_dir / "result.json").read_bytes()
    native.require(native.digest(p4) == json.loads(p5)["prerequisitesSha256"]["stage_p4_result_json"]
                   and json.loads(p4)["independentNativeK3sApiVerified"] is True, "missing-p4-api-evidence")
    packet = {
        "attemptId": request_dir.name, "native": native_config, "custody": custody,
        "operator": native.ADMINISTRATOR, "vantage": {"hostname": socket.gethostname(), "uid": os.getuid()},
        "window": {"beginUtc": wall.isoformat(), "endUtc": (wall + dt.timedelta(hours=2)).isoformat()},
        "baselines": [bound(p) for p in (p4_dir / "result.json", p5_dir / "decision.json", p5_dir / "decision.json.sig")],
        "tools": [bound(p) for p in (Path(__file__), Path(native.__file__), HERE / "evidence.py",
                                   HERE / "authority_lineage.py", Path(sys.executable), Path("/usr/bin/ssh-keygen"))],
    }
    native.ssl_contexts(packet)
    check_custody(custody)
    request_dir.mkdir(mode=0o700)
    packet_path = request_dir / "input.json.age"
    native.store(packet_path, native.canon(packet), custody)
    decision = {
        "attemptId": packet["attemptId"], "operator": native.ADMINISTRATOR, "window": packet["window"],
        "ciphertextSha256": native.digest(packet_path.read_bytes()), "method": "GET",
        "endpoint": "rancher-mgmt direct K3s API", "path": EXPECTED_PATH, "maxRequests": 1,
        "timeoutSeconds": TIMEOUT, "maxResponseBytes": MAX_BYTES, "authorization": AUTHORIZATION,
        "procedureSha256": bound(Path(__file__))["sha256"], "ageSha256": custody["age"]["sha256"],
    }
    (request_dir / "approval.json").write_bytes(native.canon(decision))
    print(f"Unsigned one-GET approval ready through {decision['window']['endUtc']}")


def execute(ns, request_dir):
    decision_path = request_dir / "approval.json"
    signature_path = request_dir / "approval.json.sig"
    native.check_private(decision_path)
    native.check_private(signature_path)
    raw = decision_path.read_bytes()
    verify_detached_signature(raw, signature_path.read_text(encoding="ascii"), namespace=NAMESPACE)
    decision = json.loads(raw)
    native.require(decision["authorization"] == AUTHORIZATION and decision["attemptId"] == request_dir.name
                   and decision["method"] == "GET" and decision["path"] == EXPECTED_PATH
                   and decision["endpoint"] == "rancher-mgmt direct K3s API"
                   and (decision["maxRequests"], decision["timeoutSeconds"], decision["maxResponseBytes"])
                   == (1, TIMEOUT, MAX_BYTES), "decision-does-not-bind-exact-get")
    start, end = [native.parse_time(decision["window"][k]) for k in ("beginUtc", "endUtc")]
    native.require(start <= native.timestamp() < end <= start + dt.timedelta(hours=2),
                   "approval-window-not-open")
    enc = request_dir / "input.json.age"
    native.check_private(enc)
    native.require(native.digest(enc.read_bytes()) == decision["ciphertextSha256"]
                   and bound(Path(__file__))["sha256"] == decision["procedureSha256"]
                   and bound(ns.age)["sha256"] == decision["ageSha256"], "packet-or-tool-digest-mismatch")
    native.check_private(ns.custody)
    local = json.loads(ns.custody.read_bytes())
    native.check_private(Path(local["readbackIdentity"]))
    packet = json.loads(subprocess.run([str(ns.age), "-d", "-i", local["readbackIdentity"], str(enc)],
                                       capture_output=True, timeout=30, check=True).stdout)
    native.require(packet["attemptId"] == decision["attemptId"] and packet["window"] == decision["window"]
                   and packet["operator"] == decision["operator"] == native.ADMINISTRATOR
                   and packet["vantage"] == {"hostname": socket.gethostname(), "uid": os.getuid()},
                   "packet-or-vantage-mismatch")
    custody = packet["custody"]
    native.require(bound(ns.age) == custody["age"] and custody["readbackIdentity"] == local["readbackIdentity"]
                   and custody["ownerRecipient"] == local["recipient"].strip()
                   and custody["readbackRecipient"] == local["readbackRecipient"].strip(), "custody-changed")
    for row in [*packet["tools"], *packet["baselines"]]:
        native.verify_bound(row)
    native.require(packet["native"] == binding(ns.kubeconfig), "credential-binding-changed")
    origin, contexts = native.ssl_contexts(packet)
    check_custody(custody)
    timeout = min(TIMEOUT, (end - native.timestamp()).total_seconds())
    native.require(timeout > 0, "approval-window-not-open")
    evidence = request_dir / "evidence"
    evidence.mkdir(mode=0o700)
    receipt = {"attemptId": decision["attemptId"], "method": "GET", "path": EXPECTED_PATH,
               "decisionSha256": native.digest(raw), "startedAtUtc": native.timestamp().isoformat()}
    try:
        status, response = native.wire_get(origin, contexts, REQUEST, EXPECTED_PATH, timeout, MAX_BYTES)
        receipt.update(httpStatus=status, bytes=len(response))
        native.require(status == 200 and len(response) <= MAX_BYTES, "unexpected-status-or-size")
        receipt.update(clusterUid=identify(response), responseSha256=native.digest(response),
                       bodyBase64=base64.b64encode(response).decode("ascii"), status="observed")
    except (OSError, http.client.HTTPException, TypeError, KeyError, ValueError):
        receipt.update(status="stopped")
    native.store(evidence / "identity.json.age", native.canon(receipt), custody)
    print(f"Management identity {receipt['status']}; encrypted receipt retained; no further GETs")
    return 0 if receipt["status"] == "observed" else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "execute"))
    for arg in ("request-dir", "custody", "kubeconfig", "age"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    ns = parser.parse_args(argv)
    os.umask(0o077)
    directory = ns.request_dir
    try:
        native.check_private(directory.parent, directory=True)
        native.require(directory.name.startswith("s428-management-identity-"), "invalid-attempt-id")
        if ns.mode == "prepare":
            build(ns, directory)
            return 0
        native.check_private(directory, directory=True)
        return execute(ns, directory)
    except (AuthorityLineageError, OSError, ValueError, TypeError, KeyError, AttributeError,
            subprocess.SubprocessError, yaml.YAMLError):
        print("Management identity attempt held: missing or invalid approval, binding, or custody", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
