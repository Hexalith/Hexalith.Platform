---
id: 2
type: story
title: "Restrict Keycloak HTTPS administration to the main LAN"
okrs: []
invariants: []
context:
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - _bmad-output/backlog/story-serve-private-lan-dns-on-node1.md
  - _bmad-output/backlog/story-serve-private-lan-dns-on-node1-result.md
  - eng/admin-exposure/README.md
  - eng/lan-dns/README.md
after: []
refined: false
hitl: true
risk: high
---

# Restrict Keycloak HTTPS administration to the main LAN

## Description

Every workstation on the main wired or Wi-Fi LAN can open the existing Keycloak sign-in page at a dedicated private HTTPS origin, with administrative rights reserved for the authorized human Administrator. Guest Wi-Fi, VPN and Internet clients cannot reach the administration or master realm endpoints.

The Administrator owns the network route and returns protected evidence for [Story 4.34, private access checks 1–3](../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator). Story 4.34 alone owns the exact realm lookup.

**27 December 2026 · Route activation complete. Acceptance on HOLD.** The Administrator accepted the [private HTTPS route finding](../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#sole-contributor-review) for Story 4.34 check 1. The activation hold in the [offline rehearsal receipt](story-restrict-keycloak-https-administration-to-the-main-lan-result.md) is historical. The [signed finding](../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#signed-administrator-reply) fails the Administrator MFA criterion. No route redeployment is needed. Any live inspection, sign-in or change requires separate authorization.

## Requirements

- **REQ-01 — Authority.** IF a proposed live action lacks separate, current Administrator approval for its operator, target, scope, UTC window and private evidence destination, THEN the operator shall stop before that action.
- **REQ-02 — Shared change.** IF any shared change prerequisite below is missing or stale, THEN the change owner shall withhold the change.
- **REQ-03 — Target.** WHEN reviewing the proposed route before activation, the Network owner shall match the approved HTTPS scheme, host and port to the existing shared Keycloak installation.
- **REQ-04 — Source separation.** IF the route cannot distinguish the main LAN from excluded sources, including forwarded traffic, THEN the change owner shall withhold activation.
- **REQ-05 — Name resolution.** WHEN a main LAN workstation resolves the approved private name through its normal resolver, the resolver shall return only approved private destinations without a workstation override.
- **REQ-06 — Reachability.** WHEN any main LAN workstation opens the private origin, Keycloak shall present its existing sign-in page over trusted HTTPS without a per-device allowlist.
- **REQ-07 — Exclusion.** WHEN a request originates outside the main LAN, the network boundary shall deny access to the console, Admin REST API and master realm even if the caller knows the destination.
- **REQ-08 — TLS.** WHEN a pilot connects, its normal trust store shall validate the private hostname against a certificate SAN, the validity period and the chain to the approved trust anchor without a bypass.
- **REQ-09 — Sign-in path.** WHILE the Administrator signs in, Keycloak shall keep the console, master realm and their authentication redirects on the approved private HTTPS origin.
- **REQ-10 — Administrator.** WHEN the authorized human completes phishing-resistant MFA under the approved policy, Keycloak shall open an administrative session on the intended installation.
- **REQ-11 — Denial.** IF a caller lacks the Administrator's authority or the required MFA, THEN Keycloak shall deny administrative operations through both the console and API.
- **REQ-12 — Continuity.** WHEN the private route is active, each approved public application shall complete its existing sign-in flow with its original issuer.
- **REQ-13 — Recovery.** WHEN the ordinary sign-in path is unavailable to the isolated recovery client, the Administrator shall retain independent recovery access.
- **REQ-14 — Failure.** IF isolation, trust, application sign-in or recovery fails verification, THEN the change owner shall invoke the approved containment procedure.
- **REQ-15 — Evidence.** WHEN verification ends, the Administrator shall return one authenticated, redacted receipt identifying the evidence or gap for each private access check in Story 4.34.

## Invariants & Boundaries

- Treat the shared Keycloak route as a separate shared infrastructure change. Require a named owner, reviewed procedure and artifacts, isolated rehearsal, complete current recovery point, verified restore, both environment locks, fencing, audit, authorized window and an approved containment and rollback procedure. DNS changes follow the DNS owner's separate procedure.
- Preserve the 46 approved LAN mappings, unrelated DNS answers, DHCP, public application routes, native administration and independent recovery. No public admin DNS publication. No wildcard, blanket zone override or silent extension of the pinned DNS inventory.
- Keep the existing public administration and master realm closures effective throughout. Network admission grants no identity rights. No changes to application issuers, grants, providers or realm membership. No automated master authority.
- No staging realm lookup, creation, import, enrollment, activation or Zot test. No renewal of the expired inspection permission. A separate decision is required for any change to the shared server or master realm settings.
- Keep private origins, addresses, identifiers, raw evidence, credentials and session data outside Git. Store only redacted references in the backlog.

## Verification

These are acceptance checks for a separately authorized attempt. Use saved records or isolated fixtures for preparation. Missing authorization or inconclusive evidence leaves the result on hold.

| Case | Input or condition | Expected observation and check |
| --- | --- | --- |
| REQ-01, REQ-02 | Rehearse expired authority, a missing lock and an expired recovery point independently. | No unauthorized request or write. The decision log identifies each stop before execution. |
| REQ-03, REQ-04 | Compare the private origin, route, target and source boundaries with the Network owner's dated records. Include an ambiguous forwarded source. | Codex must link the route and proposed issuer to the same installation from saved evidence or record HOLD. The Administrator decides on the findings and residual risk. Ambiguous source identity prevents activation. |
| REQ-05, REQ-06 | Compare effective source and resolver policies with the Network owner's complete inventory of main wired and Wi-Fi networks. | Every main LAN segment is covered without per-device rules. Compare the original 46 names and unrelated answers with the DNS baseline. |
| REQ-05, REQ-06 | One wired and one main Wi-Fi pilot use their ordinary resolver and browser without a local mapping for the admin name. Compare effective IPv4 and IPv6 paths. | Both reach the same private login page. No public fallback, alternate IPv6 destination or HTTPS service hint bypasses the route. |
| REQ-07 | Review independently authorized results for guest Wi-Fi, VPN and external Internet sources across applicable address families, including a known destination. | No console, Admin REST or master traffic reaches Keycloak from excluded sources. Correlate denials with effective routing and firewall records. A root 404 or missing DNS answer alone cannot pass. |
| REQ-08, REQ-09 | Compare browser certificate validation and the sign-in redirect chain on both pilots. Rehearse an untrusted chain in isolation. | SAN, time and trust anchor match. No warning, HTTP loopback or public master redirect. The untrusted chain fails. |
| REQ-10, REQ-11 | Compare the named human's successful factor audit with a session lacking the required factor and a caller without admin rights. | Policy and success event match the same Keycloak session and observation time. Negative cases have no administrative access. Enrollment or OTP alone cannot pass. |
| REQ-12, REQ-13 | Compare authorized application sign-in and isolated recovery evidence before and after the change. | Existing application flows and issuers match baseline. Independent recovery succeeds without disrupting other clients. Discovery metadata alone cannot pass. |
| REQ-14, REQ-15 | Rehearse a failed isolation or continuity check, then compare the receipt with the protected evidence. | Stop further rollout. Verify approved containment and recovery. The receipt records HOLD, the gap and its owner. A successful receipt links the route, TLS and MFA records for the same target and time window. |

Verify: Once separately authorized, compare the two pilots' sign-in destinations with the network record and the Administrator's MFA audit. Reconcile the independent exclusion and recovery results. Return the decision, reader, reviewer, target, observation UTC, validity, drift, read ledger and change record to Story 4.34. Distinguish the shared change from the subsequent records-only review.

## References

- Administrator MFA remediation — [Story 4.41, offline preparation](../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak.md). Reuse its recovery and audit findings for REQ-10–15. This story retains LAN acceptance, both denial cases, completed application sign-ins and independent recovery on the shared installation. The route change remains complete.
- Evidence recipient — [Story 4.34, Request for the Administrator](../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator).
- Change boundary — [Staging sequence, Administrator decisions](../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#administrator-decisions).
- Architecture — [AD-6, Environment-specific identity realms](../initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#ad-6--environment-specific-identity-realms-adopted-amended) and [Release tiers](../initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#release-tiers).
- Operations — [Keycloak administration closure](../../eng/admin-exposure/README.md#keycloak-administration-closure) and [documented loopback baseline](../../eng/admin-exposure/README.md#live-state-after-the-2026-10-0607-execution-and-kubesphere-retirement).
- DNS owner — [LAN DNS scope](story-serve-private-lan-dns-on-node1.md#invariants--boundaries), [pilot results](story-serve-private-lan-dns-on-node1-result.md#verification--ac-proof) and [post-cutover guidance](../../eng/lan-dns/README.md#exploitation-après-la-bascule-du-25-décembre-2026).

## Notes

- Decision: On 2026-12-25 the Administrator confirmed only DNS had been deployed and selected the main Ethernet and Wi-Fi LAN only. Exclude VPN, guest Wi-Fi and the Internet. The approved name is in the protected access brief v9, SHA-256 prefix `812df74b0f578ba6`.
- Decision: On 2026-12-25 the Administrator requested this backlog story without starting work. Keep the existing realm absence attestation including disabled realms. Story 4.34 remains on hold at check 1. Story 4.35 creation remains on hold.
- The DNS pilots received the new DHCPv4 setting. Normal resolution and removal of local overrides remain open in the DNS story. This story tests its own private name without changing the existing workstation files or lifting the IPv6 deferral.
- Decision: On 2026-12-25 the Administrator confirmed the private HTTPS destination and access restrictions for the main wired and Wi-Fi LAN. The request to the Network owner covered the listener address and port, source controls and route to the shared installation. The DNS server address does not determine the HTTPS destination.
- Decision: On 2026-12-25 the Administrator confirmed the certificate trust anchor and renewal responsibility for the private hostname. The request to the certificate owner covered private references for the hostname, trust anchor fingerprint and renewal owner.
- Decision: 2026-12-26. Reuse the completed rehearsal, release comparison, activation, DNS, TLS and final closeout records. The Administrator also owns the network route. Use the [single Story 4.34 request](../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator) for the history since closeout and independent reconciliation of the master issuer change. Return that finding once for both stories. Keep the DNS story separate.
- Decision: 2026-12-27. Under the [sole-contributor review procedure](../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#sole-contributor-review), the Administrator accepted the 26 December closeout at 20:33:32 UTC and the residual uncertainty about the earlier master issuer change for the route check only. Reuse the [TLS comparison](../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#access-checks-after-closeout) for the saved observations. The proposed staging issuer mapping and wider LAN acceptance remain open.
- Decision: 2026-12-27. Use the [verified Administrator reply](../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#signed-administrator-reply) for REQ-10. The current flow fails the required factor criterion. Withdraw the browser event request. REQ-11 still needs evidence of both denials. Require tested independent recovery and separate change authorization before enforcement, followed by fresh authorized verification.
- **Acceptance review from saved records only.** Use the route match and TLS evidence as inputs to checks 1 and 2. Compare existing records for ordinary wired and Wi-Fi access, excluded sources, browser trust and redirects, human MFA and denials, application sign-in and independent recovery against the [verification cases](#verification). The anonymous 401, public 404 and consistent public issuer alone cannot establish those outcomes. Cite each result or remaining gap and owner in the authenticated handoff for checks 1–3.
- Risk: High. A routing mistake could expose shared identity administration or lock out the sole Administrator.

### Change closeout and acceptance

**27 December · REQ-01, REQ-02, REQ-14 and REQ-15.** The protected receipt marks the 26 December operation complete. Preserve that result. The authenticated reply records HOLD. The remaining LAN acceptance checks stay open.

- At 19:37:54 UTC the staging and production holders, revisions, epochs and fence references matched the release observation. The acquisition summary (`92bc9b546c9534f6`) binds the original holder file. The release comparison binds the same data in [canonical JSON](../../eng/admin-exposure/prepare.py#L63).
- The deployment window ended at 20:05:15 UTC. The separate 20:33:32 closeout (`d07c21e6742befdd`) found both attempts already closed with no holders. For each environment the receipt agrees on the epoch, revision, working pointer, terminal attempt and release. This comparison does not date the release of either lock or verify enforcement at every change.
- The [rehearsal](story-restrict-keycloak-https-administration-to-the-main-lan-result.md#verification--ac-proof) covered containment on a simulated failure. Record actual containment separately if applicable. Retain the [Administrator reply](../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator). This review used saved records only.

### Wired and Wi-Fi pilots

**27 December · REQ-05, REQ-06, REQ-08 and REQ-09 remain open.** The two supplementary client records match the installation in the release observation. Both predate private activation and sit outside the final receipt. All times below are UTC on 26 December.

| Saved observation | Scope and limitation |
| --- | --- |
| Ethernet · 07:46:58 · `e1791df3a2d92c1d` | TLS and source address and port matched for the public name. The record leaves the private name and native IPv6 unverified. |
| Main Wi-Fi · 08:16:16–08:16:33 · `b62eeea205e6da8a`, `46f096b2913c79e9` | The operator confirmed the public issuer. The time and mobile address matched. The browser connection and private origin were unverified. |
| Private DNS · 19:49:28 · `eebd51d337de89d1`, saved program `327b571c051ea87c` | An explicit DNS server returned the approved IPv4 address. The empty AAAA list cannot distinguish no answer from a suppressed lookup error. The optional HTTPS record check was skipped (`null`, distinct from a checked zero). TLS used the selected address directly. |
| First redirect · 19:40:07 and 20:33:32 · `ef8bf68708c27798`, `d07c21e6742befdd` | Both recorded 302. The activation and receipt (`673d7c8cbe2122ed`) agree on the private HTTPS admin destination. The saved closeout program (`e349a5ffffe2f86a`) checked that exact location. Later browser redirects remain unverified. |

Reuse these observations. The Network owner still needs saved results from each pilot covering normal resolution without a local mapping, applicable address families, HTTPS service records, browser trust and the full private sign-in redirect chain. Leave the [separate DNS pilot decisions](story-serve-private-lan-dns-on-node1-result.md#verification--ac-proof) intact. No new test is authorized.

### Network evidence

**27 December · REQ-07 remains open.** Codex traced all five references in the 26 December 18:11:18 UTC network record (`07b6fe533b6267ce`). It records denial before the backend for each path. The cited observations predate activation at 19:40:07 UTC.

| Path | What the cited record establishes |
| --- | --- |
| Mobile Internet and guest Wi-Fi | At 08:54:56 and 09:03:36 UTC respectively, the closeouts (`b1550675cd250f4e`, `012a6df22298e43e`) report connection correlation. Both explicitly mark private routing, unique source attribution and administrative denial as unverified. |
| VPN, hairpin and IPv6 | The records cover VPN configuration, hairpin exclusion before the allowlist and IPv6 enablement. They do not establish the full set of denials on the active route. |

The Administrator as Network owner should reconcile the summary with any existing post-activation denial records for the console, API and master realm by applicable source and address family. The records do not show that an excluded source gained access. Retain the accepted route and [shared comparison](../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#comparison-of-the-saved-records).

**Change comparison.** The isolated restore (`6c5e865e676deaee`) has equal aggregate counts before and after startup. The production digest in the storage summary (`df9e3cf883cbb5f2`) covers the bucket policy. The Administrator still needs matching before and after records of the realm set and production authorization policy digests for Codex to check for unrelated changes.

### Application continuity and recovery

**27 December · Saved records only.** The Administrator can reuse the following observations under the [private access procedure](../../eng/admin-exposure/keycloak-https.md#evidence-for-story-434). Both acceptance checks remain open.

| Requirement | Evidence from 26 December UTC | Missing evidence |
| --- | --- | --- |
| REQ-12 | Public discovery returned 200 at 19:39:57 and 19:40:07. The public issuer matched at both observations and at 20:33:32. | Application owners need completed sign-in results before and after the change for each approved application. |
| REQ-13 | The isolated restore recorded Keycloak readiness, master discovery and cleanup. | The Administrator needs an existing independent recovery sign-in record with ordinary access unavailable to that isolated client. |

**Restore scope.** The release observation references the restore manifest and summary. The replayed transaction age at measurement rounds up to 116 seconds. In the saved program, the count of 213 and final segment name come from the selected input list. The reported position comes from `pg_current_wal_lsn()` after promotion. The DBA needs separate evidence that replay reached the [required log boundary](../../docs/contracts/recovery-point-v1.md#single-operator-restore-evidence). Keep the expired point historical. The [review references](../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#recovery-and-provider-evidence) confer no new authority.
