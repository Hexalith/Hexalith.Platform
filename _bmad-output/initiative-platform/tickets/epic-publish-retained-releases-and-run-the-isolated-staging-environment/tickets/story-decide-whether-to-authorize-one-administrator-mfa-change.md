---
id: 45
type: story
title: "Decide whether to authorize one Administrator MFA change"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15, R34]
invariants: [C1, C2, C3]
context:
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/plan-s434-administrator-mfa-execution-and-recovery.md
  - docs/decisions/decision-record-s434-administrator-mfa-record-d.md
  - _bmad-output/initiative-platform/decision-record-s434-administrator-mfa-record-d-result.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging.md
  - _bmad-output/backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md
after: [43, 44, 0, 7]
refined: false
hitl: true
risk: high
operational_status: HOLD
live_authority_granted: false
---

# Decide whether to authorize one Administrator MFA change

## Description

The Administrator reconciles 4.43 recovery and 4.44 baseline evidence with the 4.42 choices before fresh restore and fence evidence. Only a separate signed decision could release one attempt to 4.46.

**Planning only · HOLD.** No window or P9 exists. Keep 4.0 recovery and 4.7 attempt controls as prerequisites alongside both accepted owner reviews. Neither board state nor offline acceptance grants authority.

## Requirements

- **R3 · Authority.** IF a recovery point, restore or lock action lacks its own current scope, THEN the change owner shall stop before that action.
- **R15 · Policy.** IF independent recovery, compliant preparation or mandatory WebAuthn with UV lacks proof, THEN the reviewer shall withhold P1.
- **R15 · P1.** The Administrator and Identity owner shall freeze the operational choices, exact permissions and SHA-256 digests of all forward and phase-specific recovery operations against the agreed P3 baseline.
- **R34 · P4.** The DBA shall certify a fresh recovery point with verified isolated restoration through the required WAL boundary.
- **R3 · P5.** The change owner shall verify both active shared-infrastructure attempts under the existing AttemptStore procedure.
- **R34 · Review.** The reviewer shall reconcile P2, the 4.41 supplement and historical P8 with the current 4.43 recovery and 4.44 baseline packets.
- **R3 · P9.** Only the Administrator shall decide whether to issue a detached signed authorization for one exact attempt in private custody.
- **R3 · Refusal.** IF any gate, exclusion, field or signature fails, THEN the operator shall retain HOLD without starting remediation.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — shared isolation.
- Apply the [authority and evidence limits](../staging-sequence.md#administrator-mfa-holds) throughout. A board transition grants no live authority.

## Verification

| Case | Input | Required result |
| --- | --- | --- |
| R15 · Decisions | [4.42 decisions](story-prepare-the-administrator-key-and-witness-decisions-offline.md#minimum-remaining-choices) and audit records | Require operational D1 and D2 approval, separate human and recovery-service READ decisions, and full-attempt witness coverage or all D3 B safeguards including the separate signature before P9. Confirm valid role coverage and independence. Reconcile specialist and second-reader findings. |
| R34 · Prior evidence | Accepted rehearsal and supplement and signed observation | Match each to its original scope. Verify the archived P8 reference and failed check 3 only. Its reuse cutoff leaves the historical record intact. Require current P3/P7 independently. Neither past approval nor a review status satisfies the new decisions. |
| R15 · Freeze | Reviewed permissions and closed write list | Reconcile the provisional 4.42 list with P6 rights and P3 by phase. Bind the approved key pair, exact private RP, password and mandatory WebAuthn, UV, classification, flow and grant JSON. Require compliant preparation and actual pre-switch UV. Refuse changes beyond rehearsed coverage without targeted, separately authorized and accepted evidence. In particular require a safe early repair without reopening grants or restoring weaker login. The late fixture covers only the specific isolated RP fault after cleanup. |
| R3 · Decision instrument | Plan §11 and actual operations | Leave §11 untouched and unsigned. Require a separately reviewed private instrument covering every operation, including required actions, credentials, flow copies, bindings, overrides and restoration, mapper, events, temporary caller lifecycle, revocation, OTP removal, rotation, reseal and containment. Preserve every exclusion. Match actor, resource, precondition, rights, allowed delta, readback, evidence, failure boundary and phase-specific digest. An omitted operation remains forbidden. |
| R3 · Order | Both reviews accepted and P1 matched to P3 | Only then consider separately authorized P4, followed by separately authorized P5 as late as practical. Missing rights or a needed service, grant or route change returns to the owner. |
| R34 · Restore | Encrypted immutable off-node backup, distinct writer and read-only recovery credentials | Match source and replay evidence through required WAL, external configuration and denylist parity, readiness, discovery and cleanup. Reject expired points, counts alone or position after promotion alone. |
| R3 · Locks | Staging and production attempt receipts | Require active distinct attempts and fences, matching heads, holders, epochs, revisions and deadlines with zero stops. No closed lock or alternate mechanism. On refusal reconcile any acquired attempts under their own authority. |
| R3 · Decision | All P1–P8 inputs complete, §11 exclusions intact | Bind target, private destination, human operator, witness or signed exception, Identity, DBA, recovery custodian, restore, rollback, containment, change, audit and application owners. Include digests, stop conditions and exact UTC start and exclusive end. Reserve detection, repair, verification, withdrawal, reseal and closeout time. Recommend 90 minutes, cap 120. End strictly before all applicable expiries including policy, role validity, P4, both locks and TLS. Preserve any shorter shared limits. No renewal or reset. |
| R3 · Stop | Blank field, unapproved operation, stale evidence, invalid pinned Administrator signature or HOLD | Zero MFA execution. An approved scope, §11 exclusions checkbox or completed ticket cannot replace the §3 P9 detached signature. Verify the pinned Administrator identity on the exact private decision before handoff and again at entry. |

Verify: Reject an uncovered change, circular preparation, unsigned sole-operator exception, expired restore, missing fence or missing P9 independently.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§3, 9 and 11.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Unknown: The reviewed decision instrument, P1 freeze against P3, both owner reviews, P4, P5 and a separate Administrator decision are outstanding.

- High risk because a decision spans both environments. Have an independent reviewer compare the closed list with every planned write including recovery and partial cleanup. This planning ticket contains no decision or window.
