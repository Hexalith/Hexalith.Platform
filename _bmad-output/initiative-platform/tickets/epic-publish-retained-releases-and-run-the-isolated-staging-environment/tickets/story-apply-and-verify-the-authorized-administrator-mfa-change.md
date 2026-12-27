---
id: 46
type: story
title: "Apply and verify the authorized Administrator MFA change"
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

**Planning only · HOLD.** No execution authority exists. Require separate acceptance of the policy, [offline qualification](story-qualify-both-administrator-mfa-methods-offline.md) and both owner reviews, then verify the exact signed attempt again at entry. Neither earlier approval nor the old §11 form qualifies.

**Entry condition for owner review · HOLD.** The [4.42 review](story-prepare-the-administrator-key-and-witness-decisions-offline.md#private-evidence-review) found a circular dependency if “active” requires both methods usable before the planned enrollment. The owners must distinguish an adopted policy within its term, separately authorized preparation under compliant existing access and eligibility to use the exception. Keep exceptional use disabled through preparation until both methods, pre-switch UV and all enforcement conditions are proven. Without a compliant starting path or agreed interpretation, stop before entry.

## Requirements

- **R3 · Gate.** IF the policy has been withdrawn or the operator cannot verify formal adoption, current term, separate P9 authority, consistent P1–P8 and D3, THEN the operator shall stop before the attempt.
- **R3 · Fence.** Before and throughout every covered write the operator shall verify remaining authority, recovery time, both holders, current heads, revisions, deadlines, epochs, effective distinct fences and zero stops, including during recovery.
- **R34 · Recovery first.** The custodian shall complete the in-window independent recovery exercise before any MFA policy preparation.
- **R15 · Retention.** The named human Administrator shall confirm the existing Microsoft Authenticator TOTP registration.
- **R15 · Enrollment.** The named human Administrator shall enroll the approved Dashlane WebAuthn passkey only on the verified private HTTPS origin.
- **R15 · Switch.** IF either choice is missing, pre-switch UV is unproven or independent recovery fails, THEN the operator shall withhold enforcement.
- **R15 · Withdrawal.** WHEN the [4.42 cutoff](story-prepare-the-administrator-key-and-witness-decisions-offline.md#first-decision-on-withdrawal) occurs, both replicas shall immediately deny all affected privilege through the final effect, including any held by profile A.
- **R15 · Cleanup gate.** The operator shall defer routine cleanup of profile A until V1–V5 and all method-specific audit chains pass under the current binding.
- **R15 · Revocation.** WHEN that proof is complete, the operator shall revoke the old Administrator sessions while preserving both approved factors.
- **R15 · Repeat.** After cleanup the named human shall demonstrate each method in a fresh session under the final binding on both replicas.
- **R34 · Closeout.** The operator shall deliver the protected verification record to the Administrator for separate acceptance.
- **R3 · Failure.** IF a stop condition occurs, THEN the responsible owner shall apply the authorized response for the last proven state on HOLD.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — shared isolation.
- Apply the [authority and evidence limits](../staging-sequence.md#administrator-mfa-holds) throughout. A board transition grants no live authority.

## Verification

| Case | Input | Required result |
| --- | --- | --- |
| R3 · Phase 0 | Verified decision and witness arrangement | Verify the separate signed D3 exception and capture arrangements for sole operation. Reverify pinned P9, window, drift-free P3, completed application journeys, health, P4, locks, audit, exclusions and safe phase targets. Require a compliant bounded preparation session and confirmed Direct Grant closure on both nodes at entry. No password-only or exceptional TOTP bootstrap. Reserve time to recover and close. Tier 0 requires zero mutations and equal before/after digests. Account separately for custody effects. |
| R34 · Phase 1 | Isolated recovery with both methods, their devices, vaults and ordinary workstation unavailable together | Require the [independent cycle](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#independent-recovery-cycle) with separate unseal, successful and refused use and action acknowledgments, verified native TLS, scoped reads and service audit. Prove issued tokens work before withdrawal and fail 401 afterward on both nodes. Separately rotate, prove retired secret 401 and replacement 200 with a permitted read per node, withdraw rotation and probe tokens, verify rejection, reseal and cleanup. Preserve other clients. Failure blocks policy writes. Reconcile any custody change. |
| R15 · Phases 2–3 | Original flows intact, profile A retained, both methods confirmed | Match registration, inventory, native event and actual UV assertion on the exact private RP before switch. Restore the original override of any covered, already-enabled `account-console` canary on both nodes. Otherwise require a separately qualified existing path or stop. No new or re-enabled client. Verify account isolation, password first, user choice of exactly one valid second factor and no bypass. Keep realm and all human client Direct Grants closed including admin-cli. Verify both nodes and native mutations. |
| R15 · V1–V2 | Separate clean sessions for each chosen method | Require [A–E](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#integration-and-data-flows) for each, including native LOGIN and CODE_TO_TOKEN, private console and two master reads returning 200 with the original exchange token on distinct nodes. Verify each replica enforces each method in each phase, adding authorized sessions as necessary. Distinguish TOTP success by exception from a verified WebAuthn assertion with UV. No inference from enrollment or a cookie. |
| R15 · V3–V5 | Negative cases on each replica | With neither valid second factor, including cancellation or invalid input, require LOGIN_ERROR and no authenticated cookie, token, session or console/API access. Valid TOTP after password is a browser success under exception. Password grant even with TOTP returns 400, anonymous API 401. Require authenticated zero-role console denial and master API 403, approved `tache` non-admin console denial and cross-realm API 401/403. No changes to `tache`. |
| R15 · Withdrawal in any phase | First applicable stop, including during preparation or before cleanup | Stop the attempt on HOLD. Neither method, profile A, test sessions nor work in flight may retain exceptional authority. Preserve evidence and closures. Escalate under separate independent recovery authority. No automatic reinstatement, discretionary cutoff write or conversion to compliant access. |
| R15 · Cleanup | All prior checks pass under this binding | Withhold routine cleanup on any gap. Never treat profile A as fresh evidence. Close A, revoke old and pre-cleanup test sessions and prove stale cookies, refresh, old bearer and offline access ineffective on both nodes. Retain TOTP and passkey. Repeat both fresh A–E chains and V3–V5. A temporary caller needs explicit coverage through last use, then immediate deletion and 404 on both nodes. Freeze the verified two-choice policy before V6–V7. |
| R34 · V6–V7 | Frozen two-choice state | Require 100% of approved application sign-ins to complete with their original issuers. Match realm set, production policy, `tache`, health and public closures. Repeat the full independent cycle after enforcement and after any recovery use. |
| R3 · Phase 5 | Final verified state | Check final digests. Preserve [shared change controls](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#release-tiers) including both environments’ working-release smoke and isolation checks. Verify cleanup and both lock releases, or reconcile stops under AttemptStore on failure. |
| R34 · Handoff | Protected change record | Require deterministic capture from entry through final disposition, an immutable private SHA-256 manifest and, under D3 B, referenced independent offline Codex technical review before acceptance. Codex cannot witness as a human or sign. Supply one protected change section with UTC, approvals, effects, denials, recovery, cleanup, gaps and review. Require successful closeout before separate [inventory and LAN decisions](../staging-sequence.md#post-remediation-acceptance). No staging lookup or other downstream release. |
| R3 · Partial change | Uncertain dispatch, custody change or incomplete preparation | Stop and reconcile the actual state on HOLD. Treat a possible write as a change. Only a specifically qualified forward repair of a known delta is eligible. No automatic reversal or deletion. Escalate uncertainty to Tier 2. |
| R3 · Tier 1 | Known fault within scope, continuing eligibility, valid authority and both fences | Use independent recovery only. After switch and before cleanup require a proven prepared two-choice target. After verified cleanup require the frozen working two-choice policy within the proven fault scope. Never reopen Direct Grant, delete TOTP or rely on revoked sessions. Confirm both fresh methods with A–E, policy, grant closure, denials and continuity on both nodes strictly under 300 seconds from detection through last confirmation including clock uncertainty. Complete service cleanup separately within authority. Return HOLD. |
| R3 · Tier 2 | Partial cleanup, failed repeat before the two-node freeze, uncertainty, timeout, lost authority or fence, exposure, unrelated drift or failed restoration proof | Freeze writes immediately including rollback. Preserve public closures and evidence. Treat failed verification as non-working with promotion stopped under the shared change controls. Escalate to the Administrator and containment owner. |

Verify: Require recovery before preparation, V1–V5 before routine cleanup, both methods afterward and V6–V7. Check that withdrawal overrides profile retention and repair timing on both replicas.

## References

- Draft — [Winston’s AD-6 exception and recovery addendum](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#handoff-to-sofia)
- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§4–9 and 11, subject to the accepted packet’s phase limits.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Unknown: Owners must resolve the policy entry condition and identify compliant preparation access. Phase-specific recovery targets, verified prerequisites and a signed P9 window remain outstanding.

- High risk because session revocation is irreversible. Independently check the time from failure detection through verified restoration. Tier 2 freezes writes, preserves evidence and public closures and escalates to the Administrator. Even private-route withdrawal for suspected exposure requires separate authority. No retries, rewind, automatic restore, deletion or reimport of a realm.
