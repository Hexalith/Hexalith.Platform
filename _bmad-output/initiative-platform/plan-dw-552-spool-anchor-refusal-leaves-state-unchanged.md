---
title: 'Leave security spool state unchanged when anti-rollback anchor refuses next revision'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: 'bb401d95ddc5447c0330d2ec3fffbb4c31693c5a'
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

**Problem:** Deferred-work ledger line 552 (VG06 from the code review of `spec-plat-actor-history-1-t1-immutable-custody-contracts.md`): after the spool migrated from deprecated `RecordRevisionAsync` to `RecoverableAnchoredState` (`IAnchoredStateTransitionAuthority.AdmitTransitionAsync` / `RecordTransitionAsync`), `ReplicatedSecurityObservationSpool.TryWriteAsync` still discards the `bool` returned by `RecoverableAnchoredState.CommitAsync` (`_ = await RecoverableAnchoredState.CommitAsync(...)`), unlike every other anchored Custody actor. Every caller falls through into post-write `ReadAsync`, and `ArchiveAcknowledgedPageAsync` / `CompleteReservedArchiveAsync` immediately call `ReadAsync(target, budget, recoverAdmittedOriginal: true)`, which can invoke `RecoverTransitionAsync` and mutate primary state in the same call even after `RecordTransitionAsync` refused the next revision; additionally, no test exercises anchor refusal across all spool write paths.

**Approach:** Change `ReplicatedSecurityObservationSpool.TryWriteAsync` to return `Task<bool>` propagating `RecoverableAnchoredState.CommitAsync`'s result and short-circuit all six call sites (`ObserveAsync`, `DrainAsync` schedule and ack, `RecoverOriginalAsync`, `ArchiveAcknowledgedPageAsync`, `CompleteReservedArchiveAsync`) on `false` before post-write `ReadAsync`. Add targeted xUnit v3 / Shouldly / NSubstitute tests in `ReplicatedSecurityObservationSpoolTests` proving that both `AdmitTransitionAsync` and `RecordTransitionAsync` refusals leave primary spool state byte-identical (zero primary Dapr saves, unchanged anchor, no deprecated `RecordRevisionAsync` calls, no post-refusal `VerifyTransitionAsync`/`RecoverTransitionAsync`, unchanged subsequent reads) across all write paths, including proving a transient `RecordTransitionAsync` refusal cannot be bypassed by immediate `RecoverTransitionAsync` during archive rollover or completion.

</intent-contract>

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs` -- return `Task<bool>` from `TryWriteAsync` (propagating `RecoverableAnchoredState.CommitAsync`) and fail closed immediately on `false` at all six call sites (`ObserveAsync`, `DrainAsync` schedule and ack, `RecoverOriginalAsync`, `ArchiveAcknowledgedPageAsync`, `CompleteReservedArchiveAsync`) -- aligns spool anchor-refusal handling with all other anchored Custody actors and prevents post-refusal `ReadAsync` / `RecoverTransitionAsync` bypasses.
- [x] `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs` -- add (1) `AnchorRefusalLeavesSpoolStateUnchangedAcrossWritePaths` (`[Theory]` covering `observe-empty`, `observe-populated`, `drain-schedule`, `drain-ack`, `recover-original`, `archive-reserve`, `archive-complete` under both `admit-refused` and `record-refused`) proving zero primary Dapr writes, byte-identical `Persisted`, unchanged anchor, zero `RecordRevisionAsync`/`VerifyTransitionAsync`/`RecoverTransitionAsync` calls, fail-closed return values, and unchanged subsequent reads; (2) `TransientRecordRefusalDoesNotAdvanceArchiveRolloverViaImmediateRecovery` (`[Theory]` for `archive-reserve` and `archive-complete`) proving a single `RecordTransitionAsync` refusal fails closed without advancing anchor or primary state even when `RecoverTransitionAsync` is available.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- update only the ledger line 552 (VG06) entry with single-line `status: done 2026-12-13` and `resolution:` fields after verification succeeds.

**Acceptance Criteria:**
- WHEN `AdmitTransitionAsync` or `RecordTransitionAsync` returns `false` for the next revision in `ObserveAsync` (empty or populated), `DrainAsync` (schedule or ack), `RecoverOriginalAsync`, `ArchiveAcknowledgedPageAsync`, or `CompleteReservedArchiveAsync`, the spool shall fail closed (`null` / `0` / `false`), perform zero `TrySaveStateAsync<SecuritySpoolSnapshot>` writes, leave persisted spool bytes and anchor revision/digest unchanged, never invoke deprecated `RecordRevisionAsync`, and never invoke post-refusal `VerifyTransitionAsync` or `RecoverTransitionAsync`.
- WHEN `RecordTransitionAsync` returns `false` once during archive reservation or completion while `RecoverTransitionAsync` remains available, the operation shall still fail closed without advancing primary spool state or anchor in that call.
- WHEN subsequent read operations (`LookupAsync`, `IsReadyAsync`) run after an anchor refusal, they shall observe unchanged primary state without mutating persisted bytes or anchor.
- WHEN `TryWriteAsync`'s return check is removed or ignored, the new tests shall fail.

## Implementation Notes

Oneshot route (`route_source: auto`): ~10 lines changed in `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs` (make `TryWriteAsync` return `Task<bool>` and check it at all 6 call sites) plus ~90 lines of tests in `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs` (~100 lines total across 2 code/test files), low risk. `ReplicatedSecurityObservationSpoolTests` is not tracked with a `requiredCount` in `eng/tuple-ci-*-suites.json`. Preserve CRLF line endings in both C# files and LF in `deferred-work.md`.

- Investigated `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs`, `IReplicatedSecuritySpoolAuthority.cs`, `PrivateReplicatedSpoolAuthority.cs`, `DaprReplicatedSpoolAuthority.cs`, and `references/Hexalith.EventStore/src/Hexalith.EventStore.Contracts/Security/RecoverableAnchoredState.cs`: `RecordRevisionAsync` was superseded by `IAnchoredStateTransitionAuthority` (`AdmitTransitionAsync` / `RecordTransitionAsync`) and is deprecated/never invoked, while `ReplicatedSecurityObservationSpool.TryWriteAsync` (line 540) still discarded `_ = await RecoverableAnchoredState.CommitAsync(...)` unlike every other anchored Custody actor (`PlatformKeyInventoryActor`, `CustodyKeyLifecycleActor`, `DeletionCapabilitySigningActor`, `ExportKeyDeliveryActor`). As a result, all 6 write callers ran post-refusal `ReadAsync`, and `ArchiveAcknowledgedPageAsync` (line 354) / `CompleteReservedArchiveAsync` (line 393) called `ReadAsync(target, budget, true)`, allowing immediate `RecoverTransitionAsync` to advance primary state in the same call even after `RecordTransitionAsync` returned `false`.
- Touched `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs` (CRLF preserved, +11/-10 lines): changed `TryWriteAsync` to return `Task<bool>` returning `RecoverableAnchoredState.CommitAsync`'s result, and gated all six call sites (`ObserveAsync:84`, `DrainAsync:162`, `DrainAsync:181`, `RecoverOriginalAsync:239`, `ArchiveAcknowledgedPageAsync:353`, `CompleteReservedArchiveAsync:392`) to fail closed immediately on `false`.
- Touched `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs` (CRLF preserved, +134 lines, 16 new test cases): `AnchorRefusalLeavesSpoolStateUnchangedAcrossWritePaths` x14 (`observe-empty`, `observe-populated`, `drain-schedule`, `drain-ack`, `recover-original`, `archive-reserve`, `archive-complete` x `admit-refused`, `record-refused`) and `TransientRecordRefusalDoesNotAdvanceArchiveRolloverViaImmediateRecovery` x2 (`archive-reserve`, `archive-complete`).
- Mutation evidence: changing `return committed;` to `return true;` in `ReplicatedSecurityObservationSpool.TryWriteAsync` (ignoring `CommitAsync`'s `bool` return) failed all 16 new cases (`AnchorRefusalLeavesSpoolStateUnchangedAcrossWritePaths`: `0 succeeded, 14 failed`; `TransientRecordRefusalDoesNotAdvanceArchiveRolloverViaImmediateRecovery`: `0 succeeded, 2 failed`, with `ObserveAsync` returning a record and `IsReadyAsync` returning `true` despite `RecordTransitionAsync` returning `false`); source restored cleanly and all 16/16 pass.
- Updated `_bmad-output/initiative-platform/deferred-work.md` (only the VG06 entry at ledger line 554, originally line 552).
- Final verification after review patches: `Hexalith.Platform.Custody` and `Hexalith.Platform.Custody.Tests` built in Release with `-p:TreatWarningsAsErrors=true` (0 warnings, 0 errors); full `Hexalith.Platform.Custody.Tests` passed `914/914` (`125/125` in `ReplicatedSecurityObservationSpoolTests`, 0 failed, 0 skipped); `Hexalith.Platform.Protection.Tests` built with `-p:TreatWarningsAsErrors=true` and passed `562/570` (`0 failed, 8 skipped` requiring live OpenBao/Dapr harnesses).

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 3 findings — high 0, medium 0, low 3, false 0, maybe-false 0
- findings:
  - `low` `patch` `AnchorRefusalLeavesSpoolStateUnchangedAcrossWritePaths` unconditionally re-baselined `before*` and `beforeValidateCalls` inside refusal callbacks on non-`drain-ack` paths and lacked `Received(1).AdmitTransitionAsync(...)` — verified against `ReplicatedSecurityObservationSpoolTests.cs:1214-1271`; patched callbacks to guard capture with `if (!refusedInvoked)`, restrict `before*` re-baselining to `path == "drain-ack"`, and assert `Received(1).AdmitTransitionAsync(...)` on `admit-refused`.
  - `low` `patch` `AnchorRefusalLeavesSpoolStateUnchangedAcrossWritePaths` skipped post-refusal `IsReadyAsync` for `path == "archive-complete"` — verified against `ReplicatedSecurityObservationSpoolTests.cs:1277` and `ReplicatedSecurityObservationSpool.cs:285-289`; removed the `path != "archive-complete"` skip so `IsReadyAsync` runs and confirms `false` with unchanged persisted bytes and anchor on all 14 cases.
  - `low` `patch` Both new tests asserted zero primary snapshot writes only through `f.SnapshotSaves`, which `SecuritySpoolFixture.cs:64-67` increments only after an ETag match — verified against `SecuritySpoolFixture.cs:64-67`; patched both tests to also assert directly on `f.Client.Received(path == "drain-ack" ? 1 : 0).TrySaveStateAsync(..., Arg.Any<SecuritySpoolSnapshot>(), ...)` / `DidNotReceive().TrySaveStateAsync(..., Arg.Any<SecuritySpoolSnapshot>(), ...)` and re-ran Release builds and full `Hexalith.Platform.Custody.Tests` (`914/914`).

## Verification

**Commands:**
- `dotnet build src/Hexalith.Platform.Custody/Hexalith.Platform.Custody.csproj -c Release -p:TreatWarningsAsErrors=true` -- expected: 0 warnings, 0 errors
- `dotnet build tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:TreatWarningsAsErrors=true` -- expected: 0 warnings, 0 errors
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build` -- expected: all tests pass, 0 failed, 0 skipped
- `dotnet build tests/Hexalith.Platform.Protection.Tests/Hexalith.Platform.Protection.Tests.csproj -c Release -p:TreatWarningsAsErrors=true && dotnet test --project tests/Hexalith.Platform.Protection.Tests/Hexalith.Platform.Protection.Tests.csproj -c Release --no-build` -- expected: all tests pass, 0 failed, 0 skipped (required because `Hexalith.Platform.Custody` production code is edited)
- Mutation check: temporarily revert `TryWriteAsync` / caller return checks so `CommitAsync`'s `bool` is ignored, build and run `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build -- --filter-class Hexalith.Platform.Custody.Tests.ReplicatedSecurityObservationSpoolTests` -- expected: new anchor-refusal tests fail; restore source cleanly afterwards and re-verify.

## Auto Run Result

Status: built

- Summary: Fixed anchor-refusal handling in `ReplicatedSecurityObservationSpool.TryWriteAsync` and pinned all six write paths with 16 new tests for deferred-work ledger line 552 (VG06). `RecordRevisionAsync` is deprecated and never called; the active anti-rollback anchor (`IAnchoredStateTransitionAuthority.AdmitTransitionAsync` / `RecordTransitionAsync` via `RecoverableAnchoredState.CommitAsync`) previously had its `bool` return discarded by `TryWriteAsync`, causing post-refusal `ReadAsync` calls across all six callers and immediate `RecoverTransitionAsync` state advancement in `ArchiveAcknowledgedPageAsync` and `CompleteReservedArchiveAsync`. `TryWriteAsync` now returns `Task<bool>` and all six call sites fail closed immediately on `false`.
- Files changed:
  - `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs` -- changed `TryWriteAsync` to return `Task<bool>` propagating `RecoverableAnchoredState.CommitAsync`'s result and short-circuited all six write callers (`ObserveAsync`, `DrainAsync` schedule and ack, `RecoverOriginalAsync`, `ArchiveAcknowledgedPageAsync`, `CompleteReservedArchiveAsync`) on `false`.
  - `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs` -- added 16 test cases across two theories (`AnchorRefusalLeavesSpoolStateUnchangedAcrossWritePaths` x14; `TransientRecordRefusalDoesNotAdvanceArchiveRolloverViaImmediateRecovery` x2).
  - `_bmad-output/initiative-platform/deferred-work.md` -- marked only the VG06 entry (originally line 552, now line 554) `done 2026-12-13` with its single-line resolution.
  - `_bmad-output/initiative-platform/plan-dw-552-spool-anchor-refusal-leaves-state-unchanged.md` -- this plan.
- Review findings: 3 findings (3 `low` patched, 0 deferred, 0 rejected).
- Follow-up review recommendation: false (patched: high 0, medium 0, low 3).
- Verification:
  - `dotnet build src/Hexalith.Platform.Custody/Hexalith.Platform.Custody.csproj -c Release -p:TreatWarningsAsErrors=true` -- 0 warnings, 0 errors.
  - `dotnet build tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:TreatWarningsAsErrors=true` -- 0 warnings, 0 errors.
  - `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build` -- 914 passed, 0 failed, 0 skipped (`125/125` in `ReplicatedSecurityObservationSpoolTests`).
  - `dotnet build tests/Hexalith.Platform.Protection.Tests/Hexalith.Platform.Protection.Tests.csproj -c Release -p:TreatWarningsAsErrors=true && dotnet test --project tests/Hexalith.Platform.Protection.Tests/Hexalith.Platform.Protection.Tests.csproj -c Release --no-build` -- 562 passed, 0 failed, 8 skipped (live OpenBao/Dapr harness tests).
  - Mutation check: changing `return committed;` to `return true;` in `ReplicatedSecurityObservationSpool.TryWriteAsync` (ignoring `CommitAsync`'s `bool` return) failed all 16 new cases (`AnchorRefusalLeavesSpoolStateUnchangedAcrossWritePaths`: `0 succeeded, 14 failed`; `TransientRecordRefusalDoesNotAdvanceArchiveRolloverViaImmediateRecovery`: `0 succeeded, 2 failed`, with `ObserveAsync` returning a record and `IsReadyAsync` returning `true` despite `RecordTransitionAsync` returning `false`); source restored cleanly and verified green.
- Residual risks: none (changes left uncommitted per caller instructions for parent verification and commit).
