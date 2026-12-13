---
title: 'Enforce configured CallTimeout budget and cancellation propagation across HMAC current-trust, inventory, and custody adapters'
type: fix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: 'c6bee55ad3be9a8f55b364bffe8f074c919f8b7e'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran:
  - quick
review_loop_iteration: 0
context:
  - _bmad-output/implementation-artifacts/spec-ext-secrets-1-isolated-provider-inventory-installation.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Deferred-work ledger item L1124 (`OB10` / `RB8`) records that preexisting inventory/current-trust reads hardcode a 30-second server budget rather than respecting shorter configured `CallTimeout` values, and that shorter source cancellation must be enforced across the custody/runtime adapters before enabling a shorter-budget authority. Specifically:
- `DaprHmacCurrentTrust.ReadAsync` hardcoded `budget.CancelAfter(TimeSpan.FromSeconds(30))`, omitted `CallTimeout` validation (`(0, 30s]`), and called synchronous `DaprHmacAuthorityAdapter.GetCurrentProfile(profileReference)` which passed `CancellationToken.None` to `_session.CallAsync`.
- `IDaprPlatformHmacAuthority` only exposed synchronous `GetCurrentProfile(string)`, preventing `DaprPlatformSigningProfileProvider`, `DaprPlatformHmacKeyProvider`, `CurrentInventoryAuthority`, `InventoryHttp` (`/query-profile`), and `CustodyBinding` from propagating shorter timeout or caller cancellation into profile reads.
- `CustodyBinding.ReadyAsync` also hardcoded `budget.CancelAfter(TimeSpan.FromSeconds(30))` without validating `runtime.CallTimeout`.
- `SecretsDaprSession.CallCoreAsync` did not bind its timer to the injected `TimeProvider`, did not observe late faults on timed-out calls, and did not suppress proof return if the budget expired concurrently with parsing.

**Approach:** Enforce validated `(0, 30s]` `CallTimeout` budgets and end-to-end `CancellationToken` propagation across `DaprHmacCurrentTrust`, `CurrentInventoryAuthority`, `InventoryHttp`, `DaprHmacAuthorityAdapter`, `SecretsDaprSession`, `IDaprPlatformHmacAuthority` (backwards-compatible default async method), `DaprPlatformSigningProfileProvider`, `DaprPlatformHmacKeyProvider`, and `CustodyBinding`, ensuring post-deadline material/proof suppression and clean `CancellationTokenSource`/key disposal on every path. Add fast, deterministic, offline unit tests across all four affected test projects, then mark L1124 done in `_bmad-output/initiative-platform/deferred-work.md`.

**Success signal:** All four affected test projects (`Secrets.Inventory.Tests`, `Custody.Tests`, `Secrets.Custody.Tests`, `Secrets.Runtime.Tests`) build with `-p:TreatWarningsAsErrors=true` and pass with zero failures and zero skips, proving shorter `CallTimeout` cancellation, invalid/out-of-range `CallTimeout` fail-closed refusal, caller cancellation propagation, and post-deadline material/proof suppression.

## Boundaries & Constraints

**Always:**
- Preserve the existing EXT-SECRETS-1 timeout invariant: `CallTimeout` must be non-null, `> TimeSpan.Zero`, and `<= TimeSpan.FromSeconds(30)`; any unset, non-positive, or `> 30s` value fails closed without issuing remote calls.
- Keep `IDaprPlatformHmacAuthority` backwards-compatible via a default interface implementation for `GetCurrentProfileAsync(string, CancellationToken)`.
- Ensure every `CancellationTokenSource`, Dapr secret response dictionary, and `PlatformHmacKeySnapshot` is properly canceled/cleared/disposed on timeout, exception, and post-deadline races.
- Keep all new unit tests deterministic, offline, millisecond-scale, and inside existing test classes tracked by `eng/verify-ext-secrets-1.ps1`.

**Never:**
- Never weaken proof freshness windows (`<= 30s`), revocation checks, or secret-byte clearing/zeroing invariants.
- Never add a new `.csproj` or touch `eng/ext-secrets-1/local-transport/` or unrelated deferred-work entries.
- Never break XML documentation generation (`0 Warning(s)` with `-p:TreatWarningsAsErrors=true`).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| T-01 | `DaprHmacCurrentTrust.ReadAsync` invalid `CallTimeout` | `CallTimeout` is `null`, `0`, `-1ms`, or `31s` | Returns `null` immediately with zero invoker calls | Fails closed without starting budget or invoking transport |
| T-02 | `DaprHmacCurrentTrust.ReadAsync` inclusive upper bound | `CallTimeout = 30s`, valid profile & revocation proofs | Returns `CurrentHmacTrust` bound to `ExpectedProfile` | Normal success |
| T-03 | `DaprHmacCurrentTrust.ReadAsync` shorter `CallTimeout` | `CallTimeout = 100ms`, hanging `query-profile` or hanging `query-hmac-revocation` (even releasing valid proof late) | Returns `null` well under 5s, cancels observed invoker token, suppresses late proof | Budget timeout caught and mapped to `null`; late faults observed |
| T-04 | `DaprHmacCurrentTrust.ReadAsync` caller cancellation | `CallTimeout = 30s`, pre-canceled or mid-`query-profile` canceled caller token | Throws `OperationCanceledException`; cancels underlying `query-profile` invoker token | Caller cancellation propagates; `timer.Cancel()` runs before disposal |
| T-05 | `CurrentInventoryAuthority.GetCurrentProfileAsync` & `DaprHmacAuthorityAdapter.GetCurrentProfileAsync` | Out-of-range timeout, shorter `100ms` timeout, or mid-call caller cancellation with `30s` timeout | Fails closed on invalid timeout; cancels underlying trust/invoker token on shorter timeout (`null`) or caller cancel (`OperationCanceledException`) | Matches `ResolveAsync` semantics |
| T-06 | `DaprPlatformSigningProfileProvider` & `DaprPlatformHmacKeyProvider` profile/key timeout & late material | `CallTimeout = 100ms` hanging pre-fetch or post-fetch `GetCurrentProfileAsync`, or `30s` timeout with caller cancellation | Cancels authority profile token; clears Dapr secret dictionary; returns `Unavailable` with `Key == null` (or throws `OperationCanceledException` on caller cancel); suppresses late key release | `timer.Cancel()`, `DisposeLateAsync`, and in-worker post-deadline `key.Dispose()` guard against material leakage |
| T-07 | `CustodyBinding.ReadyAsync` invalid/shorter `CallTimeout` & caller cancel | `CallTimeout` invalid (`null`/`0`/`-1ms`/`31s`), `100ms` hanging profile/resolve, or `30s` caller cancel | Fails closed (`false`, 0 calls) on invalid timeout; cancels authority token on shorter timeout (`false`) or caller cancel (`OperationCanceledException`) | Matches `InventoryReadiness` fail-closed invariant |

</frozen-after-approval>

## Code Map

- `src/Hexalith.Platform.Custody/DaprPlatformHmacBinding.cs` -- Add default `IDaprPlatformHmacAuthority.GetCurrentProfileAsync(string, CancellationToken)`; update `DaprPlatformSigningProfileProvider.GetCurrent()` to bind a `clock`-backed `CancellationTokenSource(options.CallTimeout, clock)` and check `!budget.IsCancellationRequested`; update `DaprPlatformHmacKeyProvider` to pass `deadline.Token` into both `GetCurrentProfileAsync` calls, use `clock`-backed `timer`, cancel `timer` on catch, and dispose `PlatformHmacKeySnapshot` if `token.IsCancellationRequested` inside `ResolveCoreAsync`.
- `src/Hexalith.Platform.Secrets.Runtime/DaprHmacAuthorityAdapter.cs` -- Implement `public ValueTask<PlatformSigningProfile?> GetCurrentProfileAsync(string profileReference, CancellationToken cancellationToken = default)` forwarding `cancellationToken` into `_session.CallAsync`; delegate synchronous `GetCurrentProfile` to it.
- `src/Hexalith.Platform.Secrets.Runtime/SecretsDapr.cs` -- Bind `SecretsDaprSession.CallCoreAsync` timeout timer to `Clock`, observe late faults on `call`, suppress proof return when `budget.IsCancellationRequested`, and cancel `timer` in catch blocks.
- `src/Hexalith.Platform.Secrets.Inventory/DaprHmacCurrentTrust.cs` -- Validate `configuration.CallTimeout` in `(0, 30s]` via `TryGetCallTimeout`, enforce `timeout` via `clock`-backed `timer` linked to caller `cancellationToken`, call `profileReader.GetCurrentProfileAsync(profileReference, budget.Token)` and `invoker.InvokeAsync` through `WaitObservedAsync`, and suppress post-deadline returns.
- `src/Hexalith.Platform.Secrets.Inventory/CurrentInventoryAuthority.cs` & `InventoryHttp.cs` -- Implement `GetCurrentProfileAsync`, check `!budget.IsCancellationRequested` before returning profile/inventory, bind `ResolveAsync` timer to `clock`, cancel `timer` in catch blocks, and pass request `CancellationToken` in `/query-profile`.
- `src/Hexalith.Platform.Secrets.Custody/CustodyBinding.cs` -- Validate `runtime.CallTimeout` in `(0, 30s]`, replace hardcoded 30s budget with validated `timeout`, propagate `budget.Token` into `authority.GetCurrentProfileAsync`, observe late faults via `WaitObservedAsync`, and suppress post-deadline `true`.
- Tests:
  - `tests/Hexalith.Platform.Secrets.Inventory.Tests/IndependentHmacTrustTests.cs` (T-01..T-04)
  - `tests/Hexalith.Platform.Secrets.Inventory.Tests/InventoryAuthorityTests.cs` (T-05)
  - `tests/Hexalith.Platform.Secrets.Runtime.Tests/SecretsRuntimeAdapterTests.cs` (T-05)
  - `tests/Hexalith.Platform.Custody.Tests/DaprPlatformHmacBindingTests.cs` (T-06)
  - `tests/Hexalith.Platform.Secrets.Custody.Tests/CustodyTests.cs` & `PermittedReferencesStartupTests.cs` (T-07 + explicit `CallTimeout` in startup test fixture)
- `_bmad-output/initiative-platform/deferred-work.md` (L1124) -- Mark L1124 `status: done 2026-12-13` with concise resolution.

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Custody/DaprPlatformHmacBinding.cs` -- Propagate cancellation into `IDaprPlatformHmacAuthority.GetCurrentProfileAsync` and harden `DaprPlatformSigningProfileProvider` / `DaprPlatformHmacKeyProvider` deadline timers and post-deadline material suppression.
- [x] `src/Hexalith.Platform.Secrets.Runtime/DaprHmacAuthorityAdapter.cs` & `SecretsDapr.cs` -- Expose cancellation-aware `GetCurrentProfileAsync` and harden `SecretsDaprSession` timer, fault observation, and post-deadline proof suppression.
- [x] `src/Hexalith.Platform.Secrets.Inventory/DaprHmacCurrentTrust.cs`, `CurrentInventoryAuthority.cs`, `InventoryHttp.cs` -- Replace hardcoded 30s budget in `DaprHmacCurrentTrust` with validated `CallTimeout`, propagate cancellation into profile and revocation reads, and wire `/query-profile` to `GetCurrentProfileAsync`.
- [x] `src/Hexalith.Platform.Secrets.Custody/CustodyBinding.cs` -- Replace hardcoded 30s budget in `ReadyAsync` with validated `runtime.CallTimeout` and propagate cancellation into `GetCurrentProfileAsync` and `ResolveAsync`.
- [x] Add offline unit tests across `IndependentHmacTrustTests`, `InventoryAuthorityTests`, `SecretsRuntimeAdapterTests`, `DaprPlatformHmacBindingTests`, and `CustodyTests`, and supply explicit `CallTimeout` in `PermittedReferencesStartupTests`.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- Mark L1124 `status: done 2026-12-13` with concise `resolution:`.

**Acceptance Criteria:**
- WHEN `dotnet test --project tests/Hexalith.Platform.Secrets.Inventory.Tests/Hexalith.Platform.Secrets.Inventory.Tests.csproj -p:TreatWarningsAsErrors=true` runs, all 70 tests pass with 0 failures, 0 skipped, 0 warnings.
- WHEN `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -p:TreatWarningsAsErrors=true` runs, all 915 tests pass with 0 failures, 0 skipped, 0 warnings.
- WHEN `dotnet test --project tests/Hexalith.Platform.Secrets.Custody.Tests/Hexalith.Platform.Secrets.Custody.Tests.csproj -p:TreatWarningsAsErrors=true` runs, all 91 tests pass with 0 failures, 0 skipped, 0 warnings.
- WHEN `dotnet tests/Hexalith.Platform.Secrets.Runtime.Tests/bin/Debug/net11.0/Hexalith.Platform.Secrets.Runtime.Tests.dll -maxthreads 2` runs, all 877 tests pass with 0 failures, 0 errors, 0 skipped.

## Implementation Notes

- Fixed `CS9124` caught by `-p:TreatWarningsAsErrors=true` in `SecretsDaprSession.CallCoreAsync` by using the `Clock` property rather than capturing primary constructor parameter `clock`.
- Updated `PermittedReferencesStartupTests.StartupSnapshotDrivesExactPermissionsAndCurrentMetadataReadiness` to specify `CallTimeout = TimeSpan.FromSeconds(5)` now that `CustodyBinding.ReadyAsync` enforces the same fail-closed `(0, 30s]` `CallTimeout` validation as `InventoryReadiness`, `CurrentInventoryAuthority`, and `AddExplicitHmac`.
- Verified all four affected test projects pass cleanly with zero warnings, zero failures, and zero skips; confirmed none of the edited test classes are tracked by `eng/tuple-ci-{current,base,extension}-suites.json`.

## Plan Change Log

## Review Triage Log

### Pass 1 (`quick`, 2026-12-13)
Counts: high=0, medium=0, low=0, false=0, maybe-false=0

- Audited `git diff src/` across all 7 modified source files: verified `CancellationTokenSource` disposal and pre-disposal `timer.Cancel()` on every exception/timeout branch, Dapr response dictionary clearing and `CryptographicOperations.ZeroMemory` + `PlatformHmacKeySnapshot.Dispose()` on post-deadline races, and zero unintended modifications.

## Verification

**Commands:**
- `dotnet test --project tests/Hexalith.Platform.Secrets.Inventory.Tests/Hexalith.Platform.Secrets.Inventory.Tests.csproj -p:TreatWarningsAsErrors=true` -- 70 passed, 0 failed, 0 skipped.
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -p:TreatWarningsAsErrors=true` -- 915 passed, 0 failed, 0 skipped.
- `dotnet test --project tests/Hexalith.Platform.Secrets.Custody.Tests/Hexalith.Platform.Secrets.Custody.Tests.csproj -p:TreatWarningsAsErrors=true` -- 91 passed, 0 failed, 0 skipped.
- `dotnet tests/Hexalith.Platform.Secrets.Runtime.Tests/bin/Debug/net11.0/Hexalith.Platform.Secrets.Runtime.Tests.dll -maxthreads 2 -longrunning 10` -- 877 passed, 0 failed, 0 errors, 0 skipped.
