---
title: "Story 4.41 · Offline Administrator MFA recovery"
ticket: 41
status: done
baseline_revision: "9f8d9c5d4c00df29d7bd5d3654471ccae34856ea"
interactive: true
review: high
accepted_by: Administrator
accepted_on: "2026-12-27"
acceptance_scope: "Story 4.41 offline recovery and containment only"
operational_status: HOLD
live_authority_granted: false
---

# Story 4.41 · Administrator decision packet

## Administrator acceptance

**27 December 2026 · Story 4.41 complete.** The Administrator accepted
the offline recovery supplement for receipt `7bbf81b9e5e51caa`, including
the measured post-cleanup restoration and the simulated Tier 0 and Tier 2
outcomes. Story 4.34 and all live operations remain on **HOLD**.
This acceptance grants no GO, execution window or shared change.

The [Administrator accepted P2](../../../decision-record-s434-administrator-mfa-record-d-result.md#administrator-acceptance)
on 27 December 2026 for receipt `43b7095906adcca3` alone. Preserve the
[approved Record D rule](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md)
and [historical failure](../plan-s434-administrator-mfa-execution-and-recovery-result.md).
The earlier 9.411 s and accepted 13.980 s rollbacks both retained TOTP.

## Recovery supplement

The final disposable run exited 0.
Recovery after session revocation and OTP removal took **12.858 seconds**
from native failure detection to the last confirmation on both nodes.
The limit was strictly under 300 seconds. Including withdrawal, rotation,
verification and simulated reseal, the late exercise took **16.541 seconds**.
The separate early recovery took **20.687 seconds** with OTP intact.
Private canonical receipt SHA-256
`7bbf81b9e5e51caa01aa740465415bf6358477e2b066912249c21e197f57d932`.
This supplements the previously accepted evidence and still grants no
authority for live activity.

The old sessions and OTP were gone. The working human path was the
password plus an enrolled UV key. A deliberately unrelated RP prevented
that sign-in. Only the synthetic recovery service used the loopback
management path to repair it. The fixture setup identity injected the
fault and read the audit export. It made no restoration write. Profile A
had closed. The service needed neither the deleted factor nor a browser,
ordinary workstation, LAN DNS, private proxy, public OIDC or Rancher.

| Phase | Replica 1 | Replica 2 |
| --- | --- | --- |
| Early recovery with OTP | Original browser and grant executions, prepared policy and CLI flag matched | Same comparison passed |
| Late fault | Broken RP observed, all other compared state matched | Same comparison passed |
| Late recovery | Frozen RP and UV policy restored, original and enforced flows intact, no OTP or reopened grants | Same comparison passed |
| Fresh verification | Primary UV, privileged GET 200, password alone denied, grant 400 | Primary UV, privileged GET 200, password alone denied, grant 400 |
| Service withdrawal per phase | All five issued tokens denied 401, retired secret 401, replacement 200 | All five issued tokens denied 401, retired secret 401, replacement 200 |

Each repair was one shared realm update observed on both nodes. Early
recovery also restored the CLI flag. The late update supplied the full
WebAuthn policy. No session or deleted credential was recreated. The
five-minute clock runs from the failed login event through confirmed
access, denials, policy readbacks and continuity. The service-only client
cutoff preceded rotation. A second cutoff withdrew the rotation token
and both replacement probes. The simulated reseal used no real custody
material.

| Local receipts | Simulated unseal | Client success | Failed use | Native admin action | Maximum delay |
| --- | ---: | ---: | ---: | ---: | ---: |
| Before preparation | 1 | 5 | 4 | 3 | 2.414 s |
| Early recovery | 1 | 5 | 4 | 5 | 19.245 s |
| After cleanup | 1 | 5 | 4 | 4 | 11.503 s |

All **42 local notices** arrived within 60 seconds. Each service event
matched a distinct receipt by reference and time. No external delivery.
The retained timeline covers 105 user and 48 administrative events.
Verified canonical bytes and digest, owner-only modes (0700 directory,
0600 file), capture hashes, image pins, both bindings, enrollments,
four native sign-in and exchange joins, eight GETs, withdrawal results,
rotation order, both rebind events and launcher teardown. The pilot
checked bearer equality in memory. Raw tokens are unavailable for replay.

**Separate containment outcome.** Six Tier 0 inputs exercised the write
guard against the two-node baseline. Nine Tier 2 inputs used a simulated
partial write and the same guard. Each stopped further dispatch and
checked public closures in the running fixture. These are control-flow
simulations, with no claim of a live outage, human acknowledgment or
successful restoration for these cases. Preserve the private receipt
and escalate to the Administrator. Suspected exposure identifies only
the private route for separate withdrawal authority. No retry, database
rewind, automatic restore, deletion or reimport.

### Permission and rollback review

The service's fixture master admin role covers realm, client, flow,
required-action and user administration. This broad role is **not a live
permission assessment**. Before any future approval, Identity must prove
the exact permissions for each intermediate state.

| State | Write boundary and rollback limit |
| --- | --- |
| Seed and preflight | Create synthetic principals and enable audit in an empty installation. Compare the seeded baseline before changing policy. The service may advance its own token cutoff and rotate its own secret. Uncertain changes require containment. |
| Partial preparation | Realm policy, copied flow executions, mapper, registrations and canary override are changes. Verify the override clears. Missing UV prevents the switch. No automatic deletion of partially prepared resources. |
| Switch with OTP intact | A client update followed by realm binding requires both client and realm permissions. The missing-event test withholds a copy of the binding evidence. Preserve the actual events. Restore the prepared target and validate both replicas. A lost fence between writes prohibits repair. |
| Partial cleanup | A closed browser, revoked session or deleted credential cannot be recovered by restoring a binding. Freeze on uncertainty and escalate. |
| Verified post-cleanup | Restore only the frozen WebAuthn policy after the isolated RP fault. Any additional drift, failed proof or unresolved disagreement requires containment. |
| Withdrawal and rotation | Check each issued bearer works before cutoff and fails afterward. An uncertain cutoff, lost rotation reply, missing alert or failed reseal leaves HOLD. Record partial evidence and never retry blindly. |

## Decision and owners

| Gate | Evidence, scope and remaining owner action |
| --- | --- |
| P1 | The Administrator selected D1 A and D2 A for rehearsal. With the Identity owner confirm two physical non-exportable UV keys, daily and sealed backup, private RP, policy, permissions and exact write and rollback digests. Appoint a distinct D3 witness or separately sign the sole-operator exception. |
| P2 | The Administrator accepted the pinned synthetic P2 run and separately accepted this offline recovery supplement. No live capture exception or Identity owner approval follows. |
| P3 | Administrator, Identity and DBA need current per-node images, health, database, providers, human and service roles, clients, effective flows, audit retention and unrelated baselines. |
| P4 | DBA and recovery owner need a fresh encrypted off-node recovery point and isolated restore through the required WAL boundary. Expired evidence cannot qualify. |
| P5 | Change owner must verify both active shared attempts, holders, epochs, distinct fences and no stops before and through every write. Closed locks provide no authority. |
| P6 | Custodian and Administrator must prove native transport, least privilege, encrypted offline custody independent of the human vault, unseal and use acknowledgments, withdrawal, rotation, reseal and cleanup. Resolve native recovery-read audit coverage. Local notices end at the outbox. |
| P7 | Administrator, Identity, audit and application owners must approve the private archive, negative caller, live capture and both replica identities. Freeze and compare completed sign-ins and issuers for each application. |
| P8 | Complete for the [archived signed observation](../staging-sequence.md#signed-administrator-reply). Checks 1, 2 and 4 passed for that observation. Check 3 failed. Reuse ends at 2027-01-03 00:00 UTC or earlier on route, certificate, flow, mapper or image change. No repeat inspection or lookup. |
| P9 | Administrator alone can issue a new detached signed decision binding operator, witness, recovery and containment owners, accepted writes, rollback limits, exclusions and exact UTC bounds strictly before all expiries. No window granted. |

**Negative review case.** With P8 complete, D missing and physical keys
unconfirmed, that hypothetical packet would block P2 and retain HOLD.
The maintainer must supply a complete reviewed chain and the Administrator
and Identity owner must confirm keys. This counterexample leaves the accepted
P2 result intact.

[4.34](story-inventory-the-existing-keycloak-server-for-staging.md) and
[Backlog 2](../../../../backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md)
remain blocked. REQ-10 failed. REQ-11–15 still require shared denial,
completed sign-ins, recovery, containment and one authenticated private
receipt. After separately authorized remediation obtain fresh aligned
checks 1–4 including the named human after cleanup and both denial cases.
Keep any lookup outside the MFA window. Network owners retain LAN pilots
and exclusions. Preserve public closures and unrelated applications.
Keep 4.35, 4.38, 4.39, 4.14 Stage 1 and deployment on HOLD. Keep the
Tenants publisher disabled and the 8.2.0 API build request withheld.
Registry Operations 2B remains independent.

## Records and verification cases

The [accepted P2 matrix](../../../decision-record-s434-administrator-mfa-record-d-result.md#verification--ac-proof)
supplies unchanged baseline proof. The new receipt adds recovery observations.

| Record | Evidence and limit | Accountable owner |
| --- | --- | --- |
| A | Both policy snapshots, bindings and mutation evidence. AMR configuration readback is masked. | Identity |
| B | Two enrolled virtual keys, revoked old sessions and zero OTP. Hardware custody unconfirmed. | Administrator |
| C | Fresh native login and exchange joins, UV and signed AMR claims under the effective policy. No human assurance classification. | Identity |
| D | Accepted browser capture binds each GET pair to the original token. No native READ inferred. No witness PUT. Live capture unapproved. | Administrator and Identity |
| E | Private SHA-256 manifest, capture digests and allowlisted projections. No independent live archive or human witness. | Audit custodian |
| V1 | Fresh primary sign-in, rendered console and two reads repeated after cleanup and restoration. | Administrator |
| V2 | Distinct backup credential and session with UV and both reads. Physical backup unconfirmed. | Administrator |
| V3 | Cancellation produced login failure without OTP option, token or new authenticated session. Repeated per replica after restoration. | Identity |
| V4 | Password plus TOTP accepted before closure. Both nodes then returned 400 and anonymous 401. Password grant remained closed after OTP removal. | Identity |
| V5 | Authenticated zero-role console denial and API 403 per node, cross-realm denial and deleted caller 404. Shared caller pending approval. | Identity |
| V6 | Other realm and realm list unchanged, synthetic token grant and issuer compared on both replicas, public ping and closures verified. Completed public app sign-ins NOT VERIFIED. | Application owners |
| V7 | Verified loopback TLS on 8443, HTTP refused on 8080, independent restoration and two-node service checks. Native Kubernetes transport NOT VERIFIED. | Recovery custodian |

## Verification & AC Proof

Paths refer to [eng/admin-exposure](../../../../../eng/admin-exposure/).
Use the [offline runbook](../../../../../eng/admin-exposure/keycloak-mfa.md)
with a fresh private destination. The new fixture has to repeat enrollment
and the cleanup gates to reach the fault. Reuse unchanged evidence by reference.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R3 · Isolation | keycloak_mfa_lab.py:116 | Pinned launcher | Keycloak 26.7.4 pair, PostgreSQL 15.15, internal networks, no published ports, synthetic users, virtual CTAP2 only. |
| R34 · Recovery first | mfa_recovery.py:216 | Preflight | Loopback service credentials, fixture master admin role, management reads, local withdrawal, rotation and notices precede policy preparation. |
| R3 · Stop | mfa_recovery.py:117 | Tier 0 | Missing recovery, missing alert, lost authority, expired window and each missing fence independently blocked dispatch. Both replica digests unchanged. |
| R15 · Lockout prevention | mfa_recovery.py:343 | Readback | Original browser and grant executions preserved. Earlier target retains the prepared policy, copies and registrations. |
| R15 · Switch | mfa_scenario.py:442 | Canary and switch test | Primary assertion and native UV before enforcement. Missing proof withholds the switch. Temporary override cleared. |
| R15 · Session overlap | mfa_scenario.py:426 | Profile check | Same A remained available through fresh B and V1–V5. |
| R15 · Enforcement | mfa_scenario.py:288 | Snapshot | Exact private fixture RP, password and required WebAuthn with UV, no OTP or conditional skip for a fresh login. |
| R15 · API | mfa_scenario.py:320 | Client and realm checks | Realm deny flow and every client grant closed including the CLI. |
| R15 · Cleanup | mfa_recovery.py:362 | Denial and audit tests | Missing receipt or denial blocks cleanup. Session count and OTP count reached zero before fresh login. |
| R34 · Late failure | mfa_recovery.py:373 | Late Tier 1 | See timing and per-node observations above. |
| R3 · Rollback | mfa_scenario.py:614 | Early Tier 1 | Restored the pre-switch bindings, policy and grant flag with OTP intact. Separate HOLD outcome. |
| R3 · Containment | mfa_recovery.py:90 | Tier 2 | Simulated unavailable recovery, timeout, unresolved replica mismatch, unexpected access, drift, lost authority, expiry or either fence after preparation. Freeze and escalate to Administrator. |
| R15 · Audit | mfa_scenario.py:205 | Record D | Reuse accepted P2. No native READ inferred and no witness PUT. |
| R34 · Handoff | This packet | Negative review | Missing D blocks the hypothetical packet even with P8. Operational gates stay closed. |
| C1 | Owner table | Scope review | Identity, custody, recovery and change owners retain their decisions. |
| C2 | keycloak_mfa_lab.py:224 | Receipt review | Disposable HOLD only. Private raw records and synthetic identifiers excluded from Git. |
| C3 | keycloak_mfa_lab.py:116 | Isolation and timing checks | No live authority, publication, deployment, registry work or external delivery. |

### Executed checks

- `TMPDIR="$HOME" run-with-temp python3 -B -m unittest discover -s eng/admin-exposure` passed all 269 tests.
- `TMPDIR="$HOME" run-with-temp node --test eng/admin-exposure/keycloak-lab/mfa.test.cjs` passed both tests.
- [Pinned two-node procedure](../../../../../eng/admin-exposure/keycloak-mfa.md#run-offline) passed using cached inputs, no pulls and a fresh private destination. Containers and networks were absent after cleanup.
- Live checks, real hardware, custody, alert delivery, private transport and completed public sign-ins were outside scope and remain **NOT VERIFIED**.

## Review

High-depth independent review covered control flow, removed behavior and
dependencies, test coverage, and contract and permissions. Four reviewers
used separate session-model contexts in two batches. A fifth reviewer
performed the fresh gap sweep. No findings rejected.

Confirmed and addressed early replica comparison, fault-only readback,
public-check failure receipts, incremental recovery evidence, detection
latency, bounded loopback and profile replies, authority at enrollment
and profile closure, the missing-audit trial, switch and partial-write
tests, and negative tests of the late receipt. The sweep's partial profile
reply failed the new regression before the fix. The role and rollback
comparison above records the remaining operational limits.

The first development rehearsal (private prefix `51996a474ae80dfc`)
exited 1 on a redundant final event read. It does not qualify. Subsequent
runs reused the complete export after withdrawal. The launcher retains
separate recovery pipes and bounds complete replies. Each run uses fresh
disposable infrastructure. Technical review supplies no human witness or
Administrator signature.
