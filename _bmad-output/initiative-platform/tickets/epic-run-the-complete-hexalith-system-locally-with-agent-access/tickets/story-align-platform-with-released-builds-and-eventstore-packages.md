---
id: 20
type: story
title: "Align Platform with released Builds and EventStore packages"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R5, R7, R8, R9, R19]
invariants: [C1, C2]
context: [_bmad-output/initiative-platform/success-measures.md, eng/tuple-source-preparation.md, docs/package-catalog-qualification.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-record-sm-2-evidence-across-every-workspace-result.md]
after: [19, 2, 3, '1.9']
refined: true
hitl: true
risk: high
---

# Align Platform with released Builds and EventStore packages

## Description

**Repositories** · Hexalith.Platform owns adoption and source resolution. Hexalith.Builds supplies the authenticated CLI and catalog. Hexalith.EventStore supplies matching release inputs. Hexalith.CiCd owns managed delivery.

**Depends on** · 3.19, 3.2, 3.3, 1.9.

Consume the 3.19 report and 3.2 host, 3.3 catalog and 1.9 acceptance rules. The maintainer must separately approve the exact selection and each delivery action. If no approved released set exists, stop and name the missing owner publication. Resolve any prerequisite surfaced by the package snapshot checks, including the reviewed secure binding contract with Memories if required for source qualification. Leave live retention and binding proof to 3.22.

## Requirements

- **R19** · BEFORE adoption, Platform shall verify the published CLI and signed catalog source against the approved version, range and gitlink.
- **R5** · WHEN updating the selection, Platform shall regenerate all affected locks and source identities from the approved committed inputs.
- **R7** · WHEN loading the source host, Platform shall record the actual EventStore.Contracts origin and content without the conflicting assembly failure.
- **R8** · WHEN preparing package composition, Platform shall resolve the reviewed EventStore declaration and all catalog-selected owner packages without snapshot drift.
- **R9** · WHEN handing off to runner owners, Platform shall supply successful exact-source resolution, host, tuple and catalog receipts plus the matching released Platform identity.
- **R5** · IF an owner archive, declaration or tool identity differs, THEN Platform shall stop before handoff with the mismatched identity.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope.
- Preserve the [Epic 3 decisions](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#recovery-order-for-all-seven-modules) and historical evidence.

## Verification

Use [tuple preparation](../../../../../eng/tuple-source-preparation.md). Commit approved gitlink and pin inputs first, regenerate the tool lock with `python3 -B eng/builds_tool_lock.py` when Builds changes, then `python3 -B eng/owner_packages_lock.py` against committed inputs, including snapshots and provenance. Stage the generated inputs before `python3 -B eng/prepare_tuple_sources.py binding --source "$(git write-tree)" > eng/current-tuple-source.json`. Never hand-edit generated files. Use the approved delivery process for each commit.

In a clean copy of the resulting revision run the checks below. Use the exact Builds checkout. Also repeat 3.19 and capture source loader and package reader identities in the existing composition tests.

```bash
run-with-temp bash -eu <<'CHECK'
python3 -B eng/verify-platform-pins.py
python3 -B eng/owner_packages_lock.py --check
python3 -B eng/prepare_tuple_sources.py binding --source "$(git rev-parse HEAD)" --output "$TMPDIR/binding.json"
cmp "$TMPDIR/binding.json" eng/current-tuple-source.json
python3 -B eng/run_tuple_ci.py --audit-only --suite current --evidence "$TMPDIR/audit"
export HexalithBuildsRoot="$PWD/references/Hexalith.Builds"
for v in verify_sdk_gates verify_catalog_builder verify_owner_package_lock_reader; do
  python3 -B "tests/catalog-builder/$v.py" --builds-root "$HexalithBuildsRoot" --evidence "$TMPDIR/$v"
done
dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -c Release
CHECK
```

Require agreement on all generated identities, zero omitted required tests and a named refusal when a scratch archive is replaced. Inspect the actual hosted results for the same SHA separately. Use the [CI readback](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row). Resolve the failed Platform source check recorded by 3.18. Neither this graph audit nor any Platform source release qualifies the executor.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [recorded blockers](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#evidence-at-the-stop).
- Evidence — [success measures](../../../success-measures.md) and the 2026-12-31 SM-3 observations for Story 3.12.
- Procedure — [tuple preparation](../../../../../eng/tuple-source-preparation.md) and [catalog qualification](../../../../../docs/package-catalog-qualification.md).

## Notes

- High risk. All owner builds consume this graph. Recheck a clean consumer without sibling fallbacks. This is the ordinary runner baseline. The candidate-capable successor must observe the 3.29 freeze and 3.30 requalification order.
