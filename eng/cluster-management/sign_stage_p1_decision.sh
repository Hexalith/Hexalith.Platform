#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

PINNED_FP="SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk"
PRINCIPAL="jpiquot@itaneo.com"
NAMESPACE="hexalith-stage-p1-kubelet"
DOC="eng/cluster-management/RANCHER-STAGE-P1-KUBELET.md"
OUT_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p1-kubelet-20261206"
if [[ -e "$OUT_DIR/decision.json" || -e "$OUT_DIR/decision.json.sig" || -e "$OUT_DIR/SHA256SUMS" ]]; then
  echo "ERROR: Refusing to overwrite committed signed historical decision artifacts in $OUT_DIR." >&2
  exit 1
fi
WINDOW_HOURS="${WINDOW_HOURS:-2}"

SIGNING_KEY="${1:-${SIGNING_KEY:-}}"

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

# 1. Locate the pinned signing key (CLI arg / env SIGNING_KEY, ssh-agent, or ~/.ssh/*.pub)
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
  echo "Usage: $0 [/path/to/signing_key]" >&2
  exit 1
fi

# 2. Extract decision.json, verify prerequisite SHA-256 digests on disk, and stamp UTC window
mkdir -p "$OUT_DIR"
python3 - "$DOC" "$OUT_DIR/decision.json" "$WINDOW_HOURS" <<'PY'
import datetime, hashlib, json, pathlib, re, sys

doc_path = pathlib.Path(sys.argv[1])
out_path = pathlib.Path(sys.argv[2])
window_hours = int(sys.argv[3])

m = re.search(r"```json\n(.*?)\n```", doc_path.read_text(encoding="utf-8"), re.S)
if not m:
    raise SystemExit("ERROR: JSON payload not found in RANCHER-STAGE-P1-KUBELET.md")
data = json.loads(m.group(1))

prereq_paths = {
    "calico_baseline_decision_json": "_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-calico-baseline-20261206/decision.json",
    "placement_policy_decision_json": "_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-placement-policy-20261206/decision.json",
    "placement_decision_md": "eng/cluster-management/RANCHER-PLACEMENT-DECISION.md",
    "stage_p1_kubelet_py": "eng/cluster-management/stage_p1_kubelet.py",
}
for key, rel_path in prereq_paths.items():
    actual = hashlib.sha256(pathlib.Path(rel_path).read_bytes()).hexdigest()
    expected = data["prerequisitesSha256"][key]
    if actual != expected:
        raise SystemExit(f"ERROR: Prerequisite digest mismatch for {rel_path}: {actual} != {expected}")

now = datetime.datetime.now(datetime.timezone.utc)
end = now + datetime.timedelta(hours=window_hours)
data["decidedAtUtc"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
data["windowStartUtc"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
data["windowEndUtc"] = end.strftime("%Y-%m-%dT%H:%M:%SZ")
out_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
print(f"Wrote {out_path} (window={data['windowStartUtc']}..{data['windowEndUtc']})")
PY

# 3. Create detached SSH signature
rm -f "$OUT_DIR/decision.json.sig"
if [[ "$USE_AGENT" -eq 1 ]]; then
  ssh-keygen -Y sign -U -f "$SIGNING_KEY" -n "$NAMESPACE" "$OUT_DIR/decision.json"
else
  ssh-keygen -Y sign -f "$SIGNING_KEY" -n "$NAMESPACE" "$OUT_DIR/decision.json"
fi

# 4. Verify signature offline against the pinned key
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
