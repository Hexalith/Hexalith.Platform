---
title: 'Correct Timesheets deployment preparation stale Development composition binding claim'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: '66b4cea8e58bf6190eb6153de7fd81867eb43651'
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
  - eng/timesheets-deployment/prepare.py
  - eng/timesheets-deployment/test_prepare.py
  - eng/timesheets-deployment/README.md
  - eng/timesheets-deployment/local-host-binding-qualification.md
  - tests/Hexalith.Platform.Composition.Tests/TimesheetsEnrollmentTests.cs
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** `eng/timesheets-deployment/prepare.py` emits a stale `hosted-composition` blocker claiming `"Development-only composition has no Timesheets binding; staging environment/release stories 4.14–4.17 and 4.22 are unfinished."`, contradicting the later opt-in Development/source Timesheets host binding (`Platform:Timesheets:Enabled=true` / hash-bound Builds source plan in `src/Hexalith.Platform.Composition/PlatformTimesheetsBinding.cs` and `eng/timesheets-deployment/local-host-binding-qualification.md`). In addition, `prepare.py`'s `SOURCE_FILES` entry for `3-6-resume-checkpoint.md` still points to the pre-v7 path `_bmad-output/implementation-artifacts/3-6-resume-checkpoint.md` (moved in Timesheets `1e26763` to `_bmad-output/initiative-timesheets/archive-v6/3-6-resume-checkpoint.md`, already present at Platform's pinned gitlink `b437bf2`), causing all 32 `test_prepare.py` tests to error in `setUp()`.

**Approach:** Update the `hosted-composition` blocker wording in `eng/timesheets-deployment/prepare.py` to state accurately that only an opt-in Development/source Timesheets host binding exists (inert by default; documented in `eng/timesheets-deployment/local-host-binding-qualification.md`) while hosted/staging composition and release qualification remain absent and staging stories 4.14–4.17 and 4.22 remain unfinished, keeping every blocked/denial gate unchanged (`acceptance: "FAIL"`, `deploymentAuthorized: false`, `activationAuthorized: false`, `qualifiedHostedBinding: false`, `activeCompositionChanged: false`, `status: "missing"`). Update `SOURCE_FILES` in `eng/timesheets-deployment/prepare.py` to the migrated v7 checkpoint path so the preparer and `test_prepare.py` run cleanly against the pinned Timesheets submodule. Preserve the historical `eng/timesheets-deployment/plan.json` unchanged (`04b24f38d1910390bb075b8fe27e8f159ba202b6aeacf35f517bcc272a8043dc`) because `TimesheetsEnrollmentTests.RetainedPlanKeepsPublicAndInternalListenersAndAllGatesClosed()` asserts its pre-Story-1-7 declaration hash against `history/hexalith.module-manifest.v2.before-story-1-7.json` and both `local-host-binding-qualification.md` and `staging-dependency-handoff.md` pin its exact SHA-256; clarify this historical-snapshot relationship in `eng/timesheets-deployment/README.md`. Add a focused unit test in `eng/timesheets-deployment/test_prepare.py` verifying the corrected `hosted-composition` blocker and preserved denial gates, then mark the matching deferred-work entry done. Do not modify `.gitattributes` (tracked separately at ledger line 696).

</intent-contract>

## Implementation Notes

Selected `route: oneshot` (`route_source: auto`, `risk: low`) because the change is localized to ~30 lines across three files under `eng/timesheets-deployment/` (`prepare.py`, `test_prepare.py`, `README.md`) plus the single ledger entry update in `_bmad-output/initiative-platform/deferred-work.md`. Historical `eng/timesheets-deployment/plan.json` is intentionally preserved untouched to keep `TimesheetsEnrollmentTests` and recorded SHA-256 pins intact.

Changes implemented:
- `eng/timesheets-deployment/prepare.py`: updated `blockers()` `"hosted-composition"` entry to accurately report the opt-in Development/source Timesheets host binding (`eng/timesheets-deployment/local-host-binding-qualification.md`) while keeping hosted/staging composition and release qualification blocked (`status: "missing"`, all authorization/acceptance gates unchanged); updated `SOURCE_FILES` checkpoint path from `_bmad-output/implementation-artifacts/3-6-resume-checkpoint.md` to `_bmad-output/initiative-timesheets/archive-v6/3-6-resume-checkpoint.md` (matching Timesheets `1e26763` and Platform's pinned gitlink `b437bf2`).
- `eng/timesheets-deployment/test_prepare.py`: added `test_hosted_composition_blocker_reflects_opt_in_dev_binding_and_missing_hosted_qualification` covering the updated blocker wording, `local-host-binding-qualification.md` reference, and unchanged denial gates.
- `eng/timesheets-deployment/README.md`: documented why preserved `plan.json` (`04b24f38...`, Platform `422e7bf1`) retains its historical pre-binding wording while `prepare.py` reflects the opt-in Development/source binding and missing hosted/staging qualification.
- Note on `TimesheetsHostBindingTests`: not included in Verification because pre-existing uncommitted submodule state in `references/Hexalith.EventStore` fails unrelated `EventStore:OperationalStateStoreComponentPath` binding; `TimesheetsHostBindingTests` does not read `prepare.py`, `plan.json`, or `README.md`.

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 1 findings — high 0, medium 1, low 0, false 0, maybe-false 0
- findings:
  - `medium` `patch` `_bmad-output/initiative-platform/deferred-work.md:689-691` missing `status: done 2026-12-13` and `resolution:` record in the staged diff — added single-line `status: done 2026-12-13` and `resolution:` to the ledger entry at lines 689–691 and re-ran all verification commands cleanly.

## Verification

**Commands:**
- `python3 -B -m unittest discover -s eng/timesheets-deployment -p 'test_*.py' -v` -- expected: 50 passed (33 `test_prepare.py`, 16 `test_inspect.py`, 1 `test_foundation_compat.py`), 0 failed, 0 errors, 24 `test_hosted_chart.py` skipped when `HELM_BIN` is unset
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj --no-build -- --filter-class Hexalith.Platform.Composition.Tests.TimesheetsEnrollmentTests` -- expected: 6/6 pass
- `sha256sum eng/timesheets-deployment/plan.json` -- expected: unchanged `04b24f38d1910390bb075b8fe27e8f159ba202b6aeacf35f517bcc272a8043dc`
- `git diff --check -- eng/timesheets-deployment/ _bmad-output/initiative-platform/deferred-work.md` -- expected: clean exit 0

## Auto Run Result

Status: built

### Summary
Updated `eng/timesheets-deployment/prepare.py` so its `hosted-composition` blocker accurately reflects the opt-in Development/source Timesheets host binding (`eng/timesheets-deployment/local-host-binding-qualification.md`) while keeping hosted/staging composition and release qualification blocked (`acceptance: "FAIL"`, `deploymentAuthorized: false`, `activationAuthorized: false`, `qualifiedHostedBinding: false`, `activeCompositionChanged: false`, `status: "missing"`). Also updated `SOURCE_FILES` in `prepare.py` to follow the migrated v7 Timesheets checkpoint path (`_bmad-output/initiative-timesheets/archive-v6/3-6-resume-checkpoint.md`), preserved immutable historical `eng/timesheets-deployment/plan.json` unchanged (`04b24f38d1910390bb075b8fe27e8f159ba202b6aeacf35f517bcc272a8043dc`), documented the historical-snapshot relationship in `eng/timesheets-deployment/README.md`, added regression test coverage in `eng/timesheets-deployment/test_prepare.py`, and marked the matching ledger entry done in `_bmad-output/initiative-platform/deferred-work.md`.

### Files Changed
- `eng/timesheets-deployment/prepare.py` — Updated `hosted-composition` blocker wording to reflect the opt-in Development/source binding while keeping hosted/staging qualification blocked; updated `SOURCE_FILES` checkpoint path to the migrated v7 archive path.
- `eng/timesheets-deployment/test_prepare.py` — Added `test_hosted_composition_blocker_reflects_opt_in_dev_binding_and_missing_hosted_qualification`.
- `eng/timesheets-deployment/README.md` — Clarified that retained `plan.json` (`04b24f38...`, Platform `422e7bf1`) is preserved unchanged as a pre-binding/pre-Story-1-7 historical snapshot while `prepare.py` reflects current opt-in Development/source binding and remaining hosted/staging blockers.
- `_bmad-output/initiative-platform/deferred-work.md` — Marked the line 689 (originally 679) Timesheets binding-claim entry `status: done 2026-12-13` with `resolution:`.
- `_bmad-output/initiative-platform/plan-dw-679-timesheets-dev-composition-binding-claim.md` — Recorded oneshot plan, review triage log, and final build auto result.

### Review Findings Breakdown
- Patches applied: 1 (`medium`: `_bmad-output/initiative-platform/deferred-work.md:689-691` ledger closure applied and re-verified).
- Deferred: 0.
- Rejected: 0.

### Follow-up Review Recommendation
`false` (patched counts by verdict: high 0, medium 1, low 0).

### Verification
- `python3 -B -m unittest discover -s eng/timesheets-deployment -p 'test_*.py' -v` — PASS (`Ran 74 tests`, `OK (skipped=24)`: 33/33 `test_prepare.py`, 16/16 `test_inspect.py`, 1/1 `test_foundation_compat.py`; 24 `test_hosted_chart.py` skipped because `HELM_BIN` is unset).
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj --no-build -- --filter-class Hexalith.Platform.Composition.Tests.TimesheetsEnrollmentTests` — PASS (6/6 passed, 0 failed, 0 skipped).
- `python3 -B eng/timesheets-deployment/prepare.py --source-root references/Hexalith.Timesheets --output /tmp/dw-679-smoke-plan.json` — PASS (exit 0; confirmed `acceptance: FAIL`, `deploymentAuthorized: False`, `activationAuthorized: False`, and corrected `hosted-composition` blocker; temp file removed).
- `sha256sum eng/timesheets-deployment/plan.json` — PASS (unchanged `04b24f38d1910390bb075b8fe27e8f159ba202b6aeacf35f517bcc272a8043dc`).
- `git diff --check -- eng/timesheets-deployment/ _bmad-output/initiative-platform/deferred-work.md` — PASS (exit 0).

### Residual Risks
- 24 Helm chart tests in `eng/timesheets-deployment/test_hosted_chart.py` skip locally without `HELM_BIN`; none of the Helm chart files were modified.
- Changes are intentionally left uncommitted per parent orchestrator instructions for parent inspection and commit.
