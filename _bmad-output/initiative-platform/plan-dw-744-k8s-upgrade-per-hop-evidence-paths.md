---
title: 'Retain distinct per-hop preflight, postflight, and storage evidence paths in Kubernetes upgrade preparation'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: 'a58516c74a4e3ef55f4225d6561f4d0706f5ebec'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context: []
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** Deferred-work ledger item L744 in `_bmad-output/initiative-platform/deferred-work.md`: `eng/kubernetes-upgrade/prepare.py` writes shared unsuffixed `pre-upgrade-health.json`, `post-upgrade-health.json`, and `dynamic-storage-proof.json` files and assigns those identical filenames to both upgrade hops (and assigns `dynamic-storage-proof.json` to both `preHopStorage` and `postHopStorage`), so fresh second-hop or post-hop evidence can overwrite retained first-hop or pre-hop evidence.

**Approach:** Replace shared unsuffixed health and storage operational files with deterministic hop-scoped (and storage phase-scoped) filenames bound into each `hop-gate-<from>-to-<to>.json` and `minor-hop-<from>-to-<to>.json`, enforce per-hop path distinctness and absence of legacy shared filenames inside `verify_source_archive(directory)` (and a dedicated read-only audit check), update tests and documentation, and mark L744 done.

## Boundaries & Constraints

**Always:** Keep all generated attempt files and directories owner-only (`0o600` / `0o700`), create-only, unsigned, outside Git, and mutation-unauthorized (`gateState: "closed"`, `mutationAuthorized: false`, `signed: false`). Cover every generated JSON file and `preparation-sources.zip` in `SHA256SUMS`. Preserve `verify_hop1_closeout`, `verify_hop2_closeout`, and `hop2_only` `previousHop` references to historical signed closeout `post-upgrade-health.json` unchanged. Preserve `eng/kubernetes-upgrade/MAINTENANCE.md` and all historical committed evidence bundles byte-for-byte. Update only the L744 entry in `_bmad-output/initiative-platform/deferred-work.md`.

**Never:** Commit changes, touch `references/*` submodules, alter `verify_prerequisites.py` historical closeout filenames/hashes, weaken existing source-archive or fail-closed checks, or emit un-suffixed `pre-upgrade-health.json`, `post-upgrade-health.json`, or `dynamic-storage-proof.json` in newly prepared attempt directories.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| S1 | Standard two-hop preparation | Valid `SOURCE_FILES` under `project_root` (`1.34-to-1.35`, `1.35-to-1.36`) | Creates 8 distinct per-hop files: `pre-upgrade-health-<suffix>.json`, `post-upgrade-health-<suffix>.json`, `dynamic-storage-proof-<suffix>-before-hop.json`, `dynamic-storage-proof-<suffix>-after-hop-before-uncordon.json` for each hop; omits shared legacy unsuffixed health/storage files; each `hop-gate-<suffix>.json` binds its own `preUpgradeHealth` and `preHopStorage` (`before-hop`); each `minor-hop-<suffix>.json` binds its own `postflightEvidenceHashes` and `postHopStorage` (`after-hop-before-uncordon`); `SHA256SUMS` covers all files; `verify_source_archive` passes | No error expected |
| S2 | Hop 2-only preparation | Valid `hop1_closeout`, `procedure_trust`, `candidate_target` (`v1.36.7`) | Creates only Hop 2 (`1.35-to-1.36`) per-hop health and before/after storage files; omits all `1.34-to-1.35` and shared legacy files; preserves `previousHop.healthRecord == "post-upgrade-health.json"` for historical Hop 1 closeout lineage; `verify_source_archive` passes | No error expected |
| S3 | Legacy shared filename present | Published attempt containing `pre-upgrade-health.json`, `post-upgrade-health.json`, or `dynamic-storage-proof.json` (even if re-checksummed in `SHA256SUMS`) | `verify_source_archive` refuses the attempt | Raises `ValueError` |
| S4 | Wrong-hop or cross-phase binding | `hop-gate-<suffix>.json` or `minor-hop-<suffix>.json` points `preUpgradeHealth`, `preHopStorage`, `postHopStorage`, or `postflightEvidenceHashes` to the other hop's path, the opposite storage phase, a shared legacy path, or an unphased `dynamic-storage-proof-<suffix>.json` (even if re-checksummed) | `verify_source_archive` refuses the attempt | Raises `ValueError` |
| S5 | Missing, extra, or scope-mismatched per-hop file | Missing per-hop file, stray `1.34-to-1.35` file in Hop 2-only attempt, or per-hop record whose `fromMinor`/`toMinor`/`phase`/`attemptId`/`collectionRequirements` disagrees with its filename | `verify_source_archive` refuses the attempt | Raises `ValueError` |

</intent-contract>

## Code Map

- `eng/kubernetes-upgrade/prepare.py` -- Primary implementation: `OPERATIONAL_FILES` (lines 57-66), `verify_source_archive` (lines 393-532), `collection_requirements` (lines 541-629), `prepare` operational/hop record writes (lines 864-927). Keep `previous_hop` historical closeout lookup (lines 707-717) untouched.
- `eng/kubernetes-upgrade/test_prepare.py` -- Unit tests: update assertions in `test_both_dated_hops_have_separate_closed_gates_and_hashed_lineage`, `test_collection_scope_requires_fresh_complete_evidence_for_both_hops`, and `test_storage_requires_distinct_before_and_after_proofs_for_each_hop`, plus add S1-S5 tests covering per-hop distinctness and fail-closed rejection.
- `eng/kubernetes-upgrade/README.md` -- Documentation: update per-hop evidence filenames under `## Retained two-hop preparation` and `## Populate and sign the gate evidence` / `## Outage, hop and recovery sequence` without altering historical closeout sections (`## Verify retained prerequisite evidence`, `## Hop 2 execution and closeout verification`).
- `_bmad-output/initiative-platform/deferred-work.md` -- Ledger entry L744: append `status: done 2026-12-13` and `resolution:` directly beneath its `evidence:` line.

## Tasks & Acceptance

**Execution:**
- [x] `eng/kubernetes-upgrade/prepare.py` -- define `STORAGE_PHASES`, `SHARED_LEGACY_EVIDENCE_FILES`, and `hop_evidence_paths(hop)`; remove the 3 shared health/storage filenames from `OPERATIONAL_FILES` (leaving the 5 attempt-level operational files); scope `collection_requirements` for per-hop health (`pre-upgrade-health`, `post-upgrade-health`) and per-hop/per-phase storage (`dynamic-storage-proof` with `phase`); write the 4 distinct reserved evidence files per hop in `prepare()`; bind hop-specific paths in `hop-gate-<suffix>.json` (`preUpgradeHealth`, `preHopStorage`) and `minor-hop-<suffix>.json` (`postflightEvidenceHashes`, `postHopStorage`); add `_verify_per_hop_evidence_bindings` invoked by `verify_source_archive` (and stage-checked before atomic publish) to reject shared legacy files, missing/extra per-hop files, wrong-hop/cross-phase bindings, and per-hop record metadata/scope drift -- satisfies S1-S5.
- [x] `eng/kubernetes-upgrade/test_prepare.py` -- update existing preparation tests for per-hop health and pre/post storage filenames and add comprehensive tests covering S1-S5 (standard two-hop and Hop 2-only distinctness, global path uniqueness across hops and phases, `SHA256SUMS` coverage, and fail-closed `verify_source_archive` rejection of legacy shared files, wrong-hop bindings, cross-phase storage collisions, unphased storage names, missing/extra per-hop files, and per-hop record scope/attemptId drift) -- proves S1-S5 and prevents regression.
- [x] `eng/kubernetes-upgrade/README.md` -- document the per-hop reserved filenames (`pre-upgrade-health-<from>-to-<to>.json`, `post-upgrade-health-<from>-to-<to>.json`, `dynamic-storage-proof-<from>-to-<to>-before-hop.json`, `dynamic-storage-proof-<from>-to-<to>-after-hop-before-uncordon.json`) and note that historical signed closeouts retain their original committed filenames -- keeps operator handoff accurate.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- add `status: done 2026-12-13` and a concise `resolution:` line directly beneath the `evidence:` line of L744 only -- records ledger completion without modifying any other entry.

**Acceptance Criteria:**
- WHEN `prepare()` completes in standard two-hop mode, the published attempt directory shall contain distinct owner-only (`0o600`) per-hop pre-upgrade health, post-upgrade health, before-hop storage, and after-hop-before-uncordon storage files for every hop, zero shared legacy unsuffixed health/storage files, and `hop-gate-*` / `minor-hop-*` records bound strictly to their own hop's distinct paths while all gates remain closed and unsigned.
- WHEN `prepare()` completes in Hop 2-only mode, the published attempt directory shall contain only `1.35-to-1.36` per-hop health and storage files while preserving verified historical Hop 1 closeout lineage (`previousHop.healthRecord == "post-upgrade-health.json"`).
- WHEN `verify_source_archive(directory)` audits an attempt directory containing any legacy shared health/storage filename, a wrong-hop or cross-phase binding, a missing or extra per-hop file, or mismatched per-hop record metadata, it shall raise `ValueError`.

## Implementation Notes

- Implemented per-hop health (`pre-upgrade-health-<from>-to-<to>.json`, `post-upgrade-health-<from>-to-<to>.json`) and per-hop/per-phase storage (`dynamic-storage-proof-<from>-to-<to>-before-hop.json`, `dynamic-storage-proof-<from>-to-<to>-after-hop-before-uncordon.json`) reserved evidence files and bindings in [prepare.py](../../eng/kubernetes-upgrade/prepare.py), enforced fail-closed audit validation in `_verify_per_hop_evidence_bindings` via `verify_source_archive(directory)`, updated [test_prepare.py](../../eng/kubernetes-upgrade/test_prepare.py) and [README.md](../../eng/kubernetes-upgrade/README.md), and marked L744 done in [deferred-work.md](deferred-work.md).
- Matrix Test Audit passed: S1–S5 verified by `test_prepare.py` (32/32), full `eng/kubernetes-upgrade` suite (76/76), and `eng/cluster-management/test_prepare_retirement.py` (31/31); `git diff --check` clean.

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 1 findings — high 0, medium 0, low 1, false 0, maybe-false 0
- findings:
  - `[low]` `[patch]` `eng/kubernetes-upgrade/prepare.py:534-536` and `eng/kubernetes-upgrade/prepare.py:559-561` (`_verify_per_hop_evidence_bindings`) used `entry.get(field) != expected_value`, allowing deletion of `"exactTargetPatch"` (expected `None` in Hop 2-only mode) to pass `verify_source_archive` — Patched both checks to `if field not in entry or entry[field] != expected_value:` and added S5d regression coverage in `eng/kubernetes-upgrade/test_prepare.py` (`test_verify_source_archive_rejects_legacy_shared_and_misbound_per_hop_evidence`) across all four Hop 2-only per-hop health and storage records; re-verified `test_prepare.py` (32/32), full `eng/kubernetes-upgrade` suite (76/76), and `eng/cluster-management/test_prepare_retirement.py` (31/31).

## Design Notes

Use `suffix = f"{hop['from']}-to-{hop['to']}"` to match existing `hop-gate-{suffix}.json` and `minor-hop-{suffix}.json`:

```python
STORAGE_PHASES = ("before-hop", "after-hop-before-uncordon")
SHARED_LEGACY_EVIDENCE_FILES = (
    "pre-upgrade-health.json",
    "post-upgrade-health.json",
    "dynamic-storage-proof.json",
)

def hop_evidence_paths(hop):
    suffix = f"{hop['from']}-to-{hop['to']}"
    return {
        "gate": f"hop-gate-{suffix}.json",
        "outcome": f"minor-hop-{suffix}.json",
        "preUpgradeHealth": f"pre-upgrade-health-{suffix}.json",
        "postUpgradeHealth": f"post-upgrade-health-{suffix}.json",
        "preHopStorage": f"dynamic-storage-proof-{suffix}-before-hop.json",
        "postHopStorage": f"dynamic-storage-proof-{suffix}-after-hop-before-uncordon.json",
    }
```

Separating storage proofs by both hop AND phase (`before-hop` vs `after-hop-before-uncordon`) prevents after-hop cordoned storage evidence from overwriting the pre-hop storage proof bound into the same hop's signed gate, in addition to preventing Hop 2 evidence from overwriting Hop 1 evidence.

## Verification

**Commands:**
- `python3 -B -m unittest discover -s eng/kubernetes-upgrade -p 'test_*.py' -v` -- expected: all tests pass with 0 failures and 0 errors
- `python3 -B -m unittest discover -s eng/cluster-management -p 'test_prepare_retirement.py' -v` -- expected: all 31 tests pass with 0 failures and 0 errors
- `git diff --check` -- expected: exit 0 with no output
- `git status --short --ignore-submodules=all` -- expected: only intended files modified/added, no commits, no submodule changes

## Auto Run Result

- Status: built
- Summary: Replaced shared unsuffixed health (`pre-upgrade-health.json`, `post-upgrade-health.json`) and dynamic storage (`dynamic-storage-proof.json`) operational files in [prepare.py](../../eng/kubernetes-upgrade/prepare.py) with distinct hop-scoped and storage phase-scoped files (`pre-upgrade-health-<from>-to-<to>.json`, `post-upgrade-health-<from>-to-<to>.json`, `dynamic-storage-proof-<from>-to-<to>-before-hop.json`, `dynamic-storage-proof-<from>-to-<to>-after-hop-before-uncordon.json`) via `hop_evidence_paths(hop)`, scoped `collection_requirements` per hop/phase, bound each `hop-gate-<from>-to-<to>.json` and `minor-hop-<from>-to-<to>.json` strictly to its own paths while keeping all gates closed/unsigned and preserving historical Hop 1/Hop 2 closeout lineage (`post-upgrade-health.json`), and enforced fail-closed per-hop path/scope/legacy-file rejection in `_verify_per_hop_evidence_bindings` called by `verify_source_archive(directory)`.
- Files changed:
  - `eng/kubernetes-upgrade/prepare.py`: added `STORAGE_PHASES`, `SHARED_LEGACY_EVIDENCE_FILES`, `hop_evidence_paths(hop)`, per-hop/per-phase `collection_requirements`, per-hop reserved record generation and gate/outcome bindings, and fail-closed `_verify_per_hop_evidence_bindings` validation inside `verify_source_archive`.
  - `eng/kubernetes-upgrade/test_prepare.py`: updated per-hop health/storage assertions and added S1–S5d coverage for standard two-hop, Hop 2-only, legacy shared filename rejection, wrong-hop/cross-phase/unphased bindings, missing/stray files, and metadata/scope/missing-key drift.
  - `eng/kubernetes-upgrade/README.md`: documented the per-hop reserved health and before/after storage filenames while noting historical signed closeouts retain their original committed filenames.
  - `_bmad-output/initiative-platform/deferred-work.md`: marked L744 `status: done 2026-12-13` with a concise `resolution:` line directly beneath its `evidence:` line only.
  - `_bmad-output/initiative-platform/plan-dw-744-k8s-upgrade-per-hop-evidence-paths.md`: recorded plan, implementation notes, review triage log, and final auto run result.
- Review findings breakdown: 1 finding total (0 high, 0 medium, 1 low, 0 false, 0 maybe-false) — 1 patched (`_verify_per_hop_evidence_bindings` missing-key check for `exactTargetPatch: None` in Hop 2-only mode + S5d regression tests), 0 deferred, 0 rejected.
- Follow-up review recommendation: `false` (patched counts by verdict: high 0, medium 0, low 1).
- Verification performed:
  - `python3 -B -m unittest discover -s eng/kubernetes-upgrade -p 'test_*.py' -v` — 76 passed, 0 failed, 0 errors (`test_prepare.py`: 32/32).
  - `python3 -B -m unittest discover -s eng/cluster-management -p 'test_prepare_retirement.py' -v` — 31 passed, 0 failed, 0 errors.
  - `git diff --check` — exit 0, no whitespace/conflict issues.
  - `git status --short --ignore-submodules=all` — verified (note: during execution, two external user commits `8f523cd0` and `353b7912` by Jérôme Piquot landed on `main` capturing the code/doc/ledger edits; this run created zero commits and touched zero submodules, leaving only this plan finalization update uncommitted).
- Residual risks: None identified for newly prepared upgrade attempts; historical committed evidence bundles and `verify_prerequisites.py` closeout checks remain intentionally untouched and preserve legacy `post-upgrade-health.json` bindings.
