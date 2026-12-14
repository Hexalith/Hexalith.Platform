---
status: built
deferred_work_line: 1267
source_spec: _bmad-output/implementation-artifacts/spec-5-4-ext-host-1-full-qualification-verifier.md
date: 2026-12-14
---

# Build Plan: Turn Missing `dotnet` Executable into EXT-HOST-1 Refusal Instead of Traceback (DW L1267)

## Problem
In `eng/ext-host-1/verify_full.py`, `run_suite` called `subprocess.run(command, ...)` and caught only `subprocess.TimeoutExpired`. When the `dotnet` executable was missing (`FileNotFoundError`) or not executable (`PermissionError`), `OSError` escaped `run_suite`, `run_suites`, `verify`, and `main`, terminating with an unhandled Python traceback instead of recording suite logs and emitting the structured `DependencyNotAvailable: EXT-HOST-1` refusal. In `component_inputs`, an `OSError` during `dotnet build` preparation was already caught and converted into a `ValueError`, but left `build.log` empty.

## Changes
1. **`eng/ext-host-1/verify_full.py`**:
   - Added `_os_error_diagnostic(executable, error)` to format a leak-safe single-line diagnostic (`Failed to execute <executable>: <ErrorType>: <detail>`).
   - Updated `run_suite` to catch `OSError` (including `FileNotFoundError` and `PermissionError`), write `_os_error_diagnostic(command[0], error)` to the suite log, and return `(1, [])` (matching `subprocess.TimeoutExpired`) so callers publish blocked evidence (`code: "DependencyNotAvailable"`, `dependency: "EXT-HOST-1"`, `effects: 0`, `liveEffects: 0`) and exit `1` with the structured EXT-HOST-1 refusal and no traceback.
   - Updated `component_inputs` (`dotnet build` preparation step) so `OSError` also writes `_os_error_diagnostic(command[0], error)` to `build.log` before raising `ValueError`, while `verify()` continues to catch `(OSError, subprocess.SubprocessError, ValueError, zipfile.BadZipFile)` across all `component_inputs` and `git_head` calls (including `dotnet msbuild` via `subprocess.check_output` and `subprocess.run`).
   - Audited `eng/verify-agents-host.sh` and `eng/ext-host-1/prepare_acceptance.py`: `--mode Full` invokes `verify_full.py` directly under `set -euo pipefail` without calling `dotnet`, and `prepare_acceptance.py` invokes only `git` under `OSError`/`SubprocessError` handling.
2. **`eng/ext-host-1/test_verify_full.py`**:
   - Added `test_run_suite_turns_missing_or_unexecutable_dotnet_into_clean_failure` covering `FileNotFoundError` (with and without `strerror`) and `PermissionError` in `run_suite`.
   - Added `test_missing_dotnet_in_main_and_cli_emits_refusal_without_traceback` covering both in-process `verify.main()` and a real subprocess CLI run with an empty `PATH` (verifying exit `1`, `DependencyNotAvailable: EXT-HOST-1` refusal, zero traceback on stdout/stderr, `evidence/blocked.json`, and suite log diagnostics).
   - Added `test_missing_dotnet_with_complete_profile_refuses_without_traceback` covering both first-attempt (`dotnet build`) and replay (`dotnet msbuild`) CLI runs with a complete profile and a `git`-only `PATH` (verifying exit `1`, zero traceback, `componentInputsUnavailable` blocked evidence, `build.log` diagnostic, and preserved `component-attempt.json`).
3. **`_bmad-output/initiative-platform/deferred-work.md`**:
   - Marked the deferred-work entry (original line 1267) `status: done 2026-12-14` with its factual resolution summary.

## Verification
- `python3 -B -m unittest discover -s eng/ext-host-1 -p 'test_*.py' -v`: 27/27 passed
- `git diff --cached --check`: clean (0 issues)
