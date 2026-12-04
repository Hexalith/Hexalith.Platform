---
ticket: 6
status: "done"
type: "feature"
v6_key: "1-6-compose-environments-from-declarations-with-one-platform-asp"
v6_source: "_bmad-output/implementation-artifacts/spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md"
baseline_revision: "977f2e01347226ac727b707aee4f140f5dc8b010"
v6_record_status: "done"
title: '1.6 Compose environments from declarations with one Platform Aspire model'
epic: 1
story: 6
created: '2026-10-12'
baseline_commit: '977f2e01347226ac727b707aee4f140f5dc8b010'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-platform/archive-v6/epic-1-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Platform's `apphost.cs` has only the opt-in Works preview; Builds.Module.AppHost constructs a separate fixed topology. Neither composes a v2 declaration's minimum environment.

**Approach:** Put declaration selection and Aspire resources in one Platform C# library, invoked by the file AppHost and Builds runner. Compose enabled servers with declared readiness and task metadata.

## Boundaries & Constraints

**Always:** Validate the complete v2 set before adding resources; report source, field and reason on refusal. A domain module gets its servers plus EventStore, Tenants and Memories and their declared dependency closure; a technical module gets only its closure. With no active module, use the six-server reference composition. Source mode uses the single Story 1.3 mapping and Debug projects; package mode uses catalog-versioned released images and a Platform release snapshot of owner declarations, without initializing nested references. Missing source, snapshot, image or project fails by identity; no fallback. Run exactly one `eventstore` gateway, using the mapped EventStore server in source mode and Builds.Module.EventStoreHost as the package-mode seed, with no extension packages. Apply each server's declared `/ready` check and attach executable task metadata; current owner task lists are empty. Bind configuration by full key and server scope, including Story 1.5's logical token-to-runtime mappings. Share local Dapr components under existing literal names until 1.7. Keep Builds' signed plan, stop/readiness protocol and run-scoped UiHost. Align AppHost SDK, EventStore.Aspire and Dapr toolkit pins with the Builds catalog.

**Never:** Compose unrelated modules, optional EventStore admin/UI, legacy Memories MCP or a second gateway. Preserve owner AppHosts, v2 semantics, Works, Agents refusal and v1 runs. Defer EventStore extensions (Epic 3), Dapr name rebinding (1.7) and deadline policy (1.8).

**Decisions (2026-10-12):** Keep full source and package scope. Keep `apphost.cs` as a thin file entry with `#:project` to the Platform model; test the model directly and smoke-test the file entry. A file AppHost has no generated `Projects` type for `DistributedApplicationTestingBuilder`; do not claim otherwise. Retain Builds.Module.EventStoreHost as the package-mode composed-host seed, preserving its pack contract. It is never a second running `eventstore`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Domain | Domain fixture and unrelated module | Domain plus six owner servers; unrelated absent | No partial graph |
| Technical/default | EventStore, Memories, or no active module | Declared closure, or six-server reference default | No invented dependency |
| Invalid or unavailable | Duplicate/invalid declaration; missing binding, mapped project, release snapshot or image | No resources start | File/field or module/server/path and reason |
| Works | Flag false / true | Declaration model / unchanged Works preview, exclusively | Existing missing-sibling error preserved |
| Version drift | AppHost pin differs from catalog | Build/check refuses | Names package and both versions |

</frozen-after-approval>

## Code Map

- `apphost.cs`, `DaprSelfHostedMtls.cs`, `DaprComponents/` — Works graph; keep the file entry.
- `references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformManifestValidator.cs` — atomic v2 validator. `Workspace/SourceMapping.cs` and `Runtime/CompositionRunPlan.cs` carry origin and Platform path.
- `references/{Hexalith.EventStore,Hexalith.Tenants,Hexalith.Memories}/module/hexalith.module-manifest.v2.json` — six `/ready` servers, empty task lists; Tenants repeats input references.
- `references/Hexalith.EventStore/src/Hexalith.EventStore.Aspire/HexalithEventStoreExtensions.cs` — gateway-only wiring accepts a pre-added project.
- `references/Hexalith.Builds/src/hosts/Hexalith.Builds.Module.AppHost/{AppHostRunner,RunTopology,RunReadiness}.cs` — runner and old graph. `Hexalith.Builds.Module.Cli.csproj` packs EventStoreHost/UiHost; `Props/Directory.Packages.props` pins versions.

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Composition/{Hexalith.Platform.Composition.csproj,PlatformAppModel.cs,PlatformDeclarationSet.cs,PlatformServerBindings.cs,PlatformLocalProfile.cs,Declarations/{eventstore,tenants,memories,provenance}.json}`, `Hexalith.Platform.slnx` — select/validate declarations; resolve mapped projects or catalog images; add services, readiness and tasks. Store owner snapshots with source provenance for package mode; fail before resource creation on missing inputs.
- [x] `DaprComponents/reference/{statestore,pubsub,secretstore,llm,telemetry-state,telemetry-config,accesscontrol.eventstore,accesscontrol.tenants}.yaml` — supply shared local components from owner examples; preserve Works files.
- [x] `apphost.cs`, `eng/verify-agents-host.sh` — reference the library, route Agents/Works/declarations, and reject SDK or package pin drift.
- [x] `references/Hexalith.Builds/src/libraries/Hexalith.Builds.Module.Cli/ModuleCommandApplication.cs`, `src/libraries/Hexalith.Builds.Tooling/Runtime/{ModuleCommandExecutionService,CompositionRunPlanFactory,CompositionRunPlan,CompositionEngine}.cs`, `src/hosts/Hexalith.Builds.Module.AppHost/{AppHostRunner,RunTopology,RunReadiness}.cs` — hand v2 selection/mapping to Platform; preserve v1, stop/readiness and UiHost; seed package-mode EventStoreHost.
- [x] `tests/Hexalith.Platform.Composition.Tests/PlatformAppModelTests.cs`, `references/Hexalith.Builds/test/Hexalith.Builds.Module.Tests/Workspace/WorkspaceAppHostTests.cs` — cover matrix, both modes, task metadata, pack contract and one gated live start.
- [x] `docs/platform-apphost-form.md` — record file form and testing-builder limitation.

**Acceptance Criteria:**
- Given a v2 plan, When Builds.Module.AppHost starts it, Then Platform owns the graph, one `eventstore` runs without extensions, and Builds retains run controls and UiHost scope.
- Given a composed server, When the graph is inspected, Then readiness and task metadata match its declaration.

### Review Findings

Code review 2026-10-13 (bmad-code-review, second pass). Scope: Platform `977f2e0..f2450bf` plus Builds `608c164..b2f59c5`, 53 files. Two `_bmad-output` files were excluded, and so were the three owner snapshots, which are byte-identical to the owner v2 manifests and match `provenance.json`. Blind Hunter, Verification Gap and Acceptance Auditor each completed two independent runs. The Edge Case Hunter layer failed: both runs ended before producing output.

- [x] [Review][Patch] Package-mode owner snapshots are not release snapshots (decision 2026-10-13: tie provenance to the catalog release) [src/Hexalith.Platform.Composition/PlatformDeclarationSet.cs:42-51] — The `provenance.json` commits are unreleased: EventStore `v3.120.0-60-g947c843c`, Tenants `v5.8.0-50-g6f88e4e9`, Memories `v2.28.1-78-g867e09a3`. The v2 manifest is absent at the catalog-pinned tags `v3.120.0`, `v5.8.0` and `v2.27.1`, and `Load` only compares each snapshot with its sibling provenance file. Require each provenance commit to be the owner release that the catalog version selects. Package mode then refuses by owner, naming both versions, until owners release v2 declarations. Correct the documentation's provenance wording to match.
- [x] [Review][Patch] One committed literal is used for every local secret (decision 2026-10-13: random values generated at each start for declared secret inputs) [src/Hexalith.Platform.Composition/Declarations/local-profile.json] — `PlatformDevelopmentOnlySigningKeyAtLeast32Characters!` backs 27 inputs, including the JWT signing keys, both app-channel and Dapr API token sources, the workload client secret, the EventStore password and the provider key. This contradicts Story 1.5's independent secret values, and an app-channel token holder can mint the file entry's GlobalAdministrator token. Generate an independent random value at each composition for every declared `secret`/`dynamic-secret` input, keep values that must match across servers consistent, and keep the file-entry gateway token and the signed-run key in agreement.
- [x] [Review][Patch] Story 1.5's `Clock:SourceAuthenticationTokens` mapping is not implemented (decision 2026-10-13: match tokens by source ID) [src/Hexalith.Platform.Composition/PlatformLocalProfile.cs:41-49] — The input is flattened to `Clock__SourceAuthenticationTokens__*`, which the clock host never reads (`Program.cs:58` reads `source["AuthenticationToken"]`). Map each token to the `Clock:Sources:<index>:AuthenticationToken` of the source whose ID matches it. Refuse tokens that match no source, and sources that have no token.
- [x] [Review][Patch] The source-mode model build depends on Platform's nested Builds checkout (decision 2026-10-13: pass the pinned catalog in source mode now) [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/PlatformManifestCommand.cs:60-63] — `DirectoryPackagesPropsPath` is overridden only in package mode, and Platform's `Directory.Packages.props:4` imports the nested `references/Hexalith.Builds/Props/Directory.Packages.props`. Pass the materialized `source-mapping/pinned-tree` catalog in both modes.
- [x] [Review][Patch] v2 `test` starts the full environment before a guaranteed refusal (decision 2026-10-13: refuse before starting anything) [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/ModuleCommandExecutionService.cs:974-983] — Return HXR028 before `StartAsync`, so that no model build, preflight, run state or resources occur. Update `TestRefusalRetainsFailedCleanupAndRunIdentityAsync` to cover the early refusal.
- [x] [Review][Patch] The Builds packaged-tool CI gate fails on the stale v2 "unknown schema" fixture [references/Hexalith.Builds/test/fixtures/module/negative/unknown-schema.json:2] — The fixture still declares `hexalith.module-manifest.v2` and expects `HXM001`. It now dispatches to the v2 validator, which never emits `HXM001`. `Tools/test-g4-tool-package-contracts.ps1:1291-1296` (CI step `ci.yml:173`) compares the outcome, so the step fails. Move the fixture to an unsupported schema, as `ModuleCommandApplicationTests` already did.
- [x] [Review][Patch] The default file AppHost path has no Development-only guard [src/Hexalith.Platform.Composition/PlatformAppModel.cs:24] — The old default path composed nothing, and only Works refused non-Development hosts (`WorksPreviewModel.cs:38`). The declaration path forces `ASPNETCORE_ENVIRONMENT=Development` on every resource and binds the development-only literals. Refuse non-Development in `Compose(IDistributedApplicationBuilder)` with the existing Works wording.
- [x] [Review][Patch] A model-build failure surfaces as the generic HXR020 message, and its cause is lost [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionEngine.cs:121] — `runId` exists before `BuildModelAsync`, so its `InvalidOperationException` reaches the catch-all at `:259-269`. The result is "The run failed before every resource was healthy", located at `apphost`, even though nothing started. `PlatformManifestCommand.cs:72` also includes only stdout. Refuse with the model project path and bounded stdout and stderr, and write no run state.
- [x] [Review][Patch] The HXP020 preflight refusal is a raw, unbounded stack dump located at `platform` [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionEngine.cs:226] — `AppHostRunner` (`AppHostRunner.cs:42-47`) does not catch exceptions from `RunTopology.Compose`, so the model's source/field/reason message arrives wrapped in .NET's unhandled-exception text. Under `--validate-platform`, catch the model's refusal exceptions, print only the message, and exit non-zero. The engine should keep a bounded message.
- [x] [Review][Patch] The Builds↔Platform contract is matched by name and only pinned by a test that always skips in Builds CI [references/Hexalith.Builds/src/hosts/Hexalith.Builds.Module.AppHost/RunReadiness.cs:214] — `InvocationProbes` matches the type name `"PlatformServerAnnotation"` and reads `Binding`/`ReadinessEndpoint` by reflection with `!`; `RunTopology.cs:257` uses `GetMethod("ComposeRun")!`. After a rename, no annotations match, the probe list is empty, and readiness passes without any Dapr invocation. `PlatformPlanDelegatesToThePinnedModelAsync` (`WorkspaceAppHostTests.cs:100-158`) skips outside the Platform checkout. Add a Platform-side test that resolves the same names and signature. Refuse a v2 model in which no resource, including the gateway, carries the annotation.
- [x] [Review][Patch] The model assembly is loaded into the default load context without a dependency resolver [references/Hexalith.Builds/src/hosts/Hexalith.Builds.Module.AppHost/RunTopology.cs:255] — The model's dependencies resolve only because the Builds AppHost happens to reference the same packages. The next Platform.Composition dependency the AppHost lacks would fail every v2 run when that code is first compiled at run time, and only the gated smoke would show it. Add a `Resolving` fallback that probes the model directory.
- [x] [Review][Patch] EventStore domain routing and rate-limit names are bound to Memories' `access-telemetry-config` [src/Hexalith.Platform.Composition/Declarations/local-profile.json:47] — Story 1.5 records `EventStore:DomainServices:ConfigStoreName` as opt-in and null by default. Binding it makes `DomainServiceResolver` query Memories' telemetry configuration store on every non-wildcard resolution. `PlatformLocalProfile.cs:56-60` also maps EventStore's `rate-limit-configuration` role to `access-telemetry-config` instead of its existing literal `configstore`, which contradicts the rule against Dapr name rebinding until 1.7. Bind the null default, and map the role to `configstore`.
- [x] [Review][Patch] The v2 engine preflight refusal has no normally run test [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionEngine.cs:208-229] — Every v2 execution test replaces the engine with `PlatformStartOverride`. Add a `CompositionEngineTests` case with a stub AppHost that exits non-zero for `--validate-platform`. Assert HXP020, no state file and a removed workspace.
- [x] [Review][Patch] The file AppHost's configuration handling in `Compose(builder)` is untested [src/Hexalith.Platform.Composition/PlatformAppModel.cs:24-34] — Assert that `Platform:ActiveModule=eventstore` selects one server and that a mismatched `Platform:SourceMapping:Hash` refuses.
- [x] [Review][Patch] Registration of `PlatformDaprEndpointSubscriber` is untested [src/Hexalith.Platform.Composition/PlatformAppModel.cs:219] — The only test calls `Apply` directly on hand-made executables. Assert that `Compose` registers the subscriber, preferably by raising `BeforeStartEvent` on the toolkit's generated `-dapr-cli` resources.
- [x] [Review][Patch] The rendered Redis endpoints are not asserted [src/Hexalith.Platform.Composition/PlatformAppModel.cs:95-96] — Assert that the rendered `redisHost` in statestore/pubsub/telemetry-config is `127.0.0.1:{run port}` and that telemetry-state uses the vector port. Otherwise a dropped rewrite silently falls back to the shared `dapr init` Redis.
- [x] [Review][Patch] The snapshot provenance-hash refusal is untested [src/Hexalith.Platform.Composition/PlatformDeclarationSet.cs:48-51] — Change one byte of a copied `tenants.json` and assert the refusal with no resources added. Add a repository-mismatch case too.
- [x] [Review][Patch] Nothing prevents signed runs from registering the file-entry startup services [src/Hexalith.Platform.Composition/PlatformAppModel.cs:220-231] — Removing the `RunPlan is null` guard would start a second writer-protocol activation with a different marker, and EventStore answers that with 409. In the signed-composition test, assert that neither `PlatformCompositionWorkspace` nor `PlatformGatewayStartup` is registered.
- [x] [Review][Patch] The v1 invocation-probe assertion passes on an empty list [references/Hexalith.Builds/test/Hexalith.Builds.Module.Tests/Workspace/WorkspaceAppHostTests.cs:62] — `ShouldAllBe` holds for an empty sequence. Assert equality with `plan.Modules` as `(ModuleId, AppId, "/alive")`.
- [x] [Review][Patch] The per-run JwtBearer key override is not asserted [src/Hexalith.Platform.Composition/PlatformAppModel.cs:42-48] — Assert that every composed server's `Authentication__JwtBearer__SigningKey`, issuer and audience match the plan and `CompositionEnvironment`.
- [x] [Review][Patch] The package-mode signed path is untested [src/Hexalith.Platform.Composition/PlatformServerBindings.cs:91-97] — No test writes `catalog-versions.json`, refuses a mismatched mapping hash, or runs the package seed branch of `RunTopology.ComposePlatform` (`RunTopology.cs:248-253`). Add a package-mode `ComposeRun` test with a seeded snapshot and a hash-refusal case.
- [x] [Review][Patch] The mapping from Dapr capability to component name is not pinned [src/Hexalith.Platform.Composition/PlatformLocalProfile.cs:51-61] — The graph test compares the environment with `Bind`'s own output, so the check is circular. Assert the expected literal component name for each declared capability of the three owners.
- [x] [Review][Patch] `tenants/domain` keeps the static signing keys in signed runs [src/Hexalith.Platform.Composition/PlatformAppModel.cs:49-52] — `ComposeRun` replaces `EventStore:Authentication:SigningKey` and `Jwt:SigningKey` only for `tenants/api`. The domain bootstrap signs its EventStore token with `EventStore:Authentication:SigningKey` (`TenantBootstrapCredentialProvider.cs:119-133`). That bootstrap is off by default, but once enabled, the gateway rejects its tokens.
- [x] [Review][Patch] v2 readiness failures report the app ID `-` [references/Hexalith.Builds/src/hosts/Hexalith.Builds.Module.AppHost/RunReadiness.cs:229] — `AppId` searches `plan.Modules`, which is empty for v2. Resolve the app ID from the resource's `DaprSidecarOptions`, as `InvocationProbes` already does.
- [x] [Review][Patch] The file-entry documentation omits the selection keys and the Dapr prerequisite [docs/platform-apphost-form.md] — Document `Platform:ActiveModule`, `Platform:DeclarationPath`, `Platform:SourceMapping:Path`/`Hash` (or `HEXALITH_SOURCE_MAPPING_*`) and `Platform:EventStoreSeedProject`. Also state that the file entry uses the default `dapr init` placement and scheduler, while signed plans add run-scoped ones.
- [x] [Review][Defer] An explicit `down --run-id` reports success when the manifest changed after `run` [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/ModuleCommandExecutionService.cs:958-969] — deferred: pre-existing v1 semantics. v1 `down` (`:172-209`) looks up runs by manifest hash in the same way and reports HXI001 for an unmatched explicit ID while the run stays alive.
- [x] [Review][Defer] The Memories infrastructure images are unpinned (`latest`) [src/Hexalith.Platform.Composition/PlatformAppModel.cs:118-119] — deferred: pre-existing owner practice. The Memories AppHost uses the same untagged `redis/redis-stack` and `falkordb/falkordb` (`Program.cs:138,279`). Pinning needs Builds catalog entries.

**Rejected:**
- low — Multi-module v2 documents run the reference default: this input is rare, and E6 deliberately chose the reference default.
- low — The preflight repeats the full composition and runs registry probes one at a time: the cost falls only on package-mode startup, and a validate-only path adds a second composition mode.
- false — "Platform v2 requires a resolved source mapping" escapes as an unhandled exception: `ExecutePlatformAsync` always resolves a mapping for `run` and `test`.
- false — The local profile points at live external endpoints: `llm.tache.ai` and `auth.tache.ai` are Memories' own `appsettings.json` defaults.
- false — Component-path keys point at unrendered files: no EventStore, Tenants or Memories server reads those keys.
- low — The domain/technical list is hard-coded: declarations have no kind field, and the list matches the epic's technical modules.
- low — In package mode, task executables resolve against the wrong root, and module-level tasks attach to every server: this is latent while every owner task list is empty.
- low — The pin verifier omits the Docker, Redis and Keycloak pins, prints tracebacks, and has no automated drift test: the spec scopes the check to three pins, and the rest is ergonomics.
- false — The reference EventStore ACL does not match the topology: it is the owner example the spec requires, with allow-by-default.
- false — Secondary ports sit outside the signed plan: allocation excludes every persisted plan port (B2/E8), and the preflight's ports are never bound.
- low — Component rendering relies on string replacement that can silently no-op: the files are Platform-owned, and the rendered-endpoint assertion patch catches drift.
- low — The model relies on internal Aspire and Dapr toolkit behaviour: this is upgrade fragility, already covered by the live smokes and the subscriber-registration patch.
- low — A failed gateway cutover stops the file AppHost: the host logs the exception, and the existing bound applies.
- low — The local profile repeats module-wide inputs, including Memories JwtBearer, for every server: declaration inputs are module-level, and the extra keys are ignored.
- low — `Compose` blocks on async work: the AppHost builder phase is synchronous.
- low — `BuildModelAsync` uses `dotnet` from PATH, disables `NuGetAudit`, and writes `obj/` into the checkout: disabling `NuGetAudit` matches the verification commands, and the other two cases are rare.
- false — Domain command routing is hard-coded to Tenants: EventStore falls back to routing by convention (the app ID equals the domain), and enrollment wiring is Story 1.7/1.12, as with B3/E12.
- false — The file model adds an undeclared operator startup step with a 2-minute deadline: it reuses the existing Builds writer-protocol operation and bound.
- low — The gateway is enforced as at most one, not exactly one: every enrolled closure includes EventStore.
- false — Source mode requires all three owners as mapped source: the spec requires validating the complete set, and the Platform workspace maps all three.
- false — The Dapr control plane differs between the two entry points: this is by design, and the file-entry prerequisite goes into the documentation patch.
- false — The Works preview pins changed without a live check: the spec mandates catalog alignment, and the Works graph test passes.
- low — `EventStore__CommandGateway__BaseAddress` is inert: no current server reads it, and it may serve domain modules.
- low — HXP020 is shared with the manifest validator: the two uses differ in phase and category, and a new rule ID would add public surface.
- low — The `redis-stack.conf` mount is missing: a run-scoped store does not need the owner's persistence settings.

**Fourth-pass review (2026-10-13):** Scope is Platform `977f2e0..be29464` plus Builds `608c164..fe83f39` (rebased onto Builds main as `61f632e`, same content), 58 files. `_bmad-output`, submodule pointers and the three owner snapshots were excluded. The Blind Hunter, Edge Case Hunter, Verification Gap Reviewer and Acceptance Auditor all completed. Line references are to those commits; the later Timesheets work has moved some lines on `main`. Of 64 raw findings, 13 are patches, 5 are deferred (2 already in the ledger) and 38 are rejected.

- [x] [Review][Patch] The default file-entry Development guard uses the Works refusal text [src/Hexalith.Platform.Composition/PlatformAppModel.cs:28] — The declaration path is not Works, but a non-Development host is told "Works Dapr hosting is a development-only preview…", and `FileEntryRefusesNonDevelopmentBeforeComposing` locks that wording in. Use declaration-composition wording and assert it.
- [x] [Review][Patch] `--validate-platform` reports only three exception types [references/Hexalith.Builds/src/hosts/Hexalith.Builds.Module.AppHost/AppHostRunner.cs:45] — A `KeyNotFoundException` (provenance without the owner, `PlatformDeclarationSet.cs:43`), a `JsonException` (malformed `local-profile.json`, `PlatformLocalProfile.cs:19`) or a YAML/IO failure escapes as an unhandled crash. HXP020 then keeps only the 512-character stderr tail, so the cause is lost. Under the flag, catch every non-fatal exception, print its message and return 3.
- [x] [Review][Patch] Missing-file refusals omit the file path [src/Hexalith.Platform.Composition/PlatformAppModel.cs:88; references/Hexalith.Builds/src/hosts/Hexalith.Builds.Module.AppHost/RunTopology.cs:279] — `AppHostRunner` prints `exception.Message`, and both `FileNotFoundException`s carry the path only in `FileName`, so HXP020 says a component or the model is unavailable without naming it. Put the path in the message.
- [x] [Review][Patch] The model build permits MSBuild node reuse and the shared compiler [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/PlatformManifestCommand.cs:59-64] — The composed servers set `MSBUILDDISABLENODEREUSE` and `UseSharedCompilation=false`; `BuildModelAsync` sets neither, so a v2 start can attach to another session's MSBuild nodes and hang until its 5-minute bound under concurrent load. Add `-nodeReuse:false` and `-p:UseSharedCompilation=false`.
- [x] [Review][Patch] The documentation says `Platform:DeclarationPath` adds an active declaration [docs/platform-apphost-form.md:18] — `Compose(builder)` validates that file but selects it only when `Platform:ActiveModule` names it; otherwise the six-server reference environment runs. Correct the sentence.
- [x] [Review][Patch] Owner snapshot bytes depend on line-ending conversion [src/Hexalith.Platform.Composition/Declarations/memories.json:1; src/Hexalith.Platform.Composition/Declarations/provenance.json] — `memories.json` is committed with CRLF because Memories marks its manifest `eol=crlf`. Its provenance sha256 `9b2078…` is therefore not the hash of the owner blob at `867e09a3` (`30f97d…`, LF), and the second-pass "byte-identical" statement holds only for EventStore and Tenants. Platform has no `.gitattributes`, so an `autocrlf` checkout also changes the LF snapshots' hashes, and package mode refuses them as differing from provenance. Store the owner blob bytes, recompute the hash and mark `Declarations/*.json` as `-text`. (Found while preparing the review.)
- [x] [Review][Patch] The secret store comment names the wrong resource [DaprComponents/reference/secretstore.yaml:5-6] — It says the AppHost registers `memories-secretstore`; the Platform model registers `secretstore`.
- [x] [Review][Patch] The gateway and Memories sidecar tokens are never asserted [src/Hexalith.Platform.Composition/PlatformLocalProfile.cs:74-78; tests/Hexalith.Platform.Composition.Tests/PlatformAppModelTests.cs:165] — Only the Tenants runtime tokens are checked. The `-dapr-cli` test takes its `ShouldNotContainKey` branch when a binding lacks a token, so deleting the gateway or Memories mapping stays green while the app rejects its sidecar. Assert that `APP_API_TOKEN`/`DAPR_API_TOKEN` equal the app-side values for the gateway and each Memories server, and require them on the matching `-dapr-cli`.
- [x] [Review][Patch] The v2 invocation probes have no test that runs in Builds CI [references/Hexalith.Builds/src/hosts/Hexalith.Builds.Module.AppHost/RunReadiness.cs:205-232] — `PlatformPlanDelegatesToThePinnedModelAsync` skips without the Platform checkout and Debug model. A v2 branch that yields no probes would let readiness pass without any Dapr invocation. Add a self-contained test that uses a local `PlatformServerAnnotation` record; the match is by type name.
- [x] [Review][Patch] `AppHostRunner --validate-platform` is untested [references/Hexalith.Builds/src/hosts/Hexalith.Builds.Module.AppHost/AppHostRunner.cs:29,42-56] — The engine tests' fake AppHost ignores its arguments. Removing the early `return 0` would start the full run inside the preflight and refuse every v2 start at the 5-minute bound, with all tests green. Cover exit 3 plus the message for a refusing model, and exit 0 with no resources for a valid one.
- [x] [Review][Patch] Source-mode catalog materialization is untested [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Workspace/CatalogVersionMaterializer.cs:29-30] — Every `CatalogVersionTests` case uses package mode, and the engine tests override `BuildModelAsync`. Restoring the old package-only guard would break every source v2 start with no non-live failure. Add source-mode cases with and without `CatalogCommit`.
- [x] [Review][Patch] The file entry's default mapping resolution is covered only by the gated live smoke [src/Hexalith.Platform.Composition/PlatformAppModel.cs:32-37] — Every non-live test sets `Platform:SourceMapping:Path` or refuses first. Compose through the entry with no mapping settings and the `HEXALITH_SOURCE_MAPPING_*` variables cleared, and assert the six servers. `ComposeEntry`, now on `main`, makes the dispatch testable.
- [x] [Review][Patch] The Memories owner-option check is skipped in the documented test run [tests/Hexalith.Platform.Composition.Tests/OwnerOptionBindingTests.cs:20] — It needs a prebuilt Memories server DLL that neither the test project nor the documented commands build, so an invalid Memories profile value appears only in the live smoke. Build or reference the Memories option assemblies, as the EventStore check already does.
- [x] [Review][Defer] The writer-protocol cutover bound includes cold builds, and its timeout stops the file AppHost [src/Hexalith.Platform.Composition/PlatformGatewayStartup.cs:12] — deferred: deadline policy belongs to Story 1.8. The 2-minute bound starts before endpoint allocation and before the gateway's Debug `dotnet run` build. In the file entry, the `TimeoutException` faults a `BackgroundService`, whose default is `StopHost`; the signed runner reports HXR027 under the same pre-existing bound.
- [x] [Review][Defer] `main` fails the pin check: `apphost.cs` selects `Aspire.AppHost.Sdk` 13.6.0, while the Builds catalog selects 13.6.1 [apphost.cs:2] — deferred: introduced after this story by the Builds bump to `e3be1d4`. `eng/verify-platform-pins.py` exits 1 on `main`, and Platform has no CI that runs the check. Realign the file-entry pins in a separate change.
- [x] [Review][Defer] Package-mode container servers may not reach their host-run sidecars [src/Hexalith.Platform.Composition/PlatformAppModel.cs:174,236] — deferred, unverified (medium if true): only project resources get explicit `DAPR_HTTP_ENDPOINT`/`DAPR_GRPC_ENDPOINT`, and the container HTTP port is fixed at 8080. Package mode refuses until the owners release v2 declarations; a live package-mode run will settle it.
- [x] [Review][Defer] An explicit `down --run-id` reports success after a manifest edit [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/ModuleCommandExecutionService.cs:958-969] — deferred: already in the ledger (R3-E1).
- [x] [Review][Defer] The Memories infrastructure images are unpinned [src/Hexalith.Platform.Composition/PlatformAppModel.cs:143-144] — deferred: already in the ledger.

**Fourth-pass rejected:**
- false — R4-B2 Only the reference owners compose through the entry points, and domain wiring is hard-coded: unbound servers refuse by identity, which is the required missing-input behavior. Parties adoption is Story 1.12 (as B3/E12).
- low — R4-B3 Multi-module documents use the reference default: E6 chose this deliberately, and the input is rare.
- low — R4-B4 Channel tokens are per module, not per server: declaration inputs are module-level, and the 2026-10-13 decision generates one value per declared input. Splitting them needs per-key sharing rules.
- low — R4-B7 Only the selected declaration is hash-checked: dependency manifests, the profile and components are not covered by the signed manifest hash in v1 either. The window is seconds, and pinning them adds plan fields.
- false — R4-B10 Component rendering can silently no-op: the tests render the actual Platform files and assert the Redis endpoints and the parsed `secretsFile`, so drift fails a test.
- low — R4-B12 Secrets remain in temp after a crash: the directory and file are user-private, the keys are per-run, and a sweep adds startup work.
- low — R4-B14 Unknown configuration overrides are ignored: overrides come only from code, and the extra Memories `ValidAudiences` key is harmless because Memories validates `Audience`.
- low — R4-B16 The pin verifier has gaps: the spec scopes the check to three pins (second pass). The actual drift is deferred above.
- false — R4-B17 The local profile uses external embedding endpoints: these are Memories' own defaults (second pass).
- false — R4-B18 There is no Dapr control-plane preflight: by design, and documented (second pass).
- false — R4-A1 Package mode always refuses: the 2026-10-13 decision requires refusal until the owners release v2 declarations.
- low — R4-A3 Release commits are coded in Platform: the catalog holds versions, not commits, and a version bump refuses loudly until Platform updates its snapshots, which it must do anyway.
- low — R4-A4 The signed-plan hash covers one declaration: same as R4-B7.
- low — R4-A5 Source-mode catalog materialization also runs for v1: v1 source builds do not consume the snapshot (the catalog targets are package-only). The only new failure is a pin missing from the local Builds checkout, which fails by path.
- low — R4-A8 File-entry package mode reads the checked-out catalog: package mode refuses today, and the checked-out catalog is the pinned submodule.
- low — R4-A9 Generated secrets are per module: same as R4-B4.
- low — R4-A10 Signed-key overrides cover only six servers: no other composed server declares those keys (Timesheets binds its own contract), and generalizing needs the selection before `Prepare`.
- false — R4-E1 Redis host replacement can no-op: same as R4-B10.
- false — R4-E2 Secret store path replacement can no-op: same as R4-B10.
- low — R4-E3 A selection without EventStore leaves state/pubsub unreferenced: every owner closure includes EventStore, and only the validator fixture reaches this case.
- false — R4-E4 Component scopes omit `tenants-api` and the Memories clock/telemetry: they match the owners' own component scopes, and those app IDs do not use those components.
- low — R4-E7 Secrets remain in temp: same as R4-B12.
- low — R4-E8 Concurrent file-entry hosts share placement, scheduler and name resolution: run-scoped local resources are Epic 2.
- low — R4-E9 `Repository` capitalizes multi-word module IDs wrongly: those modules are not enrolled, the mapping lookup is case-insensitive, and the remaining uses refuse loudly.
- false — R4-E10 Non-reference projects are unavailable: same as R4-B2.
- low — R4-E11 Signing keys cover only the reference servers: same as R4-A10.
- low — R4-E12 The technical-module list is hard-coded: declarations have no kind field (second pass).
- low — R4-E13 Multi-module documents use the reference default: same as R4-B3.
- false — R4-E14 Optional servers block `WaitFor`: every owner server is `required: true`.
- false — R4-E15 Empty dynamic secrets pass through: `Clock:SourceAuthenticationTokens` is the only `dynamic-secret` input, and it is mapped and checked.
- low — R4-E16 Non-object `Clock:Sources` items escape unscoped: the profile is Platform-owned, and the guard adds a branch for an input nothing shown produces.
- false — R4-E17 Gateway registration key casing: the owner settings use `AppId`, which matches the parser.
- low — R4-E20 Unpinned plan inputs: same as R4-B7.
- low — R4-E21 The model build shares `obj/`: rejected in the second pass; node reuse is patched above.
- low — R4-E23 Pin verifier gaps: same as R4-B16.
- low — R4-E24 Source materialization runs for v1: same as R4-A5.
- false — R4-E25 The first Builds commit says v2 skips invocation checks: later commits in the reviewed range add the probes, and commit history is not edited.
- false — R4-E26 `IsV2` could be mistaken for validation: `PlatformDeclarationSet.Load` validates every declaration through `PlatformManifestValidator` afterwards.

**Sixth-pass review (2026-10-14):** Scope is the unreviewed correction round only: Platform `2594b89..aa2a781` plus Builds `9b44fed..9f0121c`, 22 files and 885 diff lines. `_bmad-output`, the submodule pointer and `memories.json` were excluded. `memories.json` is a CRLF-to-LF byte change, and all three snapshots were checked against `git cat-file <commit>:module/hexalith.module-manifest.v2.json` and `provenance.json`; all match. The Blind Hunter, Edge Case Hunter, Verification Gap Reviewer and Acceptance Auditor all completed. Of 43 raw findings, 14 group into 5 patches. One finding is newly deferred, one is a carried deferral and 27 are rejected.

- [x] [Review][Patch] The sidecar token test no longer checks that tokens stay server-scoped [tests/Hexalith.Platform.Composition.Tests/PlatformAppModelTests.cs:204] — The rewrite of `ActualDaprCliListenersAndTokensRemainServerScopedAsync` dropped the `else environment.ShouldNotContainKey(token)` branch. Now only positive values are asserted. Suppose `PlatformDaprEndpointSubscriber.Apply` gave each sidecar the union of its module's tokens: `tenants-api` would receive `APP_API_TOKEN` and `tenants` would receive `DAPR_API_TOKEN`, and the test would stay green. The pinned Dapr toolkit sets neither token, so the negative checks still hold when every callback runs. Restore `ShouldNotContainKey` for each token that is absent from the server's binding environment. (R6-B1, R6-A2, R6-V2, R6-E7)
- [x] [Review][Patch] The missing-shared-component test fails in the per-server profile check, before the shared check it targets [tests/Hexalith.Platform.Composition.Tests/PlatformFourthReviewTests.cs:41] — The test copies only `accesscontrol.eventstore.yaml`. `Compose` → `Prepare` → `PlatformLocalProfile.Bind` maps `EventStore:StateStoreComponentPath` to `statestore.yaml` and throws first, so the changed message at `PlatformAppModel.cs:113` is never reached. Copy every profile-bound file (`accesscontrol.eventstore.yaml`, `statestore.yaml`, `pubsub.yaml`), omit only the shared-only `configstore.yaml`, and assert its path with no resources added. (R6-B3, R6-V1, R6-E13)
- [x] [Review][Patch] The owner-option test's cleanup assertion in `finally` can hide the real failure [tests/Hexalith.Platform.Composition.Tests/OwnerOptionBindingTests.cs:63] — `(await CompositionWorkspace.TryDeleteAsync(...)).ShouldBeTrue()` runs in `finally`, so a failed delete replaces any earlier build or validation failure. On Windows, assemblies loaded into the collectible context stay mapped until a GC after `Unload()`, so the delete fails even when the test passes. Best-effort the cleanup instead of asserting it in `finally`, and collect after `Unload()`. (R6-B9, R6-A4, R6-V5, R6-E11)
- [x] [Review][Patch] The fixed-listener assertions pass when no port is set [tests/Hexalith.Platform.Composition.Tests/PlatformAppModelTests.cs:197] — `expected` is the `int?` `DaprHttpPort`/`DaprGrpcPort`/`MetricsPort`. If the model stopped writing those ports, `endpoint.Port`, `TargetPort` and `expected` would all be `null` and the test would pass. Assert that `expected` is not null. (R6-B2)
- [x] [Review][Patch] The file-entry documentation omits that `Platform:DeclarationPath` also chooses the mapping root [docs/platform-apphost-form.md:18] — With no mapping path or `HEXALITH_SOURCE_MAPPING_PATH`, `Compose(builder)` (`PlatformAppModel.cs:53-55`) resolves the source mapping from `Platform:DeclarationPath`. A declaration from a workspace that does not map EventStore, Tenants and Memories therefore refuses the reference default by identity, contrary to "the six-server reference environment still runs". State that the mapping is resolved from that declaration's workspace when none is supplied. (R6-B13, R6-E17)
- [x] [Review][Defer] Timesheets deployment hash-bound files lack `-text` [eng/timesheets-deployment/plan.json:52] — deferred: pre-existing in later Timesheets enrollment work (`ce6f2d3`), not this story. `prepare.py` hashes the working-tree bytes of the candidate manifest and of itself, so an `autocrlf` checkout changes those hashes, as it did for the declaration snapshots. (R6-B11)
- [x] [Review][Defer] `apphost.cs` SDK 13.6.0 still differs from the catalog's 13.6.1 [apphost.cs:2] — deferred: carried; already in the ledger (fourth pass, R5-E6). No new ledger entry. (R6-A5)

**Sixth-pass rejected:**
- low — R6-B4 The `--validate-platform` catch prints only the message, and its stack overflow and access violation exclusions are dead code: printing only the message is what the fourth-pass decision specified, and the runner tests assert that exact output. Neither excluded exception can be caught on .NET, so the exclusions change nothing.
- low — R6-B5 The new outer catch around plan loading and the signing key has no test: a plan-load failure in preflight follows a plan the engine has just written, and the test would need to swap the plan-path environment variable. The compose-failure branch is covered.
- low — R6-B6 `IsV2` allocates 1 MiB on every call and repeats the loader's size constant: it runs once per command, and the three 1 MiB limits agree today.
- low — R6-B7 Oversized, non-seekable or UTF-16 v2 documents reach the v1 loader: the oversized case still refuses with the same 1 MiB reason, only as HXM013 instead of HXP013. A FIFO already failed before this change (a second open blocked). Routing these to the v2 validator would need a streaming schema sniff.
- low — R6-B8 No test pins `-nodeReuse:false` and `-p:UseSharedCompilation=false` in the model build: the argument list is local to `BuildModelAsync`, so a test would need a new seam.
- low — R6-B10 The ordinary suite builds Memories in place, restores packages, and bounds the build at 5 minutes: source-mode composition already builds owner projects in place, and restore is ordinary build behavior. Whether a cold `-m:1` build exceeds 5 minutes was not checked; if it does, only a first run fails, so this would be low. The warm suite took 48 s.
- low — R6-B12 No test compares snapshot bytes with the owner Git blob: drift produces a loud package-mode refusal, not wrong behavior, and snapshots change only when owners release v2. A Git-backed test needs skip logic for missing commits.
- low — R6-B14 One collection serializes the whole partial class, and `PlatformFourthReviewTests.cs` is named after a review round: tests inside one class already run sequentially, so the only cost is no overlap with other classes. The name has no named harm.
- low — R6-B15 The invocation-probe test binds a fixed plan port: this is the class's existing pattern, and it fails only when that exact loopback port is already in use.
- low — R6-A1 Oversized v2 now refuses as HXM013: same as R6-B7.
- false — R6-A3 The runner tests use stub composers: the patch's risk was that removing the early `return 0` would start the run inside preflight. `PreflightStartTrap` covers that branch, and the outer catch is R6-B5.
- low — R6-A6 The spec says `done` while sprint status says `review`: this review's status sync resolves it, and the fix would edit the spec under review.
- low — R6-V3 The outer runner catch has no test: same as R6-B5.
- low — R6-V4 Snapshot hash is not tied to the owner blob: same as R6-B12.
- false — R6-E1 Unicode whitespace before `[` refuses a literal value: the refusal is loud and scoped, and no Platform-owned or code-supplied value starts with such whitespace.
- low — R6-E2 A whitespace-prefixed empty structure emits no key: same disposition as the carried R5-B9 rejection.
- low — R6-E3 A null profile value is no longer a `NullReferenceException`: `local-profile.json` contains no null values, and overrides come only from code.
- false — R6-E4 A symlink into the owner's own nested `references/<Other>` passes containment: nested owner references are uninitialized by design (all are empty directories here), so `TryResolveExistingFile` fails.
- low — R6-E5 A non-seekable v2 path crashes the v1 loader: same as R6-B7.
- low — R6-E6 UTF-16 v2 documents get a v1 schema diagnostic: same as R6-B7.
- low — R6-E8 A cold Memories build can exceed 5 minutes: same as R6-B10.
- false — R6-E9 `dotnet` might fail to start with an empty diagnostic: the verified ordinary suite ran this build through the same process environment.
- low — R6-E10 64 KiB output capture can cut off compiler errors: this affects only failure diagnostics, and the build can be rerun directly.
- low — R6-E12 The file-entry test leaks its temp workspace if an assertion fails: same disposition as the carried R4-B12 rejection.
- low — R6-E14 Creating symbolic links needs privilege on Windows: no Windows test run is maintained, and a skip guard adds a branch.
- low — R6-E15 Fixed listener port: same as R6-B15.
- low — R6-E16 Existing `autocrlf` clones keep CRLF snapshots until checkout: package mode refuses until owners release v2 declarations, and no Windows clone is in use.

**Sixth-pass patch resolution (2026-10-14):** All five patch findings are implemented. The real Dapr lifecycle test asserts that each sidecar omits tokens absent from its own binding and that every expected HTTP, gRPC and metrics listener port is assigned. The missing-component fixture includes every EventStore profile-bound file and omits only `configstore.yaml`, so it reaches the shared-component refusal and checks its message, path and empty resource graph. The owner-option test collects after unloading its assembly context and treats deletion as best effort, preserving the original build or validation failure. File-entry documentation explains that an unsupplied mapping is resolved from the declaration's workspace and that missing reference owners refuse by identity. Recorded deferrals and frozen intent are unchanged.

### Review Findings — code review 2026-10-14 (chunk 1 of 2: apphost.cs, docs, src/Hexalith.Platform.Composition)

- [x] [Review][Decision] Package mode can never compose: `ReleaseSnapshotHashes` defaults to empty and `PlatformDeclarationSet.Load` refuses every package-mode load, while the frozen decision says "Keep full source and package scope" [PlatformCompositionOptions.cs, PlatformDeclarationSet.cs] — medium. Accept as intentional (docs: "refuses until the owners release matching declarations") or require a populated snapshot path now. **Resolved 2026-10-14: accepted as intentional** (refusal-tested; enables when owners release v2 declarations and snapshot hashes are populated; trigger recorded in deferred-work.md).
- [x] [Review][Patch] No test exercises `eng/verify-platform-pins.py` (drift, match, conditional Dapr override, missing-pin branch); add a `test_*.py` beside it like other `eng/*` scripts [eng/verify-platform-pins.py]
- [x] [Review][Patch] Gateway `wildcard_tenants_v1` registration env vars (five keys) are not asserted when tenants is selected/absent; add to the reference-composition test [PlatformAppModel.cs:240-245]
- [x] [Review][Defer] `apphost.cs` SDK 13.6.0 differs from catalog 13.6.1; the pin gate exits 1 [apphost.cs:2] — deferred: carried R5-E6/R7-B3, separate alignment decision.
- [x] [Review][Defer] Memories vector/graph containers use unpinned `latest` tags [PlatformAppModel.cs] — deferred: carried; not catalog-versioned.
- [x] [Review][Defer] Timesheets opt-in composition paths (ComposeEntry, registrations, declaration append) sit inside this file's diff [PlatformAppModel.cs, PlatformDeclarationSet.cs] — deferred: delivered by separate Timesheets specs, not by story 1.6's change.
- [x] [Review][Defer] Non-tenants sidecars get `Config = RunPlan?.DaprConfigPath`, null in local (non-run) mode [PlatformAppModel.cs:269] — deferred: unverified medium; settle by checking whether Memories/Timesheets need an access-control config without a run plan.
- [x] [Review][Defer] Run configuration signing-key loop uses a literal six-server list, so an extra selected server gets no plan key [PlatformAppModel.cs:67-81] — deferred: low, only reachable with Timesheets in a run.

#### Rejected (chunk 1)

- Blind Hunter SDK/pin duplicates, `latest` images, doc gaps, dense methods, sync-over-async, temp-dir cleanup, hard-coded port/field naming: low, no named harm or fix is not a direct correction.
- Edge Case Hunter malformed owner JSON/YAML shapes (appsettings comments, non-string AppId, scalar scopes, missing spec.nameResolution, missing local profile, clock source shape, duplicate mapping entries, absolute/`..` task executables, empty catalog version): fail loudly on owner-controlled input; low.
- `Platform:Timesheets:Enabled` non-boolean throws: loud failure on bad config; low.
- Mapping hash without path ignored / default declaration path missing: loud downstream failure; low.
- `UsesSharedComponent` KeyNotFound, gateway SigningKey lookup, Dapr subscriber lookups, `Directory.Build.targets` glob: environment is bound for every declared key before use; unverified-low.
- Gateway zero-count: false — domain and default selections always include eventstore.
- Tenants forcing Memories under `ActiveModule=tenants`: matches the declared dependency (Tenants closure); low.
- Task metadata not scoped per server, `PlatformGatewayStartup` unbounded poll, `.gitattributes`/CRLF in pin script, secrets.json chmod window, Redis port string replace, non-Development default host now throws: low, negligible in everyday use.

> Chunk 2 of 2 (tests, `Declarations/*.json`, `DaprComponents/reference/*`) was not reviewed in this run; follow up with a second run.

### Review Findings — code review 2026-10-14 (full range 977f2e0..HEAD: src + tests/Hexalith.Platform.Composition*)

- [x] [Review][Patch] Run-scoped container labels/names (`ContainerRunLabel`, `redis` `RedisContainerName`) are not asserted by any default test; only the skipped live smoke catches leaked containers [PlatformAppModel.cs, tests/PlatformAppModelReviewTests.cs]
- [x] [Review][Patch] Cross-server wiring unasserted: tenants `wildcard_tenants_v1` registration env on the gateway, `EventStore__CommandGateway__BaseAddress` on non-gateway servers, and `WaitAnnotation` per declared dependency edge [PlatformAppModel.cs, tests/PlatformAppModelReviewTests.cs]
- [x] [Review][Defer] Package mode cannot compose by default (`ReleaseSnapshotHashes` empty; provenance commits differ from `ReleaseCommits`) — deferred: intentional, already in deferred-work.md ("Enable package-mode composition when owners release v2 declarations")
- [x] [Review][Defer] Memories `redis-stack`/`falkordb` use `latest`; Timesheets composed in Platform model beyond story scope; signing-key override covers a literal list of six servers (no Timesheets) — deferred: already in deferred-work.md

#### Rejected (full range)
- Gateway "exactly one" enforced as "at most one": low; every enrolled closure includes EventStore (previously rejected).
- Task executable absolute/`..` path, missing-key `KeyNotFoundException`/`Single()` without located diagnostics, malformed provenance/profile/snapshot, duplicate resourceId/appId, non-numeric AllowedCallers suffix: low; inputs are in-repo trusted declarations and the code fails loudly.
- Catalog snapshot missing falls back to live catalog: low; only reaches package-mode image versions, which refuse today.
- `PlatformGatewayStartup` unbounded poll, secrets.json chmod window, Redis string replace without check, Development guard only on one overload, Dapr subscriber `Single`/null port, double `BeforeStartEvent`, `.GetAwaiter().GetResult()` (no sync context in AppHost), `GetValue<bool>` on malformed Timesheets flag, Works dev key outside run mode: low/false, negligible in everyday use.

## Implementation Notes

- The file `#:project` requires `IsAspireProjectResource=false` and `ReferenceOutputAssembly=true`; Platform's `Directory.Build.targets` supplies that library metadata without changing the file entry form.
- Source smoke exposed the Web SDK's automatically generated `GlobalPropertiesToRemove=;WebPublishProfileFile`. The Builds mapping guard permits only this harmless publish-profile removal; configuration and mixed property removals remain refused and have regression coverage. Tenants also supplies a source `AdditionalProperties=Version=...` assignment; only a single Version equal to the target central `PackageVersion` is permitted, with drift and mixed-configuration regression coverage.
- Memories' existing `CheckSubmodules` guard is supplied its `RequiredRootSubmodule.ResolvedRoot` from the one mapping, including the active Platform identity; no owner AppHost/build files or nested checkouts are changed.
- Package image preflight found `registry.hexalith.com/tenants-api:5.8.0` unavailable (`no such manifest`). The other five reference executable inputs are present; no image fallback is permitted.
- Live source verification required applying allocated listener ports and channel tokens to the actual generated Dapr CLI resources. The shared model owns this setup for both entry points; the declaration's Aspire `/ready` probe remains authoritative. Dapr application health does not probe `/ready`, which otherwise cycles with Memories' sidecar readiness check.
- A fresh local Redis store requires EventStore's existing writer-protocol operator activation. Its bounded implementation is shared in Builds.Tooling: the file model starts it concurrently before DCP startup, resolves the allocated runtime model endpoint, and signed Builds plans retain the existing runner operation. The paths are exclusive, and regression tests cover delayed endpoint allocation and refusal while another dependency is unhealthy. No deadline policy or owner AppHost changes were made.
- The explicit local profile supplies the owner's numeric/time and embedding-provider defaults. Tests bind the actual EventStore and mapped Memories option types, including the provider validation which rejects an empty Google API URL. Gateway settings are rendered in a composition-owned content root with registrations restricted to selected app IDs, preserving owner files.

## Spec Change Log

## Review Triage Log

**Seventh-pass build review (2026-10-14):** All three independent review layers completed against the preserved baseline diff. Findings below were classified individually before grouping. The diff also contains later Timesheets/upgrade work and an unfinished retirement preparer written by another concurrent workflow; those are separate from Story 1.6.

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| R7-B1 | medium | patch | The supported two-server technical fixture declares pubsub and selects no EventStore. `Attach` registers shared references only when the gateway exists, so the configured component is missing. Register the existing literal components independently for this demonstrated gateway-free path and assert the references. |
| R7-B2 | medium | patch | The domain fixture declares pubsub under `parties-api`; the copied YAML scopes omit it. Unlike the earlier owner-only scope claim, this selected additional consumer demonstrably needs the component. Extend rendered scopes for declared selected consumers while preserving literal names and owner files. |
| R7-B3 | medium | defer | carried R5-E6: file SDK 13.6.0 still differs from catalog 13.6.1. The verifier correctly refuses; the separately recorded alignment decision remains unchanged. |
| R7-B4 | medium | defer | carried R5-E4: Memories infrastructure still uses the owner's existing latest tags and has no catalog entries. The existing image-pinning deferral applies. |
| R7-B5 | medium | defer | carried R5-E3: the existing writer-protocol bound includes endpoint allocation/cold compilation and can stop the file host. Deadline policy remains Story 1.8. |
| R7-B6 | medium | patch | `Clock:Sources` is flattened before `MapClockTokens`, whose final environment-presence check accepts an inline AuthenticationToken even when the separate token map omits that source ID. Check coverage against the token map itself using the existing source-ID matching contract. |
| R7-B7 | low | reject | carried R5-E5: non-object Clock items or non-string IDs lose scoped diagnostics, but neither the Platform-owned profile nor current production callers supplies those shapes. The previously rejected rare-input guards are unchanged. |
| R7-B8 | false | reject | The companion retirement test appeared in the shared workspace after the review diff was staged. Both preparer and test are currently present as external untracked work and will be included when the diff is restaged; no missing source remains in the current preparer inputs. Neither file is a Story 1.6 change. |
| R7-B9 | medium | defer | The external retirement preparer creates the final attempt directory, verifies the archive, then writes attempt.json with preparationComplete=true before the remaining records and checksums. A later write failure can leave a partial attempt and prevent reusing its ID. This belongs to the concurrent Story 4.27 preparation work. |
| R7-B10 | medium | defer | The separate Kubernetes-upgrade preparer assigns identical health/storage filenames to both hop records, so retained second-hop evidence can replace first-hop evidence. This is pre-existing upgrade work, not declaration composition. |
| R7-B11 | low | defer | carried R5-B10: Timesheets preparation still claims no Development binding despite later host-binding work. The existing documentation deferral applies. |
| R7-E1 | medium | patch | The additional domain app-ID pubsub case is reachable through the existing explicit fixture bindings, and its rendered component scope excludes that app ID. Preserve names and include declared selected consumers. |
| R7-E2 | medium | patch | The gateway-free technical fixture declares pubsub, but both registration and attachment depend on an EventStore gateway. The minimum closure must receive its declared shared components without inventing that gateway. |
| R7-E3 | medium | defer | carried R5-E3: same existing cold-start writer-protocol deadline issue; Story 1.8 owns the policy and the prior deferral stands. |
| R7-E4 | medium | defer | carried R5-E6: same file-entry SDK drift and existing separate alignment decision. |
| R7-E5 | medium | defer | The external retirement preparer's os.walk has no onerror callback; an inaccessible nested metadata subtree can be omitted from a complete-looking audit. This belongs to concurrent retirement preparation, not Story 1.6. |
| R7-V1 | medium | patch | Pre-verified regression gap: current Clock tests cover unknown/missing IDs but not present empty/whitespace tokens. Exercise Compose with those values and assert scoped refusal before resources. |
| R7-V2 | medium | patch | Verified Other finding: the existing technical two-server test declares pubsub yet checks only ports/counts. The gateway-dependent registration/attachment leaves both sidecars without their configured component. |

Shared-root groups after individual classification: R7-B1/R7-E2/R7-V2 (gateway-dependent shared-component registration); R7-B2/R7-E1 (additional declared consumers absent from scopes). R7-B6 and R7-V1 have distinct causes and remain separate patch entries. Carried findings keep their existing routes without another patch or ledger entry. Only the three newly identified external upgrade/retirement defects are appended to deferred work. These fixes preserve frozen intent and use existing internal component and token contracts.

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| R7-P1 | high | patch | Parent inspection of the first scope patch showed that module-level reference metadata would add Memories telemetry to statestore while it already loads access-telemetry-store. Both are actor stores, and the owner examples intentionally keep those reference scopes separate. Preserve the existing reference module/server bindings when extending scopes, and assert the telemetry actor-store scope explicitly. |

R7-P1 is a correction to the R7-B2/R7-E1 patch, using the existing reference binding identities; it adds no public contract or owner-file edits.

**Seventh-pass patch resolution (2026-10-14):** All patch entries are resolved. Gateway-free technical servers register and reference their declared shared components; the pubsub-only fixture needs neither EventStore nor a statestore file. Rendered scopes admit additional declared domain/technical consumers while retaining the reference module/server scope bindings, including Memories telemetry's separate actor store. Clock completeness checks the separate token map, and the existing caller test now covers inline-only, missing, unknown, empty and whitespace credentials with scoped atomic refusal. The five sixth-pass corrections remain intact. Three external upgrade/retirement findings were appended to deferred work; carried deferrals were not duplicated.

**Resumed build review (2026-10-14):** Blind Hunter, Edge Case Hunter and Verification Gap Reviewer all completed against the preserved Platform and Builds baseline diff. Each finding is classified before grouping; carried findings retain their prior disposition and are not patched or deferred again.

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| R5-B1 | false | reject | Carried R4-B2/R4-E14: unenrolled module/server bindings refuse by identity before resources; enrolled owner bindings and explicit library fixture bindings work. Additional owner adoption remains separate enrollment work. |
| R5-B2 | low | reject | Carried R4-E12: the whitelist matches enrolled technical owners, declarations have no kind field, and further owners cannot run until enrolled. Adding classification surface has no current consumer. |
| R5-B3 | maybe-false | defer | Carried fourth-pass package-container reachability finding, medium if true: package startup is already unqualified and refuses absent released v2 snapshots. A real released package run must settle container-to-sidecar connectivity. |
| R5-B4 | false | reject | The claimed dashboard exposure does not follow from plain environment strings. Aspire environment snapshots have no per-value sensitivity field; the installed dashboard EnvironmentVariableViewModel marks every environment value sensitive and masked by default. Secret parameter metadata controls parameter properties, not an exemption from environment masking. |
| R5-B5 | medium | patch | IsV2 calls ReadAllText before either manifest loader's existing 1 MiB bound. A large file is therefore read and parsed without the command's documented bound. Bound the schema read and retain normal manifest refusal. |
| R5-B6 | medium | defer | Remote verification accepts a nonpositive attempt count and its loop never executes. This came from the later Builds release tooling changes (01dfb16), outside this story's implementation; positive retry validation belongs to that tool. |
| R5-B7 | medium | patch | Reference projects use containment across all mapped owners, while Timesheets already restricts the view to its own owner. A source project symlink into another mapped owner can pass. Reuse the existing owner-specific containment check for every source server. |
| R5-B8 | low | patch | A whitespace-prefixed JSON array/object bypasses structured flattening. JsonDocument already accepts that whitespace; inspect the first non-whitespace character while keeping opaque secrets intact. |
| R5-B9 | low | reject | Empty structured values yield no environment entries and cannot clear an inherited configuration subtree. Neither production entry point offers this override request, and current bound structured defaults do not require clearing. A clearing protocol or refusal adds branches for a rare library-only request. |
| R5-B10 | low | defer | Timesheets prepare.py and its retained plan still describe no Development binding, although subsequent host-binding work added one. This is a pre-existing documentation inconsistency in later Timesheets enrollment work (ce6f2d3), separate from the resumed story corrections. |
| R5-E1 | medium | defer | Same independently verified nonpositive publication-verification attempt defect as R5-B6; later release tooling, not this story. |
| R5-E2 | medium | defer | Carried R3-E1: explicit down still filters by current manifest hash and can leave the named changed-manifest run alive; the previously recorded v1 semantics and disposition apply. |
| R5-E3 | medium | defer | Carried fourth-pass writer-protocol deadline finding: the existing two-minute operation can fault a BackgroundService during cold startup. Deadline policy remains Story 1.8. |
| R5-E4 | medium | defer | Carried fourth-pass unpinned Memories infrastructure finding: latest images match existing owner practice; catalog pinning remains recorded deferred work. |
| R5-E5 | low | reject | Carried R4-E16/R4-E17: malformed Clock source item/ID types lose scope, but the Platform-owned profile and current production callers do not produce those shapes. Additional guards remain the prior rare-input rejection. |
| R5-E6 | medium | defer | Carried fourth-pass post-story SDK drift: current file SDK 13.6.0 differs from catalog 13.6.1. The verifier correctly refuses; alignment remains the separately recorded change. |
| R5-V1 | medium | patch | Pre-verified gap: ordinary tests register the subscriber and call Apply on fabricated CLI resources, bypassing SubscribeAsync and real toolkit generation. Exercise the registered lifecycle subscription and assert its generated CLI listeners and tokens. |

Shared-root grouping after individual verdicts: R5-B6/R5-E1 form one later release-tooling entry. All other new survivors have distinct causes. Patch R5-B5, R5-B7, R5-B8 and R5-V1 using existing internal contracts; append only the two newly identified pre-existing deferred entries. No frozen intent change is needed.


**Resumed review patch resolution (2026-10-14):** R5-B5 uses a bounded UTF-8 schema read (with BOM support) and preserves the ordinary oversized manifest diagnostic; exact-limit and over-limit command tests pass. R5-B7 reuses owner-only physical containment for every source server; cross-owner symlink cases for EventStore, Tenants and Memories refuse atomically. R5-B8 accepts leading JSON whitespace without changing opaque secrets. R5-V1 now composes the real model, resolves the registered toolkit and Platform subscribers, calls SubscribeAsync and publishes BeforeStartEvent; the toolkit generates the six CLI resources and the test asserts actual listener ports and gateway, Tenants and Memories tokens without starting external resources. All four patch routes are resolved.

**Third-pass review (2026-10-13):** The combined baseline diff was reviewed by the Blind Hunter, Edge Case Hunter and Verification Gap Reviewer. The verdicts below precede grouping; R3 identifiers are unique to this pass.

| Finding | Verdict | Route | Verified evidence |
|---|---|---|---|
| R3-B1 | medium | patch | `Compose` checks and registers Memories and Tenants component files even when only EventStore is selected. Removing an unrelated file prevents a valid technical closure from composing. |
| R3-B2 | medium | patch | The owner rate-limit configuration names `configstore`, and its sync reads that literal, but the model registers no component under that name. |
| R3-B3 | medium | patch | The v2 validator permits workflow, binding and lock capabilities; `Bind` maps all unrecognized kinds to `statestore`, yielding a misleading runtime name. |
| R3-B4 | medium | patch | A supplied opaque secret beginning with JSON punctuation is parsed and flattened rather than delivered intact to its declared key. |
| R3-B5 | medium | patch | A malformed structured override raises `JsonException` without the declaration's source, server or key; the failure loses the required scoped reason. |
| R3-B6 | medium | patch | `Select` stops recursion after adding a module to a set, so self and mutual dependency cycles survive validation and become `WaitFor` cycles after resource creation. |
| R3-B7 | high | patch | The signed plan stores a mutable declaration path. Engine validation, preflight and AppHost composition read it at different times, allowing a changed graph under the original manifest hash. |
| R3-B8 | false | reject | Both project and container server creation paths add `PlatformServerAnnotation` unconditionally. No current validated server reaches `InvocationProbes` without it; the gateway contract is separately checked. |
| R3-B9 | false | reject | The retained Builds invocation protocol probes selected modules from the gateway sidecar. EventStore-only selection has no other selected app to invoke, and inverse domain-to-gateway invocation was never part of that protocol. HTTP readiness still checks the gateway. |
| R3-B10 | medium | patch | The generated local secret file holds Memories clock and marker keys, while unscoped secret components are attached to all app sidecars; other owners can address those keys. |
| R3-B11 | medium | patch | Gateway JSON parsing happens after containers and components are added. Invalid owner settings can throw with a partially populated builder, contrary to atomic refusal. |
| R3-B12 | low | patch | An empty configured `Platform:ActiveModule` reaches `Repository` and indexes `module[0]`, producing an unscoped exception before manifest validation. |
| R3-V1 | medium | patch | The gap review verified that tests assert the `llm` component name but do not assert its attachment to a Memories sidecar. Removing the reference would leave ingestion unable to resolve it while tests stayed green. |
| R3-E1 | medium | defer | Explicit `down --run-id` can report success after a manifest edit while the named run remains active. The same manifest-hash lookup governs existing v1 down semantics; this is the pre-existing deferred behavior recorded above. |
| R3-E2 | medium | patch | V2 `run` accepts a nonempty undeclared profile and proceeds without using it; the v1 path validates the requested name. |
| R3-E3 | false | reject | Same gateway-invocation claim as R3-B9. The no-module technical case has no remote app to invoke and the retained protocol still checks the gateway's direct readiness. |

Shared-root groups: R3-B9/R3-E3 (rejected invocation-direction claim); all other surviving findings have distinct causes. The fixes use existing internal contracts and specific demonstrated inputs, so the story-caused findings route to patch. R3-E1 routes to defer as pre-existing v1 behavior.

**Third-pass patch resolution (2026-10-13):** EventStore receives a scoped `configstore`; only selected owners' Dapr files and component resources are required, and Memories secret/conversation references attach only to Memories sidecars. Binding preserves opaque secrets, scopes malformed structured values, and refuses unsupported capabilities. Selection rejects dependency cycles and empty module identities before resource creation. Gateway settings are parsed before any resource is added. Builds refuses undeclared v2 profiles and stores the selected declaration's hash in the plan; both AppHost preflight and startup refuse a changed file. The verification gap is closed by asserting the actual Memories sidecar references `llm`. The first attempt to copy declarations into the run workspace failed valid relative task paths and was replaced by the hash check; no copy remains. R3-E1 was appended to the deferred ledger.

| Finding | Verdict | Route | Verified evidence |
|---|---|---|---|
| B1 | medium | patch | The v2 sidecars ignore the rendered per-run SQLite registry: the gateway/domain use ACL-only configs and others use null. Two permitted runner sessions reuse app IDs, so discovery can select a different run. |
| B2 | medium | patch | CompositionPortAllocator remembers ports only in its process. Child composition allocates again while persisted plan ports are unbound, so its selected ports can overlap the plan. |
| B3 | false | reject | The current enrolled set is EventStore, Tenants and Memories; all have registered executable and local-profile bindings. The unregistered Parties fixture supplies explicit bindings through the public model options. Refusing a declaration with no registered binding is the required missing-input behavior; actual Parties enrollment is Story 1.12. |
| B4 | false | reject | The v2 schema declares UI surfaces but carries no FrontComposer assembly/type markers, and none of the selected owner declarations has such markers. V1 marker resolution is unchanged; ComposePlatform preserves run-scoped UiHost when a plan supplies markers. No dropped existing v2 marker input was demonstrated. |
| B5 | high | patch | The owner statestore and existing Builds renderer specify keyPrefix:none for shared state. The new component omits it, partitioning regular keys by app ID and breaking cross-service reads despite healthy startup. |
| B6 | high | patch | The v2 helper owns a ready session outside the outer cleanup scope and passes cancellation to DownAsync, whose first action throws for a cancelled token. Cancellation after readiness can leave the session running. |
| B7 | high | patch | The v2 test branch discards DownAsync diagnostics and overwrites its result without RunId, hiding failed teardown and the identity required to retry cleanup. |
| B8 | medium | patch | The v2 down path returns HXR024 when a previously stopped run has no state. The existing public v1 down path explicitly returns successful idempotent cleanup in this case. |
| B9 | false | reject | PackagedHostProject throws on every partial packaged layout. Its false return identifies a source AppHost layout; that layout uses the same Builds.Module.EventStoreHost project with released package references, as the retained seed contract permits. It does not substitute the owner source EventStore server or initialize nested references. |
| B10 | medium | patch | The v2 branch skips invocation checks and its Modules list is empty, so simply removing the conditional would still probe nothing. Direct HTTP readiness does not verify the selected Dapr name-resolution/invocation boundary. |
| B11 | high | patch | Actual generated directories are 0755 and secrets.json files are 0644, confirmed with filesystem metadata. Clock/marker private keys are readable to other local users, and file-entry composition leaves its owned directory after shutdown. |
| B12 | high | patch | Package loading independently validates and then discards any supplied reference-only declaration. A valid conflicting owner document can be ignored instead of being checked against the authoritative release snapshot. |
| E1 | medium | patch | IsV2 calls JsonElement.TryGetProperty without an object-kind check. Valid array, scalar and null roots throw before the normal manifest loader can report file/field diagnostics. |
| E2 | high | patch | The private v2 session is invisible to the outer finally. Cancellation or a writer failure after readiness therefore cannot trigger the existing bounded cleanup of that session. |
| E3 | high | patch | The v2 test teardown result is discarded, dropping cleanup diagnostics and the run identity on a failure with remaining resources. |
| E4 | medium | patch | The public parser accepts --evidence, but the v2 early return neither forwards evidencePath nor calls the shared evidence writer. The requested document is silently absent. |
| E5 | medium | patch | Schema dispatch precedes recorded-gitlink resolution. When a direct-reference checkout changes from stale v1 to selected v2, the existing branch continues through ModuleManifestLoader and rejects the newly selected schema. |
| E6 | medium | patch | The v2 schema permits up to 256 modules, while plan creation calls Single. A validated multi-module document throws after model compilation instead of applying the no-active-module reference default. |
| E7 | medium | patch | For a valid two-server technical fixture without EventStore, Allocate(servers.Count-1) creates one sidecar slot and the second selected server indexes beyond it after resources are added. |
| E8 | medium | patch | Child-local port allocation does not exclude the signed plan ports; a selected unbound plan port can be reused by a secondary sidecar or vector endpoint. |
| E9 | medium | patch | The secrets path is interpolated into a double-quoted YAML value without escaping Windows backslashes, producing invalid or altered paths on that supported platform. |
| E10 | medium | patch | The validator allows enabled optional servers without readiness and multiple usable probes. Resolve calls Single before producing its supported-probe refusal, leaking an unscoped LINQ exception for those valid inputs. |
| E11 | medium | patch | The v2 readiness branch has no invocation probe even after all direct health checks pass. The existing readiness protocol explicitly checks that additional boundary for legacy modules. |
| E12 | false | reject | No enrolled non-reference domain currently supplies an executable/config binding through either entry point. Missing enrollment bindings must fail by identity. The library accepts explicit bindings for the domain fixture; Parties entry-point adoption remains Story 1.12. |
| V1 | medium | patch | Pre-verified gap: successful fake inspections and missing image mappings never execute the failed/timed-out registry-inspection rejection. Add atomic refusal coverage for both results. |
| V2 | medium | patch | Pre-verified gap: existing signed graph tests do not assert Tenants API full EventStore:Authentication keys. Removing those ComposeRun assignments leaves graph tests green while run bearer validation breaks. |
| V3 | high | patch | DownAsync rejects an already-cancelled caller token before teardown, and the v2 helper session is inaccessible to the outer cancellation/finally handlers. |

Shared-root groups: B2/E8 (plan-port overlap); B6/E2/V3 (v2 session ownership); B7/E3 (lost teardown outcome); B10/E11 (missing v2 invocation probe); B3/E12 (unregistered domain binding claim, rejected). Other findings remain separate. All surviving corrections use existing public contracts and demonstrated inputs; they route to patch.

**Patch resolution (2026-10-12):** All 23 findings routed to patch are corrected; the four rejected findings retain their individual refutations above.

| Findings | Correction and regression evidence |
|---|---|
| B1 | Signed sidecars retain the plan's SQLite name resolution, including merged EventStore/Tenants ACLs; `SignedCompositionKeepsRunDiscoveryPortsSharedStateAndApiCredentialsAsync`. |
| B2, E8 | Secondary allocation excludes every persisted plan port and retries collisions; `SecondaryPortAllocationRetriesPersistedCollisions`. |
| B5 | Shared statestore retains `keyPrefix: none`; signed graph test asserts the rendered component. |
| B6, E2, V3 | The v2 helper owns its session until successful run output and cleans up with an independent token; `SessionRemainsOwnedUntilSuccessfulRunOutputAsync` covers cancellation, output and evidence failures. |
| B7, E3 | Failed teardown diagnostics and RunId survive the test refusal; `TestRefusalRetainsFailedCleanupAndRunIdentityAsync`. |
| B8 | Repeated down succeeds while malformed/ambiguous identities still refuse; `DownIsIdempotentButRefusesMalformedOrAmbiguousIdentityAsync`. |
| B10, E11 | V2 invocation probes derive app IDs and readiness endpoints from the shared model annotations; the focused runner checks cover all selected non-gateway servers, with the real source runner smoke recorded below. |
| B11 | Generated workspaces and secret files are private; file-host disposal and failed composition delete only their owned directory; both workspace lifetime tests pass. |
| B12 | Supplied owner declarations must semantically match the package snapshot before deduplication; `PackageModeRefusesAConflictingSuppliedOwnerBeforeDeduplication`. |
| E1 | Non-object JSON roots reach the manifest diagnostic path; `NonObjectRootsReachManifestDiagnosticsAsync`. |
| E4 | V2 forwards the requested evidence path to the shared writer; command evidence and evidence-failure cleanup tests pass. |
| E5 | Recorded direct-reference resolution precedes schema dispatch and is reused; `MissingDirectV2ManifestIsRestoredBeforeDispatchAsync`. |
| E6 | Documents without one active declaration use the reference default; `MultiModuleDocumentsUseTheReferenceDefault`. |
| E7 | Sidecar slot count follows the selected non-gateway servers; `TwoServerTechnicalSelectionWithoutEventStoreHasDistinctSidecarsAsync`. |
| E9 | YAML quoting round-trips Windows secret paths; `SecretsYamlRoundTripsWindowsPaths`. |
| E10 | Unsupported readiness cardinalities refuse atomically with owner/server context; `UnsupportedOptionalReadinessIsAnAtomicScopedDiagnostic`. |
| V1 | Failed and timed-out registry probes refuse before adding resources and identify the image; `RegistryRefusalIsAtomicAndIdentifiesTheOwnerServerImage`. |
| V2 | The actual signed graph asserts Tenants API's complete EventStore authentication environment; signed graph regression above. |

## Verification

**Final seventh-pass verification (2026-10-14):** The root Debug solution build passed with zero warnings/errors (`/tmp/story-1-6-seventh-parent-solution-build.log`). Both patch builds passed with zero warnings/errors. After the final reference-scope correction, the ordinary Platform suite completed with 99 total, 96 passed, zero failures/errors, and the same three explicit live skips (`/tmp/story-1-6-seventh-final-platform-tests.log`, XML at `/tmp/story-1-6-seventh-final-platform-tests.xml`). The parent audited XML outcomes for every matrix row and all affected regression methods; none was filtered out or skipped. Builds Module.Tests built with zero warnings/errors and its focused runner/model-contract suite passed 151/151 (`/tmp/story-1-6-seventh-parent-builds-build.log`, `/tmp/story-1-6-seventh-parent-builds-tests.log`). The complete reference declaration mutation matrix passed (`/tmp/story-1-6-seventh-parent-declaration-matrix.log`). The aligned pin fixture and all three deliberate pin-drift fixtures passed (`/tmp/story-1-6-sixth-parent-pin-matrix.log`).

The real signed Tenants source smoke passed 1/1 in 163.265 seconds (`/tmp/story-1-6-seventh-warm-tenants-live.log`), asserting all six selected servers healthy, Dapr invocation readiness, successful down, no remaining resources and a removed run workspace. It used the catalog-pinned Dapr CLI 1.18.0/runtime 1.18.2 and an official Aspire CLI 13.6.1 installed only at `/tmp/story-1-6-seventh-aspire/tools`; global CLI installations were unchanged. A private pass-through dotnet wrapper retained each resource's stdout/stderr without changing arguments, process identity, readiness or cleanup bounds. All six mapped owner projects were prebuilt sequentially in Debug before this successful run (logs `/tmp/story-1-6-seventh-prebuild-*.log`).

Earlier live attempts are retained: the installed Aspire CLI 13.6.0 refused at HXR015 before resources (`/tmp/story-1-6-seventh-parent-tenants-live.log`); subsequent attempts observed Finished/unknown readiness for tenants-api and then memories-access-telemetry (`/tmp/story-1-6-seventh-final-tenants-live.log`, `/tmp/story-1-6-seventh-diagnostic-live.log`). Their precise exit causes were not captured. Each owner project built successfully in isolation, and the serially prebuilt composition then passed; this is warm-source evidence, not a claim that cold concurrent startup is qualified. No startup or shutdown bound was increased. The existing file-entry SDK drift and package release/image limits remain deferred, and no file-entry or live package smoke was claimed in this pass. Frozen intent and the original baseline are unchanged; whitespace checks pass. The final observed repository revision was `2bd78603e164265e3b6c00af9950429cff5510f9`; concurrent external repository operations are separate from this workflow's changes.

**Sixth-pass correction verification (2026-10-14):** After the external rebase settled at `fecf84e81572c019ede75fcedd28eb723e30b97f`, the Platform test-project Debug build passed with zero warnings/errors using `-m:1 -nodeReuse:false -p:UseSharedCompilation=false -p:NuGetAudit=false -p:MinVerVersionOverride=1.0.0 --no-restore` (`/tmp/story-1-6-sixth-settled-platform-build.log`). Direct xUnit execution with `-noLogo -parallelMode none` completed: 99 total, 96 passed, zero errors/failures, three explicit live skips, 38.605 seconds (`/tmp/story-1-6-sixth-settled-platform-tests.log`). The real generated Dapr CLI lifecycle assertions, shared `configstore` refusal and mapped Memories owner-option build/validation all ran. Diff whitespace checks pass. No live smoke was rerun; the recorded SDK drift and package release/image limitations remain deferred.

**Parent matrix audit after sixth-pass corrections (2026-10-14):** The parent inspected the five patch changes and the ordinary-suite logs. Domain, technical/default, invalid/unavailable and Works rows are covered by tests that ran and passed; the only skips are the three explicit live smokes. The pin verifier passed an aligned temporary file entry plus separate SDK, EventStore.Aspire and Dapr drift fixtures; every refusal names the package and both versions (`/tmp/story-1-6-sixth-parent-pin-matrix.log`). No frozen intent was amended, and the original baseline is preserved. External operations committed the patches as `982c78c5d0ae7739a43ea2b8c497fe7b0cd70a92` and subsequently updated owner gitlinks; the recorded test execution preceded those owner updates.

**Final parent verification after resumed review patches (2026-10-14):** The parent inspected the patches and ran verification sequentially. Platform test-project build and root Debug solution build passed with zero warnings/errors. The ordinary Platform suite passed 96/99, with zero failures and only the three explicit live skips; the mapped Memories owner build and real Dapr subscriber lifecycle test both ran. Expanded focused Builds execution passed 166/166, with zero failures/skips, including the new bounded-schema command cases. The complete declaration matrix passed. Frozen intent was compared with HEAD and is unchanged; diff whitespace checks pass. Logs: `/tmp/story-1-6-final-platform-build.log`, `/tmp/story-1-6-final-platform-tests.log`, `/tmp/story-1-6-final-builds-tests.log`, `/tmp/story-1-6-final-solution-build.log`, `/tmp/story-1-6-final-declaration-matrix.log`. The earlier pin-fixture matrix and owner-byte checks remain valid. The separately deferred SDK drift still prevents LocalScaffold file-entry verification, and package startup remains unqualified under the recorded owner-release/image limitations; no live smoke was rerun in this pass.


**Parent matrix audit (2026-10-14):** Domain, technical/default, invalid/unavailable and Works matrix rows are covered by the passing ordinary Platform suite; its only skips are the three explicit live smokes. The pin-verifier matrix passed an aligned temporary fixture and isolated SDK, EventStore.Aspire and Dapr drift fixtures, each refusing with package and both versions. The actual file-entry SDK drift remains the previously deferred issue.

**Fourth-pass review corrections (2026-10-14):** All 13 patch findings are implemented and verified. Declaration composition uses its own Development refusal; missing component/model diagnostics include the selected path. Preflight reports every non-fatal exception as a message-only exit 3 and returns before application startup on success. Model builds disable MSBuild node reuse and shared compilation. Owner snapshots preserve their Git blob bytes, with corrected Memories provenance and `Declarations/*.json -text`. Standalone Builds tests cover v2 invocation, preflight and source catalog materialization; the ordinary Platform suite covers default mapping, required gateway/Memories tokens and builds the mapped Memories option assemblies instead of skipping them. Selection and secret-store documentation are corrected. Frozen scope and the explicitly deferred findings are unchanged.

- `dotnet build tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -c Debug -m:1 -nodeReuse:false -p:UseSharedCompilation=false -p:NuGetAudit=false -p:MinVerVersionOverride=1.0.0 --no-restore`: passed, zero warnings/errors (`/tmp/story-1-6-fourth-platform-build.log`). Direct xUnit execution with `-noLogo -parallelMode none`: 94 total, 91 passed, zero failures, three explicit live skips (`/tmp/story-1-6-fourth-platform-tests.log`). The mandatory mapped Memories option build and validation passed.
- Builds Module.Tests Debug build with the same build flags: passed, zero warnings/errors (`/tmp/story-1-6-fourth-builds-build.log`). Direct xUnit execution with `-noLogo -parallelMode none -class '*WorkspaceAppHostTests' -class '*AppHostRunnerValidationTests' -class '*CompositionEngineTests' -class '*CompositionRunPlanFactoryTests' -class '*PackagedHostProjectTests' -class '*PlatformManifestCommandTests' -class '*CatalogVersionTests'`: 151/151 passed, zero skips (`/tmp/story-1-6-fourth-builds-tests.log`). The added invocation, preflight and source catalog cases require no enclosing Platform checkout.
- `dotnet build Hexalith.Platform.slnx -c Debug -m:1 -nodeReuse:false -p:UseSharedCompilation=false -p:NuGetAudit=false -p:MinVerVersionOverride=1.0.0 --no-restore`: passed, zero warnings/errors (`/tmp/story-1-6-fourth-solution-build.log`). `python3 scripts/test-reference-module-declarations.py`: complete matrix passed (`/tmp/story-1-6-fourth-declaration-matrix.log`). All three snapshots match owner Git blob bytes, their recorded SHA-256 and the `-text` attribute (`/tmp/story-1-6-fourth-snapshot-bytes.log`).
- `eng/verify-agents-host.sh --mode LocalScaffold`: refused before file-entry compilation, naming `Aspire.AppHost.Sdk` 13.6.0 in `apphost.cs` and 13.6.1 in the Builds catalog (`/tmp/story-1-6-fourth-file-entry.log`). This remains the explicitly deferred post-story pin drift. No live test was run in this pass; the file-entry, signed EventStore and signed Tenants smokes remain gated. Package live startup remains unqualified under the existing release-declaration and image-availability limits; registry availability was not rechecked. No remote operation or nested-reference initialization was performed.

**Third-pass review corrections (2026-10-13):** The Platform test project and Builds Module.Tests build with zero warnings and errors. Direct Platform xUnit suite: 51 total, 48 passed, 3 separately gated live skips, 0 failed. Focused Builds engine, AppHost, run-plan and review suite: 53/53 passed, including edited-declaration refusal and early v2 profile refusal. The EventStore signed source smoke passed 1/1 in 63.836 seconds; the six-server file-entry smoke passed 1/1 in 174.296 seconds; the signed Tenants domain smoke passed 1/1 in 151.478 seconds. Each live run reached declared readiness and completed teardown. `dotnet build Hexalith.Platform.slnx -c Debug --no-restore`, `eng/verify-agents-host.sh --mode LocalScaffold`, and the full `python3 scripts/test-reference-module-declarations.py` matrix passed. The packaged-tool gate and package live startup retain the external limits recorded below; the current catalog releases still have no v2 owner snapshots.

**Second-pass review corrections (2026-10-13):** The 25 patch findings above are implemented. Package mode now ties owner snapshot provenance to the catalog version, release tag commit, and released manifest hash; the current owner versions have no released v2 manifests, so the production path refuses by owner until new releases are pinned. Isolated package graph tests inject matching release evidence and registry results solely to exercise the model and signed seed path. Local declared secrets are generated per composition and logical input, with required cross-server keys shared. Clock tokens bind to source IDs. Builds uses the pinned catalog in source and package modes, refuses v2 `test` before startup, bounds model-build and preflight diagnostics, and checks the annotation contract and readiness app IDs.

- Platform test-project Debug build and direct xUnit suite: 45 total, 42 passed, 3 opt-in live skips, 0 failed. The new tests cover release/hash refusal, local secret independence, Clock source IDs, file-entry config and Development guard, reflection contract, rendered Redis endpoints, literal component names, signed keys and startup-service exclusion, and signed package seed/hash behavior.
- Builds Module.Tests Debug build: zero warnings/errors. Focused command, engine, AppHost and review tests: 56/56; the added package-seed and bounded-output assertions passed 2/2. Mapping guard tests: 10/10. Packaged-host and plan factory tests: 10/10. Persisted fixture tests: 18/18. The changed unsupported-schema fixture returns `HXM001` from the actual CLI with `UsageOrManifest`.
- Real Builds EventStore source smoke passed 1/1 in 51.974 seconds; six-server file-entry smoke passed 1/1 in 169.386 seconds; signed Tenants domain smoke passed 1/1 in 135.821 seconds. Each asserted readiness and teardown. These runs used the already installed catalog-pinned Dapr toolchain and Docker.
- `dotnet build Hexalith.Platform.slnx -c Debug -m:1 -p:UseSharedCompilation=false -p:NuGetAudit=false -p:MinVerVersionOverride=1.0.0 --no-restore`, `eng/verify-agents-host.sh --mode LocalScaffold`, and `python3 scripts/test-reference-module-declarations.py` passed.
- The full `Tools/test-g4-tool-package-contracts.ps1 -Version 1.0.0` gate was stopped after about eight minutes without output while its initial `dotnet restore Hexalith.Builds.slnx` was still active. It never reached package or fixture qualification; focused tests and direct CLI execution verified the changed fixture. Live package startup remains unqualified because catalog-pinned owner releases lack v2 declarations and the Tenants image is unavailable.

**Commands:**
- `dotnet build Hexalith.Platform.slnx -c Debug`; focused Platform and Builds AppHost tests — pass.
- `eng/verify-agents-host.sh --mode LocalScaffold`; `python3 scripts/test-reference-module-declarations.py` — pass.
- Gated Docker/Dapr smoke test — six reference servers reach declared `/ready`.

**Implementation evidence (2026-10-12):**
- `dotnet build Hexalith.Platform.slnx -c Debug -m:1 -p:UseSharedCompilation=false -p:NuGetAudit=false -p:MinVerVersionOverride=1.0.0` — passed, 0 warnings/errors (`/tmp/story-1-6-solution-final.log`).
- `dotnet tests/Hexalith.Platform.Composition.Tests/bin/Debug/net10.0/Hexalith.Platform.Composition.Tests.dll -noLogo` — 21 total, 20 passed, 0 failed, 1 ordinary gated-smoke skip (`/tmp/story-1-6-platform-test-run.log`). The .NET 10 SDK's VSTest-target refusal is handled by the documented build/direct xUnit executable fallback.
- Builds Module.Tests Debug compilation passed with 0 warnings/errors (`/tmp/story-1-6-builds-tests-build.log`). Direct xUnit execution with `-class '*WorkspaceAppHostTests' -class '*CompositionRunPlanFactoryTests' -class '*PackagedHostProjectTests' -class '*CompositionEngineTests'` passed 36/36 (`/tmp/story-1-6-builds-focused-tests.log`); `-method '*RetainedProject*' -method '*OwnerSubmoduleGuard*'` passed 10/10 (`/tmp/story-1-6-mapper-tests.log`).
- `eng/verify-agents-host.sh --mode LocalScaffold` — passed, including canonical pin checks (`/tmp/story-1-6-file-entry.log`).
- `python3 scripts/test-reference-module-declarations.py` — passed the complete mutation/readiness/route/inventory/empty-task matrix (`/tmp/story-1-6-declaration-matrix.log`). All six mapped owner projects were also prebuilt serially in Debug without nested-reference initialization; build logs are `/tmp/story-1-6-source-prebuild.log`, `/tmp/story-1-6-source-prebuild-fresh.log`, and `/tmp/story-1-6-memories-prebuild.log`.
- `HEXALITH_PLATFORM_LIVE_SMOKE=1 dotnet tests/Hexalith.Platform.Composition.Tests/bin/Debug/net10.0/Hexalith.Platform.Composition.Tests.dll -method '*ReferenceServersReachDeclaredReadinessInTheFileEntryAsync' -noLogo` — passed, 1 test, 0 failures/skips, 166.591s. All six declared server waits passed at the existing 120-second bounds; final shutdown passed. Log: `/tmp/story-1-6-live-final.log`.
- Earlier source-smoke failures are retained in `/tmp/story-1-6-live-test.log`, `/tmp/story-1-6-live-test-retry.log`, `/tmp/story-1-6-live-diagnostics.log`, `/tmp/story-1-6-live-fixed-profile.log`, `/tmp/story-1-6-live-shared-protocol.log`, `/tmp/story-1-6-live-concurrent-startup.log`, `/tmp/story-1-6-live-startup-order.log`, `/tmp/story-1-6-live-model-endpoint.log`, and `/tmp/story-1-6-live-owner-defaults.log`.
- Package live composition remains incomplete because the catalog's released Tenants API image is unavailable. Final `docker manifest inspect registry.hexalith.com/tenants-api:5.8.0` returned exit 1 and `no such manifest` (`/tmp/story-1-6-package-image.log`). Snapshot/catalog/seed graph preparation is covered by tests; it is not evidence of a successful package startup. Package startup is not qualified.

**Step-03 verification additions:**
- The image process boundary is internal to the model/test assembly. Production still runs the same bounded `docker manifest inspect`; tests can simulate successful lookup to compose and inspect the package graph without claiming released-image availability.
- `dotnet build tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -c Debug -m:1 -p:UseSharedCompilation=false -p:NuGetAudit=false -p:MinVerVersionOverride=1.0.0` — passed, 0 warnings/errors (`/tmp/story-1-6-audit-regression-build.log`).
- Direct xUnit execution with `-method '*PackageCompositionAddsCatalogContainers*' -method '*WorksPreviewComposesItsPreservedGraph*'` — passed 2/2, 0 failures/skips (`/tmp/story-1-6-audit-graph-tests.log`). Temporary Works sibling projects/components produce exactly the preserved four-project preview and exclude declaration servers. Package composition checks exact image probes and image versions, the sole seed, HTTP target ports, distinct Dapr listener ports, readiness, computed infrastructure values and scoped configuration/token annotations.
- `HEXALITH_PLATFORM_BUILDS_LIVE_SMOKE=1 HEXALITH_DAPR_HOME=/tmp/story-1-6-builds-toolchain HEXALITH_PLATFORM_BUILDS_SMOKE_LOG=/tmp/story-1-6-builds-v2-apphost.log dotnet tests/Hexalith.Platform.Composition.Tests/bin/Debug/net10.0/Hexalith.Platform.Composition.Tests.dll -class '*BuildsSourceStartupTests' -noLogo` — passed 1/1 in 54.058s (`/tmp/story-1-6-builds-v2-live.log`). This resolves the EventStore source mapping once and executes the real model build, runner preflight, signed startup/readiness and asserted teardown with the catalog's isolated Dapr CLI 1.18.0/runtime 1.18.2. Existing installed binaries and owner sources are unchanged.
- The six-server gated file smoke now asserts stop exit 0 and `TimedOut=false`; its rerun passed 1/1 in 161.561s (`/tmp/story-1-6-live-cleanup-asserted.log`). Readiness and stop bounds are unchanged.

**Parent verification after review patches (2026-10-12):**
- Root Debug solution build passed with 0 warnings/errors (`/tmp/story-1-6-parent-solution.log`). Builds Module.Tests Debug build passed with 0 warnings/errors (`/tmp/story-1-6-parent-builds-build-retry.log`). An overlapping validator build caused one file-lock failure; the sequential retry passed.
- Final Platform test-project Debug build passed with 0 warnings/errors (`/tmp/story-1-6-parent-platform-final-build.log`). Direct xUnit suite passed: 36 total, 33 passed, 0 failed, three ordinary live-test skips (`/tmp/story-1-6-parent-platform-final-tests.log`). The gated tests are run independently below.
- Six-server file-entry live smoke passed 1/1 in 137.779s, including asserted stop exit 0 and no timeout (`/tmp/story-1-6-parent-file-live.log`). The real Builds EventStore source smoke passed 1/1 in 50.159s, including exact selected project, source mapping, signed readiness and empty teardown/workspace (`/tmp/story-1-6-parent-builds-live.log`). Both use the existing startup and cleanup bounds.
- Real Builds Tenants domain smoke passed 1/1 in 107.753s (`/tmp/story-1-6-parent-tenants-live-final.log`). It asserts the exact six-server reference environment, validates the actual run-scoped Dapr invocation boundary before signed readiness, and asserts successful down with no remaining resources or run workspace. The EventStore and Tenants smokes use the isolated catalog-pinned Dapr CLI 1.18.0/runtime 1.18.2; installed tooling and all existing bounds remain unchanged.
- Expanded focused Builds suite, including public commands and v1 behavior, passed 120/120 (`/tmp/story-1-6-parent-builds-tests-rerun.log`). The unsupported-schema fixture now uses v3 because v2 dispatch is implemented; its original deterministic HXM001/HXM005/HXM010 assertions remain. Mapping guards passed 10/10 (`/tmp/story-1-6-parent-mapper-tests.log`).
- LocalScaffold file-entry build and pin checks passed (`/tmp/story-1-6-parent-file-entry.log`). The declaration mutation/readiness/route/inventory/task matrix passed (`/tmp/story-1-6-parent-declaration-matrix.log`).
- Released package image availability was rechecked: `docker manifest inspect registry.hexalith.com/tenants-api:5.8.0` returned exit 1 and `no such manifest` (`/tmp/story-1-6-parent-package-image.log`). Package graph/refusal tests pass; this remains an external limitation on live package verification, with no substitute image used.

**Matrix coverage:**
| Matrix row | Evidence |
|------------|----------|
| Domain | `DomainAddsReferenceOwnersAndExcludesUnrelatedModule`: seven servers, unrelated module absent, executable task metadata, missing binding refuses before resources. The real Builds Tenants domain smoke verifies all six reference servers and Dapr invocation. |
| Technical/default | `SelectsOnlyTheDeclaredDependencyClosure`: EventStore, Memories, Tenants and default selections; `GraphHasSixDeclaredServersAndNoOptionalOrLegacyHosts`; gated six-server file smoke. |
| Invalid or unavailable | Atomic duplicate, missing project/image/snapshot/source tests; full-key/token-scope test; reference-declaration mutation script. Actual registry preflight refuses the unavailable Tenants API release. |
| Works | Default gated file composition, exclusive file routing, `WorksPreviewPreservesItsMissingSiblingRefusal` and positive `WorksPreviewComposesItsPreservedGraphWithoutDeclarationServers` with temporary sibling/component fixtures; optional full Works deployment is outside this story. |
| Version drift | `eng/verify-platform-pins.py`, invoked by LocalScaffold; three isolated SDK/EventStore.Aspire/Dapr mutations each refuse and name observed/catalog versions (`/tmp/story-1-6-pin-drift.log`). |

## v6 story contract

As a developer,
I want Platform's single Aspire application model to compose exactly the servers a declaration enables,
So that every environment comes from one definition instead of per-module AppHosts.

**Repo:** Hexalith.Platform (model); Hexalith.Builds (Module.AppHost, EventStoreHost, UiHost) · **Covers:** FR-3, AR-3, AR-7 (with no extension packages), AR-49, AR-50 (EventStore.Aspire and toolkit alignment)

**Composition maintenance.** When local startup fails, retain the run’s redacted diagnostics and remove its temporary private keys after their consumers stop. Platform owns this follow-up. [Audit action 7](../../../sprint-change-proposal-2026-11-19/sprint-change-proposal-2026-11-19.md#reliability-and-maintenance)

**Acceptance Criteria:**

**Given** a domain module's declaration
**When** the Platform model composes it
**Then** it adds the declared servers plus EventStore, Tenants and Memories, as real services from their declarations (Story 1.5), through ordinary C# helpers that consume the declarations
**And** unrelated modules are absent

**Given** a composition that includes EventStore, Tenants and Memories
**When** it is built
**Then** each resource carries its declared readiness checks and startup tasks, so the runner can wait on module-defined readiness

**Given** a composition that includes EventStore
**When** it starts
**Then** exactly one `eventstore` app runs
**And** Platform composes it from the EventStore server, with no extension packages, through the source mapping from Story 1.3
**And** extension packages are added in Epic 3

**Given** Builds.Module.AppHost
**When** it runs
**Then** it launches the Platform model instead of composing its own environment
**And** Builds.Module.EventStoreHost either becomes the starting point for the composed host or is removed
**And** Builds.Module.UiHost stays a run-scoped runner host, never a hosted workload

**Given** the existing Works preview
**When** `Platform:Works:Enabled` is not set
**Then** Works is not composed
**And** when it is set, the preview behaves as it does today, remaining the rollback composition

**Given** the AppHost form (the file-based `apphost.cs` or a project)
**When** this story completes
**Then** the chosen form and its compatibility with the Aspire testing builder are recorded, because a file-based AppHost cannot use `DistributedApplicationTestingBuilder` through generated `Projects` types

**Given** the Platform AppHost's EventStore.Aspire and Dapr toolkit pins
**When** the model builds
**Then** they match the catalog's pair (from Story 1.2)
