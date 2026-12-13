---
title: 'Reject an unpaired surrogate in a security-spool identity as a normal argument error'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: '35ce654334004ee9a5a1206109425a86083287e2'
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
deferred:
  - summary: >-
      EventStoreDeletionCapabilityGuardRevocationMirror.Text lets an unpaired surrogate escape as EncoderFallbackException instead of its constant revocation argument error.
    evidence: |-
      src/Hexalith.Platform.Custody/EventStoreDeletionCapabilityGuardRevocationMirror.cs Text calls new UTF8Encoding(false, true).GetByteCount(value) without a try/catch. An unpaired surrogate in Issuer, Audience, TenantId, KeyVersion or EventIdentity therefore throws EncoderFallbackException, whose message names the code unit and its index, not ArgumentException("Malformed exact revocation."). It is the same defect class as EH05 but in a different component, and this change neither causes nor touches it.
    location: >-
      src/Hexalith.Platform.Custody/EventStoreDeletionCapabilityGuardRevocationMirror.cs:60
    severity: low
---

<intent-contract>

## Intent

**Problem:** Deferred-work ledger item at line 521 (EH05, from the code review of `spec-plat-actor-history-1-t1-immutable-custody-contracts.md`). `ReplicatedSecurityObservationSpool.Text` calls `new UTF8Encoding(false, true).GetByteCount(value)` and does not catch `EncoderFallbackException`. So an identity field (`ObservationId`, `RoutingTenantId`, `DigestKeyVersion`, `RetainedServerReceiptKey`, or a target/state identity) that holds an unpaired UTF-16 surrogate escapes `ValidateIntent`, and therefore the public `IntentDigest`, as an `EncoderFallbackException`. That exception is not the spool's constant `ArgumentException("Malformed private spool identity.")`, and its message names the offending code unit and its index inside the identity.

**Approach:** Make `Text` measure with the shared strict `StrictUtf8` encoding inside a `try`, and map `EncoderFallbackException` to the existing constant-message `ArgumentException`, the same way `ValidReceiptEventId` already handles invalid UTF-16. Every caller of `Text` (intake through `ValidateIntent`, `IntentDigest`, `ValidTarget`, `CaptureCore`) then sees the normal argument error. Callers that already map `ArgumentException` (the `Capture` wrapper and the generic intake catches) behave as before.

</intent-contract>

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs` -- in `Text`, reuse `StrictUtf8` and catch `System.Text.EncoderFallbackException`, then throw the existing constant `ArgumentException("Malformed private spool identity.")`. Keep the file's CRLF line endings.
- [x] `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs` -- add the theory `UnpairedSurrogateIdentityIsRejectedAsArgumentError` over every intent identity field (observation id, routing tenant, digest key version, retained receipt key) with a lone high surrogate, a lone low surrogate, and a reversed pair. `IntentDigest` throws exactly `ArgumentException` (not a subtype) whose message is the constant `Malformed private spool identity.`. `ObserveAsync` returns null and makes no authority or state-store call, and nothing is persisted.

**Acceptance Criteria:**
- WHEN `IntentDigest` receives an intent whose identity field holds an unpaired surrogate, it shall throw exactly `ArgumentException` with the constant message `Malformed private spool identity.`.
- WHEN `ObserveAsync` receives such an intent, it shall return null without calling the authority or the state store, and it shall persist nothing.
- Well-formed identities, including multibyte ones within the 2048-byte bound, shall behave unchanged (the existing suite stays green).

## Implementation Notes

Oneshot route: about 25 changed lines in two files. `EncoderFallbackException` derives from `ArgumentException`, so `Capture` already mapped it to `MalformedSecuritySpoolException`, and intake already returned null through its generic catch. What is actually wrong is what the public `IntentDigest` (and any direct `ValidateIntent` caller) shows: the exception type is not the plain argument error, and the message echoes part of the identity. `ReplicatedSecurityObservationSpoolTests` is not tracked by `eng/tuple-ci-*-suites.json`, so no requiredCount bookkeeping is needed.

Implemented as planned. `Text` now measures with the shared `StrictUtf8` inside a `try` and maps `EncoderFallbackException` to the existing constant `ArgumentException`. CRLF endings are preserved in both C# files. The new theory `UnpairedSurrogateIdentityIsRejectedAsArgumentError` has 12 cases: 4 identity fields times 3 invalid-UTF-16 shapes. Every case fails against the baseline spool source, because Shouldly's `Should.Throw<ArgumentException>` is exact-type and the baseline throws `EncoderFallbackException`. The surrogate strings are built inside the test body rather than in `InlineData`, so test discovery never serializes invalid UTF-16.

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 4 findings — high 0, medium 0, low 2, false 2, maybe-false 0
- findings:
  - `[false]` `[reject]` Ledger entry not closed in the diff. The ledger entry is closed at finalization, in the same single commit as the code, as the orchestrating instructions require. It is plan bookkeeping, not a code defect.
  - `[false]` `[reject]` Plan execution checkboxes not ticked. The plan file names no code defect, and Finalize ticks completed tasks.
  - `[low]` `[reject]` The target/state identity paths (`ValidTarget`, `CaptureCore` `InstallationEpoch`) have no surrogate test. Observable behavior there does not change: `EncoderFallbackException` already derives from `ArgumentException`, so the intake catch-all still returns null and `Capture` still maps to `MalformedSecuritySpoolException`. A persisted lone-surrogate escape cannot reach `Capture` either, because System.Text.Json refuses invalid UTF-16 when reading strings. Coverage for unchanged behavior is not worth the added fixture complexity.
  - `[low]` `[defer]` `EventStoreDeletionCapabilityGuardRevocationMirror.Text` has the same uncaught `EncoderFallbackException`. It was confirmed at line 60 of that file. It predates this change and is a different component, so it is recorded in frontmatter `deferred`.

## Verification

**Commands:**
- `dotnet build tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:TreatWarningsAsErrors=true -p:WarningsNotAsErrors=NU1903` -- expected: build succeeds with 0 errors.
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build -- --filter-class Hexalith.Platform.Custody.Tests.ReplicatedSecurityObservationSpoolTests` -- expected: all pass, including the new theory.
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build` -- expected: the whole custody suite passes.

## Auto Run Result

Status: built

- Summary: `ReplicatedSecurityObservationSpool.Text` now measures identity bytes with the shared strict `StrictUtf8` inside a `try` and maps `EncoderFallbackException` to the existing constant `ArgumentException("Malformed private spool identity.")`. An unpaired surrogate in any intent identity (observation id, routing tenant, digest key version, retained receipt key) therefore makes `IntentDigest` throw the plain argument error, never naming the code unit or its index. `ObserveAsync` returns null with no authority or state-store call, as before.
- Files changed:
  - `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs`: `Text` catches `EncoderFallbackException` and reuses `StrictUtf8`.
  - `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs`: new theory `UnpairedSurrogateIdentityIsRejectedAsArgumentError` (12 cases).
- Review findings: 0 patches applied. 1 item deferred (low: the same uncaught `EncoderFallbackException` in `EventStoreDeletionCapabilityGuardRevocationMirror.Text`, pre-existing and in a different component). 3 rejected: the ledger is closed at finalization in the same commit; the plan checkboxes are bookkeeping, ticked at Finalize; there is no surrogate test for the target/state paths, whose observable behavior is unchanged because `EncoderFallbackException` already derives from `ArgumentException`.
- Follow-up review recommendation: false (patched: high 0, medium 0, low 0).
- Verification:
  - `dotnet build tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:TreatWarningsAsErrors=true -p:WarningsNotAsErrors=NU1903`: 0 errors (only the existing NU1903 audit warnings).
  - `ReplicatedSecurityObservationSpoolTests` filter-class run: passed 103/103.
  - Full `Hexalith.Platform.Custody.Tests`: passed 873/873.
  - `Hexalith.Platform.Protection.Tests`: 562 passed, 0 failed, 8 skipped (existing skips).
  - All 12 new cases were confirmed failing against the baseline spool source.
- Residual risks: none specific to this change. The target and state identity surrogate paths keep their prior caught behavior without a dedicated test.
