---
id: 21
type: story
title: "Run EventStore checks from the direct Platform workspace"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R2, R3, R7, R10]
invariants: [C1, C2]
context: [_bmad-output/initiative-platform/success-measures.md, docs/contracts/candidate-and-attachment-policy-v1.md, docs/contracts/test-environment-v1.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-record-sm-2-evidence-across-every-workspace-result.md]
after: [20, '1.10', '2.9']
refined: true
hitl: false
risk: high
---

# Run EventStore checks from the direct Platform workspace

## Description

**Repositories** · Hexalith.EventStore owns the isolated fixtures and diagnostic suites. Hexalith.Platform owns the direct mapping and composed gateway. Hexalith.CiCd owns managed execution.

**Depends on** · 3.20, 1.10, 2.9.

Use 3.20 and the direct workspace and descriptor fixtures from 1.10 and 2.9. Keep the one-server minimum under Platform.

## Requirements

- **R2** · WHEN resolving the packaging boundary, EventStore shall use the direct Platform catalog without nested Builds initialization.
- **R3** · WHEN running Contracts.Tests with the owner release inventory, EventStore shall execute every required test without failures or skips.
- **R7** · WHEN testing either profile, Platform shall expose the ready composed EventStore gateway with the selected Contracts identity.
- **R10** · WHEN running hosted platform-package diagnostics, EventStore shall record baseline-only in the runner receipt.
- **R3** · IF package inventory is absent, THEN the owner shall withhold isolated clearance.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope.
- Apply the [shared owner checks](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row) in full. Keep SM-2, SM-3 and candidate acceptance separate.

## Verification

Use the shell functions and isolation procedure in [Verifying an owner row](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row). Retain local and exact-source CI results separately.

```bash
owner_workspace EventStore
export EVENTSTORE_PACKAGE_CONTRACT_DIR="${EVENTSTORE_PACKAGE_CONTRACT_DIR:?verified owner release inventory required}"
isolated_project
validate_owner
run_profile source platform-source
run_profile package platform-package
```

Reproduce the 31 `DaprInfrastructureBoundaryTests` failures under Platform and verify their removal there. Require `PackagedReminderApiTests.PackagedReminderApiRunsWithoutWorksTypes` and `TrustedEffectPackageContractTests.NamedPackagesExposeTrustedEffectContracts` to execute. The historical 1,907 passes and two skips, 39 standalone boundary passes and ordinary CI 52933083710 do not establish this. Compare both descriptors and live gateway loads against 3.20. Preserve the hosted diagnostic refusal of candidate use.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [recorded blockers](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#evidence-at-the-stop).
- Evidence — [success measures](../../../success-measures.md) and the 2026-12-31 SM-3 observations for Story 3.12.
- Contracts — [test environment](../../../../../docs/contracts/test-environment-v1.md) and [candidate and attachment policy](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md).

## Notes

- High risk. A standalone pass hides a broken workspace. Check the nested Builds directory still has no Git marker after both profiles.
