---
id: 29
type: story
title: "Freeze the inactive Memories candidate definition"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R3, R5, R8, R9, R10, R11, R16]
invariants: [C1, C2]
context: [_bmad-output/initiative-platform/success-measures.md, docs/contracts/candidate-and-attachment-policy-v1.md, docs/contracts/test-environment-v1.md, eng/candidate-consumer/README.md, eng/tool-qualification/README.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-enroll-one-consumer-and-prove-a-live-candidate-decision-result.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-prove-candidate-artifact-identity-in-ci-evidence-result.md]
after: [17, 22, 23, 24]
refined: true
hitl: true
risk: high
---

# Freeze the inactive Memories candidate definition

## Description

**Repositories** · Hexalith.Builds owns the independent definition. Hexalith.Platform owns inventory reconciliation. Hexalith.Memories owns suite sources. Hexalith.CiCd owns the managed caller.

**Depends on** · 3.17, 3.22, 3.23, 3.24.

Reuse the review outputs of 3.13–3.17 and the working 3.22 and 3.23 paths plus the 3.24 synthetic tenant task. The four owners review the final inputs before the candidate-capable Builds release. Keep activation and any decision in 3.18.

## Requirements

- **R5** · WHEN replaying the aligned sources, Platform shall reconcile every changed direct gitlink, owner declaration, support lock, image and import with the reviewed inventory.
- **R8** · WHEN selecting Memories, Platform shall map only that owner to its clean Release outputs under one routing catalog.
- **R3** · WHEN checking the package suite, Memories shall require IngestSearch.FindsAcceptedItem and IngestSearch.RejectsAnonymousSearch as individual passing facts.
- **R10** · WHEN freezing the definition, Builds shall bind the exact suite, configuration and reviewed 25-artifact, 75-load inventory across nine processes.
- **R16** · IF the generic McpCli observation or another required pair is absent, THEN the comparison shall identify the missing consumer.
- **R9** · BEFORE a successor release, Builds shall freeze exactly one reviewed inactive Memories definition with the approved managed caller digest.
- **R11** · IF selection is excluded or stale, THEN Builds shall refuse enrollment.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope.
- Preserve the [Epic 3 decisions](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#recovery-order-for-all-seven-modules) and historical evidence.

## Verification

Run the Platform checks with the reviewed current inputs. Preserve historical comparison data. Add a versioned current replay if necessary and record its exact invocation.

```bash
run-with-temp python3 -B eng/candidate-consumer/compare.py | cmp - eng/candidate-consumer/comparison.v1.json
run-with-temp python3 -B eng/candidate-consumer/replay.py --json
run-with-temp python3 -B eng/candidate-consumer/replay.py --exclude memories
run-with-temp python3 -B -m unittest discover -s eng/candidate-consumer -p 'test_*.py' -v
(cd ../builds && run-with-temp python3 -B -m unittest discover -s Github/governed-provenance/tests)
(cd ../cicd && run-with-temp uv run --offline --locked --script --python 3.12 tools/tests/test_render.py)
```

Run the negative separately. At `39bd1513` both replays stopped at `AI.Tools` with 17 changed gitlinks from `5d083df0`. Require current selection for implementation and exclusion to reach a named no-eligible-owner stop. Reconcile the stale supplemental Builds 6.25.0 selection and the Memories fixture’s explicit `4abb3245` catalog check with the reviewed catalog. Verify the candidate's required Tenants task and isolation without expanding the source minimum. Recheck six private and 14 released archives, two Tenants images, additional host loads and generic client. Check the [handoff](../../../../../eng/candidate-consumer/README.md#story-318-handoff) and [CiCd exception](../../../../../references/Hexalith.CiCd/docs/candidate-policy.md). Confirm exact caller rendering and inactive delivery. Refuse an altered caller, missing required ID, excluded owner or stale inventory. Keep the two host measurements dependent on Platform acceptance and the three entry plus runtimeconfig/deps measurements on independent review.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [recorded blockers](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#evidence-at-the-stop).
- Evidence — [success measures](../../../success-measures.md) and the 2026-12-31 SM-3 observations for Story 3.12.
- Contracts — [test environment](../../../../../docs/contracts/test-environment-v1.md) and [candidate and attachment policy](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md).

## Notes

- High risk. Check that the ordinary workflow still has no candidate authority. Do not copy fixture pins or historic diagnostics. The frozen definition confers no live enrollment.
