---
title: 'Reject a security-spool observation whose observed time is in the future'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: 'df43f86bdc1c407ea1fb0484efefa350d3bf4005'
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
deferred: []
---

<intent-contract>

## Intent

**Problem:** Deferred-work ledger line 513 (EH03, from the code review of `spec-plat-actor-history-1-t1-immutable-custody-contracts.md`): `ReplicatedSecurityObservationSpool` accepts a persisted record whose `ObservedAt` is later than the spool clock, and `DrainAsync` automatically appends it because the horizon gate `WithinRecoveryHorizon` (`now - ObservedAt < H`) is true for any negative elapsed time. A future-dated observation therefore keeps automatic append open indefinitely (a near-max `ObservedAt` is appended forever), bypassing the accepted automatic recovery horizon H.

**Approach:** Refuse future-dated observations at both horizon decisions instead of making the whole spool malformed: the automatic-append gate requires `0 <= now - ObservedAt < H`, and `RecoverOriginalAsync` admits only an aged original (`now - ObservedAt >= H`), so a future record gets neither automatic append nor aged recovery and stays pending (readiness stays blocked). Rejecting in `CaptureCore` was not chosen because it would turn one future record into a `MalformedSecuritySpoolException` for every operation and abort the drain of later source streams, undoing the already-landed EH02 guarantee (ledger line 509) that one bad observation time cannot abort the rest of a drain. A record whose time the clock later reaches becomes an ordinary in-horizon record.

</intent-contract>

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs` -- make `WithinRecoveryHorizon` also require non-negative elapsed time (observed at or before now), add an overflow-free `BeyondRecoveryHorizon` (`now - observedAt >= H`) and use it in `RecoverOriginalAsync` in place of `WithinRecoveryHorizon` -- closes automatic append for future records without letting them count as aged.
- [x] `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs` -- add `FutureObservationTimeIsNotAutomaticallyAppended` (persisted pending record one minute ahead of the fixture clock: drain returns 0, no append, record still pending, readiness false, aged recovery refused with zero recovery requests; after the clock reaches `ObservedAt` the drain appends and acknowledges it); update `NearMaxObservationTimeDoesNotAbortRemainingDrain` so the near-max record is no longer appended (drain returns 1, only the ordinary record is acknowledged, near-max stays pending).

**Acceptance Criteria:**
- WHEN `DrainAsync` reaches a pending record whose `ObservedAt` is later than the spool clock and the recorder reports it not recorded, the spool shall not append it and shall leave it pending.
- WHEN `RecoverOriginalAsync` targets a retained original whose `ObservedAt` is later than the spool clock, it shall return null without issuing a recovery request.
- WHEN a future-dated record precedes routable records of other source streams, `DrainAsync` shall still drain and acknowledge those later records.
- WHEN the clock reaches a previously future `ObservedAt`, the record shall be automatically appended like any in-horizon record.
- Existing horizon behavior for past records (append before H, no automatic append at/after H, aged recovery at/after H) shall be unchanged.

## Implementation Notes

Oneshot route: two small horizon-gate edits plus one new and one updated test, well under 100 lines in two files. The custody test class is not tracked by `eng/tuple-ci-*-suites.json` requiredCount bookkeeping, so no CI bookkeeping changes are needed. Preserve CRLF line endings in both files.

- Touched `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs` (`WithinRecoveryHorizon` now requires `0 <= now - ObservedAt < H`; new `BeyondRecoveryHorizon` gates `RecoverOriginalAsync`) and `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs` (new `FutureObservationTimeIsNotAutomaticallyAppended`, updated `NearMaxObservationTimeDoesNotAbortRemainingDrain`, shared `PersistPending` helper). CRLF endings preserved.
- Red check: with the baseline spool source restored, both the new test and the updated near-max test fail (drain appended the future record); with the fix both pass.
- Builds use `-p:WarningsNotAsErrors=NU1903` because the pre-existing, unrelated NuGet audit advisory on Microsoft.Bcl.Cryptography 10.0.2 would otherwise fail `TreatWarningsAsErrors`.

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 6 findings — high 0, medium 0, low 3, false 3, maybe-false 0
- findings:
  - `[low]` `[reject]` A future-dated (e.g. near-max) record can never be appended or recovered, so it blocks its source stream, readiness and page archiving, and each drain pass re-picks it — this is the intent's chosen fail-closed outcome (record stays pending, readiness blocked); a near-max ObservedAt only arises from persisted state that also passed the independent restore anchor, which is not everyday use, and an operator repair path would add new public surface. Previously the same record was silently auto-appended forever (the defect being fixed).
  - `[low]` `[patch]` The zero-tolerance gate delays drain of a record written by a replica whose clock runs ahead, and the comment said such a record "is refused", reading as permanent rejection — the delay is bounded by clock skew and resolves when the clock reaches ObservedAt (covered by the new test); patched the comment to say the record gets no automatic append until the clock reaches it.
  - `[false]` `[reject]` Ledger entry line 513 not updated — the ledger status/resolution is written in the same commit at finalization, after review, and the resolution explains why capture still accepts the time.
  - `[low]` `[reject]` The `IsReadyAsync().ShouldBeFalse()` assertion in the new test also holds on the baseline — true, but it documents the intended outcome (readiness stays blocked while the record is pending); the append and recovery assertions are the proven red/green checks, and the line causes no harm.
  - `[false]` `[reject]` Plan task checkboxes unticked while in-review — names no code defect; ticked at Finalize per the workflow.
  - `[false]` `[reject]` The EH02 ledger resolution text says WithinRecoveryHorizon gates aged recovery, now stale — that entry records the earlier change as it was; this run is forbidden from editing any other ledger entry, and no code defect follows.

## Verification

**Commands:**
- `dotnet build tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:TreatWarningsAsErrors=true -p:WarningsNotAsErrors=NU1903` -- expected: build succeeds with 0 errors.
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build -- --filter-class Hexalith.Platform.Custody.Tests.ReplicatedSecurityObservationSpoolTests` -- expected: all pass, including the new test.
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build` -- expected: whole custody suite passes.

## Auto Run Result

Status: built

- Summary: `ReplicatedSecurityObservationSpool` no longer automatically appends a persisted observation whose `ObservedAt` is later than the spool clock: the automatic-append gate now requires `0 <= now - ObservedAt < H`, and aged recovery requires `now - ObservedAt >= H`, so a future record gets neither, stays pending (readiness blocked) and does not abort the drain of other source streams; it becomes an ordinary in-horizon record once the clock reaches it.
- Files changed:
  - `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs` — non-negative elapsed-time requirement in `WithinRecoveryHorizon`; new `BeyondRecoveryHorizon` gates `RecoverOriginalAsync`.
  - `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs` — new `FutureObservationTimeIsNotAutomaticallyAppended`, updated `NearMaxObservationTimeDoesNotAbortRemainingDrain`, `PersistPending` helper.
- Review findings: 1 patch applied (low: comment wording on clock-skew delay); 0 deferred; 5 rejected (permanent pending of a corrupt near-max record is the intended fail-closed outcome; readiness assertion documents intended state; ledger update happens at commit; plan checkboxes name no code defect; stale EH02 ledger text cannot be edited by this run).
- Follow-up review recommendation: false (only one low patch).
- Verification: Release build of Hexalith.Platform.Custody.Tests with compiler warnings as errors (0 errors; only the pre-existing NU1903 audit warning); `ReplicatedSecurityObservationSpoolTests` 85/85 passed; full Hexalith.Platform.Custody.Tests 855/855 passed; both changed tests confirmed failing against the baseline spool source.
- Residual risks: a record written by a replica whose clock runs ahead waits up to the clock skew before automatic append; a corrupt far-future ObservedAt stays pending with no operator repair path.
