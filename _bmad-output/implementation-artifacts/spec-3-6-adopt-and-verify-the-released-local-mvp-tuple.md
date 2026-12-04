---
title: '3.6: Adopt and verify the released local MVP tuple'
type: 'feature'
created: '2026-12-04'
status: 'in-progress'
route: 'dispatch'
baseline_commit: 'ae623e7ece4a0b96dc4e7b446f59a86fa1b818d4'
story_key: '3-6-run-all-seven-mvp-modules-together-locally'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-3-context.md'
  - '{project-root}/_bmad-output/implementation-artifacts/spec-3-6-qualify-the-complete-package-environment.md'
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
- [ ] Run the complete selector from the recorded candidate in source and package modes. Record descriptor, loaded identities, ready/unready evidence and exact-run teardown. Verify the Folders happy path and safe denial with an authorized local caller if the onboarding prerequisite is available. Update the previous qualification handoff and touch `sprint-status.yaml` only if all closure evidence is present.

**Acceptance Criteria**

- Given the authenticated 6.13.1 cohort, when the complete selector runs, then all seven modules and required support pass module-defined readiness, the synthetic tenant task passes, and McpCli is built under the same mapping as the single gateway.
- Given a ready run and an authorized Folders caller, when the declared happy path and denial are exercised, then the intended gateway and consumer effects are observed and denial retains its expected status and metadata-only shape.
- Given a finished or refused run, when teardown targets its exact run ID, then no run-owned resources remain and retained evidence names the exact revision and outcome.

## Implementation Notes

- Implemented on `implementation/story-3-6-released-local-mvp-tuple`. Both selector attempts used the clean recorded Platform revision `b8a9f92697f5849eb86b23fd36c9001e2d8b81de`. The catalog and intake checks matched all seven owner image indexes and their Linux/amd64 manifests. No runtime image claim follows from those checks.
- All 65 focused Release tests passed (36 complete environment, 23 package qualification, six realm transport), with zero skips. The refusal cases exercised missing intake and crossed commit, repository, and index digest. The finite deadline override test passed. The intake, regenerated locks, all three catalog-builder verifiers, pinned tools, and clean 33-project tuple audit passed.
- [Local verification receipts](../../evidence/story-3-6-platform/released-local-mvp-tuple-2026-12-04/README.md) record both attempts. Package startup refused with `HXR020` / `NU1109` before resource creation because McpCli's `Hexalith.Commons.UniqueIds` 3.0.4 override conflicts with Projects.Contracts 2.2.0's 3.0.5 minimum. A compatible owner revision is needed.
- Source mode built the mapped McpCli and reported named unready resources, but writer cutover timed out with `HXR027` at 600.281 seconds against the unchanged 600-second deadline. Full readiness, the synthetic tenant task, the authorized Folders probes, and exact-run teardown alone remain unproven. An empty Aspire network left after teardown was removed by its observed ID. Story 3.6 remains in progress.
- A [follow-up local replay](../../evidence/story-3-6-platform/released-local-mvp-tuple-rerun-2026-12-04/README.md) used clean Platform revision `b77d797e41a8530e382d02fb7e1b743df08e0a88` in both modes. Package mode reproduced `HXR020` / `NU1109` before workloads started and passed exact-run teardown. Source mode passed all 33 resource readiness checks. The single gateway loaded both extensions, and the mapped McpCli built and ran. The run did not reach readiness because `tenants/create-synthetic-tenant` failed with `HXR021` at 469.792 seconds against the unchanged 600-second deadline. Source teardown again left an empty Aspire session network that needed supplemental removal by exact ID. Story 3.7 made a scoped gateway probe identity available, but a successful run and owner-side Tenants membership and Folders ACL provisioning are still required for the authorized live probes. The story and its previous handoff remain open.
- A [separate instrumented source diagnostic](../../evidence/story-3-6-platform/released-local-mvp-tuple-rerun-2026-12-04/source-task-diagnostic.json) reproduced the task failure at 522.822 seconds with all 33 resource checks healthy and the same 600-second deadline. The synthetic tenant task exited 1 after its initial relay request returned HTTP 500. No status poll followed. This narrows the failure to a relayed upstream response on the bootstrap or create path without establishing the underlying error. Exact-run cleanup passed on the diagnostic attempt.
- A [disposable upstream diagnostic](../../evidence/story-3-6-platform/released-local-mvp-tuple-rerun-2026-12-04/source-upstream-diagnostic.json) observed both bound submissions (HTTP 202) and both status polls (HTTP 200). All 33 resources and the synthetic tenant task passed at 400.184 seconds under the same deadline. It did not reproduce or explain the earlier HTTP 500, and it required supplemental cleanup of one empty Aspire network. The diagnostic is not exact-source acceptance or evidence of a fix.
- The [uninstrumented Folders-enabled source run](../../evidence/story-3-6-platform/released-local-mvp-tuple-rerun-2026-12-04/source-folders-ready.json) on clean `c5a38d0fe6621bf114c6d423b72660745161c40c` reached `HXI010` at 377.598 seconds with all 33 resources, the synthetic tenant task, both loaded gateway extensions, and the mapped McpCli verified. The narrowly scoped Folders caller completed signed PKCE login, but that does not prove a successful Folders write or consumer delivery. Exact down again left an empty Aspire network that was removed by its observed ID. No run-owned resources or private probe settings remained after supplemental cleanup.
- A [local Folders owner-patch replay](../../evidence/story-3-6-platform/released-local-mvp-tuple-rerun-2026-12-04/source-folders-owner-patch.json) kept the Platform commit and every gitlink unchanged and reached `HXI010` at 320.692 seconds. It loaded the patched Folders server and proved the same narrow probe login. The live Folders write was still refused with HTTP 503. Runtime inspection confirmed workload resource-binding requests were disabled in Folders and Folders Workers, which the authoritative freshness check requires. This was a disposable working-tree replay, not released or exact candidate acceptance.
- The [combined-patches local source replay](../../evidence/story-3-6-platform/released-local-mvp-tuple-rerun-2026-12-04/source-folders-combined-patches.json) kept both Git revisions and all gitlinks unchanged, with the two runtime diffs unstaged and hash-recorded. It reached `HXI010` at 305.717 seconds, with all 33 resources healthy and the synthetic tenant task passed. The live run confirmed resource-binding requests and metadata-only source enrollment. The authorized Folders probes returned a metadata-only nonretryable 404 with no worker row before grant, then HTTP 202 with persisted worker projection after grant. Exact down still needed supplemental removal of an observed empty network. Package and candidate acceptance remain open.

- The authorized local Folders probes passed with both the Folders owner receipt fix and Platform's generated realm source-read bindings applied. Run `6d0376656484e4403a4cc51337686e8a` reached `HXI010` at 305.717 seconds at the unchanged 600-second bound. The wire-only caller received a nonretryable metadata-only 404 before the ACL grant and a 202 followed by a persisted Folders worker projection after it. The [local receipts](../../evidence/story-3-6-platform/released-local-mvp-tuple-rerun-2026-12-04/README.md) identify both source patches and record the checks. Released package qualification and the story remain open.

- A [committed-input replay](../../evidence/story-3-6-platform/committed-local-mvp-tuple-2026-12-04/README.md) ran both selectors on clean Platform revision `aef3f2c9888a7fdce3bc801a4362418abb7cb64c`. Source reached `HXI010` at 314.635 seconds with all 33 resources healthy, the synthetic tenant task passed, both gateway extensions loaded, and the mapped McpCli executable verified. Package mode still refused before startup with `HXR020` / `NU1109` at 15.338 seconds. Both kept the 600-second deadline. Package teardown passed, but source teardown left one observed empty Aspire network that was removed separately by exact ID. This is local evidence only. Story 3.6 and its qualification handoff remain open.

- A second run on the same committed source reached `HXI010` and proved the [authorized Folders denial](../../evidence/story-3-6-platform/committed-local-mvp-tuple-2026-12-04/source-probes-run.json). The separate synthetic owner enrolled the wire-only caller through Tenants and the membership and ACL baseline projected in Folders. Before the ACL grant, the caller received a nonretryable metadata-only 404 and no worker row was created. A helper assertion stopped the run before the grant. The [corrected attempt](../../evidence/story-3-6-platform/committed-local-mvp-tuple-2026-12-04/source-happy-path-run.json) stopped at `HXR027` during writer cutover at 600.399 seconds with 15 resources named unready. Both source attempts required supplemental removal of an observed empty network. The authorized create on the committed tuple, package readiness and clean teardown from `down --run-id` alone in source mode remain unproven.

- The [static receipt](../../evidence/story-3-6-platform/committed-local-mvp-tuple-2026-12-04/static-verification.json) records 65 passing focused Release tests with no failures or skips, including closed release preflight and largest finite override selection. Intake history, the generated locks and declaration snapshots, all three catalog-builder verifiers and the clean current tuple audit passed.

- The [owner package preparation](../../evidence/story-3-6-platform/owner-package-preparation-2026-12-04/README.md) fixes the McpCli downgrade locally. The unmodified McpCli input reproduced `NU1109` with Builds 6.13.1's package-mode arguments. The owner patch on `fix/projects-contracts-uniqueids` restored and built with Projects.Contracts 2.2.0 and UniqueIds 3.0.5 and passed the Contracts verifier. The Folders permission fix is already on owner main. Its focused tests, two NuGet packages and both Linux/amd64 image archives passed local checks, but the verified published 2.6.0 cohort predates the fix. No artifacts were published, no pins changed, and Platform package readiness remains open pending corrected released inputs.

## Spec Change Log

- Maintainer follow-up requests fixing both package blockers from the committed-input replay. Prepare and verify the owner-side package changes if verified releases are not already available. McpCli must restore against Projects.Contracts 2.2.0 without a UniqueIds downgrade. A released Folders package and image cohort must include the signed creation-permission fix already pinned for source. Use owner repositories for any owner changes, preserve previous evidence, and keep the exact-release checks intact. Do not push, dispatch a release, or substitute locally built artifacts for the authenticated Platform tuple. Adopt the corrected tuple only if the required released inputs are available and verified.

## Review Triage Log

## Verification

- Use `run-with-temp` for disposable verification. Run the focused Release Composition checks, all three catalog-builder verifiers, intake history check, generated lock checks, and clean current tuple audit.
- Run `dotnet tool run hexalith-module -- run --manifest module/hexalith.module-manifest.v2.json --mode source` and the corresponding `--mode package` command, then tear down by exact run ID. Keep acceptance evidence separate from local diagnostics.
