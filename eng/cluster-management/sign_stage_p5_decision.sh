#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

if [[ -z "${SSH_AUTH_SOCK:-}" && -S "$HOME/.ssh/agent.sock" ]]; then
  export SSH_AUTH_SOCK="$HOME/.ssh/agent.sock"
fi

SIGNING_KEY="${1:-${SIGNING_KEY:-}}"
WINDOW_HOURS="${WINDOW_HOURS:-4}"

PINNED_FP="SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk"
PRINCIPAL="jpiquot@itaneo.com"
NAMESPACE="hexalith-stage-p5-auth"
OUT_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p5-auth-20261206"
if [[ -e "$OUT_DIR/decision.json" || -e "$OUT_DIR/decision.json.sig" || -e "$OUT_DIR/SHA256SUMS" ]]; then
  echo "ERROR: Refusing to overwrite committed signed historical decision artifacts in $OUT_DIR." >&2
  exit 1
fi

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
python3 - "$OUT_DIR/decision.json" "$WINDOW_HOURS" <<'PY'
import datetime, hashlib, json, pathlib, sys

out = pathlib.Path(sys.argv[1])
hours = int(sys.argv[2])

def fsha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

now = datetime.datetime.now(datetime.timezone.utc)
end = now + datetime.timedelta(hours=hours)

decision = {
    "schemaVersion": 1,
    "story": "4.28",
    "decisionId": "s428-stage-p5-auth-20261206",
    "stage": "P5",
    "mode": "rancher-bootstrap-keycloak-oidc-mfa-and-disable-local-signin",
    "approver": "Administrator",
    "principal": "jpiquot@itaneo.com",
    "pinnedKeyFingerprint": "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk",
    "signatureNamespace": "hexalith-stage-p5-auth",
    "decidedAtUtc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "windowStartUtc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "windowEndUtc": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "prerequisitesSha256": {
        "stage_p4_result_json": fsha("_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p4-install-20261206/result.json"),
        "stage_p5_runbook_md": fsha("eng/cluster-management/RANCHER-STAGE-P5-AUTH.md"),
        "stage_p5_runner_sh": fsha("eng/cluster-management/run_stage_p5_auth.sh"),
        "node1_nft_keycloak_patch_sh": fsha("eng/cluster-management/patch_node1_nft_keycloak_egress.sh"),
    },
    "target": {
        "vmName": "rancher-mgmt",
        "fqdn": "rancher.mgmt.hexalith.com",
        "rancherVersion": "v2.16.0",
        "oidcProvider": "keycloakoidc",
        "keycloakIssuer": "https://auth.tache.ai/realms/tache",
        "keycloakClientId": "rancher-mgmt",
        "keycloakMfaFlowOverride": "browser-require-mfa",
        "accessMode": "restricted",
        "soleAdminSubjectUuid": "5eec1154-ae14-4041-8c08-3c51df8e5550",
        "deputyAuthorized": False,
        "disableLocalSignIn": True,
        "revokeLocalApiKeys": True,
        "keycloakUnavailableDrill": "rancher-mgmt-ufw-only-zero-production-impact",
        "downstreamClusterWorkloadsMutated": False,
    },
    "liveOperationsAuthorized": True,
    "authorizedScope": "stage-p5-rancher-bootstrap-keycloak-oidc-mfa-hide-local-and-drill-only",
    "holdsReleased": [
        "story-4.28-rancher-keycloak-oidc-mfa-and-no-local-signin"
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
