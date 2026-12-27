---
id: 14
type: story
title: "Run the dedicated suite through one candidate mapping"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R3, R5, R7, R8, R10, R16]
invariants: [C1, C2]
context:
  - docs/contracts/candidate-and-attachment-policy-v1.md
  - docs/contracts/test-environment-v1.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-prove-candidate-artifact-identity-in-ci-evidence-result.md
after: [13, 4, 5, '2.4', '2.12', '2.14']
refined: true
hitl: false
risk: high
---

# Run the dedicated suite through one candidate mapping

## Description

Implement the [selected design](story-select-a-candidate-consumer-and-design-its-package-suite.md) in the owning module, Builds, Platform and McpCli where needed. Deliver a runnable package suite and a tested mapping for the protected consumer. Demonstrate the mechanics locally with the existing signed test harness and isolated services. Live decision authority comes later.

## Requirements

- **R3 · Execution.** WHEN the owner selects the dedicated package profile, the runner shall launch its measured Release test assembly against the declared real services after readiness and all required startup tasks pass.
- **R10 · Handoff.** WHEN the test starts, the suite shall obtain its run identity, isolation scope and observed endpoints from the runner’s validated v1 descriptor.
- **R3 · Behavior.** WHEN the selected flow runs, the suite shall produce named native results for the positive and refusal cases in the design.
- **R5 · Declaration.** WHEN authenticating a candidate, Builds shall bind the active owner’s exact tracked declaration to the decision, mapping and attempt through selection, preparation and AppHost replay.
- **R5 · Refusal.** IF a candidate declaration, root, direct dependency, tool or catalog identity drifts, THEN the runner shall refuse the inconsistent input before using it.
- **R5 · Mapping.** WHEN building the candidate, Builds shall supply its own committed Release outputs through one private mapping with fresh NuGet feed and cache for all library boundaries.
- **R7 · Composition.** WHEN starting the environment, Platform shall compose the selected server and extension packages into the single EventStore host with the measured candidate service entries.
- **R8 · Catalog.** WHEN generating the run-scoped catalog, Platform shall resolve the reader’s packages from the same authenticated private lock as the host.
- **R16 · Client.** WHEN the generic run-scoped McpCli reads the selected Contracts, the runner shall observe the mapped assembly in that process without changing operation eligibility.
- **R5 · Completeness.** IF any required project, load, archive, released dependency pin or image digest fails verification, THEN the runner shall refuse the mapping by artifact ID.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. The [epic decisions](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#candidate-qualification) apply throughout.
- The module owns domain assertions and its v2 declaration. Builds owns package selection, native execution and observation. Platform wires supported configuration and enforces the sealed handoff. McpCli owns generic client support. Keep the approved source profile, ordinary release snapshot equality and all other owner locks intact.
- Resolve the selected design’s library boundaries, active declaration, private workload bindings and genuine consumer support in their owning repositories. No source or catalog fallback for the candidate. Keep ordinary integration and the existing diagnostic profiles runnable independently of the new candidate entry. Never edit generated snapshots, deliver a managed caller, publish or upgrade the adopted Platform tuple in this story.
- Use only the trusted fixture transport in tests. No production switch for bypassing authority. Local runs remain diagnostic. Keep private endpoint credentials outside descriptors, reports and retained output.

## Verification

| Case | Input | Required observation |
| --- | --- | --- |
| R3, R10 · Suite | Run the owner’s isolated tests without Platform. Then exercise the selected managed entry against fresh synthetic resources through the runner harness. | The planned real operation and refusal have distinct passing IDs in the inspected TRX. No test starts its own AppHost. A failed startup task prevents execution. |
| R5 · Selection | Replay the authenticated candidate at cold selection and AppHost startup. Change one byte, supply a second owner’s changed declaration, remove the proof or repeat through ordinary package mode. | Only the exact authenticated active candidate can differ from its snapshot. The other cases retain normal refusal. Noncandidate pins and published lock bytes stay identical. |
| R5, R7, R8 · Map | Build in dependency order. Inspect the gateway, reader, each service, generic client and measured test process. Substitute a same-version cached archive and a wrong service binary separately. | Required loads agree with the design. All other owners match independently verified archives and images. Each substitution fails by ID. |
| R16 · Client | Exercise real manifest discovery and a negative fixture with no candidate Contracts loaded. | The first measures the client’s actual assembly. The second fails even if the build succeeded. No proprietary MCP or CLI resource exists. |

Retain the exact invocation, commits, selected entry, tested inventory, native result IDs, measured loads and cleanup observations. Hand the invocation and test vectors to the workflow story.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [blocked candidate result](story-prove-candidate-artifact-identity-in-ci-evidence-result.md#consumer-decision).
- Architecture — [AD-4, AD-5, AD-10, AD-11 and AD-13](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md).
- Contracts — [runner handoff](../../../../../docs/contracts/test-environment-v1.md#runner-handoff), [candidate artifact production](../../../../../docs/contracts/test-environment-v1.md#candidate-artifact-production) and [released owner admission](../../../../../docs/package-catalog-qualification.md#owner-package-admission).

## Notes

- High risk. An inconsistent overlay could run released code for the candidate. Also run a concurrent baseline on a separate mapping and confirm neither run can observe the other’s private packages or synthetic data.
