---
title: 'Add durable pre-issuance recovery identity and protected response cleanup for hosted metadata-token issuance'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: 'fdc52348a2b73df125bddd06373ee153994292cc'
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

**Problem:** Deferred-work ledger item L1133 (R5-B1): `create_metadata_credential` in `eng/ext-secrets-1/install_current_inventory.py` calls OpenBao `auth/token/create-orphan` with a static `display_name` before any `durable_write` and parses `created.stdout` (`client_token`, `accessor`, `lease_duration`) outside the cleanup/rollback block. A lost `create-orphan` response or a malformed/partial success leaves an unrecorded orphan token with no durable pre-issuance recovery identity, and a subsequent retry can silently overwrite prior state and recreate the policy.

**Approach:** Harden `create_metadata_credential` and add an explicit reconciliation helper in `eng/ext-secrets-1/install_current_inventory.py`:
- Serialize provisioning and reconciliation under `journal_lock` (`metadata-credential-provisioning.lock`, refusing symlinks and non-regular lock files).
- Inspect any existing `metadata-credential-provisioning.json` via `O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC` (regular-file check, `<= 1 MiB` cap, UTF-8 JSON dict validation) before any OpenBao or Kubernetes calls; fail closed on corrupt/invalid/symlinked/unresolved journals without mutating cluster or provider state, and only allow retry over a cleanly reconciled `RevokedAndPolicyRemoved` journal (archiving it atomically via `durable_write(..., create_only=True)`).
- Generate a unique per-attempt recovery identity (`issuanceId`, `displayName = ext-secrets-1-inventory-metadata-<issuanceId>`, `recoveryMeta = {issuance_id, policy, secret_reference}`) and durably persist `phase: 'IssuanceStarted'` via `durable_write` BEFORE calling `auth/token/create-orphan`, passing `display_name` and `meta` to OpenBao (never persisting raw token secrets). If pre-issuance `durable_write` fails, delete only the newly created policy and never call `create-orphan`.
- Move `auth/token/create-orphan` and sanitized response parsing (`_parse_orphan_token_response`) inside the protected cleanup/rollback block:
  - Lost response or unparseable/missing-both response preserves the pre-issuance recovery identity on disk with `phase: 'IssuanceUnknown'`, strips the newly created policy (`scopePolicyRemoved`), and never leaks raw stdout or token material in errors or journals.
  - Malformed/incomplete response with extractable `accessor` immediately records `accessor`, revokes the token via `auth/token/revoke-accessor`, deletes the policy, and zeros any extracted token bytearray in `finally:`.
  - Malformed/incomplete response with extractable `client_token` but missing `accessor` immediately revokes via `application_request(..., 'token', 'revoke', '-self')`, deletes the policy, and zeros the token bytearray in `finally:`.
  - Valid issuance transitions `IssuanceStarted` -> `Issued` -> `Stored` (recording `secretIdentity` when returned) and preserves downstream rollback semantics (revoking token, cleaning up matching Secret with pinned `identity` when available, removing policy, zeroing token).
- Add explicit `reconcile_pending_metadata_credential(installer)` helper that locates an orphaned token via `auth/token/accessors` + `auth/token/lookup-accessor` matching exact `orphan is True`, `display_name` (with or without OpenBao's `token-` prefix), and `meta.{issuance_id,policy}` (or uses recorded `accessor`), revokes it via `auth/token/revoke-accessor`, removes lingering scope policy, and transitions the journal to `RevokedAndPolicyRemoved`.
- Add comprehensive offline unit tests in `eng/ext-secrets-1/test_metadata_credential_provisioning.py` and update L1133 in `_bmad-output/initiative-platform/deferred-work.md`.

**Success signal:** All new tests in `eng/ext-secrets-1/test_metadata_credential_provisioning.py`, existing `test_review_provisioning.py` / `test_credential_cleanup.py`, and the full offline `eng/ext-secrets-1` `unittest discover` suite pass with zero failures/errors/skips, and `eng/ext-secrets-1/local-transport/` and unrelated working-tree files remain untouched.

## Boundaries & Constraints

**Always:**
- Persist pre-issuance recovery identity durably before invoking `auth/token/create-orphan`.
- Zero `bytearray` token buffers in `finally:` on every error path and never write raw token values or raw stdout into journals or exception messages.
- Fail closed without mutating OpenBao/Kubernetes on any unresolved, corrupt, symlinked, non-regular, or oversized existing journal.
- Preserve compatibility with existing tests in `eng/ext-secrets-1/test_review_provisioning.py` and `eng/ext-secrets-1/test_credential_cleanup.py`.
- Leave unrelated modified/untracked Story 4.14 / `eng/staging-foundation/` working-tree files untouched and unstaged.

**Never:**
- Never add, remove, or modify files inside `eng/ext-secrets-1/local-transport/`, and never run Go commands in-place there.
- Never interpolate secrets or untrusted response/journal payloads into error messages.
- Never modify unrelated entries in `_bmad-output/initiative-platform/deferred-work.md`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| T-01 | Clean issuance happy path | Absent journal, valid OpenBao create-orphan response, `installer.secret` returns UID/RV | Pre-issuance `IssuanceStarted` with `issuanceId`/`displayName`/`recoveryMeta` is durable on disk before `create-orphan`; request carries matching `display_name` + `meta`; final journal is `Stored` with `accessor` and `secretIdentity`, no raw token | N/A |
| T-02 | Pre-issuance journal write failure | `durable_write` raises `OSError` on `IssuanceStarted` | Deletes newly written policy; `create-orphan` and `installer.secret` are never called | Propagates `OSError` |
| T-03 | Lost `create-orphan` response | `installer.bao` raises on `create-orphan` (with policy delete succeeding or failing) | Retains `IssuanceUnknown` journal with `issuanceId`/`displayName`/`recoveryMeta`, `accessor: None`, `scopePolicyRemoved: True/False` | Propagates original error; no secret leaked |
| T-04 | Malformed JSON / missing `auth` | Empty, truncated JSON with secret marker, invalid UTF-8, array, missing/empty `auth` | Retains `IssuanceUnknown` + recovery identity, deletes policy, never calls `installer.secret` | Raises constant `RuntimeError('metadata-credential-issuance-response-malformed')` with zero stdout leakage |
| T-05 | Partial response with `accessor` | Missing/empty `client_token` or missing/invalid/bool/zero `lease_duration` | Records `accessor`, revokes via `auth/token/revoke-accessor`, deletes policy, zeros any token buffer, transitions to `RevokedAndPolicyRemoved` (or preserves `CleanupPending` + `accessor` if `revoke-accessor` fails) | Raises constant refusal or revocation error |
| T-06 | Partial response with `client_token` only | Valid `client_token`, missing/empty `accessor` | Revokes via `application_request(..., 'token', 'revoke', '-self')`, deletes policy, zeros token (or reverts to `IssuanceUnknown` if revoke fails) | Raises refusal or revocation error |
| T-07 | Downstream failure after valid issuance | `Issued` write `OSError`, `installer.secret` error, or `Stored` write `OSError` | Revokes token, deletes Secret only when `secretCreationPhase` started (passing pinned `identity` when returned), deletes policy, zeros token, preserves accurate journal state | Propagates failure |
| T-08 | Re-entry on unresolved / corrupt / adversarial journal | Unresolved phases (`IssuanceStarted`, `IssuanceUnknown`, `Issued`, `CleanupPending`, `Stored`, `Revoked`, inconsistent terminal), corrupt/oversized/symlink/dir/FIFO journal, lock symlink, held lock | Fails closed before any `bao`/`kube` call, leaving prior journal bytes untouched | Constant refusal `RuntimeError` or `BlockingIOError` |
| T-09 | Explicit reconciliation + retry | Lost response leaves live orphan on OpenBao, blind retry blocked, `reconcile_pending_metadata_credential` runs, then retry runs | Locates exact unique orphan via `accessors` + `lookup-accessor`, revokes only that accessor, removes lingering policy, marks `RevokedAndPolicyRemoved`; next `create_metadata_credential` archives prior journal and succeeds with new `issuanceId`; refuses ambiguity/unsafe phases | Fails closed on ambiguity, `Stored`, or uncleaned Secret |

</frozen-after-approval>

## Code Map

- `eng/ext-secrets-1/install_current_inventory.py` -- added lock/journal safety helpers (`_ensure_regular_or_absent_lock`, `_read_existing_journal`, `_is_reconciled_terminal_journal`, `_best_effort_durable_write`), sanitized response parser (`_parse_orphan_token_response`), accessor-revocation helper (`_revoke_accessor_and_policy`), orphan lookup/reconciliation (`_find_orphaned_accessor`, `reconcile_pending_metadata_credential`), and hardened `create_metadata_credential`.
- `eng/ext-secrets-1/test_metadata_credential_provisioning.py` -- added 12 offline unit test methods covering T-01..T-09.
- `_bmad-output/initiative-platform/deferred-work.md` -- marked L1133 (`Hosted metadata-token issuance lacks a durable pre-issuance recovery identity.`) `status: done 2026-12-13` with concise `resolution:`.

## Tasks & Acceptance

**Execution:**
- [x] `eng/ext-secrets-1/install_current_inventory.py` -- Add durable pre-issuance recovery identity, lock/prior-journal fail-closed checks, protected response parsing + accessor/token cleanup, and `reconcile_pending_metadata_credential`.
- [x] `eng/ext-secrets-1/test_metadata_credential_provisioning.py` -- Add 12 offline unit test methods covering pre-issuance ordering, lost/malformed/partial responses, downstream rollback, re-entry refusal, symlink/lock safety, and end-to-end reconciliation.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- Update L1133 with `status: done 2026-12-13` and `resolution:`.

**Acceptance Criteria:**
- WHEN `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_metadata_credential_provisioning.py' -v` and `test_review_provisioning.py` run, all tests pass with zero failures/errors/skips.
- WHEN `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_*.py' -v` runs, the full offline `eng/ext-secrets-1` suite passes with zero regressions.
- WHEN `git status -sb` is inspected, `eng/ext-secrets-1/local-transport/` and unrelated working-tree files remain untouched.

## Implementation Notes

- Updated `eng/ext-secrets-1/install_current_inventory.py` to serialize `create_metadata_credential` and `reconcile_pending_metadata_credential` under `journal_lock` (`metadata-credential-provisioning.lock`, refusing symlinks and non-regular lock files), validate any existing `metadata-credential-provisioning.json` via `O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC` (refusing unresolved/corrupt/symlinked/non-regular/oversized journals before any OpenBao or Kubernetes calls while archiving cleanly reconciled `RevokedAndPolicyRemoved` journals), durably persist a unique pre-issuance recovery identity (`IssuanceStarted`, `issuanceId`, `displayName`, OpenBao `meta`) before calling `auth/token/create-orphan`, move response parsing (`_parse_orphan_token_response`) inside the protected rollback block (revoking extractable `accessor` via `auth/token/revoke-accessor` or `client_token` via `token revoke -self`, preserving `IssuanceUnknown` with recovery identity on lost/unparseable responses without leaking raw stdout or tokens, zeroing token bytearrays in `finally:`), and provide `reconcile_pending_metadata_credential` for explicit orphaned-token recovery.
- Added 12 offline unit test methods in `eng/ext-secrets-1/test_metadata_credential_provisioning.py` covering T-01..T-09.
- Updated L1133 (`Hosted metadata-token issuance lacks a durable pre-issuance recovery identity.`) in `_bmad-output/initiative-platform/deferred-work.md` to `status: done 2026-12-13`.
- Verified targeted suites:
  - `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_metadata_credential_provisioning.py' -v`: 12 tests OK (0 failures, 0 errors, 0 skips).
  - `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_review_provisioning.py' -v`: 15 tests OK (0 failures, 0 errors, 0 skips).
  - `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_credential_cleanup.py' -v`: 7 tests OK (0 failures, 0 errors, 0 skips).
- Verified full offline suite (`python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_*.py' -v`): 558 tests OK in 147.221s (0 failures, 0 errors, 0 skips), including `test_audit_local_transport.py`.

## Verification

**Commands:**
- `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_metadata_credential_provisioning.py' -v`
- `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_review_provisioning.py' -v`
- `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_*.py' -v`
