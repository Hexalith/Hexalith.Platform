#!/usr/bin/env python3
"""Prepare, check or execute one exact signed Story 4.28 management inventory."""

import argparse
import base64
import datetime as dt
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time

import yaml

from authority_lineage import AuthorityLineageError, verify_detached_signature
import rancher_discovery as native
import rancher_management_identity as identity
import rancher_management_inventory as inventory


HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parents[1] / "_bmad-output/implementation-artifacts/evidence/epic-4/4-28"
PRIOR_NAME = "s428-management-identity-20261206t230524z-request"
PRIOR_RESULT = EVIDENCE / "s428-management-identity-20261206t230524z/result.json"
PROCEDURE = HERE / "RANCHER-MANAGEMENT-INVENTORY-ATTEMPT.md"
NAMESPACE = "hexalith-rancher-management-inventory"
AUTHORIZATION = ("I approve one attempt of only the management K3s GETs, conditional CRD-gated reads and "
                 "continuation pages in the attached exact scope. Use the named operator, direct management API "
                 "origin, workstation, reviewed management UID and UTC window. Stop on identity, version, scope, "
                 "status, budget or custody failure. No mutation, other vantage, Rancher proxy, credential issuance, "
                 "restore or follow-on attempt is authorized.")
REQUEST = {"credential": True, "accept": "application/json"}
WINDOW_LIMIT = dt.timedelta(hours=2)
REQUIRE = native.require


def bound_tools():
    ssh_keygen = shutil.which("ssh-keygen")
    REQUIRE(ssh_keygen and Path(ssh_keygen).resolve() == Path("/usr/bin/ssh-keygen"), "unexpected-signature-tool")
    files = [Path(__file__), PROCEDURE, Path(inventory.__file__), Path(identity.__file__), Path(native.__file__),
             HERE / "authority_lineage.py", HERE / "evidence.py",
             HERE.parent / "kubernetes-upgrade/verify_prerequisites.py", Path(ssh_keygen), Path(sys.executable)]
    files.extend(sorted(Path(yaml.__file__).parent.glob("*.py")))
    return [identity.bound(path) for path in files]


def comparison_inputs():
    return [identity.bound(EVIDENCE / folder / name) for folder, name in (
        ("s428-stage-p3-artifacts-20261206", "decision.json"),
        ("s428-stage-p3-artifacts-20261206", "decision.json.sig"),
        ("s428-stage-p3-artifacts-20261206", "artifact-ledger.json"),
        ("s428-stage-p4-install-20261206", "result.json"),
        ("s428-stage-p6-import-20261206", "result.json"),
        (".", "offline-artifact-replay.json"),
    )]


def custody_inputs(ns):
    native.check_private(ns.custody)
    local = json.loads(ns.custody.read_bytes())
    native.check_private(Path(local["readbackIdentity"]))
    return {"age": identity.bound(ns.age), "ownerRecipient": local["recipient"].strip(),
            "readbackRecipient": local["readbackRecipient"].strip(), "readbackIdentity": local["readbackIdentity"]}


def decrypt(cipher, custody):
    return json.loads(subprocess.run(
        [custody["age"]["path"], "-d", "-i", custody["readbackIdentity"]],
        input=cipher, capture_output=True, timeout=30, check=True,
    ).stdout)


def private_read(path):
    native.check_private(path)
    return path.read_bytes()


def prior_identity(directory, custody, config):
    """Use only the authenticated earlier identity and its encrypted readback."""
    native.check_private(directory, directory=True)
    REQUIRE(directory.name == PRIOR_NAME, "wrong-prior-attempt")
    sanitized = json.loads(PRIOR_RESULT.read_bytes())
    decision_raw = private_read(directory / "approval.json")
    signature = private_read(directory / "approval.json.sig")
    cipher = private_read(directory / "evidence/identity.json.age")
    REQUIRE((native.digest(decision_raw), native.digest(signature), native.digest(cipher)) == (
        sanitized["decisionSha256"], sanitized["signatureSha256"], sanitized["ciphertextReceiptSha256"])
        and sanitized["verifiedDirectTls"] is True and sanitized["independentEncryptedReceiptReadback"] is True
        and sanitized["distinctFromWorkloadCluster"] is True and sanitized["remoteRequests"] == 1,
        "prior-identity-bindings-changed")
    verify_detached_signature(decision_raw, signature.decode("ascii"), namespace=identity.NAMESPACE)
    decision = json.loads(decision_raw)
    REQUIRE(decision["attemptId"] == PRIOR_NAME == sanitized["attemptId"] and decision["operator"] == native.ADMINISTRATOR
            and decision["ageSha256"] == custody["age"]["sha256"] and decision["authorization"] == identity.AUTHORIZATION
            and decision["path"] == identity.EXPECTED_PATH and decision["method"] == "GET"
            and decision["maxRequests"] == 1 and decision["procedureSha256"] == sanitized["procedureSha256"],
            "wrong-prior-identity-decision")
    enc = private_read(directory / "input.json.age")
    REQUIRE(native.digest(enc) == decision["ciphertextSha256"], "prior-identity-input-changed")
    old_input = decrypt(enc, custody)
    REQUIRE(old_input["native"] == config and old_input["attemptId"] == PRIOR_NAME,
            "management-credential-or-trust-changed")
    receipt = decrypt(cipher, custody)
    start, end = [native.parse_time(decision["window"][key]) for key in ("beginUtc", "endUtc")]
    observed = native.parse_time(receipt["startedAtUtc"])
    body = base64.b64decode(receipt["bodyBase64"], validate=True)
    uid = identity.identify(body)
    REQUIRE(receipt["attemptId"] == PRIOR_NAME and receipt["decisionSha256"] == native.digest(decision_raw)
            and receipt["method"] == "GET" and receipt["path"] == identity.EXPECTED_PATH
            and receipt["status"] == "observed" and receipt["httpStatus"] == 200 and start <= observed < end
            and receipt["clusterUid"] == uid and receipt["responseSha256"] == native.digest(body)
            and receipt["bytes"] == len(body) <= identity.MAX_BYTES, "invalid-prior-identity-receipt")
    return {"uid": uid, "result": identity.bound(PRIOR_RESULT), "decisionSha256": native.digest(decision_raw),
            "receiptSha256": native.digest(cipher)}


def operator():
    return {"hostname": socket.gethostname(), "uid": os.getuid()}


def scope_bytes():
    return native.canon(inventory.scope())


def decision_for(packet, cipher):
    return {"story": "4.28", "attemptId": packet["attemptId"], "operator": native.ADMINISTRATOR,
            "window": packet["window"], "namespace": NAMESPACE, "authorization": AUTHORIZATION,
            "target": "rancher-mgmt direct K3s API", "method": "GET", "budget": inventory.scope()["budget"],
            "scopeSha256": native.digest(scope_bytes()), "ciphertextSha256": native.digest(cipher),
            "procedureSha256": identity.bound(PROCEDURE)["sha256"],
            "entrypointSha256": identity.bound(Path(__file__))["sha256"], "ageSha256": packet["custody"]["age"]["sha256"],
            "identityReceiptSha256": packet["priorIdentity"]["receiptSha256"]}


def prepare(ns):
    custody = custody_inputs(ns)
    config = identity.binding(ns.kubeconfig)
    prior = prior_identity(ns.prior, custody, config)
    begin = native.parse_time(ns.begin_utc) if ns.begin_utc else native.timestamp()
    end = native.parse_time(ns.end_utc) if ns.end_utc else begin + WINDOW_LIMIT
    REQUIRE(begin < end <= begin + WINDOW_LIMIT and end > native.timestamp(), "invalid-window")
    packet = {"attemptId": ns.request_dir.name, "operator": native.ADMINISTRATOR, "vantage": operator(),
              "window": {"beginUtc": begin.isoformat(), "endUtc": end.isoformat()}, "native": config,
              "priorIdentity": prior, "custody": custody, "tools": bound_tools(), "baselines": comparison_inputs(),
              "scopeSha256": native.digest(scope_bytes())}
    native.ssl_contexts(packet)  # No connection. Check the real credential and CA files locally.
    identity.check_custody(custody)
    ns.request_dir.mkdir(mode=0o700)
    enc = ns.request_dir / "input.json.age"
    native.store(enc, native.canon(packet), custody)
    decision = decision_for(packet, enc.read_bytes())
    (ns.request_dir / "scope.json").write_bytes(scope_bytes())
    (ns.request_dir / "approval.json").write_bytes(native.canon(decision))
    print(f"Unsigned management inventory request prepared through {end.isoformat()}; no live requests")


def validate_request(ns, *, signed):
    raw = private_read(ns.request_dir / "approval.json")
    decision = json.loads(raw)
    if signed:
        signature = private_read(ns.request_dir / "approval.json.sig")
        bound_tools()  # Ensure signature verification resolves the expected local executable.
        verify_detached_signature(raw, signature.decode("ascii"), namespace=NAMESPACE)
    start, end = [native.parse_time(decision["window"][key]) for key in ("beginUtc", "endUtc")]
    REQUIRE(start < end <= start + WINDOW_LIMIT and end > native.timestamp(), "invalid-or-expired-window")
    REQUIRE(not signed or start <= native.timestamp(), "approval-window-not-open")
    custody = custody_inputs(ns)
    cipher = private_read(ns.request_dir / "input.json.age")
    REQUIRE(decision["ciphertextSha256"] == native.digest(cipher) and decision["ageSha256"] == custody["age"]["sha256"]
            and decision["entrypointSha256"] == identity.bound(Path(__file__))["sha256"], "decision-binding-changed")
    config = identity.binding(ns.kubeconfig)
    prior = prior_identity(ns.prior, custody, config)
    packet = decrypt(cipher, custody)
    REQUIRE(raw == native.canon(decision_for(packet, cipher)) and packet["attemptId"] == ns.request_dir.name
            and packet["operator"] == native.ADMINISTRATOR and packet["vantage"] == operator()
            and packet["native"] == config and packet["priorIdentity"] == prior and packet["custody"] == custody
            and packet["tools"] == bound_tools() and packet["baselines"] == comparison_inputs()
            and packet["scopeSha256"] == native.digest(scope_bytes())
            and private_read(ns.request_dir / "scope.json") == scope_bytes(), "packet-binding-changed")
    origin, contexts = native.ssl_contexts(packet)
    identity.check_custody(custody)
    evidence = ns.request_dir / "evidence"
    REQUIRE(not os.path.lexists(evidence), "attempt-already-claimed")
    return packet, native.digest(raw), start, end, origin, contexts, evidence


def collect(uid, attempt, decision_digest, end, fetch, keep, *, monotonic=time.monotonic):
    """Capture one read at a time and require encrypted readback before progress."""
    count = 0
    wire_seconds = 0.0

    def receive(target, limit):
        nonlocal count, wire_seconds
        stamp = native.timestamp()
        timeout = min(inventory.REQUEST_SECONDS, inventory.WIRE_SECONDS - wire_seconds, (end - stamp).total_seconds())
        REQUIRE(timeout > 0, "inventory-time-budget-exhausted")
        count += 1
        receipt = {"attemptId": attempt, "decisionSha256": decision_digest, "ordinal": count, "method": "GET",
                   "target": target, "startedAtUtc": stamp.isoformat()}
        before = monotonic()
        try:
            status, body = fetch(target, timeout, limit)
        except (OSError, http.client.HTTPException):
            receipt.update(transportFailed=True, elapsedSeconds=monotonic() - before)
            keep(f"get-{count:03}.json.age", receipt)
            raise ValueError("management-inventory-transport-failed") from None
        elapsed = monotonic() - before
        wire_seconds += elapsed
        receipt.update(httpStatus=status, bytes=len(body), responseSha256=native.digest(body), elapsedSeconds=elapsed)
        if len(body) <= limit:
            receipt["bodyBase64"] = base64.b64encode(body).decode("ascii")
        else:
            receipt["overLimit"] = True
        keep(f"get-{count:03}.json.age", receipt)
        REQUIRE(elapsed <= timeout and native.parse_time(receipt["startedAtUtc"]) + dt.timedelta(seconds=elapsed) <= end,
                "inventory-read-outside-budget")
        return status, body

    pages, gates = inventory.walk(uid, receive)
    return {"requests": count, "wireSeconds": wire_seconds, "confirmedCrds": gates,
            "listedCounts": {route: len(items) for route, items in pages.items()},
            "imageSlots": inventory.image_slots(pages)}


def run(ns):
    packet, decision_sha, start, end, origin, contexts, evidence = validate_request(ns, signed=True)
    REQUIRE(start <= native.timestamp() < end, "approval-window-not-open")
    evidence.mkdir(mode=0o700)  # Atomic, one-way claim. A failed/incomplete attempt cannot be replayed.

    def keep(filename, data):
        native.store(evidence / filename, native.canon(data), packet["custody"])

    summary = {"attemptId": packet["attemptId"], "decisionSha256": decision_sha, "scopeSha256": packet["scopeSha256"]}
    keep("intent.json.age", {**summary, "claimedAtUtc": native.timestamp().isoformat()})
    try:
        result = collect(packet["priorIdentity"]["uid"], packet["attemptId"], decision_sha, end,
                         lambda target, timeout, limit: native.wire_get(origin, contexts, REQUEST, target, timeout, limit), keep)
        keep("result.json.age", {**summary, **result, "status": "captured", "acceptanceGranted": False})
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, subprocess.SubprocessError):
        keep("stopped.json.age", {**summary, "status": "stopped", "retryAuthorized": False})
        raise
    print(f"Captured {result['requests']} management GETs; encrypted readback complete; acceptance not assessed")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "check", "execute"))
    for arg in ("request-dir", "prior", "custody", "kubeconfig", "age"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    parser.add_argument("--begin-utc")
    parser.add_argument("--end-utc")
    ns = parser.parse_args(argv)
    os.umask(0o077)
    try:
        REQUIRE(re.fullmatch(r"s428-management-inventory-[a-z0-9-]+", ns.request_dir.name), "invalid-attempt-id")
        native.check_private(ns.request_dir.parent, directory=True)
        REQUIRE(not ns.request_dir.parent.is_relative_to(HERE.parents[1]), "request-must-stay-outside-checkout")
        if ns.mode == "prepare":
            prepare(ns)
        else:
            REQUIRE(ns.begin_utc is None and ns.end_utc is None, "no-window-overrides")
            native.check_private(ns.request_dir, directory=True)
            if ns.mode == "check":
                validate_request(ns, signed=False)
                print("Offline packet and custody verified; no live requests; no operational authority")
            else:
                run(ns)
        return 0
    except (AuthorityLineageError, OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError,
            subprocess.SubprocessError, yaml.YAMLError):
        print("Management inventory held: approval, input, time, transport, response, or custody check failed", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
