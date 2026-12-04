---
ticket: 11
status: "done"
type: "feature"
v6_key: "1-11-run-and-debug-mcpcli-from-the-platform-workspace"
v6_source: "_bmad-output/implementation-artifacts/spec-1-11-run-and-debug-mcpcli-from-the-platform-workspace.md"
baseline_revision: "f0e33167fcdb5f539da159c54f7505b72a65c9b2"
v6_record_status: "done"
title: '1.11 Run and debug McpCli from the Platform workspace'
epic: 1
story: 11
created: '2026-10-19'
baseline_commit: 'f0e33167fcdb5f539da159c54f7505b72a65c9b2'
mcpcli_baseline_commit: '447085c42ec606f642240c4cae0415e7c2f97467'
builds_baseline_commit: 'b435f2e3b3892e03f69322d24de6003b0baf7a7d'
route: 'dispatch'
review_loop_iteration: 0
release_run_id: 39396175115
superseded_release_run_id: 39389191662
release_ci_run_id: 39389674513
release_source_commit: '5d03f1db9c38db34ecac7fe6048937478ffb82cc'
release_status: 'complete'
release_version: '4.34.0'
context:
  - '{project-root}/_bmad-output/initiative-platform/archive-v6/epic-1-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** McpCli has no module declaration, and the pinned tool (Builds 4.33.1) composes only servers. Nothing builds `references/Hexalith.McpCli` as a run-scoped, never-published tool, so `debug` from the Platform root cannot target McpCli or reach a breakpoint in it (AR-46).

**Approach:** Give McpCli a v2 declaration with its minimum environment and no interfaces. Make the tool build the active McpCli checkout in Debug into the run workspace, report the built tool, and remove it with `down`. Prove a breakpoint hit while that build runs an offline `modules` inspection under a debugger.

## Boundaries & Constraints

**Always:**
- Run from the Platform root with the pinned tool: `dotnet tool run hexalith-module -- debug --manifest references/Hexalith.McpCli/module/hexalith.module-manifest.v2.json`.
- The McpCli build resolves only through the source mapping (`HexalithMcpCliRoot`). It uses the run's pinned catalog as `BuildModelAsync` does, writes bin and obj only under the run workspace, never packs or publishes, and leaves the checkout's own `bin`/`obj` untouched.
- Fix blockers in the repository that owns them.
- McpCli and Builds changes stay as local commits until review is done.
- Stage only this story's paths.

**Never:**
- Initialize McpCli's nested `references/*` inside the Platform checkout; every Platform run would then fail on it. Prove the own-identity AC in a disposable clone instead.
- Edit McpCli's `Directory.Build.props` probing; that is module adoption (AR-50).
- Add Contracts enrollment, connected execution, profiles, or package-mode/candidate McpCli builds (Epic 3, AR-48).
- Declare an MCP or HTTP interface.
- Count a McpCli own-repository run as Platform evidence.

**Decisions (human, 2026-10-19):**
- **Builds change and release.**
  - Builds gets one `feat(tool)` commit on `origin/main` that builds the run-scoped McpCli.
  - After review, Claude pushes Builds and McpCli and dispatches `build-release.yml`. The human approves the `production` gate.
  - Platform then pins the release and moves the Builds gitlink to its tag.
  - The release carries the other Builds commits already on `origin/main`.
- **Minimum environment.** McpCli declares `dependencies: ["eventstore"]`, the gateway it targets. The engine's eventstore-gateway guard is unchanged.
- **Offline inspection.** `modules` returning `catalog_empty` (exit 2) is accepted. The proof is a breakpoint hit in `CatalogService.ListModules`. Contracts enrollment from source stays in Epic 3 (AR-48).
- **Size.** Keep the full spec (about 3k tokens).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Debug McpCli | McpCli manifest from the Platform root, `HEXALITH_DAPR_HOME` set | The minimum environment is ready. The output names the run-scoped Debug `Hexalith.McpCli.dll`. `modules` run from it under netcoredbg hits a breakpoint in `references/Hexalith.McpCli`. `down` deletes the build. | Unready resources are named per 1.8 |
| Missing checkout | `references/Hexalith.McpCli` uninitialized, or its project missing | No fallback | Fails before launch, naming McpCli and the expected project path |
| Sibling present | `../mcpcli` exists | Only the mapped `references/Hexalith.McpCli` is built | N/A |
| Other active module | EventStore or Memories manifest | No McpCli build | N/A |
| MCP host declared | An interface with protocol `mcp` | Rejected | `HXP002`/`HXP023` (existing) |

</frozen-after-approval>

## Code Map

Builds (`references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling`):
- `Runtime/PlatformManifestCommand.cs:66-118` `BuildModelAsync` is the template to follow:
  - The pinned catalog is injected through `CustomBeforeDirectoryBuildProps`. It sets `HexalithVersionsLoaded`, which also skips McpCli's sibling probing.
  - `CompositionProcess.RunAsync` runs within the startup deadline.
  - `BoundedOutput` formats failures.
  - Use `--artifacts-path <workspace>/tools/mcpcli`, not `--output`, so obj also stays in the run.
- `Runtime/CompositionEngine.cs:~171` builds the model during preparation. Add the McpCli build there when the active module is `mcpcli` in source mode.
- `CompositionEngine.cs:1059-1072` emits the ready `HXI010` diagnostics. Add one there naming the tool path. `down` already deletes the run workspace.
- `Runtime/CompositionDeclarationClosure.cs:229` treats `mcpcli` as non-domain.
- `src/hosts/Hexalith.Builds.Module.AppHost/RunTopology.cs:307-311` requires an eventstore gateway. Leave it unchanged; McpCli declares `eventstore`.
- `Manifest/PlatformManifestValidator.cs:552-555` raises `HXP023`.
- Schema `schemas/hexalith.module-manifest.v2.json`:
  - `identity.servers` may be empty.
  - Each module needs `identity`, `runtime`, `surfaces`, `integration` and `lifecycle`, with all of their listed arrays.
- `Workspace/SourceMappingMaterializer.cs:139-141` maps `HexalithMcpCliRoot` from the `.gitmodules` direct references only.
- Tests: `DeclarationClosureTests.cs:27-31`, `StartupCoordinationTests.cs` (mcpcli fixtures), `PlatformManifestValidationTests.cs:381-389`.
- Git state:
  - The Platform gitlink is `4aaeed8` (v4.33.1-4), and `origin/main` (`b435f2e`) is 33 commits ahead, including `32bd31a`, which updates packages. Commit on top of `origin/main`.
  - Release works as in 1.9/1.10: `build-release.yml` runs by `workflow_dispatch`, needs green push CI and `production` approval.

McpCli (`references/Hexalith.McpCli`, `main` at `447085c`, clean):
- `src/Hexalith.McpCli/Hexalith.McpCli.csproj` is net10.0, `PackAsTool`. The offline `modules|operations|describe` verbs need no URL.
- Breakpoints: `src/Hexalith.McpCli.Core/Catalog/CatalogService.cs:12` and `src/Hexalith.McpCli/Cli/CliRunner.cs:330`.
- Checked 2026-10-19: a scratch `--artifacts-path` Debug build had 0 warnings and took 3.6 s, and the checkout stayed clean. `modules` returns `catalog_empty`, exit 2.
- MCP is stdio only: `src/Hexalith.McpCli.Mcp/McpCliMcpServiceCollectionExtensions.cs:122` registers only the stdio transport, and `CliRunner.cs:701-705` refuses `http`.
- McpCli has no `module/`, no AppHost and no tool manifest.
- All of its `references/*` are uninitialized, and its own `references/Hexalith.Platform` is at `2ac8e73`.
- Pushing `main` runs CI only; `release.yml` is manual.
- To shape the declaration, mirror `references/Hexalith.EventStore/module/hexalith.module-manifest.v2.json`.

Platform:
- `src/Hexalith.Platform.Composition/PlatformServerBindings.cs:30-34` maps `Repository("mcpcli")` to `Hexalith.Mcpcli`, which is the wrong case on Linux.
- `tests/Hexalith.Platform.Composition.Tests/BuildsSourceStartupTests.cs:10-23` holds the gated live cases.
- `README.md:60-178` is the "Run and debug a technical module" section.
- `.config/dotnet-tools.json` pins `4.33.1`, and `hexalith-platform.json` sets the range `[4.33.1, 5.0.0-0)`.
- The netcoredbg 3.2.0 recipe is in `evidence/1-10/diagnostic-eventstore.txt:5-28`. It is downloaded to the scratchpad and never committed.

## Tasks & Acceptance

**Execution:**
- [x] `references/Hexalith.McpCli/module/hexalith.module-manifest.v2.json` -- declare `mcpcli`:
  - no servers;
  - `dependencies: ["eventstore"]`;
  - no interfaces;
  - empty runtime, integration and lifecycle arrays;
  - an additive classification with a reason.
- [x] `references/Hexalith.McpCli/README.md` -- state that run and debug happen from the Platform workspace, and that the own `references/Hexalith.Platform` serves only own-repository tests.
- [x] Builds `Runtime/*` and tests -- add a McpCli build helper beside `BuildModelAsync`, wire it into the engine, add the `HXI010` tool-path diagnostic, and add a failure diagnostic that names McpCli and the path. Unit-test the I/O matrix:
  - the build arguments: Debug, an artifacts path under the workspace, the pinned catalog;
  - a missing checkout;
  - a sibling that is ignored;
  - no build when another module is active;
  - a McpCli-shaped manifest that validates.

  Make one local commit on `origin/main`, `feat(tool): build a run-scoped McpCli for McpCli runs`.
- [x] Pre-release proof, as in 1.10:
  1. Pack locally to a scratch feed.
  2. Install into a scratch tool path.
  3. Run `debug` from the Platform root with a netcoredbg breakpoint.
- [x] `PlatformServerBindings.cs` and `BuildsSourceStartupTests.cs` -- map `mcpcli` to `Hexalith.McpCli`, and add a gated live `mcpcli` case that expects `["eventstore"]`.
- [x] `README.md` -- add the McpCli row, plus a recipe that launches the run-scoped build under the debugger. A CLI is short-lived, so it is launched, not attached.
- [x] *(Orchestrator, after review)* -- release and pin:
  1. Push McpCli and Builds, wait for green CI, and dispatch `build-release.yml` for the gate approval.
  2. In Platform, pin the release, move the Builds gitlink to its tag, stage the McpCli gitlink, and update the README tool record.
  3. Rerun AC1 with the pinned tool.
- [x] Disposable McpCli clone in the scratchpad -- run the pinned tool as far as identity resolution; no environment start is needed. Record the Platform identity from the run's source-mapping record (`Workspace/PlatformIdentityResolver.cs`). It must equal the clone's `references/Hexalith.Platform` commit, and it is recorded as non-Platform evidence.
- [x] `_bmad-output/implementation-artifacts/evidence/1-11/` -- record (pre-release run; the orchestrator adds the pinned-tool rerun):
  - the tool version and the canonical revisions;
  - the run id and the DLL path;
  - the PDB source paths under `references/Hexalith.McpCli`;
  - the breakpoint file:line and its hit output;
  - the `down` result showing the build removed.

**Acceptance Criteria:**
- Given the Platform root with `HEXALITH_DAPR_HOME` set, when the pinned tool runs `debug` on the McpCli manifest, then:
  - the environment reaches ready;
  - the output names a run-scoped Debug build of `references/Hexalith.McpCli`;
  - a breakpoint is hit while that build runs `modules` offline;
  - `down` removes the build.
- Given the McpCli declaration, when validated, then it passes; when an `mcp` interface is added, validation fails.
- Given a sibling `../mcpcli`, when the tool resolves and builds, then only `references/Hexalith.McpCli` is used.
- Given a McpCli clone with its own `references/Hexalith.Platform`, when the tool runs there, then it reports that submodule commit as the Platform identity, and the evidence marks the run as non-Platform.
- Given each README, when read, then McpCli's own-repository runs are scoped to its own tests.

### Review Findings

Review pass 2, 2026-10-20. Four layers (blind hunter BH, edge-case hunter EH, verification gap VG, acceptance auditor AA) reviewed Platform `f0e3316..39be561` (story paths), Builds `b435f2e..cf97810` and McpCli `447085c..943b75c`. During the review a concurrent `/pushall` pushed Builds `cf97810` and rebased McpCli `943b75c` onto `origin/main` as `742f5b6` (patch-identical, `git range-diff`), and Platform `c395e4a` moved the McpCli gitlink to `742f5b6`.

- [x] [Review][Patch] The McpCli build's pinned-catalog refusal is untested where McpCli calls it (VG1, medium gap): add `McpCliBuildRefusesMissingOrAlteredCatalogAuthorityAsync` mirroring `PlatformModelCatalogTests.cs:113` but calling `BuildMcpCliAsync`, asserting the refusal and no `tools` output [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/PlatformManifestCommand.cs:148] — fixed in Builds `24322f5`: 7 drift cases; 29/29 focused, 1100/1100 full
- [x] [Review][Patch] Both READMEs say `test` builds McpCli, but `test` refuses the McpCli manifest with `HXC002` before the engine starts, because it declares no `tests` (`ModuleCommandExecutionService.cs:1045-1048`) (AA5, low) [README.md:155] — fixed: both READMEs say `test` needs `--profile` naming a declared test and builds nothing for McpCli; the live check found `HXC001` without `--profile` and `HXC002` with one (`../../../../implementation-artifacts/evidence/1-11/review-pass2-debug.txt`)
- [x] [Review][Patch] The evidence README's revisions are stale: it says Platform is uncommitted, Builds and McpCli are local and unpushed, McpCli is `943b75c`, and Platform HEAD commits Builds `4aaeed8` (BH12, AA7, VG, plus the residual of BH1/AA1) [_bmad-output/implementation-artifacts/evidence/1-11/README.md:3] — fixed: the status, revisions (pushed state, `742f5b6` as the patch-identical rebase of `943b75c`, Builds `24322f5`) and the `HXW009` note are current
- [x] [Review][Patch] The `HXW004` reason and hint are wrong for the project-missing and linked-outside cases: the hint only says to initialize the checkout, and the reason never mentions a link outside it (BH7, low) [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/PlatformManifestCommand.cs:214] — fixed in Builds `24322f5`: the reason names the missing project and a project that resolves outside the checkout, the hint asks for a commit whose project lies inside it, and the test asserts both per case
- [x] [Review][Patch] The README's function-breakpoint recipe (`break Hexalith.McpCli.Core.Catalog.CatalogService.ListModules`, `--pending` then bound) is not in the evidence, which records only the `CatalogService.cs:12` line breakpoint (BH11, AA8, low) [README.md:209] — fixed: `../../../../implementation-artifacts/evidence/1-11/review-pass2-debug.txt` ran the recipe verbatim against a live `debug` with the Builds CLI built from `fc5cfc0` (`--pending`, then bound, hit at `CatalogService.cs:11` from `CliRunner.cs:330`); the same run records the post-review `HXI010` text with the project path
- [x] [Review][Defer] Release and pin are still open: pinned `4.33.1` builds no McpCli, the Platform Builds gitlink is at untagged `cf97810`, and AC1 has no pinned-tool record and no record of the post-review `HXI010` text (BH2, AA2, AA3, medium) [.config/dotnet-tools.json:6] — deferred: tracked by the open orchestrator task "release and pin" above; runs after this review
- [x] [Review][Defer] The Platform model build also drops Platform's `CentralPackageTransitivePinningEnabled`, because `PinnedCatalogArguments` skips `Directory.Packages.props:2` (BH6, medium) [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/PlatformManifestCommand.cs:93] — deferred: pre-existing in `BuildModelAsync`; not caused by this change
- [x] [Review][Defer] Real-process cancellation of `BuildMcpCliAsync` and `BuildModelAsync` is untested; only the build overrides are cancelled (VG2, gap) [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/PlatformManifestCommand.cs:152] — deferred: one real-process cancellation test should cover both builders; the model-build gap is pre-existing

Rejected:
- BH1/AA1 (Platform's gitlink names an McpCli commit on no remote) — false now: `c395e4a` (pushed as part of `13d06bc`) moved the gitlink to `742f5b6`, which is on McpCli `origin/main`; the stale hashes in the evidence are a patch above.
- BH3/EH5 (package mode builds no McpCli and says nothing) — low: decided in pass 1 (BH5/EH3), and the README says so; package-mode McpCli is Epic 3; a diagnostic adds a branch.
- BH4/EH1/VG (a process `TimedOut` is reported as `HXR020`, not `HXR021`) — low: both timers fire at the same deadline, for a build of about 4 s against 600 s; this mirrors `BuildModelAsync`; pass-1 rejection (VG5/BH4/EH1) stands; the fix adds branches.
- EH2 (`dotnet` fails to start, giving an empty `HXR020` reason) — low: the tool itself runs under `dotnet`; this mirrors `BuildModelAsync`; the fix adds a branch.
- BH5 (a RuntimeIdentifier or multi-targeting moves the DLL) — low: pass-1 BH3 rejection stands; McpCli single-targets `net10.0`.
- BH8 ("direct reference only" assumed; a suffix collision is misreported) — false: entries come only from the active root and direct `.gitmodules` references (`WorkspaceRootResolver.cs:132-149`), and collisions are refused as `HXW002` (`:170-173`).
- BH9 (the `mcpcli` repository map is maintained in three places) — low: the duplication predates this change; both maps now agree, and each has a test.
- BH10 (the live Platform test leaves out the main claims) — false: `McpCliRunBuildTests` checks the project path in `HXI010` (`:276`), that `down` deletes the DLL and the workspace (`:282-284`), and that the checkout is unchanged (`:176`).
- BH13 (the remaining AC1 work has no tracked follow-up) — false: the orchestrator task is open `[ ]`, and `../../../archive-v6/sprint-status.yaml` is `review`.
- BH14/EH7 (`McpCliDeclarationTests` is ungated and can throw `NullReferenceException`) — false: it fails loudly on an unreachable layout, using the same idiom as `OwnerOptionBindingTests.cs:15-17` and `PlatformAppModelTests.cs:28-30`, which also read `references/*` ungated.
- BH15/EH4 (the `HXR020` message is not re-bounded, and a catalog failure is blamed on McpCli) — low: the build message is already bounded; pass 1 removed the re-bounding (BH14/EH2) and rejected the labelling (BH14b).
- BH16 (evidence formatting: local times, absolute paths, an unproven "unchanged since") — low: the raw captured output is kept verbatim, and `git diff d7c828a cf97810 -- Manifest schemas` is empty, so the claim holds.
- BH17 (the deadline test depends on wall-clock time) — low: it uses the same 2 s/8 s bounds as `StartupReadinessTests.cs:712-725`; no flake has been shown.
- EH3/EH8 (a referenced project symlinked outside the checkout, and the "never a sibling" claim) — low: unlikely; checking every referenced project adds complexity.
- EH6 (a `;` in the workspace path splits the `-p:` values) — low: unlikely, and shared with the model build; escaping adds complexity.
- AA4 (the spec says `done` before the cross-repository done criteria are met) — the fix edits the spec under review; `../../../archive-v6/sprint-status.yaml` stays authoritative.
- AA6 (other exceptions reach the generic `apphost` handler) — false: the reachable exceptions are `WorkspaceMappingException`, `InvalidOperationException` (the catalog check is wrapped) and `OperationCanceledException`; a process that fails to start returns a result, not an exception.
- AA9 (the story commit includes an `../../../archive-v6/epic-1-context.md` rewrite) — false: it is this spec's own `context` document, recompiled for the story.

## Implementation Notes

- **Pinned-tool acceptance passed (2026-10-20).** Tool 4.34.0+5d03f1db9c38db34ecac7fe6048937478ffb82cc reached ready from the Platform root, reporting only the eventstore project and the run-scoped McpCli DLL. Run `0d8b26aad6e2cde1811cd47cfac54317` hit the README function breakpoint at CatalogService.cs:11; all four first-party PDBs reference mapped McpCli sources and run-workspace generated files. Offline `modules` returned `catalog_empty`, exit 2. `down` removed the DLL and workspace; the McpCli checkout and four-container baseline were unchanged. See [pinned-proof.json](../../../../implementation-artifacts/evidence/1-11/pinned-proof.json) and [pinned-proof.txt](../../../../implementation-artifacts/evidence/1-11/pinned-proof.txt). Both READMEs name 4.34.0. The final McpCli documentation commit `d6176acee1999965881e423b9c0e2e8a3725b5a8` includes a documentation/evidence-only upstream advance; `git diff b616db3092a9b1c5af196538a3de37a5c7f2d7ca -- src module` is empty. Fresh focused checks passed 29/29 and 1/1 in [implementation-revalidation-current-source.txt](../../../../implementation-artifacts/evidence/1-11/implementation-revalidation-current-source.txt).

- **Release published and pinned (2026-10-20).** Release 39396175115 succeeded after human production approval. Tag v4.34.0 resolves to 5d03f1db9c38db34ecac7fe6048937478ffb82cc, already the Platform Builds gitlink. Platform now pins tool 4.34.0; `dotnet tool restore --no-http-cache` succeeds and `--version` reports 4.34.0+5d03f1db9c38db34ecac7fe6048937478ffb82cc. The README records that version and catalog. Published inventory and release identity are retained in [release-current.json](../../../../implementation-artifacts/evidence/1-11/release-current.json) and [g4-tool-package-inventory.json](../../../../implementation-artifacts/evidence/1-11/g4-tool-package-inventory.json). Pinned-tool acceptance proof is running.

- **Approved current-source release (2026-10-20).** Exact-source push CI 39389674513 passed for 5d03f1db9c38db34ecac7fe6048937478ffb82cc. Replacement release 39396175115 passed its source guard, and jpiquot approved its production environment. On resumption, remote main still equals that source commit and release qualification is running. The agent submitted no approval and dispatched no duplicate run. Publication, the exact tool/tag pin and pinned-tool AC1 remain open.

- **Second source advance (2026-10-20).** Exact-source CI 39385370341 passed at 6a38cb0f2e74977d7457fc59e6af79457ed8196a, and replacement release 39389191662 passed its source check and requested production approval. Before publication, main advanced again to 5d03f1db9c38db34ecac7fe6048937478ffb82cc. Both commits have the identical Git tree 65c89574e22cce9469e4c098f5947d3320030916; the change merges existing history without changing files. The orchestrator cancelled the stale replacement before qualification/publication and requested that other pushes to Builds main pause through the release. Latest-source CI 39389674513 is queued. No fresh production approval will be requested until a replacement targets current green main. On approval, check the remote tip immediately rather than waiting on the full release job. Publication, the tool/tag pin and AC1 remain incomplete; 4.33.1 is still the configured tool.


- **Release retry (2026-10-20).** The human approved production for run 39363818307. Its package qualification passed, but the final source guard stopped publication because Builds main had advanced from 24322f56177b8fe86a78b2be7125f873c0a682bd to 6a38cb0f2e74977d7457fc59e6af79457ed8196a while the earlier run waited for approval. The new commit adds profile-selection tests, documentation and evidence; git diff confirms no changes under src, Props, schemas, Tools, .github or Github. The orchestrator is waiting for exact-source push CI 39385370341 before dispatching a replacement release. That replacement requires its own human production approval. No package was published, and the Platform tool remains pinned to 4.33.1. The Builds and McpCli checkouts were fast-forwarded to their already-pushed documentation/test commits without initializing nested references. See [release-retry.json](../../../../implementation-artifacts/evidence/1-11/release-retry.json). The prepared pinned-tool proof includes both manifest acceptance/rejection, all four runtime PDBs, the README function breakpoint, exit 2 for offline modules, and down cleanup.



- **Resumed release handoff (2026-10-20).** At Platform 23a35074b10f999946ed5fdd621e4bb60af73de8, fresh focused verification passed (Builds 29/29; Platform actual McpCli declaration/casing 1/1), and review pass 3 found no new McpCli-run product patch. Builds 24322f56177b8fe86a78b2be7125f873c0a682bd is current remote main and push CI 39360743339 passed. McpCli's reviewed checkout 742f5b6ead66937f62025b73d77452e0f8126658 has successful CI; remote main has since advanced to documentation-only 0779fd98df7bffcfde79a8ce121076390c30284c, so this run did not move or push that checkout. The exact-source/CI release guard passed, and the orchestrator dispatched build-release.yml as run 39363818307. Its source-check job passed; production approval is pending with the human, as the frozen decisions require. No approval API was invoked. See [release-handoff.json](../../../../implementation-artifacts/evidence/1-11/release-handoff.json). The tool remains pinned to 4.33.1 until publication, so the release/pin task and pinned-tool AC1 remain incomplete. Earlier local/unpushed notes below describe historical execution states.

- **Review fixes (amended into both commits).** Builds is now `cf978100f7668de135eb8a2adcd535e21b26471b` (was `d7c828a`) and McpCli `943b75ce85cbedc83b73f3b90277dcd3d4fae83b` (was `13568c0`). The Platform McpCli gitlink is restaged at `943b75c`. The changes:
  - **Builds:**
    - The McpCli build passes `-p:CentralPackageTransitivePinningEnabled=true`. A real Debug build has 0 warnings and restores with transitive pinning (`../../../../implementation-artifacts/evidence/1-11/transitive-pinning-build.txt`).
    - `HXR020` keeps the full, already-bounded exception message after "McpCli run-scoped build failed: ".
    - `HXI010` (field `mcpcli`) names both the DLL and the mapped project path.
    - `CompositionDeclarationClosure.Repository("mcpcli")` returns `Hexalith.McpCli`.
  - **Builds tests:** a `linked-outside` resolution case (a symlinked project outside the checkout gives `HXW004`), a real failed-build case, and an McpCli deadline case (`HXR021`, bounded, no model build, workspace removed). The ready case asserts the project path. `DeclarationClosureTests` asserts `Repository("mcpcli")`. Focused runs: 22/22 and 4/4.
  - **Platform:** the default-run `McpCliDeclarationTests` validates the real McpCli manifest and checks that `Prepare` with `mcpcli` yields only `eventstore`; it passes. The README covers `run`/`debug`/`test`, `HXW004`/`HXR020`, no package-mode build (Epic 3), the EventStore gateway for connected execution (Epic 3) with offline verbs only, and a function breakpoint with the `--pending` note (verified with netcoredbg).
  - **McpCli:** the README links the Platform recipe.
  - **Evidence:** the PDB wording names the two PDBs inspected, `live-tests.txt` is annotated, and `validation.txt` is reproducible.
  - **Not rerun:** the pre-release proof, the live tests and the clone run ran at `d7c828a`/`13568c0` and were not repeated; the coordinator runs full verification.
- **Post-review verification (orchestrator, 2026-10-19).** The Platform Builds gitlink is staged at `cf97810`, because source mode requires the staged gitlink to equal the checkout.
  - Full Builds suite: 1093/1093.
  - Full Platform Composition suite: 203 run, 11 failed, 7 skipped. All 11 failures belong to the known 1.10 set, so none is new, and `McpCliDeclarationTests` passes.
  - The gated live McpCli case passes 1/1 (56 s) with the patched engine. The containers are back to baseline and the checkout is clean.
  - Record: `../../../../implementation-artifacts/evidence/1-11/post-review-verification.txt`.
  - The pinned-tool AC1 rerun still follows the release.
- **Commits (local, not pushed).** McpCli `13568c0bc56fc42909c620847915b993483c594d` (now `943b75c`) `feat(module): declare McpCli for Platform runs` on `447085c` (declaration and README). Builds `d7c828a197d3bfb4762301a4d4c341a8c8701bfb` (now `cf97810`) `feat(tool): build a run-scoped McpCli for McpCli runs` on `origin/main` `b435f2e`; the Builds checkout's local `main` was fast-forwarded to `origin/main` first. Both messages pass the owning repository's pinned commitlint (`evidence/1-11/*-commitlint.txt`). Platform changes are uncommitted; only the McpCli gitlink is staged (at `13568c0`), because source mode refuses a direct reference whose HEAD differs from its staged gitlink.
- **Builds design.** `PlatformManifestCommand` gains `BuildsMcpCli` (active module `mcpcli` and source mode), `McpCliProjectPath`, `McpCliToolPath`, `BuildMcpCliAsync`, and the internal `McpCliBuildArguments`/`ResolveMcpCliProject`. The pinned-catalog check and the four catalog arguments are now shared with `BuildModelAsync`, whose messages are unchanged. McpCli resolves only through the mapping entry whose property suffix is `McpCli` (the `HexalithMcpCliRoot` entry); a missing entry, an uninitialized checkout or a missing project raises `WorkspaceMappingException` with `HXW004` (field = the expected project path, message names `Hexalith.McpCli`), which the engine's existing handler turns into a pre-launch `unavailable` refusal. A failed build raises `InvalidOperationException`, reported as `HXR020` "McpCli run-scoped build failed: ..." with the project as field and teardown. The build runs `dotnet build <project> --configuration Debug --artifacts-path <workspace>/tools/mcpcli -p:GeneratePackageOnBuild=false -p:NuGetAudit=false -p:MinVerVersionOverride=1.0.0 -nodeReuse:false -p:UseSharedCompilation=false` plus the pinned-catalog arguments, from the mapped McpCli root. The engine builds McpCli right after the mapping is materialized and before the Platform model, so a missing checkout fails before the model build. `CompositionRunPlan.McpCliToolPath` (additive, `plan.json` `mcpCliToolPath`) carries the path to the ready diagnostic: `HXI010` field `mcpcli`, "Run-scoped McpCli Debug build '<path>'; ...". It is reported for `run` and `debug`. `down` deletes it with the workspace. Test seam: internal `CompositionEngineOptions.McpCliBuildOverride`; the two existing `StartupCoordinationTests` that start an `mcpcli`-active engine set it. The Builds README documents the behavior.
- **Tests.** 19 new `McpCliRunBuildTests` cases: build arguments; `BuildsMcpCli` matrix (other modules, package mode); unmapped/uninitialized/project-less checkout with a sibling present; mapped checkout selected over a sibling; a real `dotnet build` of a fake McpCli through `WorkspaceGitFixture` (Debug, pinned catalog observed, artifacts under the run workspace, checkout and guarded sibling unchanged, no `.nupkg` despite `GeneratePackageOnBuild=true` in the project); McpCli-shaped declaration valid and `HXP023` with an `mcp` interface; engine ready path (`HXI010`, plan, `down` deletes the tool); EventStore and Memories owner manifests never build McpCli; missing checkout refuses before the model build; build failure `HXR020`. Full suite 1090/1090; baseline at `b435f2e` 1071/1071 (`../../../../implementation-artifacts/evidence/1-11/unit-tests.txt`).
- **Pre-release proof (passed).** `4.34.0-local.1` packed from a clean scratch clone of `d7c828a`, loader gate passed, installed into a scratch tool path. From the Platform root, `debug` reached ready (run `493239030fb3522402ccfed7d355fca0`), `HXI010` named the run-scoped DLL, netcoredbg 3.2.0 launched it with `modules` and hit `CatalogService.cs:12`, the checkout stayed clean (`status --short --ignored` empty), and `down --run-id` removed the workspace and the DLL (`../../../../implementation-artifacts/evidence/1-11/prerelease-proof.txt`). The gated live McpCli and EventStore cases passed 2/2 with the source-built engine (`../../../../implementation-artifacts/evidence/1-11/live-tests.txt`).
- **Disposable clone (non-Platform evidence).** A scratch clone of McpCli `13568c0` with its 17 direct references pointed at local checkouts ran the pinned `4.33.1` until the run recorded `source-mapping/mapping.json`, then was interrupted (`HXC130`, no environment started). The recorded identity is `2ac8e73c09fe631c5620723b54784d2e28e8941f`, equal to the clone's `references/Hexalith.Platform` gitlink, with `IsPlatformRepository: false` (`../../../../implementation-artifacts/evidence/1-11/clone-identity.txt`).
- **Platform.** `PlatformServerBindings.Repository("mcpcli")` returns `Hexalith.McpCli`. `BuildsSourceStartupTests` adds `TechnicalMcpCliStartsThroughTheRealBuildsEngineAsync` (servers `["eventstore"]`, plus the tool path in the plan, on disk and in `HXI010`); other cases assert no tool path. README: McpCli row, prerequisites, commands, build behavior, "Launch McpCli under a debugger", and the own-repository scope.
- **Not done here (orchestrator, after review).** Push McpCli and Builds, green CI, dispatch `build-release.yml` (production approval), pin the release in `.config/dotnet-tools.json`, move the Builds gitlink to its tag, update the README tool record (which currently says `4.33.1` does not build McpCli), and rerun AC1 with the pinned tool.
- **Workspace observations.** A concurrent session (Works story 4.16 verifier) modified `apphost.cs`, `docs/works-host-parity.md` and `eng/*verify_works_host.py`, and repeatedly held the fixed Dapr control-plane ports; live runs here waited for 45 s free windows. The Platform index's Builds gitlink was staged by another process, first at `b435f2e` and then at `d7c828a` (this story's unpushed commit); this story did not stage it and left it as found. Review pass 1 (BH9) later added the `mcpcli` arm to Builds `Repository()`.

## Spec Change Log

## Review Triage Log

Review pass 1, 2026-10-19. Three layers reviewed one combined diff:
- Blind hunter (BH) and edge-case hunter (EH).
- Verification gap (VG); its gap findings arrive pre-verified.

The diff covered:
- Platform story paths at `f0e3316` plus the working tree;
- Builds `b435f2e..d7c828a`;
- McpCli `447085c..13568c0`.

| ID | Finding | Verdict | Evidence | Route |
|---|---|---|---|---|
| BH1 | The run-scoped build drops McpCli's `CentralPackageTransitivePinningEnabled` | medium | `-p:ImportDirectoryPackagesProps=false` skips McpCli `Directory.Packages.props:4`, and the Builds catalog sets only `ManagePackageVersionsCentrally`. The GHSA-334f pin (`Props/Directory.Packages.props:224`) applies only with transitive pinning on, so the debugged build can resolve different transitive versions than McpCli's own build. | patch |
| VG1 | No test bounds the McpCli build stage by the startup deadline | medium (gap) | Every `McpCliBuildOverride` returns or throws at once. The model stage has `PlatformPreparationUsesRemainingDeadlineAsync`; McpCli has none. | patch |
| VG2 | The real `BuildMcpCliAsync` failure branch is never run | medium (gap) | The only real-build test is the success path, and the `HXR020` test replaces the builder. Making the check always return the tool would pass every test. | patch |
| VG3 | No test checks that the tool project stays inside the mapped checkout | low (gap) | No test covers a link inside the checkout. Replacing `TryResolveExistingFile` with `File.Exists` would pass, which weakens AC3. | patch |
| VG4 | The real McpCli declaration is checked only by a skipped live test and an inline copy | medium (gap) | No non-skipped test loads `references/Hexalith.McpCli/module/hexalith.module-manifest.v2.json`. A drift in its servers or dependencies would go unnoticed. | patch |
| BH9 | The Platform `Repository("mcpcli")` fix has no default-run test, and Builds still maps it to `Hexalith.Mcpcli` | low | Builds `CompositionDeclarationClosure.cs:57-63` has no `mcpcli` arm, and `CompositionDeclarationOptions.cs:73,96` derives names from it. Every current use is case-insensitive. | patch |
| BH14/EH2 | `HXR020` re-bounds an already bounded message and drops the project prefix | low | `CompositionEngine.cs:180` takes the last 512 characters of a message that is already about 1 KB, so the "McpCli '<project>' could not build" prefix is lost. The field still names the project. The fix is a direct correction. | patch |
| EH5 | `HXI010` names only the DLL, not the checkout it was built from | low | AC1 says the output names a run-scoped build *of* `references/Hexalith.McpCli`. The message (`CompositionEngine.cs:1099`) omits the project path. | patch |
| BH5/EH3 | Package mode silently builds no McpCli | low | `BuildsMcpCli` returns false for package mode, but only the Builds README says so. Fix with one Platform README sentence (no new diagnostic; package mode is Epic 3). | patch |
| BH13 | The READMEs disagree on which commands build McpCli and omit the rule IDs | low | Builds says `run`/`debug`/`test`, Platform says `run`/`debug`, and Platform does not name `HXW004`/`HXR020`. | patch |
| BH11 | The debugger recipe uses a line breakpoint and does not explain the `--pending` warning | low | `prerelease-proof.txt:434` shows the expected `--pending` warning. A function breakpoint survives source edits. | patch |
| BH12 | The docs never say what the started gateway is for in an offline debug session | low | Neither README says that connected execution against the gateway is Epic 3. | patch |
| BH10a | The McpCli README does not link the Platform recipe it refers to | low | "the Platform README has the recipe" has no link. | patch |
| BH10b | The READMEs name no tool version that builds McpCli | low | The post-review release task updates the README tool record. The orchestrator names the pinned release in both READMEs then. | patch (orchestrator, at pin) |
| BH10c | The absolute GitHub manifest link 404s before push | false | It follows the McpCli README's existing absolute-URL convention (the integration spec link) and resolves once pushed. | reject |
| BH6 | The evidence calls the PDB lists complete but covers 2 of the 4 first-party assemblies | low | `prerelease-proof.txt` lists only `Hexalith.McpCli` and `.Core`; `.Mcp` and `.Abstractions` are absent. | patch |
| BH7 | The live-test evidence lacks a before-containers line, has dangling markers, and leaves unexplained mTLS containers | low | At triage, `docker ps -a` shows only the four baseline containers. The record does not say so. | patch |
| BH8 | `validation.txt` cannot be reproduced as recorded | low | The pre-release commands are missing, the negative manifest delta is not recorded, and the masked paths are malformed. | patch |
| BH2 | The Platform test needs Builds `McpCliToolPath` before the gitlink moves | low | The orchestrator lands the Builds gitlink and the Platform paths in one commit at the release tag. The fix would edit the spec or process only. | reject |
| BH3 | The tool path assumes a single TFM with no RID | low | McpCli single-targets `net10.0` (`Directory.Build.props:12`). Querying `TargetPath` adds complexity for an unlikely case. | reject |
| VG5/BH4/EH1 | A process timeout is reported as `HXR020`, not `HXR021` | low | Both timers fire at the same deadline, for a build of about 4 s against 600 s. This matches `BuildModelAsync`'s existing handling (`CompositionEngine.cs:193-197`), and the fix adds branches. | reject |
| BH14b | A pinned-catalog failure is labelled a build failure | low | The catalog is materialized immediately before (`CompositionEngine.cs:168`), which matches the model path. The fix adds a branch. | reject |
| BH15 | Test assertions are thinner than the behaviour | false | No product defect is shown. The arguments are present in `McpCliBuildArguments`, and the plan value is asserted through the deserialized `session.Plan.McpCliToolPath`. | reject |
| EH4 | `down` while a user-launched McpCli holds the DLL | low | Linux deletes open files. Windows is not a supported dev host here (1.10 pass 3). `down` stops only run-owned resources by contract. Detection adds complexity. | reject |


### Review pass 3 — resumed build, 2026-10-20

Three independent reviewers inspected the combined story diff, including Builds and McpCli changes from the recorded baselines. Fresh checks passed: Builds McpCli matrix 29/29 and Platform real declaration/casing 1/1. No new McpCli-run product patch is required. The release/pin task remains open and is being executed by the orchestrator; the spec is not complete.

| ID | Finding | Verdict | Evidence and route |
| --- | --- | --- | --- |
| P3-BH1 | Pinned 4.33.1 cannot build McpCli | medium | Carried from pass-2 BH2/AA2/AA3: the manifest still selects 4.33.1. Retain the open release/pin task and existing ledger entry; no duplicate deferral. |
| P3-BH2 | Raw MSBuild Include expressions can reject approved test references | medium | Verified DependencyPolicyTests.EvaluateReferences concatenates raw project XML with evaluated Debug/Release items; DependencyPolicyGate.CheckTestProjects then rejects the unresolved expression. The change belongs to pre-existing McpCli story 4.7 commit f2242b76e117c93f3bcf77320ca5d133a61e9308, preceding this story's declaration commit. Defer to its owner. |
| P3-BH3 | Inactive forbidden references in imported props evade the literal scan | medium | Verified the fallback reads only XDocument.Load(project), while the MSBuild query omits items whose conditions are false. Imported inactive items are absent from both sets. Pre-existing McpCli story 4.7 behavior; defer with its own regression case. |
| P3-BH4 | Real-process cancellation is untested | medium | Carried from pass-2 VG2: real builder tests finish normally; the deadline test substitutes the builder. Keep the existing shared cancellation/deadline ledger entry without duplicating it. |
| P3-BH5 | Build process timeout can report HXR020 rather than HXR021 | low | Carried from pass-2 BH4/EH1/VG and pass-1 VG5/BH4/EH1: simultaneous timers can race, matching the existing model builder. Reject under the recorded unlikely-case/added-branch decision. |
| P3-BH6 | Referenced source links can reach a sibling | low | Carried from pass-2 EH3/EH8: executable-project containment is checked; checking the entire project/source graph adds complexity for an unlikely case. Reject under the recorded decision. |
| P3-BH7 | Model build omits transitive pinning | medium | Carried from pass-2 BH6: BuildModelAsync retains its pre-existing catalog arguments. Keep the existing ledger entry; no duplicate deferral. |
| P3-BH8 | Cached epic context mandates obsolete SDK/Aspire pins | low | Verified context lists 10.0.401/13.5.4 while global.json and accepted-tool evidence use 10.0.402/13.6.1. A later planning/implementation agent could copy obsolete versions. Defer because the fix edits agent context, per the review workflow. |
| P3-BH9 | Cached Works decision omits the Development restriction | low | Verified WorksPreviewModel still rejects non-Development environments, but the compiled context names only the feature switch. A later agent could remove the guard on that basis. Defer because the fix edits agent context. |
| P3-BH10 | Spec state and historical execution records disagree | low | The release task is still incomplete and sprint status remains in-progress; old implementation notes describe earlier runs. Reject the requested spec-only fix under the review rule. Current revalidation evidence records canonical revisions and the remaining handoff. |
| P3-EH1 | Approved property-based Include is rejected as raw text | medium | Same verified behavior as P3-BH2; the review's EvaluateInclude guard snippet is absent from the actual source. Group with P3-BH2's pre-existing policy issue and defer once. |
| P3-EH2 | Process timer can win the startup cancellation race | low | Carried from pass-2 EH1/BH4 and pass-1 EH1/VG5. Keep the recorded rejection; no new implementation change. |
| P3-EH3 | Pinned command starts servers without building McpCli | medium | Carried from pass-2 BH2/AA2/AA3. Existing release/pin task remains open; no duplicate deferral. |
| P3-VG1 | Real build token/deadline forwarding is not exercised | medium | Pre-verified gap; carried from pass-2 VG2, already tracked in the shared real-process cancellation/deadline entry. Defer there without a duplicate. |
| P3-VG2 | Released pinned-tool acceptance evidence is absent | medium | Carried from pass-2 release/pin finding. The orchestrator must release, pin and rerun AC1 before completing this spec. |


### Review pass 4 — released and pinned tool, 2026-10-20

Three independent reviewers inspected the combined story diff through released Builds 4.34.0 and McpCli d6176acee1999965881e423b9c0e2e8a3725b5a8. Every finding is classified below before grouping. The released-tool debugger proof passed; the new symbol-regression gap routes to a default Platform test so the released Builds source/tag remains the accepted pin.

| ID | Finding | Verdict | Evidence and route |
| --- | --- | --- | --- |
| P4-BH1 | Process timeout may report HXR020 rather than HXR021 | low | Carried from P3-BH5 and pass-2 BH4/EH1/VG: same simultaneous-timer path and existing rejection. Reject; no new evidence or patch. |
| P4-BH2 | Real blocking-build cancellation is untested | medium | Carried from P3-BH4/P3-VG1 and pass-2 VG2. Defer remains tracked in deferred-work.md:907; do not duplicate it. |
| P4-BH3 | Preservation test compares filenames rather than existing artifact contents | low | The statement about Files() is true, but no overwrite by the current command is demonstrated: the argument test requires --artifacts-path, and the real-build test verifies generated obj under the run and unchanged checkout file sets. Reject the extra seeded-artifact/hash fixture as unlikely-case test complexity; the live proof also preserves the actual checkout. |
| P4-BH4 | Real-workspace declaration test fails while unrelated gitlinks move | low | The recorded transient failure is real. This test intentionally validates the actual mapped workspace, whose documented prerequisite is aligned staged gitlinks; it passes once those are aligned. Reject separate isolation/gating complexity for concurrent mutation of that prerequisite. |
| P4-BH5 | Relocated test binaries can dereference a missing repository ancestor | false | Carried from pass-2 BH14/EH7: same locator and layout claim, already rejected under the repository's established test-layout convention. No new patch or deferral. |
| P4-BH6 | Cached current/previous-major wording appears to admit forbidden v1 | low | epic-1-context.md:30 omits the v1 exclusion in its compatibility sentence, conflicting with the preceding explicit rule. Defer the direct agent-context clarification under the workflow; append one new ledger entry. |
| P4-BH7 | Completed release/pin ledger item remains open | low | Verified deferred-work.md:897-900 still describes 4.33.1 and missing pinned-tool AC1 despite release-current.json and pinned-proof.json. Patch: close that entry with the completion evidence. |
| P4-BH8 | Cached stack pins are obsolete | low | Carried from P3-BH8: same context lines and accepted SDK/Aspire versions. Keep its existing context-refresh deferral without duplicating it. |
| P4-BH9 | Cached Works preview decision omits Development | low | Carried from P3-BH9: same decision and enforced runtime guard. Keep its existing context-refresh deferral without duplicating it. |
| P4-BH10 | Sprint state remains in-progress during review | low | Verified sprint-status.yaml:49 while spec status is in-review. Patch the workflow tracking to review now; final presentation marks the spec done and retains sprint review for the human handoff. |
| P4-BH11 | No public missing-checkout test proves McpCli's build refusal | false | ModuleCommandExecutionService.cs:123-143 deliberately resolves direct references before parsing, and WorkspaceCommandModeTests.PublicRunRestoresAbsentDirectManifestBeforeParsingAsync already covers that public initialization boundary. Initializing the recorded direct checkout is expected source mapping, not a sibling/package fallback. New McpCli builder absence/project failures are separately covered by the passing 29-case matrix; no changed public resolver path is unverified by this finding. |
| P4-EH1 | Build timer may beat startup cancellation | low | Carried from P3-EH2, pass-2 EH1/BH4 and pass-1 EH1/VG5. Retain the same timer-race rejection; no new evidence or patch. |
| P4-VG1 | Automatic tests do not inspect usable McpCli symbols or mapped PDB documents | medium | Pre-verified gap: -p:DebugType=None could leave the existing DLL/configuration/readiness tests green while breaking source breakpoints. Patch the default Platform McpCli declaration test to build into a private run workspace and inspect the actual portable PDB source documents and sequence points; the released pin and production code need no change. |
| P4-VG2 | Deadline override test bypasses real builder cancellation forwarding | medium | Carried from pass-2 VG2 and P3-VG1. Existing shared real-process cancellation/deadline ledger entry remains open; do not duplicate it. |

Pass-4 patches completed: the default McpCli declaration test now builds the actual tool under a private run workspace and verifies all four portable PDBs contain mapped source documents and usable sequence points. Coordinator verification passed 1/1 in 8.946 s with no skips ([review-pass4-tests.txt](../../../../implementation-artifacts/evidence/1-11/review-pass4-tests.txt)); the earlier 29-case Builds matrix and released pinned-tool debugger proof remain valid because production code is unchanged. The release/pin ledger entry is resolved, sprint state is review, and the context clarification plus existing shared cancellation/model-build follow-ups remain deferred. McpCli final-commit CI passed (recorded in release-current.json).

### Review Findings — pass 5, 2026-10-20

Four layers reviewed the combined story diff: blind hunter (BH), edge-case hunter (EH), verification gap (VG) and acceptance auditor (AA). The diff covered Builds `b435f2e..24322f5`, McpCli `742f5b6` + `d6176ac`, and the Platform story paths `f0e3316..a5fe856`, including the evidence README, `pinned-proof.*` and `release-current.json`. The acceptance auditor found no AC violation. Findings: 34 raised, 1 decision, 7 patch, 2 defer, 16 rejected. The decision and all 7 patches were applied on 2026-10-20 ("raise the floor, then apply every patch").

- [x] [Review][Decision] The accepted tool range still admits 4.33.1, which builds no McpCli and gives no warning (P5-BH1, P5-AA4, P5-EH5, low) — `hexalith-platform.json` accepts `[4.33.1, 5.0.0-0)`. A 4.33.1 tool accepted from the Platform root reaches ready on the McpCli manifest with only `eventstore` and no DLL; only the README says why. Options: raise the floor to `4.34.0`, following the 1.10 precedent of excluding a release that cannot run a supported technical module; or keep the range and rely on the exact pin with `rollForward: false`. — resolved (human, 2026-10-20): raise the floor. Fixed: `hexalith-platform.json` is now `[4.34.0, 5.0.0-0)`, and the README says why 4.33.1 is excluded and that it now gets `HXW010` (warned in source mode, refused in package mode). NuGet's `VersionRange` accepts the pinned `4.34.0+5d03f1d…` and `4.35.0-preview.1`, and rejects `4.33.1` and `5.0.0-alpha`. The tool reads the range from the committed Platform `HEAD`, so the floor applies once this change is committed.
- [x] [Review][Patch] Memories is not re-proven under the new 4.34.0 pin, although the README now accepts 4.34.0 for every Platform run and debug (P5-AA5, medium) [README.md:32]. The release moves the catalog from `c6f56c0` to `5d03f1d`, including the EventStore 3.110.0 pins. The pinned rerun built only EventStore and McpCli, and `../../../../implementation-artifacts/evidence/1-11` has no Memories run with the released tool. — fixed: Memories `debug` with the pinned `4.34.0` reached ready (run `736f7c00e9d2b10cc9de1bce2c8abc6f`, 93 s, all 14 resources healthy, no McpCli build), and `down --run-id` restored the four-container baseline ([memories-pinned-proof.txt](../../../../implementation-artifacts/evidence/1-11/memories-pinned-proof.txt)). The Platform README now points to this proof.
- [x] [Review][Patch] `run` is never tested for the McpCli build and its `HXI010` (P5-VG2, medium) [references/Hexalith.Builds/test/Hexalith.Builds.Module.Tests/McpCliRunBuildTests.cs:285]. The only ready-path test sets `DebugAttach = true`, and the `run` case in `StartupCoordinationTests` does not check the build or the diagnostic. Moving the block under `if (plan.DebugAttach)` would fail no default test. — fixed in Builds `b59e014` (local branch `test/1-11-review-pass5`, test-only, unpushed): the ready-path test is a theory over `debugAttach`.
- [x] [Review][Patch] The deadline check after the McpCli build is never exercised (P5-VG1, P5-BH4, low) [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionEngine.cs:184]. The deadline test's override honours the token, so it always takes the `OperationCanceledException` path, and deleting lines 184-187 fails no test. Add an override that ignores the token and returns after `ReadinessTimeout`, and assert `HXR021` with no model build. — fixed in Builds `b59e014`: `McpCliBuildReturningAfterTheDeadlineStopsBeforeTheModelBuildAsync`. Focused 31/31, full 1118 run with 0 failed and 3 skipped; a reverted mutation check fails exactly the two new cases ([review-pass5-tests.txt](../../../../implementation-artifacts/evidence/1-11/review-pass5-tests.txt)).
- [x] [Review][Patch] The evidence README is not reconciled with the final pinned state (P5-BH13, P5-BH14, P5-AA2, P5-AA3, P5-EH7, low) [_bmad-output/implementation-artifacts/evidence/1-11/README.md:52]:
  - The Revisions table still reads Builds `24322f5` "release and tag pin still pending", McpCli `742f5b6`, and stale EventStore/Tenants/Memories and sibling revisions.
  - It says "final gitlink d6176ac", but HEAD commits McpCli `f1e8962`, which changes nested gitlinks only.
  - The AC2/AC3 bullets and the `validation.txt` row still cite the `4.33.1` pin and two PDBs.
  - Four commitlint files, `release-retry.json` and `release-handoff.json` have no Files row.
  - `pinned-proof.json` names Platform `9491501`, which pins `4.33.1`. The 4.34.0 pin was a working-tree edit at proof time, committed in `a9ac664`, and nothing says so.
  - Fixed: the evidence README leads with the final status and a revisions table: story revisions, the inputs at the AC1 proof, and what is committed now, including the uncommitted pin at `9491501`. Earlier checkpoints are kept under History. The AC2/AC3 bullets and the `validation.txt` row cite the released-tool checks, and every file now has an index row.
- [x] [Review][Patch] The pinned proof's helper scripts exist only in an earlier session's scratchpad (P5-BH15, low) [_bmad-output/implementation-artifacts/evidence/1-11/pinned-proof.txt:55]. Copy `pdbdocs.cs` and `ncdb_launch.py` into the evidence, and name the verified netcoredbg 3.2.0 in the README recipe. — fixed: `../../../../implementation-artifacts/evidence/1-11/tools/pdbdocs.cs` and `tools/ncdb_launch.py` are byte-identical copies (same SHA-256), and the README recipe names 3.2.0.
- [x] [Review][Patch] The McpCli README hard-codes Platform's exact pin ("Platform pins Builds tool `4.34.0`"), so it goes stale at the next pin move (P5-BH11, low) [references/Hexalith.McpCli/README.md:103]. — fixed in McpCli `97eee27` (local branch `docs/1-11-review-pass5` on `origin/main` `8ed3d91`, unpushed): "4.34.0 or later", linking the Platform README for the current pin.
- [x] [Review][Patch] `.config/dotnet-tools.json` lost its trailing newline in the pin bump (P5-BH12, P5-AA6, low) [.config/dotnet-tools.json:12]. — fixed.
- [x] [Review][Defer] Nothing checks that the tool pin is in range and that the Builds gitlink equals the `v<version>` tag commit (P5-VG3, medium) [.config/dotnet-tools.json:6] — deferred, pre-existing: this is a Story 1.9 process rule, and Platform has no CI. The drift already happened once during this story.
- [x] [Review][Defer] The Platform model build still lacks transitive pinning (P5-BH6, medium) [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/PlatformManifestCommand.cs:243] — deferred, pre-existing and already open in `../../../deferred-work.md` (pass-2 BH6). Pass 5 adds a hint: moving the flag into the shared `PinnedCatalogArguments` fixes both builds, but it needs a Builds release and a Platform model restore check.

Rejected:
- P5-BH2/P5-EH4 (package mode builds no McpCli and says nothing) — low. Same as pass-1 BH5/EH3 and pass-2 BH3/EH5: package-mode McpCli is Epic 3, and a diagnostic adds a branch.
- P5-BH3/P5-VG4/P5-EH1 (`TimedOut`/`Started` ignored, so a timeout shows as `HXR020` with an empty cause) — low. The timer-race rejection from passes 1-4 stands, and the fix adds branches that mirror the model builder.
- P5-BH4, message part (`HXR021` text does not name the McpCli stage) — low. Every pre-launch deadline shares this message (`CompositionEngine.cs:91-201`).
- P5-BH5 (a TFM or RID would move the DLL) — low. The pass-1 BH3 and pass-2 BH5 rejections stand: McpCli single-targets `net10.0`.
- P5-BH7 (McpCli is special-cased in Builds code rather than declared) — low. This is the spec's design (AR-46). No other CLI module is planned, and a schema field adds public surface.
- P5-BH8 (three copies of the `mcpcli` repository map can drift) — false. Each copy is pinned by a test asserting `Hexalith.McpCli` (`DeclarationClosureTests`, `McpCliDeclarationTests`, the `HXW004` message cases), so drift fails a test.
- P5-BH9 (the DLL path appears only in free text) — low. The path is deterministic and also in `plan.json` as `mcpCliToolPath`; a structured output field adds public surface.
- P5-BH10 (the READMEs omit `HXC001` for `test`) — false. `HXC001` is the generic invalid-command-line refusal when the required `--profile` is missing, for any manifest. With a profile, the READMEs' `HXC002` is exact (`ModuleCommandExecutionService.cs:1048`).
- P5-BH16/P5-EH6 (`McpCliDeclarationTests` is ungated, needs NuGet and can throw an NRE) — low. The pass-2 BH14/EH7 and pass-4 BH4/BH5 rejections stand.
- P5-BH17 (`ShouldNotContain("pack"/"publish")` is vacuous) — false. `-p:GeneratePackageOnBuild=false` is asserted, the real-build test asserts no `.nupkg`, and a verb change is caught by `Take(6)` and these elements.
- P5-AA1 (two Builds story commits, not one) — low, process-only. `cf97810` was already pushed when the pass-2 fix landed, and the fix would rewrite released history.
- P5-EH2 (the McpCli refusal does not sanitize `exception.Message`) — low. The catalog snapshot is written by the tool, and re-bounding drops the "McpCli '<project>' could not build" prefix (pass-1 BH14/EH2, pass-2 BH15/EH4).
- P5-EH3 (an own-repository clone named `mcpcli`/`Hexalith.McpCli` matches the McpCli suffix through the active-root identity) — low. Own-repository McpCli runs are unsupported and not Platform evidence; a guard adds a branch.

## Design Notes

AR-46 makes the tool own the build ("the Platform tool builds a run-scoped, never-published McpCli"). A Platform-model resource that builds and exits would break readiness, and `dotnet run` writes into the checkout. `run` in source mode builds it too; package mode is Epic 3. Breakpoint recipe:

```bash
netcoredbg --interpreter=cli -- dotnet <run>/tools/mcpcli/bin/Hexalith.McpCli/debug/Hexalith.McpCli.dll modules
# break /abs/references/Hexalith.McpCli/src/Hexalith.McpCli.Core/Catalog/CatalogService.cs:12, then run
```

## Verification

**Commands:**
- `dotnet exec` on the Builds `Hexalith.Builds.Module.Tests` DLL, run with `-nodeReuse:false` builds -- expected: the new tests pass, and failures match the baseline.
- `dotnet tool run hexalith-module -- debug --manifest references/Hexalith.McpCli/module/hexalith.module-manifest.v2.json` -- expected: ready, with `HXI010` naming the McpCli DLL.
- `git -C references/Hexalith.McpCli status --short --ignored` -- expected: no `bin`/`obj` after the run.

## v6 story contract

As a McpCli developer,
I want to run and debug McpCli from source in the Platform workspace with its declared minimum environment,
So that McpCli work uses the same composition as every other module.

**Repo:** Hexalith.McpCli (owner review), Hexalith.Platform · **Covers:** FR-2, FR-3, AR-46 (the run-scoped build)

**Acceptance Criteria:**

**Given** `references/Hexalith.McpCli` in Platform
**When** `hexalith-module debug` targets McpCli
**Then** the checkout builds in Debug as a run-scoped, never-published tool
**And** a breakpoint is hit while it runs an offline contract inspection
**And** connected execution against the gateway is added in Epic 3

**Given** McpCli's own `references/Hexalith.Platform`
**When** the tool runs in the McpCli repository
**Then** that submodule is McpCli's Platform identity
**And** Platform evidence still comes only from the Platform workspace

**Given** the sibling `../mcpcli` checkout on disk
**When** resolving
**Then** it is never used

**Given** McpCli's declaration
**When** validated
**Then** it declares its minimum environment, and it declares no MCP endpoint host because stdio is the only MVP MCP surface
