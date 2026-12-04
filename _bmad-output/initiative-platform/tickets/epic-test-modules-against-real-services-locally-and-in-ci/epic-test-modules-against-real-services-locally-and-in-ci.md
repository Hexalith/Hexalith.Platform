---
type: "epic"
title: "Test modules against real services, locally and in CI"
parent: "initiative-platform"
covers: ["R4", "R5"]
sources: ["_bmad-output/initiative-platform/archive-v6/epics.md", "_bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md"]
after: ["epic-develop-a-module-against-its-minimum-environment"]
risk: "medium"
status: "in-progress"
---

# Test modules against real services, locally and in CI

## Description

Developers and CI provision run-owned, real-service environments through the runner: run-scoped resources with no fixed-port collisions, readiness waits, isolated data, safe attachment with finite holds and a withdrawn outcome, local retention on failure, and CI environments that always clean up with leftovers reported. Isolated tests run first without Platform, and the package-mode integration tier blocks CI. Candidate artifact-identity evidence follows in Epic 3.

## Outcome

Local and CI run ownership, candidate identity, isolation, attachment and cleanup are evidenced. Isolated tests run first.

## Requirements

- R1 (parent R4; FR-4): Provision real-service integration tests locally and in CI. A developer or automated CI workflow can provision the configured environment through Platform and execute integration tests against its real services.
- R2 (parent R5; FR-5): Keep isolated tests independent of Platform. A module developer can run isolated tests directly from the module's test project, using lightweight test doubles where needed, without starting Platform.
- R3 (AR-2): Brownfield facts to resolve:
- R4 (AR-12): (AD-5) *CI integration:
- R5 (AR-13): (AD-10) the runner alone provisions, readiness-waits, records ownership of and cleans multi-module environments. EventStore.Testing(.Integration), module and McpCli tests consume its versioned environment descriptor, and a shared AppHost path alone is not ownership. Lifecycle rules are as in FR-4.
- R6 (AR-14): Test environment descriptor and result contract* (Platform-defined, implemented in `hexalith-module`): run and owner identity, expected and loaded artifact identities, candidate revision or baseline-only label, attachment holds and withdrawn outcomes. It precedes fixture migration and any candidate or attachment evidence.
- R7 (AR-15): Runner qualification* (Builds with Platform):
- R8 (AR-16): Enforce the [candidate evidence and attachment policy v1](../../../../docs/contracts/candidate-and-attachment-policy-v1.md) in the runner and descriptor contract. A merge requires the committed result for its exact head/base pair. Each new merge or release decision needs its own run. Attachment holds default to 30 minutes and have a four-hour maximum.
- R9 (AR-25): (AD-6) *Identity realms and admission:
- R10 (AR-53): First Platform-accepted tool version* (Builds with Platform):

## Constraints

- C1 (parent C4): Platform composes owner capabilities and respects declared owner boundaries.
- C2 (parent C5): Preserve case-specific evidence requirements and distinguish preparation or local checks from acceptance.

## Done when

- Local and CI run ownership, candidate identity, isolation, attachment and cleanup are evidenced. Isolated tests run first.
- The original epic evidence and acceptance scope in the v6 breakdown are covered, with every required owner prerequisite evidenced.

## Boundaries

- Do not claim acceptance from migration status or a local check.

## References

- parent — [initiative-platform.md](../../initiative-platform.md)
- v6 breakdown — [epics.md](../../archive-v6/epics.md)
- retained evidence — [2-10](../../../implementation-artifacts/evidence/2-10)
- retained evidence — [2-11](../../../implementation-artifacts/evidence/2-11)
- retained evidence — [2-12](../../../implementation-artifacts/evidence/2-12)
- retained evidence — [2-13](../../../implementation-artifacts/evidence/2-13)
- retained evidence — [2-14](../../../implementation-artifacts/evidence/2-14)
- retained evidence — [2-14-reconcile](../../../implementation-artifacts/evidence/2-14-reconcile)
- retained evidence — [2-3](../../../implementation-artifacts/evidence/2-3)
- retained evidence — [2-4](../../../implementation-artifacts/evidence/2-4)
- retained evidence — [2-5](../../../implementation-artifacts/evidence/2-5)
- retained evidence — [2-7](../../../implementation-artifacts/evidence/2-7)
- retained evidence — [2-8](../../../implementation-artifacts/evidence/2-8)
- retained evidence — [2-9](../../../implementation-artifacts/evidence/2-9)

## Notes

- Waits on epic-develop-a-module-against-its-minimum-environment because Use the declaration-first reference workspace and readiness mechanism.
