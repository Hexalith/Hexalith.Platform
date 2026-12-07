#!/usr/bin/env python3
"""Capture one signed Story 4.28 allowlisted-administrator Rancher access check.

Offline prepare/check modes make zero network connections. Execute mode requires
a valid detached Administrator SSH signature under hexalith-rancher-admin-access,
verifies live pinned-CA TLS, records the fresh private browser Keycloak MFA
attestation, reads the normally issued R_SESS session cookie via hidden prompt
(never CLI flags, env vars, plaintext files, or receipts), and performs exactly
three read-only GETs with encrypted readback.
"""

import argparse
import base64
import datetime as dt
import getpass
import http.client
import json
import os
from pathlib import Path
import platform
import re
import shutil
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
NAMESPACE = "hexalith-rancher-admin-access"
HOST = "rancher.mgmt.hexalith.com"
ADDRESS = "10.250.28.2"
KEYCLOAK_ORIGIN = "https://auth.tache.ai"
KEYCLOAK_ISSUER = "https://auth.tache.ai/realms/tache"
KEYCLOAK_CLIENT_ID = "rancher-mgmt"
KEYCLOAK_MFA_FLOW = "Browser with 2FA"
SOLE_ADMIN_USER_ID = "u-bfz73pp7eg"
IMPORTED_CLUSTER_ID = "c-ncwst"
IMPORTED_CLUSTER_NAME = "hexalith-node1"
EXPECTED_NODE_NAME = "node1"
WORKLOAD_KUBE_SYSTEM_UID = "b5860674-1d1e-4a3b-b413-e1bb3b9a4557"
PINNED_CA_DER_SHA256 = "bf897ea213a9f6e25e3267d037b1e7a226a23ee38dbcda417bfac0fd52125c0c"
ROUTES = (
    f"/v3/clusters/{IMPORTED_CLUSTER_ID}",
    f"/v3/clusters/{IMPORTED_CLUSTER_ID}/nodes",
    f"/k8s/clusters/{IMPORTED_CLUSTER_ID}/api/v1/namespaces/kube-system",
)
TIMEOUT = 8
MAX_BYTES = 2 * 1024**2
WINDOW = dt.timedelta(hours=2)
SESSION_COOKIE_RE = re.compile(r"^[A-Za-z0-9._:%+=/-]{16,4096}$")
AUTHORIZATION = (
    "I approve one read-only allowlisted-administrator access attempt on this workstation "
    "in the reviewed scope and UTC window: one fresh private browser Keycloak MFA login on "
    "the exact Rancher and Keycloak origins with no administrative mutations, followed by "
    "exactly three credentialed GETs using the normally issued session cookie (no redirects, "
    "no retries, no credential export). Proxy success is not native access proof."
)


def is_wsl():
    return "microsoft" in platform.release().lower() or Path("/proc/sys/fs/binfmt_misc/WSLInterop").exists()


def scope():
    return {
        "story": "4.28",
        "method": "GET",
        "vantage": "allowlisted-workstation-administrator",
        "origin": f"https://{HOST}",
        "connectAddress": ADDRESS,
        "keycloakOrigin": KEYCLOAK_ORIGIN,
        "keycloakIssuer": KEYCLOAK_ISSUER,
        "keycloakClientId": KEYCLOAK_CLIENT_ID,
        "keycloakMfaFlow": KEYCLOAK_MFA_FLOW,
        "expectedRancherUserId": SOLE_ADMIN_USER_ID,
        "expectedClusterId": IMPORTED_CLUSTER_ID,
        "expectedClusterName": IMPORTED_CLUSTER_NAME,
        "expectedNodeName": EXPECTED_NODE_NAME,
        "expectedWorkloadKubeSystemUid": WORKLOAD_KUBE_SYSTEM_UID,
        "requests": list(ROUTES),
        "maxRequests": len(ROUTES),
        "timeoutSecondsPerRequest": TIMEOUT,
        "maxBytesPerResponse": MAX_BYTES,
        "trust": "pinned-private-ca-and-windows-current-user-root",
        "browserSessionMode": "fresh-private-interactive-mfa-only",
        "followRedirects": False,
        "sendSessionCookie": True,
        "exportCredentials": False,
        "proxySuccessIsNotNativeAccessProof": True,
    }


def scope_digest():
    return native.digest(native.canon(scope()))


def ca_der_sha256(pem_bytes):
    der = ssl.PEM_cert_to_DER_cert(pem_bytes.decode("ascii"))
    return native.digest(der)


def windows_trust_posture(expected_der_sha256):
    require(bool(re.fullmatch(r"[0-9a-f]{64}", expected_der_sha256)), "invalid-ca-der-sha256")
    ps = shutil.which("powershell.exe") or "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
    require(Path(ps).is_file(), "wsl-windows-trust-inspector-missing")
    script = f"""
$ErrorActionPreference = "Stop"
$sha = [System.Security.Cryptography.SHA256]::Create()
$expected = "{expected_der_sha256}"
function Count-StoreMatches($loc) {{
  $store = New-Object System.Security.Cryptography.X509Certificates.X509Store("Root", $loc)
  $store.Open([System.Security.Cryptography.X509Certificates.OpenFlags]::ReadOnly)
  try {{
    $n = 0
    foreach ($c in $store.Certificates) {{
      if ((([BitConverter]::ToString($sha.ComputeHash($c.RawData)) -replace "-","").ToLowerInvariant()) -eq $expected) {{ $n++ }}
    }}
    return $n
  }} finally {{
    $store.Close()
  }}
}}
[ordered]@{{
  currentUserRootMatchCount = (Count-StoreMatches "CurrentUser")
  localMachineRootMatchCount = (Count-StoreMatches "LocalMachine")
}} | ConvertTo-Json -Depth 2 -Compress
"""
    proc = subprocess.run(
        [ps, "-NoProfile", "-NonInteractive", "-InputFormat", "None", "-Command", script],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=True,
    )
    data = json.loads(proc.stdout.strip())
    cu_matches = data["currentUserRootMatchCount"]
    lm_matches = data["localMachineRootMatchCount"]
    require(type(cu_matches) is int and type(lm_matches) is int, "invalid-windows-trust-counts")
    require(cu_matches == 1 and lm_matches == 0, "windows-rancher-trust-store-mismatch")
    return {
        "inspected": True,
        "pinnedCaDerSha256": expected_der_sha256,
        "currentUserRootMatchCount": cu_matches,
        "localMachineRootMatchCount": lm_matches,
    }


def local_inputs(ns):
    p4_sha = artifacts.signed_decision("p5-auth")["prerequisitesSha256"]["stage_p4_result_json"]
    p5_sha = artifacts.signed_decision("p6-import")["prerequisitesSha256"]["stage_p5_result_json"]
    p6_sha = artifacts.signed_decision("p7a-native-cert")["prerequisitesSha256"]["stage_p6_result_json"]
    p4 = artifacts.read_receipt("p4-install", p4_sha)
    p5 = artifacts.read_receipt("p5-auth", p5_sha)
    p6 = artifacts.read_receipt("p6-import", p6_sha)

    ca = common.identity.bound(ns.ca)
    ca_pem = native.verify_bound(ca)
    der_sha = ca_der_sha256(ca_pem)
    require(der_sha == PINNED_CA_DER_SHA256, "pinned-ca-der-digest-mismatch")

    require(
        p4["fqdn"] == HOST
        and p4["privateCaCrtSha256"] == ca["sha256"]
        and p4["httpsPingWithPrivateCa"] == "pong",
        "p4-trust-prerequisite-changed",
    )
    require(
        p5["fqdn"] == HOST
        and p5["oidcProvider"] == "keycloakoidc"
        and p5["keycloakIssuer"] == KEYCLOAK_ISSUER
        and p5["keycloakClientId"] == KEYCLOAK_CLIENT_ID
        and p5["keycloakMfaFlowOverride"] == KEYCLOAK_MFA_FLOW
        and p5["localSignInAndRevocation"]["publicAuthProvidersFinal"] == ["keycloakoidc"]
        and p5["localSignInAndRevocation"]["soleAdminRancherUserId"] == SOLE_ADMIN_USER_ID
        and p5["localSignInAndRevocation"]["soleAdminInvariant"]["enabledHumanUserCount"] == 1,
        "p5-auth-prerequisite-changed",
    )
    rancher_import = p6["rancherImport"]
    require(
        rancher_import["clusterId"] == IMPORTED_CLUSTER_ID
        and rancher_import["clusterName"] == IMPORTED_CLUSTER_NAME
        and rancher_import["state"] == "active"
        and rancher_import["driver"] == "imported"
        and rancher_import["rancherProxyKubeSystemHttp"] == 200
        and rancher_import["rancherProxyKubeSystemUid"] == WORKLOAD_KUBE_SYSTEM_UID,
        "p6-import-prerequisite-changed",
    )

    observation = common.EVIDENCE / "s428-management-inventory-20261206t234610z/result.json"
    require(json.loads(observation.read_bytes())["matchedPriorManagementIdentity"] is True, "missing-management-observation")

    iptool = common.identity.bound("/usr/sbin/ip")
    (route,) = json.loads(
        subprocess.run(
            [iptool["path"], "-j", "-4", "route", "get", ADDRESS],
            timeout=5,
            capture_output=True,
            check=True,
        ).stdout
    )
    require(route.get("dev") and route.get("prefsrc"), "unknown-local-route")

    win_trust = windows_trust_posture(der_sha) if is_wsl() else {"inspected": False, "pinnedCaDerSha256": der_sha}

    paths = [Path(__file__), PROCEDURE, artifacts.__file__, HERE / "rancher_image_scan_binding.py"]
    paths.extend(
        artifacts.directory(stage) / file
        for stage, file in (
            ("p4-install", "result.json"),
            ("p5-auth", "decision.json"),
            ("p5-auth", "decision.json.sig"),
            ("p5-auth", "result.json"),
            ("p6-import", "decision.json"),
            ("p6-import", "decision.json.sig"),
            ("p6-import", "result.json"),
            ("p7a-native-cert", "decision.json"),
            ("p7a-native-cert", "decision.json.sig"),
        )
    )
    return {
        "ca": ca,
        "caDerSha256": der_sha,
        "p4ResultSha256": p4_sha,
        "p5ResultSha256": p5_sha,
        "p6ResultSha256": p6_sha,
        "windowsTrustPosture": win_trust,
        "cwdVantage": common.operator(),
        "localRoute": {k: route.get(k) for k in ("dev", "gateway", "prefsrc")},
        "toolsAndEvidence": [*common.bound_tools(), iptool, *[common.identity.bound(p) for p in [observation, *paths]]],
        "custody": common.custody_inputs(ns),
    }


def decision_for(packet, cipher):
    return {
        "story": "4.28",
        "attemptId": packet["attemptId"],
        "operator": native.ADMINISTRATOR,
        "vantage": "allowlisted-workstation-administrator",
        "window": packet["window"],
        "namespace": NAMESPACE,
        "authorization": AUTHORIZATION,
        "scopeSha256": scope_digest(),
        "ciphertextSha256": native.digest(cipher),
        "procedureSha256": common.identity.bound(PROCEDURE)["sha256"],
        "entrypointSha256": common.identity.bound(__file__)["sha256"],
        "ageSha256": packet["inputs"]["custody"]["age"]["sha256"],
        "p4ResultSha256": packet["inputs"]["p4ResultSha256"],
        "p5ResultSha256": packet["inputs"]["p5ResultSha256"],
        "p6ResultSha256": packet["inputs"]["p6ResultSha256"],
    }


def context(ca):
    return ssl.create_default_context(cadata=native.verify_bound(ca).decode("ascii"))


def prepare(ns):
    inputs = local_inputs(ns)
    context(inputs["ca"])
    common.identity.check_custody(inputs["custody"])
    begin = native.timestamp()
    end = begin + WINDOW
    packet = {
        "attemptId": ns.request_dir.name,
        "window": {"beginUtc": begin.isoformat(), "endUtc": end.isoformat()},
        "scope": scope(),
        "inputs": inputs,
    }
    ns.request_dir.mkdir(mode=0o700)
    enc = ns.request_dir / "input.json.age"
    native.store(enc, native.canon(packet), inputs["custody"])
    (ns.request_dir / "scope.json").write_bytes(native.canon(scope()))
    (ns.request_dir / "approval.json").write_bytes(native.canon(decision_for(packet, enc.read_bytes())))
    print(f"Unsigned allowlisted-administrator Rancher access request prepared, expires {end.isoformat()}")


def validate(ns, signed):
    raw = common.private_read(ns.request_dir / "approval.json")
    decision = json.loads(raw)
    if signed:
        sig = common.private_read(ns.request_dir / "approval.json.sig")
        common.bound_tools()
        common.verify_detached_signature(raw, sig.decode("ascii"), namespace=NAMESPACE)
    start, end = [native.parse_time(decision["window"][key]) for key in ("beginUtc", "endUtc")]
    require(
        start < end <= start + WINDOW and end > native.timestamp() and (not signed or start <= native.timestamp()),
        "approval-window-invalid",
    )
    inputs = local_inputs(ns)
    cipher = common.private_read(ns.request_dir / "input.json.age")
    require(native.digest(cipher) == decision["ciphertextSha256"], "encrypted-input-changed")
    packet = common.decrypt(cipher, inputs["custody"])
    require(
        raw == native.canon(decision_for(packet, cipher))
        and packet["attemptId"] == ns.request_dir.name
        and packet["inputs"] == inputs
        and packet["scope"] == scope()
        and common.private_read(ns.request_dir / "scope.json") == native.canon(scope()),
        "exact-binding-changed",
    )
    common.identity.check_custody(inputs["custody"])
    dest = ns.request_dir / "evidence"
    require(not os.path.lexists(dest), "attempt-already-claimed")
    return native.digest(raw), end, inputs["custody"], context(inputs["ca"]), dest


def parse_session_cookie(raw_value):
    require(isinstance(raw_value, str), "session-cookie-missing")
    val = raw_value.replace("\x1b[200~", "").replace("\x1b[201~", "").strip()
    if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
        val = val[1:-1].strip()
    for prefix in ("R_SESS=", "R_SESS\t"):
        if val.startswith(prefix):
            val = val[len(prefix):].strip()
            break
    if val.startswith("token-") and ":" not in val and ("%3A" in val or "%3a" in val):
        val = val.replace("%3A", ":").replace("%3a", ":")
    require(bool(SESSION_COOKIE_RE.fullmatch(val)), "invalid-session-cookie-format")
    return val


def verify_live_tls(timeout, tls):
    def expired(signum, frame):
        raise TimeoutError("tls-handshake-deadline")

    prior = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, timeout)
    try:
        with socket.create_connection((ADDRESS, 443), timeout=timeout) as raw_sock:
            with tls.wrap_socket(raw_sock, server_hostname=HOST) as tls_sock:
                peer_der = tls_sock.getpeercert(binary_form=True)
                require(bool(peer_der), "missing-peer-certificate")
                return {
                    "host": HOST,
                    "connectAddress": ADDRESS,
                    "port": 443,
                    "tlsVersion": tls_sock.version(),
                    "peerLeafCertDerSha256": native.digest(peer_der),
                    "verifiedPrivateCaAndHostname": True,
                }
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, prior)


class DirectHTTPSConnection(http.client.HTTPSConnection):
    def connect(self):
        remote = socket.create_connection((ADDRESS, 443), timeout=self.timeout)
        try:
            self.sock = self._context.wrap_socket(remote, server_hostname=HOST)
        except BaseException:
            remote.close()
            raise


def fetch(path, timeout, tls, session_token):
    require(path in ROUTES, "request-outside-scope")

    def expired(signum, frame):
        raise TimeoutError("admin-get-deadline")

    prior = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, timeout)
    try:
        conn = DirectHTTPSConnection(HOST, timeout=timeout, context=tls)
        try:
            conn.request(
                "GET",
                path,
                headers={
                    "Accept": "application/json",
                    "Accept-Encoding": "identity",
                    "Connection": "close",
                    "Cookie": f"R_SESS={session_token}",
                },
            )
            response = conn.getresponse()
            # Never capture Set-Cookie or credential-bearing response headers
            return (
                response.status,
                response.getheader("Content-Type"),
                response.getheader("Location"),
                response.read(MAX_BYTES + 1),
            )
        finally:
            conn.close()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, prior)


def validate_route_payload(path, body):
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("invalid-json-response") from None
    require(isinstance(data, dict), "unexpected-json-root")

    if path == ROUTES[0]:
        require(
            data.get("id") == IMPORTED_CLUSTER_ID
            and data.get("name") == IMPORTED_CLUSTER_NAME
            and data.get("state") == "active"
            and data.get("driver") == "imported",
            "unexpected-imported-cluster-state",
        )
        version = data.get("version") if isinstance(data.get("version"), dict) else {}
        return {
            "surface": "rancher-cluster",
            "clusterId": data["id"],
            "clusterName": data["name"],
            "state": data["state"],
            "driver": data["driver"],
            "kubernetesVersion": version.get("gitVersion"),
        }

    if path == ROUTES[1]:
        rows = data.get("data")
        require(isinstance(rows, list) and len(rows) >= 1, "missing-cluster-nodes")
        matched = None
        for row in rows:
            if not isinstance(row, dict):
                continue
            names = {row.get("nodeName"), row.get("hostname"), row.get("requestedHostname"), row.get("name")}
            if EXPECTED_NODE_NAME in names:
                matched = row
                break
        require(matched is not None and matched.get("state") == "active", "expected-active-node-missing")
        return {
            "surface": "rancher-cluster-nodes",
            "nodeCount": len(rows),
            "expectedNodeFound": True,
            "nodeName": EXPECTED_NODE_NAME,
            "nodeState": matched["state"],
        }

    if path == ROUTES[2]:
        meta = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
        require(
            data.get("kind") == "Namespace"
            and meta.get("name") == "kube-system"
            and meta.get("uid") == WORKLOAD_KUBE_SYSTEM_UID,
            "unexpected-proxy-kube-system-identity",
        )
        return {
            "surface": "rancher-workload-proxy-kube-system",
            "namespace": meta["name"],
            "kubeSystemUid": meta["uid"],
            "proxySuccessIsNotNativeAccessProof": True,
        }

    raise ValueError("request-outside-scope")


def collect_browser_mfa_attestation(end, prompt_fn=input):
    require(native.timestamp() < end, "approval-window-closed")
    questions = (
        (
            "tlsAndPrivateWindow",
            f"1/3 Opened fresh private/incognito browser window at https://{HOST} and browser reported a secure TLS connection? [yes/no]: ",
        ),
        (
            "keycloakMfaCompleted",
            f"2/3 Completed interactive Keycloak MFA login ({KEYCLOAK_MFA_FLOW}) at {KEYCLOAK_ISSUER} (client {KEYCLOAK_CLIENT_ID})? [yes/no]: ",
        ),
        (
            "managedClusterUiObservedNoMutations",
            f"3/3 Authenticated Rancher UI displayed cluster '{IMPORTED_CLUSTER_NAME}' / node '{EXPECTED_NODE_NAME}' Active with zero administrative mutations? [yes/no]: ",
        ),
    )
    answers = {}
    for key, prompt in questions:
        ans = prompt_fn(prompt).strip().lower()
        require(ans == "yes", f"browser-mfa-attestation-refused:{key}")
        answers[key] = True
    confirmed = native.timestamp()
    require(confirmed < end, "approval-window-closed")
    return {
        "confirmedAtUtc": confirmed.isoformat(),
        "rancherOrigin": f"https://{HOST}",
        "keycloakOrigin": KEYCLOAK_ORIGIN,
        "keycloakIssuer": KEYCLOAK_ISSUER,
        "keycloakClientId": KEYCLOAK_CLIENT_ID,
        "keycloakMfaFlow": KEYCLOAK_MFA_FLOW,
        "browserSessionMode": "fresh-private-interactive-mfa-only",
        "observedClusterName": IMPORTED_CLUSTER_NAME,
        "observedNodeName": EXPECTED_NODE_NAME,
        "administrativeMutations": 0,
        "attestations": answers,
    }


def assert_no_secret_leak(serialized_bytes, session_token):
    require(session_token.encode("ascii") not in serialized_bytes, "session-cookie-leaked-in-receipt")


def collect(end, get, keep, session_token):
    outcomes = {}
    for i, path in enumerate(ROUTES, 1):
        now = native.timestamp()
        timeout = min(TIMEOUT, (end - now).total_seconds())
        require(timeout > 0, "approval-window-closed")
        receipt = {
            "ordinal": i,
            "method": "GET",
            "path": path,
            "startedAtUtc": now.isoformat(),
            "sessionCookieSent": True,
            "sessionCookieRecorded": False,
        }
        try:
            status, media, location, body = get(path, timeout)
        except (OSError, http.client.HTTPException):
            keep(i, {**receipt, "transportFailed": True})
            raise ValueError("admin-transport-failed") from None
        receipt.update(
            httpStatus=status,
            contentType=media,
            location=location,
            bytes=len(body),
            responseSha256=native.digest(body),
        )
        if len(body) <= MAX_BYTES:
            receipt["bodyBase64"] = base64.b64encode(body).decode("ascii")
        assert_no_secret_leak(native.canon(receipt), session_token)
        assert_no_secret_leak(body, session_token)
        keep(i, receipt)
        require(len(body) <= MAX_BYTES and native.timestamp() <= end, "admin-read-outside-budget")
        require(status == 200, "admin-endpoint-unexpected-status")
        require(isinstance(media, str) and "application/json" in media.lower(), "admin-endpoint-not-json")
        outcomes[path] = {"httpStatus": status, **validate_route_payload(path, body)}
    return outcomes


def run(ns, *, prompt_fn=input, secret_prompt_fn=getpass.getpass, tls_checker=verify_live_tls):
    digest, end, custody, tls, dest = validate(ns, signed=True)
    require(native.timestamp() < end, "approval-window-closed")
    dest.mkdir(mode=0o700)
    base = {"attemptId": ns.request_dir.name, "decisionSha256": digest, "scopeSha256": scope_digest()}

    def store(name, row, secret=None):
        payload = native.canon({**base, **row})
        if secret is not None:
            assert_no_secret_leak(payload, secret)
        native.store(dest / name, payload, custody)

    store("intent.json.age", {"claimedAtUtc": native.timestamp().isoformat()})
    try:
        tls_budget = min(TIMEOUT, (end - native.timestamp()).total_seconds())
        require(tls_budget > 0, "approval-window-closed")
        tls_result = tls_checker(tls_budget, tls)
        store("tls-handshake.json.age", {"stage": "live-tls-handshake", **tls_result})

        browser_mfa = collect_browser_mfa_attestation(end, prompt_fn=prompt_fn)
        store("browser-mfa.json.age", {"stage": "interactive-browser-mfa", **browser_mfa})

        raw_cookie = secret_prompt_fn(
            "Paste the fresh R_SESS cookie value from Chrome DevTools (hidden, never stored): "
        )
        session_token = parse_session_cookie(raw_cookie)
        raw_cookie = ""

        outcomes = collect(
            end,
            lambda path, timeout: fetch(path, timeout, tls, session_token),
            lambda i, rec: store(f"get-{i:02}.json.age", rec, secret=session_token),
            session_token,
        )
        store(
            "result.json.age",
            {
                "status": "captured",
                "tlsHandshake": tls_result,
                "browserMfa": browser_mfa,
                "outcomes": outcomes,
                "proxySuccessIsNotNativeAccessProof": True,
                "acceptanceGranted": False,
            },
            secret=session_token,
        )
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        store("stopped.json.age", {"status": "stopped", "retryAuthorized": False})
        raise
    print("Captured allowlisted-administrator MFA attestation and 3 credentialed GETs with encrypted readback.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "check", "execute"))
    for arg in ("request-dir", "custody", "age", "ca"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    ns = parser.parse_args(argv)
    os.umask(0o077)
    try:
        require(bool(re.fullmatch(r"s428-rancher-admin-[a-z0-9-]+", ns.request_dir.name)), "wrong-attempt-id")
        native.check_private(ns.request_dir.parent, directory=True)
        require(not ns.request_dir.parent.is_relative_to(HERE.parents[1]), "request-must-stay-outside-checkout")
        if ns.mode == "prepare":
            prepare(ns)
        else:
            native.check_private(ns.request_dir, directory=True)
            if ns.mode == "check":
                validate(ns, signed=False)
                print("Offline allowlisted-administrator packet and custody verified. No live requests made.")
            else:
                run(ns)
        return 0
    except (
        artifacts.BindingError,
        common.AuthorityLineageError,
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        StopIteration,
        subprocess.SubprocessError,
    ) as exc:
        tag = str(exc) if isinstance(exc, ValueError) and re.fullmatch(r"[a-z0-9:_-]+", str(exc)) else None
        suffix = f" ({tag})" if tag else ""
        print(
            f"Allowlisted-administrator Rancher access held: approval, trust, input, window, session, response, or custody check failed{suffix}",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
