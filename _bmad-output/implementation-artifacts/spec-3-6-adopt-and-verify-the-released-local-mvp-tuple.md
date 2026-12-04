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

## Spec Change Log

## Review Triage Log

## Verification

- Use `run-with-temp` for disposable verification. Run the focused Release Composition checks, all three catalog-builder verifiers, intake history check, generated lock checks, and clean current tuple audit.
- Run `dotnet tool run hexalith-module -- run --manifest module/hexalith.module-manifest.v2.json --mode source` and the corresponding `--mode package` command, then tear down by exact run ID. Keep acceptance evidence separate from local diagnostics.
