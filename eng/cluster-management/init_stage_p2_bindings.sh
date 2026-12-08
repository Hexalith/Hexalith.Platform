#!/usr/bin/env bash
set -euo pipefail

OUT_FILE="${1:-$HOME/.config/hexalith/s428-stage-p2-bindings.json}"
OUT_DIR="$(dirname "$OUT_FILE")"

# Guard: never allow writing private bindings inside the Git checkout or via symlinks
# Validate BEFORE creating any directory or changing permissions.
REPO_ROOT="$(cd -P "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)"
python3 - "$REPO_ROOT" "$OUT_FILE" <<'PY'
import pathlib, sys
repo = pathlib.Path(sys.argv[1]).resolve()
out_file = pathlib.Path(sys.argv[2]).absolute()
for part in (out_file, *out_file.parents):
    if part.is_symlink():
        raise SystemExit(f"ERROR: Refusing symlink component in Stage P2 bindings path ({part}).")
resolved = out_file.resolve()
if resolved == repo or repo in resolved.parents:
    raise SystemExit(f"ERROR: Refusing to create private Stage P2 bindings inside the Git repository ({resolved}).")
PY

if [[ -e "$OUT_FILE" ]]; then
  echo "Private bindings file already exists: $OUT_FILE (not overwriting)."
  exit 0
fi

umask 077
if [[ ! -d "$OUT_DIR" ]]; then
  mkdir -p "$OUT_DIR"
  chmod 700 "$OUT_DIR"
fi

# Auto-detect pinned Administrator SSH public key if available in ssh-agent or ~/.ssh/*.pub
PINNED_FP="SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk"
DETECTED_PUBKEY="<REPLACE_WITH_ADMIN_SSH_PUBLIC_KEY>"
if ssh-add -L >/dev/null 2>&1; then
  while IFS= read -r line; do
    if printf '%s\n' "$line" | ssh-keygen -lf - | grep -Fq "$PINNED_FP"; then
      DETECTED_PUBKEY="$line"
      break
    fi
  done < <(ssh-add -L)
fi
if [[ "$DETECTED_PUBKEY" == "<REPLACE_WITH_ADMIN_SSH_PUBLIC_KEY>" ]]; then
  for pub in "$HOME"/.ssh/*.pub; do
    [[ -f "$pub" ]] || continue
    if ssh-keygen -lf "$pub" | grep -Fq "$PINNED_FP"; then
      DETECTED_PUBKEY="$(cat "$pub")"
      break
    fi
  done
fi

python3 - "$OUT_FILE" "$DETECTED_PUBKEY" <<'PY'
import json, os, sys

out_file, pubkey = sys.argv[1], sys.argv[2]
payload = {
    "guest": {
        "vmName": "rancher-mgmt",
        "vcpu": 4,
        "memoryGiB": 16,
        "diskGiB": 80,
        "preallocated": True,
        "diskPath": "/var/lib/libvirt/images/rancher-mgmt.qcow2",
        "adminUser": "jpiquot",
        "sshPasswordAuth": False,
        "adminSshAuthorizedKeys": [pubkey],
        "ubuntuIsoPath": "/var/lib/libvirt/images/ubuntu-24.04.5-live-server-amd64.iso",
        "ubuntuIsoSha256": "<REPLACE_WITH_64_HEX_UBUNTU_24_04_ISO_SHA256>",
    },
    "network": {
        "bridgeName": "virbr-mgmt",
        "natEnabled": False,
        "publicIpOrRoute": False,
        "subnetCidr": "10.250.28.0/29",
        "hostBridgeIp": "10.250.28.1",
        "guestIp": "10.250.28.2",
        "existingNonOverlappingCidrs": [
            "192.168.1.0/24",
            "10.233.64.0/18",
            "10.233.0.0/18",
        ],
    },
    "dnsAndCa": {
        "fqdn": "rancher.mgmt.hexalith.com",
        "internalDnsServers": ["192.168.1.1"],
        "dnsOwner": "Administrator",
        "caStrategy": "reuse-existing-internal-private-ca-or-dedicated-offline-root-ca",
        "tlsCustodyPath": "<REPLACE_WITH_ENCRYPTED_AGE_CUSTODY_PATH_OUTSIDE_GIT>",
    },
    "firewall": {
        "adminAllowedCidrs": ["192.168.1.0/24"],
        "downstreamAgentSourceCidrs": [
            "192.168.1.30/32",
            "10.233.64.0/18",
        ],
        "keycloakEndpointCidrs": ["192.168.1.30/32"],
        "ntpCidrs": ["192.168.1.1/32"],
        "backupEndpointCidrs": ["<REPLACE_WITH_S3_BACKUP_ENDPOINT_CIDR>"],
    },
    "costAndBackup": {
        "electricityTariffEurPerKwh": 0.20,
        "backupProvider": "<REPLACE_WITH_IMMUTABLE_S3_PROVIDER_NAME>",
        "backupBucket": "<REPLACE_WITH_DEDICATED_S3_BUCKET_NAME>",
        "objectLockImmutable": True,
        "retentionDays": 30,
        "estimatedMonthlyBackupCostEur": 2.00,
    },
}
flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
fd = os.open(out_file, flags, 0o600)
try:
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, indent=2) + "\n")
except BaseException:
    try:
        os.unlink(out_file)
    except OSError:
        pass
    raise
PY
chmod 600 "$OUT_FILE"
echo "Created private Stage P2 bindings template (mode 0600, outside Git): $OUT_FILE"
echo "1. Edit $OUT_FILE and replace every <REPLACE_...> value with your real private inputs."
echo "2. Validate & render offline:"
echo "   python3 eng/cluster-management/stage_p2_vm.py render --bindings '$OUT_FILE' --out-dir '$HOME/.config/hexalith/s428-stage-p2-rendered'"
echo "3. Sign Stage P2 decision:"
echo "   ./eng/cluster-management/sign_stage_p2_decision.sh '$HOME/.config/hexalith/s428-stage-p2-rendered/sanitized-summary.json'"
