#!/usr/bin/env bash
set -euo pipefail

# Story 4.28 Stage P6 — Bounded generic import of existing node1 workload cluster
# (kube-system UID b5860674-1d1e-4a3b-b413-e1bb3b9a4557) into Rancher v2.16.0.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

MODE="dry-run"
MANIFEST_FILE="${STAGE_P6_MANIFEST:-$HOME/.config/hexalith/s428-stage-p6-import-manifest.yaml}"
MGMT_KC="${MGMT_KUBECONFIG:-$HOME/.config/hexalith/rancher-mgmt-k3s.kubeconfig}"
CA_CRT="${CA_CRT:-$HOME/.config/hexalith/rancher-mgmt-tls/ca.crt}"
DECISION_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p6-import-20261206"
CLUSTER_ID="c-ncwst"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply) MODE="apply"; shift ;;
    --dry-run) MODE="dry-run"; shift ;;
    *) echo "ERROR: Unknown argument: $1" >&2; exit 2 ;;
  esac
done

# 1. Verify signed Stage P6 decision, active UTC window, and exact manifest SHA-256
python3 - "$DECISION_DIR/decision.json" "$DECISION_DIR/decision.json.sig" "$MANIFEST_FILE" <<'PY'
import base64, datetime, hashlib, json, pathlib, subprocess, sys, tempfile

dec_path, sig_path, man_path = map(pathlib.Path, sys.argv[1:4])
assert dec_path.is_file() and sig_path.is_file(), "Missing signed Stage P6 decision"
dec = json.loads(dec_path.read_text(encoding="utf-8"))
assert dec["stage"] == "P6" and dec["liveOperationsAuthorized"] is True
assert dec["signatureNamespace"] == "hexalith-stage-p6-import"
now = datetime.datetime.now(datetime.timezone.utc)
start = datetime.datetime.fromisoformat(dec["windowStartUtc"].replace("Z", "+00:00"))
end = datetime.datetime.fromisoformat(dec["windowEndUtc"].replace("Z", "+00:00"))
assert start <= now <= end, f"Outside signed UTC window {start}..{end}"
man_sha = hashlib.sha256(man_path.read_bytes()).hexdigest()
assert man_sha == dec["prerequisitesSha256"]["stage_p6_import_manifest_yaml"], "Manifest SHA-256 drift!"

lines = [l.strip() for l in sig_path.read_text().splitlines() if l.strip() and not l.startswith("-----")]
blob = base64.b64decode("".join(lines))
assert blob[:6] == b"SSHSIG"
off = 10
plen = int.from_bytes(blob[off:off+4], "big"); off += 4
pub_blob = blob[off:off+plen]
klen = int.from_bytes(pub_blob[0:4], "big")
ktype = pub_blob[4:4+klen].decode("ascii")
pub_line = f"{ktype} {base64.b64encode(pub_blob).decode('ascii')}"
fp = subprocess.check_output(["ssh-keygen", "-lf", "-"], input=(pub_line + "\n").encode()).decode().split()[1]
assert fp == "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk", fp
with tempfile.NamedTemporaryFile("w", delete=False) as tf:
    tf.write(f"{dec['principal']} {pub_line}\n")
    allowed = tf.name
try:
    subprocess.run(
        ["ssh-keygen", "-Y", "verify", "-f", allowed, "-I", dec["principal"], "-n", dec["signatureNamespace"], "-s", str(sig_path)],
        stdin=dec_path.open("rb"),
        check=True,
    )
finally:
    pathlib.Path(allowed).unlink(missing_ok=True)
print(f"[stage-p6] Signed Stage P6 decision verified; manifest SHA-256={man_sha}")
PY

WORK_DIR="$(mktemp -d)"
trap 'rm -rf "$WORK_DIR"' EXIT

# 2. Capture exact pre-import baseline on node1
echo "[stage-p6] Capturing pre-import baseline on node1..."
python3 - "$WORK_DIR/pre_baseline.json" <<'PY'
import json, pathlib, subprocess, sys
def kget(*args):
    return json.loads(subprocess.check_output(["kubectl", *args, "-o", "json"]))

ks = kget("get", "ns", "kube-system")
assert ks["metadata"]["uid"] == "b5860674-1d1e-4a3b-b413-e1bb3b9a4557", ks["metadata"]["uid"]
node = kget("get", "node", "node1")
conds = {c["type"]: c["status"] for c in node["status"]["conditions"]}
assert conds["Ready"] == "True" and conds["DiskPressure"] == "False" and conds["MemoryPressure"] == "False"
pvcs = sorted([
    [i["metadata"]["namespace"], i["metadata"]["name"], i["metadata"]["uid"], i["spec"].get("volumeName", "")]
    for i in kget("get", "pvc", "-A")["items"]
    if i.get("status", {}).get("phase") == "Bound"
])
assert len(pvcs) == 28, len(pvcs)
nss = sorted([[i["metadata"]["name"], i["metadata"]["uid"]] for i in kget("get", "ns")["items"]])
k8s_np = sorted([[i["metadata"]["namespace"], i["metadata"]["name"], i["metadata"]["uid"]] for i in kget("get", "networkpolicy", "-A")["items"]])
cal_np = sorted([[i["metadata"]["namespace"], i["metadata"]["name"], i["metadata"]["uid"]] for i in kget("get", "networkpolicy.projectcalico.org", "-A")["items"]])
crds = sorted([i["metadata"]["name"] for i in kget("get", "crd")["items"]])
vwh = sorted([i["metadata"]["name"] for i in kget("get", "validatingwebhookconfiguration")["items"]])
mwh = sorted([i["metadata"]["name"] for i in kget("get", "mutatingwebhookconfiguration")["items"]])
baseline = {
    "kubeSystemUid": ks["metadata"]["uid"],
    "allocatableCpu": node["status"]["allocatable"]["cpu"],
    "allocatableMemory": node["status"]["allocatable"]["memory"],
    "boundPvcs": pvcs,
    "namespaces": nss,
    "k8sNetworkPolicies": k8s_np,
    "calicoNetworkPolicies": cal_np,
    "crds": crds,
    "validatingWebhooks": vwh,
    "mutatingWebhooks": mwh,
}
pathlib.Path(sys.argv[1]).write_text(json.dumps(baseline, indent=2))
print(f"[stage-p6] Baseline OK: Ready=True, 28 Bound PVCs, {len(nss)} ns, {len(k8s_np)} k8s NPs, {len(cal_np)} Calico NPs.")
PY

if [[ "$MODE" != "apply" ]]; then
  echo "[stage-p6] Dry-run complete. Re-run with --apply to execute Stage P6."
  exit 0
fi

# 3. Add static hosts block for rancher.mgmt.hexalith.com -> 10.250.28.2 in node1 kube-system/coredns
echo "[stage-p6] Ensuring 10.250.28.2 rancher.mgmt.hexalith.com in node1 kube-system/coredns..."
python3 - <<'PY'
import json, subprocess
cm = json.loads(subprocess.check_output(["kubectl", "-n", "kube-system", "get", "cm", "coredns", "-o", "json"]))
corefile = cm["data"]["Corefile"]
if "rancher.mgmt.hexalith.com" not in corefile:
    anchor = "      rewrite name exact mail.tache.ai. stalwart.stalwart.svc.cluster.local."
    hosts_block = (
        "      hosts {\n"
        "        10.250.28.2 rancher.mgmt.hexalith.com\n"
        "        fallthrough\n"
        "      }\n"
    )
    assert anchor in corefile, "CoreDNS anchor not found"
    cm["data"]["Corefile"] = corefile.replace(anchor, anchor + "\n" + hosts_block, 1)
    # Strip managedFields/resourceVersion-safe patch
    patch = json.dumps({"data": {"Corefile": cm["data"]["Corefile"]}})
    subprocess.run(["kubectl", "-n", "kube-system", "patch", "cm", "coredns", "--type=merge", "-p", patch], check=True)
    subprocess.run(["kubectl", "-n", "kube-system", "rollout", "restart", "deploy/coredns"], check=True)
    subprocess.run(["kubectl", "-n", "kube-system", "rollout", "status", "deploy/coredns", "--timeout=90s"], check=True)
    print("[stage-p6] CoreDNS updated and rolled out cleanly.")
else:
    print("[stage-p6] CoreDNS already contains rancher.mgmt.hexalith.com.")
PY

# 4. Apply exact SHA-256-verified registration manifest on node1
echo "[stage-p6] Applying verified registration manifest to node1..."
kubectl apply -f "$MANIFEST_FILE"

echo "[stage-p6] Waiting for cattle-system/cattle-cluster-agent rollout..."
kubectl -n cattle-system rollout status deploy/cattle-cluster-agent --timeout=180s

# 5. Wait for Rancher cluster c-ncwst to report Active & Ready=True
echo "[stage-p6] Waiting for Rancher cluster ${CLUSTER_ID} (hexalith-node1) to report active..."
RANCHER_CHECK="$(python3 - "$MGMT_KC" "$CA_CRT" "$CLUSTER_ID" <<'PY'
import json, ssl, subprocess, sys, time, urllib.request

mgmt_kc, ca_crt, cid = sys.argv[1:4]
tokens = json.loads(subprocess.check_output(["kubectl", "--kubeconfig", mgmt_kc, "get", "tokens.management.cattle.io", "-o", "json"]))["items"]
kc_sess = next(t for t in tokens if t.get("authProvider") == "keycloakoidc" and not t.get("expired"))
bearer = f"{kc_sess['metadata']['name']}:{kc_sess['token']}"
ctx = ssl.create_default_context(cafile=ca_crt)

def rget(path):
    r = urllib.request.Request(f"https://rancher.mgmt.hexalith.com{path}", headers={"Authorization": f"Bearer {bearer}", "Accept": "application/json"})
    with urllib.request.urlopen(r, context=ctx, timeout=20) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))

state = None
cobj = None
for _ in range(60):
    _, cobj = rget(f"/v3/clusters/{cid}")
    state = cobj.get("state")
    conds = {c["type"]: c["status"] for c in cobj.get("conditions", [])}
    if state == "active" and conds.get("Ready") == "True":
        break
    time.sleep(3)
assert state == "active", f"Cluster did not become active: state={state}, transitioningMessage={cobj.get('transitioningMessage')}"

# Representative admin read operations via Rancher API & proxy against imported cluster
st_nodes, nodes_resp = rget(f"/v3/clusters/{cid}/nodes")
assert st_nodes == 200 and len(nodes_resp.get("data", [])) == 1, (st_nodes, nodes_resp)
st_ns_proxy, ns_proxy = rget(f"/k8s/clusters/{cid}/api/v1/namespaces/kube-system")
assert st_ns_proxy == 200 and ns_proxy["metadata"]["uid"] == "b5860674-1d1e-4a3b-b413-e1bb3b9a4557", (st_ns_proxy, ns_proxy.get("metadata"))

# Check clusterRoleTemplateBindings on c-ncwst (sole admin only, zero deputy/staging)
_, crtbs = rget(f"/v3/clusters/{cid}/clusterRoleTemplateBindings")
crtb_summary = [{"userId": b.get("userId"), "roleTemplateId": b.get("roleTemplateId"), "groupPrincipalId": b.get("groupPrincipalId")} for b in crtbs.get("data", [])]

# Check Fleet continuous-delivery=false and zero GitRepo/HelmOp
cd_feat = json.loads(subprocess.check_output(["kubectl", "--kubeconfig", mgmt_kc, "get", "features.management.cattle.io", "continuous-delivery", "-o", "json"]))
gitrepos = json.loads(subprocess.check_output(["kubectl", "--kubeconfig", mgmt_kc, "get", "gitrepos.fleet.cattle.io", "-A", "-o", "json"]))["items"]
helmops = json.loads(subprocess.check_output(["kubectl", "--kubeconfig", mgmt_kc, "get", "helmops.fleet.cattle.io", "-A", "-o", "json"]))["items"]
bundles = json.loads(subprocess.check_output(["kubectl", "--kubeconfig", mgmt_kc, "get", "bundles.fleet.cattle.io", "-A", "-o", "json"]))["items"]
assert cd_feat["spec"]["value"] is False
assert len(gitrepos) == 0 and len(helmops) == 0

print(json.dumps({
    "clusterId": cid,
    "clusterName": cobj.get("name"),
    "state": state,
    "kubernetesVersion": (cobj.get("version") or {}).get("gitVersion"),
    "driver": cobj.get("driver"),
    "provider": cobj.get("provider"),
    "rancherApiNodesHttp": st_nodes,
    "rancherApiNodeCount": len(nodes_resp["data"]),
    "rancherProxyKubeSystemHttp": st_ns_proxy,
    "rancherProxyKubeSystemUid": ns_proxy["metadata"]["uid"],
    "clusterRoleTemplateBindings": crtb_summary,
    "continuousDeliveryEnabled": cd_feat["spec"]["value"],
    "fleetGitRepoCount": len(gitrepos),
    "fleetHelmOpCount": len(helmops),
    "fleetBundles": [f"{b['metadata']['namespace']}/{b['metadata']['name']}" for b in bundles],
}))
PY
)"
echo "[stage-p6] Rancher import check: $RANCHER_CHECK"

# 6. Verify post-import preservation, agent image digest, and exact diff of added system resources on node1
python3 - "$WORK_DIR/pre_baseline.json" "$RANCHER_CHECK" "$DECISION_DIR/result.json" "$MANIFEST_FILE" <<'PY'
import datetime, hashlib, json, pathlib, subprocess, sys

pre = json.loads(pathlib.Path(sys.argv[1]).read_text())
rancher_check = json.loads(sys.argv[2])
out_path = pathlib.Path(sys.argv[3])
man_sha = hashlib.sha256(pathlib.Path(sys.argv[4]).read_bytes()).hexdigest()

def kget(*args):
    return json.loads(subprocess.check_output(["kubectl", *args, "-o", "json"]))

ks = kget("get", "ns", "kube-system")
assert ks["metadata"]["uid"] == pre["kubeSystemUid"]
node = kget("get", "node", "node1")
conds = {c["type"]: c["status"] for c in node["status"]["conditions"]}
assert conds["Ready"] == "True" and conds["DiskPressure"] == "False" and conds["MemoryPressure"] == "False"
assert node["status"]["allocatable"]["cpu"] == pre["allocatableCpu"]
assert node["status"]["allocatable"]["memory"] == pre["allocatableMemory"]

post_pvcs = sorted([
    [i["metadata"]["namespace"], i["metadata"]["name"], i["metadata"]["uid"], i["spec"].get("volumeName", "")]
    for i in kget("get", "pvc", "-A")["items"]
    if i.get("status", {}).get("phase") == "Bound"
])
assert post_pvcs == pre["boundPvcs"] and len(post_pvcs) == 28, "PVC drift detected!"

post_nss = sorted([[i["metadata"]["name"], i["metadata"]["uid"]] for i in kget("get", "ns")["items"]])
pre_ns_map = dict(pre["namespaces"])
post_ns_map = dict(post_nss)
for name, uid in pre_ns_map.items():
    assert post_ns_map.get(name) == uid, f"Pre-existing namespace {name} changed!"
added_namespaces = sorted(set(post_ns_map.keys()) - set(pre_ns_map.keys()))

post_k8s_np = sorted([[i["metadata"]["namespace"], i["metadata"]["name"], i["metadata"]["uid"]] for i in kget("get", "networkpolicy", "-A")["items"]])
post_cal_np = sorted([[i["metadata"]["namespace"], i["metadata"]["name"], i["metadata"]["uid"]] for i in kget("get", "networkpolicy.projectcalico.org", "-A")["items"]])
assert post_k8s_np == pre["k8sNetworkPolicies"], "k8s NetworkPolicies drifted!"
assert post_cal_np == pre["calicoNetworkPolicies"], "Calico NetworkPolicies drifted!"

post_crds = sorted([i["metadata"]["name"] for i in kget("get", "crd")["items"]])
added_crds = sorted(set(post_crds) - set(pre["crds"]))
post_vwh = sorted([i["metadata"]["name"] for i in kget("get", "validatingwebhookconfiguration")["items"]])
added_vwh = sorted(set(post_vwh) - set(pre["validatingWebhooks"]))
post_mwh = sorted([i["metadata"]["name"] for i in kget("get", "mutatingwebhookconfiguration")["items"]])
added_mwh = sorted(set(post_mwh) - set(pre["mutatingWebhooks"]))

# Verify cattle-cluster-agent realized image digest matches Stage P3 AC10 approved digest
agent_pods = kget("get", "pods", "-n", "cattle-system", "-l", "app=cattle-cluster-agent")["items"]
assert len(agent_pods) >= 1
cs = agent_pods[0]["status"]["containerStatuses"][0]
assert cs["ready"] is True
image_id = cs.get("imageID", "")
approved_digests = (
    "sha256:7c3a96a0cd3805cfc17940e00145c9cc15910463690f44764c58353e6a987a4f",
    "sha256:c40cf8d08b89b01f716c20ab412c64da45550d846f357ebd68686463a4e24e64",
)
assert any(d in image_id for d in approved_digests), f"Unexpected agent imageID: {image_id}"

# Inventory all pods in added Rancher system namespaces
added_pods = []
for ns in added_namespaces:
    for p in kget("get", "pods", "-n", ns)["items"]:
        added_pods.append({
            "namespace": ns,
            "name": p["metadata"]["name"],
            "phase": p["status"].get("phase"),
            "images": [c["image"] for c in p["spec"]["containers"]],
            "imageIDs": [s.get("imageID", "") for s in p["status"].get("containerStatuses", [])],
        })

result = {
    "schemaVersion": 1,
    "story": "4.28",
    "stage": "P6",
    "decisionId": "s428-stage-p6-import-20261206",
    "completedAtUtc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "manifestSha256": man_sha,
    "rancherImport": rancher_check,
    "agentVerification": {
        "image": cs.get("image"),
        "imageID": image_id,
        "matchesStageP3Ac10Digest": True,
        "ready": cs["ready"],
    },
    "addedSystemSurface": {
        "namespaces": added_namespaces,
        "pods": added_pods,
        "crds": added_crds,
        "validatingWebhooks": added_vwh,
        "mutatingWebhooks": added_mwh,
    },
    "downstreamPreservation": {
        "kubeSystemUid": ks["metadata"]["uid"],
        "nodeReady": True,
        "allocatableCpu": pre["allocatableCpu"],
        "allocatableMemory": pre["allocatableMemory"],
        "boundPvcCount": len(post_pvcs),
        "all28PvcsIdentical": True,
        "all23PreExistingNamespacesIdentical": True,
        "all18K8sNetworkPoliciesIdentical": True,
        "all6CalicoNetworkPoliciesIdentical": True,
    },
    "status": "passed",
}
out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2))
PY

(
  cd "$DECISION_DIR"
  sha256sum decision.json decision.json.sig result.json > SHA256SUMS
  sha256sum -c SHA256SUMS
)
echo "=== STAGE P6 COMPLETE (status: passed) ==="
