---
id: 42
type: story
title: "Prepare the Administrator key and witness decisions offline"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15, R34]
invariants: [C1, C2, C3]
context:
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/plan-s434-administrator-mfa-execution-and-recovery.md
  - docs/decisions/decision-record-s434-administrator-mfa-record-d.md
  - _bmad-output/initiative-platform/decision-record-s434-administrator-mfa-record-d-result.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging.md
  - _bmad-output/backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md
after: [41]
refined: false
hitl: true
risk: high
operational_status: HOLD
live_authority_granted: false
---

# Prepare the Administrator key and witness decisions offline

## Description

The Administrator and Identity owner can settle hardware availability, witness arrangements and prerequisite scopes from one offline packet. It supplies the common decisions for recovery and audit review.

## Requirements

- **R34 · Evidence.** The maintainer shall produce one redacted decision sheet from existing records only, citing the accepted P2, recovery supplement and signed P8 observation with their limits.
- **R15 · D1.** The Administrator shall record availability of two distinct non-exportable, user-verifying FIDO2 hardware keys for daily and sealed backup use, or a gap with an owner and expected availability.
- **R15 · D2.** Identity shall record the proposed operational policy against the rehearsed password plus mandatory WebAuthn design and closed Direct Grant.
- **R3 · D3.** The Administrator shall identify a distinct trusted human witness or record the status of a separately signed sole-operator exception.
- **R3 · Responsibilities.** The Administrator shall identify each accountable role from plan §3.2 by private reference, disclosing overlaps.
- **R34 · Handoff.** The maintainer shall map every outstanding P1 and P3–P7 input to its owner, existing reference or gap, required authority, validity and stop condition.
- **R3 · Stop.** IF a decision or private confirmation is unavailable, THEN the maintainer shall flag the affected work as HOLD without assuming consent.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — shared isolation.
- Apply the [authority and evidence limits](../staging-sequence.md#administrator-mfa-holds) throughout. A board transition grants no live authority.

## Verification

| Case | Input | Required result |
| --- | --- | --- |
| R15 · Hardware | Count, model approval, distinct devices, UV support and separate backup custody by reference | Distinguish available, unavailable and unconfirmed. One device, two virtual keys or a shared vault cannot pass D1 A. No enrollment or assurance claim. |
| R15 · Policy | D1 A and D2 A were selected for rehearsal | Ask only for operational confirmation of the private RP reference, UV required, no fallback or skip and denial at realm and all human clients. Leave final classification, permissions and exact digests to the owners after P3. Hold any different design for explicit selection and targeted proof of changed behavior. A synced alternative requires unavailable hardware, separate password custody, signed AAL2 residual risk and a dated hardware follow-up. No automatic substitution or AAL3 claim. |
| R3 · Witness | A named witness available for the full attempt or a private D3 exception | Exception requires explicit residual-risk acceptance, deterministic capture, immutable SHA-256 manifest and offline technical review. The earlier saved-records exception cannot qualify. Codex cannot act as a human witness or sign. |
| R34 · Return | Completed or partially answered sheet | Separate confirmed facts, pending human decisions and narrow requests for future prerequisite work. Include recovery custodian, rollback and containment owners, DBA, change, Identity, audit and app owners. Flag both live read-audit decisions. No P9 form completion. |
| R3 · Negative | No hardware evidence or missing witness decision | Return the gap privately and stop at the review checkpoint. The sheet can be reviewed while the change stays blocked. No lab, browser, custody, contact, signature or shared operation. |

Verify: Remove one key or the witness disposition from a paper example and check for HOLD with a named owner and no live action.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§2–3 and 11.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

- High risk because a rehearsal choice could be mistaken for live authority. Have a second reader compare each purported approval with its exact scope.
