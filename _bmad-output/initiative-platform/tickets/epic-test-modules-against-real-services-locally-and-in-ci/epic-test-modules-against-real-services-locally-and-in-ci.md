---
type: "epic"
title: "Test modules against real services, locally and in CI"
parent: "initiative-platform"
covers: ["R4", "R5"]
sources: ["_bmad-output/initiative-platform/archive-v6/epics.md", "_bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md"]
after: ["epic-develop-a-module-against-its-minimum-environment"]
risk: "medium"
status: "done"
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

### Product Owner validation · 2026-12-27

- Decision: 2026-12-27. The owner confirmed closure as **accepted with open items for the Parties reference composition** (`accepted-with-open-items`), with CI tracked separately.

The [retrospective](epic-test-modules-against-real-services-locally-and-in-ci-retrospective.md#epic-summary) maps all 14 stories to R1–R10 and their evidence. [Story 2.10](tickets/story-qualify-the-runner-lifecycle-on-the-reference-composition-plan.md#product-owner-reconciliation) is now done under the [December 26 decision](tickets/story-qualify-the-runner-lifecycle-on-the-reference-composition-plan.md#L72-L75). No story was dropped.

The board reports no uncovered requirement or dependency conflict. Eleven legacy plans lack literal epic requirement IDs, so automated trace remains incomplete. The retrospective supplies the mapping without changing those historical plans.

1. **Run lifecycle and identity.** Stories 2.1–2.7 establish the policy, descriptor, isolation, readiness, finite holds, withdrawal and local retention. Stories 2.8–2.11 demonstrate isolated tests first, blocking package integration, descriptor consumers, supervised attachments and cleanup. The [local matrix](../../../implementation-artifacts/evidence/2-10/local-6-10-0-20261201/README.md) met all nine expected outcomes on Builds 6.10.0 with no leftovers or changes to peer resources. [Hosted records](../../../implementation-artifacts/evidence/2-10/ci-and-tool-acceptance-6-24-3-20261226/README.md) preserve cancellation on 4.44.13, successful runs on 6.24.3 and Stage 4 failures with verified cleanup on 6.23.4 and 6.23.2. Older audits lack timing and raw tool observations. The timeout's precise startup stage is unknown.
2. **Original scope and owner prerequisites.** Epic 1 supplied the reference workspace. Platform owns the contracts and composition, Builds the runner and shared CI, and EventStore and Parties the fixtures. Story 2.12 verified disposable workload binding. Stories 2.13–2.14 established current-tuple CI and released pins with generated locks. Platform accepted CLI 6.24.3, also pinned on the audited Parties main revisions. Platform's Parties gitlink remains `20531655`. Under the [v6 allocation](../../archive-v6/epics.md#L756-L768), candidate identity here covers the policy, descriptor fields, source and tool bindings and refusal of baseline evidence. Actual loaded candidate identities belong to Epic 3. This preserves C1 and C2 and grants no candidate, release, staging, strict Folders or all-module acceptance.

### Follow-up ownership

- **Platform, Builds and Parties · open.** After separate authorization, record the exact inputs and results of a fresh nine-scenario runtime campaign on Builds 6.24.3. A Stage 4 failure with verified cleanup on 6.24.3 also remains unproven.
- **CiCd owner · external.** Track Parties migration 1.21 and its 1.313, 1.314 and 1.320 follow-ups independently in Hexalith.CiCd.
- **Epic 3 owners · open.** Use completed selection policy work in 3.1, prove expected versus loaded artifacts in 3.9 and repeat the lifecycle across all MVP modules in 3.12. [Policy v1](../../../../docs/contracts/candidate-and-attachment-policy-v1.md) requires fresh qualifying CI for each exact merge or release decision.
- **Platform · tracked.** [Backlog 3](../../../backlog/bug-clean-up-failed-run-keys-and-fix-declaration-matrix-count.md) covers temporary key cleanup after failures and declaration inventory drift. [Retrospective improvements](epic-test-modules-against-real-services-locally-and-in-ci-retrospective.md#environment-improvements) and driver investigations remain proposals.
- **Platform maintainer · CI pending at 08:11 UTC, December 27.** [PR #103](https://github.com/Hexalith/Hexalith.Platform/pull/103) merged into main as `b34cda92`. Both [PR catalog](https://github.com/Hexalith/Hexalith.Platform/actions/runs/52076066710) and [main catalog](https://github.com/Hexalith/Hexalith.Platform/actions/runs/52076820422) passed. Source resolution and host evidence passed on both revisions. Check the final tuple verdicts for [PR head `f48012f5`](https://github.com/Hexalith/Hexalith.Platform/actions/runs/52076066795) and [main `b34cda92`](https://github.com/Hexalith/Hexalith.Platform/actions/runs/52076820446) separately and investigate any failure against its own revision.
