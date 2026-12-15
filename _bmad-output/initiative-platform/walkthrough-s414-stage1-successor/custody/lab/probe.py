"""Runs only inside the isolated lab network. All names, keys and grants are synthetic."""
import hashlib
import http.client
import json
from pathlib import Path
import ssl
import sys
import time

ROOT = Path("/lab")
USERS = json.loads((ROOT / "users.json").read_text())
REVIEW = "/apis/authentication.k8s.io/v1/selfsubjectreviews"
BODY = {"kind": "SelfSubjectReview", "apiVersion": "authentication.k8s.io/v1"}
RBAC = "rbac.authorization.k8s.io"
ID = "authentication.kubernetes.io/credential-id"


def request(label, path, body=None):
    tls = ssl.create_default_context(cafile=str(ROOT / "ca.crt"))
    tls.load_cert_chain(ROOT / (label + ".crt"), ROOT / (label + ".key"))
    conn = http.client.HTTPSConnection("127.0.0.1", 6443, context=tls, timeout=6)
    try:
        conn.request("GET" if body is None else "POST", path,
                     None if body is None else json.dumps(body), {"Content-Type": "application/json"})
        response = conn.getresponse()
        return response.status, response.read()
    finally:
        conn.close()


def ready():
    for _ in range(90):
        try:
            if request("admin", "/readyz")[0] == 200:
                return
        except (ConnectionError, TimeoutError):
            pass
        time.sleep(0.5)
    raise RuntimeError("API not ready")


def grant():
    # Give every synthetic identity the same harmless operation to make denial meaningful.
    for kind, fields in [
        ("ClusterRole", {"rules": [{"apiGroups": [""], "resources": ["namespaces"],
                                    "resourceNames": ["default"], "verbs": ["get"]}]}),
        ("ClusterRoleBinding", {"roleRef": {"apiGroup": RBAC, "kind": "ClusterRole", "name": "lab-control"},
                                "subjects": [{"kind": "User", "name": name, "apiGroup": RBAC}
                                             for name in sorted(set(USERS.values()))]}),
    ]:
        status, _ = request("admin", f"/apis/{RBAC}/v1/{kind.lower()}s",
                            {"kind": kind, "apiVersion": RBAC + "/v1", "metadata": {"name": "lab-control"}, **fields})
        if status != 201:
            raise RuntimeError(f"lab control grant failed: {kind} {status}")
    time.sleep(1)


phase = sys.argv[1]
ready()
version = json.loads(request("admin", "/version")[1])["gitVersion"]
if version != "v1.36.7":
    raise RuntimeError("unexpected lab version")
if phase == "baseline":
    grant()
results = {}
for label, user in USERS.items():
    sr, body = request(label, REVIEW, BODY)
    get, data = request(label, "/api/v1/namespaces/default")
    if sr == 201:
        info = json.loads(body)["status"]["userInfo"]
        fingerprint = hashlib.sha256(ssl.PEM_cert_to_DER_cert((ROOT / (label + ".crt")).read_text())).hexdigest()
        if info["username"] != user or info["extra"][ID] != ["X509SHA256=" + fingerprint]:
            raise RuntimeError("mTLS identity mismatch")
    if get == 200 and json.loads(data)["metadata"]["name"] != "default":
        raise RuntimeError("unexpected control resource")
    for code, response in ((sr, body), (get, data)):
        if code == 403:
            failure = json.loads(response)
            if failure.get("kind") != "Status" or failure.get("status") != "Failure" or failure.get("code") != code:
                raise RuntimeError("invalid error response")
            if failure.get("reason") != "Forbidden" or "lab restriction" not in failure["message"]:
                raise RuntimeError("denial did not come from the lab authorizer")
    results[label] = {"selfReview": sr, "readControl": get}
print(json.dumps(results))
