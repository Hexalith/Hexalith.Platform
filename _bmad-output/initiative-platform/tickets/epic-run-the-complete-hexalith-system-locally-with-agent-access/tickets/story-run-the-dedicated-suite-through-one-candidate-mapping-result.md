---
title: "Run the dedicated suite through one candidate mapping"
ticket: 14
status: built
interactive: true
review: high
review_model: "session-model fallback"
baseline_revision: "47f0ebe5f4ccd7b88bab8c9869e869fafd4c9d0e"
---

# Story 3.14 local result

**Built locally.** Two fresh signed fixture runs on the final source passed both measured Release tests. The positive test accepted one real ingestion with HTTP 202 and found the exact projected item by syntactic search. The anonymous request retained the Dapr channel credential, omitted the user bearer and received the application’s HTTP 401 challenge and exact problem document. Story 3.9 remains blocked pending independent live qualification.

| Final fixture | Run ID | Harness time | Native TRX | Verified loads | Cleanup |
| --- | --- | ---: | --- | --- | --- |
| `services31` | `8c92301a7dc7458fb247765ac7e5f1ce` | 167.704 s | 2 passed | 75/75 | Empty |
| `services32` | `ff0e26c28244443ba1c10bab18ebe933` | 166.402 s | 2 passed | 75/75 | Empty |

Each run used a distinct mapping, attempt, private feed, cache and store. The runner verified 25 member identities in nine consumers. I separately hashed all six private archives per run against the sealed handoffs, verified both Tenants image identities and checked the same-version baseline restore. Each Redis instance saw only its own marker. Both final runs overlapped and used independent released baselines. The machine-readable record retains the full per-run loads, digests and fixture revisions. Intermediate attempts are diagnostic history only.

## Inputs and handoff

The [design](../../../../../eng/candidate-consumer/README.md#story-314-diagnostic-runs) and [inventory](../../../../../eng/candidate-consumer/inventory.v1.json) specify the downstream invocation, matrix, refusals and timeouts. The amended 75 pairs include the observed gateway and model loads of released McpCli.Abstractions 6.0.4 and the server and domain loads of Commons.UniqueIds 3.0.10. [Local observations](story-3-14-local-observations.json) record the profile, both required names, fixture revisions, SHA-256 measurements, SHA-512 archive identities and Tenants registry identities. Keep hashes from different attempts separate. Use the final signed entries for the full runner-observed matrix. The externally sampled process maps can miss short-lived processes. The offline gateway row covers adapter registration only. The separate Linux process samples under signedFixtures cover the running gateway, model, domain service and server. Compare each sample only to the same attempt and the locked releases.

| Repository | Input |
| --- | --- |
| Platform | Started at `47f0ebe5f4ccd7b88bab8c9869e869fafd4c9d0e`. Signed fixture overlays the selected `504e7ebf429db1c8c3ef6599db01f528dcb1c13d`. |
| Builds | Published 6.25.0 at `4abb324547789db4f304f0a56fda67b3f90f1866`. Apply source and test changes from the sibling relative to `29b3dcba9735912b0e321dc5b2287313eb6d490e` in a disposable copy. The test runner and AppHost are local diagnostic builds. Temporary diagnostic runs additionally sampled Linux mappings and captured only frame names, line numbers, numeric response status and filtered service error classifications. The gateway seed comes from the hash-checked published tool. |
| Memories | `a276183a4dcd3d92202ba6265d991620ff904448` with working changes. Uses the same profile base and direct pins as the design plus owner telemetry changes. |
| McpCli | Changes from `ec3c91586d5095e35a9cc12a84879f036ebc9d84` applied to the owner's direct `f2a3fd9b28af6323a78e4e3c541544a2d5892d43`. |

An independent concurrent update captured partial Platform work in `a3a42288` and `9bdcc4ed`. Other concurrent changes updated gitlinks and current tuple metadata, including `576d6c5b` and `10685157`. The latter moved the Builds gitlink to `03c4106e`. I made no commits in the shared repositories, published or pushed nothing and made no workflow or pin changes. I left concurrent updates in place. The Memories checkout also advanced by a documentation-only change after pickup. The tool manifest, published tool and owner lock bytes and declaration snapshots compare equal to the starting Platform files. Do not use the moving workspace as proof of the adopted tuple.

For Story 3.15 use the existing protected issuer and a fresh private request and receipt. Select exactly one profile with no filter or reuse. Run the isolated owner checks first. Only the disposable test issuer has exercised this command. Live CI is outstanding.

```sh
hexalith-module test --manifest module/hexalith.module-manifest.v2.json --mode package --profile platform-candidate --candidate-request "$RUNNER_TEMP/signed-request.json" --ci-owner-receipt "$RUNNER_TEMP/owner-receipt.json"
```

## Verification & AC Proof

Paths below start in the named repository. Builds runtime and policy paths start in `src/libraries/Hexalith.Builds.Tooling`. Platform C# paths start in `src/Hexalith.Platform.Composition`. P, S and R denote the three local commands in order below.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R3 · Execution | Memories module/hexalith.module-manifest.v2.json:1016, Builds Runtime/CompositionStartupTasks.cs:210 | P, R, ChangedTaskIsRefusedAsync | Both profiles selectable. A changed tenant task was refused. R started the measured Release entry after all resources and owner preparation were ready. |
| R10 · Handoff | Memories tests/Hexalith.Memories.Platform.CandidateTests/CandidateSession.cs:44, Builds Runtime/NativeTestExecutor.cs:576 | P, R | Both methods rejected absent handoff. R passed the private channel checks on both native paths and received the exact application refusal through Dapr. |
| R3 · Behavior | Memories tests/Hexalith.Memories.Platform.CandidateTests/CandidateOperations.cs:14 | R, IsolatedTenantsIngestAndSearchConcurrently, AnonymousSyntacticSearchReturnsOnlyTheApplicationChallenge | Passed real HTTP acceptance, exact projected hits and Bearer 401 with the specified problem body. |
| R5 · Declaration | Builds CandidatePolicy/MemoriesCandidate.cs:130, Runtime/CompositionDeclarationClosure.cs:116 | S | Signed cold, prepared and AppHost closure identities agreed. Only EventStore, Memories and Tenants selected. |
| R5 · Refusal | Builds Runtime/CompositionDeclarationClosure.cs:280, CandidatePolicy/CandidateRelease.cs:98 | P, S | Refused ordinary drift, changed Platform gitlink, owner, project or Tenants bytes, removed proof and wrong attempt. |
| R5 · Mapping | Builds CandidatePolicy/CandidateRelease.cs:47, Memories project files | P, S | 11 Release entries, six packages at 4.3.0 and 14 released dependencies. Private feed and cache. No project edges. Substituted released Contracts refused by ID. |
| R7 · Composition | PlatformAppModel.cs:524, PlatformLocalProfile.cs:74 | R, CandidateAloneBindsMemoriesToTheSyntheticTenant | Started the actual gateway, Server and DomainService. Sampled all their required assembly names. The scoped actor grant enabled real bound Tenants bootstrap, followed by active Memories tenant and projected case readback. |
| R8 · Catalog | PlatformCandidateProof.cs:97, PlatformRoutingCatalogBootstrap.cs:138 | P, R, PrivatePackageLockRefusesChangedBodiesAtEveryBoundary | Private reader observed Contracts, EventStore and EventStoreExtensions. Verified all six private rows, unchanged other rows and public lock. |
| R16 · Client | McpCli src/Hexalith.McpCli/Build/CandidateContracts.props:7, Builds Runtime/PlatformManifestCommand.cs:267 | P, S | Strict discovery loaded both candidate Contracts in the generic process. No Memories operations exposed. |
| R5 · Completeness | Builds CandidatePolicy/CandidateRelease.cs:192, PlatformCandidateProof.cs:131 | S, RefusesExtraPackagesAndProjectEdges, private lock test | Extra project/package, changed archives, services and test entry refused. The runner observed all 75 required process and artifact pairs during native verification. |
| C1 | Memories src/Hexalith.Memories.Server/Hosting/CandidateCaseFixture.cs:11, PlatformNativeTestPreparation.cs:193 | P, owner fixture | Owner creates the case and asserts outcomes. Platform wires its resources. Retention remains a source profile. |
| C2 | eng/candidate-consumer/signed_probe.py:24, Builds Runtime/SelectedNativeTestReport.cs:363 | S, R, RequiresMeasuredNativeResults | Test-only signed transport. Local outcomes cannot qualify a decision. No live CI, workflow or release action. |
| R3, R10 · Suite | Memories tests/Hexalith.Memories.Platform.CandidateTests/IngestSearch.cs:4 | P, R | P produced two expected failures without a descriptor. R produced two passes in the inspected managed TRX. No skips or extra IDs. |
| R5 · Selection | eng/candidate-consumer/Signed.cs.txt:62 | S | Authenticated selection and byte mutations exercised. Ordinary snapshot equality preserved. |
| R5, R7, R8 · Map | eng/candidate-consumer/Signed.cs.txt:118, Platform tests/Hexalith.Platform.Composition.Tests/MemoriesCandidateTests.cs:47 | P, S, R | Replaced cached package and each service body separately. All 25 member hashes matched the sealed handoff for each passing process matrix. |
| R16 · Client (negative) | eng/candidate-consumer/probe.py:290 | P | Rebuilt client without discovery references. Command succeeded and measurement rejected missing AccessTelemetry.Contracts. |
| Concurrent baseline | eng/candidate-consumer/isolation.py:84, Memories tests/Hexalith.Memories.IntegrationTests/Ingestion/CandidateOperationsTests.cs:18 | P, owner Aspire test | Concurrent caches resolved distinct same-version archives. Separate Redis Stack instances rejected each other's marker and were removed. Two real tenant flows rejected cross-hits. R also checked separate NuGet mappings and simultaneous signed-run and baseline Redis instances. The baseline uses a released package consumer and independent Redis. The separate API check uses the owner Aspire fixture. This does not claim two simultaneous full Platform deployments. |

## Local commands

```sh
run-with-temp python3 -B eng/candidate-consumer/probe.py --implementation
run-with-temp python3 -B eng/candidate-consumer/signed_probe.py
run-with-temp env HEXALITH_DAPR_HOME="$HOME/.hexalith/dapr/cli-1.19.1-runtime-1.19.3" python3 -B eng/candidate-consumer/signed_probe.py --services
```

The measured entry is `candidate/release/bin/Hexalith.Memories.Platform.CandidateTests/release/Hexalith.Memories.Platform.CandidateTests.dll`. Preserve the exact MTP arguments in the [suite design](../../../../../eng/candidate-consumer/README.md#exact-suite). The two required IDs are `Hexalith.Memories.Platform.CandidateTests.IngestSearch.FindsAcceptedItem` and `Hexalith.Memories.Platform.CandidateTests.IngestSearch.RejectsAnonymousSearch`. Neither entry starts an AppHost. The independent Memories integration project supplies its own existing Aspire fixture. The historical replay uses the 3.13 checkout because the Works reference has since changed.

## Supporting checks

The retained local log directory is `../platform-story314-checks` relative to Platform. `invocations.txt` records the disposable clone and class filters. Tests used .NET 11 Release except the Builds test project and local diagnostic hosts.

* Memories isolated tests passed 797 Contracts, 22 DomainService, 324 EventStore, 267 AccessTelemetry and 4,970 Server tests. The targeted 180 server tests passed after adding the application refusal. Separate real checks passed 63 syntactic search and five index tests, two Aspire ingestion workflows and one concurrent owner test with both HTTP assertions. The independent owner test used the application port with the fixture's receiver header, in-memory command store and a short-lived tenant bearer. It passed again after adding HTTP status diagnostics. R verifies the sidecar transport and signed handoff separately.
* McpCli Manifest passed 505. CLI ran 1,054 including 23 skips. Core ran 1,237 including five skips. No failures. The new private discovery path also ran through the actual generic executable with `modules --strict`. Its fresh `MCPCLI_HOME` avoids a stale local v1 profile.
* Builds selected 418 passing candidate, startup, closure, native, catalog, mapping and client tests with analyzers enabled. After closing the producer graph, checking Dapr-generated assemblies and testing a digit-leading run ID, the updated run passed 421 selected tests. S passed with archive substitution, restoration and process verification. It requires the 14 signed release inputs to be available locally before private restore.
* Platform `python3 -B eng/verify-platform-pins.py` and 33 focused composition tests passed in the clean `9bdcc4ed` checkout with 6.25.0 and the published tool layout. The latest targeted run passed 106 composition, local realm and operator realm tests with a grant limited to the exact run operator for Tenants processing. Four contract mirror tests passed. Historical mutation replay passed 16/16 at `6a870ca2`. Direct replay against the moving tree refused prior Works drift.
* Two broader Platform runs were cancelled after failures with an absent or incorrectly laid out published tool and mixed checkout inputs. They also showed unrelated Works root-location failures. A focused overlay run had one failure requiring a clean exact checkout and one opt-in skip out of 237. The clean rerun passed the affected transport test. The complete Platform suite is **not green** on this workspace.

## Review

High depth, four independent passes and one fresh gap sweep with session-model reviewers. Covered control flow, cross-repository calls, tests and standards. Confirmed findings led to stricter selection and replay, producer edges, release pin checks, private client ABI and home, task bytes, realm permissions, tenant dimensions, admission scope, native report joins and result filtering. The sweep caught the missing fixture schema and packaged gateway layout, a gap in producer graph checks and a mistaken assumption that a refused suite must load the DTOs. The negative probe now reports only measured loads. The live gateway additionally loaded McpCli.Abstractions at SHA-256 `ff775118056c01a0cf38c891bcb3d7972c2774c7902178ee68605a02286d4847`. The signed replay with four additional consumers passed. Runtime probing also identified collectible Dapr proxy and dispatcher code. Builds checks the generating actor SDK stack, interface and service assembly. Dynamic code contributes no artifact evidence and mapped DLLs remain subject to the full inventory. Full success still requires every inventory pair. No findings rejected.

Ruling: Use the owner's Development embedding client with a candidate-only deterministic three-dimensional model. It matches the test tenant without contacting a provider. The published provider dimensions remain unchanged. Semantic quality remains outside this flow.

## Service diagnosis

* The early signed attempts reached catalog activation and then stopped at `HXR027` on the real bound `BootstrapGlobalAdmin` submission. The EventStore process assertion lacked the operator binding needed by Tenants. The new grant allows only the current run's operator, the Tenants audience, system tenant, two management domains and process operation. The next run reached readiness.
* `services19` exposed additional real release consumers. `services20` and `services21` reached the Dapr actor code generator. Each refused unknown loads with `HXP301` before native execution. The measured matrix now requires the four additional release loads. The candidate actor code path requires live SDK emission from an actor interface defined by the measured service. File-backed code and inventory entries always undergo identity checks.
* `services22` matched all 75 pairs to the 25-entry handoff in one run. Both Tenants containers carried the run label and matched the selected Linux child images. The anonymous native ID passed. `services24` localized the positive failure to HTTP 400. A raw run prefix could start with a digit. The AD-23 identifier now begins with `a` followed by the first 19 lowercase hex characters of the run ID.
* `services23` and `services25` obtained HTTP 202 and valid search responses without a matching projection before the 120-second limit. In `services25` the activity failed in `EmbeddingProviderDefaults.ValidateAndGetRegisteredModelName` before the deterministic client returned vectors. The default model did not support the three-dimensional index. A candidate-only model now registers that dimension. The run-scoped ingestion generation uses the full run ID and the private store scope as its writer exclusion reference. The earlier-input repeat `services26` reached the same search timeout.
* `services27` passed the syntactic checks but the temporary export missed the new model registration. The semantic index reported a schema mismatch. I corrected the file list and excluded that attempt from final verification.

* `services28` was the first clean pass with the registered model. The subsequent attempt `services29` stopped before native execution at `HXR027`. Catalog activation had completed but the last Tenants observation was unhealthy when the command returned HTTP 500. The candidate now waits for gateway and Tenants health, including their two Dapr sidecars, before the single bootstrap submission. It uses the original startup deadline. No write retries were added. The overlapping pre-change run `services30` passed. Only subsequent runs include the new health wait.

## Remaining blockers

Only the local signed harness has exercised the dedicated package profile. Story 3.9 still requires protected exact-source live qualification. The changed runner, module and generic CLI sources are local. Story 3.15 must supply the independent protected decision, retain producer evidence, repeat the refusal vectors and verify cleanup on fresh GitHub-hosted CI. The live gates in 3.15–3.18 remain independent.
