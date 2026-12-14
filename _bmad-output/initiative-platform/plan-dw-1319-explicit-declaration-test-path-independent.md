---
status: built
deferred_work_line: 1319
source_spec: _bmad-output/implementation-artifacts/spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md
date: 2026-12-14
---

# Build Plan: Make `ExplicitDeclarationKeepsItsWorkspaceAnchorAndValidation` Independent of Test Output Location (DW L1319)

## Problem
`PlatformManifestValidator.ValidateFile` (`references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformManifestValidator.cs:160`) formats the manifest diagnostic source as `Path.GetRelativePath(Directory.GetCurrentDirectory(), fullPath).Replace('\\', '/')`. Because `PlatformFileEntryMappingTests` creates its disposable declaration under `Path.GetTempPath()`, the original absolute-path substring assertion (`refusal.Message.ShouldContain(declaration)`) accidentally passed under `/home/...` (where `../../../../.../tmp/...` still contained `/tmp/...`) and failed under `/tmp/...` worktrees/outputs (where `Path.GetRelativePath` strips the shared `/tmp` prefix).

An earlier remediation (`82877edf`) switched line 82 to `Path.GetRelativePath(Directory.GetCurrentDirectory(), declaration)`, but left two gaps:
1. It omitted `.Replace('\\', '/')`, diverging from `PlatformManifestValidator.ValidateFile`'s forward-slash normalization on Windows.
2. It relied on a loose substring check rather than asserting the exact normalized diagnostic source prefix and verifying that the reported source resolves back to `Path.GetFullPath(declaration)` from the working directory, and the deferred-work ledger entry remained `open`.

## Changes
1. **`tests/Hexalith.Platform.Composition.Tests/PlatformFileEntryMappingTests.cs`**:
   - Hardened `ExplicitDeclarationKeepsItsWorkspaceAnchorAndValidation` to capture `workingDirectory = Directory.GetCurrentDirectory()`, compute `expectedSource = Path.GetRelativePath(workingDirectory, Path.GetFullPath(declaration)).Replace('\\', '/')`, extract the exact diagnostic source prefix before `": "`, assert `reportedSource.ShouldBe(expectedSource)`, verify `Path.GetFullPath(reportedSource, workingDirectory).ShouldBe(Path.GetFullPath(declaration))`, and assert `refusal.Message.ShouldStartWith($"{expectedSource}: schema: Platform enrollment requires major 2")`.
   - Verified no other test in `PlatformFileEntryMappingTests` has the same CWD-relative path assertion fragility (`PlatformFileEntryMappingTests` is not tracked in `eng/tuple-ci-*-suites.json` and retains its exact 5-case count).
2. **`_bmad-output/initiative-platform/deferred-work.md`**:
   - Closed the original line-1319 entry with `status: done 2026-12-14` and resolution summary.

## Verification
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -p:TreatWarningsAsErrors=true -- --filter-class Hexalith.Platform.Composition.Tests.PlatformFileEntryMappingTests`: 5/5 passed
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -c Release -p:UseHexalithProjectReferences=false -p:TreatWarningsAsErrors=true -- --filter-class Hexalith.Platform.Composition.Tests.PlatformFileEntryMappingTests`: 5/5 passed
- Relocated Debug and Release test assemblies copied into `/tmp/dw-1319-relocated-{Debug,Release}-*` and executed from `/tmp/...` (`dotnet <tmp_dir>/Hexalith.Platform.Composition.Tests.dll -method '*ExplicitDeclarationKeepsItsWorkspaceAnchorAndValidation'`): 1/1 passed (Debug) and 1/1 passed (Release)
- `PYTHONPATH=eng python3 -B -m unittest -v eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py`: 12/12 passed
