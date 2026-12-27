---
id: 42
type: story
title: "Prepare the Administrator key and witness decisions offline"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15, R34]
invariants: [C1, C2, C3]
context:
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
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

Reconcile the approved Administrator MFA decision sheet with the proposed AD-6 amendment. Identify the owner decisions and separate offline qualification needed before recovery and audit reviews.

**Planning only · HOLD.** The [27 December design proposal](../staging-sequence.md#administrator-mfa-policy-revision) needs an AD-6 amendment and owner review. The current plan cannot authorize this variant. Define the [new offline qualification](../staging-sequence.md#targeted-offline-qualification) separately after review.

## Requirements

- **R34 · Evidence.** The maintainer shall reconcile the existing approved sheet with the architecture response and accepted P2, recovery supplement and signed P8 observation within their original limits.
- **R15 · D1.** Identity shall identify the private evidence or gap for Microsoft Authenticator TOTP, Dashlane passkey type, sync, UV and password separation. No mandatory physical key purchase or purchase date.
- **R15 · D2.** The Administrator and Identity shall record the exception status for the named private account, with password first and either second factor by choice. Direct Grant stays disabled for the realm and all human clients including the CLI.
- **R3 · D3.** IF no independent human can witness the full attempt, THEN the Administrator shall keep sole operation on HOLD pending a separate signed exception for that attempt.
- **R3 · Responsibilities.** The Administrator shall identify each accountable role from plan §3.2 by private reference, disclosing overlaps, availability and validity.
- **R34 · Handoff.** The maintainer shall map every outstanding P1 and P3–P7 input to its owner, existing reference or gap, required authority, validity and stop condition.
- **R3 · Stop.** IF a decision or private confirmation is unavailable, THEN the maintainer shall flag the affected work as HOLD without assuming consent.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — shared isolation.
- Apply the [authority and evidence limits](../staging-sequence.md#administrator-mfa-holds) throughout. A board transition grants no live authority.

## Verification

| Case | Input | Required result |
| --- | --- | --- |
| R15 · Factors | Compare the sheet with D1 A/B and D2 A | Hardware count remains unknown. Neither the two-key rehearsal nor the synced-key fallback governs the proposed design. Require both ordinary choices, exact private RP, mandatory WebAuthn UV and password outside the passkey vault. No AAL claim. |
| R15 · Policy | Paper cases for each method and neither | Password plus valid TOTP fails the current rule but would qualify under the proposed exception. Password plus valid UV passkey remains a distinct path. Reject password alone, invalid second factors, conditional skips and password grants. Missing either choice or unapproved scope holds adoption. |
| R3 · Witness | Sole contributor, no witness appointed, D3 B unsigned | Require separate acceptance of single-human risk, deterministic capture, immutable SHA-256 manifest and referenced independent offline Codex review. Codex cannot witness as a human or sign. Neither the earlier records review nor the policy decision covers D3 or P9. |
| R34 · Return | Approved design and outstanding owner inputs | Separate confirmed facts, pending human decisions and narrow requests for future prerequisite work. Include recovery custodian, rollback and containment owners, DBA, change, Identity, audit and app owners. Flag both live read-audit decisions. Defer final classification, permissions and exact write and rollback digests until P3 in 4.44. No P9 form completion. |
| R3 · Negative | Missing method proof, architecture approval or D3 disposition | Return the gap privately and stop at the review checkpoint. The sheet can be reviewed while the change stays blocked. No lab, browser, custody, contact, signature or shared operation. |

Verify: Compare both login choices and password alone on paper. Withhold readiness for an unapproved exception, missing method proof or unsigned sole-operator exception.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§2–3 and 11.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Unknown: Winston’s amendment and Identity review are outstanding. Actual factor availability, accountable roles and D3 approval remain unconfirmed.

- High risk because a rehearsal choice could be mistaken for live authority. Have a second reader compare each purported approval with its exact scope.
