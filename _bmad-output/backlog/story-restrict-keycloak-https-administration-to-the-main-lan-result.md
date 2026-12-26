---
title: "Restrict Keycloak HTTPS administration to the main LAN"
ticket: 2
status: blocked
interactive: true
review: "medium"
scope: "Offline preparation and verification only"
operational_status: "HOLD"
baseline_revision: "e942adf4814da7413e7f3168e1dd30b7247d5f66"
blocked_at: "2026-12-26"
blocked_reason: "Final closeout confirmed private HTTPS on 26 Dec at 20:33:32 UTC. The activation hold below is historical. Use the Story 4.34 request for route history and independent issuer review. LAN, access, application and recovery checks remain open. No redeployment."
---

# Private HTTPS preparation · 25 December 2026

**Offline build complete. Shared access on HOLD.** The Administrator requested
[Backlog 2](story-restrict-keycloak-https-administration-to-the-main-lan.md)
preparation on main without live changes. Zero shared reads, sign-ins, changes
or grants. No new operational evidence or authenticated receipt. Story 4.34
stays at check 1. Preserve the existing absence attestation and 4.35 hold.

**Ruling** — Use a dedicated IPv4 Traefik listener with preserved TCP peers and
verified TLS to Keycloak for the example. This isolates the proposal from public
routing and keeps both hops encrypted. If the owners cannot establish that
topology, withhold activation and revise the proposal. The Network owner must
supply the listener, source controls and route match. The certificate owner
must confirm the trust anchor and renewal. The DNS owner must review the exact
name separately. Server and master settings require their own decisions.

## Verification & AC Proof

Paths below are relative to [eng/admin-exposure](../../eng/admin-exposure/).
The [offline commands](../../eng/admin-exposure/keycloak-https.md#run-the-offline-example)
use only fixtures. The Docker lab ran under `umask 077` with two internal
networks, zero published ports and no Administrator account. It verified
cleanup. All observations below concern the lab or document review.
**Shared runtime and exact-source CI acceptance are NOT VERIFIED.**

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| REQ-01 | keycloak-https.md:109 | Tabletop with window ending at action time | HOLD before a request. No renewal. |
| REQ-02 | keycloak-https.md:112 | Tabletop with missing lock, then expired recovery point with both locks | HOLD before any change in each case. No locks acquired. |
| REQ-03 | keycloak_https.py:76 | PrivateRouteTests, mismatched origin, backend and installation | Refused each difference. Real binding NOT VERIFIED. |
| REQ-04 | keycloak_https.py:52 | PrivateRouteTests and lab forwarder | Refused ambiguous forwarding and overlapping sources. Excluded an in-range gateway. |
| REQ-05 | keycloak-lab/check.py:28 | Lab resolver and packet test | Both pilots resolved only the fixture address. Actual DNS, IPv6 and service hints NOT VERIFIED. |
| REQ-06 | keycloak-lab/pilot.cjs:33 | Two Chromium pilots | Wired and Wi-Fi examples reached the visible login form. |
| REQ-07 | keycloak_https_lab.py:116 | Guest, VPN, external and forwarding clients | HTTP 403 for console, API, master, resources and root. No increase in backend request count. |
| REQ-08 | keycloak_https_lab.py:23 | Disposable CA and check.py:46 | Browsers trusted the hostname. A client without the CA refused the chain. |
| REQ-09 | keycloak-lab/pilot.cjs:25 | Playwright redirect, callback and form checks | All requests stayed on the private origin through the login form. Zero page errors. Post-login NOT VERIFIED. |
| REQ-10 | keycloak-https.md:147 | No credentials submitted | Human MFA and administrative session NOT VERIFIED. Administrator owns the audit. |
| REQ-11 | keycloak-lab/check.py:48 | Anonymous API request and browser | API 401 and login form. Missing-factor and non-admin sessions NOT VERIFIED. |
| REQ-12 | keycloak_https.py:129 | Candidate and isolated server inputs | Original public origin retained. Public application flows NOT VERIFIED. |
| REQ-13 | keycloak-https.md:151 | Reviewed independent recovery requirement | Recovery and native access NOT VERIFIED. |
| REQ-14 | keycloak-https.md:124 | Tabletop with failed isolation | Stop, contain, verify restoration with the owner. Actual containment NOT VERIFIED. |
| REQ-15 | keycloak-https.md:154 | Reviewed handoff against Story 4.34 | Checks 1–3 remain open. No signed operational receipt. |
| Shared infrastructure | keycloak_https.py:126 | Rendered example with CLI | Packet marked HOLD. No apply operation. |
| Preserve the 46 approved LAN mappings | keycloak-https.md:101 | LAN DNS suite and diff | DNS files unchanged. No DHCP, public DNS or workstation action. |
| Public closures and identity boundaries | keycloak_https_lab.py:105 | Lab and diff | Private fixture only. No public controller, application client or grant changes. |
| No staging realm lookup | keycloak_https_lab.py:49 | Fixture inspection | No staging or Zot operation, realm import or automated master authority. |
| Keep private origins outside Git | test_keycloak_https.py:32 | CLI, symlink and worktree tests | Mode 0600, create-only. Refused unsafe paths. Only synthetic examples in Git. |

Ran `TMPDIR="$HOME" run-with-temp python3 -B -m unittest discover -s eng/admin-exposure`
(204 passed), then the same command for `eng/lan-dns` (11 passed) and
`eng/staging-realm-rehearsal` (6 passed). The scratch parent avoids a Git
marker in the default temporary directory. The existing
`test_prepare_cli_uses_checkout_as_default_project_root` failed before the
Story 4.2 and epic context paths were updated for the BMad migration. It now
passes. The guide links and `node --check eng/admin-exposure/keycloak-lab/pilot.cjs`
passed.

## Review

Independent medium two-pass review covered the renderer, shared preparation
helper, fixture, clients, tests, guide and direct dependencies. One finding
confirmed and fixed. A restrictive umask prevented container users reading
mounted files. Reproduced the failure, set explicit permissions on the
disposable service mounts and ran clients as the owner of the NSS and npm
files. The full lab and suites passed again. No rejected findings.
