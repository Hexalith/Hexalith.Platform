---
title: 'Correct Identity incident classification for mismatched prior observation receipt URI'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: '9c26940cdbffce82543b4798fd3e771a8fd9ff9a'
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

**Problem:** Deferred-work ledger item originally at line 607 (currently lines 613–615) of `_bmad-output/initiative-platform/deferred-work.md`: `P1ReceiptHttpAdapter.RetrieveAsync` compares `priorObservation.Evidence.RetrievalUri != receiptUri` after fetching and verifying the receipt and returns `P1ReceiptHttpFailure.ImmutableIdIncident`. A caller supplying a prior observation from another receipt URI (different receipt ID or different retrieval origin) is a caller input mismatch, not evidence that the same immutable receipt ID changed its framing.

**Approach:** Compute `receiptUri` right after validating `expected`, `subjectBytes`, `authenticatedNowUtc`, and `Hex(expected.ReceiptId)` in `P1ReceiptHttpAdapter.RetrieveAsync`, and return `P1ReceiptHttpFailure.InvalidInput` up front (before reading the boot clock, making any network GET, or touching `_history`) when `priorObservation` is non-null and `priorObservation.Evidence.RetrievalUri` does not ordinal-match `receiptUri`. Keep the post-verification `ImmutableIdIncident` refusal when `priorObservation` has the same `RetrievalUri` but different `ReceiptFrame` bytes, preserve success when `priorObservation` has the same `RetrievalUri` and identical `ReceiptFrame` bytes, and add focused xUnit v3 / Shouldly tests in `P1ReceiptHttpAdapterTests`.

</intent-contract>

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Identity/P1ReceiptHttpAdapter.cs` -- move `receiptUri` construction ahead of `_clock.TryRead` and validate `priorObservation is not null && !string.Equals(priorObservation.Evidence.RetrievalUri, receiptUri, StringComparison.Ordinal)` up front returning `Refuse(P1ReceiptHttpFailure.InvalidInput)`; narrow the post-verification `priorObservation` check to `!priorObservation.ReceiptFrame.AsSpan().SequenceEqual(receiptFrame)` returning `ImmutableIdIncident` (or `Deadline` when expired). Preserve CRLF line endings.
- [x] `tests/Hexalith.Platform.Identity.Tests/P1ReceiptHttpAdapterTests.cs` -- add xUnit v3 / Shouldly tests verifying: (1) `priorObservation` from a different receipt ID on the same origin returns `InvalidInput`, makes no receipt/status GETs, and does not seed `_history`; (2) `priorObservation` from a different retrieval origin with the same receipt ID returns `InvalidInput`, makes no receipt/status GETs, and does not seed `_history`; (3) pre-cancelled `CancellationToken` with mismatched `priorObservation` URI still returns `Deadline` without network requests; (4) `priorObservation` from the same receipt URI with different `ReceiptFrame` bytes still returns `ImmutableIdIncident` without requesting status; and (5) `priorObservation` from the same receipt URI with identical `ReceiptFrame` bytes still succeeds across adapter instances. Preserve CRLF line endings.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- after verification passes, update only the ledger entry originally at line 607 ("Correct Identity's incident classification for a prior observation from another receipt URI.") with single-line `status: done 2026-12-13` and `resolution:` fields.

**Acceptance Criteria:**
- WHEN `P1ReceiptHttpAdapter.RetrieveAsync` is called with a non-null `priorObservation` whose `Evidence.RetrievalUri` differs from `{retrievalOrigin}/v1/receipts/{expected.ReceiptId}` (by receipt ID or by retrieval origin), the adapter shall refuse with `P1ReceiptHttpFailure.InvalidInput`, return `Observation == null`, make no receipt or status HTTP GET requests, and leave `_history` unchanged.
- WHEN `P1ReceiptHttpAdapter.RetrieveAsync` is called with a non-null `priorObservation` whose `Evidence.RetrievalUri` matches `{retrievalOrigin}/v1/receipts/{expected.ReceiptId}` and the verified `receiptFrame` bytes differ from `priorObservation.ReceiptFrame`, the adapter shall refuse with `P1ReceiptHttpFailure.ImmutableIdIncident` (or `Deadline` if the receipt deadline elapsed) without requesting status.
- WHEN `P1ReceiptHttpAdapter.RetrieveAsync` is called with a non-null `priorObservation` whose `Evidence.RetrievalUri` matches `{retrievalOrigin}/v1/receipts/{expected.ReceiptId}` and the verified `receiptFrame` bytes match `priorObservation.ReceiptFrame`, the adapter shall succeed (`P1ReceiptHttpFailure.None`) with a fresh status nonce.

## Implementation Notes

Oneshot route (`route_source: auto`): localized ~6-line change in `src/Hexalith.Platform.Identity/P1ReceiptHttpAdapter.cs` plus ~75 lines of unit tests in `tests/Hexalith.Platform.Identity.Tests/P1ReceiptHttpAdapterTests.cs` (and a 2-line ledger update in `_bmad-output/initiative-platform/deferred-work.md`), totaling under 100 LOC across 2 code files. Medium risk because `P1ReceiptHttpAdapter` is a security verification and incident-classification boundary. Verified `docs/contracts/p1-receipt-provider-v1.md` already specifies immutable-ID incidents only for a verified change under the same receipt ID, no existing tests assert `ImmutableIdIncident` for a mismatched retrieval URI, and `Hexalith.Platform.Identity.Tests` is not tracked in `eng/tuple-ci-*-suites.json` or `eng/run_tuple_ci.py` `REQUIRED_TOTALS`.

- Updated `src/Hexalith.Platform.Identity/P1ReceiptHttpAdapter.cs` (CRLF preserved): computed `receiptUri` right after `expected`/`subjectBytes`/`authenticatedNowUtc`/`Hex(expected.ReceiptId)` validation and added an up-front ordinal check rejecting mismatched `priorObservation.Evidence.RetrievalUri` with `P1ReceiptHttpFailure.InvalidInput` before `_clock.TryRead`, network GETs, or `_history` access; narrowed the post-verification `priorObservation` comparison to `!priorObservation.ReceiptFrame.AsSpan().SequenceEqual(receiptFrame)` returning `ImmutableIdIncident` (or `Deadline` if expired).
- Updated `tests/Hexalith.Platform.Identity.Tests/P1ReceiptHttpAdapterTests.cs` (CRLF preserved): asserted same-URI precondition on `CallerSuppliedPriorFrameDetectsChangeAcrossAdapterInstances` and added `CallerSuppliedPriorFrameWithMatchingUriAndIdenticalBytesSucceedsAcrossAdapterInstances`, `PriorObservationFromDifferentReceiptIdRefusesAsInvalidInputWithoutNetworkOrHistory`, `PriorObservationFromDifferentOriginRefusesAsInvalidInputWithoutNetworkOrHistory`, and `CancelledRequestWithMismatchedPriorObservationStillRefusesAsDeadlineWithoutNetwork`.
- Updated `_bmad-output/initiative-platform/deferred-work.md` (only the ledger entry originally at line 607 / currently lines 613–615) with single-line `status: done 2026-12-13` and `resolution:` fields.
- Release build & tests: `Hexalith.Platform.Identity` and `Hexalith.Platform.Identity.Tests` built with `-c Release -p:TreatWarningsAsErrors=true` (0 warnings, 0 errors); `Hexalith.Platform.Identity.Tests` passed `206/206` (`0 failed, 0 skipped`; `106/106` in `P1ReceiptHttpAdapterTests`).

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 0 findings — high 0, medium 0, low 0, false 0, maybe-false 0
- findings: none

## Verification

**Commands:**
- `dotnet build src/Hexalith.Platform.Identity/Hexalith.Platform.Identity.csproj -c Release -p:TreatWarningsAsErrors=true` -- expected: 0 warnings, 0 errors
- `dotnet build tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj -c Release -p:TreatWarningsAsErrors=true` -- expected: 0 warnings, 0 errors
- `dotnet test --project tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj -c Release --no-build` -- expected: all tests pass, 0 failed, 0 skipped

## Auto Run Result

Status: built

- Summary: Corrected `P1ReceiptHttpAdapter.RetrieveAsync` so a caller-supplied `priorObservation` from a different receipt URI (different receipt ID or different retrieval origin) fails fast up front with `P1ReceiptHttpFailure.InvalidInput` before reading the boot clock, making network GETs, or touching `_history`, rather than returning `P1ReceiptHttpFailure.ImmutableIdIncident`; preserved `ImmutableIdIncident` for same-URI changed receipt frames and success for same-URI identical frames; added 4 new tests (and tightened 1 existing test) in `P1ReceiptHttpAdapterTests`; and marked deferred-work ledger item originally at line 607 (now lines 613–615) `done 2026-12-13`.
- Files changed:
  - `src/Hexalith.Platform.Identity/P1ReceiptHttpAdapter.cs` -- moved `receiptUri` construction ahead of `_clock.TryRead`, validated `priorObservation.Evidence.RetrievalUri` up front returning `P1ReceiptHttpFailure.InvalidInput`, and narrowed the post-verification `priorObservation` check to frame-byte mismatch (`ImmutableIdIncident`).
  - `tests/Hexalith.Platform.Identity.Tests/P1ReceiptHttpAdapterTests.cs` -- asserted same-URI precondition on `CallerSuppliedPriorFrameDetectsChangeAcrossAdapterInstances` and added 4 tests covering different receipt ID, different retrieval origin, pre-cancelled token precedence, and matching-URI identical frame across adapter instances.
  - `_bmad-output/initiative-platform/deferred-work.md` -- marked the ledger entry originally at line 607 (`Correct Identity's incident classification for a prior observation from another receipt URI.`) `done 2026-12-13` with a single-line resolution.
  - `_bmad-output/initiative-platform/plan-dw-607-identity-prior-observation-uri-classification.md` -- this plan.
- Review findings: 0 findings (0 patched, 0 deferred, 0 rejected).
- Follow-up review recommendation: false (patched: high 0, medium 0, low 0).
- Verification:
  - `dotnet build src/Hexalith.Platform.Identity/Hexalith.Platform.Identity.csproj -c Release -p:TreatWarningsAsErrors=true` -- 0 warnings, 0 errors.
  - `dotnet build tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj -c Release -p:TreatWarningsAsErrors=true` -- 0 warnings, 0 errors.
  - `dotnet test --project tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj -c Release --no-build` -- 206 passed, 0 failed, 0 skipped (`106/106` in `P1ReceiptHttpAdapterTests`).
- Residual risks: none (changes left uncommitted per caller instructions for parent verification and commit).
