---
epic: 1
date: 2026-10-22
verdict: accepted-with-open-items
criteria: declared
headless: false
phase: complete
---

# Epic 1 retrospective: Develop a module against its minimum environment

The declaration-driven source-development mechanism, published tool and reference-module integration have substantial retained evidence. Epic-wide acceptance remains **rejected** on the machine assessment: the declared active-root mapping contract still depends on the checkout directory name, and the published enrollment instructions omit the required Platform executable-binding handoff. These are F1 and F2 below. All stories being marked done does not establish that these cross-story obligations closed.

Existing human decisions on package-mode refusal, historical live-proof limitations and owner-led enrollment remain explicit accepted boundaries. No new human epic acceptance override has been recorded. Remediation is proposed; this retrospective changes no product source, owner repository, frozen spec or story status.

## Epic summary

Epic 1 was explicitly selected by the user. Sprint mode; all 13 scoped story keys are `done`, with `pending_stories: []`, as reported by `sprint_status.py detect-epic --epic 1`. The epic lifecycle key remains `in-progress` and its retrospective key is `optional` at the start of this run.

The reviewed Platform range is `f043a2f242762233091abdaa5bbe1ab777bd0f12..9a43e1a`: the left endpoint is Story 1.1's recorded pre-implementation baseline (its first implementation commit is included); the right endpoint integrates the last Epic 1 follow-up. Current audited HEAD is `3b4151d`, whose subsequent changes belong to the shared Story 5.4 work. The Builds range is `520abb5898ad44b30c0744e707b53cd94741e6b1..4248b8c70cb35ba79fdd7e4dd63049d4c73211a0` (v4.35.2). These ranges include concurrent work; counts are range-wide, not Epic 1 productivity measures.

| Evidence | Available and checked scope |
| --- | --- |
| Declared intent | `planning-artifacts/epics.md:868-1288`, all 13 `spec-1-*.md` stories, `../../archive-v6/epic-1-context.md`, Platform architecture spine and PRD |
| Delivery state | Sprint script: `story_count: 13`, `pending_stories: []`; all 13 story frontmatters also `done`, with no unchecked task boxes. The script's `done_stories` array includes other epics, so only scoped keys/count were used. |
| Git history | Script evidence: Platform 262 commits, 11 merges/11 measured; Builds 198 commits, 27 merges/12 measured. Non-merge churn and first-parent merge churn are kept separate. Builds side-branch merges are unmeasured; no claim of exhaustive merge-only coverage. |
| Owning repositories | Exact before/after gitlinks for Builds, EventStore, Memories, Tenants, McpCli and Parties are retained in `../../../implementation-artifacts/evidence/epic-1-retro-2026-10-22/aggregate-measurements.json`. Builds received full script attribution; other owners received targeted primary-file/evidence checks, not whole-history reviews. |
| Release and runtime records | `../../../implementation-artifacts/evidence/1-10` through `../../../implementation-artifacts/evidence/1-13`, Story 1.9 specification verification records, SM-2 records, per-story review decisions and deferred-work ledger. Latest accepted tool is `4.35.2+4248b8c…`. |
| Process evidence | Story implementation/review logs and retained owner decisions exist. Complete original conversation/session logs are not present in the project; process analysis is restricted to explicit retained records. |
| Prior retrospective | None: Epic 1 is the first epic; no existing retrospective or sprint action list. |
| Workspace caveat | Preexisting dirty Builds `Props/Directory.Packages.props` is preserved. Current local builds consume that working copy; they are not clean release-source qualification. |

Raw full diffs were staged in a unique temporary directory. Review lenses use bounded Epic 1 code projections (Platform composition/entry/kit/tests and Builds tooling/CLI/schema/tests); concurrent custody, infrastructure and shared Story 5.4 code is excluded except at shared composition boundaries. No claim is made that the entire concurrent range was independently reviewed. Durable script outputs are under `../../../implementation-artifacts/evidence/epic-1-retro-2026-10-22/`.



Team discussion was not requested and was skipped. Three independent bmad-review lenses ran in parallel under the retrospective's explicit delegation instructions; aggregate responsibility/dependency checks were separately delegated. Raw findings were verified against primary files and consolidated below. No hypothetical minimum finding count was used to manufacture findings.

### Delivery and acceptance evidence by story

| Story | Evidence and limits |
| --- | --- |
| 1.1 Schema and validation | Current released CLI jointly validates the five real owner declarations with exit 0 (`../../../implementation-artifacts/evidence/epic-1-retro-2026-10-22/joint-manifests.json`). Story spec records schema, semantic and packaged-validator checks. No fresh full Builds schema suite was run here. |
| 1.2 Catalog authority | Catalog consumption and AppHost pair checks pass in the current Release build (`composition-build.txt`). In-range tools other than the exact pin remain an explicitly accepted compatibility caveat (Story 1.9 spec:79); this is not evidence of universal embedded-catalog parity. |
| 1.3 Active-root mapping | **Gap F1:** declaration-derived active identity was deferred until 1.5/1.12, but the final resolver still uses the directory name. Binding reproduction fails for the renamed active identity. |
| 1.4 Platform/package identity | Implemented local identity/range/catalog guards are covered by the story record and current source. Successful full package startup is not claimed: release-provenance refusal is an accepted boundary from 1.6. |
| 1.5 Real owner declarations | Five-owner joint validation passes now; real owner files exist. The reference-policy negative matrix exits 1 at a stale test-entry fixture (F4), so that matrix is not recorded as fully passing. |
| 1.6 Single Platform model | Current build and source-model checks execute. Package mode refuses mismatched/unreleased owner snapshots, per the explicit 2026-10-13 decision (spec:69,156). Ten current failing tests include obsolete package expectations (F4). |
| 1.7 Dapr conventions | Rendered ACL/subscription/component tests execute in the suite. Fresh live security fixture was attempted and timed out at its first permitted invocation; no current live-security pass is claimed. Historical live evidence remains historical. |
| 1.8 Readiness/debug/diagnostics | Retained real startup, deadline, cleanup and debugger records exist in story evidence. SDK Degraded/HTTP 200 is the owner's defined readiness behavior, not a new failure. Full current-pin startup/debug/edit was not rerun. |
| 1.9 Accepted release pin | Fresh current CLI prints `4.35.2+4248b8c70cb35ba79fdd7e4dd63049d4c73211a0`. Current suite includes passing pin/range/tag and published-tool kit checks; retained pass-5 publication/empty-cache evidence is in `evidence/1-13/README.md:7-43`. |
| 1.10 EventStore/Memories | `../../../implementation-artifacts/evidence/1-10/final-verification.json` and `../../../implementation-artifacts/evidence/1-11/memories-pinned-proof.txt` retain readiness/debug/cleanup proof at their recorded pins. These do not qualify every later owner revision. |
| 1.11 McpCli | `../../../implementation-artifacts/evidence/1-11/pinned-proof.json` and transcript retain offline breakpoint, mapped Debug DLL/PDB and cleanup evidence with 4.34.0. Connected execution remains Epic 3 scope. |
| 1.12 Parties | Owner-approved integration at Parties `45c033c` is retained (`../../../implementation-artifacts/evidence/1-12/approved-integration.json`). Original live candidates are unreachable and later deltas are annotated; the owner accepted that disposition (spec:73,132). Current kit enrollment still fails, including the real catalog-selector regression F3. |
| 1.13 Enrollment kit | Published 4.35.2 restore/static acceptance and five kit tests pass. **Gap F2:** following the guide does not register a new owner's executable binding before the run/debug recipe. Static PASS does not prove SM-2; template human gates correctly stay pending. |

## Findings

Each finding has an instance disposition and a prevention disposition. Prior deferred findings are carried by reference; the retrospective does not append duplicate entries to `../../deferred-work.md`.

### Architecture delta and spec reconciliation

**F1 — Deferred declared identity never joined the completed composition path.** Source resolution derives `activeIdentity = Path.GetFileName(activeRoot)` and creates the active source mapping under that name (`references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Workspace/WorkspaceRootResolver.cs:125-132`). Platform looks up the canonical declaration owner such as `Hexalith.Parties` and refuses if absent (`src/Hexalith.Platform.Composition/PlatformServerBindings.cs:31-35,57-63`). The same actual Parties declaration/project binds one server with identity `Hexalith.Parties`; substituting the resolver-derived `Hexalith.Parties-wt2` identity throws `parties/domain: project: mapped source project is unavailable` (`evidence/epic-1-retro-2026-10-22/root-identity-repro-output.txt:1-2`). This is a binding-level reproduction using current Release assemblies, not a full cloned-workspace launch. Duplicate-package guards also consume the directory-derived identity (`SourceMappingValidationTask.cs:113-130,174-178`).

The explicit Story 1.3 decision deferred declared identity until Stories 1.5/1.12 (spec-1-3:133; deferred-work.md:350-352). Those stories are now done, yet the integration remains absent. Parties' documented clone uses the canonical name (`references/Hexalith.Parties/README.md:28-29`), which explains the scope of its successful historical proof without proving arbitrary root layouts.

- **Instance: fix now, proposed A1.** Reuse validated v2 identity for standalone active roots and cover renamed roots and source/package duplicate detection; retain the documented legacy contract where applicable.
- **Prevention:** give prerequisite-dependent deferrals an explicit closure check when their destination stories finish. No new naming restriction is written into the spec.
- **Provenance:** adversarial and edge-case lenses independently identified this same boundary; consolidated into one finding.

**F2 — Enrollment guide omits Platform executable registration.** The guide proceeds from static adoption to `run`/`debug` for the active module (`docs/domain-module-enrollment.md:177-195`). The ordinary runner's default project map contains Parties, EventStore, Tenants and Memories only (`PlatformServerBindings.cs:11-20`); `Resolve` refuses an unregistered owner server even if its declaration and mapped source are valid (:57-63). `ComposeRun` constructs default options without exposing the caller-supplied `Projects` override (`PlatformAppModel.cs:71-99`). The starter/kit test checks declaration validity and static disposable workspaces (`DomainEnrollmentKitTests.cs:12-19,74-107`), so those passes cannot establish that a new Folders/Projects owner reaches the documented runtime step. Existing hard-coded domain registrations are separately acknowledged in the Story 1.12 deferral (spec:88).

- **Instance: fix now, proposed A2.** Document the Platform-owned executable/configuration/routing binding handoff before run/debug, identify its owner and the required acceptance record. Verify the handoff on the next real owner adoption rather than claiming static validation registers runtime projects.
- **Prevention:** follow the published guide from a module absent from the default binding table before calling the kit complete. This proposes a documentation/contract reconciliation; it does not automatically expand the declaration schema or add domain code to Platform.
- **Provenance:** adversarial lens, rechecked against the actual default caller and binding failure branch.

**F3 — The reference module's catalog fallback returned after adoption.** Current Parties `Directory.Packages.props:6-13` has file-existence-selected direct/sibling/ancestor Builds imports. The exact released 4.35.2 CLI now reports a failing `dependency-selectors` row for this file (`../../../implementation-artifacts/evidence/epic-1-retro-2026-10-22/current-parties-adoption.json`). Git status and the checked declaration/build-file hashes were unchanged (`current-parties-adoption-check.json`). This confirms the existing true-positive finding in `deferred-work.md:993-998` and the pass-5 release evidence (`evidence/1-13/README.md:31-36`). Other adoption failures from intentionally uninitialized nested references, historical code/evidence and pending inventory are not treated as new regressions or permission to initialize nested submodules.

- **Instance: defer to the Parties owner's already-recorded enrollment work, tracked by A3.** Restore tool-mapped catalog authority in a way compatible with ordinary owner release CI, then gate the actual reference checkout's relevant adoption rows.
- **Prevention:** test the real pinned consumer as well as a synthetic kit fixture after owner build-file changes. Historical approval of the 1.12 integration does not mean the later enrollment validator passed.
- **Provenance:** verification-gap lens and fresh read-only released-CLI observation; existing deferral, not a newly discovered defect.

**F6 — Tenants' local declaration and deployed receiver policy have different readiness grants.** Tenants declares `parties GET /ready` (`references/Hexalith.Tenants/module/hexalith.module-manifest.v2.json:425-430`), while its owner deploy ACL allows only EventStore (`deploy/dapr/accesscontrol.tenants.yaml:22-45`). Its test deliberately preserves that deployment policy (`tests/Hexalith.Tenants.Server.Tests/Configuration/EventPublicationConfigurationTests.cs:435-454`). Platform checks the declaration and the EventStore ACL, not this scope distinction (`PartiesAdoptionTests.cs:127-131`; `scripts/test-reference-module-declarations.py:26,566-569`).

- **Instance: defer to the existing Tenants owner decision, tracked by A6** (`deferred-work.md:1000-1005`). Decide whether the grant is local-only or belongs in the deployment ACL, then test the selected contract. This is not a reason to weaken deny-by-default ACLs or block the already-qualified local composition.
- **Prevention:** declare the environment scope of receiver grants and reconcile both consumers when changing them.
- **Provenance:** verification-gap lens, primary declaration/ACL/test recheck; existing deferral.

### Verification gaps and delivery process

**F4 — Broad verification still stops before several intended assertions.** The current Release composition suite runs 223 cases: 206 pass, 10 fail, 7 opt-in cases skip (`../../../implementation-artifacts/evidence/epic-1-retro-2026-10-22/composition-tests.txt`, final summary). All ten failure names are in the retained Story 1.10 failure set; no new failing case name was introduced in this run (`verification-summary.json`; `../../../implementation-artifacts/evidence/1-10/failure-membership-final.txt`). Matching names is not proof of an unchanged root cause. Current diagnostics show the production release-snapshot guard refusing old EventStore 3.120.0 provenance against catalog 3.126.1; other fixture failures encounter missing executable entries or an earlier validation error before the intended assertion.

The reference declaration script exits 1 at `scripts/test-reference-module-declarations.py:698`: its extra-secrets policy fixture unexpectedly produces public HXP020 `tests[0].entry` diagnostics. Earlier printed PASS rows do not establish that the remaining negative matrix executed (`reference-declarations.txt`, final traceback).

- **Instance: fix now, proposed A4.** Make isolated positive package tests use internally consistent qualified fixtures, assert the approved fail-closed production snapshot behavior separately, and supply valid owner test entries in negative fixtures so each test reaches its intended contract. Re-run the broad suite and full reference matrix; preserve exact remaining failures and owners if any. Do not suppress production provenance guards or claim that releases have been published.
- **Prevention:** a focused passing adoption class must report the unresolved broad gate; Story 2.8 should consume a meaningful Platform integration result rather than inheriting perpetual known failures.
- **Provenance:** fresh execution plus historical comparison and primary fixture assertion.

**F5 — Source integration and runtime evidence can move apart across repositories.** The 1.12 evidence explicitly identifies unavailable pre-rebase proof revisions and two runtime changes after the original live run (`evidence/1-12/README.md:16-43`; spec-1-12:73). The owner chose to annotate those candidates and deltas instead of rerunning the required 4.34.0 combination; that accepted historical decision is preserved. Later SM-2 evidence uses 4.35.0 and pending module-owner acceptance. The 4.35.2 release changes catalog package versions relative to prior tools (`../../../implementation-artifacts/evidence/1-13/pass-5/release/runtime-input-comparison.json`); fresh static validation is not a new full runtime qualification. Release gitlink drift and rollback are directly documented (`evidence/1-13/README.md:45-70`). These records support a provenance lesson, not an invented explanation of what any session intended.

- **Instance: accept the already-approved historical limitations; proposed process action A5** for Story 2.8/3.11. Preserve reachable evidence commits or complete content-addressed source bundles; record the tested tuple and runtime delta at final integration, and require rerun or an explicit signed-off deviation before claiming current-tuple live acceptance.
- **Prevention:** perform this check after upstream integration and final parent pins, not only before rebase/publication. Original missing sessions prevent a broader process-cause analysis.

### Size, duplication and accepted boundaries

- **Responsibility concentration, observed:** across the measured Builds interval, `CompositionEngine.cs` grew 632 → 1,600 lines over 20 non-merge commits and `ModuleCommandExecutionService.cs` 729 → 1,505 over 18. Engine responsibilities include startup (:49), selected-test outcome locking (:516), diagnostic retention (:746), readiness/tasks (:940), teardown (:1311) and process launch (:1414). Concurrent work contributes to these numbers. **Disposition: accept as a maintenance signal**, not a defect or acceptance blocker; existing helper extraction is visible. Reassess persistence/lifecycle boundaries before further selected-test work. Sources: `builds-git-evidence.json`, `aggregate-measurements.json`, baseline `520abb5` and current primary files.
- **Architecture graph, checked with limits:** composition explicitly depends on Builds Tooling through either project or supplied assembly (`Hexalith.Platform.Composition.csproj:18-22`), consistent with AD-1/AD-4. Direct local project references show no return edge forming a Platform cycle; this is not a complete conditional or dynamic assembly graph. Works/Custody references have concrete opt-in uses (`WorksPreviewModel.cs:161-162`; `AgentsHostComposition.cs:111-132`; entry branches `PlatformAppModel.cs:25-35`). **Disposition: accept the declared boundary.**
- **Duplication, narrowed check:** deterministic exact twelve-line block comparison over 114 composition/runtime/manifest files finds only a header/import block. No duplication defect is established; semantic duplication was not exhaustively measured. Source: `aggregate-measurements.json`.
- **Accepted scope:** fixed ordinary Dapr control-plane ports and overlapping-run isolation belong to Epic 2 Story 2.3 (`README.md:200-202`; `epics.md:1352`); no concurrency fix is applied here. Package mode's release-provenance refusal is an explicit safety boundary from Story 1.6, not a newly inferred implementation promise. SDK Degraded/HTTP 200 is intentional owner readiness (`references/Hexalith.EventStore/src/Hexalith.EventStore.DomainService/ReminderReadinessHealthCheck.cs:5-10`); the stricter Works adapter is not imposed on this epic.

## Behavior verification

| Check executed in this retrospective | Observation and limit |
| --- | --- |
| `dotnet tool run hexalith-module --version` | `4.35.2+4248b8c70cb35ba79fdd7e4dd63049d4c73211a0`. Matches pin/range floor/release gitlink; release-source test also passes in the suite. |
| Published CLI joint validation of EventStore/Tenants/Memories/McpCli/Parties owner manifests | Exit 0, status `validated`, no diagnostics (`cli-checks.json`, `joint-manifests.json`). |
| Published CLI `validate --adoption` on actual pinned Parties | Exit 1 with expected incomplete-enrollment rows and confirmed catalog-selector regression. Read-only status and selected hashes unchanged. No nested initialization. |
| Binding-level renamed active-root reproduction | Canonical identity binds one server; renamed identity throws before resource startup. Actual resolver-derived mapping shapes, actual project/declaration; not a full cloned-workspace run. Repro source, compiler arguments and output retained. |
| `dotnet build tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -c Release -v minimal` | Pass, zero warnings/errors. Uses the existing working-copy Builds catalog; not clean published-source qualification. |
| Run the built composition test assembly | 223 total, 206 passed, 10 failed, 7 skipped, zero runner errors. Broad gate remains red. Includes five passing kit tests. |
| `python3 scripts/test-reference-module-declarations.py` | Exit 1 at extra-secrets negative fixture, HXP020 entry error before intended assertion. Partial matrix only. |
| Existing real Dapr security fixture with current build | Stopped before startup: existing dirty catalog selects runtime 1.18.7/CLI 1.18.2, installed isolated home has 1.18.2/1.18.0. This is a workspace mismatch, not a defect attributed to the published release. |
| Same fixture in disposable test-output copy using published 4.35.2 Tooling DLL | Real pinned daprd/Sentry/Redis and rendered policies launched on fixture ports. First permitted EventStore→Tenants invocation timed out; test failed. Cleanup reports no leftovers and all fixture containers were removed. No ACL success/denial, delivery or dead-letter pass is claimed. Source of timeout is unresolved; concurrent same-app-id services are context, not an established root cause. |

An unrelated Tenants AppHost was already running, as reported by `aspire ps --format Json --non-interactive`. It and the baseline containers were left running. The security fixture changes only Sentry transport to a fresh host port and uses direct pinned daprd, so it does not qualify the ordinary Aspire/Dapr launcher. The temporary published-assembly test-output copy was removed. No full current-pin `run/debug → readiness → breakpoint/edit → down` was completed in this retrospective. Historical successful executions are cited at their recorded revisions only; passing tests are not used as a substitute for a fresh full-system run.

Durable verification artifacts are under `../../../implementation-artifacts/evidence/epic-1-retro-2026-10-22/`. The fixture logs and transport adaptation record are retained. No source fix, publication, deployment or external message was performed.

## Previous-retro follow-through

This is Epic 1. No prior epic retrospective exists and the starting sprint status has no `action_items` list. There are no previous-retro status transitions to propose or apply. Existing story deferrals are reconciled in F1/F3/F6 rather than misrepresented as actions from a previous retrospective.

## Action items

All owners are proposed accountable maintainer roles. All changes below await the normal human-directed implementation/spec process. They are recorded as open; no acceptance override or remediation is inferred from invoking this retrospective.

| Stable ID | Proposed owner | Action and completion evidence | Origin/disposition |
| --- | --- | --- | --- |
| `epic-1-retro-active-identity` | Builds maintainer | Derive standalone active v2 identity from its validated declaration; show canonical and renamed Parties roots bind the same source and enforce identical duplicate guards. Preserve legacy behavior. | F1, fix now; closes existing Story 1.3 deferred dependency. |
| `epic-1-retro-enrollment-bindings` | Platform maintainer | Add the executable/configuration/routing registration handoff and accountable Platform owner before guide run/debug steps; demonstrate the handoff on a module outside `ReferenceProjects`. | F2, fix now; proposed guide/contract reconciliation. |
| `epic-1-retro-parties-catalog` | Parties maintainer | Resolve the existing forbidden catalog-fallback item during owner-led enrollment and gate the actual pinned consumer's `dependency-selectors` result after build-file changes. Keep owner release CI working. | F3, deferred owner work; existing ledger item, no duplicate ledger entry. |
| `epic-1-retro-verification-fixtures` | Platform test maintainer | Repair package/owner negative fixtures without weakening provenance validation; finish the full declaration matrix and obtain a meaningful green broad composition gate, or explicitly classify remaining blockers with owners. Retain the current live timeout as unresolved until a clean isolated qualification settles it. | F4, fix now; supports Story 2.8 integration gate. |
| `epic-1-retro-final-tuple-evidence` | Platform and Builds maintainers | In Stories 2.8/3.11, preserve reachable proof source, compare final integrated runtime tuples and require a rerun or explicit accepted deviation before asserting current-pin live qualification. | F5, process lesson; historical accepted decisions preserved. |
| `epic-1-retro-tenants-readiness-scope` | Tenants maintainer | Decide whether `parties GET /ready` is local-only or also deployed; align the declared scope, owner ACL and contract tests. | F6, defer to existing owner decision before hosted reference qualification. |

## Acceptance verdict

**rejected** — criteria are **declared**, from `epics.md:868-1288` and the frozen story contracts, interpreted with their recorded human decisions.

- **Completeness:** the authoritative scoped check reports 13 stories, none unfinished. Rejection is not triggered by unfinished stories, by another epic, or by the stale epic lifecycle key.
- **Unmet cross-story obligations:** F1 reproduces the remaining active-root mapping dependence that declaration work was meant to resolve; F2 shows the enrollment kit omits the executable-registration prerequisite needed to reach its own run/debug recipe. A done story list and passing static kit checks do not demonstrate these obligations.
- **Supporting verification limits:** the broad suite/reference matrix are not green (F4); fresh live security verification failed and full current-tuple debug/edit was not completed. These are explicit limits, not claims that the historical successful reference runs never happened.
- **Accepted prior decisions:** package mode continues to fail closed pending owner release snapshots; the historical Parties live-proof annotation and owner-led enrollment boundary remain accepted. F3/F6 retain their existing owner decisions. No new human decision accepting this epic over F1/F2 has been supplied in this run.

The machine verdict means the epic is not accepted on the current evidence. A human may explicitly override it to `accepted-with-open-items`; any such decision must name the accepted gaps and remain recorded here. No override is inferred from historical story approval. The retrospective lifecycle key can still become `done`: it records completion of this review, not acceptance of the epic. Story/epic implementation states are left for their owning workflows.

Final tracking write succeeded through the bundled comment-preserving script: `epic-1-retrospective: optional → done`, six action items added, zero previous items updated. The script echoed `verdict: rejected`; the authoritative machine verdict remains this document’s frontmatter. Exact result: `../../../implementation-artifacts/evidence/epic-1-retro-2026-10-22/sprint-update-result.json`.

### Owner Closure Override — 2026-12-26

The product owner and user explicitly closed Epic 1 (`verdict: accepted-with-open-items`) after verifying every finding against `HEAD` (`f20125e2`):

- **F1 (`epic-1-retro-active-identity`) — Closed:** Remediated in `bbce2af3`/`82877edf` (`WorkspaceRootResolver.StandaloneIdentity`, 183/183 tests passed in `../../../implementation-artifacts/evidence/epic-1-retro-remediation/README.md`).
- **F2 (`epic-1-retro-enrollment-bindings`) — Closed for Epic 1:** Documented and tested in `bbce2af3`/`82877edf` (`docs/domain-module-enrollment.md`, `templates/domain-module-enrollment/platform-handoff.md`, `DomainEnrollmentBindingTests.cs`); real non-reference owner adoption remains covered by Epic 3 (`3.6`/`3.11`).
- **F4 (`epic-1-retro-verification-fixtures`) & Audit Item 7 — Converted to tracked board bug:** Initial Oct 2026 fixture remediation passed in `82877edf`; the current `scripts/test-reference-module-declarations.py:363` server-count drift (`6` vs `7`) and Nov 19 Audit Item 7 (`PlatformRetentionProfile.cs` failed-run temporary private key cleanup) are tracked in [Backlog 3](../../../backlog/bug-clean-up-failed-run-keys-and-fix-declaration-matrix-count.md) as the immediate next engineering task.
- **F3 (`epic-1-retro-parties-catalog`) & F6 (`epic-1-retro-tenants-readiness-scope`) — Retained as external owner deferrals:** Tracked in `../../deferred-work.md` for Parties and Tenants owners; neither blocks closing the local Epic 1 reference mechanism.
- **F5 (`epic-1-retro-final-tuple-evidence`) — Carried forward:** Platform CI tuple binding closed in Stories `2.8`/`2.14`; remaining SM-2 runtime-tuple verification stays on Story `3.11`.
- **Trace ownership (`R4`/`R6`):** `AR-2` (fixed ports/scheduler volume) and `AR-4` (AD-1 Helm chart rules) are satisfied by completed Stories `2.3` and `4.5` and parked on Epic 1.

## Open questions

- Will the owner explicitly accept the directory-name constraint and missing kit registration handoff, or execute A1/A2 before epic acceptance? No new decision was supplied when this document was finalized.
- What causes the fresh permitted Dapr invocation timeout? This run establishes the failure and successful cleanup, not its root cause or an ACL regression. Requalify in an environment isolated from other services with the same app identities.
- What environment scope should the Tenants owner assign to the Parties readiness grant (A6)?
- Which future owner releases supply catalog-matching v2 snapshots for real package-mode qualification? Existing refusal must remain until that evidence exists.
