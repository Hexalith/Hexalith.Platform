---
title: 'Prove security spool stops observing at and after qualification ValidUntil'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: 'b96d43b0ae1690e60dd00cb14214ff9964e27a69'
route: oneshot
route_source: auto
risk: low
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

**Problem:** Deferred-work ledger line 548 (VG05 from the code review of `spec-plat-actor-history-1-t1-immutable-custody-contracts.md`): `ReplicatedSecurityObservationSpool.ValidTarget` enforces exclusive qualification expiry via `clock.GetUtcNow() < target.ValidUntil`, but `SecuritySpoolFixture` keeps `Target.ValidUntil` two days ahead and no test ever reaches or crosses `Target.ValidUntil`, so removing the expiry comparison leaves every test green while an expired target can still observe.

**Approach:** Verify `ReplicatedSecurityObservationSpool` already enforces `clock.GetUtcNow() < target.ValidUntil` at every target gate without production changes, and add targeted xUnit v3 / Shouldly / NSubstitute tests in `ReplicatedSecurityObservationSpoolTests` covering the exclusive `ValidUntil` boundary (`now < ValidUntil` one tick before succeeds; `now == ValidUntil`, `now == ValidUntil + 1 tick`, and `now > ValidUntil` refuse on empty and populated spools), current-clock vs stored-observation-time semantics (a previously stored valid observation cannot be re-observed, looked up, drained, or marked ready after expiry), and mid-operation expiry across `ObserveAsync` checkpoints (`during-authorize`, `during-read`, `before-write`). Mutation-check that removing `&& clock.GetUtcNow() < target.ValidUntil` from `ValidTarget` fails the new tests.

</intent-contract>

## Tasks & Acceptance

**Execution:**
- [x] `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs` -- add (1) `ObservationStopsAtAndAfterQualificationValidUntil` (`[Theory]` for `at-expiry`, `one-tick-after`, `after-expiry`) proving a fresh empty spool refuses `ObserveAsync` before any `AuthorizeAsync` or `DaprClient` call, proving a spool at `ValidUntil.AddTicks(-1)` (`now < ValidUntil`) observes and persists `ObservedAt == ValidUntil.AddTicks(-1)`, and proving that advancing the clock to/past `ValidUntil` stops new and duplicate `ObserveAsync` (even for an observation whose stored `ObservedAt < ValidUntil`), `LookupAsync`, `LookupOriginalAsync`, `DrainAsync`, and `IsReadyAsync` with no `AuthorizeAsync`, `AuthorizeOriginalLookupAsync`, `DaprClient`, or `Recorder` calls and unchanged persisted state and anchor; (2) `QualificationExpiringMidObservationRefusesWithoutPersisting` (`[Theory]` for `during-authorize`, `during-read`, `before-write`) proving mid-flight expiry across `CurrentAsync`, `ReadAsync`, and `TryWriteAsync` refuses `ObserveAsync` with zero persisted/pending bytes and anchor `0` -- makes `clock.GetUtcNow() < target.ValidUntil` in `ValidTarget` load-bearing on every entry and mid-operation gate.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- update only the ledger line 548 (VG05) entry with single-line `status: done 2026-12-13` and `resolution:` fields after verification succeeds.

**Acceptance Criteria:**
- WHEN `clock.GetUtcNow()` is one tick before `target.ValidUntil` (`now < ValidUntil`), `ObserveAsync` shall admit and persist the observation with `ObservedAt == target.ValidUntil.AddTicks(-1)` and advance the anchor revision.
- WHEN `clock.GetUtcNow()` is at or after `target.ValidUntil` (`now == ValidUntil`, `now == ValidUntil + 1 tick`, or `now > ValidUntil`), even while `IReplicatedSecuritySpoolAuthority.GetCurrentAsync` still returns the expired target, `ObserveAsync` (on an empty spool, for a new intent on a populated spool, or for a duplicate whose stored `ObservedAt < ValidUntil`), `LookupAsync`, `LookupOriginalAsync`, `DrainAsync`, and `IsReadyAsync` shall fail closed without calling `AuthorizeAsync`, `AuthorizeOriginalLookupAsync`, `DaprClient`, or `ISecurityObservationRecorder` and without mutating persisted state, pending bytes, or anchor revision.
- WHEN `clock.GetUtcNow()` crosses `target.ValidUntil` mid-operation during `AuthorizeAsync`, during `ReadAsync`, or after `ReadAsync` before `TryWriteAsync`, `ObserveAsync` shall return `null` without persisting state, staging pending bytes, or advancing the anchor revision.
- WHEN `&& clock.GetUtcNow() < target.ValidUntil` is removed from `ReplicatedSecurityObservationSpool.ValidTarget`, the new tests shall fail.

## Implementation Notes

Oneshot route (`route_source: auto`): test-only hardening in a single test file (`tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs`), ~75 lines added, low risk (no production code change required; `ReplicatedSecurityObservationSpool.ValidTarget` at line 324 already enforces `target.ValidUntil.Offset == TimeSpan.Zero && clock.GetUtcNow() < target.ValidUntil` across `CurrentAsync`, `StillCurrentAsync`, `LookupOriginalAsync`, `ReadAsync`, `TryWriteAsync`, archive helpers, and `ValidRecoveryGrant`). `ReplicatedSecurityObservationSpoolTests` is not tracked with a `requiredCount` in `eng/tuple-ci-*-suites.json`. Preserve CRLF line endings in `ReplicatedSecurityObservationSpoolTests.cs`.

- Verified `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs` (line 324 `ValidTarget`, called by `CurrentAsync` lines 318/319, `StillCurrentAsync` line 322, `LookupOriginalAsync` lines 120/125/126, `ReadAsync` line 505, `TryWriteAsync` line 537, `ArchiveAcknowledgedPageAsync` line 348, `CompleteReservedArchiveAsync` line 360, and `ValidRecoveryGrant` line 271) and `src/Hexalith.Platform.Custody/ReplicatedSecuritySpoolTarget.cs` (`ValidUntil` exclusive UTC expiry): production code already enforces `clock.GetUtcNow() < target.ValidUntil`, so no production edits were needed.
- Touched `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs` (CRLF preserved, +116 lines, 6 new test cases): `ObservationStopsAtAndAfterQualificationValidUntil` x3 (`at-expiry`, `one-tick-after`, `after-expiry` covering empty spool refusal, admission one tick before `ValidUntil`, and post-expiry refusal of new/duplicate `ObserveAsync`, `LookupAsync`, `LookupOriginalAsync`, `DrainAsync`, `RecoverOriginalAsync`, and `IsReadyAsync` with zero `AuthorizeAsync`/`AuthorizeOriginalLookupAsync`/`AuthorizeAgedOriginalRecoveryAsync`/`DaprClient`/`Recorder` calls and unchanged state/anchor) and `QualificationExpiringMidObservationRefusesWithoutPersisting` x3 (`during-authorize`, `during-read`, `before-write` covering mid-flight expiry across `CurrentAsync`, `ReadAsync`, and `TryWriteAsync` with per-gate call-count assertions, zero persisted/pending bytes, and anchor `0`).
- Updated `_bmad-output/initiative-platform/deferred-work.md` (only the VG05 entry at ledger line 548).
- Mutation evidence: removing ` && clock.GetUtcNow() < target.ValidUntil` from line 324 of `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs` failed all 6 new cases (`0 succeeded, 6 failed`); changing `<` to `<=` failed all 4 exact-boundary cases (`2 succeeded, 4 failed`); removing `ValidTarget(target)` from `ReadAsync` line 505 failed `QualificationExpiringMidObservationRefusesWithoutPersisting("during-read")` (`5 succeeded, 1 failed`); source restored byte-for-byte (`git diff` empty).
- Release build & full test run: `Hexalith.Platform.Custody` and `Hexalith.Platform.Custody.Tests` both built with `-c Release -p:TreatWarningsAsErrors=true` (0 warnings, 0 errors); full `Hexalith.Platform.Custody.Tests` passed `898/898` (`0 failed, 0 skipped`; `109/109` in `ReplicatedSecurityObservationSpoolTests`).

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 1 findings — high 0, medium 0, low 1, false 0, maybe-false 0
- findings:
  - `low` `patch` `QualificationExpiringMidObservationRefusesWithoutPersisting` (`during-read` case) did not bound `GetStateAndETagAsync<AnchoredStateTransition>` / `ValidateStateAsync` call counts, so removing `ReadAsync`'s `ValidTarget(target)` gate at line 505 alone could fall through to `TryWriteAsync` line 537 and still return `null` — verified against `ReplicatedSecurityObservationSpool.cs` lines 31, 71, 84–86, 505, and 537; patched `during-read` to assert `Received(1)` on both `GetStateAndETagAsync<AnchoredStateTransition>` and `ValidateStateAsync`, mutation-checked removing line 505's `ValidTarget(target)` gate (now fails `during-read`), and re-ran Release builds and full `Hexalith.Platform.Custody.Tests` (`898/898`).

## Verification

**Commands:**
- `dotnet build src/Hexalith.Platform.Custody/Hexalith.Platform.Custody.csproj -c Release -p:TreatWarningsAsErrors=true` -- expected: 0 warnings, 0 errors
- `dotnet build tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:TreatWarningsAsErrors=true` -- expected: 0 warnings, 0 errors
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build` -- expected: all tests pass, 0 failed, 0 skipped
- Mutation check: temporarily remove `&& clock.GetUtcNow() < target.ValidUntil` from line 324 of `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs`, build and run `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build -- --filter-class Hexalith.Platform.Custody.Tests.ReplicatedSecurityObservationSpoolTests` -- expected: all new expiry tests fail; restore source cleanly afterwards and re-verify.

## Auto Run Result

Status: built

- Summary: Test-only hardening for deferred-work ledger line 548 (VG05). Verified that `ReplicatedSecurityObservationSpool.ValidTarget` (line 324) already enforces exclusive qualification expiry (`clock.GetUtcNow() < target.ValidUntil`) across all entry and mid-operation target gates without production changes, and added 6 new test cases pinning the exclusive `ValidUntil` boundary, current-clock vs stored-observation-time semantics across every public async spool method, and mid-operation expiry across `CurrentAsync`, `ReadAsync`, and `TryWriteAsync`.
- Files changed:
  - `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs` -- added 6 cases across two theories (`ObservationStopsAtAndAfterQualificationValidUntil` x3 for `at-expiry`, `one-tick-after`, `after-expiry`; `QualificationExpiringMidObservationRefusesWithoutPersisting` x3 for `during-authorize`, `during-read`, `before-write`).
  - `_bmad-output/initiative-platform/deferred-work.md` -- marked the ledger line 548 (VG05) entry `done 2026-12-13` with its single-line resolution.
  - `_bmad-output/initiative-platform/plan-dw-548-spool-stop-observing-after-valid-until.md` -- this plan.
- Review findings: 1 finding (1 `low` patched, 0 deferred, 0 rejected).
- Follow-up review recommendation: false (patched: high 0, medium 0, low 1).
- Verification:
  - `dotnet build src/Hexalith.Platform.Custody/Hexalith.Platform.Custody.csproj -c Release -p:TreatWarningsAsErrors=true` -- 0 warnings, 0 errors.
  - `dotnet build tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:TreatWarningsAsErrors=true` -- 0 warnings, 0 errors.
  - `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build` -- 898 passed, 0 failed, 0 skipped (`109/109` in `ReplicatedSecurityObservationSpoolTests`).
  - Mutation checks: removing ` && clock.GetUtcNow() < target.ValidUntil` from `ReplicatedSecurityObservationSpool.cs:324` failed all 6 new cases (`0 succeeded, 6 failed`); changing `<` to `<=` failed all 4 exact-boundary cases (`2 succeeded, 4 failed`); removing `ValidTarget(target)` from `ReadAsync` line 505 failed `during-read` (`5 succeeded, 1 failed`); source restored cleanly (`git diff` empty).
- Residual risks: none (changes left uncommitted per caller instructions for parent verification and commit).
