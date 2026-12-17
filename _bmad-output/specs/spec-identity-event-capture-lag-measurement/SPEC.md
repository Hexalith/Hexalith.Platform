---
id: SPEC-identity-event-capture-lag-measurement
companions:
  - execution-plan.md
  - measurement-evidence.md
  - attempt-manifest.template.json
  - synthetic-evidence.json
  - verify_synthetic_evidence.py
  - ../../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - ../../../docs/contracts/realm-contract-v1.md
  - ../../../docs/contracts/recovery-point-v1.md
sources:
  - ../../../docs/implementation/identity-event-capture-lag-measurement-proposal.md
---

# Story 4.19 · Isolated identity-event capture-lag measurement

**Revised methodology for Administrator review · Offline only · Maximum unset**

Review the [execution plan](execution-plan.md), [proof and decision criteria](measurement-evidence.md), and [value-free attempt manifest](attempt-manifest.template.json) together. The requested decision concerns the method. An isolated attempt requires every manifest binding and its own authorization. The [synthetic evidence packet](synthetic-evidence.json) exercises the refusal and reconciliation rules. Its values describe fixtures. Measurement remains pending.

## Why

Platform and Administrator need evidence of how long a Keycloak access removal can remain exposed to loss if the primary environment fails. Story 4.19 supplies the isolated measurement before Story 4.9 sets a finite limit. EventStore schema construction can proceed in parallel. Local event storage and private OIDC or recovery probe timestamps cannot establish that interval.

## Capabilities

- **CAP-1**
  - **intent:** Administrator can judge whether an isolated trial represents the intended staging export path.
  - **success:** Each required binding has an accountable role, evidence requirement and refusal. The maintainer binds the actual candidate to the intended staging design and narrows claims wherever equivalence remains unproved. Any unresolved prerequisite prevents execution.
- **CAP-2**
  - **intent:** An independent observer can account for every relevant admin and user event.
  - **success:** Independent effect evidence accounts for each declared operation. Each expected event joins a closed source cut, an independently enumerated durable version and a persisted checkpoint at the common horizon. An unproved older event blocks advancement even if a newer one arrives.
- **CAP-3**
  - **intent:** Platform can distinguish conservative elapsed times from observation gaps under load and interruption.
  - **success:** All five cases preserve original event age and yield reproducible intervals or explicit failures or inconclusive results. Each claimed regime satisfies pre-registered achieved-load and fault coverage. The intended monitor reproduces cut closure and timing at its declared cadence.
- **CAP-4**
  - **intent:** Administrator can assess whether Story 4.9 has enough evidence to decide a maximum.
  - **success:** A reviewer can reconstruct the worst supported interval, its fault envelope, all exceptions and cleanup, or identify exactly why ratification must wait.

## Constraints

- Story 4.14 stays in progress. **Provisioning, live qualification, credential issuance and Stage 1 remain on HOLD.** All 17 access checks remain outstanding. Scaleway `fr-par` remains held, no replacement is approved and downstream gates stay closed. Preserve the [archive decision and Stage 1 prerequisites](../../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#story-414-archive-qualification).
- Only an isolated synthetic source and independently durable off-cluster sink outside the primary failure domain qualify for this slice. No real identities, shared realms, incident credentials or Story 4.14 resources.
- Under [Epic 4 entries 9 and 19](../../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/tickets.toml), only the measurement slice precedes ratification. Final staging export requires the approved bound and EventStore’s staging admission predicate.

## Non-goals

- This revision covers offline methodology and synthetic verification fixtures. Infrastructure, exporter deployment, credential handling, policy issuance, numeric compliance and clock service changes are outside its scope.
- No changes to AD-26, inventory, release authority, revocation rules or promotion stops. No exporter, staging, recovery drill, currency check or story acceptance.

## Success signal

Administrator can trace a synthetic removal from independent effect evidence through the common source cut and exact durable version, and reproduce the verdict from sanitized evidence. An absent exporter, source closure, staging-equivalence proof or monitor binding keeps the attempt blocked and Story 4.9’s decision open.

## Assumptions

- A fresh realm per attempt, bounded source rescans and versioned event and checkpoint records are proposed for review. Their availability and staging equivalence remain unverified.
- A group-removal fixture exercises that operation only. The identity owner must inventory the intended non-admission removal paths and bind each claimed path to the exact effect and event evidence. A continuous observer can bracket controlled requests when the effect time is unavailable. The applicability of that timing method remains a separate decision.

## Open Questions

- Which exact artifacts, source identities, event semantics, durability contract and placement evidence represent the intended path?
- Which owners, access references and finite load, fault, runtime, retention and cleanup budgets will Administrator accept for a separate attempt?
- After measurement, what loss exposure and headroom are acceptable, and who will own the monitored bound?
