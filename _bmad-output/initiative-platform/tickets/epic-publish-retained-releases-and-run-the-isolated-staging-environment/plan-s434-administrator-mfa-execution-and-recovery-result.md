---
title: "Story 4.34 disposable administrator MFA rehearsal and recovery watcher"
ticket: ""
source: "_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/plan-s434-administrator-mfa-execution-and-recovery.md"
status: blocked
blocked_reason: "Keycloak 26.7.4 did not record the authenticated GET as a native admin event required by Record D."
interactive: true
review: medium
baseline_revision: "116acaa0237c88c8fa8fa9abbe700645099c85c0"
---

The rehearsal remains on **HOLD**. This result covers the offline P2 exercise
and the P6 watcher only. The execution plan is a local input, outside the
ticket tracker. The [runbook](../../../../eng/admin-exposure/keycloak-mfa.md)
gives the commands and scope. All implementation paths below start at
`eng/admin-exposure/`.

## Verification & AC Proof

The offline suite ran with `TMPDIR="$HOME" run-with-temp python3 -B -m unittest discover -s eng/admin-exposure`.
All 239 tests passed. The system temporary parent contains a Git marker.
The private path guard refused three watcher tests there. The documented
private scratch parent passed with the guard intact.

The completed run of `keycloak_mfa_lab.py` exited 1 after cleanup. The
private receipt listed only Record D as an evidence gap. Recomputed
receipt and flow SHA-256 values matched. Verified 0700 directory and
0600 receipt permissions. The watcher emitted three CLIENT_LOGIN,
three CLIENT_LOGIN_ERROR, three ADMIN_EVENT and one simulated unseal
notice. Maximum local delivery latency was 12.354 seconds.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| P2 | keycloak_mfa_lab.py:35 | Two-node rehearsal | Pinned Keycloak 26.7.4 pair, PostgreSQL 15.15, shared TCP edge, private Traefik, local images only. Verified cleanup. |
| Record A | mfa_scenario.py:346 | API readback and event comparison | Both flow bindings and client update matched. Exact execution JSON and SHA-256 retained privately. |
| Record B | mfa_scenario.py:354 | Credential inventory and UPDATE_CREDENTIAL | Two unique registrations. Separate cleanup trial revoked sessions and removed OTP. |
| Record C | mfa_scenario.py:160 | LOGIN and CODE_TO_TOKEN | Matched session, code, subject, redirect, credential and UV. Both tokens carried pwd and webauthn via the built-in mapper. |
| Record D | mfa_scenario.py:172 | Browser GET and independent no-change PUT | GET returned 200 without a native READ. PUT returned 204 with REALM UPDATE. Internal client ID matched. No admin session ID. **Blocked.** |
| Record E | keycloak_mfa_lab.py:154 | SHA-256 receipt | Private lab evidence only. No human AAL certification. |
| V1 | keycloak-lab/mfa.cjs:116 | Primary and post-OTP sign-in | Exact synthetic RP, UP and UV bits, rendered console, both node reads 200. |
| V2 | mfa_scenario.py:361 | Second virtual USB key | Distinct credential succeeded with UV. Physical keys NOT VERIFIED. |
| V3 | mfa_scenario.py:189 | Browser cancellation | LOGIN_ERROR, no new session, no OTP choice. |
| V4 | mfa_scenario.py:221 | Valid password and TOTP | 200 before closure. Both nodes returned 400 unauthorized_client and anonymous 401 after closure. |
| V5 | mfa_scenario.py:376 | Zero-role master and synthetic other realm | Console denied, master 403 on each node, cross-realm 403, deleted user 404. |
| V6 | keycloak_mfa_lab.py:120 | Synthetic public checks and other-realm digest | Fixture ping, closures and unchanged realm checked. Live applications NOT VERIFIED. |
| V7 | mfa_scenario.py:241 | Recovery client in loopback namespaces | Backend CA and SAN verified on 8443. HTTP disabled and 8080 refused. Wrong and retired secrets 401. Replacement 200 on both nodes. |
| Tier 1 | mfa_scenario.py:249 | Broken RP with enrolled key, then recovery-only rebind | Original flows and client flag restored. Password and TOTP login recovered in 9.411 seconds. |
| P6 | recovery_watcher.py:17 | Native event exports and synthetic unseal | Private local notices within one minute. External delivery, custody seal and live settings NOT VERIFIED. |

## Review

Medium independent two-pass review covered all seven implementation, test
and runbook files and their direct dependencies. Addressed the missing
enrollment evidence, session and OTP cleanup trial, rendered UI checks,
per-node human reads, and bounds on read-event attribution. Record D stays
open. No rejected findings.

The lab uses virtual keys and a synthetic RP because real credentials and
live access are excluded. It performs an idempotent PUT only to observe
the event schema in the fixture. The Administrator must resolve the GET
evidence gap before treating this as a passed P2 gate. No live authority,
signing, custody changes, publisher actions or external notifications.
