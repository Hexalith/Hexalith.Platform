---
title: 'Add catalog-version preflight for file entry using ambient global Dapr tools'
type: feature
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: 'd160ad84f2f196b8df6ee06b4d04be4bb327e589'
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
  - apphost.cs
  - src/Hexalith.Platform.Composition/PlatformAppModel.cs
  - src/Hexalith.Platform.Composition/PlatformCompositionOptions.cs
  - src/Hexalith.Platform.Composition/WorksPreviewModel.cs
  - src/Hexalith.Platform.Composition/AgentsHostComposition.cs
  - docs/platform-apphost-form.md
warnings:
  - oversized
deferred: []
---

<intent-contract>

## Intent

**Problem:** When the Platform file AppHost (`apphost.cs`) launches without an explicit `HEXALITH_DAPR_HOME` (or Builds `RunPlan.DaprHome`), it silently falls back to ambient global Dapr tools (`dapr` on `PATH` and `{UserProfile}/.dapr/bin/daprd`) without checking whether those tools match the Builds version catalog (`CompositionToolchainPins.DaprCliVersion` and `CompositionToolchainPins.DaprRuntimeVersion`). A drifted or missing ambient installation can launch incompatible native sidecars against catalog-pinned Sentry, placement, and scheduler containers.

**Approach:** Add an ambient Dapr catalog-version preflight (`PlatformAmbientDaprPreflight`) invoked by the file entry (`apphost.cs` via `PlatformAppModel.ComposeEntry(builder, validateAmbientDaprTools: true)`) across all local-run file-entry topologies (default declaration composition, Works preview, and Development Agents wrappers) whenever no explicit Dapr home is selected. Fail closed before creating workspaces, allocating ports, or adding resources, while keeping pinned `HEXALITH_DAPR_HOME`/`RunPlan.DaprHome` launches unblocked and preserving all existing in-process model tests.

## Boundaries & Constraints

**Always:**
- Read expected Dapr CLI and runtime versions directly from `CompositionToolchainPins.DaprCliVersion` and `CompositionToolchainPins.DaprRuntimeVersion` and parse `dapr --version` output with `CompositionPrerequisiteProbe.ParseDaprVersions`.
- Treat null, empty, or whitespace `HEXALITH_DAPR_HOME` (when `RunPlan.DaprHome` is also absent/whitespace) as ambient global Dapr selection.
- Validate both ambient `dapr --version` (with `DAPR_RUNTIME_PATH` set to the resolved ambient home, requiring exact CLI and Runtime version matches) and `{ambientHome}/.dapr/bin/daprd[.exe] --version` (requiring file existence and exact Runtime version match) using a bounded 20-second process probe via `CompositionProcess`.
- Fail closed with `InvalidDataException` before creating run directories, allocating ports, or adding resources to `builder.Resources`; include expected vs observed versions (or missing/timeout/exit failure) and recommend setting `HEXALITH_DAPR_HOME` or installing catalog-matching Dapr tools.
- Skip ambient probing when `options.RunPlan?.DaprHome` or `HEXALITH_DAPR_HOME` is explicitly provided, or when `builder.ExecutionContext.IsRunMode` is `false` (e.g., `Platform:Hosted:Enabled` / `aspire publish`).
- Keep `PlatformAppModel.ComposeEntry(builder)`, `PlatformAppModel.Compose(builder)`, `PlatformAppModel.Compose(builder, options)`, `WorksPreviewModel.Compose(builder)`, and `AgentsHostComposition.TryCompose(builder)` defaulting `validateAmbientDaprTools` to `false` so existing in-process model tests without ambient Dapr remain green.
- Place all new unit and composition tests in a dedicated untracked test class `tests/Hexalith.Platform.Composition.Tests/PlatformAmbientDaprPreflightTests.cs` so no `requiredCount`-tracked class in `eng/tuple-ci-{current,base,extension}-suites.json` changes test count.

**Never:**
- Never weaken, duplicate, or hardcode Builds catalog Dapr versions in Platform source.
- Never allow `AgentsHostComposition.TryCompose` to swallow an ambient Dapr preflight refusal into `DependencyNotAvailable: EXT-HOST-1`.
- Never add a new `.csproj` file, commit changes, modify `.agents/skills/hexalith-sign-decision/SKILL.md` or `evals/`, or modify `references/*` submodules.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| DW-780-1 | Pinned `HEXALITH_DAPR_HOME` or `RunPlan.DaprHome` | Non-whitespace `HEXALITH_DAPR_HOME` or `RunPlan.DaprHome`, `validateAmbientDaprTools: true` | Preflight returns immediately without executing `dapr` or `daprd` probes | No error |
| DW-780-2 | Matching ambient global Dapr CLI and runtime | No `HEXALITH_DAPR_HOME`, `dapr --version` reports catalog CLI + runtime, `{ambientHome}/.dapr/bin/daprd --version` reports catalog runtime | Preflight succeeds; composition adds resources with `RuntimePath = ambientHome` | No error |
| DW-780-3 | Ambient Dapr CLI version mismatch | No `HEXALITH_DAPR_HOME`, `dapr --version` reports different CLI version (e.g., `1.18.2`) | Throws `InvalidDataException` naming expected CLI version, observed CLI version, and `HEXALITH_DAPR_HOME`; `builder.Resources` stays empty | Fail closed |
| DW-780-4 | Ambient Dapr runtime mismatch in `dapr --version` | No `HEXALITH_DAPR_HOME`, `dapr --version` reports catalog CLI but different runtime (e.g., `1.19.3` or `n/a`) | Throws `InvalidDataException` naming expected runtime, observed runtime, and `HEXALITH_DAPR_HOME`; `builder.Resources` stays empty | Fail closed |
| DW-780-5 | Ambient `dapr` CLI missing, non-zero exit, or timeout | No `HEXALITH_DAPR_HOME`, `dapr --version` has `Started: false`, `ExitCode != 0`, or `TimedOut: true` | Throws `InvalidDataException` naming failure mode, expected catalog versions, and `HEXALITH_DAPR_HOME`; `builder.Resources` stays empty | Fail closed |
| DW-780-6 | Ambient `daprd` missing or version mismatch / failure | `dapr --version` matches catalog, but `{ambientHome}/.dapr/bin/daprd[.exe]` is absent, reports wrong version, exits non-zero, or times out | Throws `InvalidDataException` naming `daprd` path, expected vs observed runtime, and `HEXALITH_DAPR_HOME`; `builder.Resources` stays empty | Fail closed |
| DW-780-7 | Whitespace `HEXALITH_DAPR_HOME` | `HEXALITH_DAPR_HOME = "   "` and `RunPlan` is null | Treated as unset (ambient fallback); preflight executes and `RuntimePath` resolves to `ambientHome` / `UserProfile` | Fail closed on mismatch |
| DW-780-8 | Publish mode or default in-process callers | `IsRunMode == false` with `validateAmbientDaprTools: true`, OR `validateAmbientDaprTools: false` | Ambient preflight is skipped; zero probes run | No error |

</intent-contract>

## Code Map

- `src/Hexalith.Platform.Composition/PlatformAmbientDaprPreflight.cs` -- New internal static class owning `ResolveSelectedDaprHome`, `ValidateIfAmbient`, `ExceptionMarker`, bounded 20s `CompositionProcess` probing of ambient `dapr --version` (with `DAPR_RUNTIME_PATH`) and `{ambientHome}/.dapr/bin/daprd[.exe] --version` against `CompositionToolchainPins.{DaprCliVersion,DaprRuntimeVersion}`.
- `src/Hexalith.Platform.Composition/PlatformCompositionOptions.cs` -- Add `[JsonIgnore] internal` properties `ValidateAmbientDaprTools`, `AmbientDaprHome`, `AmbientDaprProbeRunner` (default `CompositionProcess.RunAsync`), and `AmbientDaprFileExists` (default `File.Exists`), matching existing `ImageProbeRunner`.
- `src/Hexalith.Platform.Composition/PlatformAppModel.cs` -- Add `public static void ComposeEntry(IDistributedApplicationBuilder builder, bool validateAmbientDaprTools)` and internal testable overload forwarding preflight controls to `ComposeFileEntry`, `WorksPreviewModel.Compose`, and `AgentsHostComposition.TryCompose`; in `Compose`, resolve `selectedDaprHome` via `PlatformAmbientDaprPreflight.ResolveSelectedDaprHome` and invoke `ValidateIfAmbient` right before creating the rendered workspace / allocating ports / adding resources.
- `src/Hexalith.Platform.Composition/WorksPreviewModel.cs` -- Add internal overload accepting `validateAmbientDaprTools` and probe seams; resolve `selectedDaprHome` via `PlatformAmbientDaprPreflight.ResolveSelectedDaprHome`, validate before port allocation / workspace creation when `validateAmbientDaprTools && builder.ExecutionContext.IsRunMode`, and reuse resolved `daprHome` for `RuntimePath`.
- `src/Hexalith.Platform.Composition/AgentsHostComposition.cs` -- Thread `validateAmbientDaprTools` and probe seams through internal `TryCompose` / `ComposeCore` / `ComposePlatformDevelopmentTopology`; validate before port allocation / workspace creation when `validateAmbientDaprTools && builder.ExecutionContext.IsRunMode`, reuse resolved `daprHome`, and exclude `PlatformAmbientDaprPreflight.ExceptionMarker` from `TryCompose`'s catch-and-return-false handler.
- `apphost.cs` -- Change line 22 from `PlatformAppModel.ComposeEntry(builder);` to `PlatformAppModel.ComposeEntry(builder, validateAmbientDaprTools: true);` without altering any `#:sdk`, `#:package`, or `#:project` pin directives.
- `tests/Hexalith.Platform.Composition.Tests/PlatformAmbientDaprPreflightTests.cs` -- New dedicated untracked xUnit v3 / Shouldly test class covering DW-780-1 through DW-780-8 (direct preflight unit matrix + end-to-end `PlatformAppModel.Compose` / `ComposeEntry` + `AgentsHostComposition` / `WorksPreviewModel` refusal-before-resources assertions).
- `_bmad-output/initiative-platform/deferred-work.md` -- Mark only the matching ledger entry (`Add catalog-version preflight for the file entry when it uses ambient global Dapr tools.`) with `status: done 2026-12-13` and a concise `resolution:` line directly beneath its `evidence:` line.

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Composition/PlatformAmbientDaprPreflight.cs` -- Create internal static preflight helper implementing `ResolveSelectedDaprHome` and `ValidateIfAmbient` against `CompositionToolchainPins.{DaprCliVersion,DaprRuntimeVersion}` and `CompositionPrerequisiteProbe.ParseDaprVersions` -- Centralizes ambient Dapr CLI/runtime version verification without duplicating Builds catalog pins.
- [x] `src/Hexalith.Platform.Composition/PlatformCompositionOptions.cs` -- Add `[JsonIgnore] internal` `ValidateAmbientDaprTools`, `AmbientDaprHome`, `AmbientDaprProbeRunner`, and `AmbientDaprFileExists` properties -- Enables deterministic preflight testing and opt-in file-entry enforcement without breaking in-process model tests.
- [x] `src/Hexalith.Platform.Composition/PlatformAppModel.cs` -- Expose `ComposeEntry(IDistributedApplicationBuilder builder, bool validateAmbientDaprTools)` plus internal testable overload, wire `ResolveSelectedDaprHome` and `ValidateIfAmbient` in `Compose` before workspace creation / resource registration, and forward preflight flags to `WorksPreviewModel` and `AgentsHostComposition` -- Enforces fail-closed ambient preflight for the file entry while preserving existing callers.
- [x] `src/Hexalith.Platform.Composition/WorksPreviewModel.cs` -- Add internal preflight-enabled overload, run `ValidateIfAmbient` before port allocation / workspace creation, and reuse `ResolveSelectedDaprHome` for `RuntimePath` -- Prevents unvalidated ambient Dapr fallback in the file entry's Works preview branch.
- [x] `src/Hexalith.Platform.Composition/AgentsHostComposition.cs` -- Thread ambient preflight into `ComposePlatformDevelopmentTopology` before port allocation / workspace creation, reuse `ResolveSelectedDaprHome`, and prevent `TryCompose` from swallowing preflight refusals -- Prevents unvalidated ambient Dapr fallback in the file entry's Development Agents branch.
- [x] `apphost.cs` -- Call `PlatformAppModel.ComposeEntry(builder, validateAmbientDaprTools: true);` -- Activates ambient Dapr catalog-version preflight on actual file-entry launches.
- [x] `tests/Hexalith.Platform.Composition.Tests/PlatformAmbientDaprPreflightTests.cs` -- Add comprehensive unit and composition tests covering DW-780-1 through DW-780-8 including zero-resource/zero-workspace side effects on failure -- Proves fail-closed behavior and no regressions without altering any tuple-CI tracked class test count.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- Add `status: done 2026-12-13` and `resolution:` directly beneath the `evidence:` line of `Add catalog-version preflight for the file entry when it uses ambient global Dapr tools.` -- Closes the deferred-work item.

**Acceptance Criteria:**
- DW-780-AC1: WHEN `apphost.cs` (or `PlatformAppModel.ComposeEntry(builder, validateAmbientDaprTools: true)`) composes a local run without `HEXALITH_DAPR_HOME` (unset, empty, or whitespace) and ambient `dapr --version` or `{UserProfile}/.dapr/bin/daprd --version` is missing, fails, times out, or differs from `CompositionToolchainPins.{DaprCliVersion,DaprRuntimeVersion}`, the system shall throw `InvalidDataException` naming expected vs observed versions and recommending `HEXALITH_DAPR_HOME` before adding any resource or creating any run workspace.
- DW-780-AC2: WHEN `options.RunPlan?.DaprHome` or `HEXALITH_DAPR_HOME` is explicitly provided (non-whitespace), the system shall not probe ambient global Dapr tools and shall preserve pinned tool wiring.
- DW-780-AC3: WHEN existing in-process model tests invoke `PlatformAppModel.ComposeEntry(builder)`, `PlatformAppModel.Compose(builder)`, or `PlatformAppModel.Compose(builder, options)` without enabling ambient preflight (including `FileEntryWithoutDaprHomeSelectsTheUserProfileForEverySidecarAsync`), all existing tests shall pass cleanly regardless of whether ambient Dapr is installed or version-matched on the host.
- DW-780-AC4: `dotnet build src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj -c Release --nologo`, `dotnet build apphost.cs -p:TreatWarningsAsErrors=true`, `python3 eng/verify-platform-pins.py`, `PYTHONPATH=eng python3 -B -m unittest eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py eng/test_current_catalog_view.py`, and `git diff --check` shall all succeed cleanly.

## Implementation Notes

- Implemented via `route: full` (`route_source: auto`, `risk: medium`) by Plan Implementer subagent (`56986edd-c813-4367-af4e-23a07d1bff5f`) and verified against the full unified diff.
- `PlatformAppModelTests` has a pre-existing source-mode baseline mismatch on `HEAD` (`references/Hexalith.EventStore/module/hexalith.module-manifest.v2.json` declares `EventStore:OperationalStateStoreComponentPath` and `EventStore:ResiliencyConfigPath`, which are absent from `src/Hexalith.Platform.Composition/Declarations/local-profile.json`); `PlatformAmbientDaprPreflightTests` supplies those keys in its own options/fixture so end-to-end `Compose`/`ComposeRun`/`ComposeEntry` paths are exercised cleanly without touching out-of-scope files.

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 1 findings — high 0, medium 1, low 0, false 0, maybe-false 0
- findings:
  - `medium` `patch` `tests/Hexalith.Platform.Composition.Tests/PlatformAmbientDaprPreflightTests.cs:14, 459-484, 560-592, 609-641` snapshotted process-shared temp directories (`{TempPath}/hexalith-platform`, `{TempPath}/hexalith-agents-host`, `{TempPath}/hexalith-works-preview`) before/after composition, creating a parallel-collection race against `AgentsComposedHostWiringTests`, `AgentsHostCompositionTests`, and `TimesheetsHostBindingTests` (meanwhile `HEXALITH_DAPR_HOME` is already serialized with every other `HEXALITH_DAPR_HOME`-mutating test class via `[Collection("Platform file entry")]` and those three parallel classes do not inspect `HEXALITH_DAPR_HOME`/`RuntimePath`) — patched by re-engaging the Plan Implementer (`56986edd-c813-4367-af4e-23a07d1bff5f`) to replace the shared temp-root snapshots in all four refusal tests with isolated per-test `Dapr:Mtls:CertificateDirectory` non-creation checks (`Directory.Exists(certParent).ShouldBeFalse()`), `builder.Resources.ShouldBeEmpty()`, unchanged `IHostedService` count, and `PlatformCompositionWorkspace` non-registration assertions.

## Design Notes

- **Why `validateAmbientDaprTools` is opted in by `apphost.cs` rather than unconditional in `Compose(builder, options)`:** Existing in-process model tests (including `PlatformRunIsolationReviewTests.FileEntryWithoutDaprHomeSelectsTheUserProfileForEverySidecarAsync`, `PlatformFourthReviewTests.FileEntryResolvesDefaultMappingAndComposesSevenServers`, and `tuple-ci.yml` suites) invoke `ComposeEntry(builder)` and `Compose(builder, options)` without `HEXALITH_DAPR_HOME` on hosts where ambient `dapr` is absent or drifted. Opting in from `apphost.cs` via `ComposeEntry(builder, validateAmbientDaprTools: true)` enforces preflight on every real file-entry launch while keeping model tests deterministic and CI-safe.
- **Why both `dapr --version` and `daprd --version` are checked (but not `placement`/`scheduler`):** Platform's file entry runs Sentry, placement, and scheduler as catalog-pinned Docker containers (`DaprSelfHostedMtls`), while using `dapr` CLI conventions and executing native `{ambientHome}/.dapr/bin/daprd` directly in `DaprSelfHostedMtls.BindGeneratedSidecar`. Passing `DAPR_RUNTIME_PATH = ambientHome` to `dapr --version` ensures the CLI inspects the exact home Platform will pass as `RuntimePath`.
- **Line endings:** `PlatformAppModel.cs`, `PlatformCompositionOptions.cs`, and `WorksPreviewModel.cs` already have `cr-at-eol` rules in `.gitattributes`; `apphost.cs`, `AgentsHostComposition.cs`, and new `.cs` files use LF.

## Verification

**Commands:**
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-class Hexalith.Platform.Composition.Tests.PlatformAmbientDaprPreflightTests` -- expected: all new preflight tests pass
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-class Hexalith.Platform.Composition.Tests.PlatformAppModelTests` -- expected: all existing `PlatformAppModelTests` (including `PlatformDaprToolchainTests`, `PlatformRunIsolationReviewTests`, `PlatformFourthReviewTests`) pass with zero regressions
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-class Hexalith.Platform.Composition.Tests.PlatformFileEntryMappingTests --filter-class Hexalith.Platform.Composition.Tests.PlatformRunnerConfigurationTests --filter-class Hexalith.Platform.Composition.Tests.PortableDevelopmentCompositionTests --filter-class Hexalith.Platform.Composition.Tests.AcceptedLaunchBoundaryTests --filter-class Hexalith.Platform.Composition.Tests.AgentsComposedHostWiringTests --filter-class Hexalith.Platform.Composition.Tests.AgentsHostCompositionTests` -- expected: all related tests pass
- `dotnet build src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj -c Release --nologo` -- expected: exit code 0, zero errors
- `dotnet build apphost.cs -p:TreatWarningsAsErrors=true --nologo` -- expected: exit code 0, zero errors
- `python3 eng/verify-platform-pins.py` -- expected: exit code 0, pins match Builds
- `PYTHONPATH=eng python3 -B -m unittest eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py eng/test_current_catalog_view.py` -- expected: all tests pass
- `git diff --check` -- expected: exit code 0, no output

## Auto Run Result

Status: built

- **Summary:** Added catalog-version preflight (`PlatformAmbientDaprPreflight`) for the file AppHost entry (`apphost.cs`) whenever local run composition falls back to ambient global Dapr tools (`HEXALITH_DAPR_HOME` and `RunPlan.DaprHome` absent or whitespace). Validates both ambient `dapr --version` (with `DAPR_RUNTIME_PATH` set to the resolved ambient home) and `{ambientHome}/.dapr/bin/daprd[.exe] --version` against `CompositionToolchainPins.{DaprCliVersion,DaprRuntimeVersion}` via bounded 20s `CompositionProcess` probes, failing closed before workspace creation, port allocation, or resource registration across default, Works preview, and Development Agents file-entry paths, while keeping pinned runs, publish mode, and existing in-process model tests unblocked.
- **Files changed:**
  - `src/Hexalith.Platform.Composition/PlatformAmbientDaprPreflight.cs` -- Added internal preflight helper (`ResolveSelectedDaprHome`, `ValidateIfAmbient`, `ExceptionMarker`) bound to `CompositionToolchainPins` and `CompositionPrerequisiteProbe.ParseDaprVersions`.
  - `src/Hexalith.Platform.Composition/PlatformCompositionOptions.cs` -- Added `[JsonIgnore] internal` `ValidateAmbientDaprTools`, `AmbientDaprHome`, `AmbientDaprProbeRunner`, and `AmbientDaprFileExists`.
  - `src/Hexalith.Platform.Composition/PlatformAppModel.cs` -- Added `ComposeEntry(IDistributedApplicationBuilder, bool validateAmbientDaprTools)` plus internal testable overload, wired `ResolveSelectedDaprHome` and `ValidateIfAmbient` before workspace/port/resource side effects, and forwarded preflight controls to Works and Agents branches.
  - `src/Hexalith.Platform.Composition/WorksPreviewModel.cs` -- Added internal preflight-enabled `Compose` overload, validated ambient tools before port allocation/workspace creation, and reused resolved `daprHome` for sidecar `RuntimePath`.
  - `src/Hexalith.Platform.Composition/AgentsHostComposition.cs` -- Threaded ambient preflight into `ComposePlatformDevelopmentTopology` before port allocation/workspace creation, reused resolved `daprHome`, and prevented `TryCompose` from swallowing ambient preflight refusals.
  - `apphost.cs` -- Updated line 22 to `PlatformAppModel.ComposeEntry(builder, validateAmbientDaprTools: true);`.
  - `tests/Hexalith.Platform.Composition.Tests/PlatformAmbientDaprPreflightTests.cs` -- Added dedicated untracked test class (29 tests) covering DW-780-1 through DW-780-8.
  - `_bmad-output/initiative-platform/deferred-work.md` -- Marked the matching ledger entry (`Add catalog-version preflight for the file entry when it uses ambient global Dapr tools.`) `status: done 2026-12-13` with `resolution:`.
- **Review findings breakdown:** 1 finding from `quick` lens — 1 `medium` patched (isolated per-test refusal side-effect assertions replacing shared temp-directory snapshots), 0 deferred, 0 rejected.
- **Follow-up review recommendation:** `false` (patched counts by verdict: high 0, medium 1, low 0).
- **Verification performed:**
  - `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-class Hexalith.Platform.Composition.Tests.PlatformAmbientDaprPreflightTests` — Passed (29/29, 0 failed, 0 skipped).
  - `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj --no-build -- --filter-class Hexalith.Platform.Composition.Tests.PlatformFileEntryMappingTests --filter-class Hexalith.Platform.Composition.Tests.PlatformRunnerConfigurationTests --filter-class Hexalith.Platform.Composition.Tests.PortableDevelopmentCompositionTests --filter-class Hexalith.Platform.Composition.Tests.AcceptedLaunchBoundaryTests --filter-class Hexalith.Platform.Composition.Tests.AgentsComposedHostWiringTests --filter-class Hexalith.Platform.Composition.Tests.AgentsHostCompositionTests --filter-class Hexalith.Platform.Composition.Tests.DaprSidecarOwnershipTests --filter-class Hexalith.Platform.Composition.Tests.PlatformPartiesRunProofTests --filter-class Hexalith.Platform.Composition.Tests.PlatformFixturePackageQualificationTests` — Passed (135/135, 0 failed, 0 skipped).
  - `dotnet build src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj -c Release --nologo` — Passed (0 warnings, 0 errors).
  - `dotnet build apphost.cs -p:TreatWarningsAsErrors=true --nologo` — Passed (0 errors).
  - `python3 eng/verify-platform-pins.py` — Passed (`Platform file AppHost SDK, mapped EventStore hosting references and Dapr pins match Builds.`).
  - `PYTHONPATH=eng python3 -B -m unittest eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py eng/test_current_catalog_view.py` — Passed (20/20 OK).
  - `git diff --check -- apphost.cs src/Hexalith.Platform.Composition/ tests/Hexalith.Platform.Composition.Tests/ _bmad-output/initiative-platform/deferred-work.md` — Passed (exit code 0).
- **Residual risks:**
  - Pre-existing baseline mismatch on `HEAD` in `PlatformAppModelTests` (`references/Hexalith.EventStore/module/hexalith.module-manifest.v2.json` declares `EventStore:OperationalStateStoreComponentPath` and `EventStore:ResiliencyConfigPath`, which are absent from `Declarations/local-profile.json`) remains out of scope; `PlatformAmbientDaprPreflightTests` supplies those keys in its own fixture to exercise end-to-end `Compose`/`ComposeRun`/`ComposeEntry` paths cleanly.
  - Changes are intentionally left uncommitted per parent orchestrator constraint #7 so the orchestrator can inspect and commit them alongside workspace hygiene checks.
