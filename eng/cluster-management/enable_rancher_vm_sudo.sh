#!/usr/bin/env bash
set -euo pipefail

# One-shot helper to enable passwordless sudo for jpiquot inside rancher-mgmt
# (needed because autoinstall locked jpiquot's password '!' for key-only SSH).
# Installs ZERO packages on node1: extracts guest /boot vmlinuz+initrd read-only,
# runs a 10s isolated QEMU init=/bin/sh patch with visudo -cf + remount,ro + sync,
# then starts rancher-mgmt via libvirt.

SSH_TARGET="${1:-jpiquot@192.168.1.30}"
VM_NAME="rancher-mgmt"
DISK_PATH="/var/lib/libvirt/images/rancher-mgmt.qcow2"

if ssh -o BatchMode=yes -o ConnectTimeout=5 rancher.mgmt.hexalith.com 'sudo -n true' 2>/dev/null; then
  echo "[sudo-setup] Passwordless sudo is ALREADY enabled on rancher.mgmt.hexalith.com."
  exit 0
fi

WORK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/s428-vm-sudo.XXXXXX")"
chmod 700 "$WORK_DIR"
SSH_CTL="$WORK_DIR/ssh.sock"
SSH_OPTS=(-o ConnectTimeout=10 -o ControlMaster=auto -o "ControlPath=$SSH_CTL" -o ControlPersist=180)
cleanup() {
  unset SUDO_PW 2>/dev/null || true
  ssh -o "ControlPath=$SSH_CTL" -O exit "$SSH_TARGET" >/dev/null 2>&1 || true
  rm -rf "$WORK_DIR"
}
trap cleanup EXIT

echo "[sudo-setup] Connecting to $SSH_TARGET..."
ssh "${SSH_OPTS[@]}" "$SSH_TARGET" true
USE_SUDO_STDIN=0
SUDO_PW=""
if ! ssh "${SSH_OPTS[@]}" "$SSH_TARGET" 'sudo -n true' 2>/dev/null; then
  read -r -s -p "[sudo-setup] Remote sudo password for $SSH_TARGET (RAM only): " SUDO_PW
  echo
  printf '%s\n' "$SUDO_PW" | ssh "${SSH_OPTS[@]}" "$SSH_TARGET" 'sudo -S -p "" true'
  USE_SUDO_STDIN=1
fi

cat > "$WORK_DIR/remote_patch.sh" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C

VM_NAME="rancher-mgmt"
DISK_PATH="/var/lib/libvirt/images/rancher-mgmt.qcow2"

MNT="$(mktemp -d /tmp/rancher-boot-mnt.XXXXXX)"
BOOT_TMP="$(mktemp -d /tmp/rancher-boot-tmp.XXXXXX)"
cleanup_remote() {
  umount "$MNT" 2>/dev/null || true
  rmdir "$MNT" 2>/dev/null || true
  qemu-nbd --disconnect /dev/nbd0 2>/dev/null || true
  rm -rf "$BOOT_TMP" 2>/dev/null || true
}
trap cleanup_remote EXIT

if [[ "$(virsh domstate "$VM_NAME" | xargs)" == "running" ]]; then
  echo "[node1] Shutting down $VM_NAME cleanly..."
  virsh shutdown "$VM_NAME"
  for _ in $(seq 1 30); do
    [[ "$(virsh domstate "$VM_NAME" | xargs)" == "shut off" ]] && break
    sleep 2
  done
  [[ "$(virsh domstate "$VM_NAME" | xargs)" == "shut off" ]] || { echo "ERROR: VM did not shut down cleanly." >&2; exit 1; }
fi

echo "[node1] Reading guest /boot kernel & initrd read-only from $DISK_PATH..."
modprobe nbd max_part=8
qemu-nbd --read-only --connect=/dev/nbd0 "$DISK_PATH"
partprobe /dev/nbd0 2>/dev/null || true
sleep 2

BOOT_DEV=""
for part in $(lsblk -lnpo NAME,FSTYPE /dev/nbd0 | awk '$2=="ext4" {print $1}'); do
  if mount -o ro "$part" "$MNT" 2>/dev/null; then
    if [[ -f "$MNT/vmlinuz" && -f "$MNT/initrd.img" ]]; then
      BOOT_DEV="$part"
      cp -L "$MNT/vmlinuz" "$BOOT_TMP/vmlinuz"
      cp -L "$MNT/initrd.img" "$BOOT_TMP/initrd.img"
      ROOT_ARG="$(grep -m1 'linux[[:space:]]\+/vmlinuz' "$MNT/grub/grub.cfg" 2>/dev/null | grep -o 'root=[^ ]*' || echo 'root=/dev/mapper/ubuntu--vg-ubuntu--lv')"
      umount "$MNT"
      break
    fi
    umount "$MNT" 2>/dev/null || true
  fi
done
qemu-nbd --disconnect /dev/nbd0
rmdir "$MNT" 2>/dev/null || true

[[ -n "$BOOT_DEV" ]] || { echo "ERROR: Could not locate guest /boot with vmlinuz+initrd.img." >&2; exit 1; }
echo "[node1] Extracted guest kernel/initrd ($ROOT_ARG); running isolated one-shot QEMU sudoers patch..."

(
  sleep 8
  printf '\nmount -t proc proc /proc 2>/dev/null || true\n'
  printf 'printf "jpiquot ALL=(ALL) NOPASSWD:ALL\\n" > /etc/sudoers.d/90-jpiquot-nopasswd\n'
  printf 'chown 0:0 /etc/sudoers.d/90-jpiquot-nopasswd && chmod 0440 /etc/sudoers.d/90-jpiquot-nopasswd\n'
  printf 'visudo -cf /etc/sudoers.d/90-jpiquot-nopasswd && sync && echo __SUDO_PATCH_OK__\n'
  printf 'mount -o remount,ro / 2>/dev/null || true\n'
  printf 'echo 1 > /proc/sys/kernel/sysrq 2>/dev/null || true\n'
  printf 'echo o > /proc/sysrq-trigger\n'
  sleep 5
) | timeout 45 qemu-system-x86_64 \
      -enable-kvm -m 1024 -smp 2 \
      -drive "file=${DISK_PATH},format=qcow2,if=virtio" \
      -kernel "$BOOT_TMP/vmlinuz" \
      -initrd "$BOOT_TMP/initrd.img" \
      -append "${ROOT_ARG} rw console=ttyS0,115200n8 init=/bin/sh" \
      -display none -serial stdio -monitor none -no-reboot > "$BOOT_TMP/console.log" 2>&1 || true

if ! grep -Fq "__SUDO_PATCH_OK__" "$BOOT_TMP/console.log"; then
  echo "ERROR: One-shot QEMU sudoers patch did not confirm __SUDO_PATCH_OK__." >&2
  tail -n 30 "$BOOT_TMP/console.log" >&2 || true
  exit 1
fi

rm -rf "$BOOT_TMP"
trap - EXIT

echo "[node1] Verified __SUDO_PATCH_OK__! Starting $VM_NAME via libvirt..."
virsh start "$VM_NAME"
EOF

REMOTE_SCRIPT="/tmp/s428-patch-sudo.$$.sh"
ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "umask 077 && cat > '$REMOTE_SCRIPT' && chmod 700 '$REMOTE_SCRIPT'" < "$WORK_DIR/remote_patch.sh"

echo "[sudo-setup] Executing isolated QEMU sudoers patch on $SSH_TARGET..."
if [[ "$USE_SUDO_STDIN" -eq 1 ]]; then
  printf '%s\n' "$SUDO_PW" | ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "sudo -S -p '' bash '$REMOTE_SCRIPT'; rc=\$?; rm -f '$REMOTE_SCRIPT'; exit \$rc"
else
  ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "sudo -n bash '$REMOTE_SCRIPT'; rc=\$?; rm -f '$REMOTE_SCRIPT'; exit \$rc"
fi

echo "[sudo-setup] Waiting up to 60s for SSH on rancher.mgmt.hexalith.com..."
READY=0
for _ in $(seq 1 30); do
  if timeout 2 bash -c 'exec 3<>/dev/tcp/10.250.28.2/22' 2>/dev/null; then
    READY=1
    break
  fi
  sleep 2
done
[[ "$READY" -eq 1 ]] || { echo "ERROR: rancher-mgmt did not answer on TCP/22 within 60s." >&2; exit 1; }

ssh rancher.mgmt.hexalith.com 'hostnamectl --static && sudo -n id'
echo "[sudo-setup] SUCCESS! Passwordless sudo is active on rancher.mgmt.hexalith.com."
