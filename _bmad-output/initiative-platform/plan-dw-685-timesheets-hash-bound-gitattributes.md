---
title: 'Mark Timesheets deployment hash-bound files -text in .gitattributes'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: 'b8922b7290ff1ebe3a95e1e98efe679471c9a788'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran:
  - quick
review_loop_iteration: 0
followup_review_recommended: false
context:
  - .gitattributes
  - eng/timesheets-deployment/prepare.py
  - eng/timesheets-deployment/test_prepare.py
  - eng/timesheets-deployment/plan.json
  - eng/method_ticket_status.py
  - tests/Hexalith.Platform.Composition.Tests/TimesheetsEnrollmentTests.cs
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** `eng/timesheets-deployment/prepare.py` hashes raw working-tree bytes of every Platform-owned file returned by `platform_input_paths(root)` (`PLATFORM_FILES` excluding `references/*` submodules, plus dynamic `tickets/*-plan.md` files from `eng/method_ticket_status.py`), including its own source and `eng/timesheets-deployment/hexalith.module-manifest.v2.json`, and `eng/timesheets-deployment/plan.json` is itself SHA-256-pinned (`04b24f38d1910390bb075b8fe27e8f159ba202b6aeacf35f517bcc272a8043dc`). Currently `.gitattributes` only marks `src/Hexalith.Platform.Composition/Declarations/*.json` and `eng/timesheets-deployment/history/*.json` as `-text`, leaving 27 Platform-owned hash-bound files (26 LF files plus CRLF `PlatformDeclarationSet.cs`) with `text: unspecified` so `core.autocrlf=true` checkouts alter their working-tree bytes and break their recorded SHA-256 values.

**Approach:** Append `-text` rules to `.gitattributes` (without altering existing rules or modifying any tracked file's bytes) covering every Platform-owned hash-bound Timesheets deployment path not already `-text`: `eng/timesheets-deployment/hexalith.module-manifest.v2.json`, `eng/timesheets-deployment/prepare.py`, `eng/timesheets-deployment/plan.json`, `eng/method_ticket_status.py`, `.gitmodules`, `src/Hexalith.Platform.Composition/PlatformDeclarationSet.cs` (preserving its existing CRLF `whitespace=...` rule on line 188), `src/Hexalith.Platform.Composition/PlatformServerBindings.cs`, `_bmad-output/initiative-platform/spec-platform/spec-platform.md`, `_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md`, `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/epic-publish-retained-releases-and-run-the-isolated-staging-environment.md`, `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/tickets.toml`, and `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/*-plan.md`. Note that `references/*` paths in `PLATFORM_FILES` live in submodules outside the Platform repository's `.gitattributes`. Add regression tests in `eng/timesheets-deployment/test_prepare.py` that assert via `git check-attr text` that all Platform-owned hash-bound files (all non-`references/` paths in `prepare.platform_input_paths(PROJECT)`, `eng/timesheets-deployment/plan.json`, and `eng/timesheets-deployment/history/*.json`) resolve to `text: unset`, and simulate a fresh `git clone -c core.autocrlf=true` checkout (with an unmarked LF negative-control file proving `autocrlf` is active) verifying every hash-bound file preserves its exact bytes and SHA-256 and `prepare.build_plan(...)` reproduces identical hashes. After verification passes, update only the matching ledger entry in `_bmad-output/initiative-platform/deferred-work.md` with `status: done 2026-12-13` and `resolution: ...`.

</intent-contract>

## Implementation Notes

Selected `route: oneshot` (`route_source: auto`, `risk: low`) because the change is localized and mechanical: ~13 lines appended to `.gitattributes`, ~55 lines of regression tests added to `eng/timesheets-deployment/test_prepare.py`, and a 2-line ledger closure in `_bmad-output/initiative-platform/deferred-work.md` (<= 100 lines across 3 files). No source or plan JSON bytes are modified.

Changes implemented:
- `.gitattributes`: appended `-text` rules for all 11 unmarked static Platform-owned hash-bound paths (`eng/timesheets-deployment/hexalith.module-manifest.v2.json`, `eng/timesheets-deployment/prepare.py`, `eng/timesheets-deployment/plan.json`, `eng/method_ticket_status.py`, `.gitmodules`, `src/Hexalith.Platform.Composition/PlatformDeclarationSet.cs`, `src/Hexalith.Platform.Composition/PlatformServerBindings.cs`, `_bmad-output/initiative-platform/spec-platform/spec-platform.md`, `_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md`, `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/epic-publish-retained-releases-and-run-the-isolated-staging-environment.md`, `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/tickets.toml`) plus the dynamic ticket plan glob (`_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/*-plan.md`). Existing `.gitattributes` rules (including `Declarations/*.json -text`, `eng/timesheets-deployment/history/*.json -text`, and `PlatformDeclarationSet.cs` `whitespace=...,cr-at-eol`) were preserved untouched. `references/*` paths in `prepare.PLATFORM_FILES` live in submodules outside Platform's `.gitattributes`.
- `eng/timesheets-deployment/test_prepare.py`: added `_platform_hash_bound_paths()`, `test_platform_hash_bound_files_are_marked_no_text_in_gitattributes`, and `test_autocrlf_checkout_preserves_hash_bound_file_bytes_and_plan_hashes` covering `git check-attr -z text` (`text: unset` on all 31 Platform-owned paths), preserved `whitespace` on `PlatformDeclarationSet.cs`, and a real `git clone -c core.autocrlf=true` checkout with an unmarked LF negative-control file proving `autocrlf` is active while all 31 hash-bound files preserve exact bytes/SHA-256 and `prepare.build_plan(...)` reproduces identical hashes.
- `_bmad-output/initiative-platform/deferred-work.md`: marked the line 697 (originally 685) entry `status: done 2026-12-13` with `resolution:`.

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 0 findings — high 0, medium 0, low 0, false 0, maybe-false 0
- findings: none

## Verification

**Commands:**
- `python3 -B -m unittest discover -s eng/timesheets-deployment -p 'test_*.py' -v` -- expected: all non-Helm tests pass (52 passed, 0 failed, 0 errors; 24 `test_hosted_chart.py` skipped when `HELM_BIN` is unset)
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj --no-build -- --filter-class Hexalith.Platform.Composition.Tests.TimesheetsEnrollmentTests` -- expected: 6/6 pass
- `sha256sum eng/timesheets-deployment/plan.json` -- expected: unchanged `04b24f38d1910390bb075b8fe27e8f159ba202b6aeacf35f517bcc272a8043dc`
- `git diff --check -- .gitattributes eng/timesheets-deployment/test_prepare.py _bmad-output/initiative-platform/deferred-work.md` -- expected: clean exit 0
- `git status --short --ignore-submodules=all` -- expected: only `.gitattributes`, `eng/timesheets-deployment/test_prepare.py`, `_bmad-output/initiative-platform/deferred-work.md`, and `_bmad-output/initiative-platform/plan-dw-685-timesheets-hash-bound-gitattributes.md` modified/untracked (plus any unrelated pre-existing concurrent changes untouched)

## Auto Run Result

Status: built

### Summary
Marked all 27 previously unmarked Platform-owned Timesheets deployment hash-bound files `-text` in `.gitattributes` (without modifying existing `.gitattributes` entries or changing any tracked file's bytes), ensuring all 31 Platform-owned paths across `prepare.platform_input_paths` (Platform-owned `PLATFORM_FILES` plus dynamic staging `tickets/*-plan.md`), `eng/timesheets-deployment/plan.json`, and `eng/timesheets-deployment/history/*.json` resolve to `text: unset` and retain their exact SHA-256 bytes under `core.autocrlf=true` checkouts (`references/*` paths live in submodules outside Platform's `.gitattributes`). Added regression tests in `eng/timesheets-deployment/test_prepare.py` checking `git check-attr -z text`, preserved CRLF `whitespace` attributes on `PlatformDeclarationSet.cs`, and a real `git clone -c core.autocrlf=true` checkout with an unmarked LF negative-control file; marked the matching deferred-work ledger entry done in `_bmad-output/initiative-platform/deferred-work.md`.

### Files Changed
- `.gitattributes` — Appended `-text` rules for all 11 unmarked static Platform-owned hash-bound paths plus the staging `tickets/*-plan.md` glob while preserving existing rules (including `Declarations/*.json -text`, `eng/timesheets-deployment/history/*.json -text`, and `PlatformDeclarationSet.cs` `whitespace=...,cr-at-eol`).
- `eng/timesheets-deployment/test_prepare.py` — Added `_platform_hash_bound_paths()`, `test_platform_hash_bound_files_are_marked_no_text_in_gitattributes`, and `test_autocrlf_checkout_preserves_hash_bound_file_bytes_and_plan_hashes`.
- `_bmad-output/initiative-platform/deferred-work.md` — Marked the line 697 (originally 685) entry `status: done 2026-12-13` with `resolution:`.
- `_bmad-output/initiative-platform/plan-dw-685-timesheets-hash-bound-gitattributes.md` — Recorded oneshot plan, review triage log, and final build auto result.

### Review Findings Breakdown
- Patches applied: 0.
- Deferred: 0.
- Rejected: 0.

### Follow-up Review Recommendation
`false` (patched counts by verdict: high 0, medium 0, low 0).

### Verification
- `python3 -B -m unittest discover -s eng/timesheets-deployment -p 'test_*.py' -v` — PASS (`Ran 76 tests`, `OK (skipped=24)`: 35/35 `test_prepare.py`, 16/16 `test_inspect.py`, 1/1 `test_foundation_compat.py`; 24 `test_hosted_chart.py` skipped because `HELM_BIN` is unset).
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj --no-build -- --filter-class Hexalith.Platform.Composition.Tests.TimesheetsEnrollmentTests` — PASS (6/6 passed, 0 failed, 0 skipped).
- `sha256sum eng/timesheets-deployment/plan.json` — PASS (unchanged `04b24f38d1910390bb075b8fe27e8f159ba202b6aeacf35f517bcc272a8043dc`).
- `git diff --check -- .gitattributes eng/timesheets-deployment/test_prepare.py _bmad-output/initiative-platform/deferred-work.md` — PASS (exit 0).
- `git status --short --ignore-submodules=all` — PASS (only the 4 intended files modified/untracked).

### Residual Risks
- 24 Helm chart tests in `eng/timesheets-deployment/test_hosted_chart.py` skip locally without `HELM_BIN`; no Helm chart files were modified.
- `references/*` submodule paths in `prepare.PLATFORM_FILES` live in separate submodule repositories outside the Platform repository's `.gitattributes`.
- Changes are intentionally left uncommitted per parent orchestrator instructions for parent inspection and commit.
