---
id: 46
type: story
title: "Apply and verify the authorized Administrator MFA change"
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
after: [45]
refined: false
hitl: true
risk: high
operational_status: HOLD
live_authority_granted: false
---

# Apply and verify the authorized Administrator MFA change

## Description

The named human enforces MFA and verifies recovery, denials and continuity only under separate signed authority. The protected closeout supplies the read-only inventory and LAN acceptance reviews.

## Requirements

- **R3 · Gate.** IF the separate P9 authorization is absent, inactive or inconsistent with current P1–P8, THEN the operator shall stop before the attempt.
- **R3 · Fence.** Before every covered write the operator shall verify remaining authority, recovery time, both holders, epochs, distinct fences and zero stops.
- **R34 · Recovery first.** The custodian shall complete the in-window independent recovery exercise before any MFA policy preparation.
- **R15 · Enrollment.** The named human Administrator shall enroll the two approved keys only on the verified private HTTPS origin.
- **R15 · Switch.** IF pre-switch UV proof or independent recovery fails, THEN the operator shall withhold enforcement.
- **R15 · Cleanup.** The operator shall retain profile A and OTP until fresh profile B passes V1–V5 with the complete pre-cleanup audit chain.
- **R15 · Repeat.** After cleanup the named human shall demonstrate fresh policy-qualified access under the final binding.
- **R34 · Closeout.** The operator shall deliver the protected verification record to the Administrator for separate acceptance.
- **R3 · Failure.** IF a stop condition occurs, THEN the responsible owner shall apply the authorized response for the last proven state on HOLD.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — shared isolation.
- Apply the [authority and evidence limits](../staging-sequence.md#administrator-mfa-holds) throughout. A board transition grants no live authority.

## Verification

| Case | Input | Required result |
| --- | --- | --- |
| R3 · Phase 0 | Verified decision and witness arrangement | Confirm the window, drift-free P3 and application baselines, health, P4, locks, audit and exclusions. Reserve time to recover and close. A mismatch before change gives Tier 0 with unchanged digests. |
| R34 · Phase 1 | Isolated recovery with ordinary access unavailable to that client | Verify the seal, unseal and use acknowledgments, actual native transport, management reads, minimum rights and audit. Prove service token withdrawal separately from secret rotation, retired secret 401 and replacement 200 on both nodes, replacement token withdrawal, reseal and cleanup. Preserve other clients. Failure blocks policy writes. Reconcile any custody change. |
| R15 · Phases 2–3 | Original flows intact, profile A retained, both enrollments confirmed | Require actual UV before switch. Restore and verify any already-enabled canary’s original override. Do not add a client or enable a disabled one. Profile overlap alone cannot prove UV. Bind copied password plus mandatory WebAuthn without OTP or skip. Close realm and every human client Direct Grant including admin-cli. Verify both nodes and native mutations. |
| R15 · Phase 4 | Distinct clean primary and backup sessions | Require private console, enrolled UV, fresh LOGIN and CODE_TO_TOKEN, both privileged reads 200 and A–E under the approved live rule for each. Cancellation yields LOGIN_ERROR and no fallback, token, cookie or session. Password plus TOTP grant 400 and anonymous 401 per node. Verify V5 console denial, master 403 and cross-realm 401/403. Remove any approved temporary caller with 404 proof. |
| R15 · Cleanup | All prior checks pass under this binding | Revoke old sessions, close A, exclude offline access, remove OTP and verify zero remaining. Repeat V1 and A–E with a new human session. Freeze the verified working policy. No deleted factor or lost session can be a recovery dependency. |
| R34 · V6–V7 and Phase 5 | Final verified state | Match every completed sign-in and issuer, realm set, production policy, tache, health and public closures. Confirm independent recovery after enforcement and repeat withdrawal, rotation and reseal if used. Verify cleanup and both lock releases, or reconcile stops under AttemptStore on failure. Preserve the private SHA-256 manifest. Supply the change section of one receipt for 4.34 and Backlog 2. |
| R3 · Partial change | Uncertain dispatch, custody change or incomplete preparation | Stop and reconcile the actual state on HOLD. Treat a possible write as a change. No automatic repair or deletion. Escalate uncertainty to Tier 2. |
| R3 · Tier 1 | Known fault within scope, valid authority and both fences | For a failed switch with OTP intact use only the verified prepared snapshot. After verified cleanup only the frozen working WebAuthn policy within the proven fault scope qualifies. Confirm restored access, policy, denials and continuity on both nodes in under 300 seconds from detection. Return HOLD. |
| R3 · Tier 2 | Partial cleanup, uncertainty, timeout, lost authority or fence, exposure, unrelated drift or failed restoration proof | Freeze writes immediately. Preserve public closures and evidence. Escalate to the Administrator and containment owner. |

Verify: Require the recovery gate before policy writes, V1–V5 before cleanup, a fresh human sign-in afterward and V6–V7. Reject missing proof or a staging realm lookup.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§4–9 and 11, subject to the accepted packet’s phase limits.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

- High risk because cleanup removes a fallback. Independently check the time from failure detection through verified restoration. Tier 2 freezes writes, preserves evidence and public closures and escalates to the Administrator. Even private-route withdrawal for suspected exposure requires separate authority. No retries, rewind, automatic restore, deletion or reimport of a realm.
