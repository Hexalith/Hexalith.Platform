---
id: 45
type: story
title: "Decide whether to authorize one Administrator MFA change"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15, R34]
invariants: [C1, C2, C3]
context:
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-qualify-both-administrator-mfa-methods-offline.md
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

The Administrator reconciles 4.43 and 4.44 with the accepted exception, qualification and recovery limits before fresh restore and fence evidence. Only a separate signed decision could release one attempt to 4.46.

**Planning only · HOLD.** No window or P9 exists. Keep 4.0 recovery and 4.7 attempt controls as prerequisites alongside both accepted owner reviews. Neither a ticket in review nor a successful [offline qualification](story-qualify-both-administrator-mfa-methods-offline.md) grants authority.

## Requirements

- **R3 · Authority.** IF a recovery point, restore or lock action lacks its own current scope, THEN the change owner shall stop before that action.
- **R15 · Policy.** IF the exception is unapproved, expired, withdrawn, outside its account or route, or unsupported by the new qualification, THEN the reviewer shall withhold P1.
- **R15 · P1.** The Administrator and Identity owner shall freeze the operational choices, exact permissions and SHA-256 digests of all forward and phase-specific recovery operations against the agreed P3 baseline.
- **R34 · P4.** The DBA shall certify a fresh recovery point with verified isolated restoration through the required WAL boundary.
- **R3 · P5.** The change owner shall verify both active shared-infrastructure attempts under the existing AttemptStore procedure.
- **R34 · Review.** The reviewer shall reconcile P2, historical P8 and the additional 4.47 acceptance with the current 4.43 recovery and 4.44 baseline packets.
- **R3 · P9.** Only the Administrator shall decide whether to issue a detached signed authorization for one exact attempt in private custody.
- **R3 · Refusal.** IF any gate, exclusion, field or signature fails, THEN the operator shall retain HOLD without starting remediation.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — shared isolation.
- Apply the [authority and evidence limits](../staging-sequence.md#administrator-mfa-holds) throughout. A board transition grants no live authority.

## Verification

| Case | Input | Required result |
| --- | --- | --- |
| R15 · Decisions | Proposed policy, qualification, D3 and audit references | Verify Administrator and Identity approval, residual risk, effective limits and withdrawal triggers. Match the accepted new scope. Verify separate human READ decisions per method and the independent service READ decision. Require a full-attempt independent witness or the conditional D3 B arrangement. For sole operation require distinct signed D3 risk acceptance, deterministic capture, immutable SHA-256 manifest and independent offline Codex review arrangements. Resolve all role overlaps. Neither D3 nor policy approval grants P9. |
| R15 · Withdrawal | Accepted [4.42 timing](story-prepare-the-administrator-key-and-witness-decisions-offline.md#first-decision-on-withdrawal), qualification and both owner reviews | Match the same revision, effective triggers and zero-grace controls to P3, P6 and P7 before freezing P1. Withhold P1 and P9 on any gap. No attempt window, acknowledgment or repair allowance extends eligibility. |
| R34 · Prior evidence | Accepted rehearsal and supplement, new independently reviewed receipt and signed observation | Match each to its original scope. Verify the archived P8 reference and failed check 3 only. Its reuse cutoff leaves the historical record intact. Require current P3/P7 independently. Neither past approval nor a review status satisfies the new decisions. |
| R15 · Freeze | Reviewed permissions and closed write list | Match 4.43 permissions to 4.44 effective roles at every step. Bind password then Microsoft Authenticator TOTP or Dashlane WebAuthn, exact private RP, required UV, password separation, classification, flow and grant JSON, witness disposition, audit and role decisions to this target. Exclude blanket OTP deletion and reopening Direct Grant in every phase. Account for all client flags, canary restoration, temporary caller, service withdrawal, cleanup and phase-specific limits. Require compliant bootstrap, grant closure at entry and a proven two-choice repair target for every repairable state. Missing coverage blocks P1. |
| R3 · Decision instrument | [§11 incompatibilities](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#11-incompatibilities-for-a-future-decision-owner) | Leave §11 untouched and unsigned. Require a separately reviewed replacement covering the exception, withdrawal, selector, both READ rules, D3, pre-switch UV, required actions, credentials, flow copies, bindings, overrides, mapper, event changes, temporary caller lifecycle, revocation, rotation, reseal and containment. Preserve every exclusion. For each operation match actor, resource, precondition, rights, allowed delta, readback, evidence, failure boundary and phase-specific digest. |
| R3 · Order | Both reviews accepted and P1 matched to P3 | Only then consider separately authorized P4, followed by separately authorized P5 as late as practical. Missing rights or a needed service, grant or route change returns to the owner. |
| R34 · Restore | Encrypted immutable off-node backup, distinct writer and read-only recovery credentials | Match source and replay evidence through required WAL, external configuration and denylist parity, readiness, discovery and cleanup. Reject expired points, counts alone or position after promotion alone. |
| R3 · Locks | Staging and production attempt receipts | Require active distinct attempts and fences, matching heads, holders, epochs, revisions and deadlines with zero stops. No closed lock or alternate mechanism. On refusal reconcile any acquired attempts under their own authority. |
| R3 · Decision | All P1–P8 inputs complete, §11 exclusions intact | Bind target, private destination, human operator, witness or signed exception, Identity, DBA, recovery custodian, restore, rollback, containment, change, audit and application owners. Include digests, stop conditions and exact UTC start and exclusive end. Reserve detection, repair, verification, withdrawal, reseal and closeout time. Recommend 90 minutes, cap 120. End strictly before all applicable expiries including policy, role validity, P4, both locks and TLS. Preserve any shorter shared limits. No renewal or reset. |
| R3 · Stop | Blank field, unapproved operation, stale evidence, invalid pinned Administrator signature or HOLD | Zero MFA execution. An approved scope, §11 exclusions checkbox or completed ticket cannot replace the §3 P9 detached signature. Verify the pinned Administrator identity on the exact private decision before handoff and again at entry. |

Verify: Reject a cutoff mismatch, unapproved policy, absent qualification, unsigned sole-operator exception, expired restore, missing fence, uncovered write or missing P9 independently.

## References

- Draft — [Winston’s AD-6 exception and recovery addendum](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#handoff-to-sofia)
- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§3, 9 and 11.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Unknown: The revised decision instrument, P1 freeze against P3, both owner reviews, P4, P5 and a separate Administrator decision are outstanding.

- High risk because a decision spans both environments. Have an independent reviewer compare the closed list with every planned write including recovery and partial cleanup. This planning ticket contains no decision or window.
