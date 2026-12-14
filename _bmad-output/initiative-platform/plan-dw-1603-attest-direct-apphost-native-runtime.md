---
title: 'Attest selected native daprd runtime version for direct file AppHost runs'
type: bugfix
status: built
deferred_work_line: 1603
source_spec: '_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md'
date: '2026-12-14'
baseline_revision: '69b973083f5fa3a8cc330d1d220f616b40b47374'
---

## Problem

Deferred-work ledger item L1603 (R2-B4): When the file AppHost (`apphost.cs`) launches directly (`options.RunPlan is null`) with `HEXALITH_DAPR_HOME` configured, `PlatformAmbientDaprPreflight.ValidateIfAmbient` exited immediately whenever `selectedDaprHome` was non-empty. Unlike runner-owned Builds runs (`options.RunPlan is not null`), which verify the selected Dapr home through `CompositionPrerequisiteProbe`, direct file AppHost runs selected `{HEXALITH_DAPR_HOME}/.dapr/bin/daprd[.exe]` without running `daprd --version` and attesting that its native runtime version matched the Builds catalog pin (`CompositionToolchainPins.DaprRuntimeVersion`).

## Changes

- `src/Hexalith.Platform.Composition/PlatformAmbientDaprPreflight.cs`
  - Added `isRunnerOwned` parameter (default `false`) to `ValidateIfAmbient` so runner-owned runs (`options.RunPlan is not null`) remain skipped, while direct file AppHost runs (`validateAmbientDaprTools: true`, `isRunMode: true`, `isRunnerOwned: false`) always attest the native runtime.
  - Extracted `NativeRuntimePath(string daprHome)` (`{daprHome}/.dapr/bin/daprd[.exe]`) and shared `ValidateNativeRuntime(...)` helper.
  - When `selectedDaprHome` is configured on a direct run, attest `{selectedDaprHome}/.dapr/bin/daprd[.exe] --version` against `CompositionToolchainPins.DaprRuntimeVersion` via the same bounded 20s process execution and fail-closed `InvalidDataException` (`ExceptionMarker`) diagnostics when `daprd` is missing, fails to start, times out, exits non-zero, returns empty/unparseable output, or mismatches the catalog pin — without invoking ambient `dapr --version`.
  - Preserved ambient global CLI + native `daprd` validation when `selectedDaprHome` is unset/whitespace, and preserved all existing `apphost.cs` source/package pins unchanged.
- `src/Hexalith.Platform.Composition/PlatformAppModel.cs`
  - Passed `isRunnerOwned: options.RunPlan is not null` to `PlatformAmbientDaprPreflight.ValidateIfAmbient` (before workspace creation, port allocation, certificate creation, and resource registration).
- `src/Hexalith.Platform.Composition/WorksPreviewModel.cs`
  - Passed `isRunnerOwned: false` explicitly to `PlatformAmbientDaprPreflight.ValidateIfAmbient`.
- `src/Hexalith.Platform.Composition/AgentsHostComposition.cs`
  - Passed `isRunnerOwned: false` explicitly to `PlatformAmbientDaprPreflight.ValidateIfAmbient` (retaining `ExceptionMarker` propagation so selected-runtime refusals are never swallowed into `DependencyNotAvailable: EXT-HOST-1`).
- `src/Hexalith.Platform.Composition/PlatformCompositionOptions.cs`
  - Updated XML doc comment on `ValidateAmbientDaprTools`.
- `tests/Hexalith.Platform.Composition.Tests/PlatformAmbientDaprPreflightTests.cs`
  - Updated and expanded preflight tests (45 total cases) covering: runner-owned skip (`isRunnerOwned: true` and `PlatformAppModel.ComposeRun`), direct-run selected `daprd --version` attestation success (mocked and real executable script on Unix), direct-run refusal on `missing`, `mismatch`, `empty`, `unparseable`, `not-started`, `non-zero`, and `timed-out` across `ValidateIfAmbient`, `PlatformAppModel.Compose`, and `PlatformAppModel.ComposeEntry` (default mapping, Works preview, and Development Agents branches) before creating workspaces, certificates, hosted services, or resources.
- `_bmad-output/initiative-platform/deferred-work.md`
  - Marked L1603 (`Attest the selected native runtime version for direct file AppHost runs.`) `status: done 2026-12-14`.

## Verification

- `dotnet build -c Release -p:TreatWarningsAsErrors=true tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj` (0 errors)
- `dotnet build -c Release -p:TreatWarningsAsErrors=true apphost.cs` (0 warnings, 0 errors)
- `python3 -B eng/verify-platform-pins.py` -> OK
- `dotnet tests/Hexalith.Platform.Composition.Tests/bin/Release/net11.0/Hexalith.Platform.Composition.Tests.dll -class Hexalith.Platform.Composition.Tests.PlatformAmbientDaprPreflightTests` -> 45 passed, 0 failed, 0 skipped
- `dotnet tests/Hexalith.Platform.Composition.Tests/bin/Release/net11.0/Hexalith.Platform.Composition.Tests.dll -class Hexalith.Platform.Composition.Tests.PlatformCompositionWorkspaceFailureDiagnosticsTests -class Hexalith.Platform.Composition.Tests.AgentsComposedHostWiringTests -class Hexalith.Platform.Composition.Tests.AgentsHostCompositionTests` -> 39 passed, 0 failed, 0 skipped
- `dotnet tests/Hexalith.Platform.Composition.Tests/bin/Release/net11.0/Hexalith.Platform.Composition.Tests.dll -method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.EndpointSubscriberRetainsDiagnosticsForAnyStartupFailureAsync -method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.FailureMarkerWriteNeverReplacesTheCompositionFailure` -> 2 passed, 0 failed, 0 skipped (note: the other 3 methods in `PlatformDaprToolchainTests.cs` fail due to pre-existing local `references/Hexalith.EventStore` drift on `EventStore:OperationalStateStoreComponentPath`)
- `dotnet build -c Release -p:TreatWarningsAsErrors=true tests/Hexalith.Platform.Works.Tests/Hexalith.Platform.Works.Tests.csproj` (0 errors)
- `dotnet tests/Hexalith.Platform.Works.Tests/bin/Release/net11.0/Hexalith.Platform.Works.Tests.dll -method Hexalith.Platform.Works.Tests.WorksPreviewModelTests.WorksPreviewComposesItsPreservedGraphWithoutDeclarationServers -method Hexalith.Platform.Works.Tests.WorksPreviewModelTests.WorksPreviewDisposalPurgesDefaultCredentialsWhileRetainingFailedWorkspaceDiagnosticsAsync` -> 6 passed, 0 failed, 0 skipped
- `PYTHONPATH=eng python3 -B -m unittest eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py -v` -> 12 tests OK
