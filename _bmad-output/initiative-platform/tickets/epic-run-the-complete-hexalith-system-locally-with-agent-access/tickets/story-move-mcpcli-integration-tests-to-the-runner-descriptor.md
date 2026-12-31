---
id: 23
type: story
title: "Move McpCli integration tests to the runner descriptor"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R2, R3, R10, R16, R17]
invariants: [C1, C2]
context: [_bmad-output/initiative-platform/success-measures.md, docs/contracts/candidate-and-attachment-policy-v1.md, docs/contracts/test-environment-v1.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-record-sm-2-evidence-across-every-workspace-result.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-record-sm-1-evidence-for-the-complete-local-environment-result.md]
after: [21, '1.11', '2.2']
refined: true
hitl: false
risk: high
---

# Move McpCli integration tests to the runner descriptor

## Description

**Repositories** · Hexalith.McpCli owns the fixture, profiles and restore. Hexalith.Builds owns runner compatibility and Linux conformance. Hexalith.Platform supplies the selected gateway.

**Depends on** · 3.21, 1.11, 2.2.

Consume 3.21 and the 1.11 workspace with the 2.2 descriptor. Migrate AspireTopologyFixture. This story owns fixture and build changes. Keep connected discovery and business operation proof in 3.7 and 3.8.

## Requirements

- **R17** · WHEN integration tests start, McpCli shall consume the runner descriptor without starting its own AppHost.
- **R10** · IF a descriptor is missing, stale or foreign, THEN McpCli shall refuse before service access.
- **R2** · WHEN launching from Platform, the runner shall use the mapped generic client and only the declared EventStore service closure.
- **R3** · WHEN running isolated tests first, McpCli shall pass both newly declared source and package suites against the ready gateway.
- **R16** · WHEN validating Linux conformance, Builds shall exercise the generic client without a legacy CLI fallback.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope.
- Apply the [shared owner checks](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row) in full. Keep SM-2, SM-3 and candidate acceptance separate.

## Verification

Use the shell functions and isolation procedure in [Verifying an owner row](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row). Retain local and exact-source CI results separately.

```bash
owner_workspace McpCli
isolated_project
validate_owner
declared_pair
```

Supply one named profile per mode replacing `HXC002`. Check one successful gateway interaction and one refusal in each suite with actual CLI PID and mapped loads. Remove the descriptor and change its owner independently. Neither may start a host. Reproduce the 3.10 UniqueIds 3.0.9 versus ≥3.0.10 downgrade on its own inputs and verify the aligned package restore without a local override. Recheck the failed Linux step from CI 52279714307.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [recorded blockers](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#evidence-at-the-stop).
- Evidence — [success measures](../../../success-measures.md) and the 2026-12-31 SM-3 observations for Story 3.12.
- Contracts — [test environment](../../../../../docs/contracts/test-environment-v1.md) and [candidate and attachment policy](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md).

## Notes

- High risk. A second host can mask mapping errors. Inspect live processes and verify teardown leaves no fixture-owned network.
