---
id: 34
type: story
title: "Inventory the existing Keycloak server for staging"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15, R34]
invariants: [C1, C2, C3]
context:
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - docs/contracts/staging-realm.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-close-public-admin-exposure-and-anonymous-registry-reads-plan.md
  - infrastructure/identity-event-source/README.md
after: [2]
refined: true
hitl: true
risk: high
---

# Inventory the existing Keycloak server for staging

## Description

The Administrator supplies a current read-only assessment of the exact shared target and its private management path. Identity uses it for the realm handoff and exporter comparison.

### Request for the Administrator

Please supply a dated, sanitized readback from the existing private administration path or approve a named operator to collect it. Identify the target, scope, validity window and private evidence location. Limit the read to server and provider inventory, the proposed realm’s existence and ownership, issuer and callback ownership, access controls, and event storage and retention settings. Return only evidence references and findings. Exclude user lists, secrets, tokens and raw event contents. No writes or new access are requested.

## Requirements

- **R3 — Authority.** IF the Administrator has not approved the reader, private path, target, read set, time window and evidence destination, THEN the operator shall make no live request.
- **R34 — Inventory.** WHEN the approved reader inspects the existing installation, the operator shall record dated evidence of the server image and digest, database version, replicas, provider versions and effective event storage, export and retention settings.
- **R3 — Access.** The Administrator shall attest the private HTTPS origin, trust chain, MFA path and current public admin and master-route closure using approved records.
- **R15 — Names.** The identity owner shall compare the proposed realm name, canonical issuer, synthetic tenant and exact owned HTTPS callback with the current name and ownership records.
- **R15 — Handoff.** The operator shall classify the realm as absent, present with verified ownership, conflicting, or unconfirmed.
- **R34 — Compatibility.** The maintainer shall report whether the loaded requester-audience provider, exchange policies, bootstrap route and private registrar path support the intended contract.
- **R3 — Stop.** IF any required server change, disputed name or unknown permission remains, THEN the maintainer shall identify its owner as a blocker to provisioning.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — isolation.
- Use existing authorized views or Administrator-supplied exports. No new credential, realm, user, client, provider, restart, cluster access grant or public probe campaign. Keep infrastructure details private and retain sanitized references.
- Compare the issuer with the canonical HTTPS `/realms/staging` or `/realms/<name>-staging` form. Check the private HTTPS origin separately from the issuer. Treat the local image, historical hostnames and disposable realm as comparison inputs only. Missing evidence permits a documented hold, never inferred absence.

## Verification

| Case | Input | Expected result | Check |
| --- | --- | --- | --- |
| R34 | Approved current inventory | Timestamp, source, versions, drift and issuer ownership documented | Compare owner readback with the 4.2 private access record and source fixture pins |
| R3 | No approval or insufficient visibility | No out-of-scope requests, target stays unconfirmed | Review request log and authorization |
| R15 | Existing realm or missing provider | Named hold or separately scoped handoff, zero changes | Compare realm ID, provider list and before/after change records |

Verify: The Administrator can trace the realm lookup and provider findings to current private records and account for every read. Deliver the signed or otherwise authenticated inventory to Stories 4.35 and 4.39.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Decisions — [Staging realm sequence](../staging-sequence.md#story-419-staging-realm)
- Target inputs — [staging-realm.md](../../../../../docs/contracts/staging-realm.md#inputs-and-ownership)
- Architecture, AD-6 and Release tiers — [architecture-platform-2026-09-27.md](../../../../../_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)
- Historical access evidence — [story-close-public-admin-exposure-and-anonymous-registry-reads-plan.md](story-close-public-admin-exposure-and-anonymous-registry-reads-plan.md)
- Source version reconciliation — [README.md](../../../../../infrastructure/identity-event-source/README.md)

## Notes

- High risk because a stale origin could direct staging management to the wrong realm.
- Additional check — have another reviewer compare the private TLS origin with the issuer origin and explain any difference.
