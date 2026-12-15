"""One fixed loopback endpoint. Bootstrap and independent checks run in separate containers."""
import hashlib
import http.client
import json
from pathlib import Path
import ssl
import sys

ROOT = Path("/lab")
USER = "lab-independent-administrator"
GROUP = "rbac.authorization.k8s.io"
RBAC = "/apis/" + GROUP + "/v1/"
TLS = ssl.create_default_context(cafile=str(ROOT / "ca.crt"))
TLS.load_cert_chain(ROOT / "client.crt", ROOT / "client.key")


def call(path, body=None, status=200):
    connection = http.client.HTTPSConnection("127.0.0.1", 6443, context=TLS, timeout=4)
    try:
        connection.request("GET" if body is None else "POST", path,
                           None if body is None else json.dumps(body), {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != status:
            raise RuntimeError(f"unexpected status {response.status}")
        return json.loads(response.read())
    finally:
        connection.close()


if sys.argv[1] == "bootstrap":
    binding = call(RBAC + "clusterrolebindings", {
        "apiVersion": GROUP + "/v1", "kind": "ClusterRoleBinding", "metadata": {"name": USER},
        "roleRef": {"apiGroup": GROUP, "kind": "ClusterRole", "name": "cluster-admin"},
        "subjects": [{"apiGroup": GROUP, "kind": "User", "name": USER}],
    }, 201)
    print(json.dumps({"bindingUid": binding["metadata"]["uid"]}))
elif sys.argv[1] == "unavailable":
    try:
        call(RBAC + "clusterroles/lab-control")
    except ConnectionRefusedError:
        print(json.dumps({"independentAdmin": "connection-refused"}))
    else:
        raise RuntimeError("API unexpectedly reachable")
elif sys.argv[1] == "verify":
    response = call("/apis/authentication.k8s.io/v1/selfsubjectreviews",
                    {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"}, 201)
    identity = response["status"]["userInfo"]
    fingerprint = hashlib.sha256(ssl.PEM_cert_to_DER_cert((ROOT / "client.crt").read_text())).hexdigest()
    if (identity["username"] != USER or identity["groups"] != ["system:authenticated"]
            or identity["extra"]["authentication.kubernetes.io/credential-id"] != ["X509SHA256=" + fingerprint]):
        raise RuntimeError("independent identity mismatch")
    role = call(RBAC + "clusterroles/lab-control")
    binding = call(RBAC + "clusterrolebindings/" + USER)
    if (binding["roleRef"] != {"apiGroup": GROUP, "kind": "ClusterRole", "name": "cluster-admin"}
            or binding["subjects"] != [{"apiGroup": GROUP, "kind": "User", "name": USER}]
            or role["metadata"]["name"] != "lab-control"):
        raise RuntimeError("protected control objects changed")
    print(json.dumps({"independentAdmin": "verified", "bootstrapGroupAbsent": True,
                      "bindingUid": binding["metadata"]["uid"], "roleUid": role["metadata"]["uid"],
                      "rulesSha256": hashlib.sha256(json.dumps(role["rules"], sort_keys=True).encode()).hexdigest()}))
else:
    raise RuntimeError("unsupported operation")
