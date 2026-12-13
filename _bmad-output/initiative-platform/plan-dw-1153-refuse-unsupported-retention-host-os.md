---
status: built
deferred_work_line: 1153
finding_id: R5-B10
source_spec: _bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md
date: 2026-12-13
---

# Build Plan: Refuse Unsupported Retention Host Operating Systems Before Resource Creation (DW L1153 / R5-B10)

## Problem
`PlatformRetentionProfile.Select(CompositionRunPlan, string)` accepted non-Linux host operating systems even though `PlatformRetentionProfile.ObserveAsync` and `PlatformMappedArtifact.Hash` rely on Linux `/proc` process, environment, and `statx` mapped-artifact observations. Verifying a `linux/amd64` OCI runtime archive via `CompositionRuntimeArtifactVerifier` checks the artifact manifest, not the local host operating system, allowing non-Linux hosts to create retention resources (`memories-retention-postgresql`, TLS certificates, rendered components, and service registrations) before observation fails or silently skips `/proc` inspection.

## Changes
1. **`src/Hexalith.Platform.Composition/PlatformRetentionProfile.cs`**:
   - Added `internal const string UnsupportedHostOperatingSystemMessage` explaining that the local PostgreSQL retention experiment requires a Linux host because observation relies on Linux `/proc` process, environment, and mapped-artifact verification.
   - Added a thread-safe, parallel-test-safe `internal` overload `Select(CompositionRunPlan plan, string platformRoot, Func<bool>? isSupportedHostOperatingSystem)` (with the public 2-argument `Select` delegating with `null`, defaulting to `OperatingSystem.IsLinux`) that fails closed with `PlatformNotSupportedException` when `memories/functional-retention` is selected on a non-Linux host, while returning `null` for non-retention plans so non-retention runs remain unaffected.
   - Added per-instance `internal Func<bool> IsSupportedHostOperatingSystem { get; set; }` (initialized from `Select` / `OperatingSystem.IsLinux`) and `internal void EnsureSupportedHostOperatingSystem()`, enforced at the start of `Prepare(...)`, `AddResource(...)`, and `ObserveAsync(...)` so no files, containers, or observations proceed on an unsupported host.
2. **`src/Hexalith.Platform.Composition/PlatformAppModel.cs`**:
   - Threaded an optional `Func<bool>? isRetentionHostOperatingSystemSupported = null` parameter on `internal static void ComposeRun(...)` into `PlatformRetentionProfile.Select(plan, root, isRetentionHostOperatingSystemSupported)` before any resources, services, or workspace directories are created.
   - Added `options.RetentionProfile.EnsureSupportedHostOperatingSystem()` at the start of `PlatformAppModel.Compose(...)` before registering `ICompositionTestObservationProvider` or adding resources.
3. **`tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs`** and **`tests/Hexalith.Platform.Composition.Tests/PlatformRetentionObservationTests.cs`**:
   - Added deterministic, offline unit tests verifying:
     - `PlatformRetentionProfile.Select` refuses non-Linux hosts with `PlatformNotSupportedException` while accepting Linux hosts and preserving `OperatingSystem.IsLinux` by default.
     - Non-retention plans (`SelectedTest = null`, other test name, or other module) return `null` on non-Linux hosts without blocking composition.
     - `PlatformAppModel.ComposeRun` with `memories/functional-retention` on a non-Linux host throws `PlatformNotSupportedException` before adding any resources, registering `ICompositionTestObservationProvider`, or writing `platform-components`.
     - `PlatformAppModel.ComposeRun` without retention succeeds when the retention host OS predicate is `false`.
     - `PlatformAppModel.Compose`, `PlatformRetentionProfile.Prepare`, and `PlatformRetentionProfile.AddResource` fail closed on unsupported hosts before adding resources or creating retention files.
     - `PlatformRetentionProfile.ObserveAsync` refuses unsupported hosts with `PlatformNotSupportedException` before writing `access.json`, calling `docker`, or invoking `RuntimeArtifactVerifier` (even with a `linux/amd64` OCI artifact), and `SelectedProfilePreservesProductionObservationDefaults` asserts `IsSupportedHostOperatingSystem == OperatingSystem.IsLinux`.

## Verification
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -p:TreatWarningsAsErrors=true -- --filter-class Hexalith.Platform.Composition.Tests.PlatformRetentionObservationTests` (Debug & Release `-p:UseHexalithProjectReferences=false`): 32/32 passed
- Targeted `PlatformRetentionProfileTests.cs` (`PlatformAppModelTests` retention methods) in Debug (`-p:TreatWarningsAsErrors=true`) and Release (`-c Release -p:UseHexalithProjectReferences=false -p:TreatWarningsAsErrors=true`): 39/39 passed
- `PlatformMappedArtifactTests` + `PlatformDaprBindingsTests` + `RetentionDiscoveryWorkaroundRefusesAnUnboundResolver` (Release): 1/1 and 3/3 passed
- `PYTHONPATH=eng python3 -B -m unittest eng/test_current_catalog_view.py eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py`: 20/20 passed
