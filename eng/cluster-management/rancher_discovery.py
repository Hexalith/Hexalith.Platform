"""Verify a signed 4.28 packet and capture its bounded native GETs.

Offline verification is the default. Neither capture nor a successful local
verification accepts Rancher deployment, registration or placement.
"""

import argparse
import base64
import datetime as dt
import hashlib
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
import tempfile
from urllib.parse import quote, urlsplit

from evidence import recipient_stanzas, ssh_recipient_tag


NAMESPACE = "hexalith-rancher-discovery"
ADMINISTRATOR = "jpiquot@itaneo.com"
KEY_FINGERPRINT = "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk"
IDENTITY_PATH = "/api/v1/namespaces/kube-system"
CLUSTER_UID = "b5860674-1d1e-4a3b-b413-e1bb3b9a4557"
META = "application/json;as=PartialObjectMetadata;g=meta.k8s.io;v=v1"
AUTHORIZATION = "I approve exactly the attached read-only native discovery within the stated UTC window. No SSH, mutation, allocation, installation or registration is authorized."
CLOSEOUT_OPERATION = "native-closeout-get-only"
CLOSEOUT_AUTHORIZATION = "I approve one attempt of exactly the attached read-only workload API closeout GETs within the stated UTC window. No SSH, mutation, credential change, Rancher proxy or follow-on attempt is authorized."
ORIGIN_FIELDS = {"certificate-authority-data", "server", "tls-server-name"}
CLIENT_FIELDS = {"client-certificate-data", "client-key-data"}
HERE = Path(__file__).resolve().parent
CLOSEOUT_SCOPE = HERE / "rancher-closeout-workload-scope.json"
sys.path.insert(0, str(HERE.parent / "kubernetes-upgrade"))
from verify_prerequisites import read_pinned_allowed_signers, verify_ssh_signature_bytes


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def timestamp():
    return dt.datetime.now(dt.timezone.utc)


def parse_time(s):
    t = dt.datetime.fromisoformat(s)
    require(t.utcoffset() == dt.timedelta(0), "window-not-utc")
    return t


def canon(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode()


def verify_bound(row):
    path = Path(row["path"])
    data = path.read_bytes()
    require(digest(data) == row["sha256"], "bound-file-digest-mismatch")
    return data


def check_private(path, directory=False):
    require(path.is_absolute() and path.resolve() == path, "custody-path-is-not-exact")
    info = path.stat()
    require(path.is_dir() if directory else path.is_file(), "custody-path-type")
    require(info.st_uid == os.getuid() and info.st_mode & 0o077 == 0, "custody-not-owner-only")


def liquid(data):
    return base64.b64decode(data, validate=True)


def validate_scope(packet):
    requests = packet["native"]["requests"]
    operation = packet["operation"]
    require(operation in ("native-discovery-get-only", CLOSEOUT_OPERATION), "wrong-operation")
    require(re.fullmatch(r"s428-native-[a-z0-9-]+", packet["attemptId"]), "invalid-attempt-id")
    require(packet["native"]["firstNamespaceUid"] == CLUSTER_UID, "wrong-bound-cluster-uid")
    require(packet["vantage"] == {"hostname": socket.gethostname(), "uid": os.getuid()}, "wrong-operator-vantage")
    require(2 < len(requests) <= 64, "invalid-request-count")
    require(requests[0] == {"path": IDENTITY_PATH, "credential": True, "status": [200], "accept": "application/json", "query": {}}, "first-request-is-not-identity")
    require(requests[1] == {"path": IDENTITY_PATH, "credential": False, "status": [401, 403], "accept": "application/json", "query": {}}, "missing-exact-anonymous-denial")
    seen = {IDENTITY_PATH}
    for row in requests[2:]:
        path = row["path"]
        require(re.fullmatch(r"/(?:version|(?:api|apis)(?:/[a-zA-Z0-9._-]+)+)", path), "path-not-literal")
        require(not any(seg in {".", "..", "proxy", "exec", "log", "attach", "portforward"} for seg in path.split("/")), "path-scope-escape")
        require(path not in seen and row["credential"] is True, "request-scope-duplicate-or-anonymous")
        seen.add(path)
        if "secrets" in path.split("/"):
            require(path == "/api/v1/namespaces/kubesphere-system/secrets/kubeconfig-jpiquot" and row["accept"] == META and not row["query"], "secret-scope-escape")
        else:
            require(row["accept"] == "application/json", "unexpected-content-negotiation")
        require(row["status"] in ([200], [404]), "unexpected-status-allowlist")
        require(row["query"] in ({}, {"limit": 100}), "unexpected-query-allowlist")
    budget = packet["budget"]
    for key, maximum in {"secondsPerRequest": 15, "maxPages": 12, "requests": 200,
                         "responseBytes": 8 * 1024**2, "totalBytes": 96 * 1024**2}.items():
        require(type(budget[key]) is int and 0 < budget[key] <= maximum, "invalid-budget")
    closeout = operation == CLOSEOUT_OPERATION
    if closeout:
        require(re.fullmatch(r"s428-native-closeout-[a-z0-9-]+", packet["attemptId"]), "wrong-closeout-attempt-id")
        pinned = {row["path"]: row for row in packet["boundTools"]}
        require({str(Path(__file__).resolve()), str(CLOSEOUT_SCOPE)} <= pinned.keys(), "closeout-procedure-or-scope-not-bound")
        scope = json.loads(verify_bound(pinned[str(CLOSEOUT_SCOPE)]))
        require(scope["operation"] == CLOSEOUT_OPERATION and scope["method"] == "GET"
                and requests == scope["native"]["requests"] and budget == scope["budget"], "closeout-scope-changed")
    maximum_window = dt.timedelta(days=2) if closeout else dt.timedelta(hours=2)
    require(parse_time(packet["window"]["endUtc"]) - parse_time(packet["window"]["beginUtc"]) <= maximum_window, "window-too-long")
    require(parse_time(packet["window"]["endUtc"]) > parse_time(packet["window"]["beginUtc"]), "window-empty")


def approve(packet, encrypted, decision, signature, trust):
    pinned, failure = read_pinned_allowed_signers(trust, ADMINISTRATOR, NAMESPACE, KEY_FINGERPRINT)
    require(pinned is not None, failure)
    require(decision == canon(approval_for(packet, encrypted)), "decision-does-not-bind-packet")
    ok, reason = verify_ssh_signature_bytes(pinned, ADMINISTRATOR, NAMESPACE, decision, signature)
    require(ok, reason)
    start, end = (parse_time(packet["window"][field]) for field in ("beginUtc", "endUtc"))
    require(start <= timestamp() < end, "approval-window-not-open")


def approval_for(packet, encrypted):
    return {"attemptId": packet["attemptId"], "operator": packet["operator"], "window": packet["window"],
            "ciphertextSha256": digest(encrypted), "procedureSha256": packet["procedure"]["sha256"],
            "authorization": CLOSEOUT_AUTHORIZATION if packet["operation"] == CLOSEOUT_OPERATION else AUTHORIZATION}


def ssl_contexts(packet):
    # Import locally so inventory checks and unit stubs do not need a YAML parser.
    import yaml

    n = packet["native"]
    path = Path(n["credentialRef"])
    check_private(path)
    cfg = yaml.safe_load(verify_bound({"path": path, "sha256": n["configurationSha256"]}))
    ctx = next(row["context"] for row in cfg["contexts"] if row["name"] == n["context"])
    cluster = next(row["cluster"] for row in cfg["clusters"] if row["name"] == ctx["cluster"])
    user = next(row["user"] for row in cfg["users"] if row["name"] == ctx["user"])
    require(set(cluster) <= ORIGIN_FIELDS and set(user) == CLIENT_FIELDS, "unbound-tls-or-auth-fields")
    url = urlsplit(cluster["server"])
    require(url.scheme == "https" and url.hostname and not (url.username or url.password or url.query or url.fragment) and url.path in ("", "/"), "not-a-direct-https-origin")
    require(cluster["server"] == n["origin"] and cluster.get("tls-server-name", url.hostname) == n["tlsServerName"] == url.hostname, "origin-or-server-name-changed")
    ca, cert, key = [liquid(value) for value in (cluster["certificate-authority-data"], user["client-certificate-data"], user["client-key-data"])]
    require(digest(ca) == n["caSha256"] and digest(cert) == n["clientCertificateSha256"], "ca-or-client-identity-changed")
    def context():
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        tls.minimum_version = ssl.TLSVersion.TLSv1_2
        tls.load_verify_locations(cadata=ca.decode("ascii"))
        return tls
    anonymous, authenticated = context(), context()
    fd_cert = os.memfd_create("s428-cert")
    try:
        fd_key = os.memfd_create("s428-key")
        try:
            require(os.write(fd_cert, cert) == len(cert) and os.write(fd_key, key) == len(key), "memory-credential-copy-incomplete")
            authenticated.load_cert_chain(f"/proc/self/fd/{fd_cert}", f"/proc/self/fd/{fd_key}")
        finally:
            os.close(fd_key)
    finally:
        os.close(fd_cert)
    return url, {False: anonymous, True: authenticated}


def wire_get(origin, contexts, row, target, timeout, limit):
    # http.client makes one direct connection and never follows redirects.
    def expired(signum, frame):
        raise TimeoutError("native-request-deadline")
    handler = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, timeout)
    try:
        conn = http.client.HTTPSConnection(origin.hostname, origin.port or 443,
                                           timeout=timeout, context=contexts[row["credential"]])
        try:
            conn.request("GET", target, headers={"Accept": row["accept"], "Accept-Encoding": "identity", "Connection": "close"})
            response = conn.getresponse()
            return response.status, response.read(limit + 1)
        finally:
            conn.close()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, handler)


def valid_page(doc, row):
    require(isinstance(doc, dict), "bad-native-response")
    if row["path"] == IDENTITY_PATH and row["credential"]:
        require(doc.get("apiVersion") == "v1" and doc.get("kind") == "Namespace"
                and doc["metadata"]["name"] == "kube-system" and doc["metadata"]["uid"] == CLUSTER_UID, "native-cluster-identity-mismatch")
    if row["path"] == "/version":
        require(doc.get("gitVersion") == "v1.36.7", "native-version-changed")
    if row["accept"] == META:
        require(doc.get("kind") == "PartialObjectMetadata" and doc.get("apiVersion") == "meta.k8s.io/v1"
                and set(doc) <= {"apiVersion", "kind", "metadata"}, "metadata-representation-required")
    if row["status"] == [404]:
        require(doc.get("kind") == "Status" and doc.get("reason") == "NotFound" and doc["details"]["name"] == row["path"].split("/")[-1], "required-object-level-not-found")
    if "expectedUid" in row:
        require(doc["metadata"]["uid"] == row["expectedUid"], "native-object-identity-mismatch")


def secret_metadata_ok(raw):
    try:
        doc = json.loads(raw)
        return (doc.get("kind") == "PartialObjectMetadata" and doc.get("apiVersion") == "meta.k8s.io/v1"
                and set(doc) <= {"apiVersion", "kind", "metadata"})
    except (ValueError, AttributeError, UnicodeError):
        return False


def collect(packet, fetch, capture, remaining):
    budget = packet["budget"]
    total = requests = 0
    for row in packet["native"]["requests"]:
        seen_ids, seen_tokens = set(), set()
        token = version = ""
        listing = bool(row["query"])
        for page in range(budget["maxPages"] if listing else 1):
            requests += 1
            require(requests <= budget["requests"] and total < budget["totalBytes"], "request-or-byte-budget-exhausted")
            timeout = min(remaining(), budget["secondsPerRequest"])
            require(timeout > 0, "approval-window-closed")
            limit = min(budget["responseBytes"], budget["totalBytes"] - total)
            target = row["path"]
            if listing:
                target += "?limit=" + str(row["query"]["limit"])
                if token:
                    target += "&continue=" + quote(token, safe="")
            try:
                status, raw = fetch(row, target, timeout, limit)
            except (OSError, http.client.HTTPException):
                capture(requests, {"method":"GET", "request":target, "transportFailed":True})
                raise ValueError("native-transport-failed") from None
            total += len(raw)
            if row["accept"] == META and (len(raw) > limit or status != 200 or not secret_metadata_ok(raw)):
                capture(requests, {"method":"GET", "request":target, "status":status, "bytes":len(raw), "metadataOnlyRefused":True})
                raise ValueError("metadata-representation-required")
            retained = raw
            if row["accept"] == META:
                body = json.loads(raw)
                keep = {"name", "namespace", "uid", "resourceVersion", "ownerReferences", "finalizers"}
                body["metadata"] = {k:v for k,v in body["metadata"].items() if k in keep}
                retained = canon(body)
            capture(requests, {"method":"GET", "request":target, "status":status, "bytes":len(raw),
                               "bodyBase64":base64.b64encode(retained).decode()})
            require(len(raw) <= limit and status in row["status"], "native-response-status-or-budget")
            doc = json.loads(raw)
            valid_page(doc, row)
            if not listing:
                break
            metadata = doc["metadata"]
            require(isinstance(doc["items"], list) and isinstance(metadata["resourceVersion"], str)
                    and metadata["resourceVersion"] and (not version or metadata["resourceVersion"] == version), "native-list-snapshot-changed")
            version = metadata["resourceVersion"]
            for entry in doc["items"]:
                uid = entry["metadata"]["uid"]
                require(isinstance(uid, str) and uid and uid not in seen_ids, "native-list-identity-duplicate-or-missing")
                seen_ids.add(uid)
            token = metadata.get("continue", "")
            require(isinstance(token, str) and token not in seen_tokens and len(token) <= 4096, "invalid-or-repeated-continuation")
            if not token:
                break
            seen_tokens.add(token)
        else:
            raise ValueError("native-page-budget-exhausted")
    return requests


def store(path, raw, custody):
    age = custody["age"]["path"]
    require(custody["ownerRecipient"] != custody["readbackRecipient"], "recipients-not-independent")
    cipher = subprocess.run([age, "-e", "-r", custody["ownerRecipient"], "-r", custody["readbackRecipient"]],
                            input=raw, capture_output=True, timeout=30, check=True).stdout
    require(cipher.startswith(b"age-encryption.org/v1\n"), "invalid-encryption-output")
    expected = {ssh_recipient_tag(custody[name]) for name in ("ownerRecipient", "readbackRecipient")}
    actual = {row["tag"] for row in recipient_stanzas(cipher) if row["type"] == "ssh-ed25519"}
    require(len(expected) == 2 and actual == expected, "custody-recipients-not-bound")
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as file:
        file.write(cipher)
        file.flush()
        os.fsync(file.fileno())
    back = subprocess.run([age, "-d", "-i", custody["readbackIdentity"], path], capture_output=True,
                          timeout=30, check=True).stdout
    require(digest(raw) == digest(back), "stored-ciphertext-readback-mismatch")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--custody", type=Path, required=True)
    parser.add_argument("--age", required=True, type=Path)
    parser.add_argument("--decision", type=Path, required=True)
    parser.add_argument("--signature", type=Path)
    parser.add_argument("--trust", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    ns = parser.parse_args(argv)
    try:
        check_private(ns.packet)
        check_private(ns.custody)
        local = json.loads(ns.custody.read_bytes())
        check_private(Path(local["readbackIdentity"]))
        cipher = ns.packet.read_bytes()
        packet = json.loads(subprocess.run([ns.age, "-d", "-i", local["readbackIdentity"]], input=cipher,
                                           capture_output=True, timeout=30, check=True).stdout)
        validate_scope(packet)
        custody = packet["custody"]
        require(str(ns.age) == custody["age"]["path"] and str(ns.trust) == packet["signingTrust"]["path"]
                and local["readbackIdentity"] == custody["readbackIdentity"]
                and local["recipient"].strip() == custody["ownerRecipient"]
                and local["readbackRecipient"].strip() == custody["readbackRecipient"], "custody-input-mismatch")
        for row in [packet["procedure"], custody["age"], packet["signingTrust"], *packet["boundTools"], *packet["baselines"]]:
            verify_bound(row)
        decision = ns.decision.read_bytes()
        require(decision == canon(approval_for(packet, cipher)), "decision-does-not-bind-packet")
        if ns.execute or ns.signature:
            require(ns.signature is not None, "administrator-signature-required")
            approve(packet, cipher, decision, ns.signature.read_bytes(), ns.trust)
        origin, contexts = ssl_contexts(packet)
        dest = Path(custody["newDestination"])
        check_private(dest.parent, directory=True)
        repo_root = HERE.parents[1]
        require(
            not dest.parent.is_relative_to(repo_root) and not dest.resolve().is_relative_to(repo_root),
            "destination-must-stay-outside-checkout",
        )
        require(not dest.exists() and not dest.is_symlink(), "attempt-destination-already-used")
        with tempfile.TemporaryDirectory(prefix="s428-custody-") as directory:
            store(Path(directory) / "synthetic.age", b"4.28 synthetic evidence check", custody)
        if not ns.execute:
            print("offline-verified; no live requests; no operational acceptance")
            return 0
        dest.mkdir(mode=0o700)
        def capture(n, data):
            data.update({"timeUtc":timestamp().isoformat(), "attemptId":packet["attemptId"]})
            store(dest / f"native-{n:03}.json.age", canon(data), custody)
        end = parse_time(packet["window"]["endUtc"])
        requests = collect(packet,
                           lambda *args: wire_get(origin, contexts, *args),
                           capture, lambda: (end-timestamp()).total_seconds())
        print(f"captured {requests} native GETs; manual baseline comparison and acceptance pending")
        return 0
    except (OSError, ValueError, KeyError, TypeError, StopIteration, subprocess.SubprocessError):
        print("held: input, approval, transport, baseline, or custody check failed", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
