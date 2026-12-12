---
title: 'Accept offset-equivalent UTC instants on private-owner grants and credentials'
type: bugfix
ticket: ''
created: '2026-12-12'
status: built
baseline_revision: '15323c53fb511087db5f37e5a975d9690da3e486'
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

**Problem:** Deferred-work ledger line 505 (BH14 from the code review of `spec-plat-actor-history-1-t1-immutable-custody-contracts.md`): `PrivateOwnerOperationAuthenticator` refuses a grant whose `NotBefore`/`ValidUntil`, or a credential whose `IssuedAt`/`ExclusiveExpiry`, carries a non-zero offset even when it denotes the same UTC instant, and the HMAC canonical bytes sign the offset-bearing `"O"` text, so a credential re-expressed with an equivalent offset cannot verify.

**Approach:** Drop the `Offset == TimeSpan.Zero` checks in `ValidGrant` and `ValidTime` (`DateTimeOffset` comparisons and subtraction already work on instants) and canonicalize both credential instants with `ToUniversalTime()` before `"O"` formatting in `Bytes`, so existing UTC credentials keep byte-identical tags while equivalent offsets verify; expired / not-yet-valid instants stay refused whatever the offset.

</intent-contract>

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Custody/PrivateOwnerOperationAuthenticator.cs` -- remove the two offset guards in `ValidGrant` and `ValidTime`; sign `IssuedAt.ToUniversalTime()` and `ExclusiveExpiry.ToUniversalTime()` in `Bytes` -- instant semantics instead of representation semantics, tag unchanged for UTC credentials.
- [x] `tests/Hexalith.Platform.Custody.Tests/PrivateOwnerOperationAuthenticatorTests.cs` -- add xUnit v3/Shouldly tests: grant with `+02:00` (and a negative offset) bounds issues and authorizes; an issued credential re-expressed with non-zero offsets (`ToOffset`) authorizes and yields the same tag; a re-expressed credential at its exclusive expiry is refused; grants whose offset-shifted bounds are expired or not yet valid are refused.

**Acceptance Criteria:**
- WHEN a current grant's bounds are expressed with a non-zero offset but contain the current instant, the authenticator shall issue and authorize the credential.
- WHEN an issued credential's `IssuedAt`/`ExclusiveExpiry` are re-expressed with a non-zero offset denoting the same instants, `AuthorizeAsync` shall return true.
- WHEN the grant bounds or the credential expiry exclude the current instant, the authenticator shall refuse regardless of offset.
- WHEN a credential is issued with UTC instants, its tag shall equal the tag produced before this change (canonical text unchanged for offset zero).

## Implementation Notes

Oneshot route: two-line production change plus focused tests (well under 100 lines, two files). The test class is not tracked by `eng/tuple-ci-*-suites.json`, so no requiredCount bookkeeping applies. Source files use CRLF line endings; keep them.

- Touched `src/Hexalith.Platform.Custody/PrivateOwnerOperationAuthenticator.cs`: removed the `Offset == TimeSpan.Zero` guards from `ValidGrant` and `ValidTime`; `Bytes` now formats `IssuedAt.ToUniversalTime()` / `ExclusiveExpiry.ToUniversalTime()` with `"O"`.
- Touched `tests/Hexalith.Platform.Custody.Tests/PrivateOwnerOperationAuthenticatorTests.cs`: 13 new cases (offset grant issue/authorize x3, offset grant expired/not-yet-valid refusal x4, offset re-expressed credential authorizes x3, offset credential instant-window edges x2, UTC golden canonical-bytes tag x1). Against the baseline source, the 8 offset-acceptance cases fail and the golden UTC tag case passes, proving UTC tags are byte-identical before and after.
- Surprise: `dotnet test` on the test project now fails restore with NU1903 (Microsoft.Bcl.Cryptography 10.0.2 advisory GHSA-jhxf-6qff-p2jg, live NuGet audit data, pre-existing and unrelated to this change); local verification passes `-p:NuGetAudit=false`. Package remediation is out of scope here.
- Review patch: issuance now normalizes `now` with `ToUniversalTime()` so a `TimeProvider` reporting a non-zero offset still yields UTC credential instants; `PrivateOwnerOperationCredential.cs` `IssuedAt` doc updated; new test `OffsetClockIssuesUtcCredential` (14 new cases total).

## Plan Change Log

## Review Triage Log

### 2026-12-12 — Review pass
- verdicts: 5 findings — high 0, medium 0, low 2, false 3, maybe-false 0
- findings:
  - `[false]` `[reject]` Ledger entry for line 505 not marked done in the diff — the ledger update is the planned final step of this run and is included in the same commit (status/resolution lines added); no code defect.
  - `[false]` `[reject]` Plan execution checkboxes unticked while in review — Finalize ticks them by design; names no code defect.
  - `[false]` `[reject]` Same-tag property of a re-expressed credential only checked indirectly — `AuthorizeAsync` recomputes the tag over the shifted credential and `FixedTimeEquals` it against the unchanged original `Tag`, so a true result directly proves the tag is identical.
  - `[low]` `[reject]` Offset-grant refusal only exercised on `IssueAsync` — no defect: issue and authorize share the same `ValidGrant` predicate (lines 36 and 62); adding a duplicate authorize-path test adds setup without covering new code.
  - `[low]` `[patch]` Issuance could emit non-UTC credential instants when an injected `TimeProvider` reports a non-zero offset (previously refused by the removed guard), contradicting the "UTC delivery issue time" doc — fixed by `clock.GetUtcNow().ToUniversalTime()` at issuance, doc updated, `OffsetClockIssuesUtcCredential` added; sibling verifiers keeping zero-offset rules are outside this item's intent.

## Verification

**Commands:**
- `dotnet build src/Hexalith.Platform.Custody/Hexalith.Platform.Custody.csproj -c Release` -- expected: 0 warnings, 0 errors
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:NuGetAudit=false` -- expected: all tests pass, 0 failed (audit disabled only for the pre-existing NU1903 advisory)

## Auto Run Result

Status: built

- Summary: `PrivateOwnerOperationAuthenticator` accepts offset-equivalent instants on private-owner grants and credentials. The `Offset == TimeSpan.Zero` guards are gone, credential times are signed as UTC round-trip text (tags of UTC credentials unchanged), and issuance always emits UTC instants.
- Files changed:
  - `src/Hexalith.Platform.Custody/PrivateOwnerOperationAuthenticator.cs` -- instant-based grant/credential validity, UTC canonical time text, UTC issuance.
  - `src/Hexalith.Platform.Custody/PrivateOwnerOperationCredential.cs` -- `IssuedAt` XML doc states instant semantics.
  - `tests/Hexalith.Platform.Custody.Tests/PrivateOwnerOperationAuthenticatorTests.cs` -- 14 new offset/golden cases.
  - `_bmad-output/initiative-platform/deferred-work.md` -- ledger line 505 entry marked done.
- Review findings: 1 patch applied (low: UTC issuance under offset clock); 0 deferred; rejected: 3 false (ledger step pending at review time, plan ticks handled by Finalize, same-tag proven via FixedTimeEquals) and 1 low (authorize-path grant refusal shares `ValidGrant`, no defect).
- Follow-up review recommendation: false (patched: high 0, medium 0, low 1).
- Verification: `dotnet build src/Hexalith.Platform.Custody/Hexalith.Platform.Custody.csproj -c Release` -- 0 warnings, 0 errors; `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:NuGetAudit=false` -- all passed (853/853); authenticator class 77/77; against baseline source the 8 offset-acceptance cases fail and the UTC golden tag passes.
- Residual risks: the test project restore fails NU1903 (Microsoft.Bcl.Cryptography 10.0.2 advisory) without `-p:NuGetAudit=false`; pre-existing and unrelated to this change.
