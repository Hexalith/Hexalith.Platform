---
id: 22
type: story
title: "Run Memories retention with the declared secure binding"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R2, R3, R10, R19]
invariants: [C1, C2]
context: [_bmad-output/initiative-platform/success-measures.md, docs/contracts/candidate-and-attachment-policy-v1.md, docs/contracts/test-environment-v1.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-record-sm-2-evidence-across-every-workspace-result.md]
after: [21, '2.12']
refined: true
hitl: false
risk: high
---

# Run Memories retention with the declared secure binding

## Description

**Repositories** · Hexalith.Memories owns the server contract, test fixture and package hook. Hexalith.Platform owns the run-scoped configuration binding. Hexalith.CiCd owns the job.

**Depends on** · 3.21, 2.12.

Use the 3.21 gateway with 2.12 provisioning. Repair the input consumed downstream by Folders. Keep the existing source and dedicated package profiles distinct.

## Requirements

- **R2** · WHEN composing Memories, Platform shall bind Authentication:BoundStreamRead:PrivateKey through the approved private mechanism for the intended service.
- **R19** · IF that required input is unavailable, THEN Platform shall refuse startup without exposing its value.
- **R3** · WHEN the isolated tier passes, Memories shall complete functional-retention with the profile's observed Dapr runtime and real vector and graph dependencies.
- **R10** · WHEN exercising ordinary package CI, Memories shall run a descriptor-backed baseline suite independently of the protected platform-candidate entry.
- **R3** · WHEN validating AccessTelemetry.Contracts, Memories shall pass the after-unit package hook with a single effective IsPackable declaration.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope.
- Apply the [shared owner checks](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row) in full. Keep SM-2, SM-3 and candidate acceptance separate.

## Verification

Use the shell functions and isolation procedure in [Verifying an owner row](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row). Retain local and exact-source CI results separately.

```bash
owner_workspace Memories
isolated_project
validate_owner
"$HEXALITH_DAPR_HOME/tools/dapr" --version
run_profile source functional-retention
baseline=$(jq -er '[.modules[].tests[] | select(.mode=="package" and .name!="platform-candidate") | .name] | if length==1 then .[0] else error("select the reviewed baseline profile") end' "$m")
run_profile package "$baseline"
```

Use separate clean sessions for each runtime. Verify Dapr CLI 1.19.1 with the declared 1.18.1 runtime for retention and the approved package toolchain for the package run. Record actual daprd, placement and scheduler hashes. Check the wrong 1.19.3 retention runtime still refuses (`HXR012`). Verify the four Memories servers plus EventStore and capture a redacted missing-binding refusal. Reuse an ordinary owner suite for a declared baseline package profile. Verify real service access and a denial. Separately run `run_profile package platform-candidate` without issuance as a refusal probe. The private mapping guard must remain intact. Record the first refusal without granting a pass. Only 3.18 can supply the two authenticated ingest/search facts. Recheck the failed hook from CI 52924465806.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [recorded blockers](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#evidence-at-the-stop).
- Evidence — [success measures](../../../success-measures.md) and the 2026-12-31 SM-3 observations for Story 3.12.
- Contracts — [test environment](../../../../../docs/contracts/test-environment-v1.md) and [candidate and attachment policy](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md).

## Notes

- High risk. A private input could leak across runs. Verify a second owner cannot reuse the first environment's binding.
