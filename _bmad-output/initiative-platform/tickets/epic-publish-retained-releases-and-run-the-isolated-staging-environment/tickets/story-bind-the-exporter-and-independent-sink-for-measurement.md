---
id: 39
type: story
title: "Bind the exporter and independent sink for measurement"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15]
invariants: [C1, C2, C3]
context:
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/administrator-review-s430-measurement-preflight.md
  - infrastructure/identity-event-exporter/preflight/README.md
  - infrastructure/identity-event-source/v3/evidence/preflight.json
  - infrastructure/identity-event-sink/evidence/preflight.json
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/execution-plan.md
after: [32, 33, 34]
refined: true
hitl: true
risk: high
---

# Bind the exporter and independent sink for measurement

## Description

Platform integrates the source, exporter, publisher and independent reader against the observed staging design. Owners supply the executable and real resource bindings for the Story 4.30 preflight.

## Requirements

- **R15 — Deliverable.** Platform shall deliver a pinned executable and exact invocation for the actual two-stream reader, effect witness, exporter, fenced checkpoint publisher and independent read-only monitor.
- **R15 — Equivalence.** The source owner shall reconcile the 4.34 inventory with the intended staging configuration and isolated source, including loaded provider identities, replicas, event coverage, retention, contention and failover limits.
- **R15 — Durability.** The storage custodian shall bind the versioned S3 Standard destination, key policy, durability contract, exact-version readback and sole conditional head writer to the intended attempt.
- **R3 — Separation.** The independent recovery observer shall document how the evidence, sink, checkpoint and decryption route remain usable without the primary failure domain.
- **R3 — Review.** The responsible owners shall submit digest-bound reports covering the twelve technical rows for one run and attempt to 4.30.
- **R3 — Refusal.** IF the command still targets a fixture, an owner proof is missing or a difference is unexplained, THEN the reviewer shall withhold the candidate for the affected scope.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — isolation.
- Use 4.31–4.33 as engineering inputs. Keep the ten historical pins intact. Require independent post-change review and Administrator disposition of 4.33 before crediting its adapter. Keep provider implementations under infrastructure.
- Owners identify actual resources and scoped permissions using approved evidence. Provisioning, spend, identity issuance or access tests require separate authorization. Never point a disposable harness at a shared service. Story 4.30 owns monitor appointment, review and freeze. Story 4.40 owns runtime proof.

## Verification

| Case | Input | Expected result | Check |
| --- | --- | --- | --- |
| R15 | Integrated command, build digest and source map | Both streams and the effect witness feed one closed frontier, with explicit exclusions | Trace real entry points and dependencies from the build to the deployment manifest |
| R3 | Named off-primary account, region, endpoint, bucket, prefix, KMS reference, retention and both store IDs | Independent placement, least privilege and exact read route documented | Check custody evidence against the resource inventory |
| R3 | Missing owner or unreviewed substitution | Named gap stays open | Compare claim coverage and report digests with preflight requirements |

Verify: A reviewer can identify the exact non-fixture command, principals, resources, observation route, budgets and cleanup owner for one proposed run. Submit a separate attempt packet to 4.30 without altering its historical draft.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Decisions — [Staging realm sequence](../staging-sequence.md#story-419-staging-realm)
- Twelve owner bindings — [administrator-review-s430-measurement-preflight.md](../administrator-review-s430-measurement-preflight.md#reconciliation-of-all-twelve-technical-bindings)
- Owner reports — [README.md](../../../../../infrastructure/identity-event-exporter/preflight/README.md#preparing-binding-evidence-and-the-appointment)
- Source proof gaps — [preflight.json](../../../../../infrastructure/identity-event-source/v3/evidence/preflight.json)
- Sink proof gaps — [preflight.json](../../../../../infrastructure/identity-event-sink/evidence/preflight.json)
- Attempt resources — [execution-plan.md](../../../../../_bmad-output/specs/spec-identity-event-capture-lag-measurement/execution-plan.md#1-bind-one-attempt-before-requesting-execution)

## Notes

- High risk because an unrepresentative source or dependent sink could hide lost identity changes.
- Additional check — have the independent observer trace access to one exact object version through the key, identity, network and DNS dependencies without relying on the primary site.
