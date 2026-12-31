---
id: 44
type: story
title: "Verify the Keycloak baseline and live audit method"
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
after: [42]
refined: false
hitl: true
risk: high
operational_status: HOLD
live_authority_granted: false
---

# Verify the Keycloak baseline and live audit method

## Description

Using the [4.42 policy and preparation decisions](story-prepare-the-administrator-key-and-witness-decisions-offline.md#minimum-remaining-choices), Identity, DBA, audit and application owners supply the dated baseline, human READ decision and completed sign-in baselines for 4.45.

**Planning only · HOLD.** Only after the [full 4.42 handoff](../staging-sequence.md#from-rehearsal-to-inventory-acceptance) may owners review P3 and P7 from existing records in parallel with [4.43 service recovery](story-qualify-independent-recovery-custody-and-alert-delivery.md). No new access follows.

## Requirements

- **R3 · Scope.** IF a current record is absent, THEN its owner shall obtain separate bounded Administrator authorization before collecting it.
- **R34 · P3.** The Administrator shall supply a dated read-only baseline for both Keycloak replicas and the database with Identity and DBA attestations.
- **R15 · P7.** The Administrator, Identity and audit owners shall decide how to prove that a fresh human WebAuthn session exercised privilege on both replicas, including after cleanup.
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
| R15 · Authority | Effective master inventory | Account for direct, inherited, group, composite and service privileges, clients, overrides, grant flags, sessions, flows, mapper, event settings, filters and retention. Confirm the named subject, exact private TLS origin, existing compliant preparation path and realm and human-client Direct Grant closure including `admin-cli` on both nodes. Compare the provisional 4.42 operations with current rights and audit coverage. Check impacts on every other administrator, deputy and service. Require separate authority for any prior remediation. Supply dated references for the P6 comparison in 4.45 and later inventory. |
| R15 · Methods | Proposed Records A–E under the approved WebAuthn policy | Match effective policy and mutations (A), distinct credential inventory and events (B), fresh password, assertion with exact origin and RP, user presence and UV plus native LOGIN and CODE_TO_TOKEN and signed claims (C), same-session privilege (D) and sealed classification and evidence (E). Reject method labels alone. |
| R15 · Human READ | V1 primary, V2 distinct backup and V1 repeated after cleanup | Require a fresh clean session and rendered console for each. Match two privileged master reads returning 200 with expected bindings under the original exchange token, one per replica. Correlate target, policy, client, human, session, code and ordered UTC. Identify login and exchange backends separately from reads. |
| R15 · Integrity | Both off-cluster streams and immutable manifest | Verify the declared export bound, retention, completeness and independent digest comparison. Refuse ambiguous joins, missing pages, substituted tokens, refresh, replays or reused sessions. |
| R15 · Attribution | Native sign-in, exchange, mutation and same-session privileged read evidence design | Retain native administrative READ for the same fresh UV session. Any replacement requires a separate bounded decision for that method, read and environment covering capture trust, witnessing, token continuity, node attribution and independent review. Reject an inferred READ, a witness PUT, shared fixture headers, token export or ambiguous replica identity. The fixture Record D decision cannot transfer. Recovery reads remain with 4.43. |
| R15 · Denials | Existing WebAuthn-authenticated zero-role master caller or explicit proposal for a temporary one | Require role proof, console denial and API 403 plus separate approved non-admin `tache` console denial and API 401/403 on both replicas without changing `tache`. Separately require console and API denial without WebAuthn even with valid TOTP. Retain Direct Grant denial even with TOTP. Any temporary account needs explicit scope for creation, authentication, both node checks and immediate deletion after last use with 404 on each node. |
| R34 · Application list | Frozen owners, approved paths and dates | Match each completed journey to its original issuer and define the identical post-change comparison. Reject discovery alone. Obtain owner records for excluded systems or hold the gap. |

Verify: Compare both replicas and each completed application sign-in. Reject missing UV, duplicate backends or reliance on the fixture READ exception.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§3, 7.3 and 8.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Unknown: Owners must confirm P3, preparation access and P7 evidence for human reads, archive, non-admin callers and application continuity.

- High risk because incorrect attribution can conceal an unprotected account. Ask the reviewer to distinguish two requests to one node from proof of both nodes.
