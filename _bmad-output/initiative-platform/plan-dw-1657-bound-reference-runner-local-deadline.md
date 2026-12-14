---
title: 'Bound reference check payload local deadline against actual invocation time'
type: bugfix
status: built
deferred_work_line: 1657
source_spec: '_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md'
date: '2026-12-14'
baseline_revision: '3de3dd880e2d5395454f2e7a57992ce7277ccf28'
---

## Problem

Deferred-work ledger item L1657 (R4-B5): In `checks/reference/runner.py`, `validate_invocation` bounded `(deadlineAt - startedAt)` to `(0, 3600]` seconds and `execute` bounded `(deadlineAt - startedAt)` to `check['timeoutSeconds']`, while `Context.__init__` stored `self.deadline = timestamp(invocation['deadlineAt'])` directly and `Context.remaining()` computed `(self.deadline - now)` (also used to arm `signal.setitimer(signal.ITIMER_REAL, ...)`). Consequently, an invocation with a future `startedAt` (for example `now + 10_000s`) and `deadlineAt = startedAt + 10s` passed validation with a 10s duration, yet received a ~10,010s local budget and `SIGALRM` timer.

## Changes

- `checks/reference/runner.py`
  - Added `MAX_DURATION_SECONDS = 3600` and `utc_now()` helper (reused by `instant`, `Context`, and `execute`).
  - Updated `Context.__init__` to validate `(deadlineAt - startedAt)` in `(0, MAX_DURATION_SECONDS]` and `max_budget` in `(0, MAX_DURATION_SECONDS]` (rejecting booleans and non-numeric values), preserve `self.executor_deadline = timestamp(invocation['deadlineAt'])`, clamp `self.deadline = min(executor_deadline, invoked_at + min(duration, max_budget))` against actual invocation time, and anchor a monotonic local deadline `self._monotonic_deadline = invoked_monotonic + (self.deadline - invoked_at).total_seconds()`.
  - Updated `Context.remaining()` to return `min(wall_remaining, monotonic_remaining)` and raise `TimeoutError()` when `<= 0`, bounding the payload-local budget against both future `startedAt` and backward wall-clock steps while preserving the independent executor wall-clock deadline (`deadlineAt`).
  - Updated `execute()` to capture `invoked_at` / `invoked_monotonic` at invocation entry, validate `check['timeoutSeconds']` in `(0, MAX_DURATION_SECONDS]` (returning `unsafe-context` on invalid values), pass `max_budget=timeout_seconds`, `invoked_at`, and `invoked_monotonic` into `Context`, and arm `signal.setitimer(signal.ITIMER_REAL, context.remaining())` inside the `try:` block so `SIGALRM` is always restored even if `remaining()` expires between setup and arming.
- `checks/reference/test_reference_suites.py`
  - Added tests covering: future `startedAt` bounding `Context.remaining()`, `SIGALRM` timer arming, prompt HTTP timeout, and prompt `SIGALRM` timeout; past `startedAt` retaining the tighter independent executor `deadlineAt` and already-expired `deadlineAt` returning `timed-out` / `deadline-expired` without contacting the endpoint; direct `Context(...)` instantiation clamping local budget and rejecting invalid durations/`max_budget`; invalid descriptor `timeoutSeconds` refusal; and backward/forward wall-clock steps.
- `_bmad-output/initiative-platform/deferred-work.md`
  - Marked original L1657 (`Bound the reference check payload's local deadline against actual invocation time.`) `status: done 2026-12-14`.

## Verification

- `python3 -B -m unittest discover -s checks/reference -p 'test_*.py' -v` -> 27 tests OK
- `python3 -O -B -m unittest discover -s checks/reference -p 'test_*.py' -v` -> 27 tests OK
