#!/usr/bin/env bash
set -euo pipefail

# Surgical Stage P5 node1 nftables update:
# Adds the single pre-DNAT conntrack rule in table `inet hexalith_stage_p2_mgmt`
# so rancher-mgmt (10.250.28.2) can reach Traefik hostPort 443 (192.168.1.30:443 -> auth.tache.ai)
# after PREROUTING DNAT rewrites the destination to the Traefik Pod IP:8443.
# Does NOT touch Calico, kube-proxy, or any other nftables table.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

SSH_TARGET="${NODE_SSH:-jpiquot@192.168.1.30}"
DECISION_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p5-auth-20261206"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --ssh-target) SSH_TARGET="$2"; shift 2 ;;
    *) echo "ERROR: Unknown argument: $1" >&2; exit 2 ;;
  esac
done

# 1. Verify signed Stage P5 decision
python3 - "$DECISION_DIR/decision.json" "$DECISION_DIR/decision.json.sig" <<'PY'
import datetime, json, pathlib, subprocess, sys, tempfile

dec_path, sig_path = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
dec = json.loads(dec_path.read_text(encoding="utf-8"))
assert dec["stage"] == "P5" and dec["liveOperationsAuthorized"] is True
now = datetime.datetime.now(datetime.timezone.utc)
start = datetime.datetime.fromisoformat(dec["windowStartUtc"].replace("Z", "+00:00"))
end = datetime.datetime.fromisoformat(dec["windowEndUtc"].replace("Z", "+00:00"))
assert start <= now <= end, f"Outside signed UTC window {start}..{end}"
# Verify signature against pinned key from existing ssh-keygen pubkey or sshsig blob
import base64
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
assert fp == dec["pinnedKeyFingerprint"], f"Fingerprint mismatch: {fp}"
with tempfile.NamedTemporaryFile("w", delete=False) as tf:
    tf.write(f"{dec['principal']} {pub_line}\n")
    allowed = tf.name
try:
    subprocess.run(
        ["ssh-keygen", "-Y", "verify", "-f", allowed, "-I", dec["principal"], "-n", dec["signatureNamespace"], "-s", str(sig_path)],
        stdin=dec_path.open("rb"),
        check=True,
    )
finally:
    pathlib.Path(allowed).unlink(missing_ok=True)
print("[stage-p5-nft] Signed Stage P5 decision verified and within UTC window.")
PY

RULE_LINE='    iifname "virbr-mgmt" ip saddr 10.250.28.2 ct original ip daddr 192.168.1.30 ct original protocol tcp ct original proto-dst 443 accept'

echo "[stage-p5-nft] Applying pre-DNAT 192.168.1.30:443 accept rule to /etc/nftables.d/hexalith-stage-p2-mgmt.nft on $SSH_TARGET..."
ssh "$SSH_TARGET" "sudo bash -euo pipefail -c $(printf '%q' "
  NFT_FILE=/etc/nftables.d/hexalith-stage-p2-mgmt.nft
  test -f \"\$NFT_FILE\"
  if ! grep -Fq 'ct original ip daddr 192.168.1.30' \"\$NFT_FILE\"; then
    cp -a \"\$NFT_FILE\" \"\${NFT_FILE}.bak-s428-p5\"
    python3 - \"\$NFT_FILE\" <<'PY'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
txt = p.read_text(encoding='utf-8')
anchor = '    iifname \"virbr-mgmt\" ip saddr 10.250.28.2 ip daddr { 192.168.1.30/32, 51.159.42.0/23 } tcp dport 443 accept'
addition = '    iifname \"virbr-mgmt\" ip saddr 10.250.28.2 ct original ip daddr 192.168.1.30 ct original protocol tcp ct original proto-dst 443 accept'
assert anchor in txt, 'Expected anchor rule not found in hexalith-stage-p2-mgmt.nft'
txt = txt.replace(anchor, anchor + '\n' + addition, 1)
p.write_text(txt, encoding='utf-8')
PY
  fi
  nft -c -f \"\$NFT_FILE\"
  nft -f \"\$NFT_FILE\"
  nft list table inet hexalith_stage_p2_mgmt
")"

echo "[stage-p5-nft] Verifying node1 Kubernetes health and 28 Bound PVCs unchanged..."
KS_UID="$(kubectl get ns kube-system -o jsonpath='{.metadata.uid}')"
[[ "$KS_UID" == "b5860674-1d1e-4a3b-b413-e1bb3b9a4557" ]]
READY="$(kubectl get node node1 -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}')"
[[ "$READY" == "True" ]]
PVCS="$(kubectl get pvc -A -o jsonpath='{range .items[?(@.status.phase=="Bound")]}{.metadata.name}{"\n"}{end}' | wc -l)"
[[ "$PVCS" -eq 28 ]]
echo "[stage-p5-nft] OK: node1 Ready=True, kube-system UID matched, 28 Bound PVCs intact."
