#!/usr/bin/env bash
set -euo pipefail

PINNED_FP="SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk"
KEY_PATH=""
for p in "$HOME"/.ssh/*.pub; do
  [[ -f "$p" ]] || continue
  if ssh-keygen -lf "$p" 2>/dev/null | grep -Fq "$PINNED_FP"; then
    KEY_PATH="${p%.pub}"
    break
  fi
done

if [[ -z "$KEY_PATH" ]]; then
  echo "ERROR: No key matching $PINNED_FP found in ~/.ssh/*.pub" >&2
  exit 1
fi

echo "Found pinned key: $KEY_PATH"
mkdir -p "$HOME/.ssh"
chmod 700 "$HOME/.ssh"
touch "$HOME/.ssh/config"
chmod 600 "$HOME/.ssh/config"

if ! grep -Fq "Host rancher.mgmt.hexalith.com 10.250.28.2" "$HOME/.ssh/config"; then
  printf '\nHost rancher.mgmt.hexalith.com 10.250.28.2\n    User jpiquot\n    IdentityFile %s\n    IdentitiesOnly yes\n' "$KEY_PATH" >> "$HOME/.ssh/config"
  echo "Added Host rancher.mgmt.hexalith.com 10.250.28.2 to ~/.ssh/config"
else
  echo "Entry already present in ~/.ssh/config"
fi

echo "Testing SSH key-only login and sudo on rancher.mgmt.hexalith.com..."
ssh rancher.mgmt.hexalith.com 'hostnamectl --static && (sudo -n true && echo SUDO_OK || echo NEED_SUDO)'
