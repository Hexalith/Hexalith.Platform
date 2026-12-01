---
title: 'Enroll Nine Agents Audit Queries for EventStore Caller-Authority Binding (EXT-HOST-1)'
type: 'feature'
created: '2026-12-01'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
baseline_commit: '8dcd94f243f79049b9f5dafa930cde975f082db9'
context:
  - '{project-root}/docs/ext-host-1-agents-composition.md'
  - '{project-root}/../agents/_bmad-output/implementation-artifacts/spec-5-4-prove-trusted-principal-tenant-party-and-approver-readiness.md'
  - '{project-root}/../agents/_bmad-output/planning-artifacts/external-dependency-register.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `AgentsHostComposition` registers domain `agent-interaction` on the EventStore gateway without enrolling the nine Agents audit queries in `Authentication:QueryAuthority:RequiredQueries:agent-interaction` or wiring EventStore workload assertion settings on `eventstore` and `agents`, so forwarded audit queries lack the `eventstore:bound-query-authority-v1` caller binding required by `Hexalith.Platform.Agents.Host`.

**Approach:** Reuse Platform's existing EventStore gateway enrollment and workload assertion configuration keys in `AgentsHostComposition` for all nine `agent-interaction` audit queries from `../agents/src/Hexalith.Agents.Contracts`, prove direct and delegated caller binding plus pre-read denials through the real EventStore gateway and `Hexalith.Platform.Agents.Host` `/query` route, and record results in the EXT-HOST-1 handoff while keeping live qualification gated.

## Boundaries & Constraints

**Always:**
- Enroll domain `agent-interaction` and the exact nine `QueryType` constants: `get-agent-audit-availability`, `get-agent-generation-evidence`, `get-agent-interaction-context-evidence`, `get-agent-interaction-gate-evidence`, `get-agent-interaction-status`, `get-agent-posting-evidence`, `get-agent-proposal-approval-evidence`, `get-agent-proposal-edit-evidence`, `get-agent-proposal-regeneration-evidence`.
- Reuse Platform's existing EventStore keys: `Authentication__QueryAuthority__RequiredQueries__agent-interaction__0..8`, `Authentication__QueryAuthority__GatewayWorkloadId`, `Authentication__DaprInternal__Audience`, `Authentication__Workload__Audience`, `Authentication__Workload__AllowedCallers__0`, `Authentication__WorkloadIssuer__*`, `EventStore__DomainService__AppId`.
- Keep live EXT-HOST-1 qualification fail-closed (`dependencyAvailable: false`) pending accepted target, profile, trust anchors, and installed owner inputs; record exact repo revisions (noting uncommitted `../agents` state if present) in the handoff.
- Keep `Hexalith.Platform.EventStoreHost.csproj` unchanged (raw bytes/LF) and keep `eng/tuple-ci-current-suites.json` + `eng/run_tuple_ci.py` in sync if tracked test counts change.

**Never:**
- Add domain behavior, custom authority protocols, fake credentials/trust anchors, or edits outside `Hexalith.Platform` (`../agents`, `eng/module-intake.json`, `Hexalith.Platform.slnx`).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Composition wiring | `AgentsHostComposition` (Dev & accepted-launch) | `eventstore` gets all 9 `RequiredQueries` + workload issuer config; `agents` gets `AppId`, `Audience=agents`, `AllowedCallers__0=eventstore`, `GatewayWorkloadId=eventstore` | Invalid/missing profile refuses with zero resources |
| Direct caller (all 9) | Authenticated human -> `POST /api/v1/queries` + RS256 `WorkloadBindingAuthority` (`allowQueryAuthorityDigest=true`) -> `POST /query` | Gateway binds `authenticated-caller` + digest; `DomainQueryDispatcher` verifies; Agents binds exact tenant & subject before audit authority/state read (and fallback `ITenantAccessReader` path) | N/A |
| Delegated caller (all 9) | Enrolled owner workload (`BoundOwnerQueryProof` + verified `OriginatingQuery`/`OriginatingAssertion`) -> `POST /api/v1/queries/owner-authority/workload` -> `POST /query` | Gateway emits `delegated-owner-query` w/ `OriginatingContext` + bound assertion; Agents binds originating tenant & subject and reads audit state | Untrusted caller or mismatched `PrincipalId` -> `403`, zero Agents calls |
| Missing binding | Unenrolled gateway forwards unbound assertion to `POST /query` | `HttpAgentAdministrationContextProvider.GetQueryContext()` rejects raw workload principal | `NotAuthorized`; zero authority, tenant-access, or state reads |
| Workload-only / non-human origins | Direct `/query` w/ workload assertion only, `bound-owner-query`, or `delegated-owner-query` w/ null `OriginatingContext` | Rejected before authority lookup | `NotAuthorized`; zero authority, tenant-access, or state reads |
| Tenant / subject / digest mismatch | Foreign-tenant gateway caller (`403`), foreign `PrincipalId` delegated caller (`403`), or tampered wire `TenantId`/`UserId`/`OriginalActorId`/`QueryType`/`AggregateId` | Rejected at gateway or `DomainQueryDispatcher` (`safe-denial`) before Agents handler | Zero authority, tenant-access, or state reads |
| Binding-refused grant | `WorkloadBindingAuthority` grant lacks `allowQueryAuthorityDigest` or mismatches domain/tenant | Gateway fails to issue bound assertion; `/query` rejects unauthenticated call | `401`/`403`; zero Agents handler/authority/state reads |

</frozen-after-approval>

## Code Map

- `src/Hexalith.Platform.Composition/AgentsHostComposition.cs:48-55,278-305,498-551` -- Expose `AuditQueryDomain`, `EnrolledAuditQueryTypes`, and wire enrollment + workload assertion config in `Configure<T>` (mirroring `PlatformRoutingCatalogBootstrap.cs:82-99`, `PlatformLocalRealm.cs:675-755`).
- `src/Hexalith.Platform.Agents.Host/PlatformAgentsHostComposition.cs:65-77,251-260,346,451-452` -- Already registers all 9 `IDomainQueryHandler`s, `EventStoreWorkload` auth, `/query` (`DomainQueryDispatcher`), `HttpAgentAdministrationContextProvider`, and `PlatformAgentInteractionAuditAuthority`.
- `src/Hexalith.Platform.EventStoreHost/Program.cs` -- Real gateway entry point (`platformseed::Program`) reusable via `WebApplicationFactory` (`GatewaySeedSubscriptionTests.cs:50,104`).
- `tests/Hexalith.Platform.Composition.Tests/AgentsComposedHostWiringTests.cs:110-136` -- Assert enrolled queries and workload config; sync `eng/tuple-ci-current-suites.json:24-26` & `eng/run_tuple_ci.py:21` if count changes.
- `tests/Hexalith.Platform.Agents.Host.Tests/` -- Add `AgentsAuditQueryCallerAuthorityTests.cs` referencing `Composition`, `EventStoreHost` (`platformseed`), `Mvc.Testing`, and EventStore `DomainService`/`Server`/`ServiceDefaults`.
- `eng/ext-host-1/verify_full.py:35-68` -- Include new caller-authority qualification test(s) in `AGENTS_HOST_FILTER` / `AGENTS_HOST_CELLS`.
- `docs/ext-host-1-agents-composition.md` & `docs/implementation/ext-host-1-audit-query-caller-authority-2026-12-01.md` -- EXT-HOST-1 handoff and results.

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Composition/AgentsHostComposition.cs` -- Expose `AuditQueryDomain`, `EnrolledAuditQueryTypes` (9 queries), and wire gateway enrollment + workload assertion keys on `eventstore` and `agents` in `Configure<T>` -- reuses Platform's existing EventStore keys across Dev and accepted-launch topologies.
- [x] `tests/Hexalith.Platform.Composition.Tests/AgentsComposedHostWiringTests.cs`, `eng/tuple-ci-current-suites.json`, `eng/run_tuple_ci.py` -- Assert all 9 `RequiredQueries` keys and workload config; sync `tuple-ci` counts if adding a test -- locks enrollment into CI.
- [x] `tests/Hexalith.Platform.Agents.Host.Tests/{Hexalith.Platform.Agents.Host.Tests.csproj,AgentsAuditQueryCallerAuthorityTests.cs}` -- Verify contract parity with `Hexalith.Agents.Contracts` and test all I/O matrix scenarios through `WebApplicationFactory<platformseed::Program>` -> `Hexalith.Platform.Agents.Host` `/query` with RS256 `WorkloadBindingAuthority` + `BoundOwnerQueryProof` -- proves end-to-end binding and pre-read denials.
- [x] `eng/ext-host-1/verify_full.py` -- Include audit query caller-authority qualification test(s) in `AGENTS_HOST_FILTER` / `AGENTS_HOST_CELLS` -- extends `--mode Full` component qualification while keeping live qualification fail-closed.
- [x] `docs/implementation/ext-host-1-audit-query-caller-authority-2026-12-01.md` & `docs/ext-host-1-agents-composition.md` -- Record test results, exact revisions, and unchanged live gates -- updates EXT-HOST-1 handoff.

**Acceptance Criteria:**
- Given `AgentsHostComposition` composes Agents, when environments evaluate, then `eventstore` and `agents` carry the nine enrolled `agent-interaction` queries and standard EventStore workload assertion keys with no fake credentials or relaxed profile refusal.
- Given affected Platform test suites, `verify_full.py` unit tests, `tuple-ci` audit, and pin checks run, when results are recorded in the EXT-HOST-1 handoff, then every suite passes with zero skips and live qualification remains fail-closed (`dependencyAvailable: false`).

## Implementation Notes

- Enrolled `agent-interaction` and all nine audit query types (`AgentsHostComposition.AuditQueryDomain`, `EnrolledAuditQueryTypes`) plus Platform's existing EventStore workload assertion keys on `eventstore` and `agents` in `AgentsHostComposition.Configure<T>`.
- Removed duplicate `/alive` and `/ready` `MapHealthChecks` calls from `PlatformAgentsHostComposition.UsePlatformAgentsHost` (already mapped with `.AllowAnonymous()` by `UseEventStoreDomainService()` -> `MapDefaultEndpoints()`) and added HTTP `GET /alive` / `GET /ready` verification in `AgentsComposedHostQualificationTests`.
- Verified end-to-end RS256 `WorkloadBindingAuthority` + `BoundOwnerQueryProof` routing through real `Hexalith.Platform.EventStoreHost` (`WebApplicationFactory<platformseed::Program>`) to `Hexalith.Platform.Agents.Host` `/query` using `AgentsHostComposition`-derived configuration in both Debug (`22/22`) and Release/package (`22/22`) modes, plus `AgentsComposedHostWiringTests` (`3/3`), `AgentsHostCompositionTests` (`24/24`), `eng/ext-host-1` (`23/23`), `eng/test_tuple_*` (`22/22`), `verify-platform-pins.py`, and `run_tuple_ci.py --audit-only --suite current`.
- Recorded results and exact revisions (including uncommitted `../agents` audit caller-binding state on top of `a0dd9075568f4cdedf78d7b3e1ccf2f85f230742`) in [ext-host-1-audit-query-caller-authority-2026-12-01.md](../../docs/implementation/ext-host-1-audit-query-caller-authority-2026-12-01.md) and [ext-host-1-agents-composition.md](../../docs/ext-host-1-agents-composition.md); live EXT-HOST-1 qualification remains fail-closed (`dependencyAvailable: false`).

## Spec Change Log

## Review Triage Log

| ID | Layer | Verdict | Route | Evidence |
|---|---|---|---|---|
| VG-1 | verification-gap | high | patch | Pre-verified gap: `UsePlatformAgentsHost` `/alive` and `/ready` endpoints are never hit over HTTP in `AgentsComposedHostQualificationTests` or `AgentsAuditQueryCallerAuthorityTests`, hiding runtime route ambiguity. |
| VG-2 | verification-gap | medium | patch | Pre-verified gap: `eng/ext-host-1/test_verify_full.py` does not assert `--filter-class *AgentsAuditQueryCallerAuthorityTests*` or pin the 6 new audit-query cell names in `AGENTS_HOST_CELLS`. |
| VG-O1 | verification-gap | high | patch | Verified in `EventStoreDomainServiceExtensions.cs:308` and `ServiceDefaults/Extensions.cs:219-221`: `UseEventStoreDomainService()` already maps `/health`, `/alive`, and `/ready` with `.AllowAnonymous()`, so `PlatformAgentsHostComposition.cs:256-257` creates duplicate routes causing `AmbiguousMatchException` (HTTP 500) on `GET /alive` and `GET /ready`. |
| ECH-1 | edge-case-hunter | medium | patch | Verified: `ProtectionInstallationScope` mutates process-wide `EventStore__PayloadProtection__*` env vars while `AgentsAuditQueryCallerAuthorityTests` lacks `[Collection]` serialization against parallel test classes. |
| ECH-2 | edge-case-hunter | medium | patch | Verified: `EndToEndAuditHarness.StartAsync` has no `try/catch` cleanup if host startup throws after allocating RSA keys, temp dir, started `agentsHost`, or `ProtectionInstallationScope`. |
| ECH-3 | edge-case-hunter | medium | patch | Verified: `EndToEndAuditHarness.DisposeAsync` disposes `_gatewayFactory`/`_agentsHost` without `try/finally`, so a disposal exception skips `_protection.Dispose()` and leaks env vars/temp dir. |
| ECH-4 | edge-case-hunter | low | patch | Verified: `DaprToAgentsForwardingHandler` manually calls `agentsResponse.Dispose()` at end of method instead of `using`, leaking on exception/cancellation. |
| ECH-5 | edge-case-hunter | low | patch | Verified against `WorkloadAssertionIssuerOptions.cs:99`: `GetOperationScope` replaces every `:` with `.`, while `ParseUnboundDetailsFromScope` only replaces the first `.`. |
| ECH-6 | edge-case-hunter | low | reject | Unlikely in test helper (`JwtWorkloadAssertionIssuer` always constructs non-null URI/content); rejected under low-severity guard-complexity rule. |
| BH-1 | blind-hunter | false | reject | Disproved: `PlatformRoutingCatalogBootstrap.cs:64` and `PlatformLocalRealm.cs:676` both emit `Authentication__Workload__Audience=eventstore` alongside `Authentication__DaprInternal__Audience=eventstore`; keeping it aligns with Platform's existing keys with zero runtime harm. |
| BH-2 | blind-hunter | medium | patch | Verified (shared root cause with ECH-1/ECH-2/ECH-3, plus overlapping `await using` harnesses in two tests clobbering `Environment` vars). |
| BH-3 | blind-hunter | medium | patch | Verified: `EndToEndAuditHarness.StartAsync` hand-types the gateway/agents config keys instead of consuming the environment output produced by `AgentsHostComposition`, risking silent key drift. |
| BH-4 | blind-hunter | medium | patch | Verified: fallback `ITenantAccessReader` test omits asserting that the 5 non-operational evidence queries deny with zero reads, and no test covers `IPlatformAuditAuthorizationBackend` returning `null` before state reads. |
| BH-5 | blind-hunter | medium | patch | Verified: `mismatchedPrincipal` is duplicated verbatim across two tests, while legacy `BoundOwnerQueryRequest` (`OriginatingQuery=null`, `OriginatingAssertion=null`) and tampered `OriginatingAssertion` through `/api/v1/queries/owner-authority/workload` are untested. |
| BH-6 | blind-hunter | medium | patch | Verified: wire-tamper loop omits `CallerAuthority=null` (testing `DigestClaim`-present guard in `DomainQueryDispatcher.cs:47`) and `CallerAuthority`/delegated mutations, and asserts only `StatusCode.ShouldNotBe(OK)` instead of expected refusal status codes. |
| BH-7 | blind-hunter | high | patch | Part 1 verified (shared root cause with VG-1/VG-O1 on `PlatformAgentsHostComposition`). Part 2 (`UiHost` `/alive`/`/ready`) disproved: `PlatformAgentsUiHostComposition` uses no `EventStoreHttpHostSecurityStartupValidator` or auth `FallbackPolicy`. |
| BH-8 | blind-hunter | medium | patch | Verified: `AclEnrolledAuditQueriesMatchContractsAndRegisteredHostHandlers` filters by `.OfType<AgentInteractionAuditQueryHandlerBase>()` before checking count/parity, which would miss a non-derived `agent-interaction` `IDomainQueryHandler`. |
| BH-9 | blind-hunter | low | patch | Verified: workload-only and non-human origin denial loops only test `get-agent-interaction-status` instead of all 9 enrolled audit query types. |
| BH-10 | blind-hunter | low | patch | Verified (same root cause as ECH-5: multi-colon operation parsing in `ParseUnboundDetailsFromScope`). |
| BH-11 | blind-hunter | low | patch | Verified: positional `services[i - 2]` removal is brittle, `_ownerProofPublicKeyBase64` is unused, and `agentsResponse` should use `using` (same as ECH-4). |
| BH-12 | blind-hunter | low | patch | Part 1 verified: `AgentsComposedHostWiringTests` can assert the other 5 resources lack audit query / agents workload keys and no fake `TokenEndpoint`/`Authority`/`BoundOwnerQuery` are emitted. Part 2 (Production domain registrations) disproved: Production accepted-launch intentionally delegates routing/registrations to the accepted profile/catalog. |
| BH-13 | blind-hunter | medium | patch | Part 1 verified (same root cause as VG-2 in `test_verify_full.py`). Part 2 verified: `Hexalith.Platform.Agents.Host.Tests.csproj` added Release `<PackageReference>` edges that must be built and tested in Release/package mode and recorded in the handoff. |

## Verification

**Commands:**
- `dotnet test --project tests/Hexalith.Platform.Agents.Host.Tests/Hexalith.Platform.Agents.Host.Tests.csproj` -- expected: 0 failures/skips
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-class "Hexalith.Platform.Composition.Tests.AgentsComposedHostWiringTests"` -- expected: 0 failures/skips
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-class "Hexalith.Platform.Composition.Tests.AgentsHostCompositionTests"` -- expected: 0 failures/skips
- `python3 -B -m unittest discover -s eng/ext-host-1 -p 'test_*.py' -v` -- expected: all pass
- `python3 eng/run_tuple_ci.py --audit-only --suite current --evidence /tmp/ext-host-1-audit-query-tuple-ci` -- expected: exit 0
- `python3 eng/verify-platform-pins.py` -- expected: exit 0
