---
id: 15
type: story
title: "Align and qualify the exact Registry source selection"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-02, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/candidate-and-attachment-policy-v1.md, eng/tuple-source-preparation.md, docs/package-catalog-qualification.md]
after: [14]
refined: true
hitl: true
risk: high
---

# Align and qualify the exact Registry source selection

## Description

**Owner release and CI authorization required**

**Repository owner** · Platform · tuple and CI with Works and EventStore

The owners approve one exact candidate for component preparation after Platform adopts the released inputs and Works selects its coordinator.

Requires [13.14 · Release the approved owner inputs in dependency order](story-release-the-approved-owner-inputs-in-dependency-order.md).

## Requirements

- **E13-REQ-01 — Alignment:** Platform shall bind the reviewed deployed Works revision and released SDK to the same approved Builds selection.
- **E13-REQ-01 — Coordinator:** Works shall pin the resulting Platform commit in a separately verified coordinator revision.
- **E13-REQ-02 — Reproducibility:** The owners shall bind both planned starts to one exact catalog and source manifest.
- **E13-REQ-06 — Qualification:** IF exact-source CI or required owner evidence is missing, THEN Platform shall withhold infrastructure readiness.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

The board hold and the protected decision are separate. Verify both before acting. Keep Story 13.2 and Step 5b on hold.

## Verification

| Input or condition | Required observation |
| --- | --- |
| Approved stable inputs | Verify committed direct links, delivered CiCd bytes, release tags, archives, tool, declarations, locks, SDK defaults, apphost pins, catalog counts and eight re-reviewed guards. |
| Product versus coordinator | Platform pins the clean deployed Works product. Its distinct coordinator selects that Platform commit. Reject any unexplained product delta. |
| Release and source builds plus exact-source CI | Require joined HTTP and startup inventories, prebuild and launcher byte checks, no missing suites or skips, owner G1, AD-26 and G5 evidence and matching 21-intent catalogs with all seven Registry grants, including `works.registry-conflict`. Verify [live replay](story-qualify-the-live-registry-before-the-works-race.md#verification) separately in 13.2. |
| Changed candidate, provider, merge result or newer failed attempt | Invalidate dependent evidence, repeat affected checks and require fresh agreement. Local audit confers no candidate acceptance. |

Verify by running the following checks from Platform under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). These commands are gated. New commands and suites are deliverables of this ticket or its prerequisites.

```bash
python3 -B eng/verify-platform-pins.py --catalog "$HexalithBuildsRoot/Props/Directory.Packages.props"
python3 -B eng/owner_packages_lock.py --check
for check in verify_sdk_gates verify_catalog_builder verify_owner_package_lock_reader
do
  python3 -B "tests/catalog-builder/$check.py" --builds-root "$HexalithBuildsRoot" --evidence "$EVIDENCE/$check"
done
python3 -B eng/run_tuple_ci.py --audit-only --suite current --evidence "$EVIDENCE/tuple"
python3 -B eng/verify_works_registry_readiness.py --stage candidate --output "$EVIDENCE/candidate"
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), Platform AD-6 and AD-14
- Acceptance — [Story 13.1 verification](story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
- Scope — [Proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md) and [readiness checks](../../../../../docs/implementation/story-13-1-readiness.md)

## Notes

**Human gate.** Require verified release receipts and scope for source adoption and CI. Collect final approval references from Platform, Works and EventStore, including the independent observer, allowed controls, two isolated scopes and no competing reader or writer. Use the existing tuple and package procedures. Review generated deltas and commit before checking the clean selection. Never hand-edit generated files.

After committing the links and pins, use `python3 -B eng/builds_tool_lock.py` when Builds changes, then `python3 -B eng/owner_packages_lock.py`. Stage the resulting locks and declarations, generate the binding with `python3 -B eng/prepare_tuple_sources.py binding --source "$(git write-tree)" --output "$TMPDIR/current-tuple-source.json"` and install the generated result as `eng/current-tuple-source.json` before the final commit.

Refresh the Works coordinator last. Compare product files independently of its Platform link, verify CiCd rendering and pin source identities. Require the exact candidate CI aggregate including source resolution, host evidence and all tuple suites. Run focused Release tests separately where the solution or CI omits them. Preserve release versus merge-result identities. No hosted deployment exercise or parity workflow. Run the verification block above from the final clean Platform copy.

High risk. A coordinator can silently change the product. Also compare loaded package hashes against both source and final execution inventories.
