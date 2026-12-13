---
title: 'Add deterministic offline unit tests for PlatformRetentionProfile.ObserveAsync'
type: chore
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: '40f38c005fbd45699d4056afb9b2fc8b19e894bb'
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
  - src/Hexalith.Platform.Composition/PlatformRetentionProfile.cs
  - src/Hexalith.Platform.Composition/PlatformMappedArtifact.cs
  - tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs
  - _bmad-output/initiative-platform/deferred-work.md
warnings:
  - oversized
deferred: []
---

<intent-contract>

## Intent

**Problem:** `PlatformRetentionProfile.ObserveAsync` in `src/Hexalith.Platform.Composition/PlatformRetentionProfile.cs` has zero unit test coverage because it reads `/proc` directly, spawns `docker` subprocesses, and verifies an immutable OCI tar archive. Existing helper tests cannot detect regressions in process-tree traversal, environment/artifact hashing, deleted-mapping refusal, `access.json` filtering/permissions, sidecar runtime verification, or `BoundBackendImage` enforcement inside `ObserveAsync`.

**Approach:** Introduce minimal `internal` testability seams on `PlatformRetentionProfile` (`ProcRoot`, `ProcessRunner`, `RuntimeArtifactVerifier`) and `PlatformMappedArtifact.Hash` (`procRoot = "/proc"`) whose defaults preserve the production Linux/Docker/OCI path unchanged. Add a dedicated untracked test class `PlatformRetentionObservationTests` in `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionObservationTests.cs` exercising `ObserveAsync` end-to-end offline using a synthetic procfs tree, real candidate files with real Linux `statx` inode/device correlation, real symlinks, an in-process Aspire `ResourceNotificationService`, and stubbed Docker/OCI delegates, then mark only the matching L1013 entry in `_bmad-output/initiative-platform/deferred-work.md` done.

## Boundaries & Constraints

**Always:**
- Preserve exact default production behavior when `internal` seams are not overridden (`ProcRoot = "/proc"`, `ProcessRunner = CompositionProcess.RunAsync`, `RuntimeArtifactVerifier = CompositionRuntimeArtifactVerifier.Verify`, `PlatformMappedArtifact.Hash(..., procRoot = "/proc")`).
- Keep `PlatformRetentionProfile` public API unchanged and fail-closed on deleted candidate mappings and unapproved/drifted PostgreSQL image bindings.
- Place all new tests in a new untracked class (`PlatformRetentionObservationTests`) so no `requiredCount`-tracked class in `eng/tuple-ci-{current,base,extension}-suites.json` changes.
- Preserve CRLF endings on modified existing C# files and add matching `.gitattributes` entries so `git diff --check` exits 0.
- Use xUnit v3, Shouldly, file-scoped namespaces, and `sealed` types; keep changes uncommitted.

**Never:**
- Do not add a new `.csproj` file or modify `eng/tuple-ci-*-suites.json`.
- Do not modify `references/*` submodules or write test fixtures into `references/Hexalith.Memories`.
- Do not modify any `deferred-work.md` entry other than original L1001 / current L1013 (`- \`PlatformRetentionProfile.ObserveAsync\` evidence logic is untested (Linux/Docker bound).`).
- Do not commit changes or touch unrelated files.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| OBS-1 | Full happy path | 3 tracked Memories services with allocated `http` endpoints, multi-hop procfs tree, valid `environ`, real mapped DLLs (including duplicate maps lines & unrelated DLLs), `-dapr-cli` child `daprd` symlink, valid tagged or digest-only `docker inspect` + `image inspect` + `TLSv1.3`/`TLSv1.2` `psql`, `RuntimeArtifactVerifier => true` | `IsComplete == true`; all 6 `Endpoints`, `ServiceRetentionSeconds[s] == 3600`, `LoadedArtifactHashes`, deterministic `ObservedCandidateHash`, `ObservedRuntimeHash`, `RuntimeArtifactVerified == true`, `ObservedBackendIdentity`, `PostgresqlContainerId`; `access.json` has `0600` mode and only `APP_API_TOKEN`/`DAPR_API_TOKEN` | No error expected |
| OBS-2 | Deleted candidate mapping | `/proc/<pid>/maps` contains a `<candidate>/Hexalith.Memories*.dll (deleted)` entry | `ObserveAsync` refuses observation | Throws `InvalidDataException` (`"A candidate mapping was deleted."`) |
| OBS-3 | BoundBackendImage rejection | `docker image inspect` returns wrong `RepoDigests`, empty `RepoDigests`, or mismatched `Id` | `ObserveAsync` fails closed before `docker exec` | Throws `InvalidDataException` (`"The loaded PostgreSQL image does not bind the approved digest."`) |
| OBS-4 | Uninspectable/invalid loaded image | `container.Image` not `sha256:<64 hex>`, or `docker image inspect` exits non-zero / times out | `ObserveAsync` fails closed before `docker exec` | Throws `InvalidDataException` |
| OBS-5 | Unavailable or unapproved backend | `docker inspect` fails/times out, wrong run label, unapproved `Config.Image`, or `docker exec psql` fails/returns non-TLS/wrong-version/writable output | `ObservedBackendIdentity == null`, `IsComplete == false`; no `docker exec` on label/requested-image mismatch | Returns partial observation without throwing |
| OBS-6 | Runtime verification negative cases | Default `CompositionRuntimeArtifactVerifier.Verify` (no valid OCI tar), verifier returns `false`, missing sidecar state, or wrong `/proc/<child>/exe` link target | `RuntimeArtifactVerified == false`, `IsComplete == false`; `ObservedRuntimeHash == null` when sidecar coverage is incomplete | Returns partial observation without throwing |
| OBS-7 | Incomplete service/artifact observations | Missing/wrong `environ` key, unallocated `http` endpoint, 0 or 2 matching app PIDs in `ProcessTree`, or missing resource state | `ObservedCandidateHash == null`, partial `ServiceRetentionSeconds`, unallocated endpoint omitted, `IsComplete == false` | Returns partial observation without throwing |

</intent-contract>

## Code Map

- `src/Hexalith.Platform.Composition/PlatformRetentionProfile.cs` -- Target class; `ObserveAsync` (L174-266), `BoundBackendImage` (L274-280), `ProcessTree` (L284-299). Add minimal `internal` seams (`ProcRoot`, `ProcessRunner`, `RuntimeArtifactVerifier`) and `ProcPath` helper. CRLF file.
- `src/Hexalith.Platform.Composition/PlatformMappedArtifact.cs` -- `Hash(int process, string path, string mapping)` (L10-29). Add optional `string procRoot = "/proc"` parameter for line 26 maps re-read; keep `statx` and all validation unchanged. CRLF file.
- `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs` -- Read-only reference for `RetentionPlan()`, `Select`, `Prepare`, `Track`, and Aspire `DistributedApplicationBuilder` setup.
- `tests/Hexalith.Platform.Composition.Tests/PlatformDaprDiagnosticsTests.cs` -- Read-only reference for `ResourceNotificationService.PublishUpdateAsync` in tests.
- `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionObservationTests.cs` -- New untracked test class (LF endings) implementing all `OBS-1`..`OBS-7` test cases.
- `.gitattributes` -- Add CRLF `whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol` entries for `PlatformRetentionProfile.cs` and `PlatformMappedArtifact.cs`.
- `_bmad-output/initiative-platform/deferred-work.md` -- Mark only L1013 (`- \`PlatformRetentionProfile.ObserveAsync\` evidence logic is untested (Linux/Docker bound).`) done.

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Composition/PlatformMappedArtifact.cs` -- Add optional `string procRoot = "/proc"` parameter to `Hash` and use `Path.Combine(procRoot, ...)` for the `/maps` re-read -- Enables real `statx` + SHA-256 verification against a synthetic procfs root without altering existing callers.
- [x] `src/Hexalith.Platform.Composition/PlatformRetentionProfile.cs` -- Add `internal` properties `ProcRoot` (default `"/proc"`), `ProcessRunner` (default `CompositionProcess.RunAsync`), and `RuntimeArtifactVerifier` (default `CompositionRuntimeArtifactVerifier.Verify`), wire them through `ObserveAsync` and instance `ProcessTree` -- Makes `ObserveAsync` deterministically testable offline while preserving exact production defaults.
- [x] `.gitattributes` -- Add CRLF whitespace recognition entries for `PlatformRetentionProfile.cs` and `PlatformMappedArtifact.cs` -- Matches repo convention so `git diff --check` exits 0 without reformatting CRLF files.
- [x] `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionObservationTests.cs` -- Create dedicated untracked xUnit v3 test class covering `OBS-1` through `OBS-7` (including Docker CLI argument assertions, real `statx` maps lines, real `daprd` symlinks, `access.json` `0600` mode/token filtering, and `BoundBackendImage` fail-closed proofs) -- Directly tests `PlatformRetentionProfile.ObserveAsync` end-to-end offline.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- Append indented `status: done 2026-12-13` and `resolution:` lines directly under L1013 only -- Closes the targeted ledger item without touching any other entry.

**Acceptance Criteria:**
- OBS-1: WHEN `PlatformRetentionProfile.ObserveAsync` runs with three tracked Memories services, valid procfs trees/environs/real mapped DLLs, matching `daprd` symlinks, approved PostgreSQL container/image/TLS inspect responses, and a passing runtime verifier, it shall return `IsComplete == true` with all 6 endpoints, `ServiceRetentionSeconds == 3600` for all 3 services, matching `LoadedArtifactHashes`/`ObservedCandidateHash`/`ObservedRuntimeHash`/`ObservedBackendIdentity`/`PostgresqlContainerId`, `RuntimeArtifactVerified == true`, and a `0600` `access.json` containing only `APP_API_TOKEN` and `DAPR_API_TOKEN`.
- OBS-2: WHEN any tracked service's `maps` contains a candidate `Hexalith.Memories*` entry ending with ` (deleted)`, `ObserveAsync` shall throw `InvalidDataException`.
- OBS-3: WHEN `docker image inspect` yields a loaded image rejected by `BoundBackendImage` (wrong digest, empty `RepoDigests`, or mismatched image `Id`), `ObserveAsync` shall throw `InvalidDataException` without invoking `docker exec`.
- OBS-4: WHEN `container.Image` lacks a valid `sha256:` digest or `docker image inspect` fails or times out, `ObserveAsync` shall throw `InvalidDataException` without invoking `docker exec`.
- OBS-5: WHEN `docker inspect` fails, labels/requested image do not match, or `psql` fails or reports non-TLS/writable/wrong-version state, `ObserveAsync` shall return `ObservedBackendIdentity == null` and `IsComplete == false`.
- OBS-6: WHEN runtime verification fails (default verifier without OCI tar, delegate returning `false`, missing sidecar, or mismatched `/exe` target), `ObserveAsync` shall return `RuntimeArtifactVerified == false` and `IsComplete == false`.
- OBS-7: WHEN service retention env vars are incomplete, an `http` endpoint is unallocated, or `ProcessTree` yields 0 or >1 matching app PIDs, `ObserveAsync` shall omit incomplete evidence and return `ObservedCandidateHash == null` (when entry DLLs are missing) and `IsComplete == false`.

## Implementation Notes

- Implemented via full-route subagent (`1234209c-0dc8-4598-8226-fadee3f68dd1`) and verified against `/tmp/dw-1001-observe-async-diff.patch`.
- Files changed:
  - [PlatformMappedArtifact.cs](../../src/Hexalith.Platform.Composition/PlatformMappedArtifact.cs): Added optional `string procRoot = "/proc"` parameter to `Hash` and routed `/maps` re-read through `Path.Combine(procRoot, ...)`.
  - [PlatformRetentionProfile.cs](../../src/Hexalith.Platform.Composition/PlatformRetentionProfile.cs): Added `internal` `ProcRoot`, `ProcessRunner`, and `RuntimeArtifactVerifier` properties with production defaults, `ProcPath` helper, and instance `ProcessTree`.
  - [.gitattributes](../../.gitattributes): Added CRLF whitespace recognition entries for `PlatformRetentionProfile.cs` and `PlatformMappedArtifact.cs`.
  - [PlatformRetentionObservationTests.cs](../../tests/Hexalith.Platform.Composition.Tests/PlatformRetentionObservationTests.cs): Added 31 deterministic offline unit tests covering production defaults and OBS-1 through OBS-7.
  - [deferred-work.md](deferred-work.md): Added `status: done 2026-12-13` and `resolution:` beneath L1013 only.
- Matrix Test Audit passed: all 7 rows (OBS-1..OBS-7) plus production-default assertions ran and passed (31/31 tests, 0 skipped).

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 1 findings — high 0, medium 0, low 1, false 0, maybe-false 0
- findings:
  - `[low]` `[patch]` `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionObservationTests.cs:455-677` (`RetentionObservationFixture.CreateAsync`) could leak `root` (with generated TLS keys/passwords) and leave `DistributedApplication app` undisposed if an exception or cancellation occurs before returning the fixture — Verified real by inspection; re-engaged step-03 implementer (`1234209c-0dc8-4598-8226-fadee3f68dd1`) to wrap post-`root` setup in `try`/`catch` disposing `app` (if built) with a nested `finally` deleting `root` before rethrowing, rewrote `/tmp/dw-1001-observe-async-diff.patch`, and re-ran full verification (`31/31`, `19/19`, Release build, `20/20` Python tests, `git diff --check`).

## Design Notes

- **Temporary platform root for `Select`:** `PlatformRetentionProfile.Select(plan, tempPlatformRoot)` only validates that `mapping.Root == tempPlatformRoot` and `Hexalith.Memories` is at `<tempPlatformRoot>/references/Hexalith.Memories`. Creating a temporary platform root in tests lets us place real candidate `.dll` files there and run real `PlatformMappedArtifact.Hash` (`statx` + SHA-256) without touching `references/*`.
- **Real `statx` maps lines in tests:** The test harness uses Linux `statx` (via private P/Invoke matching `PlatformMappedArtifact`) to format authentic `00400000-00401000 r-xp 00000000 {major:x2}:{minor:x2} {inode} {path}` lines in `<tempProc>/<pid>/maps`. This proves `ObserveAsync` -> `PlatformMappedArtifact.Hash` works end-to-end on real files and fails if replaced.
- **Real Aspire `ResourceNotificationService`:** Tests build an in-process `DistributedApplication` via `DistributedApplication.CreateBuilder(...)`, call `PublishUpdateAsync(resource, snapshot => snapshot with { Properties = [new("executable.pid", pid)] })`, and pass `app.Services` directly to `ObserveAsync` (no mocks of Aspire services).

## Verification

**Commands:**
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-class Hexalith.Platform.Composition.Tests.PlatformRetentionObservationTests` -- expected: all new tests pass with 0 failures and 0 skipped.
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj --no-build -- --filter-method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.RetentionBackendBindsActualLoadedImageInsteadOfRequestedName --filter-method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.RetentionBackendRejectsUnapprovedRequestedPostgresReferences` -- expected: all 19 existing tests pass with 0 failures and 0 skipped.
- `dotnet build src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj -c Release --nologo` -- expected: exits 0 with 0 errors.
- `PYTHONPATH=eng python3 -B -m unittest eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py eng/test_current_catalog_view.py` -- expected: all 20 tests pass with 0 failures and 0 errors.
- `git diff --check` -- expected: exits 0 with no whitespace or conflict-marker issues.

## Auto Run Result

- Status: built
- Summary: Added minimal `internal` testability seams to `PlatformRetentionProfile` (`ProcRoot`, `ProcessRunner`, `RuntimeArtifactVerifier`) and `PlatformMappedArtifact.Hash` (`procRoot = "/proc"`) while keeping all public APIs and production defaults unchanged. Created the untracked xUnit v3 test class `PlatformRetentionObservationTests` (31 deterministic offline tests) exercising `PlatformRetentionProfile.ObserveAsync` end-to-end across happy-path observation (real Linux `statx` inode/device correlation, multi-hop procfs traversal, real `daprd` symlinks, `0600` token-only `access.json`, tagged and digest-only PostgreSQL bindings, `TLSv1.3`/`TLSv1.2`, exact Docker CLI and OCI verifier arguments), deleted-mapping and `statx`-mismatch refusals, `BoundBackendImage` and uninspectable-image fail-closed paths before `docker exec`, unavailable/unapproved backend partial observations, negative runtime verification cases, and incomplete service/artifact observations. Closed only the matching original L1001 / current L1013 entry in `deferred-work.md`.
- Files changed:
  - [PlatformMappedArtifact.cs](../../src/Hexalith.Platform.Composition/PlatformMappedArtifact.cs): Added optional `string procRoot = "/proc"` parameter to `Hash` and routed the `/maps` re-read through `Path.Combine(procRoot, ...)` while preserving CRLF endings and `statx` validation.
  - [PlatformRetentionProfile.cs](../../src/Hexalith.Platform.Composition/PlatformRetentionProfile.cs): Added `internal` `ProcRoot`, `ProcessRunner`, and `RuntimeArtifactVerifier` properties with unchanged production defaults, `ProcPath` helper, and instance `ProcessTree` while preserving CRLF endings.
  - [.gitattributes](../../.gitattributes): Added CRLF whitespace-recognition rules for `PlatformRetentionProfile.cs` and `PlatformMappedArtifact.cs`.
  - [PlatformRetentionObservationTests.cs](../../tests/Hexalith.Platform.Composition.Tests/PlatformRetentionObservationTests.cs): Added 31 deterministic offline unit tests covering production defaults and OBS-1 through OBS-7.
  - [deferred-work.md](deferred-work.md): Appended `status: done 2026-12-13` and `resolution:` directly beneath the matching original L1001 / current L1013 entry only.
  - [plan-dw-1001-retention-observe-async-tests.md](plan-dw-1001-retention-observe-async-tests.md): Build-auto plan, triage log, and run result.
- Review findings breakdown:
  - Patched (1 — high 0, medium 0, low 1): Wrapped `RetentionObservationFixture.CreateAsync` post-`root` setup in `try`/`catch` with nested `finally` to dispose `DistributedApplication` and delete `root` on setup failure or cancellation.
  - Deferred (0): none.
  - Rejected (0): none.
- Follow-up review recommendation: `false` (patched counts by verdict: high 0, medium 0, low 1).
- Verification performed:
  - `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-class Hexalith.Platform.Composition.Tests.PlatformRetentionObservationTests` — PASS (`31/31` passed, 0 failed, 0 skipped).
  - `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj --no-build -- --filter-method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.RetentionBackendBindsActualLoadedImageInsteadOfRequestedName --filter-method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.RetentionBackendRejectsUnapprovedRequestedPostgresReferences` — PASS (`19/19` passed, 0 failed, 0 skipped).
  - `dotnet build src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj -c Release --nologo` — PASS (0 warnings, 0 errors).
  - `PYTHONPATH=eng python3 -B -m unittest eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py eng/test_current_catalog_view.py` — PASS (`20/20` passed, 0 failures, 0 errors).
  - `git diff --check` — PASS (exit 0).
- Residual risks:
  - `PlatformRetentionObservationTests` requires Linux (`OperatingSystem.IsLinux().ShouldBeTrue(...)`) because `ObserveAsync` procfs and `PlatformMappedArtifact` `statx` inspection are Linux-specific.
  - These offline unit tests stub Docker CLI responses and OCI tar verification (while also exercising default `CompositionRuntimeArtifactVerifier.Verify` negative behavior) and do not substitute for live Linux/Docker/OCI qualification.
  - Changes remain uncommitted in the working copy per parent orchestrator instructions.
