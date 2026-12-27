---
id: 44
type: story
title: "Verify the Keycloak baseline and live audit method"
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
after: [42]
refined: false
hitl: true
risk: high
operational_status: HOLD
live_authority_granted: false
---

# Verify the Keycloak baseline and live audit method

## Description

Using the reviewed 4.42 scope, Identity, DBA, audit and application owners supply the dated baseline, method-specific human audit decision and completed sign-in baselines for 4.45.

**Planning only · HOLD.** The [27 December design proposal](../staging-sequence.md#administrator-mfa-policy-revision) needs an AD-6 amendment and owner review. The current plan cannot authorize this variant. Require accepted [targeted offline qualification](../staging-sequence.md#targeted-offline-qualification) and separate authority before any operational work.

## Requirements

- **R3 · Scope.** IF a current record is absent, THEN its owner shall require separate bounded authorization before collecting it.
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
| R34 · Installation | One current authenticated baseline with UTC, validity, permitted reads and ledger | Match both running 26.7.4 image digests, health and loaded provider digests. Confirm both PostgreSQL 15.15 instances, topology and zero lag. Seal realm list, tache and production authorization digests and public closures. No staging lookup. |
| R15 · Authority | Effective master inventory | Account for direct, inherited, group, composite and service privileges, clients, overrides, grant flags, sessions, flows, mapper, event settings, filters and retention. Share references for the P6 comparison in 4.45 and later inventory. |
| R15 · Methods | Proposed A–E chains for Microsoft Authenticator TOTP and Dashlane WebAuthn | Require explicit approval of TOTP evidence distinct from a UV assertion. Correlate password and actual method, private target, policy, console client, human, session, exchange, original token, node and UTC to each read. Reject AMR labels alone. No assumed UV or policy-wide phishing resistance. |
| R15 · Attribution | Native sign-in, exchange, mutation and same-session privileged read evidence design | Require the original native READ until a separate live decision covers exact capture, trust, human witness model, token continuity, distinct replica attribution and independent review. Reject an inferred READ, a witness PUT, shared fixture headers, token export or ambiguous replica identity. Recovery reads remain with 4.43. |
| R15 · Denials | Existing WebAuthn-authenticated zero-role master caller or explicit proposal for a temporary one | Keep the caller outside the exception. Require role proof, console denial and API 403 plus separate cross-realm denial on both replicas. Distinguish no valid second factor from valid TOTP under exception. Retain Direct Grant denial even with TOTP. Any temporary account needs explicit creation, authentication, removal and 404 absence proof within the later authorized scope. |
| R34 · Application list | Frozen owners, approved paths and dates | Match each completed journey to its original issuer and define the identical post-change comparison. Reject discovery alone. Obtain owner records for excluded systems or hold the gap. |

Verify: Compare both replicas, both method-specific evidence chains and each application sign-in and issuer. Reject reliance on the fixture READ exception.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§3, 7.3 and 8.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Unknown: Owners must confirm the P3 baseline and P7 evidence for each method, archive, non-admin caller and application.

- High risk because incorrect attribution can conceal an unprotected account. Ask the reviewer to distinguish two requests to one node from proof of both nodes.
