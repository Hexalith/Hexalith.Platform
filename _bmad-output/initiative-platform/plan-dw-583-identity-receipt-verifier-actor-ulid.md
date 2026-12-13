---
title: 'Validate actor principal ULID syntax in Identity P1ReceiptVerifier'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: 'ae98ec3756a2bdf501cf9a0a966db850274197b8'
route: oneshot
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context:
  - docs/contracts/p1-receipt-provider-v1.md
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** Deferred-work ledger item originally at line 583 (currently line 587) of `_bmad-output/initiative-platform/deferred-work.md`: the P1 receipt contract (`docs/contracts/p1-receipt-provider-v1.md`) requires actor principals to take the form `platform:actor:<ULID>` (and workload principals `platform:workload:<opaque-id>`), with case-sensitive fields, while `P1ReceiptVerifier.ValidPrincipal` accepts any nonempty suffix after `"platform:actor:"` without validating canonical ULID syntax.

**Approach:** Enforce canonical 26-character uppercase Crockford Base32 ULID validation (first character `'0'`–`'7'`, all 26 characters in `"0123456789ABCDEFGHJKMNPQRSTVWXYZ"`, matching `CanonicalUlid`, `MessageIdGrammar`, `ActorRegistryTransitions`, and `ErasureRootOccurrenceBindings`) on the suffix of `platform:actor:` principals inside `P1ReceiptVerifier.ValidPrincipal` while preserving `platform:workload:<opaque-id>` behavior, and add thorough xUnit v3 / Shouldly tests in `P1ReceiptVerifierTests` covering valid ULIDs, boundary first characters, invalid lengths, disallowed Crockford Base32 characters, lowercase, whitespace/control characters, unknown prefixes, and `platform:workload:` behavior.

</intent-contract>

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Identity/P1ReceiptVerifier.cs` -- tighten `ValidPrincipal` so `platform:actor:` requires a canonical 26-character uppercase Crockford Base32 ULID (`suffix.Length == 26`, `suffix[0]` in `'0'..'7'`, every char in `"0123456789ABCDEFGHJKMNPQRSTVWXYZ"`), while preserving `platform:workload:` (`value.StartsWith("platform:workload:", StringComparison.Ordinal) && value.Length > 18`). Preserve CRLF line endings.
- [x] `tests/Hexalith.Platform.Identity.Tests/P1ReceiptVerifierTests.cs` -- add xUnit v3 / Shouldly tests exercising `P1ReceiptVerifier.Verify` / `TryVerify` (with both signed receipt and expected claims set to the tested principal so `ValidPrincipal` is the decisive gate) for valid canonical actor ULIDs (including `'0'` and `'7'` boundary first characters and full Crockford Base32 alphabet), rejected actor ULIDs (empty suffix, lengths 25 and 27, first char `'8'`, `'9'`, `'Z'`, disallowed Crockford letters `'I'`, `'L'`, `'O'`, `'U'`, lowercase letters, leading/trailing/embedded whitespace and control characters, non-ASCII), unknown prefixes, and `platform:workload:` (valid opaque ID accepted, empty suffix refused). Preserve CRLF line endings.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- after verification passes, update only the ledger item ("Validate actor principal ULID syntax in the Identity receipt verifier.") with single-line `status: done 2026-12-13` and `resolution:` fields.

**Acceptance Criteria:**
- WHEN a signed receipt and matching expected claims specify `platform:actor:<ULID>` where `<ULID>` is a canonical 26-character uppercase Crockford Base32 ULID with first character in `'0'..'7'` (including `00000000000000000000000000`, `7ZZZZZZZZZZZZZZZZZZZZZZZZZ`, and ULIDs covering all 32 alphabet symbols), `P1ReceiptVerifier.Verify` and `P1ReceiptVerifier.TryVerify` shall accept the receipt.
- WHEN a signed receipt and matching expected claims specify `platform:actor:<suffix>` where `<suffix>` is empty, length 25 or 27, starts with `'8'`, `'9'`, or `'Z'`, contains `'I'`, `'L'`, `'O'`, or `'U'`, contains lowercase letters, or contains whitespace, control, punctuation, or non-ASCII characters, `P1ReceiptVerifier.Verify` and `P1ReceiptVerifier.TryVerify` shall refuse (returning `false` and `evidence == null`).
- WHEN a signed receipt and matching expected claims specify `platform:workload:<opaque-id>` with a nonempty suffix, `P1ReceiptVerifier.Verify` shall accept the receipt; WHEN the suffix is empty (`"platform:workload:"`) or the prefix is unrecognized, `P1ReceiptVerifier.Verify` shall refuse.

## Implementation Notes

Oneshot route (`route_source: auto`): localized ~15-line change in `src/Hexalith.Platform.Identity/P1ReceiptVerifier.cs` plus ~65 lines of unit tests in `tests/Hexalith.Platform.Identity.Tests/P1ReceiptVerifierTests.cs` (and ledger update in `_bmad-output/initiative-platform/deferred-work.md`), totaling under 100 LOC across 2 code files. Medium risk because `P1ReceiptVerifier` is a security verification boundary. Verified that neither `Hexalith.Platform.Identity.Tests` nor `P1ReceiptVerifierTests` appears in `eng/tuple-ci-*-suites.json` or `eng/run_tuple_ci.py` `REQUIRED_TOTALS`, and that existing fixtures (`P1ReceiptVerifierTests.cs:483` and `P1LoopbackReceiptFixture.cs:152`) already use valid canonical ULID `01HX0000000000000000000001`.

- Updated `src/Hexalith.Platform.Identity/P1ReceiptVerifier.cs` (CRLF preserved): added `ActorPrincipalPrefix`, `WorkloadPrincipalPrefix`, `CrockfordBase32Alphabet`, `CanonicalUlidLength`, and `IsCanonicalUlid(ReadOnlySpan<char>)` enforcing 26-character uppercase Crockford Base32 ULID syntax with first character `'0'`–`'7'` in `ValidPrincipal` while preserving `platform:workload:<opaque-id>` behavior.
- Updated `tests/Hexalith.Platform.Identity.Tests/P1ReceiptVerifierTests.cs` (CRLF preserved): added `Receipt_ValidActorUlidAndWorkloadPrincipals_Verify` (6 cases covering boundary `'0'`/`'7'` first chars, full 32-char Crockford alphabet, and workload principals) and `Receipt_InvalidActorUlidOrUnknownPrincipal_Refuses` (26 cases covering empty suffix, lengths 25/27, boundary first chars `'/'`/`'8'`/`'9'`/`'Z'`, disallowed Crockford chars `'I'`/`'L'`/`'O'`/`'U'`, lowercase, leading/embedded/trailing whitespace, control chars LF/NUL, punctuation, non-ASCII fullwidth digit at index 0 and index 24, legacy non-ULID string, wrong prefix case, empty workload suffix, unknown prefix, empty string), exercising `Verify`, `TryVerify`, and `TryVerifyReceiptOnly` with both signed receipt and expected claims set to the tested principal.
- Updated `_bmad-output/initiative-platform/deferred-work.md` (only the ledger entry originally at line 583 / currently line 587) with single-line `status: done 2026-12-13` and `resolution:` fields.
- Release build & tests: `Hexalith.Platform.Identity` and `Hexalith.Platform.Identity.Tests` built with `-c Release -p:TreatWarningsAsErrors=true` (0 warnings, 0 errors); `Hexalith.Platform.Identity.Tests` passed `202/202` (`0 failed, 0 skipped`; `57/57` in `P1ReceiptVerifierTests`).

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 2 findings — high 0, medium 1, low 1, false 0, maybe-false 0
- findings:
  - `medium` `patch` `_bmad-output/initiative-platform/deferred-work.md:587-589` ledger entry for "Validate actor principal ULID syntax in the Identity receipt verifier." had not yet been updated with `status:` and `resolution:` — patched `_bmad-output/initiative-platform/deferred-work.md` to add single-line `status: done 2026-12-13` and `resolution:` fields on that entry only.
  - `low` `patch` `tests/Hexalith.Platform.Identity.Tests/P1ReceiptVerifierTests.cs:330` sole non-ASCII negative test placed `\uFF10` at index 0, which short-circuited on `value[0] is < '0' or > '7'` before the character-validation loop — patched by adding `[InlineData("platform:actor:01HX00000000000000000000\uFF101")]` (non-ASCII char at index 24 inside the loop) and re-running Release builds and full `Hexalith.Platform.Identity.Tests` (`202/202`).

## Verification

**Commands:**
- `dotnet build src/Hexalith.Platform.Identity/Hexalith.Platform.Identity.csproj -c Release -p:TreatWarningsAsErrors=true` -- expected: 0 warnings, 0 errors
- `dotnet build tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj -c Release -p:TreatWarningsAsErrors=true` -- expected: 0 warnings, 0 errors
- `dotnet test --project tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj -c Release --no-build` -- expected: all tests pass, 0 failed, 0 skipped

## Auto Run Result

Status: built

- Summary: Enforced canonical 26-character uppercase Crockford Base32 ULID syntax (`value[0]` in `'0'..'7'`, alphabet `"0123456789ABCDEFGHJKMNPQRSTVWXYZ"`) on `platform:actor:<ULID>` principals in `P1ReceiptVerifier.ValidPrincipal` while preserving `platform:workload:<opaque-id>` behavior, added 32 unit test cases across `Verify`, `TryVerify`, and `TryVerifyReceiptOnly`, and marked deferred-work ledger item originally at line 583 (currently line 587) `done 2026-12-13`.
- Files changed:
  - `src/Hexalith.Platform.Identity/P1ReceiptVerifier.cs` -- tightened `ValidPrincipal` with `IsCanonicalUlid(ReadOnlySpan<char>)` enforcing canonical 26-char uppercase Crockford Base32 ULID syntax while preserving `platform:workload:` handling.
  - `tests/Hexalith.Platform.Identity.Tests/P1ReceiptVerifierTests.cs` -- added `Receipt_ValidActorUlidAndWorkloadPrincipals_Verify` (6 cases) and `Receipt_InvalidActorUlidOrUnknownPrincipal_Refuses` (26 cases).
  - `_bmad-output/initiative-platform/deferred-work.md` -- marked the ledger entry originally at line 583 (`Validate actor principal ULID syntax in the Identity receipt verifier.`) `done 2026-12-13` with a single-line resolution.
  - `_bmad-output/initiative-platform/plan-dw-583-identity-receipt-verifier-actor-ulid.md` -- this plan.
- Review findings: 2 findings (1 `medium` patched, 1 `low` patched, 0 deferred, 0 rejected).
- Follow-up review recommendation: false (patched: high 0, medium 1, low 1).
- Verification:
  - `dotnet build src/Hexalith.Platform.Identity/Hexalith.Platform.Identity.csproj -c Release -p:TreatWarningsAsErrors=true` -- 0 warnings, 0 errors.
  - `dotnet build tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj -c Release -p:TreatWarningsAsErrors=true` -- 0 warnings, 0 errors.
  - `dotnet test --project tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj -c Release --no-build` -- 202 passed, 0 failed, 0 skipped (`57/57` in `P1ReceiptVerifierTests`).
- Residual risks: none (changes left uncommitted per caller instructions for parent verification and commit).
