---
id: 43
type: story
title: "Qualify independent recovery custody and alert delivery"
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

# Qualify independent recovery custody and alert delivery

## Description

Using the [4.42 recovery and preparation decisions](story-prepare-the-administrator-key-and-witness-decisions-offline.md#private-evidence-review), the custodian supplies independent recovery, transport and acknowledged alert evidence for the joint 4.45 review.

**Planning only · HOLD.** Only after the [full 4.42 handoff](../staging-sequence.md#from-rehearsal-to-inventory-acceptance) may P6 proceed in parallel with [4.44 baseline and human audit](story-verify-the-keycloak-baseline-and-live-audit-method.md). Use existing authorized records only. Neither review permits a preparation session.

## Requirements

- **R3 · Scope.** IF the Administrator has not separately authorized a prerequisite action, THEN the custodian shall use only existing authorized records for that action.
- **R34 · P6.** The recovery custodian shall attest encrypted offline custody of the recovery service secret and native Kubernetes recovery access independent of the ordinary password, primary and backup authenticators, devices, vaults and sessions.
- **R15 · Access.** Identity shall substantiate the minimum effective recovery permissions for each intermediate state against the provisional 4.42 operation list.
- **R15 · Audit.** The Administrator, custodian, Identity and audit owner shall decide the recovery service READ rule under §4.3 for each action.
- **R34 · Delivery.** The custodian shall substantiate independently acknowledged private alerts for custody unseal, successful use, failed use and administrative action.
- **R3 · Failure.** IF the service conflicts with AD-6 Administration or any transport, restoration, custody, audit or delivery evidence is missing, THEN the custodian shall withhold P6 clearance.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — shared isolation.
- Apply the [authority and evidence limits](../staging-sequence.md#administrator-mfa-holds) throughout. A board transition grants no live authority.

## Verification

| Case | Input | Required result |
| --- | --- | --- |
| R34 · Seal | Authorized custody records | Verify the age-encrypted offline seal digest, dedicated unseal protection and named holder outside normal home, vault, shell, CI and Git. Account for native access separately. |
| R3 · Isolation | Current owner transport and permission records | Require named human control of the sealed service. Prove native Kubernetes transport with verified backend TLS to the intended nodes. Exclude the ordinary workstation, factors, sessions, browser, routine Kubernetes configuration, Direct Grant, LAN DNS, private proxy, public OIDC and Rancher. No inherited HTTP waiver, fixture admin role, new privilege or automated master authority. A service-only exchange must never issue human authority. |
| R15 · Recovery | Phase-specific permission matrix | Cover reads of the realm list, `master`, flows and exact user. Check realm, client, flow and required-action repairs, withdrawal and rotation. Cover every partial state, including canary restoration and credential changes. Require a proven safe target for each repairable phase with grants closed and no restoration of TOTP access, revoked sessions or deleted credentials. The early fixture restored the CLI flag and legacy bindings. Require separate proof of a compliant early repair. Limit late repair to the frozen WebAuthn policy within the proven fault scope. Supply dated evidence for comparison with the 4.44 baseline in 4.45. |
| R15 · Service READ | Native management records per operation | Bind service identity, target, operation, node, UTC and result. Require native successful and refused use and native mutations. Resolve each missing READ explicitly before use. An alert, human READ decision or fixture Record D cannot fill a gap. |
| R34 · Service withdrawal | Service cycle evidence for both nodes | Prove effective withdrawal independently of rotation, including 401 after cutoff on each replica, retired secret 401, replacement 200 with a permitted read, withdrawal of rotation and probe tokens, verified reseal and cleanup. Require proof of prior successful use. Service rights cannot supply the human preparation session. |
| R34 · Alerts | Timestamped source and receipt pairs for unseal, CLIENT_LOGIN, CLIENT_LOGIN_ERROR and ADMIN_EVENT | Verify the read-only watcher and separate unseal notice. Match each event to the private destination, delivery, independent acknowledgment and approved latency bound. Reject missing or late receipts. A file in the local outbox proves no delivery. |
| R3 · Boundary | Preflight evidence versus an exercise requiring unseal, use or rotation | Confirm capability and delivery before requesting execution. Reserve the actual attempt’s full isolated rehearsal, withdrawal, rotation, reseal and cleanup for 4.46 Phase 1. Require separate authority and applicable change controls for any prior exercise or missing capability. |

Verify: Trace recovery without ordinary credentials or devices, including service READ evidence, token withdrawal, rotation, reseal and independent alert receipts. Reject local notices alone.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§3–4 and 7.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Unknown: The custodian and audit owner must substantiate independent custody, native transport, safe repairs, service READ coverage and acknowledged delivery.

- High risk because loss of the ordinary path can strand the only operator. Review the dependency list with the ordinary workstation, both factors and their vaults unavailable together.
