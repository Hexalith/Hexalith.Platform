---
type: "epic"
title: "Control production access explicitly"
parent: "initiative-platform"
covers: ["R11", "R12", "R15"]
sources: ["_bmad-output/initiative-platform/archive-v6/epics.md", "_bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md"]
after: ["epic-deploy-to-production-with-verification-and-one-shot-recovery-g1"]
risk: "medium"
---

# Control production access explicitly

## Description

Only users that Administrator explicitly admits reach production, with exactly their production permissions, through the API, CLI and MCP. Staging users, workloads, automation and pods are refused at every boundary. The admission-record chain and drift detection built in Epic 6 are proven here for human admission. The temporary synthetic grant supplies the SM-4 positive evidence, and its revocation is followed by a denial check. Backup-prefix denial is recorded as deferred until Epic 8 creates the per-environment-instance prefixes; every target that exists at G1 is exercised here.

## Outcome

Production-user access is explicit and reconciled. Permitted and denied operations and relevant isolation controls are evidenced.

## Requirements

- R1 (parent R11; FR-11): Require explicit production-user access. A staging user must be denied production access unless explicitly declared as a production user.
- R2 (parent R12; FR-12): Access enabled-module operations in the selected environment. A user can discover and invoke the commands and queries published by enabled modules through McpCli, subject to the user's permissions in the selected environment. In the MVP, McpCli executes only operations that their owning module declares eligible for agent use; operations restricted to a module UI or requiring human confirmation remain available only through that UI.
- R3 (parent R15; NFR-3): Enforce isolation on shared infrastructure. Sharing infrastructure must not give staging users, workloads, pods or automation access to production data, credentials or administrative authority. Deployment, smoke-test, backup, recovery and identity-management identities have only their declared environment and purpose permissions; CI receives no hosted-environment credentials. Access enforcement holds at direct service, data, routing and administration boundaries. Restored production copies remain restricted production data even in a recovery environment.
- R4 (AR-23): (AD-8) *Environment separation:
- R5 (AR-25): (AD-6) *Identity realms and admission:
- R6 (AR-26): (AD-14) *Calling surfaces:
- R7 (AR-27): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R8 (AR-39): (Production entry gates) *G1, G2 and G3:
- R9 (AR-46): Retain the architecture obligation recorded in the Additional Requirements inventory.

## Constraints

- C1 (parent C4): Platform composes owner capabilities and respects declared owner boundaries.
- C2 (parent C5): Preserve case-specific evidence requirements and distinguish preparation or local checks from acceptance.
- C3: Keep the mapped PRD non-functional guarantees in this epic’s acceptance.

## Done when

- Production-user access is explicit and reconciled. Permitted and denied operations and relevant isolation controls are evidenced.
- The original epic evidence and acceptance scope in the v6 breakdown are covered, with every required owner prerequisite evidenced.

## Boundaries

- Do not claim acceptance from migration status or a local check.

## References

- parent — [initiative-platform.md](../../initiative-platform.md)
- v6 breakdown — [epics.md](../../archive-v6/epics.md)

## Notes

- Sequencing: Preparatory admission work is separate from activating live production-user access. G1 precedes live SM-4 verification.
- Decision: 2026-12-26. Declared Epic 6 in the initiative breakdown (for Story 7.4 after 6.23) and gated Epic 7 on Epic 6 so unstarted production-access stories do not surface before G1.
