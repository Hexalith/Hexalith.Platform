#!/usr/bin/env python3
"""Prepare Story 4.14 target evidence and separately authorized operational decisions."""

import argparse
import base64
from datetime import datetime, timedelta, timezone
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import ssl
import stat
import subprocess
import sys
import tempfile
import time
from uuid import UUID, uuid4

import candidate

ROOT = candidate.PROJECT
CHECKPOINT = "eng/staging-foundation/inputs.post-428.candidate.json"
TOOL = "eng/staging-foundation/staging_stage1_prep.py"
DESIGN = candidate.OFF_HOST_DESIGN[0]
SERVER = "https://192.168.1.30:6443"
SERVER_IP = "192.168.1.30"
CLUSTER_UID = "b5860674-1d1e-4a3b-b413-e1bb3b9a4557"
CA_SHA = "6d694314b130ce94db7648c3c677f94ca5c9be7137c0cc8f7e8dbc69c50f9379"
ADMIN = "hexalith-admin-jpiquot-20261206"
ADMIN_CONFIG = Path.home() / ".config/hexalith/node1-native-admin-20261206.kubeconfig"
KUBECTL = Path("/mnt/wsl/docker-desktop/cli-tools/usr/local/bin/kubectl")
KUBECTL_PIN = {"path": str(KUBECTL), "sha256": "1fffc7210fc3a95ca66a3cfb01b57eb198bafc025e043151c73d44adb778e047", "version": "v1.36.1"}
SIGNER = "jpiquot@itaneo.com"
PUBLIC_KEY = "AAAAC3NzaC1lZDI1NTE5AAAAIL0Kt34ByT8WvAx325SbxYRNLKBZ3ggbgWomqD1nCHq4"
FINGERPRINT = "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk"
STAGE1 = "s414-stage1-access-bootstrap-20261213"
OP_CERTS = "s414-op-certs-20261213"
NAMESPACES = {STAGE1: "hexalith-s414-stage1-access-bootstrap", OP_CERTS: "hexalith-s414-staging-op-csr-issuance"}
RECOVERY_NAMESPACE = "hexalith-s414-stage1-recovery-point"
ROLES = ("shared", "env", "observer")
PRINCIPALS = {role: f"hexalith-staging-{role}-20261212" for role in (*ROLES, "app")}
CSR_NAMES = {role: f"s414-op-{role}-20261213" for role in ROLES}
CSR_RESOURCE = "/apis/certificates.k8s.io/v1/certificatesigningrequests"
SIGNER_NAME = "kubernetes.io/kube-apiserver-client"
EXPIRATION_SECONDS = 14400
CERTIFICATE_LIFETIME = 14700
FRESHNESS = timedelta(minutes=15)
RECOVERY_FRESHNESS = timedelta(days=1)
GROUPS = ["system:authenticated"]
RBAC_API = "/apis/rbac.authorization.k8s.io/v1"
ADMISSION_API = "/apis/admissionregistration.k8s.io/v1"
PUBLIC_READS = ["/healthz", "/livez", "/readyz", "/version", "/version/"]
BUILTIN_RULES = {
    "system:basic-user": [
        {"apiGroups": ["authorization.k8s.io"], "resources": ["selfsubjectaccessreviews", "selfsubjectrulesreviews"], "verbs": ["create"]},
        {"apiGroups": ["authentication.k8s.io"], "resources": ["selfsubjectreviews"], "verbs": ["create"]},
    ],
    "system:discovery": [{"nonResourceURLs": sorted(PUBLIC_READS + ["/api", "/api/*", "/apis", "/apis/*", "/openapi", "/openapi/*"]), "verbs": ["get"]}],
    "system:public-info-viewer": [{"nonResourceURLs": PUBLIC_READS, "verbs": ["get"]}],
}
GRANTS = {"staging-shared-deploy": PRINCIPALS["shared"], "staging-verification-observer": PRINCIPALS["observer"]}
STAGE1_KEYS = {(kind, name) for name in GRANTS for kind in ("ClusterRole", "ClusterRoleBinding")}
COLLISIONS = {
    **{f"{kind}/{name}": f"{RBAC_API}/{kind.lower()}s/{name}" for kind, name in sorted(STAGE1_KEYS)},
    **{f"Namespace/{name}": f"/api/v1/namespaces/{name}" for name in (candidate.APP, candidate.DATA)},
    "StorageClass/hexalith-staging": "/apis/storage.k8s.io/v1/storageclasses/hexalith-staging",
    "PriorityClass/hexalith-staging": "/apis/scheduling.k8s.io/v1/priorityclasses/hexalith-staging",
    **{f"{kind}/{name}": f"{ADMISSION_API}/{kind.lower()}s/{name}"
       for kind in ("ValidatingAdmissionPolicy", "ValidatingAdmissionPolicyBinding") for name in candidate.policy_names()},
}
GATEWAY_CRDS = tuple(f"{name}.gateway.networking.k8s.io" for name in (
    "gatewayclasses", "gateways", "httproutes", "grpcroutes", "referencegrants", "tcproutes", "tlsroutes", "udproutes",
    "backendtlspolicies", "backendtrafficpolicies", "gatewaylistenersets", "listenersets", "xbackendtrafficpolicies", "xlistenersets",
))
CONTROLLERS = {"localpv-provisioner": "84fde424-f9f0-4903-bc7f-fcb9bb22a506",
               "persistent-volume-binder": "6f745133-bbd4-485a-9e52-6ad397194987"}
FLAGS = {"approvalGranted": False, "liveAcceptance": False, "applicationDeploymentAuthority": "withheld"}


class Refusal(Exception):
    """A check failed. The message contains a fixed label and no raw response data."""


def require(condition, label):
    if not condition:
        raise Refusal(label)


def utcnow():
    return datetime.now(timezone.utc)


def utc(value):
    return value.isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_utc(value):
    require(isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", value), "UTC timestamp required")
    return candidate.timestamp(value)


def sha(raw):
    return candidate.digest(raw)


def b64(raw):
    return base64.b64encode(raw).decode("ascii")


def unb64(value):
    require(isinstance(value, str), "base64 data required")
    return base64.b64decode(value, validate=True)


def object_json(raw):
    value = candidate.decode_json(raw)
    require(isinstance(value, dict), "JSON object required")
    return value


def safe_path(path):
    path = Path(path).absolute()
    require(".." not in path.parts and not any(part.is_symlink() for part in (path, *path.parents)), "symlink or traversal path refused")
    return path


def regular(path):
    path = safe_path(path)
    require(path.is_file(), "regular file required")
    return path


def private(path, mode=0o600):
    path = safe_path(path)
    info = path.stat()
    expected_type = stat.S_ISDIR if mode == 0o700 else stat.S_ISREG
    require(expected_type(info.st_mode) and info.st_uid == os.geteuid() and stat.S_IMODE(info.st_mode) == mode,
            "credential path has invalid owner, type or mode")
    return path


def repo_path(path, root=ROOT):
    path = safe_path(path)
    require(path.is_relative_to(root) and path != root, "repository artifact path required")
    return path


def repo_ref(path, root=ROOT):
    path = regular(repo_path(path, root))
    return {"path": path.relative_to(root).as_posix(), "sha256": sha(path.read_bytes())}


def verified_ref(ref, root=ROOT):
    require(isinstance(ref, dict) and set(ref) == {"path", "sha256"}, "invalid artifact reference")
    path = candidate.safe_file(ref["path"], root)
    raw = path.read_bytes()
    require(sha(raw) == ref["sha256"], "artifact digest mismatch")
    return path, raw


def write(path, raw, mode=0o644):
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, mode), "wb") as stream:
        stream.write(raw)


def write_json(path, value, mode=0o644):
    write(path, candidate.encoded(value), mode)


def process(argv, data=None, *, fds=(), timeout=20):
    # Exclude proxy, Kubernetes overrides, Git overrides and OpenSSL configuration from the ambient environment.
    return subprocess.run(argv, input=data, stdin=subprocess.DEVNULL if data is None else None,
                          capture_output=True, timeout=timeout, pass_fds=fds,
                          env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": str(Path.home())})


def command(argv, data=None, *, label, fds=()):
    result = process(argv, data, fds=fds)
    require(result.returncode == 0, label)
    return result.stdout


def revision(root=ROOT):
    value = command(["/usr/bin/git", "-C", str(root), "rev-parse", "--verify", "HEAD"], label="Git revision unavailable").decode().strip()
    require(re.fullmatch(r"[0-9a-f]{40}", value), "Git revision unavailable")
    return value


def openssl(args, data=None):
    return command(["/usr/bin/openssl", *args], data, label="OpenSSL verification failed")


def cert_sha(pem):
    return sha(openssl(["x509", "-outform", "DER"], pem))


def cert_dates(pem):
    dates = openssl(["x509", "-noout", "-dates"], pem).decode("ascii").splitlines()
    return tuple(datetime.strptime(line.split("=", 1)[1], "%b %d %H:%M:%S %Y GMT").replace(tzinfo=timezone.utc) for line in dates)


def require_active_cert(cert, *, now=None):
    start, end = cert_dates(cert)
    require(start <= (now or utcnow()) < end, "client certificate is not active")
    return start, end


def cert_subject(pem, kind="x509"):
    return openssl([kind, "-noout", "-subject", "-nameopt", "RFC2253"], pem).decode("ascii").strip()


def public_spki(pem):
    return openssl(["pkey", "-pubin", "-outform", "DER"], pem)


def target_tls(ca):
    require(sha(ca) == CA_SHA, "native target CA digest mismatch")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_verify_locations(cadata=ca.decode("ascii"))
    with socket.create_connection((SERVER_IP, 6443), timeout=10) as conn:
        with context.wrap_socket(conn, server_hostname=SERVER_IP) as tls:
            addresses = [str(ipaddress.ip_address(value)) for kind, value in tls.getpeercert().get("subjectAltName", ()) if kind == "IP Address"]
            require(SERVER_IP in addresses, "Kubernetes serving certificate IP SAN mismatch")
            return {"ipSans": addresses, "tlsVersion": tls.version(), "serverCertificateDerSha256": sha(tls.getpeercert(binary_form=True))}


class NativeClient:
    """Use a pinned native client with a validated embedded configuration snapshot."""

    def __init__(self, path, principal=ADMIN, kubectl=KUBECTL):
        self.kubectl = regular(kubectl)
        require(str(self.kubectl) == KUBECTL_PIN["path"] and sha(self.kubectl.read_bytes()) == KUBECTL_PIN["sha256"], "kubectl path or digest mismatch")
        self.config = private(path).read_bytes()
        version = self.run(["version", "--client", "-o", "json"])
        require(object_json(version)["clientVersion"]["gitVersion"] == KUBECTL_PIN["version"], "kubectl version mismatch")
        config = object_json(self.run(["config", "view", "--raw", "--minify", "-o", "json"]))
        (cluster,), (context,), (user,) = config["clusters"], config["contexts"], config["users"]
        settings, credential = cluster["cluster"], user["user"]
        self.context = config["current-context"]
        require(isinstance(self.context, str) and re.fullmatch(r"[a-zA-Z0-9_.@-]+", self.context)
                and context["name"] == self.context and context["context"] == {"cluster": cluster["name"], "user": user["name"]},
                "native kubeconfig context mismatch")
        require(set(settings) == {"server", "certificate-authority-data"} and settings["server"] == SERVER,
                "native kubeconfig server or TLS options mismatch")
        require(set(credential) == {"client-certificate-data", "client-key-data"}, "native kubeconfig credential options mismatch")
        self.ca = unb64(settings["certificate-authority-data"])
        require(sha(self.ca) == CA_SHA, "native target CA digest mismatch")
        self.cert = unb64(credential["client-certificate-data"])
        require_active_cert(self.cert)
        require(cert_subject(self.cert) == f"subject=CN={principal}", "native client certificate subject mismatch")
        self.cert_sha = cert_sha(self.cert)
        self.principal = principal

    def invoke(self, args, data=None, *, end=None):
        # Only the child can access the already validated configuration snapshot. No named credential copy or kubectl cache remains.
        with tempfile.TemporaryFile() as config, tempfile.TemporaryDirectory() as cache:
            config.write(self.config)
            config.seek(0)
            remaining = authorization_seconds(end) if end is not None else 20
            request_timeout = min(8000, int(remaining * 1000))
            require(request_timeout >= 1, "authorization window expired during execution")
            return process([str(self.kubectl), f"--kubeconfig=/proc/self/fd/{config.fileno()}",
                            f"--cache-dir={cache}", f"--request-timeout={request_timeout}ms", *args],
                           data, fds=(config.fileno(),), timeout=min(20, remaining))

    def run(self, args, data=None, *, label="kubectl operation failed", end=None):
        result = self.invoke(args, data, end=end)
        require(result.returncode == 0, label)
        return result.stdout

    def get(self, path, *, optional=False):
        result = self.invoke(["get", "--raw", path])
        if optional and result.returncode != 0 and result.stderr.startswith(b"Error from server (NotFound): "):
            return None
        require(result.returncode == 0, f"Kubernetes read failed for {path}")
        return object_json(result.stdout)

    def whoami(self):
        review = object_json(self.run(["auth", "whoami", "-o", "json"], label="native SelfSubjectReview failed"))
        user = review["status"]["userInfo"]
        require(user.get("username") == self.principal and user.get("groups") == GROUPS
                and user.get("extra", {}).get("authentication.kubernetes.io/credential-id") == ["X509SHA256=" + self.cert_sha],
                "native SelfSubjectReview identity mismatch")
        return {"username": self.principal, "groups": GROUPS, "credentialPublicIdentitySha256": self.cert_sha}


def identity(client):
    observed = client.get("/api/v1/namespaces/kube-system")
    require(observed["metadata"].get("name") == "kube-system" and observed["metadata"].get("uid") == CLUSTER_UID,
            "kube-system UID mismatch")
    return {"kubeSystemUid": CLUSTER_UID, "selfSubjectReview": client.whoami(), "tls": target_tls(client.ca)}


def metadata(document, name):
    meta = document["metadata"]
    require(meta.get("name") == name and str(UUID(meta["uid"])) == meta["uid"], "Kubernetes object identity mismatch")
    require(isinstance(meta.get("resourceVersion"), str) and meta["resourceVersion"].isdigit(), "Kubernetes object resourceVersion missing")
    return {key: meta[key] for key in ("name", "uid", "resourceVersion")}


def listed(client, endpoint):
    response = client.get(endpoint)
    require(not response.get("metadata", {}).get("continue") and isinstance(response.get("items"), list), "complete Kubernetes list required")
    return response["items"]


def binding_inventory(client):
    inventory = {"direct": [], "authenticatedGroup": []}
    for resource, fields in (("clusterrolebindings", ("name",)), ("rolebindings", ("namespace", "name"))):
        for binding in listed(client, f"{RBAC_API}/{resource}"):
            direct = sorted({subject["name"] for subject in binding.get("subjects", [])
                             if subject.get("kind") == "User" and subject.get("name") in PRINCIPALS.values()})
            group = any(subject.get("kind") == "Group" and subject.get("name") in GROUPS for subject in binding.get("subjects", []))
            if not (direct or group):
                continue
            entry = {key: binding["metadata"][key] for key in fields}
            entry["roleRef"] = {key: binding["roleRef"][key] for key in ("apiGroup", "kind", "name")}
            if direct:
                inventory["direct"].append({**entry, "principals": direct})
            if group:
                inventory["authenticatedGroup"].append(entry)
    return {key: sorted(items, key=candidate.encoded) for key, items in inventory.items()}


def inherited_baseline(client, inventory, qualification):
    expected = qualification["expectedInheritedRbacBaselineVerified"]
    bindings = inventory["authenticatedGroup"]
    require(len(bindings) == len(expected["systemAuthenticatedClusterRoleBindings"])
            and {binding["name"] for binding in bindings} == set(expected["systemAuthenticatedClusterRoleBindings"])
            and all("namespace" not in binding and binding["roleRef"] == {
                "apiGroup": "rbac.authorization.k8s.io", "kind": "ClusterRole", "name": binding["name"]}
                for binding in bindings), "inherited system:authenticated RBAC bindings drifted")
    pins = {}
    for label, name, endpoint in (
        ("passthroughBinding", "calico-tiered-policy-passthrough", f"{RBAC_API}/clusterrolebindings"),
        ("passthroughRole", "calico-tiered-policy-passthrough", f"{RBAC_API}/clusterroles"),
        ("aggregateAPIService", "v3.projectcalico.org", "/apis/apiregistration.k8s.io/v1/apiservices"),
    ):
        item = metadata(client.get(f"{endpoint}/{name}"), name)
        pins[label] = {key: item[key] for key in ("uid", "resourceVersion")}
    require(pins == expected["calicoPins"], "inherited Calico authorization pins drifted")
    return pins, builtin_rule_inventory(client)


def builtin_rule_inventory(client):
    hashes = {}
    for name, rules in BUILTIN_RULES.items():
        role = client.get(f"{RBAC_API}/clusterroles/{name}")
        require(role["metadata"].get("name") == name and role.get("rules") == rules and not role.get("aggregationRule"),
                "inherited built-in ClusterRole rules drifted")
        hashes[name] = sha(candidate.encoded(rules))
    return hashes


def csr_inventory(client):
    inventory = []
    for obj in listed(client, CSR_RESOURCE):
        name = obj["metadata"]["name"]
        subject = cert_subject(unb64(obj["spec"]["request"]), "req")
        matches = [principal for principal in PRINCIPALS.values() if re.search(rf"(?:subject=|,)CN={re.escape(principal)}(?:,|$)", subject)]
        if not matches and name not in CSR_NAMES.values():
            continue
        require(len(matches) == 1 and subject == f"subject=CN={matches[0]}", "staging CSR subject mismatch")
        status = obj.get("status", {})
        certificate = status.get("certificate")
        conditions = sorted(item["type"] for item in status.get("conditions", []) if item["type"] in {"Approved", "Denied", "Failed"})
        pem = unb64(certificate) if certificate else None
        not_after = utc(cert_dates(pem)[1]) if pem else None
        item = {**metadata(obj, name), "principal": matches[0], "conditions": conditions,
                "certificateNotAfterUtc": not_after, "certificateDerSha256": cert_sha(pem) if pem else None}
        if name in CSR_NAMES.values() and pem:
            request_pem = unb64(obj["spec"]["request"])
            role = next(role for role, expected in CSR_NAMES.items() if expected == name)
            request = request_document(role, request_pem)
            require(all(obj["spec"].get(key) == value for key, value in request["spec"].items()), "live operational CSR contract differs from signed scope")
            item.update({"csrPemSha256": sha(request_pem), "certificateNotBeforeUtc": utc(cert_dates(pem)[0]),
                         "requestJsonSha256": sha(candidate.encoded(request)),
                         "publicKeySpkiDerSha256": sha(public_spki(openssl(["x509", "-noout", "-pubkey"], pem)))})
        inventory.append(item)
    return sorted(inventory, key=lambda item: item["name"])


def verify_no_unexpected_csrs(inventory, allowed, now):
    for item in inventory:
        if item["name"] in allowed:
            continue
        not_after = item["certificateNotAfterUtc"]
        require(item["name"] not in CSR_NAMES.values() and ((not_after and parse_utc(not_after) <= now)
                or set(item["conditions"]) & {"Denied", "Failed"}), "existing active or pending staging CSR")


def verify_issued_csrs(inventory, certs, now):
    verify_no_unexpected_csrs(inventory, CSR_NAMES.values(), now)
    observed = {item["name"]: item for item in inventory}
    for role, name in CSR_NAMES.items():
        item = observed.get(name, {})
        cert = certs[role]
        require(item.get("uid") == cert["csrUid"] and item.get("principal") == PRINCIPALS[role]
                and item.get("conditions") == ["Approved"]
                and item.get("certificateDerSha256") == cert["credentialPublicIdentitySha256"]
                and item.get("csrPemSha256") == cert["csrPemSha256"]
                and item.get("requestJsonSha256") == cert["requestJsonSha256"]
                and item.get("publicKeySpkiDerSha256") == cert["publicKeySpkiDerSha256"]
                and item.get("certificateNotBeforeUtc") == cert["notBeforeUtc"]
                and item.get("certificateNotAfterUtc") == cert["notAfterUtc"]
                and parse_utc(cert["notAfterUtc"]) > now, "approved operational CSR inventory differs from issuance readback")


def collect_target(client, qualification, certs=None):
    started = utcnow()
    before = identity(client)
    version = client.get("/version")["gitVersion"]
    require(version == "v1.36.7", "Kubernetes server version differs from qualified inventory")
    collisions = {}
    for key, endpoint in COLLISIONS.items():
        item = client.get(endpoint, optional=True)
        require(item is None, "existing staging object collision: " + key)
        collisions[key] = "NotFound"
    gateway = {}
    for name in GATEWAY_CRDS:
        obj = client.get("/apis/apiextensions.k8s.io/v1/customresourcedefinitions/" + name, optional=True)
        gateway[name] = metadata(obj, name) if obj else "NotFound"
    controllers = {}
    for name, uid in CONTROLLERS.items():
        obj = metadata(client.get("/api/v1/namespaces/kube-system/serviceaccounts/" + name), name)
        require(obj["uid"] == uid, "storage controller ServiceAccount UID drift")
        controllers[name] = obj
    bindings = binding_inventory(client)
    require(not bindings["direct"], "unexpected staging-principal RBAC binding")
    calico_pins, builtin_rules = inherited_baseline(client, bindings, qualification)
    csrs = csr_inventory(client)
    if certs is None:
        verify_no_unexpected_csrs(csrs, (), started)
    else:
        verify_issued_csrs(csrs, certs, started)
    after = identity(client)
    require(before == after, "native target or actor changed during observation")
    observed = utcnow()
    require(observed - started < FRESHNESS, "read-only inventory took too long")
    return {"kind": "s414-stage1-target-observation-v1", "startedAtUtc": utc(started),
            "observedAtUtc": utc(observed), "attemptId": "s414-" + uuid4().hex,
            "server": SERVER, "context": client.context, "caPemSha256": CA_SHA, "kubectl": KUBECTL_PIN,
            "serverVersion": version, "before": before, "after": after, "collisions": collisions,
            "gatewayApiCrds": gateway, "storageControllerServiceAccounts": controllers,
            "rbacInventory": bindings, "calicoPins": calico_pins, "builtinClusterRoleRulesSha256": builtin_rules,
            "csrInventory": csrs, "clusterMutationPerformed": False,
            "secretsQueried": False, **FLAGS}


def target_fields(observation, root=ROOT):
    before = observation["before"]
    actor = before["selfSubjectReview"]
    tls = before["tls"]
    require(observation.get("kind") == "s414-stage1-target-observation-v1" and before == observation["after"]
            and before["kubeSystemUid"] == CLUSTER_UID and observation["server"] == SERVER
            and observation["caPemSha256"] == CA_SHA and observation["kubectl"] == KUBECTL_PIN
            and observation["serverVersion"] == "v1.36.7" and SERVER_IP in tls["ipSans"]
            and candidate.SHA.fullmatch(tls["serverCertificateDerSha256"])
            and actor["username"] == ADMIN and actor["groups"] == GROUPS
            and candidate.SHA.fullmatch(actor["credentialPublicIdentitySha256"]), "target observation identity mismatch")
    require(observation["collisions"] == dict.fromkeys(COLLISIONS, "NotFound") and not observation["rbacInventory"]["direct"],
            "target observation contains a collision or an unexpected staging binding")
    require({name: obj["uid"] for name, obj in observation["storageControllerServiceAccounts"].items()} == CONTROLLERS
            and set(observation["gatewayApiCrds"]) == set(GATEWAY_CRDS), "target observation inventory incomplete")
    require(observation.get("builtinClusterRoleRulesSha256") == {name: sha(candidate.encoded(rules)) for name, rules in BUILTIN_RULES.items()},
            "target observation built-in ClusterRole rules are missing or drifted")
    require(all(observation.get(key) is False for key in ("clusterMutationPerformed", "secretsQueried"))
            and all(observation.get(key) == value for key, value in FLAGS.items()), "target observation flags invalid")
    observed = parse_utc(observation["observedAtUtc"])
    require(timedelta(0) <= observed - parse_utc(observation["startedAtUtc"]) < FRESHNESS, "target observer timing invalid")
    if issuance := observation.get("operationalIssuance"):
        verify_issued_csrs(observation["csrInventory"], issuance_receipt(issuance, observed, root), observed)
    else:
        verify_no_unexpected_csrs(observation["csrInventory"], (), observed)
    return {"server": SERVER, "context": observation["context"], "clusterUid": CLUSTER_UID,
            "caSha256": CA_SHA, "credentialPublicIdentitySha256": actor["credentialPublicIdentitySha256"],
            "attemptId": observation["attemptId"], "observedAt": utc(observed),
            "expiresAt": utc(observed + FRESHNESS), "kubectl": KUBECTL_PIN}


def observe_target(output, issuance_path=None, *, root=ROOT):
    output = repo_path(output, root)
    require(not output.exists(), "fresh observation directory required")
    checkpoint = object_json(regular(root / CHECKPOINT).read_bytes())
    require(checkpoint["approvalGranted"] is False and checkpoint["liveAcceptance"] is False, "checkpoint flags invalid")
    _, qualification = verified_ref(checkpoint["identities"]["qualificationEvidence"], root)
    issuance = repo_ref(issuance_path, root) if issuance_path is not None else None
    certs = issuance_receipt(issuance, utcnow(), root) if issuance else None
    observation = collect_target(NativeClient(ADMIN_CONFIG), object_json(qualification), certs)
    if issuance:
        observation["operationalIssuance"] = issuance
    target = target_fields(observation, root)
    observation["sourceRevision"] = revision(root)
    output.mkdir()
    receipt_path = output / "target-observation.json"
    write_json(receipt_path, observation)
    checkpoint["target"] = {**target, "identityEvidence": repo_ref(receipt_path, root)}
    candidate.validate_target(checkpoint["target"], root)
    write_json(output / "inputs.stage1-rendered.json", checkpoint)
    return output / "inputs.stage1-rendered.json"


def approved_inputs(path, root=ROOT, now=None):
    raw = regular(repo_path(path, root)).read_bytes()
    inputs = object_json(raw)
    checkpoint = object_json(regular(root / CHECKPOINT).read_bytes())
    require({k: v for k, v in inputs.items() if k != "target"} == {k: v for k, v in checkpoint.items() if k != "target"},
            "render inputs must preserve every non-target checkpoint field")
    target = inputs["target"]
    _, receipt_raw = verified_ref(target["identityEvidence"], root)
    observation = object_json(receipt_raw)
    require(target == {**target_fields(observation, root), "identityEvidence": target["identityEvidence"]},
            "target binding differs from observation")
    _, qualification = verified_ref(inputs["identities"]["qualificationEvidence"], root)
    expected = object_json(qualification)["expectedInheritedRbacBaselineVerified"]
    require(observation["calicoPins"] == expected["calicoPins"]
            and {item["name"] for item in observation["rbacInventory"]["authenticatedGroup"]}
            == set(expected["systemAuthenticatedClusterRoleBindings"]), "target observation RBAC baseline mismatch")
    candidate.validate_target(target, root, now)
    return raw, inputs


def signers_bytes(decision):
    return pinned_signers(NAMESPACES[decision])


def pinned_signers(namespace):
    return f'{SIGNER} namespaces="{namespace}" ssh-ed25519 {PUBLIC_KEY}\n'.encode()


def verify_signature(raw, signature, namespace):
    with tempfile.TemporaryFile() as signers, tempfile.TemporaryFile() as detached:
        signers.write(pinned_signers(namespace))
        signers.seek(0)
        detached.write(signature)
        detached.seek(0)
        command(["/usr/bin/ssh-keygen", "-Y", "verify", "-f", f"/proc/self/fd/{signers.fileno()}", "-I", SIGNER,
                 "-n", namespace, "-s", f"/proc/self/fd/{detached.fileno()}"], raw,
                label="Administrator signature verification failed", fds=(signers.fileno(), detached.fileno()))


def signatory(decision, directory, root):
    return {"principal": SIGNER, "signatureNamespace": NAMESPACES[decision], "pinnedSshKeyFingerprint": FINGERPRINT,
            "allowedSigners": {"path": (directory / "allowed-signers").relative_to(root).as_posix(),
                               "sha256": sha(signers_bytes(decision))}}


def draft(decision, directory, inputs, input_path, root):
    _, receipt_raw = verified_ref(inputs["target"]["identityEvidence"], root)
    return {"decisionId": decision, "story": "4.14", "status": "unsigned-draft", "authorizationGranted": False,
            "administratorSignatory": signatory(decision, directory, root), "sourceRevision": object_json(receipt_raw)["sourceRevision"],
            "windowStartUtc": None, "windowEndUtc": None, "targetBinding": inputs["target"],
            "artifacts": {"executor": repo_ref(root / TOOL, root), "inputs": repo_ref(input_path, root)},
            "prerequisiteEvidence": {"targetObservation": inputs["target"]["identityEvidence"]}, **FLAGS}


def signer_instruction(output, root):
    return ("From the repository root, validate this draft with `uv run "
            ".agents/skills/hexalith-sign-decision/scripts/sign_decision.py prepare --dry-run "
            f"{output.relative_to(root).as_posix()}`. After meeting the prerequisites, run the same command "
            "without `--dry-run`, adding `--window-hours 0.1`. Refresh the target observation and regenerate the unsigned "
            "packet before signing if less than six minutes remain. The signed Git revision is the observation's base. "
            "Individual artifact digests identify the reviewed working-tree bytes, including files outside HEAD. The "
            "Administrator signs using the single command printed by the tool. Use its `verify` subcommand "
            "to verify the detached signature before the executor.\n")


def write_draft(output, doc, instructions):
    write(output / "allowed-signers", signers_bytes(doc["decisionId"]))
    write_json(output / "authorization.draft.json", doc)
    write(output / "SIGNING-AND-RUNBOOK.md", instructions.encode())


def stage1_documents(content):
    parts = content.split(b"---\n")
    require(parts.pop(0) == b"", "Stage 1 manifest must contain only JSON YAML documents")
    docs = [object_json(part) for part in parts]
    keys = [(doc["kind"], doc["metadata"]["name"]) for doc in docs]
    require(len(keys) == 4 and set(keys) == STAGE1_KEYS, "Stage 1 manifest must contain exactly four approved cluster grants")
    for doc, (kind, name) in zip(docs, keys):
        require(doc["apiVersion"] == "rbac.authorization.k8s.io/v1" and set(doc["metadata"]) == {"name", "labels"}, "Stage 1 cluster grant metadata mismatch")
        if kind == "ClusterRoleBinding":
            require(doc["roleRef"] == {"apiGroup": "rbac.authorization.k8s.io", "kind": "ClusterRole", "name": name}
                    and doc["subjects"] == [{"apiGroup": "rbac.authorization.k8s.io", "kind": "User", "name": GRANTS[name]}], "Stage 1 binding subject or role mismatch")
    return docs


def manifest_operations():
    common = ["create", "--validate=strict", "--field-manager=s414-stage1-access-bootstrap", "-f", "-"]
    return {"serverDryRun": [*common, "--dry-run=server"], "createExactBytes": common, "submission": "one exact manifest document per request in file order"}


def predecessor_refs(inputs):
    deps = inputs["dependencies"]
    require(set(deps) == set(candidate.DEPENDENCIES) and all(item["accepted"] is True for item in deps.values()), "all five accepted predecessors required")
    return {story: item["evidence"] for story, item in deps.items()}


def prepare_stage1(input_path, output, *, root=ROOT):
    output = repo_path(output, root)
    require(not output.exists(), "fresh Stage 1 decision directory required")
    now = utcnow()
    input_bytes, inputs = approved_inputs(input_path, root, now)
    _, observation_raw = verified_ref(inputs["target"]["identityEvidence"], root)
    operational_observer = object_json(observation_raw).get("operationalIssuance")
    assessment = candidate.assess(inputs, root, now)
    require(assessment["offlineComplete"] is True and all(assessment.get(key) == value for key, value in FLAGS.items()), "candidate assessment remains blocked")
    predecessor = predecessor_refs(inputs)
    files = candidate.render(inputs, root, now)
    require(tuple(files) == candidate.FILES, "five generated manifest files required")
    docs = stage1_documents(files[candidate.FILES[0]])
    with tempfile.TemporaryDirectory() as manifests:
        for name, content in files.items():
            write(Path(manifests) / name, content)
        plan = candidate.build_plan(inputs, input_bytes, manifests, root, now)
    require(plan["executable"] is False and plan["approvalGranted"] is False and plan["liveAcceptance"] is False
            and repo_ref(root / DESIGN, root) in plan["sources"]["custodyDesign"], "blocked plan or custody design binding mismatch")
    require(plan["stages"][0]["id"] == "access-bootstrap" and plan["stages"][0]["manifest"] == candidate.FILES[0]
            and plan["stages"][0]["identity"] == ADMIN, "Stage 1 ownership or scope mismatch")
    doc = draft(STAGE1, output, inputs, input_path, root)
    candidate.validate_target(inputs["target"], root)
    output.mkdir()
    manifests = output / "rendered-manifests"
    manifests.mkdir()
    for name, content in files.items():
        write(manifests / name, content)
    write_json(output / "assessment.json", assessment)
    write_json(output / "plan.json", plan)
    doc["artifacts"].update({name: repo_ref(path, root) for name, path in {
        "assessment": output / "assessment.json", "plan": output / "plan.json", "custodyDesign": root / DESIGN,
        **{name: manifests / name for name in files},
    }.items()})
    doc["prerequisiteEvidence"].update({f"predecessor-{story}": ref for story, ref in predecessor.items()})
    doc.update({"stageId": "access-bootstrap", "planSha256": plan["planSha256"], "stage1Objects": docs,
                "actor": ADMIN, "operations": manifest_operations(), "currentRecoveryPoint": None,
                "operationalObserver": operational_observer, "applicationPrincipal": PRINCIPALS["app"],
                "applicationPrincipalBound": False,
                "independentReadback": {"principal": PRINCIPALS["observer"], "source": doc["artifacts"]["executor"],
                                        "credentialCustody": "separate from the mutation job", "evidence": "stage1-readback.json"},
                "stopConditions": ["Target, serving certificate, actor/tool, freshness or inventory drift", "Object collision",
                                   "Recovery or observer evidence missing", "Dry-run, apply or independent readback failure"],
                "forwardRecovery": {"authorizedMutations": [], "separateDecisionRequired": True,
                                    "scope": "Only affected Stage 1 bindings may be withdrawn under a separate decision with UID and resourceVersion preconditions and permission-loss readback."}})
    execution = f"python3 -B {TOOL} execute-stage1 --decision-dir {output.relative_to(root).as_posix()}"
    instructions = (
        "# Story 4.14 Stage 1 unsigned decision\n\n"
        "Stage 1 stays held. Only the four cluster RBAC objects in `00-access-cluster.yaml` are in scope. "
        "A separate, fresh target observation and regenerated draft are required after the 15-minute observation expires. "
        "The Administrator must supply `currentRecoveryPoint` and `operationalObserver` in the reviewed draft before signing.\n\n"
        "For `currentRecoveryPoint`, add `attestation` and `signature` repository references, each with `{path, sha256}`. "
        "Use the public recovery contract in `eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md`. The Administrator signs "
        "the exact sanitized attestation in the `hexalith-s414-stage1-recovery-point` namespace after verifying both original "
        "recovery records. Keep originals in restricted custody.\n\n"
        "For `operationalObserver`, supply a repository `{path, sha256}` reference to the separate signed operational-cert "
        "decision's `issuance-readback.json`. Collect the new target with `observe-target --operational-issuance <issuance-readback.json>` "
        "when the operational certificates exist. Stage 1 uses the signed issuance and live public metadata. The independent observer "
        "keeps the kubeconfig in separate custody and passes its explicit path only to `readback-stage1`.\n\n"
        + signer_instruction(output, root) + "\n"
        f"Authorized execution command: `{execution}`. The executor repeats target and collision checks, then submits "
        "strict server dry-run and create-only requests using the same exact four manifest documents in order. A collision "
        "fails the current request and stops subsequent creates. Stop on a partial result. "
        f"Run `python3 -B {TOOL} readback-stage1 --decision-dir {output.relative_to(root).as_posix()} --observer-kubeconfig <private-path>` "
        "from the independent observer job within the decision window. It reads object UIDs, resourceVersions, rules, ownership, "
        "binding subjects and permission controls. Keep the shared credential fenced and require separate authorization "
        "for every next stage or any revocation.\n"
    )
    write_draft(output, doc, instructions)
    return doc


def request_document(role, pem):
    return {"apiVersion": "certificates.k8s.io/v1", "kind": "CertificateSigningRequest", "metadata": {"name": CSR_NAMES[role]},
            "spec": {"request": b64(pem), "signerName": SIGNER_NAME, "usages": ["client auth"], "expirationSeconds": EXPIRATION_SECONDS}}


def inspect_request(role, key, pem, request_raw):
    require(cert_subject(pem, "req") == "subject=CN=" + PRINCIPALS[role], "operational CSR must be CN-only")
    verified = process(["/usr/bin/openssl", "req", "-noout", "-verify"], pem)
    require(verified.returncode == 0 and b"verify OK" in verified.stdout + verified.stderr, "operational CSR signature mismatch")
    request_spki = public_spki(openssl(["req", "-noout", "-pubkey"], pem))
    key_spki = openssl(["pkey", "-pubout", "-outform", "DER"], key)
    # DER OID 1.2.840.10045.3.1.7 is the named P-256 curve in the SubjectPublicKeyInfo parameters.
    require(request_spki == key_spki and request_spki.startswith(bytes.fromhex("3059301306072a8648ce3d020106082a8648ce3d030107")),
            "operational CSR must match the P-256 custody key")
    require(object_json(request_raw) == request_document(role, pem), "operational CSR JSON contract mismatch")
    return {"principal": PRINCIPALS[role], "csrName": CSR_NAMES[role], "csrPemSha256": sha(pem),
            "requestJsonSha256": sha(request_raw), "publicKeySpkiDerSha256": sha(request_spki)}


def custody_dir(path, root, *, fresh=False):
    path = safe_path(path)
    require(not path.is_relative_to(root) and not root.is_relative_to(path), "operational custody must be outside the repository")
    private(path.parent, 0o700)
    if fresh:
        require(not path.exists(), "fresh operational custody directory required")
    else:
        private(path, 0o700)
    return path


def op_operations():
    return {"create": ["create", "-f", "-", "-o", "json"],
            "approval": ["replace", "--raw", CSR_RESOURCE + "/{csrName}/approval", "-f", "-"],
            "approvalPreconditions": ["UID", "resourceVersion"], "delete": False}


def validate_op_scope(doc):
    require(set(doc["artifacts"]) == {"executor", "inputs"}
            and doc["prerequisiteEvidence"] == {"targetObservation": doc["targetBinding"]["identityEvidence"]}
            and doc.get("operations") == op_operations()
            and set(doc["requests"]) == set(ROLES) and doc["applicationPrincipal"] == PRINCIPALS["app"]
            and doc["applicationPrincipalBound"] is False and doc["applicationPrincipalIssued"] is False
            and doc["certificateContract"] == {"signerName": SIGNER_NAME, "usages": ["client auth"],
                                              "expirationSeconds": EXPIRATION_SECONDS,
                                              "expectedNotAfterMinusNotBeforeSeconds": CERTIFICATE_LIFETIME}, "signed operational issuance scope mismatch")
    for role, request in doc["requests"].items():
        require(request.get("principal") == PRINCIPALS[role] and request.get("csrName") == CSR_NAMES[role]
                and all(sha256_field(request.get(field)) for field in ("csrPemSha256", "requestJsonSha256", "publicKeySpkiDerSha256")),
                "signed operational CSR metadata mismatch")


def read_csr_material(custody, role):
    return tuple(private(custody / f"{role}.{suffix}").read_bytes() for suffix in ("key.pem", "csr.pem", "csr.json"))


def prepare_op_certs(input_path, output, custody, *, root=ROOT, reuse=False, observer_custody=None):
    _, inputs = approved_inputs(input_path, root)
    _, observation_raw = verified_ref(inputs["target"]["identityEvidence"], root)
    require(not object_json(observation_raw).get("operationalIssuance"), "operational credentials already issued for this target")
    output = repo_path(output, root)
    require(not output.exists(), "fresh operational credential decision directory required")
    custody = custody_dir(custody, root, fresh=not reuse)
    observer_custody = custody_dir(observer_custody or custody.with_name(custody.name + "-observer"), root, fresh=True)
    require(observer_custody != custody, "observer custody directory must be separate from issuance custody")
    doc = draft(OP_CERTS, output, inputs, input_path, root)
    if reuse:
        require({path.name for path in custody.iterdir()} == {f"{role}.{suffix}" for role in ROLES for suffix in ("key.pem", "csr.pem", "csr.json")},
                "refresh requires exactly the three unissued custody requests")
    else:
        custody.mkdir(mode=0o700)
    requests = {}
    for role in ROLES:
        if reuse:
            key, pem, raw = read_csr_material(custody, role)
        else:
            key = openssl(["genpkey", "-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256"])
            pem = openssl(["req", "-new", "-sha256", "-key", "/dev/stdin", "-subj", "/CN=" + PRINCIPALS[role]], key)
            raw = candidate.encoded(request_document(role, pem))
            for extension, content in (("key.pem", key), ("csr.pem", pem), ("csr.json", raw)):
                write(custody / f"{role}.{extension}", content, 0o600)
        requests[role] = inspect_request(role, key, pem, raw)
    output.mkdir()
    doc.update({"custodyDirectory": str(custody), "observerCustodyDirectory": str(observer_custody), "requests": requests, "actor": ADMIN,
                "certificateContract": {"signerName": SIGNER_NAME, "usages": ["client auth"],
                                        "expirationSeconds": EXPIRATION_SECONDS,
                                        "expectedNotAfterMinusNotBeforeSeconds": CERTIFICATE_LIFETIME},
                "applicationPrincipal": PRINCIPALS["app"], "applicationPrincipalBound": False,
                "applicationPrincipalIssued": False,
                "operations": op_operations()})
    instructions = (
        "# Story 4.14 operational certificate unsigned decision\n\n"
        "The Administrator decision covers the shared, environment and observer CN-only P-256 certificates for four hours. "
        "The application principal remains unbound and excluded from issuance. The three key files, CSR PEMs, and exact CSR "
        f"JSON files are held outside the checkout in `{custody}`. Keep the shared and environment credentials fenced "
        f"until their respective stages are authorized. At issuance the observer key and kubeconfig go to `{observer_custody}`. "
        "The independent observer takes custody of this key and supplies the kubeconfig's explicit path on readback.\n\n"
        "Before signing, check the fresh target and the absence of the three exact operational request names and direct "
        "staging bindings. When refreshing the target for a new draft, use `prepare-op-certs-draft --reuse-custody` "
        "to keep the exact reviewed, unissued keys and CSRs.\n\n"
        + signer_instruction(output, root) + "\n"
        f"Authorized execution command: `python3 -B {TOOL} execute-op-certs --decision-dir {output.relative_to(root).as_posix()}`. "
        "The executor creates the three exact request objects and approves each on its UID and resourceVersion. It verifies "
        "the signed certificate's CA, CN, public key, client-only EKU, 14,700-second validity span including the signer "
        "backdate, and native SelfSubjectReview. It saves certificate and kubeconfig files in restricted custody and "
        "publishes only identity metadata in `issuance-readback.json`. Stop on any collision or partial result. Every "
        "CSR is retained.\n"
    )
    write_draft(output, doc, instructions)
    return doc


def signed_decision(raw, signature, directory, decision, when, root):
    doc = object_json(raw)
    require(regular(directory / "allowed-signers").read_bytes() == signers_bytes(decision), "Administrator signer differs from pinned Ed25519 key")
    require(doc.get("administratorSignatory") == signatory(decision, directory, root), "Administrator signatory does not match pinned trust")
    verify_signature(raw, signature, NAMESPACES[decision])
    require(doc.get("decisionId") == decision and doc.get("story") == "4.14" and doc.get("status") == "authorized-signed"
            and doc.get("authorizationGranted") is True and doc.get("actor") == ADMIN
            and all(doc.get(key) == value for key, value in FLAGS.items()), "signed decision scope or approval mismatch")
    start, end = parse_utc(doc["windowStartUtc"]), parse_utc(doc["windowEndUtc"])
    require(start <= when < end, "Administrator authorization window is inactive")
    return doc, end


def verify_signed_target(doc, root, when):
    target = doc["targetBinding"]
    require(doc["prerequisiteEvidence"].get("targetObservation") == target["identityEvidence"], "signed target observation binding mismatch")
    _, raw = verified_ref(target["identityEvidence"], root)
    observation = object_json(raw)
    revision_value = observation.get("sourceRevision")
    require(isinstance(revision_value, str) and re.fullmatch(r"[0-9a-f]{40}", revision_value)
            and doc.get("sourceRevision") == revision_value, "signed Git base revision differs from target observation")
    require(parse_utc(target["observedAt"]) <= parse_utc(doc["windowStartUtc"])
            and parse_utc(doc["windowEndUtc"]) <= parse_utc(target["expiresAt"]), "authorization window extends beyond the target observation")
    candidate.validate_target(target, root, when)
    return observation


def verify_authorization(directory, decision, root=ROOT, now=None):
    directory = repo_path(directory, root)
    require(regular(directory / "allowed-signers").read_bytes() == signers_bytes(decision), "Administrator signer differs from pinned Ed25519 key")
    paths = {"authorization": directory / "authorization.json", "signature": directory / "authorization.json.sig"}
    raw, signature = (regular(path).read_bytes() for path in paths.values())
    now = now or utcnow()
    doc, end = signed_decision(raw, signature, directory, decision, now, root)
    artifacts = {key: verified_ref(ref, root) for key, ref in doc["artifacts"].items()}
    for ref in doc["prerequisiteEvidence"].values():
        verified_ref(ref, root)
    require(doc["artifacts"].get("executor") == repo_ref(root / TOOL, root), "signed executor binding mismatch")
    input_path, signed_input = artifacts["inputs"]
    raw_input, inputs = approved_inputs(input_path, root, now)
    target = doc["targetBinding"]
    require(raw_input == signed_input and target == inputs["target"] and doc["prerequisiteEvidence"].get("targetObservation") == target["identityEvidence"],
            "signed target or input binding mismatch")
    verify_signed_target(doc, root, now)
    if decision == STAGE1:
        require(doc.get("currentRecoveryPoint") is not None, "currentRecoveryPoint is required for Stage 1")
        require(doc.get("operationalObserver") is not None, "fresh independent operational observer is required for Stage 1")
    bindings = {name: {"path": path.relative_to(root).as_posix(), "sha256": sha(content)}
                for (name, path), content in zip(paths.items(), (raw, signature))}
    return doc, inputs, artifacts, end, bindings


def check_window(end):
    authorization_seconds(end)


def authorization_seconds(end):
    remaining = (end - utcnow()).total_seconds()
    require(remaining > 0, "authorization window expired during execution")
    return remaining


def execution_target(doc, inputs, admin, root, *, certs=None):
    target = doc["targetBinding"]
    _, receipt_raw = verified_ref(target["identityEvidence"], root)
    receipt = object_json(receipt_raw)
    _, qualification_raw = verified_ref(inputs["identities"]["qualificationEvidence"], root)
    observed = collect_target(admin, object_json(qualification_raw), certs)
    for key in ("context", "server", "caPemSha256", "kubectl", "serverVersion", "before", "after", "collisions", "rbacInventory", "calicoPins", "builtinClusterRoleRulesSha256"):
        require(observed[key] == receipt[key], "fresh execution target or RBAC inventory differs from signed receipt")
    for key in ("gatewayApiCrds", "storageControllerServiceAccounts"):
        # ResourceVersions may advance independently; require the same objects and immutable UIDs.
        project = lambda values: {name: value if value == "NotFound" else value["uid"] for name, value in values.items()}
        require(project(observed[key]) == project(receipt[key]), "Gateway or storage identity differs from signed receipt")
    candidate.validate_target(target, root)
    return observed


def sha256_field(value):
    return isinstance(value, str) and candidate.SHA.fullmatch(value) is not None


def valid_etcd_identity(value):
    return isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,19}", value) is not None and int(value) < 2**64


def verify_recovery(reference, end, root, *, now=None):
    require(isinstance(reference, dict) and set(reference) == {"attestation", "signature"}, "currentRecoveryPoint requires a signed public recovery attestation")
    _, raw = verified_ref(reference["attestation"], root)
    _, signature = verified_ref(reference["signature"], root)
    verify_signature(raw, signature, RECOVERY_NAMESPACE)
    proof = object_json(raw)
    point, restore = proof["externalEtcdRecoveryPoint"], proof["fencedRestore"]
    require(proof.get("kind") == "s414-stage1-current-recovery-point-v1" and proof.get("scope") == "access-bootstrap"
            and proof.get("clusterUid") == CLUSTER_UID and isinstance(proof.get("recoveryPointId"), str) and proof["recoveryPointId"].strip()
            and sha256_field(point.get("evidenceSha256")) and sha256_field(restore.get("evidenceSha256"))
            and point["evidenceSha256"] != restore["evidenceSha256"] and restore.get("recoveryPointSha256") == point["evidenceSha256"],
            "currentRecoveryPoint provenance or recovery point binding mismatch")
    captured, read_at = (candidate.timestamp(point[key]) for key in ("capturedAt", "independentReadbackAt"))
    started, finished, restored = (candidate.timestamp(restore[key]) for key in ("startedAt", "finishedAt", "capturedAt"))
    verified = parse_utc(proof["verifiedAtUtc"])
    now = now or utcnow()
    expiry = min(parse_utc(proof["expiresAtUtc"]), candidate.timestamp(point["expiresAt"]), candidate.timestamp(restore["expiresAt"]),
                 captured + RECOVERY_FRESHNESS)
    require(captured <= read_at <= started <= finished <= restored <= verified <= now < end <= expiry,
            "currentRecoveryPoint capture or restore timing is stale, incomplete or out of order")
    require(point.get("kind") == "external-etcd-recovery-point" and restore.get("kind") == "external-etcd-isolated-restore"
            and all(item.get("sourceClusterUid") == CLUSTER_UID and item.get("verificationResult") == "pass" for item in (point, restore))
            and all(point.get(key) is True for key in ("snapshotIntegrityVerified", "independentReadbackVerified", "encrypted"))
            and all(restore.get(key) is True for key in ("isolated", "sourceFenced", "memberHealthy", "cleanupVerified", "sourceAndTargetVisibleStateEqual", "nativeHashkvEqual")),
            "currentRecoveryPoint verification, encryption or fenced restore outcome is incomplete")
    require(all(type(point.get(key)) is int and point[key] > 0 and type(restore.get(key)) is int and restore[key] == point[key]
                for key in ("revision", "keyCount"))
            and all(sha256_field(point.get(key)) for key in ("snapshotSha256", "configurationSha256", "keyHash", "canarySha256", "ciphertextSha256"))
            and all(restore.get(key) == point[key] for key in ("keyHash", "canarySha256"))
            and point.get("independentReadbackSha256") == point["ciphertextSha256"], "currentRecoveryPoint revision, key count or digests mismatch")
    version = point.get("immutableOffNodeVersion")
    require(isinstance(version, str) and bool(re.fullmatch(r"[A-Za-z0-9._+/=-]{1,256}", version)) and version.lower() != "null"
            and point.get("independentReadbackVersion") == version and point.get("objectLockMode") == "COMPLIANCE"
            and candidate.timestamp(point["retainUntil"]) >= captured + timedelta(days=30),
            "currentRecoveryPoint lacks matching immutable off-node version and retention")
    require(restore.get("targetIdentityKind") == "external-etcd-cluster-id"
            and all(valid_etcd_identity(value) for value in (point.get("sourceEtcdClusterId"), point.get("sourceMemberId"),
                                                            restore.get("targetClusterUid"), restore.get("targetMemberId")))
            and restore["targetClusterUid"] != point["sourceEtcdClusterId"] and restore["targetMemberId"] != point["sourceMemberId"],
            "fenced restore target must be a distinct external-etcd cluster and member")


def validate_stage1(doc, inputs, artifacts, end, root):
    expected_prerequisites = {"targetObservation": inputs["target"]["identityEvidence"],
                              **{f"predecessor-{story}": ref for story, ref in predecessor_refs(inputs).items()}}
    require(doc["prerequisiteEvidence"] == expected_prerequisites, "Stage 1 prerequisite bindings differ from accepted checkpoint")
    require(doc["stageId"] == "access-bootstrap" and doc["operations"] == manifest_operations()
            and doc.get("applicationPrincipal") == PRINCIPALS["app"] and doc.get("applicationPrincipalBound") is False,
            "Stage 1 operation scope mismatch")
    expected_files = candidate.render(inputs, root)
    require(set(artifacts) == {"executor", "inputs", "assessment", "plan", "custodyDesign", *candidate.FILES}
            and all(artifacts[name][1] == value for name, value in expected_files.items()), "signed manifest inventory or bytes mismatch")
    manifest_path, manifest = artifacts[candidate.FILES[0]]
    require(doc["stage1Objects"] == stage1_documents(manifest), "signed Stage 1 grant definitions differ from rendered bytes")
    plan = candidate.build_plan(inputs, artifacts["inputs"][1], manifest_path.parent, root)
    require(object_json(artifacts["plan"][1]) == plan and doc["planSha256"] == plan["planSha256"]
            and object_json(artifacts["assessment"][1]) == plan["assessment"]
            and doc["artifacts"]["custodyDesign"] == repo_ref(root / DESIGN, root), "signed plan or custody design mismatch")
    verify_recovery(doc.get("currentRecoveryPoint"), end, root)
    _, raw_observation = verified_ref(inputs["target"]["identityEvidence"], root)
    require(object_json(raw_observation).get("operationalIssuance") == doc.get("operationalObserver"),
            "Stage 1 target observation lacks the signed operational issuance binding")
    return manifest, issuance_receipt(doc.get("operationalObserver"), end, root)


def issuance_receipt(reference, valid_until, root):
    receipt_path, observer_raw = verified_ref(reference, root)
    issued = object_json(observer_raw)
    certs = issued["certificates"]
    require(issued.get("kind") == "s414-operational-certificates-issued-v1" and issued.get("decisionId") == OP_CERTS
            and issued.get("clusterUid") == CLUSTER_UID and issued.get("caSha256") == CA_SHA
            and issued.get("applicationPrincipalIssued") is False and issued.get("applicationPrincipalBound") is False
            and set(certs) == set(ROLES) and set(issued["signedDecision"]) == {"authorization", "signature"}, "operational credential receipt mismatch")
    auth_path, authorization = verified_ref(issued["signedDecision"]["authorization"], root)
    sig_path, signature = verified_ref(issued["signedDecision"]["signature"], root)
    require(auth_path == receipt_path.parent / "authorization.json" and sig_path == receipt_path.parent / "authorization.json.sig",
            "operational issuance receipt must bind its exact authorization and detached signature")
    when = parse_utc(issued["observedAtUtc"])
    require(when <= min(valid_until, utcnow()), "operational issuance observation is after its use")
    authorized, _ = signed_decision(authorization, signature, receipt_path.parent, OP_CERTS, when, root)
    validate_op_scope(authorized)
    before = verify_signed_target(authorized, root, when)
    require(not before.get("operationalIssuance") and authorized["targetBinding"] == {
        **target_fields(before, root), "identityEvidence": authorized["targetBinding"]["identityEvidence"],
    }, "original issuance target observation differs from its signed binding")
    start = parse_utc(authorized["windowStartUtc"])
    for role, cert in certs.items():
        request = authorized["requests"][role]
        cert_start, cert_end = (parse_utc(cert[key]) for key in ("notBeforeUtc", "notAfterUtc"))
        signed_at = cert_start + timedelta(seconds=CERTIFICATE_LIFETIME - EXPIRATION_SECONDS)
        require(cert["username"] == PRINCIPALS[role] and cert["groups"] == GROUPS and cert["csrName"] == CSR_NAMES[role]
                and str(UUID(cert["csrUid"])) == cert["csrUid"] and sha256_field(cert["credentialPublicIdentitySha256"])
                and (cert_end - cert_start).total_seconds() == CERTIFICATE_LIFETIME and start <= signed_at <= when and valid_until < cert_end
                and all(cert.get(key) == request[key] for key in ("csrPemSha256", "requestJsonSha256", "publicKeySpkiDerSha256")),
                "operational credential identity mismatch or expiry")
    return certs


def observer_client(path, cert):
    client = NativeClient(path, principal=PRINCIPALS["observer"])
    require(client.cert_sha == cert["credentialPublicIdentitySha256"] and utc(require_active_cert(client.cert)[1]) == cert["notAfterUtc"],
            "observer credential differs from signed operational issuance readback")
    return client


def describe_grants(client, docs, *, field_owner):
    readback = []
    for doc in docs:
        kind, name = doc["kind"], doc["metadata"]["name"]
        live = client.get(COLLISIONS[f"{kind}/{name}"])
        live_meta = live["metadata"]
        fields = ("rules",) if kind == "ClusterRole" else ("roleRef", "subjects")
        require(live.get("kind") == kind and live.get("apiVersion") == doc["apiVersion"]
                and all(live.get(field) == doc[field] for field in fields)
                and live_meta.get("labels", {}) == doc["metadata"]["labels"], "Stage 1 live object differs from signed grant")
        managers = sorted({entry["manager"] for entry in live_meta.get("managedFields", [])})
        require(field_owner in managers, "Stage 1 apply field ownership missing")
        readback.append({"kind": kind, **metadata(live, name), "fieldManagers": managers,
                         **{key: live[key] for key in fields}})
    return readback


def expected_direct_bindings(inventory):
    expected = [{"name": name, "roleRef": {"apiGroup": "rbac.authorization.k8s.io", "kind": "ClusterRole", "name": name},
                 "principals": [principal]} for name, principal in GRANTS.items()]
    require(inventory["direct"] == sorted(expected, key=candidate.encoded), "direct staging binding readback mismatch")


def permission_readback(observer, end):
    tests = [
        ("shared", True, "create", "", "namespaces", "", ""),
        ("observer", True, "get", "rbac.authorization.k8s.io", "clusterroles", "", "staging-shared-deploy"),
        ("observer", True, "create", "authorization.k8s.io", "subjectaccessreviews", "", ""),
        ("shared", False, "create", "rbac.authorization.k8s.io", "clusterrolebindings", "", ""),
        ("observer", False, "create", "", "namespaces", "", ""),
    ]
    for role in (*ROLES, "app"):
        tests.append((role, False, "impersonate", "", "users", "", ADMIN))
        for ns in (candidate.APP, candidate.DATA):
            tests.extend((role, False, verb, "", "secrets", ns, "s414-readback" if verb == "get" else "")
                         for verb in ("get", "list", "watch"))
            for group, resources in (("", ("pods",)), ("apps", ("deployments", "statefulsets", "daemonsets", "replicasets")),
                                     ("batch", ("jobs", "cronjobs"))):
                tests.extend((role, False, verb, group, resource, ns, "" if verb == "create" else "s414-readback")
                             for resource in resources for verb in ("create", "update", "patch", "delete"))
    results = []
    for role, allowed, verb, group, resource, ns, name in tests:
        check_window(end)
        attributes = {"verb": verb, "group": group, "resource": resource, "namespace": ns, "name": name}
        body = {"apiVersion": "authorization.k8s.io/v1", "kind": "SubjectAccessReview",
                "spec": {"user": PRINCIPALS[role], "groups": GROUPS, "resourceAttributes": attributes}}
        status = object_json(observer.run(["create", "--raw", "/apis/authorization.k8s.io/v1/subjectaccessreviews", "-f", "-"],
                                          candidate.encoded(body), label="observer read-only SubjectAccessReview failed", end=end))["status"]
        require(status.get("allowed", False) is allowed and not status.get("evaluationError"), "Stage 1 permission readback mismatch")
        results.append({"principal": PRINCIPALS[role], "attributes": attributes, "allowed": allowed})
    return results


def stage1_phase(admin, argv, manifest, end, label):
    # Each request uses its exact JSON-in-YAML document bytes and cannot replace a live object.
    for part in manifest.split(b"---\n")[1:]:
        check_window(end)
        admin.run(argv, b"---\n" + part, label=label, end=end)


def execute_stage1(directory, observer_config=None, *, readback=False, root=ROOT):
    directory = repo_path(directory, root)
    doc, inputs, artifacts, end, bindings = verify_authorization(directory, STAGE1, root)
    manifest, certs = validate_stage1(doc, inputs, artifacts, end, root)
    applied_path = directory / "stage1-apply.json"
    readback_path = directory / "stage1-readback.json"
    require(not readback_path.exists(), "existing Stage 1 readback blocks replay")
    _, raw = verified_ref(inputs["target"]["identityEvidence"], root)
    signed_observation = object_json(raw)
    expected_tls = signed_observation["before"]["tls"]
    if readback:
        require(observer_config is not None, "explicit independently held observer kubeconfig path required")
        applied = object_json(regular(applied_path).read_bytes())
        require(applied["decisionSha256"] == bindings["authorization"]["sha256"]
                and applied["planSha256"] == doc["planSha256"], "Stage 1 apply receipt binding mismatch")
        observer = observer_client(observer_config, certs["observer"])
        check_window(end)
        require(target_tls(observer.ca) == expected_tls, "observer serving certificate or IP SAN differs from signed target")
        before = identity(observer)
        require(before["tls"] == expected_tls, "observer serving certificate or IP SAN differs from signed target")
        grants = describe_grants(observer, stage1_documents(manifest), field_owner="s414-stage1-access-bootstrap")
        require(grants == applied["objects"], "Stage 1 observer readback differs from apply receipt")
        reviews = permission_readback(observer, end)
        rules = builtin_rule_inventory(observer)
        require(rules == signed_observation["builtinClusterRoleRulesSha256"] and identity(observer) == before,
                "observer target, identity or built-in inherited role rules changed")
        check_window(end)
        write_json(readback_path, {"identity": before, "objects": grants, "permissionReviews": reviews,
                                   "decisionSha256": applied["decisionSha256"], "planSha256": doc["planSha256"], **FLAGS})
        return
    require(not applied_path.exists(), "existing Stage 1 apply receipt blocks replay")
    admin = NativeClient(ADMIN_CONFIG)
    check_window(end)
    observed = execution_target(doc, inputs, admin, root, certs=certs)
    stage1_phase(admin, doc["operations"]["serverDryRun"], manifest, end, "Stage 1 server dry-run failed")
    for key, endpoint in COLLISIONS.items():
        require(admin.get(endpoint, optional=True) is None, "Stage 1 collision after dry-run: " + key)
    require(identity(admin) == observed["before"], "native target or Administrator drift after dry-run")
    stage1_phase(admin, doc["operations"]["createExactBytes"], manifest, end, "Stage 1 create failed or stopped partway")
    grants = describe_grants(admin, stage1_documents(manifest), field_owner="s414-stage1-access-bootstrap")
    require(identity(admin) == observed["before"], "native target or Administrator drift after apply")
    inventory = binding_inventory(admin)
    expected_direct_bindings(inventory)
    _, qualification_raw = verified_ref(inputs["identities"]["qualificationEvidence"], root)
    require(inherited_baseline(admin, inventory, object_json(qualification_raw)) == (observed["calicoPins"], observed["builtinClusterRoleRulesSha256"]),
            "inherited RBAC drift after Stage 1 create")
    check_window(end)
    write_json(applied_path, {"identity": observed["before"], "objects": grants, "observedAtUtc": utc(utcnow()),
                              "decisionSha256": bindings["authorization"]["sha256"],
                              "planSha256": doc["planSha256"], "independentReadbackPending": True, **FLAGS})


def approved_request(doc, role, name):
    require(doc.get("kind") == "CertificateSigningRequest" and doc.get("apiVersion") == "certificates.k8s.io/v1", "live CSR schema mismatch")
    meta = metadata(doc, name)
    require(all(doc["spec"].get(key) == value for key, value in role["spec"].items())
            and doc["spec"].get("username") == ADMIN and doc["spec"].get("groups") == GROUPS, "live CSR request or creator mismatch")
    return meta


def certificate_details(cert, ca, role, binding, approved_at):
    require(cert_subject(cert) == "subject=CN=" + PRINCIPALS[role], "issued certificate CN or organization mismatch")
    spki = public_spki(openssl(["x509", "-noout", "-pubkey"], cert))
    eku = openssl(["x509", "-noout", "-ext", "extendedKeyUsage"], cert).decode().splitlines()
    require(sha(spki) == binding["publicKeySpkiDerSha256"] and len(eku) == 2 and eku[1].strip() == "TLS Web Client Authentication",
            "issued certificate public key or client-only EKU mismatch")
    start, finish = require_active_cert(cert)
    signed_at = start + timedelta(seconds=CERTIFICATE_LIFETIME - EXPIRATION_SECONDS)
    require((finish - start).total_seconds() == CERTIFICATE_LIFETIME
            and approved_at - timedelta(seconds=2) <= signed_at <= utcnow() + timedelta(seconds=2), "issued certificate validity or signer backdate mismatch")
    with tempfile.TemporaryFile() as ca_fd, tempfile.TemporaryFile() as cert_fd:
        ca_fd.write(ca)
        ca_fd.seek(0)
        cert_fd.write(cert)
        cert_fd.seek(0)
        command(["/usr/bin/openssl", "verify", "-purpose", "sslclient", "-CAfile", f"/proc/self/fd/{ca_fd.fileno()}",
                 "-no-CApath", "-no-CAstore", f"/proc/self/fd/{cert_fd.fileno()}"],
                label="issued certificate not signed by pinned CA", fds=(ca_fd.fileno(), cert_fd.fileno()))
    return {"notBeforeUtc": utc(start), "notAfterUtc": utc(finish), "credentialPublicIdentitySha256": cert_sha(cert)}


def native_config(ca, principal, cert, key):
    return {"apiVersion": "v1", "kind": "Config", "current-context": f"{principal}@node1",
            "clusters": [{"name": "node1", "cluster": {"server": SERVER, "certificate-authority-data": b64(ca)}}],
            "contexts": [{"name": f"{principal}@node1", "context": {"user": principal, "cluster": "node1"}}],
            "users": [{"name": principal, "user": {"client-certificate-data": b64(cert), "client-key-data": b64(key)}}]}


def execute_op_certs(directory, *, root=ROOT):
    directory = repo_path(directory, root)
    doc, inputs, _, end, signed_bindings = verify_authorization(directory, OP_CERTS, root)
    validate_op_scope(doc)
    custody = custody_dir(doc["custodyDirectory"], root)
    observer_custody = custody_dir(doc["observerCustodyDirectory"], root, fresh=True)
    require(observer_custody != custody, "observer custody directory must be separate from issuance custody")
    readback = directory / "issuance-readback.json"
    require(not readback.exists() and not readback.is_symlink(), "existing operational issuance receipt blocks replay")
    requests = {}
    for role in ROLES:
        key, pem, raw = read_csr_material(custody, role)
        require(inspect_request(role, key, pem, raw) == doc["requests"][role], "operational CSR custody artifact digest mismatch")
        require(all(not (custody / f"{role}.{suffix}").exists() and not (custody / f"{role}.{suffix}").is_symlink()
                    for suffix in ("crt.pem", "kubeconfig")), "existing operational certificate custody blocks replay")
        requests[role] = (key, raw)
    admin = NativeClient(ADMIN_CONFIG)
    check_window(end)
    observed = execution_target(doc, inputs, admin, root)
    results = {}
    for role, (key, raw) in requests.items():
        name = CSR_NAMES[role]
        endpoint = f"{CSR_RESOURCE}/{name}"
        request_doc = object_json(raw)
        check_window(end)
        require(admin.get(endpoint, optional=True) is None, "operation CSR name collision")
        check_window(end)
        created = object_json(admin.run(doc["operations"]["create"], raw, label="create-only operational CSR failed", end=end))
        created_meta = approved_request(created, request_doc, name)
        current = admin.get(endpoint)
        current_meta = approved_request(current, request_doc, name)
        require(created_meta == current_meta and not current.get("status"), "operational CSR changed before approval")
        approved_at = utcnow()
        current["status"] = {"conditions": [{"type": "Approved", "status": "True", "reason": "AdministratorExactDecision",
                                           "message": OP_CERTS, "lastUpdateTime": utc(approved_at), "lastTransitionTime": utc(approved_at)}]}
        check_window(end)
        approval_argv = [arg.replace("{csrName}", name) for arg in doc["operations"]["approval"]]
        approved = object_json(admin.run(approval_argv, candidate.encoded(current),
                                         label="UID and resourceVersion-pinned operational CSR approval failed", end=end))
        require(approved_request(approved, request_doc, name)["uid"] == current_meta["uid"], "approved operational CSR UID mismatch")
        certificate = None
        deadline = min(end, utcnow() + timedelta(seconds=40))
        while utcnow() < deadline:
            current = admin.get(endpoint)
            require(approved_request(current, request_doc, name)["uid"] == current_meta["uid"], "operational CSR UID drift")
            status = current.get("status", {})
            conditions = {condition["type"]: condition["status"] for condition in status.get("conditions", [])}
            require(conditions == {"Approved": "True"}, "operational CSR approval readback mismatch")
            if status.get("certificate"):
                certificate = unb64(status["certificate"])
                break
            time.sleep(1)
        require(certificate, "timed out waiting for operational certificate")
        details = certificate_details(certificate, admin.ca, role, doc["requests"][role], approved_at)
        destination = custody
        if role == "observer":
            observer_custody.mkdir(mode=0o700)
            (custody / "observer.key.pem").rename(observer_custody / "observer.key.pem")
            destination = observer_custody
        temp = destination / f"{role}.kubeconfig"
        write(destination / f"{role}.crt.pem", certificate, 0o600)
        write_json(temp, native_config(admin.ca, PRINCIPALS[role], certificate, key), 0o600)
        client = NativeClient(temp, principal=PRINCIPALS[role])
        check_window(end)
        actor = client.whoami()
        require(actor["credentialPublicIdentitySha256"] == details["credentialPublicIdentitySha256"], "issued credential live identity mismatch")
        results[role] = {**actor, **details, "csrName": name, "csrUid": current_meta["uid"],
                         **{key: doc["requests"][role][key] for key in ("csrPemSha256", "requestJsonSha256", "publicKeySpkiDerSha256")}}
    require(identity(admin) == observed["before"], "native target or Administrator drift after issuance")
    inventory = binding_inventory(admin)
    require(inventory == observed["rbacInventory"], "operational issuance changed staging bindings")
    verify_no_unexpected_csrs(csr_inventory(admin), CSR_NAMES.values(), utcnow())
    observed_at = utcnow()
    require(observed_at < end, "authorization window expired during execution")
    write_json(readback, {"kind": "s414-operational-certificates-issued-v1", "decisionId": OP_CERTS,
                          "clusterUid": CLUSTER_UID, "caSha256": CA_SHA, "certificates": results,
                          "observedAtUtc": utc(observed_at), "signedDecision": signed_bindings, "applicationPrincipalIssued": False,
                          "applicationPrincipalBound": False, **FLAGS})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    observe = commands.add_parser("observe-target", help="Collect only native read-only target and inventory evidence")
    observe.add_argument("--output", type=Path, required=True)
    observe.add_argument("--operational-issuance", type=Path, help="Retained issuance receipt if the three operational certificates are already active")
    stage1 = commands.add_parser("prepare-stage1-draft")
    op_certs = commands.add_parser("prepare-op-certs-draft")
    for sub in (stage1, op_certs):
        sub.add_argument("--inputs", type=Path, required=True)
        sub.add_argument("--output", type=Path, required=True)
    custody = Path.home() / ".config/hexalith-staging-foundation" / OP_CERTS
    op_certs.add_argument("--custody-dir", type=Path, default=custody)
    op_certs.add_argument("--reuse-custody", action="store_true", help="reuse an existing, unissued set of exactly three requests")
    op_certs.add_argument("--observer-custody-dir", type=Path, help="separate external location for the observer private key and issued kubeconfig")
    for name in ("execute-op-certs", "execute-stage1", "readback-stage1"):
        sub = commands.add_parser(name)
        sub.add_argument("--decision-dir", type=Path, required=True)
        if name == "readback-stage1":
            sub.add_argument("--observer-kubeconfig", type=Path, required=True, help="independently held operational observer configuration")
    args = parser.parse_args(argv)
    try:
        if args.operation == "observe-target":
            print(observe_target(args.output, args.operational_issuance))
        elif args.operation == "prepare-stage1-draft":
            print(prepare_stage1(args.inputs, args.output)["planSha256"])
        elif args.operation == "prepare-op-certs-draft":
            prepare_op_certs(args.inputs, args.output, args.custody_dir, reuse=args.reuse_custody,
                             observer_custody=args.observer_custody_dir)
        elif args.operation == "execute-op-certs":
            execute_op_certs(args.decision_dir)
        else:
            execute_stage1(args.decision_dir, getattr(args, "observer_kubeconfig", None), readback=args.operation == "readback-stage1")
        return 0
    except Refusal as error:
        print(f"refused: {error}", file=sys.stderr)
    except candidate.ERROR as error:
        # The candidate validates a locally retained, public input schema.
        for problem in error.problems:
            print(f"refused: {problem}", file=sys.stderr)
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        print("refused: missing, malformed or unreadable local artifact or native response", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
