#!/usr/bin/env bash
set -euo pipefail

# Bounded Stage P2 executor for Story 4.28 (node1 libvirtd, virbr-mgmt, isolated nftables, Ubuntu 24.04.5 LTS VM).
# Usage:
#   ./eng/cluster-management/run_stage_p2_vm.sh --dry-run [--ssh-target <host>] [--rendered-dir <dir>] [--kubeconfig <path>]
#   ./eng/cluster-management/run_stage_p2_vm.sh --apply   [--ssh-target <host>] [--rendered-dir <dir>] [--kubeconfig <path>]

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

MODE=""
SSH_TARGET="${NODE_SSH:-jpiquot@192.168.1.30}"
RENDERED_DIR="${STAGE_P2_RENDERED_DIR:-$HOME/.config/hexalith/s428-stage-p2-rendered}"
KUBECONFIG_ARG="${KUBECONFIG:-}"
DECISION_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p2-vm-20261206"
if [[ -e "$DECISION_DIR/result.json" ]]; then
  echo "ERROR: Refusing to replay spent historical Stage P2 runner ($DECISION_DIR/result.json already committed)." >&2
  exit 1
fi
PINNED_FP="SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk"
PRINCIPAL="jpiquot@itaneo.com"
NAMESPACE="hexalith-stage-p2-vm"
UBUNTU_ISO_URL="https://releases.ubuntu.com/24.04/ubuntu-24.04.5-live-server-amd64.iso"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) MODE="dry-run"; shift ;;
    --apply)   MODE="apply"; shift ;;
    --ssh-target) SSH_TARGET="$2"; shift 2 ;;
    --rendered-dir) RENDERED_DIR="$2"; shift 2 ;;
    --kubeconfig) KUBECONFIG_ARG="$2"; shift 2 ;;
    -h|--help)
      sed -n '3,7p' "$0"
      exit 0
      ;;
    *)
      echo "ERROR: Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

if [[ -z "$MODE" ]]; then
  echo "ERROR: Specify --dry-run (preflight only) or --apply (execute bounded Stage P2)." >&2
  exit 2
fi

KUBECTL=(kubectl)
if [[ -n "$KUBECONFIG_ARG" ]]; then
  KUBECTL=(kubectl --kubeconfig "$KUBECONFIG_ARG")
fi

TS_UTC="$(date -u +%Y%m%dT%H%M%SZ)"
WORK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/s428-stage-p2-${TS_UTC}.XXXXXX")"
chmod 700 "$WORK_DIR"
SSH_CTL="$WORK_DIR/ssh.sock"
SSH_OPTS=(-o StrictHostKeyChecking=yes -o ConnectTimeout=10 -o ControlMaster=auto -o "ControlPath=$SSH_CTL" -o ControlPersist=300)
if [[ ! -t 0 ]]; then
  SSH_OPTS+=(-o BatchMode=yes)
fi
cleanup_ssh() {
  unset SUDO_PW 2>/dev/null || true
  ssh -o "ControlPath=$SSH_CTL" -O exit "$SSH_TARGET" >/dev/null 2>&1 || true
  rm -rf "$WORK_DIR"
}
trap cleanup_ssh EXIT
echo "[stage-p2] Mode=$MODE  SSH=$SSH_TARGET  RenderedDir=$RENDERED_DIR  WorkDir=$WORK_DIR"

# ---------------------------------------------------------------------------
# 1. Fail-closed verification of signed Stage P2 authorization, UTC window & rendered artifacts
# ---------------------------------------------------------------------------
echo "[stage-p2] Verifying signed Stage P2 decision, SHA256SUMS, UTC window, and rendered artifact digests..."
read -r VM_NAME BRIDGE_NAME EXPECTED_ISO_SHA DISK_GIB VCPU MEM_GIB < <(
  python3 - "$DECISION_DIR" "$RENDERED_DIR" "$PINNED_FP" "$PRINCIPAL" "$NAMESPACE" <<'PY'
import base64, datetime, hashlib, json, pathlib, struct, subprocess, sys, tempfile

out = pathlib.Path(sys.argv[1])
rdir = pathlib.Path(sys.argv[2])
pinned_fp, principal, ns = sys.argv[3], sys.argv[4], sys.argv[5]

def require(cond, msg):
    if not cond:
        raise SystemExit(f"ERROR: {msg}")

subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=out, check=True, stdout=subprocess.DEVNULL)
data = json.loads((out / "decision.json").read_text(encoding="utf-8"))
require(data.get("liveOperationsAuthorized") is True, "liveOperationsAuthorized must be true")
require(data.get("stage") == "P2", "Unexpected stage")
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

for name, expected_sha in data["renderedArtifactsSha256"].items():
    p = rdir / name
    require(p.is_file(), f"Missing rendered artifact: {p}")
    actual = hashlib.sha256(p.read_bytes()).hexdigest()
    require(actual == expected_sha, f"Rendered artifact digest mismatch for {name}: {actual} != {expected_sha}")

env = data["sanitizedEnvelope"]
print(env["vmName"], env["bridgeName"], env["ubuntuIsoSha256"], env["diskGiB"], env["vcpu"], env["memoryGiB"])
PY
)
echo "[stage-p2] Authorization & all 5 rendered artifact digests verified OK (vm=$VM_NAME bridge=$BRIDGE_NAME)."

# Extract non-secret paths from rendered virt-install-cmd.sh & user-data
ISO_PATH="$(sed -n "s/^ISO_PATH='\(.*\)'$/\1/p" "$RENDERED_DIR/virt-install-cmd.sh")"
DISK_PATH="$(sed -n "s/^DISK_PATH='\(.*\)'$/\1/p" "$RENDERED_DIR/virt-install-cmd.sh")"
SEED_ISO_LOCAL="$WORK_DIR/cidata-seed.iso"
SEED_ISO_REMOTE="/var/lib/libvirt/images/${VM_NAME}-cidata.iso"

# ---------------------------------------------------------------------------
# 2. Native Kubernetes API pre-flight (read-only; confirm Stage P1 intact)
# ---------------------------------------------------------------------------
echo "[stage-p2] Running read-only native Kubernetes API pre-flight..."
KS_UID="$("${KUBECTL[@]}" get namespace kube-system -o jsonpath='{.metadata.uid}')"
if [[ "$KS_UID" != "b5860674-1d1e-4a3b-b413-e1bb3b9a4557" ]]; then
  echo "ERROR: kube-system UID mismatch: $KS_UID" >&2
  exit 1
fi
"${KUBECTL[@]}" get node node1 -o json > "$WORK_DIR/pre_node.json"
"${KUBECTL[@]}" get pvc -A -o json > "$WORK_DIR/pre_pvcs_raw.json"
python3 - "$WORK_DIR/pre_node.json" "$WORK_DIR/pre_pvcs_raw.json" "$WORK_DIR/pre_pvcs.json" <<'PY'
import json, pathlib, sys
def require(cond, msg):
    if not cond:
        raise SystemExit(f"ERROR: {msg}")

node = json.loads(pathlib.Path(sys.argv[1]).read_text())
alloc = node["status"]["allocatable"]
require(alloc["cpu"] == "25100m", f"Expected Stage P1 allocatable CPU 25100m, got {alloc['cpu']}")
require(alloc["memory"] == "100391007951", f"Expected Stage P1 allocatable memory 100391007951, got {alloc['memory']}")
conds = {c["type"]: c["status"] for c in node["status"]["conditions"]}
require(conds.get("Ready") == "True", conds)
for p in ("MemoryPressure", "DiskPressure", "PIDPressure"):
    require(conds.get(p) == "False", (p, conds.get(p)))
pvcs = sorted([
    [i["metadata"]["namespace"], i["metadata"]["name"], i["metadata"]["uid"], i["spec"].get("volumeName", "")]
    for i in json.loads(pathlib.Path(sys.argv[2]).read_text())["items"]
    if i.get("status", {}).get("phase") == "Bound"
])
require(len(pvcs) == 28, f"Expected 28 Bound PVCs, got {len(pvcs)}")
pathlib.Path(sys.argv[3]).write_text(json.dumps(pvcs, indent=2) + "\n")
print("[stage-p2] Native pre-flight OK: Stage P1 allocatable intact (25100m / 100391007951 B), Ready=True, 28 Bound PVCs.")
PY

# ---------------------------------------------------------------------------
# 3. Host SSH + sudo setup (single auth, ControlMaster, LC_ALL=C)
# ---------------------------------------------------------------------------
echo "[stage-p2] Opening multiplexed SSH session to $SSH_TARGET..."
ssh "${SSH_OPTS[@]}" "$SSH_TARGET" true
USE_SUDO_STDIN=0
SUDO_PW=""
if ! ssh "${SSH_OPTS[@]}" "$SSH_TARGET" 'sudo -n true' 2>/dev/null; then
  if [[ -t 0 ]]; then
    read -r -s -p "[stage-p2] Remote sudo password for $SSH_TARGET (kept in RAM only): " SUDO_PW
    echo
    printf '%s\n' "$SUDO_PW" | ssh "${SSH_OPTS[@]}" "$SSH_TARGET" 'sudo -S -p "" true' || {
      echo "ERROR: Remote sudo authentication failed." >&2
      exit 1
    }
    USE_SUDO_STDIN=1
  else
    echo "ERROR: Remote sudo requires interactive authentication." >&2
    exit 1
  fi
fi

remote_sudo() {
  local cmd="$1"
  if [[ "$USE_SUDO_STDIN" -eq 1 ]]; then
    printf '%s\n' "$SUDO_PW" | ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "sudo -S -p '' bash -euo pipefail -c $(printf '%q' "$cmd")"
  else
    ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "sudo -n bash -euo pipefail -c $(printf '%q' "$cmd")"
  fi
}

# ---------------------------------------------------------------------------
# 4. Host read-only pre-flight on node1
# ---------------------------------------------------------------------------
echo "[stage-p2] Running read-only virtualization, storage, and tooling pre-flight on $SSH_TARGET..."
remote_sudo "
  export LC_ALL=C
  test -c /dev/kvm || { echo 'MISSING: /dev/kvm' >&2; exit 1; }
  for tool in virsh virt-install qemu-img nft curl sha256sum; do
    command -v \"\$tool\" >/dev/null || { echo \"MISSING_TOOL: \$tool\" >&2; exit 1; }
  done
  ip_fwd=\"\$(sysctl -n net.ipv4.ip_forward)\"
  test \"\$ip_fwd\" = '1' || { echo \"ip_forward=\$ip_fwd (expected 1)\" >&2; exit 1; }
  storage_probe='/var/lib/libvirt/images'
  while [[ ! -d \"\$storage_probe\" && \"\$storage_probe\" != '/' ]]; do
    storage_probe=\"\$(dirname \"\$storage_probe\")\"
  done
  mount_src=\"\$(df -P \"\$storage_probe\" | awk 'NR==2 {print \$1}')\"
  avail_gib=\"\$(df -BG -P \"\$storage_probe\" | awk 'NR==2 {gsub(/G/, \"\", \$4); print \$4}')\"
  echo \"storage_dev=\$mount_src avail_gib=\$avail_gib\"
  test \"\$avail_gib\" -ge 180 || { echo \"Insufficient shared-root free space: \${avail_gib}G < 180G\" >&2; exit 1; }
  test ! -e '$DISK_PATH' || { echo 'Disk already exists: $DISK_PATH' >&2; exit 1; }
  if [[ -f '$ISO_PATH' ]]; then
    echo 'iso_present=yes'
  else
    echo 'iso_present=no (will download & SHA-256 verify during --apply)'
  fi
  echo \"libvirtd_state=\$(systemctl is-active libvirtd 2>/dev/null || true)\"
"

# Build NoCloud cidata seed ISO locally (works in dry-run too to verify genisoimage)
genisoimage -quiet -output "$SEED_ISO_LOCAL" -volid cidata -joliet -rock \
  "$RENDERED_DIR/user-data" "$RENDERED_DIR/meta-data"
SEED_ISO_SHA="$(sha256sum "$SEED_ISO_LOCAL" | awk '{print $1}')"
echo "[stage-p2] Built local NoCloud cidata seed ISO (SHA-256: $SEED_ISO_SHA)."

if [[ "$MODE" == "dry-run" ]]; then
  echo "[stage-p2] DRY-RUN complete. Zero host or cluster changes were made."
  echo "[stage-p2] Re-run with --apply --ssh-target $SSH_TARGET to execute Stage P2."
  exit 0
fi

# ---------------------------------------------------------------------------
# 5. Live Stage P2 execution on node1
# ---------------------------------------------------------------------------
echo "[stage-p2] Step 5a: Ensuring Ubuntu 24.04.5 LTS ISO is present and SHA-256 verified..."
remote_sudo "
  export LC_ALL=C
  mkdir -p /var/lib/libvirt/images
  if [[ ! -f '$ISO_PATH' ]]; then
    echo '[node1] Downloading Ubuntu 24.04.5 LTS live-server ISO...'
    curl -fL --retry 3 -o '${ISO_PATH}.part' '$UBUNTU_ISO_URL'
    echo '${EXPECTED_ISO_SHA}  ${ISO_PATH}.part' | sha256sum -c -
    mv -f '${ISO_PATH}.part' '$ISO_PATH'
  else
    echo '${EXPECTED_ISO_SHA}  ${ISO_PATH}' | sha256sum -c -
  fi
  chmod 0644 '$ISO_PATH'
"

echo "[stage-p2] Step 5b: Uploading verified virbr-mgmt.xml, nftables policy, and cidata seed ISO..."
ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "umask 077 && cat > '/tmp/s428-virbr-mgmt.${TS_UTC}.xml'" < "$RENDERED_DIR/virbr-mgmt.xml"
ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "umask 077 && cat > '/tmp/s428-mgmt.${TS_UTC}.nft'" < "$RENDERED_DIR/host-firewall-virbr-mgmt.nft"
ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "umask 077 && cat > '/tmp/s428-cidata.${TS_UTC}.iso'" < "$SEED_ISO_LOCAL"

echo "[stage-p2] Step 5c: Activating libvirtd, defining isolated routed virbr-mgmt, and loading nftables table..."
remote_sudo "
  export LC_ALL=C
  systemctl enable --now libvirtd
  virsh net-info '$BRIDGE_NAME' >/dev/null 2>&1 && { echo 'Network $BRIDGE_NAME already exists; aborting.' >&2; exit 1; }
  virsh dominfo '$VM_NAME' >/dev/null 2>&1 && { echo 'VM $VM_NAME already exists; aborting.' >&2; exit 1; }

  virsh net-define '/tmp/s428-virbr-mgmt.${TS_UTC}.xml'
  virsh net-autostart '$BRIDGE_NAME'
  virsh net-start '$BRIDGE_NAME'
  rm -f '/tmp/s428-virbr-mgmt.${TS_UTC}.xml'

  mkdir -p /etc/nftables.d
  install -m 0640 -o root -g root '/tmp/s428-mgmt.${TS_UTC}.nft' /etc/nftables.d/hexalith-stage-p2-mgmt.nft
  rm -f '/tmp/s428-mgmt.${TS_UTC}.nft'
  nft -f /etc/nftables.d/hexalith-stage-p2-mgmt.nft
  nft list table inet hexalith_stage_p2_mgmt >/dev/null

  install -m 0644 -o root -g root '/tmp/s428-cidata.${TS_UTC}.iso' '$SEED_ISO_REMOTE'
  rm -f '/tmp/s428-cidata.${TS_UTC}.iso'
  echo '${SEED_ISO_SHA}  ${SEED_ISO_REMOTE}' | sha256sum -c -
"

echo "[stage-p2] Step 5d: Preallocating ${DISK_GIB}G qcow2 disk on shared root NVMe (this may take 1-2 minutes)..."
remote_sudo "
  export LC_ALL=C
  qemu-img create -f qcow2 -o preallocation=full '$DISK_PATH' '${DISK_GIB}G'
  chown libvirt-qemu:kvm '$DISK_PATH' 2>/dev/null || true
"

echo "[stage-p2] Step 5e: Launching unattended Ubuntu 24.04.5 LTS autoinstall VM '$VM_NAME'..."
remote_sudo "
  export LC_ALL=C
  virt-install \
    --name '$VM_NAME' \
    --vcpus '$VCPU' \
    --memory '$((MEM_GIB * 1024))' \
    --cpu host-passthrough \
    --os-variant ubuntu24.04 \
    --disk path='$DISK_PATH',format=qcow2,bus=virtio,cache=none,io=native \
    --disk path='$SEED_ISO_REMOTE',device=cdrom,readonly=on \
    --location '$ISO_PATH',kernel=casper/vmlinuz,initrd=casper/initrd \
    --extra-args 'autoinstall ds=nocloud console=ttyS0,115200n8' \
    --network network='$BRIDGE_NAME',model=virtio \
    --graphics none \
    --console pty,target_type=serial \
    --noautoconsole
  virsh autostart '$VM_NAME'
  virsh domstate '$VM_NAME'
"

# ---------------------------------------------------------------------------
# 6. Post-launch Kubernetes safety verification (node1 still Ready & 28 PVCs unchanged)
# ---------------------------------------------------------------------------
echo "[stage-p2] Verifying node1 Kubernetes health and 28 Bound PVCs after VM launch..."
"${KUBECTL[@]}" get node node1 -o json > "$WORK_DIR/post_node.json"
"${KUBECTL[@]}" get pvc -A -o json > "$WORK_DIR/post_pvcs_raw.json"
python3 - "$WORK_DIR/post_node.json" "$WORK_DIR/pre_pvcs.json" "$WORK_DIR/post_pvcs_raw.json" "$DECISION_DIR/launch-result.json" "$TS_UTC" "$SEED_ISO_SHA" <<'PY'
import datetime, json, pathlib, sys
def require(cond, msg):
    if not cond:
        raise SystemExit(f"ERROR: {msg}")

node = json.loads(pathlib.Path(sys.argv[1]).read_text())
conds = {c["type"]: c["status"] for c in node["status"]["conditions"]}
require(conds.get("Ready") == "True", conds)
for p in ("MemoryPressure", "DiskPressure", "PIDPressure"):
    require(conds.get(p) == "False", (p, conds.get(p)))
pre_pvcs = json.loads(pathlib.Path(sys.argv[2]).read_text())
post_pvcs = sorted([
    [i["metadata"]["namespace"], i["metadata"]["name"], i["metadata"]["uid"], i["spec"].get("volumeName", "")]
    for i in json.loads(pathlib.Path(sys.argv[3]).read_text())["items"]
    if i.get("status", {}).get("phase") == "Bound"
])
require(pre_pvcs == post_pvcs and len(post_pvcs) == 28, "PVC inventory drifted!")

res = {
    "schemaVersion": 1,
    "story": "4.28",
    "stage": "P2-launch",
    "decisionId": "s428-stage-p2-vm-20261206",
    "launchedAtUtc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "attemptTag": sys.argv[5],
    "hostName": "node1",
    "kubeSystemUid": "b5860674-1d1e-4a3b-b413-e1bb3b9a4557",
    "cidataSeedIsoSha256": sys.argv[6],
    "nodeReady": True,
    "pressureFree": True,
    "boundPvcCount": 28,
    "status": "vm-autoinstall-launched",
    "pendingVerification": [
        "autoinstall-first-boot-completion",
        "private-ssh-key-only-and-password-refusal",
        "internal-dns-rancher-mgmt-hexalith-com",
        "unauthorized-and-internet-denial-checks"
    ]
}
pathlib.Path(sys.argv[4]).write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
print(f"[stage-p2] Sanitized launch receipt written to {sys.argv[4]}")
PY

echo "[stage-p2] VM '$VM_NAME' is installing unattended via serial console."
echo "[stage-p2] Monitor progress on node1 with: ssh -t $SSH_TARGET 'sudo virsh console $VM_NAME'  (Ctrl+] to detach)"
echo "[stage-p2] Reminder: add static route 10.250.28.0/29 -> 192.168.1.30 on your LAN router/VPN (or workstation) to SSH directly to 10.250.28.2."
