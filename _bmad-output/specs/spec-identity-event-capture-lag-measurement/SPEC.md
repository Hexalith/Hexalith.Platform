---
id: SPEC-identity-event-capture-lag-measurement
companions:
  - execution-plan.md
  - measurement-evidence.md
  - ../../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - ../../../docs/contracts/realm-contract-v1.md
  - ../../../docs/contracts/recovery-point-v1.md
sources:
  - ../../../docs/implementation/identity-event-capture-lag-measurement-proposal.md
---

# Story 4.19 · Isolated identity-event capture-lag measurement

**Administrator review draft · 2026-12-17 · Offline only · Maximum unset**

Review the [execution plan](execution-plan.md) and [proof and decision criteria](measurement-evidence.md) together. The requested decision is whether to retain or revise this method. Execution requires a separately authorized, fully specified run. No measurement has taken place.

## Why

Platform and Administrator need evidence of how long a Keycloak access removal can remain exposed to loss if the primary environment fails. Story 4.19 supplies the isolated measurement before Story 4.9 sets a finite limit. EventStore schema construction can proceed in parallel. Local event storage and private OIDC or recovery probe timestamps cannot establish that interval.

## Capabilities

- **CAP-1**
  - **intent:** Administrator can judge whether an isolated trial represents the intended staging export path.
  - **success:** The review identifies each required source, exporter, sink, access boundary and budget. Any unbound input prevents execution.
- **CAP-2**
  - **intent:** An independent observer can account for every relevant admin and user event.
  - **success:** Each expected event matches durable contents and a persisted checkpoint. A missing older event blocks advancement even if a newer one arrives.
- **CAP-3**
  - **intent:** Platform can distinguish conservative elapsed times from observation gaps under load and interruption.
  - **success:** All five cases preserve original event age and yield reproducible intervals or explicit failures or inconclusive results.
- **CAP-4**
  - **intent:** Administrator can assess whether Story 4.9 has enough evidence to decide a maximum.
  - **success:** A reviewer can reconstruct the worst supported interval, its fault envelope, all exceptions and cleanup, or identify exactly why ratification must wait.

## Constraints

- Story 4.14 stays in progress. **Provisioning, live qualification, credential issuance and Stage 1 remain on HOLD.** All 17 access checks remain outstanding. Scaleway `fr-par` remains held, no replacement is approved and downstream gates stay closed. Preserve the [archive decision and Stage 1 prerequisites](../../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#story-414-archive-qualification).
- Only an isolated synthetic source and independently durable off-cluster sink outside the primary failure domain qualify for this slice. No real identities, shared realms, incident credentials or Story 4.14 resources.
- Under [Epic 4 entries 9 and 19](../../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/tickets.toml), only the measurement slice precedes ratification. Final staging export requires the approved bound and EventStore’s staging admission predicate.

## Non-goals

- No infrastructure work, implementation, credential handling, policy issuance, numeric compliance claim or new clock service.
- No changes to AD-26, inventory, release authority, revocation rules or promotion stops. No exporter, staging, recovery drill, currency check or story acceptance.

## Success signal

Administrator can trace a synthetic removal from request through independent proof and explain why a newer successful delivery cannot hide it. The review identifies every missing execution input and leaves Story 4.9’s decision open.

## Assumptions

- A fresh realm per attempt, bounded source rescans and versioned event and checkpoint records are proposed for review. Their availability and staging equivalence remain unverified.
- Synthetic group changes and user sessions can represent the intended workload if the owner validates event coverage and load. A continuous observer can bracket requests when source commit time is unavailable.

## Open Questions

- Which exact artifacts, source identities, event semantics, durability contract and placement evidence represent the intended path?
- Which owners, access references and finite load, fault, runtime, retention and cleanup budgets will Administrator accept for a separate attempt?
- After measurement, what loss exposure and headroom are acceptable, and who will own the monitored bound?
