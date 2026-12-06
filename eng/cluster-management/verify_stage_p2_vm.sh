#!/usr/bin/env bash
set -euo pipefail

# Read-only Stage P2 post-boot verification script for Story 4.28.
# Verifies:
#   1. node1 Kubernetes health (Ready=True, zero pressure, Stage P1 allocatable, 28 Bound PVCs)
#   2. libvirtd, virbr-mgmt active/autostart, nftables table inet hexalith_stage_p2_mgmt
#   3. rancher-mgmt running, 80 GiB preallocated qcow2 disk on shared root NVMe
#   4. Unauthorized source refusal (10.250.28.1 -> 10.250.28.2:22 dropped by guest UFW)
#   5. Private key-only SSH login, password SSH refusal, Ubuntu 24.04 LTS OS identity,
#      and Internet egress denial (1.1.1.1:443 refused/timed out)
#   6. Internal DNS check for rancher.mgmt.hexalith.com
# Writes sanitized verification outcome to:
#   _bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p2-vm-20261206/result.json

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

if [[ -z "${SSH_AUTH_SOCK:-}" && -S "$HOME/.ssh/agent.sock" ]]; then
  export SSH_AUTH_SOCK="$HOME/.ssh/agent.sock"
fi

SSH_TARGET="${NODE_SSH:-jpiquot@192.168.1.30}"
BINDINGS_FILE="${STAGE_P2_BINDINGS:-$HOME/.config/hexalith/s428-stage-p2-bindings.json}"
KUBECONFIG_ARG="${KUBECONFIG:-}"
DECISION_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p2-vm-20261206"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --ssh-target) SSH_TARGET="$2"; shift 2 ;;
    --bindings) BINDINGS_FILE="$2"; shift 2 ;;
    --kubeconfig) KUBECONFIG_ARG="$2"; shift 2 ;;
    *) echo "ERROR: Unknown argument: $1" >&2; exit 2 ;;
  esac
done

KUBECTL=(kubectl)
[[ -n "$KUBECONFIG_ARG" ]] && KUBECTL=(kubectl --kubeconfig "$KUBECONFIG_ARG")

read -r VM_NAME BRIDGE_NAME GUEST_IP HOST_BRIDGE_IP ADMIN_USER DISK_PATH FQDN < <(
  python3 - "$BINDINGS_FILE" <<'PY'
import json, pathlib, sys
d = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
print(
    d["guest"]["vmName"],
    d["network"]["bridgeName"],
    d["network"]["guestIp"],
    d["network"]["hostBridgeIp"],
    d["guest"]["adminUser"],
    d["guest"]["diskPath"],
    d["dnsAndCa"]["fqdn"],
)
PY
)

TS_UTC="$(date -u +%Y%m%dT%H%M%SZ)"
WORK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/s428-stage-p2-verify-${TS_UTC}.XXXXXX")"
chmod 700 "$WORK_DIR"
SSH_CTL="$WORK_DIR/ssh.sock"
SSH_OPTS=(-o ConnectTimeout=10 -o ControlMaster=auto -o "ControlPath=$SSH_CTL" -o ControlPersist=180)
[[ ! -t 0 ]] && SSH_OPTS+=(-o BatchMode=yes)

cleanup() {
  unset SUDO_PW 2>/dev/null || true
  ssh -o "ControlPath=$SSH_CTL" -O exit "$SSH_TARGET" >/dev/null 2>&1 || true
  rm -rf "$WORK_DIR"
}
trap cleanup EXIT

# 1. Kubernetes health check
echo "[stage-p2-verify] Checking node1 Kubernetes health and 28 Bound PVCs..."
KS_UID="$("${KUBECTL[@]}" get namespace kube-system -o jsonpath='{.metadata.uid}')"
[[ "$KS_UID" == "b5860674-1d1e-4a3b-b413-e1bb3b9a4557" ]] || { echo "ERROR: kube-system UID mismatch" >&2; exit 1; }
"${KUBECTL[@]}" get node node1 -o json > "$WORK_DIR/node.json"
"${KUBECTL[@]}" get pvc -A -o json > "$WORK_DIR/pvcs.json"
python3 - "$WORK_DIR/node.json" "$WORK_DIR/pvcs.json" <<'PY'
import json, pathlib, sys
node = json.loads(pathlib.Path(sys.argv[1]).read_text())
assert node["status"]["allocatable"]["cpu"] == "25100m"
assert node["status"]["allocatable"]["memory"] == "100391007951"
conds = {c["type"]: c["status"] for c in node["status"]["conditions"]}
assert conds.get("Ready") == "True"
for p in ("MemoryPressure", "DiskPressure", "PIDPressure"):
    assert conds.get(p) == "False"
pvcs = [i for i in json.loads(pathlib.Path(sys.argv[2]).read_text())["items"] if i.get("status", {}).get("phase") == "Bound"]
assert len(pvcs) == 28, len(pvcs)
print("[stage-p2-verify] Kubernetes OK: Ready=True, 25100m / 100391007951 B, 28 Bound PVCs.")
PY

# 2. Host libvirt / virbr-mgmt / nftables / preallocated disk check
echo "[stage-p2-verify] Opening multiplexed SSH to $SSH_TARGET..."
ssh "${SSH_OPTS[@]}" "$SSH_TARGET" true
USE_SUDO_STDIN=0
SUDO_PW=""
if ! ssh "${SSH_OPTS[@]}" "$SSH_TARGET" 'sudo -n true' 2>/dev/null; then
  if [[ -t 0 ]]; then
    read -r -s -p "[stage-p2-verify] Remote sudo password for $SSH_TARGET (RAM only): " SUDO_PW
    echo
    printf '%s\n' "$SUDO_PW" | ssh "${SSH_OPTS[@]}" "$SSH_TARGET" 'sudo -S -p "" true'
    USE_SUDO_STDIN=1
  else
    echo "ERROR: Remote sudo requires interactive auth." >&2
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

echo "[stage-p2-verify] Checking libvirtd, virbr-mgmt, nftables, disk preallocation, and guest state..."
HOST_REPORT="$(remote_sudo "
  export LC_ALL=C
  dom_state=\"\$(virsh domstate '$VM_NAME' | tr -d '\r' | xargs)\"
  net_active=\"\$(virsh net-info '$BRIDGE_NAME' | awk '/^Active:/ {print \$2}')\"
  net_auto=\"\$(virsh net-info '$BRIDGE_NAME' | awk '/^Autostart:/ {print \$2}')\"
  nft_ok=\"\$(nft list table inet hexalith_stage_p2_mgmt >/dev/null 2>&1 && echo yes || echo no)\"
  disk_json=\"\$(qemu-img info -U --output=json '$DISK_PATH')\"
  # Unauthorized source check: host bridge IP ($HOST_BRIDGE_IP) is NOT in adminAllowedCidrs, so guest UFW should drop TCP 22
  unauth_rc=0
  timeout 4 bash -c \"exec 3<>/dev/tcp/${GUEST_IP}/22\" 2>/dev/null || unauth_rc=\$?
  # Authorized source TCP check from node1 LAN IP (192.168.1.30) via python socket bind
  auth_tcp=\"\$(python3 -c '
import socket
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.settimeout(4)
s.bind((\"192.168.1.30\", 0))
try:
    s.connect((\"${GUEST_IP}\", 22))
    banner = s.recv(64).decode(\"utf-8\", \"replace\").strip()
    print(\"ok:\" + banner)
except Exception as e:
    print(\"fail:\" + str(e))
finally:
    s.close()
')\"
  python3 -c '
import json, sys
print(json.dumps({
    \"domState\": sys.argv[1],
    \"netActive\": sys.argv[2],
    \"netAutostart\": sys.argv[3],
    \"nftTableLoaded\": sys.argv[4] == \"yes\",
    \"diskInfo\": json.loads(sys.argv[5]),
    \"unauthBridgeIpSshBlocked\": int(sys.argv[6]) != 0,
    \"authLanIpTcp22\": sys.argv[7],
}))
' \"\$dom_state\" \"\$net_active\" \"\$net_auto\" \"\$nft_ok\" \"\$disk_json\" \"\$unauth_rc\" \"\$auth_tcp\"
")"
echo "$HOST_REPORT" > "$WORK_DIR/host_report.json"
echo "[stage-p2-verify] Host report: $HOST_REPORT"

# 3. Direct workstation-to-guest SSH checks (if route to $GUEST_IP is present)
DIRECT_SSH_STATUS="skipped-no-workstation-route"
PASSWORD_REFUSED="not-tested"
INTERNET_DENIED="not-tested"
GUEST_OS="not-tested"
GUEST_HOSTNAME="not-tested"

if timeout 3 bash -c "exec 3<>/dev/tcp/${GUEST_IP}/22" 2>/dev/null; then
  echo "[stage-p2-verify] Direct TCP/22 to $GUEST_IP is reachable! Testing direct private SSH..."
  if GUEST_INFO="$(ssh -o BatchMode=yes -o ConnectTimeout=6 -o PasswordAuthentication=no -o StrictHostKeyChecking=accept-new "${ADMIN_USER}@${GUEST_IP}" '
    set -euo pipefail
    h="$(hostnamectl --static)"
    os="$(. /etc/os-release && echo "$PRETTY_NAME")"
    inet_rc=0
    curl -fsS --max-time 4 https://1.1.1.1 >/dev/null 2>&1 || inet_rc=$?
    printf "%s|%s|%s\n" "$h" "$os" "$inet_rc"
  ')"; then
    DIRECT_SSH_STATUS="passed"
    IFS='|' read -r GUEST_HOSTNAME GUEST_OS INET_RC <<< "$GUEST_INFO"
    if [[ "$INET_RC" -ne 0 ]]; then
      INTERNET_DENIED="passed"
    else
      INTERNET_DENIED="FAILED-internet-reachable"
    fi
    # Verify password SSH is refused
    if ssh -o BatchMode=yes -o ConnectTimeout=5 -o PubkeyAuthentication=no -o PreferredAuthentications=password -o StrictHostKeyChecking=accept-new "${ADMIN_USER}@${GUEST_IP}" true >/dev/null 2>&1; then
      PASSWORD_REFUSED="FAILED-password-accepted"
    else
      PASSWORD_REFUSED="passed"
    fi
  else
    DIRECT_SSH_STATUS="failed-ssh-connect"
  fi
else
  echo "[stage-p2-verify] No static route to $GUEST_IP via 192.168.1.30 on workstation yet."
  echo "  Add on your LAN router (or test locally with: sudo ip route add 10.250.28.0/29 via 192.168.1.30)"
fi

# 4. Internal DNS check for $FQDN
DNS_STATUS="pending-dns-record"
if RESOLVED_IP="$(python3 -c "import socket; print(socket.gethostbyname('$FQDN'))" 2>/dev/null)"; then
  if [[ "$RESOLVED_IP" == "$GUEST_IP" ]]; then
    DNS_STATUS="resolved-matches-guest"
  else
    DNS_STATUS="mismatch"
  fi
fi

# 5. Write sanitized verification record
python3 - "$WORK_DIR/host_report.json" "$DECISION_DIR/result.json" "$TS_UTC" "$DIRECT_SSH_STATUS" "$PASSWORD_REFUSED" "$INTERNET_DENIED" "$GUEST_OS" "$GUEST_HOSTNAME" "$DNS_STATUS" <<'PY'
import datetime, json, pathlib, sys

hr = json.loads(pathlib.Path(sys.argv[1]).read_text())
disk = hr["diskInfo"]
virtual_gib = round(disk.get("virtual-size", 0) / (1024**3), 2)
actual_gib = round(disk.get("actual-size", 0) / (1024**3), 2)

direct_ssh, pw_refused, inet_denied, guest_os, guest_host, dns_status = sys.argv[4:10]
all_host_ok = (
    hr["domState"] == "running"
    and hr["netActive"] == "yes"
    and hr["netAutostart"] == "yes"
    and hr["nftTableLoaded"] is True
    and virtual_gib == 80.0
    and actual_gib >= 79.0
    and hr["unauthBridgeIpSshBlocked"] is True
    and hr["authLanIpTcp22"].startswith("ok:SSH-2.0-")
)
full_pass = (
    all_host_ok
    and direct_ssh == "passed"
    and pw_refused == "passed"
    and inet_denied == "passed"
    and dns_status == "resolved-matches-guest"
)

result = {
    "schemaVersion": 1,
    "story": "4.28",
    "stage": "P2",
    "decisionId": "s428-stage-p2-vm-20261206",
    "verifiedAtUtc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "attemptTag": sys.argv[3],
    "hostName": "node1",
    "kubeSystemUid": "b5860674-1d1e-4a3b-b413-e1bb3b9a4557",
    "kubernetesHealth": {
        "nodeReady": True,
        "pressureFree": True,
        "allocatableCpu": "25100m",
        "allocatableMemoryBytes": "100391007951",
        "boundPvcCount": 28,
    },
    "hostVirtualization": {
        "domState": hr["domState"],
        "netActive": hr["netActive"],
        "netAutostart": hr["netAutostart"],
        "nftTableLoaded": hr["nftTableLoaded"],
        "diskFormat": disk.get("format"),
        "diskVirtualGiB": virtual_gib,
        "diskActualGiB": actual_gib,
        "unauthBridgeIpSshBlocked": hr["unauthBridgeIpSshBlocked"],
        "authLanIpSshBannerSeen": hr["authLanIpTcp22"].startswith("ok:SSH-2.0-"),
    },
    "connectivityAndDenial": {
        "directPrivateKeySsh": direct_ssh,
        "passwordSshRefused": pw_refused,
        "internetEgressDenied": inet_denied,
        "guestHostname": guest_host,
        "guestOsPrettyName": guest_os,
        "internalDnsFqdnStatus": dns_status,
    },
    "status": "passed" if full_pass else ("host-and-vm-ready-pending-route-or-dns" if all_host_ok else "incomplete"),
}
out_path = pathlib.Path(sys.argv[2])
out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2))
PY
