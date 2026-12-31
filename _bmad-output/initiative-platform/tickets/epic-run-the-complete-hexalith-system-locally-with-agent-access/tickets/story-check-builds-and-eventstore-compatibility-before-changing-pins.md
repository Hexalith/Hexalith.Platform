---
id: 19
type: story
title: "Check Builds and EventStore compatibility before changing pins"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R5, R7, R19]
invariants: [C1, C2]
context: [_bmad-output/initiative-platform/success-measures.md, eng/tuple-source-preparation.md, docs/package-catalog-qualification.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-record-sm-2-evidence-across-every-workspace-result.md]
after: ['1.2', '1.4', '2.14']
refined: true
hitl: false
risk: medium
---

# Check Builds and EventStore compatibility before changing pins

## Description

**Repositories** · Hexalith.Platform owns the comparison. Hexalith.Builds owns producer and catalog identities. Hexalith.EventStore owns the released declaration and Contracts identities.

**Depends on** · 1.2, 1.4, 2.14.

Use the existing readers from 1.2, 1.4 and 2.14. Deliver a dated, redacted compatibility matrix and a repeatable read-only check in Platform. Use committed Git objects, verified release inputs and disposable copies. Use the existing offline cache where available. Distinguish an unavailable archive or tag from evidence of a mismatch. No pin edits, generated lock updates, fabricated releases, remote writes or runtime work.

## Requirements

- **R5** · WHEN comparing the SM-3 snapshot with current HEAD, Platform shall identify each root revision and its direct Platform, Builds, EventStore, declared CLI and observed executor identities separately.
- **R19** · WHEN comparing a Builds release, Platform shall report agreement across tag commit, producer, gitlink, range, manifest, CLI version plus commit, signed archive hash, tool lock and catalog blob.
- **R7** · WHEN resolving EventStore, Platform shall compare the catalog selection with owner package hashes, release tag, declaration snapshot, provenance and active source independently.
- **R5** · IF any identity is missing or crossed, THEN the check shall identify the failing input even when the file AppHost verifier passes.
- **R19** · WHEN reporting the result, Platform shall give 3.20 one evidence-backed release set with ordered changes or the exact unavailable input and responsible repository.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope.
- Preserve the [Epic 3 decisions](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#recovery-order-for-all-seven-modules) and historical evidence.

## Verification

From Platform verify the fixed evidence first. In a separate clean direct-only Platform copy repeat the remaining commands inside `run-with-temp bash` at `39bd15134c42c078ceacfea55f05c0286c969fee` and the current committed revision. Preserve exit codes independently. The final audit is expected to refuse the snapshot.

```bash
run-with-temp python3 -B evidence/story-3-12-platform/2026-12-31/verify.py
git rev-parse HEAD
python3 -B eng/builds_tuple.py
git -C references/Hexalith.Builds rev-parse "$(jq -r .releaseTag eng/builds-tuple.json)^{commit}"
git -C references/Hexalith.Builds show "$(python3 -B eng/builds_tuple.py):Props/Directory.Packages.props" | grep '<HexalithEventStoreVersion '
jq '.packages[] | select(.id | startswith("Hexalith.EventStore."))' eng/owner-packages.lock.json
jq .eventstore src/Hexalith.Platform.Composition/Declarations/provenance.json
dotnet tool restore
dotnet tool run hexalith-module -- --version
run-with-temp python3 -B eng/verify-platform-pins.py
run-with-temp bash -ec 'python3 -B eng/run_tuple_ci.py --audit-only --suite current --evidence "$TMPDIR/audit"'
```

- **R5/R19** · Snapshot CLI 6.25.1+`29b3dcba` versus gitlink `2d3665a6` (v6.27.1 in the sibling Builds tag store, verify independently). Reproduce the published-artifacts refusal in isolation. Record missing local tags separately from conflicting commits. Check the release tag for each proposed producer. Compare the five recorded roots against their own tool and managed CI source, including Tenants' missing local CLI.
- **R7** · Expect 8.2.0 versus released 8.0.0 at `2ecaf16c` and direct source `23bcf15b`. Record source `HXP020` (`0x80131053`) separately from package snapshot refusal. The exception alone cannot identify the loaded body.
- **R19** · Compare restoring the published tool's matching catalog with adopting an evidenced newer producer. Check the full affected owner family, Aspire, Dapr, UniqueIds, source and package compatibility and candidate capability. A matching version string or local tag supplies no qualification. Repeat the check twice for identical normalized output. With disposable inputs cross the CLI source and the EventStore snapshot independently. Both must fail by name. Retain the exact replay command, matrix, before/after Git status and next action. Without a supported target record the specific blocker in the result and keep 3.20 blocked. Do not select an unverified version by default.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [recorded blockers](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#evidence-at-the-stop).
- Evidence — [success measures](../../../success-measures.md) and the 2026-12-31 SM-3 observations for Story 3.12.
- Procedure — [tuple preparation](../../../../../eng/tuple-source-preparation.md) and [catalog qualification](../../../../../docs/package-catalog-qualification.md).

## Notes

- Medium risk. A guessed release selection propagates to all five roots. Compare the resulting change list against the generated files inventory before handoff.
