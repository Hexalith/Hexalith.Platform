---
title: "Obtain the EventStore staging admission predicate"
ticket: 36
status: blocked
interactive: true
review: "medium"
baseline_revision: "59d50f3574c42b13c79c0a30be38dbd9778efcf6"
blocked_at: "2026-12-25"
blocked_reason: "No qualified EventStore staging admission release or Tenants-approved run-scoped flow. Missing joint allowed and denied traces, production receipts and revocation evidence. Hold 4.37 and 4.38."
---

# Story 4.36 · Staging admission review

**Blocked on release qualification and owner approval, 25 December 2026.** No gateway revision, package, qualification receipt or Tenants flow mapping is accepted for [4.36](story-obtain-the-eventstore-staging-admission-predicate.md). Keep [4.37 publication checks](#437-publication-checks) and [4.38 hosted-enrollment handoff](#438-hosted-enrollment) on hold. Platform can render the staging setting. The [local owner implementation and test record](../local-owner-evidence-s436.md) covers a proposed direct service flow. The selected releases still lack a joint qualification trace.

[EventStore request](../evidence-requests-s436-eventstore-and-tenants.draft.md#to-eventstore) · [Tenants request](../evidence-requests-s436-eventstore-and-tenants.draft.md#to-tenants) · [Joint trace and denial cases](../evidence-requests-s436-eventstore-and-tenants.draft.md#common-evidence-for-both-replies)

Both drafts remain unsent. The original release review below predates the local owner edits. It used local Git objects, cached NuGet archives and retained records only. No external queries, owner changes, grants, live tests or infrastructure operations.

## Release identities examined

The [Builds catalog](../../../../../references/Hexalith.Builds/Props/Directory.Packages.props#L27), [package lock](../../../../../eng/owner-packages.lock.json#L15) and [declaration provenance](../../../../../src/Hexalith.Platform.Composition/Declarations/provenance.json#L2) select these releases. The gitlinks come from the Platform baseline above. The package table gives SHA-256 over whole `.nupkg` files.

| Owner | Platform gitlink | Selected release and source |
| --- | --- | --- |
| EventStore | `7642e92e54ded6f5337a0ab8f86929b34c1ce515` (v7.6.0) | 7.5.1 · `964bf9c0576b0918533f045e5fd0177106a284df` |
| Tenants | `f7c7b7e6d1bee245c89ba09f8a8ef492aceea8d6` | 8.2.4 · `81250a56cc42bff4aaf984c221b8af7479cf7085` |

| Package | Version | Archive SHA-256 |
| --- | --- | --- |
| Hexalith.EventStore.Gateway | 7.5.1 | `539940b43b7752491a71a64c27267aaa65dc5027498a5b141ca772afd8db6db8` |
| Hexalith.EventStore.Contracts | 7.5.1 | `21d38edf2fbf34cfda1dfa974d69f8caa364daec54412f7c70bb94c700ad42b4` |
| Hexalith.Tenants.Contracts | 8.2.4 | `6e8375bc0fffbcc225527affbe3af0e6fec67be135774254457703915091b2b5` |
| Hexalith.Tenants.Server | 8.2.4 | `c7cfcfe3696b36c26f0b7aa9215aba87587c113144673ded3893b3e0f8a6ddb9` |
| Hexalith.EventStore.Gateway (comparison only) | 7.6.0 | `658716889979fd300932c522a44c19431e1cd63dfc5611198ccc2c1a6bef5e87` |
| Hexalith.Tenants.Contracts (comparison only) | 8.2.5 | `8baec332d41c3d1744ffb60c6c7fe31946b1259d7c62b26a90f686edf95b0540` |

All eight locked EventStore and three locked Tenants archives matched their SHA-512 entries, nuspec IDs, versions, repository commits and local release tags. The tag and gitlink manifests match the Platform snapshots byte for byte. Their SHA-256 digests are `3ab802e96e18a7fa1160f4d7a2c6a13953e02eecad6c913f8c058881f069780a` (EventStore) and `16eb566f21800e1be434afaac6dd48fd70ce6052b43f8a0b276bb6ea69d66746` (Tenants).

Tenants 8.2.5 names `4d460262b5fc404652529b2c42b7802c04987197`. Its Server and Client archives were absent from the local cache. The newer [Tenants source](../../../../../references/Hexalith.Tenants/Directory.Build.props#L5) selects EventStore 7.6.0. Matching declarations do not establish equivalent runtime behavior.

[Module intake](../../../../../eng/module-intake.json#L248) ends at EventStore 6.0.0. The [Tenants 8.2.4 entry](../../../../../eng/module-intake.json#L558) records publication references. All five of its package hashes matched cached archives. Neither supplies joint lifecycle results. No intake, lock or declaration changed.

**Separate source discrepancy.** The [committed binding](../../../../../eng/current-tuple-source.json#L12) names Tenants `73415fbab10807ec814725ccbf60e0f486cff8a8`. Recomputing it from the baseline also found different Parties and Memories revisions. [Source selection](../../../../../eng/current_tuple_source.py#L54) refuses first at Parties. Reconcile under [tuple preparation](../../../../../eng/tuple-source-preparation.md) before exact-source qualification. This discrepancy is independent of the missing predicate.

## What the evidence establishes

- **EventStore.** Both EventStore releases have [tenant and RBAC checks](../../../../../references/Hexalith.EventStore/src/Hexalith.EventStore/Pipeline/AuthorizationBehavior.cs#L89), [exact platform permissions](../../../../../references/Hexalith.EventStore/src/Hexalith.EventStore/Authorization/LegacyTenantStorageScopeAdapter.cs#L33), [verified workload and actor metadata](../../../../../references/Hexalith.EventStore/src/Hexalith.EventStore.Contracts/Commands/EventStoreGatewayVerifiedOrigin.cs) and [original query context](../../../../../references/Hexalith.EventStore/src/Hexalith.EventStore.Contracts/Queries/OriginatingQueryContext.cs#L35). None establishes a match to a tenant’s attested creation or current synthetic grant. The 7.6.0 [restricted human gateway](../../../../../references/Hexalith.EventStore/src/Hexalith.EventStore/Authorization/RestrictedHumanGateway.cs#L18) covers dedicated human UI enrollment. [Owner Story 5.10](../../../../../references/Hexalith.EventStore/_bmad-output/initiative-eventstore/tickets/epic-tenants-and-administrators-are-protected-by-fail-closed-boundaries/tickets/story-reserved-system-tenant-provisioning-guard-result.md#verification--ac-proof) proves reserved-ID refusals and bootstrap behavior. Neither qualifies this lifecycle.
- **Tenants.** [The declaration](../../../../../src/Hexalith.Platform.Composition/Declarations/tenants.json#L537) lists `tenant-management` on `tenant-api` with `create-tenant` → `get-tenant`. No cleanup operation is mapped. [CreateTenant](../../../../../references/Hexalith.Tenants/src/Hexalith.Tenants.Contracts/Commands/CreateTenant.cs#L15) has no exclusion marker. Its [catalog](../../../../../references/Hexalith.Tenants/src/Hexalith.Tenants.Contracts/Routing/TenantCatalogDeclarations.cs#L72) requires `platform:tenants` and `tenants:create`. [Both create handlers](../../../../../references/Hexalith.Tenants/src/Hexalith.Tenants.Server/Aggregates/TenantAggregate.cs#L49) require verified global administration. [Read authorization](../../../../../references/Hexalith.Tenants/src/Hexalith.Tenants/Queries/Handlers/TenantQueryHandlerBase.cs#L567) requires a concrete member role or current global administration.
- **Fixed tenant.** The [operator task](../../../../../references/Hexalith.Tenants/docs/synthetic-tenant-task.md) creates the environment tenant idempotently. [TenantState](../../../../../references/Hexalith.Tenants/src/Hexalith.Tenants.Server/Aggregates/TenantState.cs#L19) retains the first `IsSynthetic` marker and [administrator lists](../../../../../references/Hexalith.Tenants/src/Hexalith.Tenants/Queries/Handlers/ListTenantsQueryHandler.cs#L70) filter it. [3.5](../../epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-provide-the-synthetic-tenant-in-local-and-ci-environments-plan.md#implementation-notes) used a fake gateway for task tests. The [claim contract](../../../deferred-work.md#L3206) remains EventStore’s responsibility. Never reuse operator authority for a check.
- **Platform.** [Staging preparation](../../../../../src/Hexalith.Platform.Composition/PlatformStagingRealm.cs#L62) sets `platform.stagingTenantLifecycle` to `"true"` and maps `eventstore:synthetic` to `"true"` plus one tenant per synthetic client. The [shared v1 claim list](../../../../../src/Hexalith.Platform.Composition/Declarations/realm-contract.v1.json#L4) omits this flag. [4.19](story-generate-the-staging-realm-and-register-staging-clients-result.md) showed disposable client claims and [4.35](story-create-a-closed-staging-realm-on-shared-keycloak-result.md) rehearsed closed registration. Neither exercised this predicate.

## Conditions for intake

Match the exact owner release commits and archive digests above or re-establish them for a new release. Compare expected and loaded identities, config, declarations, run and qualification artifact digests against both owners’ receipts. Refuse missing evidence, mixed revisions and changed bytes. Record the accepted identities, evidence links and Tenants approval here only after matching the [joint cases](../evidence-requests-s436-eventstore-and-tenants.draft.md#common-evidence-for-both-replies). Re-review changed declarations or flow mappings under the [staging evidence policy](../../../../../docs/contracts/staging-evidence-policy-v1.md#L216).

[AD-6](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#L135) and [synthetic identities](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#L263) require the predicate before hosted enrollment. [Sequencing](../../../sequencing.md#L147) separately requires EventStore’s live admin-event projection before the first asynchronous cross-module step. Keep unsupported chains blocked. Require a declared staleness bound, current original-actor checks, refusal on missing, stale or revoked state and denial after restore until rebuilt. A formerly valid chain must fail after synthetic group removal.

### 4.37 Publication checks

[4.37](story-clear-the-tenants-checks-for-retained-publication.md) cannot supply [4.12](../staging-sequence.md#story-419-staging-realm) with complete coverage. Preserve all [three empty mappings](../../../../../checks/reference/registry.json#L74).

| Mapping | Required decision |
| --- | --- |
| `tenant-management` | EventStore and Tenants must trace marked creation and use by A, refused cleanup by B with unchanged state, then successful cleanup by A. Tenants must approve the exact declaration and check mapping. |
| `global-administrator-management` | Tenants and the Administrator must identify authorized positive coverage. [`tenants.admin-denied`](../../../../../checks/reference/suites/tenants.json#L15) is supplementary. No administrator or cross-tenant rights for synthetic identities. |
| `tenant-read-smoke` | Tenants must identify a permitted read of the existing fixed synthetic tenant. The manifest’s `smokeSurfaces` is empty. The registry still requires this smoke. No production lifecycle writes. |

Require five validated, non-empty suites with exact check IDs, surfaces, cadences, digests and complete Builds coverage before publication. Hosted proof remains with [4.11](story-define-the-check-suite-contract-and-own-the-reference-suites-plan.md) and its trusted executor.

### 4.38 Hosted enrollment

[4.38](story-register-release-clients-and-prove-staging-realm-isolation.md) lacks an accepted gateway package and claim/configuration contract to bind to the signed 4.12 release. Withhold enrollment. Require the 4.35 closed handoff, independently verified 4.20 controls, 4.7 fenced attempt, matched realm identity, issuer, callback, tenant, declarations and registration digest. Verify empty initial groups, effective client isolation and custody. No workload activation follows. [4.19](../staging-sequence.md#story-419-staging-realm) still owes hosted verification on the accepted gateway and independent export evidence against the 4.9 bound.

## Verification & AC Proof

Locations below refer to the linked sources above. These checks cover local inventory and publication refusal. Released owner and hosted behavior remain **NOT VERIFIED**. See the [separate local results](../local-owner-evidence-s436.md) for the uncommitted changes.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R33 — Owner delivery | `provenance.json:2`, `owner-packages.lock.json:40` | Local archive and source checks below | 11/11 locked identities matched. No owner claim contract, configuration binding or exact lifecycle qualification found. |
| R15 — Ordinary admission | `AuthorizationBehavior.cs:89`, `realm-contract.v1.json:269` | Inspect grants and group declarations | Human and fixed-tenant synthetic group enforcement NOT VERIFIED. |
| R15 — Creation | `tenants.json:553`, `TenantAggregate.cs:49` | Compare tag and gitlink handlers | No authorized marked run creation trace. NOT VERIFIED. |
| R15 — Continuity | `EventStoreGatewayVerifiedOrigin.cs:4`, `OriginatingQueryContext.cs:35` | Review original identity and creation state | Same-actor use, cleanup and asynchronous projection NOT VERIFIED. |
| R16 — Denials | `TenantState.cs:24`, `registry.json:76` | Compare retained results with joint cases | No matching refusal and state readback for other actor, other tenant, missing grant or proof, flag/marker alone, marker change, undeclared flow, disabled clause or replay after removal. NOT VERIFIED. |
| R3 — Production | `PlatformStagingRealm.cs:62` | Review 4.19 and 4.35 receipts | Production validator rejection and production-profile gateway denial NOT VERIFIED. |
| R33 — Intake | `module-intake.json:248`, `:558` | Compare 7.5.1 with 7.6.0 and tag commits | Distinct digests and commits. No qualification transferred. No intake. |
| C1 | `tenants.json:538` | Review task and changed paths | No change to owner code during the original inventory. The later owner edits leave Platform pins and the operator task unchanged. |
| C2 | [4.11 receipt](../../../../implementation-artifacts/evidence/4-11/verification-final.json#L40) | Builds `check-suite coverage` | Reproduced exit 6, `HXS006`. No publication or hosted credit. |
| C3 | `PlatformStagingRealm.cs:95` | Review disposable scope and grants | No live access or elevation. Hosted isolation NOT VERIFIED. |

## Local checks

- Used `git ls-tree`, `git rev-parse`, `git show` and `git diff` on the baseline, direct owners and local tags. Compared each cached archive with Python `zipfile`, nuspec XML and Base64 SHA-512 over the original bytes. Searched EventStore source and DLL strings (UTF-8 and UTF-16LE) for `eventstore:synthetic`, `platform.stagingTenantLifecycle`, `hexalith-synthetic-admission` and `AdmissionProjection`. No matches in the reviewed source or the eight EventStore packages at each version. Both Gateway DLLs contain `eventstore:verified-actor` and `OriginalActorId`. Only 7.6.0 contains `RestrictedHumanGateway`. Static inspection cannot certify runtime behavior.
- Ran `eng/prepare_tuple_sources.py binding --source` with the full baseline and a private output file. Compared it with the committed binding and reproduced the `current_tuple_source.read_selection` refusal above.
- Ran [reference tests](../../../../../checks/reference/README.md) with `run-with-temp python3 -B -m unittest discover -s checks/reference -p 'test_*.py'` and again with `-O`. Both passed 27/27. Ran cached `Hexalith.Builds.Evidence.Cli` 6.23.2 `check-suite package` and `validate` for Parties, EventStore, Tenants, Memories and McpCli under `run-with-temp`. All five validated. Coverage with `checks/reference/registry.json` refused as expected. The [historical run](../../../../implementation-artifacts/evidence/4-11/reference-package-validation-final.json) has the same refusal. Its package digests do not identify today's bytes.

## Review

The original independent medium two-pass review covered all four documents, both owners’ source and package identities, existing receipts, registry coverage and the downstream gates. No findings or rejected items. The missing owner and hosted evidence remains open.
