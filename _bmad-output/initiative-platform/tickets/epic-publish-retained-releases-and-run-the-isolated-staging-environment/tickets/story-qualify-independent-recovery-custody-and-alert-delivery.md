---
id: 43
type: story
title: "Qualify independent recovery custody and alert delivery"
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

# Qualify independent recovery custody and alert delivery

## Description

Using the reviewed 4.42 scope, the custodian supplies independent recovery, transport and acknowledged alert evidence for the joint 4.45 review.

**Planning only · HOLD.** The [27 December design proposal](../staging-sequence.md#administrator-mfa-policy-revision) needs an AD-6 amendment and owner review. The current plan cannot authorize this variant. Require accepted [targeted offline qualification](../staging-sequence.md#targeted-offline-qualification) and separate authority before any operational work.

## Requirements

- **R3 · Scope.** IF the Administrator has not separately authorized a prerequisite action, THEN the custodian shall use only existing authorized records for that action.
- **R34 · P6.** The recovery custodian shall attest encrypted offline custody of the recovery service secret and native Kubernetes recovery access independent of the password, Microsoft Authenticator, Dashlane, their devices, vaults and sessions.
- **R15 · Access.** Identity shall substantiate the minimum effective recovery permissions for each intermediate state against the proposed operation list.
- **R15 · Audit.** The audit owner shall establish native coverage for recovery reads and actions under §4.3 or obtain a separate explicit decision for any gap before use.
- **R34 · Delivery.** The custodian shall substantiate independently acknowledged private alerts for custody unseal, successful use, failed use and administrative action.
- **R3 · Failure.** IF transport, restoration capability, custody, audit or delivery is unproven, THEN the custodian shall withhold P6 clearance.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — shared isolation.
- Apply the [authority and evidence limits](../staging-sequence.md#administrator-mfa-holds) throughout. A board transition grants no live authority.

## Verification

| Case | Input | Required result |
| --- | --- | --- |
| R34 · Seal | Authorized custody records | Verify the age-encrypted offline seal digest, dedicated unseal protection and named holder outside normal home, vault, shell, CI and Git. Account for native access separately. |
| R3 · Isolation | Current owner transport and permission records | Prove native Kubernetes transport with verified backend TLS to the intended nodes. Exclude ordinary workstation, factors, sessions, browser, Direct Grant, LAN DNS, private proxy, public OIDC and Rancher dependencies. No inherited HTTP waiver or fixture admin role. |
| R15 · Recovery | Phase-specific permission matrix | Cover native service reads of the realm list, master, flows and exact user, realm, client and required-action repairs, withdrawal and rotation. Require safe recovery targets with TOTP retained and Direct Grant closed. No human audit exception covers service reads. Supply the matrix and dated source references for comparison with the 4.44 baseline in 4.45. Preserve native mutation evidence. An absent read event has no offline exception here. |
| R34 · Alerts | Timestamped source and receipt pairs for unseal, CLIENT_LOGIN, CLIENT_LOGIN_ERROR and ADMIN_EVENT | Verify the read-only watcher and separate unseal notice. Match each event to the private destination, delivery, independent acknowledgment and approved latency bound. Reject missing or late receipts. A file in the local outbox proves no delivery. |
| R3 · Boundary | Preflight evidence versus an exercise requiring unseal, use or rotation | Confirm capability and delivery before requesting execution. Reserve the actual attempt’s full isolated rehearsal, withdrawal, rotation, reseal and cleanup for 4.46 Phase 1. Require separate authority and applicable change controls for any prior exercise or missing capability. |

Verify: Check recovery with both ordinary methods unavailable. Trace unseal and each use to independent receipts and reject local notices alone.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§3–4 and 7.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Unknown: The custodian and audit owner must substantiate independent custody, native transport, service READ coverage and acknowledged delivery.

- High risk because loss of the ordinary path can strand the only operator. Review the dependency list with the ordinary workstation, both factors and their vaults unavailable together.
