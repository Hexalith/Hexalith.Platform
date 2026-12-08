---
type: "epic"
title: "Enroll the Agents host composition (EXT-HOST-1) *(post-MVP)*"
parent: "initiative-platform"
covers: []
sources: ["_bmad-output/initiative-platform/archive-v6/epics.md", "_bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md"]
after: ["epic-develop-a-module-against-its-minimum-environment", "epic-test-modules-against-real-services-locally-and-in-ci", "epic-run-the-complete-hexalith-system-locally-with-agent-access"]
risk: "medium"
---

# Enroll the Agents host composition (EXT-HOST-1) *(post-MVP)*

## Active delivery scope — 2026-12-08

The coupled Live delivery in Story 12.2 is withdrawn from active planning, not completed or qualified. Story 12.1 may retain only independently scoped schema and declaration work. Its original delivery outcome and the qualification criteria below are kept as history and must not be used to infer availability. This changes neither the seven-module Platform MVP nor Platform backup/recovery and Memories erasure continuity. [Approved scope change](../../sprint-change-proposal-2026-12-08-remove-advanced-custody/sprint-change-proposal-2026-12-08-remove-advanced-custody.md).

## Description

Platform composes Agents without an Agents-owned AppHost, Aspire or ServiceDefaults. The Agents owner reviews the declaration and dependency contracts. The approved exact-target OQ-5.4-1 joint qualification and register acceptance make the host available for Agents Story 5.6.

## Outcome

Owner declarations and exact-target joint qualification support availability of EXT-HOST-1 and EXT-SECRETS-1 together.

## Requirements

- R1 (AR-51): (EXT-HOST-1 Agents host composition) *outside MVP acceptance, enrolls through the same declaration schema.

## Constraints

- C1 (parent C4): Platform composes owner capabilities and respects declared owner boundaries.
- C2 (parent C5): Preserve case-specific evidence requirements and distinguish preparation or local checks from acceptance.

## Done when

- Owner declarations and exact-target joint qualification support availability of EXT-HOST-1 and EXT-SECRETS-1 together.
- The original epic evidence and acceptance scope in the v6 breakdown are covered, with every required owner prerequisite evidenced.

## Boundaries

- Do not claim acceptance from migration status or a local check.

## References

- parent — [initiative-platform.md](../../initiative-platform.md)
- v6 breakdown — [epics.md](../../archive-v6/epics.md)

## Notes

- Waits on epic-develop-a-module-against-its-minimum-environment because Use the enrolled declaration contract.
- Waits on epic-test-modules-against-real-services-locally-and-in-ci because Qualify through the approved real-service mechanism.
- Waits on epic-run-the-complete-hexalith-system-locally-with-agent-access because Use the existing Platform composition and module binding.
