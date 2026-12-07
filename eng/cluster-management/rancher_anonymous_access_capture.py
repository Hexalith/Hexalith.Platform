#!/usr/bin/env python3
"""Capture only the signed, allowlisted-workstation anonymous Rancher checks."""

import argparse
import base64
import datetime as dt
import http.client
import json
import os
from pathlib import Path
import re
import signal
import socket
import ssl
import subprocess
import sys

import rancher_closeout_artifacts as artifacts
import rancher_management_capture as common


native = common.native
require = native.require
HERE = Path(__file__).resolve().parent
PROCEDURE = HERE / "RANCHER-ACCESS-CLOSEOUT-ATTEMPT.md"
NAMESPACE = "hexalith-rancher-anonymous-access"
HOST = "rancher.mgmt.hexalith.com"
ADDRESS = "10.250.28.2"
IMPORTED = "c-ncwst"
API = ("/v3/clusters", f"/k8s/clusters/{IMPORTED}/api/v1/namespaces/kube-system")
ROUTES = (*API, "/")
TIMEOUT = 8
MAX_BYTES = 2 * 1024**2
WINDOW = dt.timedelta(hours=2)
AUTHORIZATION = ("I approve one attempt of exactly three credential-free GETs from this allowlisted workstation "
                 "to the private Rancher HTTPS origin in the reviewed scope and UTC window. No redirects, retries, "
                 "login, DNS probes, mutations, other vantages or public-network claims are authorized.")


def scope():
    return {"story": "4.28", "method": "GET", "vantage": "allowlisted-workstation-anonymous",
            "origin": f"https://{HOST}", "connectAddress": ADDRESS, "requests": list(ROUTES),
            "maxRequests": len(ROUTES), "timeoutSecondsPerRequest": TIMEOUT, "maxBytesPerResponse": MAX_BYTES,
            "trust": "pinned-private-ca-and-hostname", "followRedirects": False, "sendCredentials": False}


def local_inputs(ns):
    p4 = artifacts.read_receipt("p4-install", artifacts.signed_decision("p5-auth")["prerequisitesSha256"]["stage_p4_result_json"])
    p6 = artifacts.read_receipt("p6-import", artifacts.signed_decision("p7a-native-cert")["prerequisitesSha256"]["stage_p6_result_json"])
    ca = common.identity.bound(ns.ca)
    require(p4["fqdn"] == HOST and p4["privateCaCrtSha256"] == ca["sha256"] and p4["httpsPingWithPrivateCa"] == "pong"
            and p6["rancherImport"]["clusterId"] == IMPORTED and p6["rancherImport"]["rancherProxyKubeSystemHttp"] == 200,
            "target-trust-or-import-changed")
    observation = common.EVIDENCE / "s428-management-inventory-20261206t234610z/result.json"
    require(json.loads(observation.read_bytes())["matchedPriorManagementIdentity"] is True, "missing-management-observation")
    iptool = common.identity.bound("/usr/sbin/ip")
    (route,) = json.loads(subprocess.run([iptool["path"], "-j", "-4", "route", "get", ADDRESS],
                                        timeout=5, capture_output=True, check=True).stdout)
    require(route.get("dev") and route.get("prefsrc"), "unknown-local-route")
    paths = [Path(__file__), PROCEDURE, artifacts.__file__, HERE / "rancher_image_scan_binding.py"]
    paths.extend(artifacts.directory(stage) / file for stage, file in (
        ("p4-install", "result.json"), ("p5-auth", "decision.json"), ("p5-auth", "decision.json.sig"),
        ("p6-import", "result.json"), ("p7a-native-cert", "decision.json"), ("p7a-native-cert", "decision.json.sig")))
    return {"ca": ca, "cwdVantage": common.operator(), "localRoute": {k: route.get(k) for k in ("dev", "gateway", "prefsrc")},
            "toolsAndEvidence": [*common.bound_tools(), iptool, *[common.identity.bound(p) for p in [observation, *paths]]],
            "custody": common.custody_inputs(ns)}


def decision_for(packet, cipher):
    return {"attemptId": packet["attemptId"], "operator": native.ADMINISTRATOR, "window": packet["window"],
            "namespace": NAMESPACE, "authorization": AUTHORIZATION, "scopeSha256": scope_digest(),
            "ciphertextSha256": native.digest(cipher), "procedureSha256": common.identity.bound(PROCEDURE)["sha256"],
            "entrypointSha256": common.identity.bound(__file__)["sha256"]}


def scope_digest():
    return native.digest(native.canon(scope()))


def context(ca):
    return ssl.create_default_context(cadata=native.verify_bound(ca).decode("ascii"))


def prepare(ns):
    inputs = local_inputs(ns)
    context(inputs["ca"])
    common.identity.check_custody(inputs["custody"])
    begin = native.timestamp()
    end = begin + WINDOW
    packet = {"attemptId": ns.request_dir.name, "window": {"beginUtc": begin.isoformat(), "endUtc": end.isoformat()},
              "scope": scope(), "inputs": inputs}
    ns.request_dir.mkdir(mode=0o700)
    enc = ns.request_dir / "input.json.age"
    native.store(enc, native.canon(packet), inputs["custody"])
    (ns.request_dir / "approval.json").write_bytes(native.canon(decision_for(packet, enc.read_bytes())))
    (ns.request_dir / "scope.json").write_bytes(native.canon(scope()))
    print(f"Unsigned anonymous Rancher access request prepared, expires {end.isoformat()}")


def validate(ns, signed):
    raw = common.private_read(ns.request_dir / "approval.json")
    decision = json.loads(raw)
    if signed:
        sig = common.private_read(ns.request_dir / "approval.json.sig")
        common.bound_tools()
        common.verify_detached_signature(raw, sig.decode("ascii"), namespace=NAMESPACE)
    start, end = [native.parse_time(decision["window"][key]) for key in ("beginUtc", "endUtc")]
    require(start < end <= start + WINDOW and end > native.timestamp()
            and (not signed or start <= native.timestamp()), "approval-window-invalid")
    inputs = local_inputs(ns)
    cipher = common.private_read(ns.request_dir / "input.json.age")
    require(native.digest(cipher) == decision["ciphertextSha256"], "encrypted-input-changed")
    packet = common.decrypt(cipher, inputs["custody"])
    require(raw == native.canon(decision_for(packet, cipher)) and packet["attemptId"] == ns.request_dir.name
            and packet["inputs"] == inputs and packet["scope"] == scope()
            and common.private_read(ns.request_dir / "scope.json") == native.canon(scope()), "exact-binding-changed")
    common.identity.check_custody(inputs["custody"])
    dest = ns.request_dir / "evidence"
    require(not os.path.lexists(dest), "attempt-already-claimed")
    return native.digest(raw), end, inputs["custody"], context(inputs["ca"]), dest


class DirectHTTPSConnection(http.client.HTTPSConnection):
    def connect(self):
        remote = socket.create_connection((ADDRESS, 443), timeout=self.timeout)
        try:
            self.sock = self._context.wrap_socket(remote, server_hostname=HOST)
        except BaseException:
            remote.close()
            raise


def fetch(path, timeout, tls):
    require(path in ROUTES, "request-outside-scope")

    def expired(signum, frame):
        raise TimeoutError("anonymous-get-deadline")

    prior = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, timeout)
    try:
        conn = DirectHTTPSConnection(HOST, timeout=timeout, context=tls)
        try:
            conn.request("GET", path, headers={"Accept": "application/json,text/html", "Accept-Encoding": "identity",
                                              "Connection": "close"})
            response = conn.getresponse()
            return response.status, response.getheader("Content-Type"), response.getheader("Location"), response.read(MAX_BYTES + 1)
        finally:
            conn.close()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, prior)


def collect(end, get, keep):
    outcomes = {}
    for i, path in enumerate(ROUTES, 1):
        now = native.timestamp()
        timeout = min(TIMEOUT, (end - now).total_seconds())
        require(timeout > 0, "approval-window-closed")
        receipt = {"ordinal": i, "method": "GET", "path": path, "startedAtUtc": now.isoformat()}
        try:
            status, media, location, body = get(path, timeout)
        except (OSError, http.client.HTTPException):
            keep(i, {**receipt, "transportFailed": True})
            raise ValueError("anonymous-transport-failed") from None
        receipt.update(httpStatus=status, contentType=media, location=location, bytes=len(body), responseSha256=native.digest(body))
        if len(body) <= MAX_BYTES:
            receipt["bodyBase64"] = base64.b64encode(body).decode("ascii")
        keep(i, receipt)
        require(len(body) <= MAX_BYTES and native.timestamp() <= end, "anonymous-read-outside-budget")
        if path in API:
            require(status in (401, 403), "protected-endpoint-did-not-deny")
            outcomes[path] = {"httpStatus": status, "classification": "anonymous-denied"}
        else:
            outcomes[path] = {"httpStatus": status, "classification": "ui-response-only-no-authentication-tested"}
    return outcomes


def run(ns):
    digest, end, custody, tls, dest = validate(ns, signed=True)
    require(native.timestamp() < end, "approval-window-closed")
    dest.mkdir(mode=0o700)
    base = {"attemptId": ns.request_dir.name, "decisionSha256": digest, "scopeSha256": scope_digest()}

    def store(name, row):
        native.store(dest / name, native.canon({**base, **row}), custody)

    store("intent.json.age", {"claimedAtUtc": native.timestamp().isoformat()})
    try:
        outcomes = collect(end, lambda path, timeout: fetch(path, timeout, tls),
                           lambda i, rec: store(f"get-{i:02}.json.age", rec))
        store("result.json.age", {"status": "captured", "outcomes": outcomes, "acceptanceGranted": False})
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        store("stopped.json.age", {"status": "stopped", "retryAuthorized": False})
        raise
    print("Captured 3 anonymous GETs with encrypted readback. No other vantage was tested.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "check", "execute"))
    for arg in ("request-dir", "custody", "age", "ca"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    ns = parser.parse_args(argv)
    os.umask(0o077)
    try:
        require(re.fullmatch(r"s428-rancher-anonymous-[a-z0-9-]+", ns.request_dir.name), "wrong-attempt-id")
        native.check_private(ns.request_dir.parent, directory=True)
        require(not ns.request_dir.parent.is_relative_to(HERE.parents[1]), "request-must-stay-outside-checkout")
        if ns.mode == "prepare":
            prepare(ns)
        else:
            native.check_private(ns.request_dir, directory=True)
            if ns.mode == "check":
                validate(ns, signed=False)
                print("Offline packet and custody verified. No live requests made.")
            else:
                run(ns)
        return 0
    except (artifacts.BindingError, common.AuthorityLineageError, OSError, ValueError, KeyError, TypeError,
            AttributeError, StopIteration, subprocess.SubprocessError):
        print("Anonymous Rancher access held: approval, input, window, response or custody check failed", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
