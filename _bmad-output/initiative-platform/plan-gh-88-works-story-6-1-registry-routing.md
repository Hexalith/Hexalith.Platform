---
title: 'Qualify Works Story 6.1 Registry routing against EventStore candidate'
type: feature
ticket: ''
created: '2026-12-17'
status: built
baseline_revision: 'a55ecf0fe663bec6e0209158b8fef3db6847171c'
route: full
route_source: pinned
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 1
context:
  - docs/works-host-parity.md
  - docs/contracts/candidate-and-attachment-policy-v1.md
  - docs/contracts/realm-contract-v1.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Platform's Works preview (`WorksPreviewModel`) wires only `work` (`work.events` -> `/work/events`), lacking `work-tree/registry` routing, `work-tree.events` -> `/work-tree/events` delivery and broker scopes, trusted-effect purpose rules, Registry evidence/retention/audit/proof wiring, and per-tenant depth/quota policy required by Works Story 6.1 (issue #88).

**Approach:** Wire `work-tree/registry` routing, `/work-tree/events` pub/sub and ACLs, all 10 trusted Works/Registry purposes, `Platform:Works:WorkTree` per-tenant depth/quota policy, and production-profile bindings in Platform. Qualify live end-to-end on Dapr 1.19.3 + Redis against EventStore `3e30a833d585ff4e54e6a8c163b3e813679e6e9a` (`7.2.0-works61.g3e30a833d585`), keep committed lockfiles on published `7.1.0` for green Platform CI, and add `.github/workflows/works-registry-qualification.yml` gated on official EventStore `v7.2.0+` provenance.

**Success Signal:** Unit/policy tests, tuple CI audit, and live Dapr 1.19.3 + Redis qualification pass with zero skips, emitting `gate/platform-recovery.xml`, effective routing/tenant policy, and persisted Registry/subscriber/denial/isolation/quota evidence; hosted workflow enforces official `v7.2.0+` provenance.

**Decisions:**
- **D1 (Producer & hosted lane):** Qualify locally against `7.2.0-works61.g3e30a833d585` (`3e30a833d585ff4e54e6a8c163b3e813679e6e9a`), keep committed `eng/owner-packages.lock.json` on `7.1.0`, and add `.github/workflows/works-registry-qualification.yml` for official `v7.2.0+` hosted runs.
- **D2 (Trusted purposes):** Compose 5 existing recovery rules (`works.date-resume`, `works.expiry`, `works.cascade-cancel`, `works.cascade-expire`, `works.child-completion-resume`), `works.registry-child-create` (`work`/`CreateWorkItem`), and 4 closed AD-21 legs (`works.registry-reserve` -> `work-tree`/`ReserveWorkTreeEdge`, `works.registry-authorize` -> `work-tree`/`AuthorizeChildCreation`, `works.registry-attach` -> `work-tree`/`AttachWorkTreeEdge`, `works.registry-bookkeeping` -> `work`/`SpawnChild`).
- **D3 (Depth & quota):** Define `Platform:Works:WorkTree` (`DefaultMaxDepth = 32`, required positive per-tenant `TopologyQuota`), project to `Works__WorkTree__*`, fail closed before `EdgeReserved`, and require `workTreeMaxDepth` + `workTreeTenantQuotaPolicy` in `WorksProductionProfile` and its JSON schema.
- **D4 (Adapter & subscriber):** Wire `IRegistryChildCreationEvidenceAdapter`, intent adapter, retention (`ActorTrustedEffectSourceFloorProvider`, `ActorTrustedEffectJointRetentionPolicy`, `AddEventStoreTrustedEffectRetention()`), audit sink, and gateway HMAC proof keys, and run live qualification via a contract-faithful synthetic `work-tree/registry` + `/work-tree/events` fixture in `tests/Hexalith.Platform.Works.Tests/` with zero edits to `/home/administrator/projects/hexalith/works`.

## Boundaries & Constraints

**Always:**
- Keep Platform thin/infrastructure-agnostic (routing, scopes, workload/purpose/tenant policy only).
- Keep deny-by-default mTLS ACLs, explicit non-wildcard broker scopes, and production preview refusal.
- Preserve all staged changes in `/home/administrator/projects/hexalith/works`.
- Never hand-edit lockfiles, `Declarations/*.json`, `provenance.json`, `current-tuple-source.json`, or `Hexalith.Platform.EventStoreHost.csproj`; preserve closed `.csproj` inventory and `tuple-ci` suite totals.
- Never represent local/candidate `7.2.0-works61` evidence as official hosted candidate acceptance.

**Never:**
- Do not modify `/home/administrator/projects/hexalith/works`, add a `.csproj`, weaken `WorksDaprPolicyTests`/`WorksProductionProfile`/`verify_sdk_gates.py`, or bypass Platform-composed routing/scopes/policies in live tests.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| GH88-01 | Registry command & delivery | `work-tree/registry` command via Platform topology | Persisted on `work-tree/registry`, published on `work-tree.events`, delivered to `/work-tree/events` | Unlisted pub/sub denied by broker scopes |
| GH88-02 | Authorized child Create | `works.registry.v1`, `ChildCreateAuthorized` seq + msgId, target `work/<child>`, ordinal `0`, purpose `works.registry-child-create`, adapter + codecs + retention/audit/HMAC | Executes once with durable receipt; replays exact outcome after attach | Missing adapter/unreadable history -> `503`; 6-field mismatch -> `Denied` receipt, zero child append |
| GH88-03 | Wrong workload/purpose/tenant | Disallowed workload, wrong purpose, or cross-tenant claim | Denied before domain dispatch; audited denial | `401`/`403`; zero target mutation |
| GH88-04 | Equal child ID isolation | Two tenants target the same child ID | Isolated `work-tree/registry` and `work/<child>` streams | Cross-tenant reference fails closed |
| GH88-05 | Depth & quota guard | Depth > tenant `MaxDepth` (default 32), missing quota, or exhausted quota | Refused before Registry append | Zero `EdgeReserved` events persisted |
| GH88-06 | CI & production profile | Locked `7.1.0` builds + `WorksProductionProfile` | Work-tree bindings enforced; closed inventory/locks/counts intact | Drift or non-official producer fails fast |

</frozen-after-approval>

## Code Map

- `DaprComponents/works/subscription.work-tree.events.yaml` -- Declarative `work-tree.events` -> `/work-tree/events` (`deadLetterTopic: deadletter.work-tree.events`, `scopes: [works]`).
- `DaprComponents/pubsub.yaml` & `accesscontrol.works.yaml` -- Explicit `work-tree` publish/subscribe/DLQ scopes and `eventstore-operations` `POST /work-tree/events` replay grant.
- `src/Hexalith.Platform.Works.Runtime/{WorksWorkTreePolicy,WorksTrustedEffectPolicy}.cs` -- Per-tenant depth/quota evaluator (`DefaultMaxDepth = 32`, required positive `TopologyQuota`, rejecting `__` and `:` in `TenantId` so env projection round-trips losslessly) and 10 closed trusted-effect rules.
- `src/Hexalith.Platform.Composition/{WorksPreviewModel,PlatformLocalRealm,WorksProductionProfile}.cs`, `config/works-production-profile.schema.json`, & `docs/contracts/realm-contract-v1.md` -- Compose `wildcard_work-tree_v1` (hyphenated per EventStore `DomainServiceResolver.CreateSanitizedWildcardKey`), `work-tree.events`, trusted rules, `Works__WorkTree__*`, `work-tree` Keycloak bound domain (L646-651) + realm contract doc, and production profile work-tree fields (`workTreeMaxDepth` integer `1..2147483647` matching validator + schema).
- `tests/Hexalith.Platform.Composition.Tests/{PlatformAmbientDaprPreflightTests,PlatformRunIsolationReviewTests}.cs` -- Add `works/subscription.work-tree.events.yaml` to Dapr component lists (keep test counts unchanged).
- `tests/Hexalith.Platform.Works.Tests/` -- Update model/Dapr/profile tests, add `WorksWorkTreePolicyTests.cs`, and add conditional (`HexalithWorksRegistryQualification=true`) live Dapr+Redis+EventStore `7.2.0+` Registry qualification tests.
- `eng/verify_works_registry.py`, `eng/test_verify_works_registry.py`, `.github/workflows/works-registry-qualification.yml`, `docs/works-host-parity.md` -- Official-provenance verifier/runner (with explicit non-qualifying `--development-feed` for local dev), hosted workflow, and parity docs.

## Tasks & Acceptance

**Execution:**
- [x] `DaprComponents/{works/subscription.work-tree.events.yaml,pubsub.yaml,accesscontrol.works.yaml}` -- Add `work-tree.events` -> `/work-tree/events` subscription, explicit broker scopes, and replay ACL -- Establishes broker and subscriber boundaries.
- [x] `src/Hexalith.Platform.Works.Runtime/{WorksWorkTreePolicy,WorksTrustedEffectPolicy}.cs` -- Implement per-tenant depth/quota policy (forbidding `__` and `:` in `TenantId`) and 10 closed trusted-effect rules -- Single source of truth reused by composition, runtime, and tests.
- [x] `src/Hexalith.Platform.Composition/{WorksPreviewModel,PlatformLocalRealm,WorksProductionProfile}.cs`, `config/works-production-profile.schema.json`, `docs/contracts/realm-contract-v1.md` -- Wire `wildcard_work-tree_v1` (exact hyphenated EventStore key), `work-tree.events`, trusted rules, `Works__WorkTree__*`, Keycloak `work-tree` domain binding + contract doc, and production work-tree requirements (`workTreeMaxDepth` `minimum: 1`, `maximum: 2147483647`) -- Composes complete Story 6.1 topology and policy.
- [x] `tests/Hexalith.Platform.Composition.Tests/` & `tests/Hexalith.Platform.Works.Tests/` -- Update fixture component lists and add unit tests for all I/O matrix policy, ACL, realm, depth/quota (including `__`/`:` tenant rejection), and validator-vs-schema `workTreeMaxDepth` agreement -- Locks regressions while keeping `tuple-ci` counts exact.
- [x] `tests/Hexalith.Platform.Works.Tests/{Hexalith.Platform.Works.Tests.csproj,WorksRegistryLiveQualificationTests.cs}` -- Add conditional (`HexalithWorksRegistryQualification=true`) live Dapr 1.19.3 + Redis + EventStore `7.2.0+` suite using real `IDomainServiceResolver.ResolveAsync` (never scanning `.Values`), real Platform `accesscontrol.yaml` / `accesscontrol.works.yaml` policies via Dapr sidecar invocation, and verifying Registry persistence, `/work-tree/events` delivery, `works.registry-child-create` (`IRegistryChildCreationEvidenceAdapter` + intent adapter + retention/audit/HMAC), negative denials, equal child ID isolation, and depth/quota refusal -- Proves live end-to-end behavior on `7.2.0-works61.g3e30a833d585` without bypassing Platform routing/ACLs or breaking `7.1.0` CI.
- [x] `eng/{verify_works_registry.py,test_verify_works_registry.py}`, `.github/workflows/works-registry-qualification.yml`, `docs/works-host-parity.md` -- Add verifier (enforcing GitHub-hosted CI env in official mode, pinning `HexalithBuildsRoot` to `root/references/Hexalith.Builds`, verifying every restored `Hexalith.EventStore.*` package in `project.assets.json`/`packages_cache`, parsing all effective routing/policy values dynamically from caller `root`), unit tests, hosted official-provenance workflow using `eng/works_toolchain.py --github-output "$GITHUB_OUTPUT"` + `works_toolchain.qualify(...)`, and docs -- Produces `gate/platform-recovery.xml`, policy snapshot, and Registry stream evidence.

**Acceptance Criteria:**
- GH88-01: WHEN a `work-tree/registry` command runs on Platform's Works topology, it shall persist on `work-tree/registry`, publish on `work-tree.events`, and deliver to `/work-tree/events`.
- GH88-02: WHEN a valid `works.registry-child-create` (`works.registry.v1`, ordinal `0`) effect runs with adapter, codecs, retention, audit, and HMAC proof, child creation shall commit once and replay its durable receipt.
- GH88-03: WHEN workload, purpose, or tenant is wrong, admission shall deny before dispatch with zero target mutation.
- GH88-04: WHEN two tenants target the same child ID, their Registry and child streams shall stay isolated.
- GH88-05: WHEN depth exceeds tenant `MaxDepth` (default 32) or quota is missing/exhausted, admission shall refuse before `EdgeReserved`.
- GH88-06: WHEN default CI builds on `7.1.0`, all inventory/pin/lock/suite checks pass; `.github/workflows/works-registry-qualification.yml` refuses non-official EventStore producers.

## Implementation Notes

- Prebuilt `Hexalith.Builds.Tooling` cleanly in `eng/verify_works_registry.py` (`BuildsToolingAssemblyPath`) so `HexalithEventStoreVersion` overrides for `7.2.0+` qualification do not trip Builds' own catalog-selection guard while keeping Platform's committed lockfiles on `7.1.0`.
- Updated `tests/Hexalith.Platform.Composition.Tests/PlatformLocalRealmTests.cs` (`eventstore:bound-domain` = `["work", "work-tree"]`) alongside `PlatformAmbientDaprPreflightTests.cs` and `PlatformRunIsolationReviewTests.cs`, preserving exact `tuple-ci` test counts.
- Local `--development-feed` verification passed 5/5 live Dapr 1.19.3 + Redis tests against EventStore `7.2.0-works61.g3e30a833d585` (`3e30a833d585ff4e54e6a8c163b3e813679e6e9a`) into `/tmp/works-registry-dev-proof`, emitting `gate/platform-recovery.xml`, `effective-routing-and-tenant-policy.json`, `registry-stream-evidence.json`, and `ledger.json` (`officialRelease: false`, `qualificationStatus: "development-feed-non-qualifying"`).
- `eng/run_tuple_ci.py --audit-only --suite current` halted at `published-artifacts` solely because the working tree has uncommitted edits (`CI requires clean recorded Platform source for published artifact preparation`); rerun after committing.
- Loop 1 re-derivation + all 7 Pass 2 review patches passed full verification: Release `Hexalith.Platform.slnx` build on locked `7.1.0` (`0` errors), `Hexalith.Platform.Works.Tests` (`238/238`, `0` skips), Python engineering/gate tests (`168/168`), `verify_sdk_gates.py` (`355/355`), `verify-platform-pins.py`, and fresh live mTLS Dapr 1.19.3 + Redis + EventStore `7.2.0-works61.g3e30a833d585` Registry proof (`/tmp/works-registry-dev-proof-final`: `5/5`, `0` skips, `officialRelease: false`).

## Plan Change Log

- **2026-12-17 (Loop 1 — Quick Review `bad_plan`):**
  - **Triggering findings:** F1 (`wildcard_work_tree_v1` vs EventStore's hyphenated `wildcard_work-tree_v1`), F2 (live fixture bypassed `IDomainServiceResolver` and Platform Dapr ACLs/sidecar invocation), F3 (workflow called nonexistent `works_toolchain.py --field`/`--qualify` flags), F4 (`verify_works_registry.py` lacked GitHub-hosted CI enforcement in official mode), F5 (`verify_works_registry.py` lacked `HexalithBuildsRoot` pinning and only verified 7 hardcoded EventStore packages), F6 (`_parse_subscription_summary` used global `ROOT` and policy snapshot hardcoded dicts), F7 (`WorksWorkTreePolicy` permitted `__`/`:` in `TenantId`), F8 (`docs/contracts/realm-contract-v1.md` omitted `work-tree`), F9 (`workTreeMaxDepth` schema lacked `maximum: 2147483647` and schema/validator parity test).
  - **Amended:** Fixed `Code Map`, `Tasks & Acceptance`, and `Design Notes` to require `wildcard_work-tree_v1`, real `IDomainServiceResolver.ResolveAsync` + Dapr sidecar invocation with Platform `accesscontrol*.yaml` policies in live tests, valid `works_toolchain.py --github-output` workflow calls, strict GitHub-hosted CI enforcement + `HexalithBuildsRoot` pinning + complete `Hexalith.EventStore.*` package provenance verification + dynamic `root`-relative policy extraction in `verify_works_registry.py`, `__`/`:` rejection in `TenantId`, `realm-contract-v1.md` update, and schema `maximum: 2147483647` + schema-vs-validator test.
  - **Known-bad states avoided:** Underscore wildcard key silently falling back to `AppId=work-tree`; test invoker hiding resolver bugs; workflow argparse crash; local run claiming official hosted qualification; sibling `../Hexalith.Builds` drift; unverified transitive EventStore packages; env-key splitting on `__`/`:` tenant IDs.
  - **KEEP instructions:** Preserve exact non-wildcard `DaprComponents/{works/subscription.work-tree.events.yaml,pubsub.yaml,accesscontrol.works.yaml}`; 10-rule `WorksTrustedEffectPolicy`; `WorksPreviewModel` + `PlatformLocalRealm` composition structure; conditional `HexalithWorksRegistryQualification=true` gating in `Hexalith.Platform.Works.Tests.csproj` (keeping `EventStoreHost.csproj` untouched and `7.1.0` builds green); all 5 live Registry test scenarios (golden vectors, `503` unreadable/missing adapter, attach+restart replay, 6-field mismatch `Denied`, `401`/`403` denials, cross-tenant child ID isolation, depth/quota zero `EdgeReserved`); and unchanged `Composition.Tests` counts.

## Review Triage Log

- **Pass 1 (`quick`) — counts: high=5, medium=3, low=1, false=0, maybe-false=0**
  - F1 (`WorksPreviewModel.cs:189-193` + mirrors): `high`, route `bad_plan` — verified in `DomainServiceResolver.cs:148-157,233-237` that `CreateSanitizedWildcardKey("work-tree", "v1")` returns `"wildcard_work-tree_v1"` (keeping hyphen); plan itself specified `wildcard_work_tree_v1`.
  - F2 (`WorksRegistryLiveQualificationTests.cs:731-740,892-908,1085,1485-1550`): `high`, route `bad_plan` — verified `LivePlatformDaprDomainServiceInvoker` scanned `.Values` instead of calling `IDomainServiceResolver.ResolveAsync` (masking F1), and sidecars omitted `accesscontrol*.yaml` / direct HTTP bypassed Dapr sidecar invocation.
  - F3 (`.github/workflows/works-registry-qualification.yml:74-75,80`): `high`, route `bad_plan` — verified `eng/works_toolchain.py:129-136` accepts only `--github-output <path>`, so `--field`/`--qualify` fail with `argparse` error.
  - F4 (`eng/verify_works_registry.py:564,588-589,720-723`): `high`, route `bad_plan` — verified official mode did not enforce `GITHUB_ACTIONS=true`, `CI=true`, `RUNNER_ENVIRONMENT=github-hosted`, `RUNNER_OS/ARCH=Linux/X64`, or record CI run metadata, allowing local runs to claim hosted qualification.
  - F5 (`eng/verify_works_registry.py:47-55,206-235,591-592,642-691`): `high`, route `bad_plan` — verified `HexalithBuildsRoot` was not pinned for `works_toolchain.qualify` or `dotnet restore`/`build` and `verify_restored_official_packages` checked only 7 IDs rather than all restored `Hexalith.EventStore.*` packages.
  - F6 (`eng/verify_works_registry.py:255-273,297-364`): `medium`, route `bad_plan` — verified `_parse_subscription_summary` called `path.relative_to(ROOT)` ignoring caller `root`, and `build_effective_routing_and_tenant_policy` emitted mostly hardcoded dicts instead of parsing source files.
  - F7 (`WorksWorkTreePolicy.cs:84,129,188`): `medium`, route `bad_plan` — verified `TenantId` allowed `__` and `:`, which fracture `Works__WorkTree__Tenants__{tenantId}__*` into nested config sections on ASP.NET Core env round-trip.
  - F8 (`docs/contracts/realm-contract-v1.md:49-50`): `low`, route `bad_plan` — verified realm contract doc still names `work` only while `PlatformLocalRealm.cs:649` now binds `["work", "work-tree"]`.
  - F9 (`WorksProductionProfileTests.cs:144-167`, `works-production-profile.schema.json:29`): `medium`, route `bad_plan` — verified tests did not evaluate the JSON schema and schema lacked `"maximum": 2147483647` to match `Int32` validation.
- **Pass 2 (`quick`) — counts: high=2, medium=4, low=1, false=0, maybe-false=0**
  - P2-1 (`eng/verify_works_registry.py:612`, `WorksRegistryLiveQualificationTests.cs:1863-1873`): `high`, route `patch` — verified `daprd_path.resolve().parents[2]` fails on shallow paths and disconnects the verified `--daprd` binary from the launched binary.
  - P2-2 (`eng/verify_works_registry.py:126-135, 642-656`): `medium`, route `patch` — verified `pinned_builds_environment` leaks ambient `Hexalith*Version` / `HexalithRedisImage*` vars into the `Hexalith.Builds.Tooling` prebuild.
  - P2-3 (`eng/verify_works_registry.py:82-123, 601-605`): `high`, route `patch` — verified `require_github_hosted_ci` admits empty run/repo/SHA metadata and official mode does not enforce clean working tree or `HEAD == GITHUB_SHA`.
  - P2-4 (`src/Hexalith.Platform.Works.Runtime/WorksWorkTreePolicy.cs:78,96,150-197,290-308`): `medium`, route `patch` — verified case-colliding tenant IDs collide on case-insensitive `IConfiguration` round-trip and unknown/nested config keys are silently ignored.
  - P2-5 (`src/Hexalith.Platform.Composition/WorksProductionProfile.cs:47-52`, `config/works-production-profile.schema.json:29`): `medium`, route `patch` — verified JSON Schema Draft 2020-12 integer accepts `32.0` and `1e2` while `JsonElement.TryGetInt32` rejects them.
  - P2-6 (`tests/Hexalith.Platform.Works.Tests/WorksRegistryLiveQualificationTests.cs:687,710,739`): `medium`, route `patch` — verified live fixture hardcodes `redis:7.4-alpine`, `daprio/sentry:1.19.3`, `daprio/dapr:1.19.3` instead of deriving them from `CompositionToolchainPins`.
  - P2-7 (`eng/verify_works_registry.py:529-552,656,691,714,738`): `low`, route `patch` — verified `_run_checked` raises before appending failed command records to `ledger["commands"]`.

## Design Notes

- Gate live Registry sources and `EventStore.Server`/`Gateway` refs in `Hexalith.Platform.Works.Tests.csproj` behind `HexalithWorksRegistryQualification=true` so `EventStoreHost.csproj` stays untouched (LF hash + `verify_sdk_gates.py`) and default `Hexalith.Platform.slnx` stays on locked `7.1.0`.
- Register EventStore `work-tree` routing under the exact key `wildcard_work-tree_v1` (hyphenated, matching `DomainServiceResolver.CreateSanitizedWildcardKey("work-tree", "v1")`) and keep all new env vars (`wildcard_work-tree_v1`, `TopicOverrides__work-tree`, `TrustedEffects__Authority__Rules__*`, `Works__WorkTree__*`) disjoint from Works' fixture keys so `WorksPlatformCompositionGuard` and `platform_composition_literals()` remain unaffected.
- In `WorksRegistryLiveQualificationTests.cs`, resolve domain services through EventStore's real `IDomainServiceResolver.ResolveAsync` (never scanning `.Values`), configure sidecars with Platform's `accesscontrol.yaml` / `accesscontrol.works.yaml` `accessControl` policies (with `NAMESPACE=default` and `nameResolution: sqlite`, plus a live negative Dapr ACL refusal on a disallowed route), and route `SubmitTrustedEffectHttpAsync` through the `works` Dapr sidecar (`/v1.0/invoke/eventstore/method/api/v1/trusted-effects`) for `works` workload calls.
- In `eng/verify_works_registry.py`, official mode requires `GITHUB_ACTIONS=true`, `CI=true`, `RUNNER_ENVIRONMENT=github-hosted`, `RUNNER_OS=Linux`, `RUNNER_ARCH=X64` (recording run/attempt/runner metadata in `ledger.json`), pins `HexalithBuildsRoot` to `<root>/references/Hexalith.Builds` for both `works_toolchain` and `dotnet` commands, verifies every restored `Hexalith.EventStore.*` package discovered in `project.assets.json` (not a fixed 7-package subset), and dynamically parses all effective routing/policy values relative to caller `root`.
- In `.github/workflows/works-registry-qualification.yml`, read Dapr pins via `python3 -B eng/works_toolchain.py --github-output "$GITHUB_OUTPUT"` and qualify `daprd` via `python3 -B -c "import pathlib, sys; sys.path.insert(0, 'eng'); import works_toolchain; works_toolchain.qualify(pathlib.Path('.'), pathlib.Path.home() / '.dapr/bin/daprd')"`.

## Verification

**Commands:**
- `dotnet test --project tests/Hexalith.Platform.Works.Tests/Hexalith.Platform.Works.Tests.csproj` -- expected: all unit/policy tests pass, 0 skips.
- `dotnet build Hexalith.Platform.slnx --configuration Release -p:UseHexalithProjectReferences=false` -- expected: clean build on locked `7.1.0`.
- `python3 -B eng/verify_works_registry.py --development-feed /home/administrator/projects/hexalith/eventstore-works-6-1-evidence/3e30a833d585/packages --eventstore-version 7.2.0-works61.g3e30a833d585 --eventstore-commit 3e30a833d585ff4e54e6a8c163b3e813679e6e9a --artifacts-path /tmp/works-registry-dev-proof` -- expected: live Dapr+Redis suite passes, writes `gate/platform-recovery.xml` and Registry evidence.
- `python3 -B eng/run_tuple_ci.py --audit-only --suite current --evidence /tmp/tuple-audit-gh88` -- expected: exit 0.
- `(cd eng && python3 -m unittest test_verify_works_registry test_verify_works_host test_works_toolchain test_verify_works_producer test_current_catalog_view test_tuple_collectors test_tuple_sdk_suites)` -- expected: all pass.
- `python3 -B tests/catalog-builder/verify_sdk_gates.py --evidence /tmp/sdk-gates-gh88.json` -- expected: exit 0.
