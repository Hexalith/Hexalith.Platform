---
title: 'EXT-SECRETS-1 Story 5.4 runtime binding completion and fail-closed verification'
type: 'feature'
created: '2026-12-01'
status: 'done'
route: 'dispatch'
baseline_commit: '001bec250eccc5b7968c4d06c2c706272a626149'
review_loop_iteration: 0
context:
  - '/home/administrator/projects/hexalith/agents/_bmad-output/planning-artifacts/external-dependency-register.md'
  - '/home/administrator/projects/hexalith/agents/_bmad-output/planning-artifacts/sprint-change-proposal-2026-10-28-mvp-custody.md'
  - '/home/administrator/projects/hexalith/agents/_bmad-output/implementation-artifacts/tests/owner-delivery-2026-10-08/owner-inputs.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `Hexalith.Platform` already implements core `EXT-SECRETS-1` custody primitives, operational HMAC services, and fail-closed Live qualification (`qualify.py`/`prepare_acceptance.py`), while external prerequisites (`DEC-5.4-MVP-CUSTODY-2026-10-28`, `EXT-PROTECTION-1`, D1–D9, and `mvpOperationalInputs`) remain unfulfilled. Three concrete active-path source and verifier gaps remain: `DaprReplayRegistrarAdapter` omits `LookupFirstSeenAsync` (causing replay nonce conflicts under `AddPrivateReplay` to return `Unavailable` instead of `Denied`), `CurrentInventoryAuthority` hardcodes a 30s timeout instead of honoring shorter configured `CallTimeout` values (`OB10`/`RB8`), and `eng/verify-ext-secrets-1.ps1 -Mode Local` omits `Secrets.{Authority,Inventory,Custody}.Tests` (which `tuple-ci.yml` also does not execute).

**Approach:** Apply the pragmatic lean scope (Option 1A2 + 2A): reuse `src/Hexalith.Platform.Custody` and `SecretsDaprSession` to close those three gaps without inventing speculative wire contracts for deferred D5 services, keep `qualify.py` strict `Z`-only UTC parsing intact, run full Local and fail-closed Live verification, and return reviewed code, validation evidence, exact remaining owner inputs, and a detached blocked/candidate replacement acceptance packet outside the checkout.

**Decisions:**
- **Scope (`1A2`):** Fix active-path operational/verifier gaps only (`DaprReplayRegistrarAdapter.LookupFirstSeenAsync`, `CurrentInventoryAuthority` `CallTimeout` clamping, and `-Mode Local` coverage of `Secrets.{Authority,Inventory,Custody}.Tests`); defer concrete Dapr adapters for `IExportKeyDelivery*` and base `IDeletionCapabilitySigning*` until their D5 receiving services exist.
- **UTC timestamp format (`2A`):** Keep strict `Z`-only parsing in `eng/ext-secrets-1/qualify.py` untouched; track canonical `Z` emission as an operational profile input.

## Boundaries & Constraints

**Always:**
- Reuse `src/Hexalith.Platform.Custody` types, actors, codecs, and private composition (`PlatformPrivateCapabilityComposition`); fail closed (`Unavailable`/`null`/503/exit 2) on missing, stale, expired, revoked, malformed, or cross-tenant input.
- Preserve host `192.168.1.30`, Parties Branch B, `L/S/O/H/R = 300/30/600/86400/604800`, `overlappingExportDisposition = Open`, `LiveReady=false`, `DependencyAvailable=false`, and zero cluster/provider mutations.
- Keep raw private replay and compromise capabilities out of general DI; write detached packet/evidence outputs outside the repo checkout; use xUnit v3, Shouldly, NSubstitute, and file-scoped `sealed`/`record` C# types.

**Never:**
- Touch `eng/ext-secrets-1/local-transport/` or run `go` commands in-place there.
- Reference `infrastructure/Hexalith.Platform.Custody.Dapr*` from root projects, add it to `Hexalith.Platform.slnx`, or move its AWS/gRPC pins into root `Directory.Packages.props`.
- Modify `eng/ext-secrets-1/qualify.py` timestamp parsing, add approval-signing to Platform, fabricate credentials/anchors/dates, delete `original-run-journal/`, run cluster installs/live qualification, create reduced contracts/flags, or edit `../agents/_bmad-output/planning-artifacts/external-dependency-register.md`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Replay conflict via `AddPrivateReplay` | Reused `(Issuer, DeliveryNonce)` with changed tenant/command/digest; authority returns original first-seen proof | `DaprReplayRegistrarAdapter.LookupFirstSeenAsync` returns original first-seen receipt; `TrustedEnvelopeReplayVerifier` returns `Denied` (`ReplayConflictV1`) | Missing, stale, mismatched `(Issuer, DeliveryNonce)`, invalid `sourceRevision != 1`, or denied credential → `null` (`Unavailable`) |
| Replay lookup with denied/missing credential | `_credentialDenied == true` or non-credential-bound invoker | `LookupFirstSeenAsync` makes no remote effect and returns `null` | Fail-closed (`null`) |
| Inventory timeout clamping (sync & async) | `SecretsRuntimeConfiguration.CallTimeout` set to 5s (< 30s) | `CurrentInventoryAuthority.GetCurrentProfile` and `ResolveAsync` clamp internal budgets to 5s | `CallTimeout` null, `<= 0`, or `> 30s` fails closed (`null`) |
| Local verification (`-Mode Local`) | Clean checkout, external artifacts/evidence dirs | Builds and passes Native Dapr console, Custody, Runtime, Authority, Inventory, Custody-host, and Python suites with 0 warnings/failures/skips; records all counts/hashes in `local-evidence.json` | Any warning/error/failure/skip throws; `LiveReady=false`, `DependencyAvailable=false` |
| Live verification (`-Mode Live`) & packet prep | Missing installed runtime config/anchors/cohort prerequisites | `qualify.py` exits 2 (`DependencyNotAvailable`, `effectsStarted=false`, `qualificationEffects=0`); `prepare_acceptance.py` exits 2 writing detached `blocked-inputs.json` | Zero cluster/register mutation; `packetPrepared=false` |

</frozen-after-approval>

## Code Map

- `src/Hexalith.Platform.Custody/` -- Reuse unchanged: `ITrustedEnvelopeReplayRegistrar.cs` (`LookupFirstSeenAsync` L13), `TrustedEnvelopeReplayVerifier.cs` (calls `LookupFirstSeenAsync` L61), `TrustedEnvelopeReplayReceipt.cs`, `PlatformPrivateCapabilityComposition.cs`.
- `src/Hexalith.Platform.Secrets.Runtime/DaprCapabilityAdapters.cs` -- Add `LookupFirstSeenAsync` to `DaprReplayRegistrarAdapter` (L145–221): call credential-bound `query-replay-first-seen` keyed by `(issuer, deliveryNonce)` and validate returned first-seen receipt fields (`issuer`, `deliveryNonce`, non-empty `targetTenantId`/`logicalCommandId`/`signingKeyVersion`/`canonicalAndTagDigest`, `sourceRevision == 1`, `receiptId`, `firstSeenAt`, `retainUntil > firstSeenAt`).
- `src/Hexalith.Platform.Secrets.Runtime/DaprIndependentReplayRegistrar.cs` -- Reference behavior for `LookupFirstSeenAsync` (L17).
- `src/Hexalith.Platform.Secrets.Inventory/CurrentInventoryAuthority.cs` -- Clamp 30s hardcoded timeout budgets in `GetCurrentProfile` (L28) and `ResolveAsync` (L42) to validated `configuration.CallTimeout` (1–30s; fail closed when absent/out-of-range).
- `eng/verify-ext-secrets-1.ps1` -- Keep `-Mode Live` (L16–24) unchanged; extend `-Mode Local` (after L132) to build (0 warnings/errors) and run `tests/Hexalith.Platform.Secrets.Authority.Tests`, `tests/Hexalith.Platform.Secrets.Inventory.Tests`, and `tests/Hexalith.Platform.Secrets.Custody.Tests` (0 failures/errors/skips) and record their pass counts and XML SHA-256 digests in `local-evidence.json` (`LiveReady=false`, `DependencyAvailable=false`).
- `eng/ext-secrets-1/{qualify.py,prepare_acceptance.py}` -- Reuse unchanged for fail-closed Live refusal and detached `blocked-inputs.json`.
- `eng/ext-secrets-1/local-transport/` & `infrastructure/Hexalith.Platform.Custody.Dapr*` -- Do NOT modify.
- `tests/Hexalith.Platform.Secrets.Runtime.Tests/SecretsRuntimeAdapterTests.cs` & `tests/Hexalith.Platform.Secrets.Inventory.Tests/` -- Add unit tests for `DaprReplayRegistrarAdapter.LookupFirstSeenAsync` (including `TrustedEnvelopeReplayVerifier` `ReplayConflictV1` end-to-end and negative/malformed proofs) and `CurrentInventoryAuthority` `CallTimeout` clamping.

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Secrets.Runtime/DaprCapabilityAdapters.cs` -- Implement `LookupFirstSeenAsync` on `DaprReplayRegistrarAdapter` using private credential-bound `query-replay-first-seen` and strict first-seen receipt validation -- restores `ReplayConflictV1` detection under `AddPrivateReplay`.
- [x] `src/Hexalith.Platform.Secrets.Inventory/CurrentInventoryAuthority.cs` -- Validate and clamp `GetCurrentProfile` and `ResolveAsync` timeout budgets to `configuration.CallTimeout` (1–30s; return `null` when unset/invalid) -- fixes recorded defect `OB10`/`RB8`.
- [x] `tests/Hexalith.Platform.Secrets.Runtime.Tests/` & `tests/Hexalith.Platform.Secrets.Inventory.Tests/` -- Add xUnit v3 / Shouldly unit tests covering conflicting replay `Denied` (`ReplayConflictV1`), malformed/denied first-seen proofs, and shorter/invalid `CallTimeout` clamping -- verifies every I/O matrix row.
- [x] `eng/verify-ext-secrets-1.ps1` -- Extend `-Mode Local` to build and execute `Secrets.Authority.Tests`, `Secrets.Inventory.Tests`, and `Secrets.Custody.Tests` (0 warnings/errors/failures/skips) and emit their counts and XML SHA-256 digests into `local-evidence.json` -- closes CI/local blind spot on installed HMAC services.
- [x] Validation & detached handoff -- Run `-Mode Local`, fail-closed `-Mode Live`, `test_audit_local_transport.py`, and detached `prepare_acceptance.py` into fresh `/tmp` paths; return reviewed code, validation evidence, remaining owner inputs, and replacement immutable-target/command handoff packet.

**Acceptance Criteria:**
- Given `TrustedEnvelopeReplayVerifier` wired via `AddPrivateReplay`, when a second command reuses `(Issuer, DeliveryNonce)` with changed tenant, logical command, or digest and the authority returns the original first-seen receipt, then `VerifyForAdmissionAsync` returns `Denied` (`ReplayConflictV1`).
- Given `CurrentInventoryAuthority` configured with a 1–30s `CallTimeout`, when a dependency hangs longer than `CallTimeout`, then both `GetCurrentProfile` and `ResolveAsync` fail closed (`null`) within `CallTimeout` rather than waiting 30s; when `CallTimeout` is null or outside 1–30s, both fail closed (`null`).
- Given a checkout without live prerequisites, when `verify-ext-secrets-1.ps1 -Mode Local`, `-Mode Live`, `test_audit_local_transport.py`, and `prepare_acceptance.py` run, then `-Mode Local` passes all 7 suites (`LiveReady=false`, `DependencyAvailable=false`), `-Mode Live` exits 2 (`DependencyNotAvailable`, `effectsStarted=false`, `qualificationEffects=0`), and `prepare_acceptance.py` emits detached `blocked-inputs.json` outside the checkout without mutating the cluster or register.

## Implementation Notes

- Added `<StaticWebAssetsEnabled>false</StaticWebAssetsEnabled>` to `src/Hexalith.Platform.Secrets.Custody/Hexalith.Platform.Secrets.Custody.csproj` (API-only host referencing `Secrets.Inventory`, both `Microsoft.NET.Sdk.Web`) to resolve a .NET 11 Debug `BlazorWeb.HotReload` static web asset build collision; verified 0 warnings/errors in Debug and Release.
- All 6 modified files were verified via `-Mode Local` (Native 33, Custody 829, Runtime 866, Authority 93, Inventory 61, SecretsCustody 86, Python 532), `test_audit_local_transport.py` (31/31), fail-closed `-Mode Live` (`DependencyNotAvailable`, `effectsStarted=false`, `qualificationEffects=0`), and detached `prepare_acceptance.py` (exit 2, `blocked-inputs.json`, `packetPrepared=false`). Note: `prepare_acceptance.py` also requires `--artifacts-argument` and `--evidence-argument`.
- External concurrent commit `48560933950907204433377fb590fd4858aa01a7` on `main` captured the 6 edited files alongside unrelated Story 4.2 / `EXT-HOST-1` work; diff review is scoped to the 6 spec files against `baseline_commit`.

- Post-review patches applied and re-verified cleanly via `-Mode Local` (Native 33, Custody 829, Runtime 874, Authority 93, Inventory 62, SecretsCustody 86, Python 534 incl. new `eng/ext-secrets-1/test_local_secrets_gate.py`), `test_audit_local_transport.py` (31/31), fail-closed `-Mode Live` (`DependencyNotAvailable`, `effectsStarted=false`, `qualificationEffects=0`), and detached `prepare_acceptance.py` (exit 2, `blocked-inputs.json`, `packetPrepared=false`).

## Spec Change Log

## Review Triage Log

| # | Reviewer | Location | Verdict | Route | Evidence |
|---|----------|----------|---------|-------|----------|
| 1 | blind-hunter | `DaprCapabilityAdapters.cs:247-251` | high | patch | Verified in `SecretsProof.cs:54-55,71`: `Flag` returns `null` for non-boolean values so `"authorized": "false"` or `null` passes, and `SameText(..., "status", "absent")` accepts `"denied"`/`"error"` and `"proofType": "absence"`. |
| 2 | blind-hunter | `DaprCapabilityAdapters.cs:253-255` | medium | patch | Verified in `SecretsProof.cs:61-64`: when both `proofValidUntil` and `validUntil` are present, `SecretsProof.Fresh` checks only `proofValidUntil` and silently ignores an expired/malformed `validUntil` (omitting all three remains compatible with existing `ReplayProof` format). |
| 3 | blind-hunter | `DaprCapabilityAdapters.cs:154-166,185-191` | medium | patch | Verified in `PrivateReplayCredentialBinding.cs:18-34`: public constructor path skips `TryCapture` endpoint/self-reference checks, letting endpoint URLs or `ReplayRegistrarReference` pass to `CallPrivateAsync`. |
| 4 | blind-hunter | `DaprCapabilityAdapters.cs:182-198`, `CurrentInventoryAuthority.cs:46-51` | false | reject | Refutation: `SecretsDaprSession.CallCoreAsync` (`SecretsDapr.cs:152-167`) validates config/credentials before `cancellationToken.ThrowIfCancellationRequested()`; returning `null` on invalid config even with a canceled token is consistent fail-closed behavior. |
| 5 | blind-hunter | `CurrentInventoryAuthority.cs:27-40` | medium | patch | Verified: `budget.Cancel()` in `catch (Exception)` is unguarded and can leak `AggregateException` out of `GetCurrentProfile`, and two wall-clock timers bypass injected `TimeProvider clock`. |
| 6 | blind-hunter | `CurrentInventoryAuthority.cs:56-87` | medium | patch | Verified: `.WaitAsync(budget.Token)` on `EnrollmentAsync`/`MetadataAsync`/`ReadAsync` detaches from timed-out tasks without a fault-observing continuation, risking `UnobservedTaskException` if they later fault. |
| 7 | blind-hunter | `DaprHmacCurrentTrust.cs:15-19,36` | medium | defer | Verified in untouched sibling `DaprHmacCurrentTrust.cs:19`: hardcodes `TimeSpan.FromSeconds(30)` instead of clamping to `configuration.CallTimeout`; pre-existing outside frozen scope `1A2`. |
| 8 | blind-hunter | `Hexalith.Platform.Secrets.Custody.csproj:4` | low | reject | Both sibling `Inventory.csproj` and `Authority.csproj` build with 0 warnings/0 errors today (neither references another `Sdk.Web` project); speculative preventive config rejected. |
| 9 | blind-hunter | `eng/verify-ext-secrets-1.ps1:133-170` | medium | patch | Verified: `Get-Content -Raw $suiteXmlPath` and `Get-FileHash $suiteXmlPath` omit `-LiteralPath` (breaking bracket paths) and omit `Test-Path -LiteralPath $suiteXmlPath` before XML parsing. |
| 10 | blind-hunter | `eng/verify-ext-secrets-1.ps1:204-217` | medium | patch | Verified: `Invoke-LocalSecretsXunitSuite` has no automated regression test verifying passing/failing gates; keeping `Total`/`Passed` as Custody counts preserves existing `local-evidence.json` compatibility. |
| 11 | blind-hunter | `InventoryAuthorityTests.cs:126-195,232-262` | high | patch | Verified: `HangingTrust.ObservedToken` is written unsynchronized on a `Task.Run` thread, `HangingSources` never verifies entry/cancellation, and `TimeSpan.FromSeconds(30)` upper boundary is untested. |
| 12 | blind-hunter | `SecretsRuntimeAdapterTests.cs:298-437` | medium | patch | Verified: `_invoker.Calls` is not cleared before `invalidFirstSeen`, `DenialCause` is not asserted null on invalid proof, and new negative vectors (non-boolean `authorized`, error `status`, dual `validUntil`/`proofValidUntil`, endpoint credential) need explicit coverage. |
| 13 | edge-case-hunter | `DaprCapabilityAdapters.cs:247` | high | patch | Verified (shared root cause with #1): non-boolean/null `"authorized"` passes `Flag(...) is false`. |
| 14 | edge-case-hunter | `DaprCapabilityAdapters.cs:248` | high | patch | Verified (shared root cause with #1): non-`"absent"` error/denied `"status"` passes `SameText(..., "status", "absent")`. |
| 15 | edge-case-hunter | `DaprCapabilityAdapters.cs:253-255` | medium | patch | Verified (shared root cause with #2): dual `proofValidUntil` + expired/malformed `validUntil` bypasses `validUntil` check. |
| 16 | edge-case-hunter | `CurrentInventoryAuthority.cs:36-40` | medium | patch | Verified (shared root cause with #5): unguarded `budget.Cancel()` in `GetCurrentProfile` catch block can throw `AggregateException`. |
| 17 | edge-case-hunter | `CurrentInventoryAuthority.cs:67-77` | medium | patch | Verified (shared root cause with #6): timed-out `EnrollmentAsync`/`MetadataAsync` tasks lack fault-observing continuations. |
| 18 | edge-case-hunter | `InventoryAuthorityTests.cs:152-181` | high | patch | Verified: `resolveSourceAuthority` creates a fresh `ExpectedProfile` at T0+2s while passing `new InventoryTestProfile(profile)` from T0, so `Current(profileTrust)` returns `false` before `HangingSources.EnrollmentAsync` is ever called. |
| 19 | edge-case-hunter | `InventoryAuthorityTests.cs:160-166` | medium | patch | Verified (shared root cause with #11): `HangingTrust.ObservedToken` has an unsynchronized cross-thread write/read race. |
| 20 | edge-case-hunter | `eng/verify-ext-secrets-1.ps1:157-168` | medium | patch | Verified (shared root cause with #9): `Get-Content` and `Get-FileHash` omit `-LiteralPath`. |
| 21 | edge-case-hunter | `CurrentInventoryAuthority.cs:90-100` | false | reject | Refutation: Frozen I/O Matrix (`spec:44`) specifies `CallTimeout` null, `<= 0`, or `> 30s` fails closed, matching `TryGetCallTimeout`, `SecretsRuntimeServiceCollectionExtensions.cs:21`, and `SecretsDapr.cs:163`; JSON parsing enforces integer 1–30s at `SecretsRuntimeConfiguration.cs:138-139`. |
| 22 | verification-gap | `DaprCapabilityAdapters.cs:244-272` | medium | patch | Pre-verified: no positive test asserts `LookupFirstSeenAsync` accepts a fresh windowed proof with `authorized: true`, `status: "present"`, `observedAt`, and `validUntil`/`proofValidUntil` relative to `_clock`. |
| 23 | verification-gap | `CurrentInventoryAuthority.cs:90-100` | medium | patch | Pre-verified: no test exercises `CurrentInventoryAuthority.GetCurrentProfile` or `ResolveAsync` at the inclusive `TimeSpan.FromSeconds(30)` maximum used by operational provisioning. |
| 24 | verification-gap | `eng/verify-ext-secrets-1.ps1:133-212` | medium | patch | Pre-verified: no automated test exercises `Invoke-LocalSecretsXunitSuite` for passing `local-evidence.json` emission and fail-closed rejection on failed/skipped/warning/missing-class suites. |

## Verification

**Commands:**
- `pwsh -NoProfile -File eng/verify-ext-secrets-1.ps1 -Mode Local -ArtifactsDirectory /tmp/ext-secrets-1-local-artifacts -EvidenceDirectory /tmp/ext-secrets-1-local-evidence` -- expected: exit 0; all 7 suites pass with 0 warnings/failures/skips; `local-evidence.json` records `LiveReady=false`, `DependencyAvailable=false`.
- `pwsh -NoProfile -File eng/verify-ext-secrets-1.ps1 -Mode Live -ArtifactsDirectory /tmp/ext-secrets-1-live-artifacts -EvidenceDirectory /tmp/ext-secrets-1-live-evidence` -- expected: throws `DependencyNotAvailable: EXT-SECRETS-1`; `attempt-*/live-evidence.json` records `effectsStarted=false`, `qualificationEffects=0`, `dependencyAvailable=false`.
- `python3 -B -m unittest discover -s eng/ext-secrets-1 -p test_audit_local_transport.py -v` -- expected: exit 0 (`local-transport/` closed inventory intact).
- `python3 -B eng/ext-secrets-1/prepare_acceptance.py --root . --configuration eng/ext-secrets-1/runtime-reference.example.json --output /tmp/ext-secrets-1-detached-packet --register ../agents/_bmad-output/planning-artifacts/external-dependency-register.md` -- expected: exit 2; detached `blocked-inputs.json` written with `packetPrepared=false`, `qualificationEffects=0`.
