---
title: "Record D · Offline Administrator MFA rehearsal"
ticket: ""
source: "docs/decisions/decision-record-s434-administrator-mfa-record-d.md"
status: built
interactive: false
review: medium
baseline_revision: d5c403a4bbc69bc30537e8c628a7c20f6818262b
p2_offline_result: accepted
accepted_by: Administrator
accepted_on: "2026-12-27"
receipt_sha256_prefix: "43b7095906adcca3"
operational_status: HOLD
live_authority_granted: false
---

# Record D · Offline Administrator MFA rehearsal

**27 December 2026 · Shared access and Story 4.34 remain on HOLD.** This result covers the [approved Record D revision](../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md) within [Story 4.41](tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak.md) only. The Administrator approved the evidence method and subsequently accepted the reviewed result.

## Administrator acceptance

**27 December 2026 · P2 offline rehearsal accepted.** The Administrator accepted the independently reviewed synthetic run identified by receipt SHA-256 prefix `43b7095906adcca3`. This closes the Record D blocker for that run. It covers three fresh sign-ins and six successful replica reads, including the primary sign-in after cleanup.

Recovery took 13.980 seconds with TOTP intact. Recovery after OTP removal and the remaining containment scenarios still need separate proof under Story 4.41. This acceptance records no separate Identity owner sign-off, human witness exception or live authority.

The [original failed rehearsal](tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/plan-s434-administrator-mfa-execution-and-recovery-result.md) remains intact. A disposable baseline run reproduced exit 1 with Record D as the sole reported gap. Client policy verification failed after the original empty override update. The revised rehearsal clears that specific override and checks its removal.

## Verification & AC Proof

Use the [offline procedure](../../eng/admin-exposure/keycloak-mfa.md#run-offline) with the fixed cached packages and fresh owner-only output. All code paths below are relative to [eng/admin-exposure](../../eng/admin-exposure/). The launcher creates only synthetic identities. It keeps generated secrets in the fixture.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R3 · Isolation | keycloak_mfa_lab.py:76 | Pinned offline launcher | Two Keycloak 26.7.4 nodes, PostgreSQL 15.15, internal networks, no published ports, cleanup verified |
| R15 · A | mfa_scenario.py:288 | Both-node policy snapshots | Cleared the temporary canary override and checked fresh realm and client mutations after the rollback trial. Verified convergence before login and around cleanup. |
| R15 · B | mfa_scenario.py:559 | Registration and inventory comparison | Two different virtual USB credentials, session revocation and zero OTP after cleanup |
| R15 · C | mfa_scenario.py:205 | Native event joins | Three different fresh sessions with matching code, user, realm, console, credential and UV. Signed token pairs carried both AMR labels. |
| R15 · D | keycloak-lab/mfa.cjs:37, mfa_scenario.py:170 | Network and event comparison | Six targeted GETs, two per session. Both replicas returned the expected master representation. No native READ and no witness PUT. |
| R34 · E | keycloak_mfa_lab.py:171 | Private receipt verification | Recomputed receipt, capture, policy, binding, enrollment, event and read digests and checked directory 0700 and file 0600. Assurance unclassified. |
| V1 | mfa_scenario.py:607 | Primary and post-cleanup | Fresh WebAuthn sign-in with UV, rendered console and two reads in each phase |
| V2 | mfa_scenario.py:607 | Backup | Different enrolled credential with UV and both reads |
| V3 | mfa_scenario.py:248 | Cancel | LOGIN_ERROR, no new authenticated session, no OTP alternative |
| V4 | mfa_scenario.py:320 | Grant and anonymous requests | Both replicas denied Direct Grant with 400 and anonymous access with 401 |
| V5 | mfa_scenario.py:613 | Zero-role and cross-realm callers | Console denial, zero-role 403 on both nodes, temporary principal absent (404), cross-realm denial |
| V6 | keycloak_mfa_lab.py:160 | Synthetic continuity | Public fixture checks, private route closures and other-realm comparison only |
| V7 | mfa_scenario.py:340 | Synthetic recovery | Verified backend TLS, HTTP refusal, recovery-only rebind with TOTP intact in 13.980 seconds, retired secret 401 and replacement 200 per replica |
| Regression | test_keycloak_mfa.py, keycloak-lab/mfa.test.cjs | Runbook test commands | 249 Python and 2 Node tests passed |

The launcher exited 0 after cleanup. The private receipt SHA-256 starts with `43b7095906adcca3`. The retained projections cover 53 user events and 38 admin events. All six request comparisons used the original bearer in memory. The lightweight access token omitted subject and audience. The pilot checked the signed ID token’s subject, audience and `at_hash`, both tokens’ issuer, client and session, and native exchange `token_id` against access-token `jti`.

**Evidence limits.** Keycloak masks the AMR execution settings in both admin events and readback. The fixture binds submitted values and configuration IDs, checks both signed AMR claims and independently enforces the 120-second limit. It does not measure server-side expiry. The browser observation depends on trusted capture and routing. A server-side READ was never inferred.

## Review

Independent medium two-pass code review covered the change, fixture, direct callers, tests and decision. The revision now retains redacted native event projections and coverage, checks the exact baseline session, compares capture digests before and after the run, checks retention before each switch and tests cache and cleanup failures. Mutation and enrollment hashes use retained projections. No rejected findings.

The independent technical reviewer also verified the final private receipt against the launcher's SHA-256, canonical formatting, file permissions, capture and policy digests, both route mappings, two mutation pairs, two enrollments, three sign-in and exchange joins, six successful reads and cleanup order. The reviewer confirmed that the native export contained no READ. The reviewer relied on the captured results for bearer equality and teardown.

Technical review and Administrator acceptance leave the human witness decision open.

## Decision packet

| Gate | Evidence and owner |
| --- | --- |
| P1 | Administrator and Identity owner still need physical key confirmation, exact policy and witness decisions. D1 Option A remains unconfirmed. |
| P2 | **Accepted for the pinned offline rehearsal.** The Administrator accepted the reviewed [Record D evidence](#administrator-acceptance). Story 4.41 still owns post-cleanup recovery and containment. |
| P3 | Administrator and DBA need a separately authorized current baseline. |
| P4 | Recovery owner needs a fresh recovery point and verified isolated restore. |
| P5 | Change owner needs both active locks and distinct fences. |
| P6 | Custodian must prove actual transport, custody and acknowledged alerts. Maximum simulated local notice latency was 17.972 seconds. |
| P7 | Administrator and application owners must approve the archive, negative caller and completed sign-in baseline. |
| P8 | Credit the [archived signed response](tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#signed-administrator-reply) for its observation only. |
| P9 | Administrator GO withheld. No window, live access, registry work, signing or external notification. |

REQ-10 remains failed for the signed observation and REQ-11 remains open for shared denial evidence. Keep the publisher disabled. Any shared verification, including recovery-read audit coverage, requires separate authority.
