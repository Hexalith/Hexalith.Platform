---
type: migration
title: "Method 6 to 7 — preserve three Platform specifications"
status: done
created: 2026-12-24
---

# Preserve three Platform specifications

The user approved migration on 2026-12-24. The three specifications now live in the [Platform initiative](../initiative-platform/initiative-platform.md) and its companions. The Timesheets reader uses the initiative and five supporting files. All 35 offline preparation tests passed in the rehearsal and in the working tree.

## Verification record

- Local checkpoint `cd7e0b60` preserves the setup and approved plans. The Git-ignored backup below preserves the source tree. No workspace move, external publication or deployment occurred.
- The Method migration ran on a disposable copy. The stock parser needed the capability introduction moved out of the list and the Rancher approval preserved as a companion. Git moves and verified file copies applied the result to the checkout.
- Compared every original intent and success condition with its target. The seven custody pairs match R16–R22. The twelve Platform pairs match R23–R34. Checked constraints, exclusions, rationale, success measures, open questions, the six Rancher sections and all three log bodies. The old folders are gone. Capability numbers remain as provenance in requirement labels and logs.
- Compared ticket reader output against the backup. All 175 initiative records and the empty backlog match, and every epic and ticket coverage reference resolves. Epic 13 uses its own E13-REQ identifiers. The active initiative remains `initiative-platform`.
- All new local Markdown links and changed anchors resolve. The initiative's sources and companions exist. Updated the three external documentation links, Timesheets input hashes and Git text attributes together. Historical citations, archived files, retained plan hashes, other standalone specifications and unrelated implementation evidence remain in place.
- These checks cover migration and preparation only. Runtime qualification and deployment approval remain separate.

The custody companion moved from `implementation-plan.md` to [custody-implementation.md](../initiative-platform/custody-implementation.md). The original basename matched the preview layout detector for ticket plans. The file remains beside the initiative with its body intact.

## Approved plan

### Timesheets dependency before migration

`eng/timesheets-deployment/prepare.py:59` lists `_bmad-output/initiative-platform/spec-platform/spec-platform.md` as a required input. Lines 235 and 277 collect and read it. Line 366 checks the inputs again. Removing it breaks plan generation. Coordinate a separate change to read the initiative and the supporting contract files, retain input hashing, update `.gitattributes:248` for the new contract paths, and run `eng/timesheets-deployment/test_prepare.py` against the proposed layout. Require that verification before enabling the move. Keep historical plan hashes intact.

## Scope and baseline

The [December 4 migration](migration-v6-v7.md) is complete. This follow-up covers only the three specification folders directly under `_bmad-output/initiative-platform/`. Retain the repo store, active initiative, other specs, implementation artifacts, archives, existing ticket IDs, statuses and plans. No repository split or workspace move. The existing ticket reader found 175 initiative tickets and zero loose backlog tickets, including seven in progress and three in review in the initiative. No story conversion is needed.

The local, Git-ignored backup `.v6-v7-migration-backup-20261224-1402/` holds the pre-cleanup `_bmad/` and all 28,674 files in the output tree before the new plans. A recursive comparison of the output copy passed. Preserve the backup and the completed migration record.

## Proposed mapping

All paths below start in the initiative folder. Keep existing R1–R15 unchanged. The new numbers assume custody goes first. Recheck the highest ID before execution.

| Source folder | Initiative changes | Files to move beside the initiative |
|---|---|---|
| `spec-ext-secrets-1-interaction-custody` | Map CAP-1 through CAP-7 to R16 through R22 in order. Preserve seven constraints, two exclusions, open questions and success criteria. | `custody-binding-contract.md`, `implementation-plan.md` |
| `spec-kubesphere-to-rancher` | Preserve the approval, scope, six sections and work order verbatim in a linked companion. Record the approved boundaries and reference in the initiative and Epic 4. | Move the original body to `rancher-migration-approval.md` and preserve its metadata. |
| `spec-platform` | Map CAP-1 through CAP-12 to R23 through R34 in order. Cross-reference the corresponding R1–R12 and FR-1 through FR-12. Preserve the canonical contract statement, 39 constraints and 11 exclusions. | `acceptance-criteria.md`, `brownfield.md`, `glossary.md`, `sequencing.md`, `success-measures.md` |

For each folder, merge the same-named Markdown file into `initiative-platform.md` with its rationale, success measures and sources. Append the three `.memlog.md` histories to the initiative log in source order with provenance. The source set contains 13 tracked files. Use Git moves for companions and preserve each original in the backup.

## Preparation before the automatic step

1. Preserve the text at `spec-platform/spec-platform.md:31` with the FR mapping and the acceptance criteria link outside the capability list. The parser flags that sentence as an invalid entry. Preserve the introductory contract statement explicitly.
2. Save the Rancher companion before consolidation. The parser sees zero capabilities and zero constraints in that document. Its custom headings carry the actual approval. Link to `sprint-change-proposal-2026-10-01/sprint-change-proposal-2026-10-01.md` and check the Epic 4 entry in `tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/tickets.toml:423`.
3. Resolve overlapping CAP-1 through CAP-7 before automatic renumbering. Check each citation against its source and replace it with the source-specific ID. The shared scope includes eight files under the following folders.
   - `architecture-platform-2026-09-27/reviews/` — `review-story-6-1-reality.md`, `update-2026-09-28-r3/review-reconcile.md`, `validate-2026-09-28/review-rubric.md`
   - `prd-platform-2026-09-27/` — `review-consistency.md`, `validate-2026-09-28/previous-validation-report.md`
   - The main sprint change proposals dated 2026-11-19 (architecture validation), 2026-11-22 (production requirements) and 2026-11-29.
4. Repair stale source links in the proposed copy. The custody architecture now lives in `architecture-ext-protection-1-custody-2026-10-18/architecture-ext-protection-1-custody-2026-10-18.md`. The two PRD sources now live in `prd-platform-2026-09-27/` as `prd-platform-2026-09-27.md` and `addendum.md`.
5. After approval, rehearse the Method fold in an isolated copy. Inspect the ID map, every changed path, unresolved companions and any skipped folder. Keep the completed December 4 report, historical evidence and archives unchanged. Use the reviewed mapping for live references only.

## External references

Update the live contract link in `eng/timesheets-deployment/platform-managed-operations.md:6` to the initiative constraints, and `eng/cluster-management/README.md:9` to the Rancher companion in the coordinated reader change. The old sequencing path in `docs/contracts/shared-infrastructure-currency-policy-v1.md:23` already predates the current layout. Its proposed destination is `_bmad-output/initiative-platform/sequencing.md#production-entry-gates`.

Historical references to the older specs directory remain unchanged. These include `eng/timesheets-deployment/plan.json:153`, `evidence/staging-secrets/4-15-planning-inputs/` (ARCHITECTURE-SPINE.md line 518 and epics.md lines 7–12), and the following documents under `docs/implementation/`.

- `ext-secrets-1-semantic-provider-2026-10-22/` — source-inventory.json line 404 and final-source-inventory.json line 1535.
- `ext-secrets-1-erasure-authority-decision-2026-10-20.md` line 17.
- `ext-secrets-1-erasure-authority-2026-10-20/` — OWNER-APPROVAL.md line 18, VALIDATION.md line 15 and SHA256SUMS lines 12–15.

## Acceptance checks

- [x] Inventory, output backup comparison, baseline ticket read and parser inspection.
- [x] Verify all 19 capability mappings, constraints, original acceptance criteria, Rancher approval and all three histories against the backup. Check every companion and source link.
- [x] Recheck ticket coverage, all statuses, both ticket counts and active initiative. Check for remaining pre-release folders and unmapped capability references outside archives, history and source labels.
- [x] Verify the Timesheets reader, attributes, live links and changed files. Record results here. Keep this plan in draft while any reader or preservation check remains open.
