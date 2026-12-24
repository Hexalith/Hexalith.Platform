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

The Administrator supplies a current read-only assessment of the shared Keycloak target and private management path. Identity uses it for the realm handoff, exporter comparison and a separate readiness decision for Tenants Backlog 8.

### Request for the Administrator

**First choice — existing records only.** Please return a dated, authenticated, sanitized inventory for `hexalith-staging` on shared Keycloak. Include the server, providers, private access, realm ownership, issuer, callbacks and event settings below. If an existing control already excludes the exact local publisher name from every Keycloak path to Zot, cite the enforced rule and its change owner for review.

For [Tenants Backlog 8](../staging-sequence.md#tenants-backlog-8-zot-identity), attach any existing owner attestations for the isolated endpoint, clients, provider applications and separation. For each missing item name the responsible owner. A hold on Zot does not prevent delivery of the Keycloak inventory.

**If records are insufficient**, please return a separate read-only decision naming the reader, existing private HTTPS path with phishing-resistant MFA, exact server, permitted inventory fields, UTC start and end, and private evidence destination. No request until approved. This scope excludes provider consoles, registry access, sign-in tests, new access and writes.

**Reply privately** with reviewer, UTC time, scope and validity, server reference, realm disposition and ID if owned, evidence references and blockers by owner. Exclude account lists, credentials, token contents, session identifiers and raw logs.

## Requirements

- **R3 — Authority.** IF the Administrator has not approved the reader, private path, target, read set, time window and evidence destination, THEN the operator shall make no live request.
- **R34 — Inventory.** WHEN the approved reader inspects the existing installation, the operator shall record dated evidence of the server image and digest, database version, replicas, provider versions and effective event storage, export and retention settings.
- **R3 — Access.** The Administrator shall attest the private HTTPS origin, trust chain, MFA path and current public admin and master-route closure using approved records.
- **R15 — Names.** The identity owner shall compare the proposed realm name, canonical issuer, synthetic tenant and exact owned HTTPS callback with the current name and ownership records.
- **R15 — Handoff.** The operator shall classify the realm as absent, present with verified ownership, conflicting, or unconfirmed.
- **R15 — Zot readiness.** The identity owner shall issue a separate dated decision for Administrator review using only the supplied [readiness evidence](../staging-sequence.md#provisioning-decisions-in-order).
- **R15 — Incomplete evidence.** IF any required item is missing or disputed, THEN the identity owner shall record **hold** with each gap assigned to its owner.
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
| R15 | Complete Keycloak inventory but only disposable Zot evidence | Inventory delivered, Zot held | Compare each proposed binding with its owner record and list unresolved items without further access |
| R15 | Complete authenticated readiness record | Ready to request test approval only | Check every item against the owner attestations and verify no sign-in, grant or change followed |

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
