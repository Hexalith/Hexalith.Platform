#!/usr/bin/env bash
set -euo pipefail

# Bounded Stage P1 executor for Story 4.28 (node1 kubelet reservation & disk-eviction guardrails).
# Usage:
#   ./eng/cluster-management/run_stage_p1_kubelet.sh --dry-run [--ssh-target <host>] [--kubeconfig <path>]
#   ./eng/cluster-management/run_stage_p1_kubelet.sh --apply   [--ssh-target <host>] [--kubeconfig <path>]

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

MODE=""
SSH_TARGET="${NODE_SSH:-node1}"
KUBECONFIG_ARG="${KUBECONFIG:-}"
DECISION_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p1-kubelet-20261206"
if [[ -e "$DECISION_DIR/result.json" ]]; then
  echo "ERROR: Refusing to replay spent historical Stage P1 runner ($DECISION_DIR/result.json already committed)." >&2
  exit 1
fi
PINNED_FP="SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk"
PRINCIPAL="jpiquot@itaneo.com"
NAMESPACE="hexalith-stage-p1-kubelet"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) MODE="dry-run"; shift ;;
    --apply)   MODE="apply"; shift ;;
    --ssh-target) SSH_TARGET="$2"; shift 2 ;;
    --kubeconfig) KUBECONFIG_ARG="$2"; shift 2 ;;
    -h|--help)
      sed -n '3,7p' "$0"
      exit 0
      ;;
    *)
      echo "ERROR: Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

if [[ -z "$MODE" ]]; then
  echo "ERROR: Specify --dry-run (preflight + diff only) or --apply (execute bounded Stage P1)." >&2
  exit 2
fi

KUBECTL=(kubectl)
if [[ -n "$KUBECONFIG_ARG" ]]; then
  KUBECTL=(kubectl --kubeconfig "$KUBECONFIG_ARG")
fi

TS_UTC="$(date -u +%Y%m%dT%H%M%SZ)"
WORK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/s428-stage-p1-${TS_UTC}.XXXXXX")"
chmod 700 "$WORK_DIR"
SSH_CTL="$WORK_DIR/ssh.sock"
SSH_OPTS=(-o StrictHostKeyChecking=yes -o ConnectTimeout=10 -o ControlMaster=auto -o "ControlPath=$SSH_CTL" -o ControlPersist=180)
if [[ ! -t 0 ]]; then
  SSH_OPTS+=(-o BatchMode=yes)
fi
cleanup_ssh() {
  unset SUDO_PW 2>/dev/null || true
  ssh -o "ControlPath=$SSH_CTL" -O exit "$SSH_TARGET" >/dev/null 2>&1 || true
  rm -rf "$WORK_DIR"
}
trap cleanup_ssh EXIT
echo "[stage-p1] Mode=$MODE  SSH=$SSH_TARGET  WorkDir=$WORK_DIR (mode 0700, outside Git)"

# ---------------------------------------------------------------------------
# 1. Fail-closed verification of signed Stage P1 authorization & UTC window
# ---------------------------------------------------------------------------
echo "[stage-p1] Verifying signed Stage P1 decision, SHA256SUMS, prerequisites, and UTC window..."
python3 - "$DECISION_DIR" "$PINNED_FP" "$PRINCIPAL" "$NAMESPACE" <<'PY'
import base64, datetime, hashlib, json, pathlib, struct, subprocess, sys, tempfile

out = pathlib.Path(sys.argv[1])
pinned_fp, principal, ns = sys.argv[2], sys.argv[3], sys.argv[4]

def require(cond, msg):
    if not cond:
        raise SystemExit(f"ERROR: {msg}")

subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=out, check=True)
data = json.loads((out / "decision.json").read_text(encoding="utf-8"))
require(data.get("liveOperationsAuthorized") is True, "liveOperationsAuthorized must be true")
require(data.get("stage") == "P1", "Unexpected stage")
require(data.get("signatureNamespace") == ns, "Namespace mismatch")

# Verify detached signature against pinned fingerprint embedded in SSHSIG
lines = [l.strip() for l in (out / "decision.json.sig").read_text().splitlines()
         if l.strip() and not l.startswith("-----")]
blob = base64.b64decode("".join(lines))
require(blob[:6] == b"SSHSIG", "Invalid SSHSIG magic")
(ver,) = struct.unpack(">I", blob[6:10])
require(ver == 1, f"Unsupported SSHSIG version: {ver}")
(pk_len,) = struct.unpack(">I", blob[10:14])
pk = blob[14:14+pk_len]
(kt_len,) = struct.unpack(">I", pk[:4])
ktype = pk[4:4+kt_len].decode()
fp = "SHA256:" + base64.b64encode(hashlib.sha256(pk).digest()).decode().rstrip("=")
require(fp == pinned_fp, f"Signer fingerprint mismatch: {fp} != {pinned_fp}")

with tempfile.NamedTemporaryFile("w", delete=True) as f:
    f.write(f"{principal} {ktype} {base64.b64encode(pk).decode()}\n")
    f.flush()
    subprocess.run(
        ["ssh-keygen", "-Y", "verify", "-f", f.name, "-I", principal,
         "-n", ns, "-s", str(out / "decision.json.sig")],
        stdin=open(out / "decision.json", "rb"),
        check=True,
    )

# Verify active UTC window
now = datetime.datetime.now(datetime.timezone.utc)
start = datetime.datetime.fromisoformat(data["windowStartUtc"].replace("Z", "+00:00"))
end = datetime.datetime.fromisoformat(data["windowEndUtc"].replace("Z", "+00:00"))
require(start <= now <= end, f"Outside authorized UTC window: {now.isoformat()} not in [{start.isoformat()}, {end.isoformat()}]")

# Verify stage_p1_kubelet.py digest matches signed decision
actual_py = hashlib.sha256(pathlib.Path("eng/cluster-management/stage_p1_kubelet.py").read_bytes()).hexdigest()
expected_py = data["prerequisitesSha256"]["stage_p1_kubelet_py"]
require(actual_py == expected_py, f"stage_p1_kubelet.py digest drifted: {actual_py} != {expected_py}")
print(f"[stage-p1] Authorization verified OK (window ends {data['windowEndUtc']})")
PY

# ---------------------------------------------------------------------------
# 2. Native Kubernetes API pre-flight (read-only)
# ---------------------------------------------------------------------------
echo "[stage-p1] Running read-only native Kubernetes API pre-flight..."
KS_UID="$("${KUBECTL[@]}" get namespace kube-system -o jsonpath='{.metadata.uid}')"
if [[ "$KS_UID" != "b5860674-1d1e-4a3b-b413-e1bb3b9a4557" ]]; then
  echo "ERROR: kube-system UID mismatch: $KS_UID" >&2
  exit 1
fi

"${KUBECTL[@]}" get node node1 -o json > "$WORK_DIR/pre_node.json"
"${KUBECTL[@]}" get pvc -A -o json > "$WORK_DIR/pre_pvcs_raw.json"
"${KUBECTL[@]}" -n kube-system get configmap kubelet-config -o json > "$WORK_DIR/pre_cm.json"

python3 - "$WORK_DIR/pre_node.json" "$WORK_DIR/pre_pvcs_raw.json" "$WORK_DIR/pre_pvcs.json" "$WORK_DIR/pre_cm.json" "$WORK_DIR/pre_cm_kubelet.yaml" <<'PY'
import json, pathlib, sys

def require(cond, msg):
    if not cond:
        raise SystemExit(f"ERROR: {msg}")

node = json.loads(pathlib.Path(sys.argv[1]).read_text())
require(node["status"]["nodeInfo"]["kubeletVersion"] == "v1.36.7", node["status"]["nodeInfo"]["kubeletVersion"])
require(not node.get("spec", {}).get("unschedulable", False), "node1 is unschedulable")
conds = {c["type"]: c["status"] for c in node["status"]["conditions"]}
require(conds.get("Ready") == "True", conds)
for p in ("MemoryPressure", "DiskPressure", "PIDPressure"):
    require(conds.get(p) == "False", (p, conds.get(p)))

pvcs_raw = json.loads(pathlib.Path(sys.argv[2]).read_text())
bound = sorted([
    [i["metadata"]["namespace"], i["metadata"]["name"], i["metadata"]["uid"], i["spec"].get("volumeName", "")]
    for i in pvcs_raw["items"]
    if i.get("status", {}).get("phase") == "Bound"
])
require(len(bound) == 28, f"Expected 28 Bound PVCs, got {len(bound)}")
pathlib.Path(sys.argv[3]).write_text(json.dumps(bound, indent=2) + "\n")

cm = json.loads(pathlib.Path(sys.argv[4]).read_text())
kubelet_yaml = cm["data"]["kubelet"]
pathlib.Path(sys.argv[5]).write_text(kubelet_yaml, encoding="utf-8")
print(f"[stage-p1] Native pre-flight OK: v1.36.7, Ready=True, 28 Bound PVCs, ConfigMap rv={cm['metadata']['resourceVersion']}")
PY

# ---------------------------------------------------------------------------
# 3. Host read-only pre-flight over SSH (headroom + fetch /var/lib/kubelet/config.yaml)
# ---------------------------------------------------------------------------
echo "[stage-p1] Opening multiplexed SSH session and checking sudo on $SSH_TARGET..."
ssh "${SSH_OPTS[@]}" "$SSH_TARGET" true
USE_SUDO_STDIN=0
SUDO_PW=""
if ! ssh "${SSH_OPTS[@]}" "$SSH_TARGET" 'sudo -n true' 2>/dev/null; then
  if [[ -t 0 ]]; then
    read -r -s -p "[stage-p1] Remote sudo password for $SSH_TARGET (kept in RAM only): " SUDO_PW
    echo
    printf '%s\n' "$SUDO_PW" | ssh "${SSH_OPTS[@]}" "$SSH_TARGET" 'sudo -S -p "" true' || {
      echo "ERROR: Remote sudo authentication failed." >&2
      exit 1
    }
    USE_SUDO_STDIN=1
  else
    echo "ERROR: Remote SSH/sudo authentication failed in non-interactive mode." >&2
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

echo "[stage-p1] Checking shared-root disk/inode headroom and fetching /var/lib/kubelet/config.yaml from $SSH_TARGET..."
read -r NODEFS_AVAIL_PCT NODEFS_INODES_FREE_PCT PRE_MODE PRE_OWNER < <(
  remote_sudo '
    export LC_ALL=C
    avail_pct="$(df -P /var/lib/kubelet | awk "NR==2 {printf \"%.2f\", (\$4 / \$2) * 100}")"
    inode_pct="$(df -Pi /var/lib/kubelet | awk "NR==2 {printf \"%.2f\", (\$4 / \$2) * 100}")"
    mode="$(stat -c %a /var/lib/kubelet/config.yaml)"
    owner="$(stat -c %u:%g /var/lib/kubelet/config.yaml)"
    printf "%s %s %s %s\n" "$avail_pct" "$inode_pct" "$mode" "$owner"
  '
)
echo "[stage-p1] Host headroom: nodefs_avail=${NODEFS_AVAIL_PCT}%  nodefs_inodes_free=${NODEFS_INODES_FREE_PCT}%  mode=${PRE_MODE}  owner=${PRE_OWNER}"

remote_sudo 'cat /var/lib/kubelet/config.yaml' > "$WORK_DIR/pre_host_kubelet.yaml"
PRE_HOST_SHA="$(sha256sum "$WORK_DIR/pre_host_kubelet.yaml" | awk '{print $1}')"
echo "[stage-p1] Fetched /var/lib/kubelet/config.yaml SHA-256: $PRE_HOST_SHA"

# ---------------------------------------------------------------------------
# 4. Offline validation and rendering via pinned stage_p1_kubelet.py
# ---------------------------------------------------------------------------
python3 eng/cluster-management/stage_p1_kubelet.py patch \
  --input "$WORK_DIR/pre_host_kubelet.yaml" \
  --output "$WORK_DIR/post_host_kubelet.yaml" \
  --nodefs-available-pct "$NODEFS_AVAIL_PCT" \
  --nodefs-inodes-free-pct "$NODEFS_INODES_FREE_PCT"

python3 eng/cluster-management/stage_p1_kubelet.py patch \
  --input "$WORK_DIR/pre_cm_kubelet.yaml" \
  --output "$WORK_DIR/post_cm_kubelet.yaml" \
  --nodefs-available-pct "$NODEFS_AVAIL_PCT" \
  --nodefs-inodes-free-pct "$NODEFS_INODES_FREE_PCT"

POST_HOST_SHA="$(sha256sum "$WORK_DIR/post_host_kubelet.yaml" | awk '{print $1}')"
POST_CM_SHA="$(sha256sum "$WORK_DIR/post_cm_kubelet.yaml" | awk '{print $1}')"

echo "[stage-p1] Exact diff for /var/lib/kubelet/config.yaml:"
diff -u "$WORK_DIR/pre_host_kubelet.yaml" "$WORK_DIR/post_host_kubelet.yaml" || true

if [[ "$MODE" == "dry-run" ]]; then
  echo "[stage-p1] DRY-RUN complete. Zero host or cluster changes were made."
  echo "[stage-p1] Re-run with --apply to execute Stage P1 within the signed UTC window."
  exit 0
fi

# ---------------------------------------------------------------------------
# 5. Bounded live apply on node1 with automatic rollback trigger
# ---------------------------------------------------------------------------
REMOTE_BAK="/var/lib/kubelet/config.yaml.bak.${TS_UTC}"
REMOTE_TMP="/var/lib/kubelet/config.yaml.stage-p1.${TS_UTC}.tmp"
REMOTE_STAGE="/tmp/s428-stage-p1-candidate.${TS_UTC}.yaml"

echo "[stage-p1] Backing up /var/lib/kubelet/config.yaml -> $REMOTE_BAK and uploading candidate..."
remote_sudo "cp -p /var/lib/kubelet/config.yaml '$REMOTE_BAK' && sha256sum '$REMOTE_BAK'" \
  | grep -Fq "$PRE_HOST_SHA" || {
    echo "ERROR: Remote backup SHA-256 verification failed; aborting with zero changes." >&2
    exit 1
  }

ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "umask 077 && cat > '$REMOTE_STAGE'" < "$WORK_DIR/post_host_kubelet.yaml"
remote_sudo "cp '$REMOTE_STAGE' '$REMOTE_TMP' && chmod '$PRE_MODE' '$REMOTE_TMP' && chown '$PRE_OWNER' '$REMOTE_TMP' && rm -f '$REMOTE_STAGE'"

REMOTE_TMP_SHA="$(remote_sudo "sha256sum '$REMOTE_TMP'" | awk '{print $1}')"
if [[ "$REMOTE_TMP_SHA" != "$POST_HOST_SHA" ]]; then
  echo "ERROR: Remote candidate SHA-256 mismatch ($REMOTE_TMP_SHA != $POST_HOST_SHA); cleaning up tmp and aborting." >&2
  remote_sudo "rm -f '$REMOTE_TMP'" || true
  exit 1
fi

rollback_kubelet() {
  echo "[stage-p1] ROLLBACK TRIGGERED: restoring $REMOTE_BAK and restarting kubelet..." >&2
  remote_sudo "cp -p '$REMOTE_BAK' /var/lib/kubelet/config.yaml && systemctl restart kubelet" || true
}

echo "[stage-p1] Atomically installing /var/lib/kubelet/config.yaml and restarting kubelet..."
remote_sudo "mv -f '$REMOTE_TMP' /var/lib/kubelet/config.yaml && systemctl restart kubelet"

# Wait up to 30s for kubelet systemd active
KUBELET_OK=0
for _ in $(seq 1 15); do
  if ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "systemctl is-active --quiet kubelet"; then
    KUBELET_OK=1
    break
  fi
  sleep 2
done
if [[ "$KUBELET_OK" -ne 1 ]]; then
  rollback_kubelet
  echo "ERROR: kubelet did not become active within 30s; rolled back to $REMOTE_BAK." >&2
  exit 1
fi

# Wait up to 60s for node1 Ready + updated allocatable
NODE_OK=0
for _ in $(seq 1 30); do
  "${KUBECTL[@]}" get node node1 -o json > "$WORK_DIR/post_node.json"
  "${KUBECTL[@]}" get pvc -A -o json > "$WORK_DIR/post_pvcs_raw.json"
  python3 - "$WORK_DIR/post_pvcs_raw.json" "$WORK_DIR/post_pvcs.json" <<'PY'
import json, pathlib, sys
raw = json.loads(pathlib.Path(sys.argv[1]).read_text())
bound = sorted([
    [i["metadata"]["namespace"], i["metadata"]["name"], i["metadata"]["uid"], i["spec"].get("volumeName", "")]
    for i in raw["items"]
    if i.get("status", {}).get("phase") == "Bound"
])
pathlib.Path(sys.argv[2]).write_text(json.dumps(bound, indent=2) + "\n")
PY
  if python3 eng/cluster-management/stage_p1_kubelet.py verify-post \
      --pre-node "$WORK_DIR/pre_node.json" \
      --post-node "$WORK_DIR/post_node.json" \
      --pre-pvcs "$WORK_DIR/pre_pvcs.json" \
      --post-pvcs "$WORK_DIR/post_pvcs.json" \
      > "$WORK_DIR/postcheck.json" 2>"$WORK_DIR/postcheck.err"; then
    NODE_OK=1
    break
  fi
  sleep 2
done

if [[ "$NODE_OK" -ne 1 ]]; then
  cat "$WORK_DIR/postcheck.err" >&2 || true
  rollback_kubelet
  echo "ERROR: node1 post-check did not pass within 60s; rolled back to $REMOTE_BAK." >&2
  exit 1
fi

echo "[stage-p1] Node post-check PASSED:"
cat "$WORK_DIR/postcheck.json"

# ---------------------------------------------------------------------------
# 6. Sync ConfigMap kube-system/kubelet-config with optimistic concurrency
# ---------------------------------------------------------------------------
echo "[stage-p1] Syncing ConfigMap kube-system/kubelet-config (optimistic concurrency)..."
python3 - "$WORK_DIR/pre_cm.json" "$WORK_DIR/post_cm_kubelet.yaml" "$WORK_DIR/post_cm_apply.json" <<'PY'
import json, pathlib, sys
cm = json.loads(pathlib.Path(sys.argv[1]).read_text())
cm["data"]["kubelet"] = pathlib.Path(sys.argv[2]).read_text(encoding="utf-8")
cm["metadata"].pop("managedFields", None)
pathlib.Path(sys.argv[3]).write_text(json.dumps(cm), encoding="utf-8")
PY

"${KUBECTL[@]}" replace -f "$WORK_DIR/post_cm_apply.json" >/dev/null
"${KUBECTL[@]}" -n kube-system get configmap kubelet-config -o jsonpath='{.data.kubelet}' > "$WORK_DIR/readback_cm_kubelet.yaml"
READBACK_CM_SHA="$(sha256sum "$WORK_DIR/readback_cm_kubelet.yaml" | awk '{print $1}')"
if [[ "$READBACK_CM_SHA" != "$POST_CM_SHA" ]]; then
  echo "ERROR: ConfigMap readback SHA-256 mismatch ($READBACK_CM_SHA != $POST_CM_SHA)" >&2
  exit 1
fi

# ---------------------------------------------------------------------------
# 7. Write sanitized result.json into the Stage P1 evidence folder
# ---------------------------------------------------------------------------
python3 - "$WORK_DIR/postcheck.json" "$DECISION_DIR/result.json" "$TS_UTC" "$PRE_HOST_SHA" "$POST_HOST_SHA" "$POST_CM_SHA" "$NODEFS_AVAIL_PCT" "$NODEFS_INODES_FREE_PCT" <<'PY'
import datetime, json, pathlib, sys
postcheck = json.loads(pathlib.Path(sys.argv[1]).read_text())
out_path = pathlib.Path(sys.argv[2])
result = {
    "schemaVersion": 1,
    "story": "4.28",
    "stage": "P1",
    "decisionId": "s428-stage-p1-kubelet-20261206",
    "executedAtUtc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "attemptTag": sys.argv[3],
    "hostName": "node1",
    "kubeSystemUid": "b5860674-1d1e-4a3b-b413-e1bb3b9a4557",
    "preflightHeadroomPct": {
        "nodefsAvailable": float(sys.argv[7]),
        "nodefsInodesFree": float(sys.argv[8]),
    },
    "kubeletConfigSha256": {
        "hostBefore": sys.argv[4],
        "hostAfter": sys.argv[5],
        "configMapAfter": sys.argv[6],
    },
    "postcheck": postcheck,
    "status": "passed",
}
out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(f"[stage-p1] Sanitized result written to {out_path}")
PY

echo "[stage-p1] COMPLETE. Temporary local workdir $WORK_DIR will be removed on exit."
