# Story 4.28 Stage P5 — Rancher v2.16.0 Bootstrap, Keycloak OIDC + MFA, `hide-local-auth-provider` & Keycloak-Unavailable Drill

**Status: Prepared — awaiting Administrator detached SSH signature (`hexalith-stage-p5-auth`).**

Grounded in verified [Stage P2](RANCHER-STAGE-P2-VM.md) (`result.json` SHA-256 `263370ddb406ef0136b252b437d249247206a5f177841f958a83225f8825eefb`), signed [Stage P3 AC10 gate](RANCHER-STAGE-P3-ARTIFACTS.md), and verified [Stage P4](RANCHER-STAGE-P4-INSTALL.md) (`result.json` SHA-256 `fd107b0c6f106dd8e86965dd3e65ed753606a9ad852cb142adb39355e14b6c7b`). Covers **AC4** and **AC13** only. Downstream cluster import (Stage P6), named native credential & legacy `jpiquot` cleanup (Stage P7), off-node backups & isolated restore (Stage P8), Story 4.14 staging, and G1 remain held pending their separate signed decisions.

## 1. Live Pre-Stage P5 Findings (2026-12-06)

- **Rancher `v2.16.0` on `rancher-mgmt` (`10.250.28.2`):** healthy (`https://rancher.mgmt.hexalith.com/ping` → `pong` over Private Root CA), `first-login` unexecuted (`server-url` empty), single initial admin user `user-4x8g2` (`GlobalRoleBinding/globalrolebinding-jvnhs` → `admin`), `hide-local-auth-provider` feature flag present (`default: false`), `ISRG_Root_X1.pem` / `ISRG_Root_X2.pem` present in container trust store (trusts `https://auth.tache.ai` Let's Encrypt certificate).
- **Keycloak on `node1` (`https://auth.tache.ai/realms/tache`):** healthy (`2/2` Keycloak + `2/2` CNPG Postgres), private Admin Console at `KC_HOSTNAME_ADMIN=http://localhost:38080`, `tache` realm active with sole Administrator user `jpiquot@itaneo.com` (Keycloak subject UUID `5eec1154-ae14-4041-8c08-3c51df8e5550`, `enabled=True`, `emailVerified=True`).
- **Egress transport finding (`rancher-mgmt` → `auth.tache.ai`):**
  1. Traefik on `node1` serves `192.168.1.30:443` via `hostPort: 443`, which `PREROUTING` DNAT rewrites to the Traefik Pod (`10.233.102.155:8443`) **before** `nftables` `inet hexalith_stage_p2_mgmt` `chain forward` (priority `-5`) evaluates `ip daddr 192.168.1.30 tcp dport 443`. Adding the single pre-DNAT conntrack match rule `iifname "virbr-mgmt" ip saddr 10.250.28.2 ct original ip daddr 192.168.1.30 ct original protocol tcp ct original proto-dst 443 accept` allows ONLY `rancher-mgmt` → `192.168.1.30:443` without opening any other pod, port, or host.
  2. Static local resolution `192.168.1.30 auth.tache.ai` in `rancher-mgmt` `/etc/hosts` and K3s `kube-system/coredns-custom` ConfigMap resolves `auth.tache.ai` privately inside the `rancher` pod with zero Internet DNS dependency.

## 2. Exact Authorized Stage P5 Scope

1. **Host `nftables` pre-DNAT fix (`node1`):** Run [patch_node1_nft_keycloak_egress.sh](patch_node1_nft_keycloak_egress.sh) to add the single pre-DNAT conntrack rule for `192.168.1.30:443` to `/etc/nftables.d/hexalith-stage-p2-mgmt.nft` and reload `inet hexalith_stage_p2_mgmt`. Verify `node1` remains `Ready=True` with 28 Bound PVCs untouched.
2. **Rancher bootstrap (`rancher-mgmt`):** Run `./eng/cluster-management/run_stage_p5_auth.sh --phase bootstrap` to configure `192.168.1.30 auth.tache.ai` in `rancher-mgmt` + K3s `coredns-custom`, verify `rancher` pod reaches `https://auth.tache.ai/realms/tache/.well-known/openid-configuration` (HTTP 200), set `server-url=https://rancher.mgmt.hexalith.com` and `telemetry-opt=out`, and rotate the initial local bootstrap password outside Git (`~/.config/hexalith/rancher-admin-temp.secret`, mode `0600`).
3. **Keycloak OIDC client + mandatory MFA (Administrator in private Keycloak Admin Console):**
   - Port-forward locally: `kubectl -n keycloak port-forward svc/keycloak 38080:8080` and open `http://localhost:38080/admin/master/console/`.
   - In realm **`tache`** → **Authentication**:
     - Duplicate the `browser` flow as **`browser-require-mfa`**.
     - Inside `browser-require-mfa`, set the OTP / WebAuthn MFA step (`Conditional OTP` subflow or `OTP Form`) to **`Required`** (so every login via this flow requires MFA; ensure `jpiquot@itaneo.com` has TOTP or WebAuthn enrolled).
   - In realm **`tache`** → **Clients → Create client**:
     - **Client ID:** `rancher-mgmt`
     - **Client authentication:** `ON` (confidential)
     - **Authentication flows:** Standard flow `ON`; Direct access grants `OFF`, Implicit `OFF`, Service accounts `OFF`
     - **Valid redirect URIs:** `https://rancher.mgmt.hexalith.com/verify-auth`
     - **Valid post logout redirect URIs:** `https://rancher.mgmt.hexalith.com/*`
     - **Web origins:** `https://rancher.mgmt.hexalith.com`
     - **Advanced → Authentication flow overrides → Browser Flow:** `browser-require-mfa`
   - Save the client secret outside Git (`0600`):
     `umask 077 && printf '%s\n' '<CLIENT_SECRET>' > ~/.config/hexalith/rancher-keycloak-oidc.secret`
4. **Configure Rancher `keycloakoidc` (sole Administrator, no deputy):**
   - Run `./eng/cluster-management/run_stage_p5_auth.sh --phase configure-oidc`.
   - Configures `keycloakoidc` with `accessMode: restricted`, `allowedPrincipalIds: ["keycloakoidc_user://5eec1154-ae14-4041-8c08-3c51df8e5550"]`, `groupSearchEnabled: false`, `issuer: https://auth.tache.ai/realms/tache`, `rancherUrl: https://rancher.mgmt.hexalith.com/verify-auth`, `scope: openid profile email`, and links `keycloakoidc_user://5eec1154-ae14-4041-8c08-3c51df8e5550` onto `user-4x8g2` (preserving the sole Administrator user without deleting it).
   - Administrator completes one interactive browser login at `https://rancher.mgmt.hexalith.com` via **Log in with Keycloak (OIDC)** and passes Keycloak MFA.
5. **Qualify `hide-local-auth-provider`, local API key revocation, sole-Administrator boundary & Keycloak-unavailable drill:**
   - Run `./eng/cluster-management/run_stage_p5_auth.sh --phase qualify`:
     - Verifies active `keycloakoidc` session for `user-4x8g2`.
     - Exercises local API token creation/revocation: revokes all user local Rancher tokens/API keys and proves every revoked key returns `401 Unauthorized`.
     - Enables `hide-local-auth-provider=true` and empirically verifies `POST /v3-public/localProviders/local?action=login` is denied (also disables `authconfigs/local` if `hide-local-auth-provider` alone leaves the legacy local login endpoint reachable).
     - Verifies sole Administrator invariant (1 human user, 1 human `admin` GlobalRoleBinding, `accessMode=restricted`, 1 allowed principal, zero deputy) and unauthenticated denial (`401`).
     - Executes the **Keycloak-unavailable drill** by temporarily inserting a UFW `deny out to 192.168.1.30 port 443` rule **inside `rancher-mgmt` only** (zero impact on production Keycloak or real users of `auth.tache.ai`): verifies `rancher` pod cannot reach Keycloak, `/v3-public/authProviders` hides `local`, fresh local UI/API/CLI login fails, revoked tokens remain `401`, and independent direct native Kubernetes access works on both `node1` (`kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`, `node1` `Ready=True`, 28 Bound PVCs) and `rancher-mgmt` K3s API; then removes the temporary UFW deny rule and verifies `rancher` pod reaches Keycloak again.
     - Writes sanitized outcome to `_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p5-auth-20261206/result.json`.

## 3. Signing & Execution Commands

```bash
# 1. Administrator signs Stage P5 decision (4-hour UTC window)
./eng/cluster-management/sign_stage_p5_decision.sh

# 2. Apply surgical pre-DNAT nftables rule on node1 for Traefik hostPort 443
./eng/cluster-management/patch_node1_nft_keycloak_egress.sh

# 3. Bootstrap Rancher + configure static auth.tache.ai resolution
./eng/cluster-management/run_stage_p5_auth.sh --phase bootstrap

# 4. After creating Keycloak client `rancher-mgmt` + `browser-require-mfa` and saving secret to ~/.config/hexalith/rancher-keycloak-oidc.secret:
./eng/cluster-management/run_stage_p5_auth.sh --phase configure-oidc

# 5. After completing browser Keycloak MFA login at https://rancher.mgmt.hexalith.com:
./eng/cluster-management/run_stage_p5_auth.sh --phase qualify
```
