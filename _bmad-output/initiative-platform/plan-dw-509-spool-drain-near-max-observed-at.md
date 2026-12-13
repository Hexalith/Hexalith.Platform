---
title: 'Keep a near-max observation time from aborting the rest of a security-spool drain'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: '21e4ab17adc90d8710e430d70fc7f78f61319fcc'
route: oneshot
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context: []
warnings: []
deferred:
  - summary: >-
      A persisted security-spool record with a future ObservedAt is accepted by CaptureCore and, now without overflow, is automatically appended as inside the recovery horizon.
    evidence: |-
      Pre-existing behavior (non-overflowing future records were already appended before this change); ObserveAsync refuses a staged future ObservedAt (ReplicatedSecurityObservationSpool.cs:78) but CaptureCore validates only offset and UtcDay. Already tracked separately as ledger entry EH03 "Reject a security-spool observation whose observed time is in the future."
    location: >-
      src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs:566
    severity: low
---

<intent-contract>

## Intent

**Problem:** Deferred-work ledger line 509 (EH02, from the code review of `spec-plat-actor-history-1-t1-immutable-custody-contracts.md`): `ReplicatedSecurityObservationSpool.DrainAsync` computes `record.ObservedAt + PlatformAcceptedEnvelopeTiming.RecoveryHorizon` with no overflow guard. `CaptureCore` accepts a persisted record whose `ObservedAt` is within 24h of `DateTimeOffset.MaxValue`, so the addition throws `ArgumentOutOfRangeException`, the drain catch-all returns the current count, and every later routable record (other source streams) is skipped for that drain. `RecoverOriginalAsync` uses the same expression.

**Approach:** Replace both horizon comparisons with an overflow-free elapsed-time comparison (`now - observedAt < RecoveryHorizon`, which is exactly equivalent to `now < observedAt + RecoveryHorizon` wherever the latter is defined, and never throws because any two `DateTimeOffset` values differ by less than `TimeSpan.MaxValue`). A near-max (future) observation is therefore treated as still inside the automatic horizon, exactly like any other not-yet-aged record, and the drain proceeds to later records. Add a regression test that drives a persisted near-max pending record followed by an ordinary pending record on another source stream through `DrainAsync` and proves both are drained and acknowledged, and that `RecoverOriginalAsync` refuses the near-max original without issuing a recovery request.

</intent-contract>

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs` -- add a private `WithinRecoveryHorizon(DateTimeOffset observedAt)` helper using `clock.GetUtcNow() - observedAt < PlatformAcceptedEnvelopeTiming.RecoveryHorizon`, and use it in `DrainAsync` (automatic append gate) and `RecoverOriginalAsync` (aged-original gate) -- removes the only overflowing arithmetic on persisted `ObservedAt`.
- [x] `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs` -- add `NearMaxObservationTimeDoesNotAbortRemainingDrain` (persisted anchored state with seq 1 at `DateTimeOffset.MaxValue - 1h` UTC / day `9999-12-31`, seq 2 at the fixture clock; drain returns 2, both receipts persisted; `RecoverOriginalAsync` on seq 1 returns null with zero recovery requests).

**Acceptance Criteria:**
- WHEN the spool holds a pending record whose `ObservedAt` is within the recovery horizon of `DateTimeOffset.MaxValue` ahead of later routable records, `DrainAsync` shall process and acknowledge the later records instead of returning early.
- WHEN `RecoverOriginalAsync` targets a retained original with a near-max `ObservedAt`, it shall refuse (return null) without issuing a recorder recovery request.
- The existing horizon behavior (append before H, no automatic append at/after H, aged recovery after H) shall be unchanged.

## Implementation Notes

Oneshot route: a single overflow-free comparison helper plus one regression test, well under 100 lines in two files. The custody test class is not tracked by `eng/tuple-ci-*-suites.json` requiredCount bookkeeping (tuple-ci runs only named methods of this class), so no CI bookkeeping changes are needed.

- Touched `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs` (new private `WithinRecoveryHorizon` helper, used at the DrainAsync append gate and the RecoverOriginalAsync aged gate) and `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs` (new `NearMaxObservationTimeDoesNotAbortRemainingDrain`). CRLF endings preserved.
- Red check: with the baseline spool source restored, the new test failed (drain returned 0 after the overflow); with the fix it passes.
- Surprise: `-p:TreatWarningsAsErrors=true` turns the environment's NuGet audit advisory NU1903 (Microsoft.Bcl.Cryptography 10.0.2, pre-existing, unrelated) into an error, so builds use `-p:WarningsNotAsErrors=NU1903` while keeping compiler warnings as errors.

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 3 findings — high 0, medium 0, low 2, false 1, maybe-false 0
- findings:
  - `[low]` `[reject]` The RecoverOriginalAsync assertion in the new test also passes on baseline (the overflow was caught and returned null), so it does not discriminate the fix — true, but externally a refusal by overflow and a refusal inside the horizon are indistinguishable; making it discriminating would need extra test seams. It still guards non-regression, and the DrainAsync half is a proven red/green regression check.
  - `[low]` `[defer]` Future-dated persisted ObservedAt is accepted by CaptureCore and automatically appended — pre-existing behavior not caused by this change, already tracked as separate ledger entry EH03; recorded in frontmatter `deferred`.
  - `[false]` `[reject]` Plan execution checkboxes unchecked and verification results unrecorded while in-review — names no defect in code; checkboxes are ticked and results recorded at Finalize per the workflow.

## Verification

**Commands:**
- `dotnet build tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:TreatWarningsAsErrors=true -p:WarningsNotAsErrors=NU1903` -- expected: build succeeds with 0 warnings/errors.
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build -- --filter-class Hexalith.Platform.Custody.Tests.ReplicatedSecurityObservationSpoolTests` -- expected: all pass, including the new test.
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build` -- expected: whole custody suite passes.

## Auto Run Result

Status: built

- Summary: `ReplicatedSecurityObservationSpool` now compares the automatic recovery horizon as elapsed time (`now - ObservedAt < H`) instead of `now < ObservedAt + H`, so a persisted near-max ObservedAt no longer throws and aborts the rest of a drain; semantics are identical wherever the old sum existed.
- Files changed:
  - `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs` — overflow-free `WithinRecoveryHorizon` helper used by DrainAsync and RecoverOriginalAsync.
  - `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs` — regression test `NearMaxObservationTimeDoesNotAbortRemainingDrain`.
- Review findings: 0 patches applied; 1 deferred (future-dated ObservedAt acceptance, tracked as ledger EH03); 2 rejected (non-discriminating RecoverOriginalAsync assertion — refusal outcomes are externally identical; plan-checkbox finding names no code defect).
- Follow-up review recommendation: false (no patched entries).
- Verification: Release build of Hexalith.Platform.Custody.Tests with compiler warnings as errors (0 errors; only the pre-existing NU1903 audit warning); `ReplicatedSecurityObservationSpoolTests` 84/84 passed; full Hexalith.Platform.Custody.Tests 854/854 passed; new test confirmed failing against the baseline spool source.
- Residual risks: future-dated persisted observations remain accepted (separate ledger entry EH03).
