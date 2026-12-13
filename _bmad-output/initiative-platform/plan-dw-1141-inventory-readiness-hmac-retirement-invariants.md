---
title: 'Enforce PlatformHmacKeySnapshot HMAC retirement invariants across inventory readiness, authority mapping, and custody binding'
type: fix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: '6a600142f83b5dd1a0023d5cbac3e552bc17136b'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran:
  - quick
review_loop_iteration: 0
context:
  - _bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Deferred-work ledger item L1141 (`R5-B3`) records a lifecycle-validation mismatch between inventory readiness/mapping and custody key snapshots:
- `CurrentInventoryAuthority.Map` accepted `Active` metadata with a non-null `retiredAt` and `Retained` metadata with `retiredAt < notBefore` (or `retiredAt >= verifyUntil`), whereas `PlatformHmacKeySnapshot` rejects both with `ArgumentException`. Because `InventoryReadiness.ReadyAsync` calls `CurrentInventoryAuthority.ResolveAsync`, `/ready` could report `Bound` (`200`) for keys that custody key resolution subsequently rejects.
- Sibling validation boundaries had the same partial gap: `DaprPlatformHmacKeyProvider.Check` did not reject `Active` with non-null `RetiredAt` or `Retained` with `RetiredAt < NotBefore` / `RetiredAt >= VerifyUntil` prior to calling `DaprClient.GetSecretAsync`; `DaprHmacAuthorityAdapter.Inventory` did not enforce `PlatformHmacKeyMetadata` structural/retirement invariants; and `CustodyBinding.ReadyAsync` did not check `Metadata.RetiredAt is null` (or `Metadata.IsValid`) on `Active` proofs.

**Approach:** Extract the exact structural and retirement invariant predicate from `PlatformHmacKeySnapshot` into `PlatformHmacKeyMetadata.IsValid` as a single source of truth (`!string.IsNullOrWhiteSpace(Version) && Enum.IsDefined(State) && VerifyUntil > NotBefore && (State != Active || RetiredAt is null) && (State != Retained || (RetiredAt is not null && RetiredAt >= NotBefore && RetiredAt < VerifyUntil))`). Reuse `PlatformHmacKeyMetadata.IsValid` in `PlatformHmacKeySnapshot`, `DaprPlatformHmacKeyProvider.Check`, `CurrentInventoryAuthority.Map`, `InventoryReadiness.CheckAsync`, `DaprHmacAuthorityAdapter.Inventory`, and `CustodyBinding.ReadyAsync`, while preserving `Revoked` proof propagation in `DaprHmacAuthorityAdapter` so `DaprPlatformHmacKeyProvider` continues returning `CustodyStatus.RevokedKey`. Add deterministic offline tests covering `CurrentInventoryAuthority.ResolveAsync`, `InventoryReadiness.ReadyAsync`, HTTP `/ready`, `DaprPlatformHmacKeyProvider.ResolveAsync`, `DaprHmacAuthorityAdapter.ResolveAsync`, and `CustodyBinding.ReadyAsync`, then mark L1141 done in `_bmad-output/initiative-platform/deferred-work.md`.

**Success signal:** All four affected test projects (`Secrets.Inventory.Tests`, `Secrets.Custody.Tests`, `Custody.Tests`, `Secrets.Runtime.Tests`) build with `-p:TreatWarningsAsErrors=true` and pass with zero failures, zero errors, and zero skips, proving exact parity with `PlatformHmacKeySnapshot` across readiness and key resolution.

## Boundaries & Constraints

**Always:**
- Preserve exact `PlatformHmacKeySnapshot` and `PlatformKeyResolution.CheckLifecycle` boundary semantics: `NotBefore <= now < VerifyUntil`, `VerifyUntil > NotBefore`, `Active => RetiredAt is null`, `Retained => RetiredAt is not null && NotBefore <= RetiredAt < VerifyUntil && RetiredAt <= now` (allowing inclusive `RetiredAt == NotBefore` and `RetiredAt == now`, rejecting `RetiredAt == VerifyUntil`).
- Keep `DaprHmacAuthorityAdapter` returning valid `Revoked` proofs so `DaprPlatformHmacKeyProvider.Check` surfaces `CustodyStatus.RevokedKey` without reading Dapr secrets.
- Keep `CurrentInventoryAuthority.Map` validating only the selected candidate mapping so preserved expired historical mappings do not block a valid successor.
- Keep zero warnings under `-p:TreatWarningsAsErrors=true` (including XML documentation on `PlatformHmacKeyMetadata.IsValid`).

**Never:**
- Never add a new `.csproj` or alter test classes tracked in `eng/tuple-ci-{current,base,extension}-suites.json`.
- Never allow `DaprPlatformHmacKeyProvider` to invoke `DaprClient.GetSecretAsync` when authority metadata violates retirement invariants.
- Never modify unrelated deferred-work entries or unrelated files.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| T-01 | `Active` key with non-null `retiredAt` (at `notBefore`, before `now`, at `now`, at `verifyUntil`, or invalid string) | Provider metadata / proof with `state: Active` and non-null `retiredAt` | `CurrentInventoryAuthority.ResolveAsync` returns `null` (both `version: null` and explicit version); `InventoryReadiness.ReadyAsync` returns `false`; HTTP `/ready` returns `503`; `PlatformHmacKeySnapshot` throws `ArgumentException` | Fail-closed parity across readiness and snapshot |
| T-02 | `Retained` key with missing, `null`, `< notBefore`, `== verifyUntil`, `> verifyUntil`, or `> now` `retiredAt`, or `verifyUntil <= notBefore` | Explicit-version query against `CurrentInventoryAuthority`, `DaprHmacAuthorityAdapter`, and `DaprPlatformHmacKeyProvider` | Authority and adapter return `null`; `DaprPlatformHmacKeyProvider` denies with zero Dapr secret calls; `PlatformHmacKeySnapshot` throws `ArgumentException` for every structural violation | Rejects before secret retrieval |
| T-03 | `Retained` key at valid boundaries (`retiredAt == notBefore`, `notBefore < retiredAt < now`, `retiredAt == now`) | Explicit-version query with `notBefore <= retiredAt <= now < verifyUntil` | Accepted by `CurrentInventoryAuthority`, `DaprHmacAuthorityAdapter`, and `PlatformHmacKeySnapshot` | Exact inclusive/exclusive boundary parity |
| T-04 | `CustodyBinding.ReadyAsync` with `Active` proof carrying non-null `RetiredAt` | Authority returns `Active` proof with `RetiredAt != null` | `CustodyBinding.ReadyAsync` returns `false` | Matches `PlatformHmacKeyMetadata.IsValid` |

</frozen-after-approval>

## Code Map

- `src/Hexalith.Platform.Custody/PlatformHmacKeyMetadata.cs` -- Add `public bool IsValid` encoding the exact structural and retirement invariants from `PlatformHmacKeySnapshot`.
- `src/Hexalith.Platform.Custody/PlatformHmacKeySnapshot.cs` -- Delegate metadata structural and retirement validation to `metadata.IsValid`.
- `src/Hexalith.Platform.Custody/DaprPlatformHmacBinding.cs` -- Enforce `proof.Metadata is not null`, `DaprPlatformHmacOptions.Reference(proof.Metadata.Version)`, and `proof.Metadata.IsValid` in `DaprPlatformHmacKeyProvider.Check` before reading Dapr secrets.
- `src/Hexalith.Platform.Secrets.Inventory/CurrentInventoryAuthority.cs` -- Construct `PlatformHmacKeyMetadata` and enforce `!scope.IsValid || !keyMetadata.IsValid` (plus `requestedVersion is null && state != Active` and `Retained && retiredAt > now`) in `Map`; re-verify final temporal bounds against one consistent `finalNow` instant in `ResolveAsync`.
- `src/Hexalith.Platform.Secrets.Inventory/InventoryReadiness.cs` -- Explicitly assert `proof.Metadata is not null && proof.Metadata.IsValid && proof.Metadata.State == PlatformHmacKeyState.Active` on every resolved readiness proof.
- `src/Hexalith.Platform.Secrets.Runtime/DaprHmacAuthorityAdapter.cs` -- Enforce `metadata.IsValid` and `Retained => retiredAt <= now` in `Inventory(...)` while continuing to pass valid `Revoked` proofs through to `DaprPlatformHmacKeyProvider`.
- `src/Hexalith.Platform.Secrets.Custody/CustodyBinding.cs` -- Enforce `proof.Metadata is not null && proof.Metadata.IsValid` in `ReadyAsync`.
- Tests:
  - `tests/Hexalith.Platform.Secrets.Inventory.Tests/InventoryBoundaryTests.cs` (T-01..T-03 with direct `PlatformHmacKeySnapshot` parity assertions)
  - `tests/Hexalith.Platform.Secrets.Inventory.Tests/InventoryHttpFixture.cs` & `InventoryHttpTests.cs` (T-01 HTTP `/ready` `503`)
  - `tests/Hexalith.Platform.Custody.Tests/DaprPlatformHmacBindingTests.cs` (T-01..T-02 pre-Dapr refusal with 0 secret calls)
  - `tests/Hexalith.Platform.Secrets.Runtime.Tests/SecretsRuntimeAdapterTests.cs` (T-01..T-03 adapter retirement/window parity)
  - `tests/Hexalith.Platform.Secrets.Custody.Tests/CustodyTests.cs` (T-04 `CustodyBinding.ReadyAsync` refusal)
- `_bmad-output/initiative-platform/deferred-work.md` (L1141) -- Mark entry done with concise resolution.

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Custody/PlatformHmacKeyMetadata.cs`, `PlatformHmacKeySnapshot.cs`, `DaprPlatformHmacBinding.cs` -- Centralize structural/retirement invariants in `PlatformHmacKeyMetadata.IsValid` and enforce them before Dapr secret reads.
- [x] `src/Hexalith.Platform.Secrets.Inventory/CurrentInventoryAuthority.cs` & `InventoryReadiness.cs` -- Enforce `PlatformHmacKeyMetadata.IsValid` and full temporal/retirement parity in mapping, resolution, and readiness.
- [x] `src/Hexalith.Platform.Secrets.Runtime/DaprHmacAuthorityAdapter.cs` & `src/Hexalith.Platform.Secrets.Custody/CustodyBinding.cs` -- Enforce `PlatformHmacKeyMetadata.IsValid` and `Retained` retirement bounds across runtime adapter and custody readiness.
- [x] Add offline unit and HTTP readiness tests across `InventoryBoundaryTests`, `InventoryHttpTests`/`InventoryHttpFixture`, `DaprPlatformHmacBindingTests`, `SecretsRuntimeAdapterTests`, and `CustodyTests`.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- Mark L1141 `status: done 2026-12-13` with concise `resolution:`.

**Acceptance Criteria:**
- WHEN `dotnet test --project tests/Hexalith.Platform.Secrets.Inventory.Tests/Hexalith.Platform.Secrets.Inventory.Tests.csproj -p:TreatWarningsAsErrors=true` runs, all 88 tests pass with 0 failures, 0 skipped, 0 warnings.
- WHEN `dotnet test --project tests/Hexalith.Platform.Secrets.Custody.Tests/Hexalith.Platform.Secrets.Custody.Tests.csproj -p:TreatWarningsAsErrors=true` runs, all 92 tests pass with 0 failures, 0 skipped, 0 warnings.
- WHEN `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -p:TreatWarningsAsErrors=true` runs, all 921 tests pass with 0 failures, 0 skipped, 0 warnings.
- WHEN `dotnet build tests/Hexalith.Platform.Secrets.Runtime.Tests/Hexalith.Platform.Secrets.Runtime.Tests.csproj -p:TreatWarningsAsErrors=true` and `dotnet tests/Hexalith.Platform.Secrets.Runtime.Tests/bin/Debug/net11.0/Hexalith.Platform.Secrets.Runtime.Tests.dll -maxthreads 2` run, all 886 tests pass with 0 errors, 0 failures, 0 skipped, 0 warnings.

## Implementation Notes

- Centralizing the snapshot invariant predicate in `PlatformHmacKeyMetadata.IsValid` prevents future drift between `PlatformHmacKeySnapshot`, `DaprPlatformHmacKeyProvider`, `CurrentInventoryAuthority`, `InventoryReadiness`, `DaprHmacAuthorityAdapter`, and `CustodyBinding`.
- Confirmed none of the modified test classes are tracked in `eng/tuple-ci-{current,base,extension}-suites.json`.

## Plan Change Log

## Review Triage Log

### Pass 1 (`quick`, 2026-12-13)
Counts: high=0, medium=0, low=0, false=0, maybe-false=0

- Audited `git diff src/` across all 7 modified source files: verified exact logical equivalence between `PlatformHmacKeyMetadata.IsValid` and the prior `PlatformHmacKeySnapshot` constructor guard, verified `Revoked` proofs still flow through `DaprHmacAuthorityAdapter` to `DaprPlatformHmacKeyProvider` (`CustodyStatus.RevokedKey`), verified `DaprPlatformHmacKeyProvider.Check` rejects invalid retirement metadata before calling `DaprClient.GetSecretAsync`, and verified inclusive/exclusive boundary parity (`retiredAt == notBefore`, `retiredAt == now`, `retiredAt == verifyUntil`).

## Verification

**Commands:**
- `dotnet test --project tests/Hexalith.Platform.Secrets.Inventory.Tests/Hexalith.Platform.Secrets.Inventory.Tests.csproj -p:TreatWarningsAsErrors=true` -- 88 passed, 0 failed, 0 skipped.
- `dotnet test --project tests/Hexalith.Platform.Secrets.Custody.Tests/Hexalith.Platform.Secrets.Custody.Tests.csproj -p:TreatWarningsAsErrors=true` -- 92 passed, 0 failed, 0 skipped.
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -p:TreatWarningsAsErrors=true` -- 921 passed, 0 failed, 0 skipped.
- `dotnet build tests/Hexalith.Platform.Secrets.Runtime.Tests/Hexalith.Platform.Secrets.Runtime.Tests.csproj -p:TreatWarningsAsErrors=true && dotnet tests/Hexalith.Platform.Secrets.Runtime.Tests/bin/Debug/net11.0/Hexalith.Platform.Secrets.Runtime.Tests.dll -maxthreads 2` -- 0 warnings, 886 passed, 0 errors, 0 failed, 0 skipped.
