---
title: 'Implement seven highest-priority deferred-work items (L1805, L1943, L2171, L2174, L2177, L2189, L1733/L1829)'
type: bugfix
ticket: ''
created: '2026-12-14'
status: built
baseline_revision: '87d363ead21bfe1e76c140ab517ce464888f4682'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-platform/deferred-work.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Six actionable high-severity deferred-work defects and the next actionable ledger defect remain open across Custody (`L1805`), Secrets Authority (`L1943`), Protection (`L2171`, `L2174`, `L2177`, `L2189`), and Composition diagnostics (`L1733` / duplicate `L1829`), exposing unpin authorization bypasses, audit-envelope exhaustion blocking revocation, cross-tenant/identity/holder/TLS-pin gaps in erasure-root protection, and short PEM line leakage in native sidecar logs.

**Approach:** Implement each of the seven items fully in its own dedicated subagent, verify each item's build and targeted tests cleanly, mark the item done in `_bmad-output/initiative-platform/deferred-work.md`, and commit each item separately on `main` while leaving unrelated dirty files and submodules untouched. Record triage for skipped/already-fixed/blocked items encountered along the priority scan.

**Success signal:** All seven items build cleanly with `-p:TreatWarningsAsErrors=true`, pass all targeted tests (plus mutation/regression assertions), each has its own commit referencing its deferred-work line, and `deferred-work.md` accurately reflects completed and triaged items.

## Boundaries & Constraints

**Always:**
- Stage and commit only each item's own changed files plus `_bmad-output/initiative-platform/deferred-work.md` (leave pre-existing dirty `eng/staging-foundation/*`, `walkthrough-s414-stage1-successor/`, and `references/*` submodules untouched).
- Keep `src/` infrastructure-agnostic (never reference `infrastructure/Hexalith.Platform.Custody.Dapr` from `src/`).
- Build `infrastructure/Hexalith.Platform.Custody.Dapr.Tests` with an external `--artifacts-path` and `-p:NuGetLockFilePath='<external-dir>/locks/$(MSBuildProjectName).lock.json'` so committed `packages.lock.json` stays clean; execute the built DLL directly.
- Use xUnit v3 (`-- --filter-class` / `--filter-method`), Shouldly, and NSubstitute in C# tests; keep new C# types file-scoped and `sealed` or `record`.
- Preserve exact original audit receipts and idempotency/conflict semantics during `AuthorityRepository` rollover (never discard audit entries).

**Never:**
- Edit external submodules under `references/*` or hand-edit generated locks/declarations.
- Weaken existing security checks, delete unrelated dirty files, or leave temporary build/test artifacts inside the checkout.
- Add new `.csproj` files (closed inventory in `eng/test_current_catalog_view.py`).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| DW-L1805 | Custody `unpin` release revision exceeds attested `CurrentGuardRevision` | Signed `control` claim with `CurrentGuardRevision < e.Proof.ReleaseGuardRevision` (or `ReleaseGuardRevision <= 0`) | `StatementVerifier.Authorize` returns `false`; `SemanticProvider` rejects unpin and preserves active pin | Fail closed (`AuthorityUnavailableException`) |
| DW-L1943 | `AuthorityRepository` active envelope approaches/exceeds cap | Repeated `AdministerAsync` writes + subsequent revocation + replay of archived `OperationId` (same vs conflicting payload) | Older receipts roll into SHA-256-verified durable archive segment(s); `authority.json` stays bounded; revocation succeeds; archived `OperationId` replay returns exact original or throws `AuthorityConflictException` | Fail closed with `IOException` on missing/corrupt archive segment |
| DW-L2171 | `DaprErasureRootEvidenceJournal.VerifyTransitionAsync` receives cross-tenant proof | Permitted `ErasureRootPermissionEvidence` whose `TenantId` differs from the transition's tenant (or empty/missing tenant) | `VerifyTransitionAsync` returns `false` | Fail closed (`false`) |
| DW-L2174 | Erased source reads return mismatched identity/enrollment | `ResolveErasedStoredAsync` returns mismatched `owner`/`occurrence`/`keyReference`/invalid enrollment, or handler sees mismatched `owner.TenantId` / invalid enrollment, or `ReadErasedSnapshotSkeletonAsync` receives invalid inputs | Client rejects mismatched/invalid record and returns `null` / refuses operation | Fail closed (`null` / `false`) |
| DW-L2177 | Overlapping write unwraps in `ErasureRootOccurrenceKeyProvider.ResolveRootAsync` | Two concurrent `ResolveRootAsync(..., writing: true)` calls for the same occurrence | Distinct holder IDs (or losing unwrap completes/retires its custody holder before returning `null`) so no leaked/stranded holder remains | Zero & dispose buffers; retire any unneeded custody holder |
| DW-L2189 | Two `OpenBaoErasureRootStore` constructions on one async flow | First constructor fails after cert creation or two stores construct sequentially/concurrently on same async context | Neither store adopts or disposes the other's `X509Certificate2`; no static `AsyncLocal` handoff exists | Dispose owned `HttpClient` and `X509Certificate2` cleanly on constructor failure |
| DW-L1733 | Multiline PEM emitted across separate `LogLine` entries | `-----BEGIN ...-----` on line N, short base64 body (`<40` chars) on line N+1, `-----END ...-----` on line N+2, normal log on line N+3 (also unclosed PEM and concurrent sidecars) | Lines N..N+2 all redacted; line N+3 preserved; PEM state isolated per resource/stream | Unclosed PEM stays suppressed without leaking across resources |

</frozen-after-approval>

## Code Map

- `infrastructure/Hexalith.Platform.Custody.Dapr/StatementVerifier.cs` (L27–52), `SemanticProvider.cs` (L151–163), `infrastructure/Hexalith.Platform.Custody.Dapr.Tests/` -- L1805 unpin upper-bound authorization check and signed refusal test.
- `src/Hexalith.Platform.Secrets.Authority/AuthorityRepository.cs` (L18–165), `tests/Hexalith.Platform.Secrets.Authority.Tests/AuthorityRepositoryTests.cs` -- L1943 bounded audit rollover preserving exact original receipts and conflict/idempotency checks.
- `src/Hexalith.Platform.Protection/DaprErasureRootEvidenceJournal.cs` (L10–17), `ErasureRootTenantAuthority.cs` (L41–46), `tests/Hexalith.Platform.Protection.Tests/` -- L2171 tenant verification on protocol transition evidence.
- `src/Hexalith.Platform.Protection/DaprErasureRootOccurrenceSource.cs` (L14–30), `ErasureRootOccurrenceBindings.cs` (L33–34), `ErasureRootAuthorityOperationHandler.cs` (L114–124), `tests/Hexalith.Platform.Protection.Tests/` -- L2174 identity/enrollment verification on erased source reads.
- `src/Hexalith.Platform.Protection/ErasureRootOccurrenceKeyProvider.cs` (L49–70, L105–118), `tests/Hexalith.Platform.Protection.Tests/` -- L2177 overlapping write-unwrap holder isolation and cleanup.
- `src/Hexalith.Platform.Protection/OpenBaoErasureRootStore.cs` (L20–64, L102–144), `tests/Hexalith.Platform.Protection.Tests/` -- L2189 direct tuple/factory ownership of `X509Certificate2` replacing `AsyncLocal`.
- `src/Hexalith.Platform.Composition/PlatformDaprDiagnosticRedactor.cs` (L6–30), `PlatformDaprDiagnosticResource.cs` (L7–50), `tests/Hexalith.Platform.Composition.Tests/PlatformDaprDiagnosticsTests.cs` -- L1733/L1829 per-resource stateful multiline PEM redaction.
- `_bmad-output/initiative-platform/deferred-work.md` -- Mark completed items `status: done 2026-12-14` per commit and record triage for skipped/already-fixed/blocked items in a final docs commit.

## Tasks & Acceptance

**Execution:**
- [x] Item 1 (`L1805`): `infrastructure/Hexalith.Platform.Custody.Dapr/StatementVerifier.cs` & `infrastructure/Hexalith.Platform.Custody.Dapr.Tests/` -- enforce `facts.CurrentGuardRevision >= e.Proof.ReleaseGuardRevision` (and positive `ReleaseGuardRevision`) for `unpin`, add signed refusal tests, update `deferred-work.md`, commit separately.
- [x] Item 2 (`L1943`): `src/Hexalith.Platform.Secrets.Authority/AuthorityRepository.cs` & `tests/Hexalith.Platform.Secrets.Authority.Tests/AuthorityRepositoryTests.cs` -- implement durable SHA-256-verified audit archive rollover preserving all original receipts, idempotency, conflict checks, and revocation under high audit volume; update `deferred-work.md`, commit separately.
- [x] Item 3 (`L2171`): `src/Hexalith.Platform.Protection/DaprErasureRootEvidenceJournal.cs` & `tests/Hexalith.Platform.Protection.Tests/` -- validate `proof.TenantId` against the transition's tenant identity, add cross-tenant refusal tests, update `deferred-work.md`, commit separately.
- [x] Item 4 (`L2174`): `src/Hexalith.Platform.Protection/DaprErasureRootOccurrenceSource.cs`, `ErasureRootOccurrenceBindings.cs`, `ErasureRootAuthorityOperationHandler.cs` & `tests/Hexalith.Platform.Protection.Tests/` -- align erased source read checks with `ResolveAsync` (`owner`, `occurrence`, `keyReference`, `ValidEnrollment`, `owner.TenantId`), add refusal tests, update `deferred-work.md`, commit separately.
- [x] Item 5 (`L2177`): `src/Hexalith.Platform.Protection/ErasureRootOccurrenceKeyProvider.cs` & `tests/Hexalith.Platform.Protection.Tests/` -- prevent overlapping write unwraps from colliding on one holder id or stranding an uncompleted custody holder, add concurrency regression tests, update `deferred-work.md`, commit separately.
- [x] Item 6 (`L2189`): `src/Hexalith.Platform.Protection/OpenBaoErasureRootStore.cs` & `tests/Hexalith.Platform.Protection.Tests/` -- remove `PendingPinnedCertificate` `AsyncLocal` via private `(HttpClient, X509Certificate2)` factory + private ctor, add async-flow isolation tests, update `deferred-work.md`, commit separately.
- [x] Item 7 (`L1733` / `L1829`): `src/Hexalith.Platform.Composition/PlatformDaprDiagnosticRedactor.cs`, `PlatformDaprDiagnosticResource.cs` & `tests/Hexalith.Platform.Composition.Tests/PlatformDaprDiagnosticsTests.cs` -- track per-resource PEM block state across successive `LogLine` entries so short PEM body lines are redacted until matching end marker, add multiline & cross-resource tests, update `deferred-work.md` (marking both L1733 and duplicate L1829 done), commit separately.
- [x] Triage commit: `_bmad-output/initiative-platform/deferred-work.md` -- record triage status (`superseded` / `triage: skipped`) for already-fixed/external/blocked items encountered in priority order (`L1951`, `L1967`, `L2058`, `L2159`, `L2162`, `L2165`, `L2186`, `L2472`, `L2551`, `L1725`/`L1763`/`L1791`/`L1795`, `L1729`), commit separately.

**Acceptance Criteria:**
- AC-1: WHEN each of the seven items is implemented by its own subagent, its targeted build (`-p:TreatWarningsAsErrors=true`) and test suite shall pass with zero warnings and zero skipped/failed tests.
- AC-2: WHEN each item completes, it shall be committed separately with a message referencing its deferred-work ledger line, touching only its own files and `_bmad-output/initiative-platform/deferred-work.md`.
- AC-3: WHEN all seven items finish, the pre-existing dirty files and `references/*` submodule states shall remain untouched and no temporary artifacts shall remain inside the repository.

## Implementation Notes

- Implemented all 7 items sequentially via dedicated subagents, verified each build and test suite in `Release` with `-p:TreatWarningsAsErrors=true`, and committed each item separately (`453d15fc`, `6a1dc131`, `407efe61`, `61d7564a`, `e34129ae`, `e234d45c`, `cc6f4108`) plus deferred-work triage (`8a3ab217`).
- Ran `quick` review pass over the full diff; all 5 medium findings were patched by re-engaging their original implementation subagents (`efdf7ee5`, `a9dde44b`, `c4a56960`, `d33395b0`) and re-verified cleanly across all four test suites (`Custody.Dapr.Tests` 34/34, `Secrets.Authority.Tests` 103/103, `Protection.Tests` 679/679 non-skipped + 8 pre-existing harness skips, `PlatformDaprDiagnosticsTests` 15/15).

## Plan Change Log

## Review Triage Log

### Review Pass 1 (`quick`) — counts: high=0, medium=5, low=0, false=0, maybe-false=0

| # | Finding | Verdict | Route | Evidence |
|---|---------|---------|-------|----------|
| 1 | `src/Hexalith.Platform.Protection/ErasureRootOccurrenceKeyProvider.cs` (L97–127) — `TrackOrRetireAsync` inserts into `_untrackedDisposedHolders` before `CompletionDiagnostics.Track(owned)` and `TryCompleteUntrackedHolderAsync` does not clear `CompletionDiagnostics` when `owned` was already removed concurrently | `medium` | `patch` | Confirmed in `ErasureRootOccurrenceKeyProvider.cs` L101–127 and `ErasureRootCompletionDiagnostics.cs` L6–18: a concurrent `CompleteDisposedUsesAsync` removal between L101 and L102 causes L102 to re-insert `owned` into `_pending` with no cleanup if `CompleteHolderAsync` later returns `false` or throws. |
| 2 | `src/Hexalith.Platform.Protection/ErasureRootOccurrenceKeyProvider.cs` (L165–199) — `CompleteDisposedUsesAsync` calls `CompletionDiagnostics.Track` after a non-atomic membership check and has no `OperationCanceledException` cleanup if the holder was concurrently removed | `medium` | `patch` | Confirmed in `ErasureRootOccurrenceKeyProvider.cs` L168–198 and `ErasureRootCustody.cs` L285: if another drainer removes the holder before `Track`, a canceled `CompleteHolderAsync` unwinds leaving the already-completed holder stuck in `CompletionDiagnostics._pending`. |
| 3 | `src/Hexalith.Platform.Secrets.Authority/AuthorityRepository.cs` (L217–262) — Inline `AuditArchiveDescriptor[]` inside `authority.json` grows linearly with archive count and can eventually exceed `_rolloverThresholdBytes` / `MaximumStateBytes` | `medium` | `patch` | Confirmed in `AuthorityRepository.cs` L217–262: storing every `AuditArchiveDescriptor` inline in `Envelope` allows `authority.json` to grow unboundedly across many rollovers; chaining segments via a single O(1) `AuditArchiveHead` pointer inside `Envelope` (each segment referencing its predecessor's filename and SHA-256) eliminates envelope growth completely. |
| 4 | `src/Hexalith.Platform.Composition/PlatformDaprDiagnosticRedactor.cs` (L19–27) & `PlatformDaprDiagnosticResource.cs` (L16, L55–66) — Boolean `inPemBlock` closes PEM suppression on any `-----END <other>-----` marker instead of the matching label | `medium` | `patch` | Confirmed in `PlatformDaprDiagnosticRedactor.cs` L21–26: any `END` marker clears `inPemBlock` regardless of label, allowing a mismatched `-----END ...-----` inside `-----BEGIN PRIVATE KEY-----` to expose subsequent short body lines. |
| 5 | `src/Hexalith.Platform.Protection/ErasureRootOccurrenceBindings.cs` (L216–220) — `ValidSnapshotSkeleton` sets `PropertyNameCaseInsensitive = true`, accepting camelCase skeletons that `WholeSnapshotReplayMetadata.Materialize` rejects with `PayloadProtectionFormatException` | `medium` | `patch` | Confirmed in `ErasureRootOccurrenceBindings.cs` L216–220 vs `WholeSnapshotReplayMetadata.cs` L30: `WholeSnapshotReplayMetadata` uses case-sensitive PascalCase JSON deserialization; removing `PropertyNameCaseInsensitive = true` aligns client-side refusal with the consumer. |

## Design Notes

- **L1943 rollover design:** Keep `AuthorityState` public schema unchanged. Persist an internal archive index inside the private `Envelope` (defaulting to empty when absent for full backward compatibility with existing `authority.json` files). When serialized `authority.json` would exceed an internal rollover threshold (configurable via internal constructor for fast unit testing, defaulting below `MaximumStateBytes`), flush older receipts into an immutable `audit-archive-<seq>.json` file (written via temp file + `WriteThrough` + `Flush(true)` + atomic move + `FlushDirectory()`, with SHA-256 + sequence + count recorded in `Envelope`). `AdministerAsync` checks both active `state.Audit` and verified archive segments for `OperationId` idempotency/conflict; `ReadAsync` returns complete verified receipts or keeps `AuthorityState.Audit` coherent with all retained receipts (respecting existing `ReadAsync().Audit` callers).
- **L2189 CA-pin ownership:** Replace `PendingPinnedCertificate` (`AsyncLocal`) with a private factory returning `(HttpClient Client, X509Certificate2 PinnedCa)` chained into a private constructor so ownership is passed strictly by value on the call stack.

## Verification

**Commands:**
- Custody (Item 1): `dotnet build -c Release -p:TreatWarningsAsErrors=true --artifacts-path /tmp/dw1805-custody-artifacts -p:NuGetLockFilePath='/tmp/dw1805-custody-artifacts/locks/$(MSBuildProjectName).lock.json' infrastructure/Hexalith.Platform.Custody.Dapr.Tests/Hexalith.Platform.Custody.Dapr.Tests.csproj && dotnet /tmp/dw1805-custody-artifacts/bin/Hexalith.Platform.Custody.Dapr.Tests/release/Hexalith.Platform.Custody.Dapr.Tests.dll` -- expected: 0 warnings, `failed=0`.
- Secrets Authority (Item 2): `dotnet test -c Release -p:TreatWarningsAsErrors=true --project tests/Hexalith.Platform.Secrets.Authority.Tests/Hexalith.Platform.Secrets.Authority.Tests.csproj` -- expected: all tests pass, 0 warnings.
- Protection (Items 3–6): `dotnet test -c Release -p:TreatWarningsAsErrors=true --project tests/Hexalith.Platform.Protection.Tests/Hexalith.Platform.Protection.Tests.csproj` -- expected: all tests pass, 0 warnings.
- Composition (Item 7): `dotnet test -c Release -p:TreatWarningsAsErrors=true --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-class Hexalith.Platform.Composition.Tests.PlatformDaprDiagnosticsTests` -- expected: all tests pass, 0 warnings.
