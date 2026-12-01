---
title: '3.6: Qualify the complete local package environment'
type: 'feature'
created: '2026-11-29'
status: 'in-progress'
route: 'dispatch'
baseline_commit: '74f2c185b0527a7712503f6021b8c18b58265988'
story_key: '3-6-run-all-seven-mvp-modules-together-locally'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-3-context.md'
  - '{project-root}/_bmad-output/implementation-artifacts/spec-3-6-wire-the-complete-local-platform-environment.md'
---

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
- [ ] `spec-3-6-wire-the-complete-local-platform-environment.md`, `sprint-status.yaml` — record exact live and teardown evidence. Close the story only after the outstanding criteria are proven.

**Acceptance criteria**

- Given the authenticated complete tuple, when `hexalith-module run --manifest module/hexalith.module-manifest.v2.json --mode package` runs, then one gateway loads the locked extensions, all seven modules reach readiness with required support, the synthetic tenant task passes, and the run-scoped McpCli builds under the same mapping.
- Given a ready run and the authorized Folders caller, when the declared happy path and safe denial are exercised, then the gateway and intended consumers show the expected effects and the denial preserves its status and metadata-only shape.
- Given each verification run, when teardown targets its exact run ID, then no run-owned resources remain and the retained evidence binds the tested source, artifacts, deadline and readiness outcome.

## Implementation Notes

- The complete Development package runner uses one `http://localhost.:<port>` issuer. The host connects through an IPv4 loopback publication. The realm container serves the same port under a Docker DNS alias on the Aspire run network. The transport checks the host resolver, the owned Docker binding and exact discovery from both sides before the operator sends credentials. The ordinary source and Works realm URLs remain loopback literals.
- The isolated Release fixture validated a Keycloak 26.6.4 RS256 token against the exact issuer, audience and published JWKS. A separate Docker peer returned identical discovery bytes. Eight focused tests passed, including exact-run container and network cleanup. [Transport evidence](../../evidence/story-3-6-platform/package-realm-transport-verification.txt)
- Sixteen additional Release controls passed for intake, registry and loaded image identities, and the largest finite deadline override. The broader class run was stopped when its fixture attempted to initialize a direct reference missing from the disposable checkout. [Transport evidence](../../evidence/story-3-6-platform/package-realm-transport-verification.txt)
- Module intake, the pinned Builds tuple, owner package lock and all three catalog verifiers passed. The current 33-project audit passed on clean disposable revision `b3d9f7ac3a0e912d7e3e01021344e4b00a6dc4c1`. An initial audit in the shared checkout stopped at the clean-source gate. [Verification artifacts](../../../story-3-6-transport-evidence.EdrtCXCK/)
- Package readiness also requires a gateway URL acceptable to Conversations. Aspire 17 projects the host endpoint to `http://aspire.dev.internal:<port>` for owner containers. The pinned Conversations tenant access client requires HTTPS or loopback HTTP, so it cannot use that projected URL. Package verification is pending the Builds successor, executable owner images, compatible gateway transport for Conversations, and the Story 3.7 Folders caller.
- The local Builds candidate `fa7434369affd07bc07cf0eecdb22ce1fb0df8a5` includes the Projects extension pin, eight-owner snapshot sync and regenerated package audit. It exported and checked all eight snapshots against the selected releases. The candidate catalog restored 24 owner packages and verified their NuGet signatures and archive hashes. Platform's current tuple verifier now authenticates both the legacy and complete provenance sets and refuses partial sets. Adoption still needs the published Builds release. [Local verification](../../../builds-story-3-6-release-prep.SSJ1zITp/)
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
