---
id: 36
type: story
title: "Obtain the EventStore staging admission predicate"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15, R16, R33]
invariants: [C1, C2, C3]
context:
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - _bmad-output/initiative-platform/sequencing.md
  - _bmad-output/initiative-platform/deferred-work.md
  - checks/reference/registry.json
  - docs/contracts/staging-realm.md
after: []
refined: true
hitl: true
risk: high
---

# Obtain the EventStore staging admission predicate

## Description

EventStore supplies a released admission predicate and owner evidence for the staging lifecycle clause. Tenants and Platform confirm the critical flow for publication and hosted enrollment.

## Requirements

- **R33 — Owner delivery.** EventStore shall supply a versioned gateway package, claim semantics including `eventstore:synthetic`, configuration contract and exact-revision qualification evidence.
- **R15 — Ordinary admission.** The gateway shall require the relevant human group or a standing synthetic group grant limited to the configured synthetic tenant outside the lifecycle exception.
- **R15 — Creation.** WHEN the staging-only contract value enables a module-declared lifecycle flow, EventStore shall require a synthetic client, a synthetic-admission group member and the immutable exclusion marker on the run-scoped creation command.
- **R15 — Continuity.** EventStore shall restrict subsequent operations and cleanup to the same actor named in the tenant’s attested creation, using the attested original actor for chained or asynchronous steps.
- **R16 — Denials.** IF only a flag or marker is present, the flow is undeclared, the marker changes or a later step lacks matching creation evidence, THEN the gateway shall refuse the exception.
- **R3 — Production.** The production validator shall reject the staging lifecycle clause.
- **R33 — Intake.** Platform shall record the accepted owner revision, package identity, evidence and Tenants-approved flow mapping for the suites and hosted enrollment.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — isolation.
- Track the dependency here. EventStore owns the predicate, attestation and projection. Tenants owns the aggregate and the operator-only fixed synthetic tenant task. Platform binds owner releases. No substitute Platform policy or elevated synthetic token.
- Before the first asynchronous cross-module step, require the owner’s live admission projection from admin events with declared staleness and fail-closed handling of unavailable, stale, revoked or restored state until rebuilt. Record unsupported flows as blocked.

## Verification

| Case | Input | Expected result | Check |
| --- | --- | --- | --- |
| R15 | Authorized synthetic actor, staging setting and declared flow | Marked creation, same-actor use and cleanup allowed under normal authorization | Review exact gateway and Tenants results including original actor |
| R16 | Flag alone, other actor, other tenant, missing grant, missing attestation or disabled clause | Refused with no tenant change | Compare negative owner cases and state readback |
| R3 | Production configuration or creation attempt | Invalid configuration rejected and production creation denied | Inspect owner validator and gateway receipts |
| R33 | Different release from evidence | No intake | Match release digest and source revision |

Verify: Have EventStore and Tenants trace one allowed lifecycle and a denied different-actor cleanup through the released gateway. Link the owner evidence to 4.37 and 4.38. Hosted verification remains due in 4.19.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Decisions — [Staging realm sequence](../staging-sequence.md#story-419-staging-realm)
- Architecture, AD-6, Synthetic identities and First shared versions — [architecture-platform-2026-09-27.md](../../../../../_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)
- Cross-module delivery order — [sequencing.md](../../../../../_bmad-output/initiative-platform/sequencing.md)
- Synthetic claim owner, Story 3.5 — [deferred-work.md](../../../../../_bmad-output/initiative-platform/deferred-work.md)
- Blocked tenant-management flow — [registry.json](../../../../../checks/reference/registry.json)
- Staging lifecycle setting — [staging-realm.md](../../../../../docs/contracts/staging-realm.md#initial-generation-and-registration)

## Notes

- High risk because a flag interpreted as authorization could cross tenant boundaries.
- Additional check — verify that replay of a previously valid chain after synthetic group removal cannot authorize another operation.
