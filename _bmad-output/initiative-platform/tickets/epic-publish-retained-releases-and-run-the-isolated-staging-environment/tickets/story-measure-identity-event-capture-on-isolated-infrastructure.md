---
id: 40
type: story
title: "Measure identity event capture on isolated infrastructure"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15]
invariants: [C1, C2, C3]
context:
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - infrastructure/identity-event-exporter/preflight/README.md
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/execution-plan.md
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/measurement-evidence.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/administrator-review-s430-measurement-preflight.md
after: [30, 39]
refined: true
hitl: true
risk: high
---

# Measure identity event capture on isolated infrastructure

## Description

After a separate Administrator authorization, the operator runs the frozen Story 4.30 candidate on isolated infrastructure. An independent monitor supplies the durable readback and timing evidence for Story 4.9.

## Requirements

- **R3 — Authorization.** IF the accepted 4.30 packet, signed independent appointment, verified freeze or separate valid Administrator execution authorization is missing or changed, THEN the operator shall refuse the run.
- **R3 — Isolation.** The operator shall verify the loaded configuration, rights, clocks and clean baseline of a fresh isolated synthetic realm and dedicated off-primary destination before timed traffic.
- **R15 — Coverage.** The operator shall exercise admin and user events under the approved normal, backlog, retry, restart and unavailable cases at the declared load and rolling cadence.
- **R15 — Closure.** At each cut the independent monitor shall reconcile the expected effects and source events with exact durable versions and checkpoint membership through the same horizon.
- **R15 — Timing.** The monitor shall report conservative upper intervals from authoritative effect to independently verified capture including clock uncertainty and original pending age.
- **R15 — Gaps.** IF evidence is incomplete or observation unavailable, THEN the monitor shall withhold a passing verdict for that interval.
- **R3 — Abort.** IF scope drifts, isolation or proof is lost unexpectedly, sensitive output appears or a budget expires, THEN the operator shall stop traffic immediately.
- **R3 — Closeout.** On every exit the cleanup owner shall account for disposal or verified expiry of all copies and revocation of access.
- **R15 — Handoff.** Platform shall deliver the complete attempt history and supported worst intervals by regime to 4.9 for a separate decision.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — isolation.
- Use only `hx419-<run>-<attempt>` and its own scoped resources. No shared Keycloak, staging realm, production data, incident credentials or 4.14 infrastructure. Faults affect only run-owned processes and connections. No primary outage. Require separately authorized isolated read/decrypt evidence before claiming survival of primary loss.
- Independent readback includes contents, durability receipts, exact versions and a complete checkpoint. Label any pre-submit timing separately. No percentile, synthetic run or trial deadline sets policy. Never overwrite failed, inconclusive or unexercised results.
- On abort end all injections, preserve the failure and attempt bounded reconciliation only within scope. Reserve time for independent disposal checks. Stop new traffic at the declared cutoff for an intentional gap. Require a proven cut before resuming.

## Verification

| Case | Input | Expected result | Check |
| --- | --- | --- | --- |
| R3 | Expired authorization or changed pin | No execution | Independently rehash and compare scope before access |
| R15 | Both streams under five regimes | Complete rolling sets and bounded intervals, or explicit failure with original ages | Reconstruct the worst interval and earliest unproven effect from sanitized receipts |
| R15 | Older gap, restart or unavailable observation | No false frontier, zero lag or age reset | Compare the independent monitor timeline with source and version inventory |
| R3 | Completion or abort | Verified cleanup and access closure, residue escalated | Reconcile inventory including provider versions, logs and keys |

Verify: An independent reviewer reproduces the worst supported interval, its event, workload and fault envelope and all exceptions from retained evidence. Missing required coverage or closeout prevents ratification.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Decisions — [Staging realm sequence](../staging-sequence.md#story-419-staging-realm)
- Freeze and independent rehash — [README.md](../../../../../infrastructure/identity-event-exporter/preflight/README.md#freezing-and-rehashing-a-complete-manifest)
- Authorized cases and disposal — [execution-plan.md](../../../../../_bmad-output/specs/spec-identity-event-capture-lag-measurement/execution-plan.md#3-exercise-both-streams)
- Decision packet — [measurement-evidence.md](../../../../../_bmad-output/specs/spec-identity-event-capture-lag-measurement/measurement-evidence.md#story-49-review-packet)
- Authorization order — [administrator-review-s430-measurement-preflight.md](../administrator-review-s430-measurement-preflight.md#remaining-decisions-in-order)

## Notes

- High risk because a false maximum could conceal a missed removal during recovery.
- Additional check — compare the independent monitor’s unavailable verdict with a later successful drain and verify the earlier gap remains visible.
