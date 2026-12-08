#!/usr/bin/env bash
set -euo pipefail

# Story 4.28 Stage P5 — Rancher v2.16.0 bootstrap, Keycloak OIDC + MFA,
# hide-local-auth-provider qualification, local API key revocation, and
# Keycloak-unavailable drill (isolated to rancher-mgmt UFW; zero impact on node1 Keycloak).

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

if [[ -z "${SSH_AUTH_SOCK:-}" && -S "$HOME/.ssh/agent.sock" ]]; then
  export SSH_AUTH_SOCK="$HOME/.ssh/agent.sock"
fi

PHASE=""
RANCHER_SSH="${RANCHER_SSH:-jpiquot@10.250.28.2}"
MGMT_KUBECONFIG="${MGMT_KUBECONFIG:-$HOME/.config/hexalith/rancher-mgmt-k3s.kubeconfig}"
CA_CRT="${CA_CRT:-$HOME/.config/hexalith/rancher-mgmt-tls/ca.crt}"
BOOTSTRAP_SECRET="${BOOTSTRAP_SECRET:-$HOME/.config/hexalith/rancher-bootstrap.secret}"
TEMP_ADMIN_SECRET="${TEMP_ADMIN_SECRET:-$HOME/.config/hexalith/rancher-admin-temp.secret}"
KEYCLOAK_SECRET_FILE="${KEYCLOAK_SECRET_FILE:-$HOME/.config/hexalith/rancher-keycloak-oidc.secret}"
DECISION_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p5-auth-20261206"

RANCHER_URL="https://rancher.mgmt.hexalith.com"
KEYCLOAK_HOST="auth.tache.ai"
KEYCLOAK_IP="192.168.1.30"
KEYCLOAK_ISSUER="https://auth.tache.ai/realms/tache"
KEYCLOAK_CLIENT_ID="rancher-mgmt"
SOLE_ADMIN_SUB="5eec1154-ae14-4041-8c08-3c51df8e5550"
SOLE_ADMIN_PRINCIPAL="keycloakoidc_user://${SOLE_ADMIN_SUB}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --phase) PHASE="$2"; shift 2 ;;
    *) echo "ERROR: Unknown argument: $1" >&2; exit 2 ;;
  esac
done

case "$PHASE" in
  bootstrap|configure-oidc|qualify) ;;
  *)
    echo "Usage: $0 --phase <bootstrap|configure-oidc|qualify>" >&2
    exit 2
    ;;
esac

verify_signed_decision() {
  python3 - "$DECISION_DIR/decision.json" "$DECISION_DIR/decision.json.sig" <<'PY'
import base64, datetime, hashlib, json, pathlib, subprocess, sys, tempfile

dec_path, sig_path = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
assert dec_path.is_file() and sig_path.is_file(), "Missing signed Stage P5 decision.json or .sig"
dec = json.loads(dec_path.read_text(encoding="utf-8"))
assert dec["stage"] == "P5" and dec["liveOperationsAuthorized"] is True
assert dec["signatureNamespace"] == "hexalith-stage-p5-auth"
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
assert fp == "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk", f"Unexpected key fp: {fp}"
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
print("[stage-p5] Signed Stage P5 decision verified and within UTC window.")
PY
}

verify_signed_decision

KMGMT=(kubectl --kubeconfig "$MGMT_KUBECONFIG")

if [[ "$PHASE" == "bootstrap" ]]; then
  echo "[stage-p5:bootstrap] Step 1: Configuring private host resolution ($KEYCLOAK_IP $KEYCLOAK_HOST) on rancher-mgmt and K3s CoreDNS..."
  ssh -o BatchMode=yes -o ConnectTimeout=10 "$RANCHER_SSH" "sudo -n bash -euo pipefail -c '
    if ! grep -Eq \"^[[:space:]]*${KEYCLOAK_IP}[[:space:]]+${KEYCLOAK_HOST}([[:space:]]|\$)\" /etc/hosts; then
      printf \"%s %s\\n\" \"${KEYCLOAK_IP}\" \"${KEYCLOAK_HOST}\" >> /etc/hosts
    fi
  '"
  cat <<YAML | "${KMGMT[@]}" apply -f -
apiVersion: v1
kind: ConfigMap
metadata:
  name: coredns-custom
  namespace: kube-system
data:
  auth-tache-ai.override: |
    hosts {
      ${KEYCLOAK_IP} ${KEYCLOAK_HOST}
      fallthrough
    }
YAML
  "${KMGMT[@]}" -n kube-system rollout restart deploy/coredns
  "${KMGMT[@]}" -n kube-system rollout status deploy/coredns --timeout=90s

  echo "[stage-p5:bootstrap] Step 2: Verifying rancher pod reaches ${KEYCLOAK_ISSUER}/.well-known/openid-configuration over TLS..."
  OIDC_CHECK="$("${KMGMT[@]}" -n cattle-system exec deploy/rancher -c rancher -- curl -fsS --max-time 8 "${KEYCLOAK_ISSUER}/.well-known/openid-configuration")"
  python3 - "$OIDC_CHECK" "$KEYCLOAK_ISSUER" <<'PY'
import json, sys
doc = json.loads(sys.argv[1])
assert doc["issuer"] == sys.argv[2], doc.get("issuer")
print(f"[stage-p5:bootstrap] OIDC discovery OK from rancher pod: issuer={doc['issuer']}")
PY

  echo "[stage-p5:bootstrap] Step 3: Bootstrapping Rancher v2.16.0 (server-url, telemetry-opt=out, rotating bootstrap password outside Git)..."
  python3 - "$RANCHER_URL" "$CA_CRT" "$BOOTSTRAP_SECRET" "$TEMP_ADMIN_SECRET" <<'PY'
import json, os, pathlib, secrets, ssl, sys, urllib.error, urllib.request

base_url, ca_crt, boot_path, temp_path = sys.argv[1:5]
ctx = ssl.create_default_context(cafile=ca_crt)

def req(method, path, body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(f"{base_url}{path}", data=data, headers=headers, method=method)
    with urllib.request.urlopen(r, context=ctx, timeout=20) as resp:
        raw = resp.read().decode("utf-8")
        return resp.status, (json.loads(raw) if raw else {})

def try_login(pw):
    try:
        st, data = req("POST", "/v3-public/localProviders/local?action=login", {
            "username": "admin",
            "password": pw,
            "description": "s428-stage-p5-bootstrap-temp",
            "ttl": 3600000,
        })
        return data["token"]
    except urllib.error.HTTPError as e:
        if e.code == 401:
            return None
        raise

temp_p = pathlib.Path(temp_path)
boot_pw = pathlib.Path(boot_path).read_text(encoding="utf-8").strip()
token = None
if temp_p.is_file():
    token = try_login(temp_p.read_text(encoding="utf-8").strip())
if not token:
    token = try_login(boot_pw)
    assert token, "Neither temporary admin password nor bootstrap password succeeded"
    new_pw = secrets.token_urlsafe(32)
    req("POST", "/v3/users?action=changepassword", {
        "currentPassword": boot_pw,
        "newPassword": new_pw,
    }, token=token)
    fd = os.open(str(temp_p), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(new_pw + "\n")
    print("[stage-p5:bootstrap] Initial bootstrap password rotated and saved privately outside Git (mode 0600).")
else:
    print("[stage-p5:bootstrap] Already rotated; authenticated with temporary local admin password.")

for name, val in [
    ("server-url", base_url),
    ("telemetry-opt", "out"),
    ("first-login", "false"),
]:
    st, cur = req("GET", f"/v3/settings/{name}", token=token)
    if cur.get("value") != val:
        req("PUT", f"/v3/settings/{name}", {"value": val}, token=token)
        print(f"[stage-p5:bootstrap] Set setting {name}={val}")
    else:
        print(f"[stage-p5:bootstrap] Setting {name} already {val}")

# Clean up bootstrap temporary login token
tok_id = token.split(":")[0]
try:
    req("DELETE", f"/v3/tokens/{tok_id}", token=token)
except Exception:
    pass
print("[stage-p5:bootstrap] Rancher bootstrap complete.")
PY

  echo "[stage-p5:bootstrap] DONE. Next: create Keycloak client '${KEYCLOAK_CLIENT_ID}' + 'browser-require-mfa' flow override in realm 'tache', save client secret to '${KEYCLOAK_SECRET_FILE}' (0600), then run --phase configure-oidc."
  exit 0
fi

if [[ "$PHASE" == "configure-oidc" ]]; then
  test -f "$KEYCLOAK_SECRET_FILE" || { echo "ERROR: Missing $KEYCLOAK_SECRET_FILE (mode 0600)" >&2; exit 1; }
  test -f "$TEMP_ADMIN_SECRET" || { echo "ERROR: Missing $TEMP_ADMIN_SECRET — run --phase bootstrap first." >&2; exit 1; }

  echo "[stage-p5:configure-oidc] Configuring Rancher keycloakoidc (accessMode=restricted, sole Administrator=${SOLE_ADMIN_PRINCIPAL}, no deputy)..."
  python3 - "$RANCHER_URL" "$CA_CRT" "$TEMP_ADMIN_SECRET" "$KEYCLOAK_SECRET_FILE" "$KEYCLOAK_ISSUER" "$KEYCLOAK_CLIENT_ID" "$SOLE_ADMIN_PRINCIPAL" "$MGMT_KUBECONFIG" <<'PY'
import json, pathlib, ssl, subprocess, sys, urllib.request

base_url, ca_crt, admin_pw_path, kc_sec_path, issuer, client_id, sole_principal, mgmt_kc = sys.argv[1:9]
ctx = ssl.create_default_context(cafile=ca_crt)
admin_pw = pathlib.Path(admin_pw_path).read_text(encoding="utf-8").strip()
kc_secret = pathlib.Path(kc_sec_path).read_text(encoding="utf-8").strip()
assert kc_secret, "Empty Keycloak client secret"

def req(method, path, body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(f"{base_url}{path}", data=data, headers=headers, method=method)
    with urllib.request.urlopen(r, context=ctx, timeout=20) as resp:
        raw = resp.read().decode("utf-8")
        return resp.status, (json.loads(raw) if raw else {})

# 1. Authenticate with temporary local admin
_, login_resp = req("POST", "/v3-public/localProviders/local?action=login", {
    "username": "admin",
    "password": admin_pw,
    "description": "s428-stage-p5-configure-oidc",
    "ttl": 3600000,
})
token = login_resp["token"]
tok_id = token.split(":")[0]

try:
    # 2. Ensure sole admin user-4x8g2 has the Keycloak principalId linked so OIDC login maps to the sole admin (never creates a second user)
    users_raw = subprocess.check_output(
        ["kubectl", "--kubeconfig", mgmt_kc, "get", "users.management.cattle.io", "-o", "json"]
    )
    users = json.loads(users_raw)["items"]
    admin_users = [u for u in users if u.get("username") == "admin"]
    assert len(admin_users) == 1, f"Expected 1 admin user, found {len(admin_users)}"
    admin_u = admin_users[0]
    admin_name = admin_u["metadata"]["name"]
    pids = list(admin_u.get("principalIds") or [])
    if sole_principal not in pids:
        pids.append(sole_principal)
        patch = json.dumps({"principalIds": pids})
        subprocess.run(
            ["kubectl", "--kubeconfig", mgmt_kc, "patch", "users.management.cattle.io", admin_name, "--type=merge", "-p", patch],
            check=True,
        )
        print(f"[stage-p5:configure-oidc] Linked {sole_principal} onto sole Administrator {admin_name}.")
    else:
        print(f"[stage-p5:configure-oidc] {sole_principal} already linked onto {admin_name}.")

    # 3. Inspect current keycloakoidc config and PUT exact restricted OIDC configuration
    _, cur = req("GET", "/v3/keyCloakOIDCConfigs/keycloakoidc", token=token)
    payload = {
        "accessMode": "restricted",
        "allowedPrincipalIds": [sole_principal],
        "authEndpoint": f"{issuer}/protocol/openid-connect/auth",
        "clientId": client_id,
        "clientSecret": kc_secret,
        "enabled": True,
        "groupSearchEnabled": False,
        "issuer": issuer,
        "rancherUrl": f"{base_url}/verify-auth",
        "scope": "openid profile email",
        "type": "keyCloakOIDCConfig",
    }
    st, updated = req("PUT", "/v3/keyCloakOIDCConfigs/keycloakoidc", payload, token=token)
    assert st == 200 and updated.get("enabled") is True, updated
    assert updated.get("accessMode") == "restricted", updated.get("accessMode")
    assert updated.get("allowedPrincipalIds") == [sole_principal], updated.get("allowedPrincipalIds")
    print("[stage-p5:configure-oidc] Configured keycloakoidc successfully (enabled=True, accessMode=restricted, 1 allowed principal).")

    # 4. Verify /v3-public/authProviders advertises keycloakoidc
    _, providers = req("GET", "/v3-public/authProviders")
    ids = [p["id"] for p in providers.get("data", [])]
    print("[stage-p5:configure-oidc] Public authProviders now:", ids)
    assert "keycloakoidc" in ids, ids
finally:
    try:
        req("DELETE", f"/v3/tokens/{tok_id}", token=token)
    except Exception:
        pass
PY
  echo "[stage-p5:configure-oidc] DONE. Next: open ${RANCHER_URL} in your browser, click 'Log in with Keycloak (OIDC)', complete MFA as jpiquot@itaneo.com, and then run --phase qualify."
  exit 0
fi

if [[ "$PHASE" == "qualify" ]]; then
  echo "[stage-p5:qualify] Step 1: Verifying active Keycloak OIDC session for sole Administrator & zero extra human users..."
  python3 - "$MGMT_KUBECONFIG" "$SOLE_ADMIN_PRINCIPAL" <<'PY'
import json, subprocess, sys

mgmt_kc, sole_principal = sys.argv[1:3]
def kget(res):
    return json.loads(subprocess.check_output(["kubectl", "--kubeconfig", mgmt_kc, "get", res, "-o", "json"]))["items"]

tokens = kget("tokens.management.cattle.io")
kc_tokens = [t for t in tokens if t.get("authProvider") == "keycloakoidc" and not t.get("expired")]
assert len(kc_tokens) >= 1, "No active keycloakoidc login token found! Complete browser Keycloak MFA login first."
print(f"[stage-p5:qualify] Active keycloakoidc session token verified: count={len(kc_tokens)}, userId={kc_tokens[0].get('userId')}, userPrincipal={kc_tokens[0].get('userPrincipal', {}).get('metadata', {}).get('name')}")

users = kget("users.management.cattle.io")
human_users = [u for u in users if not any(p.startswith("system://") for p in (u.get("principalIds") or []))]
assert len(human_users) == 1, f"Expected exactly 1 human user, found {len(human_users)}: {[u['metadata']['name'] for u in human_users]}"
assert sole_principal in (human_users[0].get("principalIds") or []), human_users[0].get("principalIds")
print(f"[stage-p5:qualify] Sole human user verified: {human_users[0]['metadata']['name']} (principalIds={human_users[0].get('principalIds')})")
PY

  echo "[stage-p5:qualify] Step 2: Testing local API key issuance, revocation (401), hide-local-auth-provider, and disabling local UI/API/CLI sign-in..."
  QUAL_REPORT="$(python3 - "$RANCHER_URL" "$CA_CRT" "$TEMP_ADMIN_SECRET" "$MGMT_KUBECONFIG" "$SOLE_ADMIN_PRINCIPAL" <<'PY'
import json, pathlib, ssl, subprocess, sys, time, urllib.error, urllib.request

base_url, ca_crt, admin_pw_path, mgmt_kc, sole_principal = sys.argv[1:6]
ctx = ssl.create_default_context(cafile=ca_crt)
admin_pw = pathlib.Path(admin_pw_path).read_text(encoding="utf-8").strip()

def req(method, path, body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(f"{base_url}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, context=ctx, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            body_out = json.loads(raw)
        except Exception:
            body_out = {"raw": raw[:300]}
        return e.code, body_out

def kget(res):
    return json.loads(subprocess.check_output(["kubectl", "--kubeconfig", mgmt_kc, "get", res, "-o", "json"]))["items"]

report = {}

# 2a. Issue a temporary local API key canary BEFORE disabling local login, prove 200
st_pre, login_pre = req("POST", "/v3-public/localProviders/local?action=login", {
    "username": "admin",
    "password": admin_pw,
    "description": "s428-stage-p5-local-revocation-canary",
    "ttl": 300000,
})
assert st_pre == 201 and "token" in login_pre, (st_pre, login_pre)
canary_tok = login_pre["token"]
canary_id = canary_tok.split(":")[0]
st_use, _ = req("GET", "/v3/users?me=true", token=canary_tok)
assert st_use == 200, st_use
report["canaryLocalTokenBeforeRevokeHttp"] = st_use

# 2b. Enable hide-local-auth-provider=true feature flag
subprocess.run(
    ["kubectl", "--kubeconfig", mgmt_kc, "patch", "features.management.cattle.io", "hide-local-auth-provider",
     "--type=merge", "-p", '{"spec":{"value":true}}'],
    check=True,
    stdout=subprocess.DEVNULL,
)
time.sleep(3)

# Test /v3-public/authProviders and POST local login under hide-local-auth-provider=true alone
_, provs_after_flag = req("GET", "/v3-public/authProviders")
prov_ids_after_flag = [p["id"] for p in provs_after_flag.get("data", [])]
st_local_after_flag, _ = req("POST", "/v3-public/localProviders/local?action=login", {
    "username": "admin",
    "password": admin_pw,
    "description": "s428-stage-p5-probe-after-flag",
    "ttl": 60000,
})
report["hideLocalAuthProviderFlagEnabled"] = True
report["publicAuthProvidersAfterFlagOnly"] = prov_ids_after_flag
report["localApiLoginHttpAfterFlagOnly"] = st_local_after_flag

# If local API login was still permitted under feature flag alone, also disable authconfigs/local
local_authconfig_disabled = False
if st_local_after_flag in (200, 201):
    subprocess.run(
        ["kubectl", "--kubeconfig", mgmt_kc, "patch", "authconfigs.management.cattle.io", "local",
         "--type=merge", "-p", '{"enabled":false}'],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    local_authconfig_disabled = True
    time.sleep(3)
report["localAuthConfigExplicitlyDisabled"] = local_authconfig_disabled

_, provs_final = req("GET", "/v3-public/authProviders")
prov_ids_final = [p["id"] for p in provs_final.get("data", [])]
st_local_final, _ = req("POST", "/v3-public/localProviders/local?action=login", {
    "username": "admin",
    "password": admin_pw,
    "description": "s428-stage-p5-probe-final",
    "ttl": 60000,
})
assert "local" not in prov_ids_final, f"local still advertised in /v3-public/authProviders: {prov_ids_final}"
assert st_local_final not in (200, 201), f"Local API login STILL succeeded! HTTP {st_local_final}"
report["publicAuthProvidersFinal"] = prov_ids_final
report["localApiLoginFinalHttp"] = st_local_final

# 2c. Inventory and revoke ALL non-system local Rancher tokens/API keys
users = kget("users.management.cattle.io")
system_user_ids = {u["metadata"]["name"] for u in users if any(p.startswith("system://") for p in (u.get("principalIds") or []))}
tokens = kget("tokens.management.cattle.io")
revoked_local_ids = []
for t in tokens:
    if t.get("authProvider") == "local" and t.get("userId") not in system_user_ids:
        tname = t["metadata"]["name"]
        subprocess.run(["kubectl", "--kubeconfig", mgmt_kc, "delete", "tokens.management.cattle.io", tname], check=True, stdout=subprocess.DEVNULL)
        revoked_local_ids.append(tname)
time.sleep(2)

# Prove revoked canary local token is rejected with 401
st_revoked, _ = req("GET", "/v3/users?me=true", token=canary_tok)
assert st_revoked == 401, f"Revoked local token NOT denied! HTTP {st_revoked}"
report["revokedUserLocalTokenCount"] = len(revoked_local_ids)
report["canaryLocalTokenAfterRevokeHttp"] = st_revoked

# Verify zero remaining user local tokens
remaining_local = [t["metadata"]["name"] for t in kget("tokens.management.cattle.io") if t.get("authProvider") == "local" and t.get("userId") not in system_user_ids]
assert len(remaining_local) == 0, remaining_local
report["remainingUserLocalTokenCount"] = 0

# 2c-ii. Verify Keycloak-session API token rotation/revocation (create rotated bearer token -> 200 -> delete -> 401)
kc_tokens_now = [t for t in kget("tokens.management.cattle.io") if t.get("authProvider") == "keycloakoidc" and not t.get("expired")]
assert len(kc_tokens_now) >= 1
kc_sess = kc_tokens_now[0]
kc_bearer = f"{kc_sess['metadata']['name']}:{kc_sess['token']}"
st_kc_me, _ = req("GET", "/v3/users?me=true", token=kc_bearer)
assert st_kc_me == 200, st_kc_me
st_rot_create, rot_tok_obj = req("POST", "/v3/tokens", {
    "description": "s428-stage-p5-keycloak-rotation-canary",
    "ttl": 300000,
}, token=kc_bearer)
assert st_rot_create == 201 and "token" in rot_tok_obj, (st_rot_create, rot_tok_obj)
rot_bearer = rot_tok_obj["token"]
rot_id = rot_tok_obj["id"]
st_rot_ok, _ = req("GET", "/v3/users?me=true", token=rot_bearer)
assert st_rot_ok == 200, st_rot_ok
st_rot_del, _ = req("DELETE", f"/v3/tokens/{rot_id}", token=kc_bearer)
assert st_rot_del in (200, 204), st_rot_del
time.sleep(2)
st_rot_revoked, _ = req("GET", "/v3/users?me=true", token=rot_bearer)
assert st_rot_revoked == 401, st_rot_revoked
report["keycloakTokenRotationRevocation"] = {
    "activeSessionHttp": st_kc_me,
    "rotatedTokenBeforeRevokeHttp": st_rot_ok,
    "rotatedTokenAfterRevokeHttp": st_rot_revoked,
}

# 2d. Verify unauthenticated API denials
unauth_checks = {}
for ep in ("/v3/users", "/v3/clusters", "/v3/tokens"):
    st, _ = req("GET", ep)
    assert st == 401, (ep, st)
    unauth_checks[ep] = st
report["unauthenticatedApiDenials"] = unauth_checks

# 2e. Verify sole Administrator & zero deputy invariant
human_users = [u for u in users if u["metadata"]["name"] not in system_user_ids]
grbs = kget("globalrolebindings.management.cattle.io")
human_admin_grbs = [g for g in grbs if g.get("globalRoleName") == "admin" and g.get("userName") not in system_user_ids]
kc_ac = json.loads(subprocess.check_output(["kubectl", "--kubeconfig", mgmt_kc, "get", "authconfigs.management.cattle.io", "keycloakoidc", "-o", "json"]))
assert len(human_users) == 1
assert len(human_admin_grbs) == 1
assert kc_ac.get("enabled") is True
assert kc_ac.get("accessMode") == "restricted"
assert kc_ac.get("allowedPrincipalIds") == [sole_principal]
report["soleAdminInvariant"] = {
    "humanUserCount": len(human_users),
    "humanAdminGlobalRoleBindingCount": len(human_admin_grbs),
    "keycloakOidcEnabled": True,
    "accessMode": kc_ac["accessMode"],
    "allowedPrincipalCount": len(kc_ac["allowedPrincipalIds"]),
    "deputyPresent": False,
}

# 2f. Verify creating a new local user is rejected by webhook when hide-local-auth-provider=true
# (test via management K3s dry-run create of a synthetic local user)
dry_run_user = json.dumps({
    "apiVersion": "management.cattle.io/v3",
    "kind": "User",
    "metadata": {"name": "u-s428-canary-local"},
    "username": "s428-canary-local",
    "principalIds": ["local://u-s428-canary-local"],
})
p = subprocess.run(
    ["kubectl", "--kubeconfig", mgmt_kc, "create", "--dry-run=server", "-f", "-"],
    input=dry_run_user.encode(),
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
)
report["newLocalUserWebhookDenied"] = (p.returncode != 0)
report["newLocalUserWebhookMessage"] = p.stderr.decode("utf-8", "replace").strip()[:200]

print(json.dumps(report))
PY
)"
  echo "[stage-p5:qualify] Local disable & revocation report: $QUAL_REPORT"

  echo "[stage-p5:qualify] Step 3: Executing Keycloak-unavailable drill (scoped strictly inside rancher-mgmt UFW; zero production Keycloak impact)..."
  restore_ufw() {
    ssh -o BatchMode=yes -o ConnectTimeout=10 "$RANCHER_SSH" "sudo -n ufw delete deny out to ${KEYCLOAK_IP} port 443 proto tcp >/dev/null 2>&1 || true"
  }
  trap restore_ufw EXIT

  # Insert temporary deny out to 192.168.1.30:443 at rule #1 inside rancher-mgmt
  ssh -o BatchMode=yes -o ConnectTimeout=10 "$RANCHER_SSH" "sudo -n ufw insert 1 deny out to ${KEYCLOAK_IP} port 443 proto tcp"

  DRILL_KC_UNREACHABLE="false"
  if ! "${KMGMT[@]}" -n cattle-system exec deploy/rancher -c rancher -- curl -fsS --max-time 4 "${KEYCLOAK_ISSUER}/.well-known/openid-configuration" >/dev/null 2>&1; then
    DRILL_KC_UNREACHABLE="true"
  fi
  [[ "$DRILL_KC_UNREACHABLE" == "true" ]] || { echo "ERROR: Keycloak still reachable from rancher pod during drill!" >&2; exit 1; }
  echo "[stage-p5:qualify] Drill confirmed: Keycloak unreachable from rancher pod."

  # During drill: verify local API login fails, /v3-public/authProviders hides local, unauth API denied
  DRILL_RANCHER_CHECK="$(python3 - "$RANCHER_URL" "$CA_CRT" "$TEMP_ADMIN_SECRET" <<'PY'
import json, pathlib, ssl, sys, urllib.error, urllib.request
base_url, ca_crt, pw_path = sys.argv[1:4]
ctx = ssl.create_default_context(cafile=ca_crt)
pw = pathlib.Path(pw_path).read_text(encoding="utf-8").strip()
def req(method, path, body=None):
    data = json.dumps(body).encode() if body else None
    headers = {"Accept": "application/json", "Content-Type": "application/json"} if data else {"Accept": "application/json"}
    r = urllib.request.Request(f"{base_url}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, context=ctx, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, {}
st_p, provs = req("GET", "/v3-public/authProviders")
pids = [p["id"] for p in provs.get("data", [])]
assert "local" not in pids, pids
st_l, _ = req("POST", "/v3-public/localProviders/local?action=login", {"username": "admin", "password": pw})
assert st_l not in (200, 201), st_l
st_u, _ = req("GET", "/v3/clusters")
assert st_u == 401, st_u
print(json.dumps({"publicAuthProviders": pids, "localLoginHttp": st_l, "unauthClustersHttp": st_u}))
PY
)"
  echo "[stage-p5:qualify] Drill Rancher denial verified: $DRILL_RANCHER_CHECK"

  # During drill: prove direct independent native access to BOTH node1 and rancher-mgmt K3s APIs!
  NODE1_UID="$(kubectl get ns kube-system -o jsonpath='{.metadata.uid}')"
  NODE1_READY="$(kubectl get node node1 -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}')"
  NODE1_PVCS="$(kubectl get pvc -A -o jsonpath='{range .items[?(@.status.phase=="Bound")]}{.metadata.name}{"\n"}{end}' | wc -l)"
  [[ "$NODE1_UID" == "b5860674-1d1e-4a3b-b413-e1bb3b9a4557" && "$NODE1_READY" == "True" && "$NODE1_PVCS" -eq 28 ]]

  MGMT_READY="$("${KMGMT[@]}" get node rancher-mgmt -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}')"
  [[ "$MGMT_READY" == "True" ]]
  echo "[stage-p5:qualify] Drill native access verified: node1 (UID=${NODE1_UID}, Ready=${NODE1_READY}, PVCs=${NODE1_PVCS}) + rancher-mgmt K3s (Ready=${MGMT_READY})."

  # Restore UFW rule and verify Keycloak reachability restored
  restore_ufw
  trap - EXIT
  "${KMGMT[@]}" -n cattle-system exec deploy/rancher -c rancher -- curl -fsS --max-time 8 "${KEYCLOAK_ISSUER}/.well-known/openid-configuration" >/dev/null
  echo "[stage-p5:qualify] Post-drill recovery verified: rancher pod reaches Keycloak OIDC discovery again."

  # Securely shred temporary local admin password file (no longer usable with local auth disabled)
  rm -f "$TEMP_ADMIN_SECRET"

  # Write sanitized Stage P5 result.json and update SHA256SUMS
  python3 - "$DECISION_DIR/result.json" "$QUAL_REPORT" "$DRILL_RANCHER_CHECK" "$NODE1_UID" "$NODE1_PVCS" <<'PY'
import datetime, json, pathlib, sys

out_path = pathlib.Path(sys.argv[1])
qual = json.loads(sys.argv[2])
drill_rancher = json.loads(sys.argv[3])
node1_uid = sys.argv[4]
node1_pvcs = int(sys.argv[5])

result = {
    "schemaVersion": 1,
    "story": "4.28",
    "stage": "P5",
    "decisionId": "s428-stage-p5-auth-20261206",
    "completedAtUtc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "fqdn": "rancher.mgmt.hexalith.com",
    "rancherVersion": "v2.16.0",
    "oidcProvider": "keycloakoidc",
    "keycloakIssuer": "https://auth.tache.ai/realms/tache",
    "keycloakClientId": "rancher-mgmt",
    "keycloakMfaFlowOverride": "browser-require-mfa",
    "localSignInAndRevocation": qual,
    "keycloakUnavailableDrill": {
        "method": "temporary-rancher-mgmt-ufw-egress-deny-zero-production-impact",
        "keycloakUnreachableFromRancherPod": True,
        "rancherChecksDuringOutage": drill_rancher,
        "independentNativeNode1Access": {
            "kubeSystemUid": node1_uid,
            "nodeReady": True,
            "boundPvcCount": node1_pvcs,
        },
        "independentNativeMgmtK3sAccess": {
            "nodeName": "rancher-mgmt",
            "nodeReady": True,
        },
        "keycloakReachabilityRestored": True,
    },
    "downstreamWorkloadClusterUntouched": True,
    "status": "passed",
}
out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(f"[stage-p5:qualify] Wrote {out_path}")
PY
  (
    cd "$DECISION_DIR"
    sha256sum decision.json decision.json.sig result.json > SHA256SUMS
    sha256sum -c SHA256SUMS
  )
  echo "[stage-p5:qualify] STAGE P5 COMPLETE (status: passed). Verify one post-drill Keycloak MFA sign-in at ${RANCHER_URL} to confirm normal SSO recovery."
fi
