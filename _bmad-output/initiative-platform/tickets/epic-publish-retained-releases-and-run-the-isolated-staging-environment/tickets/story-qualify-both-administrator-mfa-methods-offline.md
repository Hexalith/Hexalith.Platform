---
id: 47
type: story
title: "Qualify both Administrator MFA methods offline"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15, R34]
invariants: [C1, C2, C3]
context:
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/plan-s434-administrator-mfa-execution-and-recovery.md
  - docs/decisions/decision-record-s434-administrator-mfa-record-d.md
  - _bmad-output/initiative-platform/decision-record-s434-administrator-mfa-record-d-result.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging.md
  - _bmad-output/backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md
after: [42]
refined: false
hitl: true
risk: high
operational_status: HOLD
live_authority_granted: false
---

# Qualify both Administrator MFA methods offline

## Description

Only after the reviewed and jointly accepted 4.42 amendment and separate offline authorization may the maintainer qualify both methods on a disposable two-replica installation. Both 4.43 and 4.44 require independent review and explicit Administrator and Identity acceptance of the new receipt.

**Draft for review · HOLD.** The Administrator and Identity owner accepted the policy proposal in both capacities. Final scope still awaits the remaining 4.42 evidence and specialist review. No implementation, run or receipt is authorized. An unresolved [4.42 prerequisite](story-prepare-the-administrator-key-and-witness-decisions-offline.md) stops this path. Preserve the original failure, accepted P2, Record D and 4.41 supplement without rerun or extension.

**Before any commission.** Require substantiated controls for the [4.42 cutoff](story-prepare-the-administrator-key-and-witness-decisions-offline.md#first-decision-on-withdrawal). A synthetic indication can exercise refusal only. It cannot establish real detection or a trusted declaration path. Specify a permitted synthetic application sign-in and how V6 will prove completion. Only a separately commissioned exercise may supply that proof. A ping or a password grant cannot fill that case. Identity and audit must agree how to prove actual TOTP validation in the transaction and distinguish human reads by method from recovery-service reads. Return unsupported cases to architecture.

## Requirements

- **R3 · Entry.** IF completion of 4.42, specialist review, joint acceptance of the amendment, explicit offline authority, pinned cases, capture rules or fresh private destination is missing, THEN the maintainer shall stop before implementation or exercise.
- **R34 · Evidence rule.** Identity and audit shall define how to prove actual TOTP validation under a new approved fixture-only rule separating human reads by method from recovery service reads.
- **R15 · Choice.** The maintainer shall demonstrate password first and exactly one user-selected second factor for the eligible subject alone.
- **R15 · Attribution.** The reviewer shall verify a complete A–E chain for every fresh session on the effective binding.
- **R15 · Withdrawal.** WHEN the first applicable stop occurs, the fixture shall demonstrate zero further exceptional effects on both replicas, including through profile A.
- **R15 · Cleanup.** IF either method, any denial or any required evidence chain is incomplete, THEN the fixture shall withhold routine session cleanup.
- **R3 · Recovery.** The reviewer shall evaluate each repair against the last proven safe state on both replicas.
- **R34 · Return.** The maintainer shall supply one new immutable private receipt for independent technical review.
- **R34 · Acceptance.** IF any required observation or either owner acceptance is missing, THEN the reviewer shall withhold both downstream handoffs.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — shared isolation.
- Use only the [pinned disposable topology](../../../../../eng/admin-exposure/keycloak-mfa.md#run-offline). Require cached image digests, two clustered Keycloak 26.7.4 replicas, PostgreSQL 15.15, synthetic private HTTPS, synthetic subjects, virtual WebAuthn and synthetic TOTP. Internal networks only. No pulls, published ports, external services, real accounts or credentials.
- Simulate time, authority, both fences, custody and alerts locally. Separate setup and fault injection from recovery. Verify teardown. No proof of Microsoft Authenticator or Dashlane compatibility, human assurance, native Kubernetes transport, shared custody, delivery or hosted acceptance follows.
- Preserve [all operational holds](../staging-sequence.md#administrator-mfa-holds). Do not carry forward the old mandatory-WebAuthn flow, OTP removal, grant restoration or browser READ exception.

## Verification

### Both replicas before and after cleanup

| Case | Input | Required observation on each replica |
| --- | --- | --- |
| R3 · Entry | Original flow digests, private TLS, server-enforced selector, both choices | Match the immutable subject after password. Deny missing password, single-method availability, unknown or recreated subject, wrong path, stale SSO, conditional skips and unapproved overrides. No exception for another administrator, deputy, zero-role user, service or realm. Preserve their controls. |
| R15 · Switch | Approved preparation profile A and eligible subject | Prove actual pre-switch user verification (UV) against the exact private host. Restore any permitted existing canary override on both nodes. Without a canary require the same proof by a qualified path or stop. No switch-first test. |
| R15 · V1 | Fresh password and virtual WebAuthn | Require exact relying party (RP) ID, verified origin, matching assertion, user presence and UV. Show the rendered console and A–E. Reject wrong RP, absent UV and mismatched credential. |
| R15 · V2 | Different fresh password login with synthetic TOTP | Require the approved time-based registration and attributable validation in that transaction. Require the rendered console and independent A–E. Classify as TOTP by exception. Never infer WebAuthn or UV. |
| R15 · V3 | Neither validates, including cancellation, password alone, invalid or expired TOTP and failed WebAuthn | Require `LOGIN_ERROR`, no new authenticated cookie, session or token and no console or API privilege. Valid chosen TOTP belongs to V2. |
| R15 · V4 | Password grant even with valid TOTP, then anonymous Admin REST | Require 400 without token and 401 respectively. Keep realm and every human client including `admin-cli` closed from entry through all repairs. Never enable a grant for a test. |
| R15 · V5 | Authenticated WebAuthn zero-role `master` subject outside exception and separate second-realm non-admin | Show no effective administrative rights, console denial and zero operations. Require API 403 and cross-realm 401/403 respectively. If temporary, cover both rounds explicitly and prove deletion by 404 on both nodes immediately after last use. |
| R15 · Cleanup and repeat | Withhold a link, denial or factor separately, then compare with a complete V1–V5 run | Missing proof blocks routine cleanup. Retaining profile A never preserves authority after withdrawal. Never count A as fresh evidence. On complete proof only, close A and revoke old and test sessions. Reject stale cookies, refresh, old bearer and offline access. Retain the same TOTP and passkey. Repeat V1–V5 with new chains. Freeze the verified two-choice state before V6–V7. |
| R34 · V6 | Completed synthetic journeys before and after change and through recovery | Compare every issuer, realm set, unrelated and production-policy control digests, health and public admin and master closures. Reject discovery or ping alone. |
| R3 · V7 | Both ordinary methods unavailable together to the isolated client | Prove the independent cycle before preparation, after enforcement and after recovery use. Preserve other clients. Apply the phase checks below. |

### Method evidence

The [proposed positive matrix](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#integration-and-data-flows) requires **eight fresh sessions and sixteen privileged reads**. Each row needs one fresh login per replica. Identify login and code-exchange backends independently of the read pair. Both replicas must handle the exchange across each row’s trials. Two reads to the same node fail.

| Cleanup phase | Selected method after password | Login replicas | Exchanges must cover | Reads under each original token |
| --- | --- | --- | --- | --- |
| Before | WebAuthn with UV | 1 and 2 | 1 and 2 | One per replica |
| Before | TOTP | 1 and 2 | 1 and 2 | One per replica |
| After | WebAuthn with UV | 1 and 2 | 1 and 2 | One per replica |
| After | TOTP | 1 and 2 | 1 and 2 | One per replica |

Count withdrawal, denials and recovery trials separately. Missing coverage means HOLD. These counts grant no extra requests and set no live sign-in budget. The later private evidence decision must address both nodes separately.

| Record | Independent comparison for each method and phase |
| --- | --- |
| A · Policy | Match native mutations, ordered settings, selector, grant closures and both nodes’ effective readbacks to one revision before login. Rebinding restarts proof. |
| B · Credentials | Compare protected inventory and genuine events. Retain the original TOTP reference. Match WebAuthn enrollment to its assertion. Require revocation proof after cleanup. |
| C · Authentication | In a clean profile correlate proof of the password step and actual method with exactly one native `LOGIN` and `CODE_TO_TOKEN`, same realm, subject, console client, session, code ID, redirect and signed token pair. Reject method labels alone. |
| D · Privilege | Prove one explicit `GET /admin/realms/master` returning 200 and the expected realm and bindings per distinct node using the original exchange token. Reject substitution, refresh, cache, redirect, retry, duplicate backend or bootstrap session. |
| E · Classification | Seal the ordered UTC evidence, digests, node map, rule, denials, phase and actual synthetic method. Reject missing, duplicate, contradictory, stale or out-of-order observations. No assurance-level inference. |

Define trusted sources, exact coverage, conflicts, review and any substitute for absent native READ separately for human and service reads **before** the exercise. Preserve native mutations. No inferred READ from a login, alert, nearby response, change or witness PUT. Vary method, account, session, code, token continuity, node, binding, time, event coverage and manifest integrity independently. Each mismatch must fail.

### Withdrawal on both replicas

Apply the [4.42 cutoff](story-prepare-the-administrator-key-and-witness-decisions-offline.md#first-decision-on-withdrawal) in separate synthetic cases. Include each earlier stop and equality at exclusive expiry. For both login methods cover loss of the selected and unused method, detection first, declaration first by each role and simultaneous signals. Distinguish exposure before an indication from prohibited use afterward. Never count silent compromise or loss of separation as accepted exposure.

1. Establish prior success on each distinct backend with original, still-valid authority. Keep one-use codes unused for the denial and provide matched positive controls. Cover same-node and cross-node use in both directions.
2. Require automatic refusal at and after the cutoff across all listed surfaces, including in-flight releases and commits. Establish ordering independently through the last effect, including same-second events. An outage, timeout, later logout or samples bracketing the instant cannot establish timely refusal.
3. Require refusal on stale or disputed state, uncertain clocks and isolation of a replica still serving requests. Verify no revival after rejoin, restart or restoration of stale state. Preserve unrelated controls. Neither the repair timer nor pending cleanup grants time to continue.

### Independent recovery and return

| Case | Expected outcome |
| --- | --- |
| Service cycle | Under simulated custody, verify independent TLS, bounded service rights, read evidence and distinct timestamped local acknowledgments for unseal, successful and refused use and administrative action. Require issued tokens working before cutoff and rejected with 401 afterward on both nodes. Separately rotate, verify retired secret 401 and replacement 200 with a permitted read per node, withdraw rotation and probe tokens, verify rejection, reseal and clean up. |
| Tier 0 and partial preparation | Missing gate before effect produces equal digests and zero mutations. A possible write counts as a change. Only a known, qualified delta permits forward repair. Reconcile custody effects. |
| Tier 1 before and after cleanup | Use separate fault trials with continuing eligibility. Repair cannot reinstate withdrawn authority. After switch and before cleanup require a proven prepared two-choice target. After verified cleanup require the frozen working policy. Only independent service repair within authority and both fences qualifies. Preserve factors, closed grants and revocations. Prove both methods with fresh A–E, denials, policy and continuity on both nodes **strictly under 300 seconds** from detection through last confirmation including clock uncertainty. Track withdrawal through cleanup separately. Repaired attempts stay on HOLD. |
| Tier 2 | Separately simulate lost authority or either fence, missing alert, uncertain dispatch, partial cleanup, drift, timeout and failed restoration. Freeze writes including rollback, preserve evidence and closures, escalate. Containment cannot pass as restoration. |
| Return | Match pinned expected cases to actual outcomes, refusals, effects, timing, limitations and verified teardown in an ordered write-once SHA-256 manifest. Anchor its digest separately. Use opaque references and allowlisted projections outside Git. Exclude passwords, seeds, codes, tokens, cookies, assertion material and raw session evidence. Require independent recomputation and review, then explicit Administrator and Identity acceptance limited to this fixture. |

**Handoff.** [4.43 recovery](story-qualify-independent-recovery-custody-and-alert-delivery.md) and [4.44 baseline and audit](story-verify-the-keycloak-baseline-and-live-audit-method.md) each need the accepted amendment and accepted receipt. Neither live READ decision follows. Partial or ambiguous evidence keeps both on HOLD.

Verify: Check both methods and audit chains on each replica before and after cleanup. Count zero-grace withdrawal, denials and timed repairs separately from the positive cases.

## References

- Draft — [Winston’s AD-6 exception and recovery addendum](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#handoff-to-sofia)
- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§2–3 and 11.
- Proposed checks — [Both replicas](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#acceptance-matrix-on-both-replicas) and [phase-specific recovery](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#recovery-by-last-proven-state)
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Unknown: The reviewed 4.42 amendment, separate commission, pinned cases, application sign-in criteria, fixture evidence rules, capture limits and fresh private destination remain outstanding.

- High risk because one working method can conceal a missing second choice. Have a second reader recompute coverage by method, phase and actual replica without relying on the totals.
