---
id: 28
type: story
title: "Verify the current Parties lifecycle and hosted cleanup"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R3, R6, R9, R10, R11]
invariants: [C1, C2]
context: [_bmad-output/initiative-platform/success-measures.md, docs/contracts/candidate-and-attachment-policy-v1.md, docs/contracts/test-environment-v1.md, eng/lifecycle-qualification/README.md]
after: [25, '2.8', '2.10', '2.11']
refined: true
hitl: true
risk: high
---

# Verify the current Parties lifecycle and hosted cleanup

## Description

**Repositories** · Hexalith.Platform owns the campaign. Hexalith.Parties owns the released reference. Hexalith.Builds owns lifecycle enforcement. Hexalith.CiCd owns same-job cleanup.

**Depends on** · 3.25, 2.8, 2.10, 2.11.

After 3.25 use the existing 2.10 driver, 2.11 supervisor and 2.8 finalizer. Maintainers separately authorize the hosted cases. Keep the historical 6.10.0 and 6.24.3 campaigns intact.

## Requirements

- **R3** · WHEN qualifying a released reference, Platform shall retain all nine live scenario reports on the same recorded inputs.
- **R6** · WHEN startup times out, Builds shall report elapsed time, the original effective deadline, override and unready resources independently of execution time.
- **R10** · WHEN a run later stops, Builds shall preserve its first outcome and diagnostics.
- **R11** · WHILE an admitted attachment holds the environment, Builds shall prevent automatic cleanup.
- **R11** · WHEN an owner cancels, Builds shall withdraw attached work and access before teardown.
- **R9** · WHEN a hosted case ends, CiCd shall provide verified owned-resource inventory and finalizer evidence for that attempt.
- **R3** · IF a lifecycle input changes, THEN Platform shall invalidate the affected proof pending a fresh complete campaign.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope.
- Preserve the [Epic 3 decisions](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#recovery-order-for-all-seven-modules) and historical evidence.

## Verification

From Platform with quiescent Docker, a newly prepared, clean, direct-only Parties copy at `$TMPDIR/parties` inside `run-with-temp bash` and a fresh absolute `$EVIDENCE` outside scratch, follow the [driver prerequisites](../../../../../eng/lifecycle-qualification/README.md) using the release under test. Leave CI variables unset. Wait for all children.

```bash
unset CI GITHUB_ACTIONS
python3 -B -m unittest discover -s eng/lifecycle-qualification -p 'test_*.py' -v
python3 -B eng/lifecycle-qualification/scenarios.py --checkout "$TMPDIR/parties" --work "$TMPDIR/work" --evidence "${EVIDENCE:?fresh external path}"
jq . "$EVIDENCE/summary.json"
```

| Scenario | Required observation |
| --- | --- |
| success | Pass with automatic cleanup after final hold |
| failure | First failure listed and retained for debugging until explicit stop |
| startup-timeout | Failed at original startup deadline with diagnostics |
| cancellation | Only cancelled owner's resources removed |
| collision | Separate owner or named refusal with unchanged peer |
| owner-finish-hold | Immediate pass, no new admissions, cleanup waits |
| owner-cancel-attached | Attached work withdrawn before deletion |
| attached-failure-expiry | Failure retained, expired work withdrawn and retry refused |
| failure-then-cancellation | First failure and resources survive cancellation until explicit removal |

Require exit zero with nine observed rows. Check 1,800 s default, 1–14,400 whole seconds, malformed refusal, immutable expiry, readiness and task compatibility, attachment-only cancellation and failure retention. Record tool bytes, catalog, owner lock, actual Dapr binaries, run/peer IDs, claims, timings and before/after inventories. Use [CI readback](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row) on success, failure and cancellation during startup and execution. Preserve original conclusions. Require same-job attachment, partial startup cleanup, zero foreign or premature deletions and verified empty owned inventory. Retry discovery errors and leftovers under the exact owner. Preflight `HXW009`, skipped finalizers or offline tests earn zero live rows.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [recorded blockers](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#evidence-at-the-stop).
- Evidence — [success measures](../../../success-measures.md) and the 2026-12-31 SM-3 observations for Story 3.12.
- Contracts — [test environment](../../../../../docs/contracts/test-environment-v1.md) and [candidate and attachment policy](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md).

## Notes

- High risk. Compare the peer inventory independently after each scenario. Supply authentic reports for 3.30. Repeat after any executor or lifecycle change. Keep 3.12 responsible for evidence across the seven owners.
