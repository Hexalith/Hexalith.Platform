#!/usr/bin/env bash
set -euo pipefail

# Story 4.28 Stage P8 — Encrypted immutable off-node Scaleway S3 backups
# (Rancher Backup Operator + native K3s SQLite/config/CA/token), independent
# S3 Object Lock readback, fenced isolated restore (--network=none), signed
# authority-lineage & post-cut revocation under source loss, and native continuity.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

if [[ -z "${SSH_AUTH_SOCK:-}" && -S "$HOME/.ssh/agent.sock" ]]; then
  export SSH_AUTH_SOCK="$HOME/.ssh/agent.sock"
fi

MODE="dry-run"
S3_ENV="${S3_ENV:-$HOME/.config/hexalith/rancher-mgmt-s3.env}"
MGMT_KC="${MGMT_KUBECONFIG:-$HOME/.config/hexalith/rancher-mgmt-k3s.kubeconfig}"
RANCHER_SSH="${RANCHER_SSH:-jpiquot@10.250.28.2}"
BUNDLE_DIR="${STAGE_P4_BUNDLE_DIR:-$HOME/.config/hexalith/s428-stage-p4-bundle}"
TLS_DIR="${STAGE_P4_TLS_DIR:-$HOME/.config/hexalith/rancher-mgmt-tls}"
CUSTODY_DIR="$HOME/.config/hexalith/s428-stage-p8-custody"
LEDGER_DIR="$HOME/.config/hexalith/s428-authority-ledger"
DECISION_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p8-backup-restore-20261206"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply) MODE="apply"; shift ;;
    --dry-run) MODE="dry-run"; shift ;;
    *) echo "ERROR: Unknown argument: $1" >&2; exit 2 ;;
  esac
done

test -f "$S3_ENV" || { echo "ERROR: Missing Scaleway S3 credentials file $S3_ENV (mode 0600)" >&2; exit 1; }
test -d "$LEDGER_DIR" || { echo "ERROR: Missing signed authority ledger $LEDGER_DIR — run sign_stage_p8_decision.sh first." >&2; exit 1; }

# 1. Verify signed Stage P8 decision & active UTC window
LEDGER_HEAD_SHA="$(python3 - "$DECISION_DIR/decision.json" "$DECISION_DIR/decision.json.sig" <<'PY'
import base64, datetime, json, pathlib, subprocess, sys, tempfile

dec_path, sig_path = map(pathlib.Path, sys.argv[1:3])
assert dec_path.is_file() and sig_path.is_file(), "Missing signed Stage P8 decision"
dec = json.loads(dec_path.read_text(encoding="utf-8"))
assert dec["stage"] == "P8" and dec["liveOperationsAuthorized"] is True
assert dec["signatureNamespace"] == "hexalith-stage-p8-backup-restore"
assert dec["target"]["reconnectionAuthorized"] is False
now = datetime.datetime.now(datetime.timezone.utc)
start = datetime.datetime.fromisoformat(dec["windowStartUtc"].replace("Z", "+00:00"))
end = datetime.datetime.fromisoformat(dec["windowEndUtc"].replace("Z", "+00:00"))
assert start <= now <= end, f"Outside signed UTC window {start}..{end}"

lines = [l.strip() for l in sig_path.read_text().splitlines() if l.strip() and not l.startswith("-----")]
blob = base64.b64decode("".join(lines))
assert blob[:6] == b"SSHSIG"
off = 10
plen = int.from_bytes(blob[off:off+4], "big"); off += 4
pub_blob = blob[off:off+plen]
klen = int.from_bytes(pub_blob[0:4], "big")
ktype = pub_blob[4:4+klen].decode("ascii")
pub_line = f"{ktype} {base64.b64encode(pub_blob).decode('ascii')}"
fp = subprocess.check_output(["ssh-keygen", "-lf", "-"], input=(pub_line + "\n").encode()).decode().split()[1]
assert fp == "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk", fp
with tempfile.NamedTemporaryFile("w", delete=False) as tf:
    tf.write(f"{dec['principal']} {pub_line}\n")
    allowed = tf.name
try:
    subprocess.run(
        ["ssh-keygen", "-Y", "verify", "-f", allowed, "-I", dec["principal"], "-n", dec["signatureNamespace"], "-s", str(sig_path)],
        stdin=dec_path.open("rb"),
        stdout=subprocess.DEVNULL,
        check=True,
    )
finally:
    pathlib.Path(allowed).unlink(missing_ok=True)
print(dec["prerequisitesSha256"]["authority_ledger_signed_head_json"])
PY
)"
echo "[stage-p8] Signed Stage P8 decision verified (bound ledger head SHA-256=$LEDGER_HEAD_SHA)."

# 2. Verify Scaleway S3 bucket exists with Object Lock enabled
echo "[stage-p8] Checking Scaleway S3 bucket & Object Lock configuration..."
BUCKET_INFO="$(python3 eng/cluster-management/s3_immutable_backup.py --env-file "$S3_ENV" check-bucket)"
echo "[stage-p8] Bucket check: $BUCKET_INFO"
python3 - "$BUCKET_INFO" <<'PY'
import json, sys
b = json.loads(sys.argv[1])
assert b["headHttp"] == 200 and b["objectLockEnabled"] == "Enabled", f"Object Lock not enabled on bucket: {b}"
PY

if [[ "$MODE" != "apply" ]]; then
  echo "[stage-p8] Dry-run OK. Re-run with --apply to execute Stage P8."
  exit 0
fi

TS_UTC="$(date -u +%Y%m%dT%H%M%SZ)"
WORK_DIR="$(mktemp -d)"
trap 'rm -rf "$WORK_DIR"' EXIT
umask 077
mkdir -p "$CUSTODY_DIR"
chmod 700 "$CUSTODY_DIR"

# ---------------------------------------------------------------------------
# PART 1: Rancher Backup Operator encrypted backup + 30-day Object Lock S3 upload & readback
# ---------------------------------------------------------------------------
echo "[stage-p8:part1] Configuring independent EncryptionConfiguration & offline local-path persistence on rancher-backup..."
ENC_CFG_FILE="$CUSTODY_DIR/rancher-encryption-provider-config.yaml"
if [[ ! -f "$ENC_CFG_FILE" ]]; then
  RANCHER_ENC_KEY_B64="$(openssl rand -base64 32)"
  cat <<YAML > "$ENC_CFG_FILE"
apiVersion: apiserver.config.k8s.io/v1
kind: EncryptionConfiguration
resources:
  - resources:
      - secrets
    providers:
      - aescbc:
          keys:
            - name: key1
              secret: ${RANCHER_ENC_KEY_B64}
      - identity: {}
YAML
  chmod 600 "$ENC_CFG_FILE"
fi

# Create/update Secret encryptionconfig in cattle-resources-system (key filename expected by rancher-backup)
kubectl --kubeconfig "$MGMT_KC" -n cattle-resources-system create secret generic encryptionconfig \
  --from-file=encryption-provider-config.yaml="$ENC_CFG_FILE" \
  --dry-run=client -o yaml | kubectl --kubeconfig "$MGMT_KC" apply -f -

# Upgrade rancher-backup offline with local-path persistence only if no Bound PVC exists yet (keeps rancher-mgmt 100% airgapped)
EXISTING_PVC="$(kubectl --kubeconfig "$MGMT_KC" -n cattle-resources-system get pvc -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || true)"
if [[ -z "$EXISTING_PVC" ]]; then
  "$BUNDLE_DIR/helm" --kubeconfig "$MGMT_KC" upgrade rancher-backup \
    "$BUNDLE_DIR/rancher-backup-111.0.0+up12.0.0.tgz" \
    --namespace cattle-resources-system \
    --set imagePullPolicy=IfNotPresent \
    --set persistence.enabled=true \
    --set persistence.storageClass=local-path \
    --set persistence.size=5Gi \
    --wait --timeout 180s
fi

kubectl --kubeconfig "$MGMT_KC" -n cattle-resources-system rollout status deploy/rancher-backup --timeout=120s

BACKUP_NAME="s428-enc-${TS_UTC,,}"
echo "[stage-p8:part1] Creating Rancher encrypted Backup CR '${BACKUP_NAME}'..."
T_RB_START="$(date +%s)"
cat <<YAML | kubectl --kubeconfig "$MGMT_KC" apply -f -
apiVersion: resources.cattle.io/v1
kind: Backup
metadata:
  name: ${BACKUP_NAME}
spec:
  resourceSetName: rancher-resource-set-full
  encryptionConfigSecretName: encryptionconfig
  retentionCount: 10
YAML

BACKUP_FILE=""
for _ in $(seq 1 90); do
  B_JSON="$(kubectl --kubeconfig "$MGMT_KC" get backups.resources.cattle.io "$BACKUP_NAME" -o json)"
  BACKUP_FILE="$(python3 -c '
import json, sys
d = json.loads(sys.argv[1])
st = d.get("status") or {}
conds = {c["type"]: c["status"] for c in st.get("conditions", [])}
if conds.get("Ready") == "True" and st.get("filename"):
    print(st["filename"])
' "$B_JSON")"
  [[ -n "$BACKUP_FILE" ]] && break
  sleep 2
done
[[ -n "$BACKUP_FILE" ]] || { echo "ERROR: Timed out waiting for Rancher Backup CR Ready=True" >&2; exit 1; }
T_RB_END="$(date +%s)"
RB_ELAPSED="$((T_RB_END - T_RB_START))"
echo "[stage-p8:part1] Rancher encrypted backup completed in ${RB_ELAPSED}s: ${BACKUP_FILE}"

# Stream encrypted .tar.gz.enc off rancher-mgmt local-path PV via SSH (backup-restore-operator container is minimal/no tar)
LOCAL_RB_INNER="$WORK_DIR/${BACKUP_FILE}"
ssh -o BatchMode=yes -o ConnectTimeout=15 "$RANCHER_SSH" "sudo -n find /var/lib/rancher/k3s/storage -type f -name '${BACKUP_FILE}' -exec cat {} +" > "$LOCAL_RB_INNER"
chmod 600 "$LOCAL_RB_INNER"

# Verify inner Secrets are aescbc-encrypted by Rancher Backup Operator, then apply outer AES-256-GCM envelope for full off-node ciphertext confidentiality
RB_OUTER_KEY_FILE="$CUSTODY_DIR/rancher-outer-aes256.key"
if [[ ! -f "$RB_OUTER_KEY_FILE" ]]; then
  openssl rand -hex 32 > "$RB_OUTER_KEY_FILE"
  chmod 600 "$RB_OUTER_KEY_FILE"
fi
LOCAL_RB_ENC="$WORK_DIR/${BACKUP_FILE}.aesgcm"
python3 - "$LOCAL_RB_INNER" "$LOCAL_RB_ENC" "$RB_OUTER_KEY_FILE" <<'PY'
import base64, json, os, pathlib, sys, tarfile
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

inner_path, outer_path, key_path = sys.argv[1:4]
enc_secret_count = 0
with tarfile.open(inner_path, "r:gz") as tf:
    for m in tf.getmembers():
        if m.isfile() and m.name.startswith("secrets.") and m.name.endswith(".json"):
            val = json.loads(tf.extractfile(m).read().decode("utf-8"))
            assert isinstance(val, str) and base64.b64decode(val).startswith(b"k8s:enc:aescbc:v1:key1:"), f"Secret {m.name} was not aescbc-encrypted!"
            enc_secret_count += 1
assert enc_secret_count >= 1, "No aescbc-encrypted Secrets found in Rancher backup!"

raw = pathlib.Path(inner_path).read_bytes()
key = bytes.fromhex(pathlib.Path(key_path).read_text().strip())
nonce = os.urandom(12)
ct = AESGCM(key).encrypt(nonce, raw, b"hexalith-s428-rancher-app-v1")
pathlib.Path(outer_path).write_bytes(b"HXS428RB01" + nonce + ct)
print(f"[stage-p8:part1] Verified {enc_secret_count} inner aescbc-encrypted Secrets + outer AES-256-GCM envelope ({len(ct)+22}B)")
PY
rm -f "$LOCAL_RB_INNER"

RB_S3_KEY="rancher-app/${TS_UTC}/${BACKUP_FILE}.aesgcm"
RB_PUT_JSON="$(python3 eng/cluster-management/s3_immutable_backup.py --env-file "$S3_ENV" put --key "$RB_S3_KEY" --file "$LOCAL_RB_ENC" --retention-days 30 --lock-mode COMPLIANCE)"
RB_SHA="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["sha256"])' "$RB_PUT_JSON")"
RB_READBACK_FILE="$WORK_DIR/readback-${BACKUP_FILE}.aesgcm"
RB_VER_JSON="$(python3 eng/cluster-management/s3_immutable_backup.py --env-file "$S3_ENV" verify-readback --key "$RB_S3_KEY" --expected-sha256 "$RB_SHA" --out-file "$RB_READBACK_FILE")"
echo "[stage-p8:part1] Rancher app backup uploaded & Object-Lock readback verified: $RB_VER_JSON"

# ---------------------------------------------------------------------------
# PART 2: Native K3s SQLite + config + CA/token encrypted backup, S3 upload, readback & restore integrity check
# ---------------------------------------------------------------------------
echo "[stage-p8:part2] Capturing consistent hot online K3s SQLite + config/TLS/token backup from rancher-mgmt..."
K3S_KEY_FILE="$CUSTODY_DIR/k3s-backup-aes256.key"
if [[ ! -f "$K3S_KEY_FILE" ]]; then
  openssl rand -hex 32 > "$K3S_KEY_FILE"
  chmod 600 "$K3S_KEY_FILE"
fi

T_K3S_START="$(date +%s)"
K3S_RAW_TAR="$WORK_DIR/k3s-native-${TS_UTC}.tar.gz"
ssh -o BatchMode=yes -o ConnectTimeout=15 "$RANCHER_SSH" "sudo -n python3 - <<'PY'
import os, pathlib, shutil, sqlite3, subprocess, sys, tarfile, tempfile

with tempfile.TemporaryDirectory() as td:
    td_p = pathlib.Path(td)
    snap_db = td_p / 'state.db'
    src = sqlite3.connect('file:/var/lib/rancher/k3s/server/db/state.db?mode=ro', uri=True)
    dst = sqlite3.connect(str(snap_db))
    src.backup(dst)
    dst.close()
    src.close()
    out_tar = td_p / 'bundle.tar.gz'
    with tarfile.open(out_tar, 'w:gz') as tf:
        tf.add(snap_db, arcname='db/state.db')
        for p, arc in [
            ('/etc/rancher/k3s/config.yaml', 'etc/config.yaml'),
            ('/var/lib/rancher/k3s/server/token', 'server/token'),
            ('/var/lib/rancher/k3s/server/tls', 'server/tls'),
        ]:
            if os.path.exists(p):
                tf.add(p, arcname=arc)
    sys.stdout.buffer.write(out_tar.read_bytes())
PY
" > "$K3S_RAW_TAR"
chmod 600 "$K3S_RAW_TAR"
T_K3S_END="$(date +%s)"
K3S_BACKUP_ELAPSED="$((T_K3S_END - T_K3S_START))"

# Encrypt K3s native backup with independent AES-256-GCM key outside Git
K3S_ENC_FILE="$WORK_DIR/k3s-native-${TS_UTC}.tar.gz.aesgcm"
python3 - "$K3S_RAW_TAR" "$K3S_ENC_FILE" "$K3S_KEY_FILE" <<'PY'
import os, pathlib, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
key = bytes.fromhex(pathlib.Path(sys.argv[3]).read_text().strip())
nonce = os.urandom(12)
pt = pathlib.Path(sys.argv[1]).read_bytes()
ct = AESGCM(key).encrypt(nonce, pt, b"hexalith-s428-k3s-native-v1")
pathlib.Path(sys.argv[2]).write_bytes(b"HXS428K3S1" + nonce + ct)
print(f"[stage-p8:part2] Encrypted K3s native archive: plaintext={len(pt)}B ciphertext={len(ct)+22}B")
PY
rm -f "$K3S_RAW_TAR"

K3S_S3_KEY="k3s-native/${TS_UTC}/k3s-native-${TS_UTC}.tar.gz.aesgcm"
K3S_PUT_JSON="$(python3 eng/cluster-management/s3_immutable_backup.py --env-file "$S3_ENV" put --key "$K3S_S3_KEY" --file "$K3S_ENC_FILE" --retention-days 30 --lock-mode COMPLIANCE)"
K3S_SHA="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["sha256"])' "$K3S_PUT_JSON")"
K3S_READBACK_FILE="$WORK_DIR/readback-k3s.aesgcm"
K3S_VER_JSON="$(python3 eng/cluster-management/s3_immutable_backup.py --env-file "$S3_ENV" verify-readback --key "$K3S_S3_KEY" --expected-sha256 "$K3S_SHA" --out-file "$K3S_READBACK_FILE")"
echo "[stage-p8:part2] K3s native backup uploaded & Object-Lock readback verified: $K3S_VER_JSON"

# Independent K3s SQLite/config restore integrity verification into isolated temp dir
T_K3S_RST_START="$(date +%s)"
K3S_RESTORE_JSON="$(python3 - "$K3S_READBACK_FILE" "$K3S_KEY_FILE" "$WORK_DIR/k3s-restore-target" <<'PY'
import io, json, pathlib, sqlite3, sys, tarfile
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

raw = pathlib.Path(sys.argv[1]).read_bytes()
assert raw[:10] == b"HXS428K3S1"
nonce, ct = raw[10:22], raw[22:]
key = bytes.fromhex(pathlib.Path(sys.argv[2]).read_text().strip())
pt = AESGCM(key).decrypt(nonce, ct, b"hexalith-s428-k3s-native-v1")

dst = pathlib.Path(sys.argv[3])
dst.mkdir(parents=True, exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(pt), mode="r:gz") as tf:
    tf.extractall(dst, filter="data")

db_path = dst / "db/state.db"
assert db_path.is_file()
assert (dst / "etc/config.yaml").is_file()
assert (dst / "server/token").is_file()
assert (dst / "server/tls/client-ca.crt").is_file()

con = sqlite3.connect(str(db_path))
integ = con.execute("PRAGMA integrity_check").fetchone()[0]
assert integ == "ok", integ
total_rows = con.execute("SELECT COUNT(*) FROM kine").fetchone()[0]
auth_rows = con.execute("SELECT COUNT(*) FROM kine WHERE name LIKE '%authconfigs%'").fetchone()[0]
feat_rows = con.execute("SELECT COUNT(*) FROM kine WHERE name LIKE '%features%'").fetchone()[0]
cluster_rows = con.execute("SELECT COUNT(*) FROM kine WHERE name LIKE '%clusters%'").fetchone()[0]
con.close()
assert total_rows > 100 and auth_rows >= 1 and feat_rows >= 1 and cluster_rows >= 1
print(json.dumps({
    "sqliteIntegrityCheck": integ,
    "kineRowCount": total_rows,
    "authConfigRowsPresent": auth_rows >= 1,
    "featureRowsPresent": feat_rows >= 1,
    "clusterRowsPresent": cluster_rows >= 1,
    "k3sConfigRestored": True,
    "k3sTokenRestored": True,
    "k3sTlsCaRestored": True,
}))
PY
)"
T_K3S_RST_END="$(date +%s)"
K3S_RESTORE_ELAPSED="$((T_K3S_RST_END - T_K3S_RST_START))"
echo "[stage-p8:part2] K3s native restore verified in ${K3S_RESTORE_ELAPSED}s: $K3S_RESTORE_JSON"

# ---------------------------------------------------------------------------
# PART 3: Mirror signed authority-lineage ledger off-site to S3 (30-day Object Lock)
#         & execute FENCED ISOLATED RESTORE (--network=none) + post-cut revocation drill
# ---------------------------------------------------------------------------
echo "[stage-p8:part3] Uploading Administrator-signed authority ledger to off-site Scaleway S3 mirror..."
LEDGER_TAR="$WORK_DIR/authority-ledger-${TS_UTC}.tar.gz"
tar -C "$LEDGER_DIR" -czf "$LEDGER_TAR" .
LEDGER_S3_KEY="authority-ledger/${TS_UTC}/authority-ledger-${TS_UTC}.tar.gz"
LEDGER_PUT_JSON="$(python3 eng/cluster-management/s3_immutable_backup.py --env-file "$S3_ENV" put --key "$LEDGER_S3_KEY" --file "$LEDGER_TAR" --retention-days 30 --lock-mode COMPLIANCE)"
LEDGER_SHA="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["sha256"])' "$LEDGER_PUT_JSON")"
LEDGER_READBACK_TAR="$WORK_DIR/readback-ledger.tar.gz"
LEDGER_VER_JSON="$(python3 eng/cluster-management/s3_immutable_backup.py --env-file "$S3_ENV" verify-readback --key "$LEDGER_S3_KEY" --expected-sha256 "$LEDGER_SHA" --out-file "$LEDGER_READBACK_TAR")"

LEDGER_OFFSITE_DIR="$WORK_DIR/offsite-ledger-only"
mkdir -p "$LEDGER_OFFSITE_DIR"
tar -C "$LEDGER_OFFSITE_DIR" -xzf "$LEDGER_READBACK_TAR"

# Stage fenced-restore input directory (ONLY S3-downloaded artifacts + independent custody keys; simulates total primary source loss!)
FENCE_DIR="$WORK_DIR/fenced-io"
mkdir -p "$FENCE_DIR"
# Decrypt outer AES-256-GCM envelope using separate custody key OR pass outer encrypted file + decrypt inside fenced container via openssl/python
# Note: python:3.12.13-slim-bookworm has stdlib + openssl (we use openssl enc -d -aes-256-cbc for inner Kubernetes aescbc Secrets,
# and verify outer AES-256-GCM decryption independently with our custody key before mounting into --network=none, OR use AES-256-CBC inside container)
python3 - "$RB_READBACK_FILE" "$RB_OUTER_KEY_FILE" "$FENCE_DIR/rancher-backup.tar.gz.enc" <<'PY'
import pathlib, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
raw = pathlib.Path(sys.argv[1]).read_bytes()
assert raw[:10] == b"HXS428RB01"
key = bytes.fromhex(pathlib.Path(sys.argv[2]).read_text().strip())
pt = AESGCM(key).decrypt(raw[10:22], raw[22:], b"hexalith-s428-rancher-app-v1")
pathlib.Path(sys.argv[3]).write_bytes(pt)
print(f"[stage-p8:part3] Independently decrypted outer AES-256-GCM envelope ({len(pt)}B .tar.gz.enc)")
PY
cp "$ENC_CFG_FILE" "$FENCE_DIR/encryption-provider-config.yaml"
cp -r "$LEDGER_OFFSITE_DIR" "$FENCE_DIR/offsite-ledger"
cp eng/cluster-management/authority_lineage.py "$FENCE_DIR/authority_lineage.py"

echo "[stage-p8:part3] Running fenced isolated restore inside docker --network=none (zero external network reachability)..."
T_FENCE_START="$(date +%s)"
FENCED_JSON="$(docker run --rm -i --network=none \
  -v "$FENCE_DIR:/fenced:ro" \
  python:3.12.13-slim-bookworm \
  python3 - "$LEDGER_HEAD_SHA" <<'PY'
import base64, gzip, io, json, os, pathlib, re, socket, subprocess, sys, tarfile, tempfile

expected_offsite_head_sha = sys.argv[1]

# 1. Prove strict network fencing: live rancher-mgmt, node1 API, Keycloak, and Internet MUST be unreachable!
reachability = {}
for label, host, port in [
    ("liveRancherMgmtHttps", "10.250.28.2", 443),
    ("liveRancherMgmtK3sApi", "10.250.28.2", 6443),
    ("liveNode1KubeApi", "192.168.1.30", 6443),
    ("liveNode1KeycloakHttps", "192.168.1.30", 443),
    ("publicInternet", "1.1.1.1", 443),
]:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(2)
    try:
        s.connect((host, port))
        raise AssertionError(f"FENCING FAILURE: {label} ({host}:{port}) was reachable!")
    except OSError as e:
        reachability[label] = f"denied:{type(e).__name__}:{e.errno}"
    finally:
        s.close()

# 2. Independently decrypt inner Kubernetes aescbc Secrets inside S3-downloaded .tar.gz.enc using separately held EncryptionConfiguration key
cfg_txt = pathlib.Path("/fenced/encryption-provider-config.yaml").read_text(encoding="utf-8")
m = re.search(r"secret:\s*([A-Za-z0-9+/=]+)", cfg_txt)
assert m, "Key secret not found in EncryptionConfiguration"
key_bytes = base64.b64decode(m.group(1))
assert len(key_bytes) == 32

pt_bytes = pathlib.Path("/fenced/rancher-backup.tar.gz.enc").read_bytes()
assert pt_bytes.startswith(b"\x1f\x8b"), "Inner archive is not valid gzip!"

with tempfile.TemporaryDirectory() as td:
    td_p = pathlib.Path(td)

    def decrypt_k8s_aescbc(b64_str):
        raw = base64.b64decode(b64_str)
        assert raw.startswith(b"k8s:enc:aescbc:v1:key1:"), "Unexpected aescbc header"
        body = raw.split(b":", 5)[5]
        iv, ct = body[:16], body[16:]
        ct_f = td_p / "ct.bin"
        pt_f = td_p / "pt.bin"
        ct_f.write_bytes(ct)
        subprocess.run(
            ["openssl", "enc", "-d", "-aes-256-cbc", "-in", str(ct_f), "-out", str(pt_f),
             "-K", key_bytes.hex(), "-iv", iv.hex()],
            check=True,
        )
        return json.loads(pt_f.read_bytes().decode("utf-8"))

    # 3. Inspect ALL restored Rancher resources + independently decrypt EVERY aescbc-encrypted Secret!
    objs = []
    decrypted_secrets = 0
    with tarfile.open(fileobj=io.BytesIO(pt_bytes), mode="r:gz") as tf:
        for mem in tf.getmembers():
            if mem.isfile() and mem.name.endswith(".json"):
                raw_json = json.loads(tf.extractfile(mem).read().decode("utf-8"))
                if isinstance(raw_json, str) and mem.name.startswith("secrets."):
                    dec_obj = decrypt_k8s_aescbc(raw_json)
                    assert dec_obj.get("kind") == "Secret", dec_obj.get("kind")
                    objs.append(dec_obj)
                    decrypted_secrets += 1
                elif isinstance(raw_json, dict):
                    objs.append(raw_json)
    assert decrypted_secrets >= 1, "Zero aescbc Secrets decrypted!"

    def find_obj(kind, name):
        for o in objs:
            if o.get("kind") == kind and (o.get("metadata") or {}).get("name") == name:
                return o
        return None

    # Verify security invariants preserved in restored backup
    feat_hide = find_obj("Feature", "hide-local-auth-provider")
    assert feat_hide is not None and (feat_hide.get("spec") or {}).get("value") is True, feat_hide
    feat_cd = find_obj("Feature", "continuous-delivery")
    assert feat_cd is not None and (feat_cd.get("spec") or {}).get("value") is False, feat_cd

    kc_ac = find_obj("AuthConfig", "keycloakoidc")
    assert kc_ac is not None and kc_ac.get("enabled") is True and kc_ac.get("accessMode") == "restricted", kc_ac
    assert kc_ac.get("allowedPrincipalIds") == ["keycloakoidc_user://5eec1154-ae14-4041-8c08-3c51df8e5550"]

    boot_admin = find_obj("User", "user-4x8g2")
    assert boot_admin is not None and boot_admin.get("enabled") is False, boot_admin

    sole_admin = find_obj("User", "u-bfz73pp7eg")
    assert sole_admin is not None

    grbs = [o for o in objs if o.get("kind") == "GlobalRoleBinding" and o.get("globalRoleName") == "admin"]
    assert len(grbs) == 1 and grbs[0].get("userName") == "u-bfz73pp7eg", grbs

    # Verify zero user local tokens revived in backup
    users_by_name = {o["metadata"]["name"]: o for o in objs if o.get("kind") == "User"}
    sys_users = {n for n, u in users_by_name.items() if any(p.startswith("system://") for p in (u.get("principalIds") or []))}
    user_local_tokens = [
        o["metadata"]["name"] for o in objs
        if o.get("kind") == "Token" and o.get("authProvider") == "local" and o.get("userId") not in sys_users
    ]
    assert len(user_local_tokens) == 0, user_local_tokens

    imported_cluster = find_obj("Cluster", "c-ncwst")
    assert imported_cluster is not None

    # Confirm ZERO downstream business PVCs or external etcd objects inside Rancher backup
    downstream_pvcs = [o for o in objs if o.get("kind") == "PersistentVolumeClaim" and (o.get("metadata") or {}).get("namespace") in ("keycloak", "openbao", "forgejo", "hexalith-memories", "stalwart")]
    assert len(downstream_pvcs) == 0

    coverage = {
        "decryptedArchiveBytes": len(pt_bytes),
        "totalRestoredJsonObjects": len(objs),
        "independentlyDecryptedAescbcSecrets": decrypted_secrets,
        "hideLocalAuthProviderTrue": True,
        "continuousDeliveryFalse": True,
        "keycloakOidcRestrictedSoleAdmin": True,
        "bootstrapLocalAdminDisabled": True,
        "soleAdminGlobalRoleBindingCount": 1,
        "revivedUserLocalTokenCount": 0,
        "importedClusterRecordPresent": True,
        "downstreamBusinessPvcsInRancherBackup": 0,
    }

print(json.dumps({"fencingDenials": reachability, "restoredBackupCoverage": coverage}))
PY
)"
T_FENCE_END="$(date +%s)"
FENCE_ELAPSED="$((T_FENCE_END - T_FENCE_START))"
echo "[stage-p8:part3] Fenced isolated restore & decryption passed in ${FENCE_ELAPSED}s: $FENCED_JSON"

# Reconcile Administrator-signed authority lineage strictly from the S3 off-site mirror (simulated primary source loss)
LINEAGE_JSON="$(python3 - "$LEDGER_OFFSITE_DIR" "$LEDGER_HEAD_SHA" <<'PY'
import json, pathlib, shutil, sys, tempfile
sys.path.insert(0, "eng/cluster-management")
import authority_lineage as al

offsite_dir = pathlib.Path(sys.argv[1])
expected_head = sys.argv[2]

# Positive check: reconcile backup cut seq=2 against off-site S3 head seq=3 (post-cut revocation!)
reconciled = al.verify_and_reconcile_ledger(
    offsite_dir,
    expected_offsite_head_sha256=expected_head,
    backup_cut_seq=2,
)
assert reconciled["verified"] is True
assert reconciled["postCutRevocationsApplied"] == ["s428-p8-canary-grant"]
assert reconciled["activeGrantIds"] == ["sole-admin-jpiquot-20261206"]
assert reconciled["deputyPresent"] is False

# Negative fail-closed checks on isolated copies (stale head & gapped sequence must keep target fenced!)
neg = {}
try:
    al.verify_and_reconcile_ledger(offsite_dir, expected_offsite_head_sha256="0"*64, backup_cut_seq=2)
    raise AssertionError("Stale head was not rejected!")
except al.AuthorityLineageError as e:
    neg["staleOffsiteHeadDenied"] = str(e)

with tempfile.TemporaryDirectory() as td:
    copy_dir = pathlib.Path(td) / "gapped"
    shutil.copytree(offsite_dir, copy_dir)
    (copy_dir / "seq-0002.json").unlink()
    (copy_dir / "seq-0002.json.sig").unlink()
    try:
        al.verify_and_reconcile_ledger(copy_dir, expected_offsite_head_sha256=expected_head, backup_cut_seq=2)
        raise AssertionError("Gapped lineage was not rejected!")
    except al.AuthorityLineageError as e:
        neg["gappedLineageDenied"] = str(e)

print(json.dumps({"reconciledOffsiteLineage": reconciled, "negativeFailClosedChecks": neg}))
PY
)"
echo "[stage-p8:part3] Off-site authority-lineage reconciliation verified: $LINEAGE_JSON"

# ---------------------------------------------------------------------------
# PART 4: Direct native workload continuity proof (independent of Rancher)
# ---------------------------------------------------------------------------
echo "[stage-p8:part4] Verifying direct native workload administration & Velero backup continuity..."
NATIVE_JSON="$(python3 - <<'PY'
import json, subprocess
def kout(*args):
    return subprocess.check_output(["kubectl", *args]).decode("utf-8").strip()

server = kout("config", "view", "--minify", "--raw", "-o", "jsonpath={.clusters[0].cluster.server}")
assert "rancher.mgmt.hexalith.com" not in server
ks_uid = kout("get", "ns", "kube-system", "-o", "jsonpath={.metadata.uid}")
node_ready = kout("get", "node", "node1", "-o", "jsonpath={.status.conditions[?(@.type==\"Ready\")].status}")
pvcs = [x for x in kout("get", "pvc", "-A", "-o", "jsonpath={range .items[?(@.status.phase==\"Bound\")]}{.metadata.name}{\"\\n\"}{end}").splitlines() if x.strip()]
cani = kout("auth", "can-i", "*", "*")
velero_phase = kout("-n", "velero", "get", "backupstoragelocation", "scaleway-kube-green", "-o", "jsonpath={.status.phase}")
assert ks_uid == "b5860674-1d1e-4a3b-b413-e1bb3b9a4557" and node_ready == "True" and len(pvcs) == 28 and cani == "yes" and velero_phase == "Available"
print(json.dumps({
    "directNativeApiEndpoint": True,
    "rancherProxyBypassed": True,
    "kubeSystemUid": ks_uid,
    "nodeReady": True,
    "boundPvcCount": len(pvcs),
    "authCanIAll": cani,
    "veleroBackupStorageLocationPhase": velero_phase,
}))
PY
)"

# ---------------------------------------------------------------------------
# Write sanitized Stage P8 result.json & update SHA256SUMS
# ---------------------------------------------------------------------------
python3 - "$DECISION_DIR/result.json" "$BUCKET_INFO" "$RB_VER_JSON" "$RB_ELAPSED" "$K3S_VER_JSON" "$K3S_BACKUP_ELAPSED" "$K3S_RESTORE_JSON" "$K3S_RESTORE_ELAPSED" "$LEDGER_VER_JSON" "$FENCED_JSON" "$FENCE_ELAPSED" "$LINEAGE_JSON" "$NATIVE_JSON" <<'PY'
import datetime, json, pathlib, sys
out_path = pathlib.Path(sys.argv[1])
result = {
    "schemaVersion": 1,
    "story": "4.28",
    "stage": "P8",
    "decisionId": "s428-stage-p8-backup-restore-20261206",
    "completedAtUtc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "rancherMgmtRemainsAirgapped": True,
    "s3BucketVerification": json.loads(sys.argv[2]),
    "rancherAppEncryptedBackup": {
        "backupDurationSeconds": int(sys.argv[4]),
        "s3ImmutableReadback": json.loads(sys.argv[3]),
        "encryptionKeyCustody": "separate-outside-rancher-mgmt-and-outside-git",
    },
    "k3sNativeSqliteConfigBackup": {
        "backupDurationSeconds": int(sys.argv[6]),
        "restoreDurationSeconds": int(sys.argv[8]),
        "s3ImmutableReadback": json.loads(sys.argv[5]),
        "restoreIntegrity": json.loads(sys.argv[7]),
        "encryptionKeyCustody": "separate-outside-rancher-mgmt-and-outside-git",
    },
    "authorityLedgerOffsiteMirror": json.loads(sys.argv[9]),
    "fencedIsolatedRestore": {
        "isolationMode": "docker-network-none",
        "elapsedSeconds": int(sys.argv[11]),
        "details": json.loads(sys.argv[10]),
        "authorityLineageReconciliation": json.loads(sys.argv[12]),
        "targetKeptFencedZeroReconnection": True,
    },
    "independentNativeContinuity": json.loads(sys.argv[13]),
    "status": "passed",
}
out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2))
PY

(
  cd "$DECISION_DIR"
  sha256sum decision.json decision.json.sig result.json > SHA256SUMS
  sha256sum -c SHA256SUMS
)
echo "=== STAGE P8 COMPLETE (status: passed) ==="
