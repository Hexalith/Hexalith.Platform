---
id: 43
type: story
title: "Qualify independent recovery custody and alert delivery"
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

# Qualify independent recovery custody and alert delivery

## Description

After formal joint acceptance of the 4.42 amendment and acceptance in both roles of the independently reviewed 4.47 receipt, the custodian supplies independent recovery, transport and acknowledged alert evidence for the joint 4.45 review.

**Planning only · HOLD.** Require the reviewed, jointly accepted [4.42 exception](story-prepare-the-administrator-key-and-witness-decisions-offline.md) and accepted [4.47 qualification](story-qualify-both-administrator-mfa-methods-offline.md) before this review. A board state grants no access. P6 is separate from the parallel P3/P7 review.

## Requirements

- **R3 · Scope.** IF the Administrator has not separately authorized a prerequisite action, THEN the custodian shall use only existing authorized records for that action.
- **R34 · P6.** The recovery custodian shall attest encrypted offline custody of the recovery service secret and native Kubernetes recovery access independent of the password, Microsoft Authenticator, Dashlane, their devices, vaults and sessions.
- **R15 · Access.** Identity shall substantiate the minimum effective recovery permissions for each intermediate state against the proposed operation list.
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
| R15 · Recovery | Phase-specific permission matrix | Cover reads of the realm list, `master`, flows and exact user. Check realm, client, flow and required-action repairs, withdrawal and rotation. Cover every partial state, including canary restoration and credential changes. Require proven two-choice repair targets with grants closed, factors intact and no session recreation. Supply dated evidence for comparison with the 4.44 baseline in 4.45. |
| R15 · Service READ | Native management records per operation | Bind service identity, target, operation, node, UTC and result. Require native successful and refused use and native mutations. Resolve each missing READ explicitly before use. An alert, human READ decision, Record D or new fixture rule cannot fill a gap. |
| R15 · Loss reporting | Either ordinary method unavailable | Check that either owner role can still make an authenticated declaration under the [4.42 rule](story-prepare-the-administrator-key-and-witness-decisions-offline.md#first-decision-on-withdrawal). Keep the effective time independent of alert delivery or acknowledgment. Recovery access and the watcher grant no automated master authority. |
| R34 · Service withdrawal | Existing evidence of the [independent cycle](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#independent-recovery-cycle) | Prove effective withdrawal independently of rotation, including 401 after cutoff on each replica, retired secret 401, replacement 200 with a permitted read, withdrawal of rotation and probe tokens, verified reseal and cleanup. Service withdrawal cannot establish cessation of human privilege. |
| R34 · Alerts | Timestamped source and receipt pairs for unseal, CLIENT_LOGIN, CLIENT_LOGIN_ERROR and ADMIN_EVENT | Verify the read-only watcher and separate unseal notice. Match each event to the private destination, delivery, independent acknowledgment and approved latency bound. Reject missing or late receipts. A file in the local outbox proves no delivery. |
| R3 · Boundary | Preflight evidence versus an exercise requiring unseal, use or rotation | Confirm capability and delivery before requesting execution. Reserve the actual attempt’s full isolated rehearsal, withdrawal, rotation, reseal and cleanup for 4.46 Phase 1. Require separate authority and applicable change controls for any prior exercise or missing capability. |

Verify: Check recovery without either ordinary method and authenticated loss reporting after either loss. Separate service withdrawal and acknowledged alerts from proof of human cutoff.

## References

- Draft — [Winston’s AD-6 exception and recovery addendum](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#handoff-to-sofia)
- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§3–4 and 7.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Unknown: The custodian and audit owner must substantiate independent custody, native transport, service READ coverage and acknowledged delivery.

- High risk because loss of the ordinary path can strand the only operator. Review the dependency list with the ordinary workstation, both factors and their vaults unavailable together.
