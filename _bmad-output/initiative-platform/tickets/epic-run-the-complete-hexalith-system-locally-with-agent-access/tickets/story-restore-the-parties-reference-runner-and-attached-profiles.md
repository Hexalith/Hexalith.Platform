---
id: 25
type: story
title: "Restore the Parties reference runner and attached profiles"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R2, R3, R9, R10, R11]
invariants: [C1, C2]
context: [_bmad-output/initiative-platform/success-measures.md, docs/contracts/candidate-and-attachment-policy-v1.md, docs/contracts/test-environment-v1.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-record-sm-2-evidence-across-every-workspace-result.md, docs/domain-module-enrollment.md, eng/lifecycle-qualification/README.md]
after: [24, '1.12', '2.9']
refined: true
hitl: true
risk: high
---

# Restore the Parties reference runner and attached profiles

## Description

**Repositories** · Hexalith.Parties owns adoption and profiles. Hexalith.Builds owns producer validation and error reporting. Hexalith.CiCd owns native delivery. Hexalith.Platform owns registration.

**Depends on** · 3.24, 1.12, 2.9.

Use the 3.24 tenant task with the 1.12 reference and 2.9 fixture. Both registration owners review the missing handoff. Reuse CiCd 1.21 and the 1.320 native procedure for the new inputs.

## Requirements

- **R2** · WHEN resolving Parties, the runner shall bind the same approved producer across the CLI, direct Builds, Platform and managed workflow.
- **R3** · WHEN executing the ordinary profiles, Parties shall pass both against the eight declared servers or a reviewed updated closure.
- **R10** · WHEN pairing the lifecycle profiles, Builds shall bind the attached suite to this ready owner in the same environment.
- **R9** · WHEN running the managed job, CiCd shall complete native preparation before the isolated and integration stages.
- **R11** · IF preparation fails, THEN Builds shall expose the specific failing stage without creating a false owner receipt.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope.
- Apply the [shared owner checks](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row) in full. Keep SM-2, SM-3 and candidate acceptance separate.

## Verification

Use the shell functions and isolation procedure in [Verifying an owner row](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row). Retain local and exact-source CI results separately.

```bash
owner_workspace Parties
isolated_project
validate_owner
module_cli prepare-build --manifest "$m" --mode package --workspace "$TMPDIR/parties-prep" --output json
run_profile source platform-source
run_profile package platform-package
run_profile package lifecycle-package --attach-profile attached-lifecycle-package
```

Check hosting inventory, selectors, Dapr and catalog fallback. Distinguish CLI 6.25.0, producer v6.27.1 and Platform 6.25.1 from the earlier SM-2 observations. Verify complete tag availability, then resolve `HXW009`. Trace `HXT007` separately using all four recorded invocations and the paired run. Verify distinct owner and attached run IDs bound to the same environment, or record the first failure phase. Require the failed “Validate and prepare module” step from CI 52953130605 to pass on the replacement revision. Supply a clean, tagged reference and working pair to 3.28.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [recorded blockers](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#evidence-at-the-stop).
- Evidence — [success measures](../../../success-measures.md) and the 2026-12-31 SM-3 observations for Story 3.12.
- Contracts — [test environment](../../../../../docs/contracts/test-environment-v1.md) and [candidate and attachment policy](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md).
- Adoption — [domain enrollment](../../../../../docs/domain-module-enrollment.md).

## Notes

- High risk. The reference supplies lifecycle evidence. Recheck a crossed producer in scratch and require refusal before allocation. Parties remains excluded as a candidate.
