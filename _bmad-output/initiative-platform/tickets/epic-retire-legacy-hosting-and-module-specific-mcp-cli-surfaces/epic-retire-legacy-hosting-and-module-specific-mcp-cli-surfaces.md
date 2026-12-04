---
type: "epic"
title: "Retire legacy hosting and module-specific MCP/CLI surfaces *(not MVP-blocking)*"
parent: "initiative-platform"
covers: ["R12"]
sources: ["_bmad-output/initiative-platform/archive-v6/epics.md", "_bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md"]
after: ["epic-run-the-complete-hexalith-system-locally-with-agent-access", "epic-publish-retained-releases-and-run-the-isolated-staging-environment"]
risk: "medium"
---

# Retire legacy hosting and module-specific MCP/CLI surfaces *(not MVP-blocking)*

## Description

Developers and operators end with one supported hosting path and one CLI/MCP surface. Frozen domain AppHosts and the Works preview retire after parity. Legacy MCP/CLI sources leave every composition and route after their AD-11 evidence passes.

## Outcome

Legacy surfaces retire only after inventory parity, owner approval and verified cutover.

## Requirements

- R1 (parent R12; FR-12): Access enabled-module operations in the selected environment. A user can discover and invoke the commands and queries published by enabled modules through McpCli, subject to the user's permissions in the selected environment. In the MVP, McpCli executes only operations that their owning module declares eligible for agent use; operations restricted to a module UI or requiring human confirmation remain available only through that UI.
- R2 (AR-47): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R3 (AR-49): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R4 (AR-50): Retain the architecture obligation recorded in the Additional Requirements inventory.

## Constraints

- C1 (parent C4): Platform composes owner capabilities and respects declared owner boundaries.
- C2 (parent C5): Preserve case-specific evidence requirements and distinguish preparation or local checks from acceptance.

## Done when

- Legacy surfaces retire only after inventory parity, owner approval and verified cutover.
- The original epic evidence and acceptance scope in the v6 breakdown are covered, with every required owner prerequisite evidenced.

## Boundaries

- Do not claim acceptance from migration status or a local check.

## References

- parent — [initiative-platform.md](../../initiative-platform.md)
- v6 breakdown — [epics.md](../../archive-v6/epics.md)

## Notes

- Waits on epic-run-the-complete-hexalith-system-locally-with-agent-access because Establish the supported local composition and connected surface before retirement.
- Waits on epic-publish-retained-releases-and-run-the-isolated-staging-environment because Establish the hosted path and its parity evidence before cutover.
