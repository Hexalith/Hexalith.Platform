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
- [ ] `eng/builds-tuple.json`, `.config/dotnet-tools.json`, `hexalith-platform.json`, `eng/owner_packages_lock.py` — adopt the released Builds successor with the Projects extension pin and full snapshot sync. Regenerate locks, snapshots and the tuple binding in the documented commit order.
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

## Spec Change Log

## Review Triage Log

## Verification

- Run the focused Release Composition tests, the three catalog-builder verifiers, `eng/module_intake.py --check`, `eng/builds_tuple.py`, `eng/owner_packages_lock.py --check`, and the current tuple audit. Use `run-with-temp` for disposable workspaces.
- Run the complete selector in source and package modes with the adopted tuple. Record the descriptor, `HXI010`, `readiness.json`, loaded artifacts and exact-run teardown. Apply the repository's exact-source CI qualification separately.
