---
title: 'Preserve and validate existing native-runtime-repair.json journal on restart'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: '48920df3fa7364b1fba6bbabc7457792589d7547'
route: quick
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran:
  - self-review
review_loop_iteration: 0
context:
  - _bmad-output/implementation-artifacts/spec-ext-secrets-1-isolated-provider-inventory-installation.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Deferred-work ledger item L1128 (operational continuation review OE4): `eng/ext-secrets-1/repair_native_runtime.py` unconditionally queries live Kubernetes `spec.replicas` and overwrites `installer.evidence / 'native-runtime-repair.json'` with `durable_write(path, journal)` before scaling `eventstore` and `tenants` to `0`. If repair is interrupted and restarted after full or partial scale-down, re-running it reads live `0` replicas and overwrites the recorded nonzero replica counts in `native-runtime-repair.json`, permanently losing the original replica counts needed for restore.

**Approach:** Add exclusive lock serialization (`journal_lock`) and fail-closed existing-journal loading (`load_existing_journal`) to `eng/ext-secrets-1/repair_native_runtime.py`:
- Validate `native-runtime-repair.lock` (refusing symlinks) and acquire `journal_lock`.
- Before calling `kjson`, `preload`, or `kube`, open any existing `native-runtime-repair.json` with `O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC`, verify regular file and bounded size (`<= 1 MiB`), parse UTF-8 JSON, and strictly validate schema (`ALLOWED_JOURNAL_KEYS`, valid `phase`, `nativeInitializationRepeated is False`, `contractOperations == 0`, exact `WRITER_NAMES` set `('eventstore', 'tenants')` with no duplicates/missing/extra entries, exact writer keys, UIDs matching `installation-references.json`, and strict non-negative integer `replicas`).
- Preserve and reuse the existing journal's original recorded `writers` counts without overwriting them with post-scale-down zeros; on a first run (absent journal), validate live `spec.replicas` before `preload` and create the initial journal atomically with `durable_write(path, journal, create_only=True)`.
- Ensure the `finally:` restore loop attempts to restore all preserved writers (skipping any whose live UID changed) even if one writer restore raises an error.
- Add comprehensive offline unit tests in `eng/ext-secrets-1/test_repair_native_runtime.py` and update L1128 in `_bmad-output/initiative-platform/deferred-work.md`.

**Success signal:** All new tests in `eng/ext-secrets-1/test_repair_native_runtime.py` and the full offline `eng/ext-secrets-1` `unittest discover` suite pass with zero failures/errors/skips, and `eng/ext-secrets-1/local-transport/` remains untouched.

## Boundaries & Constraints

**Always:**
- Fail closed without overwriting, deleting, or scaling writers on any corrupt, tampered, symlinked, non-regular, oversized, or mismatched existing journal.
- Use `durable_write(..., create_only=True)` for initial journal creation so a concurrently appearing journal can never be overwritten.
- Keep all new unit tests deterministic, offline, fast, and confined to temporary directories.
- Leave unrelated untracked `_bmad-output/implementation-artifacts/evidence/epic-4/4-14/...` files untouched.

**Never:**
- Never add, remove, or modify files inside `eng/ext-secrets-1/local-transport/`, and never run Go commands in-place there.
- Never interpolate untrusted journal payload values into error messages.
- Never modify unrelated entries in `_bmad-output/initiative-platform/deferred-work.md`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| T-01 | First run (no journal) | Live `eventstore=1`, `tenants=2`, no `native-runtime-repair.json` | Writes initial `Prepared` journal with `create_only=True` before scaling to `0`, repairs, restores `eventstore=1` and `tenants=2`, finishes `ReadyForReadOnlyVerification` | Validates live `spec.replicas` before `preload`; refuses invalid values |
| T-02 | Restart after full or partial scale-down | Existing valid journal (`eventstore=1`, `tenants=2`), live `(0,0)` or `(0,2)`, `Prepared` or `ScopedComponentsAndAclWritten`, canonical or reversed writer order | Preserves original journal counts across every write, completes repair, restores `eventstore=1` and `tenants=2` | Never overwrites original counts with `0` |
| T-03 | Mid-repair failure followed by retry | First run fails after scale-down (both normal restore and failed restore leaving cluster at `0,0`), then retry runs | Original journal stays intact with nonzero counts; retry preserves counts and restores original nonzero replicas | Propagates failure; retry recovers cleanly |
| T-04 | Corrupt / invalid / mismatched journal | Truncated JSON, empty file, invalid UTF-8, non-dict, unexpected fields, bad `phase`, wrong `nativeInitializationRepeated`/`contractOperations`, missing/extra/duplicate writers, UID mismatch, negative/bool/string/float/`None` replicas | Fails closed before any `kjson`/`kube`/`preload` call; leaves journal bytes untouched | Raises `RuntimeError` with exact constant refusal code |
| T-05 | Symlink / non-regular / oversized journal or lock symlink / concurrent lock | Symlink (valid or dangling), directory, FIFO, `> 1 MiB` journal, symlinked lock, or held `journal_lock` | Fails closed without blocking, without following symlinks, and without mutating cluster or target files | Raises `RuntimeError` / `BlockingIOError` |
| T-06 | TOCTOU `create_only` and live UID drift | Journal appears during `preload` on first run; or live workload UID drifts with existing journal | Refuses overwrite (`FileExistsError`) or refuses repair (`new-workload-uid-changed:...`) with zero `kube` mutations | Fails closed preserving existing journal |
| T-07 | Partial restore resilience in `finally:` | One writer UID changed or one writer scale call raises during restore | Skips changed-UID writer and still restores remaining preserved writer(s) | Re-raises first restore error after attempting all writers |

</frozen-after-approval>

## Code Map

- `eng/ext-secrets-1/repair_native_runtime.py` -- added `_validate_replicas`, `_validate_writers`, `_read_regular_journal_bytes`, `load_existing_journal`, lock-guarded `repair`/`_repair_locked`, `create_only=True` initial journal write, and resilient `finally:` writer restore.
- `eng/ext-secrets-1/test_repair_native_runtime.py` -- added 12 offline unit test methods (covering T-01..T-07 across 35+ subtests) with an in-memory `FakeCluster`.
- `_bmad-output/initiative-platform/deferred-work.md` -- mark L1128 (`repair_native_runtime.py` OE4 entry) `status: done 2026-12-13` with concise `resolution:`.

## Tasks & Acceptance

**Execution:**
- [x] `eng/ext-secrets-1/repair_native_runtime.py` -- Preserve and fail-closed validate existing `native-runtime-repair.json` under `journal_lock`, use `create_only=True` on first creation, and restore preserved writer counts cleanly.
- [x] `eng/ext-secrets-1/test_repair_native_runtime.py` -- Add comprehensive offline unit tests covering first run, full/partial scale-down restart, mid-repair failure + retry, corrupt/invalid/symlinked/non-regular/oversized/mismatched journals, lock safety, TOCTOU `create_only`, and `finally:` restore behavior.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- Update L1128 (`repair_native_runtime.py`) with `status: done 2026-12-13` and `resolution:`.

**Acceptance Criteria:**
- WHEN `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_repair_native_runtime.py' -v` runs, all tests pass with zero failures/errors/skips.
- WHEN `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_*.py' -v` runs, the full offline `eng/ext-secrets-1` suite passes with zero regressions.
- WHEN `git status -sb` is inspected, `eng/ext-secrets-1/local-transport/` and unrelated working-tree files remain untouched.

## Implementation Notes

- Updated `eng/ext-secrets-1/repair_native_runtime.py` to serialize execution with `journal_lock` (`native-runtime-repair.lock`, refusing symlinks), load and validate any existing `native-runtime-repair.json` via `O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC` before cluster mutations, preserve recorded writer replica counts on restart after full or partial scale-down, create the initial journal atomically with `durable_write(..., create_only=True)`, and attempt restoration of all preserved writers in `finally:`.
- Added 12 offline unit test methods in `eng/ext-secrets-1/test_repair_native_runtime.py` covering T-01..T-07.
- Updated L1128 (`repair_native_runtime.py` OE4 entry) in `_bmad-output/initiative-platform/deferred-work.md` to `status: done 2026-12-13`.
- Verified targeted suite (`python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_repair_native_runtime.py' -v`): 12 tests OK (0 failures, 0 errors, 0 skips).
- Verified full offline suite (`python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_*.py' -v`): 546 tests OK in 158.364s (0 failures, 0 errors, 0 skips), including `test_audit_local_transport.py`.

## Verification

**Commands:**
- `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_repair_native_runtime.py' -v`
- `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_*.py' -v`
