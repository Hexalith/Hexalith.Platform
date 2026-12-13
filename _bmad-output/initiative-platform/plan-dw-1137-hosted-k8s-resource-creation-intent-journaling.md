---
title: 'Add atomic ledger writes, pre-create intent journaling, and identity reconciliation for hosted Kubernetes resource creation'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: '5cd0ff54fc660e8842998ccdd87e52cb93813aca'
route: quick
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran:
  - self-review
review_loop_iteration: 0
context:
  - _bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Deferred-work ledger item L1137 (R5-B2): `Installer.create` in `eng/ext-secrets-1/install_isolated_registry.py` records `created-resource-references.json` only after `kube('create', ...)` returns, and `Installer.write` uses non-atomic `Path.write_bytes`. A lost `kube('create', ...)` response, malformed create response, or interrupted ledger write leaves a created Kubernetes resource unrecorded and can truncate or corrupt evidence JSON files.

**Approach:** Harden `Installer.write`, `Installer.create`, and add explicit identity reconciliation in `eng/ext-secrets-1/install_isolated_registry.py`:
- **Atomic, symlink-refusing `Installer.write`:** Validate that `self.evidence` is a real directory (not a symlink), `name` is a single safe filename without path traversal, and the target file is absent or a regular file (refusing symlinks and directories), then write via `native_journal.durable_write` (temp file + flush + `os.fsync` + atomic `os.replace` + parent directory `os.fsync`).
- **Pre-create intent journaling in `Installer.create`:**
  - Serialize creation and reconciliation under `journal_lock` (`resource-creation-journal.lock`, refusing symlinks/non-regular lock files).
  - Read and strictly validate any existing `resource-creation-journal.json` and `created-resource-references.json` via `O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC` (regular file, bounded size, UTF-8 JSON, strict schema). Fail closed before any `kube(...)` call if any journal/ledger file is symlinked, non-regular, oversized, corrupt, or contains any unresolved pending creation (`CreationStarted`, `CreationUnknown`, `CreationCommittedPendingLedger`).
  - Deep-copy the caller manifest, validate required metadata, reject pre-populated reserved label `hexalith.io/creation-intent-id`, check cluster absence (`create-name-already-exists`), stamp a unique per-attempt label `hexalith.io/creation-intent-id: <intentId>`, and durably journal `phase: 'CreationStarted'` with deterministic public identity metadata (`intentId`, `reference`, `kind`, `apiVersion`, `namespace`, `name`, `ownershipLabel`, `startedAt`; `secretType`/`secretDataKeys` for Secrets without any secret values or value hashes, `publicSpecSha256` for non-Secrets) BEFORE invoking `kube('create', ...)`.
  - Use `-o json` for non-Secrets (verifying returned `kind`, `apiVersion`, `name`, `namespace`, `hexalith.io/creation-intent-id`, `uid`, `resourceVersion`) and metadata-only `-o jsonpath={.metadata.uid}{" "}{.metadata.resourceVersion}` for Secrets (never reading back Secret `.data`). On lost response, timeout, exception, or malformed/mismatched create output, mark `phase: 'CreationUnknown'` (best-effort durable write while `CreationStarted` already remains durable on disk) and raise without leaking raw stdout or secret values.
  - On confirmed create response, durably transition journal to `CreationCommittedPendingLedger` (with `creationIdentity`), durably write the backward-compatible list schema `created-resource-references.json` via `self.write(...)`, then durably transition journal to `Created` and sync `self.created`.
- **Explicit identity reconciliation (`Installer.reconcile_pending_creations`):**
  - Under `journal_lock`, inspect pending entries (`CreationStarted`, `CreationUnknown`, `CreationCommittedPendingLedger`) against live Kubernetes state (using `-o json` for non-Secrets and metadata-only `jsonpath` for Secrets so Secret `.data` is never read).
  - Recover live resources whose `kind`, `apiVersion`, `namespace`, `name`, and `hexalith.io/creation-intent-id == intentId` match (and whose `uid` — plus `resourceVersion` for Secrets — matches any already-recorded `creationIdentity`): record confirmed identity into the journal, idempotently append `reference` to `created-resource-references.json` and `self.created`, and mark `phase: 'Created'`.
  - Cleanly mark `CreationStarted`/`CreationUnknown` entries whose resource is `NotFound` as `phase: 'Absent'` (failing closed if a `CreationCommittedPendingLedger` resource is unexpectedly missing).
  - Fail closed without adopting or clearing the pending entry if a live resource has missing/mismatched ownership label, mismatched kind/apiVersion/name/namespace/type/identity, or malformed observation.
- Preserve exact backward compatibility of `created-resource-references.json` (JSON array of reference strings) and subclasses (`AuthorityInstaller`, `CustodyInstaller`, `Maintenance`).
- Add comprehensive offline unit tests in `eng/ext-secrets-1/test_install_isolated_registry_journaling.py` and update L1137 in `_bmad-output/initiative-platform/deferred-work.md`.

**Success signal:** All new tests in `eng/ext-secrets-1/test_install_isolated_registry_journaling.py` and the full offline `eng/ext-secrets-1` `unittest discover` suite pass with zero failures/errors/skips, and `eng/ext-secrets-1/local-transport/` and unrelated working-tree files remain untouched.

## Boundaries & Constraints

**Always:**
- Preserve `created-resource-references.json` as a JSON list of resource reference strings.
- Persist pre-create intent durably to `resource-creation-journal.json` before invoking `kube('create', ...)`.
- Keep Secret `.data`/`.stringData` out of journals, error messages, and reconciliation readbacks (metadata-only `jsonpath` for Secrets).
- Fail closed on symlinks, non-regular files, path traversal, corrupt/oversized journals or ledgers, unresolved pending intents, and conflicting/unowned live resources.
- Leave unrelated working-tree files untouched and unstaged.

**Never:**
- Never add, remove, or modify files inside `eng/ext-secrets-1/local-transport/`, and never run Go commands in-place there.
- Never interpolate secrets or untrusted kube/journal payloads into error messages.
- Never modify unrelated entries in `_bmad-output/initiative-platform/deferred-work.md`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| T-01 | `Installer.write` atomicity & symlink/traversal refusal | Interrupted `os.replace`, symlinked target, symlinked evidence dir, directory target, traversal filename (`../x`) | Existing file remains intact on write interruption; temp file cleaned; symlinks/non-regular/traversal rejected before modifying target | Propagates `OSError` on replace failure; raises constant `RuntimeError` on symlink/traversal |
| T-02 | Clean `Installer.create` happy path (non-Secret, Secret, cluster-scoped Namespace) | Empty evidence dir, absent cluster object, valid `kube('create')` response | Pre-create `CreationStarted` entry with `intentId` and `hexalith.io/creation-intent-id` label is durably on disk BEFORE `kube('create')`; Secret journal omits `.data`/hashes; final journal is `Created` with `uid`/`resourceVersion` and `created-resource-references.json` contains reference | N/A |
| T-03 | Pre-create refusal cases | Pre-existing cluster resource (`create-name-already-exists`), reserved `hexalith.io/creation-intent-id` label, invalid manifest, pre-create journal write `OSError` | Fails closed before calling `kube('create')`; no orphan intent or mutated ledger | Constant `RuntimeError` or `OSError` |
| T-04 | Lost `kube('create')` response / timeout / malformed create output | `kube('create')` raises `TimeoutExpired`/`RuntimeError` or returns malformed/truncated JSON or mismatched metadata/label or invalid Secret jsonpath | Entry durably preserved as `CreationUnknown` (or `CreationStarted` if second write also fails); `created-resource-references.json` untouched; subsequent `create()` refuses until reconciled; zero raw stdout/secret leakage | Propagates failure or constant `RuntimeError('original-create-response-identity-unavailable')` |
| T-05 | Interrupted ledger write after `kube('create')` succeeds | `self.write('created-resource-references.json', ...)` raises `OSError` after `kube('create')` returns identity (with prior ledger entries present) | Existing `created-resource-references.json` remains intact and uncorrupted; journal durably records `CreationCommittedPendingLedger` with exact `uid`/`resourceVersion`; subsequent `create()` refuses until reconciled | Propagates `OSError` |
| T-06 | Reconciliation recovers created non-Secret & Secret | Pending `CreationUnknown`, `CreationStarted`, or `CreationCommittedPendingLedger`; live resource matches exact metadata + `hexalith.io/creation-intent-id` (and `uid`/Secret `rv` when previously committed) | Records confirmed identity in journal, appends reference idempotently to `created-resource-references.json` and `self.created`, marks `Created`; Secret reconciliation uses metadata-only `jsonpath` (never reads `.data`); subsequent `create()` succeeds | N/A |
| T-07 | Reconciliation resolves `NotFound` cleanly | Pending `CreationStarted` / `CreationUnknown` whose live query returns empty stdout | Marks entry `Absent`, does not add to `created-resource-references.json`; subsequent `create()` (including retry of same resource) succeeds with a new `intentId` | `CreationCommittedPendingLedger` missing live fails closed |
| T-08 | Reconciliation fails closed on conflicting / unowned live resource | Live object lacks `hexalith.io/creation-intent-id`, has different `intentId`, mismatched kind/apiVersion/namespace/name/secretType/uid, or malformed observation | Refuses to adopt resource, does not mutate `created-resource-references.json`, preserves pending journal entry | Constant `RuntimeError` |
| T-09 | Corrupt / symlinked / non-regular / oversized journal, ledger, or lock | Symlinked journal/ledger/lock, FIFO/dir, oversized file, invalid UTF-8/JSON, malformed entry schema, held lock | Both `create()` and `reconcile_pending_creations()` fail closed before any `kube(...)` call | Constant `RuntimeError` or `BlockingIOError` |

</frozen-after-approval>

## Code Map

- `eng/ext-secrets-1/install_isolated_registry.py` -- atomic symlink-safe `Installer.write`, pre-create intent journaling in `Installer.create`, and live identity reconciliation in `Installer.reconcile_pending_creations`.
- `eng/ext-secrets-1/test_install_isolated_registry_journaling.py` -- comprehensive offline unit tests covering T-01..T-09.
- `_bmad-output/initiative-platform/deferred-work.md` -- mark L1137 `status: done 2026-12-13` with concise `resolution:`.

## Tasks & Acceptance

**Execution:**
- [x] `eng/ext-secrets-1/install_isolated_registry.py` -- Replace non-atomic `Installer.write` with symlink-safe `durable_write`, add locked pre-create intent journaling to `Installer.create`, and implement `Installer.reconcile_pending_creations`.
- [x] `eng/ext-secrets-1/test_install_isolated_registry_journaling.py` -- Add offline unit tests for T-01..T-09.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- Update L1137 with `status: done 2026-12-13` and `resolution:`.

**Acceptance Criteria:**
- WHEN `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_install_isolated_registry_journaling.py' -v` runs, all tests pass with zero failures/errors/skips.
- WHEN `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_*.py' -v` runs, the full offline `eng/ext-secrets-1` suite passes with zero regressions.
- WHEN `git status -sb` is inspected, `eng/ext-secrets-1/local-transport/` and unrelated working-tree files remain untouched.

## Implementation Notes

- Replaced non-atomic `Path.write_bytes` in `Installer.write` (`eng/ext-secrets-1/install_isolated_registry.py`) with `native_journal.durable_write` guarded by real-directory, single-segment filename, and regular-or-absent file checks (refusing symlinks, directories, and traversal).
- Hardened `Installer.create` under `journal_lock` (`resource-creation-journal.lock`) to strictly validate existing `resource-creation-journal.json` and `created-resource-references.json` via `O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC`, fail closed on unresolved pending intents or corrupt/symlinked/oversized files before any `kube` call, stamp each creation manifest copy with unique label `hexalith.io/creation-intent-id`, durably journal `CreationStarted` BEFORE calling `kube('create', ...)` (recording only public metadata for Secrets), preserve `CreationUnknown` on lost/timed-out/malformed responses without leaking raw stdout or secret values, durably record `CreationCommittedPendingLedger` before atomically updating backward-compatible `created-resource-references.json`, and finalize `Created`.
- Added `Installer.reconcile_pending_creations()` to reconcile pending intents (`CreationStarted`, `CreationUnknown`, `CreationCommittedPendingLedger`) against live Kubernetes state (using metadata-only `jsonpath` for Secrets and `-o json` for non-Secrets), recovering owned resources into `created-resource-references.json` and `self.created` idempotently, clearing `NotFound` non-committed intents as `Absent`, and failing closed on missing committed resources, unowned/conflicting live resources, or corrupt/symlinked files.
- Added 13 offline unit test methods across 3 test classes in `eng/ext-secrets-1/test_install_isolated_registry_journaling.py` covering T-01..T-09.
- Updated L1137 (`Hosted Kubernetes resource creation needs intent journaling and identity reconciliation.`) in `_bmad-output/initiative-platform/deferred-work.md` to `status: done 2026-12-13`.
- Verified targeted suites:
  - `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_install_isolated_registry_journaling.py' -v`: 13 tests OK (0 failures, 0 errors, 0 skips).
  - `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_install_hmac_authority.py' -v`: 17 tests OK (0 failures, 0 errors, 0 skips).
  - `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_operational_review.py' -v`: 10 tests OK (0 failures, 0 errors, 0 skips).
  - `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_preload_isolated_image.py' -v`: 9 tests OK (0 failures, 0 errors, 0 skips).
- Verified full offline suite (`python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_*.py' -v`): 571 tests OK in 108.508s (0 failures, 0 errors, 0 skips), including `test_audit_local_transport.py`.

## Verification

**Commands:**
- `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_install_isolated_registry_journaling.py' -v`
- `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_*.py' -v`
