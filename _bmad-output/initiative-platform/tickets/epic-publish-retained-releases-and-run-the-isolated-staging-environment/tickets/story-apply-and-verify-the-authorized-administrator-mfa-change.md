---
id: 46
type: story
title: "Apply and verify the authorized Administrator MFA change"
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
after: [45]
refined: false
hitl: true
risk: high
operational_status: HOLD
live_authority_granted: false
---

# Apply and verify the authorized Administrator MFA change

## Description

Only under verified 4.45 authority, the named human proves independent recovery, both login choices, denials and continuity. The protected closeout supplies separate inventory and LAN acceptance reviews.

**Planning only · HOLD.** The [27 December design proposal](../staging-sequence.md#administrator-mfa-policy-revision) needs an AD-6 amendment and owner review. The current plan cannot authorize this variant. Require accepted [targeted offline qualification](../staging-sequence.md#targeted-offline-qualification) and separate authority before any operational work.

## Requirements

- **R3 · Gate.** IF either the policy exception or separate P9 authorization is absent, inactive or inconsistent with current P1–P8 or the D3 disposition, THEN the operator shall stop before the attempt.
- **R3 · Fence.** Before and throughout every covered write the operator shall verify remaining authority, recovery time, both holders, epochs, distinct fences and zero stops.
- **R34 · Recovery first.** The custodian shall complete the in-window independent recovery exercise before any MFA policy preparation.
- **R15 · Enrollment.** The named human Administrator shall confirm the retained Microsoft Authenticator TOTP and enroll the approved Dashlane WebAuthn passkey only on the verified private HTTPS origin.
- **R15 · Switch.** IF either choice is missing, pre-switch UV is unproven or independent recovery fails, THEN the operator shall withhold enforcement.
- **R15 · Cleanup.** The operator shall retain profile A until V1–V5 and both audit chains pass, then revoke old sessions while preserving both approved factors.
- **R15 · Repeat.** After cleanup the named human shall demonstrate each method in a fresh session under the final binding on both replicas.
- **R34 · Closeout.** The operator shall deliver the protected verification record to the Administrator for separate acceptance.
- **R3 · Failure.** IF a stop condition occurs, THEN the responsible owner shall apply the authorized response for the last proven state on HOLD.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — shared isolation.
- Apply the [authority and evidence limits](../staging-sequence.md#administrator-mfa-holds) throughout. A board transition grants no live authority.

## Verification

| Case | Input | Required result |
| --- | --- | --- |
| R3 · Phase 0 | Verified decision and witness arrangement | Verify the separate signed D3 exception and capture arrangements for sole operation. Confirm the window, drift-free P3 and application baselines, health, P4, locks, audit and exclusions. Reserve time to recover and close. A mismatch before change gives Tier 0 with unchanged digests. |
| R34 · Phase 1 | Isolated recovery with ordinary access unavailable to that client | Verify the seal, unseal and use acknowledgments, actual native transport, management reads, minimum rights and audit. Prove service token withdrawal separately from secret rotation, retired secret 401 and replacement 200 on both nodes, replacement token withdrawal, reseal and cleanup. Preserve other clients. Failure blocks policy writes. Reconcile any custody change. |
| R15 · Phases 2–3 | Original flows intact, profile A retained, both methods confirmed | Require actual UV on the exact private RP before switch, even without a canary. Restore and verify any already-enabled canary’s original override. No new or re-enabled client. Verify account isolation, password first, user choice of exactly one valid second factor and no bypass. Keep realm and all human client Direct Grants closed including admin-cli. Verify both nodes and native mutations. |
| R15 · V1–V2 | Separate clean sessions for each chosen method | For each require private console, LOGIN, CODE_TO_TOKEN, same-session privileged reads 200 on both replicas and A–E under the approved human rule. Distinguish TOTP success by exception from a verified WebAuthn assertion with UV. No inference from enrollment or a cookie. |
| R15 · V3–V5 | Negative cases on each replica | With neither valid second factor, including cancellation or invalid input, require LOGIN_ERROR and no authenticated cookie, token, session or console/API access. Valid TOTP after password is a browser success under exception. Password grant even with TOTP returns 400, anonymous API 401. Require authenticated zero-role console denial and master API 403, cross-realm 401/403 and temporary caller removal with 404 proof if used. |
| R15 · Cleanup | All prior checks pass under this binding | Close A, revoke old sessions and exclude offline access. Verify TOTP and passkey retained. Repeat both fresh methods and A–E on both nodes, confirm denials and freeze the verified working policy. Never rely on a revoked session. |
| R34 · V6–V7 and Phase 5 | Final verified state | Match every completed sign-in and issuer, realm set, production policy, tache, health and public closures. Confirm independent recovery after enforcement and repeat withdrawal, rotation and reseal if used. Verify cleanup and both lock releases, or reconcile stops under AttemptStore on failure. Require deterministic capture, an immutable private SHA-256 manifest and, under D3 B, referenced independent offline Codex technical review before acceptance. Codex cannot witness as a human or sign. Supply the change section of one receipt for 4.34 and Backlog 2. |
| R3 · Partial change | Uncertain dispatch, custody change or incomplete preparation | Stop and reconcile the actual state on HOLD. Treat a possible write as a change. No automatic repair or deletion. Escalate uncertainty to Tier 2. |
| R3 · Tier 1 | Known fault within scope, valid authority and both fences | Use only the qualified target for the last proven phase. After verified cleanup only the frozen working two-choice policy within the proven fault scope qualifies. Never reopen Direct Grant, delete TOTP or rely on revoked sessions. Confirm restored access, policy, denials and continuity on both nodes in under 300 seconds from detection. Return HOLD. |
| R3 · Tier 2 | Partial cleanup, uncertainty, timeout, lost authority or fence, exposure, unrelated drift or failed restoration proof | Freeze writes immediately. Preserve public closures and evidence. Escalate to the Administrator and containment owner. |

Verify: Require recovery before preparation, V1–V5 before cleanup, both methods afterward on each replica and V6–V7. Reject missing proof or a staging lookup.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§4–9 and 11, subject to the accepted packet’s phase limits.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Unknown: An approved phase-specific recovery target, verified prerequisites and a valid signed P9 window are absent.

- High risk because session revocation is irreversible. Independently check the time from failure detection through verified restoration. Tier 2 freezes writes, preserves evidence and public closures and escalates to the Administrator. Even private-route withdrawal for suspected exposure requires separate authority. No retries, rewind, automatic restore, deletion or reimport of a realm.
