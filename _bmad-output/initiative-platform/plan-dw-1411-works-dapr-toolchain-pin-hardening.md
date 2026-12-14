---
status: built
deferred_work_line: 1411
source_spec: _bmad-output/implementation-artifacts/spec-ext-protection-1-custody-guard-admission.md
date: 2026-12-14
---

# Build Plan: Bound Works `daprd` Hashing & CLI Probe Timeouts and Verify `run_verification` Pin Refusal (DW L1411)

## Problem
`eng/works_toolchain.py` hashed `daprd` via unbounded `Path.read_bytes()` without checking that the resolved target is an ordinary regular file (allowing a FIFO/named pipe, device such as `/dev/zero`, or stalled filesystem to hang or exhaust memory) and invoked `subprocess.check_output(["dapr", "--version"], text=True)` without an explicit timeout. In addition, `eng/test_verify_works_host.py` mocked `works_toolchain.load` in every `run_verification` test and never exercised `run_verification` failing closed on a real Builds-catalog vs pin-file runtime mismatch, CLI version mismatch, timeout, non-regular `daprd`, permission error, or missing `daprd`. Finally, we needed to verify whether `references/Hexalith.Works/.github/workflows/ci.yml` still installed Dapr 1.18.3.

## Investigation Findings
- **Works CI status**: `references/Hexalith.Works/.github/workflows/ci.yml` now delegates to `Hexalith/Hexalith.Builds/.github/workflows/ci.yml@v6.17.5` and `./.github/actions/platform-parity` (`scripts/verify-platform-parity-ci.py`), and no longer installs Dapr 1.18.3. Platform's current Builds catalog pins `HexalithDaprRuntimeVersion=1.19.3` / `HexalithDaprCliVersion=1.19.1`, with matching qualified Linux `daprd` records in `config/works-proof-toolchain.json` (`1.19.1`) and `config/works-proof-toolchains/` (`1.19.2.json`, `1.19.3.json`).
- **`eng/verify_works_host.py`**: `RECORDED_FAILURES = (Exception,)` already catches `ValueError`, `PermissionError`, `TimeoutError`, `subprocess.TimeoutExpired`, `FileNotFoundError`, and `OSError` raised by `works_toolchain.qualify(...)` / `require_toolchain_authority(...)`, writes `failure_text(error)` to `ledger.json`, and exits `1` before creating `isolated-daprd` or executing any post-toolchain or live fleet command.
- **Intentional CLI parsing preserved**: `works_toolchain.qualify` deliberately verifies `CLI version:` from `dapr --version` and binds the exact `daprd` runtime bytes via SHA-256 (since `dapr --version`'s `Runtime version:` can report a different default installation than the explicit `WORKS_PLATFORM_DAPRD` path).

## Changes
1. **`eng/works_toolchain.py`**:
   - Added `DEFAULT_TIMEOUT = 30`, `HASH_CHUNK_SIZE = 65536`, `_validate_timeout(timeout)`, and `_hash_regular_file(path, timeout=DEFAULT_TIMEOUT)`.
   - Verified `stat.S_ISREG` via `os.stat(path)` before open and via `os.fstat(fd)` after opening with `os.O_RDONLY | os.O_NONBLOCK` (preventing blocking on FIFOs and closing TOCTOU races), then hashed in 64 KiB chunks under a monotonic deadline raising `TimeoutError` if exceeded.
   - Added optional `timeout=DEFAULT_TIMEOUT` parameter to `qualify(root, runtime, environ=None, timeout=DEFAULT_TIMEOUT)` and bounded `subprocess.check_output(["dapr", "--version"], text=True, timeout=timeout)`.
2. **`eng/test_works_toolchain.py`**:
   - Updated `test_runtime_bytes_and_cli_version_must_match_the_owner` to assert `timeout=works_toolchain.DEFAULT_TIMEOUT` is passed to `subprocess.check_output`.
   - Added `test_dapr_cli_probe_passes_explicit_timeout_and_fails_closed_on_timeout` (explicit timeout forwarding, `subprocess.TimeoutExpired` refusal, and invalid timeout rejection).
   - Added `test_qualify_refuses_non_regular_daprd_paths_without_hanging` (directory, `os.mkfifo` named pipe, mocked character device stat, and TOCTOU `os.fstat` FIFO refusal verifying `O_NONBLOCK` without invoking `dapr --version`).
   - Added `test_qualify_enforces_deadline_when_hashing_daprd_exceeds_timeout` (multi-chunk hashing within budget succeeds; monotonic deadline overrun before, after, or between chunks raises `TimeoutError` without invoking `dapr --version`).
3. **`eng/test_verify_works_host.py`**:
   - Extended `run_with_real_input_closure` to support unmocked `works_toolchain.load` against isolated fake Builds catalog + pin files, custom `dapr --version` responses/exceptions, custom `daprd` setup callbacks, and CLI call observation.
   - Added `test_run_verification_refuses_mismatched_dapr_runtime_pin_and_toolchain_failures` exercising `verify_works_host.run_verification(...)` with a positive control (unmocked `works_toolchain.load` + `qualify` + `require_toolchain_authority`) and refusal cases for mismatched catalog pin (`1.19.4` vs `1.19.1`), mismatched `daprd` SHA-256, mismatched `dapr --version` CLI version, `dapr --version` timeout (`subprocess.TimeoutExpired`), `daprd` hashing timeout (`TimeoutError`), directory and FIFO `daprd` paths, non-executable `daprd` (`PermissionError`), and missing `daprd` (`FileNotFoundError`), asserting exit code `1`, recorded failure in `ledger.json`, no `isolated-daprd`, and zero live/post-toolchain commands executed.
4. **`_bmad-output/initiative-platform/deferred-work.md`**:
   - Marked the original line 1411 entry `done 2026-12-14` with factual resolution summary.

## Verification
- `PYTHONPATH=eng python3 -B -m unittest -v eng/test_works_toolchain.py eng/test_verify_works_host.py eng/test_works_verifier_inputs.py`: 141/141 passed
- `cd eng && python3 -B -m unittest test_verify_works_host test_works_toolchain test_verify_works_producer test_isolated_daprd test_retained_works_host test_works_host_snapshot test_works_verifier_command test_works_verifier_inputs test_works_managed_runtime test_bound_builds`: 227/227 passed
- `git diff --cached --check`: clean
