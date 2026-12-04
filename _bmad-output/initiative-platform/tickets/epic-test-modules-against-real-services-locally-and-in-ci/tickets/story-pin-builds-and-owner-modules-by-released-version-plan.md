---
ticket: 14
status: "done"
type: "refactor"
v6_key: "2-14-pin-builds-and-owner-modules-by-released-version"
v6_source: "_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md"
baseline_revision: "e51cf194ac1caac65feb233c8c42491a7895518f"
v6_record_status: "done"
title: '2.14 Close out version-only pins and retire residual SDK 4.2 artifacts'
created: '2026-11-27'
route: 'dispatch'
review_loop_iteration: 0
baseline_commit: 'e51cf194ac1caac65feb233c8c42491a7895518f'
story_key: '2-14-pin-builds-and-owner-modules-by-released-version'
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Builds 6.9.1, Parties 4.0.1, and Platform `v2.9.0` already retired the Builds `Sdk42CatalogView` selectors and moved locks and tuple CI onto the unified catalog, but Platform still holds dead SDK 4.2 catalog-view code, a 39-test duplicate `Sdk42` class, misleading `sdk42`/`current42`/`base42` references, stale current-state docs, and a superseded `in-progress` view-slice spec (`spec-2-14-retire-sdk42-catalog-views.md`), leaving Story 2.14 open.

**Approach:** Remove the dead SDK 4.2 code, obsolete fixture, duplicate test class, and stale operational docs; rename the tuple suites and profile files to `current`/`base`; align active tests and control scripts with the unified Builds catalog; verify Story 2.14's acceptance criteria on `HEAD`; and mark the stale view-slice spec superseded.

**Decisions (owner, 2026-11-27):**
- **Suite & profile naming:** Rename `--suite current42`/`base42` to `current`/`base` and `eng/tuple-ci-sdk42-{current,base}-suites.json` to `eng/tuple-ci-{current,base}-suites.json` across `.github/workflows/tuple-ci.yml`, `eng/run_tuple_ci.py`, Python tests, and current operational docs.
- **Story 3.2 exclusion (renegotiated 2026-11-29):** Keep `PlatformFixtureToolRelease.cs` and `PlatformHostedReferenceMapping` (Story 1.17) untouched; allow updating `PlatformFixturePackageQualification.HostSources` (and `PlatformFixturePackageQualificationTests.cs`) solely to track the committed `src/Hexalith.Platform.EventStoreHost/` files (`FoldersSafeDenialHandler.cs` from `deaff4b5`, `PlatformGatewayProtection.cs` and `<InternalsVisibleTo>` from `7e56ebea`, `.csproj` SHA-256 `1883dbd7af9c9ff0dfe0a863d185b93e4493131108d76d62a77cb943487df39b`).
- **Builds 6.11.0 tuple-CI count update (renegotiated 2026-11-29):** Update the `current` suite required count from `430` to `431` (group 1 `84 → 85` for `42abf5b2`'s `GatewaySeedSubscriptionTests.cs` addition; total `485 → 486`) across `eng/tuple-ci-current-suites.json`, `eng/run_tuple_ci.py`, Python tests, and `docs/source-releases.md`, and complete exact Release verification (`431/28/27 = 486`, 0 failures, 0 skips) on Builds `6.11.0`.
- **Closure boundary:** Close Story 2.14 on verified Platform controls, local Release package suites, and recorded Builds 6.9.1 evidence (HXR021 and CS1061 resolved), leaving the `g4-attached-tests:<runId>` HXT006 runtime auth fix to Story 2.10.
- **Spec size:** Keep one full closeout spec (exceeds the 1,600-token guideline due to the Code Map file inventory).

## Boundaries & Constraints

**Always:**
- Preserve all Story 2.14 invariants: schema-2 `eng/builds-tuple.json` matching `.config/dotnet-tools.json` and `hexalith-platform.json`; `eng/builds-tool.lock.json` and `eng/owner-packages.lock.json` checks before run effects (carrying forward the 2026-11-19 owner decision that Platform-generated locks satisfy AC2); version-range Builds admission; no ordinary-run allowlists; and AR-12 expected/loaded identities.
- Keep every unique live test (`PlatformOwnerPackageLockTests`, the 2 live current-package entry tests), every live `eng/current_catalog_view.py` export (`PLATFORM_CONSUMERS`, `require_catalog_body`, `evaluate_views`, `catalog_cohort`, `verify_unified_catalog`), `eng/fixtures/builds-6.0.0-Directory.Packages.props`, `.csproj` `>= 4.2.0` API floors, `verify_sdk_gates.py`, negative test literals, and clearly labelled historical doc sections.
- Preserve `provenance.json` and `eng/current-tuple-source.json` checks; no push, no remote ops, and no edits inside `references/`.

**Never:**
- Drop unique test coverage or weaken zero-skip / exact required-count checks in `eng/run_tuple_ci.py`.
- Alter clearly labelled historical records in `README.md`, `docs/`, or `eng/tuple-source-preparation.md`.
- Edit `PlatformHostedReferenceMapping` (Story 1.17), `PlatformFixtureToolRelease.cs`, `PlatformFixturePackageQualification.cs` outside `HostSources` (per the 2026-11-29 owner renegotiation), or pinned infrastructure image digests (`redis`, `falkordb`, `postgres`, `daprd`).
- Pull Story 2.10's `g4-attached-tests:<runId>` HXT006 runtime auth fix or live Docker/Dapr runs into this Story 2.14 closeout.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Unified catalog check | Authenticated Builds 6.11.0 gitlink catalog | `verify_unified_catalog` admits all consumers on one stable cohort (`EventStore 5.7.0`, `Memories 4.1.5`, `Tenants 8.1.1`, `Parties 4.0.3`, `McpCli 3.0.0`) | Fail closed on split or SHA mismatch |
| Pin alignment | `verify-platform-pins.py` with authenticated catalog + binding | Checks SHA-256 and `apphost.cs` directly against the unified catalog with no `Sdk42CatalogView` branch | Non-zero exit on drift |
| NU1109 downgrade control | `eng/test_tuple_collection_graph.py` + `eng/fixtures/builds-6.0.0-Directory.Packages.props` | Downgrade negative control executes and passes | Fails if fixture/control breaks |
| Tuple suite inventories | `eng/run_tuple_ci.py` + `eng/test_tuple_sdk_suites.py` | Every group passes with exact measured count and zero skips; no duplicate cohort runs twice | Fail closed on count drift or skip |
| Works host probe | `evaluate_views(raw, consumer_names=("Unqualified.Consumer",))` | Returns `Identity` and `Sdk` matching the unified catalog default | Fails if `evaluate_views` contract breaks |

</frozen-after-approval>

## Code Map

Aliases: `E = eng`, `T = tests/Hexalith.Platform.Composition.Tests`.

- `E/current_catalog_view.py` -- Delete dead SDK 4.2 verifiers (`require_finite_selector`:58-69, `verify_observations`:134-150, `verify_memories_observations`:153-160, `verify_tenants_observations`:163-171, `verify_mcp_observations`:174-182, `verify_current_owner_observations`:185-210, `generic_defaults`:213-229, `verify_named_platform_catalog`:232-259, `verify_extension_catalog_pin`:297-310) and `PlatformView`/`PartiesView` (:103-104). Keep :18-49, `require_catalog_body`, `evaluate_views`, `catalog_cohort`, `verify_unified_catalog` (used by `E/run_tuple_ci.py:15`, `E/test_tuple_collection_graph.py:16`, `tests/catalog-builder/verify_catalog_builder.py:341`, `E/verify_works_host.py:23,35,185`, `E/test_source_sdk_propagation.py:13`, `E/verify-platform-pins.py:9`).
- `E/test_current_catalog_view.py`, `E/fixtures/builds-before-unified-catalog.props` -- Delete `HistoricalCatalogViewTests` (:112-225), `CurrentCatalogViewTests` (:227-360), and the obsolete fixture (`.gitattributes:219`). Keep `builds6_catalog_body`, `gitlink_catalog`, `UnifiedGitlinkCatalogTests` (:96-109), and add focused `verify_unified_catalog`/`catalog_cohort` fault tests.
- `E/verify-platform-pins.py:9,30-33`, `E/test_verify_platform_pins.py:76-121` -- Remove dead `HexalithPlatformSdk42CatalogView` branch and synthetic SDK 4.2 tests; keep SHA-256 and unified pin checks.
- `E/run_tuple_ci.py:21,24,56,233-236,365`, `.github/workflows/tuple-ci.yml:281-283,331-333`, `E/tuple-ci-sdk42-{current,base}-suites.json` → `E/tuple-ci-{current,base}-suites.json`, `E/test_tuple_{sdk_suites,runtime_context,collectors,collection_graph}.py`, `E/test_builds_{tuple,publication}.py` -- Remove dead local `sdk_suite`/`sdk42_collecting_cohort`/`verify_extension_catalog_pin` tests from `E/test_tuple_sdk_suites.py`, update base count (`67 → 28` after removing the duplicate class), rename suites `current42`/`base42` → `current`/`base` and profile files across all synced callers, and fix `E/test_tuple_collection_graph.py:1,30` labels.
- `T/PlatformSdk42EventStorePackageTestCohortTests.cs` -- Delete exact 39-test duplicate of `T/PlatformEventStorePackageTestCohortTests.cs`.
- `T/PlatformSdk42PackageEntryTests.cs`, `T/PlatformPackageCatalogReaderFixture.cs:18-20`, `T/PlatformPartiesPackageFixture.cs:341` -- Rename the 2 unique live entry tests to `T/PlatformCurrentPackageEntryTests.cs`, drop unused `sdk42` flag, rename `hexalith-sdk42-reader-diagnostics`.
- `T/PlatformQualificationPackageFixture.cs:22-23,119,121`, `T/PlatformProductionModelClosureTests.cs:65-68,97-105`, `.gitattributes:116-118,219` -- Remove `ExtensionSdkTest()`, `"eventstore/4.2.0"` overrides, dead `tenantsVersion == "7.0.7"` branch, and stale `.gitattributes` lines.
- `docs/source-releases.md:12-13,31-33`, `README.md:27`, `docs/current-tuple-preparation.md:20`, `docs/domain-module-enrollment.md:20`, `E/tuple-source-preparation.md:28,38`, `_bmad-output/initiative-platform/archive-v6/spec-2-14-retire-sdk42-catalog-views.md` -- Update current operational sections only (keep historical sections) and mark the 2026-11-20 view-slice spec superseded.

## Tasks & Acceptance

**Execution:**
- [x] `E/current_catalog_view.py`, `E/test_current_catalog_view.py`, `E/fixtures/builds-before-unified-catalog.props`, `E/verify-platform-pins.py`, `E/test_verify_platform_pins.py` -- remove dead SDK 4.2 catalog-view code, fixture, and pin branch; cover `verify_unified_catalog`/`catalog_cohort` fault cases -- keeps active callers green without dead SDK 4.2 paths.
- [x] `T/PlatformSdk42EventStorePackageTestCohortTests.cs`, `T/PlatformSdk42PackageEntryTests.cs`, `T/PlatformPackageCatalogReaderFixture.cs`, `T/PlatformPartiesPackageFixture.cs`, `T/PlatformQualificationPackageFixture.cs`, `T/PlatformProductionModelClosureTests.cs`, `.gitattributes` -- delete the 39-test duplicate class, rename the 2 unique live entry tests to `PlatformCurrentPackageEntryTests.cs`, and strip obsolete `sdk42`/`4.2.0`/`7.0.7` helpers and stale attributes -- eliminates duplicate runs and misleading names while preserving all unique coverage.
- [x] `E/run_tuple_ci.py`, `.github/workflows/tuple-ci.yml`, `E/tuple-ci-sdk42-{current,base}-suites.json` → `E/tuple-ci-{current,base}-suites.json`, `E/test_tuple_{sdk_suites,runtime_context,collectors,collection_graph}.py`, `E/test_builds_{tuple,publication}.py` -- drop dead SDK 4.2 test helpers, rename suites `current42`/`base42` → `current`/`base` and profile files across all synced callers, update base count (`67 → 28`), and clean `test_tuple_collection_graph.py` labels -- aligns CI profiles and controls with the unified catalog.
- [x] `docs/source-releases.md`, `README.md`, `docs/current-tuple-preparation.md`, `docs/domain-module-enrollment.md`, `E/tuple-source-preparation.md`, `_bmad-output/initiative-platform/archive-v6/spec-2-14-retire-sdk42-catalog-views.md` -- update current operational docs for `current`/`base`/`extensions` suites and unified counts (430/28/27) and mark the stale view-slice spec superseded -- keeps docs and tracking accurate.
- [x] Run all Verification commands locally and record compact results in `## Implementation Notes`.
- [x] (Renegotiated 2026-11-29) Update `src/Hexalith.Platform.Composition/PlatformFixturePackageQualification.cs` (`HostSources` only) and `tests/Hexalith.Platform.Composition.Tests/PlatformFixturePackageQualificationTests.cs` for the 5 committed `src/Hexalith.Platform.EventStoreHost/` files (`FoldersSafeDenialHandler.cs`, `PlatformGatewayProtection.cs`, `.csproj` SHA-256 `1883dbd7af9c9ff0dfe0a863d185b93e4493131108d76d62a77cb943487df39b`), update the `current` suite required count (`84 → 85` in `eng/tuple-ci-current-suites.json`, `430 → 431` in `eng/run_tuple_ci.py`, `eng/test_tuple_sdk_suites.py`, `eng/test_tuple_collectors.py`, and `430/485 → 431/486` in `docs/source-releases.md`), run all Verification commands and exact Release package-mode xUnit suites on Builds `6.11.0` (`431/28/27 = 486`, 0 failures, 0 skips), and record the compact Builds `6.11.0` results in `## Implementation Notes`.

**Acceptance Criteria:**
- Given `eng/`, `.github/workflows/tuple-ci.yml`, and `tests/Hexalith.Platform.Composition.Tests/`, when scanned for dead SDK 4.2 view code or duplicate `PlatformSdk42` test classes, then none remain while genuine historical fixtures and `.csproj` `>= 4.2.0` floors remain intact.
- Given Platform's pin to the latest released Builds version and its unified owner cohort, when all Python/Node controls, lock/pin checks, `run_tuple_ci.py --audit-only`, and the three Release package-mode suite profiles run locally, then every check passes with exact measured totals and zero skips.
- Given Story 2.14's six acceptance criteria and settled owner decisions, when audited on the final tree, then every in-scope criterion holds and `../../../archive-v6/spec-2-14-retire-sdk42-catalog-views.md` is no longer `in-progress`.

### Review Findings

BMAD review of `e51cf194..03aff5d3` on 2026-11-28, including Builds 6.9.2 and Parties 4.0.2.

- [x] [Review][Patch] Validate the effective EventStore catalog default [eng/verify-platform-pins.py:34]. The verifier requires one declaration in an unconditional top-level group and recognizes only the empty-value default condition. Tests reject a target-only declaration, a conditional group, a quoted space, and a case-insensitive duplicate.
- [x] [Review][Patch] Verify all three tuple invocations and their evidence paths [.github/workflows/tuple-ci.yml:283]. A workflow test executes the preflight step with stub commands and checks the suite arguments and upload paths.
- [x] [Review][Patch] Exercise the current suite's control dispatch before restore [eng/run_tuple_ci.py:379]. An entry-point test checks both command receipts and verifies that failure in either control stops the runner before restore.
- [x] [Review][Patch] Make the ambient SDK override control detect loss of environment isolation [eng/test_current_catalog_view.py:196]. The synthetic catalog uses a conditional default. Passing the unrestricted process environment changes the observed SDK and fails the test.
- [x] [Review][Patch] Run each offline catalog control once in combined verification [.github/workflows/tuple-ci.yml:239]. The workflow schedules the fault class explicitly and the combined local command discovers its six tests once.
- [x] [Review][Defer] Complete exact Release verification on the latest released Builds version [eng/builds-tuple.json:3]. Platform adopted Builds 6.10.0 at `4b7fb065` with Parties 4.0.2. Its receipt must cover all 430 current, 28 base, and 27 extension executions with zero skips.
- [x] [Review][Defer] Reconcile the three cases shared by `current` and `extensions` [eng/tuple-ci-current-suites.json:294]. The two profiles ran the same methods against the same collector before the rename. Reconcile the overlap with the approved suite counts when changing the inventories.
- [x] [Review][Defer] Verify the effective Parties package pins in the catalog audit [eng/current_catalog_view.py:131]. The existing audit tests the Parties default property. A consumer-specific package override with the default still intact can pass the graph audit. The full tuple path checks the restored Parties package versions separately.
- [x] [Review][Defer] Reconcile the generated Epic 2 context [_bmad-output/initiative-platform/archive-v6/epic-2-context.md:32]. Restore the explicit attachment hold fields and distinguish the required host-evidence job, generated package-lock checks, and the scoped NuGet locked-mode restore. This extends the existing agent-context follow-up.
- [x] [Review][Defer] Clarify owner-release provenance updates under AC5 [eng/current_tuple_source.py:66]. The Builds and Parties bump demonstrates a pin and lock update. EventStore, Tenants, and Memories also have existing version-bound declaration provenance and source binding requirements.

At `03aff5d3`, the review passed the pin and committed owner-source checks, 212 Python test executions, 85 source-release controls, 14 extension gate controls, and 37 extension-release controls. All three local graph audits resolved EventStore 5.6.0 across 33 projects. The cached Builds 6.9.2 and both changed Parties 4.0.2 archives matched their recorded lock hashes and passed NuGet signature verification in offline mode. Release builds of the Composition and AttemptStore test projects succeeded. Direct xUnit runs passed 28/28 `base`, 27/27 `extensions`, and 423/430 `current` with zero skips across completed groups. The local run timed out in `PlatformCurrentOwnerPackageTests` (2), `PlatformPartiesCatalogHandoffTests` (2), and `PlatformCurrentPackageArtifactTests` (3). The passed totals include reruns after correcting loopback proxy configuration and the published tool archive layout. The full 485-execution result below covers the earlier Builds 6.9.1 tuple.

The follow-up review of the same range independently passed 86 Python tests, 85 source-release tests, the pin check, and the source and declaration identity checks for EventStore, Parties, Tenants, and Memories. It reproduced the EventStore pin false positive with real MSBuild, the suite and dispatch coverage gaps, and the duplicate discovery of all six offline catalog tests. The affected workflow and engineering files match `76535674`. The follow-up used the recorded Release results above.

After the five patches, the pin check and all 208 Python controls passed on Builds 6.9.3 at `d72ec18a`. All 86 source-release controls passed. Targeted tests caught each intentional regression in a disposable checkout.

The Builds 6.9.3 attempt authenticated the tool archive and exact owner source identities at `d72ec18a`. Both the local and hosted package-mode Release builds stopped before xUnit. The local compiler reported missing `PreparedNativeBuild` and `CompositionRunPlan.PreparedNativeBuild`. Builds 6.10.0 includes those APIs, and Platform adopted it at `4b7fb065`. [Platform Tuple CI](https://github.com/Hexalith/Hexalith.Platform/actions/runs/46125709454) · [Builds 6.10.0 release](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v6.10.0)

#### Rejected

- Low. The verification command needs `PYTHONPATH=eng` when run from the repository root. Its correction is in the spec under review, which the review leaves as authored. The review ran the controls with that setting.
- Low. The pre-setup MSBuild call and exact consumer inventory both predate the closeout. The current pre-dependency tests passed with SDK 10.0.302. No new failure was reproduced from their placement or inventory rule.
- False. The separately committed 6.9.2 adoption brings in the upstream attached-auth change. The closeout commit contains no runtime authentication change, and its verification grants no Story 2.10 lifecycle qualification.

#### Review of `2ce376fc` (2026-11-29)

BMAD review of `cab59566..2ce376fc` (`fix: story 2.14`, already on `origin/main`). Layers: blind-hunter (9), edge-case-hunter (6), verification-gap (3), acceptance-auditor (5). The hosted tuple CI preflight for this commit (run 46228896654) was still running at review time.

- [x] [Review][Decision] Choose the Folders → Memories transport — Resolved 2026-11-29: remove the direct binding and its test assertions, keep the grant removal, and leave Folders context search unavailable until Memories declares `folders → GET /api/v1/search`. The commit drops the undeclared `folders → memories GET /api/search` Dapr grant and gives Folders a direct `Memories__BaseAddress` [src/Hexalith.Platform.Composition/PlatformAppModel.cs:597]. The direct path cannot authenticate. Platform generates a non-empty `APP_API_TOKEN` for every Memories server (`memories.json` `Memories:AppChannelToken` is a `secret` with an empty default). `Hexalith.Memories.Server` always runs `DaprApplicationTokenMiddleware`, which returns 401 without a matching `dapr-api-token` header. `MemoriesAuthHandler` only sends `Authorization: Bearer`. Folders' `MemoriesFolderSearchSource` therefore reports `Unavailable`. Folders' registration also names the Dapr allow-rule plus mTLS as the operative control and reserves `Memories:BaseAddress` for hermetic tests and non-Dapr hosting. Options: remove the binding and its test assertions and keep search unavailable until Memories declares `folders → GET /api/v1/search`; or keep it and get an owner change that lets the direct call authenticate.
- [x] [Review][Decision] Attribute and verify the Story 3.6 wiring landed as `fix: story 2.14` — Resolved 2026-11-29: keep the commit on main, fix it forward, record it and its verification in the Story 3.6 spec, and re-run this spec's Verification on the final tree. None of the four files is in this spec's Code Map. The Dapr and Memories changes are the slice-5 hand-back fixes in `spec-3-6-wire-the-complete-local-platform-environment.md:75`. That spec still records the `folders -> memories` grant as added and the validator failures as open. The `Program.cs` edit breaks the 2026-11-29 rule that Story 2.14 only tracks the `EventStoreHost` files in `HostSources`. No recorded verification covers `2ce376fc`, and `PlatformCompleteEnvironmentTests` is in none of the `eng/tuple-ci-*-suites.json` profiles. The commit is pushed, so its subject cannot change without a force-push. Options: revert it from main and re-land the work under Story 3.6; or keep it, record it and its verification in the Story 3.6 spec, and re-run this spec's Verification on the final tree.
- [x] [Review][Patch] Remove the debug exception logger from the EventStore host [src/Hexalith.Platform.EventStoreHost/Program.cs:60]. Applied in `fd027501`. The middleware appends every unhandled exception to `/home/administrator/.gemini/antigravity-cli/brain/d36cf5f8-…/scratch/es-ex.log`, a directory that exists only on this workstation. On CI, in containers, and on other machines, `File.AppendAllText` throws `DirectoryNotFoundException` inside the `catch`. That replaces the original exception before `UseExceptionHandler`, so `FoldersSafeDenialHandler` never sees a `DomainServiceSafeDenialException`, and metadata-only 401/403/404/503 denials become 500. On this workstation the logger writes full stack traces into another tool's scratch directory, using unbounded synchronous I/O on the request path.
- [x] [Review][Patch] Remove the direct Folders `Memories__BaseAddress` binding and its assertions [src/Hexalith.Platform.Composition/PlatformAppModel.cs:597]. Keep the grant removal and the empty Memories ACL assertions in `PlatformCompleteEnvironmentTests.cs`. Applied in `45fd1226`.
- [x] [Review][Patch] Record the `2ce376fc` fix-forward and its verification in the Story 3.6 spec [_bmad-output/initiative-platform/archive-v6/spec-3-6-wire-the-complete-local-platform-environment.md:75], and re-run this spec's Verification on the final tree. Still open at `c9177c70`; carried forward as the first patch of the review below.
- [x] [Review][Defer] Cover the package-mode branch of the Folders `Memories__BaseAddress` binding [src/Hexalith.Platform.Composition/PlatformAppModel.cs:598] — no longer applies: the transport decision removes the binding.

Rejected:

- False. The claim that hosted deployments lose Folders → Memories search after the grant removal (two layers). The removed grant authorized `/api/search`, but the released Memories client (Contracts 4.1.2–4.1.5; Platform locks 4.1.5) calls `/api/v1/search`. Dapr was already denying hosted Folders search before this commit.
- False. The note that the removed grant never matched the real route is corroborating evidence for the refutation above. The diff deletes that grant, so no defect remains at that location.
- False. The claim that `containers["memories"]` throws `KeyNotFoundException` when `hasMemories` is true (two layers). `memories.json` always enables `memories/server` with resource ID `memories`. Every selection that loads the Memories declaration registers that resource as a project or a container. Line 319 already requires it.
- Low. The `projects`/`eventstore` exact-path branch in `InvocationPath` is hard-coded (two layers). `restrictAuxiliaryToInvocations` exists only in Projects server code (`ProjectsDevelopmentCatalogExtensions.cs`), so no declaration field could drive the branch without an owner-manifest change. Eventstore is the only caller of Projects today, and the exact-path assertions guard the branch. The `/project/*` widening for Parties and Conversations predates this commit.
- Low. Projects ACL test polish: verb and `defaultAction` assertions, and the nine-path list duplicated in two tests. The tests already pin the exact operation set, and `PartiesAdoptionTests` pins the Parties wildcards. Adding more assertions goes beyond a direct correction.
- False. The `ContainsKey(...).ShouldBeTrue()` check before the indexer is not a defect, because it gives a clearer failure than `KeyNotFoundException`. The missing negative case for compositions without Memories is low, and fixing it means adding a new test.

#### Review of `2ce376fc..c9177c70` (2026-11-29)

BMAD review of the fix-forward delta `2ce376fc..c9177c70` (`fd027501`, `3537e700`, `45fd1226`, `3c4aba4e`, `c9177c70`). Layers: blind-hunter (16), edge-case-hunter (8), verification-gap (3 gaps, 2 other), acceptance-auditor (7). The review confirmed both applied patches: `src/Hexalith.Platform.EventStoreHost/Program.cs` is byte-identical to `cab59566`, and Folders no longer receives `Memories__BaseAddress`. Hosted tuple CI passed for `2ce376fc` (run 46228896654) and `3537e700` (run 46234056121). Runs 46238130429 (`3c4aba4e`, the first to include `45fd1226`) and 46238301502 (`c9177c70`) were still running at review time.

- [x] [Review][Decision] Enroll the complete-environment assertions in tuple CI — Resolved 2026-11-29: enroll the five guarding methods (8 cases) as one `-method` group in the `current` profile (`431 → 439`, total `486 → 494`; add the methods from the `folders-workers` and host-pipeline patches if applied), verify them with the final-tree Release run, and fall back to a Story 3.6 deferral if package mode cannot run them. `PlatformCompleteEnvironmentTests` (including `AssertCompleteSidecarAppHealthDiscovery`, the `Memories__BaseAddress` absence check, and `GatewayPreservesTheFoldersDenialShape`) and `PlatformAppModelTests.GraphHasSevenDeclaredServersAndNoOptionalOrLegacyHosts` are in none of the `eng/tuple-ci-*-suites.json` profiles. Reverting `EnableAppHealthCheck` to `false` or re-adding the Folders binding keeps tuple CI green, and the same gap let the `2ce376fc` regressions reach `main`. Options: enroll them under 2.14 now, renegotiating the `current` count from `431` and proving they run in package mode; or defer enrollment to Story 3.6 alongside the existing `PlatformGatewayProtectionTests` enrollment deferral.
- [x] [Review][Patch] Enroll the delta's guarding tests in the `current` tuple profile [eng/tuple-ci-current-suites.json:294]. Add one `-method` group for `CompleteSourceCompositionBindsAllSevenMvpModulesConversationsRealmCatalogAndExtensions`, `CompleteRunWithTheScheduledTenantsTaskRelaysWithRealmCredentialsAsync`, `ProjectsAndFoldersShareReceiptKeepDistinctChannelsAndBindGatewayAccess`, `GatewayPreservesTheFoldersDenialShape` (4 cases), and `PlatformAppModelTests.GraphHasSevenDeclaredServersAndNoOptionalOrLegacyHosts`. Update the count from `431` to `439` (`486 → 494`) in `eng/run_tuple_ci.py`, `eng/test_tuple_sdk_suites.py`, `eng/test_tuple_collectors.py`, and `docs/source-releases.md`.
- [x] [Review][Patch] Finish the `2ce376fc` fix-forward record and re-run this spec's Verification on the final tree [_bmad-output/initiative-platform/archive-v6/spec-3-6-wire-the-complete-local-platform-environment.md:76]. The new Story 3.6 entry never names `2ce376fc` (`fix: story 2.14`) or the `fd027501` logger removal. This spec records no Verification after `cab59566`, although `PlatformAppModel.cs`, `PlatformDaprBindings.cs`, and `PlatformCompleteEnvironmentTests.cs` changed since. Record the hosted tuple results for the final tree and the local Verification set: Python controls, pin and lock checks, Node and extension controls, `--audit-only` for all three suites, and exact `431/28/27 = 486`.
- [x] [Review][Patch] Cover `folders-workers` app-health discovery outside complete and realm mode [tests/Hexalith.Platform.Composition.Tests/PlatformCompleteEnvironmentTests.cs:765]. Both callers of `AssertCompleteSidecarAppHealthDiscovery` set `UseGeneratedRealm = true`, so moving `folders-workers` back into the gated list keeps every test green. Add a source-mode `ActiveModule = "folders"` composition with neither flag set, and assert that `folders-workers` probes `/alive` while `eventstore` stays ungated.
- [x] [Review][Patch] Test Folders safe denials through the real EventStore host pipeline [src/Hexalith.Platform.EventStoreHost/Program.cs:59]. `GatewayPreservesTheFoldersDenialShape` calls `TryHandleAsync` directly. A middleware that replaces the exception after `UseExceptionHandler`, which is the `2ce376fc` regression, passes every test. Add a `WebApplicationFactory` case whose endpoint throws `DomainServiceSafeDenialException(403)`, and assert the metadata-only problem response.
- [x] [Review][Patch] Mark the withdrawn package-mode coverage entry resolved in the ledger [_bmad-output/initiative-platform/deferred-work.md:2950]. It says "No longer applies" but has no `status: resolved`, so ledger sweeps treat it as open.
- [x] [Review][Patch] Ground or drop the Folders half of the search-declaration deferral [_bmad-output/initiative-platform/deferred-work.md:2954]. Folders calls through `MemoriesClient`, which already uses `/api/v1/search`. Only the facade comments (`FoldersServerServiceCollectionExtensions.cs:184,200`) still name `GET /api/search`. Cite those comments or remove "align `Hexalith.Folders` client search route".
- [x] [Review][Defer] App-health discovery covers only complete and realm runs [src/Hexalith.Platform.Composition/PlatformAppModel.cs:580] — deferred: pre-existing exposure (every sidecar ran without app health before this delta), medium if true and unverified. Non-complete source runs, and AppHost complete runs with Timesheets where `UseGeneratedRealm` is false, still let the `eventstore`, `parties`, and `memories-access-telemetry` sidecars probe during builds. A cold non-complete source run that checks `eventstore` actor registration settles it.
- [x] [Review][Defer] `memories` remains exposed to the discovery race [src/Hexalith.Platform.Composition/PlatformAppModel.cs:578] — deferred: medium if true and unverified, because both live runs ran Memories workflows. The deferred `"live"`-tag fix lets Platform gate `memories`. Repeated cold source runs that check `memories` actor registration settle it.
- [x] [Review][Defer] Released containers' `/alive` contract under the package-mode gate [src/Hexalith.Platform.Composition/PlatformAppModel.cs:611] — deferred: medium if true and unverified. The gate also applies to released images, and package-mode complete runs fail closed with `HXP020` today. Confirming that each gated released image maps an anonymous, self-only `/alive` before package-mode acceptance settles it.

Rejected:

- Low. The 2.14 and 3.6 records disagree about `containers["memories"]`. Both describe code this delta deletes, and reconciling them means editing this spec or another spec's historical triage. A rejected finding does not forbid a later change, so the Projects branch and assertion changes contradict nothing.
- Low. Probe tuning (`AppHealthThreshold`, the 2000 ms timeout) could flap under CPU starvation. Two 350-second live runs stayed healthy, and tuning parameters without evidence is more than a direct correction.
- Low. The gated-host and `projects` lists are hard-coded. A data-driven rule needs an owner-manifest field, and a missed host falls back to the pre-change ungated default.
- Low. The new evidence log is gitignored and its post-patch section is brief. `.gitignore:94` keeps every Story 3.6 evidence log local, including `slice-5-verification.log`, and the spec records the run IDs and results.
- False. Folders search needs a Platform follow-up. `PlatformDaprBindings.DeclaredInvocations` renders grants from owner declarations, so adopting the Memories declaration restores the grant. Decision 1 accepted the interim unavailability.
- False. The ledger heading misattributes Story 3.6 entries and lacks IDs. The 2026-11-28 Story 2.14 section also files `spec-3-6` entries by `source_spec`, and most entries have no ID.
- False. The `PlatformDaprBindings` comment places path exactness in Dapr. It says Projects requires exact paths, which is why the branch exists.
- False. The 3.6 triage table reuses group labels. The new rows carry the `2026-11-29` prefix.
- False. The 3.6 implementation note is one long bullet. It matches the format of the section's earlier entries.
- False. `45fd1226` bundles Story 3.6 behavior into the 2.14 fix-forward. The commit is attributed to and recorded under Story 3.6, as Decision 2 required, and no live run is recorded under 2.14.
- False. The 3.6 tests task was ticked prematurely. Its deliverables are recorded: tests, an isolated complete run, and exact-run teardown. Package-mode acceptance is a separate open item, and the story stays `in-progress`.
- False. The `CompleteRunner` arm is untested. The only production assignment sets `CompleteRunner` and `UseGeneratedRealm` together (`PlatformAppModel.cs:113`), so the arm cannot be reached alone.
- Workflow bookkeeping. The stale `2ce376fc` patch checkboxes and the `done` status are fixed by this review: it ticks the two applied patches, and the status follows the review outcome.

#### Review of `e36f6c05..135e7509` (2026-11-29)

- [x] [Review][Patch] Assert the complete metadata-only denial response, including the fixed title and permitted top-level fields [tests/Hexalith.Platform.Composition.Tests/GatewaySeedSubscriptionTests.cs:218].
- [x] [Review][Patch] Close the withdrawn direct-binding work in a format the deferred-work sweep recognizes [_bmad-output/initiative-platform/deferred-work.md:2948].
- [x] [Review][Patch] Verify the required gateway and sidecar method selectors as well as the current profile count [eng/test_tuple_sdk_suites.py:90].
- [x] [Review][Patch] Run the full 441/28/27 Release package-mode inventories on the combined Story 2.14 and 3.6 source [Release receipt](../../../../../artifacts/story-2-14-delta-review.y1Ze1A53/release-summary.json).
- [x] [Review][Defer] Record hosted tuple confirmation and the live NuGet owner-lock verification for the enrolled profile [.github/workflows/tuple-ci.yml:270] — deferred because the existing closeout boundary precludes remote operations and the available hosted receipts cover earlier sources.

Before the patches, the HTTP guard accepted arbitrary top-level properties and an arbitrary `title`. The deferred-work dry run projected the withdrawn binding as open (`DW-636`). The inventory controls passed when an already enrolled single-case test replaced the HTTP guard. The review reconstructed the isolated tree at `3d4d2c39` from its retained patch and confirmed that its composition and test sources differ from `135e7509`. The earlier combined run at `74f2c185` covered ten cases.

After the patches, the HTTP probe passed through the EventStore host pipeline, the inventory control rejected the same-count substitution, and the ledger dry run omitted the withdrawn binding while retaining the Memories search declaration. A clean disposable commit `a877618096e392e35472850b5050de76eaf32b16` used `135e7509` plus these review patches and the recorded direct gitlinks. With signed, lock-verified Builds 6.11.0, both Release package-mode collectors built, all **441 current, 28 base, and 27 extension cases** passed with zero failures and skips, and all three graph audits verified 33 projects. The 12 Python inventory controls passed. The result closes the local story review. Hosted exact-source qualification and the live NuGet owner-lock check remain deferred. [Release receipt](../../../../../artifacts/story-2-14-delta-review.y1Ze1A53/release-summary.json) · [Verified source patch](../../../../../artifacts/story-2-14-delta-review.y1Ze1A53/verified-source.patch) · [Collector identities](../../../../../artifacts/story-2-14-delta-review.y1Ze1A53/collector-identities.json)

##### Rejected

- Low. The retired logger could still write a file and preserve the HTTP response on a machine with its hardcoded directory. The accepted pipeline guard covers the response. A filesystem assertion tied to that retired machine-local path would add a separate control for a path absent from the reviewed host.
- Low. Aligning the spec frontmatter and sprint status is review workflow bookkeeping. The story remains visible for review in sprint tracking and the workflow synchronizes both statuses after patch disposition.
- Low. The ignored local receipts are available in this workspace, and the saved patch reconstructs the verified tree. Publishing or committing the review evidence would change the existing evidence retention and require an additional decision.

## Implementation Notes

- **Catalog & pin cleanup:** Removed dead SDK 4.2 catalog-view verifiers and `PlatformView`/`PartiesView` from `eng/current_catalog_view.py` (retaining `PLATFORM_CONSUMERS`, `require_catalog_body`, `evaluate_views`, `catalog_cohort`, and `verify_unified_catalog`), deleted `eng/fixtures/builds-before-unified-catalog.props` and its `.gitattributes` entry, replaced deleted SDK 4.2 test classes in `eng/test_current_catalog_view.py` with `UnifiedCatalogFaultTests` alongside `UnifiedGitlinkCatalogTests`, and removed the dead `HexalithPlatformSdk42CatalogView` branch and synthetic SDK 4.2 tests from `eng/verify-platform-pins.py` / `eng/test_verify_platform_pins.py`.
- **C# test & attribute cleanup:** Deleted the 39-test duplicate `PlatformSdk42EventStorePackageTestCohortTests.cs`, renamed `PlatformSdk42PackageEntryTests.cs` → `PlatformCurrentPackageEntryTests.cs` (retaining both unique live entry tests and the `#if HEXALITH_PLATFORM_EXTENSION_SDK && !HEXALITH_PLATFORM_SOURCE_CATALOG` guard), dropped the unused `sdk42` flag in `PlatformPackageCatalogReaderFixture.cs`, renamed `hexalith-sdk42-reader-diagnostics` → `hexalith-current-reader-diagnostics` in `PlatformPartiesPackageFixture.cs`, removed `ExtensionSdkTest()` and `"eventstore/4.2.0"` overrides from `PlatformQualificationPackageFixture.cs`, removed the dead `tenantsVersion == "7.0.7"` branch from `PlatformProductionModelClosureTests.cs`, and synced `.gitattributes`.
- **Tuple CI suites & controls:** Renamed `eng/tuple-ci-sdk42-{current,base}-suites.json` → `eng/tuple-ci-{current,base}-suites.json` and `--suite current42`/`base42` → `current`/`base` across `eng/run_tuple_ci.py`, `.github/workflows/tuple-ci.yml` (including `artifacts/tuple-ci-base`), `eng/test_tuple_{sdk_suites,runtime_context,collectors,collection_graph}.py`, and `eng/test_builds_{tuple,publication}.py`; updated `base` required total `67 → 28` (`26 + 2`); dropped dead local `sdk_suite`/`sdk42_collecting_cohort`/`verify_extension_catalog_pin` tests from `eng/test_tuple_sdk_suites.py` (importing `UnifiedCatalogFaultTests` for pre-submodule CI coverage).
- **Docs & superseded spec:** Updated current operational sections in `docs/source-releases.md` (`430 current, 28 base, 27 extension: 485 executions`, unified catalog/lock wording), `README.md`, `docs/current-tuple-preparation.md`, `docs/domain-module-enrollment.md`, and `eng/tuple-source-preparation.md` without modifying historical sections; marked `_bmad-output/initiative-platform/archive-v6/spec-2-14-retire-sdk42-catalog-views.md` `status: 'superseded'`.
- **Verification results (2026-11-28, Builds `6.9.1`, gitlink `91cb7cba990ffdf82930f9bf8cb68aef41baba76`, unified cohort `EventStore 5.6.0`, `Memories 4.1.4`, `Tenants 8.1.1`, `Parties 4.0.1`, `McpCli 3.0.0`):**
  - Python unittest controls (11 modules with `PYTHONPATH=eng`): `Ran 207 tests — OK` (0 skips, 0 failures).
  - Pin & lock checks (`eng/builds_tuple.py`, `eng/owner_packages_lock.py --check`, `eng/verify-platform-pins.py`): all passed.
  - Node & extension-release controls: `npm run test:source-release` (`85/85`), `eng/test-extension-release/gate.test.mjs` (`14/14`), `eng/test-extension-release/run-controls.py` (`37/37`).
  - `eng/test_tuple_collection_graph.py`: passed (`1/1`), confirming both the `builds-6.0.0-Directory.Packages.props` NU1109 downgrade negative control and locked unified cohort restore/build.
  - `eng/run_tuple_ci.py --audit-only` against verified Builds 6.9.1 tool artifacts for all 3 suites (`current`, `base`, `extensions`): all `graph-verified` (`eventStoreSdk=5.6.0`, 33 projects).
  - Release package-mode build (`0 Error(s)`) and direct xUnit execution of all 3 suite profiles in a clean CI-equivalent local clone (all direct submodules initialized non-recursively, zero edits in `references/`): `current` `430/430`, `base` `28/28`, `extensions` `27/27` (`485/485` total, 0 failures, 0 skips). Note: in the parent checkout itself, 18 `PlatformPartiesPackageFixture.CreateFromCandidateAsync` tests fail on pre-existing local nested submodule `references/Hexalith.ChatBot/references/Hexalith.Builds` (`WorkspaceMappingException`); all other 467/467 tests also passed directly in the parent checkout.
  - `git diff --check`: clean (0 whitespace issues); residual SDK 4.2 scan confirmed zero remaining dead SDK 4.2 code or duplicate `PlatformSdk42` test classes (only historical `eng/fixtures/builds-6.0.0-Directory.Packages.props`, historical doc sections, and negative test literals remain).
- **Post-review patches & rerun verification (2026-11-28):** Applied all 7 review patches (suite-control helper & tests in `eng/run_tuple_ci.py`/`eng/test_builds_tuple.py`; stray word removal in `eng/tuple-source-preparation.md`; authenticate-before-parse & single unconditioned `HexalithEventStoreVersion` check in `eng/verify-platform-pins.py`; removed dead `sdk_version`/`OPENAPI_PACKAGES` in `eng/current_catalog_view.py` and added offline real-MSBuild `verify_unified_catalog` test; added retired-file and disjoint-selector guards in `eng/test_tuple_collectors.py`/`eng/test_tuple_sdk_suites.py`; cleaned stale comments/synthetic `4.2.0` literals) and deferred 1 agent-context entry (`../../../archive-v6/epic-2-context.md`) to `../../../deferred-work.md`. Reran full verification: Python controls `212/212`, pins/locks pass, Node/ext `85/14/37`, collection-graph `1/1`, `--audit-only` `3/3` (`graph-verified 5.6.0 33`), Release build `0 Error(s)`, `PlatformProductionModelClosureTests` `1/1`, `git diff --check` clean.
- **Renegotiated Builds `6.11.0` closeout & exact Release verification (2026-11-29, `HEAD` `2fb644bf` + edits, Builds `6.11.0`, gitlink `388e2f73887dbac852fac21cd7f917ef38726eab`, unified cohort `EventStore 5.7.0`, `Memories 4.1.5`, `Tenants 8.1.1`, `Parties 4.0.3`, `McpCli 3.0.0`):**
  - Updated `PlatformFixturePackageQualification.HostSources` and `PlatformFixturePackageQualificationTests.cs` for the 5 committed `src/Hexalith.Platform.EventStoreHost/` files (`FoldersSafeDenialHandler.cs`, `PlatformGatewayProtection.cs`, `.csproj` SHA-256 `1883dbd7af9c9ff0dfe0a863d185b93e4493131108d76d62a77cb943487df39b`), and updated the `current` suite required count (`84 → 85` in `eng/tuple-ci-current-suites.json`, `430 → 431` in `eng/run_tuple_ci.py`, `eng/test_tuple_sdk_suites.py`, `eng/test_tuple_collectors.py`, and `430/485 → 431/486` in `docs/source-releases.md`).
  - Python unittest controls (11 modules, `PYTHONPATH=eng`): `Ran 208 tests — OK` (0 skips, 0 failures); pin & lock checks (`builds_tuple.py`, `owner_packages_lock.py --check`, `verify-platform-pins.py`): all passed.
  - Node & extension-release controls: `npm run test:source-release` (`86/86`), `eng/test-extension-release/gate.test.mjs` (`14/14`), `eng/test-extension-release/run-controls.py` (`37/37`); `eng/test_tuple_collection_graph.py`: passed (`1/1`); `eng/run_tuple_ci.py --audit-only` against lock- and signature-verified Builds `6.11.0` tool artifacts (`current`, `base`, `extensions`): all `3/3` `graph-verified` (`eventStoreSdk=5.7.0`, `33` projects).
  - Release package-mode build (`0 Error(s)`), `verify_collecting_cohort`, `verify_test_sdk`, AR-12 `builds_artifact_identities`, and direct xUnit execution of every group across all 3 suite profiles in a clean CI-equivalent local clone (direct submodules initialized non-recursively from local `references/`, zero network, zero edits in `references/`): `current` `431/431`, `base` `28/28`, `extensions` `27/27` (**`486/486` total, 0 failures, 0 skips**). Note: `current_tuple_source.read_selection` passed (`EventStore 5.7.0`, `Tenants 8.1.1`, `Memories 4.1.5`); local `verify_checkout` tag lookup for `v5.7.0`/`v4.1.5` requires CI's submodule tag fetch (offline/no-remote-ops boundary preserved). `git diff --check`: clean.
  - Post-review patches (2026-11-29): updated `HostWorkspace` in `PlatformFixturePackageQualificationTests.cs` to enumerate actual top-level files in `src/Hexalith.Platform.EventStoreHost/` and asserted all 5 returned SHA-256 digests in `CommittedGatewaySourcesAndVerifiedSeedSettingsAreRetained` (3 pre-existing items deferred to `../../../deferred-work.md`). Re-verified: Python controls `208/208`, pins/locks pass, Node/ext `86/14/37`, `--audit-only` `3/3`, Release build `0 Warning(s), 0 Error(s)`, `EventStoreExtensionCompositionTests` + `PlatformFixturePackageQualificationTests` `51/51` (0 skips).

- **Story 2.14 closeout after the final review (2026-11-29).** Enrolled seven methods with ten cases in one `current` group, including the Folders-only `/alive` guard and the HTTP 403 probe through the EventStore host pipeline. The required inventories are 441 current, 28 base, and 27 extensions. Story 3.6 records the `2ce376fc` fix-forward and `fd027501` logger removal, and the deferred ledger closes the withdrawn direct-binding test and preserves the Memories search declaration follow-up.
  - Python controls passed 208/208. Source-release, extension-gate, and extension-release controls passed 86/86, 14/14, and 37/37. The Builds tuple and Platform pin checks passed. The collection-graph test passed the NU1109 negative control, locked restore, and Release build. [Local control logs](../../../../../artifacts/story-2-14-final-tree-2026-11-29/) · [Collection graph receipt](../../../../../artifacts/story-2-14-verification/collection-graph.qlTa57kA/verification.log)
  - Offline owner-lock verification restored the four catalog surfaces and matched all 18 signed owner archives to the committed SHA-512 lock. The literal owner-lock `--check` requires live NuGet registration metadata. The released declaration synchronization check and the EventStore, Tenants, and Memories source and release provenance checks passed using local commits and exact tags. The Builds 6.11.0 adoption changed the version bindings, Builds gitlink, declaration provenance, and generated locks. The identity scan found no release identities in ordinary admission. [Owner lock and provenance](../../../../../artifacts/story-2-14-verification/owner-lock-and-provenance.log) · [Owner checkout](../../../../../artifacts/story-2-14-verification/tuple-owner-checkout.log) · [Adoption and identity scan](../../../../../artifacts/story-2-14-verification/release-adoption-and-owner-identity-scan.log)
  - All three graph audits reported `graph-verified` for 33 projects against EventStore 5.7.0. Both Release package-mode collectors built with zero errors. Composition emitted 10 existing Aspire `AddProject` obsolescence warnings. The signed Builds 6.11.0 archive matched its lock. The restored SDK cohort, collector metadata, and AR-12 expected and loaded content identities passed. Every required xUnit group passed on .NET 11 for **441/28/27 = 496 executions, zero failures, zero skips**. The run used the clean disposable commit `3d4d2c39c593aa592e7c57e2bb7891b70f74b70d`, based on `7ff568d463ade91d9f3817d4b7688c8ce6b933e6` and recorded before the concurrent Story 3.6 source edits. [Release summary](../../../../../artifacts/story-2-14-final-tree-2026-11-29/release-summary.json) · [Artifact identities](../../../../../artifacts/story-2-14-final-tree-2026-11-29/release-artifact-identities.json)
  - The enrolled group also passed 10/10 with zero errors, failures, or skips in a fresh Release package-mode build of `74f2c185b0527a7712503f6021b8c18b58265988`, which includes the concurrent Story 3.6 changes. [Combined-tree guard receipt](../../../../../artifacts/story-2-14-final-tree-2026-11-29/combined-guard-summary.json)
  - Hosted runs 46228896654 and 46234056121 passed on the earlier revisions recorded in Review Findings. Hosted confirmation for the enrolled profile remains pending under the no-remote-operations boundary.

## Spec Change Log

- 2026-11-28. The maintainer directed that further verification run only on the latest released Builds version. Platform adopted Builds 6.10.0 at `4b7fb065`. Earlier run results document their original inputs.
- 2026-11-29. On `HEAD` (`2fb644bf`, Builds `6.11.0`), the owner renegotiated scope to fix two post-2.14 Story 3.6 tuple-CI regressions before closeout: (1) update `PlatformFixturePackageQualification.HostSources` and `PlatformFixturePackageQualificationTests.cs` for the committed `src/Hexalith.Platform.EventStoreHost/` additions (`FoldersSafeDenialHandler.cs`, `PlatformGatewayProtection.cs`, `.csproj` SHA-256 `1883dbd7...`), and (2) update the `current` suite required count from `430` to `431` (group 1 `84 → 85`, total `485 → 486`) for `42abf5b2`'s `GatewaySeedSubscriptionTests.cs` addition, then complete exact Release verification (`431/28/27 = 486`) on Builds `6.11.0`.

## Review Triage Log

Iteration 0 (2026-11-28). Layers: blind-hunter (14), verification-gap (1), edge-case-hunter (0).

| ID | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| VGap-1 | medium | patch | Pre-verified gap: all callers of `run_tuple_ci.main()` pass `--audit-only`, returning at `eng/run_tuple_ci.py:363` before the renamed `if args.suite == "current":` guard at line 365; a typo silently skips `historical-security-package-controls` and `UnifiedGitlinkCatalogTests`. |
| Blind-1 | low | defer | Step 1 regenerated `../../../archive-v6/epic-2-context.md` from `epics.md` (whose line 1724 still carries the 2026-11-19 audit follow-up); agent-context file edits route to `defer` per Step 4. |
| Blind-2 | low | patch | `eng/tuple-source-preparation.md:29-30` leaves a stray `"Explicit"` at the end of line 29 before `The \`--suite\` argument` inside the edited paragraph. |
| Blind-3 | medium | patch | `eng/verify-platform-pins.py:25-31` parses XML before `require_catalog_body` and, after removing the `Sdk42CatalogView` branch, takes the last `HexalithEventStoreVersion` in XML order without checking `Condition` attributes or single-entry uniqueness. |
| Blind-4 | medium | patch | `eng/test_current_catalog_view.py` `UnifiedCatalogFaultTests` only calls `verify_unified_catalog` with mocked `evaluate_views`, leaving pre-submodule CI without an offline real-MSBuild `verify_unified_catalog` check. |
| Blind-5 | low | patch | `eng/current_catalog_view.py:54,96-97` leaves `sdk_version` on `evaluate_views` with zero callers, and `:40,70-71` collects `OPENAPI_PACKAGES` only for `verify_unified_catalog:140` to discard them. |
| Blind-6 | low | reject | Pre-existing `verify_unified_catalog` family selection untouched by this diff; broadening `Memories`/`McpCli` to prefix filters or adding Parties package checks adds new validation rules beyond a direct correction. |
| Blind-7 | low | reject | Pre-existing untouched `catalog_cohort` function; Builds catalogs use empty or `'$(Key)' == ''` conditions, `verify_unified_catalog` already catches per-consumer conditions via real MSBuild, and adding a guard is more than a direct correction. |
| Blind-8 | low | patch | Adding guards in `eng/test_tuple_collectors.py` and `eng/test_tuple_sdk_suites.py` for retired `builds-before-unified-catalog.props`/`PlatformSdk42*` files, `current42`/`base42` absence, and `current`/`base` selector disjointness directly protects this diff's invariants. |
| Blind-9 | false | reject | The deleted block in `PlatformProductionModelClosureTests.cs:94-105` was gated by `if (tenantsVersion == "7.0.7")`, which has been unreachable dead code on Tenants 8.x; removing it dropped zero executed assertions. |
| Blind-10 | low | patch | Files directly touched by this diff retain stale SDK 4.2/named-view comments (`PlatformProductionModelClosureTests.cs:45`, `.gitattributes:105`) and mismatched `4.2.0` vs mocked `5.4.0` synthetic catalogs (`eng/test_builds_tuple.py:186`, `eng/test_builds_publication.py:192`). |
| Blind-11 | low | reject | `PlatformPackageCatalogReaderFixture` `currentTest = false` / `net10.0` negative fixture and `PlatformQualificationPackageFixture.SelectedSdkTest()` (7 active callers in 3 untouched test files) are pre-existing; removing them adds churn with no functional gain. |
| Blind-12 | false | reject | `Hexalith.Platform.TestExtension.csproj:27` already admits any catalog-selected EventStore version via `HexalithCatalogEventStoreVersion`, and the `4.2.0` clause is the extension-release gate tested by `verify_sdk_gates.py`, explicitly preserved by Boundaries & Constraints. |
| Blind-13 | low | reject | Fix would edit this build's spec (`## Verification` missing `PYTHONPATH=eng`, already noted in Implementation Notes); rejected per Step 4 rule. |
| Blind-14 | false | reject | `../../../archive-v6/sprint-status.yaml` updates in Step 5 per workflow (`false`); `result["extensionCatalogView"]` (`eng/run_tuple_ci.py:303`) is a pre-existing receipt schema key and `README.md:13` is pre-existing untouched prose (`low`, not caused by this diff). |

Iteration 0 delta review (2026-11-29, renegotiated Builds `6.11.0` closeout delta `2fb644bf..HEAD`). Layers: blind-hunter (8), verification-gap (1), edge-case-hunter (0).

| ID | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| VGap2-1 | medium | patch | Pre-verified broken-verification gap: `HostWorkspace` (`PlatformFixturePackageQualificationTests.cs:205`) copies a hardcoded 5-filename array mirroring `HostSources` instead of enumerating actual top-level files in `src/Hexalith.Platform.EventStoreHost/`, which masked `deaff4b5`'s `FoldersSafeDenialHandler.cs` drift until `.csproj` changed. |
| Blind2-1 | low | patch | `CommittedGatewaySourcesAndVerifiedSeedSettingsAreRetained` (`PlatformFixturePackageQualificationTests.cs:21`) checks only `HostSources(...).Count.ShouldBe(5)` without asserting the 5 returned SHA-256 digests match `workspace.Host`; direct 2-line assertion keeps test count at 12. |
| Blind2-2 | medium | defer | `PlatformGatewayProtectionTests` (added by Story 3.6 commit `7e56ebea`) is absent from all three `eng/tuple-ci-*-suites.json` profiles; pre-existing Story 3.6 gap outside 2.14's renegotiated count-fix scope. |
| Blind2-3 | medium | defer | `.gitattributes:50` sets only whitespace rules on `src/Hexalith.Platform.EventStoreHost/Hexalith.Platform.EventStoreHost.csproj` (LF-only on disk), so `core.autocrlf=true` breaks `HostSources`'s raw-byte SHA-256 check; pre-existing Story 3.2 issue in an untouched file. |
| Blind2-4 | low | reject | `eng/run_tuple_ci.py` already enforces exact per-group required counts and zero skips at runtime; adding redundant group-1 and markdown-scraping guards to `eng/test_tuple_sdk_suites.py` adds guard complexity for an unlikely silent drift. |
| Blind2-5 | low | defer | `eng/test-extension-release/qualify-signed-component.py:318` records only `hostProgramSha256` (`Program.cs`) in `fixture225-signed-host-component.json`, omitting the other committed `EventStoreHost` files including `PlatformGatewayProtection.cs`; pre-existing Story 3.2 receipt scope in an untouched file. |
| Blind2-6 | false | reject | `bodies[0]` checks `Path.GetFileName(project)` declared at index 0 in the same 20-line method (no defect occurs), and unpinned C# file hashes are the intentional Story 3.2 `RequireCommittedFile` + runtime `Matches()` design. |
| Blind2-7 | low | reject | Fix edits this build's spec (`Code Map`, Task 4 wording, `Closure boundary`) or historical `deferred-work.md:2916`; rejected per Step 4 rule forbidding spec-edit findings and preserving append-only deferred entries. |
| Blind2-8 | false | reject | `review_loop_iteration: 0` is correct because no `intent_gap`/`bad_spec` loopback occurred (`false`); remaining items edit this build's spec or reflect the explicit offline no-remote-ops boundary for local submodule tags. |

### Resumed closeout review (2026-11-29)

| ID | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| Blind-1 | low | corrected review input | The local Git configuration rendered all 18 gitlinks as commit summaries. The saved review diff now uses `--submodule=short` so the unified patch carries the full object IDs. The scoped patch has no gitlink changes. |
| Blind-2 | false | reject | The report records the exact isolated Story 2.14 snapshot and expressly limits its results to that source. The later Story 3.6 changes have their own revision and verification. |
| Blind-3 | low | reject | `artifacts/` holds workspace-local evidence. The saved verified patch and its parent revision reproduce the tested inputs. A change to evidence custody or to this spec is outside this closeout. |
| Blind-4 | medium | defer | `7b7cb4aad` added the PKCS directive for NuGet audit. The catalog contains the package, while the explicit verifier inventory omits it. The drift control reproduced the false success. |
| Blind-5 | low | reject | The synthetic catalog probe runs before SDK setup, from a temporary directory. It evaluates MSBuild properties without building a .NET 11 project. The earlier pre-setup check passed with SDK 10.0.302. The final Release audit used the declared .NET 11 SDK. |
| Blind-6 | medium | defer | The Works tooling change at `dc529e0d6` replaced CLI version execution with signed archive and `.nuspec` checks. Those checks reject altered bytes against the lock, but a newly registered publication could carry CLI metadata inconsistent with its manifest. |
| Blind-7 | medium | defer | Carried from Blind2-3. The EventStoreHost project lacks an enforced LF checkout, and its fixture hash uses the on-disk bytes. |
| Blind-8 | medium | defer | `HostWorkspace` copies top-level files and commits them in a test repository. This can normalize source links or omit directories that the real `HostSources` rejects. The fixture's pre-existing copy boundary belongs to Story 3.2. |
| Blind-9 | medium | defer | Carried from the Builds 6.9.2 review. The three extension methods already ran twice before the rename. The ten new executions do not overlap another profile. |
| Blind-10 | low | reject | The Projects owner deliberately fixes the physical state-store name. Completing the existing owner-manifest follow-up requires a configurable binding from Projects. |
| Blind-11 | medium | defer | The Story 3.6 relay retains the invocation destination before starting its listener or writing the file. Failure can delete an existing ordinary file in the same private run directory. Successful publication also permits replacement. |
| Blind-12 | low | reject | Carried from Blind-13. The command in this spec needs `PYTHONPATH=eng` from the root. The evidence records that setting. |
| Edge-1 | medium | defer | The Story 3.6 Development protection exemption tests only `CatalogPath` and the enabled flag. The existing seed test supplies an empty catalog file and no bootstrap directory, then reaches `/dapr/subscribe` without an installation. |
| Edge-2 | low | defer | The Story 3.6 relay maps missing `statusCode` to `-1`, which enters the poll delay until the 60-second request bound. No failure response is returned until that bound expires. |
| Edge-3 | medium | defer | The invocation file deletion shares the publication ownership defect in Blind-11. The path guard checks scope and links and permits an existing regular file. |
| Edge-4 | false | reject | The approved enrollment decision adds the two new cases when applied. The active required totals and final verification agree at 441, 28, and 27. The earlier 431-case entry records its original approval. |
| VGap-1 | medium | defer | The reproduced PKCS drift and missing inventory entry share Blind-4's root cause in the separate NuGet audit change. |
| VGap-2 | medium | defer | The tuple profile checks complete composition with the realm flag set and omits the real default AppHost selection tests from Story 3.6. The tests exist and the distinct entry-point coverage can be enrolled there. |
| VGap-3 | medium | defer | The selected relay case checks registration and realm credentials. The Story 3.6 HTTP refusal-propagation test remains outside the tuple inventories. |

## Verification

**Commands** (`export PATH="$HOME/.dotnet/tools:$PATH"`):
- `python3 -B -m unittest eng/test_current_catalog_view.py eng/test_verify_platform_pins.py eng/test_tuple_sdk_suites.py eng/test_tuple_runtime_context.py eng/test_tuple_collectors.py eng/test_builds_tuple.py eng/test_builds_publication.py eng/test_builds_tool_lock.py eng/test_owner_packages_lock.py eng/test_current_tuple_source.py eng/test_verify_works_host.py` -- expected: all pass, zero skips.
- `python3 -B eng/builds_tuple.py && python3 -B eng/owner_packages_lock.py --check && python3 -B eng/verify-platform-pins.py` -- expected: all pass.
- `npm run test:source-release && node --test eng/test-extension-release/gate.test.mjs && python3 -B eng/test-extension-release/run-controls.py` -- expected: all pass.
- `NO_COLOR=1 TERM=dumb python3 -B eng/run_tuple_ci.py --audit-only --suite <suite> --evidence <tmp-dir>` for all 3 suites -- expected: `graph-verified`.
- Release package-mode build (`-c Release -p:UseHexalithProjectReferences=false -p:HexalithBuildsPublishedToolRoot=<verified-tool-root> -nodeReuse:false`) and direct xUnit execution of every group in the 3 suite profiles -- expected: exact measured totals, zero skips, zero failures.

## v6 story contract

As a Platform maintainer,
I want Builds and owner modules pinned by released version, with package integrity taken from NuGet lock files,
So that adopting a Builds or module release is a version bump rather than an edit to Platform source, tests and docs.

**Repo:** Hexalith.Platform, Hexalith.Parties (owner review) · **Covers:** AR-12 (expected and loaded content identities) · **Depends on:** Story 2.13

**Audit follow-up.** The tuple preflight passed on `f3f96b2e`. The submodule sync at `707cf901` reintroduced drift across Builds, EventStore, Parties, Tenants and Memories. Reconcile and qualify the five revisions again before publishing a new candidate. [Audit action 1](../../../sprint-change-proposal-2026-11-19/sprint-change-proposal-2026-11-19.md#release-and-deployment)

**Origin (2026-11-15):** [sprint-change-proposal-2026-11-15.md](../../../sprint-change-proposal-2026-11-15/sprint-change-proposal-2026-11-15.md). `eng/builds-tuple.json` binds about 12 identities of one Builds release. Composition source compiles in release identities, such as `IsPublishedPair`'s AppHost and Tooling DLL hashes. 180 of 706 Platform commits since 2026-11-01 touched `builds-tuple.json`. 2026-11-18: also removes the declaration and image allowlists behind HXP020 ([proposal](../../../sprint-change-proposal-2026-11-18/sprint-change-proposal-2026-11-18.md)).

**Acceptance Criteria:**

**Given** the Builds binding
**When** inspected
**Then** it records the Builds version and release tag only, matching `.config/dotnet-tools.json`
**And** no release, run or artifact ID or hand-maintained artifact hash remains in it

**Given** restore in CI
**When** packages are restored
**Then** lock files record the content hashes of Builds and owner packages, and CI restores in locked mode
**And** a package whose content differs from its lock-file hash fails restore

**Given** Composition source
**When** inspected
**Then** it contains no Builds or owner-module release-identity literal
**And** Builds tool admission uses a version compatibility rule against the pinned version, and its tests cover accepted, older and newer versions

**Given** owner-module declarations and images
**When** Composition admits a package-mode run
**Then** it uses no hardcoded declaration-hash or image-digest allowlist and no measured image cohort (`PlatformPartiesPackageCatalogQualification`, `PlatformCurrentOwnerProof`)
**And** each test project declares one package integration profile, so `platform-current-package` is retired

**Given** a new Builds or owner-module release
**When** Platform adopts it
**Then** the change consists of the version bump and regenerated lock files, with no edit to C#, Python verifiers or documentation

**Given** AR-12 run descriptors and results
**When** a run records its evidence
**Then** they still bind the candidate revision and the expected and actually loaded content identities, with expected identities taken from the lock files

## Prior builds

### [spec-2-14-retire-sdk42-catalog-views.md](../../../archive-v6/spec-2-14-retire-sdk42-catalog-views.md)

- Original build status: superseded.
- Recorded baseline: 87c857dfc8567ebf9176cab7ba41d591ec299289.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

Retire the SDK 4.2 views so Platform resolves the latest stable owner packages. Prove Debug/source Composition, package-mode operation digest readiness, and the Parties integration, lifecycle and attachment paths on the new tuple.

## Boundaries & Constraints

Use detached scratch worktrees for module changes and `run-with-temp` for disposable jobs. Approve each push and each dispatch separately. Scan the public Platform diff and use the maintainer's default GitHub login for Platform pushes. Preserve existing admission, release and CI checks. Keep one compact summary per slice. Limit Platform edits to adoption and the code, controls and documentation directly tied to retiring the views. If an owner changes behavior, stop and identify the test, owner and exact commit.

Retire the Timesheets selector with the remaining shared selectors. The current net11 Timesheets release overrides it and is outside the Platform package tuple. Its standalone version bump is independent.

</frozen-after-approval>

## Code Map

- Builds `Props/Directory.Packages.props` contains all four selectors. Corresponding checks are in `Tools/test-authoritative-package-catalog.ps1`, `Tools/test_evaluated_catalog_modes.py`, and Module.Tests `Workspace/CompositionCatalogPackageViewTests.cs` and `PackagedHostCatalogTests.cs`. `Tools/G4PackageQualification.functions.ps1` ties packaged-host qualification to the old selector. Keep frozen v1 schema evidence.
- Parties `Directory.Packages.props` applies EventStore 5.4.0 explicitly to two runtime projects. Contracts 4.0.0 still publishes minimum dependencies on EventStore 4.2.0 and McpCli 2.0.1. `.github/workflows/ci.yml` requires live `platform-package` on Platform v2.2.2. Builds `Workspace/PlatformIdentityResolver.cs` requires its paired Builds gitlink for Parties. The old Platform reader admits only the SDK 4.2 cohort.
- Builds `Runtime/CompositionDeclaration{Closure,Options}.cs` checks a release table currently ending at the old cohort. The view retirement must carry the new identities through authenticated declaration inputs without adding an allowlist.
- Platform `eng/current_catalog_view.py`, `eng/run_tuple_ci.py`, suite inventories, corresponding tests and the TestExtension fixture depend on SDK 4.2 selection. The current EventStore 5.4.0, Tenants 8.0.2 and Memories 4.1.0 release tags already carry declaration bytes identical to Platform's snapshots.

## Tasks & Acceptance

**Execution**

- [ ] In Builds, remove the Parties view and conditional use of it. Update the affected catalog tests and generated catalog metadata. Run existing Builds controls and Parties package-mode compile probes. Review, push after approval, and verify a release from the exact green source, with separate approval for a dispatch.
- [ ] In Parties, adopt the first Builds release in the tool/catalog pins and compile, test and inspect pack output on the current SDK. Keep historical compatibility jobs explicit. Prove the existing release gate on a matching released Platform/Builds pair before publishing.
- [ ] If that gate makes Parties-first circular, test a transition using published Parties 4.0.0 against current central pins. Require a green Platform tuple and the unchanged live Parties gate before relying on the transition. Report the exact failing test, owner and commit if behavior changes.
- [ ] In Builds, retire the Platform, packaged-host and Timesheets selectors and update their existing controls. Select the published Parties release in both family defaults and verify the real AppHost, EventStoreHost and UI host package graph. If a transition was needed, follow it with a final Parties pin. Verify tags, NuGet package dependencies and release identities before each adoption.
- [ ] In Platform, bump the Builds gitlink, tool manifest, version range and binding. Update release provenance and owner gitlinks as required, regenerate tool/owner locks and the current tuple binding. Move `tuple-ci.yml` and existing suite verification to the authenticated current SDK and adapt only controls tied to SDK 4.2. Preserve test coverage and verify Debug/source, locked Release, AC1 and matrix row 5. Scan the diff before seeking approval to land it.

**Acceptance criteria**

- Given the released catalog, when Platform and Parties resolve and build their active graphs, then the owner lock and tuple suites resolve the latest cohort and contain no SDK 4.2 selection.
- Given the mapped Parties declaration, when integration and lifecycle run live, then readiness passes, the result identifies the Release owner and immutable dependency images, and cleanup accounts for the owned resources. The attached suite compiles and runs under its declared profile.
- Given the landed Platform SHA, when hosted `tuple-ci.yml` completes, then source resolution, all three current suites and the verdict are green with zero skips.

## Implementation Notes

The owner approved the plan on 2026-11-20. The first implementation handoff covers the first Builds change through local verification. Use the detached worktree at `/home/administrator/projects/hexalith/builds-2-14-view`, based on `aaf27a2c9e1a91a8ea215bafaf6db3891a464fd8`. The Platform checkout, module gitlinks and publication steps follow only after the local first change and separate owner authorization. Leave commit preparation and publication to the parent. The next links depend on the published first release. For owning-repo guidance, the umbrella declares the AI.Tools root submodule, and its ordinary Hexalith instructions are available at `/home/administrator/projects/hexalith/platform/references/Hexalith.AI.Tools`. Do not mutate module checkouts under Platform.

### Builds first slice

Builds main `2c33b2d749a2f7b8c67a15130a815996f83a51a5` still failed `Assert-PackagedHostCatalogViews` for AppHost. Builds `874576d42b8e8668cce3f57bc1952175b0f19cfc` introduced the regression. The original candidate `e9e4cd501f44f76e764b906d16dbadaf1c3e334f` is preserved in `~/projects/hexalith/builds-2-14-view`.

The replacement is `eb298a4df75baf83d46c7514ea1f203a9f690b51` in the detached `~/projects/hexalith/builds-2-14-view-replacement` worktree. The audit binds catalog commit `3be0f781f37af47aa35e5eafdf0ae3bfa7f1878d`. The Platform, packaged-host and Timesheets selectors retain the 4.2 fallback. Parties and the shared default select EventStore 5.4.0. Commitlint 21.2.4 passed for both commits.

The packaged-host smoke check, 376 authoritative catalog probes, 17 packaged-host and frozen-v1 controls, 8 Python catalog tests and 48 focused .NET tests passed. The 331-package audit and all Builds CI catalog checks passed. The full Module.Tests run passed 3,165 tests with four context-dependent skips and zero failures. Parties `787aef2deed296b48677f01c9ace2d84e3f03cd5` built Contracts and AttachedLifecycleTests in Release package mode with zero warnings or errors. Restored assets confirm EventStore 5.4.0 for both projects and McpCli 3.0.0 for Contracts.

The owner approved `eb298a4df75baf83d46c7514ea1f203a9f690b51` and it was pushed to Builds main. The hosted public API check rejected the removal of `HexalithPartiesSdk42CatalogView` against the Builds v6.4.4 baseline. EventStore 5.4.0 remains the latest stable version for all 13 catalog packages on NuGet. [Failed public API job](https://github.com/Hexalith/Hexalith.Builds/actions/runs/44762139869/job/136377143725)

Detached follow-up `6548f2486a0cb1618e99a503bce999a00ec857fa` documents the removal and carries its breaking-change marker. Commitlint, the public API check, the packaged-host check and audit validation passed locally. The pinned semantic-release analyzer classified the change as major. The owner approved the follow-up and it was pushed to Builds main. Hosted CI passed on that exact SHA, and Builds main was verified at the same commit. The owner separately approved release dispatch from the same revision. [Successful push CI](https://github.com/Hexalith/Hexalith.Builds/actions/runs/44764079404) · [Approved release run](https://github.com/Hexalith/Hexalith.Builds/actions/runs/44772694806)

The approved Builds release failed at `Check processed release security findings` on source `6548f2486a0cb1618e99a503bce999a00ec857fa`. Both CodeQL jobs reported the same four open high-severity Python alerts. Builds shared release tooling owns the gate. Builds `9e403c3b813a8d273057355201ed59d1f298757f` added Python to release scanning. Version calculation, package build and publication were skipped. [Release outcome](https://github.com/Hexalith/Hexalith.Builds/actions/runs/44772694806)

- `Github/lib/publish_spike.py:241` at `b260185ebe0d0dd1ae9507b16f2b49b366ccd47c`. [Alert 1](https://github.com/Hexalith/Hexalith.Builds/security/code-scanning/1)
- `Github/lib/tests/test_release_draft.py:472` at `4dd100c62ee8d5dd2952cfaa5c2516245d5e1c1c`. [Alert 2](https://github.com/Hexalith/Hexalith.Builds/security/code-scanning/2)
- `Github/lib/tests/test_release_publish.py:174` at `9517bca108b07750e31b1af6df6cfde2bd691bc9`. [Alert 3](https://github.com/Hexalith/Hexalith.Builds/security/code-scanning/3)
- `Github/split-publication/tests/test_split_publication.py:658` at `daed31053919862fa7b65c94706a1d2c66d80701`. [Alert 4](https://github.com/Hexalith/Hexalith.Builds/security/code-scanning/4)

## Spec Change Log

- 2026-11-27: Marked `superseded` by `story-pin-builds-and-owner-modules-by-released-version-plan.md` after Builds 6.9.1, Parties 4.0.1, and Platform `v2.9.0` retired the SDK 4.2 catalog views and moved locks and tuple CI onto the unified catalog.

## Review Triage Log

## Verification

The disposable planning probe built Parties Contracts and AttachedLifecycleTests on the prospective catalog with zero warnings and errors. Check the complete catalog and package tests, the plain Debug Composition build and tests, and all three live profiles with `NO_COLOR=1 TERM=dumb`. Use `dotnet -nodeReuse:false` for Builds and run the existing PowerShell controls with `~/.dotnet/tools/pwsh`. Verify exact hosted run SHAs and preserve one compact summary.

### [spec-2-14-reconcile-the-five-dependency-revisions.md](../../../archive-v6/spec-2-14-reconcile-the-five-dependency-revisions.md)

- Original build status: done.
- Recorded baseline: e899cf23dda711fbd85db9ec2b87365d9453ab60.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Main's tuple CI has failed `read_selection` since the `707cf901` submodule sync. The five dependency gitlinks no longer match the committed bindings: Builds `99baf1db` (v6.4.1) against pin 6.3.2, plus EventStore `2ec21f63` (v5.4.0), Parties `fc509479`, Tenants `d04974cf` and Memories `0856785c` (v4.1.0) against `eng/current-tuple-source.json`. Audit action 1 requires reconciling them before a new candidate is published.

**Approach:** Adopt the selected five revisions on one commit through the documented adoption procedures, as version bumps plus regenerated locks and binding. Prove it with a hosted tuple CI run linked to that commit. This also exercises the 2.14 criterion that an adoption needs no edit to C#, verifiers or docs.

**Decisions (owner, 2026-11-19):**
- **Revisions: upstream main heads plus Builds v6.4.3** (renegotiated 2026-11-20 from v6.4.2).
  - EventStore `2ec21f63` (v5.4.0), Memories `0856785c` (v4.1.0), Tenants `d04974cf` and Parties `fc509479` stay where they are; only their binding entries change.
  - Builds moves to v6.4.3 `dc225a69`, with every pin at 6.4.3 and the range floor `[6.4.3, 7.0.0-0)`. The `0e922c8c` commit on main pins `apphost.cs` Dapr hosting to 17.0.0-beta.1078, and only v6.4.3's catalog selects that version. `verify-platform-pins.py` requires the two to match.
- **Redrift:** `/pushall` resyncing gitlinks without refreshing the binding is out of scope. It is logged in deferred-work.
- **Size:** keep one spec (about 1,900 tokens).
- **SDK guard (renegotiated 2026-11-19):** `eng/test_source_sdk_propagation.py:41` accepted only a fixed list of EventStore source SDKs, and Builds moves the default to 5.3.1 in v6.4.2 (Builds `e3ab0a85`) and to 5.4.0 in v6.4.3. Replace the list with a range rule: a parseable version of at least 4.1.0, read the way `d80bdc94` reads versions. Land it first as its own `test(ci): …` commit.
- **Release (renegotiated 2026-11-20):** `b8048739` (`fix: story 2.14`, the planning commit) and `0e922c8c` (`fix(deps)`) are already on `origin/main`. The first green tuple CI on main therefore cuts a patch release, v2.2.3, and the owner accepts it. Nothing is reworded or force-pushed.

## Boundaries & Constraints

**Always:**
- Change only these:
  - the Builds pins (`eng/builds-tuple.json`, `.config/dotnet-tools.json`, the `hexalith-platform.json` range floor);
  - gitlinks that the selection moves;
  - the generated `eng/builds-tool.lock.json`, `eng/owner-packages.lock.json` and `eng/current-tuple-source.json`;
  - this story's compact evidence summary and sprint-status line.
- Commit the gitlinks and pins before running the generators, because they read `HEAD`.
- Land on `main` as two commits over `origin/main` `b8048739`: first the `test(ci)` guard commit (only `eng/test_source_sdk_propagation.py`), then the single `build(deps): …` adoption commit.

**Never:**
- Edit C#, Python verifiers, tests or docs to make the adoption pass, except the SDK guard decided above. If a check fails because an owner revision changed behavior, stop and report the failing test and the owner commit.
- Change `provenance.json` or the declaration snapshots, or retire the SDK 4.2 view. Those belong to the deferred view slice.
- Touch module repositories or their remotes.
- Push or dispatch without the owner's yes at that moment.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Reconciled commit | Selected gitlinks, pins and regenerated files committed | `read_selection`, `builds_publication`, `builds_tuple`, `verify_checkout` and lock `--check` pass; current42, base42 and extensions pass with positive counts and zero skips | N/A |
| Generator before commit | Gitlink moved but uncommitted | The generator refuses, or locks the previous catalog | Commit first, then regenerate |
| Behavior change in an owner revision | A suite fails on the new revision | Work stops with the test, owner and commit named | No source edit; owner decides |
| Tag and gitlink disagree | Builds tag commit ≠ gitlink | `builds_publication` refuses | Move the gitlink to the tag's commit |

</frozen-after-approval>

## Code Map

- `eng/current_tuple_source.py:50-85` `read_selection`: each owner gitlink must equal `sourceRevision`, and `provenance.json` must equal its digest. `:103-121` `verify_checkout` compares the owner checkout HEAD and manifest. `:125` `create_binding` reads Git objects only.
- `eng/prepare_tuple_sources.py binding --source <sha|tree> [--output new.json]`: regenerates the binding. The four owner manifests are byte-identical at old and new revisions, so only `sourceRevision` changes.
- Builds: `eng/builds_tuple.py:70,80` reads the gitlink from `HEAD` and verifies the catalog blob. `eng/builds_publication.py --revision <sha>` requires the release tag to name the gitlink (needs `GH_TOKEN`). `eng/builds_tool_lock.py` downloads, verifies and rewrites the lock; it has no `--check`.
  - Catalog 6.3.2 → 6.4.x changes only the net11 defaults (EventStore 5.3.1, Tenants 8.0.2, Folders 2.0.1) and adds `Props/AspireAppHost.Build.targets`. v6.4.1 and v6.4.2 have identical `Props/`.
  - v6.4.2 → v6.4.3 changes `Props/Directory.Packages.props` only in defaults: Dapr hosting 1052 → 1078, EventStore 5.3.1 → 5.4.0, Memories 4.0.0 → 4.1.0, Conversations 2.0.0 → 2.1.0 and FrontComposer 6.0.0 → 6.0.1. The SDK 4.2 view versions are unchanged. The catalog blob changes from `29dcf83b` to `eca86204`, so `owner_packages_lock.py --check` may report drift; regenerating that lock is allowed.
- `eng/owner_packages_lock.py`: `pinned_catalog` (:234) reads the Builds gitlink, and `run_built_owner_references` (:120) reads the Parties gitlink and checkout. The 18 locked packages are SDK 4.2 view versions (EventStore 4.2.0, Tenants 7.0.7, Memories 3.0.27, Parties 3.1.1, McpCli 2.0.1). `--check` reported `current` on 2026-11-19 at `HEAD` (Builds `99baf1db`, Parties `fc509479`). v6.4.2 has the same catalog blob, `29dcf83b`; v6.4.3 does not (see above).
- What the suites read: Parties is built from source as the Release owner (`PlatformCurrentOwnerProof.cs:300`; its checkout must equal the gitlink, `PlatformPartiesRunProof.cs:92-93`), and `Protection.Tests.csproj:16-19` compiles three EventStore files. Tenants and Memories supply only their manifests. CI sets `UseHexalithProjectReferences=false` (`run_tuple_ci.py:351`).
- Procedures: `eng/tuple-source-preparation.md:9-24` (binding from `git write-tree`), `:57-67` (Builds release), `:92-107` (owner release). No hardcoded revision outside the five pin files.
- `.github/workflows/tuple-ci.yml` lists the hosted checks. `source-release.yml` follows on `workflow_run`. Two `fix` commits, `0e922c8c` and `b8048739`, are already on main, so a green run releases v2.2.3.

## Tasks & Acceptance

**Execution:**
- [x] Worktree `/home/administrator/projects/hexalith/platform-2-14-reconcile`, branch `chore/2-14-reconcile-revisions` from `origin/main`. Initialize the submodules by reusing local objects (`--reference`). Other sessions' `/pushall` commits the main checkout.
- [x] `eng/builds-tuple.json`, `.config/dotnet-tools.json`, `hexalith-platform.json`, `references/Hexalith.Builds`: set 6.4.3/v6.4.3 and the floor `[6.4.3, 7.0.0-0)`, move the gitlink to `dc225a69` (and its checkout), run `python3 eng/builds_tool_lock.py`, then commit.
- [x] `eng/current-tuple-source.json`: regenerate it with `prepare_tuple_sources.py binding --source <HEAD>`, and check that only the four `sourceRevision` values change. Run `owner_packages_lock.py --check`, regenerate only if it reports drift, then commit.
- [x] `eng/test_source_sdk_propagation.py:41`: replace the fixed SDK list with the range rule (a parseable version of at least 4.1.0). Add a negative case if the file has a natural place for one. Commit it alone as `test(ci): …` (`277e520c`, on `e899cf23`).
- [x] Rebase `277e520c` onto `origin/main` `b8048739` (the result must touch only that test file), then redo the two adoption tasks above on top of it as one `build(deps)` commit.
- [x] Run the Verification commands. Write `_bmad-output/implementation-artifacts/evidence/2-14-reconcile/summary.md` with the revisions, commands, counts and run link; no bulk logs.
- [x] With the owner's yes, land a single fast-forward `build(deps)` commit on `main`, then record the hosted tuple CI run in the summary and in the sprint-status comment.

**Acceptance Criteria:**
- Given the landed commit, when hosted tuple CI runs, then `resolve-sources`, `tuple` and `tuple-verdict` are green and the run is linked from the evidence summary.
- Given that commit's diff against its parent, when inspected, then it contains only the files listed under Always.

## Design Notes

The selected revisions keep the gitlinks on upstream main, which `/pushall` already selects. Of the owner sources, only Parties (built from source) and three EventStore files reach the build. The rest supply only manifests that have not changed. EventStore and Memories are therefore pure binding refreshes.

## Verification

**Commands** (`export PATH="$HOME/.dotnet/tools:$PATH"`; builds use `-nodeReuse:false`):
- `python3 -B eng/test_current_tuple_source.py`, then `read_selection` and `verify_checkout` on `HEAD` -- expected: pass.
- `python3 -B eng/builds_tuple.py` equals `git -C references/Hexalith.Builds rev-parse HEAD`, and `python3 -B eng/builds_publication.py --revision $(git rev-parse HEAD)` passes.
- `python3 -B eng/owner_packages_lock.py --check` -- expected: pass.
- The `tuple-ci.yml` control step (`npm run test:source-release`, `test_tuple_sdk_suites.py`, `test_builds_publication.py`, `test_builds_tool_lock.py`, `test_bound_builds.py`) -- expected: pass.
- `NO_COLOR=1 TERM=dumb python3 eng/run_tuple_ci.py --evidence artifacts/<suite> --suite <current42|base42|extensions> --eventstore-sdk 4.2.0` -- expected: positive counts, zero skips.

## Spec Change Log

- 2026-11-19: Implementation stopped at current42 `source-sdk-propagation-controls`. The fixed SDK list at `eng/test_source_sdk_propagation.py:41` rejects the Builds v6.4.2 default, EventStore 5.3.1. The owner chose the range rule as a separate `test(ci)` commit, and a `docs(planning)` reword of `7c283bcb`. Commits `f42c5062` and `59c2e652` are kept and get squashed after the guard commit.
- 2026-11-20: The v6.4.2 tree (`277e520c` + `954b320a`, based on `e899cf23`) passed locally: control step, current42 380/380, base42 67/67, extensions 9/9. Meanwhile `origin/main` gained `0e922c8c` (apphost Dapr 1078) and `b8048739` (the pushed `7c283bcb` content), and Builds released v6.4.3. The v6.4.2 adoption would fail `pin-alignment` on main, so the owner retargeted to v6.4.3 and accepted the v2.2.3 release. The `docs(planning)` reword is moot. For review, diff the landing commits against `b8048739`, not `baseline_commit`, because the commits in between are another session's work.
- 2026-11-20: The v6.4.3 adoption passed on `b8048739`. The commits are `1eb8c269` `test(ci)` and `b334e161` `build(deps)`: the latter is `0f428198` amended with the evidence summary and the sprint-status line. Results: control step, current42 380/380, base42 67/67, extensions 9/9, zero skips. After the amend, `read_selection`, `verify_checkout`, the lock `--check` and `builds_publication` were rerun. The matrix rows are covered by `test_current_tuple_source.py` (committed-binding and worktree-mutation tests), `test_tag_drift_from_the_gitlink_refuses`, and the two documented stops.
- 2026-11-20: Review iteration 0 produced seven patches (rows 1, 2, 6, 9, 10, 11 and 16) and rejected twelve findings; no loopback. The final stack is `527c3fec` `test(ci)` and `5f684500` `build(deps)` on `b8048739`. These were rerun on it: the control step (84, 14, 30, 21, 13, 8, 12), `test_current_tuple_source` (16), `test_owner_packages_lock` (11), `read_selection`, `verify_checkout`, `builds_tuple`, `builds_publication` and the lock `--check`. The suites were not rerun after the comment-only patch; hosted CI on the landed commit is the gate.
- 2026-11-20: With the owner's yes, `527c3fec` and `5f684500` were pushed as a fast-forward of `b8048739`. Hosted tuple CI run 44712072381 passed `resolve-sources`, `tuple` and `tuple-verdict`: current42 380, base42 67, extensions 9, zero skips. Source release 44723218751 published v2.2.3 at `5f684500`. Audit action `audit-2026-11-19-candidate-repair` is marked done. The adoption needed the `test(ci)` guard edit, so the no-edit adoption criterion applies from the next Builds bump onward.

## Review Triage Log

Iteration 0, diff `b8048739..b334e161`, from three layers: blind, edge-case and verification-gap.

| # | Layer | Finding | Verdict | Evidence | Route |
|---|-------|---------|---------|----------|-------|
| 1 | blind | The summary relies on "the spec's change log", but the landed tree has the stale `b8048739` copy of the spec | low | `b334e161` holds the draft spec (v6.4.2, no change log); the amended spec is uncommitted in the main checkout | patch: write the attempt history in the summary |
| 2 | blind | Verification names the unreachable `0f428198`, truncated, and leaves out the checks rerun on the final commit | low | The amend replaced `0f428198`; the summary doesn't list the reruns of `read_selection`, `verify_checkout`, lock `--check` and `builds_publication` | patch: give the full SHA and list the reruns |
| 3 | blind | The evidence doesn't record which source SDK the controls passed against | false | `artifacts/.../source-sdk-metadata/evaluation-0.stdout` records `HexalithEventStoreVersion` 5.4.0 from the real MSBuild evaluation | reject |
| 4 | blind | `parsed()` is copied from `verify_sdk_gates.py` rather than shared | low | It is a verbatim copy, but a shared module across `eng/` and `tests/catalog-builder/` adds import plumbing, and the drift risk is small | reject (low; the fix is more than a direct correction) |
| 5 | blind | The docstring says "MSBuild's version-function reading", but whitespace and Int32 handling differ from MSBuild | low | The docstring matches the existing `verify_sdk_gates.py` helper; catalog defaults never carry whitespace or exceed Int32 | reject (low; rewording only one copy makes the two diverge) |
| 6 | blind | The `SOURCE_SDK_FLOOR` comment calls the catalog default a range rule and 4.1.0 "the oldest recorded source SDK" | low | The range belongs to the guard, not the catalog; 4.1.0 is the oldest value the old list held | patch: reword the comment |
| 7 | blind | The control misses boundary cases (`4.1.0-preview.1`, `4.1`, `4.0.99`, `4.1.0.0`, bare `v`) | low | Ignoring the prerelease suffix is MSBuild's own semantics, and the catalog default moves only forward | reject (low; unlikely, and the fix adds cases) |
| 8 | blind | The new control tests the helper, not the `setUpClass` call, and is pure Python under a "real metadata" scope | low | Catching a regression would need a future edit that drops the call; the scope string is an existing label | reject (low; the fix adds a refusal-path harness) |
| 9 | blind | Summary labels are ambiguous: run-controls 30 versus the SDK controls' 30, "Groups" undefined, 5.4.0 versus `--eventstore-sdk 4.2.0` | low | The rows use short labels, and both counts are 30 | patch: name the scripts, define groups, explain the SDK 4.2 view |
| 10 | blind | The summary leaves out the other catalog changes and the code change in the Builds range | low | `99baf1db..dc225a69` also moves Conversations, FrontComposer, Memories and the catalog blob, and includes `fix(release)` | patch: add one bullet |
| 11 | blind | The summary doesn't mention the v2.2.3 release, and the audit action item has no pointer | low | The hosted placeholder has no source-release slot. The action item correctly stays open until hosted CI qualifies; it closes in the post-landing record | patch: add a release line and slot (the action item closes after landing) |
| 12 | edge | The guard refuses a default with surrounding whitespace | low | The catalog writes plain `5.4.0`; the case is unreachable from the controlled catalog | reject (low; unlikely, and the fix adds a branch) |
| 13 | edge | The guard admits a part that overflows Int32 | low | Unrealistic version; MSBuild would then fail loudly in later controls | reject (low; unlikely, and the fix adds a guard) |
| 14 | edge | A non-normalized default (`v5.4.0`, `5.4`) passes the guard, then misses the exact asset keys | low | The later controls fail loudly; the catalog always writes three-part versions | reject (low; loud failure, and the fix adds a check) |
| 15 | edge + gap | A default of 4.1.0 equals the explicit control SDK, so the precedence controls pass vacuously | low | The old list admitted 4.1.0 too; the default is 5.4.0 and only moves forward; "at least 4.1.0" is the frozen decision | reject (low, unchanged by this story; a fix would contradict the frozen decision) |
| 16 | edge | The commit message says v6.4.2 moved the default to 5.3.1, but `e3ab0a85` is already in v6.3.3 and v6.4.0 | low | `git tag --contains e3ab0a85` lists v6.3.3 first | patch: correct the `1eb8c269` message |
| 17 | edge | The no-edit adoption criterion would be recorded as exercised although a gating control changed | low | The frozen Intent sentence; the summary and commits make no such claim. The step-05 report says the criterion holds only from the next adoption | reject (the fix edits the spec) |
| 18 | edge | The worktree is on a detached HEAD, not branch `chore/2-14-reconcile-revisions` | low | This is deliberate: `/pushall` merges local `refs/heads` (memory). The worktree HEAD and its reflog keep the commits reachable | reject (low) |
| 19 | edge | The task says "a single fast-forward `build(deps)` commit", but two commits land | low | The frozen Always now lists two commits; only the task line is stale | reject (the fix edits the spec) |

### [spec-2-14-admit-owner-packages-by-lock.md](../../../archive-v6/spec-2-14-admit-owner-packages-by-lock.md)

- Original build status: done.
- Recorded baseline: f3f96b2ed5ee877597de66ce10bf11a4843629b7.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Composition admits owner packages (EventStore, Tenants, Memories, Parties, McpCli) through 18 hand-maintained DLL hash tables. Exact owner-version tuples select those tables, and project files carry exact-version conditions too. A new owner release is refused until C# changes. That blocks retiring the Builds Parties SDK 4.2 view, the HXR021 cause, by a version bump.

**Approach:** A generated, CI-enforced owner package lock supplies the expected package content. Composition checks each owner package it loads against the lock, and derives the expected DLL identities from the lock-verified archive. It records expected against loaded identities (AR-12). Version admission becomes a rule.

**Decisions (owner, 2026-11-19):**
- **Lock form:** a Platform-generated `eng/owner-packages.lock.json` holding `{id, version, contentHash}`, checked before any run effect. This follows the `builds-tool.lock.json` precedent, not native NuGet `packages.lock.json`. The story's "fails restore" is met as "fails before any run effect".
- **Repository scope:** Platform only. No Parties lock files and no Parties push in this slice.
- **Size:** keep one spec (about 2,900 tokens). The length is the Code Map's file inventory.

## Boundaries & Constraints

**Always:**
- Fail closed before any run effect, naming the package or assembly, when:
  - no lock entry exists;
  - the lock entry names another version;
  - the archive bytes differ from `contentHash`;
  - a loaded DLL differs from its archive member.
- Generate the lock the way the Builds tool lock is generated: `dotnet nuget verify --all` must pass and the hash must equal the nuget.org `packageHash`. Adopting a release means a version bump plus a regenerated lock.
- Run-built Parties bodies (the sealed Release owner, `currentOwnerArtifacts`) keep their run-bound authority; they are not locked.
- Keep candidate binding, declaration and topology checks, image digest binding and receipts.
- Turn the exact-version compile conditions in project files into version-range rules.
- Retire the cohort-keyed .NET 10 seed reader with the cohorts. No current run benefits from it: the 2.14 lifecycle run refused all four net10 images. Retiring the SDK 4.2 view removes its purpose.

**Never:**
- Hash, revision or owner release-version literals in `src/` for package admission.
- Retiring the SDK 4.2 view, changing pins or gitlinks, cutting a release, or pushing.
- `PlatformHostedReferenceMapping` (the Story 1.17 owner-approved hosted source tuple), and the redis/falkordb/postgres/daprd image digests.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Current pins | Catalog versions with a regenerated lock | Admitted; evidence lists lock id, version, `contentHash`, member sha256 and loaded sha256 | N/A |
| New release | Real Tenants 8.0.1 / EventStore 5.2.0 packages with lock entries | Admitted with no C# edit | N/A |
| Unknown version | Catalog version without a lock entry | Refused, naming the package and version | Fail closed |
| Stale lock | Lock entry names another version | Refused | Fail closed |
| Tampered archive | `.nupkg` bytes differ from `contentHash` | Refused, naming the package | Fail closed |
| Substituted DLL | Loaded DLL differs from its archive member | Refused, naming the assembly | Fail closed |

</frozen-after-approval>

## Code Map

Aliases: C = `src/Hexalith.Platform.Composition`, B = `src/Hexalith.Platform.CatalogBuilder`, T = `tests/Hexalith.Platform.Composition.Tests`.

- **`B/PublishedCatalogArtifactCohort.cs`:**
  - 18 tables (:340-361), version selectors `For*Versions` (:194-259) and verifiers (:269-330).
  - It is linked into Composition (`Hexalith.Platform.Composition.csproj:68`) and copied into the generated reader (`C/PlatformRoutingCatalog.cs:69`). Its replacement keeps the link and copy pattern.
- **`C/PlatformPackageCatalogQualification.cs`:**
  - `RequirePackageCohort`/`Select*Cohort` (:86-140) refuse unknown tuples, and `VerifyPackageBytes` is at :94.
  - The McpCli `"2.0.0"` literal is at :123. `HasQualifiedSdkBytes` is used only by tests.
- **`C/PlatformRoutingCatalog.cs`:** :30-37 selects the cohort; :60-66 and :88 hold the net10 seed switch and the extraction; :94 has the reader request (`qualificationCohort`, `currentOwnerArtifacts`).
- **`B/Program.cs`:**
  - The cohort owner sets and verifiers are at :25-65, and the receipt's `loadedArtifacts` at :152-160.
  - Derive the owner set from the request's owners. `C/PlatformCatalogContractBinding.Resolve` already builds that set from the declared graph.
- **`C/PlatformCurrentOwnerProof.cs`:**
  - The cohort is at :32/:92, the SDK DLL checks at :143-147, the `project.assets.json` version scan at :178-200, and the receipt check at :260.
  - Isolated package folders: `build-packages` and `reader-packages` (:78-79, :107-128).
- **`C/PlatformCurrentOwnerObservation.cs`:** :33 is the mapped SDK DLL check; :61-62 are `sdkBodies`/`runtimeBodies`.
- **`C/PlatformPublishedEventStoreSeed.cs`:** retire it, including its literals.
- **Exact-version conditions:** `Hexalith.Platform.Composition.csproj:19-24,46,70`, `B/Hexalith.Platform.CatalogBuilder.csproj:3` and `src/Hexalith.Platform.EventStoreHost/Hexalith.Platform.EventStoreHost.csproj:19-25`. These are compile-time API constants, so the rules must keep today's results for current pins.
- **Precedent to reuse:**
  - `eng/builds_tool_lock.py` and `eng/builds-tool.lock.json`
  - `eng/test_builds_tool_lock.py`, run by `.github/workflows/tuple-ci.yml:96`
  - The tool's AR-12 expected/loaded handling in `eng/run_tuple_ci.py:122-141` and `eng/prepare_builds_artifacts.py:82-125`
- **Tests:**
  - 24 T files use cohort members. The heaviest are `PlatformCurrentPackageArtifactCohortTests`, `PlatformSdk420ArtifactCohortTests`, `PlatformCurrentReferenceCohortTests`, `PlatformSdk42PublishedPartiesCohortTests`, `PlatformPublishedPartiesCohortTests`, `PlatformEventStorePackageTestCohortTests`, `PlatformSdk42EventStorePackageTestCohortTests`, `PlatformPartiesPackageFixture` and `PlatformMcpCliCatalogSelectionTests`.
  - Five `tests/catalog-builder/verify_*.py` scripts send `qualificationCohort`.
  - `docs/implementation/current-package-cohort-20261112{,-memories27}.json` restates package hashes.
  - Keep the `eng/tuple-ci-*-suites.json` inventories accurate.

## Tasks & Acceptance

**Execution:**
- [x] `eng/owner_packages_lock.py`, `eng/owner-packages.lock.json`, `eng/test_owner_packages_lock.py`, `.github/workflows/tuple-ci.yml` -- generate `{id, version, contentHash}` for every owner package that the pinned catalog selects for Platform's package-mode surfaces, and check it in CI -- this is the single integrity source.
- [x] `B/PublishedCatalogArtifactCohort.cs` → a lock verifier (same link and copy) -- check the archive against `contentHash`, derive member sha256 and compare it with the loaded DLL -- this replaces the tables.
- [x] `C/PlatformPackageCatalogQualification.cs`, `C/PlatformRoutingCatalog.cs`, `B/Program.cs`, `C/PlatformCurrentOwnerProof.cs`, `C/PlatformCurrentOwnerObservation.cs`, `C/PlatformPublishedEventStoreSeed.cs` -- verify through the lock and take owner sets from the declared graph. Send the lock path instead of a cohort, record the AR-12 expected/loaded pairs, and retire the net10 seed path -- this removes the version tuples.
- [x] The three project files -- replace exact-version lists with range rules -- adopting a new release then needs no project edit.
- [x] T, `tests/catalog-builder/`, `docs/implementation/current-package-cohort-*.json` -- cover the matrix, including the real Tenants 8.0.1 / EventStore 5.2.0 row. Keep the substitution cases and delete the cohort-only tests and docs.
- [x] `eng/tuple-source-preparation.md`, `README.md`, `docs/package-catalog-qualification.md` -- add lock regeneration to the adoption procedure.

**Acceptance Criteria:**
- Given `src/` and the project files, when scanned for owner hash, revision and version literals used in package admission, then none remain (the Never exclusions apply).
- Given the current pins, when the three `eng/run_tuple_ci.py` suites run, then each passes with a positive count and zero skips.

## Design Notes

Work only in a new worktree, `/home/administrator/projects/hexalith/platform-2-14-locks`, on branch `feat/2-14-owner-package-lock` from local `main`. Other sessions' `/pushall` commits the main checkout's working tree. Do not commit, push, or touch module checkouts or remotes.

To find the expected identity of an assembly:
1. Map the assembly name to its package id and version (deps.json or `project.assets.json`).
2. Look up the lock entry.
3. Check the SHA-512 of the `.nupkg` in the package folder actually used.
4. Hash its `lib/<tfm>/<name>.dll` member.

## Verification

**Commands** (`export PATH="$HOME/.dotnet/tools:$PATH"`; build with `-nodeReuse:false`):
- `python3 eng/owner_packages_lock.py --check` -- expected: the lock matches the pinned catalog and nuget.org.
- `python3 -m unittest eng/test_owner_packages_lock.py eng/test_builds_tool_lock.py` -- expected: pass.
- `dotnet exec tests/Hexalith.Platform.Composition.Tests/bin/Release/net11.0/Hexalith.Platform.Composition.Tests.dll -class '*Lock*'` -- expected: the matrix rows pass with zero skips.
- `python3 eng/run_tuple_ci.py` for the base42, current42 and extensions suites, with `NO_COLOR=1 TERM=dumb` -- expected: positive counts and zero skips.

## Review Triage Log

Iteration 1 (2026-11-19). Layers: blind (B), edge-case (E), verification-gap (V; gaps pre-verified).

| Entry | Findings | Verdict | Route | Evidence |
|---|---|---|---|---|
| P1 | B1, E13 | high | patch | `tests/source-release/source-release.test.mjs:60-63` still finds the deleted `verify_public_owner_cohorts.py`/`verify_sdk420_public_parties.py` steps, so `historical.if` throws and `npm run test:source-release` fails in tuple CI. |
| P2 | B9, E6 | high | patch | `sdkBodies` became name→object over every mapped owner body; Parties `scripts/runtime_observation_contract.py:323` requires `sdkBodies == SDK` (the four name→hex bodies). |
| P3 | B12, E2, E16, V-other-1 | medium | patch | `OwnerPackageLock.VerifyReceipt` never reopens `archive`/`archiveMember` or checks the loaded file's assembly name, and `VerifyReader` no longer requires every `ObservedSdk` record, so a self-consistent forged or partial receipt passes. |
| P4 | B3, E17, V-other-2 | medium | patch | `VerifyPackageBytes` checks a fixed name list; `Hexalith.EventStore.Aspire` and `Admin.Abstractions`, loaded by Composition, are never checked, contrary to the intent and the three docs. All owner packages in the test host graph are locked. |
| P5 | B2 | medium | patch | `owner_packages_lock.py` reads both gitlinks from `HEAD` (`recorded_gitlink`, `git ls-tree HEAD`), so the documented "regenerate, then commit" order refuses or locks the old catalog. |
| P6 | V1, B8, E19 | medium | patch | No test admits a 5.2.0/8.0.1 catalog through `RequireLockedVersions`; a reintroduced version tuple in `RequireLockedPackages` would pass every test. |
| P7 | V2 | medium | patch | No test reaches `Bind`'s `VerifyPackageBytes` refusal; deleting that call passes every test. |
| P8 | V3 | medium | patch | `ReadMappedOwnerPackages` refusals (digest mismatch, missing `ObservedSdk` mapping) are untested. |
| P9 | V4 | medium | patch | The non-integration Parties branch of `RequireLockedPackages`/`VerifyPackageBytes` is never exercised; inverting its predicate passes every test. |
| P10 | B5 | medium | patch | `SURFACES` restates the project files' owner references with no check; a new reference leaves the lock incomplete and "regenerate the lock" cannot fix it. |
| P11 | B11 | medium | patch | `ReleasedDeclarationPreservesTheOrdinarySourceAndPurposeBoundary` (attempt replay, appended declaration) was not cohort-only but was deleted with both cohort files; `publishedDeclaration: true` is now dead. |
| P12 | E5, B15 | low | patch | `PlatformCurrentOwnerProof` seals `Hash(owners.Path)` instead of the admitted `owners.Sha256`. |
| P13 | E1 | low | patch | `ReaderPackageFolders(build)` runs after `catalog-pending` is created and outside the `try`, so a failure leaks the directory. |
| P14 | E10 | low | patch | `owner_packages_lock.py` main catches only `ValueError`; OSError/subprocess failures print raw tracebacks. |
| P15 | E11 | low | patch | `require_current` names no package when only the entry order differs. |
| R1 | B4 | low | reject | The EventStore host was never runtime-checked (pre-existing); the docs claim only that its packages are locked; a host check is a new path. |
| R2 | B5 (net11 restore) | low | reject | `--check` reproduces the lock for the current Parties Release closure. |
| R3 | B6, E8 | low | reject | Every catalog-builder matrix SDK (3.130.0-2, 3.132.1, 4.1.0, 4.2.0) keeps its constants; the spec licenses range rules; prerelease selection is not a catalog input. |
| R4 | B7 | false | reject | The spec derives the reader owner set from the request, which Composition writes from `PlatformCatalogContractBinding.Resolve`. |
| R5 | E15 | low | reject | Composition writes exactly the two run-bound keys; an absent key makes that body lock-verified and fail closed. |
| R6 | B10, E12 | low | reject | The weak refusal asserts sit on branches that Linux x64 CI does not take; the refusal message varies with the platform guard. The duplicated helper is cosmetic. |
| R7 | B11 (older genuine body) | low | reject | `verify_owner_package_lock_reader.py` `older-genuine-tenants-body` covers it in catalog-builder CI. |
| R8 | B13 | false | reject | The embedded `$(NuGetPackageRoot)` is NuGet's resolved global packages folder (it honours nuget.config and `RestorePackagesPath`). |
| R9 | B14 | low | reject | Every caller passes a single-target deps.json. |
| R10 | B15 (copies, prefixes) | low | reject | No divergence today; no named caller breaks. |
| R11 | E3, E4, E7, E9, E14 | low | reject | Generated deps.json files, ids from the same restore graph, five owner families only, clean CI checkouts with fail-closed refusals, and `VerifyDirectory` checking every reader owner DLL before load. |
| R12 | E18 | low | reject | The reader receipt and the current-owner proof carry the AR-12 records; a Composition record sink would be new surface. |

### [spec-2-14-retire-package-admission-allowlists.md](../../../archive-v6/spec-2-14-retire-package-admission-allowlists.md)

- Original build status: done.
- Recorded baseline: 1ffa6013577fb0aace1cab93371db98f92829244.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

Platform refuses valid package-mode runs when the Parties declaration or dependency images differ from compiled allowlists. Admit the mapped, declared package run using authenticated inputs and released dependency images, and consolidate the Parties integration project under `platform-package`.

## Boundaries & Constraints

- Use the committed owner declaration, actual test entry, trusted runner handoff, verified mapping and release snapshots. Preserve topology, runtime scope, readiness, Dapr transport and lifecycle checks. Builds still reports legitimate topology and manifest failures as HXP020.
- Build active Parties in Release against the mapped packages. Keep the source revision, built-artifact binding and native observations under the single integration profile. Lifecycle and attachment projects retain their own package profiles.
- Resolve images selected by the pinned catalog and registry binding to immutable digests before launch. Bind execution and observations to those digests. Preserve expected and loaded identities, existing package byte verification and candidate policy. A baseline-only run earns no candidate credit.
- This slice retires declaration and image allowlists and image cohorts. Owner NuGet lock files and replacement of package-only byte tables are deferred. Historical evidence retains its original subjects. CiCd story 21 owns workflow and controller retirement.

## I/O & Edge-Case Matrix

| Input | Outcome |
| --- | --- |
| Current committed Parties declaration under `platform-package` | Admitted through the real runner proof and runs the mapped Release build |
| Changed declaration, entry, mapping, or wrong owner outside the verified handoff | Refused before image probing or resource creation |
| Catalog-selected released dependency image with a new digest | Launch binds the resolved digest and records the observed identity |
| Missing or invalid image resolution, substituted image or package bytes | Refused at the corresponding verification boundary with the affected artifact named |
| Previously declared duplicate package profile | Removed from live declaration and callers. Distinct lifecycle and attachment entries still work |

</frozen-after-approval>

## Code Map

- `src/Hexalith.Platform.Composition/PlatformPartiesRunProof.cs` already binds clean Git, plan/key, mapping, manifest and entry bytes. `PlatformPartiesPackageCatalogQualification.cs` and `PlatformPackageCatalogQualification.cs` duplicate hardcoded snapshot and image checks. Preserve the Builds declaration closure and EventStore owner proof.
- `PlatformCurrentOwnerProof.cs`, `PlatformCurrentOwnerObservation.cs` and `PlatformPackageCatalogReader.cs` prepare the owner Release run, seal its inputs and bind the reader. `PlatformRoutingCatalog.cs` and `src/Hexalith.Platform.CatalogBuilder/Program.cs` consume reader evidence and verify the loaded package bodies.
- `PlatformServerBindings.cs` resolves catalog versions and owner repositories. `PlatformAppModel.cs` probes images and binds digest-qualified launch. `PlatformDaprEndpointSubscriber.cs` takes a flag currently derived from the selected cohort.
- In Parties, `scripts/render-platform-declaration.py` owns `module/hexalith.module-manifest.v2.json`. Ordinary CI already selects `platform-package`. Live native observation consumers still branch on the retired purpose and old release identities.

## Tasks & Acceptance

**Execution**

- [x] In `src/Hexalith.Platform.Composition/Platform{PartiesRunProof,PartiesPackageCatalogQualification,PackageCatalogQualification}.cs`, replace static declaration admission with exact run-bound inputs and structural checks for Parties and EventStore. Separate package byte verification from declaration and image admission.
- [x] In `src/Hexalith.Platform.Composition/Platform{AppModel,ServerBindings,CurrentOwnerProof,CurrentOwnerObservation,PackageCatalogReader,RoutingCatalog,DaprEndpointSubscriber}.cs`, select Release preparation through the authenticated Parties package run, preserve the catalog and artifact seal, resolve and use immutable dependency digests, and select Dapr transport from the actual graph. Update the reader request contract in `src/Hexalith.Platform.CatalogBuilder/Program.cs` if it carries those bindings.
- [x] In the Parties repository, update the declaration generator, generated manifest, `scripts/test_platform_declaration.py`, and the live selectors in `scripts/{qualify-disposable-ci,observe-current-owner-startup}.py` and `tests/Hexalith.Parties.Platform.IntegrationTests/{NativeDiagnosticBinding,PartyEnvironmentTests,PublicRuntimeImageObservations}.cs`. Preserve persisted-state assertions, cancellation holds and cleanup. Remove active references to the duplicate profile.
- [x] In `tests/Hexalith.Platform.Composition.Tests`, use `PlatformPartiesPackageEntryTests.cs`, `PlatformCurrentOwner{Purpose,Handoff,Package}Tests.cs`, `PlatformEventStorePackageTestCohortTests.cs` and `PlatformMemoriesContainerTransportTests.cs` to cover the matrix and retain artifact substitution cases. Align `eng/tuple-ci-*-suites.json` and update current instructions in `README.md` and `docs/package-catalog-qualification.md`.

**Acceptance criteria**

- Given the real committed Parties declaration and matching tuple, when the declared integration profile runs, then the old allowlist no longer produces HXP020, the run reports the actual Release owner and immutable dependency images, and cleanup reports the owned resources.
- Given the Parties manifest, when package suites are grouped by project entry, then each group has one profile and the lifecycle and attached suites remain selectable.
- Given a changed declaration or dependency image accepted through the source and release bindings, when package admission runs, then it needs no hand-maintained declaration or image identity in Composition.

### Review Findings

Code review 2026-11-18 of Platform `1ffa6013..ab9c0b43` plus Parties `39ecdc0f..bfd63514`. The Parties content landed on Parties `main` as `6c34cfa9`, which `92c9005b` pins.

- [x] [Review][Decision→Patch: adapt the verifier to the 2.14 evidence shape (owner, 2026-11-18)] Parties evidence verifier rejects the new `platform-package` evidence. Parties `ci.yml` runs `verify-public-package-integration.py` on every push and pull request once `ci` passes. Concurrent commit Parties `5e5cb7b3` restored that verifier, and it calls `scripts/public_runtime_observation_contract.py:199-201`, which still requires `currentOwner is None` and a `publicRuntime` block. The 2.14 producer, `PartyEnvironmentTests.cs:131-132`, now emits a non-null `currentOwner` and `dependencyImages`. Also stale: `scripts/runtime_observation_contract.py:20` (`PROFILE = "platform-current-package"`, `tenantsVersion == "7.0.5"`) and the case IDs in `verify-public-package-integration.py:36-41` for the renamed `InvocationPreservesOrdinaryBatches…` method. The first green Parties integration run will fail at the verifier. Sources: blind+edge+verification+auditor.
- [x] [Review][Decision→Patch: land the Platform patches, let Platform release, then repin Parties' Platform gitlink together with the verifier change; every push needs owner confirmation (owner, 2026-11-18)] Parties `main` is ahead of its Platform pin. Parties `6c34cfa9` carries the 2.14 declaration (sha256 `14e6bfe2…`) and the `released-images.json` reader, but its `references/Hexalith.Platform` gitlink is `c5f5eab3`. That revision still has the `IsOrdinaryDeclaration` allowlist (`40cee6ce…`/`d9c193b0…`) and no `PlatformReleasedImages`. No Platform tag contains `ab9c0b43` yet. Parties CI for `6c34cfa9` is queued and will be refused before the native suite. The spec required "the coordinated Platform release" first. Builds gitlink/pin disagreement at `ab9c0b43` (gitlink `v6.3.2`, pin `6.3.0`) was already reconciled by `92c9005b`. Sources: auditor + triage.
- [x] [Review][Patch] Catalog-builder verifiers assert the retired refusal text. `PublishedCatalogArtifactCohort.Verify` now says "differs from its verified published bytes", but four live verifiers still require "exact signed public artifact bytes". Hosted `catalog-builder.yml` run 44385370471 on `92c9005b` fails (4.1.0 and 4.2.0 legs), which blocks "Qualified Platform source release" run 44386404316. `verify_current_public_reader.py:149` and `verify_sdk420_public_parties.py:124` carry the same assertion [tests/catalog-builder/verify_public_owner_cohorts.py:123]
- [x] [Review][Patch] Native binding misses the controller-file lifecycle hold. Use `CiLifecycleHold.IsRequested` instead of re-reading `HEXALITH_CI_LIFECYCLE_HOLD`. Builds 6.3.x does not forward the variable, so the hold is signalled by the control file and the binding wrongly routes to `module-integration` and requires `invocation.json` [references/Hexalith.Parties/tests/Hexalith.Parties.Platform.IntegrationTests/NativeDiagnosticBinding.cs:99]
- [x] [Review][Patch] Run `PlatformReleasedImages.PrepareAsync` and its `released-images.json` under test, and assert the module-container `hexalith.platform.resource` label. Use a stub `docker` on PATH for `ps`/`container inspect`, then feed the written receipt to `PlatformCurrentOwnerObservation` [src/Hexalith.Platform.Composition/PlatformReleasedImages.cs:63]
- [x] [Review][Patch] Make `UncommittedDeclarationCannotAcquireParentProof` reach `RequireCommittedFile`. Rehash the appended declaration into the plan before `Create`, and add an uncommitted-entry variant. Today it refuses on the earlier hash check [tests/Hexalith.Platform.Composition.Tests/PlatformOrdinaryDeclarationCompatibilityTests.cs:39]
- [x] [Review][Patch] Add refusal tests for the Parties `PublicRuntimeImageObservations.Read` reader. Cover a foreign run/attempt/environment/mapping, `qualificationCredit: true`, a duplicate resource, a catalog-repository mismatch, a substituted observed reference or ID, and an empty list. `PublicRuntimeImageObservationTests` exercise only the test-local historical copy [references/Hexalith.Parties/tests/Hexalith.Parties.Platform.IntegrationTests/PublicRuntimeImageObservations.cs:9]
- [x] [Review][Patch] Pin the new Compose guard, "requires its authenticated and sealed Release owner". Count image probes and assert the message for the `archive` and `runtime-body` faults [tests/Hexalith.Platform.Composition.Tests/PlatformCurrentOwnerPackageTests.cs:115]
- [x] [Review][Patch] Add a `platform-package` row with the lifecycle hold set, asserting the `ci-lifecycle` artifact route and the skipped journal check [references/Hexalith.Parties/tests/Hexalith.Parties.Platform.IntegrationTests/NativeDiagnosticBindingTests.cs:107]
- [x] [Review][Patch] Name the artifact in the remaining generic package refusals: the deps.json version checks for EventStore, Tenants, Memories and McpCli, the nuspec repository check, and a missing embedded `lib/` entry (matrix row 4) [src/Hexalith.Platform.Composition/PlatformCurrentOwnerProof.cs:166]
- [x] [Review][Patch] Correct two test names or summaries that still claim allowlist protection. `CurrentDeclarationCannotReplayIntoHistoricalSourceAuthority` now only refuses a zero hash. `UncommittedDeclarationCannotAcquireParentProof` says "the compatibility set remains finite" [tests/Hexalith.Platform.Composition.Tests/PlatformCurrentPackageArtifactCohortTests.cs:130]
- [x] [Review][Defer] AC1 and matrix row 5 are unproven live [artifacts/story-2-14-package-admission/summary.md:45]. Deferred: the pre-existing operation-digest readiness mismatch (HXR021, reproduced with the former image bytes) stops `platform-package` and lifecycle before the native suite. The attached project fails CS1061 against `Hexalith.EventStore.Testing` 4.2.0.
- [x] [Review][Defer] The Memories container gateway rewrite to `DAPR_HTTP_ENDPOINT` now applies to every graph with a Memories container and EventStore, not only measured Parties cohorts [src/Hexalith.Platform.Composition/PlatformDaprEndpointSubscriber.cs:45]. Deferred, medium, unverified. A package run of a non-Parties graph, or the historical FullParties 3.0.23 graph, reaching Memories→gateway commands would settle it.
- [x] [Review][Defer] `memories-vectors` (`redis/redis-stack:latest`) and `memories-graph` (`falkordb/falkordb:latest`) stay on mutable tags without a retention profile [src/Hexalith.Platform.Composition/PlatformAppModel.cs]. Deferred: pre-existing; these images are not catalog-selected.

Applied 2026-11-18 in Platform `ce8179d6` and `75dbd151`, not pushed:
- `PrepareAsync` now inspects containers through the injectable `ImageProbeRunner`. `PreparedRunRecordsTheLoadedDependencyIdentityAsync` (6 cases) checks the receipt and the run/resource label filters. The producer-side label is not asserted, because no test composes a full package graph.
- The committed-file control uses `--skip-worktree`. The clean-status check already refuses plain edits, so `RequireCommittedFile` matters only for bytes that status hides.
- Local runs: the 20 new or changed fixture-free cases pass, and the eng tuple tests pass (63). The 26 `PlatformPartiesPackageFixture` cases (including the sealed-owner guard) cannot run on current `main` here, because the cohort SDK bytes and the published seed are unavailable; hosted tuple CI covers them.
- Inventories: current42 is now 479. Hosted tuple CI on `92c9005b` timed out in `PlatformCurrentOwnerHandoffTests` (it already took 918 s of the 1200 s limit before 2.14), so that group is split into three method groups.

- The Parties patches (hold detection, reader refusal tests, hold-routing rows, and the adapted verifier) are in a local Parties commit `cd65a7e6`, built on Parties `5c293f09` in an isolated clone and not pushed. The verifier now validates the `currentOwner` Release owner and `dependencyImages` without pinned image or package digests, and `NATIVE_CASES` has 46 entries. Results: the integration-verifier unit tests pass (68), the integration test project compiles in Release, and 44/44 of its local cases pass. The live `PartyEnvironmentTests` did not run locally. Two assumptions still need a real hosted artifact: that native SDK bodies equal the owner's `sdkBodies`, and that the composition output contains `Hexalith.Parties.Contracts`.

Landed 2026-11-19, each push confirmed by the owner:
- Platform `5bfac7ab` was released as **v2.2.1**. Catalog-builder 44407780280, tuple CI 44407780035 and release 44418431523 all passed.
- Parties `main` `c732e45a..b30e7510`:
  - `0b3867b5` is `cd65a7e6` rebased onto GitHub `main`. Its verifier replaces the parallel `e68f6e52` verifier, which kept pinned digests and a fixed image topology.
  - `254b00f9` moves the Platform gitlink to v2.2.1 and adds the signoff line and README link.
  - `b30e7510` adds `CiLifecycleHoldSignal`. `Hexalith.Parties.Ci.Tests` links `NativeDiagnosticBinding.cs` alone, so CI run 44425982496 had failed with CS0103.
- Parties CI run 44473152094: every job passes except the runner-owned `platform-package` integration. HXP020 is gone; the run now stops at the deferred HXR021 readiness failure. `tenants`, `tenants-api` and `memories-domain-service` exit, and `eventstore`, `memories` and `parties` stay unhealthy until the 600 s deadline. That keeps `verify-public-package-integration` red, so the verifier has not yet seen a hosted artifact.

#### Rejected

- false: Platform fixtures still declare `platform-current-package`. `parties-current*.json` model the published declarations, and the active fixture `parties-active-declaration.json` lacks the retired profile.
- false: an incomplete `released-images.json` passes. The producer writes every resolved server, and `Resolve` sets a digest or throws for each image-backed server, so no partial receipt is reachable without tampering with the run workspace.
- low: the loopback-registry `--insecure` probe is bypassed for run-bound images. No current project defines `HEXALITH_PLATFORM_LOCAL_PACKAGE_QUALIFICATION`, and the fix is a new transport branch.
- false: `LastIndexOf(':')` breaks on untagged or port-only images. `PlatformServerBindings.cs:102` always composes `repository + ":" + version`.
- low: the `PrepareAsync` poll uses `docker ps` without `--all` and waits until cancellation (blind, edge, auditor, verification). Preparations run sequentially under the run token, and the runner already reports exited resources as HXR021 with names. A state-aware loop is more than a direct fix.
- false: with no catalog, the receipt lands where readers look elsewhere. No reader is registered without a catalog.
- low: two matching containers are reported as "loaded a different artifact". This needs a leftover same-run container; the run is still refused.
- false: the `DAPR_HTTP_ENDPOINT` indexer throws `KeyNotFoundException`. The same callback ran in the measured current-owner runs, and Toolkit sets the variable for sidecar containers.
- low: non-git mappings skip the committed-file and composition-identity checks (blind, edge, auditor). The EventStore plan is still runner-signed (`PlatformQualificationOwnerProof`), the bytes must match the plan hashes, and everyday runs use git checkouts.
- low: some error messages are imprecise (`VerifyCurrentSdkFile` wording, the cohort refusal listing only EventStore and Tenants, `MatchesTestSource` swallowing causes). They are diagnostic only.
- low: evidence omits the index digest, cohort and McpCli version. The expected and loaded manifest and config digests and the plan are recorded; the cohort is derived from them.
- low: the parent proof is built twice and `Matches` spawns extra git processes. `rev-parse HEAD:path` and `hash-object` are cheap next to the status scan already bounded on `main`.
- false: `PlatformServerBindings` trusts the proof's presence. `PartiesRunProof` is internal and created only after `Validate`, and the Compose guard and `Bind` re-check `Matches` before any resource.
- low: `HasQualifiedSdkBytes` and `HistoricalPublicRuntimeImageObservations` are left only for tests. Removal means refactoring several fixtures; the historical copy is labelled as such.
- false: the docs overstate the trust model. They state that the catalog-selected tag is resolved from the registry at launch, which is the spec's design.
- false: AC3 is only partially met because new versions need a byte table. The spec explicitly defers replacing package-only byte tables, and AC3 concerns declaration and image identity.
- low: a mixed `platform-package,lifecycle-package` batch takes the Release-owner path. Parties accepts that batch on purpose, its CI selects only `platform-package`, and refusing it needs a new guard.
- low: a prior attempt's container with the same run ID could be recorded. Two matches already refuse, and a stale container cannot pass the digest comparison with a different image.
- false: a duplicate EventStore source entry makes `SingleOrDefault` escape as `InvalidOperationException`. No reachable verified mapping was shown with duplicates; it still fails loudly.
- false: an `Assembly.Load` failure escapes `Bind`. These are package references of Composition and are always deployed with it.

## Implementation Notes

- Keep product edits in the owning checkouts. Use temporary snapshots for clean-Git verification, with the aligned tuple only in the verification workspace. Do not push or change shared pins.
- Tags are resolved with Docker Buildx against the release registry. The runner verifies each selected manifest, launches by digest and compares the owned container's loaded identity with the authenticated manifest or configuration digest.
- A separate repository sync recorded the Parties edits as `bfd63514579b7e9a273875ec421685a9f45702e6` during verification. Parties' local commit needs the coordinated Platform release and CiCd story 21. The legacy workflow already references a verifier absent from its committed tree.

## Spec Change Log

- 2026-11-19 (resume): HXR021 root cause found. The run-scoped catalog builder runs on .NET 11 because Platform targets `net11.0`. The Builds Parties SDK 4.2 view selects Tenants 7.0.7 and Memories 3.0.27, whose images run .NET 10.0.15. .NET 11's `JsonSchemaExporter` adds `contentEncoding: base64` to `byte[]` members, so 8 operation digests differ. The probe reproduces both sides exactly: [runtime digest probe](../../../../../artifacts/story-2-14-package-admission/runtime-digest-probe/README.md). The owner chose to retire the Builds Parties SDK 4.2 view so every owner runs on .NET 11. That follows a lock-file slice that replaces the package byte tables. This slice closes with its implementation and review complete. AC1 and matrix row 5 are proven live by the final adoption step of that route (Builds release, Platform version bump, Parties repin).

## Review Triage Log

## Verification

- Use `run-with-temp` for disposable clean checkouts and isolated NuGet cache. The current `main` rejects its owner gitlinks. The matching Platform baseline is `157d24e70fbd595e3301276b93b6c3720b631b9b`. Keep the binding checks and regenerate the Parties binding when adopting the reviewed owner revision.
- Run the Parties renderer `--check` and declaration tests, focused Composition controls, and all three `eng/run_tuple_ci.py` suites with positive counts and zero skips. Smoke the real `platform-package` and lifecycle attachment paths against the matching tuple. Record exact source, expected and loaded identities, and cleanup in a compact summary.
- [Verification summary](../../../../../artifacts/story-2-14-package-admission/summary.md) records exact source revisions, expected and observed identities, selectors and outcomes. The disposable collector snapshots aligned six file AppHost directives to the pinned Builds catalog.
- All three local tuple collectors passed with zero skips. Current42 ran 471 tests in one invocation, base42 ran 72, and extensions ran nine. The Parties renderer, declaration tests and focused native binding checks passed.
- The live integration passed the old HXP020 gate and launched the mapped Release owner. Tenants and Memories reported operation digests that differ from the run-scoped catalog. The resolved images match the six previous immutable references. Both smoke runs were cleaned up with zero leftovers.
- The attachment project still fails with CS1061 against the catalog-selected `Hexalith.EventStore.Testing` 4.2.0. The package lacks the attachment lineage and expiry API the tests use. Live readiness and attachment verification keep this spec in progress.

### [spec-2-14-pin-builds-and-owner-modules-by-released-version.md](../../../archive-v6/spec-2-14-pin-builds-and-owner-modules-by-released-version.md)

- Original build status: done.
- Recorded baseline: 7a78a6c44141d9be52b92fa687031f21c146e483.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `eng/builds-tuple.json` pins one Builds release with about 12 hand-maintained identities. `src/` compiles in Builds release identities: 22 AppHost/Tooling hash pairs and a version/commit allow-list. As a result, 26 of 35 Builds adoptions since 2026-11-01 also edited C# or docs.

**Approach:** Pin Builds by version and release tag only. A generated, CI-enforced lock supplies tool-package integrity. Admit the tool by the `hexalith-platform.json` range.

**Decisions (2026-11-16):**
- **Scope:** Builds slice only. Owner lock files, owner literals and AR-12 owner expectations are deferred (`deferred-work.md`).
- **Integrity:** a generated `eng/builds-tool.lock.json` holds `{id, version, contentHash}` (the NuGet SHA-512 base64 of the tool `.nupkg`). It is written only after `dotnet nuget verify --all` passes and the hash matches nuget.org `packageHash`. CI recomputes the hash.
- **Version rule:** the AppHost and Tooling informational versions must be equal and inside `toolVersionRange` `[pin, next major)`. Newer 6.x is admitted; older versions and 7.x are refused.

## Boundaries & Constraints

**Always:**
- Fail closed. Refuse when any of these hold:
  - the tool bytes differ from the lock;
  - the lock entry is missing or names another version;
  - the tag commit differs from the Builds gitlink;
  - the tools pin, the binding version and the range floor differ;
  - the AppHost/Tooling pair is split, out of range or unparseable.
- Keep `dotnet nuget verify --all`, the `--version` = `<version>+<gitlink>` check, the build-output byte comparison, the catalog read from the gitlink blob, candidate binding and zero-skip enforcement.
- Builds AR-12: expected = per-file sha256 of the lock-verified archive; loaded = built outputs; record both.
- Tests read pins from the pin files.
- Historical evidence keeps its original subjects.

**Never:**
- Hashes, revisions or release/run/artifact IDs in the binding.
- Builds release-identity literals in `src/`, in Python verifiers, or as current facts in docs.
- Owner-slice work.
- Landing 6.0.6, cutting a Builds release, or editing archived tags or `/pushall`.

A major generation or a behavior-changing release may still need code.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Adopt release | Version bump, gitlink move, lock command | Builds checks pass; diff is pins, gitlink and lock only | N/A |
| Tampered package | Tool bytes differ from contentHash | Preparation fails, naming the package | Fail closed |
| Stale lock | Version bumped, lock not rerun | Preparation fails on version mismatch | Fail closed |
| Tag drift | Tag commit differs from gitlink | `resolve-sources` fails | Fail closed |
| Versions | 6.0.5 or 6.1.0 / 6.0.3, 5.2.2 or 7.0.0 | Admitted / refused, naming the version | Fail closed |
| Split pair | AppHost differs from Tooling | Refused | Fail closed |

</frozen-after-approval>

## Code Map

Aliases: E = `eng`, C = `src/Hexalith.Platform.Composition`, T = `tests/Hexalith.Platform.Composition.Tests`.

- **Binding and tool checks:**
  - `E/builds_tuple.py:24-128`: binding fields, the tools/range floor and the gitlink/catalog check.
  - `E/builds_publication.py`: reuse its `git/ref/tags` lookup.
  - `E/prepare_builds_artifacts.py:43-91`: archive and Tooling sha256, signature, `--version`, per-file receipt.
- **CI:** `E/run_tuple_ci.py:51-59,270-365,403` re-checks the binding hashes. Keep its `:459-463` comparison. Also `E/verify-platform-pins.py:24-29` and `tuple-ci.yml:41-48,99-112`.
- **Catalog view:** `E/current_catalog_view.py:40-100,279-300` holds the `GENERATION60x_CATALOG` tables and the `"6.0.5"` branches. Owner-version literals stay, but stop keying them on the Builds version. `E/fixtures/builds-6.0.*` feed four `E/test_*` modules.
- **Admission (C#):**
  - C `PlatformPartiesValidationContext.cs:13-36`: the hash pairs. Its sole caller is `PlatformPartiesRunProof.Validate` (about line 91); pass it `options.Mapping.PlatformIdentity.ToolVersionRange`. The DLLs embed `<version>+<sha>` (now `6.3.0+7afc4981…`).
  - C `PlatformDeclarationSet.cs:36-53`: the allow-list. Keep its structural range checks.
- **T literals:**
  - `PlatformOrdinaryDeclarationCompatibilityTests.cs:43-121`
  - `PlatformCurrentOwnerHandoffTests.cs:22-27`
  - `PlatformPartiesValidationHandoffTests.cs:20`
  - `PlatformPublishedValidationRuntime.cs:37-136`
  - `PlatformMcpCliCatalogSelectionTests.cs:133`
  - `PlatformCurrentPackageArtifactCohortTests.cs:246-340`
- **T binding readers:** `PlatformProductionModelClosureTests.cs:22-33`, `PlatformPartiesPackageFixture.cs:109`, `PlatformPackageCatalogReaderFixture.cs:28`.
- **Docs:** `README.md:3-14,328`, `docs/current-tuple-preparation.md:3-14`, `docs/domain-module-enrollment.md:3-14`, `E/tuple-source-preparation.md:184-240`.

## Tasks & Acceptance

**Execution:**
- [x] `E/builds-tuple.json`, `E/builds_tuple.py`, `E/builds_publication.py` and their tests -- move to schema 2 `{schemaVersion, version, releaseTag}`.
  - The tag commit must equal the gitlink, and the catalog comes from the gitlink blob.
  - The release is checked by tag: published, with its `hexalith-release:` marker equal to the gitlink.
  - Observed IDs are evidence only.
- [x] `E/builds-tool.lock.json`, a `lock` command, `E/prepare_builds_artifacts.py` and tests -- generate and enforce the lock as decided.
- [x] `E/run_tuple_ci.py`, `E/verify-platform-pins.py`, `tuple-ci.yml`, and `tests/source-release/*.mjs` if steps change -- consume the new binding and lock, and drop the hash re-checks.
- [x] `E/current_catalog_view.py` and the fixture-using tests -- drop the generation tables and version branches, read the catalog from the gitlink, and delete obsolete binding fixtures.
- [x] C `PlatformPartiesValidationContext.cs`, `PlatformDeclarationSet.cs` -- apply the version rule and remove the pairs and the allow-list.
- [x] The T files listed -- add the version-rule matrix, including missing or unparseable versions, and read pins from files.
- [x] The docs listed -- point to the pin files, and label historical sections as historical.
- [x] `_bmad-output/implementation-artifacts/evidence/2-14/` -- record a real Builds 6.3.0 → 6.3.1 adoption rehearsal (v6.3.1 = `db7bb7179244ce33483231687486381305c7c3db`) in a separate scratch worktree: its diff and the passing Builds checks. Do not land it.

**Acceptance Criteria:**
- Given `src/`, `E/*.py` and the docs, when scanned for Builds 40/64-hex and release-version literals, then no current-pin identity remains.
- Given landing on main, when hosted tuple CI completes, then all three jobs are green with zero skips.

## Implementation Notes

**Where to work (2026-11-18):**
- Work only in the worktree `/home/administrator/projects/hexalith/platform-2-14`, on local branch `feat/2-14-builds-version-pins`. Never edit `/home/administrator/projects/hexalith/platform`: other sessions' `/pushall` commits that checkout's working tree.
- Its submodules are initialized at their gitlinks. Commit `7a78a6c4` restored the five pinned gitlinks (Builds `7afc4981` = v6.3.0; the EventStore, Parties, Tenants and Memories bindings), so `current_tuple_source.verify_checkout` and the Builds gitlink check pass here. Keep those five gitlinks unchanged. Do not commit, push, or touch module checkouts or remotes.
- For the 6.3.1 rehearsal, create a second throwaway worktree from this branch, and remove it afterwards.

**Code drift since planning:** the pin moved from 6.0.5 to 6.3.0, so Code Map line numbers are approximate. The same patterns now also carry 6.3.0 entries, for example `GENERATION630_CATALOG` and the `("6.3.0", "7afc4981…")` allow-list row. The matrix versions (6.0.5, 6.1.0 / 6.0.3, 5.2.2, 7.0.0) are rule-relative examples. Test them against the explicit range `[6.0.5, 7.0.0-0)`. Separately, test the current pins read from the pin files.

**Environment facts:**
- `export PATH="$HOME/.dotnet/tools:$PATH"` first. `pwsh` lives there, and Builds-referencing builds fail with MSB3073 exit 127 without it.
- Build with `-nodeReuse:false`. Shared MSBuild nodes hang under concurrent sessions. After a build, check the DLL timestamp.
- `dotnet test` on the slnx runs zero tests. Run each test DLL with `dotnet exec <explicit bin/<Config>/<tfm>/X.Tests.dll>`, using xUnit v3 `-class`/`-method` filters. Do not take the first DLL `find` returns: stale `spec14-*` copies exist.
- `verify_component.py --platform-assembly` and similar summary parsers need `NO_COLOR=1 TERM=dumb`.
- Preserve each file's line endings. Several `.cs` files use CRLF.

## Spec Change Log

- **2026-11-18 (owner decisions at resume):**
  - The pin is now Builds 6.3.0, and 6.3.1 was published 2026-11-18. The rehearsal therefore targets 6.3.0 → 6.3.1, and the frozen "Never: Landing 6.0.6" reads as "never land the rehearsal release".
  - Landing restores the five pinned gitlinks that `/pushall` moved (`7a78a6c4`), so hosted tuple CI can go green.
  - The 2026-11-18 extension of the epic story (HXP020 declaration and image allowlists, retiring `platform-current-package`) stays out of this Builds slice. It is planned next as a second 2.14 spec (`../../../deferred-work.md`).

## Review Triage Log

Review pass 1 (2026-11-18). Layers: Blind Hunter (B), Edge Case Hunter (E), Verification Gap (V). Groups share one root cause.

| ID | Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- | --- |
| V1 | The AR-12 expected/loaded block in `run_tuple_ci.py` (receipt recheck, `buildsArtifactIdentities`, member refusal) is never run by a test | medium | patch P1 | Every `run_tuple_ci.main()` test uses `--audit-only`, which returns before the block; deleting the record or the refusal fails nothing. |
| B3 | The version-rule matrix has no prerelease cases; the README lost the "prereleases inside the range" sentence | low | patch P2 | `PairRefusal` admits in-range prereleases (NuGet `Satisfies`), but `7.0.0-x` and `<floor>-x` are untested, and the sentence went with the 6.3.0 literal. |
| E13 | The `dotnet nuget verify … --all` argv assertion was deleted | low | patch P3 | No remaining test fails if `verify_signature` drops `--all`. |
| E11 | The ambient `HexalithBuildsRoot=unverified-root` override was deleted from the preflight test | low | patch P4 | The base test patched it before asserting `-p:HexalithBuildsRoot=<sibling>`; the rewrite asserts the property without the ambient override. |
| E9 | The `verify-agents-host.sh` catalog-digest heredoc reads git without `inspection_environment()` | low | patch P5 | The old code read a static digest; the new git reads inherit an ambient `GIT_DIR`/`GIT_WORK_TREE`. |
| B9, B14 | The evidence README says "every Builds check passes at 6.3.1" and does not explain the 376 → 343 unit-test drop | low | patch P6 | At 6.3.1 only steps 03–10 ran, not the three profiles. The drop is the deleted generation-fixture controls, but nothing says so. (The `load_tests` opt-out is harmless: the script entry uses `loadTestsFromTestCase` and requires `testsRun == 1`.) |
| B10 | The adoption procedure never says to commit before the checks | low | patch P7 | `recorded_gitlink`, `PlatformTestPins.BuildsGitlink` and `--require-recorded` all read `HEAD`, so an uncommitted bump is checked against the old gitlink and refuses as tag drift. |
| B12 | Sections under "Historical preparation records" still say "The current producer is…" | low | patch P8 | `README.md:62,86,113,266` and `docs/current-tuple-preparation.md:62,86,113,448`. |
| B19 | The same ~30-line preparation block is copied into three documents | low | patch P9 | README, `docs/current-tuple-preparation.md` and `docs/domain-module-enrollment.md`; `eng/tuple-source-preparation.md#adopting-a-builds-release` is already canonical. |
| B11 | Works' `scripts/tests/test_platform_builds_preparation.py` copies Platform's `builds_tuple.py` and uses schema 1 and `validate_recorded_source` | medium | defer D1 | Confirmed at lines 35, 50, 53 and 59. It fails at Works' next Platform reference bump, and the fix lives in Works. |
| B18 | The shared NuGet cache holds a non-genuine `Hexalith.McpCli.Abstractions 2.0.0` | medium | defer D2 | Pre-existing local machine state, found by the profile runs; local package-mode evidence that uses the shared cache may be affected. |
| B1 | The pair rule ignores the `+commit` suffix, so a matched foreign-commit pair is admitted | false | reject | The frozen decision admits AppHost/Tooling by equal version inside the range. Integrity comes from the lock, the build-output comparison and `--version = <version>+<gitlink>`. |
| B2, V2 | `IsCurrentPublishedValidation` now throws, and its caller path is untested for refusals | low | reject | Throwing refuses, which is the "naming the version" matrix outcome. The rule is fully covered through `PairRefusal`; a caller test needs a forged published AppHost, which the harness refuses to launch. |
| B4 | `PlatformDeclarationSet` no longer validates `CatalogCommit` | false | reject | `PlatformPartiesRunProof.cs:107-108` refuses a `CatalogCommit` that differs from the Builds checkout and the gitlink. |
| B5, E7 | `generic_defaults` refuses only a generic SDK equal to the named view | false | reject | When a generic default equals the named value, every consumer resolves the same version, so no wrong package can pass. |
| B6 | The lock command does not tie the package to the tag or the gitlink | false | reject | That is the frozen lock decision. `resolve-sources` checks tag == gitlink, and preparation checks the marker and `--version`. |
| B7, E1 | `_get` decompresses gzip before applying its bound | low | reject | A maintainer runs it against nuget.org over TLS; a truncated body still fails closed (EOFError), and the fix adds code. |
| B8, E15 | `eng/lifecycle-qualification` still names Builds 6.3.0, and `pin-scan.py` does not recurse | false | reject | The lines state Builds 6.3.0 behavior (its Dapr/Aspire versions, XDG scrubbing), which stays true after adoption. They are outside the AC scan scope. |
| B13 | `local-profiles-summary.json` is flattened, with no generator | low | reject | Cosmetic hand summary of the run outputs. |
| B15 | Bookkeeping: Verification and Triage sections empty, status mismatch | false | reject | Verification lists its commands, this log is now filled, and sprint status syncs at completion. |
| B16 | `run_tuple_ci.py` reads the gitlink with `rev-parse`, not `recorded_gitlink` | false | reject | `verify_catalog` refuses unless the checkout HEAD equals that value, and `resolve-sources` validates it through `recorded_gitlink`. |
| B17 | `verify-platform-pins.py --producer-binding` only validates the schema | low | reject | It still refuses a malformed binding; removing it touches callers for no named harm. |
| E2 | `schemaVersion` `true`/`2.0` is accepted | false | reject | No downstream effect; every other field is validated exactly. |
| E3 | `rollForward: true` would let the tool roll forward to an unlocked version | false | reject | `rollForward` selects the .NET runtime, not the tool version, and the file pins `false`. |
| E4 | `builds_publication.py --revision` mixes another revision's gitlink with the working-tree pins | low | reject | CI checks out exactly the candidate; this is local misuse only, and the fix adds code. |
| E5 | An audit run that reuses a caller receipt has no tag, marker or `--version` check | false | reject | That reuse path is audit-only diagnostics, refuses outside audit, and never had a tag check. |
| E6 | Archive bytes may change between the lock check, the signature check and extraction | false | reject | The output is a new run-owned evidence directory (pre-existing pattern); no actor was shown. |
| E8 | A prerelease or commit-less pair is admitted | false | reject | The frozen rule admits any equal pair inside the range; P2 adds the prerelease matrix. |
| E10 | `test_tuple_collection_graph --catalog` can credit a catalog to the wrong gitlink | low | reject | CI passes the gitlink catalog it just verified; this is a local diagnostic. |
| E12 | The producer-project and explicit SDK5.1 observations were removed | low | reject | The old test was keyed on deleted fixture generics (EventStore 5.1.0); a version-agnostic rewrite would be new test design. |
| E14 | The CRLF-presence assertion was removed | low | reject | Checkout EOL depends on the environment; line-ending tamper cases remain in `test_current_tuple_source.py`. |
| V3 | The `verify-agents-host.sh` heredoc is stubbed in routine tests | low | reject | Local-only script that fails safe at use; `recorded_gitlink` and `verify_catalog` are tested directly. |

## Verification

**Commands:**
- `python3 -B -m unittest discover -s eng -p 'test_*.py'` and `npm run test:source-release` -- expected: pass, zero skips.
- `python3 eng/run_tuple_ci.py --audit-only`, then the three profiles, running the Composition DLLs from `bin/Release/net11.0/` -- expected: positive counts, zero skips.

