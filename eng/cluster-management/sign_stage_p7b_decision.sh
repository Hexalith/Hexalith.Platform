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
NAMESPACE="hexalith-stage-p7b-legacy-cleanup"
OUT_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p7b-legacy-cleanup-20261206"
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

p7a = json.loads(pathlib.Path("_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p7a-native-cert-20261206/result.json").read_text())
if p7a.get("status") != "passed":
    raise SystemExit("ERROR: Stage P7A must pass before signing Stage P7B!")

now = datetime.datetime.now(datetime.timezone.utc)
end = now + datetime.timedelta(hours=hours)

decision = {
    "schemaVersion": 1,
    "story": "4.28",
    "decisionId": "s428-stage-p7b-legacy-cleanup-20261206",
    "stage": "P7B",
    "mode": "exact-cleanup-four-retained-legacy-jpiquot-objects",
    "approver": "Administrator",
    "principal": "jpiquot@itaneo.com",
    "pinnedKeyFingerprint": "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk",
    "signatureNamespace": "hexalith-stage-p7b-legacy-cleanup",
    "decidedAtUtc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "windowStartUtc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "windowEndUtc": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "prerequisitesSha256": {
        "stage_p7a_result_json": fsha("_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p7a-native-cert-20261206/result.json"),
        "stage_p7b_runbook_md": fsha("eng/cluster-management/RANCHER-STAGE-P7B-LEGACY-CLEANUP.md"),
        "stage_p7b_runner_sh": fsha("eng/cluster-management/run_stage_p7b_legacy_cleanup.sh"),
    },
    "replacementNativeIdentity": {
        "commonName": "hexalith-admin-jpiquot-20261206",
        "clusterRoleBinding": "hexalith-native-admin-jpiquot-20261206",
        "clusterRoleBindingUid": p7a["finalBindingReadback"]["uid"],
    },
    "exactRemovalTargets": [
        {
            "order": 1,
            "apiVersion": "rbac.authorization.k8s.io/v1",
            "kind": "ClusterRoleBinding",
            "name": "jpiquot-cluster-admin",
            "uid": "fe4fd46f-c040-4719-931f-b9af54cedcde",
            "resourceVersion": "8310",
            "expectedOwnerUid": "95c50881-600d-42cf-8d66-52956fa34694",
            "finalizerRemovalAuthorized": None,
        },
        {
            "order": 2,
            "apiVersion": "iam.kubesphere.io/v1beta1",
            "kind": "GlobalRoleBinding",
            "name": "jpiquot-platform-admin",
            "uid": "95c50881-600d-42cf-8d66-52956fa34694",
            "resourceVersion": "8304",
            "finalizerRemovalAuthorized": "finalizers.kubesphere.io/globalrolebindings",
        },
        {
            "order": 3,
            "apiVersion": "iam.kubesphere.io/v1beta1",
            "kind": "User",
            "name": "jpiquot",
            "uid": "0a138b8e-cd87-4d62-ae7e-0f73b194773d",
            "resourceVersion": "25663947",
            "finalizerRemovalAuthorized": "finalizers.kubesphere.io/users",
        },
        {
            "order": 4,
            "apiVersion": "v1",
            "kind": "Secret",
            "namespace": "kubesphere-system",
            "name": "kubeconfig-jpiquot",
            "uid": "41fb8295-bee3-439c-8f9d-7dec999b87ae",
            "resourceVersion": "8345",
            "finalizerRemovalAuthorized": None,
        },
    ],
    "explicitFinalizerDecisions": {
        "finalizers.kubesphere.io/globalrolebindings": {
            "objectUid": "95c50881-600d-42cf-8d66-52956fa34694",
            "authorized": True,
        },
        "finalizers.kubesphere.io/users": {
            "objectUid": "0a138b8e-cd87-4d62-ae7e-0f73b194773d",
            "authorized": True,
        },
    },
    "loginRecordVerifyAbsentOnly": "jpiquot-dgjhn",
    "liveOperationsAuthorized": True,
    "authorizedScope": "stage-p7b-exact-four-legacy-jpiquot-objects-and-two-named-finalizers-only",
    "holdsReleased": [
        "story-4.28-legacy-jpiquot-exact-cleanup"
    ],
    "holdsRetained": [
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
