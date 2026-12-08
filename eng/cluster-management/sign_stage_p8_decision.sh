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
NAMESPACE="hexalith-stage-p8-backup-restore"
LEDGER_NS="hexalith-rancher-authority-ledger"
OUT_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p8-backup-restore-20261206"
if [[ -e "$OUT_DIR/decision.json" || -e "$OUT_DIR/decision.json.sig" || -e "$OUT_DIR/SHA256SUMS" ]]; then
  echo "ERROR: Refusing to overwrite committed signed historical decision artifacts in $OUT_DIR." >&2
  exit 1
fi
LEDGER_DIR="$HOME/.config/hexalith/s428-authority-ledger"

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

sign_file() {
  local ns="$1"
  local f="$2"
  rm -f "${f}.sig"
  if [[ "$USE_AGENT" -eq 1 ]]; then
    ssh-keygen -Y sign -U -f "$SIGNING_KEY" -n "$ns" "$f" >/dev/null
  else
    ssh-keygen -Y sign -f "$SIGNING_KEY" -n "$ns" "$f" >/dev/null
  fi
}

# 1. Create and sign private Administrator authority-lineage ledger outside Git (seq 1..3 + head)
umask 077
if [[ -e "$LEDGER_DIR" ]]; then
  echo "ERROR: Refusing to overwrite existing authority ledger directory ($LEDGER_DIR)." >&2
  exit 1
fi
mkdir -p "$LEDGER_DIR"
chmod 700 "$LEDGER_DIR"

python3 - "$LEDGER_DIR" <<'PY'
import datetime, json, pathlib, sys
ldir = pathlib.Path(sys.argv[1])
ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
e1 = {
    "schemaVersion": 1,
    "seq": 1,
    "prevEventSha256": None,
    "recordedAtUtc": ts,
    "eventType": "genesis-sole-admin",
    "grantId": "sole-admin-jpiquot-20261206",
    "subject": "jpiquot@itaneo.com",
    "rancherUserId": "u-bfz73pp7eg",
    "keycloakSubjectUuid": "5eec1154-ae14-4041-8c08-3c51df8e5550",
    "nativeClientCertCn": "hexalith-admin-jpiquot-20261206",
    "scope": ["native-cluster-admin", "rancher-admin"],
    "deputyAuthorized": False,
    "localSignInDisabled": True,
}
(ldir / "seq-0001.json").write_text(json.dumps(e1, indent=2) + "\n", encoding="utf-8")
PY
sign_file "$LEDGER_NS" "$LEDGER_DIR/seq-0001.json"

python3 - "$LEDGER_DIR" <<'PY'
import datetime, hashlib, json, pathlib, sys
ldir = pathlib.Path(sys.argv[1])
ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
h1 = hashlib.sha256((ldir / "seq-0001.json").read_bytes()).hexdigest()
e2 = {
    "schemaVersion": 1,
    "seq": 2,
    "prevEventSha256": h1,
    "recordedAtUtc": ts,
    "eventType": "grant",
    "grantId": "s428-p8-canary-grant",
    "subject": "s428-p8-post-cut-revocation-canary",
    "scope": ["read-only-drill"],
}
(ldir / "seq-0002.json").write_text(json.dumps(e2, indent=2) + "\n", encoding="utf-8")
PY
sign_file "$LEDGER_NS" "$LEDGER_DIR/seq-0002.json"

python3 - "$LEDGER_DIR" <<'PY'
import datetime, hashlib, json, pathlib, sys
ldir = pathlib.Path(sys.argv[1])
ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
h2 = hashlib.sha256((ldir / "seq-0002.json").read_bytes()).hexdigest()
e3 = {
    "schemaVersion": 1,
    "seq": 3,
    "prevEventSha256": h2,
    "recordedAtUtc": ts,
    "eventType": "revoke",
    "targetGrantId": "s428-p8-canary-grant",
    "reason": "stage-p8-post-cut-revocation-under-source-loss-drill",
}
(ldir / "seq-0003.json").write_text(json.dumps(e3, indent=2) + "\n", encoding="utf-8")
PY
sign_file "$LEDGER_NS" "$LEDGER_DIR/seq-0003.json"

python3 - "$LEDGER_DIR" <<'PY'
import datetime, hashlib, json, pathlib, sys
ldir = pathlib.Path(sys.argv[1])
ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
h3 = hashlib.sha256((ldir / "seq-0003.json").read_bytes()).hexdigest()
head = {
    "schemaVersion": 1,
    "recordedAtUtc": ts,
    "headSeq": 3,
    "headEventSha256": h3,
}
(ldir / "head.json").write_text(json.dumps(head, indent=2) + "\n", encoding="utf-8")
PY
sign_file "$LEDGER_NS" "$LEDGER_DIR/head.json"

# Verify full signed authority ledger immediately via authority_lineage.py
LEDGER_HEAD_SHA="$(sha256sum "$LEDGER_DIR/head.json" | awk '{print $1}')"
python3 - "$LEDGER_DIR" "$LEDGER_HEAD_SHA" <<'PY'
import pathlib, sys
sys.path.insert(0, "eng/cluster-management")
import authority_lineage as al
res = al.verify_and_reconcile_ledger(
    pathlib.Path(sys.argv[1]),
    expected_offsite_head_sha256=sys.argv[2],
    backup_cut_seq=2,
)
if not (res.get("verified") is True and res.get("postCutRevocationsApplied") == ["s428-p8-canary-grant"]):
    raise SystemExit(f"ERROR: Signed authority ledger verification failed: {res}")
print(f"[stage-p8-sign] Signed authority ledger verified (headSeq={res['headSeq']}, headSha256={res['signedHeadSha256']})")
PY

# 2. Generate & sign Stage P8 decision.json
mkdir -p "$OUT_DIR"
python3 - "$OUT_DIR/decision.json" "$WINDOW_HOURS" "$LEDGER_HEAD_SHA" <<'PY'
import datetime, hashlib, json, pathlib, sys

out = pathlib.Path(sys.argv[1])
hours = int(sys.argv[2])
ledger_head_sha = sys.argv[3]

def fsha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

now = datetime.datetime.now(datetime.timezone.utc)
end = now + datetime.timedelta(hours=hours)

decision = {
    "schemaVersion": 1,
    "story": "4.28",
    "decisionId": "s428-stage-p8-backup-restore-20261206",
    "stage": "P8",
    "mode": "encrypted-immutable-s3-backups-k3s-sqlite-and-fenced-isolated-restore",
    "approver": "Administrator",
    "principal": "jpiquot@itaneo.com",
    "pinnedKeyFingerprint": "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk",
    "signatureNamespace": "hexalith-stage-p8-backup-restore",
    "decidedAtUtc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "windowStartUtc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "windowEndUtc": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "prerequisitesSha256": {
        "stage_p7a_result_json": fsha("_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p7a-native-cert-20261206/result.json"),
        "stage_p7b_result_json": fsha("_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p7b-legacy-cleanup-20261206/result.json"),
        "authority_lineage_py": fsha("eng/cluster-management/authority_lineage.py"),
        "s3_immutable_backup_py": fsha("eng/cluster-management/s3_immutable_backup.py"),
        "stage_p8_runbook_md": fsha("eng/cluster-management/RANCHER-STAGE-P8-BACKUP-RESTORE.md"),
        "stage_p8_runner_sh": fsha("eng/cluster-management/run_stage_p8_backup_restore.sh"),
        "authority_ledger_signed_head_json": ledger_head_sha,
    },
    "target": {
        "vmName": "rancher-mgmt",
        "rancherMgmtRemainsAirgapped": True,
        "s3Endpoint": "https://s3.fr-par.scw.cloud",
        "s3Region": "fr-par",
        "s3Bucket": "hexalith-rancher-mgmt-backups",
        "objectLockRequired": True,
        "minimumRetentionDays": 30,
        "rancherAppEncryptedBackup": True,
        "k3sNativeSqliteConfigBackup": True,
        "fencedIsolatedRestoreNetwork": "docker-network-none",
        "reconnectionAuthorized": False,
        "downstreamClusterWorkloadsMutated": False,
    },
    "liveOperationsAuthorized": True,
    "authorizedScope": "stage-p8-encrypted-immutable-backups-and-fenced-isolated-restore-only",
    "holdsReleased": [
        "story-4.28-isolated-management-restore"
    ],
    "holdsRetained": [
        "story-4.28-restored-manager-reconnection",
        "story-4.14-staging-foundation",
        "g1",
    ],
}
out.write_text(json.dumps(decision, indent=2) + "\n", encoding="utf-8")
print(f"Wrote {out} (window={decision['windowStartUtc']}..{decision['windowEndUtc']})")
PY

sign_file "$NAMESPACE" "$OUT_DIR/decision.json"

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
