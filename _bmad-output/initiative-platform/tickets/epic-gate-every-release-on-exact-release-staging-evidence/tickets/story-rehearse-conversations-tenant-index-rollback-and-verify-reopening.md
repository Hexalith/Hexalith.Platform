---
id: 12
type: story
title: "Rehearse Conversations tenant-index rollback and verify reopening"
parent: epic-gate-every-release-on-exact-release-staging-evidence
covers: [R1, R2, R7, R8]
after: [6]
refined: false
hitl: true
risk: high
---

# Rehearse Conversations tenant-index rollback and verify reopening

## Description

Platform proves that Conversations list traffic stays fenced through rollback and roll-forward, then reopens only scopes with verified recovery. A Platform operator signs the staging rehearsal receipt and records the reopen decision.

## Requirements

- **R7 — Fence reads:** WHEN preparing to deploy the rollback binary, Platform shall block `conversation-list` at public ingress, the EventStore gateway, and the domain endpoint.
- **R2 — Hold deliveries:** WHILE the rollback binary can run, Platform shall durably hold tenant-event and projection deliveries that could write affected indexes.
- **R2 — Fence writers:** WHILE the rollback binary can run, Platform shall block its projection dispatch, retry, reconcile, rebuild, and background writers.
- **R2 — Resume writes:** WHEN no rollback replica remains eligible to run, Platform shall resume held deliveries through compatible replicas without loss or double application.
- **R8 — Retain containment:** WHEN roll-forward completes, Platform shall retain read fencing for missing, legacy, rollback-provisioned, and suspect indexes.
- **R8 — Unproven scoping:** IF any affected scope remains unverified without proven tenant-scoped fencing at every read surface, THEN Platform shall retain whole-route fencing.
- **R7 — Signed rehearsal:** WHEN the rehearsal concludes, the Platform operator shall sign a protected receipt binding observed results to the rehearsed environment and builds.
- **R1 — Reopen verified scopes:** WHEN the rehearsal and all five recovery gates pass for a scope, Platform shall reopen only that verified scope.
- **R1 — Reapply containment:** IF reopening reveals a parity mismatch, unaccounted delivery, false freshness, or uncertain provenance, THEN Platform shall immediately restore the read fence.

## Invariants & Boundaries

- EventStore streams remain authoritative. Do not repair or seed production indexes manually, rewind history, or replay external effects.
- EventStore owns the coverage authority and source capture. Conversations Projection owns replay, epoch cutover, and catch-up. Platform consumes their receipts and owns deployed fencing, rollback, and reopening.
- A rehearsal pass establishes containment, not recovery. An unqualified binary pair must not be treated as eligible for automatic rollback.

## Verification

Use the isolated synthetic Dapr/Redis topology and the five rehearsal steps in the Conversations 16.4 migration plan. Use `a84aa527367058d23d962061913a357bdf79d9ae` and `08cf8cd4e80403e8486ff30b39e30fcc8864c4eb` with the same logical Redis keyspace across binary swaps within each arm.

Probe `GET /api/v1/conversations`, gateway `POST /api/v1/queries/submit`, and domain `POST /query`. Confirm that in-flight reads drain and cached list results are purged before the older binary starts. Verify pub/sub and in-process workers independently from Dapr invocation policy.

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R7 — Hazard control | Isolated rollback and roll-forward after index loss or delayed first tenant delivery | Persisted suspect `Ready(empty)` and false `Current` can be observed in the unfenced control only | Match private list probes to authoritative history and Redis state |
| R2, R7 — Fenced rollback | First and duplicate tenant deliveries, projection writes, binary overlap, app and sidecar restarts | Zero affected `Current` replies at all three surfaces, zero unsafe Redis writes, zero acknowledged drops | Correlate route probes, durable delivery accounting, and before/after Redis keys and ETags |
| R2, R8 — Fenced roll-forward | No rollback replicas remain. Include missing, legacy, rollback-provisioned, suspect, and healthy peer scopes | Held work drains without loss or double application. Affected scopes stay fenced, including persisted suspect `Ready(empty)` | Repeat probes after restart and confirm peer ETag and reads stay unchanged when tenant-scoped fencing is used |
| R7 — Receipt | Exact rehearsal inputs and outcomes | Signed record binds build and image identities, Dapr/Redis configuration, effective fence matrix, probes, delivery accounting, and persisted-state comparisons | Verify signature, subject, and result. Exclude credentials and conversation content |
| R1 — Reopen and verify | Signed rehearsal plus Gates 1–5 for the exact tenant and serving generation | All reopened surfaces match verified list parity. Cross-tenant reads remain forbidden. A failed probe restores the fence | Compare deployed paginated results and Redis state with owner receipts, then probe public ingress, gateway, and domain |

Verify: Review the signed exact-build Dapr/Redis rehearsal receipt and verify the reopen decision against all five Conversations 16.4 recovery gates and the post-reopen probes.

## References

- parent — `_bmad-output/initiative-platform/tickets/epic-gate-every-release-on-exact-release-staging-evidence/epic-gate-every-release-on-exact-release-staging-evidence.md`, Requirements and Decision
- staging execution — [Platform 5.6, Run exact-release staging E2E](tickets.toml#L62)
- rollback evidence — [Platform 5.8, Rehearse the rollback set](tickets.toml#L87)
- owner contract — [Conversations 16.4 migration plan](https://github.com/Hexalith/Hexalith.Conversations/blob/d60611fc7e8d1e0493e269763d3a62f2ba12dea3/_bmad-output/initiative-conversations/tickets/epic-operational-projection-correctness-and-recovery/migration-plan-story-16-4-tenant-index-recovery/migration-plan-story-16-4-tenant-index-recovery.md), Gates 1–5, rollback rehearsal, and OQ-2

## Notes

- Open question: Before rehearsal, Platform records the protected receipt location, post-cutover soak duration, and whether tenant-scoped read fencing can be proved at every hop. Keep the whole-route read fence if it cannot.
- High risk because a false `Current(empty)` can hide retained conversations. Extra check: submit a valid signed receipt from a different build or tenant and confirm reopening is refused.
