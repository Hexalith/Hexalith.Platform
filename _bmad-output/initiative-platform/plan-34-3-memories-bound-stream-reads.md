---
title: 'Enable native EventStore bound stream reads for Hexalith.Memories'
type: feature
ticket: ''
created: '2026-12-18'
status: in-progress
baseline_revision: 'd57a4eb001ba4ca22c503bd98d6056aceedf661c'
route: full
route_source: auto
risk: high
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - docs/platform-apphost-form.md
  - docs/contracts/realm-contract-v1.md
  - docs/security/workload-binding-enrollment.md
  - eng/helm-qualification/README.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `PlatformRoutingCatalogBootstrap` gives `memories` a bound-command signing key and `Authentication:BoundCommand:AllowedDomains:memories`, but omits `Authentication:BoundStreamRead:PrivateKey` and `Authentication:BoundStreamRead:AllowedDomains:memories`. `memories` also lacks `POST /api/v1/streams/read/workload` in `accesscontrol.eventstore.yaml` and `eventstore:stream-read` in `realm-contract.v1.json`, blocking Memories Story 34.3 (`../memories/TestResults/story-34.3/remediation/audit343-enrollment.log`).

**Approach:** Within Platform ownership only, share the existing per-run 2048-bit RSA PKCS#8 key across `memories`'s bound-stream-read and bound-command private-key env vars (matching EventStore's single `Authentication:BoundStreamRead:PublicKeys:memories`), enroll the exact catalog-validated domains `memories-cases`, `memories-memory-units`, and `memories-tenants`, grant `memories` `POST /api/v1/streams/read/workload` during catalog bootstrap (leaving `reference-graph.json` untouched), add `eventstore:stream-read` to `memories` in `realm-contract.v1.json`, and verify with positive/negative tests plus live `hexalith-module` file and URL recovery across a `memories` worker restart.

**Success signal:** Positive/negative integration tests pass in Debug and Release (enrolled in `tuple-ci-current-suites.json`), and a disposable `hexalith-module debug` run with pinned Aspire `17.0.1` and Dapr `1.19.1`/`1.19.3` reports all three domains enrolled and passes file and URL recovery across a `503` readback outage, lost dispatch acknowledgement, and `memories` worker restart (`1` accepted event, `0` outage starts, `1` start after recovery, Redis tuple `(tenant, caseId, unitId, 1, 1, 1)`).

## Boundaries & Constraints

**Always:**
- Emit the identical 2048-bit RSA PKCS#8 base64 private key to `memories` in both `Authentication__BoundStreamRead__PrivateKey` and `EventStore__CommandGateway__BoundCommand__PrivateKeyPkcs8Base64`, matching `eventstore`'s `Authentication__BoundStreamRead__PublicKeys__memories` (SPKI) and distinct from `tenants` and `projects` keys.
- Preserve `Authentication__BoundCommand__AllowedDomains__memories`, `tenants` bindings/operator relay, and `projects` bindings unchanged.
- Keep `Authentication__BoundStreamRead__MetadataOnlyCallers__memories` unset (any non-null value other than `"true"`, including `"false"` or `""`, returns HTTP 403, and Memories reads full payloads).
- Validate all three exact domains (`memories-cases`, `memories-memory-units`, `memories-tenants`) exist in the catalog routed to `memories` or `memories-*`, throwing `InvalidDataException` before mutating `PlatformDaprBindings`.
- Give no stream-read key to `memories-domain-service`, `memories-access-telemetry`, or `memories-access-telemetry-clock`, and add no `memories` bindings/ACL when `memories` is absent.
- Keep edits strictly within Platform ownership; leave unrelated pre-existing uncommitted S4.14 files under `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/` untouched.

**Never:**
- Edit `../memories`, `../eventstore`, `references/*`, `Declarations/{eventstore,memories,provenance}.json`, `eng/current-tuple-source.json`, `eng/owner-packages.lock.json`, `eng/builds-tool.lock.json`, or `DaprComponents/accesscontrol.yaml`.
- Edit `eng/{helm-qualification,mcpcli-operator-setup}/chart/reference-graph.json` (upstream `Hexalith.EventStore` manifest update + hosted chart adoption is a separate owner-approved follow-up).
- Set `BoundOperations` on `memories` (`docs/security/workload-binding-enrollment.md:93` excludes Memories from `hexalith-workload-binding-v1`).
- Add a new `.csproj` (closed inventory in `eng/test_current_catalog_view.py`).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|---------------|----------------------------|----------------|
| SR-1 | Memories bootstrap | `eventstore` + `memories` + `memories-domain-service` with all 3 domains | Identical PKCS#8 private key in both `memories` env vars matching `PublicKeys__memories`; `BoundStreamRead__AllowedDomains__memories` = `memories-cases,memories-memory-units,memories-tenants`; `MetadataOnlyCallers__memories` absent; `BoundCommand__AllowedDomains__memories` unchanged; `eventstore` ACL & `DeclaredInvocations` include `memories POST /api/v1/streams/read/workload` (deduplicated) | None |
| SR-2 | Extra `memories-*` domain | Synthetic catalog adds `memories-extra` routed to `memories-domain-service` | `BoundStreamRead__AllowedDomains__memories` stays exactly the 3 approved domains; `BoundCommand__AllowedDomains__memories` still includes all catalog-declared `memories` domains | None |
| SR-3 | Missing/misrouted domain | Synthetic catalog omits one of the 3 domains, or routes it to `tenants` or `memories2` | `ResolveMemoriesBoundStreamReadDomains` and `Bind` refuse; `PlatformDaprBindings` stays unmutated | `InvalidDataException` naming `memories` and missing domain |
| SR-4 | Isolation of other hosts | Auxiliary `memories-*` servers, `tenants`; or topology without `memories` | Auxiliary servers lack `BoundStreamRead__PrivateKey`; `tenants` lacks `BoundCommand` key and uses a distinct RSA key; absent `memories` emits no `memories` keys/domains/ACL | None |
| SR-5 | Authorized read & command | Real `StreamsController.ReadWorkloadStreamAsync` (each of the 3 domains, full payload, `RequireNativeProof`) and `CommandsController.SubmitBoundWorkload` | `200 OK` stream read and `202 Accepted` bound command for canonical `tenant-a` | None |
| SR-6 | Negative auth & tenant isolation | `StreamsController` with unlisted domain (`tenants`, `memories-extra`), missing/wrong/foreign (`tenants`) proof, cross-purpose proof replay (command proof on stream read; stream-read proof on `CommandsController`), `tenant-a` proof sent for `tenant-b`, mismatched `X-Hexalith-Tenant`/`X-Hexalith-Scope`, or `platform:tenants` rewrite | Rejected before actor/mediator execution | `ForbidResult` (HTTP 403) |
| SR-7 | Generated local realm | `PlatformLocalRealm.PrepareDevelopment` with `memories` enabled | `memories` `optionalClientScopes` contains `eventstore-operation.eventstore.stream-read` alongside existing operations; `BoundOperations` remains `null` | None |

</frozen-after-approval>

## Code Map

- `src/Hexalith.Platform.Composition/PlatformRoutingCatalogBootstrap.cs` -- Lines 74 (`DeclaredInvocations`), 112–134 (`tenants`/`memories` loop), 197–222 (`ResolveParticipants`, `Create`), 224–254 (`ResolveProjectsAllowedOwnerQueries` pattern). Add `_memoriesBoundStreamReadDomains`, `internal static string[] ResolveMemoriesBoundStreamReadDomains`, `internal static PlatformRoutingCatalogBootstrap Bind(...)` (called by `Create`, validates before mutating `dapr`), shared key + `BoundStreamRead__AllowedDomains__memories`, and `dapr.AllowInvocation`.
- `src/Hexalith.Platform.Composition/PlatformDaprBindings.cs` -- Lines 197–216 (`BindRoutingCatalog`, `DeclaredInvocations`), 299–325 (`AccessControl`, deduplicates `(Caller, Path)` case-insensitively and `Verbs`). Add `internal void AllowInvocation(string receiverAppId, string callerAppId, string path, params string[] verbs)`. Do not touch `Resolve` (lines 143–159).
- `src/Hexalith.Platform.Composition/Declarations/realm-contract.v1.json` -- Lines 161–187 (Platform-owned embedded resource, not in `provenance.json`). Add `"eventstore:stream-read"` to `memories.operations`.
- `tests/Hexalith.Platform.Composition.Tests/PlatformMemoriesBoundStreamReadTests.cs` -- New `sealed` xUnit v3 class (Shouldly + NSubstitute, 6-arg `StreamsController` ctor for Debug `7.2.0` + Release `7.1.0` parity) covering SR-1–SR-7.
- `tests/Hexalith.Platform.Composition.Tests/PlatformAppModelCatalogReviewTests.cs` -- Lines 143–158: assert matching `memories` read/command keys, distinctness from `tenants`, exact `AllowedDomains__memories`, absent `MetadataOnlyCallers__memories`, and `accesscontrol.eventstore.yaml` / `DeclaredInvocations` grant.
- `eng/tuple-ci-current-suites.json`, `eng/run_tuple_ci.py:21`, `eng/test_tuple_collectors.py:16–21`, `eng/test_tuple_sdk_suites.py:52,76` -- Add one `-class` group for `PlatformMemoriesBoundStreamReadTests` (`collector: "current"`) and bump `448` by its exact executed test-case count.
- Existing untouched regressions: `PlatformCompleteEnvironmentTests`, `PlatformHostedPublishingTests`, `PlatformLocalRealmTests`, `PlatformMemoriesContainerTransportTests` (pinned at 2), `PlatformDaprBindingsTests.cs` (`partial class PlatformAppModelTests`, tests raw `Resolve`).
- External read-only reference: `../memories` (`5b7b9dfe`, `tools/verify-native-ingestion-resume.sh`, `tools/native-ingestion-resume.cs.inc`, `TestResults/story-34.3/remediation/audit343-enrollment.{sh,log}`).

## Tasks & Acceptance

**Execution:**
- [ ] `src/Hexalith.Platform.Composition/PlatformDaprBindings.cs` -- Add `internal void AllowInvocation(string receiverAppId, string callerAppId, string path, params string[] verbs)` validating non-blank inputs, non-empty verbs, and existing `_rules[receiverAppId]` -- Lets `PlatformRoutingCatalogBootstrap` grant `POST /api/v1/streams/read/workload` without altering `reference-graph.json`.
- [ ] `src/Hexalith.Platform.Composition/PlatformRoutingCatalogBootstrap.cs` -- Add `_memoriesBoundStreamReadDomains`, `ResolveMemoriesBoundStreamReadDomains`, and `Bind(...)`; validate before calling `dapr.BindRoutingCatalog` and `dapr.AllowInvocation(gatewayAppId, "memories", "/api/v1/streams/read/workload", "POST")`; assign the same `privateKey` to both `memories` env vars and set `Authentication__BoundStreamRead__AllowedDomains__memories` while preserving command domains and `tenants`/`projects` -- Closes key, domain, and ACL gaps atomically and fail-closed.
- [ ] `src/Hexalith.Platform.Composition/Declarations/realm-contract.v1.json` -- Add `"eventstore:stream-read"` to `memories.operations` (keep `boundOperations` absent) -- Aligns generated-realm scopes with `tenants`/`projects`.
- [ ] `tests/Hexalith.Platform.Composition.Tests/PlatformAppModelCatalogReviewTests.cs` -- Extend `CatalogBootstrapBindsActualKeysPoliciesFilesAndCohortStartWaitsAsync` (lines 143–158) with `memories` key-equality, domain, absent-metadata-only, `tenants`-distinctness, and `eventstore` ACL assertions -- Guards full prepared AppModel composition.
- [ ] `tests/Hexalith.Platform.Composition.Tests/PlatformMemoriesBoundStreamReadTests.cs` -- Implement tests covering SR-1–SR-7 (reusing `PlatformNativeGatewayContractChecks` patterns for real `StreamsController` and `CommandsController`) -- Verifies positive, negative, replay, and tenant-isolation invariants in Debug and Release.
- [ ] `eng/tuple-ci-current-suites.json`, `eng/run_tuple_ci.py`, `eng/test_tuple_collectors.py`, `eng/test_tuple_sdk_suites.py` -- Enroll `PlatformMemoriesBoundStreamReadTests` with exact `requiredCount` (expanded cases) and update `REQUIRED_TOTALS["current"]` -- Ensures CI runs the new suite.
- [ ] Disposable `hexalith-module` live verification (no repo edits; logs in artifact scratch dir) -- Under `run-with-temp`, clone Platform + direct submodules, apply working-tree Platform edits, install Aspire CLI `17.0.1` and Dapr CLI `1.19.1` + runtime `1.19.3`, verify enrollment receipts for pinned `5d20a3da` and overlaid `../memories` (`5b7b9dfe`), and prove file + URL recovery across `503` readback fault, lost dispatch ack, loopback fake embedding server, and `memories` worker restart (PID change verified), followed by `hexalith-module down` -- Satisfies Story 34.3 Platform reopen trigger.

**Acceptance Criteria:**
- AC-1: WHEN `PlatformHostedPublishing.Describe` executes against the reference graph after this change, its JSON output shall remain deep-equal to `eng/helm-qualification/chart/reference-graph.json`.
- AC-2: WHEN `PlatformMemoriesBoundStreamReadTests` runs in both Debug (source `7.2.0`) and Release (package `7.1.0`), every case in SR-1–SR-7 shall pass with zero failures and zero skips, and `eng/test_tuple_{collectors,sdk_suites}.py` shall pass against the updated `tuple-ci-current-suites.json`.
- AC-3: WHEN the candidate Platform changes launch via `dotnet tool run hexalith-module -- debug --manifest references/Hexalith.Memories/module/hexalith.module-manifest.v2.json` with Aspire CLI `17.0.1` and Dapr `1.19.1`/`1.19.3`, all resources shall report healthy, enrollment receipts shall confirm the read key, matching public key, command domains, all three stream-read domains, `UseInMemoryCommandStore=False`, and absent `MetadataOnlyCallers`, file and URL recovery across the `503` outage, lost dispatch ack, and `memories` worker restart shall yield `1` acceptance, `0` outage starts, `1` start after recovery, and Redis tuple `(tenant, caseId, unitId, 1, 1, 1)`, and `hexalith-module down` shall exit `0`.

## Implementation Notes

- **Baseline update (2026-12-18, `d57a4eb001ba4ca22c503bd98d6056aceedf661c`):** Working tree is clean. Prior commit `bc330998126d606a33fc94f9d2941ff2bc3a47a1` (`fix: architecture`) already landed initial edits in `src/Hexalith.Platform.Composition/Declarations/realm-contract.v1.json` (added `"eventstore:stream-read"`), `src/Hexalith.Platform.Composition/PlatformDaprBindings.cs` (added `BindMemoriesStreamReads()` targeting `_rules["eventstore"]`), `src/Hexalith.Platform.Composition/PlatformRoutingCatalogBootstrap.cs` (shared `privateKey`, `ResolveMemoriesBoundStreamReadDomains` checking `route.AppId == "memories-domain-service"`, calling `BindMemoriesStreamReads()` in `Create`), and `tests/Hexalith.Platform.Composition.Tests/PlatformAppModelCatalogReviewTests.cs` (added basic read-domain, `DeclaredInvocations`, missing-domain, `BoundStreamReadProof`, auxiliary server, and `PlatformLocalRealm.PrepareDevelopment` assertions), along with this plan file.
- **Subsequent toolchain updates in `cb554080`..`9be656ae`:** `Hexalith.Builds` / `hexalith-module` is now `6.22.0` (`.config/dotnet-tools.json`, `eng/builds-tool.lock.json`, `eng/builds-tuple.json`), locked `Hexalith.EventStore` package is now `7.2.0` (matching submodule `946688d8e2aa177e9117d54c9eef52fb5dbe836a`; `Hexalith.Memories` remains `4.2.0` locked / `5d20a3da95d2789840f4f4578e702fcc5816c492` submodule), and `eng/current-tuple-source.json` is now synchronized with `HEAD` submodules. Aspire pin remains `17.0.1`; Dapr pins remain CLI `1.19.1` / runtime `1.19.3`.
- **Remaining work from this baseline:**
  1. Inspect `bc330998`'s edits in `PlatformDaprBindings.cs` and `PlatformRoutingCatalogBootstrap.cs` and reconcile with the tasks/matrix: replace `BindMemoriesStreamReads()` with validated `AllowInvocation(gatewayAppId, "memories", "/api/v1/streams/read/workload", "POST")`, extract `internal static PlatformRoutingCatalogBootstrap Bind(...)` (validating before mutating `dapr`), and keep `ResolveMemoriesBoundStreamReadDomains` accepting only exact `memories` / `memories-*` (or keeping `bc330998`'s stricter `memories-domain-service` — note SR-3 only rejects non-`memories`/`memories-*` like `tenants`/`memories2`, and `memories-domain-service` is the sole Memories domain server; prefer keeping `memories-domain-service` or verifying against the frozen matrix carefully, and include lowercase `memories` / `memories-domain-service` and the missing domain in the `InvalidDataException` message).
  2. Check `PlatformAppModelCatalogReviewTests.cs` lines 156–190 and add explicit `readKey == commandKey`, `readKey != tenantsKey`, and rendered `accesscontrol.eventstore.yaml` checks (if not already present).
  3. Create `tests/Hexalith.Platform.Composition.Tests/PlatformMemoriesBoundStreamReadTests.cs` covering all of SR-1–SR-7 (including real `StreamsController` and `CommandsController` positive/negative checks, cross-purpose proof replay, `X-Hexalith-Tenant`/`X-Hexalith-Scope`, `platform:tenants`, `memories-extra` exclusion, `Bind` leaving `dapr` unmutated on failure, absent `memories`, `tenants` distinctness, and `PlatformLocalRealm.PrepareDevelopment`).
  4. Enroll `PlatformMemoriesBoundStreamReadTests` in `eng/tuple-ci-current-suites.json` and update `REQUIRED_TOTALS["current"]` in `eng/run_tuple_ci.py`, `eng/test_tuple_collectors.py`, and `eng/test_tuple_sdk_suites.py`.
  5. Run the Debug/Release/Python/apphost/pin checks (for Release, run `dotnet tool restore` first and extract `Hexalith.Builds.Module.Cli` `6.22.0` from `~/.nuget/packages` after verifying its SHA-512 against `eng/builds-tool.lock.json`, passing `-p:HexalithBuildsPublishedToolRoot="$TMPDIR/published/tools/net11.0/any"` — see `../memories/TestResults/story-34.3/platform-config/published.sh`). If `dotnet build` in Debug hits `NU1903` in an unrelated project like `TestExtension`, note it and check whether `6.22.0` resolved it or restrict to the target project.
  6. Run the disposable `hexalith-module` live verification (save script and logs under `/home/administrator/.gemini/antigravity-cli/brain/ac126700-1dbb-4d64-a27e-e0fb38bcc81b/scratch/`). Consult `../memories/TestResults/story-34.3/platform-config/{setup.sh,third.py,fourth.py,repeat.sh,third.log,fourth.log,last.log,last-errors.log}` and `git -C ../memories diff` — note `fourth.sh`/`repeat.sh` hit `RouteCatalogUnavailableException` in `DaprRouteCatalogStateStore.ReadAsync` after a fixed 18s sleep while `third.log` reached `ingest-file`/`ingest-url` recovery after worker replacement (only lacking RediSearch tenant indexes). If `RouteCatalogUnavailableException` occurs, inspect the actual `aspire-*` stdout/stderr logs to distinguish startup race from a real Platform bug, wait cleanly for `IRouteCatalogAuthority` readiness (or fix any real Platform bug), and prove full file + URL recovery across the `503` readback outage, lost dispatch ack, and `memories` worker restart (with verified PID change, Redis tuple `(tenant, caseId, unitId, 1, 1, 1)`, and clean `hexalith-module down`). Also verify enrollment receipt against pinned `references/Hexalith.Memories` (`5d20a3da`) as well as overlaid `../memories` (`5b7b9dfe`). Check `git status --short` before finishing to ensure zero stray files remain inside the checkout and `../memories` is untouched.

## Plan Change Log

## Review Triage Log

## Design Notes

- **Shared RSA keypair:** EventStore exposes only `Authentication:BoundStreamRead:PublicKeys:{caller}` (used by `StreamsController.cs:198`, `CommandsController.cs:112`, `CommandStatusController.cs:252`). Memories reads two private-key keys (`Authentication:BoundStreamRead:PrivateKey` and `EventStore:CommandGateway:BoundCommand:PrivateKeyPkcs8Base64`), so both receive the same key (mirroring `AspireIngestionPipelineFixture.TrustedInternalAdmission.cs:607–608`). Cross-purpose replay is blocked by EventStore's signed `purpose` field (`"bound-stream-read"` vs `"bound-workload-command"` / `"bound-workload-command-lookup"`).
- **Explicit 3-domain allowlist:** Mirror `ResolveProjectsAllowedOwnerQueries` rather than reusing `string.Join(',', domains)` so a future `memories-*` domain cannot silently gain stream-read access while missing domains fail closed; keep `BoundCommand__AllowedDomains__memories` catalog-derived.
- **ACL in `Bootstrap.Bind` vs `DaprBindings.Resolve`:** `folders`/`projects` live in `Resolve` only because they are absent from `reference-graph.json`. Putting `memories` in `Bind` (right beside `BindRoutingCatalog`, before `DeclaredInvocations` and `Render`) couples the ACL to the minted key, keeps `reference-graph.json` byte-identical, and deduplicates cleanly once `Hexalith.EventStore` declares the rule upstream.
- **Pre-existing `eng/current-tuple-source.json` drift:** `HEAD` submodules (`EventStore` `946688d8`, `Memories` `5d20a3da`) are already ahead of `eng/current-tuple-source.json` (`24d45217`, `370dd38f`); leave untouched and note any `run_tuple_ci.py --audit-only` output verbatim.

## Verification

**Commands:**
- `PlatformMemoriesBoundStreamReadTests`, `PlatformHostedPublishingTests`, `PlatformLocalRealmTests`, `PlatformCompleteEnvironmentTests`, and `PlatformAppModelTests` (`CatalogBootstrapBindsActualKeysPoliciesFilesAndCohortStartWaitsAsync`, `GatewayAllowsOnlyTheExactDeclaredApplicationOperations`, `TenantsAndMemoriesReceiversHaveExactlyTheirDeclaredInvocationGrants`, `MemoriesGatewayUsesItsOwnDaprOriginInsteadOfDirectGatewayHttpAsync`) in Debug via `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -c Debug -- --filter-class ...` / `dotnet exec ... -class ... -method ...` -- expected: 0 failed, 0 skipped.
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -c Release -- --filter-class Hexalith.Platform.Composition.Tests.PlatformMemoriesBoundStreamReadTests --filter-class Hexalith.Platform.Composition.Tests.PlatformHostedPublishingTests --filter-class Hexalith.Platform.Composition.Tests.PlatformLocalRealmTests --filter-class Hexalith.Platform.Composition.Tests.PlatformMemoriesContainerTransportTests` -- expected: 0 failed, 0 skipped.
- `dotnet build apphost.cs -p:TreatWarningsAsErrors=true && python3 eng/verify-platform-pins.py` -- expected: exit 0.
- `python3 -B -m unittest eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py eng/test_current_catalog_view.py -v` -- expected: 0 failed, 0 skipped.
- `run-with-temp bash -c 'python3 -B eng/run_tuple_ci.py --audit-only --suite current --evidence "$TMPDIR/ev"'` -- expected: validates suite totals/structure (record any pre-existing `current-tuple-source.json` note).
- `run-with-temp bash <artifact-scratch>/verify-memories-bound-stream-reads.sh` -- expected: passes AC-3 for pinned `5d20a3da` enrollment and overlaid `5b7b9dfe` file/URL recovery across worker restart, with clean `hexalith-module down`.
