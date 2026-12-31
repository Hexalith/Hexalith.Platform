# Memories package suite design v1

**Choose Hexalith.Memories for implementation only.** No owner can submit qualifying evidence today. The design adds one test entry in Memories. Platform supplies no domain behavior. The [inventory](inventory.v1.json) describes future requirements. It cannot enroll a consumer, authenticate a decision or validate a run.

## Reproduce offline

Run from the Platform root on Linux. Use Python 3.12+ with tar extraction filters, Git, the repository .NET 11 SDK (tested with 11.0.101), the restored local CLI and the populated NuGet cache. The probes use that cache as a read-only offline source and create a fresh feed and package directory under the wrapper. No restore from the network. Missing Git objects, tags, tool or packages stop the check.

```sh
run-with-temp python3 -B eng/candidate-consumer/replay.py --json
run-with-temp python3 -B -m unittest discover -s eng/candidate-consumer -p 'test_*.py' -v
run-with-temp python3 -B eng/candidate-consumer/probe.py
run-with-temp python3 -B eng/candidate-consumer/replay.py --exclude memories
```

The first command returns ordered data, the second tests mutations and the third compiles the experiment. Expect exit 1 and `blocked` only from the last command. No alternative has a demonstrated suite. The JSON includes full revisions for each matrix row, its Platform gitlink, profiles, services and flows, the precise server input delta, the ordered inventory and proposal hashes.

Use the 18 initialized Platform direct references with local history for the named revisions. The default Git object store for the owner's direct McpCli gitlink is `../memories/references/Hexalith.McpCli`. Set `MEMORIES_MCPCLI_OBJECTS` to an equivalent local Git repository containing `f2a3fd9b` if needed. Only its committed objects at the owner gitlink are read. No working files, sibling build resolution, initialization of nested references or mutable branch selection. The scratch package root tracks the proposed files, carries the ten exact owner gitlinks and uses local, nonrecursive copies of the two identity references. The resolver checks the existing Platform release tag. The experiment deliberately changes the staged Platform gitlink in the scratch index, requires HXW008 and restores it.

### Eligibility at the observed revisions

Full SHAs in `platformDirect` and `ownerDirect` identify these abbreviated commits. The comparison uses the direct Platform cohort, then the current owner source for the first choice. A candidate needs a canonical v2 declaration, real service success and refusal, a distinct executable package test, a consistent direct Platform identity and coverage of all consumed artifacts in the protected job. Apply exclusions before ranking. No score compensates for a missing requirement.

| Owner and revision | Declaration, test and real flow | Direct Platform | Package and consumer feasibility | Protected CI decision |
| --- | --- | --- | --- | --- |
| Memories 2a1431bc | v2, Python source only, four services, ingest and search | 504e7ebf | Six library boundaries, four service entries, reader, gateway, generic client and measured suite below | First complete design. Caller and evidence producers pending |
| Memories a198050c | Same source entry and flow, older server inputs | 78ac9f1a | Platform's snapshot matches its manifest. Cannot select current owner bytes from it | Comparison only |
| Tenants f7c7b7e6 | v2, no tests, create/get tenant on domain and API | 2e8a6927 | Contracts and Server reach routing, existing client marks Contracts. Would need two service builds, package closure, direct tuple check and dedicated test | Possible follow-up only if Memories fails. No demonstrated suite or protected caller |
| Conversations b09838c0 | v2, no tests, management and client flows | 068262f9 | Domain/API, Contracts and adapter. Missing client mark and suite | No protected path demonstrated |
| Folders cda8b6ce | v2, no tests, folder lifecycle | a286ea84 | Domain/workers, Contracts and extension. Missing client mark and suite | No protected path demonstrated |
| McpCli 6e5df5d9 | v2, no tests or servers | 5981ffab | Generic client itself lacks an owner service flow and host/test load plan | Consumer only |
| Agents 0484b9f6, ChatBot d6b0ba96 | Serverless, no test or critical flow. ChatBot has only a build manifest | 5981ffab each | No candidate service, consumer set or package entry | Ineligible |
| EventStore 062e2d88 | Source and hosted package diagnostics, submit command | 18b2978b | Gateway dependency only | Exclude. Keep hosted diagnostics baseline-only |
| Parties b4aa4628, Projects 540290e7 | v2, existing package entries and domain flows | 239c87ad, 5981ffab | PlatformCandidateProof excludes both. Existing flagged Contracts remain pinned dependencies of generic discovery | Exclude both |
| AI.Tools, Builds, CiCd, Commons, FrontComposer, PolymorphicSerializations, Timesheets, Works | No canonical owner v2 file at their direct commits | See `owners` for direct identity or absence | No selectable owner flow, package suite or complete load plan | Ineligible |

### Source and authority

* At refinement, Memories `a3e72d37` and at pickup `9793896c` selected Platform `986d16de` with Builds 6.24.3 (`0818c1c0`), while their direct Builds gitlink selected 6.25.0. During evaluation `2a1431bc` changed nine gitlinks. It selects Platform `v2.33.0` at `504e7ebf`. Its source and manifest still match the original. The Platform release and local baseline `5d083df0` have identical src trees, tool, range and locks. Neither inherits CI on `f3112902`. The latter passed 544 tests with three non-candidate profiles.
* The direct Builds release `v6.25.0` at `4abb3245` supplies the catalog. Builds main `29b3dcba` (6.25.1) changes props, release declarations and package audit, with identical src. Verify Platform's local command version, signed archive hash against the lock and installed DLLs against archive members. Memories has **no committed local tool manifest**. Its Builds gitlink cannot select an executable. The fixture copies Platform's exact manifest into the scratch root. Future adoption and any changed tool require independent authorization and qualification.
* The owner of the GitHub request and active package Git root must be `Hexalith/Hexalith.Memories`. Use a fresh, clean checkout of the exact trusted merge result or release candidate. Reject untracked and ignored inputs and wrong staged, checked-out or nested roots. Plan from the root manifest. Build Platform only from its release-tagged direct gitlink, Builds only from the matching direct catalog and the unpublished client only from the direct McpCli gitlink (`f2a3fd9b`, same src as Platform's `6e5df5d9`). Other gitlinks are not permission to build dependency source. Only Platform-rooted technical-module source/debug counts as Platform work. Never start the Memories AppHost.
* Platform pins Memories source `a198050c`. Release provenance identifies **4.3.0 at 9a7ce6e7**. Both manifest byte streams hash to `56f6dc8134d3f7cea06910e923a4736a450e00241e8e4a565ac9226897881840`. Current owner bytes hash to `68e0bcec9ee9d57cb60745ed613297f7a2f78ff8697997c353cbfbde15860b65`. The latter adds a Server extension with twelve inputs, three secret declarations and two token egress declarations. No current profile is candidate-ready.

## Exact suite

Append the inventory's `profile` object to the current module's `tests` only. Keep `functional-retention`, its Python entry, Dapr runtime, timeouts and source behavior intact. The proposal SHA-256 covers the serialized scratch manifest. Future evidence binds the actual committed raw bytes. Commit the new net11.0 xUnit v3 MTP executable and its test sources under `tests/Hexalith.Memories.Platform.CandidateTests/`. Use the same-named csproj, one package profile, only the two private Contracts package references plus the test framework. No filters, fallback, extra profiles or Python wrapper.

The future protected consumer must use `hexalith-module test --manifest module/hexalith.module-manifest.v2.json --mode package --profile platform-candidate --candidate-request "$RUNNER_TEMP/signed-request.json" --ci-owner-receipt "$RUNNER_TEMP/owner-receipt.json"`. Both paths are private and external to the checkout. The request comes only from the independent issuer. Omission selects baseline diagnostics. Execute the measured DLL once with `dotnet <entry.dll> --results-directory <fresh-private-directory> --report-xunit-trx --report-xunit-trx-filename native.trx`. Measure its actual entry in `candidate/release/bin/<id>/release/<id>.dll`. No rebuilding at launch. Separate deadlines are 600 s from environment request through readiness and mandatory tasks, 300 s from execution start and 90 s for stopping/report processing. Bound requests to 10 s and the search loop to 120 s within execution. No deadline extends a hold.

1. Select the ordinary Memories → EventStore dependency plus a **suite-scoped** released Tenants fixture in the authenticated closure. The pinned cold resolver selects just EventStore and Memories. Keep this ordinary source closure unchanged. Wait for the gateway, both Tenants services, four Memories services, Dapr, run-scoped Redis/vector and graph stores, telemetry dependencies and catalog activation. Use the existing bound Tenants bootstrap, create the canonical 20-character synthetic tenant and add the test subject as a tenant reader. Require Tenants readback and completion of the declared `create-synthetic-tenant` task, which may confirm the existing tenant.
2. Separately provision Memories through the runner's private sidecar endpoint. Adapt [owner preparation](../../src/Hexalith.Platform.Composition/PlatformNativeTestPreparation.cs#L185) under a dedicated Memories guard with a run-only `TenantProvisioning` identity. POST relative `tenants` with that tenant, synthetic name and three vector dimensions. Require 202. Poll `tenants/{tenantId}` until that exact tenant is Active. Only the preparer can provision. Have a Memories-owned startup fixture call `CaseService.CreateCaseAsync` once for this tenant, using the existing bound workload. This accepts `CreateCaseCommand`, issues a canonical uppercase ULID and schedules `CaseCreationProjectionWorkflow`. Wait for the projected active case before native execution. Use name `candidate-` plus the first 16 lowercase hex digits of SHA-256 of UTF-8 dataIsolationId. Never create cases through the declared query, write stores or grant the tests preparation privileges.
3. Consume the validated v1 descriptor at `HEXALITH_TEST_ENVIRONMENT_PATH`. Check policy, run/attempt, fresh owner, composition, catalog instance, package mode, synthetic tenant, data/resource/catalog scopes, readiness and required startup outcomes. Use a test-local BCL reader for exactly one `DaprInvocation` binding on resource/module `memories`, endpoint `dapr-invocation`. Require the runner's observed loopback URI with prefix `/v1.0/invoke/memories/method/api/v1/`. Read `HEXALITH_TEST_ENDPOINT_CREDENTIALS_PATH` separately. Apply [all v1 private channel checks](../../docs/contracts/test-environment-v1.md#runner-handoff), including owner-only file, schema, run, isolation, tenant, endpoint name and exact URI. Keep its `dapr-api-token` on both clients. Resolve only relative paths inside that prefix. Disable proxy, cookies, redirects, Basic authentication, target overrides and path escapes. Use the separately issued `HEXALITH_G4_ACCESS_TOKEN` scoped to Memories for authenticated requests. No gateway agent bearer, `APP_API_TOKEN`, operator, provider or workload credentials reach the tests.
4. **Hexalith.Memories.Platform.CandidateTests.IngestSearch.FindsAcceptedItem** uses that subject and tenant. GET `tenants/{tenantId}/cases?name=<urlencoded-name>` and require exactly one active match. Generate one fresh `MonotonicRecordIdGenerator.NewId()` from AccessTelemetry.Contracts. Send one authenticated POST `ingest` with the Contracts V1 `IngestionInput`, File, text/plain, synthetic file URI `file:///<id>.txt`, UTF-8 marker bytes `candidate<id>`, subject as IngestedBy and the ID as IdempotencyToken. Require 202 and nonempty InstanceId, MemoryUnitId and OperationId. Poll authenticated GET `search?tenantId=<tenant>&caseId=<case>&axis=syntactic&query=<marker>` every 2 s. Retry only valid 200 responses awaiting projection. Require a SearchResult hit matching the returned MemoryUnitId, source URI, case and marker in ContentSnippet. Empty, unrelated, wrong-case, degraded or late results fail. Never retry ingestion.
5. **Hexalith.Memories.Platform.CandidateTests.IngestSearch.RejectsAnonymousSearch** uses a fresh invocation client and GET `search?tenantId=<tenant>&axis=syntactic&query=<fresh-marker>`. Omit only the bearer. Require HTTP 401 with `WWW-Authenticate: Bearer` and no hits or data. A Dapr or app-channel refusal, redirect, 200 with zero results, unrelated routing error or timeout fails the test. Neither test depends on the other's data. Both must pass on every fresh run.

### Test identity and retention

Each non-parameterized fact has the exact ordinal ID `TestMethod@className + "." + TestMethod@name`. Join the single UnitTest definition and its Execution to UnitTestResult by testId and executionId, require the exact measured codeBase and matching testName. IDs from discovery, display text alone, GUIDs or summary counts are insufficient. Reject wrong attempt, duplicate, extra, missing, skipped, failed or replaced tests, early exit, stale TRX, conflicting counters or absent completion. Require zero native exit and counts (required, executed, completed, passed, failed, skipped) = (2, 2, 2, 2, 0, 0). The offline probe intentionally fails the two facts with a fixed reason. It verifies report transport and load paths only.

Use SHA-256 prefixed `sha256:` with lowercase hex. Encode records as UTF-8 JSON, sorted ordinal ASCII keys, no insignificant whitespace/BOM/newline, integer seconds and booleans, arrays in specified order. Hash file bytes without normalization.

* Required set is the exact sorted nonempty `requiredTestIds` array. The hex digest is `a95686633dd1b572df7c0f68ace377f57ea41d5c4ea06bbcd773d03870237a51`.
* Suite ID is `platform-candidate`. Hash the record containing `profile`, `manifestSha256`, `projectSha256`, `sources` (ordinal repository-relative path → raw hash for tracked suite sources and effective imports), `entrySha256`, `requiredSetSha256` and `mapping` (ordered [className, method, ID] triples). Use bare lowercase hex inside these records.
* Hash configuration as a record with `configuration` from the inventory, `profile`, `argv` (exact native tokens above with attempt paths), `runtimeConfigSha256`, `depsSha256`, `mappingSha256`, `composition`, `catalog`, `isolation`, `run` and `endpoint` from the resolved plan. Include no secret values. Freeze protected declaration before execution. Independently derive executed digests from the actual process, loaded entry, exact inputs and inspected attempt-bound report. Unknowns remain `not-yet-populated`. Never manufacture completion from a launch failure.

## Artifact-to-process matrix

The inventory is normative for this design. Expand each `loads` key through `processes` to the exact managed entry name and v1 role. Service entries, model, reader and gateway use `composed-host`. Client uses `mcpcli`. Suite uses `tests`. The separate runner process is `Hexalith.Builds.Module.Cli`. It needs independent qualification and cannot satisfy any consumer cell. Require each listed pair separately. Observe all additional owner loads and reconcile the independent inventory before enrollment. An unexpected or absent pair blocks the run. These are test targets. Service startup still needs verification.

All candidate IDs below have prefix `Hexalith.Memories.`. Use the inventory's project paths and dependency order. Use Release and the pinned family version 4.3.0 with exact candidate repository, commit, run and attempt. The version is a restore coordinate. No released Memories body is acceptable.

| Order and artifact | Kind and proof | Required processes and use |
| --- | --- | --- |
| 1 Contracts | contracts, private package | Server request and result DTOs, domain ingestion command, clock and telemetry health serialization, model tenant registration readback, reader schema, gateway typed command, client inspection, suite DTOs |
| 2 AccessTelemetry.Contracts | contracts, private package | Server telemetry writer, clock attestation, telemetry validation, client inspection, suite monotonic idempotency ID |
| 3 Telemetry | server library, private package | Server, clock and telemetry call AddServiceDefaults → ConfigureOpenTelemetry → AddOpenTelemetryExporters → InMemoryTelemetryEnvironment.IsEnabled even when capture is off |
| 4 ServiceDefaults | server library, private package | Same three service hosts register defaults and map readiness |
| 5 EventStore | server library, private package | Server dispatch, domain aggregates, reader route declarations, gateway owner schemas |
| 6 EventStoreExtensions | extension, private package | Domain registration, reader adapter factory, gateway idempotency registration |
| 7 AccessTelemetry.Clock | service DLL | clock signs attestations |
| 8 AccessTelemetry | service DLL | telemetry receives lifecycle batches |
| 9 DomainService | service DLL | domain handles the bound acceptance command |
| 10 Server | service DLL | server runs the authenticated HTTP path and projections |
| 11 Platform.CandidateTests | test DLL | suite runs both facts through the measured MTP entry |

* Builds' `CandidateRelease` requires tracked, regular, owner-relative projects outside references, unique IDs, catalog pins for packs, and dependency order within stages. A `service`, `test`, `tool` or `other` row cannot supply a NuGet boundary. Change every local dependency in this branch to a package, including library-to-library edges. Set the selected catalog before standalone defaults. Route the entire owner prefix only to the new attempt's private feed. Reject stale cache, project edges, unlisted packages and released images for this owner. Check archive SHA-512, nuspec ID/version/repository/commit and SHA-256 of `lib/net11.0/<id>.dll` against the produced and loaded file. Measure each entry DLL and require its run-owned path and bytes. Use the same sealed mapping for every restore/build/launch.
* AccessTelemetry.Contracts currently has `IsPackable=false`, three direct project consumers and no catalog or Platform lock row. Keep its kind `contracts` and all three roles. Memories must supply a package-capable private branch. Builds must independently admit exactly this additional package at the selected family version in its candidate catalog projection, including the version map passed to CandidateRelease. No change to the published catalog. PlatformCandidateProof must verify all six private archives and overlay their hashes in an attempt-only copy, including the missing ServiceDefaults and Telemetry rows. All noncandidate entries remain identical. Require the candidate DLLs at every use of a candidate ID. An unconsumed released row, such as Client.Rest, confers no fallback.
* The four service entries come from PlatformServerBindings.ReferenceProjects and the sealed service list. No Memories tool is consumed. Cli, Mcp, AppHost, Web, Client.Rest, Redis and Aspire are outside the executable closure. The `runtime.extensions` entries describe configuration. The selected graph declares **zero** `runtime.eventStoreExtensions`. The private CatalogBuilder loads Memories.EventStore and Memories.EventStoreExtensions and the Tenants Contracts/Server pair. It admits the private lock, reads schemas, invokes adapter factories and writes a run-specific catalog and receipt. PlatformRoutingCatalogBootstrap passes those owner and adapter paths to the single Builds EventStoreHost seed. EventStore's RunScopedRouteCatalogGateway registers the actual adapters. Never count generation or the reader as a gateway observation. The disposable GatewayProbe exercises registration with that receipt. It cannot prove a running gateway. It exercises only registration and excludes the seed entry and remaining startup loads (EventStore Admin.Abstractions, Client, Gateway and Commons.UniqueIds) from its expected observations.
* Build the direct McpCli tool privately with its own Core and Mcp projects, the locked Abstractions package and the pinned catalog. Add two versionless, flagged package references to its **run-scoped** manifest. Run `dotnet Hexalith.McpCli.dll modules --strict`. ManifestLoader loads both packages. CatalogBuilder inspects module markers and skips unmarked assemblies. Verify the actual loads and that discovery still exposes no Memories operations. Existing Parties, Projects and Tenants Contracts are released client dependencies only. No private MCP, frozen CLI, new marker or eligibility change.
* The `released` array binds every selected Hexalith dependency to repository/commit, kind, Builds version, transitive edges, archive SHA-512, net11.0 member SHA-256 and process keys. Verify released archives before building, including EventStore 8.0.0, Tenants 8.2.6, McpCli.Abstractions 6.0.4 and existing client Contracts. Require model package admission and operator bootstrap, gateway HTTP/server/admin registration, SDK dispatch and readiness in services, reader catalog generation and client discovery. Commons.UniqueIds 3.0.10 supports operator and event identity validation. **Its measured archive has no Platform owner lock entry.** The offline value is diagnostic. Platform must obtain independent generated lock coverage and Builds must consume that binding before relying on it. Keep third-party and framework dependencies at the selected SDK/catalog resolution and retain each actual deps/restore graph.
* The `tools` rows identify support binaries outside the candidate library producer. CLI, Tooling, AppHost and gateway seed derive from the locked Builds package. Composition and private reader derive from the selected Platform revision. McpCli and its own two libraries derive from the root's exact direct client commit. Measure run-built Release outputs by project and DLL SHA-256, with the same producer and process checks. Do not invent a released nupkg for these entries. Each Tenants image uses the intake index digest in `images` at f7c7b7e6, resource tenants or tenants-api respectively. Verify tag, Linux/amd64 child manifest, config and actual run-labelled container. Never count an image pull as a managed DLL load. The operator runs the `startupTask` Python entry once from the Tenants release snapshot directory. Verify its SHA-256 against the owner commit and the packaged copy in `Declarations/module/tasks/`. The Platform-root task path is needed for manifest validation and cannot substitute for these bytes.

## Implementation dependencies and refusal tests

These are handoff tests for the owning repositories. They remain open until exercised in the indicated story.

| Owner | Required change | Reproducible check |
| --- | --- | --- |
| Memories, 3.14 | Track the exact local tool manifest, separate MTP entry and package branch. The probe selects the pinned catalog with `Hexalith1BuildPackageProps` and the existing server/domain switch `HexalithUsePublishedSdkForHostedTests=true`. Preserve the existing retention suite. Prepare the owner case through CaseService and wait for its projection. | Repeat the two selector calls from Select.cs.txt on the committed entry. Run isolated tests without Platform. Then run the signed fixture twice with fresh data. Check both named outcomes and no cross-run hit. Withhold readiness, task success or bearer and require refusal. |
| Builds, 3.14 | CompositionDeclarationClosure currently rejects supplied reference-owner drift. VerifyPlanClosure currently returns early for Memories. Before cold LoadForConsumerAsync, verify the authenticated repository/module, clean target tree, regular canonical manifest blob, test project and exact selected profile. Substitute just the active declaration in memory. Add the Tenants fixture only for this exact suite. Bind the raw source hash, complete ordered closure and fixture dependencies to decision, attempt, mapping and composition. Recheck at preparation, VerifyPlanClosure and AppHost replay. | Replay the same signed fixture at all three boundaries. Flip one manifest byte, alter Tenants, change the project or Platform gitlink, omit authority, change attempt and try ordinary package mode separately. Require a named failure each time. The other seven snapshot files and public lock must retain their bytes. |
| Builds and Platform, 3.14 | Extend the private catalog projection and authenticated overlay as above. Respect PlatformCandidateProof's Linux Development and selected-package constraints. Require the same lock in model and reader. Propagate observation inputs to every service and the seed even without a generated extension project. | Rebuild with the proposed library edges. Compare restore graph and all archive members. Substitute a same-version cached DLL, hide each service, change each image digest, omit the gateway seed hook or replace the reader lock. Fail by affected ID. Run a concurrent baseline with a separate cache. |
| Platform and Memories, 3.14 | PlatformLocalProfile currently iterates extension inputs for each Memories server. Scope the twelve new Server inputs to server only. Resolve the two private keys together from the same run-owned RSA pair and gateway SPKI as PlatformRoutingCatalogBootstrap, with distinct proof purposes. Bind both gateway AppIds and command audience to eventstore. Bind WorkloadIssuer workload memories, lifetime 120 s, SDK prefixes `eventstore-audience.` and `eventstore-operation.`, run-owned client ID, its private secret and explicit realm token endpoint. Require the existing workload allowlists. | Evaluate the exact input delta from replay with the isolated realm. Validate both proof purposes, three declared read domains and token acquisition. Mismatch keys, omit the secret or supply a foreign endpoint one at a time. Refuse before service use. Check other hosts and retained output for absence of private material. |
| Platform and Builds, 3.14 | Supply a dedicated owner preparation and private REST credential. Present preparation is Parties-specific. The current native scope selects public gateway domains, Memories operations are internal/UI-only and NativeTestExecutor rejects an empty scope (HXT009). Provide an authenticated owner REST scope for the declared surface, tenant and short-lived synthetic subject. Keep agent scope and operations unchanged. | Verify the separate tenant provisioning and projection readbacks. Refuse foreign scope, wrong audience, expired bearer, missing sidecar credential and mismatched URI. A transport 401 must fail the refusal test. Verify no gateway operation becomes agent-executable. Keep v1 Dapr endpoint credentials separate. |
| McpCli and Builds, 3.14 | Project the run's flagged references and use strict discovery under the observation hook. | Repeat the client probe. Remove either flag or substitute the released Contracts at the same version. Require a named missing load or hash mismatch even when discovery exits zero. |
| Builds and CiCd, 3.15 | Agree on the managed caller and issuer boundary. Supply the separate protected opt-in consumer with fresh issuer and consumer proofs. Existing domain CI is read-only. | Exercise signed exact PR merge pair and authorized main release fixtures. Refuse unapproved, reopened, superseded or stale attempts and wrong caller/job. |
| Builds and Platform, 3.16–3.17 | Authenticate Builds adoption, Platform acceptance and integration qualification independently against the actual executing bytes and policy. Capture suite, producer, all observed loads and support binaries outside candidate control. | Replace each authority, result ID, report, loaded DLL and aggregate or per-artifact hash. Require refusal even if both submitted documents agree. Check actual Linux entry/PID mappings and retain prior observations through the last profile. |
| Memories caller, Builds and Platform, 3.18 | Only after authorization, qualify a fresh protected decision with verified approval, independent retention and exact cleanup. | Recheck current pending target and issuer-ordered latest attempt. Require no reuse, successful workflow, inspected raw inputs, reconciled first outcome and zero leftovers. Leave Story 3.9 blocked pending its own reconciliation. |

The [candidate policy](../../docs/contracts/candidate-and-attachment-policy-v1.md) and [environment contract](../../docs/contracts/test-environment-v1.md) apply unchanged. Run isolated tests first, then blocking real-service package integration on disposable Linux GitHub-hosted CI, pull-only and without staging or production credentials. Use a fresh owner. CI attachments stay within that exact job and require normal admission, immutable 1–14,400 whole-second holds (omission gives 1,800), separate clocks, withdrawal and access termination before cleanup. Preserve first outcomes, local failure retention and retryable CI cleanup on all paths. Retain classified redacted observations only. Every new decision requires its own run and explicit empty reuse lineage. Local, source, baseline, missing, cancelled, withdrawn, failed or reused evidence cannot qualify.

## Story 3.14 diagnostic runs

Keep the historical replay at its recorded inputs. The following commands also need
the sibling `builds`, `memories` and `mcpcli` worktrees with the implementation,
Docker on Linux amd64, the archived inputs and a local cache containing the 14 locked
Hexalith releases. The signed path can restore public dependencies from NuGet.
Run from Platform with no GitHub credentials or deployment secrets.

```sh
run-with-temp python3 -B eng/candidate-consumer/probe.py --implementation
run-with-temp python3 -B eng/candidate-consumer/signed_probe.py
run-with-temp env HEXALITH_DAPR_HOME="$HOME/.hexalith/dapr/cli-1.19.1-runtime-1.19.3" python3 -B eng/candidate-consumer/signed_probe.py --services
```

* The first command builds the 11 Release entries and checks the six private
  archives. It compares test, generic discovery, reader and registration loads,
  then checks that discovery without Contracts fails the comparison. Two failed
  native results are expected here because the runner handoff is absent. The
  separate baseline restores and two concurrent Redis Stack searches check
  cache separation and data isolation at component level.
* The second command uses the Builds test project's signed gate fixture. It
  checks the active declaration, preparation, AppHost replay, mutations, all
  25 inventory entries and observed McpCli loads. It uses synthetic Git objects
  only under the wrapper and a local build of the changed runner on the 6.25.0
  source. Preserve the existing published tool and owner locks.
* The third command invokes the real command application through the test
  fixture, including the 600-second startup limit. It needs the local Dapr
  pair, Aspire, the released image registry and isolated service capacity.
  Count a success only after inspection of both native executions, the
  complete load matrix and cleanup. A concurrent released consumer restores
  into its own cache and checks both archive identities. Its separate Redis
  instance and the run-labelled Redis must each read their own temporary
  marker and miss the other. The owner Aspire test separately checks HTTP
  search isolation between active tenants.

The dedicated runner forms the AD-23 tenant from `a` plus the first 19
lowercase hex digits of the run ID. It uses the run's private store namespace
and run ID for ingestion writer exclusion and generation. No tenant is
shared. The Development operator grant binds only the run subject to Tenants
processing for the management domains under the system tenant.

Dapr emits collectible actor code inside the measured service namespace.
The hook recognizes the SDK builder and the service's own actor interface
during emission. No generated dispatcher or proxy can satisfy an inventory
entry. Unknown DLLs and mismatched consumers still cause refusal.

For Story 3.15 use the [exact suite invocation](#exact-suite) and the ordered
[consumer matrix](inventory.v1.json). Exercise the [refusal cases](#implementation-dependencies-and-refusal-tests)
with a fresh decision and private workspace each time. The fixture's synthetic
authority, commits and temporary tag are test inputs only. Never transfer its
signed requests or credentials to a workflow. Regenerate the supplementary
Commons pin with `run-with-temp python3 -B eng/candidate-consumer/lock_support.py`
only against the selected catalog and the signed published archive.

**Measured matrix amendment for the signed path.** In addition to every cell
in the historical v1 design, require these additional `composed-host` loads
observed during real gateway activation and tenant provisioning.

| Released member | Additional consumers |
| --- | --- |
| `Hexalith.McpCli.Abstractions` 6.0.4 | `Hexalith.Builds.Module.EventStoreHost` and `Hexalith.Builds.Module.AppHost` |
| `Hexalith.Commons.UniqueIds` 3.0.10 | `Hexalith.Memories.Server` and `Hexalith.Memories.DomainService` |

Builds checks the additional pairs during enrollment. Preserve all 25
artifact IDs, the member hashes and the original release lock. Include each
extra pair in the issuer's independent checks.

## Story 3.18 handoff

[comparison.v1.json](comparison.v1.json) compares both retained Story 3.14
diagnostic runs against the [design](inventory.v1.json) and the four additional
measured pairs above. Reproduce the report from Platform with the following
offline checks.

```bash
run-with-temp python3 -B eng/candidate-consumer/compare.py | cmp - eng/candidate-consumer/comparison.v1.json
run-with-temp python3 -B -m unittest discover -s eng/candidate-consumer -p test_compare.py
```

Each run has 25 assembly hashes and 75 observed pairs across nine processes.
The historical observer recorded eight client loads. The separate process
maps cover eight entries and omit McpCli. Neither historical run qualifies.
Obtain fresh Linux process evidence including the actual McpCli PID, the
reader and the running gateway. Verify both run-labelled Tenants containers
against the exact intake index, Linux manifest and config. Require all six
private archives and 14 released archive pins. Use the reviewed revisions,
current locks and process outputs for the new attempt.

The independent encoding example lives in Builds at
`test/fixtures/module/candidate-observations-v1.json`. The report records its
canonical SHA-256 and the three expected digests. The Python vector and
Builds `DigestsMatchIndependentPlatformVector` use the [suite rules](#exact-suite)
above. All vector paths and candidate hashes are synthetic. Effective paths,
source hashes, mapping, endpoint, clock limits and isolation belong to the
new run. A change to the owner fixture settings requires review of the
configuration digest, all source and import pins, the test entry, runtimeconfig
and deps file hashes. Never install the fixture as enrollment.

Freeze the reviewed suite and artifact inventory in Builds before release.
For the five `Suite.EntryIdentities` values use `platformAcceptance` for the
two packaged hosts and `reviewed` for CatalogBuilder, generic McpCli and the
test executable. Use `reviewed` for `RuntimeConfigSha256` and `DepsSha256`.
These names select fixed [independent measurements](../tool-qualification/README.md#memories-measurements).
Any literal digest must match its authority. Keep all other pins concrete.
The gate resolves these values before launch and again during validation.

Rebuild independently twice with the exact source, SDK, package graph and
worker checkout path (`/home/hx-candidate/job/source`). Generated test code
can depend on that path. Use fresh run IDs, private feeds, caches and outputs.
Compare the DLLs, private archives and test runtimeconfig and deps files byte
for byte. The candidate producer fixes the private ZIP timestamps before
restore. Released packages stay byte-exact. The controller must still observe
distinct attempt-bound evidence. Stop on any drift or missing review.

After separate authorization, use the protected Builds consumer job only.
The execution account transports the authenticated first outcome. The separate
controller account verifies and retains it under `RUNNER_TEMP/protected-candidate`
before finalization. After exact-down cleanup, the controller rechecks job,
revision, MAC and submitted producer, then supplies its own aggregate and
member map. The validator reads the controller's original through the existing
authority pipe and protected path. Never upload that directory or its key.
Keep the original descriptor, result, public producer, cleanup record and
authorized evidence references for the later independent comparison.

The controller runs this command from its verified tool directory with the
fresh request outside the checkout and the gate transport already provisioned.

```bash
dotnet tool run hexalith-module -- validate-result \
  --candidate-request="$RUNNER_TEMP/candidate-policy/request.json" \
  --environment="$GITHUB_WORKSPACE/TestResults/candidate/test-environment.json" \
  --result="$GITHUB_WORKSPACE/TestResults/candidate/test-result.json" --output=json
```

Require exit 0 and `validated` for the latest pending decision. Retain the
workflow conclusion, termination and zero-leftover cleanup separately. Recheck
the tool authorities, approved caller and resolved revisions before use.
Story 3.9 remains blocked pending the authorized live proof.
