---
title: 'Refuse unlisted private-key names in verify_packet and bound post-SIGKILL child reap in static_transport_preflight'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: '4b7d13c06d3b8f2487cb4f89c30c1b7cab4d7a29'
route: oneshot
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran:
  - quick
review_loop_iteration: 0
followup_review_recommended: false
context:
  - eng/recovery-preparation/verify_packet.py
  - eng/recovery-preparation/static_transport_preflight.py
  - eng/recovery-preparation/test_verify_packet.py
  - eng/recovery-preparation/test_static_transport_preflight.py
  - _bmad-output/initiative-platform/deferred-work.md
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** In `eng/recovery-preparation/verify_packet.py`, `secret_path` omits PKCS#12 archives (`.p12`, `.pfx`) and ECDSA/DSA SSH private-key names (`id_ecdsa*`, `id_dsa*`), allowing `inventory` (as well as `source-freeze` and `localTools` checks) to admit and hash those private-material files. In `eng/recovery-preparation/static_transport_preflight.py`, the failure/timeout handler in `run_view` calls `child.wait()` without a timeout after `os.killpg(child.pid, signal.SIGKILL)`, allowing a stuck or unreapable parser child to block indefinitely instead of failing closed.

**Approach:** Extend `secret_path` in `eng/recovery-preparation/verify_packet.py` to refuse `.p12`, `.pfx`, `id_ecdsa*`, and `id_dsa*` (case-insensitively, while continuing to allow `.pub` public keys) before any file bytes are read or hashed, preserving constant sanitized `Refusal` reasons and existing offline-only imports. In `eng/recovery-preparation/static_transport_preflight.py`, introduce a small finite `REAP_TIMEOUT_SECONDS` constant (2 seconds) for the post-`SIGKILL` `child.wait(timeout=REAP_TIMEOUT_SECONDS)` call in `run_view`, catch `subprocess.TimeoutExpired` and convert it to a fixed sanitized `Refusal(...) from None` without leaking child/input diagnostics, ensure both child pipes and the sealed `memfd` are always closed in `finally`, add targeted regression tests to `test_verify_packet.py` and `test_static_transport_preflight.py`, and close only the matching original L796 ledger entry in `_bmad-output/initiative-platform/deferred-work.md` (`status: done 2026-12-13` + `resolution:`). Do not modify any historical evidence hashes, unrelated concurrent edits, or `references/*` submodules, and leave changes uncommitted.

</intent-contract>

## Implementation Notes

- Route choice: `oneshot` (`route_source: auto`) because the change is localized to two short fail-closed guards (~15 lines of production Python across `verify_packet.py` and `static_transport_preflight.py`), focused regression tests in their two companion unittest files, and a two-line ledger closure in `deferred-work.md` (~85 lines total across 5 files, well within the 100-line / 5-file oneshot threshold).
- Files touched:
  - [verify_packet.py](../../eng/recovery-preparation/verify_packet.py): Extended `secret_path` to refuse `.p12`, `.pfx`, `id_ecdsa*`, and `id_dsa*` case-insensitively while preserving `.pub` allowance and existing offline-only imports. All callers (`inventory`, `source-freeze`, `localTools`) already evaluate `secret_path` before `file_hash` / `os.open`.
  - [static_transport_preflight.py](../../eng/recovery-preparation/static_transport_preflight.py): Added `REAP_TIMEOUT_SECONDS = 2`, bounded post-`SIGKILL` `child.wait(timeout=REAP_TIMEOUT_SECONDS)` in `run_view`, converted `subprocess.TimeoutExpired` to `Refusal('local config parser exceeded bounds and did not terminate') from None`, and nested `child.stdout.close()` / `child.stderr.close()` in `finally` so both streams and the sealed `memfd` always close cleanly.
  - [test_verify_packet.py](../../eng/recovery-preparation/test_verify_packet.py): Added `test_secret_path_refuses_pkcs12_and_ecdsa_dsa_private_keys_before_reading_bytes` and `test_local_tool_and_frozen_source_refuse_p12_and_id_ecdsa_before_hashing`.
  - [test_static_transport_preflight.py](../../eng/recovery-preparation/test_static_transport_preflight.py): Added `test_unreapable_killed_parser_fails_closed_within_reap_bound_and_closes_resources` and `test_main_sanitizes_unreapable_parser_timeout_refusal`.
  - [deferred-work.md](deferred-work.md): Closed only the matching original L796 entry with `status: done 2026-12-13` and `resolution:`.
- Confirmed no active test, workflow, or code pins hashes of `verify_packet.py` or `static_transport_preflight.py` (only immutable historical pass snapshots under `docs/implementation/story-5-4-shared-target-completion-2026-10-25/`, left untouched).

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 1 findings — high 0, medium 1, low 0, false 0, maybe-false 0
- findings:
  - `medium` `patch` `eng/recovery-preparation/test_static_transport_preflight.py` (`test_main_sanitizes_unreapable_parser_timeout_refusal`): patching `guard.TIMEOUT_SECONDS = 0.05` while `self.binding['limits']['timeoutSeconds']` stayed `10` caused `guard.preflight` to fail early on `'preflight limits changed'` before reaching `run_view` or `stalled_wait`. — Patched the test to keep `guard.TIMEOUT_SECONDS` at `10`, trigger `run_view`'s kill/reap path via an oversized stderr child (`MAX_ERROR_BYTES + 1`), and assert `len(children) == 1`, `os.killpg(pid, SIGKILL)`, `wait_calls == [guard.REAP_TIMEOUT_SECONDS]`, and closed pipes alongside sanitized CLI JSON refusal output.

## Verification

**Commands:**
- `python3 -B -m unittest discover -s eng/recovery-preparation -p 'test_*.py' -v` -- expected: all tests pass with 0 failures and 0 errors, including the new `secret_path` and `run_view` reap-timeout regression tests.
- `git diff --check` -- expected: exits 0 with no whitespace or conflict-marker issues.
- `git status --short --ignore-submodules=all` -- expected: only the 5 targeted files (`verify_packet.py`, `static_transport_preflight.py`, `test_verify_packet.py`, `test_static_transport_preflight.py`, `deferred-work.md`), this plan file, and pre-existing unrelated concurrent edits appear; no unintended files modified.

## Auto Run Result

- Status: built
- Summary: Extended `secret_path` in `eng/recovery-preparation/verify_packet.py` to refuse `.p12`, `.pfx`, `id_ecdsa*`, and `id_dsa*` private-key names (case-insensitively, excluding `.pub`) before reading or hashing bytes, bounded the post-`SIGKILL` `child.wait` in `eng/recovery-preparation/static_transport_preflight.py` (`run_view`) with `REAP_TIMEOUT_SECONDS = 2` converting `subprocess.TimeoutExpired` into a fixed sanitized `Refusal` while always closing child pipes and the sealed `memfd`, added focused regression tests to both companion test suites, and marked the matching original L796 entry in `deferred-work.md` done.
- Files changed:
  - [verify_packet.py](../../eng/recovery-preparation/verify_packet.py): Extended `secret_path` to refuse `.p12`, `.pfx`, `id_ecdsa*`, and `id_dsa*` (case-insensitively, excluding `.pub`).
  - [static_transport_preflight.py](../../eng/recovery-preparation/static_transport_preflight.py): Added `REAP_TIMEOUT_SECONDS = 2`, bounded post-`SIGKILL` `child.wait(timeout=REAP_TIMEOUT_SECONDS)` catching `subprocess.TimeoutExpired` into a fixed sanitized `Refusal` (`from None`), and nested `child.stdout.close()`/`child.stderr.close()` in `finally`.
  - [test_verify_packet.py](../../eng/recovery-preparation/test_verify_packet.py): Added regression tests verifying `.p12`/`.pfx`/`id_ecdsa*`/`id_dsa*` refusal before `file_hash`/`os.open` across `inventory`, `localTools`, and `source-freeze`, while preserving `.pub` allowance.
  - [test_static_transport_preflight.py](../../eng/recovery-preparation/test_static_transport_preflight.py): Added regression tests verifying bounded post-`SIGKILL` reap timeout, sanitized `Refusal` without secret leakage, and pipe/`memfd` closure in `run_view` and `main()`.
  - [deferred-work.md](deferred-work.md): Added `status: done 2026-12-13` and `resolution:` directly beneath the matching original L796 entry.
  - [plan-dw-796-recovery-secret-path-and-parser-wait.md](plan-dw-796-recovery-secret-path-and-parser-wait.md): Build-auto plan, triage log, and run result.
- Review findings breakdown:
  - Patched (1 — high 0, medium 1, low 0): `test_main_sanitizes_unreapable_parser_timeout_refusal` initially patched `guard.TIMEOUT_SECONDS = 0.05` against `binding['limits']['timeoutSeconds'] == 10`, causing `preflight` to fail before `run_view`; patched to keep `TIMEOUT_SECONDS == 10`, trigger `run_view`'s kill/reap path via oversized stderr, and assert `Popen`, `SIGKILL`, `wait(timeout=REAP_TIMEOUT_SECONDS)`, and closed pipes.
  - Deferred (0): none.
  - Rejected (0): none.
- Follow-up review recommendation: `false` (patched counts by verdict: high 0, medium 1, low 0).
- Verification performed:
  - `python3 -B -m unittest discover -s eng/recovery-preparation -p 'test_*.py' -v` — PASS (`Ran 613 tests in 63.164s`, `OK`; 0 failures, 0 errors; +4 new tests over 609 baseline).
  - `git diff --check` — PASS (exit 0).
  - `git status --short --ignore-submodules=all` — PASS (only targeted files, this plan file, and pre-existing unrelated staging-foundation edits present; changes left uncommitted per parent orchestrator instructions).
- Residual risks:
  - Historical evidence snapshots under `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-dependencies-pass-*.json` retain historical SHA-256 digests of `verify_packet.py` and `static_transport_preflight.py` from that past pass; intentionally left untouched as historical artifacts.
  - Related duplicate/individual ledger entries (original L826/L830, currently lines 834–841 of `deferred-work.md`) remain open for the parent orchestrator to triage as superseded as requested.
  - Changes remain uncommitted in the working copy per parent orchestrator instructions.
