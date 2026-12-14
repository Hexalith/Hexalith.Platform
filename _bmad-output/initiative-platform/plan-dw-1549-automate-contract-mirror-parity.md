---
status: built
deferred_work_line: 1549
source_spec: spec-2-2-define-the-test-environment-descriptor-and-result-contract.md
date: 2026-12-14
---

# Build Plan: Automate Test-Environment Contract Mirror Parity Unittest (DW L1549)

## Problem
`tests/contracts/test_test_environment_contract_mirrors.py` was only invoked manually via `-s tests/contracts`:
1. `tests/contracts/` had no `__init__.py`, so `python3 -m unittest discover -s tests` discovered zero tests (`Ran 0 tests`).
2. Neither `.github/workflows/tuple-ci.yml` nor `eng/run_tuple_ci.py` invoked `tests/contracts`, allowing a Platform-only canonical schema edit (`docs/contracts/schemas/hexalith.test-{environment,result}.v1.json`) or a Builds-only mirror edit (`references/Hexalith.Builds/schemas/hexalith.test-{environment,result}.v1.json`) to drift unnoticed in CI.

## Changes
1. **`tests/contracts/__init__.py`**:
   - Added package marker so `python3 -B -m unittest discover -s tests` and `python3 -B -m unittest discover -s tests -p 'test_*.py'` automatically discover `contracts.test_test_environment_contract_mirrors` without causing unintended discovery of `tests/catalog-builder/`, `tests/hexalith-sign-decision/`, `tests/source-release/`, or `.NET` test folders.
2. **`tests/contracts/test_test_environment_contract_mirrors.py`**:
   - Extracted `verify_test_environment_contract_mirrors(root=ROOT, *, builds_root=None)` comparing both mirrored schemas (`hexalith.test-environment.v1.json`, `hexalith.test-result.v1.json`) byte-for-byte and raising `ValueError` naming any drifted or missing canonical/mirror file.
   - Retained `test_canonical_contracts_match_builds_mirrors` verifying exact parity of the live repository schemas.
   - Added `test_divergent_or_missing_schema_is_refused` testing canonical edits, mirror edits, missing canonical files, missing mirror files, and explicit `builds_root` overrides in an isolated `TemporaryDirectory` without mutating repository files.
   - Added `test_unittest_discovery_from_tests_root_discovers_mirror_suite` verifying clean-subprocess `unittest` discovery from `start_dir='tests'` finds `contracts.test_test_environment_contract_mirrors` and no unexpected modules.
   - Added `test_tuple_ci_workflow_and_runner_wire_contract_mirror_parity` verifying `.github/workflows/tuple-ci.yml` invokes the contract-mirror parity command after direct submodule initialization and before `eng/run_tuple_ci.py`, and that `eng/run_tuple_ci.py` registers `test-environment-contract-mirror-controls`.
3. **`.github/workflows/tuple-ci.yml`**:
   - Added step `Verify test-environment contract mirrors match Builds` running `python3 -B -m unittest discover -s tests/contracts -p 'test_*.py' -v` in the `tuple` job immediately after `Recheck the exact initialized Parties source and declaration` (where `references/Hexalith.Builds` is initialized via `git submodule update --init` without nested recursion and verified against the recorded gitlink `builds_source`) and before `.NET` setup, NuGet lock checks, and `preflight`.
4. **`eng/run_tuple_ci.py`**:
   - Added `("test-environment-contract-mirror-controls", [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/contracts", "-p", "test_*.py", "-v"])` to `suite_controls("current")` so the tuple preflight runner also executes the parity suite before `dotnet restore` and records its output in `tuple-ci-result.json`.
5. **Regression tests in `eng/test_builds_tuple.py` and `tests/source-release/tuple-workflow.test.mjs`**:
   - Updated `PreflightTests.test_suite_controls_schedule_current_only_controls_and_refuse_unknown_suites` and `PreflightTests.test_current_preflight_runs_all_controls_and_stops_before_restore_on_failure` in `eng/test_builds_tuple.py` to assert `test-environment-contract-mirror-controls` runs for `current` only and blocks `dotnet restore` on failure.
   - Added structural YAML ordering test in `tests/source-release/tuple-workflow.test.mjs` verifying `Verify test-environment contract mirrors match Builds` runs after `dependencies` and `Recheck the exact initialized Parties source and declaration` and before `preflight`.

## Verification
- `python3 -B -m unittest discover -s tests/contracts -p 'test_*.py' -v`: 4/4 passed.
- `python3 -B -m unittest discover -s tests -p 'test_*.py' -v`: 4/4 passed (only `contracts.test_test_environment_contract_mirrors` discovered).
- `python3 -B -m unittest discover -s tests -v`: 4/4 passed.
- `python3 -B tests/contracts/test_test_environment_contract_mirrors.py -v`: 4/4 passed.
- `PYTHONPATH=eng python3 -B -m unittest test_builds_tuple.PreflightTests test_builds_tuple.BindingTests test_builds_tuple.ArtifactIdentityTests test_builds_tuple.PreparationTests test_tuple_collectors test_tuple_sdk_suites -v`: 36/36 passed (plus 2/2 offline `CatalogTests`; `CatalogTests.test_real_catalog_comes_from_the_gitlink_blob_with_git_crlf_normalization` and `eng/run_tuple_ci.py --audit-only` fail in this workspace solely on pre-existing local dirty submodule `references/Hexalith.Builds` at `16662436...` vs recorded gitlink `b29ee6fa...`, untouched per policy).
- `PYTHONPATH=eng python3 -B -m unittest test_current_catalog_view.UnifiedCatalogFaultTests -v`: 6/6 passed.
- `python3 -B eng/verify-platform-pins.py`: passed (`Platform file AppHost SDK, mapped EventStore hosting references and Dapr pins match Builds.`).
- `node --test tests/source-release/tuple-workflow.test.mjs`: 9/9 passed.
- `npm run test:source-release`: 99/99 passed.
