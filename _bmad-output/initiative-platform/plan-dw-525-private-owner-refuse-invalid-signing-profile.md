---
title: 'Prove private-owner credentials are refused when the signing profile is missing or expired'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: '7cd1f8607ae2ee42d4c20eaba397ce0cf290a978'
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

**Problem:** Deferred-work ledger line 525 (VG03 from the code review of `spec-plat-actor-history-1-t1-immutable-custody-contracts.md`): `PrivateOwnerOperationAuthenticator` refuses when `profiles.GetCurrent()` is null or `!profile.IsValid(now)` (initial read) and again when the final profile read differs or `!profile.IsValid(decidedAt)`, but every authenticator test uses the always-valid fixture profile, so deleting either `IsValid` check leaves the suite green.

**Approach:** Test-only hardening, no production change: add xUnit v3/Shouldly cases that make each refusal individually load-bearing. A missing, expired (`ValidUntil == now`) or not-yet-valid (`NotBefore == now + 1 tick`) profile on the initial read refuses issue and authorize before any grant read or key resolution; a profile that expires (clock reaches `ValidUntil`) or disappears at the final read refuses issue and authorize after key resolution; profile validity edges (`NotBefore == now`, `ValidUntil == now + 1 tick`) still issue and authorize.

</intent-contract>

## Tasks & Acceptance

**Execution:**
- [x] `tests/Hexalith.Platform.Custody.Tests/PrivateOwnerOperationAuthenticatorTests.cs` -- add (1) a theory over `missing`/`expired`/`not-yet-valid` initial profiles asserting `IssueAsync` null and `AuthorizeAsync` false of a previously issued credential with no grant read and no key resolution; (2) a theory over `expired`/`missing` final profile read x issue/authorize asserting refusal after key resolution while grant, key and credential time stay valid; (3) a fact proving the inclusive `NotBefore` and exclusive `ValidUntil` edges still issue and authorize -- makes both refusal checks observable so removing either fails a test.

**Acceptance Criteria:**
- WHEN the current signing profile is missing, expired, or not yet valid at the initial read, the authenticator shall refuse to issue or authorize and shall perform no grant read and no key resolution.
- WHEN the same profile instance stops being valid (the clock reaches its exclusive `ValidUntil`) or the profile disappears before the final read, the authenticator shall refuse to issue or authorize.
- WHEN the current instant equals the profile's `NotBefore`, or is one tick before its `ValidUntil`, the authenticator shall issue and authorize.
- WHEN either `IsValid` check in `PrivateOwnerOperationAuthenticator` is removed, at least one new test shall fail.

## Implementation Notes

Oneshot route: tests only, one test file, well under 100 lines. Low risk (no production change). The test class is listed by `tuple-ci.yml` and `eng/verify-ext-secrets-1.ps1` by class name only, with no `requiredCount` in `eng/tuple-ci-*-suites.json`, so no count bookkeeping applies. Test file uses CRLF line endings; keep them.

- Touched only `tests/Hexalith.Platform.Custody.Tests/PrivateOwnerOperationAuthenticatorTests.cs` (CRLF kept): 9 new cases. `InvalidInitialProfileRefusesBeforeGrantAndKey` x3 (missing / `ValidUntil == now` / `NotBefore == now + 1 tick`, issue and authorize, zero grant reads and key calls); `ProfileInvalidAtFinalReadCannotReleaseCredential` x4 (expired-by-clock or missing on the second profile read, issue and authorize, exactly two key resolutions and all keys disposed, credential still inside its window); `ProfileValidityEdgesStillIssueAndAuthorize` x2 (inclusive `NotBefore`, exclusive `ValidUntil`).
- Mutation evidence: deleting `|| !profile.IsValid(clock.GetUtcNow())` fails `InvalidInitialProfileRefusesBeforeGrantAndKey` (expired, not-yet-valid); deleting `|| !profile.IsValid(decidedAt)` fails `ProfileInvalidAtFinalReadCannotReleaseCredential` (expired, issue and authorize). Source restored with `git checkout` after each mutant.
- No production change was needed: the refusal logic already exists; the item was a verification gap.
- Review patch: `ProfileInvalidAtFinalReadCannotReleaseCredential` now always issues successfully first (baseline for the issue variants too) and always asserts the clock stays inside the credential window, so the issue variants prove the refusal comes from the final profile read.

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 4 findings — high 0, medium 0, low 2, false 2, maybe-false 0
- findings:
  - `[low]` `[reject]` Plan Execution item (3) says "a fact" but the code adds a two-case `[Theory]` — wording-only difference in the plan; the theory covers both edges the plan names and is no code defect, so it is not worth a change.
  - `[false]` `[reject]` Execution checkbox still unticked during review — Finalize ticks completed tasks by design; this names no code defect.
  - `[low]` `[patch]` Issue variants of `ProfileInvalidAtFinalReadCannotReleaseCredential` had no success baseline and skipped the window assertion, so a later unrelated refusal at `decidedAt` could keep them green — fixed: the test now always issues successfully first and always asserts `clock.Now < credential.ExclusiveExpiry`; class 86/86, both mutants still killed.
  - `[false]` `[reject]` `missing` final-read vectors exercise `currentProfile != profile`, not an `IsValid` check — intended: they cover the ledger's "missing" profile at the final read (AC2), and the `expired` vectors pin the line-65 `IsValid` check (mutation run fails both); no defect.

## Verification

**Commands:**
- `dotnet build tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:NuGetAudit=false` -- expected: 0 warnings, 0 errors
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:NuGetAudit=false` -- expected: all tests pass, 0 failed (audit disabled only for the pre-existing NU1903 advisory)
- Mutation check: temporarily remove each `IsValid` check in `src/Hexalith.Platform.Custody/PrivateOwnerOperationAuthenticator.cs` and run `-- --filter-class Hexalith.Platform.Custody.Tests.PrivateOwnerOperationAuthenticatorTests` -- expected: new tests fail; restore source afterwards

## Auto Run Result

Status: built

- Summary: Test-only hardening for deferred-work ledger line 525 (VG03). `PrivateOwnerOperationAuthenticator` already refuses a missing, expired or not-yet-valid signing profile; new tests now make both `IsValid` checks load-bearing (initial read refuses before any grant read or key call; final read refuses after key resolution) and pin the inclusive `NotBefore` / exclusive `ValidUntil` edges.
- Files changed:
  - `tests/Hexalith.Platform.Custody.Tests/PrivateOwnerOperationAuthenticatorTests.cs` -- 9 new cases across three tests (initial-read refusal x3, final-read refusal x4, validity edges x2).
  - `_bmad-output/initiative-platform/deferred-work.md` -- ledger line 525 entry marked done with resolution.
  - `_bmad-output/initiative-platform/plan-dw-525-private-owner-refuse-invalid-signing-profile.md` -- this plan.
- Review findings: 1 patch applied (low: final-read issue variants now have a success baseline and window assertion); 0 deferred; rejected: 1 low (plan says "fact", code is a two-case theory -- wording only) and 2 false (checkbox ticked at Finalize by design; `missing` final-read vectors intentionally cover the ledger's "missing" case while `expired` vectors pin `IsValid`).
- Follow-up review recommendation: false (patched: high 0, medium 0, low 1).
- Verification: `dotnet build tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:NuGetAudit=false` -- 0 warnings, 0 errors; `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:NuGetAudit=false` -- 882/882 passed; class filter `PrivateOwnerOperationAuthenticatorTests` 86/86; mutation: removing the initial `IsValid` fails 2 new cases, removing the final `IsValid` fails 2 new cases (source restored).
- Residual risks: the test project restore fails NU1903 (Microsoft.Bcl.Cryptography advisory) without `-p:NuGetAudit=false`; pre-existing and unrelated.
