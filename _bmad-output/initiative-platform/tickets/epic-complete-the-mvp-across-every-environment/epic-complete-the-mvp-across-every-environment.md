---
type: "epic"
title: "Complete the MVP across every environment"
parent: "initiative-platform"
covers: ["R6", "R7", "R9", "R10", "R12"]
sources: ["_bmad-output/initiative-platform/archive-v6/epics.md", "_bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md"]
after: ["epic-deploy-to-production-with-verification-and-one-shot-recovery-g1"]
risk: "medium"
---

# Complete the MVP across every environment

## Description

Folders and Projects join staging and production through the same gates. Folders' idempotency-intent adapters run as composed-host extension packages. The full seven-module release passes the staging gate, production verification, the access matrix, a repeat DR drill and the SM-5 rehearsals. The MVP is accepted with all seven modules through G1, G2 and G3.

## Outcome

All seven modules are enrolled where required and pass the full local, hosted and recovery acceptance criteria.

## Requirements

- R1 (parent R6; FR-6): Gate production promotion on critical-flow E2E tests. Platform must require passing staging E2E results for all designated critical flows before promoting a release to production in either release mode.
- R2 (parent R7; FR-7): Verify production deployment and detect failure. Platform must verify that the intended release becomes ready and performs the required production-safe operations before declaring it a working release.
- R3 (parent R9; FR-9): Back up and restore production state. Administrator or the deputy can restore production from usable recovery points outside the primary server/storage failure domain and verify the restored service against the targets in NFR-2.
- R4 (parent R10; FR-10): Provide isolated staging and production environments. Platform must host the supported MVP modules in staging under `hexalith.com` and production under `tache.ai` on the designated installation at `192.168.1.30`.
- R5 (parent R12; FR-12): Access enabled-module operations in the selected environment. A user can discover and invoke the commands and queries published by enabled modules through McpCli, subject to the user's permissions in the selected environment. In the MVP, McpCli executes only operations that their owning module declares eligible for agent use; operations restricted to a module UI or requiring human confirmation remain available only through that UI.
- R6 (AR-7): (AD-13) *Composed EventStore host:
- R7 (AR-26): (AD-14) *Calling surfaces:
- R8 (AR-52): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R9 (AR-56): First staging deployment* rows:

## Constraints

- C1 (parent C4): Platform composes owner capabilities and respects declared owner boundaries.
- C2 (parent C5): Preserve case-specific evidence requirements and distinguish preparation or local checks from acceptance.

## Done when

- All seven modules are enrolled where required and pass the full local, hosted and recovery acceptance criteria.
- The original epic evidence and acceptance scope in the v6 breakdown are covered, with every required owner prerequisite evidenced.

## Boundaries

- Do not claim acceptance from migration status or a local check.

## References

- parent — [initiative-platform.md](../../initiative-platform.md)
- v6 breakdown — [epics.md](../../archive-v6/epics.md)

## Notes

- Sequencing: Stage enrollment, production enrollment, and aggregate MVP acceptance have separate gates. Only aggregate acceptance waits for G3.
- Decision: 2026-12-26. Declared Epics 6 and 9 in the initiative breakdown (for Stories 10.3 and 10.7) and gated Epic 10 on Epic 6 so unstarted MVP-completion stories do not surface before G1.
