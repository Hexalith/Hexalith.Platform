---
id: 29
type: story
title: "Prepare the two-stream identity-event exporter candidate offline"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: ["R3", "R15"]
context:
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/solution-design-story-4-19.md
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/attempt-manifest.template.json
  - docs/contracts/realm-contract-v1.md
  - src/Hexalith.Platform.Composition/Declarations/realm-contract.v1.json
after: []
refined: true
hitl: true
risk: medium
---

# Prepare the two-stream identity-event exporter candidate offline

## Description

Prepare one staging-intended exporter for Keycloak user and admin events and its offline evidence contract for Story 4.19. Use one Keycloak/PostgreSQL source route, one sink and fenced checkpoint protocol, and one independent read-only monitor. The appointed owners review the parity matrix and evidence within their respective authority.

## Requirements

- **R15 — Baseline** — The exporter owner shall retain a versioned, value-free staging export baseline and isolated settings bound to the exact candidate.
- **R15 — Source coverage** — WHEN the producer fence seals a horizon, the source reader shall expose both event streams through that horizon with stable keys.
- **R15 — Unproved coverage** — IF a cut lacks effect evidence or event coverage, THEN the monitor shall withhold frontier advancement.
- **R15 — Exact replay** — WHEN advancing the head, the checkpoint publisher shall bind the authoritative generation to independently readable exact event versions.
- **R3 — Isolation** — The offline test harness shall use synthetic identities and disposable local fixtures.

## Confirmed offline build inputs

The Administrator approved offline preparation on 2026-12-17. **Proposed assignee** is Platform maintainer `@jpiquot`, responsible for exporter delivery, the versioned baseline, the parity matrix and unresolved bindings.

The Administrator, the sole project contributor, took the source, identity policy and custody roles. Offline checks can exercise the read-only monitor with synthetic fixtures. The independent monitor appointment remains pending for isolated-run preflight.

| Owner | Appointment | Responsibility for the candidate |
| --- | --- | --- |
| Shared Keycloak/PostgreSQL operator | Administrator | Sign the provider path and the transaction and producer coverage contract for the retained reader and realm generation barrier, including delayed and error paths. Record known coverage gaps. |
| Identity policy and effect-evidence owner | Administrator | Sign the covered non-admission outcomes and event mapping for ordinary synthetic group removal, its reversal and login/logout. Confirm the source of authoritative effect evidence and the correlation rule. |
| Storage and key custodian | Administrator | Review the custody contract and plan independent read/decrypt. The proposed service is a dedicated, versioned Amazon S3 general-purpose bucket with conditional creation and an epoch-checked head update in independently administered off-primary scope. |
| Independent read-only monitor owner | Pending for isolated-run preflight | Own the independent rolling verdict and hold neither exporter nor checkpoint publication authority. |

The Administrator confirmed the image digests, v1 realm declaration, retained-reader/generation-barrier source, proposed versioned S3 checkpoint protocol and independent rolling monitor as offline candidate inputs.

| Baseline input | Exact repository pin | Status |
| --- | --- | --- |
| Keycloak image | `quay.io/keycloak/keycloak@sha256:82a77884f3af238beab1e7afd63b5f530e1b5c0590bd7aa60b40a40463e29b2c` | Historical Story 4.1 input confirmed for offline preparation. |
| PostgreSQL image | `docker.io/library/postgres@sha256:86d2fe3ed4d43250d2865b551fca46478361c4cd7e359939ad6e8663be274f3a` | Historical Story 4.1 input confirmed for offline preparation. |
| Offline realm declaration | `hexalith.realm-contract.v1`, SHA-256 `cc2a6aac8c62760e1e12909ecb0e089dc4a5ad80d83624c0fbc42368b42832ea` | Repository input with user events, admin events and admin details enabled. |

## Evidence produced during the offline build

Render the isolated settings from the pinned declaration. Record the intended release and contract revision, loaded provider, database settings and shared-server contention model. Include the event filters and retention, payload projection, reader cut semantics, queue/batch/retry settings, sink and checkpoint protocols, proposed placement and monitor cadence in the versioned staging baseline. Bind the exporter revision and artifact digest to that baseline and retain the reviewed parity matrix with excluded regimes. Supply the selected service’s persistence contract and the independent read/decrypt plan through acceptance check 4.

The custodian supplies the actual sink account, region, principals, key custody and service evidence for the later attempt manifest. Any isolated run requires an appointed independent read-only monitor owner, all exact attempt bindings, and separate Administrator authorization over the frozen manifest.

## Offline acceptance checks

1. Retain the source revision, build and artifact digests, rendered value-free baseline and isolated settings, and a reviewed parity matrix with excluded regimes. Mark the candidate as unqualified for staging.
2. Exercise ordinary group removal, its reversal and login/logout through the same source/exporter interfaces intended for staging. Show independent effect receipts and stable joins. Refuse an unwitnessed reversal, unresolved timeout, missing mandatory event or ambiguous key.
3. Demonstrate both streams closing at one horizon during writes and during a quiet interval. Cover equal timestamps across pages, a delayed producer, retention loss and reset. Show an older pending removal blocking a newer login.
4. Verify create-only exact versions, independent inventory and readback, and fenced checkpoint recovery with the exporter cache discarded. Cover lost event and head acknowledgements, restart before commit, after commit before checkpoint and after checkpoint, stale writers, wrong versions and unexplained objects. Supply the selected service's persistence contract and the independent read/decrypt test plan for later authorization.
5. Produce sanitized evidence sufficient to replay `E = D = C`, compare the monitor’s rolling verdict and preserve age through restart and observation gaps. The fixture verifier must retain its refusal behavior. Leave attempt readiness false, the maximum unset, and every Story 4.14 and downstream gate held.

## Invariants & boundaries

- Acceptance uses offline components and synthetic fixtures. Live realms, shared infrastructure, Story 4.14 resources, and incident or recovery credentials are outside scope. Keep provider adapters at the infrastructure boundary and Platform composition declarative.
- Any isolated run requires separate Administrator authorization over the exact frozen manifest digest after all required attempt bindings are supplied. Provider, deployment, representative load and primary-loss proof belong to that later attempt. Keep `ratifiedMaximumMs` at `null`.
- Story 4.14 stays in progress. Provisioning, live qualification, credential issuance and Stage 1 stay on **HOLD**. All [17 access checks](../../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json) remain outstanding. Scaleway `fr-par` stays on **HOLD** with no replacement approved. All downstream gates stay closed.
- The separately authorized isolated export measurement supplies input to Story 4.9 before ratification. Final Story 4.19 qualification retains its existing board dependencies on Story 3.4 local realm generation and Story 4.9 ratification, and requires EventStore’s staging admission predicate with its tenant-lifecycle clause. Story 4.9 still requires EventStore 3.19’s canonical profile, passing exact-subject qualification CI and maintainer PR/release approval.

## References

- Parent requirements — [Epic 4](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Approved scope and owner inputs — [Story 4.19 solution design](../../../../specs/spec-identity-event-capture-lag-measurement/solution-design-story-4-19.md#administrator-decision)
- Offline acceptance — [Smallest implementation ticket](../../../../specs/spec-identity-event-capture-lag-measurement/solution-design-story-4-19.md#smallest-implementation-ticket)
- Baseline evidence — [Story 4.1 historical inventory](../../../../implementation-artifacts/evidence/epic-4/4-1/20261130t1955z-hop2-preparation/live-inventory.json), [realm contract v1](../../../../../docs/contracts/realm-contract-v1.md) and [v1 realm declaration](../../../../../src/Hexalith.Platform.Composition/Declarations/realm-contract.v1.json)
- Qualification dependencies and holds — [Epic 4 staging sequence](../staging-sequence.md#dependencies-that-need-more-than-a-board-status)
- Attempt refusal conditions — [Story 4.19 manifest template](../../../../specs/spec-identity-event-capture-lag-measurement/attempt-manifest.template.json)

## Notes

- Decision: The Administrator authorized offline preparation with the independent monitor owner appointment deferred to isolated-run preflight.
- Proposed risk is medium. A missed event or false checkpoint advance could invalidate later capture-lag evidence.
