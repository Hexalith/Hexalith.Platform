---
id: 30
type: story
title: "Prepare the isolated identity-event measurement preflight offline"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: ["R3", "R15"]
invariants: ["C1", "C2", "C3"]
context:
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/attempt-manifest.template.json
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/execution-plan.md
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/measurement-evidence.md
  - infrastructure/identity-event-exporter/README.md
after: [29]
refined: true
hitl: true
risk: high
---

# Prepare the isolated identity-event measurement preflight offline

## Description

Assemble one offline preflight packet for Story 4.19 using the accepted Story 4.29 candidate. The Administrator appoints the independent read-only monitor owner, the named owners supply evidence, and the Platform maintainer prepares an exact manifest for review.

## Requirements

- **R3 — Independent appointment.** The Administrator shall record a named read-only monitor owner independent of the exporter and checkpoint publisher.
- **R15 — Source integration.** The source owner shall provide digest-bound Keycloak/PostgreSQL integration evidence for every claimed producer path.
- **R15 — Sink integration.** The sink owner shall provide digest-bound S3 adapter evidence for exact-version delivery and fenced checkpoint publication.
- **R15 — Binding evidence.** The Platform maintainer shall record an accountable owner, exact value-free binding and immutable evidence references for each required technical binding.
- **R3 — Missing proof.** IF a required binding lacks current owner-backed evidence, THEN the Platform maintainer shall withhold the frozen packet.
- **R3 — Gap record.** WHEN withholding the packet, the Platform maintainer shall record each unresolved binding with its responsible role.
- **R3 — Freeze.** WHEN every technical binding passes review, the Platform maintainer shall freeze the exact manifest bytes with detached authorization unset.
- **R3 — Review digest.** WHEN freezing the manifest, the Platform maintainer shall record the digest of the frozen bytes.
- **R3 — Changed input.** IF a frozen manifest or bound input changes, THEN the Platform maintainer shall return the packet for review.

## Owner evidence before freeze

Use the [attempt manifest](../../../../specs/spec-identity-event-capture-lag-measurement/attempt-manifest.template.json) as the checklist. The Administrator holds the source, identity policy and custody roles from Story 4.29. The independent monitor appointment is pending. Name the accountable person and scoped principal for each role in the packet, with immutable references and digests for their evidence.

| Manifest binding | Owner and required evidence |
| --- | --- |
| Attempt identity | **Platform maintainer.** Unique run and attempt IDs, named operator, observer and cleanup principals, command and tool digests, and an independent destination for sanitized evidence. |
| Isolated source | **Keycloak/PostgreSQL operator (Administrator).** Pin the isolated instance, issuer, realm, server and DB images, provider and hook artifacts, effective settings, topology, retention and inventory. Bind expected identities on every replica and describe PostgreSQL contention and failover assumptions. |
| Exporter and staging equivalence | **Platform exporter owner with staging workload owner.** Bind the integrated candidate revision and executable digest to the versioned, value-free staging baseline and isolated settings. Review filtering, paging, queue, batch, retry and replay settings, along with parity gaps and excluded regimes. |
| Independent effect coverage | **Identity policy and effect-evidence owner (Administrator) with source owner.** Sign the covered non-admission paths, authoritative commit, rollback and no-effect witness, unambiguous correlation and canonical outcome-to-event mapping, including error and secondary event multiplicities. |
| Common cut | **Keycloak/PostgreSQL operator (Administrator).** Deliver pre-effect generation enrollment for removal, witnessed re-add, login and logout, a retained JPA reader keyed by native event IDs, and a separate authoritative effect read path. Supply offline integration evidence and pin the closed baseline, epoch, both streams and cursors. Cover request continuations, tied pages, pending and late writers, asynchronous and error transactions, concurrent commits, quiet and empty cuts, reset and retention loss. Identify unproved paths and withhold any claim that depends on them. |
| Checkpoint lineage | **Platform exporter owner with checkpoint publisher owner.** Bind immutable generations to their predecessor, cut and exact record versions. Supply offline tests for event/head acknowledgement loss, restart with empty local state, stale writers, wrong versions and takeover through the same fenced head update. |
| Durable inventory | **Sink and checkpoint service owners with storage/key custodian (Administrator).** Deliver the provider adapter for a dedicated versioned S3 general-purpose bucket using S3 Standard and scoped SSE-KMS. Pin account, region, endpoint, bucket, prefix, key policy and retention. Supply the documented durable commit and receipt contract, checksum-bound conditional creates, exact-version readback, paginated version/delete-marker inventory, and epoch/predecessor head CAS using the observed ETag. Cover conditional conflicts and uncertain writes in offline tests. |
| Failure-domain independence | **Independent recovery observer with storage/key custodian.** Supply the placement and dependency map for the sink, checkpoint, monitor, identity, administration, DNS, routes, TLS and keys. Bind the independent access and exact-version read/decrypt route and the isolated primary-loss proof procedure. |
| Access scope | **Access owner with source and sink owners.** Bind principals, value-free credential references, resource and operation limits, expiry and cleanup rights. Separate object creation, sole head publication and read-only observation. Review policy evidence and negative checks for cross-realm and cross-prefix access, exporter deletion and observer mutation. |
| Workload and faults | **Staging workload and fault owners.** Supply staging workload and contention evidence, achieved-load bands, backlog, required paths, fault points and repetitions for normal, backlog, retry, restart and unavailable cases. Bind UTC start and hard stop, finite resource, setup, case, catch-up and teardown limits, and timeout, rerun and coverage rules. |
| Monitor and clock | **Appointed independent read-only monitor owner.** Pin the monitor artifact and verdict boundary, rolling cadence, authoritative effect timing and separately labelled pre-submit mode. Supply trusted clock and uncertainty evidence, original-age continuity, discontinuity and unavailable verdict cases, and replay of source set, durable versions and checkpoint membership (`E = D = C`). |
| Disposal and evidence | **Cleanup owner and evidence custodian.** Bind allowed synthetic fields, all expected copies and versions, compatible retention and access expiry, and sanitized evidence retention and replay. Supply the independent procedure for verifying deletion or expiry and access revocation. Collect those receipts during authorized closeout. |

Use existing owner evidence and disposable offline integration checks for preflight. Record deployment and provider proof to collect in the separately authorized attempt, including loaded identities, effective access, actual service receipts and version readback, representative rolling-load results and independent read/decrypt after isolated primary loss. Carry the limits of the evidence into the review packet.

## Invariants & Boundaries

- Binding constraints — C1 (module ownership), C2 (evidence scope), C3 (non-functional guarantees).
- Use synthetic fixtures and value-free evidence. Keep provider adapters under infrastructure and Platform composition declarative. Exclude hosted or shared services, shared realms, real identities, incident or recovery credentials, and Story 4.14 resources.
- Keep `runReady=false` and `ratifiedMaximumMs=null`. Submit the digest for review with the authorization row unset. Any execution requires a separate Administrator decision bound to the exact digest, principals, actions, resources, faults and validity window.
- Story 4.14 remains in progress. Provisioning, live qualification, credential issuance, Stage 1 and Scaleway `fr-par` remain on **HOLD**. All [17 access checks](../../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json) remain outstanding. Replacement approval remains absent and all downstream gates stay closed.
- A separately authorized isolated measurement can supply evidence to Story 4.9 before ratification. Preserve Story 4.9’s canonical EventStore 3.19 profile, passing exact-subject qualification CI and maintainer PR/release approval.
- Final Story 4.19 staging qualification requires Story 3.4 realm generation, Story 4.9’s ratified bound and EventStore’s admission predicate. Its tenant-lifecycle clause uses a staging-only realm-contract value and a module-declared critical flow. The clause requires synthetic-admission group membership for marked run-scoped tenant creation. Subsequent operations and cleanup require EventStore-attested creation naming the same synthetic actor, including an attested original actor for a chained or asynchronous step. A marker alone grants no admission. The production validator rejects the clause.

## Verification

| Input | Expected result | Check |
| --- | --- | --- |
| Named monitor and scoped permissions | Recorded appointment with read-only observation and no exporter or checkpoint publication authority | Review the appointment and permissions matrix. |
| Missing owner, missing integration evidence or unresolved coverage | Draft with the named gap and responsible owner | Remove one required item and verify that freeze is withheld. |
| Reviewed provider evidence with declared limits | Exact source, exporter, sink and observer identities resolve to the reviewed artifacts, settings and offline results | Trace each technical binding to its evidence and later isolated checks. |
| Complete reviewed manifest | Exact frozen bytes reproduce the digest. The detached row is unset, readiness is false, the maximum is null and all holds are intact. | Independently rehash the packet and compare its state with the template and Story 4.14 records. |
| Changed manifest or evidence | Fresh review required | Change one pinned input and verify the previous review no longer applies. |

Verify: A reviewer can account for all twelve technical bindings and distinguish available offline evidence from proof still due during the authorized isolated attempt.

## References

- Parent requirements — [Epic 4](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Candidate evidence — [Story 4.29 offline acceptance](story-prepare-the-two-stream-identity-event-exporter-candidate-offline.md#offline-acceptance-checks)
- Provider handoffs — [Exporter README](../../../../../infrastructure/identity-event-exporter/README.md#source-owner-handoff)
- Manifest and review — [Story 4.19 execution plan](../../../../specs/spec-identity-event-capture-lag-measurement/execution-plan.md#1-bind-one-attempt-before-requesting-execution)
- Gate ordering — [Epic 4 staging sequence](../staging-sequence.md#dependencies-that-need-more-than-a-board-status)
- Tenant-lifecycle admission — [Platform architecture, AD-6 Synthetic identities](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)

## Notes

- Proposed risk is high because accepting an unproved binding could authorize a misleading measurement. As an additional review check, reconcile the draft evidence destination with the placement map for dependencies on the disposable primary.
