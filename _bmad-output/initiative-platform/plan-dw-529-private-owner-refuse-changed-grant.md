---
title: 'Prove private-owner credentials are refused when the final grant read returns a different still-valid grant'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: '3010cc2b45da990b3001f74884e6be24e11b9506'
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

**Problem:** Deferred-work ledger line 529 (VG04 from the code review of `spec-plat-actor-history-1-t1-immutable-custody-contracts.md`): `PrivateOwnerOperationAuthenticator.ExecuteAsync` re-reads the current grant after key confirmation and checks `if (currentGrant != grant || !ValidGrant(...)) { return null; }`, but the existing withdrawal test (`MissingOrWithdrawnCurrentGrantFailsClosed`) returns `null` on the second read and expiry tests return the same grant, so deleting `currentGrant != grant` leaves every test green while allowing a replaced still-valid grant to issue or authorize.

**Approach:** Verify `PrivateOwnerOperationAuthenticator` and `PrivateOwnerOperationGrant` already enforce value-inequality on the final grant read without production changes, and add targeted xUnit v3 / Shouldly / NSubstitute tests proving both `IssueAsync` and `AuthorizeAsync` refuse when the second grant read returns a different still-valid grant (across all four fields that can vary while passing `ValidGrant`: `AuthorityReference`, `BindingRevision`, `NotBefore`, and `ValidUntil`), while a freshly constructed value-equal grant (distinct object reference, both exact UTC and offset-equivalent bounds) still succeeds. Mutation-check that deleting `currentGrant != grant` causes new tests to fail.

</intent-contract>

## Tasks & Acceptance

**Execution:**
- [x] `tests/Hexalith.Platform.Custody.Tests/PrivateOwnerOperationAuthenticatorTests.cs` -- add (1) a `[Theory]` covering all four still-valid replacement grant fields (`AuthorityReference`, `BindingRevision`, `NotBefore`, `ValidUntil`) across both `IssueAsync` and `AuthorizeAsync`, proving a working baseline first and then asserting refusal after two grant reads and two key resolutions, zero leaked keys, and refusal before the second profile read; (2) a `[Theory]` proving a freshly constructed value-equal `PrivateOwnerOperationGrant` (distinct reference and distinct `PrivateOwnerOperationScope` reference, for both exact UTC and offset-equivalent instants) on the second read still issues and authorizes -- makes `currentGrant != grant` load-bearing on both paths while pinning value-equality semantics.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- update only the ledger line 529 (VG04) entry with single-line `status:` and `resolution:` fields after verification succeeds.

**Acceptance Criteria:**
- WHEN the final grant read returns a different still-valid `PrivateOwnerOperationGrant` (`AuthorityReference`, `BindingRevision`, `NotBefore`, or `ValidUntil` changed while still valid for `now`), the authenticator shall refuse both `IssueAsync` (returns `null`) and `AuthorizeAsync` (returns `false`), dispose all acquired key snapshots, and stop before the final profile read.
- WHEN the final grant read returns a distinct freshly constructed `PrivateOwnerOperationGrant` that is value-equal to the initial grant (exact UTC or offset-equivalent instant bounds), the authenticator shall succeed for both `IssueAsync` and `AuthorizeAsync` and dispose all acquired key snapshots.
- WHEN `currentGrant != grant` is removed from `PrivateOwnerOperationAuthenticator.ExecuteAsync`, at least one new test shall fail for both `IssueAsync` and `AuthorizeAsync`.

## Implementation Notes

Oneshot route (`route_source: auto`): test-only hardening in a single test file (`tests/Hexalith.Platform.Custody.Tests/PrivateOwnerOperationAuthenticatorTests.cs`), ~60 lines added, low risk (no production code change required; `PrivateOwnerOperationGrant` is a `sealed record` with value-based equality and `PrivateOwnerOperationAuthenticator.ExecuteAsync` already checks `currentGrant != grant` at line 62). `PrivateOwnerOperationAuthenticatorTests` is not tracked with a `requiredCount` in `eng/tuple-ci-*-suites.json`. Keep CRLF line endings in `PrivateOwnerOperationAuthenticatorTests.cs`.

- Verified `src/Hexalith.Platform.Custody/PrivateOwnerOperationAuthenticator.cs` (line 62: `if (currentGrant != grant || !ValidGrant(...))`) and `src/Hexalith.Platform.Custody/PrivateOwnerOperationGrant.cs` (`sealed record` with 10 positional properties): production code already enforces value inequality on the final grant read, so no production edits were needed.
- Touched `tests/Hexalith.Platform.Custody.Tests/PrivateOwnerOperationAuthenticatorTests.cs` (CRLF preserved, +87 lines, 10 new test cases): `DifferentStillValidGrantAtFinalReadCannotReleaseCredential` x8 (4 fields that still pass `ValidGrant` — `authority-reference`, `binding-revision`, `not-before`, `valid-until` — across `IssueAsync` and `AuthorizeAsync`, proving baseline issuance, refusal at the second grant read before the second profile read, disposal of all keys, and independent validity of each replacement grant) and `ValueEqualFreshGrantAtFinalReadStillIssuesAndAuthorizes` x2 (distinct fresh `PrivateOwnerOperationGrant` and `PrivateOwnerOperationScope` instances for exact UTC and offset-equivalent instant bounds across both `IssueAsync` and `AuthorizeAsync`).
- Updated `_bmad-output/initiative-platform/deferred-work.md` (only the VG04 entry at ledger line 529 as of `15323c53`).
- Mutation evidence: removing `currentGrant != grant || ` from line 62 of `src/Hexalith.Platform.Custody/PrivateOwnerOperationAuthenticator.cs` failed all 8 `DifferentStillValidGrantAtFinalReadCannotReleaseCredential` cases (`88 passed, 8 failed` in class); source restored cleanly with `git checkout` and class re-ran `96/96 passed`.
- Release build & full test run: `Hexalith.Platform.Custody` and `Hexalith.Platform.Custody.Tests` both built with `-c Release -p:TreatWarningsAsErrors=true` (0 warnings, 0 errors); full `Hexalith.Platform.Custody.Tests` passed `892/892` (`0 failed, 0 skipped`).

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 0 findings — high 0, medium 0, low 0, false 0, maybe-false 0
- findings: none (quick lens inspected the plan, repository rules, diff, surrounding Custody production and test code, ledger, and CI tracking and reported no defects).

## Verification

**Commands:**
- `dotnet build src/Hexalith.Platform.Custody/Hexalith.Platform.Custody.csproj -c Release -p:TreatWarningsAsErrors=true` -- expected: 0 warnings, 0 errors
- `dotnet build tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:TreatWarningsAsErrors=true` -- expected: 0 warnings, 0 errors
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build` -- expected: all tests pass, 0 failed, 0 skipped
- Mutation check: temporarily remove `currentGrant != grant || ` from line 62 of `src/Hexalith.Platform.Custody/PrivateOwnerOperationAuthenticator.cs`, build and run `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build -- --filter-class Hexalith.Platform.Custody.Tests.PrivateOwnerOperationAuthenticatorTests` -- expected: all 8 replacement-grant cases fail; restore source cleanly afterwards.

## Auto Run Result

Status: built

- Summary: Test-only hardening for deferred-work ledger line 529 (VG04). Verified that `PrivateOwnerOperationAuthenticator.ExecuteAsync` (line 62) and `PrivateOwnerOperationGrant` (`sealed record`) already enforce value-inequality on the final grant read without production changes, and added 10 new test cases pinning refusal on still-valid replacement grants across both `IssueAsync` and `AuthorizeAsync` as well as acceptance of freshly constructed value-equal grants.
- Files changed:
  - `tests/Hexalith.Platform.Custody.Tests/PrivateOwnerOperationAuthenticatorTests.cs` -- added 10 cases across two theories (`DifferentStillValidGrantAtFinalReadCannotReleaseCredential` x8 covering `authority-reference`, `binding-revision`, `not-before`, `valid-until` x issue/authorize; `ValueEqualFreshGrantAtFinalReadStillIssuesAndAuthorizes` x2 covering exact UTC and offset-equivalent fresh grant/scope instances).
  - `_bmad-output/initiative-platform/deferred-work.md` -- marked the ledger line 529 (VG04) entry `done 2026-12-13` with its single-line resolution.
  - `_bmad-output/initiative-platform/plan-dw-529-private-owner-refuse-changed-grant.md` -- this plan.
- Review findings: 0 findings (0 patches applied, 0 deferred, 0 rejected).
- Follow-up review recommendation: false (patched: high 0, medium 0, low 0).
- Verification:
  - `dotnet build src/Hexalith.Platform.Custody/Hexalith.Platform.Custody.csproj -c Release -p:TreatWarningsAsErrors=true` -- 0 warnings, 0 errors.
  - `dotnet build tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:TreatWarningsAsErrors=true` -- 0 warnings, 0 errors.
  - `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build` -- 892 passed, 0 failed, 0 skipped.
  - Mutation check: removing `currentGrant != grant || ` from `src/Hexalith.Platform.Custody/PrivateOwnerOperationAuthenticator.cs` line 62 failed all 8 `DifferentStillValidGrantAtFinalReadCannotReleaseCredential` cases (`88 passed, 8 failed, 0 skipped` in class); source restored cleanly via `git checkout` and class re-ran `96 passed, 0 failed, 0 skipped`.
- Residual risks: none.
