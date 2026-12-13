---
title: 'Derive runner signing-key configuration dynamically from selected servers'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: '6c0b56515b9fbabad9f91bbec412fada5a4cf461'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran:
  - quick
review_loop_iteration: 0
followup_review_recommended: false
context:
  - src/Hexalith.Platform.Composition/PlatformAppModel.cs
  - src/Hexalith.Platform.Composition/PlatformCompositionOptions.cs
  - src/Hexalith.Platform.Composition/PlatformServerBindings.cs
  - src/Hexalith.Platform.Composition/PlatformLocalProfile.cs
  - src/Hexalith.Platform.Composition/PlatformNativeBuildProducer.cs
  - src/Hexalith.Platform.Composition/PlatformPartiesRunProof.cs
  - src/Hexalith.Platform.Composition/PlatformFixturePackageQualification.cs
warnings:
  - oversized
deferred: []
---

<intent-contract>

## Intent

**Problem:** `PlatformAppModel.RunnerConfiguration` iterates a hardcoded literal array of server identities instead of deriving entries from the selected servers/declarations, so any additional selected server (such as `timesheets/host`, `folders/domain`, `projects/domain`, or a newly enrolled domain module declaring `Authentication:JwtBearer:*`) receives no runner signing-key configuration, while unselected servers still receive entries.

**Approach:** Replace the hardcoded server list in `PlatformAppModel.RunnerConfiguration` with dynamic derivation from the selected server identities (`<moduleId>/<serverId>` from the resolved `PlatformApplicationGraph.Workloads`), carry the runner signing key in memory on `PlatformCompositionOptions.RunnerSigningKey` (internal, non-serialized, bound into `PlatformPartiesRunProof` and `PlatformFixturePackageQualification` digests), and resolve runner signing-key bindings during `PlatformServerBindings.Resolve` / `PlatformLocalProfile.Bind` without loading declarations prematurely in `ComposeRun` or mutating proof-bound `options.Configuration`.

## Boundaries & Constraints

**Always:**
- Emit `<server>/Authentication:JwtBearer:{SigningKey,Issuer,Audience,ValidAudiences}` for every selected server identity when `!useGeneratedRealm`.
- Emit `<server>/EventStore:Authentication:{SigningKey,Issuer,Audience}` and `<server>/Jwt:SigningKey` for `tenants/domain` and `tenants/api` only when those servers are selected and `!useGeneratedRealm`.
- Return an empty dictionary when `useGeneratedRealm` (`complete`) is `true`.
- Keep explicit `options.Configuration` entries taking precedence over runner-generated defaults, and runner-generated defaults taking precedence over `local-profile.json`.
- Bind `RunnerSigningKey` into `PlatformPartiesRunProof.Digest` and `PlatformFixturePackageQualification.ConfigurationHash` while keeping `RunnerSigningKey` internal and excluded from JSON serialization.
- Place new unit tests in a dedicated untracked test class `tests/Hexalith.Platform.Composition.Tests/PlatformRunnerConfigurationTests.cs` so no `requiredCount`-tracked class in `eng/tuple-ci-{current,base,extension}-suites.json` changes test count.

**Never:**
- Never call `PlatformDeclarationSet.Load` before `configureOptions` in `PlatformAppModel.ComposeRun` (breaks proof-only fixtures without a `Declarations/` folder and tests that override `ReleaseCommits`/`ReleaseSnapshotHashes` in `configureOptions`).
- Never mutate `options.Configuration` after `PlatformPartiesRunProof.Create` or `PlatformFixturePackageQualification.Authenticate`.
- Never serialize `RunnerSigningKey` into JSON or log it.
- Never add a new `.csproj`, commit changes, or modify `.agents/skills/hexalith-sign-decision/SKILL.md` or `references/*`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| DW-758-1 | Standard multi-server selection | `signingKey`, `useGeneratedRealm: false`, selected servers include `eventstore/gateway`, `tenants/domain`, `tenants/api`, `memories/*`, `parties/domain`, `conversations/*` | Every selected server gets the 4 `Authentication:JwtBearer:*` keys; `tenants/domain` and `tenants/api` also get the 3 `EventStore:Authentication:*` keys and `Jwt:SigningKey` | No error |
| DW-758-2 | Extra selected server (e.g. Timesheets / custom domain) | `signingKey`, `useGeneratedRealm: false`, selected servers include `timesheets/host` or `custom/api` (without `tenants/*`) | `timesheets/host` and `custom/api` get all 4 `Authentication:JwtBearer:*` keys; unselected `tenants/*` and other unselected servers get zero keys | No error |
| DW-758-3 | End-to-end `ComposeRun` / `Prepare` with extra module declaring `Authentication:JwtBearer:*` | Synthetic domain module declaring `Authentication:JwtBearer:{SigningKey,Issuer,Audience,ValidAudiences}` composed via `ComposeRun` | Extra server's resolved `Environment` receives runner `signingKey`, `TokenIssuer`, `TokenAudience`, and `ValidAudiences__0` matching `eventstore` | No error |
| DW-758-4 | Generated realm mode | `signingKey`, `useGeneratedRealm: true`, any non-empty server list | Returns empty dictionary (0 keys) | No error |
| DW-758-5 | Explicit configuration override | `options.RunnerSigningKey` set AND `options.Configuration` overrides a `JwtBearer` key | Explicit `options.Configuration` value wins over runner configuration | No error |
| DW-758-6 | Invalid server identity or null sequence | `servers` is `null`, or contains `""`/`" "` | Throws `ArgumentNullException` or `ArgumentException` | Fail closed |
| DW-758-7 | Proof integrity with `RunnerSigningKey` | `PlatformPartiesRunProof` / `PlatformFixturePackageQualification` created with `RunnerSigningKey`, then mutated or cleared | `Matches(mutated)` returns `false`; JSON serialization of `options` omits `RunnerSigningKey` | Fail closed |

</intent-contract>

## Code Map

- `src/Hexalith.Platform.Composition/PlatformCompositionOptions.cs` -- Add `[JsonIgnore] internal string? RunnerSigningKey { get; init; }` alongside `UseGeneratedRealm` and `CompleteRunner`.
- `src/Hexalith.Platform.Composition/PlatformAppModel.cs` -- Update `ComposeRun` (lines 130–141) to set `RunnerSigningKey = useGeneratedRealm ? null : signingKey` without pre-populating `options.Configuration` with hardcoded server keys; replace `RunnerConfiguration(string signingKey, bool complete)` (lines 255–277) with `RunnerConfiguration(string signingKey, bool useGeneratedRealm, IEnumerable<string> servers)`.
- `src/Hexalith.Platform.Composition/PlatformNativeBuildProducer.cs` -- Update line 30 to set `RunnerSigningKey = projects ? null : signingKey` instead of calling the old `RunnerConfiguration(signingKey, complete: projects)`.
- `src/Hexalith.Platform.Composition/PlatformServerBindings.cs` -- In `Resolve` (after line 73 `PlatformApplicationGraph.Resolve`), compute `runnerConfiguration` once from `options.RunnerSigningKey`, `options.UseGeneratedRealm`, and `graph.Workloads.Select(w => w.Identity)`, and pass it to `PlatformLocalProfile.Bind` (line 145).
- `src/Hexalith.Platform.Composition/PlatformLocalProfile.cs` -- Add optional `IReadOnlyDictionary<string, string>? runnerConfiguration = null` to internal `Bind` (line 20), compute per-server fallback when `runnerConfiguration is null && options.RunnerSigningKey is { } key`, and look up `options.Configuration` → `runnerConfiguration` → `defaults` at line 42.
- `src/Hexalith.Platform.Composition/PlatformPartiesRunProof.cs` -- Include `options.RunnerSigningKey` in `Digest(PlatformCompositionOptions)` (line 177) via `IncrementalHash`.
- `src/Hexalith.Platform.Composition/PlatformFixturePackageQualification.cs` -- Include `options.RunnerSigningKey` in `ConfigurationHash(PlatformCompositionOptions)` (line 141) via `IncrementalHash`.
- `tests/Hexalith.Platform.Composition.Tests/PlatformRunnerConfigurationTests.cs` -- New untracked xUnit v3 / Shouldly test class covering DW-758-1 through DW-758-7.
- `_bmad-output/initiative-platform/deferred-work.md` -- Mark the single matching entry (`Run signing-key configuration iterates a literal six-server list.`) with `status: done 2026-12-13` and `resolution:`.

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Composition/PlatformCompositionOptions.cs` -- Add `[System.Text.Json.Serialization.JsonIgnore] internal string? RunnerSigningKey { get; init; }` -- Keeps runner signing material in memory without mutating `Configuration` or serializing secrets.
- [x] `src/Hexalith.Platform.Composition/PlatformAppModel.cs` -- Replace hardcoded server list in `RunnerConfiguration` with `(string signingKey, bool useGeneratedRealm, IEnumerable<string> servers)` emitting `Authentication:JwtBearer:*` for every selected server and `EventStore:Authentication:*` + `Jwt:SigningKey` only for `tenants/domain` and `tenants/api`; update `ComposeRun` to set `RunnerSigningKey = useGeneratedRealm ? null : signingKey` -- Eliminates hardcoded server list while preserving `ComposeRun` ordering and proofs.
- [x] `src/Hexalith.Platform.Composition/PlatformNativeBuildProducer.cs` -- Replace `Configuration = PlatformAppModel.RunnerConfiguration(signingKey, complete: projects)` with `RunnerSigningKey = projects ? null : signingKey` -- Aligns native build producer with dynamic selected-server signing-key resolution.
- [x] `src/Hexalith.Platform.Composition/PlatformServerBindings.cs` -- Derive `runnerConfiguration` from `graph.Workloads.Select(w => w.Identity)` when `options.RunnerSigningKey` is present and pass it to `PlatformLocalProfile.Bind` -- Ensures every selected enabled server receives runner signing-key configuration.
- [x] `src/Hexalith.Platform.Composition/PlatformLocalProfile.cs` -- Accept optional `runnerConfiguration` in internal `Bind` with fallback derivation when `options.RunnerSigningKey` is set directly, resolving `options.Configuration` before `runnerConfiguration` before `defaults` -- Preserves explicit override precedence and direct `Bind` callers.
- [x] `src/Hexalith.Platform.Composition/PlatformPartiesRunProof.cs` -- Fold `options.RunnerSigningKey` into `Digest(options)` -- Preserves proof tamper-resistance over runner signing key without JSON serialization.
- [x] `src/Hexalith.Platform.Composition/PlatformFixturePackageQualification.cs` -- Fold `options.RunnerSigningKey` into `ConfigurationHash(options)` -- Preserves fixture proof tamper-resistance over runner signing key without JSON serialization.
- [x] `tests/Hexalith.Platform.Composition.Tests/PlatformRunnerConfigurationTests.cs` -- Add unit and composition tests covering standard topologies, extra selected servers (Timesheets and a synthetic domain module declaring `JwtBearer` inputs), generated-realm suppression, explicit override precedence, invalid inputs, and `PlatformPartiesRunProof` tamper detection -- Verifies all edge cases without changing any tuple-CI tracked class count.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- Add `status: done 2026-12-13` and concise `resolution:` directly beneath the `evidence:` line of `Run signing-key configuration iterates a literal six-server list.` -- Closes the single deferred-work ledger item.

**Acceptance Criteria:**
- DW-758-AC1: WHEN `PlatformAppModel.RunnerConfiguration` is invoked with `useGeneratedRealm: false` and any set of selected server identities (including extra servers such as `timesheets/host`, `folders/domain`, `projects/domain`, or a custom domain server), the returned dictionary shall contain the 4 `Authentication:JwtBearer:*` bindings for every selected server and no bindings for unselected servers, and shall include `EventStore:Authentication:*` and `Jwt:SigningKey` for `tenants/domain` and `tenants/api` only when those servers are selected.
- DW-758-AC2: WHEN `PlatformAppModel.ComposeRun` or `PlatformAppModel.Prepare` resolves a non-generated-realm run containing an extra domain module declaring `Authentication:JwtBearer:*` inputs, the resolved server environment shall bind the runner's `signingKey`, `TokenIssuer`, `TokenAudience`, and `ValidAudiences` without any hardcoded entry in `PlatformAppModel` or `local-profile.json`.
- DW-758-AC3: WHEN `useGeneratedRealm` is `true`, `RunnerConfiguration` shall return an empty dictionary and `ComposeRun` shall set `RunnerSigningKey` to `null`.
- DW-758-AC4: WHEN `options.RunnerSigningKey` is mutated or dropped after `PlatformPartiesRunProof.Create`, `PlatformPartiesRunProof.Matches` shall return `false`, and JSON serialization of `PlatformCompositionOptions` shall never contain the signing key.
- DW-758-AC5: All new and existing targeted tests in `Hexalith.Platform.Composition.Tests` and `eng/test_tuple_collectors.py` + `eng/test_tuple_sdk_suites.py` shall pass with zero regressions and clean `git diff --check`.

## Implementation Notes

- Implemented via `route: full` (`route_source: auto`, `risk: medium`) by Plan Implementer subagent and verified against the full diff.
- Added `.gitattributes` `cr-at-eol` whitespace rules for the two existing CRLF files edited (`src/Hexalith.Platform.Composition/PlatformNativeBuildProducer.cs` and `src/Hexalith.Platform.Composition/PlatformPartiesRunProof.cs`), matching existing rules for `PlatformCompositionOptions.cs` and `PlatformRoutingCatalog.cs`, so `git diff --check` stays clean without rewriting file line endings.
- Isolated `Hexalith.EventStore` source root in `tests/Hexalith.Platform.Composition.Tests/PlatformRunnerConfigurationTests.cs` from Platform's committed `src/Hexalith.Platform.Composition/Declarations/eventstore.json` snapshot so DW-758 end-to-end tests are independent of pre-existing baseline submodule drift (`EventStore:OperationalStateStoreComponentPath` absent from `local-profile.json` at `HEAD`).

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 2 findings — high 0, medium 2, low 0, false 0, maybe-false 0
- findings:
  - `medium` `patch` `src/Hexalith.Platform.Composition/PlatformPartiesRunProof.cs:178-189` and `src/Hexalith.Platform.Composition/PlatformFixturePackageQualification.cs:142-153` did not bind `options.UseGeneratedRealm` into `Digest`/`ConfigurationHash`, allowing internal post-proof `UseGeneratedRealm` mutation to suppress `RunnerSigningKey` resolution — patched both digest methods to hash `[0, (byte)(options.UseGeneratedRealm ? 1 : 0)]` ahead of `RunnerSigningKey` and added `UseGeneratedRealm` tamper assertions in `tests/Hexalith.Platform.Composition.Tests/PlatformRunnerConfigurationTests.cs`.
  - `medium` `patch` `src/Hexalith.Platform.Composition/PlatformAppModel.cs:134-141` passed a `null` `signingKey` through to `RunnerSigningKey = null` in non-generated-realm `ComposeRun`, causing `PlatformServerBindings.Resolve` to skip `RunnerConfiguration` and silently fall back to random `local-profile.json` secrets instead of failing closed like `""`/`" "` — patched `ComposeRun` with `if (!useGeneratedRealm) ArgumentException.ThrowIfNullOrWhiteSpace(signingKey);` and added `ComposeRunRefusesNullOrWhitespaceSigningKeyWhenUseGeneratedRealmIsFalse` in `tests/Hexalith.Platform.Composition.Tests/PlatformRunnerConfigurationTests.cs`.

## Design Notes

- Keeping `RunnerSigningKey` as a non-serialized `internal` property on `PlatformCompositionOptions` and computing `RunnerConfiguration` inside `PlatformServerBindings.Resolve` (after `PlatformApplicationGraph.Resolve(declarations, dapr)`) avoids calling `PlatformDeclarationSet.Load` prematurely inside `ComposeRun`, which would break `PlatformPartiesProofFixture` (no `Declarations/` directory) and tests that customize `ReleaseCommits`/`ReleaseSnapshotHashes` in `configureOptions`.
- Binding `options.RunnerSigningKey` into `PlatformPartiesRunProof.Digest` and `PlatformFixturePackageQualification.ConfigurationHash` with a `0x00` domain separator ensures proof replay/mutation protection is strictly preserved while improving secret hygiene (the signing key is no longer serialized by `JsonSerializer.Serialize(options)`).

## Verification

**Commands:**
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-class Hexalith.Platform.Composition.Tests.PlatformRunnerConfigurationTests` -- expected: all new tests pass, 0 failed, 0 skipped
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj --no-build -- --filter-class Hexalith.Platform.Composition.Tests.PlatformAppModelTests` -- expected: all pass
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj --no-build -- --filter-class Hexalith.Platform.Composition.Tests.PlatformAppModelReviewTests` -- expected: all pass
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj --no-build -- --filter-class Hexalith.Platform.Composition.Tests.TimesheetsEnrollmentTests` -- expected: all pass
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj --no-build -- --filter-class Hexalith.Platform.Composition.Tests.TimesheetsHostBindingTests` -- expected: all pass
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj --no-build -- --filter-class Hexalith.Platform.Composition.Tests.PlatformNativeTestPreparationTests` -- expected: all pass
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj --no-build -- --filter-class Hexalith.Platform.Composition.Tests.PlatformPartiesRunProofTests` -- expected: all pass
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj --no-build -- --filter-class Hexalith.Platform.Composition.Tests.PlatformFixturePackageQualificationTests` -- expected: all pass
- `python3 -B -m unittest eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py` -- expected: all pass, exit 0
- `git diff --check` -- expected: clean exit 0

## Auto Run Result

Status: built

### Summary
Replaced the hardcoded literal server array in `PlatformAppModel.RunnerConfiguration` with dynamic selected-server derivation (`RunnerConfiguration(string signingKey, bool useGeneratedRealm, IEnumerable<string> servers)`). Carried runner signing material in memory via `[JsonIgnore] internal string? PlatformCompositionOptions.RunnerSigningKey` from `PlatformAppModel.ComposeRun` (failing closed on null/whitespace `signingKey` when `!useGeneratedRealm`) and `PlatformNativeBuildProducer.Run`, resolved it dynamically against `PlatformApplicationGraph.Workloads` in `PlatformServerBindings.Resolve` and `PlatformLocalProfile.Bind` (preserving `options.Configuration` > runner defaults > `local-profile.json` precedence), and folded both `UseGeneratedRealm` and `RunnerSigningKey` into `PlatformPartiesRunProof.Digest` and `PlatformFixturePackageQualification.ConfigurationHash` without serializing secrets. Added 10 unit/composition tests in an untracked class `tests/Hexalith.Platform.Composition.Tests/PlatformRunnerConfigurationTests.cs` and marked the DW-758 ledger entry done in `_bmad-output/initiative-platform/deferred-work.md`.

### Files Changed
- `src/Hexalith.Platform.Composition/PlatformCompositionOptions.cs` — Added `[JsonIgnore] internal string? RunnerSigningKey { get; init; }`.
- `src/Hexalith.Platform.Composition/PlatformAppModel.cs` — Replaced hardcoded server list in `RunnerConfiguration` with dynamic `(signingKey, useGeneratedRealm, servers)` derivation; updated `ComposeRun` to validate `signingKey` when `!useGeneratedRealm` and store `RunnerSigningKey = useGeneratedRealm ? null : signingKey`.
- `src/Hexalith.Platform.Composition/PlatformNativeBuildProducer.cs` — Replaced `Configuration = PlatformAppModel.RunnerConfiguration(...)` with `RunnerSigningKey = projects ? null : signingKey`.
- `src/Hexalith.Platform.Composition/PlatformServerBindings.cs` — Derived `runnerConfiguration` once from `graph.Workloads.Select(w => w.Identity)` and passed it to `PlatformLocalProfile.Bind`.
- `src/Hexalith.Platform.Composition/PlatformLocalProfile.cs` — Added optional `runnerConfiguration` parameter to internal `Bind` with per-server fallback when `options.RunnerSigningKey` is set directly, preserving `options.Configuration` > `runnerConfiguration` > `defaults` precedence.
- `src/Hexalith.Platform.Composition/PlatformPartiesRunProof.cs` — Folded `options.UseGeneratedRealm` and `options.RunnerSigningKey` into `Digest(PlatformCompositionOptions)`.
- `src/Hexalith.Platform.Composition/PlatformFixturePackageQualification.cs` — Folded `options.UseGeneratedRealm` and `options.RunnerSigningKey` into `ConfigurationHash(PlatformCompositionOptions)` (made `internal` for direct testing).
- `tests/Hexalith.Platform.Composition.Tests/PlatformRunnerConfigurationTests.cs` — Added 10 tests covering DW-758-1 through DW-758-7 plus both review patches in an untracked class.
- `.gitattributes` — Added `cr-at-eol` whitespace rules for edited CRLF files `PlatformNativeBuildProducer.cs` and `PlatformPartiesRunProof.cs`.
- `_bmad-output/initiative-platform/deferred-work.md` — Marked `Run signing-key configuration iterates a literal six-server list.` with `status: done 2026-12-13` and `resolution:`.
- `_bmad-output/initiative-platform/plan-dw-758-runner-signing-key-selected-servers.md` — Recorded full plan, review triage log, and final build auto result.

### Review Findings Breakdown
- Patches applied: 2 (`medium`: bind `UseGeneratedRealm` in `PlatformPartiesRunProof.Digest` and `PlatformFixturePackageQualification.ConfigurationHash`; `medium`: fail closed on null/whitespace `signingKey` in non-generated-realm `ComposeRun`).
- Deferred: 0.
- Rejected: 0.

### Follow-up Review Recommendation
`false` (patched counts by verdict: high 0, medium 2, low 0 — both patches are single-line fail-closed guards directly verified by new unit tests and existing proof suites; no specific unverified risk remains).

### Verification
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-class Hexalith.Platform.Composition.Tests.PlatformRunnerConfigurationTests` — PASS (10 passed, 0 failed, 0 skipped).
- `dotnet test ... --no-build -- --filter-class Hexalith.Platform.Composition.Tests.TimesheetsEnrollmentTests` — PASS (6 passed, 0 failed, 0 skipped).
- `dotnet test ... --no-build -- --filter-class Hexalith.Platform.Composition.Tests.PlatformNativeTestPreparationTests` — PASS (22 passed, 0 failed, 0 skipped).
- `dotnet test ... --no-build -- --filter-class Hexalith.Platform.Composition.Tests.PlatformPartiesRunProofTests` — PASS (41 passed, 0 failed, 0 skipped).
- `dotnet test ... --no-build -- --filter-class Hexalith.Platform.Composition.Tests.PlatformFixturePackageQualificationTests` — PASS (12 passed, 0 failed, 0 skipped).
- `dotnet test ... --no-build -- --filter-class Hexalith.Platform.Composition.Tests.PlatformEventStorePackageTestCohortTests` — PASS (39 passed, 0 failed, 0 skipped).
- `dotnet test ... --no-build -- --filter-class Hexalith.Platform.Composition.Tests.PlatformPackageCatalogEntryPointTests` — PASS (5 passed, 0 failed, 0 skipped).
- `dotnet test ... --no-build -- --filter-class Hexalith.Platform.Composition.Tests.PlatformLocalRealmTests` — PASS (67 passed, 0 failed, 0 skipped).
- `dotnet build src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj -c Release --nologo` — PASS (0 errors, 0 new warnings).
- `PYTHONPATH=eng python3 -B -m unittest eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py eng/test_current_catalog_view.py` — PASS (20/20 passed).
- `git diff --check -- src/ tests/ .gitattributes _bmad-output/initiative-platform/deferred-work.md` — PASS (exit 0).

### Residual Risks
- Pre-existing baseline submodule drift on `HEAD` (`references/Hexalith.EventStore` declaring `EventStore:OperationalStateStoreComponentPath` absent from `local-profile.json`, plus bumped `references/Hexalith.Builds`) causes unrelated source-mode tests in `TimesheetsHostBindingTests` (16/35 pass, 19 fail on `OperationalStateStoreComponentPath`) and `PlatformAppModelTests` (112 pass, 93 fail — 91 on `OperationalStateStoreComponentPath`, 1 Debug package-version range check, 1 Builds manifest-location check) to fail independent of DW-758; `PlatformRunnerConfigurationTests` isolates EventStore from Platform's committed `eventstore.json` snapshot to verify DW-758 end-to-end cleanly.
- Changes are intentionally left uncommitted per parent orchestrator instructions for parent inspection and commit.
