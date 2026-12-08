#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

SUMMARY_PATH="${1:-$HOME/.config/hexalith/s428-stage-p2-rendered/sanitized-summary.json}"
SIGNING_KEY="${2:-${SIGNING_KEY:-}}"
WINDOW_HOURS="${WINDOW_HOURS:-4}"

PINNED_FP="SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk"
PRINCIPAL="jpiquot@itaneo.com"
NAMESPACE="hexalith-stage-p2-vm"
OUT_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p2-vm-20261206"
if [[ -e "$OUT_DIR/decision.json" || -e "$OUT_DIR/decision.json.sig" || -e "$OUT_DIR/SHA256SUMS" ]]; then
  echo "ERROR: Refusing to overwrite committed signed historical decision artifacts in $OUT_DIR." >&2
  exit 1
fi

if [[ ! -f "$SUMMARY_PATH" ]]; then
  echo "ERROR: Sanitized summary not found: $SUMMARY_PATH" >&2
  echo "Run stage_p2_vm.py render first. See eng/cluster-management/RANCHER-STAGE-P2-VM.md" >&2
  exit 1
fi

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

# 1. Locate pinned signing key
USE_AGENT=0
PUB_LINE=""
if [[ -n "$SIGNING_KEY" ]]; then
  ssh-keygen -lf "$SIGNING_KEY" | grep -Fq "$PINNED_FP" || {
    echo "ERROR: $SIGNING_KEY does not match pinned fingerprint $PINNED_FP" >&2
    exit 1
  }
  if [[ "$SIGNING_KEY" == *.pub ]]; then
    PUB_LINE="$(cat "$SIGNING_KEY")"
    USE_AGENT=1
  elif [[ -f "${SIGNING_KEY}.pub" ]]; then
    PUB_LINE="$(cat "${SIGNING_KEY}.pub")"
  else
    PUB_LINE="$(ssh-keygen -yf "$SIGNING_KEY")"
  fi
else
  if ssh-add -L >/dev/null 2>&1; then
    while IFS= read -r line; do
      if printf '%s\n' "$line" | ssh-keygen -lf - | grep -Fq "$PINNED_FP"; then
        PUB_LINE="$line"
        printf '%s\n' "$PUB_LINE" > "$TMP_DIR/pinned.pub"
        SIGNING_KEY="$TMP_DIR/pinned.pub"
        USE_AGENT=1
        break
      fi
    done < <(ssh-add -L)
  fi
  if [[ -z "$PUB_LINE" ]]; then
    for pub in "$HOME"/.ssh/*.pub; do
      [[ -f "$pub" ]] || continue
      if ssh-keygen -lf "$pub" | grep -Fq "$PINNED_FP"; then
        PUB_LINE="$(cat "$pub")"
        SIGNING_KEY="${pub%.pub}"
        break
      fi
    done
  fi
fi

if [[ -z "$SIGNING_KEY" || -z "$PUB_LINE" ]]; then
  echo "ERROR: Pinned key $PINNED_FP not found in ssh-agent or ~/.ssh/*.pub." >&2
  echo "Usage: $0 <path-to-sanitized-summary.json> [/path/to/signing_key]" >&2
  exit 1
fi

# 2. Build Stage P2 decision.json bound to verified prerequisite & rendered artifact digests
mkdir -p "$OUT_DIR"
python3 - "$SUMMARY_PATH" "$OUT_DIR/decision.json" "$WINDOW_HOURS" <<'PY'
import datetime, hashlib, json, pathlib, sys

summary_path = pathlib.Path(sys.argv[1])
out_path = pathlib.Path(sys.argv[2])
window_hours = int(sys.argv[3])

def require(cond, msg):
    if not cond:
        raise SystemExit(f"ERROR: {msg}")

summary = json.loads(summary_path.read_text(encoding="utf-8"))
require(summary.get("stage") == "P2", "Unexpected stage in summary")
env = summary["sanitizedEnvelope"]
require(env["natEnabled"] is False, "natEnabled must be False")
require(env["publicIpOrRoute"] is False, "publicIpOrRoute must be False")
require(env["preallocated"] is True, "preallocated must be True")
require(env["openEbsExcluded"] is True, "openEbsExcluded must be True")
require(env["sshPasswordAuth"] is False, "sshPasswordAuth must be False")
require(env["objectLockImmutable"] is True, "objectLockImmutable must be True")

prereqs = {
    "calico_baseline_decision_json": "_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-calico-baseline-20261206/decision.json",
    "placement_policy_decision_json": "_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-placement-policy-20261206/decision.json",
    "stage_p1_result_json": "_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p1-kubelet-20261206/result.json",
    "stage_p2_vm_py": "eng/cluster-management/stage_p2_vm.py",
}
prereq_hashes = {
    k: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
    for k, p in prereqs.items()
}

now = datetime.datetime.now(datetime.timezone.utc)
end = now + datetime.timedelta(hours=window_hours)

decision = {
    "schemaVersion": 1,
    "story": "4.28",
    "decisionId": "s428-stage-p2-vm-20261206",
    "stage": "P2",
    "mode": "bounded-live-guest-allocation-and-private-network",
    "approver": "Administrator",
    "principal": "jpiquot@itaneo.com",
    "pinnedKeyFingerprint": "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk",
    "signatureNamespace": "hexalith-stage-p2-vm",
    "decidedAtUtc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "windowStartUtc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "windowEndUtc": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "target": {
        "kubeSystemUid": "b5860674-1d1e-4a3b-b413-e1bb3b9a4557",
        "hostName": "node1",
        "bridgeName": "virbr-mgmt",
        "nftablesTable": "inet hexalith_stage_p2_mgmt",
        "physicalNicUnmodified": True,
    },
    "prerequisitesSha256": prereq_hashes,
    "privateBindingsSha256": summary["privateBindingsSha256"],
    "renderedArtifactsSha256": summary["renderedArtifactsSha256"],
    "sanitizedEnvelope": summary["sanitizedEnvelope"],
    "liveOperationsAuthorized": True,
    "authorizedScope": "stage-p2-libvirtd-virbr-mgmt-nftables-and-ubuntu-24-04-guest-allocation-only",
    "holdsReleased": [
        "story-4.28-stage-p2-private-bindings-and-guest-allocation"
    ],
    "holdsRetained": [
        "story-4.28-artifact-requalification-and-sbom-gate",
        "story-4.28-rancher-installation-and-import",
        "story-4.28-named-native-credential-and-legacy-cleanup",
        "story-4.28-isolated-management-restore",
        "story-4.28-completion",
        "story-4.14-staging-foundation",
        "g1",
    ],
}
out_path.write_text(json.dumps(decision, indent=2) + "\n", encoding="utf-8")
print(f"Wrote {out_path} (window={decision['windowStartUtc']}..{decision['windowEndUtc']})")
PY

# 3. Detached SSH signature
rm -f "$OUT_DIR/decision.json.sig"
if [[ "$USE_AGENT" -eq 1 ]]; then
  ssh-keygen -Y sign -U -f "$SIGNING_KEY" -n "$NAMESPACE" "$OUT_DIR/decision.json"
else
  ssh-keygen -Y sign -f "$SIGNING_KEY" -n "$NAMESPACE" "$OUT_DIR/decision.json"
fi

# 4. Verify offline
printf '%s %s\n' "$PRINCIPAL" "$PUB_LINE" > "$TMP_DIR/allowed_signers"
ssh-keygen -Y verify \
  -f "$TMP_DIR/allowed_signers" \
  -I "$PRINCIPAL" \
  -n "$NAMESPACE" \
  -s "$OUT_DIR/decision.json.sig" \
  < "$OUT_DIR/decision.json"

# 5. Generate and verify SHA256SUMS
(
  cd "$OUT_DIR"
  sha256sum decision.json decision.json.sig > SHA256SUMS
  sha256sum -c SHA256SUMS
  cat SHA256SUMS
)
