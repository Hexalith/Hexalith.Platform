---
id: 46
type: story
title: "Apply and verify the authorized Administrator MFA change"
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
after: [45]
refined: false
hitl: true
risk: high
operational_status: HOLD
live_authority_granted: false
---

# Apply and verify the authorized Administrator MFA change

## Description

Only under verified 4.45 authority, the named human proves independent recovery, mandatory WebAuthn, denials and continuity. The protected closeout supplies separate inventory and LAN acceptance reviews.

**Planning only · HOLD.** No P9 or window exists. This sequence describes the two-key case if explicitly approved. Any different factor, access or repair design requires review and separate evidence before entry. The [4.42 entry conditions](story-prepare-the-administrator-key-and-witness-decisions-offline.md#private-evidence-review) still lack proof.

## Requirements

- **R3 · Gate.** IF the operator cannot verify the exact current signed P9, consistent P1–P8 and D3 safeguards, THEN the operator shall stop before the attempt.
- **R3 · Fence.** Before and throughout every covered write the operator shall verify remaining authority, recovery time, both holders, current heads, revisions, deadlines, epochs, effective distinct fences and zero stops, including during recovery.
- **R34 · Recovery first.** The custodian shall complete the in-window independent recovery exercise before any MFA policy preparation.
- **R15 · Preparation.** Only after successful independent recovery shall the named human enter the bounded AD-6 compliant preparation session.
- **R15 · Enrollment.** The named human Administrator shall register the approved distinct keys only on the verified private HTTPS origin.
- **R15 · Switch.** IF key verification, actual pre-switch UV or grant closure is missing, THEN the operator shall withhold enforcement.
- **R15 · Cleanup gate.** The operator shall retain preparation profile A until V1–V5 and the required A–E evidence pass under the current binding within authority.
- **R15 · Revocation.** After that proof the operator shall revoke the old Administrator sessions.
- **R15 · Removal.** Only after verified revocation shall the operator remove the named Administrator’s scoped standing OTP credentials under explicit authority.
- **R15 · Repeat.** After cleanup the named human shall demonstrate fresh primary WebAuthn access on both replicas.
- **R34 · Closeout.** The operator shall deliver the protected verification record to the Administrator for separate acceptance.
- **R3 · Failure.** IF a stop condition occurs, THEN the responsible owner shall apply the authorized response for the last proven state on HOLD.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — shared isolation.
- Apply the [authority and evidence limits](../staging-sequence.md#administrator-mfa-holds) throughout. A board transition grants no live authority.

## Verification

| Case | Input | Required result |
| --- | --- | --- |
| R3 · Phase 0 | Verified decision and witness arrangement | Verify the witness or signed D3 exception and capture arrangements. Reverify pinned P9, window, drift-free P3, completed application journeys, health, P4, locks, audit, exclusions and safe phase targets. Confirm the approved preparation path and Direct Grant closure on both nodes at entry. No preparation login yet. Reserve time to recover and close. Tier 0 requires zero mutations and equal before/after digests. Account separately for custody effects. |
| R34 · Phase 1 | Isolated recovery with ordinary factors, both keys, sessions, vaults and ordinary workstation unavailable together | Require the [independent cycle](story-qualify-independent-recovery-custody-and-alert-delivery.md#verification) with separate unseal, successful and refused use and action acknowledgments, verified native TLS, scoped reads and service audit. Prove issued tokens work before withdrawal and fail 401 afterward on both nodes. Separately rotate, prove retired secret 401 and replacement 200 with a permitted read per node, withdraw rotation and probe tokens, verify rejection, reseal and cleanup. Preserve other clients. Failure blocks the preparation session and all policy writes. Reconcile any custody change. |
| R15 · Phases 2–3 | Independent cycle complete, compliant private profile A | Keep original flows intact. Limit enrollment to the named human. Match both registrations to inventory and native events. Require an actual assertion with presence and UV against the exact private RP before switching. Restore and verify any already-enabled account-console canary override on both nodes. Without a canary require another qualified pre-switch path or stop. No switch-first test, new client or re-enablement. Verify the copied flow requires password then WebAuthn with UV, no OTP alternative or conditional skip, native mutations and unchanged unrelated authority. Keep realm and all human Direct Grants closed throughout including admin-cli. |
| R15 · V1–V2 | Fresh primary then separate backup session | Require [A–E](story-verify-the-keycloak-baseline-and-live-audit-method.md#verification) for each, including distinct credential, actual UV, native login and exchange, private console and two master reads returning 200 under the same original token on distinct nodes. No reliance on profile A. Verify separate offline resealing of the backup. |
| R15 · V3–V5 | Negative cases on each replica | Without WebAuthn, including cancellation or failed UV, require LOGIN_ERROR and no authenticated cookie, token, session or console/API access. Password plus valid TOTP cannot substitute. Password grant even with TOTP returns 400, anonymous API 401. Require authenticated zero-role console denial and master API 403, approved `tache` non-admin console denial and cross-realm API 401/403. No changes to `tache`. |
| R15 · Cleanup | V1–V5 and full pre-cleanup chain passed under the final binding | Withhold cleanup on any gap. Immediately delete any authorized temporary caller after last use and verify 404 on both nodes. Close A, revoke old and test sessions, verify revocation, remove scoped OTP and verify zero remaining. Prove stale cookies, refresh, old bearer and offline access ineffective on both nodes. Repeat V1 and A–E with fresh primary UV and both reads. Freeze the verified WebAuthn policy on both nodes before V6–V7. |
| R34 · V6–V7 | Frozen WebAuthn state | Require 100% of approved application sign-ins to complete with their original issuers. Match realm set, production policy, `tache`, health and public closures. Repeat the full independent cycle after enforcement and after any recovery use. |
| R3 · Phase 5 | Final verified state | Check final digests. Preserve [shared change controls](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#release-tiers) including both environments’ working-release smoke and isolation checks. Verify cleanup and both lock releases, or reconcile stops under AttemptStore on failure. |
| R34 · Handoff | Protected change record | Require deterministic capture from entry through final disposition, an immutable private SHA-256 manifest and, under D3 B, a separately protected anchor and referenced independent offline Codex technical review before acceptance. Codex cannot witness as a human or sign. Supply one protected change section with UTC, approvals, effects, denials, recovery, cleanup, gaps and review. Require successful closeout before separate [inventory and LAN decisions](../staging-sequence.md#post-remediation-acceptance). No staging lookup or other downstream release. |
| R3 · Partial change | Uncertain dispatch, custody change or incomplete preparation | Stop and reconcile the actual state on HOLD. Treat a possible write as a change. Only a specifically qualified forward repair of a known delta is eligible. No automatic reversal or deletion. Escalate uncertainty to Tier 2. |
| R3 · Tier 1 | Known fault with current authority and both fences | Use only qualified independent service repair. Before cleanup with OTP intact require a proven compliant prepared target. After verified cleanup restrict restoration to the frozen WebAuthn policy for the proven fault. Never reopen grants, restore TOTP access or recreate revoked sessions. Confirm fresh password and UV with A–E, policy, grant closure, denials and continuity on both nodes strictly under 300 seconds from detection through last confirmation including clock uncertainty. Complete service cleanup separately within authority. Return HOLD. |
| R3 · Tier 2 | Partial cleanup, failed repeat before the two-node freeze, uncertainty, timeout, lost authority or fence, exposure, unrelated drift or failed restoration proof | Freeze writes immediately including rollback. Preserve public closures and evidence. Treat failed verification as non-working with promotion stopped under the shared change controls. Escalate to the Administrator and containment owner. |

Verify: Check recovery before preparation, actual UV before switching, V1–V5 before revocation and OTP removal, fresh V1 afterward and V6–V7 before closeout.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§4–9 and 11, subject to the accepted packet’s phase limits.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Unknown: Compliant entry, approved keys, phase-specific recovery targets, verified prerequisites and a signed P9 window remain outstanding.

- High risk because session revocation is irreversible. Independently check the time from failure detection through verified restoration. Tier 2 freezes writes, preserves evidence and public closures and escalates to the Administrator. Even private-route withdrawal for suspected exposure requires separate authority. No retries, rewind, automatic restore, deletion or reimport of a realm.
