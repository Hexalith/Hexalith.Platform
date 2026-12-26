---
type: "epic"
title: "Gate every release on exact-release staging evidence"
parent: "initiative-platform"
covers: ["R6", "R13"]
sources: ["_bmad-output/initiative-platform/archive-v6/epics.md", "_bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md"]
after: ["epic-publish-retained-releases-and-run-the-isolated-staging-environment"]
risk: "medium"
status: "in-progress"
---

# Gate every release on exact-release staging evidence

## Description

The Platform maintainers and QA track the audit’s reliability repairs and qualification runs in the sprint tracker. Record the ext4, native Dapr/OpenBao and full-suite Custody outcomes against their candidate. The receiver refactor follows the higher-priority work. [Audit actions 5–12](../../_history/sprint-change-proposal-2026-11-19/sprint-change-proposal-2026-11-19.md)

Each candidate is proven in staging against that exact release. Every enrolled module's non-empty critical flows must pass. With no production baseline, staging proves installation and candidate behavior. With a production baseline and automatic-recovery eligibility, it upgrades from that baseline and rehearses the rollback set. A retained-data approved path without compatible evidence qualifies its named data recovery and does not prepare automatic rollback. Evidence is bound to the release, has a maximum age and never hides failures. Missing, stale or wrong evidence blocks promotion in both release modes. Unadopted incompatible candidates are reset before the next one. The no-baseline branch enables the first G1 deployment; baseline-dependent branches close after Epic 6 establishes the first working production baseline and before a second production candidate is accepted. After staging validation passes, only the Platform publication workflow publishes a stable McpCli version.

## Outcome

Exact-release staging checks gate each promotion path with required provenance, scan and compatible-baseline evidence.

## Requirements

- R1 (parent R6; FR-6): Gate production promotion on critical-flow E2E tests. Platform must require passing staging E2E results for all designated critical flows before promoting a release to production in either release mode.
- R2 (parent R13; NFR-1): Preserve data through application rollback. Application rollback must preserve business data, event history, credential rotations, revocations and current security authority. It restores the previous application and compatible current environment configuration without rewinding those resources or shared infrastructure.
- R3 (AR-8): (Module declaration) *Declaration schema:
- R4 (AR-19): (Module intake) a versioned intake manifest in the Platform repository pins package and image digests, image-attestation identities and evidence references. It uses the single definition of *breaking*, and the effective classification is the maximum over the chain from the working baseline.
- R5 (AR-22): Image supply chain:* module image attestation (Builds `domain-release`, adopted by EventStore and Memories) precedes the first publication because the publication workflow verifies the intake-pinned attestations. The image and dependency vulnerability policy (scan at intake, a blocking severity, recorded exceptions) precedes the first staging promotion.
- R6 (AR-27): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R7 (AR-33): (AD-3/AD-15) *Rollback sets:
- R8 (AR-34): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R9 (AR-38): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R10 (AR-42): (Recovery sequence) *Seven steps, each with an in-place form:
- R11 (AR-46): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R12 (AR-57): First staging evidence* policy: triggers, rerun acceptance, evidence maximum age, the per-attempt staging recovery point, the staging-reset maximum duration and critical-flow remap review. Tenants reviews tenant-lifecycle flows, leftover synthetic-tenant cleanup or reporting, and production synthetic-tenant provisioning.

## Constraints

- C1 (parent C4): Platform composes owner capabilities and respects declared owner boundaries.
- C2 (parent C5): Preserve case-specific evidence requirements and distinguish preparation or local checks from acceptance.
- C3: Keep the mapped PRD non-functional guarantees in this epic’s acceptance.

## Done when

- Exact-release staging checks gate each promotion path with required provenance, scan and compatible-baseline evidence.
- The original epic evidence and acceptance scope in the v6 breakdown are covered, with every required owner prerequisite evidenced.

## Boundaries

- Do not claim acceptance from migration status or a local check.

## References

- parent — [initiative-platform.md](../../initiative-platform.md)
- v6 breakdown — [epics.md](../../archive-v6/epics.md)
- retained evidence — [tests](../../../implementation-artifacts/tests)

## Notes

- Sequencing: First-install staging evidence can precede G1. Only baseline-dependent qualification waits for the first working production baseline.
- Decision: (2026-12-08) [Story 5.12 — Conversations tenant-index rollback and reopening](tickets/story-rehearse-conversations-tenant-index-rollback-and-verify-reopening.md) uses Story 5.6's exact-release staging lane. Its signed rehearsal is candidate-specific evidence for Story 5.8 where applicable. The isolated rehearsal does not wait for a production baseline or prove automatic rollback compatibility.
- Decision: 2026-12-26. Moved former Story 5.8 (rollback-set rehearsal against production's working baseline) to Epic 6 as Story 6.25 to clear the Epic 5 ↔ Epic 6 cycle (`5.8 → 6.23` vs `6.23 → 5.7`); Story 5.12 preserves full Epic 5 requirement coverage (`R1, R2, R7, R8`) and feeds Story 6.25. Gated Epic 5 on Epic 4 so unstarted Epic 5 entries do not surface as ready before staging exists.
