---
id: 44
type: story
title: "Verify the Keycloak baseline and live audit method"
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
after: [42, 47]
refined: false
hitl: true
risk: high
operational_status: HOLD
live_authority_granted: false
---

# Verify the Keycloak baseline and live audit method

## Description

After formal joint acceptance of the 4.42 amendment and acceptance in both roles of the independently reviewed 4.47 receipt, Identity, DBA, audit and application owners supply the dated baseline, method-specific human audit decisions and completed sign-in baselines for 4.45.

**Planning only · HOLD.** Require the reviewed, jointly accepted [4.42 exception](story-prepare-the-administrator-key-and-witness-decisions-offline.md) and accepted [4.47 qualification](story-qualify-both-administrator-mfa-methods-offline.md) before this review. A board state grants no access. P3/P7 are separate from the parallel P6 review.

## Requirements

- **R3 · Scope.** IF a current record is absent, THEN its owner shall obtain separate bounded Administrator authorization before collecting it.
- **R34 · P3.** The Administrator shall supply a dated read-only baseline for both Keycloak replicas and the database with Identity and DBA attestations.
- **R15 · P7.** The Administrator, Identity and audit owners shall decide how to prove that a fresh human session for each method exercised privilege on both replicas, including after cleanup.
- **R15 · Evidence.** The audit owner shall establish a private immutable archive for Records A–E and denials, with off-cluster user and admin event exports retained through review.
- **R15 · Caller.** Identity shall specify the approved zero-role master caller for V5 and separate cross-realm evidence.
- **R34 · Continuity.** Each application owner shall supply a completed sign-in and issuer baseline for every approved public application before change.
- **R3 · Failure.** IF coverage is incomplete or conflicting, THEN the reviewer shall withhold readiness with the gap assigned to its owner.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — shared isolation.
- Apply the [authority and evidence limits](../staging-sequence.md#administrator-mfa-holds) throughout. A board transition grants no live authority.

## Verification

| Case | Input | Required result |
| --- | --- | --- |
| R34 · Installation | One current authenticated baseline with UTC, validity, permitted reads and ledger | Match both healthy Keycloak 26.7.4 replicas to the qualified image digest and loaded provider digests. Confirm both healthy PostgreSQL 15.15 instances, topology and zero lag. Seal realm list, tache and production authorization digests and public closures. No staging lookup. |
| R15 · Authority | Effective master inventory | Account for direct, inherited, group, composite and service privileges, clients, overrides, grant flags, sessions, flows, mapper, event settings, filters and retention. Compare the immutable subject selector, all human-client grant closures and the compliant preparation path. Require separate authority for any prior remediation. Supply dated references for the P6 comparison in 4.45 and later inventory. |
| R15 · Methods | Proposed A–E chains for Microsoft Authenticator TOTP and Dashlane WebAuthn | Decide each branch explicitly. Require attributable validation of the approved TOTP registration in the actual transaction. For WebAuthn verify the enrolled credential, exact origin and RP, user presence and UV. Reject AMR labels alone. Never infer UV from TOTP or claim policy-wide phishing resistance. |
| R15 · Human READ | [A–E for each method](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#integration-and-data-flows) before and after cleanup | Require fresh password and method, rendered console, native login and exchange, signed claims and two privileged master reads returning 200 with the expected bindings under the original token. Bind target, policy, client, human, session, code and ordered UTC times. Verify login and exchange backends separately from reads. Prove both nodes enforce each method in each phase or require additional authorized sessions. |
| R15 · Withdrawal evidence | [4.42 cutoff](story-prepare-the-administrator-key-and-witness-decisions-offline.md#first-decision-on-withdrawal) against P3 and P7 | Match the current subject, policy and both backends. Identify independent evidence of prior success, the earliest effective stop and refusal through final release or commit, including audit loss, disagreement and rejoin. Reject ambiguous time, missing effects or evidence controlled solely by the operator. No live withdrawal trial follows. |
| R15 · Integrity | Both off-cluster streams and immutable manifest | Verify the declared export bound, retention, completeness and independent digest comparison. Refuse ambiguous joins, missing pages, substituted tokens, refresh, replays or reused sessions. |
| R15 · Attribution | Native sign-in, exchange, mutation and same-session privileged read evidence design | Retain native administrative READ for the same fresh UV session. Any replacement requires a separate bounded decision for that method, read and environment covering capture trust, witnessing, token continuity, node attribution and independent review. Reject an inferred READ, a witness PUT, shared fixture headers, token export or ambiguous replica identity. Neither offline rule transfers. Recovery reads remain with 4.43. |
| R15 · Denials | Existing WebAuthn-authenticated zero-role master caller or explicit proposal for a temporary one | Keep the caller outside the exception. Require role proof, console denial and API 403 plus separate approved non-admin `tache` console denial and API 401/403 on both replicas without changing `tache`. Distinguish no valid second factor from valid TOTP under exception. Retain Direct Grant denial even with TOTP. Any temporary account needs explicit scope for creation, authentication, both checks if needed and immediate deletion after last use with 404 on each node. |
| R34 · Application list | Frozen owners, approved paths and dates | Match each completed journey to its original issuer and define the identical post-change comparison. Reject discovery alone. Obtain owner records for excluded systems or hold the gap. |

Verify: Compare both replicas, human evidence by method, withdrawal through the final effect and each application journey. Reject reliance on the fixture READ exception.

## References

- Draft — [Winston’s AD-6 exception and recovery addendum](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#handoff-to-sofia)
- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§3, 7.3 and 8.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Unknown: Owners must confirm the P3 baseline and P7 evidence for each method, archive, non-admin caller and application.

- High risk because incorrect attribution can conceal an unprotected account. Ask the reviewer to distinguish two requests to one node from proof of both nodes.
