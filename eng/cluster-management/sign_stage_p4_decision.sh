#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

BUNDLE_DIR="${STAGE_P4_BUNDLE_DIR:-$HOME/.config/hexalith/s428-stage-p4-bundle}"
TLS_DIR="${STAGE_P4_TLS_DIR:-$HOME/.config/hexalith/rancher-mgmt-tls}"
SIGNING_KEY="${1:-${SIGNING_KEY:-}}"
WINDOW_HOURS="${WINDOW_HOURS:-4}"

PINNED_FP="SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk"
PRINCIPAL="jpiquot@itaneo.com"
NAMESPACE="hexalith-stage-p4-install"
OUT_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p4-install-20261206"
if [[ -e "$OUT_DIR/decision.json" || -e "$OUT_DIR/decision.json.sig" || -e "$OUT_DIR/SHA256SUMS" ]]; then
  echo "ERROR: Refusing to overwrite committed signed historical decision artifacts in $OUT_DIR." >&2
  exit 1
fi

(cd "$BUNDLE_DIR" && sha256sum -c SHA256SUMS >/dev/null)
openssl verify -CAfile "$TLS_DIR/ca.crt" "$TLS_DIR/tls.crt" >/dev/null

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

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
  exit 1
fi

mkdir -p "$OUT_DIR"
python3 - "$BUNDLE_DIR" "$TLS_DIR" "$OUT_DIR/decision.json" "$WINDOW_HOURS" <<'PY'
import datetime, hashlib, json, pathlib, sys

bundle = pathlib.Path(sys.argv[1])
tls = pathlib.Path(sys.argv[2])
out = pathlib.Path(sys.argv[3])
hours = int(sys.argv[4])

def fsha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

now = datetime.datetime.now(datetime.timezone.utc)
end = now + datetime.timedelta(hours=hours)

decision = {
    "schemaVersion": 1,
    "story": "4.28",
    "decisionId": "s428-stage-p4-install-20261206",
    "stage": "P4",
    "mode": "bounded-airgap-k3s-rancher-backup-install-on-mgmt-vm",
    "approver": "Administrator",
    "principal": "jpiquot@itaneo.com",
    "pinnedKeyFingerprint": "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk",
    "signatureNamespace": "hexalith-stage-p4-install",
    "decidedAtUtc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "windowStartUtc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "windowEndUtc": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "prerequisitesSha256": {
        "stage_p3_artifact_ledger_json": fsha("_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p3-artifacts-20261206/artifact-ledger.json"),
        "stage_p3_decision_json": fsha("_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p3-artifacts-20261206/decision.json"),
        "stage_p4_bundle_sha256sums": fsha(bundle / "SHA256SUMS"),
        "private_ca_crt": fsha(tls / "ca.crt"),
        "server_tls_crt": fsha(tls / "tls.crt"),
    },
    "target": {
        "vmName": "rancher-mgmt",
        "fqdn": "rancher.mgmt.hexalith.com",
        "k3sVersion": "v1.36.7+k3s1",
        "k3sDatastore": "sqlite-single-node",
        "rancherVersion": "v2.16.0",
        "rancherReplicas": 1,
        "backupOperatorChart": "111.0.0+up12.0.0",
        "helmVersion": "v3.22.1",
        "tlsSource": "secret-with-private-ca-no-cert-manager",
        "downstreamClusterMutated": False,
    },
    "liveOperationsAuthorized": True,
    "authorizedScope": "stage-p4-rancher-mgmt-vm-k3s-rancher-backup-install-only",
    "holdsReleased": [
        "story-4.28-rancher-management-install"
    ],
    "holdsRetained": [
        "story-4.28-downstream-cluster-import",
        "story-4.28-named-native-credential-and-legacy-cleanup",
        "story-4.28-isolated-management-restore",
        "story-4.28-completion",
        "story-4.14-staging-foundation",
        "g1",
    ],
}
out.write_text(json.dumps(decision, indent=2) + "\n", encoding="utf-8")
print(f"Wrote {out} (window={decision['windowStartUtc']}..{decision['windowEndUtc']})")
PY

rm -f "$OUT_DIR/decision.json.sig"
if [[ "$USE_AGENT" -eq 1 ]]; then
  ssh-keygen -Y sign -U -f "$SIGNING_KEY" -n "$NAMESPACE" "$OUT_DIR/decision.json"
else
  ssh-keygen -Y sign -f "$SIGNING_KEY" -n "$NAMESPACE" "$OUT_DIR/decision.json"
fi

printf '%s %s\n' "$PRINCIPAL" "$PUB_LINE" > "$TMP_DIR/allowed_signers"
ssh-keygen -Y verify \
  -f "$TMP_DIR/allowed_signers" \
  -I "$PRINCIPAL" \
  -n "$NAMESPACE" \
  -s "$OUT_DIR/decision.json.sig" \
  < "$OUT_DIR/decision.json"

(
  cd "$OUT_DIR"
  sha256sum decision.json decision.json.sig > SHA256SUMS
  sha256sum -c SHA256SUMS
  cat SHA256SUMS
)
