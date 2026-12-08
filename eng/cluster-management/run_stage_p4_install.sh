#!/usr/bin/env bash
set -euo pipefail

# Bounded Stage P4 offline airgap installer for K3s v1.36.7+k3s1 + Rancher v2.16.0 + Backup Operator 111.0.0+up12.0.0
# Runs strictly against the dedicated management VM (rancher-mgmt / 10.250.28.2). Zero changes to node1 workload cluster.
# Usage:
#   ./eng/cluster-management/run_stage_p4_install.sh --dry-run
#   ./eng/cluster-management/run_stage_p4_install.sh --apply

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

if [[ -z "${SSH_AUTH_SOCK:-}" && -S "$HOME/.ssh/agent.sock" ]]; then
  export SSH_AUTH_SOCK="$HOME/.ssh/agent.sock"
fi

MODE=""
BINDINGS_FILE="${STAGE_P2_BINDINGS:-$HOME/.config/hexalith/s428-stage-p2-bindings.json}"
BUNDLE_DIR="${STAGE_P4_BUNDLE_DIR:-$HOME/.config/hexalith/s428-stage-p4-bundle}"
TLS_DIR="${STAGE_P4_TLS_DIR:-$HOME/.config/hexalith/rancher-mgmt-tls}"
DECISION_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p4-install-20261206"
if [[ -e "$DECISION_DIR/result.json" ]]; then
  echo "ERROR: Refusing to replay spent historical Stage P4 runner ($DECISION_DIR/result.json already committed)." >&2
  exit 1
fi
PINNED_FP="SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk"
PRINCIPAL="jpiquot@itaneo.com"
NAMESPACE="hexalith-stage-p4-install"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) MODE="dry-run"; shift ;;
    --apply)   MODE="apply"; shift ;;
    *) echo "ERROR: Unknown argument: $1" >&2; exit 2 ;;
  esac
done
[[ -n "$MODE" ]] || { echo "ERROR: Specify --dry-run or --apply" >&2; exit 2; }

read -r GUEST_IP ADMIN_USER FQDN < <(
  python3 - "$BINDINGS_FILE" <<'PY'
import json, pathlib, sys
d = json.loads(pathlib.Path(sys.argv[1]).read_text())
print(d["network"]["guestIp"], d["guest"]["adminUser"], d["dnsAndCa"]["fqdn"])
PY
)
GUEST_SSH="${ADMIN_USER}@${GUEST_IP}"

# 1. Verify signed Stage P4 decision, UTC window, bundle SHA256SUMS, and TLS certs
echo "[stage-p4] Verifying signed Stage P4 decision, UTC window, airgap bundle, and TLS certs..."
python3 - "$DECISION_DIR" "$BUNDLE_DIR" "$TLS_DIR" "$PINNED_FP" "$PRINCIPAL" "$NAMESPACE" <<'PY'
import base64, datetime, hashlib, json, pathlib, struct, subprocess, sys, tempfile

out, bundle, tls = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
pinned_fp, principal, ns = sys.argv[4], sys.argv[5], sys.argv[6]

def require(cond, msg):
    if not cond:
        raise SystemExit(f"ERROR: {msg}")

subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=out, check=True, stdout=subprocess.DEVNULL)
subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=bundle, check=True, stdout=subprocess.DEVNULL)
data = json.loads((out / "decision.json").read_text())
require(data.get("liveOperationsAuthorized") is True and data.get("stage") == "P4", "Invalid Stage P4 decision")
require(data.get("signatureNamespace") == ns, "Namespace mismatch")

lines = [l.strip() for l in (out / "decision.json.sig").read_text().splitlines()
         if l.strip() and not l.startswith("-----")]
blob = base64.b64decode("".join(lines))
require(blob[:6] == b"SSHSIG", "Invalid SSHSIG magic")
(ver,) = struct.unpack(">I", blob[6:10])
require(ver == 1, f"Unsupported SSHSIG version: {ver}")
(pk_len,) = struct.unpack(">I", blob[10:14])
pk = blob[14:14+pk_len]
(kt_len,) = struct.unpack(">I", pk[:4])
ktype = pk[4:4+kt_len].decode()
fp = "SHA256:" + base64.b64encode(hashlib.sha256(pk).digest()).decode().rstrip("=")
require(fp == pinned_fp, f"Signer fingerprint mismatch: {fp}")

with tempfile.NamedTemporaryFile("w", delete=True) as f:
    f.write(f"{principal} {ktype} {base64.b64encode(pk).decode()}\n")
    f.flush()
    subprocess.run(
        ["ssh-keygen", "-Y", "verify", "-f", f.name, "-I", principal,
         "-n", ns, "-s", str(out / "decision.json.sig")],
        stdin=open(out / "decision.json", "rb"),
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

now = datetime.datetime.now(datetime.timezone.utc)
start = datetime.datetime.fromisoformat(data["windowStartUtc"].replace("Z", "+00:00"))
end = datetime.datetime.fromisoformat(data["windowEndUtc"].replace("Z", "+00:00"))
require(start <= now <= end, f"Outside UTC window: {now} not in [{start}, {end}]")

def fsha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
require(fsha(bundle / "SHA256SUMS") == data["prerequisitesSha256"]["stage_p4_bundle_sha256sums"], "Bundle SHA256SUMS mismatch")
require(fsha(tls / "ca.crt") == data["prerequisitesSha256"]["private_ca_crt"], "Private CA digest mismatch")
require(fsha(tls / "tls.crt") == data["prerequisitesSha256"]["server_tls_crt"], "Server TLS digest mismatch")
print("[stage-p4] Signed authorization, airgap bundle, and TLS digests verified OK.")
PY

# 2. Verify key-only SSH to rancher-mgmt (strict host-key checking only)
echo "[stage-p4] Testing key-only SSH and passwordless sudo on $GUEST_SSH..."
ssh -o BatchMode=yes -o ConnectTimeout=8 -o PasswordAuthentication=no -o StrictHostKeyChecking=yes \
  "$GUEST_SSH" 'hostnamectl --static && df -h / && sudo -n true'

if [[ "$MODE" == "dry-run" ]]; then
  echo "[stage-p4] DRY-RUN complete. Ready for --apply."
  exit 0
fi

# 3. Ensure bootstrap password exists outside Git (mode 0600)
BOOTSTRAP_FILE="$HOME/.config/hexalith/rancher-bootstrap.secret"
if [[ ! -f "$BOOTSTRAP_FILE" ]]; then
  umask 077
  openssl rand -base64 24 | tr -dc 'A-Za-z0-9' | head -c 24 > "$BOOTSTRAP_FILE"
  chmod 600 "$BOOTSTRAP_FILE"
fi

# 4. Upload airgap bundle, TLS cert/key, and mode-0600 Rancher values file (no secret in CLI argv)
echo "[stage-p4] Uploading verified offline airgap bundle (~1.5 GiB) to $GUEST_SSH:/tmp/s428-p4-bundle..."
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes "$GUEST_SSH" 'mkdir -p /tmp/s428-p4-bundle /tmp/s428-p4-tls && chmod 700 /tmp/s428-p4-bundle /tmp/s428-p4-tls'
scp -q -r -o BatchMode=yes -o StrictHostKeyChecking=yes "$BUNDLE_DIR/"* "${GUEST_SSH}:/tmp/s428-p4-bundle/"
scp -q -o BatchMode=yes -o StrictHostKeyChecking=yes "$TLS_DIR/ca.crt" "$TLS_DIR/tls.crt" "$TLS_DIR/tls.key" "${GUEST_SSH}:/tmp/s428-p4-tls/"
RANCHER_VALUES_TMP="$(mktemp)"
chmod 600 "$RANCHER_VALUES_TMP"
trap 'rm -f "$RANCHER_VALUES_TMP"' EXIT
python3 - "$FQDN" "$BOOTSTRAP_FILE" "$RANCHER_VALUES_TMP" <<'PY'
import json, pathlib, sys
fqdn, pw_path, out_path = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
pw = pw_path.read_text(encoding="utf-8").strip()
out_path.write_text(
    f"hostname: {json.dumps(fqdn)}\n"
    "replicas: 1\n"
    "ingress:\n"
    "  tls:\n"
    "    source: secret\n"
    "privateCA: true\n"
    f"bootstrapPassword: {json.dumps(pw)}\n",
    encoding="utf-8",
)
PY
scp -q -o BatchMode=yes -o StrictHostKeyChecking=yes "$RANCHER_VALUES_TMP" "${GUEST_SSH}:/tmp/s428-p4-tls/rancher-values.yaml"
rm -f "$RANCHER_VALUES_TMP"

# 5. Install K3s v1.36.7+k3s1 airgap, Helm v3.22.1, Rancher v2.16.0, and Backup Operator 111.0.0+up12.0.0
echo "[stage-p4] Installing K3s v1.36.7+k3s1 (SQLite airgap), Rancher v2.16.0, and Backup Operator 111.0.0+up12.0.0..."
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes "$GUEST_SSH" "FQDN=$(printf '%q' "$FQDN") GUEST_IP=$(printf '%q' "$GUEST_IP") bash -euo pipefail" <<'REMOTE'
trap 'sudo rm -rf /tmp/s428-p4-tls /tmp/s428-p4-bundle' EXIT
cd /tmp/s428-p4-bundle
sha256sum -c SHA256SUMS

sudo install -m 0755 k3s /usr/local/bin/k3s
sudo install -m 0755 helm /usr/local/bin/helm
sudo mkdir -p /var/lib/rancher/k3s/agent/images /etc/rancher/k3s
sudo cp -f images/* /var/lib/rancher/k3s/agent/images/

sudo tee /etc/rancher/k3s/config.yaml >/dev/null <<EOF
write-kubeconfig-mode: "0640"
tls-san:
  - "${FQDN}"
  - "${GUEST_IP}"
EOF

sudo tee /etc/systemd/system/k3s.service >/dev/null <<'EOF'
[Unit]
Description=Lightweight Kubernetes (Story 4.28 Management Plane)
After=network-online.target
Wants=network-online.target

[Service]
Type=notify
KillMode=process
Delegate=yes
LimitNOFILE=1048576
LimitNPROC=infinity
LimitCORE=infinity
TasksMax=infinity
TimeoutStartSec=0
Restart=always
RestartSec=5s
ExecStart=/usr/local/bin/k3s server

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now k3s

echo "[remote] Waiting for K3s node Ready..."
K3S_READY=0
for _ in $(seq 1 60); do
  if sudo k3s kubectl get nodes 2>/dev/null | grep -q " Ready "; then
    K3S_READY=1
    break
  fi
  sleep 3
done
if [[ "$K3S_READY" -ne 1 ]]; then
  echo "ERROR: K3s node did not reach Ready within 180 seconds" >&2
  exit 1
fi
sudo k3s kubectl get nodes -o wide

export KUBECONFIG=/etc/rancher/k3s/k3s.yaml

echo "[remote] Creating cattle-system namespace and private CA TLS secrets..."
sudo k3s kubectl create namespace cattle-system --dry-run=client -o yaml | sudo k3s kubectl apply -f -
sudo k3s kubectl -n cattle-system create secret tls tls-rancher-ingress \
  --cert=/tmp/s428-p4-tls/tls.crt \
  --key=/tmp/s428-p4-tls/tls.key \
  --dry-run=client -o yaml | sudo k3s kubectl apply -f -
sudo k3s kubectl -n cattle-system create secret generic tls-ca \
  --from-file=cacerts.pem=/tmp/s428-p4-tls/ca.crt \
  --dry-run=client -o yaml | sudo k3s kubectl apply -f -

echo "[remote] Installing Rancher Community v2.16.0 (replicas=1, privateCA=true, secret TLS)..."
sudo chmod 600 /tmp/s428-p4-tls/rancher-values.yaml
sudo KUBECONFIG=/etc/rancher/k3s/k3s.yaml /usr/local/bin/helm upgrade --install rancher /tmp/s428-p4-bundle/rancher-2.16.0.tgz \
  --namespace cattle-system \
  --values /tmp/s428-p4-tls/rancher-values.yaml \
  --wait --timeout 10m

echo "[remote] Installing Rancher Backup Operator 111.0.0+up12.0.0..."
sudo k3s kubectl create namespace cattle-resources-system --dry-run=client -o yaml | sudo k3s kubectl apply -f -
sudo KUBECONFIG=/etc/rancher/k3s/k3s.yaml /usr/local/bin/helm upgrade --install rancher-backup-crd \
  /tmp/s428-p4-bundle/rancher-backup-crd-111.0.0+up12.0.0.tgz \
  --namespace cattle-resources-system --wait --timeout 5m
sudo KUBECONFIG=/etc/rancher/k3s/k3s.yaml /usr/local/bin/helm upgrade --install rancher-backup \
  /tmp/s428-p4-bundle/rancher-backup-111.0.0+up12.0.0.tgz \
  --namespace cattle-resources-system \
  --set imagePullPolicy=IfNotPresent \
  --wait --timeout 5m

sudo rm -rf /tmp/s428-p4-tls /tmp/s428-p4-bundle
sudo k3s kubectl -n cattle-system get pods -o wide
sudo k3s kubectl -n cattle-resources-system get pods -o wide
REMOTE

# 6. Fetch independent native K3s kubeconfig outside Git (mode 0600)
K3S_KCFG="$HOME/.config/hexalith/rancher-mgmt-k3s.kubeconfig"
umask 077
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes "$GUEST_SSH" 'sudo cat /etc/rancher/k3s/k3s.yaml' \
  | sed "s/127.0.0.1/${GUEST_IP}/g" > "$K3S_KCFG"
chmod 600 "$K3S_KCFG"

# 7. Verify private CA HTTPS /ping and read back deployed versions (never hardcode)
PING_OUT="$(curl -fsS --cacert "$TLS_DIR/ca.crt" --resolve "${FQDN}:443:${GUEST_IP}" "https://${FQDN}/ping")"
[[ "$PING_OUT" == "pong" ]] || { echo "ERROR: Unexpected /ping response: $PING_OUT" >&2; exit 1; }
echo "[stage-p4] Private CA HTTPS https://${FQDN}/ping -> $PING_OUT OK!"

OBSERVED_K3S_VER="$(KUBECONFIG="$K3S_KCFG" kubectl get nodes -o jsonpath='{.items[0].status.nodeInfo.kubeletVersion}')"
OBSERVED_RANCHER_VER="$(ssh -o BatchMode=yes -o StrictHostKeyChecking=yes "$GUEST_SSH" 'sudo KUBECONFIG=/etc/rancher/k3s/k3s.yaml /usr/local/bin/helm -n cattle-system list -f "^rancher$" -o json' | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d[0]["app_version"])')"
OBSERVED_BACKUP_VER="$(ssh -o BatchMode=yes -o StrictHostKeyChecking=yes "$GUEST_SSH" 'sudo KUBECONFIG=/etc/rancher/k3s/k3s.yaml /usr/local/bin/helm -n cattle-resources-system list -f "^rancher-backup$" -o json' | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d[0]["chart"].removeprefix("rancher-backup-"))')"
OBSERVED_HELM_VER="$(ssh -o BatchMode=yes -o StrictHostKeyChecking=yes "$GUEST_SSH" '/usr/local/bin/helm version --short' | cut -d+ -f1)"

python3 - "$DECISION_DIR/decision.json" "$DECISION_DIR/result.json" "$TLS_DIR/ca.crt" "$TLS_DIR/tls.crt" "$OBSERVED_K3S_VER" "$OBSERVED_RANCHER_VER" "$OBSERVED_BACKUP_VER" "$OBSERVED_HELM_VER" <<'PY'
import datetime, hashlib, json, pathlib, sys
dec = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
target = dec["target"]
out = pathlib.Path(sys.argv[2])
if out.exists():
    raise SystemExit(f"ERROR: Refusing to overwrite existing receipt {out}")
observed = {
    "k3sVersion": sys.argv[5],
    "rancherVersion": sys.argv[6],
    "backupOperatorChart": sys.argv[7],
    "helmVersion": sys.argv[8],
}
for field, actual in observed.items():
    expected = target.get(field)
    if actual != expected:
        raise SystemExit(f"ERROR: Stage P4 observed {field} drift: got {actual!r}, expected {expected!r}")
res = {
    "schemaVersion": 1,
    "story": "4.28",
    "stage": "P4",
    "decisionId": "s428-stage-p4-install-20261206",
    "completedAtUtc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "vmName": "rancher-mgmt",
    "fqdn": "rancher.mgmt.hexalith.com",
    "k3sVersion": observed["k3sVersion"],
    "rancherVersion": observed["rancherVersion"],
    "backupOperatorChart": observed["backupOperatorChart"],
    "helmVersion": observed["helmVersion"],
    "privateCaCrtSha256": hashlib.sha256(pathlib.Path(sys.argv[3]).read_bytes()).hexdigest(),
    "serverTlsCrtSha256": hashlib.sha256(pathlib.Path(sys.argv[4]).read_bytes()).hexdigest(),
    "httpsPingWithPrivateCa": "pong",
    "independentNativeK3sKubeconfigSavedOutsideGit": True,
    "downstreamClusterCheckedSeparately": True,
    "status": "passed",
}
out.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
print(f"[stage-p4] Sanitized result written to {out}")
PY
