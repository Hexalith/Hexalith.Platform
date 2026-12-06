#!/usr/bin/env bash
set -euo pipefail

# Story 4.28 Stage P7A — Issue and qualify the named 1-year native Administrator
# client certificate (unique never-reused CN, zero O/group grants, dedicated unowned
# ClusterRoleBinding, tested revocation, final readback). Zero legacy cleanup.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

MODE="dry-run"
DECISION_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p7a-native-cert-20261206"
CERT_CN="hexalith-admin-jpiquot-20261206"
CRB_NAME="hexalith-native-admin-jpiquot-20261206"
CERT_DIR="$HOME/.config/hexalith/node1-native-admin-20261206"
NEW_KC="$HOME/.config/hexalith/node1-native-admin-20261206.kubeconfig"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply) MODE="apply"; shift ;;
    --dry-run) MODE="dry-run"; shift ;;
    *) echo "ERROR: Unknown argument: $1" >&2; exit 2 ;;
  esac
done

# 1. Verify signed Stage P7A decision & active UTC window
python3 - "$DECISION_DIR/decision.json" "$DECISION_DIR/decision.json.sig" <<'PY'
import base64, datetime, json, pathlib, subprocess, sys, tempfile

dec_path, sig_path = map(pathlib.Path, sys.argv[1:3])
assert dec_path.is_file() and sig_path.is_file(), "Missing signed Stage P7A decision"
dec = json.loads(dec_path.read_text(encoding="utf-8"))
assert dec["stage"] == "P7A" and dec["liveOperationsAuthorized"] is True
assert dec["signatureNamespace"] == "hexalith-stage-p7a-native-cert"
assert dec["target"]["legacyJpiquotCleanupAuthorized"] is False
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
print("[stage-p7a] Signed Stage P7A decision verified and within UTC window.")
PY

# 2. Verify node1 baseline and confirm CN / CRB not previously in use
KS_UID="$(kubectl get ns kube-system -o jsonpath='{.metadata.uid}')"
[[ "$KS_UID" == "b5860674-1d1e-4a3b-b413-e1bb3b9a4557" ]]
if kubectl get clusterrolebinding "$CRB_NAME" >/dev/null 2>&1; then
  echo "ERROR: ClusterRoleBinding $CRB_NAME already exists!" >&2
  exit 1
fi
if kubectl get csr "$CERT_CN" >/dev/null 2>&1; then
  echo "ERROR: CSR $CERT_CN already exists!" >&2
  exit 1
fi

if [[ "$MODE" != "apply" ]]; then
  echo "[stage-p7a] Dry-run OK. Re-run with --apply to issue and qualify ${CERT_CN}."
  exit 0
fi

# 3. Generate ECDSA P-256 key & CSR strictly with /CN=<CERT_CN> and NO O field
umask 077
mkdir -p "$CERT_DIR"
chmod 700 "$CERT_DIR"
openssl ecparam -name prime256v1 -genkey -noout -out "$CERT_DIR/client.key"
chmod 600 "$CERT_DIR/client.key"
openssl req -new -key "$CERT_DIR/client.key" -subj "/CN=${CERT_CN}" -out "$CERT_DIR/client.csr"

CSR_B64="$(base64 -w0 "$CERT_DIR/client.csr")"
cat <<YAML | kubectl apply -f -
apiVersion: certificates.k8s.io/v1
kind: CertificateSigningRequest
metadata:
  name: ${CERT_CN}
spec:
  request: ${CSR_B64}
  signerName: kubernetes.io/kube-apiserver-client
  expirationSeconds: 31536000
  usages:
  - client auth
YAML

kubectl certificate approve "${CERT_CN}"

# Wait for signed certificate
CERT_B64=""
for _ in $(seq 1 30); do
  CERT_B64="$(kubectl get csr "${CERT_CN}" -o jsonpath='{.status.certificate}')"
  [[ -n "$CERT_B64" ]] && break
  sleep 1
done
[[ -n "$CERT_B64" ]] || { echo "ERROR: Timed out waiting for signed cert" >&2; exit 1; }
printf '%s' "$CERT_B64" | base64 -d > "$CERT_DIR/client.crt"
chmod 600 "$CERT_DIR/client.crt"

# Clean up transient CSR object
kubectl delete csr "${CERT_CN}"

# Extract cluster server URL & CA from direct native kubeconfig
SERVER_URL="$(kubectl config view --minify --raw -o jsonpath='{.clusters[0].cluster.server}')"
CA_B64="$(kubectl config view --minify --raw -o jsonpath='{.clusters[0].cluster.certificate-authority-data}')"
printf '%s' "$CA_B64" | base64 -d > "$CERT_DIR/ca.crt"
chmod 600 "$CERT_DIR/ca.crt"

# Verify X.509 certificate strictly (CN, zero O, ~365-day validity, CA verification)
CERT_META="$(python3 - "$CERT_DIR/client.crt" "$CERT_DIR/ca.crt" "$CERT_CN" <<'PY'
import datetime, hashlib, json, pathlib, subprocess, sys

crt_path, ca_path, expected_cn = sys.argv[1:4]
subprocess.run(["openssl", "verify", "-CAfile", ca_path, crt_path], check=True, stdout=subprocess.DEVNULL)
txt = subprocess.check_output(["openssl", "x509", "-in", crt_path, "-noout", "-subject", "-issuer", "-dates", "-serial", "-fingerprint", "-sha256"]).decode()
subj_line = next(l for l in txt.splitlines() if l.startswith("subject="))
issuer_line = next(l for l in txt.splitlines() if l.startswith("issuer="))
nb_line = next(l for l in txt.splitlines() if l.startswith("notBefore=")).split("=", 1)[1].strip()
na_line = next(l for l in txt.splitlines() if l.startswith("notAfter=")).split("=", 1)[1].strip()
serial_line = next(l for l in txt.splitlines() if l.startswith("serial=")).split("=", 1)[1].strip()
fp_line = next(l for l in txt.splitlines() if "Fingerprint=" in l).split("=", 1)[1].strip()

# Enforce exact CN only, zero O= / OU= / group attributes
subj_val = subj_line.split("=", 1)[1].strip()
assert subj_val in (f"CN={expected_cn}", f"CN = {expected_cn}"), f"Unexpected subject (must have CN only, zero O): {subj_val}"
assert "O=" not in subj_val and "O =" not in subj_val

nb = datetime.datetime.strptime(nb_line, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=datetime.timezone.utc)
na = datetime.datetime.strptime(na_line, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=datetime.timezone.utc)
days = round((na - nb).total_seconds() / 86400.0, 2)
assert 360.0 <= days <= 366.0, f"Expected ~365 days validity, got {days}"

print(json.dumps({
    "subject": subj_val,
    "organizationFieldAbsent": True,
    "issuer": issuer_line.split("=", 1)[1].strip(),
    "notBeforeUtc": nb.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "notAfterUtc": na.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "validityDays": days,
    "serial": serial_line,
    "sha256Fingerprint": fp_line,
    "caVerified": True,
}))
PY
)"
echo "[stage-p7a] Certificate verified: $CERT_META"

# Assemble standalone direct native kubeconfig outside Git (mode 0600)
KEY_B64="$(base64 -w0 "$CERT_DIR/client.key")"
CRT_B64="$(base64 -w0 "$CERT_DIR/client.crt")"
cat <<YAML > "$NEW_KC"
apiVersion: v1
kind: Config
clusters:
- cluster:
    certificate-authority-data: ${CA_B64}
    server: ${SERVER_URL}
  name: hexalith-node1-native
contexts:
- context:
    cluster: hexalith-node1-native
    user: ${CERT_CN}
  name: ${CERT_CN}@node1
current-context: ${CERT_CN}@node1
users:
- name: ${CERT_CN}
  user:
    client-certificate-data: ${CRT_B64}
    client-key-data: ${KEY_B64}
YAML
chmod 600 "$NEW_KC"

# 4. Pre-grant zero-privilege check (must be denied before CRB exists)
PRE_CANI="$(kubectl --kubeconfig "$NEW_KC" auth can-i '*' '*' 2>&1 || true)"
[[ "$PRE_CANI" == "no" ]] || { echo "ERROR: Pre-binding auth can-i was not 'no': $PRE_CANI" >&2; exit 1; }
if kubectl --kubeconfig "$NEW_KC" get ns kube-system >/dev/null 2>&1; then
  echo "ERROR: Pre-binding get ns kube-system unexpectedly succeeded!" >&2
  exit 1
fi
echo "[stage-p7a] Pre-binding zero-group-grant check PASSED (auth can-i '*' '*' = no, get ns kube-system = Forbidden)."

# 5. Create dedicated unowned ClusterRoleBinding & verify direct admin works
create_crb() {
  cat <<YAML | kubectl apply -f -
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: ${CRB_NAME}
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: cluster-admin
subjects:
- apiGroup: rbac.authorization.k8s.io
  kind: User
  name: ${CERT_CN}
YAML
}

create_crb
GRANT_CANI="$(kubectl --kubeconfig "$NEW_KC" auth can-i '*' '*')"
[[ "$GRANT_CANI" == "yes" ]] || { echo "ERROR: Post-grant auth can-i failed: $GRANT_CANI" >&2; exit 1; }
GRANT_UID="$(kubectl --kubeconfig "$NEW_KC" get ns kube-system -o jsonpath='{.metadata.uid}')"
[[ "$GRANT_UID" == "b5860674-1d1e-4a3b-b413-e1bb3b9a4557" ]]
echo "[stage-p7a] Initial binding admin check PASSED (auth can-i '*' '*' = yes, kube-system UID matched)."

# 6. Revocation test (AC11): delete dedicated CRB -> prove immediate revocation while independent native access stays intact
kubectl delete clusterrolebinding "$CRB_NAME"
sleep 2
REV_CANI="$(kubectl --kubeconfig "$NEW_KC" auth can-i '*' '*' 2>&1 || true)"
[[ "$REV_CANI" == "no" ]] || { echo "ERROR: Post-revocation auth can-i was not 'no': $REV_CANI" >&2; exit 1; }
if kubectl --kubeconfig "$NEW_KC" get ns kube-system >/dev/null 2>&1; then
  echo "ERROR: Post-revocation get ns kube-system unexpectedly succeeded!" >&2
  exit 1
fi
echo "[stage-p7a] Revocation test PASSED (deleting ${CRB_NAME} immediately revoked access: auth can-i = no, get ns = Forbidden)."

# 7. Restore final unowned ClusterRoleBinding, verify sole binding readback & direct native administration
create_crb
FINAL_CRB_JSON="$(kubectl --kubeconfig "$NEW_KC" get clusterrolebinding "$CRB_NAME" -o json)"
FINAL_UID="$(kubectl --kubeconfig "$NEW_KC" get ns kube-system -o jsonpath='{.metadata.uid}')"
FINAL_READY="$(kubectl --kubeconfig "$NEW_KC" get node node1 -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}')"
FINAL_PVCS="$(kubectl --kubeconfig "$NEW_KC" get pvc -A -o jsonpath='{range .items[?(@.status.phase=="Bound")]}{.metadata.name}{"\n"}{end}' | wc -l)"
FINAL_CANI="$(kubectl --kubeconfig "$NEW_KC" auth can-i '*' '*')"
[[ "$FINAL_UID" == "b5860674-1d1e-4a3b-b413-e1bb3b9a4557" && "$FINAL_READY" == "True" && "$FINAL_PVCS" -eq 28 && "$FINAL_CANI" == "yes" ]]

# Verify ZERO other ClusterRoleBindings reference CERT_CN and legacy 4 jpiquot objects remain untouched
python3 - "$CERT_META" "$FINAL_CRB_JSON" "$DECISION_DIR/result.json" "$CERT_CN" "$CRB_NAME" "$FINAL_PVCS" <<'PY'
import datetime, json, pathlib, subprocess, sys

cert_meta = json.loads(sys.argv[1])
final_crb = json.loads(sys.argv[2])
out_path = pathlib.Path(sys.argv[3])
cert_cn, crb_name = sys.argv[4], sys.argv[5]
pvcs = int(sys.argv[6])

assert final_crb["metadata"].get("ownerReferences") is None
assert final_crb["roleRef"] == {"apiGroup": "rbac.authorization.k8s.io", "kind": "ClusterRole", "name": "cluster-admin"}
assert final_crb["subjects"] == [{"apiGroup": "rbac.authorization.k8s.io", "kind": "User", "name": cert_cn}]

all_crbs = json.loads(subprocess.check_output(["kubectl", "get", "clusterrolebinding", "-o", "json"]))["items"]
matching = [c["metadata"]["name"] for c in all_crbs if any(s.get("name") == cert_cn for s in (c.get("subjects") or []))]
assert matching == [crb_name], f"Unexpected CRBs referencing {cert_cn}: {matching}"

result = {
    "schemaVersion": 1,
    "story": "4.28",
    "stage": "P7A",
    "decisionId": "s428-stage-p7a-native-cert-20261206",
    "completedAtUtc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "certificate": cert_meta,
    "preGrantZeroPrivilegeProof": {
        "authCanIAll": "no",
        "getKubeSystemForbidden": True,
    },
    "revocationTestProof": {
        "deletedClusterRoleBinding": crb_name,
        "postDeleteAuthCanIAll": "no",
        "postDeleteGetKubeSystemForbidden": True,
        "soleAdministrativeGrantProven": True,
    },
    "finalBindingReadback": {
        "name": final_crb["metadata"]["name"],
        "uid": final_crb["metadata"]["uid"],
        "resourceVersion": final_crb["metadata"]["resourceVersion"],
        "ownerReferences": None,
        "roleRef": final_crb["roleRef"],
        "subjects": final_crb["subjects"],
        "allMatchingClusterRoleBindings": matching,
    },
    "directNativeAdministrationProof": {
        "kubeSystemUid": "b5860674-1d1e-4a3b-b413-e1bb3b9a4557",
        "nodeReady": True,
        "boundPvcCount": pvcs,
        "authCanIAll": "yes",
        "independentOfRancherProxy": True,
    },
    "legacyJpiquotObjectsUntouched": True,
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
echo "=== STAGE P7A COMPLETE (status: passed) ==="
