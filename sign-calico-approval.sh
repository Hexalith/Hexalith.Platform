#!/usr/bin/env bash
set -euo pipefail
umask 077

dir="/home/administrator/hexalith-management-evidence/rancher-discovery-preparation/s428-calico-order-20261205t083342z-request"
decision="$dir/approval.json"
expected_fp='SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk'

if (( $# > 1 )); then
  echo 'Usage: bash sign-calico-approval.sh [administrator-key-file]' >&2
  exit 2
fi

printf '%s  %s\n' \
  '6291e42b2462288b03c7f796eced8e8ceea30f25bcf1ace9cbee6f526826779b' "$decision" \
  '2bd4504cb3475d5287887741bccf904d6eacd75d2c2c77115f10d71b31e898b5' "$dir/input.json.age" \
  | sha256sum --check --strict

if [[ -e "$decision.sig" || -L "$decision.sig" ]]; then
  echo 'Signature already exists. Nothing overwritten.' >&2
  exit 1
fi

fingerprint() {
  ssh-keygen -E sha256 -lf "$1" | awk 'NR == 1 {print $2}'
}

if (( $# == 1 )); then
  key="$1"
  if [[ ! -f "$key" ]]; then
    echo 'Key file not found. Use the actual path, or omit it to use ssh-agent.' >&2
    exit 1
  fi
else
  if ! agent_keys="$(ssh-add -L)"; then
    echo 'No usable SSH agent identities. Load the signing key or pass its actual file path.' >&2
    exit 1
  fi
  signing_tmp="$(mktemp -d)"
  trap 'rm -f -- "$signing_tmp/agent.pub"; rmdir -- "$signing_tmp"' EXIT
  key="$signing_tmp/agent.pub"
  found=false
  while IFS= read -r candidate; do
    [[ -n "$candidate" ]] || continue
    printf '%s\n' "$candidate" > "$key"
    if [[ "$(fingerprint "$key")" == "$expected_fp" ]]; then
      found=true
      break
    fi
  done <<< "$agent_keys"
  if [[ "$found" != true ]]; then
    echo 'The pinned Administrator key is not loaded in ssh-agent.' >&2
    exit 1
  fi
fi

if [[ "$(fingerprint "$key")" != "$expected_fp" ]]; then
  echo 'Signing key does not match the pinned Administrator fingerprint.' >&2
  exit 1
fi

ssh-keygen -Y sign -f "$key" -n hexalith-rancher-discovery "$decision"
