---
title: 'Add remaining tamper-check tests for verify_works_host.py run_verification'
type: chore
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: '2387270b2828785ce07930726830354d1e3ef2b5'
route: full
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran:
  - quick
review_loop_iteration: 0
context:
  - docs/works-host-parity.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Deferred-work ledger item L1106 (`eng/verify_works_host.py` `run_verification` tamper checks are untested) remains partially uncovered: `require_unchanged_inputs` lacks coverage for `qualifiedWorksRuntime`, `managedRuntimeInventory`, and `proofRuntimeManifest` dispatch (plus `create_qualified_runtime_manifest` and `create_proof_runtime_manifest` refusal paths), while `run_verification` tests always mock `require_unchanged_inputs` and omit non-empty artifacts refusal, consumer/host pin failure recording, `--platform-source-binding` verification/forwarding, absent row producer/consumer refusal, `--prepare-only` exit semantics, and `subprocess.CalledProcessError` ledger recording.

**Approach:** Add deterministic, offline unit and end-to-end orchestration tests to the existing CI-wired suites (`eng/test_works_verifier_inputs.py` and `eng/test_verify_works_host.py`) covering every remaining `require_unchanged_inputs` and `run_verification` tamper/precondition path, including a real unpatched `require_unchanged_inputs` run driven through `run_verification`, then record completion at L1106 in `_bmad-output/initiative-platform/deferred-work.md`.

**Success signal:** All new and existing tests in `eng/test_works_verifier_inputs.py`, `eng/test_verify_works_host.py`, and the full CI `evidence-gate-tests` Python suite pass offline, and mutating any tested tamper check in `eng/verify_works_host.py` breaks its corresponding test.

## Boundaries & Constraints

**Always:**
- Keep all new tests deterministic, offline, fast, and confined to temporary directories with cleanup.
- Place new tests in `eng/test_works_verifier_inputs.py` and `eng/test_verify_works_host.py` so `.github/workflows/tuple-ci.yml`'s explicit `evidence-gate-tests` module list runs them automatically.
- Keep `eng/verify_works_host.py` unchanged (test-only scope; do not alter production behavior or `VERIFIER_HELPERS`).
- Leave unrelated dirty working-tree files (`eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md` and `_bmad-output/implementation-artifacts/evidence/epic-4/4-14/...`) untouched and unstaged.

**Never:**
- Never invoke real `dotnet`, `docker`, `daprd`, or network calls in these tests.
- Never modify `.github/workflows/tuple-ci.yml`, `docs/works-host-parity.md`, historical evidence under `docs/implementation/`, or unrelated entries in `deferred-work.md`.
- Never weaken existing assertions or mock out `require_unchanged_inputs` in the end-to-end mid-run tamper test.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| T-01 | `require_unchanged_inputs` with `qualifiedWorksRuntime` | Tampered manifest JSON/bytes, modified runtime DLL, modified `Hexalith.Works.csproj`, or symlinked runtime/source file | Rejects final closure before acceptance | Raises `ValueError` matching `"The independently frozen Works runtime manifest changed"` or `"The independently qualified Works runtime or source changed: ..."` |
| T-02 | `create_qualified_runtime_manifest` & `create_proof_runtime_manifest` refusals | Symlinked input, missing `Hexalith.Works.dll`, `Hexalith.Works.csproj` hash mismatch, symlinked `PROOF_TARGETS`, or incomplete consumer closure | Refuses to write/freeze manifest | Raises `ValueError` with exact refusal message |
| T-03 | `require_unchanged_inputs` with `proofRuntimeManifest` & `managedRuntimeInventory` | Modified/symlinked proof manifest or proof input; drifted `works_managed_runtime.inventory()` return value | Rejects final closure through `require_unchanged_inputs` dispatch | Raises `ValueError` (`"Frozen proof runtime..."` / `"The selected managed runtime inventory or shared runtime files changed during execution"`) |
| T-04 | `run_verification` non-empty artifacts dir | Existing non-empty `artifacts_path` containing a sentinel file | Refuses immediately without touching sentinel or writing `ledger.json` | Raises `ValueError("Artifacts directory must be empty; existing evidence cannot be reused or overwritten")` |
| T-05 | `run_verification` pin & producer/consumer refusals | Failing `require_consumer_pins` / `require_host_package_pins`; row with `producer is None` or `consumerSha256 is None` | Returns `1`, writes `ledger.json` with `status == "incomplete"` and exact `failure` | Caught by `RECORDED_FAILURES` |
| T-06 | `run_verification` `--platform-source-binding` | Valid snapshot manifest (forwarded to `works_host_snapshot.verify` at admission and passed to `require_unchanged_inputs`); invalid manifest raising `ValueError` | Valid: binds `canonicalSources["Platform"]` and passes `snapshot_manifest` to `require_unchanged_inputs`; invalid: returns `1`, records failure | Invalid caught by `RECORDED_FAILURES` |
| T-07 | `run_verification` `--prepare-only` and `CalledProcessError` | `args.prepare_only = True`; or command raising `subprocess.CalledProcessError` | `--prepare-only`: returns `0`, `status == "preparation-passed; parity-incomplete"`, zero live lanes run; `CalledProcessError`: returns `1`, recorded in `ledger["failure"]` | `CalledProcessError` caught by `RECORDED_FAILURES` |
| T-08 | End-to-end mid-run tamper via `run_verification` with **real** `require_unchanged_inputs` | `command_effect` mutates a qualified runtime artifact / `qualifiedWorksRuntime` file during a live lane while `require_unchanged_inputs` runs unpatched | Returns `1`, writes `ledger.json` with `status == "incomplete"`, exact `ValueError` in `ledger["failure"]`, `rollback["complete"] is False`, and `bind_persisted_outcomes` is not called | Caught by `RECORDED_FAILURES` after real `require_unchanged_inputs` raises |

</frozen-after-approval>

## Code Map

- `eng/verify_works_host.py` (read-only) -- target under test:
  - `create_proof_runtime_manifest` (L1221-1239), `create_qualified_runtime_manifest` (L1242-1256), `require_unchanged_proof_runtime` (L1259-1269).
  - `require_unchanged_inputs` (L1307-1365): `proofRuntimeManifest` (L1309-1310), `qualifiedWorksRuntime` (L1311-1317), `managedRuntimeInventory` (L1359-1360).
  - `run_verification` (L1367-1705): non-empty artifacts check (L1374-1375), pin checks (L1383-1392), `platform_source_binding` admission (L1442-1449), absent producer/consumer row refusal (L1527-1530), `--prepare-only` exit (L1587-1589), final `require_unchanged_inputs` before `bind_persisted_outcomes` (L1694-1696), `RECORDED_FAILURES` handler (L1698-1704).
- `eng/test_works_verifier_inputs.py` -- `FinalInputClosureTests` (L13-429): reuse `setUp`, `self.write`, `self.start_patch`, `self.check`, `self.summary`; add closure coverage for `proofRuntimeManifest`, `qualifiedWorksRuntime`, `managedRuntimeInventory`, and manifest-creation refusals.
- `eng/test_verify_works_host.py` -- `WorksEvidenceGateTests` (L129-1938): reuse `self.directory()`, `self.run_until_live_lanes(...)` (L357-469), `VERSION`, `DIGEST`, `ROWS`, and `test_unexpected_failure_types_are_recorded_in_the_ledger` (L1906-1935). Extend `run_until_live_lanes` optionally (e.g., `prepare_only=False`, `platform_source_binding=None`, `real_final_checks=False` or dedicated helper) without breaking existing callers.
- `_bmad-output/initiative-platform/deferred-work.md` (L1106) -- mark L1106 `status: done 2026-12-13` with a concise `resolution:` naming the added tests.

## Tasks & Acceptance

**Execution:**
- [x] `eng/test_works_verifier_inputs.py` -- Add tests to `FinalInputClosureTests` covering T-01 (`qualifiedWorksRuntime` manifest/runtime/source/symlink drift), T-02 (`create_qualified_runtime_manifest` and `create_proof_runtime_manifest` refusal paths), and T-03 (`proofRuntimeManifest` dispatch including symlink refusal and `managedRuntimeInventory` drift). -- Closes all remaining uncovered branches in `require_unchanged_inputs` and manifest freezing.
- [x] `eng/test_verify_works_host.py` -- Add tests to `WorksEvidenceGateTests` covering T-04 (non-empty artifacts refusal preserving sentinel file), T-05 (consumer/host pin mismatch and absent row producer/consumer refusal), T-06 (`--platform-source-binding` admission, refusal, and final-closure forwarding), T-07 (`--prepare-only` early exit and `subprocess.CalledProcessError` ledger recording), and T-08 (end-to-end `run_verification` with real unpatched `require_unchanged_inputs` catching mid-run artifact and `qualifiedWorksRuntime` tampering before `bind_persisted_outcomes`). -- Exercises `run_verification` inline and final tamper gates end to end.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- Mark L1106 `status: done 2026-12-13` with a `resolution:` describing the exact coverage added. -- Keeps the deferred-work ledger synchronized with the completed test suite.

**Acceptance Criteria:**
- WHEN `(cd eng && python3 -B -m unittest test_verify_works_host test_works_verifier_inputs)` runs, the test suite shall pass with zero errors and zero skips.
- WHEN the full CI Python `evidence-gate-tests` command runs offline, every test module shall pass with zero regressions.
- WHEN `run_verification` executes with real `require_unchanged_inputs` and a mid-run command mutates a qualified runtime artifact or `qualifiedWorksRuntime` input, `run_verification` shall return `1`, write `ledger.json` with `status == "incomplete"` and the exact tamper `ValueError` in `failure`, and never call `bind_persisted_outcomes`.
- WHEN `git diff -- eng/verify_works_host.py` is inspected, zero lines shall be modified in `eng/verify_works_host.py`.

## Implementation Notes

- Implemented via coding subagent (`dd6f8fed-bf58-49a6-9844-42eb5e47cae6`) with zero changes to `eng/verify_works_host.py`.
- Added 4 tests in [test_works_verifier_inputs.py](../../eng/test_works_verifier_inputs.py) (T-01..T-03) and 7 tests plus backwards-compatible `run_until_live_lanes` extensions and `run_with_real_input_closure` in [test_verify_works_host.py](../../eng/test_verify_works_host.py) (T-04..T-08).
- Updated L1106 in [deferred-work.md](deferred-work.md) to `status: done 2026-12-13`.
- Verified `(cd eng && python3 -B -m unittest -v test_verify_works_host test_works_verifier_inputs)`: 128 tests passed, 0 failures, 0 errors, 0 skips; every matrix row T-01..T-08 audited in verbose output.
- Applied 2 `quick`-review patches (isolated `sha256` byte-mutation subtest in `test_proof_runtime_manifest_and_managed_runtime_inventory_are_rechecked`; `platformTestsArtifacts` cleanup in `run_until_live_lanes`) and re-verified both targeted (`128 tests OK`) and full CI `evidence-gate-tests` (`223 tests OK`) suites with zero `eng/verify_works_host.py` edits.

## Plan Change Log

## Review Triage Log

### Pass 1 (`quick`, 2026-12-13)
Counts: high=0, medium=2, low=0, false=0, maybe-false=0

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| `eng/test_works_verifier_inputs.py` (`test_proof_runtime_manifest_and_managed_runtime_inventory_are_rechecked`): on-disk manifest mutation writes `"{}"` only, which changes both SHA-256 and parsed JSON, leaving the `sha256(path) != binding["sha256"]` guard at `eng/verify_works_host.py:1263` unisolated. | medium | patch | Verified at `eng/verify_works_host.py:1263` and `eng/test_works_verifier_inputs.py` diff lines 632–655; removing the `sha256` check would not break any test. Patched by adding a whitespace-only (`original_manifest + b"\n"`) raw-byte mutation subtest where parsed JSON remains identical. |
| `eng/test_verify_works_host.py` (`run_until_live_lanes` and 4 new tests): `eng/verify_works_host.py:1458` creates `artifacts/works-parity-tests-*` inside the checkout and `run_until_live_lanes` never registers cleanup, leaking directories on every test run. | medium | patch | Verified directly in `artifacts/` (`Dec 13 18:22` `works-parity-tests-*` directories left behind). Patched in `run_until_live_lanes` to register `self.addCleanup(shutil.rmtree, ..., ignore_errors=True)` for `ledger.get("platformTestsArtifacts")` in a `finally` block. |

## Design Notes

- Keep `run_until_live_lanes` backwards-compatible by adding optional keyword parameters with existing defaults (`prepare_only=False`, `platform_source_binding=None`, `producers=None`, `row_override=None`), and write a focused helper or test method for the real-`require_unchanged_inputs` end-to-end test so it uses real `sha256` (not the `DIGEST` stub) on the temporary workspace files while mocking only external process/git/port/toolchain boundaries.
- In `FinalInputClosureTests`, follow the existing `self.start_patch` + `self.write` + `with self.assertRaisesRegex(ValueError, ...): self.check()` pattern rather than introducing a new test class or harness.

## Verification

**Commands:**
- `(cd eng && python3 -B -m unittest test_verify_works_host test_works_verifier_inputs)` -- expected: exit 0, all existing + new tests pass, 0 skipped.
- `(cd eng && python3 -B -m unittest test_verify_works_host test_works_toolchain test_verify_works_producer test_isolated_daprd test_retained_works_host test_works_host_snapshot test_works_verifier_command test_works_verifier_inputs test_works_managed_runtime test_bound_builds)` -- expected: exit 0, full CI `evidence-gate-tests` suite passes.
- `git diff -- eng/verify_works_host.py` -- expected: empty output.
