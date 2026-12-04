---
ticket: 6
status: "in-progress"
type: "feature"
v6_key: "3-6-run-all-seven-mvp-modules-together-locally"
v6_source: "_bmad-output/implementation-artifacts/spec-3-6-adopt-and-verify-the-released-local-mvp-tuple.md"
baseline_revision: "ae623e7ece4a0b96dc4e7b446f59a86fa1b818d4"
v6_record_status: "in-progress"
title: '3.6: Adopt and verify the released local MVP tuple'
created: '2026-12-04'
route: 'dispatch'
baseline_commit: 'ae623e7ece4a0b96dc4e7b446f59a86fa1b818d4'
story_key: '3-6-run-all-seven-mvp-modules-together-locally'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-platform/archive-v6/epic-3-context.md'
  - '{project-root}/_bmad-output/initiative-platform/archive-v6/spec-3-6-qualify-the-complete-package-environment.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem.** The complete selector has previously reached source readiness, but Platform's package pins still select releases without the required owner images and omit intake for the selected Tenants release. The recorded Builds gitlink also differs from the release named by the tool pin.

**Approach.** Adopt the published Builds 6.13.1 cohort, admit the exact owner images, and verify the existing one-command complete environment on the same recorded Platform candidate in source and package modes.

## Boundaries & Constraints

**Always:** Use one verified source mapping, one composed EventStore host with the Folders and Projects extensions, the generated Development realm, the synthetic tenant task, Conversations support, and a run-scoped McpCli. Preserve exact declaration, package, issuer, workload identity and loaded-image checks. Only initialize direct references.

**Never:** Substitute a newer tag or an untagged checkout for missing artifacts, relax a refusal to obtain readiness, publish or deploy owner artifacts, or present local checks as candidate acceptance.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Complete composed run | Authenticated source map or pinned release tuple | All required workloads and startup checks pass, and the runner records effective deadline, override flag and duration | A failed check names the unready resources |
| Crossed or absent release identity | Wrong declaration commit, image repository or digest, or missing intake | Package preflight refuses by owner/resource before startup | No fallback |
| Multiple readiness overrides | Distinct finite declared overrides | The largest override wins and is reported as an override | No silent deadline increase |

</frozen-after-approval>

## Code Map

- `eng/builds-tuple.json`, `.config/dotnet-tools.json`, `hexalith-platform.json`, and `eng/tuple-source-preparation.md` own release adoption. Builds 6.13.1 is published at `f484b4f1f0b0c614ceca920e11a34cc46b4f9a51`; the current 6.13.0 pin instead has a post-6.13.1 gitlink. Reconcile only the links and binding data required by this tuple.
- `eng/owner_packages_lock.py` restores against the recorded Builds catalog and invokes the Builds snapshot sync. Builds 6.13.1 selects Tenants 8.1.3, Folders 2.5.0, Projects 2.2.0 and Conversations 2.4.0. All seven required images for those four releases resolved in the registry. Conversations 2.4.0 accepts the exact Aspire host alias only in Development.
- `PlatformServerBindings.cs` uses complete-only released image bindings. Bind `projects/domain` to the released `registry.hexalith.com/projects` repository and retain the other owner bindings. `PlatformReleasedImages.cs` already verifies intake, registry index, Linux/amd64 manifest, and the image loaded by Docker.

## Tasks & Acceptance

**Execution**

- [x] Update `eng/builds-tuple.json`, `.config/dotnet-tools.json`, `hexalith-platform.json` and the Builds gitlink to 6.13.1 on an implementation branch. Regenerate the tool lock, then the owner lock and snapshots, then the source binding in the documented commit order. Do not hand-edit generated files.
- [x] Append the four exact cohorts in `eng/module-intake.json` using `eng/module_intake.py add` with verified release, package and image identities. Add the Projects binding in `src/Hexalith.Platform.Composition/PlatformServerBindings.cs`.
- [x] Extend the existing checks in `tests/Hexalith.Platform.Composition.Tests/PlatformCompleteEnvironmentTests.cs` for the Projects image binding and closed preflight behavior. If tracked test count changes, update the tuple suite inventory and count checks.
- [ ] Run the complete selector from the recorded candidate in source and package modes. Record descriptor, loaded identities, ready/unready evidence and exact-run teardown. Verify the Folders happy path and safe denial with an authorized local caller if the onboarding prerequisite is available. Update the previous qualification handoff and touch `../../../archive-v6/sprint-status.yaml` only if all closure evidence is present.

**Acceptance Criteria**

- Given the authenticated 6.13.1 cohort, when the complete selector runs, then all seven modules and required support pass module-defined readiness, the synthetic tenant task passes, and McpCli is built under the same mapping as the single gateway.
- Given a ready run and an authorized Folders caller, when the declared happy path and denial are exercised, then the intended gateway and consumer effects are observed and denial retains its expected status and metadata-only shape.
- Given a finished or refused run, when teardown targets its exact run ID, then no run-owned resources remain and retained evidence names the exact revision and outcome.

## Implementation Notes

- Implemented on `implementation/story-3-6-released-local-mvp-tuple`. Both selector attempts used the clean recorded Platform revision `b8a9f92697f5849eb86b23fd36c9001e2d8b81de`. The catalog and intake checks matched all seven owner image indexes and their Linux/amd64 manifests. No runtime image claim follows from those checks.
- All 65 focused Release tests passed (36 complete environment, 23 package qualification, six realm transport), with zero skips. The refusal cases exercised missing intake and crossed commit, repository, and index digest. The finite deadline override test passed. The intake, regenerated locks, all three catalog-builder verifiers, pinned tools, and clean 33-project tuple audit passed.
- [Local verification receipts](../../../../../evidence/story-3-6-platform/released-local-mvp-tuple-2026-12-04/README.md) record both attempts. Package startup refused with `HXR020` / `NU1109` before resource creation because McpCli's `Hexalith.Commons.UniqueIds` 3.0.4 override conflicts with Projects.Contracts 2.2.0's 3.0.5 minimum. A compatible owner revision is needed.
- Source mode built the mapped McpCli and reported named unready resources, but writer cutover timed out with `HXR027` at 600.281 seconds against the unchanged 600-second deadline. Full readiness, the synthetic tenant task, the authorized Folders probes, and exact-run teardown alone remain unproven. An empty Aspire network left after teardown was removed by its observed ID. Story 3.6 remains in progress.
- A [follow-up local replay](../../../../../evidence/story-3-6-platform/released-local-mvp-tuple-rerun-2026-12-04/README.md) used clean Platform revision `b77d797e41a8530e382d02fb7e1b743df08e0a88` in both modes. Package mode reproduced `HXR020` / `NU1109` before workloads started and passed exact-run teardown. Source mode passed all 33 resource readiness checks. The single gateway loaded both extensions, and the mapped McpCli built and ran. The run did not reach readiness because `tenants/create-synthetic-tenant` failed with `HXR021` at 469.792 seconds against the unchanged 600-second deadline. Source teardown again left an empty Aspire session network that needed supplemental removal by exact ID. Story 3.7 made a scoped gateway probe identity available, but a successful run and owner-side Tenants membership and Folders ACL provisioning are still required for the authorized live probes. The story and its previous handoff remain open.
- A [separate instrumented source diagnostic](../../../../../evidence/story-3-6-platform/released-local-mvp-tuple-rerun-2026-12-04/source-task-diagnostic.json) reproduced the task failure at 522.822 seconds with all 33 resource checks healthy and the same 600-second deadline. The synthetic tenant task exited 1 after its initial relay request returned HTTP 500. No status poll followed. This narrows the failure to a relayed upstream response on the bootstrap or create path without establishing the underlying error. Exact-run cleanup passed on the diagnostic attempt.
- A [disposable upstream diagnostic](../../../../../evidence/story-3-6-platform/released-local-mvp-tuple-rerun-2026-12-04/source-upstream-diagnostic.json) observed both bound submissions (HTTP 202) and both status polls (HTTP 200). All 33 resources and the synthetic tenant task passed at 400.184 seconds under the same deadline. It did not reproduce or explain the earlier HTTP 500, and it required supplemental cleanup of one empty Aspire network. The diagnostic is not exact-source acceptance or evidence of a fix.
- The [uninstrumented Folders-enabled source run](../../../../../evidence/story-3-6-platform/released-local-mvp-tuple-rerun-2026-12-04/source-folders-ready.json) on clean `c5a38d0fe6621bf114c6d423b72660745161c40c` reached `HXI010` at 377.598 seconds with all 33 resources, the synthetic tenant task, both loaded gateway extensions, and the mapped McpCli verified. The narrowly scoped Folders caller completed signed PKCE login, but that does not prove a successful Folders write or consumer delivery. Exact down again left an empty Aspire network that was removed by its observed ID. No run-owned resources or private probe settings remained after supplemental cleanup.
- A [local Folders owner-patch replay](../../../../../evidence/story-3-6-platform/released-local-mvp-tuple-rerun-2026-12-04/source-folders-owner-patch.json) kept the Platform commit and every gitlink unchanged and reached `HXI010` at 320.692 seconds. It loaded the patched Folders server and proved the same narrow probe login. The live Folders write was still refused with HTTP 503. Runtime inspection confirmed workload resource-binding requests were disabled in Folders and Folders Workers, which the authoritative freshness check requires. This was a disposable working-tree replay, not released or exact candidate acceptance.
- The [combined-patches local source replay](../../../../../evidence/story-3-6-platform/released-local-mvp-tuple-rerun-2026-12-04/source-folders-combined-patches.json) kept both Git revisions and all gitlinks unchanged, with the two runtime diffs unstaged and hash-recorded. It reached `HXI010` at 305.717 seconds, with all 33 resources healthy and the synthetic tenant task passed. The live run confirmed resource-binding requests and metadata-only source enrollment. The authorized Folders probes returned a metadata-only nonretryable 404 with no worker row before grant, then HTTP 202 with persisted worker projection after grant. Exact down still needed supplemental removal of an observed empty network. Package and candidate acceptance remain open.

- The authorized local Folders probes passed with both the Folders owner receipt fix and Platform's generated realm source-read bindings applied. Run `6d0376656484e4403a4cc51337686e8a` reached `HXI010` at 305.717 seconds at the unchanged 600-second bound. The wire-only caller received a nonretryable metadata-only 404 before the ACL grant and a 202 followed by a persisted Folders worker projection after it. The [local receipts](../../../../../evidence/story-3-6-platform/released-local-mvp-tuple-rerun-2026-12-04/README.md) identify both source patches and record the checks. Released package qualification and the story remain open.

- A [committed-input replay](../../../../../evidence/story-3-6-platform/committed-local-mvp-tuple-2026-12-04/README.md) ran both selectors on clean Platform revision `aef3f2c9888a7fdce3bc801a4362418abb7cb64c`. Source reached `HXI010` at 314.635 seconds with all 33 resources healthy, the synthetic tenant task passed, both gateway extensions loaded, and the mapped McpCli executable verified. Package mode still refused before startup with `HXR020` / `NU1109` at 15.338 seconds. Both kept the 600-second deadline. Package teardown passed, but source teardown left one observed empty Aspire network that was removed separately by exact ID. This is local evidence only. Story 3.6 and its qualification handoff remain open.

- A second run on the same committed source reached `HXI010` and proved the [authorized Folders denial](../../../../../evidence/story-3-6-platform/committed-local-mvp-tuple-2026-12-04/source-probes-run.json). The separate synthetic owner enrolled the wire-only caller through Tenants and the membership and ACL baseline projected in Folders. Before the ACL grant, the caller received a nonretryable metadata-only 404 and no worker row was created. A helper assertion stopped the run before the grant. The [corrected attempt](../../../../../evidence/story-3-6-platform/committed-local-mvp-tuple-2026-12-04/source-happy-path-run.json) stopped at `HXR027` during writer cutover at 600.399 seconds with 15 resources named unready. Both source attempts required supplemental removal of an observed empty network. The authorized create on the committed tuple, package readiness and clean teardown from `down --run-id` alone in source mode remain unproven.

- The [static receipt](../../../../../evidence/story-3-6-platform/committed-local-mvp-tuple-2026-12-04/static-verification.json) records 65 passing focused Release tests with no failures or skips, including closed release preflight and largest finite override selection. Intake history, the generated locks and declaration snapshots, all three catalog-builder verifiers and the clean current tuple audit passed.

- The [owner package preparation](../../../../../evidence/story-3-6-platform/owner-package-preparation-2026-12-04/README.md) fixes the McpCli downgrade locally. The unmodified McpCli input reproduced `NU1109` with Builds 6.13.1's package-mode arguments. The owner patch on `fix/projects-contracts-uniqueids` restored and built with Projects.Contracts 2.2.0 and UniqueIds 3.0.5 and passed the Contracts verifier. The Folders permission fix is already on owner main. Its focused tests, two NuGet packages and both Linux/amd64 image archives passed local checks, but the verified published 2.6.0 cohort predates the fix. No artifacts were published, no pins changed, and Platform package readiness remains open pending corrected released inputs.

## Spec Change Log

- Maintainer follow-up requests fixing both package blockers from the committed-input replay. Prepare and verify the owner-side package changes if verified releases are not already available. McpCli must restore against Projects.Contracts 2.2.0 without a UniqueIds downgrade. A released Folders package and image cohort must include the signed creation-permission fix already pinned for source. Use owner repositories for any owner changes, preserve previous evidence, and keep the exact-release checks intact. Do not push, dispatch a release, or substitute locally built artifacts for the authenticated Platform tuple. Adopt the corrected tuple only if the required released inputs are available and verified.

## Review Triage Log

## Verification

- Use `run-with-temp` for disposable verification. Run the focused Release Composition checks, all three catalog-builder verifiers, intake history check, generated lock checks, and clean current tuple audit.
- Run `dotnet tool run hexalith-module -- run --manifest module/hexalith.module-manifest.v2.json --mode source` and the corresponding `--mode package` command, then tear down by exact run ID. Keep acceptance evidence separate from local diagnostics.

## v6 story contract

As a developer,
I want one command to start the complete MVP environment,
So that I can test and debug the whole supported system on my machine.

**Repo:** Hexalith.Platform · **Covers:** FR-1, AR-6 · **Prerequisites:** Folders and Projects declarations and adoption; Folders' extension packages

**Acceptance Criteria:**

**Given** the Platform workspace
**When** the complete environment is requested
**Then** EventStore, Tenants, Parties, Folders, Projects, McpCli and Memories start with their required supporting components, through one composed `eventstore` host that includes Folders' adapters
**And** a run-scoped McpCli is built through the source mapping

**Given** module startup overrides
**When** the complete environment starts
**Then** the effective deadline is the largest declared override, reported as an override

**Given** readiness
**When** all seven report module-defined readiness within the effective deadline
**Then** the environment is declared ready, and the actual duration is recorded
**And** otherwise the unready resources are named, as in Story 1.8

## Prior builds

### [spec-3-6-qualify-the-complete-package-environment.md](../../../archive-v6/spec-3-6-qualify-the-complete-package-environment.md)

- Original build status: in-progress.
- Recorded baseline: 74f2c185b0527a7712503f6021b8c18b58265988.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem.** The complete selector has reached source-mode readiness, but package mode lacks a compatible authenticated release tuple and a generated issuer reachable from its owner containers.

**Approach.** Prepare Platform's complete Development package composition, adopt the compatible released tuple once available, and verify the same one-command lifecycle with locked Release artifacts.

## Boundaries & Constraints

- Keep one verified mapping, one composed EventStore gateway, the generated realm, Conversations as a supporting dependency, and the run-scoped McpCli. Preserve source mode and existing individual-module, hosted and qualification profiles.
- Retain exact issuer, audience, grant, package and loaded-image checks. Confine realm transport to the Development host and its run-owned containers. Keep owner publication and hosted changes with their owners.
- Use the existing generators and append-only intake. Retain the handoff's live Folders checks and the Story 3.7 onboarding dependency. Keep Story 3.6 open until its acceptance evidence is complete.

## I/O & Edge-Case Matrix

| Scenario | Input or state | Outcome |
| --- | --- | --- |
| Complete package run | Authenticated declarations, packages and images | Every declared workload and startup task passes readiness with the exact selected artifacts. |
| Incomplete release | Missing or mismatched owner, declaration, package or image | Preflight refuses and names the failing identity. |
| Realm routing | Host gateway and owner containers share the generated realm | Both use the exact canonical issuer. Missing reachability or issuer mismatch fails closed. |
| Deadline override or expiry | Several finite declared overrides, or an unready resource | The largest override is reported. Readiness records elapsed time and names unready resources on failure. |

</frozen-after-approval>

## Code Map

- `eng/builds-tuple.json`, `.config/dotnet-tools.json`, `hexalith-platform.json` and `eng/tuple-source-preparation.md` govern successor adoption. Builds 6.11.1 at `accfe33cb87532443c21dda093dc37992110e4c6` omits `Hexalith.Projects.EventStoreExtensions` even though Projects 2.1.0 publishes it. Its `Tools/ci/release_declarations.py` sync exports only EventStore, Tenants and Memories.
- `eng/owner_packages_lock.py` enables complete owner references when the catalog contains the Projects extension. The generated `Declarations/provenance.json` lacks Parties, Folders, Projects, McpCli and Conversations. The last pinned package run refused Parties with `HXP020`.
- `PlatformServerBindings.cs` resolves package image repositories. Projects has no package image binding. Platform's configured Folders 2.3.0 and 2.3.1 and Conversations 2.2.1 tags returned `not found` on 2026-11-29. `PlatformReleasedImages.cs` checks intake, the registry and the loaded image. Parties 4.0.3 is available at the configured repository and lacks matching intake.
- `PlatformLocalRealm.cs` constructs the loopback issuer, sets Keycloak hostname and checks discovery. `PlatformAppModel.cs` refuses image-bound owners with that issuer. `PlatformPackageCatalogQualification.cs` checks the complete owner package closure.

## Tasks & Acceptance

**Execution**

- [x] `PlatformLocalRealm.cs`, `PlatformAppModel.cs`, `tests/Hexalith.Platform.Composition.Tests/` — add and verify Development realm transport for host and container callers. Keep explicit refusal when the transport is unavailable or cannot preserve the canonical issuer.
- [x] `eng/builds-tuple.json`, `.config/dotnet-tools.json`, `hexalith-platform.json`, `eng/owner_packages_lock.py` — adopt the released Builds successor with the Projects extension pin and full snapshot sync. Regenerate locks, snapshots and the tuple binding in the documented commit order.
- [ ] `PlatformServerBindings.cs`, `eng/module-intake.json` — bind the confirmed Projects image repository and append verified entries for the selected executable images. Test missing and mismatched release inputs.
- [ ] `../../../archive-v6/spec-3-6-wire-the-complete-local-platform-environment.md`, `../../../archive-v6/sprint-status.yaml` — record exact live and teardown evidence. Close the story only after the outstanding criteria are proven.

**Acceptance criteria**

- Given the authenticated complete tuple, when `hexalith-module run --manifest module/hexalith.module-manifest.v2.json --mode package` runs, then one gateway loads the locked extensions, all seven modules reach readiness with required support, the synthetic tenant task passes, and the run-scoped McpCli builds under the same mapping.
- Given a ready run and the authorized Folders caller, when the declared happy path and safe denial are exercised, then the gateway and intended consumers show the expected effects and the denial preserves its status and metadata-only shape.
- Given each verification run, when teardown targets its exact run ID, then no run-owned resources remain and the retained evidence binds the tested source, artifacts, deadline and readiness outcome.

## Implementation Notes

- The complete Development package runner uses one `http://localhost.:<port>` issuer. The host connects through an IPv4 loopback publication. The realm container serves the same port under a Docker DNS alias on the Aspire run network. The transport checks the host resolver, the owned Docker binding and exact discovery from both sides before the operator sends credentials. The ordinary source and Works realm URLs remain loopback literals.
- The isolated Release fixture validated a Keycloak 26.6.4 RS256 token against the exact issuer, audience and published JWKS. A separate Docker peer returned identical discovery bytes. Eight focused tests passed, including exact-run container and network cleanup. [Transport evidence](../../../../../evidence/story-3-6-platform/package-realm-transport-verification.txt)
- Sixteen additional Release controls passed for intake, registry and loaded image identities, and the largest finite deadline override. The broader class run was stopped when its fixture attempted to initialize a direct reference missing from the disposable checkout. [Transport evidence](../../../../../evidence/story-3-6-platform/package-realm-transport-verification.txt)
- Module intake, the pinned Builds tuple, owner package lock and all three catalog verifiers passed. The current 33-project audit passed on clean disposable revision `b3d9f7ac3a0e912d7e3e01021344e4b00a6dc4c1`. An initial audit in the shared checkout stopped at the clean-source gate. [Verification artifacts](../../../../../../story-3-6-transport-evidence.EdrtCXCK/)
- Package readiness also requires a gateway URL acceptable to Conversations. Aspire 17 projects the host endpoint to `http://aspire.dev.internal:<port>` for owner containers. The pinned Conversations tenant access client requires HTTPS or loopback HTTP, so it cannot use that projected URL. Package verification is pending the Builds successor, executable owner images, compatible gateway transport for Conversations, and the Story 3.7 Folders caller.
- The local Builds candidate `fa7434369affd07bc07cf0eecdb22ce1fb0df8a5` includes the Projects extension pin, eight-owner snapshot sync and regenerated package audit. It exported and checked all eight snapshots against the selected releases. The candidate catalog restored 24 owner packages and verified their NuGet signatures and archive hashes. Platform's current tuple verifier now authenticates both the legacy and complete provenance sets and refuses partial sets. Adoption still needs the published Builds release. [Local verification](../../../../../../builds-story-3-6-release-prep.SSJ1zITp/)
- 2026-12-01 (Builds `6.12.2` adoption check, `tenants 8.1.2` intake, and complete-package refusal controls): verified adopted Builds `6.12.2` (`9ebef3185051adc0dc0c0393e9c33998f048d712`) with all eight synced owner snapshots (`Declarations/provenance.json`), all 24 locked owner packages including `Hexalith.Projects.EventStoreExtensions 2.1.1` (`eng/owner_packages_lock.py --check` current), all three catalog-builder verifiers (`verify_sdk_gates.py` 355/355, `verify_catalog_builder.py` passed for EventStore 5.8.0 / Tenants 8.1.2, `verify_owner_package_lock_reader.py` 22/22), and clean-worktree `eng/run_tuple_ci.py --audit-only --suite current`. Appended verified `tenants 8.1.2` (`aeed5a8cdd16378f8202ab07bd2df64009b74640`, `registry.hexalith.com/tenants` `sha256:d864d83b6a179fdd15515216905b89b799f9510c87c43329992cae674ea4f5a0`, `registry.hexalith.com/tenants-api` `sha256:7935fe06b2a9cf45f6eef6c07d7527c81f312b1e6fdcc4b6534a2d47f03035c6`, `attestation: null`) to `eng/module-intake.json` via `eng/module_intake.py add` and passed `eng/module_intake.py --check`. Added three complete-package verification tests in `PlatformCompleteEnvironmentTests.cs` (36/36 class tests and 6/6 `PlatformRealmTransportTests` passed in Release, 0 failed, 0 skipped) covering verified intake resolution, missing/mismatched commits and repositories, unbound `projects/domain`, unrecorded `folders/domain`, mismatched registry index digest, tampered declaration closure, non-Development refusal, and missing/mismatched owner lock entries. Live `hexalith-module run --manifest module/hexalith.module-manifest.v2.json --mode package` under Builds `6.12.2` + Dapr `1.19.1/1.19.2` (run `43a2770ef84bbcadc31cf17e89c46a45`) passed complete closure, task, extension-pin, and `tenants`/`memories`/`parties` intake checks and failed closed with `HXP020` naming `folders/domain` (`registry.hexalith.com/hexalith-folders-server:2.3.2` missing from `eng/module-intake.json`, `durationSeconds=30.947`, `effectiveDeadlineSeconds=600`, `resources=[]`), followed by clean exact-run teardown `HXI001` (0 remaining containers). Remaining upstream blockers keeping Task 3, Task 4, and Story 3.6 open: (1) `Hexalith.Projects` (`2.1.1` / `main` `055dd992`) has neither `EnableContainer` nor `ContainerRepository` and publishes NuGet packages only, so no confirmed Projects image repository exists to bind; (2) `Hexalith.Folders 2.3.2` (run `46247359198`) and `Hexalith.Conversations 2.2.2`/`2.2.3`/`2.3.0` (run `46725101516`) published NuGet packages only (`registry.hexalith.com/{hexalith-folders-server,hexalith-folders-workers}:2.3.2` and `registry.hexalith.com/{conversations,conversations-api}:{2.2.2,2.2.3,2.3.0}` all returned `not found`); (3) `Hexalith.Conversations` (`main` `f3d0f6cf` / `v2.3.0`) `ConversationEventStoreGatewayRegistration.TryParse` still accepts only HTTPS or loopback HTTP, incompatible with Aspire's container-projected `http://aspire.dev.internal:<port>`; and (4) Story 3.7 human-caller onboarding for live Folders happy-path and safe-denial checks.

- 2026-12-01 (Step 4 review pass): 3-layer review produced 13 findings (12 patched across 9 groups, 1 rejected as false, 0 deferred). Enrolled the three new complete-package `[Fact]` methods in `eng/tuple-ci-current-suites.json` (`complete-environment-sidecar-and-gateway-guards` `requiredCount` 10→13, `REQUIRED_TOTALS["current"]` 444→447 in `eng/run_tuple_ci.py`, updated `eng/test_tuple_sdk_suites.py` and `eng/test_tuple_collectors.py`), decoupled refusal tests from mutable live intake/image maps, switched to `hexalith-platform.json` Builds 6.x `toolVersionRange` + `references/Hexalith.Builds` catalog lookup + `Path.Combine` intake path checks, added Linux/x64 guard, positive `RequireCompletePackages` admission + `contentHash` + `RequireFamily` + `PlatformAppModel.Compose` zero-resource/zero-probe assertions, and strengthened exact intake digest + single-probe assertions. Post-patch verification passed: `test_tuple_sdk_suites` + `test_tuple_collectors` 12/12, Release `complete-environment-sidecar-and-gateway-guards` 13/13 (0 failed, 0 skipped), `PlatformRealmTransportTests` 6/6, `PlatformPackageCatalogQualificationTests` 23/23, `eng/module_intake.py --check`, `eng/builds_tuple.py`, `eng/owner_packages_lock.py --check`, and clean-worktree `eng/run_tuple_ci.py --audit-only --suite current`. Spec and Story 3.6 remain `in-progress` pending the four upstream blockers above.

## Spec Change Log

## Review Triage Log

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| Gap 1. New complete-package intake, preflight, and qualification tests are not enrolled in tuple CI | High | Patch (Group A) | Pre-verified: `.github/workflows/tuple-ci.yml` executes `PlatformCompleteEnvironmentTests` solely through `eng/tuple-ci-current-suites.json:314-328` (`-method` allowlist), and `eng/module_intake.py --check` does not cross-check intake against provenance or server bindings. |
| Blind 1. New tests are not registered in `eng/tuple-ci-current-suites.json` / `eng/run_tuple_ci.py` | High | Patch (Group A) | Same root cause as Gap 1; enroll all three new `[Fact]` methods in `complete-environment-sidecar-and-gateway-guards` and update `requiredCount` (10→13), `REQUIRED_TOTALS["current"]` (444→447), `eng/test_tuple_sdk_suites.py`, and `eng/test_tuple_collectors.py`. |
| Blind 2. Refusal tests couple to mutable live `eng/module-intake.json` / `PlatformServerBindings` state for `folders`, `conversations`, and `projects` | Medium | Patch (Group B) | Verified at `PlatformCompleteEnvironmentTests.cs:235-250,311-325`: asserting refusal against the live repo breaks as soon as Story 3.6 Task 3 binds `projects/domain` or appends Folders/Conversations/Projects intake records; drive unrecorded-owner and unbound-image refusals from an isolated temp `PlatformRoot` and explicit `Images` map. |
| Blind 3. Stale Builds 4.x `ToolVersionRange` `"[4.43.6,5.0.0-0)"` bypasses Builds 6.x consumer catalog view | Medium | Patch (Group C) | Verified at `PlatformCompleteEnvironmentTests.cs:392` and `PlatformDeclarationSet.cs:38-53`: `ConsumerProject` returns `null` for major `4` instead of `PlatformCompositionProjectName` (majors `5`/`6`); read `toolVersionRange` from `hexalith-platform.json`. |
| Blind 4. Missing positive baseline assertion for `PlatformPackageCatalogQualification.RequireCompletePackages` | Medium | Patch (Group D) | Verified at `PlatformCompleteEnvironmentTests.cs:439-474`: all five calls sit inside `Should.Throw`, leaving the happy admission path untested; assert unmodified `originalLock` returns `OwnerPackageLock` on Linux x64 when loaded bodies match the lock. |
| Blind 5. Untested `RequireCompletePackages` branches (`RequireFamily`, `contentHash`, entry guards) and unguarded Linux/x64 host assumption | Medium | Patch (Groups D, E) | Verified at `PlatformPackageCatalogQualification.cs:44-59,156-158`: non-Linux/non-x64 throws on host check before reaching lock assertions (same as Edge 1); `Hexalith.Folders.Contracts` hits `Require` rather than `RequireFamily`; add host guard, `CompleteRunner: false`, `RequireFamily` sibling mismatch, and tampered `contentHash` checks. |
| Blind 6. Weak digest (`sha256:` + length 71) and `ImageProbeRunner` assertions; missing `ReleaseCommits` omission test | Medium | Patch (Group F) | Verified at `PlatformCompleteEnvironmentTests.cs:212-215,330-356`: assertions would pass if multi-image owners returned the wrong image digest or if `ImageProbeRunner` called unexpected args or multiple probes; assert exact intake digests (and distinctness), `buildx imagetools inspect` single-call probe check, and missing `ReleaseCommits` refusal. |
| Blind 7. Dead `Hexalith.Projects.*` snapshot setup, inaccurate `folders` comment, and missing `tenants-api` / `conversations` preflight assertions | Low | Patch (Group G) | Verified at `PlatformCompleteEnvironmentTests.cs:272-273,319,328` and `PlatformServerBindings.cs:31-47`: `folders` is in `ReferenceImages` for all modes while `conversations` is unique to `_completeOwnerImages`; remove unused snapshot entries, fix comment, assert `tenants-api` digest, and exercise `conversations/domain` through `PlatformServerBindings.Resolve`. |
| Blind 8. Hand-rolled `compositionIdentity` hash and missing `PlatformAppModel.Compose` preflight zero-resource/zero-probe check | Low | Patch (Group D) | Hand-rolled hash matches `PlatformPartiesPackageFixture.cs:118` (not a defect); missing `PlatformAppModel.Compose` check is verified and trivial to add (`builder.Resources.ShouldBeEmpty()` and `probes.ShouldBe(0)` on refusal). |
| Blind 9. `eng/module-intake.json` records `tenants 8.1.2` with `"attestation": null` | False | Reject | Disproven: `Hexalith.Tenants v8.1.2` (`aeed5a8c`) returned HTTP 404 on GitHub's attestations API (no attestation bundle exists, matching `tenants 8.0.4`/`8.1.0`/`8.1.1`), so `"attestation": null` is the exact truthful value required by `eng/module_intake.py`. |
| Edge 1. Non-Linux or non-X64 host hits `RequireCompletePackages` host check before lock-entry assertions | Medium | Patch (Group E) | Verified at `PlatformPackageCatalogQualification.cs:44` and `PlatformCompleteEnvironmentTests.cs:450-473` (same root cause as Blind 5 host assumption); guard lock-entry assertions on `OperatingSystem.IsLinux() && RuntimeInformation.ProcessArchitecture == Architecture.X64`. |
| Edge 2. Hardcoded `"eng/module-intake.json"` forward-slash assertions fail on Windows | Medium | Patch (Group H) | Verified at `PlatformReleasedImages.cs:15,29` (`Path.Combine`) and `PlatformCompleteEnvironmentTests.cs:227,249,325`; assert `Path.Combine("eng", "module-intake.json")`. |
| Edge 3. `PlatformTestRepository.ReferenceRoot(sourceRoot, "Hexalith.Builds")` resolves sibling `../Hexalith.Builds` in Debug builds | Medium | Patch (Group I) | Verified at `PlatformTestRepository.cs:9-16` and `PlatformCompleteEnvironmentTests.cs:385-387`: drifted sibling `Directory.Packages.props` breaks mutated-lock assertions against committed `eng/owner-packages.lock.json`; prefer `Path.Combine(sourceRoot, "references", "Hexalith.Builds", "Props", "Directory.Packages.props")` when present. |

## Verification

- Run the focused Release Composition tests, the three catalog-builder verifiers, `eng/module_intake.py --check`, `eng/builds_tuple.py`, `eng/owner_packages_lock.py --check`, and the current tuple audit. Use `run-with-temp` for disposable workspaces.
- Run the complete selector in source and package modes with the adopted tuple. Record the descriptor, `HXI010`, `readiness.json`, loaded artifacts and exact-run teardown. Apply the repository's exact-source CI qualification separately.

### [spec-3-6-wire-the-complete-local-platform-environment.md](../../../archive-v6/spec-3-6-wire-the-complete-local-platform-environment.md)

- Original build status: in-progress.
- Recorded baseline: 332de5fd4fa84224dba5ffd830d38c8d38875747.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem.** Platform lacks the complete local entry point and runtime bindings after the Folders, Projects and Builds preparation slices.

**Approach.** Use the Builds complete selector to run EventStore, Tenants, Parties, Folders, Projects, McpCli and Memories from one command. Projects keeps Conversations as a required supporting service. One Platform gateway loads the declared extensions, and the runner builds McpCli under the run's mapping.

## Boundaries & Constraints

- Preserve individual-module, qualification, and opt-in behavior. Select one verified declaration graph and one mapping per run. Use mapped Debug projects in source mode and authenticated catalog artifacts in package mode. Keep McpCli run-scoped and stdio-only.
- Adopt the generated local realm for the Development AppHost and complete runner, as deferred in Story 3.4. Carry the synthetic tenant identifier and preserve the declared startup task. Story 3.7 owns McpCli's connected profile and discovery.
- Prepare Platform changes locally using candidate inputs with recorded identities. Final acceptance requires published owner artifacts and a signed Builds release. Keep publication and hosted changes outside this slice.

## I/O & Edge-Case Matrix

| Input | Expected |
| --- | --- |
| Complete selector | Seven MVP modules and Conversations selected once, one gateway, mapped McpCli artifact, all declared services and tasks ready. |
| Missing or mismatched owner, project, extension, catalog or image | Refuse the selection with the failing identity and input named. |
| Multiple declared deadlines | Largest finite override reported with owner and reason. Otherwise use the default. |
| Startup fails or expires | Record actual duration, name unready resources, retain diagnostics and clean up by run identity. |

</frozen-after-approval>

## Code Map

- `apphost.cs`, `PlatformDeclarationSet.cs` and `PlatformAppModel.ComposeRun` consume the runner graph. The completed Builds candidate exposes `CompositionDeclarationClosure.ComposeVerifiedModel` and reports `HXI010` plus `readiness.json`.
- Under `src/Hexalith.Platform.Composition/`, `PlatformServerBindings` locates owner projects and images. `PlatformDaprBindings` renders scoped components. `PlatformLocalProfile` binds owner inputs. `PlatformEventStoreExtensionBindings` builds the one gateway from declared extensions.
- `PlatformRoutingCatalogBootstrap`, `PlatformCatalogContractBinding` and `PlatformPackageCatalogQualification` gate readers, routes and the package run. `PlatformReleasedImages` verifies the image digests.
- `PlatformLocalRealm` and `Declarations/realm-contract.v1.json` render the Works preview realm today. Generalize the Works-specific gateway audiences and bind declared principals, including the Conversations access reader. `PlatformNativeTestPreparation` and Builds `CompositionTokenFactory` identify callers still using the runner signing key.
- The Builds selector is local commit `43206d060c33b3ee87050f57141162d84ae3d4bf`. Projects merged its extension in `4419c5598f9433e31e1d8ae727cc9238e6f67056`; the extension and package-mode executable still need release evidence. McpCli's `Build/ModuleAssemblyManifest.targets` needs source-mapped Contracts support. The Story 3.5 task handoff describes the required operator relay for `create-synthetic-tenant`.

## Tasks & Acceptance

**Execution**

- [x] `module/hexalith.module-manifest.v2.json`, `apphost.cs`, `README.md` — add the serverless Platform selector and document the complete `run`, `debug` and exact-run `down` commands. Pass one verified closure into composition.
- [x] `PlatformServerBindings.cs`, `PlatformDaprBindings.cs`, `PlatformLocalProfile.cs`, `Declarations/local-profile.json` — enroll the declared workloads. Preserve Folders' matched channel credentials, shared receipt key, separate read and scan proof keys, broker scopes for the inbound worker and dead-letter topics, `folders.events` override, and Memories index routing. Match the released Folders AppHost bindings.
- [x] `PlatformRoutingCatalogBootstrap.cs`, `PlatformCatalogContractBinding.cs`, `PlatformPackageCatalogQualification.cs`, `src/Hexalith.Platform.EventStoreHost/Program.cs` — enroll declared catalog owners and callers, keep package and reader identity checks, and map Folders safe denials to their metadata-only responses. Verify Projects' authorized Conversations advisory and membership calls.
- [x] `PlatformLocalRealm.cs`, `PlatformAppModel.cs`, `PlatformNativeTestPreparation.cs`, `Declarations/realm-contract.v1.json` — bind the generated realm's issuer, audiences and grants across the gateway and selected clients. Coordinate any runner-side token acquisition change with Builds.
- [ ] `eng/builds-tuple.json`, `.config/dotnet-tools.json`, `hexalith-platform.json`, `eng/owner_packages_lock.py`, `eng/module-intake.json`, `src/Hexalith.Platform.CatalogBuilder/OwnerPackageLock.cs`, `Declarations/provenance.json` — adopt authenticated releases, update gitlinks and generate locks and snapshots per `eng/tuple-source-preparation.md`. Require released executable identities for package startup.
- [x] `tests/Hexalith.Platform.Composition.Tests/` — extend declaration, realm, catalog and lifecycle tests for the matrix. Capture an isolated complete run and verify exact-run teardown.

**Acceptance Criteria**

- Given the compatible pins, when the Platform manifest runs in source mode, then all declared workloads reach readiness within the effective deadline and a run-scoped McpCli builds from the mapped Contracts. The runner reports the deadline, its override status and the measured duration.
- Given the ready environment, when an authorized Folders command reaches the composed gateway, then the declared adapter runs and the worker and Memories consumers receive their intended deliveries. Safe denials preserve their status and response shape.
- Given authenticated package inputs, when the complete selector runs in package mode, then the same graph uses locked Release artifacts. Missing inputs fail with the named identity.
- Given the source-mode complete run with slice 5's Builds and Platform candidates (`refs/hexalith-candidates/story-3-6-slice-5`), when it reaches readiness, then the writer-protocol cutover used a realm-signed operator token, `tenants/create-synthetic-tenant` passed, and the descriptor names the synthetic tenant. This criterion moved here from slice 5 on 2026-11-28.

## Implementation Notes

- The selector and README are present. The existing `apphost.cs` remains the thin entry point and calls `PlatformAppModel.ComposeEntry`. The complete runner uses the declaration closure passed through the Builds model call. It requires one scheduled Tenants operator task with the declared executable and arguments before adding resources.
- The local model binds Folders and Projects to the composed gateway, preserves Folders' owner-specific subscription and proof settings, and selects local realm principals from the declaration graph. The gateway registers the metadata-only denial handler before EventStore's global exception handler. Package preflight verifies owner package bytes and requires the released image digest for each image-bound workload.
- The Release build and 64 focused Platform tests passed. The exact Builds candidate `43206d060c33b3ee87050f57141162d84ae3d4bf` passed 21 fixture tests for complete selection, override and timeout diagnostics, mapped fixture Contracts, and exact-run teardown. All 77 Python identity checks, the module intake check, and the current authenticated owner-lock and Builds-lock checks passed. [Platform tests](../../../../../evidence/story-3-6-platform/composition-tests.log) · [Builds fixture tests](../../../../../evidence/story-3-6-platform/builds-candidate-focused.log) · [Identity checks](../../../../../evidence/story-3-6-platform/identity-tests.log)
- The final Release rerun passed all 73 selected Platform tests. It covers the exact Folders and Projects workload identities for Dapr grants, the existing Conversations source diagnostic and package boundary, and the generated realm configuration. The standalone Keycloak smoke test passed and its container was removed. A broader sweep timed out after 94 passes and one opt-in skip. [Final Platform rerun](../../../../../evidence/story-3-6-platform/final-platform-verification.log) · [Broader run and Keycloak](../../../../../evidence/story-3-6-platform/independent-verification.log)
- Pinned Builds `6.8.4` refused the real selector with `HXP020` and named Parties before assigning a run ID. Builds `6.8.5` reports source `deccbc3bcf4ed687ecf4d556ebe356fe57148777`, which predates the selector candidate. Builds still needs the operator relay and tenant identifier handoff. McpCli still requires source-mapped Contracts support. [Pinned invocation](../../../../../evidence/story-3-6-platform/pinned-run.log) · [Builds release identity](../../../../../evidence/story-3-6-platform/newer-builds-identity.log)
- The generated realm is selected for the complete Development profile. Default reference-composition adoption still needs workload principal bindings independent of the complete selector. Package startup refuses owner containers while the generated issuer is on host loopback. Completing package mode also requires the signed catalog and owner snapshots, released Projects extension and owner executable images. The live Folders delivery and denial path, authorized Projects advisory and membership calls, seven-module readiness, and exact-run teardown of the live environment await compatible inputs. Story 3.6 stays `in-progress`.
- Follow-up Platform wiring on 2026-11-28 (with pinned Builds `6.10.0+aebabdadadffa108801992253c7910f37437b115`): completed Projects channel and shared `HumanAuthorityReceipt` bindings (`PlatformLocalProfile.BindProjects` + `PlatformServerBindings`), added `projects` Dapr gateway rules (`/api/v1/commands`, `/api/v1/streams/read/workload`) and `folders -> memories` (`GET /api/search`), rendered and attached the `projects-conversation-start-setup` Dapr state store component, expanded `PlatformRoutingCatalogBootstrap` (`BoundStreamRead:AllowedDomains:projects`, `BoundOwnerQuery:AllowedQueries:projects` for Conversations, Folders, Tenants and Parties, and `GatewayQueryDomains` across all five query owners), granted `projects` `eventstore:stream-read` in `realm-contract.v1.json` and `AllowAnonymousDevelopment=false` in `PlatformLocalRealm`, deferred Conversations' six realm-supplied settings in `PlatformLocalProfile` when `UseGeneratedRealm` is active, and guarded direct-host `PlatformGatewayStartup` from reading a symmetric signing key under the generated realm. Independent 3-layer review (21 findings) applied patches for `"system"` tenant binding on `eventstore-bound-query-tenants`, `projects-conversation-start-setup` dynamic `AppId` scope and `"projects"` ownership, fail-closed `UseGeneratedRealm && !hasGateway`, whitespace receipt guard, `BindProjects` `AllowAnonymousDevelopment=false`, route `AppId` verification in `ResolveProjectsAllowedOwnerQueries`, and strengthened test coverage (factory-resolved `PlatformGatewayStartup` check, `HEXALITH_LOCAL_REALM_BINDINGS_EVENTSTORE`, YAML parsing, RSA key-pair match, missing-query refusal, and cross-platform exact-run teardown); deferred OIDC direct-host writer-protocol cutover and Projects manifest capability declaration to `../../../deferred-work.md`. Post-patch verification passed 132/132 Release composition/realm/enrollment/catalog/extension tests (0 failed, 0 skipped), 381/381 Python eng tests, `builds_tuple.py`, `owner_packages_lock.py --check`, and `hexalith-module validate`. Running `hexalith-module run --manifest module/hexalith.module-manifest.v2.json` with Builds `6.10.0` built McpCli and the Platform model cleanly, then stopped at `--validate-platform` (`HXP020`) because Builds `6.10.0` `CompositionStartupTasks.Select` only schedules `per-start-verify` tasks (omitting Tenants' `once-per-environment-creation` operator task `create-synthetic-tenant`), and Builds `WriterProtocolCutover` still signs with the symmetric runner key rather than the generated realm. Exact-run `down --run-id` cleanly removed the failed run workspace and state. Story 3.6 and Slice 4 remain `in-progress` pending upstream Builds operator-task/OIDC cutover support and published Projects/owner package artifacts.

- 2026-11-28 (slice 5 hand-back): complete run `27cc3137f6a435a8d6384d268a02f381`, which used slice 5's candidates, got past preflight and the composed gateway. Memories then failed the development catalog bootstrap with `undeclared-acl-operation` and Projects with `acl-grant-has-no-finite-authenticated-receiver` (`RouteCatalogTopologyValidator.cs:99,134,257` in EventStore). The grants come from this slice's wiring, for example the Folders→Memories `GET /api/search` rule in `PlatformDaprBindings.cs`, which no catalog invocation declares. Fix these before the next complete run. The evidence is in `evidence/story-3-6-platform/slice-5-verification.log`.
- 2026-11-29 (complete source live verification on pinned Builds `6.11.0+388e2f73887dbac852fac21cd7f917ef38726eab` and Dapr `1.19.2`): fixed the two slice-5 catalog-bootstrap blockers (`PlatformDaprBindings.cs`: removed undeclared `folders -> memories GET /api/search` Dapr ACL rule and preserved exact non-wildcard paths for `projects`), then resolved a third live runtime blocker where `daprd` probed `/dapr/config` (actor hosts) and `/dapr/subscribe` (`folders-workers` programmatic subscriptions) through Aspire's immediately-open DCP proxy ports while 11+ projects were still compiling (`EnableAppHealthCheck = false`), dropping `AggregateActor` registration (`FailedPrecondition desc = did not find address for actor`) and worker subscriptions. Initial live complete source run `94c35c3390c21c8d8b7806f1d18a17b6` reached `HXI010` in `348.975s` (`deadline=600s`, `effectiveDeadlineIsOverride=false`), with 33/33 resources `Healthy`, all 13/13 application `/ready` endpoints returning HTTP 200, loaded EventStore extensions `folders@1` and `projects@1`, realm-signed writer-protocol v2 cutover active, `tenants/create-synthetic-tenant` passing for synthetic tenant `g4t-94c35c3390c2` (named in `plan.json`, `realm-instance.json`, and `hexalith-local-realm.json`), `eventstore-dapr-cli` registering all 12 actor types (`AggregateActor` count=2), `folders-workers-dapr-cli` registering both programmatic subscriptions (`folders.events`, `tenants.events`) and materializing `projection:folders:tenant-access:g4t-94c35c3390c2`, `memories` running its `provision-folders-index` workflow with `memories-events` subscribed, and run-scoped `McpCli` Debug artifact built from mapped Contracts (`--help` exit 0), followed by exact-run teardown `HXI001`. Independent 3-layer code review (15 findings) caught and patched a high-severity defect where a direct-HTTP `Memories__BaseAddress` override on `folders` bypassed `memories`' Dapr sidecar (triggering 401 from `DaprApplicationTokenMiddleware` on `APP_API_TOKEN` and diverging from `Folders.AppHost`), extended `/alive` app-health discovery (`EnableAppHealthCheck = true`, `AppHealthCheckPath = "/alive"`, `AppHealthProbeInterval = 5`, `AppHealthProbeTimeout = 2000`) unconditionally to `folders-workers` and to `eventstore`, `memories-access-telemetry`, and `parties` in complete/realm mode (live run `43cd36bd674d6a4e0e5f1e20df62de07` proved `memories` deadlocks `/alive <-> daprd` because `Hexalith.Memories.Server` tags `DaprSidecarHealthCheck` with `"live"`, so `memories` stays excluded and its upstream fix is deferred alongside upstream `folders -> memories GET /api/v1/search` catalog declaration), simplified `PlatformDaprBindings.cs` `projects` exact-path matching to `if (appId == "projects")`, and tightened `PlatformCompleteEnvironmentTests.cs` (asserting all 4 enabled and 9 disabled complete-mode sidecars, `defaultAction: deny`, and `Memories__BaseAddress` absence). Post-patch verification passed: live complete source run `ec8b9ae59bdb1234cb50f23dea29b3ad` reached `HXI010` in `350.635s` (`deadline=600s`, run-scoped `McpCli` built) and tore down cleanly with `HXI001` (`remainingResources.isEmpty=true`); package mode (`--mode package`) failed closed with `HXP020` naming missing `Hexalith.Parties` release snapshot/provenance (`Declarations/parties.json`, `Declarations/provenance.json`); automated controls passed (`builds_tuple.py`, `owner_packages_lock.py --check`, `hexalith-module validate`, 382/382 Python eng tests, and 96/96 focused Release Platform Composition tests with 0 skipped). Package-mode acceptance (upstream published owner snapshots/Projects extension/owner images and container-reachable realm issuer), default non-complete Development realm adoption, and live human-JWT Folders `CreateFolder`/safe-denial calls against `platform-local-realm` (awaiting human user onboarding in Story 3.7) remain open; Story 3.6 stays `in-progress`. [Live complete source verification](../../../../../evidence/story-3-6-platform/complete-source-live-verification.log)
- Story 3.6 fix-forward on 2026-11-29. Commit `2ce376fcb6957c5356566a35c7bb23512a0f8b12` landed as `fix: story 2.14` and changed the Dapr invocation rules, added a direct Folders-to-Memories binding, and added an EventStore host exception logger. Commit `fd027501f67c60de008b32b601143717da424846` removed the scratch-path logger so the EventStore exception middleware can preserve the original safe denial. Commit `45fd1226eb41328ec9be5abce73f52080a612415` removed the direct Memories binding and gated sidecar discovery on `/alive`. The source-run results above cover the resulting Story 3.6 wiring. Story 2.14 enrolls the guarding tests in tuple CI and records their Release package-mode test results. [Story 2.14 closeout](../../epic-test-modules-against-real-services-locally-and-in-ci/tickets/story-pin-builds-and-owner-modules-by-released-version-plan.md)

- 2026-11-29 (default Development AppHost realm adoption and direct OIDC cutover): adopted the generated local realm for the default Development AppHost (`PlatformAppModel.Compose(builder)` with no `ActiveModule`/`DeclarationPath`, preserving individual-module, qualification, and Timesheets/Works/Agents opt-in behavior), added enrolled-owner workload principal selection in `PlatformLocalRealm.PrepareDevelopment` independent of `module/hexalith.module-manifest.v2.json`, derived `Authentication__DaprInternal__AllowedCallers__*` strictly from selected realm credentials (`PlatformLocalRealm.cs` + `PlatformLocalProfile.cs`), and wired `PlatformGatewayStartup` to Builds `6.11.0`'s `ICompositionOperatorTokenSource` (`PlatformRealmOperatorTokenSource`) with fail-closed exclusivity against symmetric signing keys so direct Development AppHost runs activate EventStore's writer protocol under the generated realm (resolving 2026-11-28 Blind 2 / Edge 1). Independent 3-layer code review of `c9177c70..601fcec0` (19 findings: 7 Blind Hunter, 8 Edge Case Hunter, 4 Verification Gap) produced 0 `intent_gap`, 0 `bad_spec`, 0 new deferrals, 2 rejections, and 10 targeted patch groups applied across `PlatformAppModel.cs` (reject whitespace `Platform:DeclarationPath`, enable generated realm when `Platform:DeclarationPath` resolves to `CompleteManifest`, remove `packageLock is not null &&` gate on container-loopback refusal, scope `binding` to non-realm branch and guard `operatorTokenSource`), `PlatformGatewayStartup.cs` (validate `activationTimeout` in `(0, uint.MaxValue - 1]` ms and normalize `_signingKey` under `tokenSource`), `PlatformLocalRealm.cs` (validate JSON `ValueKind` and `applicationPrincipal == true`, derive fallback `platform/*` principals directly from `PlatformRealmContract` matched against enabled declared server `appId`s, and derive `Authentication__DaprInternal__AllowedCallers__*` from selected `eventstore`-targeting service clients), and the test suites (`[Collection("Platform file entry")]`, `"Platform:Hosted:Enabled"` clear, `builder.Services[0]` ordering, non-complete `Platform:ActiveModule`/`Platform:DeclarationPath` exclusion, `folders`/`projects`/disabled-server fallback principal selection, `lifecycle.startup.override.timeoutSeconds` propagation, `Authorization` Bearer prefix check, `MarkFailed` on realm failure, and `activationTimeout` runtime enforcement). Post-patch verification passed: 194/194 Release Platform Composition tests (0 failed, 0 skipped), 382/382 Python `eng/` unit tests, `eng/builds_tuple.py`, `eng/owner_packages_lock.py --check`, and `dotnet tool run hexalith-module -- validate --manifest module/hexalith.module-manifest.v2.json`. Task 5 (package-mode acceptance: upstream Builds release adding `Hexalith.Projects.EventStoreExtensions` and complete `release_declarations.py` snapshots, published owner container image digests in `eng/module-intake.json`, and container-reachable realm issuer) and live human-JWT Folders `CreateFolder`/safe-denial calls against `platform-local-realm` (awaiting human user onboarding in Story 3.7) remain open; Story 3.6 stays `in-progress`.

## Spec Change Log

## Review Triage Log

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| Gap 1. Vacuous `PlatformGatewayStartup` check (`ImplementationType`) | High | Patch (Group A) | `PlatformAppModel.cs:633` uses a factory `ServiceDescriptor`, leaving `ImplementationType == null`; removing `!options.UseGeneratedRealm` still passes the test. |
| Gap 2. Expanded `GatewayQueryDomains` unverified in Keycloak bindings | Medium | Patch (Group B) | No test inspects `HEXALITH_LOCAL_REALM_BINDINGS_EVENTSTORE` on `platform-local-realm` for `folders`, `tenants`, and `parties` bound query grants. |
| Gap 3. Rendered `projects-conversation-start-setup.yaml` content unverified | Medium | Patch (Group C) | `AddDaprComponent` does not parse `LocalPath` at compose time, so missing or invalid YAML (`redisHost`, `keyPrefix`, `scopes`) passes the current test. |
| Gap 4. `RequireOwnerQuery` refusal path untested | Medium | Patch (Group D) | Deleting the `InvalidDataException` guard in `RequireOwnerQuery` still passes every test because only the complete happy-path catalog is tested. |
| Blind 1. Vacuous `PlatformGatewayStartup` assertion | High | Patch (Group A) | Same root cause as Gap 1: factory registration leaves `ImplementationType == null`. |
| Blind 2. Missing writer-protocol cutover for direct `UseGeneratedRealm` runs | Medium | Defer (Group E) | Builds 6.10.0 `CompositionWriterProtocolCutover.ActivateAsync` only supports symmetric HS256 signing and `realm-contract.v1.json` has no cutover client; requires coordinated Builds/realm OIDC cutover work. |
| Blind 3. `projects-conversation-start-setup` ownership, hardcoded scope, and `Capabilities` | Medium | Patch (Group F) + Defer | Fixed in Platform: use resolved `projects` `AppId` for `scopes` and attribute `PlatformResourceOwnerAnnotation` to `"projects"`. Deferred: exposing it in `PlatformDaprBindings.Capabilities` requires a Projects manifest capability declaration. |
| Blind 4. `UseGeneratedRealm` silently omits inputs without `eventstore` gateway | Medium | Patch (Group G) | `PlatformAppModel.cs:320` only creates the realm when `hasGateway` is true, so `UseGeneratedRealm && !hasGateway` would skip keys without `PlatformLocalRealm` running; fail closed before adding resources. |
| Blind 5. `AllowAnonymousDevelopment=false` only set in `PlatformLocalRealm` | Low | Patch (Group H) | `ProjectsAuthenticationOptions.AllowAnonymousDevelopment` defaults to `false`, and setting it in `PlatformLocalProfile.BindProjects` is a one-line explicit guard for non-realm `projects` compositions too. |
| Blind 6. `BindProjects` channel-token overwrite and missing failure/order tests | Low | Patch (Group I) | Per-run random channel-token generation matches `BindFolders`; add direct tests for missing `eventstore` refusal and `BindProjects`-before-`BindFolders` shared receipt. |
| Blind 7. Unverified `GatewayQueryDomains`, `BoundStreamRead` key pair, and `RequireOwnerQuery` route `AppId` | Medium | Patch (Groups B, D, J) | Verify `HEXALITH_LOCAL_REALM_BINDINGS_EVENTSTORE`, RSA key-pair match for `projects`, and route `AppId` + refusal tests for `RequireOwnerQuery`. |
| Blind 8. Temp workspace leak on early test assertion failure | Medium | Patch (Group K) | `renderedDirectory` was assigned 40 lines after `PlatformAppModel.Compose`, so earlier assertion failures bypass `finally` cleanup. |
| Blind 9. Missing-extension refusal not exercised by `CompleteCompositionRefusesMissingMappedOwnerOrExtensionBeforeAddingResources` | Low | Patch (Group L) | `EventStoreExtensionCompositionTests` covers extensions separately, but this test's name promised extension refusal; add an explicit missing-extension check here too. |
| Blind 10. POSIX-only `DockerCommand = "true"` and synthetic expiry test | Low | Patch (Group M) | Make `DockerCommand` cross-platform; `StartAsync` expiry requires `Hexalith.Builds.Module.Cli` (`ExecutingToolIdentity.Capture`) which is covered by Builds' own suite. |
| Blind 11. Unused `using Microsoft.Extensions.Hosting;` | Low | Patch (Group A) | Becomes actively used by the Group A fix calling `GetServices<IHostedService>()`. |
| Edge 1. Direct host `UseGeneratedRealm` leaves writer-protocol health check unhealthy | Medium | Defer (Group E) | Same root cause as Blind 2 (upstream Builds HS256-only `CompositionWriterProtocolCutover`). |
| Edge 2. `UseGeneratedRealm` without `eventstore` gateway skips auth settings | Medium | Patch (Group G) | Same root cause as Blind 4; fail closed in `PlatformAppModel.Compose` when `UseGeneratedRealm && !hasGateway`. |
| Edge 3. `tenants` bound query grant omits `"system"` tenant | High | Patch (Group N) | Verified in `ProjectOwnerBootstrapVerifier.cs:24`: `ResolveTenantOwnerAuthority` queries `tenants` under tenant `"system"`; include `"system"` in `eventstore:bound-tenant` for `audience == "tenants"`. |
| Edge 4. Whitespace-only receipt key accepted by `SharedHumanAuthorityReceiptKey` | Low | Patch (Group O) | `string.IsNullOrEmpty(receipt)` accepts whitespace; switch to `string.IsNullOrWhiteSpace(receipt)`. |
| Edge 5. Descendant `/api/v1/commands/*` grant would widen `projects` ACL | False | Reject | `PlatformDaprBindings.cs:102-107` grants `projects` only `/api/v1/commands`, `/api/v1/queries/owner-authority/workload`, and `/api/v1/streams/read/workload`; no `/api/v1/commands/*` descendant exists for `projects`, so widening never occurs. |
| Edge 6. Early assertion failure leaks temp workspace and secrets | Medium | Patch (Group K) | Same root cause as Blind 8; capture `renderedDirectory` immediately after `PlatformAppModel.Compose`. |
| 2026-11-29 Blind 1. Direct HTTP `Memories__BaseAddress` on `folders` fails 401 against `memories` `DaprApplicationTokenMiddleware` | High | Patch (Group A) | Verified: `Hexalith.Memories.Server/Program.cs:38` validates `dapr-api-token` against `APP_API_TOKEN` (`PlatformLocalProfile.cs:92`), so direct HTTP bypasses the sidecar and fails 401; `Folders.AppHost/Program.cs:119` does not set `Memories:BaseAddress`. Remove lines 605-606 in `PlatformAppModel.cs`. |
| 2026-11-29 Blind 2. `discoverViaAppHealth` excludes other actor hosts (`memories`, `memories-access-telemetry`, `parties`) | Medium | Patch (Group B) + Defer | Verified: `memories-access-telemetry` and `parties` have pure self-liveness `/alive` and are now included in complete/realm `discoverViaAppHealth`; `memories` (`MemoriesServerServiceCollectionExtensions.cs:178`) tags `DaprSidecarHealthCheck` with `"live"`, causing a circular `/alive <-> daprd` deadlock in live run `43cd36bd` (`HXR021`), so `memories` stays excluded and its upstream `"live"` tag fix is deferred. |
| 2026-11-29 Blind 3. Gating `discoverViaAppHealth` on `CompleteRunner \|\| UseGeneratedRealm` exposes non-complete `folders-workers` runs | Medium | Patch (Group B) | Verified: `folders-workers` is the sole `Dapr__DeclarativeSubscriptions=false` server (`PlatformServerBindings.cs:141`) and is absent from the default 7-server graph (`PlatformAppModelTests.cs:226`); enable `discoverViaAppHealth` unconditionally for `folders-workers`. |
| 2026-11-29 Blind 4. Hardcoded `projects && eventstore` exact-path rule and misleading trie comment | Low | Patch (Group C) | Dapr trie-breakage subclaim is false (`RouteCatalogTopologyValidator.cs:250` confirms literal parent grants act as prefix grants); simplify `PlatformDaprBindings.cs:255` to `if (appId == "projects")` and clarify the comment. |
| 2026-11-29 Blind 5. `hasMemories` -> `containers["memories"]` throws `KeyNotFoundException` when `"memories"` server is absent | Medium | Patch (Group A) | Verified: `PlatformAppModel.cs:278` sets `hasMemories` for any `memories`-module server, so line 606 throws `KeyNotFoundException` if `"memories"` is absent; eliminated by deleting lines 605-606. |
| 2026-11-29 Blind 6. Missing negative/branch tests for `discoverViaAppHealth` and tautological `2000 < 5 * 1000` assertion | Medium | Patch (Group D) | Verified: non-target complete-mode sidecars are never asserted to keep `EnableAppHealthCheck == false` + null probe fields, `CompleteRunner = true` is unchecked, and line 506 is tautological after literal `2000`/`5` assertions. |
| 2026-11-29 Blind 7. Incomplete ACL assertions and stale test name in `PlatformCompleteEnvironmentTests.cs` | Low | Patch (Group D) | Verified: lines 241-252 omit `CallerAppId`/`HttpMethods`, lines 458-474 omit `defaultAction`/`httpVerb`/`action`, and line 203 still mentions `MemoriesAccess`. |
| 2026-11-29 Edge 1. Complete-mode actor hosts `memories`, `memories-access-telemetry`, `parties` excluded from `discoverViaAppHealth` | Medium | Patch (Group B) + Defer | Same root cause as 2026-11-29 Blind 2; `memories-access-telemetry` and `parties` added to complete/realm `discoverViaAppHealth`, while `memories` stays excluded and deferred due to its `"live"` `DaprSidecarHealthCheck` deadlock. |
| 2026-11-29 Edge 2. `folders-workers` without `CompleteRunner`/`UseGeneratedRealm` loses programmatic `/dapr/subscribe` discovery | Medium | Patch (Group B) | Same root cause as 2026-11-29 Blind 3; always enable `discoverViaAppHealth` for `folders-workers`. |
| 2026-11-29 Edge 3. `folders` direct `Memories__BaseAddress` fails 401 against `memories` `APP_API_TOKEN` middleware | High | Patch (Group A) | Same root cause as 2026-11-29 Blind 1; remove the direct `Memories__BaseAddress` override. |
| 2026-11-29 Edge 4. `hasMemories` with auxiliary servers only throws `KeyNotFoundException` on `containers["memories"]` | Medium | Patch (Group A) | Same root cause as 2026-11-29 Blind 5; eliminated by removing lines 605-606. |
| 2026-11-29 Edge 5. Non-`eventstore` caller on `projects` bypasses `projects && eventstore` exact-path guard | Low | Patch (Group C) | No non-`eventstore` caller is currently declared on `projects`, but `restrictAuxiliaryToInvocations: true` is host-wide; deleting `&& group.Key == "eventstore"` is a direct simplification. |
| 2026-11-29 Edge 6. Removing `folders -> memories GET /api/search` leaves hosted and local Dapr graphs without search invocation grant | Medium | Defer (Group E) | Verified: `Hexalith.Memories.Server/Program.cs:26` declares empty inbound invocations (`[]`) and its search route is `/api/v1/search`, so re-adding a synthetic ACL rule breaks `RouteCatalogTopologyValidator`; requires upstream Memories/Folders catalog & manifest declaration. |
| 2026-11-29 Edge 7. Spec claims Folders bindings match released `Folders.AppHost`, while diff adds direct HTTP `Memories__BaseAddress` | High | Patch (Group A) | Same root cause as 2026-11-29 Blind 1: `Folders.AppHost/Program.cs:119` omits `Memories:BaseAddress` and defers `folders -> memories` search invocation; deleting lines 605-606 restores parity. |
| 2026-11-29 Gap 1. Non-target complete-mode sidecars unverified to keep `EnableAppHealthCheck == false` and null probe fields | Medium | Patch (Group D) | Pre-verified: dropping or widening `server.ResourceId` filter in `PlatformAppModel.cs:579-580` passes all tests; assert all non-target complete-mode servers keep `EnableAppHealthCheck == false` and null path/interval/timeout. |
| 2026-11-29 Task 4 Gap 1. Realm-backed `PlatformGatewayStartup` `builder.Services[0]` ordering unverified | Medium | Patch (Group A) | Pre-verified: replacing `Insert(0, ...)` with `AddSingleton(...)` at `PlatformAppModel.cs:688` still passes both generated-realm tests; assert `builder.Services[0]` resolves to `PlatformGatewayStartup`. |
| 2026-11-29 Task 4 Gap 2. Non-default `Platform:ActiveModule` and `Platform:DeclarationPath` exclusion from generated realm unverified | Medium | Patch (Group B) | Pre-verified: dropping `(active is null && declaration is null)` or `&& declaration is null` at `PlatformAppModel.cs:70` still passes every test; assert `platform-local-realm` absence and `UsesSigningKey == true` for non-complete `ActiveModule` and `DeclarationPath`. |
| 2026-11-29 Task 4 Gap 3. `SelectDevelopmentDeclarations` fallback principals for `folders` and `projects` untested | Medium | Patch (Group C) | Pre-verified: removing `folders` and `projects` fallback entries in `PlatformLocalRealm.cs:124,126` still passes every test; add unit test without `CompleteManifest`. |
| 2026-11-29 Task 4 Gap 4. `PlatformGatewayStartup` timeout forwarding and `PlatformAppModel` deadline-override / signing-key timeout wiring unverified | Medium | Patch (Group D) | Pre-verified: hardcoding `2m` in `ExecuteAsync` or `10m` in `PlatformAppModel.cs:684` or omitting timeout at line `692` still passes all tests; verify runtime timeout enforcement, signing-key timeout, and manifest override propagation. |
| 2026-11-29 Task 4 Blind 1. `SelectDevelopmentDeclarations` ignores `applicationPrincipal == true` and enabled server state | Medium | Patch (Group E) | Verified: `PlatformLocalRealm.cs:115,130` checked only non-empty `name` and `modules.Contains(moduleId)`, letting non-application needs suppress principals and disabled servers receive clients; check `applicationPrincipal == true` and enabled server `appId`s (keeping explicit `platform` manifest needs intact). |
| 2026-11-29 Task 4 Blind 2. Hardcoded principal table and 5 caller names in `PlatformLocalRealm.cs` (and `Render` divergence) | Low | Patch (Group E) | Duplicated principal table and caller list verified and replaced by deriving directly from `PlatformRealmContract` (`contract.Model.Clients` and `GatewayCallers`); `Render` divergence subclaim is false because `PlatformLocalRealmTests.cs:210` intentionally tests pure contract rendering. |
| 2026-11-29 Task 4 Blind 3. Uncleared `Authentication__DaprInternal__AllowedCallers__*` and skipped `options.Configuration` under `UseGeneratedRealm` | False | Reject | Disproven: `Hexalith.Platform.EventStoreHost` and `Hexalith.EventStore.Server` have no `AllowedCallers` appsettings defaults, and `PlatformLocalProfile.cs:35-41` intentionally defers all realm-owned keys to `PlatformLocalRealm` under `UseGeneratedRealm`. |
| 2026-11-29 Task 4 Blind 4. Whitespace `Platform:DeclarationPath`, complete manifest via `DeclarationPath`, `packageLock`-gated container guard, unused `binding`/`!` | Medium | Patch (Groups F, G) | Verified: `PlatformAppModel.cs:62,70,235,682-688` skipped whitespace check on `DeclarationPath`, missed `UseGeneratedRealm` when `DeclarationPath` targets `CompleteManifest` without `ActiveModule`, gated container-loopback refusal on `packageLock is not null`, and resolved unused `binding` with `operatorTokenSource!`. |
| 2026-11-29 Task 4 Blind 5. Unvalidated `activationTimeout` and nullable `_signingKey` on `PlatformGatewayStartup` | Medium | Patch (Group H) | Verified: `PlatformGatewayStartup.cs:16-37` accepted `<= TimeSpan.Zero`, `Timeout.InfiniteTimeSpan` (disabling deadline), and `> uint.MaxValue - 1` ms, and stored `null!` in `_signingKey` under `tokenSource`. |
| 2026-11-29 Task 4 Blind 6. Missing `[Collection("Platform file entry")]` and double workspace dispose in `PlatformCompleteEnvironmentTests.cs` | Medium | Patch (Group I) | Verified: `DefaultDevelopmentAppHostAdoptsGeneratedLocalRealmWithSelectedPrincipalsAndRealmCutover` mutates process-wide `HEXALITH_SOURCE_MAPPING_*` without `[Collection("Platform file entry")]` and manually disposes `PlatformCompositionWorkspace` inside `await using ServiceProvider`. |
| 2026-11-29 Task 4 Blind 7. Unchecked `Bearer ` slice, untested `MarkFailed` on realm failure, and missing ordering/timeout/fallback assertions | Medium | Patch (Groups A, C, D, J) | Verified: `WriterProtocolStartupTests.cs:101` sliced `Authorization` without prefix check and passed `workspace: null`; overlaps Gaps 1, 3, 4 on composition assertions. |
| 2026-11-29 Task 4 Edge 1. Out-of-range or `Timeout.InfiniteTimeSpan` `activationTimeout` in `PlatformGatewayStartup` | Medium | Patch (Group H) | Same root cause as Task 4 Blind 5; validate `activationTimeout > TimeSpan.Zero` and `<= uint.MaxValue - 1` ms in constructor. |
| 2026-11-29 Task 4 Edge 2. Package-mode `SourceMapping` via `Compose(builder)` bypasses `packageLock`-gated container-loopback guard | Medium | Patch (Group F) | Same root cause as Task 4 Blind 4; remove `packageLock is not null &&` at `PlatformAppModel.cs:235`. |
| 2026-11-29 Task 4 Edge 3. Complete manifest passed via `Platform:DeclarationPath` without `ActiveModule` leaves `UseGeneratedRealm = false` | Medium | Patch (Group G) | Same root cause as Task 4 Blind 4; detect resolved `CompleteManifest` path at `PlatformAppModel.cs:62-70`. |
| 2026-11-29 Task 4 Edge 4. Null `declarations` to internal `PrepareDevelopment` throws `NullReferenceException` | False | Reject | `PrepareDevelopment` is `internal`, no caller passes `null` (`PlatformDeclarationSet.Load` never returns null), and throwing loudly on an unreachable null is not a defect. |
| 2026-11-29 Task 4 Edge 5. `identityNeeds` with `applicationPrincipal: false` or unexpected JSON kind in `SelectDevelopmentDeclarations` | Medium | Patch (Group E) | Same root cause as Task 4 Blind 1; validate JSON `ValueKind` and `applicationPrincipal == true` in `PlatformLocalRealm.cs:109-118`. |
| 2026-11-29 Task 4 Edge 6. Parallel env-var race on `HEXALITH_SOURCE_MAPPING_*` without `[Collection("Platform file entry")]` | Medium | Patch (Group I) | Same root cause as Task 4 Blind 6; add `[Collection("Platform file entry")]` to `PlatformCompleteEnvironmentTests`. |
| 2026-11-29 Task 4 Edge 7. Ambient `Platform__Hosted__Enabled=true` routes `ComposeEntry` test to hosted probe | Low | Patch (Group I) | Verified: `PlatformCompleteEnvironmentTests.cs:542-549` cleared seven `Platform:*` keys but omitted `Platform:Hosted:Enabled`, which `ComposeEntry` checks first at `PlatformAppModel.cs:25`; clear it in the test. |
| 2026-11-29 Task 4 Edge 8. Missing/short `Authorization` header triggers `ArgumentOutOfRangeException` slice in test handler | Low | Patch (Group J) | Same root cause as Task 4 Blind 7; guard with `StartsWith("Bearer ", StringComparison.Ordinal)` and return `Results.Unauthorized()` otherwise. |

## Verification

- Use `run-with-temp` for disposable builds, test checkouts and live run data. Save sanitized evidence outside the temporary workspace and verify teardown by the exact run ID.
- `dotnet tool run hexalith-module -- run --manifest module/hexalith.module-manifest.v2.json` — expect declared readiness and a mapped McpCli build. Repeat with `--mode package` after the release inputs are available.
- Run the Platform Composition tests and the Builds tuple, owner-lock and intake checks. Capture the run descriptor, `HXI010`, `readiness.json`, loaded extension identities and the McpCli build evidence for live acceptance.

### [spec-3-6-create-the-synthetic-tenant-in-the-complete-run.md](../../../archive-v6/spec-3-6-create-the-synthetic-tenant-in-the-complete-run.md)

- Original build status: done.
- Recorded baseline: 1ae50cd1ce23016de5046adf81034e9ff0162d69.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The complete selector stops at `--validate-platform` (`HXP020`) because Builds 6.10.0 never schedules Tenants' `once-per-environment-creation` task `create-synthetic-tenant`. The task's operator relay cannot live in the Builds runner. Under the generated realm the gateway accepts only realm-issued RS256 tokens, and the proof key, Dapr token and realm client secrets exist only in the AppHost. The writer-protocol cutover fails for the same reason, so EventStore never becomes healthy.

**Approach:** Builds schedules environment-creation tasks, records a private invocation path for each in the run plan and passes it as `HEXALITH_TASK_INVOCATION_PATH`. Builds also lets the model supply the cutover's operator token. Platform adds a local operator principal to the generated realm and uses it for the cutover. It also hosts a loopback relay in the AppHost. The relay bootstraps the operator as global administrator, then forwards the task's submit and status calls to EventStore's bound-workload and status endpoints. The composed gateway skips the erasure-root protection registration only in a runner-owned Development run, so the complete run can start. Native preparation creates the run tenant as a synthetic tenant, so the task is a no-op in Parties runs.

**Decisions (2026-11-28):**
- This slice covers the task scheduling, the realm-signed cutover and the AppHost relay together. The maintainer kept the full spec at about 2,700 tokens.
- Builds schedules every declared `once-per-environment-creation` task in every Platform composition. The relay uses realm operator tokens when the generated realm is active and runner-key tokens otherwise.
- Renegotiated after implementation (maintainer adopted all four recommendations): add a Development-only gateway protection exemption to this slice; let the creation token carry the global-administrator role; fix the Parties native preparation here; keep the Platform code on a protected candidate commit, not in the main checkout.

## Boundaries & Constraints

**Always:**
- Builds stays owner-agnostic, with no Tenants, realm or route knowledge. Runs without the generated realm keep the HS256 cutover. `per-start-verify` tasks behave as before.
- The invocation file lives in the private run workspace with owner-only permissions. It holds only a per-run relay credential, never a realm token or key, and is written before `readiness.json`. The relay listens only on loopback, accepts only that credential and serves only the task's two calls.
- The operator is a confidential client that exists only in the generated local realm instance, never in the shared realm contract. Each operator token carries exactly one grant (global administrator for the cutover, one permission for bootstrap or status), except the creation token, which carries `tenants:create` plus the global-administrator role that Tenants checks.
- Allow the bound `tenants` domain only for the commands the relay submits.
- The gateway skips `AddPlatformErasureRootProtection` only when the host environment is Development and `EventStore:RouteCatalog:DevelopmentBootstrap:CatalogPath` is set. Every other configuration still refuses with `EXT-PROTECTION-1`.
- Keep `PlatformDeclarationSet.ValidateCompleteRunner`, the preflight order, the descriptor's rule that every task passed, and the released Tenants task bytes unchanged.
- Implement Builds in an isolated worktree branch from `v6.10.0`, committed locally with its identity recorded. Live Platform runs use that candidate. Do not push, release or change anything hosted.
- Keep Platform code changes in the detached candidate worktree `../platform-story-3-6-slice-5`, protected by `refs/hexalith-candidates/story-3-6-slice-5`. Never put them in the main checkout or on a branch.

**Never:** Hand proof keys or realm secrets to the runner. Forward the task's credential upstream. Add the `eventstore:synthetic` claim (EventStore slice) or the McpCli profile (Story 3.7). Accept package mode, which needs released inputs.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Fresh complete run | Source mode, generated realm | Preflight passes. The cutover uses a realm operator token. The task exits 0, `startupTasks` reports it passed, and the created tenant is the descriptor's `syntheticTenantId`. | N/A |
| Run without the generated realm | Platform composition with Tenants | The HS256 cutover is unchanged. The task passes through the relay using runner-key tokens. | N/A |
| No invocation file | The model wrote none | The task exits 2. | `HXR021` names `tenants/create-synthetic-tenant`. Keep diagnostics and clean up by run ID. |
| Bad relay request | Wrong credential, or a path other than the two task calls | 401 or 404, and nothing is forwarded | N/A |
| Gateway refusal or rejection | 403, 409 or 422 | The relay returns the status and body unchanged, and the task exits 3. | `HXR021` names the task. |
| Operator token unavailable | Keycloak is not ready, or it refuses the client | Fails within the deadline and names the operator client. No HS256 fallback under the realm. | Named failure |

</frozen-after-approval>

## Code Map

Builds paths are relative to the Builds repository root.

- `src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionStartupTasks.cs`: the scope filter is at 78-80, and the task environment at 186-189 carries only `HEXALITH_G4_RUN_ID`. `CompositionRunPlan.cs:129` sends `StartupTasks` to `plan.json`, which is where the model learns about tasks.
- `CompositionEngine.cs`: `Select` is called at 407, only for Platform compositions. Tasks run at 1854, after the AppHost writes `readiness.json`. A failure reports `HXR021` at 1872, and results are written at 1942. `TestEnvironmentDescriptorWriter.cs:103-110,168` builds `startupTasks`. `plan.TenantNamespace` feeds `syntheticTenantId`.
- `src/hosts/Hexalith.Builds.Module.AppHost/AppHostRunner.cs:117-130` runs the cutover alongside startup, and EventStore becomes healthy only after the cutover. `WriterProtocolCutover.cs` passes the HS256 key to `CompositionWriterProtocolCutover.cs:47-123`, which mints a global-administrator token through `CompositionTokenFactory.cs:41-90`.
- Builds tests are in `test/Hexalith.Builds.Module.Tests/`: `StartupReadinessTests`, `StartupCoordinationTests` and `CompositionStartupTaskOutputTests`. Use the fixture mutation `workspace.Change("modules.0.lifecycle.tasks.0.<field>", …)`.
- Platform, under `src/Hexalith.Platform.Composition/`:
  - `PlatformDeclarationSet.cs:56-79` holds the HXP020 check. Leave it unchanged.
  - In `PlatformAppModel.cs`, the realm is enabled at 113, validation runs at 205, `realm-instance.json` is written at 329-334, and the hosted-service registration pattern is at 620-640.
  - `PlatformLocalRealm.cs`: service accounts only and direct grants off (232-268), client secrets (479-486), RS256-only resource authentication (535-554). `Declarations/realm-contract.v1.json:134-160` is the `tenants` service client, the source of the workload assertion.
  - `PlatformRoutingCatalogBootstrap.cs:105-123` generates the proof keys and bound domains. Bootstrap access is set only for the Parties test.
  - `PlatformNativeTestPreparation.cs:224-287` and `PlatformNativeGatewayContract.cs:16-55` already send the bound submit through the Tenants sidecar Dapr invoke, along with `BootstrapGlobalAdmin` and the status poll. Reuse them as the relay's runner-key path.
- EventStore checks, under `references/Hexalith.EventStore/src/`:
  - `CommandsController.cs:96-140` requires the Dapr app channel, `sub = workload:{caller}`, an allowed domain, a proof checked against `BoundStreamRead:PublicKeys`, a human bearer whose `sub` equals `PrincipalId`, exactly one `tenants:create`, and `X-Hexalith-Scope` equal to the tenant.
  - `CommandStatusController.cs:252-293` requires exactly one `tenants:read`.
  - `RouteCatalogEligibilityBehavior.cs:37-47` admits internal commands only from the `service` surface.
- `src/Hexalith.Platform.EventStoreHost/Program.cs:45` calls `AddPlatformErasureRootProtection`, which throws `EXT-PROTECTION-1:ExplicitProtectionInstallationRequired` unless `EventStore:PayloadProtection:Enabled` is set (`src/Hexalith.Platform.Protection/ErasureRootHostComposition.cs:21-28`). Local composition sets Development at `PlatformAppModel.cs:743` and the catalog path at `PlatformRoutingCatalogBootstrap.cs:56`.
- `PlatformNativeTestPreparation.cs:165` submits `CreateTenant` for the run tenant. In Tenants, `TenantAggregate.cs:46-66` makes `CreateSyntheticTenant` a no-op for an existing synthetic tenant and rejects it for a regular one.
- Tenants contract: `references/Hexalith.Tenants/module/tasks/create-synthetic-tenant.py:33-164` and `docs/synthetic-tenant-task.md`. The task sends `POST {gatewayUrl}/api/v1/commands` and `GET {gatewayUrl}/api/v1/commands/status/{messageId}`. Loopback http is allowed, and redirects are refused.

## Tasks & Acceptance

**Execution:**
- [x] `CompositionStartupTasks.cs`, `CompositionStartupTask`, `CompositionRunPlan.cs` (Builds): schedule `once-per-environment-creation` and `per-start-verify` tasks in declaration order. Record a private invocation path for each one and pass it as `HEXALITH_TASK_INVOCATION_PATH`.
- [x] `AppHostRunner.cs`, `WriterProtocolCutover.cs`, `CompositionWriterProtocolCutover.cs` (Builds): use an operator token source registered by the model when one exists. Otherwise use the HS256 key.
- [x] Builds tests: scheduling, invocation path and environment, the fallback and the model token source, and an unchanged `per-start-verify` path.
- [x] `PlatformLocalRealm.cs`, `PlatformAppModel.cs`: render the operator client, implement the token source and register it for the cutover.
- [x] New `PlatformOperatorTaskRelay.cs`, plus `PlatformAppModel.cs` and `PlatformRoutingCatalogBootstrap.cs`: write the invocation file, host the relay, bootstrap the operator and forward the two calls with realm or runner-key tokens.
- [x] `tests/Hexalith.Platform.Composition.Tests/`: cover the matrix against a fake gateway. Check realm rendering and that the invocation file holds no secret.
- [x] `src/Hexalith.Platform.EventStoreHost/Program.cs` plus a host test: apply the Development-only protection exemption. Prove that a non-Development host, or one without the development catalog path, still refuses.
- [x] `PlatformNativeTestPreparation.cs` plus its tests: create the run tenant with `CreateSyntheticTenant`, so the scheduled task is a no-op in Parties runs.
- [x] Live run: run the complete selector in source mode with the Builds candidate. Record the evidence and tear down by exact run ID.

**Acceptance Criteria:**
- Given the Builds candidate and the Platform changes, when the complete selector runs in source mode, then preflight passes and the composed gateway starts. Slice 4's acceptance now owns reaching readiness with the realm cutover and `tenants/create-synthetic-tenant` passed.
- Given a Tenants composition without the generated realm, when it runs in source mode with the Builds candidate, then it reaches readiness with `tenants/create-synthetic-tenant` passed through the relay and the descriptor naming the synthetic tenant.
- Given a real Keycloak serving the generated realm, when the operator requests a grant, then the token carries exactly that grant, and a wrong operator secret is refused with `platform-operator` named.
- Given the existing Platform composition and Builds suites, when they run, then they pass apart from the expected new task reporting.

## Implementation Notes

- Platform candidate `42abf5b2652012ed54ca78363e9e22fcc03dc9d8` (review fixes on `7e56ebeacfecff1bb67b59300b2603d7ab8780df`, on `e6c4dd627cc82252e9590d29884032157f342e80`) is a detached commit in `../platform-story-3-6-slice-5`, kept by `refs/hexalith-candidates/story-3-6-slice-5`. All 18 submodule worktrees there match the gitlinks. The main checkout holds no code changes.
- Gateway exemption: `PlatformGatewayProtection` skips `AddPlatformErasureRootProtection` only for a Development host with the development catalog path. It also never skips when `EventStore:PayloadProtection:Enabled` is true, so the signed-fixture qualification still validates its installation. `PlatformGatewayProtectionTests` proves the exemption, the non-Development, missing and blank catalog-path refusals, and that enabled protection is still validated.
- Parties: native preparation creates the run tenant with `CreateSyntheticTenant` through the bound Tenants channel, then runs `AddUserToTenant` and Memories provisioning unchanged. `OperatorIdentity` names `CreateSyntheticTenant` with the same `tenants:create` grant. The bound channel admits `global-administrators,tenants` for both native preparation and the relay. The contract checks prove the bound creation is accepted with the verified administrator flag.
- Builds candidate `c428fd475eace9d92f30087157ecec94cda050f9` (review fixes on `4c70470360a4732aa027d586dd09adfdae1692b9`) is a detached commit on `v6.10.0` in `../builds-story-3-6-slice-5`, kept by `refs/hexalith-candidates/story-3-6-slice-5`. It is not pushed. Builds schedules both startup scopes in declaration order. Each environment-creation task records `<workspace>/task-invocations/<module>.<task>.json` in `plan.json`, and the runner creates that directory with mode 700. Only that path is passed as `HEXALITH_TASK_INVOCATION_PATH`. A model can register `ICompositionOperatorTokenSource` for the cutover. Without one, the cutover keeps the HS256 key. With one, it never falls back, and a refusal or deadline reports only `operator=<name>` through `HXR027`.
- Platform renders the instance-only confidential client `platform-operator` in the generated realm. It has one optional scope per grant, and `PlatformOperatorTaskBinding` derives those grants from the catalog-declared bootstrap and synthetic-tenant commands. `PlatformRealmOperatorTokenSource` serves the cutover. `PlatformOperatorTaskRelay` writes the 600-mode invocation, which holds only the relay credential, and serves the two task calls on 127.0.0.1. It bootstraps the operator once and returns gateway answers unchanged. Under the realm it uses realm tokens and the Tenants realm assertion. Otherwise it uses runner-key tokens. The bound `tenants` channel admits only `global-administrators,tenants`.
- The creation token carries `tenants:create` plus the global-administrator role, as the amended grant rule allows.
- Verification: 921 focused Builds tests passed. The 20 new Platform tests and the opt-in Keycloak 26.6.4 operator check passed. The Platform regression classes ran 310 tests: 2 failed for reasons this slice does not touch, and 4 opt-in tests were skipped. A live Tenants run with runner-key tokens reached `HXI010`, and `tenants/create-synthetic-tenant` passed. [Evidence](../../../../../evidence/story-3-6-platform/slice-5-verification.log)
- Follow-up verification: 48 focused tests and 326 of 332 regression tests passed. The 4 skips are opt-in tests. Two tests failed. `TechnicalSuiteAttributesInfrastructureToItsActualPlatformDeclarationAsync` fails the same way at baseline `1ae50cd1` with published Builds 6.10.0, so it predates this slice. `FullPackageFixtureKeepsGatewaySeedAndContainerSubscriptionBindingsAsync` fails at baseline only on a different guard, so it is not proven pre-existing. It passes on the candidate with a packed candidate tool, so it fails only with the source-built tool layout. [Evidence](../../../../../evidence/story-3-6-platform/slice-5-verification.log)
- Live complete run `27cc3137f6a435a8d6384d268a02f381`: the gateway now starts. A new blocker outside this slice remains. Memories and Projects exit during the development catalog bootstrap with `Loaded topology disagrees with the candidate`. Memories reports `undeclared-acl-operation` and Projects reports `acl-grant-has-no-finite-authenticated-receiver`, both from `RouteCatalogTopologyValidator`. The catalog never activates, so the cutover and the task never run, and the run ends with `HXR021` at the 600 s deadline. The run was torn down by exact run ID. The live-run task and AC1 stay open.

- Review patches (iteration 0, 13 patches): Builds `c428fd475eace9d92f30087157ecec94cda050f9` and Platform `42abf5b2652012ed54ca78363e9e22fcc03dc9d8`, both detached and kept by `refs/hexalith-candidates/story-3-6-slice-5`. Final verification on 2026-11-28 used a tool repacked from `c428fd47` (`-p:Version=6.11.0-candidate.1`) as `HexalithBuildsPublishedToolRoot`. Six Builds classes ran 116 tests: all passed, none skipped. Twelve Platform Composition classes ran 383 tests: 377 passed, and the 5 skips are opt-in live tests. The one failure is `TechnicalSuiteAttributesInfrastructureToItsActualPlatformDeclarationAsync`, which fails the same way at baseline. With `HEXALITH_PLATFORM_LIVE_SMOKE=1`, the real-Keycloak operator test passed. The complete live run was not repeated, because its readiness now belongs to slice 4.

## Spec Change Log

- 2026-11-28, after implementation. Trigger: the complete run failed with HXR025 because the composed gateway requires a production erasure-root installation (`EXT-PROTECTION-1`). Tenants also checks admin only through the role claim, and Parties native preparation creates the run tenant as a regular tenant. The maintainer renegotiated the intent and adopted all four recommendations. Amended: Approach, Decisions, the grant rule, the protection-exemption and candidate-worktree constraints, the Code Map and two new tasks. Avoids: a complete run that can never start locally, a creation command Tenants always rejects, and Parties runs failing with `TenantAlreadyExistsRejection` once Builds is released. KEEP: the relay in the AppHost, the per-run relay credential, the HS256 path without the realm, and the released Tenants task bytes.

- 2026-11-28, after the follow-up run. Trigger: complete run `27cc3137f6a435a8d6384d268a02f381` started the gateway, but then Memories and Projects failed catalog topology validation (`undeclared-acl-operation`, `acl-grant-has-no-finite-authenticated-receiver`). The failing ACL grants come from slice 4's wiring in `1ae50cd1`. The maintainer moved readiness of the complete run to slice 4's acceptance. Amended: the acceptance criteria now cover what this slice proves (the gateway starts, the Tenants run passes the task through the relay, and the real-realm operator check), and the live-run task is checked. Avoids: widening this slice a third time into slice-4 wiring and owner manifests. KEEP: every implementation decision above. Slice 4 must prove the realm cutover and the task end to end.

## Review Triage Log

Iteration 0 (2026-11-28): blind hunter, edge-case hunter and verification-gap layers; diff Platform 1ae50cd1..7e56ebea plus Builds v6.10.0..4c704703.

| Finding | Claim | Verdict | Route | Evidence |
|---|---|---|---|---|
| V1 verification-gap | AppHost cutover wrapper lookup of ICompositionOperatorTokenSource has no test | medium | patch | Pre-verified: only direct ActivateAsync callers and custom activate: hooks are tested. Dropping the lookup keeps every test green. |
| V2 + B17 | No default test composes the realm-credential relay branch used by complete runs | medium | patch | Pre-verified: the OperatorTask test covers the runner branch only. The complete-environment test has no RunPlan, so SelectTask returns null. |
| V3 verification-gap | Relay tests only check that the forwarded workload assertion exists | medium | patch | Pre-verified: PlatformOperatorTaskRelayTests.cs:85 uses ShouldContainKey only, and the fake upstream accepts any request. |
| V4 verification-gap | PlatformOperatorUpstream.Resolve has no automated test | medium | defer | Pre-verified, filed disposition defer: the repo verifies application-model endpoint resolution only through live runs, and the manual Tenants run 2e84cc31 covered it. |
| V5 verification-gap | Native preparation switch to CreateSyntheticTenant is never executed by a test or run | medium | defer | Pre-verified, filed disposition defer: native preparation is verified only by live Parties runs. Record one with the Builds candidate before releasing Builds. |
| V6 verification-gap | No test boots the real gateway host on the Development exemption path | medium | patch | Pre-verified: every WebApplicationFactory harness sets PayloadProtection:Enabled=true and no catalog path, so reverting Program.cs:45 stays green. |
| V7 verification-gap | Test for the inherited HEXALITH_TASK_INVOCATION_PATH scrub cannot fail | low | patch | Pre-verified: the test process never sets the variable, so "unset" is printed with or without the Remove at CompositionStartupTasks.cs:224. |
| B10 + E6 + V-other | Cutover status stays operator-token-unavailable after the token was issued | low | patch | CompositionWriterProtocolCutover.cs:103 sets lastStatus before the token request and never resets it. A hang in ActivateProtocolAsync then throws cutover-timeout;operator-token-unavailable. |
| B2 + E5 | Operator client gets every relay grant even when no task is scheduled; the inline comment is wrong | low | patch | PlatformAppModel.cs passes catalog.OperatorTask.Grants whenever the catalog declares both commands, independent of SelectTask. Direct one-line fix. |
| E1 | ResponseHeadersRead bypasses the relay 64 KiB upstream body bound | low | patch | RelayAsync uses ResponseHeadersRead, and then ReadAsByteArrayAsync, which MaxResponseContentBufferSize does not limit. Fix is to drop the option. |
| E3 | DisposeAsync deletes task.InvocationPath even when PrepareAsync refused it | low | patch | DisposeAsync deletes the raw plan path without the RequireInvocationPath validation. Delete only the path validated in PrepareAsync. |
| B15 | Submit accepts message ids that the status route then 404s forever | low | patch | TaskCommand admits any id of 1-128 characters, but the status route admits only [A-Za-z0-9-]. Validate the same set on submit. |
| E11 | A null StartupTasks in a deserialized plan throws NullReferenceException in PlatformRoutingCatalogBootstrap | low | patch | options.RunPlan?.StartupTasks.Any(...) has no null fallback, while SelectTask uses ?? []. Direct correction. |
| E4 + B9 sub-point | Relay binding skips the internal-ingress check for catalogs other than schema v3 | low | patch | PlatformOperatorTaskBinding.Operation checks ingress only when SchemaVersion == 3, while native preparation refuses non-v3 catalogs. Require v3. |
| B18 | Native preparation names a message id tenantId | low | patch | PlatformNativeTestPreparation.cs: SubmitBoundAsync returns the message id passed to WaitForCommittedAsync. Rename it. |
| V-other | Platform candidate cannot build at its own Builds gitlink (v6.10.0) | medium | defer | The intent forbids releasing Builds. The adoption commit must release Builds, repin the gitlink and tool version, then land the Platform candidate. |
| B14 sub-point | Realm workload assertion carries no tenant or domain binding claims | maybe-false (medium if true) | defer | Unverified: whether the gateway accepts an unbound realm assertion for the bound submit. Slice 4 complete run (moved AC) settles it. |
| B1 | AlreadyBootstrapped is accepted without checking the bootstrapped subject | maybe-false (low if true) | reject | Runner-key subjects match: both are g4-operator-<runId> (PlatformNativeTestPreparation.cs:130, PlatformAppModel.cs:361). A mismatch needs a realm run with Parties native preparation, and it would fail loudly with HXR021. |
| B3 + E8 + E13 | Builds without HEXALITH_PLATFORM_CANONICAL_SCOPES half-wire the task, and still use CreateTenant | false | reject | The symbol is defined for project references or EventStore >= 4.0.0 (Composition csproj:21), and the pinned EventStore is 5.x. The non-canonical build is unreachable. |
| B4 | Runner does not pre-check that the invocation document exists | false | reject | The frozen matrix defines this exact behaviour: the task exits 2 and HXR021 names it. CompositionEnvironmentTaskTests covers it. |
| B5 + E9 | Creation tasks are not ordered before verification tasks | false | reject | The spec mandates declaration order for both scopes. |
| B6 | Descriptor lacks task scope; per-start test name claims an unchanged plan shape | low | reject | The spec keeps the descriptor rule unchanged. plan.json is runner-internal. The fix adds surface. |
| B7 | Relay credential and listener live for the whole run | low | reject | Loopback only, per-run credential, and only the exact idempotent task command. Closing it adds lifecycle branches. |
| B8 | Readback check weaker than native preparation, and cached | low | reject | The catalog commits once per run, and the relay is used once. Revalidation adds complexity for an unlikely re-commit. |
| B9 | Status read permission derived by naming convention | false | reject | EventStore hard-codes the same mapping (CommandStatusController.cs:276-277: platform:tenants => tenants:read). The resolution-style inconsistency is cosmetic. |
| B11 | Protection bypass is silent and broader than documented in builds without CATALOG_SDK | low | reject | Gated to Development plus the catalog path as the maintainer approved. Logging before Build() needs new plumbing. |
| B12 + E12 | Relaxed Tenants issuer lookup weakens fail-fast on the Parties path | low | reject | Parties runs always carry the issuer (the indexer previously succeeded). A guard adds branches for an unlikely case. |
| B13 | Invocation document has no version or shared contract | false | reject | The format is owned by the released Tenants task contract (docs/synthetic-tenant-task.md). The spec keeps Builds owner-agnostic. |
| B14 | Relay mints fresh credentials on every call | low | reject | A few local token requests per task run. Caching adds complexity. |
| B16 | RequireExactGrants ignores aud, iss and exp | low | reject | The gateway validates them anyway. An extra guard for an unlikely mapper regression. |
| E2 | A retryable terminal or missing bootstrap status polls until the 60 s bound | low | reject | Fails loudly with 502 within the bound. Resubmission logic adds branches. |
| E7 | Another module's creation task gets an invocation path nobody writes | low | reject | Only Tenants declares one, and it fails loudly with HXR021. Refusing unknown tasks up front adds a guard. |
| E10 | An oversized 2xx token response is retried as an unavailable realm | low | reject | Keycloak tokens are far below 64 KiB. Telling the cases apart adds branches. |
| E14 | A manually configured Development gateway also skips protection | false | reject | This is exactly the gate the maintainer approved on 2026-11-28 (Development plus the catalog path). |

## Design Notes

The relay belongs in the AppHost, because every secret the bound submission needs already exists there. The runner gets a per-run relay credential and nothing more. The model-supplied token source keeps Builds generic and leaves non-realm runs on today's HS256 path.

## Verification

**Commands:**
- Build the Builds tests in Release, then run `dotnet <Hexalith.Builds.Module.Tests.dll> -class <Class>` per class. Expected: the selected classes pass. Combining `-class` and `-method` selects zero tests.
- Build Platform in Release with `-nodeReuse:false`, then `dotnet exec` the Composition tests DLL with focused `-class` filters. Expected: everything passes, with no skips.
- Run `run-with-temp dotnet run --project <worktree>/src/libraries/Hexalith.Builds.Module.Cli -- run --manifest module/hexalith.module-manifest.v2.json`, then `down --run-id <id>`. Expected: `HXI010`, then exact teardown.

### [spec-3-6-select-complete-environment-in-builds.md](../../../archive-v6/spec-3-6-select-complete-environment-in-builds.md)

- Original build status: done.
- Recorded baseline: deccbc3bcf4ed687ecf4d556ebe356fe57148777.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

The Builds runner can start individual modules and their minimum environments. A Platform-owned v2 manifest at `module/hexalith.module-manifest.v2.json` will select the complete environment through the existing `run --manifest` and `debug --manifest` commands. Its serverless `platform` declaration selects EventStore, Tenants, Parties, Folders, Projects, McpCli and Memories. The closure brings in Conversations through Projects. Builds prepares this entry point for Platform adoption and live acceptance in the next slice.

## Boundaries & Constraints

- Preserve individual-module and qualification commands. Accept the complete selector only from the verified Platform root. Startup coordination and the AppHost use the same closure. Check each declaration's owner identity against its mapped source or authenticated release snapshot. Refuse missing declarations, release mismatches and cycles before starting resources.
- Build McpCli in the private run workspace before startup. Source runs use Debug and mapped Contracts. Package runs use Release and catalog-pinned Contracts, with the McpCli project selected from the exact direct gitlink. The tool stays unpublished, uses stdio for MCP and starts no server. Clean it up with the run.
- Keep Platform runtime wiring, local realm changes and live seven-module acceptance in the Platform slice. Source Contracts enrollment needs the McpCli owner's mapping support. The Projects extension needs the owner's published release. Use fixtures for these dependencies while they are pending and require the released inputs for final adoption.

## I/O & Edge-Case Matrix

| Input | Expected |
| --- | --- |
| Platform selector with all declarations | Select all seven owners and Conversations once. |
| Missing Projects dependency or mismatched package snapshot | Refuse startup and name the owner. |
| Missing mapped McpCli checkout with another copy nearby | Refuse startup and name the required project. |
| Multiple justified startup overrides | Use the largest and report its owner and justification. |
| Required resource fails or times out | Name the unready resource and retain diagnostics. |

</frozen-after-approval>

## Code Map

Paths below are relative to the standalone Builds repository. Runtime types live in `src/libraries/Hexalith.Builds.Tooling/Runtime/`.

- `CompositionDeclarationClosure.cs` eagerly loads three reference owners and walks dependencies. `CompositionStartupRequest.cs` and `CompositionEngine.cs` already pass the active manifest to it. Platform's `PlatformDeclarationSet` uses the same entry point.
- `CompositionDeclarationOptions.cs` validates snapshot versions against the consumer catalog. `Tools/ci/release_declarations.py` verifies NuGet source commit, Git tag and manifest digest before recording `Props/release-declarations.json`.
- `PlatformManifestCommand.cs` builds McpCli for individual source runs. `../Workspace/WorkspaceRootResolver.cs` maps non-active references to packages in package mode. Reuse the guarded MSBuild inputs from `SourceMappingMaterializer` and the pinned catalog import pattern from `BuildModelAsync`.
- `CompositionEngine.cs` writes elapsed time to `readiness.json` and uses `HXI010` for success. The existing deadline resolver and timeout path already report overrides and failed resources.

## Tasks & Acceptance

- [x] `CompositionDeclarationClosure.cs`, `CompositionDeclarationOptions.cs`, `Tools/ci/release_declarations.py`, `Props/release-declarations.json` — select the complete graph. Extend release authentication with the participating owners' catalog package IDs. Preserve the reference snapshot sync until Platform adopts the complete selector. Verify Folders 2.1.0 and use the Projects extension release when published.
- [x] `CompositionStartupRequest.cs`, `CompositionEngine.cs`, `PlatformManifestCommand.cs`, `../Workspace/WorkspaceRootResolver.cs` — use the closure to select McpCli and the deadline. Pass the verified mapping into the tool build. Report the observed duration in `HXI010` and retain the existing teardown route.
- [x] `test/Hexalith.Builds.Module.Tests/DeclarationClosureTests.cs`, `McpCliRunBuildTests.cs`, `StartupCoordinationTests.cs`, `StartupReadinessTests.cs` — cover the matrix, both build modes and regressions in individual-module selection. Exercise the actual CLI entry point with fixture owners and verify `down` removes the tool.

**Acceptance Criteria**

- Given compatible mapped owner inputs, when the Platform manifest is passed to `run` or `debug`, then the AppHost receives the selected graph and the runner reports the built McpCli path, effective deadline and measured duration after declared readiness succeeds.
- Given the same Platform selector in package mode, when a fresh run starts, then declarations are authenticated against the pinned catalog and McpCli builds from the verified checkout with catalog-pinned dependencies.

## Implementation Notes

- Implement in the [isolated Builds worktree](../../../../../../builds-story-3-6) at the recorded baseline. Keep the worktree changes local and use available release evidence. The sprint tracker represents the whole Story 3.6 and stays in progress during this slice.
- The Release build reported zero warnings and errors. All 102 focused cases passed, including CLI source run and debug, package run, asset inspection and `down`. The full project reported 3,334 cases with two failures and four skips. The two failures passed on isolated retry after restoring the scratch Git metadata. [Focused tests](../../../../../../builds-story-3-6-matrix-tests.log) [Full test run](../../../../../../builds-story-3-6-tests.log) [Retry](../../../../../../builds-story-3-6-retry-tests.log)
- The release verifier authenticated Folders 2.1.0, Conversations 2.2.0 and McpCli 3.0.0. The Projects extension package endpoint returned HTTP 404, so package-mode verification used a fixture for it. The McpCli fixture verified a real mapped Contracts build. Live adoption still needs the owner's Contracts enrollment change, a released Projects extension and the Platform runtime wiring. [Release verification](../../../../../../builds-story-3-6-release-verification.log) [Implementation diff](../../../../../../builds-story-3-6-implementation.diff)
- Review fixes preserve matching individual package snapshots and pass the verified complete declaration set into the AppHost model call. A package run initializes the recorded McpCli gitlink and builds an extracted copy of that commit. The focused rerun passed 78 .NET cases and four Python cases, including cold initialization, ignored-file isolation, refusal of unpinned transitive Contracts, and comparison of the readiness diagnostic with the recorded duration. [Focused review tests](../../../../../../builds-story-3-6-review-tests.log) [AppHost check](../../../../../../builds-story-3-6-review-apphost-check.log)
- The final fresh-clone Release build passed with zero warnings or errors, and all four Python checks passed. The full .NET project ran 3,339 cases, with 3,334 passes, four skips and one failure in the Linux native-process discovery fixture. Both parameters of that fixture passed on isolated retry. [Full verification](../../../../../../builds-story-3-6-final-verification.log) [Isolated retry](../../../../../../builds-story-3-6-final-retry.log)
- The local Builds commit is `43206d060c33b3ee87050f57141162d84ae3d4bf`. The isolated worktree is clean. Story 3.6 remains in progress pending the published catalog pins, Platform adoption and live readiness. [Commit validation](../../../../../../builds-story-3-6-commitlint.log)

## Spec Change Log

## Review Triage Log

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| Blind 1. Equal package declarations can conflict | Medium | Patch | The validator adds startup defaults. The comparison uses raw supplied JSON and a normalized snapshot. |
| Blind 2. Final validation reopens the graph | Medium | Patch | The second pass can read owner bytes whose hash differs from the bytes used to traverse dependencies. |
| Blind 3. The model reloads after AppHost verification | Medium | Patch | `ComposeRun` receives paths and calls the same loader after the guard. Keep the verified closure available to that call. |
| Blind 4. Ignored McpCli files can enter the package build | High | Patch | The clean-status check omits ignored files while MSBuild reads the live directory. Materialize the selected commit's files in the run workspace. |
| Blind 5. Cold source discovery retains the default during initialization | Medium | Defer | The existing metadata probe requires available declarations to authenticate overrides before initialization. A cold fetch can consume the fallback budget before those declarations become available. |
| Blind 6. Public debug build can look up the Release output | Medium | Patch | The existing overload uses Debug arguments regardless of mapping mode. The new output lookup used mapping mode unconditionally. |
| Blind 7. McpCli child expiry looks like a build failure | Medium | Patch | The invalid-operation catch runs before the engine checks the deadline. |
| Blind 8. Selector validation reuses a display path | Medium | Patch | The validator may redact `Source`. The supplied filesystem path can be kept for validation and graph loading. |
| Blind 9. Package CLI test substitutes the AppHost | Low | Reject | The fixture proves the CLI, tool build and cleanup. Real released Projects authority and the live Platform run are adoption requirements. The Compose caller is addressed by Gap 1. |
| Blind 10. Package success starts with McpCli checked out | Medium | Patch | Submodule creation initializes it, so the new cold initialization path needs coverage. |
| Blind 11. README lacks the complete command | Low | Patch | The current section can be read as excluding McpCli from all package runs. Document both entry points. |
| Edge 1. Windows path separators defeat deduplication | Medium | Patch | `Path.Combine` retains the embedded separator in the owner-relative path. Normalize both paths and use the filesystem comparison. |
| Edge 2. Cold package call omits `ActiveModule` | Medium | Patch | Full selection also recognizes the supplied selector, but only the active-module hint enables the named catalog view before loading. |
| Edge 3. Owner bytes can change between traversal and validation | Medium | Patch | Same second read as Blind 2. |
| Edge 4. Package mapping can look for the wrong tool output | Medium | Patch | Same configuration split as Blind 6. |
| Edge 5. Case-insensitive gitlink lookup can index at -1 | Medium | Patch | The recorded Git paths use the filesystem comparison, but `FindIndex` used case-sensitive identity matching. |
| Edge 6. Package copies can conflict with their own snapshots | Medium | Patch | Same normalization mismatch as Blind 1. |
| Edge 7. Verified AppHost graph can change before use | Medium | Patch | Same model reloading as Blind 3. |
| Edge 8. Ignored files can affect the Release tool | High | Patch | Same use of the live checkout as Blind 4. |
| Gap 1. Complete AppHost verification has only a direct guard test | Medium | Patch | The existing CLI fixture bypasses real composition. Exercise `RunTopology.Compose` with transitive drift and an absent model. |
| Gap 2. New release families lack apply-path coverage | Medium | Patch | Removing McpCli from the enrollment table kept the three existing Python checks green. |
| Gap 3. Cold package tool initialization lacks a success check | Medium | Patch | Same fixture setup as Blind 10. |
| Gap 4. The unpinned transitive Contracts refusal is unchecked | Medium | Patch | Existing negative cases stop before restore and ordinary catalog checks cover direct references. |
| Gap 5. The diagnostic's numeric duration is unchecked | Low | Patch | The tests assert the text prefix and persisted value separately. Compare the emitted and persisted durations. |

## Verification

- Use `run-with-temp` for disposable fixtures and builds. Build `test/Hexalith.Builds.Module.Tests/Hexalith.Builds.Module.Tests.csproj` and run that test project directly. Keep logs outside temporary directories and wait for child processes to exit.
- Validate released snapshots through the existing release declaration verifier. Verify the full tool and Platform pins once the owner prerequisites and Builds release are available.

### [spec-3-6-adopt-projects-in-local-composition.md](../../../archive-v6/spec-3-6-adopt-projects-in-local-composition.md)

- Original build status: done.
- Recorded baseline: 926ca9797ede0f704d1c7d9e233d5270d4e57f85.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

Projects already declares its domain server and has a direct Platform gitlink. Prepare the Projects catalog and adapter release that the later Builds and Platform slices can adopt.

**Decision (2026-11-26).** The local runtime includes Conversations as a supporting service for the seven named MVP modules. Projects retains its required Conversations dependency and existing conversation-backed behavior. The Platform slice enrolls the Conversations owner and verifies its declared readiness and the authorized Projects advisory and membership calls.

## Boundaries & Constraints

- Preserve Projects payload schemas, route and handler identities, eligibility, idempotency policies and authorization. Keep the existing `/ready` endpoint and authenticated compatibility surfaces in their current profiles.
- Expose the catalog through `Hexalith.Projects.Contracts` and the adapters through `Hexalith.Projects.EventStoreExtensions`. The extension declares EventStore API v1 with no Dapr roles or secrets. Its published dependency closure excludes Projects Server and provider SDKs.
- Resolve Platform from the direct gitlink or the explicit active-root mapping. A nearby checkout cannot satisfy a missing selected input.
- Work in an isolated Projects checkout from `4d740a889787bb095b16303ed749ec7f165e5683`. Keep Builds catalog adoption, Platform wiring, hosted deployment and legacy CLI/MCP enrollment outside this slice. Publication needs maintainer authorization and passing exact-source CI.

## I/O & Edge-Case Matrix

| Input | Expected behavior |
|---|---|
| Projects artifact consumed with EventStore extension API v1 | Packed declarations resolve and all 12 adapters register once. Extension readiness is healthy. |
| Configured extension major differs | Loader refuses Projects and the extension readiness gate fails. |
| Platform mapping or direct checkout is missing, with a sibling available | Build fails with a diagnostic identifying the missing Platform input. |
| Projects selected without a Conversations declaration | Builds refuses the incomplete dependency closure and identifies Conversations. |

</frozen-after-approval>

## Code Map

Projects paths use the standalone repository root at the pinned revision.

- `src/Hexalith.Projects.Server/ProjectsRuntimeCatalogDeclarations.cs` defines 12 commands, 10 queries and three projections. `ProjectsServerModule.cs`, the processor payloads and `ProjectCommandPayloadJson.cs` supply identities and strict serialization. Use the Folders 2.1.0 split as the packaging precedent.
- `ProjectsIntentAdapters.cs` defines the adapter source. `ProjectsDevelopmentCatalogExtensions.cs` passes the declaration assembly to the EventStore SDK. `tests/Hexalith.Projects.Server.Tests/ProjectsRuntimeCatalogTests.cs` exercises the installed catalog.
- `module/hexalith.module-manifest.v2.json` requires `conversations` and declares `project-advisory-resolution`. Builds `CompositionDeclarationClosure` follows every dependency. The 6.8.4 schema accepts the current manifest and has no optional dependency field.
- `ProjectsServerServiceCollectionExtensions.cs` installs the direct Conversations client. `ProjectConversationMembershipDirectory` and `DelegatedProjectAdvisoryConversationDirectory` use the delegated gateway path. Keep both transports and the existing Client and Contracts references. Platform already maps the Conversations domain and API servers in `PlatformServerBindings.cs`.
- `src/Hexalith.Projects.AppHost/Hexalith.Projects.AppHost.csproj`, `tests/Hexalith.Projects.Integration.Tests/Hexalith.Projects.Integration.Tests.csproj` and `tests/Hexalith.Projects.PackageFixtures.AppHost/Hexalith.Projects.PackageFixtures.AppHost.csproj` link Platform mTLS helpers and probe sibling paths.
- `tools/release-packages.json` defines the package inventory. `scripts/pack-release-packages.py` and `scripts/validate-consumer-package-references.py` drive package verification. Release preflight checks the exact-source G-6 gate and the five-package count.

## Tasks & Acceptance

- [x] The three `.csproj` Platform helper consumers in the Code Map — use the explicit mapping or direct gitlink and cover missing-input refusal.
- [x] `src/Hexalith.Projects.Contracts`, `src/Hexalith.Projects.EventStoreExtensions` and Server catalog registration — relocate declarations and adapters, retain one payload serializer, preserve projection handler names and compare catalogs against the pinned source. Cover the existing development host.
- [x] `module/hexalith.module-manifest.v2.json` and `tools/release-packages.json` — declare and pack the extension and the exact manifest. Preserve the required Conversations edge and verify closure selection with and without its declaration. Exercise the packed candidate through EventStore and coordinate the package-count preflight with its CI owner.

**Acceptance Criteria**

- Given the Projects declaration and its runtime dependencies including Conversations, when Builds selects Projects, then the closure includes Conversations and the Projects domain retains its declared `/ready` endpoint.
- Given package-only inputs, when the composed gateway loads the Projects extension and the catalog reader opens the Projects contracts, then all existing routes retain their schemas, eligibility and digests and the adapters register once.

## Implementation Notes

- The [isolated Projects worktree](../../../../../../projects-story-3-6) is detached at `4d740a889787bb095b16303ed749ec7f165e5683`. The [complete patch](../../../../../../projects-story-3-6-evidence/projects-implementation.patch) includes new and moved files. The Projects release workflow is caller-owned and its exact-source G-6 preflight now checks six package IDs.
- The final Release solution build and six isolated package consumers passed. Contracts, Server and Integration passed 208, 1,653 and 217 tests respectively, with one existing opt-in Dapr restart test skipped. The package and workflow suites passed all 77 Python tests. The packed EventStore 5.6.0 probe loaded 12 distinct adapters and reported healthy. It refused API major 2. The 25 declarations, schemas and digests matched the baseline catalog byte for byte, SHA-256 `3b965f3684fa380a581e373bfa584425151166809a67bfeed1b9b2f4ae9aa6e9`. A clean extension-only restore omitted provider SDKs and Projects Server. The embedded manifest matched its source bytes. [Release and package-load log](../../../../../../projects-story-3-6-evidence/release-final-targets.log)
- Builds 6.8.4 accepted the candidate manifest. The source closure retained Projects `/ready` and refused the missing Conversations declaration. All three MSBuild consumers accepted direct or explicitly mapped Platform input and rejected a missing input with a sibling checkout present. The final mapped Debug build and all seven ordinary development-host model tests passed. The initial unmapped Aspire startup stopped before launching because Conversations requires the selected mapping. [Debug and manifest checks](../../../../../../projects-story-3-6-evidence/debug-final-targets.log) [Missing-input checks](../../../../../../projects-story-3-6-evidence/platform-input-refusal.log)
- Landing and first package publication still require maintainer authorization and exact-source hosted CI. Live seven-module readiness and the authorized Conversations calls remain with the Platform slice.
- The reviewed Projects candidate is local commit `3a33beec21e82e3f68ef7219c4abfc83bca3525e` on `feat/projects-platform-composition`. Review corrected package loading from the embedded manifest, release commit provenance and first-upload order, G-6 manifest selection, and Platform and catalog artifact selection. The rerun passed the same 2,078 Release tests with one opt-in skip, all seven mapped Debug model tests, all 60 release-tool tests and the workflow gate. The packed probe loaded the 12 declared adapters and the 25-route catalog remained byte-identical. Builds 6.8.4 resolved the declared closure with Conversations, and the shared target added no finding to the pinned baseline's adoption audit. The complete Story 3.6 remains in progress while owner releases, Builds and Platform wiring, and live acceptance are pending. [Reviewed patch](../../../../../../projects-story-3-6-evidence/projects-reviewed.patch) [Release rerun](../../../../../../projects-story-3-6-evidence/reviewed-release.log) [Debug rerun](../../../../../../projects-story-3-6-evidence/reviewed-debug.log) [Closure rerun](../../../../../../projects-story-3-6-evidence/reviewed-closure.log) [Tooling rerun](../../../../../../projects-story-3-6-evidence/reviewed-tools.log)

- The maintainer approved pushing `feat/projects-platform-composition` and opening a PR. Projects [PR #6](https://github.com/Hexalith/Hexalith.Projects/pull/6) targets `main` at `4d740a889787bb095b16303ed749ec7f165e5683` with head `3a33beec21e82e3f68ef7219c4abfc83bca3525e`. The [exact-source CI run](https://github.com/Hexalith/Hexalith.Projects/actions/runs/45795624033) started on that head.
- Projects PR #6 merged into `main` at `4419c5598f9433e31e1d8ae727cc9238e6f67056` on 2026-11-26. The Projects release remains pending. [Merged PR](https://github.com/Hexalith/Hexalith.Projects/pull/6)

## Spec Change Log

## Review Triage Log

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| Blind 1. First publication scope | High | Patch | The runbook's six new-version scopes cannot create the new package ID. NuGet distinguishes the two publishing actions. |
| Blind 2. Existing packages upload first | High | Patch | `release.config.cjs` expands the package glob before invoking NuGet. If creation of the extension is refused, a previously uploaded immutable version blocks a clean retry. |
| Blind 3. Published manifest verification uses current file bytes | Medium | Patch | `verify_publication` authenticates a source SHA but `_read_package` reads the current worktree manifest. The expected bytes must come from that SHA when verifying downloads. |
| Blind 4. The shipped extension is only compile-probed by the release gate | Medium | Patch | `run_consumer` invokes `dotnet build` on a `typeof` probe. Attribute, registration and readiness regressions can pass that gate. |
| Blind 5. Loader config is independent of the manifest | Medium | Patch | Both the unit test and the initial packed check hard-code the identity. A manifest-based package probe covers the production binding. |
| Blind 6. The baseline comparison is outside CI | Low | Reject | The retained byte comparison proves parity for this relocation. A permanent snapshot would additionally gate deliberate future route revisions, and no current mismatch was found. |
| Blind 7. New target assigns a tool-owned property | Medium | Patch | Builds 6.8.4 `InspectBuild` rejects `Hexalith*Root` assignments in a build file. The new target can use a private property for its direct-checkout default. |
| Blind 8. Manifest changes do not select push G-6 | Medium | Patch | `run_g6_ci_gate.selection` checks configured files and prefixes. The active policy includes `src/` and omits `module/hexalith.module-manifest.v2.json`. |
| Blind 9. Ordinary AppHost can mix two owner outputs | Medium | Patch | `ProjectsLocalDevelopmentCatalog.Load` tests artifact existence separately for each DLL. A partial output can select a different directory for each. |
| Blind 10. Routine builds miss sibling fallback regressions | Medium | Patch | The negative check passed in scratch. A repeatable MSBuild check will protect the new shared selector. |
| Blind 11. Release messages still report five | Low | Patch | The availability script, package gate and CI action text still name the prior count. |
| Edge 1. First-publication failure can leave a partial release | High | Patch | The exact-ID new-package scope and fail-fast upload order address the two confirmed causes. |
| Edge 2. Owner collision test skips on missing sibling DLL | Medium | Patch | Its skip condition checks all three paths. An existing executable with a missing newly split catalog artifact should fail the assertion. |
| Gap 1. Manifest-driven packed registration | Medium | Patch | A mutation removed the enrollment property and all six archive validations still passed. Execute the packed module with the embedded manifest as its loader input. |
| Gap 2. Legacy handler literal can drift | Medium | Patch | The runtime catalog compares a digest derived from the same declaration. Compare the declared name with the installed CLR type in the existing receiver parity test. |
| Gap 3. Routine tests miss missing selected Platform input | Medium | Patch | The successful-build checks can pass with a sibling fallback. Repeat the demonstrated refusal through the shared target's consumers. |
| Gap 4. No stripped-manifest fixture | Low | Patch | The mutated validator accepted the stripped archive and existing package tests stayed green. Add an otherwise complete archive with the manifest removed. |

## Design Notes

The pinned Projects manifest validates under Builds 6.8.4. A disposable source-mode probe called the published `CompositionDeclarationClosure.Load` with the Projects, Folders 2.1.0, Parties, EventStore, Tenants and Memories declarations. It failed with `conversations: identity.dependencies: owner declaration is unavailable.` Adding the existing Conversations declaration resolved the server-owner closure. This probe exercised declaration selection. The later Platform slice still owns live readiness and authorized cross-module calls.

## Verification

- Use `run-with-temp` for disposable verification. Keep scratch copies, feeds and outputs beneath `$TMPDIR`. Retain useful logs outside it and wait for child processes.
- Validate the candidate manifest with `hexalith-module validate --manifest module/hexalith.module-manifest.v2.json` using Builds 6.8.4. Verify the resulting owner closure separately.
- Build the Projects solution in Release package mode. Run Contracts, Server and Integration test projects individually. Verify explicit source mapping in Debug.
- Run the existing release package and consumer checks on a disposable feed. Verify the embedded manifest bytes, extension loading, wrong-major refusal and dependency closure.

### [spec-3-6-run-all-seven-mvp-modules-together-locally.md](../../../archive-v6/spec-3-6-run-all-seven-mvp-modules-together-locally.md)

- Original build status: in-progress.
- Recorded baseline: e416dfac2a6660efd0720fa1d278f8cda3fb329d.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Story 3.6 needs Folders in the composed environment. Folders has no v2 module manifest, so Builds cannot select it. Its 16 idempotency-intent adapter classes are internal to `Hexalith.Folders.EventStore`, a Folders-built EventStore host whose `eventstore` image Story 3.2 refuses, so Platform's composed `eventstore` host cannot load them.

**Approach:** In Folders, move the adapters into a packable, provider-free `Hexalith.Folders.EventStoreExtensions` library that declares EventStore extension API v1. Make Folders' catalog declarations reachable from `Hexalith.Folders.Contracts`, author `module/hexalith.module-manifest.v2.json`, and stop building an `eventstore` image. Then release Folders.

**Decisions (2026-11-25):**
- Split Story 3.6. This spec is the Folders slice. The Projects, Builds and Platform slices follow, and each is recorded in deferred-work.
- Keep `Hexalith.Folders.EventStore` as a development-only host for Folders' own AppHost. It has no container image and consumes the new package.
- The manifest declares only the `domain` (Server) and `workers` servers. The UI joins after Folders Story 13.4 adds its health endpoints.
- Keep this spec whole, above the size target, so that Folders ships in one release.

## Boundaries & Constraints

**Always:**
- The package must not bring Dapr, Octokit, LibGit2Sharp or any other provider SDK into the composed host, directly or transitively. It therefore cannot reference the `Hexalith.Folders` domain assembly.
- Moved types keep their namespaces and names.
- One adapter inventory. Its route ids equal the declared command route ids, and each host registers it once.
- `[assembly: EventStoreExtension("folders", 1)]` matches the manifest entry, which has configuration inputs only: no secrets and no Dapr roles (HXP025–HXP028).
- The manifest validates with Builds 6.7.0's v2 schema, declares `identity.dependencies` `eventstore`, `tenants` and `memories`, uses the existing `/ready` endpoints and keeps `lifecycle.startup` at `{}`.
- Existing Folders behaviour, admission settings and tests keep passing.
- Work in a worktree branch from Folders `origin/main` (`fafdb951`), not the `1c8da626` checkout.
- Pushing Folders main and dispatching its release each need the maintainer's yes.

**Never:**
- Platform, Builds, Projects or McpCli changes (later slices).
- Enrollment-kit files (hosting inventory, handoff, SM-2 checklist), which belong to Story 3.11.
- Enrolling Folders' legacy MCP server or CLI.
- A module artifact or image named `eventstore`.
- Changing Folders command contracts or idempotency semantics.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected | Error Handling |
|---|---|---|---|
| Load | Test host calling `AddEventStoreExtensions` with the package and `EventStore:Extensions:Packages:0` = folders/1 | Loader admits it, registers every adapter, `eventstore-extensions` ready | — |
| Wrong major | Configured major 2 | Loader refuses, naming the package | Host not ready |
| Inventory drift | Adapter without a declared command, or the reverse | Folders test fails naming the route id | — |
| Provider leak | Package dependency closure | No `Dapr*`, Octokit or LibGit2Sharp asset | Test names the package |
| Image | Every Folders project | None sets `ContainerRepository=eventstore` | — |

</frozen-after-approval>

## Code Map

All paths are relative to `references/Hexalith.Folders` unless they start with `references/` or `src/`.

- `src/Hexalith.Folders.EventStore/`: the 16 `*IdempotencyIntentAdapter.cs` classes plus `FolderAccessIdempotencyIntent`, `FoldersCanonicalIntentBuilder`, `FoldersCommandIntentDeclarations`, `FoldersCatalogAdapters` and `FoldersCatalogAdapterSource` (`[assembly: RouteCatalogAdapterSource]`, `Create()`). `Program.cs` is the full gateway host. The csproj sets `ContainerRepository=eventstore`.
- Domain coupling: `OrganizationAclIdempotencyIntentAdapter.cs:7` uses the organization ACL model in `src/Hexalith.Folders/Aggregates/Organization` (about 224 lines). `FoldersCommandIntentDeclarations.cs:4` uses `src/Hexalith.Folders/Routing/FoldersCommandCatalog.cs`, which needs only EventStore.Contracts. `Hexalith.Folders.csproj:18-25` brings Dapr.Client, Octokit and LibGit2Sharp.
- `src/Hexalith.Folders.Server/Hexalith.Folders.Server.csproj:49-53` link-compiles the adapter files. `FolderServerCatalogAdapterSource.cs` calls `FoldersCatalogAdapters.Create()`.
- `src/Hexalith.Folders.Server/FoldersRuntimeCatalogDeclarations.cs:10` and `FoldersProjectionCatalogDeclarations.cs:5` carry `[RouteCatalogDeclarationSource]`. Platform's catalog builder looks on `Hexalith.Folders.Contracts` (`src/Hexalith.Platform.Composition/PlatformCatalogContractBinding.cs:12,42`).
- `src/Hexalith.Folders.AppHost/Program.cs:21-35` registers the Folders EventStore host as `eventstore`. `src/Hexalith.Folders.Aspire/FoldersAspireModule.cs:10,20,22` holds the app ids and components.
- `src/Hexalith.Folders.ServiceDefaults/Extensions.cs:135-155` maps `/ready` for Server and Workers.
- Pattern to copy: `tests/fixtures/Hexalith.Platform.TestExtension/` (csproj, `PlatformTestExtensionAdapters.cs:37-63`, manifest l.17-30). Loader: `references/Hexalith.EventStore/src/Hexalith.EventStore.Server/Extensions/EventStoreExtensionLoader.cs`. Schema: `references/Hexalith.Builds/schemas/hexalith.module-manifest.v2.json` (`eventStoreExtension` l.184-221, `lifecycle` l.910-1180). Manifest shape: `references/Hexalith.Projects/module/hexalith.module-manifest.v2.json`.
- Release: semantic-release on `main`, with `release.yml` run by `workflow_dispatch` after green CI. Packages are listed in `tools/release-packages.json` and `deploy/nuget/release-packages.yaml`.

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Folders.Contracts` -- Move `FoldersCommandCatalog`, the organization ACL command model and the two declaration sources here, keeping namespaces and replacing any server-type reference with its literal name -- Gives Platform's catalog builder and the package one provider-free home.
- [x] `src/Hexalith.Folders.EventStoreExtensions/` -- New packable, non-publishable library with the moved adapters, both assembly attributes and the `Create()` source -- This is the enrollable unit.
- [x] `src/Hexalith.Folders.Server`, `src/Hexalith.Folders.EventStore`, `src/Hexalith.Folders.AppHost` -- Reference the package instead of linked files and keep one registration per host. Remove `EnableContainer` and `ContainerRepository` from the development host, and keep the AppHost resource -- Keeps Folders' own runs working.
- [x] `module/hexalith.module-manifest.v2.json` -- Declare the `domain` and `workers` servers (app ids `folders` and `folders-workers`) with their Dapr roles, `/ready` readiness, dependencies and the `eventStoreExtensions` entry -- Lets Builds select Folders.
- [x] `tools/release-packages.json`, `deploy/nuget/release-packages.yaml` -- Publish the new package -- Platform pins released packages.
- [x] `../../../../implementation-artifacts/tests/` -- Cover every matrix row and validate the manifest -- Proves the contract.

**Acceptance Criteria:**
- Given the released Folders version, when Platform reads its manifest and restores `Hexalith.Folders.EventStoreExtensions`, then both are available without a Folders source checkout.
- Given Folders' own AppHost, when it runs, then Folders commands keep their admission results.

### Review Findings

2026-11-26 release review of Folders `4f0ccfd7..20f5cf01` and Platform `22540801`. All four review layers reported. The four patch items, eleven deferred items, and one rejected finding below account for nineteen findings before deduplication.

- [x] [Review][Patch] **High. Keep the complete seven-module story in progress.** The tracker defines `review` as implementation complete. The Projects, Builds, and Platform slices are pending, and the story still needs a source-mapped McpCli build, one composed gateway with Folders adapters, and seven-module readiness evidence with the effective deadline and elapsed time. [Sprint tracker](../../../archive-v6/sprint-status.yaml#L152) [Story 3.6](../../../archive-v6/epics.md#story-36-run-all-seven-mvp-modules-together-locally)
- [x] [Review][Patch] **Medium. Exercise the packed extension in the release gate.** The isolated consumer builds an empty class and rejects only unexpected dependencies. The existing loader test uses project references. A future package that omits its required Folders Contracts dependency could pass these checks. Load the packed candidate through EventStore and assert adapter registration and readiness. The published 2.1.0 package passed that probe. [Package consumer check](https://github.com/Hexalith/Hexalith.Folders/blob/v2.1.0/scripts/validate-consumer-package-references.py#L52)
- [x] [Review][Patch] **Medium. Extend the PD10 source inventory to cover the relocated project and development registration.** The explicit inventory lists the existing extension files, but the extension directory is outside the roots that detect future unlisted compile inputs. The changed development gateway registration file is also absent from the explicit inventory. [Coverage roots](https://github.com/Hexalith/Hexalith.Folders/blob/v2.1.0/scripts/pd10-v2-coverage-roots.txt#L1) [Source inventory](https://github.com/Hexalith/Hexalith.Folders/blob/v2.1.0/scripts/pd10-v2-story-owned-paths.txt#L214)
- [x] [Review][Patch] **Low. Test the declared worker readiness endpoint against its host.** The worker maps `/ready`, but the existing manifest and endpoint tests can both pass if the manifest drifts to a different path. Probe the endpoint read from the manifest. [Worker readiness declaration](https://github.com/Hexalith/Hexalith.Folders/blob/v2.1.0/module/hexalith.module-manifest.v2.json#L226)

- [x] [Review][Defer] **High. Wire a shared human-authority receipt key into the gateway and Folders domain host.** The existing AppHost provides it to both. The domain verifier rejects a missing or nonmatching key, and the command endpoint returns 401. The Platform slice owns the host binding and authenticated mutation proof. [AppHost binding](https://github.com/Hexalith/Hexalith.Folders/blob/v2.1.0/src/Hexalith.Folders.AppHost/Program.cs#L61) [Receipt verifier](https://github.com/Hexalith/Hexalith.Folders/blob/v2.1.0/src/Hexalith.Folders.Server/Authentication/HumanAuthorityReceiptVerifier.cs#L38)
- [x] [Review][Defer] **Medium. Bind app-channel and workload credentials for both Folders hosts.** The manifest inventories two secret keys, but the current Platform profile reads runtime extension inputs and has no Folders binding. The Platform slice owns the actual owner and sidecar configuration. [Manifest inventory](https://github.com/Hexalith/Hexalith.Folders/blob/v2.1.0/module/hexalith.module-manifest.v2.json#L203) [Platform profile binder](../../../../../src/Hexalith.Platform.Composition/PlatformLocalProfile.cs#L29)
- [x] [Review][Defer] **Medium. Enroll native source read and scan proofs for the Folders domain and workers.** The Folders AppHost provisions distinct keys and gateway allowlists. The current composition bootstrap lacks that Folders setup. Verify both callers through the composed gateway in the Platform slice. [AppHost proof bindings](https://github.com/Hexalith/Hexalith.Folders/blob/v2.1.0/src/Hexalith.Folders.AppHost/Program.cs#L179)
- [x] [Review][Defer] **Medium. Preserve the Folders publisher topic override.** EventStore otherwise publishes to tenant-qualified topics, while the Folders workers subscribe to `folders.events`. Apply and verify the publisher binding in the Platform slice. [Existing topic override](https://github.com/Hexalith/Hexalith.Folders/blob/v2.1.0/src/Hexalith.Folders.Aspire/FoldersAspireModule.cs#L92)
- [x] [Review][Defer] **High. Support the Folders inbound worker pub/sub role.** Platform's capability switch throws before adding resources when it sees `worker-inbound-events`. The Platform slice needs a component on the publisher's broker with the existing subscription and dead-letter scopes. [Role resolution](../../../../../src/Hexalith.Platform.Composition/PlatformDaprBindings.cs#L43) [Worker component](https://github.com/Hexalith/Hexalith.Folders/blob/v2.1.0/deploy/dapr/production/pubsub.workers.yaml)
- [x] [Review][Defer] **Medium. Route Folders producer events into the Memories index.** The existing AppHost maps `hexalith-folders` to `folders-index` and enables provisioning. The Platform slice needs that receiving binding and delivery proof in addition to the `memories-events` publisher. [Memories registration](https://github.com/Hexalith/Hexalith.Folders/blob/v2.1.0/src/Hexalith.Folders.Aspire/FoldersAspireModule.cs#L63)
- [x] [Review][Defer] **High. Preserve Folders' synchronous command denials at the composed gateway.** The Folders development gateway registers the handler for `DomainServiceSafeDenialException`. The Platform gateway delegates to the SDK's generic exception handling, which returns HTTP 500 for this unmapped exception. The Platform and EventStore owners need to preserve the intended 401, 403, 404, and 503 responses and their metadata-only shape. [Development gateway registration](https://github.com/Hexalith/Hexalith.Folders/blob/v2.1.0/src/Hexalith.Folders.EventStore/Program.cs#L22) [Platform gateway](../../../../../src/Hexalith.Platform.EventStoreHost/Program.cs#L24)
- [x] [Review][Defer] **Medium. Complete the Folders AppHost admission comparison.** The candidate kept returning `projection_unavailable` through its deadline. The pre-integration control also returned `projection_unavailable` and later returned 202 where the test expected 404. The recorded comparison leaves the AppHost acceptance criterion open. Folders owns a successful acceptance run against a valid control. [Recorded runs](#implementation-notes)
- [x] [Review][Defer] **Medium. Prevent Builds release pin drift.** The preflight test supplies a literal SHA without comparing it to the workflow action reference, input, and environment value. The released pins agree. The earlier failure and the follow-up are already in the ledger. [Release workflow](https://github.com/Hexalith/Hexalith.Folders/blob/v2.1.0/.github/workflows/release.yml#L89) [Deferred work](../../../deferred-work.md)
- [x] [Review][Defer] **Medium, unverified. Confirm the post-release NuGet policy scope.** The release notes record widening the policy to `Hexalith.Folders*`. The runbook requires the six exact IDs with new-version scope after first publication. A read-only check of the registered policy by its owner would establish the current scope. [Trusted publishing runbook](https://github.com/Hexalith/Hexalith.Folders/blob/v2.1.0/docs/operations/release-packages.md#L41)
- [x] [Review][Defer] **Medium. Resolve the standalone Builds checker gate.** The prescribed `check.py` run exited on the missing `.github/hexalith-ci.json` adoption file, which is absent at the release commit. Folders owns adoption and a passing rerun or an explicit change to the verification requirement. [Verification commands](#verification) [Recorded result](#implementation-notes)

**Rejected**

- **Maybe-false, low. Explicit projection reconciliation path.** The manifest omits `/project/v2/reconcile`. The current renderer emits `/project/*` from the declared parent and child, and no denied reconciliation was established. The composed projection test can verify reachability without adding a speculative rule. [ACL renderer](../../../../../src/Hexalith.Platform.Composition/PlatformDaprBindings.cs#L207)

**Release verification.** All six NuGet 2.1.0 archives report repository commit `20f5cf01cdc5f27a46f3d4984d066d6ace5000ea`. The packaged manifest matched the tagged file byte for byte and Builds 6.7.0 validated it. A fresh NuGet-only restore of the extension found no provider SDKs. A standalone host using EventStore.Server 5.5.1 loaded 18 distinct adapters and reported the extension healthy. [Extension on NuGet](https://www.nuget.org/packages/Hexalith.Folders.EventStoreExtensions/2.1.0) [Release run](https://github.com/Hexalith/Hexalith.Folders/actions/runs/45780260331)

**Patch verification.** All four patches are applied locally. The Folders changes are in the standalone Folders checkout based on `20f5cf01`. The unpublished `2.1.1-review.1` release dry run validated six package and symbol pairs and four isolated consumers. The new loader registered all 18 declared routes and reported `Healthy`. The worker readiness test and all 21 PD10 tests passed. Negative checks rejected a missing Contracts dependency and an unlisted extension source file. Live Folders admission parity and the seven-module acceptance run remain open. [Release dry run](../../../../../../folders-story-3-6-release-review-tests.log) [Worker and PD10 tests](../../../../../../folders-story-3-6-worker-pd10-review-tests.log)

## Verification

**Commands:**
- `dotnet build Hexalith.Folders.slnx -c Debug -nodeReuse:false` -- expected: 0 warnings, 0 errors.
- Folders test projects for Contracts, EventStore, Server and AppHost, each invoked directly -- expected: all pass.
- `dotnet tool run hexalith-module -- validate --manifest module/hexalith.module-manifest.v2.json` (Builds 6.7.0) -- expected: valid.
- `python3 references/Hexalith.Builds/check.py` from a standalone clone before the push -- expected: success.

## Implementation Notes

- Folders worktree: `/home/administrator/projects/hexalith/folders-story-3-6`, branch `feat/folders-eventstore-extension`, pinned source `fafdb951c9ca76d8c5f28385f54c83f1d6dc343d`. Use the umbrella workspace's declared AI.Tools baseline for this linked worktree. The local Folders `origin/main` reference has advanced beyond the pinned source.
- Run disposable verification jobs with `run-with-temp`, keeping temporary copies, package feeds, and build outputs under the private `$TMPDIR`. Keep useful logs outside it and wait for child work to finish.
- The extension ships the source manifest under `build/hexalith.module-manifest.v2.json` in its NuGet archive. A clean package-only restore confirmed the provider-free graph and byte equality. A separate package-only EventStore 5.5.1 host loaded all 18 route adapters and reported healthy. The EventStore suite passed 127 tests, including wrong-major rejection and the route inventory check. The image check passed in the focused Contracts run.
- The package-mode CI solution built with zero warnings and errors. Contracts passed all 776 tests, Server passed 1,509 with 11 skips, AppHost passed 176 with 16 skips, and Workers passed all 194. The AppHost catalog test verified all 18 command policies and 23 operation declarations. The isolated pinned-source AppHost reported healthy for EventStore, Folders domain, Workers, UI and Tenants. Memories exited with code 1. The live run checked readiness. The admission tests compare the existing command intent vectors and refusal behavior.
- A compiled comparison against the pinned Folders revision matched all 23 route declarations, request and result schemas, eligibility values, and digests. The image check now covers `src`, `samples`, and `tests` and rejects an injected `eventstore` image in both added directories. The updated Contracts suite passed 776 tests and EventStore passed 127, both with zero skips. The focused topology and release tooling suite passed 45 tests using `TMPDIR=/var/tmp run-with-temp` because `/tmp/.git` triggers the standalone checkout guard. [Route comparison](../../../../../../folders-story-3-6-route-parity.log), [image guard](../../../../../../folders-story-3-6-image-inventory.log), [Contracts rerun](../../../../../../folders-story-3-6-contracts-final-resume.log), [EventStore rerun](../../../../../../folders-story-3-6-admission-resume.log), [CI tooling](../../../../../../folders-story-3-6-ci-gates-resume.log).
- The opt-in live AppHost test completed tenant bootstrap and the organization ACL baseline on the candidate. The first public create request returned HTTP 503 with `projection_unavailable` until the retry deadline. The pre-change control failed earlier in `AddUserToTenant`, with HTTP 500 `unavailable` after a Tenants invocation timed out. The comparison could not establish live admission parity. Both runs used umbrella Platform `e416dfac2a6660efd0720fa1d278f8cda3fb329d` because the Platform gitlink pinned by Folders is unavailable locally. [Candidate](../../../../../../folders-story-3-6-live-admission-resume.log), [control](../../../../../../folders-story-3-6-live-baseline-resume.log).
- The pinned-source solution built with explicit source mode and four warnings from dependency build output. Builds 6.7.0 validated the manifest. The standalone `python3 references/Hexalith.Builds/check.py` exited at the missing `.github/hexalith-ci.json` adoption file. The legacy release dry run produced and validated all six package and symbol pairs and three isolated consumers.
- Workers keep code-owned subscriptions for `deadletter.tenants.events` and `deadletter.folders.events`. The pinned v2 manifest cannot directly express their dotted physical names in the dead-letter inventory. The later composition slices need the isolated `worker-inbound-events` role and preservation of those subscriptions. The manifest declares the domain tenant-event subscription and shared `memories-events` publisher.
- The release inventory and workflow are prepared. Publication requires Folders main push approval, green CI on that revision, separate release dispatch approval, and NuGet trusted publishing authorization for the first version of the new package ID.
- A scratch three-way application against cached Folders `origin/main` at `a3a255ba2a1aecc8508acaf219c563d4e0b7a7bc` applied the product changes cleanly. The generated Story 12.2 PD10 source inventory conflicted and needs regeneration on the integrated source. [Integration rehearsal](../../../../../../folders-story-3-6-integration-rehearsal.log).
- The maintainer approved the Folders `main` push on 2026-11-25. Integration on `4f0ccfd7b116770df699a700858a8c5e29a4e72c` preserved the newer ACL validator when relocating it to Contracts and regenerated the PD10 inventory. Commit `05247925ce512e877ca3c06eac9cbb2c0013ece3` passed commit lint, manifest validation, the Release build, 2,093 selected .NET tests, and 45 CI tooling tests before the push. The test selection excluded 27 cases by their existing opt-in rules. [Push and local verification](../../../../../../folders-story-3-6-approved-main.log), [exact-source CI](https://github.com/Hexalith/Hexalith.Folders/actions/runs/45691332500).
- The live AppHost test ran on both commits with the exact Folders gitlinks, including Platform `3848af49f9afc91b174b4c716751fe49cb15dbba`. Both completed tenant setup and the organization ACL baseline, then saw `projection_unavailable` while probing the first public create without the grant. The pushed commit reached its retry deadline. The pre-integration commit eventually returned HTTP 202 where the test expects HTTP 404. Live admission parity remains unverified. [Pushed commit](../../../../../../folders-story-3-6-main-live-admission.log), [pre-integration commit](../../../../../../folders-story-3-6-preintegration-live-admission.log).
- The release dry run on `05247925ce512e877ca3c06eac9cbb2c0013ece3` validated six package and symbol pairs and three package-only consumers. Both blocking hosted CI jobs flagged the same two scaffold assertions for the new solution project and dependency edges. [Package dry run](../../../../../../folders-story-3-6-main-release-dry-run.log), [hosted baseline failure](https://github.com/Hexalith/Hexalith.Folders/actions/runs/45691332500/job/139477260667).
- Follow-up commit `2499dd3a63c6aa14bead7062a58d7d092e658f02` updates the scaffold project and dependency expectations in one test file. All 149 tests in the affected suite and all 37 checks in the full local baseline gate passed before the push. The `ci.yml` push run succeeded on that exact commit, which is the verified Folders `main` tip. The build-and-test, specialized, end-to-end, and accessibility jobs passed. The optional Aspire and performance jobs were skipped. Release dispatch still needs separate maintainer approval. [Baseline gate](../../../../../../folders-story-3-6-scaffold-correction.log), [push](../../../../../../folders-story-3-6-scaffold-push.log), [successful exact-source CI](https://github.com/Hexalith/Hexalith.Folders/actions/runs/45697563675).
- Local evidence: [Contracts and build](../../../../../../folders-story-3-6-contracts-confirmed.log), [Server](../../../../../../folders-story-3-6-server-confirmed.log), [AppHost suite](../../../../../../folders-story-3-6-apphost-suite.log), [EventStore and Workers](../../../../../../folders-story-3-6-final-manifest-workers.log), [manifest and package closure](../../../../../../folders-story-3-6-final-package-closure.log), [package-only host](../../../../../../folders-story-3-6-package-only-host.log), [release dry run](../../../../../../folders-story-3-6-release-dry-run.log), and [standalone checker](../../../../../../folders-story-3-6-check.log).
- Code review on 2026-11-26 of Folders `4f0ccfd7b116770df699a700858a8c5e29a4e72c..2499dd3a63c6aa14bead7062a58d7d092e658f02` raised 28 findings (29 triage rows, because Blind 10 was split). Twelve were fixed by seven patches in Folders commit `20b7a0a82d1056030088e7e94cadcc2d416d4f73`, two were deferred, and fifteen were rejected (see the Review Triage Log). The patch lists the new package first in the release inventory, corrects the preflight message, and adds tests for handler identity, type forwarding and the manifest's pub/sub keys. The CI-mode baseline gate (`CI=true`) passed every category. The first run's full suites also passed: Contracts 781, Server 1,567 (11 not run), EventStore 127, AppHost 193 (10 skipped), Workers 204, CI tooling 76. One capacity case failed once under load and passed in both reruns. [Patched suites](../../../../../../folders-story-3-6-review-patches.log), [CI-mode baseline and focused runs](../../../../../../folders-story-3-6-review-patches-ci.log).
- `20b7a0a82d1056030088e7e94cadcc2d416d4f73` was pushed to Folders `main` with maintainer approval, and CI run 45720728611 passed. The maintainer widened the NuGet.org `folders-production` policy to `Hexalith.Folders*`. Release run 45723655711 failed before NuGet login, so nothing was published and no tag was created. A 2026-11-20 Dependabot bump had moved the `prepare-domain-release` action to Builds v6.1.0 (`a1e0c310b1f1a50d78e6132890fae6bcba769f6d`) but left `builds-execution-sha`, `HEXALITH_BUILDS_EXECUTION_SHA` and the preflight pin at v4.48.2. Fix commit `20f5cf01cdc5f27a46f3d4984d066d6ace5000ea` aligns them, and the CI tooling suite passed 76 tests in a disposable clone ([log](../../../../../../folders-story-3-6-release-identity-fix.log)). It was pushed with approval, then rewound three minutes later. At 2026-11-26 01:30:51 +01:00, the standalone clone `~/projects/hexalith/folders` force-pushed its stale `main` (20b7a0a8) over it. On 2026-11-26 the maintainer approved the recommended recovery: that clone was fast-forwarded to `20f5cf01cdc5f27a46f3d4984d066d6ace5000ea` and the commit was pushed from it, so the clone's tracking state now matches `main`. CI run 45774604639 first failed one race test, `OperationalStatusPersistenceTests.IndependentWritersForTheSameDeliveryConvergeWithoutDoubleAdvance`, where both concurrent writers returned `operational_store_unavailable`. The commit changes no .NET code, and the rerun of the failed job passed. Release run 45780260331 then published v2.1.0, tagged at that commit. NuGet.org lists 2.1.0 for all six packages, including `Hexalith.Folders.EventStoreExtensions`. [Successful CI](https://github.com/Hexalith/Hexalith.Folders/actions/runs/45774604639), [release](https://github.com/Hexalith/Hexalith.Folders/actions/runs/45780260331).

## Spec Change Log

## Review Triage Log

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| Blind 1. New package ID can leave a partial publication | Medium | Patch (group A) | The registered policy still allows only new versions of existing packages, and the publish gate pushes in inventory order (`run-release-package-gates.ps1:274`). Contracts would be accepted before the new ID got a 403, the same failure as `v1.1.0`. The new ID now publishes first, and the docs say exactly how to change the NuGet.org policy. |
| Blind 2. Nothing compares the policy package list with the inventory | Low | Reject | The 5-package policy file was never checked against the inventory before this change either. It is a manual registration record, and a check would add a new gate for a process-only gap. |
| Blind 3. Release docs lost the "no wildcard" rule, and the authorization step is vague | Low | Patch (group A) | The diff dropped "; no wildcard" and left a bare link as a sentence. "Authorize that exact ID … in the protected workflow" names no concrete NuGet.org change. |
| Blind 4. The `Hexalith.Folders` package reads Contracts internals | Low | Reject | No project in the workspace outside Folders references the `Hexalith.Folders` package, and both packages release at the same version. A mismatch needs a deliberate split pin. The fix would add public surface or exact version pins. |
| Blind 5. No package validation baseline for the moved types | Low | Patch (group C) | Same root cause as Gap 3: deleting a forwarder still builds and passes. |
| Blind 6. Namespaces no longer match assemblies | False | Reject | The frozen constraint "Moved types keep their namespaces and names" requires this, and the payload file already explains the handler identity. The finding names no harm. |
| Blind 7. Handler identity literals have no drift check | Low | Patch (group B) | `FoldersRuntimeCatalogDeclarations.cs:29` replaced `typeof(FolderDomainProjectionHandler).FullName` with a literal. No test compares the two. |
| Blind 8. Contracts closure test weakened | False | Reject | `PackedContractsClosureTests` still asserts the exact dependency IDs and the restored library set. That set is what proves the package is provider-free, and a version pin adds nothing to it. |
| Blind 9. Memories publisher falls back to `pubsub` | Low | Reject | The fallback keeps Folders' own AppHost behaviour unchanged, and Platform binds every declared `configurationKey`. A guard would add branches for a binding miss that nothing shows can happen. |
| Blind 10a. `memories-events` is ambiguous between two `events` bindings | False | Reject | Platform resolves a component per role (`PlatformDaprBindings.cs:94`, `("pubsub", "events") => "pubsub"`), so both `events` bindings name the same component. |
| Blind 10b. Worker `tenants.events`/`folders.events` subscriptions and dead letters are not in the manifest | Medium | Defer | Builds 6.7.0's v2 schema cannot express their dotted dead-letter topic names. The manifest's `classification.reason` records this. The Platform composition slice must keep these subscriptions. |
| Blind 11. The manifest is never validated in CI | Low | Reject | Builds 6.7.0 validated it locally. Platform validates the manifest when it adopts the package. The maintainer has declined new CI proof gates without a planning requirement. |
| Blind 12. Production wiring for the extension is missing | Medium | Defer | Folders' production fragment never said which image the `hexalith-eventstore` deployment uses (`service-images.yaml` binds only server, workers and ui). The gateway that carries the package is Platform's composed host. |
| Blind 13. Dev host skips the loader, and registration is not idempotent | False | Reject | The spec requires one registration per host, and `AddFoldersIdempotencyIntentAdapters` has one call site. `FoldersEventStoreExtensionTests` covers the loader path. |
| Blind 14. Nothing proves the packed nupkg loads | False | Reject | A package-only EventStore 5.5.1 host loaded all 18 adapters and reported healthy ([log](../../../../../../folders-story-3-6-package-only-host.log)). The wrong-major test is a spec matrix row. |
| Blind 15. Payload comment is wrong, and the compile constant is unexplained | Low | Patch | "Independently from Contracts" misdescribes the file. The csproj constant had no explanation. |
| Blind 16. Evidence YAML provenance not updated | False | Reject | `generate-pd10-v2-conformance-set.py` writes `generated_for_date` and the prior-set fields itself, and `GeneratorReproducesTheCommittedManifestByteForByte` proves the output. |
| Blind 17. Package count hard-coded in seven places | Low | Reject | The count of five was hard-coded in the same seven places before this change. Moving it to one place is a refactor with no defect behind it. |
| Edge 1. Partial publication of the new ID | Medium | Patch (group A) | Same root cause as Blind 1. |
| Edge 2. Preflight message says five | Low | Patch | `validate-publication-preflight.sh:37` still said "five" while the gate requires six. |
| Edge 3. Domain tenant subscription hard-codes `pubsub` | False | Reject | Platform names the `events` role's component `pubsub` (`PlatformDaprBindings.cs:94`), which matches `FoldersTenantEventSubscription.PubSubName`. |
| Edge 4. Memories key unset or padded | Low | Reject | Same reasoning as Blind 9. |
| Edge 5. Legacy projection literal can drift from its handler | Low | Patch (group B) | Same root cause as Blind 7. |
| Edge 6. Server still link-compiles the payload file | False | Reject | One source file compiles in both assemblies (`FOLDERS_CONTRACT_PAYLOADS`), and `ContractsExportTheActualInstalledCommandPayloadSchemas` compares the digests. The spec's "linked files" were the adapter files, which now come from the package. |
| Gap 1. Configured Memories component checked only on upsert | Low | Patch | The remove and soft-delete tests run with the default name. The configured-name test is now a theory that covers index, remove and soft-delete. |
| Gap 2. Manifest pubsub keys not tied to the keys the workers read | Low | Patch | Only `runtime.eventStoreExtensions` was read from the manifest. A new test feeds the manifest's workers keys into the real readers. |
| Gap 3. Type forwarders unchecked | Low | Patch (group C) | `ContractTypeForwardingTests` compares the forwarded set with the 17 exported contract types. |
| Gap other 1. Manifest never validated | Low | Reject | Same as Blind 11. |
| Gap other 2. Legacy projection handler literal | Low | Patch (group B) | Same root cause as Blind 7. |

