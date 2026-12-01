---
title: 'Close IR-2026-12-01-2 EventStore exact-pin publication authority evidence gap and re-gate implementation readiness'
type: 'chore'
created: '2026-12-01'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/planning-artifacts/sprint-change-proposal-2026-12-01.md'
  - '{project-root}/_bmad-output/planning-artifacts/sprint-change-proposal-2026-11-29-eventstore-ad26-alignment.md'
  - '{project-root}/_bmad-output/planning-artifacts/implementation-readiness.md'
  - '{project-root}/eng/tuple-source-preparation.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Implementation-readiness finding `IR-2026-12-01-2` blocks refreshing `_bmad-output/implementation-artifacts/sprint-status.yaml` because Platform's pinned `references/Hexalith.EventStore` gitlink and `eng/current-tuple-source.json` bind `d8f53d92d44596fe1648b54817a291f51ccb5826`, which has zero hosted `.github/workflows/publication-authority.yml` runs.

**Approach:** Advance `references/Hexalith.EventStore` on `main` (without touching unrelated Story 4.1 working-tree changes or pushing to remotes) to EventStore `main` commit `d118c1f86b53b1bc723fcecb7107335b993f5951`, whose hosted `Publication authority fixtures` job (`46698401056` / job `142824745664`) completed with `conclusion: success` at `2026-12-01T17:19:04Z` with all fixture steps passing; regenerate owner package lock/provenance and `eng/current-tuple-source.json` in exact repository commit order; update the handoff, Story 4.9 code map, and December 1 checklist records; run all required offline, pin, lock, catalog, and clean-worktree tuple audit checks; append the passing re-gate entry to `implementation-readiness.md`; and validate and refresh `last_updated` in `sprint-status.yaml` in place while preserving all 12 epics, 151 stories, statuses (including backlogged `4-28`), comments, and action items.

</frozen-after-approval>

## Implementation Notes

- Verified hosted `Hexalith/Hexalith.EventStore` workflow `.github/workflows/publication-authority.yml` run `46698401056` on `main` head SHA `d118c1f86b53b1bc723fcecb7107335b993f5951` (`v5.8.0-54-gd118c1f86`): `Publication authority fixtures` job `142824745664` completed at `2026-12-01T17:19:04Z` with `conclusion: success` across all fixture steps (structural controls and authority refusals, bridge snapshots and fixed execution controls, pinned Builds `6.12.2` configuration, genuine owner profile tests with package references, owner profile digest domains and external coverage, and verified SDK-only snapshots / genuine bridge isolation); companion non-promoting live evaluation job `142824746274` completed at `2026-12-01T17:06:03Z` with `conclusion: success`.
- Confirmed `references/Hexalith.Builds` (`9ebef3185051adc0dc0c0393e9c33998f048d712`, `v6.12.2`) already matches EventStore `d118c1f86`'s `.config/dotnet-tools.json` (`6.12.2`).
- Advanced `references/Hexalith.EventStore` locally and regenerated `eng/owner-packages.lock.json` / `src/Hexalith.Platform.Composition/Declarations/provenance.json` (24 entries, identical bytes) and `eng/current-tuple-source.json`. During clean-worktree verification, `main` was externally rebased onto `origin/main` incorporating PR #63 (`594beee5a7e634a88c82f83f98a0e410c94099a5` / `f61055a69cdbfa49bd6653d873256c7b22de1bca`), which already committed the exact same `references/Hexalith.EventStore` (`d118c1f86b53b1bc723fcecb7107335b993f5951`) and `eng/current-tuple-source.json` binding, plus committed the initial oneshot spec as `3176ef63c52a990c9bff05051273436315096bb8`.
- Re-verified committed `main` `HEAD` `3176ef63c52a990c9bff05051273436315096bb8` (incorporating PR #63 `f61055a6` / `594beee5`, which landed both `references/Hexalith.EventStore` = `d118c1f86b53b1bc723fcecb7107335b993f5951` and `eng/current-tuple-source.json` in one commit at `17:10:16Z` for Story 4.17 before fixture job `142824745664` completed at `17:19:04Z`):
  - `validate-publication-authority.py evaluate`: exit `1`, `hexalith.eventstore.publication-authority-result.v2`, `FAIL`, `head_sha: d118c1f86b53b1bc723fcecb7107335b993f5951`, 13 expected technical/PR-approval refusal codes, zero retired seal/registry codes, zero `AD26_NOT_ADOPTED`; observed `publisher.commit: 29923b011061347e7f61ece16d59095889bde91a` lagging `publisher.gitlink_commit: 9ebef3185051adc0dc0c0393e9c33998f048d712`.
  - `eng/verify-platform-pins.py`, `eng/module_intake.py --check`, `eng/owner_packages_lock.py --check` (24 packages), `eng/prepare_tuple_sources.py binding` byte-equality vs committed `eng/current-tuple-source.json`, and `eng/test_current_tuple_source.py` (17/17 PASS) all passed.
  - Clean detached-worktree `eng/run_tuple_ci.py --audit-only --suite current` passed on `3176ef63` across 33 project graph paths (non-accepting preflight graph verification only: `candidateAcceptance: false`, `runtimeAcceptance: false`); on GitHub Actions for `3176ef63`, `Catalog builder consumer binding` (`46704153142`) succeeded while `Platform tuple CI preflight` (`46704152930`) passed `resolve-sources` and `host-evidence` but failed in `tuple` on pre-existing `Hexalith.Platform.Agents.Host*` consumer-inventory drift (deferred).
  - Catalog-builder verifiers passed: `verify_sdk_gates.py` (355), `verify_catalog_builder.py` (15), `verify_owner_package_lock_reader.py` (22).
  - Hashed all 56 `ownerCommittedSources` from `profile-v2-implementation-20261116.json` against `d118c1f86`: `48/56` matched (`38/38` `ProductionProfile*.cs` + `production-profile-v2.md` byte-identical), `1` deleted, `7` changed.
- Working-tree documentation & tracker updates: updated `_bmad-output/planning-artifacts/sprint-change-proposal-2026-11-29-eventstore-ad26-alignment.md` (`PLAT-2`), `_bmad-output/implementation-artifacts/spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md` (`Code Map`), `_bmad-output/planning-artifacts/sprint-change-proposal-2026-12-01.md` (final checklist item), `_bmad-output/planning-artifacts/implementation-readiness.md` (passing December 1 re-gate), and `_bmad-output/implementation-artifacts/sprint-status.yaml` (`last_updated: 12-01-2026 18:40`, validated 12 epics / 151 stories with `4-28: backlog` preserved).

## Review Triage Log

- **Misattributed intent/chronology/commit ordering for `f61055a6`** — `medium` (patched): Confirmed `f61055a6` was authored at `17:10:16Z` for Story 4.17 PR #63 bundling gitlink + tuple in one commit before fixture job `142824745664` finished (`17:19:04Z`); updated `PLAT-2`, `implementation-readiness.md`, and `sprint-change-proposal-2026-12-01.md` to state the exact chronology and independent post-fixture verification on `3176ef63`.
- **Contradictory Kafka Phase A vs. Phase B delivery-gate wording** — `medium` (patched): Confirmed `d91e33b0` (PR #63) recorded Hosted Attempt 2 Run `46700491285` as 12/12 PASS satisfying the Phase A technical gate; updated `implementation-readiness.md` to list Phase B staging/Kubernetes qualification as the remaining delivery gate.
- **Unreported hosted `tuple-ci.yml` failure (`46704152930`) and unstated non-accepting scope of `--audit-only`** — `medium` (patched + deferred pre-existing CI failure): Confirmed `46704152930` passed `resolve-sources` and `host-evidence` but failed in `tuple` on pre-existing `Hexalith.Platform.Agents.Host*` consumer-inventory drift while `46704153142` (`catalog-builder.yml`) succeeded; documented `--audit-only` non-accepting scope and hosted CI status in `implementation-readiness.md` and deferred the pre-existing Agents consumer-inventory failure to `deferred-work.md`.
- **Missing `d118c1f86` 56-file adopted-v2 source comparison in `spec-4-9`** — `medium` (patched): Verified all 56 `ownerCommittedSources` hashes against `d118c1f86` (`48/56` matched, `1` missing, `7` changed) and recorded the result in `spec-4-9` Code Map L55.
- **Oneshot spec frontmatter left `status: 'in-progress'`** — `false` (rejected): Expected workflow state during `step-oneshot.md` Review; `status: 'done'` is set in Finalize Spec after triage.
- **Omitted `publisher.commit` vs. `publisher.gitlink_commit` lag in offline evaluator notes** — `low` (patched): Confirmed `29923b011061347e7f61ece16d59095889bde91a` vs `9ebef3185051adc0dc0c0393e9c33998f048d712` in evaluator JSON and noted it for downstream Story 4.9 / EventStore 3.19 handoffs.
- **Unreconciled `6d09b38d`..`3176ef63` delta and stale `story-4-17-next-candidate-intake.md` L3–8 summary** — `medium` (patched + deferred pre-existing stale summary): Recorded re-verification of `IR-2026-12-01-1` and `IR-2026-12-01-3` across the `6d09b38d`..`3176ef63` delta in `implementation-readiness.md` and deferred the pre-existing stale L3–8 summary paragraph in `story-4-17-next-candidate-intake.md` to `deferred-work.md`.
- **Incomplete replacement-revision and verification-boundary provenance** — `low` (patched): Explicitly recorded Section 4.B's replacement-revision closure path in `sprint-change-proposal-2026-12-01.md` and separated committed-`HEAD` (`3176ef63`, including `eng/test_current_tuple_source.py` 17/17 PASS) from working-tree documentation/tracker validation.
