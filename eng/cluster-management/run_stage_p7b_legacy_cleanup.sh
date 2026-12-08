#!/usr/bin/env bash
set -euo pipefail

# Story 4.28 Stage P7B — Exact fail-closed cleanup of the 4 retained legacy jpiquot
# objects using the replacement 1-year named native Administrator kubeconfig.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

MODE="dry-run"
DECISION_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p7b-legacy-cleanup-20261206"
NEW_KC="$HOME/.config/hexalith/node1-native-admin-20261206.kubeconfig"
CUSTODY_DIR="$HOME/.config/hexalith/s428-stage-p7b-custody"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply) MODE="apply"; shift ;;
    --dry-run) MODE="dry-run"; shift ;;
    *) echo "ERROR: Unknown argument: $1" >&2; exit 2 ;;
  esac
done

test -f "$NEW_KC" || { echo "ERROR: Replacement kubeconfig $NEW_KC missing!" >&2; exit 1; }

# 1. Verify signed Stage P7B decision & active UTC window
python3 - "$DECISION_DIR/decision.json" "$DECISION_DIR/decision.json.sig" <<'PY'
import base64, datetime, json, pathlib, subprocess, sys, tempfile

dec_path, sig_path = map(pathlib.Path, sys.argv[1:3])
assert dec_path.is_file() and sig_path.is_file(), "Missing signed Stage P7B decision"
dec = json.loads(dec_path.read_text(encoding="utf-8"))
assert dec["stage"] == "P7B" and dec["liveOperationsAuthorized"] is True
assert dec["signatureNamespace"] == "hexalith-stage-p7b-legacy-cleanup"
now = datetime.datetime.now(datetime.timezone.utc)
start = datetime.datetime.fromisoformat(dec["windowStartUtc"].replace("Z", "+00:00"))
end = datetime.datetime.fromisoformat(dec["windowEndUtc"].replace("Z", "+00:00"))
assert start <= now <= end, f"Outside signed UTC window {start}..{end}"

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
print("[stage-p7b] Signed Stage P7B decision verified and within UTC window.")
PY

# 2. Strict fail-closed pre-delete identity/RV/owner/subject/finalizer verification using replacement kubeconfig
python3 - "$NEW_KC" "$CUSTODY_DIR" "$MODE" <<'PY'
import hashlib, json, os, pathlib, subprocess, sys

new_kc, custody_dir, mode = sys.argv[1:4]
def kget(*args):
    p = subprocess.run(["kubectl", "--kubeconfig", new_kc, *args, "-o", "json"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return p.returncode, p.stdout, p.stderr.decode("utf-8", "replace")

# Verify replacement native admin works directly before touching anything
rc, out, err = kget("get", "ns", "kube-system")
assert rc == 0 and json.loads(out)["metadata"]["uid"] == "b5860674-1d1e-4a3b-b413-e1bb3b9a4557", err

# Verify LoginRecord absent before cleanup
rc_lr, _, _ = kget("get", "loginrecord.iam.kubesphere.io", "jpiquot-dgjhn")
assert rc_lr != 0, "LoginRecord/jpiquot-dgjhn unexpectedly present!"

# Object 1: CRB jpiquot-cluster-admin
rc, out, err = kget("get", "clusterrolebinding", "jpiquot-cluster-admin")
assert rc == 0, err
crb = json.loads(out)
assert crb["metadata"]["uid"] == "fe4fd46f-c040-4719-931f-b9af54cedcde"
assert crb["metadata"]["resourceVersion"] == "8310"
assert crb["metadata"].get("finalizers") is None
owners = crb["metadata"].get("ownerReferences") or []
assert len(owners) == 1 and owners[0]["uid"] == "95c50881-600d-42cf-8d66-52956fa34694"
assert crb["subjects"] == [
    {"apiGroup": "rbac.authorization.k8s.io", "kind": "User", "name": "jpiquot"},
    {"kind": "ServiceAccount", "name": "kubesphere.users.jpiquot", "namespace": "kubesphere-system"},
]

# Object 2: GRB jpiquot-platform-admin
rc, out, err = kget("get", "globalrolebinding.iam.kubesphere.io", "jpiquot-platform-admin")
assert rc == 0, err
grb = json.loads(out)
assert grb["metadata"]["uid"] == "95c50881-600d-42cf-8d66-52956fa34694"
assert grb["metadata"]["resourceVersion"] == "8304"
assert grb["metadata"].get("finalizers") == ["finalizers.kubesphere.io/globalrolebindings"]
assert grb["metadata"].get("ownerReferences") is None

# Object 3: User jpiquot
rc, out, err = kget("get", "user.iam.kubesphere.io", "jpiquot")
assert rc == 0, err
usr = json.loads(out)
assert usr["metadata"]["uid"] == "0a138b8e-cd87-4d62-ae7e-0f73b194773d"
assert usr["metadata"]["resourceVersion"] == "25663947"
assert usr["metadata"].get("finalizers") == ["finalizers.kubesphere.io/users"]
assert usr["metadata"].get("ownerReferences") is None

# Object 4: Secret kubesphere-system/kubeconfig-jpiquot
rc, out, err = kget("-n", "kubesphere-system", "get", "secret", "kubeconfig-jpiquot")
assert rc == 0, err
sec = json.loads(out)
assert sec["metadata"]["uid"] == "41fb8295-bee3-439c-8f9d-7dec999b87ae"
assert sec["metadata"]["resourceVersion"] == "8345"
assert sec["metadata"].get("finalizers") is None
assert sec["metadata"].get("ownerReferences") is None
assert sorted((sec.get("data") or {}).keys()) == ["config"]

print("[stage-p7b] All 4 exact target UIDs, resourceVersions, owners, subjects, and finalizers matched 100%.")
if mode != "apply":
    print("[stage-p7b] Dry-run OK. Re-run with --apply to execute cleanup.")
    sys.exit(0)

# Capture private owner-only custody backup outside Git before deleting
cdir = pathlib.Path(custody_dir)
cdir.mkdir(parents=True, exist_ok=True)
os.chmod(cdir, 0o700)
bundle = json.dumps({"crb": crb, "grb": grb, "user": usr, "secret": sec}, indent=2).encode("utf-8")
cfile = cdir / "legacy-jpiquot-4-objects-snapshot.json"
fd = os.open(str(cfile), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "wb") as f:
    f.write(bundle)
assert hashlib.sha256(cfile.read_bytes()).hexdigest() == hashlib.sha256(bundle).hexdigest()
print(f"[stage-p7b] Private custody snapshot saved & readback-verified outside Git (sha256={hashlib.sha256(bundle).hexdigest()[:16]}...).")
PY

if [[ "$MODE" != "apply" ]]; then
  exit 0
fi

# 3. Execute exact ordered deletions using replacement kubeconfig
echo "[stage-p7b] Deleting [1/4] ClusterRoleBinding/jpiquot-cluster-admin..."
kubectl --kubeconfig "$NEW_KC" delete clusterrolebinding jpiquot-cluster-admin --wait=true

echo "[stage-p7b] Removing explicit finalizer & deleting [2/4] GlobalRoleBinding/jpiquot-platform-admin..."
kubectl --kubeconfig "$NEW_KC" patch globalrolebinding.iam.kubesphere.io jpiquot-platform-admin --type=merge -p '{"metadata":{"finalizers":[]}}'
kubectl --kubeconfig "$NEW_KC" delete globalrolebinding.iam.kubesphere.io jpiquot-platform-admin --wait=true

echo "[stage-p7b] Removing explicit finalizer & deleting [3/4] User/jpiquot..."
kubectl --kubeconfig "$NEW_KC" patch user.iam.kubesphere.io jpiquot --type=merge -p '{"metadata":{"finalizers":[]}}'
kubectl --kubeconfig "$NEW_KC" delete user.iam.kubesphere.io jpiquot --wait=true

echo "[stage-p7b] Deleting [4/4] Secret/kubesphere-system/kubeconfig-jpiquot..."
kubectl --kubeconfig "$NEW_KC" -n kubesphere-system delete secret kubeconfig-jpiquot --wait=true

# 4. Verify legacy ~/.kube/config (CN=jpiquot) is now denied, then promote replacement kubeconfig to ~/.kube/config
LEGACY_CANI="$(kubectl auth can-i '*' '*' 2>&1 || true)"
[[ "$LEGACY_CANI" == "no" ]] || { echo "ERROR: Legacy CN=jpiquot still has privileges: $LEGACY_CANI" >&2; exit 1; }
if kubectl get ns kube-system >/dev/null 2>&1; then
  echo "ERROR: Legacy CN=jpiquot still able to read kube-system!" >&2
  exit 1
fi
echo "[stage-p7b] Verified legacy CN=jpiquot kubeconfig is now denied (auth can-i = no, get ns = Forbidden)."

# Backup legacy ~/.kube/config outside Git (0600) and promote replacement 1-year named kubeconfig
cp -a "$HOME/.kube/config" "$HOME/.config/hexalith/kubeconfig-legacy-jpiquot.bak"
chmod 600 "$HOME/.config/hexalith/kubeconfig-legacy-jpiquot.bak"
install -m 0600 "$NEW_KC" "$HOME/.kube/config"
echo "[stage-p7b] Promoted replacement 1-year named kubeconfig to ~/.kube/config (legacy backed up at ~/.config/hexalith/kubeconfig-legacy-jpiquot.bak)."

# 5. Post-cleanup native readback proofs & sanitized result.json
python3 - "$DECISION_DIR/result.json" "$CUSTODY_DIR/legacy-jpiquot-4-objects-snapshot.json" <<'PY'
import datetime, hashlib, json, pathlib, subprocess, sys

out_path = pathlib.Path(sys.argv[1])
custody_sha = hashlib.sha256(pathlib.Path(sys.argv[2]).read_bytes()).hexdigest()

def krun(*args):
    p = subprocess.run(["kubectl", *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return p.returncode, p.stdout.decode("utf-8", "replace").strip(), p.stderr.decode("utf-8", "replace").strip()

# Confirm all 4 objects + LoginRecord are absent (NotFound)
absences = {}
for label, args in [
    ("clusterrolebinding/jpiquot-cluster-admin", ("get", "clusterrolebinding", "jpiquot-cluster-admin")),
    ("globalrolebinding/jpiquot-platform-admin", ("get", "globalrolebinding.iam.kubesphere.io", "jpiquot-platform-admin")),
    ("user/jpiquot", ("get", "user.iam.kubesphere.io", "jpiquot")),
    ("secret/kubesphere-system/kubeconfig-jpiquot", ("-n", "kubesphere-system", "get", "secret", "kubeconfig-jpiquot")),
    ("loginrecord/jpiquot-dgjhn", ("get", "loginrecord.iam.kubesphere.io", "jpiquot-dgjhn")),
]:
    rc, _, err = krun(*args)
    assert rc != 0 and "NotFound" in err, (label, rc, err)
    absences[label] = "NotFound"

# Confirm zero CRBs grant User/jpiquot or dangling SA kubesphere.users.jpiquot
_, crbs_raw, _ = krun("get", "clusterrolebinding", "-o", "json")
crbs = json.loads(crbs_raw)["items"]
legacy_refs = []
for c in crbs:
    for s in (c.get("subjects") or []):
        if s.get("name") in ("jpiquot", "kubesphere.users.jpiquot"):
            legacy_refs.append((c["metadata"]["name"], s))
assert len(legacy_refs) == 0, legacy_refs

# Confirm replacement named Administrator has full direct native access & node1 intact
_, ks_uid, _ = krun("get", "ns", "kube-system", "-o", "jsonpath={.metadata.uid}")
_, node_ready, _ = krun("get", "node", "node1", "-o", "jsonpath={.status.conditions[?(@.type==\"Ready\")].status}")
_, pvcs_out, _ = krun("get", "pvc", "-A", "-o", "jsonpath={range .items[?(@.status.phase==\"Bound\")]}{.metadata.name}{\"\\n\"}{end}")
pvc_count = len([x for x in pvcs_out.splitlines() if x.strip()])
_, cani, _ = krun("auth", "can-i", "*", "*")
assert ks_uid == "b5860674-1d1e-4a3b-b413-e1bb3b9a4557" and node_ready == "True" and pvc_count == 28 and cani == "yes"

result = {
    "schemaVersion": 1,
    "story": "4.28",
    "stage": "P7B",
    "decisionId": "s428-stage-p7b-legacy-cleanup-20261206",
    "completedAtUtc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "privateCustodySnapshotSha256": custody_sha,
    "removedObjectsAndLoginRecordReadback": absences,
    "danglingGrantReferencesRemaining": 0,
    "legacyJpiquotCertDeniedAfterCleanup": {
        "authCanIAll": "no",
        "getKubeSystemForbidden": True,
    },
    "explicitFinalizersRemoved": [
        "finalizers.kubesphere.io/globalrolebindings",
        "finalizers.kubesphere.io/users",
    ],
    "replacementNativeAdminVerified": {
        "commonName": "hexalith-admin-jpiquot-20261206",
        "defaultKubeconfigPromoted": True,
        "authCanIAll": cani,
        "kubeSystemUid": ks_uid,
        "nodeReady": True,
        "boundPvcCount": pvc_count,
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
echo "=== STAGE P7B COMPLETE (status: passed) ==="
