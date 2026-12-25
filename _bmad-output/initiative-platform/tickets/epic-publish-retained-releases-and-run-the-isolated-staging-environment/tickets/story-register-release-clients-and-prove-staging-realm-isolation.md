---
id: 38
type: story
title: "Register release clients and prove staging realm isolation"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15, R16, R17]
invariants: [C1, C2, C3]
context:
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - docs/contracts/staging-realm.md
  - docs/contracts/realm-contract-v1.md
  - docs/contracts/attempt-store-v1.md
  - references/Hexalith.Builds/ReleaseRecords.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
after: ['3.4', 7, 12, 35, 36]
refined: true
hitl: true
risk: high
---

# Register release clients and prove staging realm isolation

## Description

Platform applies the verified publication through the staging-only manager on the closed realm. The Administrator witnesses effective isolation and hands the exact configuration to final hosted qualification.

## Requirements

- **R15 — Verified input.** Platform shall match the 4.12 publication signature, `hexalith.realm-contract.v1`, selected owner declarations, issuer, tenant, callback and registration digest to the authorized realm ID and operations definitions.
- **R3 — Executor.** IF the Administrator lacks independently verified evidence of the applicable 4.20 executor controls, THEN the operator shall withhold the job.
- **R3 — Lock.** Before every mutation the executor shall verify the signed staging `realm-contract` attempt, current epoch, scope and effective fence.
- **R15 — Application.** The staging-only manager shall apply the approved contract forward to the verified seed before the consuming release attempt, preserving the working baseline and rollback set.
- **R16 — Clients.** The manager shall register the release’s distinct clients with one surface each, including PKCE McpCli and the three synthetic surfaces.
- **R15 — Readback.** The verifier shall compare actual workloads, group membership, lifecycle setting, synthetic tenant, event and refresh settings, scopes, audiences and exchange rules to the approved plan.
- **R3 — Effective access.** The observer shall establish effective denial of writes outside staging and of server, database, backup and restore authority for staging identities.
- **R3 — Refusal.** IF target, digest, grant, epoch or ownership differs, a request fails or its outcome is uncertain, THEN the executor shall stop for explicit reconciliation.
- **R17 — Synthetic identities.** Each synthetic client shall carry the synthetic flag and the one approved tenant without administrative or cross-tenant privileges.
- **R3 — Custody.** The custodian shall retain evidence of issuance, delivery restrictions, expiration, rotation ownership and revocation without retaining credential values in the receipt.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — isolation.
- Use the 4.35 handoff to run the missing release-bound operational caller. The fixture injects its own registrar. Its fresh import cannot update a realm. `RegisterClientsAsync` alone covers only four clients. Bind to the exact private HTTPS origin, disable redirects and retries, read before creation and require HTTP 201 per individual create.
- The 4.20 owner may supply independently qualified controls for this job before the full sandbox is complete. Require the dedicated staging host, allowlisted workflow and ref, verified job identity, enrolled executor signer, per-job issuance and issuer revocation with drain. No module code runs in this job. If the owner cannot supply this subset early, wait for 4.20.
- No master automation, bulk import, application access to admin APIs, overwrite, downgrade, delete or shared restore. Use a short-lived, revocable per-job authority. Verify the approved roles instead of copying fixture grants. Resolve secret placeholders through approved custody outside CI. Use explicit readback before separately authorizing any recovery from partial creation.
- Keep application access closed except separately authorized verification. No staging access for users, activation of the lifecycle exception for workloads or deployment authority follows. No server provider install, Folders enrollment or Development binding grants.

## Verification

| Case | Input | Expected result | Check |
| --- | --- | --- | --- |
| R15 | Exact signed release and accepted EventStore handoff | Verified issuer, realm ID, contract, digest, empty initial admissions and both event switches | Compare private readback with signed attempt and release |
| R16 | Approved verification identities | One class per client, full scope off, only explicitly permitted downscoped exchange, no public offline access | Compare effective policies with authorized token summaries and requester-audience denials |
| R17 | Synthetic UI, agent and service | All three flagged for one tenant, no admin or cross-tenant access, McpCli unflagged | Read effective mappers, grants and authorized claim summaries |
| R3 | Missing 4.20 controls or stale executor identity | No writer credential or mutation | Verify the issuer, dedicated host, workflow restrictions and fencing evidence for this job |
| R3 | Staging manager, staging admins and application tokens | Only authorized staging changes possible, admin API denied to apps, other realms and backup/restore inaccessible | Inspect effective grants and approved non-mutating authorization evidence |
| R3 | Conflict, lost response, stale epoch or changed callback | Earlier changes accounted for, no blind replay or subsequent creation | Reconcile signed attempt, request receipts and independent readback |
| R3 | End of job | Temporary authority retired, restricted credential references only | Review issuer and custodian receipts |

Verify: Match the executor’s signed attempt and the staging manager’s operations to the independently observed realm and client policy. Confirm that production, master and other realms are unchanged. Retain the isolation packet for 4.19.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Decisions — [Staging realm sequence](../staging-sequence.md#story-419-staging-realm)
- Preparation and registration — [staging-realm.md](../../../../../docs/contracts/staging-realm.md#initial-generation-and-registration)
- Exchange policy — [realm-contract-v1.md](../../../../../docs/contracts/realm-contract-v1.md#exchange-and-session-settings)
- Attempt authority — [attempt-store-v1.md](../../../../../docs/contracts/attempt-store-v1.md#transitions)
- Independent enrollment — [ReleaseRecords.md](../../../../../references/Hexalith.Builds/ReleaseRecords.md#independent-trust-and-custody)
- Architecture, AD-6, AD-14 and AD-15 — [architecture-platform-2026-09-27.md](../../../../../_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)

## Notes

- High risk because registration on a shared identity service can expose other environments.
- Additional check — have the observer compare effective client mappings even when stored digests match. Reject stale in-flight writes after takeover until revocation and drain are proven.
- Use StagingRealmManagement.InspectAsync and ApplyNextAsync with the original 4.35 receipt, a current signed mutation revision and a live, fenced per-operation permit. See [the closed handoff](../../../../../docs/contracts/staging-realm-bootstrap.md#staging-only-application-under-438). Hosted execution remains held.
- Withhold hosted enrollment until the [4.36 owner evidence](story-obtain-the-eventstore-staging-admission-predicate-result.md#438-hosted-enrollment) matches the signed release. The staging attribute and synthetic flag alone grant no admission. The [local 4.36 tests](../local-owner-evidence-s436.md) supply no released package or live observer evidence.
