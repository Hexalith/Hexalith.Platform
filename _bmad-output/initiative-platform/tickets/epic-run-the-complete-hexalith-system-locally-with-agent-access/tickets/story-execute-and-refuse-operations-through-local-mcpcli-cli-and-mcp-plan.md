---
ticket: 8
status: "in-review"
type: "feature"
v6_key: "3-8-execute-and-refuse-operations-through-local-mcpcli-cli-and-m"
v6_source: "_bmad-output/implementation-artifacts/spec-3-8-execute-and-refuse-operations-through-local-mcpcli-cli-and-mcp.md"
baseline_revision: "5e513e0f8802f371b9e91489afad5a33c1304e31"
v6_record_status: "done"
title: '3.8 slice 1: Connected McpCli execution gating and actor/surface refusal'
created: '2026-12-02'
route: 'dispatch'
baseline_commit: '5e513e0f8802f371b9e91489afad5a33c1304e31'
story_key: '3-8-execute-and-refuse-operations-through-local-mcpcli-cli-and-m'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-platform/archive-v6/epic-3-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** After Story 3.7 Slice 1 (`Hexalith.McpCli` `ff5a410583095d669abed3a7e6c6741967f01bb4`), connected discovery reads `GET /api/v1/routing/catalog`, but `OperationExecutor` never checks connected metadata before submitting commands/queries, and `Hexalith.McpCli` still accepts operator actor overrides (`--actor`, `EVENTSTORE_ACTOR`, `profile.actor`) without rejecting surface overrides (`--surface`, `EVENTSTORE_SURFACE`, `profile.surface`).

**Approach:** In isolated worktree `../mcpcli-story-3-8-slice-1` branched from `Hexalith.McpCli` `origin/main` (`ff5a410583095d669abed3a7e6c6741967f01bb4`), gate execution on fresh routing-catalog metadata, refuse actor/surface overrides across flags/env/profiles, derive `PropertyRole.Actor` solely from the acquired JWT `sub` claim, and prove CLI/stdio MCP parity against a loopback gateway fixture.

**Decisions (2026-12-02, `1A + 2B + 3A`):**
- **Scope (`1A`):** Candidate worktree `../mcpcli-story-3-8-slice-1` anchored at `refs/hexalith-candidates/story-3-8-slice-1`; leave `references/*` and Platform code untouched. Slice 2 (`Hexalith.EventStore` Contracts actor check + originating-surface attestation) and Slice 3 (`Hexalith.Platform` `ui` client, surface-class/replay proofs, live 7-module run) are in `deferred-work.md`.
- **Refusal schema (`2B`):** Add `not_served`, `eligibility_denied`, and `digest_mismatch` to the existing closed §G `{ code, message }` union in `ResultDocumentSchema` and `addendum.md`, matching `read_only`, `unauthorized`, `gateway_unavailable`, and `invalid_metadata`.
- **Actor/surface & JWT `sub` (`3A`):** Refuse `--actor`, `--surface`, `EVENTSTORE_ACTOR`, `EVENTSTORE_SURFACE`, profile `actor`/`surface`, and `config set ... actor|surface` with `configuration_invalid`; remove `actor` from `ResolvedSettings`, `EnvelopeContext`, profile schema, and config output. For `PropertyRole.Actor` commands, extract JWT `sub` from `ITokenSource` via stdlib `System.Text.Json` + base64url (gateway still validates JWT signatures) to fill omitted actor fields and reject mismatched payload actors (`validation_failed`); fail closed (`unauthorized`) if missing/non-JWT.

## Boundaries & Constraints

**Always:**
- Gate every CLI (`send`/`query`) and stdio MCP (`send_command`/`run_query`) call on fresh `IGatewayCatalogMetadataClient.FetchAsync` + `ExecutionAvailability.EvaluateConnected`; submit only when served public, `agent-eligible`, digest-matching, and not blocked by `--read-only`.
- Fail closed with zero command/query POST sent on `not_served`, `eligibility_denied`, `digest_mismatch`, `read_only`, or metadata fetch failure.
- Refuse actor/surface overrides across flags, env, and profiles without silently dropping values, mutating profiles, or contacting the gateway.
- Touch the token's JWT `sub` only for `PropertyRole.Actor` operations (leaving non-actor loopback tokens untouched); never log or persist bearer tokens.
- Keep stdio-only transport, zero new NuGet packages (`DependencyPolicyTests` green), and closed CLI/MCP schemas via `ResultDocumentSchema`.

**Never:**
- Execute from offline/bundled metadata alone or fall back across environments.
- Modify `Hexalith.EventStore`, `Hexalith.Platform` code, `references/*`, or implement Story 3.7 Slice 2 OIDC/keyring here.
- Push or tag upstream refs.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Permitted op | Connected CLI/MCP; served `agent-eligible` + matching digest + authorized token | Submits to gateway; returns identical §G `CommandResult`/`QueryResult` | N/A |
| Non-agent-eligible | Gateway serves `UI-only`, `confirmation-required`, or `step-up` | Refused pre-submission on both heads; zero POST sent | `eligibility_denied` |
| Disabled module | Bundled op absent from `GET /api/v1/routing/catalog` | Refused pre-submission; no module enablement or rerouting | `not_served` |
| Digest mismatch | Served `(kind, domain, wireType)` has `served.Digest != local.Digest` | Refused pre-submission on both heads; zero POST sent | `digest_mismatch` |
| Unauthorized caller | Served `agent-eligible` + matching digest; gateway returns `401`/`403` | Surfaced identically on both heads; zero token leakage | `gateway_error` |
| Metadata error | Metadata returns `401`/`403`/`503` or malformed JSON | Refused fail-closed; zero command/query POST sent | `unauthorized` / `gateway_unavailable` / `invalid_metadata` |
| Actor/surface override | `--actor`, `--surface`, `EVENTSTORE_ACTOR`, `EVENTSTORE_SURFACE`, profile `actor`/`surface`, `config set` | Refused across CLI and MCP startup before execution or profile write | `configuration_invalid` |
| Token `sub` actor | `PropertyRole.Actor` op: JWT `sub` vs mismatched payload vs non-JWT/missing `sub` | Omitted/matching fills `sub` and submits; mismatch/missing fails | `validation_failed` (mismatch) / `unauthorized` (no `sub`) |

</frozen-after-approval>

## Code Map

Relative to `../mcpcli-story-3-8-slice-1` (from `Hexalith.McpCli` `origin/main` `ff5a410583095d669abed3a7e6c6741967f01bb4`):

- `src/Hexalith.McpCli.Core/Execution/OperationExecutor.cs` (L16-297) -- Reuse `IGatewayCatalogMetadataClient` + `ExecutionAvailability.EvaluateConnected` pre-submission; replace `context.Actor` (L143-159, L219) with JWT `sub` lookup via `ITokenSource`.
- `src/Hexalith.McpCli.Core/Execution/JwtSubjectExtractor.cs` (new) -- Dependency-free compact JWS payload base64url decoder reading a single non-empty string `sub` (no signature bypass, no token text in errors).
- `src/Hexalith.McpCli.Core/Execution/EnvelopeContext.cs` -- Drop `Actor`; keep `Tenant`, `AllowTenantOverride`, `AllowedExtensions`.
- `src/Hexalith.McpCli.Core/Catalog/{ExecutionAvailability,CatalogService,GatewayCatalogMetadataClient}.cs` -- Reuse directly; do not duplicate metadata validation.
- `src/Hexalith.McpCli.Core/Settings/{SettingsInput,ResolvedSettings,ConnectionProfile,SettingsResolver,ProfileStore}.cs` -- Detect and refuse `actor`/`surface` in flags, env, profile JSON, and `config set`; remove `Actor` from `ResolvedSettings` and profile fields.
- `src/Hexalith.McpCli.Core/Serialization/ResultDocumentSchema.cs` (L35-37, L76-80) & `McpCliCoreServiceCollectionExtensions.cs` (L37-52) -- Add 3 refusal codes to message-only union; inject `IGatewayCatalogMetadataClient` and `ITokenSource` into `OperationExecutor`.
- `src/Hexalith.McpCli/Cli/{GlobalOptionsBinding,CliRunner}.cs`, `Hosting/SettingsBootstrap.cs`, `src/Hexalith.McpCli.Mcp/McpToolHandlers.cs` -- Capture `EVENTSTORE_ACTOR`/`EVENTSTORE_SURFACE`; parse `--actor`/`--surface` only to fail with `configuration_invalid`; drop `actor` from `config` output/help.
- `_bmad-output/planning-artifacts/prds/prd-mcpcli-2026-09-21/addendum.md` -- Record 2026-12-02 §E/§G amendments.
- `tests/Hexalith.McpCli.{Core,Cli,Mcp,Manifest}.Tests/` (`ScriptedGateway.cs`, `BothHeads.cs`, `CliMcp{Command,Query,Discovery}ParityTests.cs`, `ExecutionFailureCommandTests.cs`, `ConfigCommandTests.cs`, `ProfileStoreTests.cs`, `SettingsAndRegistrationTests.cs`) & `tools/conformance-vectors/v1/run_loopback.py` -- Cover all I/O matrix rows and flip legacy actor tests to assert refusal.

## Tasks & Acceptance

**Execution:**
- [x] Create `../mcpcli-story-3-8-slice-1` from `Hexalith.McpCli` `origin/main` (`ff5a410583095d669abed3a7e6c6741967f01bb4`) and anchor `refs/hexalith-candidates/story-3-8-slice-1`.
- [x] `src/Hexalith.McpCli.Core/Settings/{SettingsInput,ResolvedSettings,ConnectionProfile,SettingsResolver,ProfileStore}.cs` & `src/Hexalith.McpCli/{Cli/GlobalOptionsBinding,Cli/CliRunner,Hosting/SettingsBootstrap}.cs` -- Refuse actor/surface overrides across flags, env, profiles, and `config set` with `configuration_invalid`; remove `Actor` from settings and config output.
- [x] `src/Hexalith.McpCli.Core/Execution/{EnvelopeContext,JwtSubjectExtractor,OperationExecutor}.cs` & `McpCliCoreServiceCollectionExtensions.cs` -- Wire connected `IGatewayCatalogMetadataClient` pre-execution gating and JWT `sub` actor derivation/mismatch rejection for `PropertyRole.Actor`.
- [x] `src/Hexalith.McpCli.Core/Serialization/ResultDocumentSchema.cs` & `_bmad-output/planning-artifacts/prds/prd-mcpcli-2026-09-21/addendum.md` -- Add `not_served`, `eligibility_denied`, `digest_mismatch` to the §G error union and update §E/§G docs.
- [x] `tests/Hexalith.McpCli.{Core,Cli,Mcp,Manifest}.Tests/` & `tools/` -- Cover every I/O matrix row across CLI and stdio MCP (`ScriptedGateway`/`BothHeads`), update legacy actor tests and loopback runners, and keep `DependencyPolicyTests` and schema tests green.

**Acceptance Criteria:**
- Given a permitted `agent-eligible` command or query with matching digest, when invoked via CLI and stdio MCP, then both heads pass metadata preflight, execute against the gateway, and return identical §G results.
- Given a `UI-only`, `confirmation-required`, `step-up`, disabled-module, digest-mismatched, or unauthorized operation, when invoked via either head, then execution is refused fail-closed with the exact §G code, zero POST on preflight refusals, and zero token leakage.
- Given an actor or surface override via flag, env var, or profile, when any CLI or MCP invocation runs, then McpCli refuses with `configuration_invalid`, derives `PropertyRole.Actor` strictly from JWT `sub`, and rejects mismatched payload actors.

## Implementation Notes

- Candidate worktree `/home/administrator/projects/hexalith/mcpcli-story-3-8-slice-1` (branched from `Hexalith.McpCli` `origin/main` `ff5a410583095d669abed3a7e6c6741967f01bb4`) holds commit `3a8a8577ac2b4331e34b9e3163e3ad75164d2911`, anchored at `refs/hexalith-candidates/story-3-8-slice-1`. `references/Hexalith.McpCli` (`d696329c9de74769127bef25a7a85164b9c10ef9`) and Platform source code remain untouched.
- Added connected `GET /api/v1/routing/catalog` pre-execution gating in `OperationExecutor`, shared `clr-short-name-v1` route key matching in `RouteKeyMatcher` (used by `CatalogBuilder`, `CatalogService`, and `OperationExecutor` for shipped `Hexalith.Parties.Contracts` short-name command discriminators), zero-dependency `JwtSubjectExtractor` for `PropertyRole.Actor`, fail-closed actor/surface override refusal across CLI flags/env/profiles/`config set`, and `not_served`/`eligibility_denied`/`digest_mismatch` in `ResultDocumentSchema` and `addendum.md`.
- Independent verification in `../mcpcli-story-3-8-slice-1`: `ConnectedExecutionGatingAndJwtActorTests` 34/34, `CliMcpExecutionGatingParityTests` 36/36, `Manifest.Tests` 465/465 (0 skips, `DependencyPolicyTests` green), `test_loopback.py` 66/66, `test_live_runner.py` 29/29. Implementer full-solution run also passed `Core.Tests` 1125/1125 (5 baseline skips), `Cli.Tests` 945/945 (23 baseline OS skips), `Mcp.Tests` 107/107, `Analyzers.Tests` 19/19, `Abstractions.Tests` 20/20, and Release `ConformanceHost` build with 0 warnings.
- Review patches (iteration 0, all 25 findings triaged -> 12 grouped patches, 1 rejected, 0 deferred, 0 loopbacks): committed at `6ede074088c7a15e419bbc97cfdee91fca2d35e5` in `/home/administrator/projects/hexalith/mcpcli-story-3-8-slice-1`, anchored at `refs/hexalith-candidates/story-3-8-slice-1`. Full post-patch verification passed with `-p:TreatWarningsAsErrors=true` (0 warnings, 0 failures): `Core.Tests` 1134/1134 (5 baseline skips), `Cli.Tests` 952/952 (23 baseline OS skips), `Mcp.Tests` 115/115, `Manifest.Tests` 465/465 (`DependencyPolicyTests` green), `Analyzers.Tests` 19/19, `Abstractions.Tests` 20/20, Release `ConformanceHost` build green, `test_loopback.py` 68/68, `test_live_runner.py` 29/29, `test_paired_smoke.py` 12/12.

## Spec Change Log

## Review Triage Log

Iteration 0 (2026-12-02): `blind-hunter` (11), `edge-case-hunter` (7), `verification-gap` (4 gaps + 3 other findings) against `../mcpcli-story-3-8-slice-1` diff `ff5a4105..3a8a8577`.

| Finding | Claim | Verdict | Route | Evidence |
|---|---|---|---|---|
| BH-1 | `ReplayGateway.default_catalog_bytes` is `None` and never populated; `ConformanceHost` cannot export routing catalog | high | patch | Verified (`run_loopback.py:204-224,1084,1149`, `ConformanceHost/Program.cs`): `do_GET` returns 404 on `/api/v1/routing/catalog`, breaking real loopback replay with `gateway_unavailable`. |
| BH-2 | `RouteKeyMatcher.MatchServed` reports `digest_mismatch` on unserved/primary-claimed ops; `CatalogBuilder` binds ambiguous fallback digests | medium | patch | Verified (`RouteKeyMatcher.cs:48-75`, `CatalogBuilder.cs:252-262`): local count checks run before `FindServed`, diverging from `CatalogService` (`not_served`), and duplicate local short names still bind a fallback digest. |
| BH-3 | `OperationExecutor` skips `aggregateId` and non-string raw `Actor` validation before `beforeSubmit` and metadata GET on `requiresActor` ops | medium | patch | Verified (`OperationExecutor.cs:207-274`): `FinalizePayloadAndAggregateId` is skipped for `requiresActor` until after output preflight and live `GET /api/v1/routing/catalog`. |
| BH-4 | MCP `tools/call` leaves input schemas open and silently drops `"actor"`/`"surface"` arguments | high | patch | Verified (`McpCliMcpServiceCollectionExtensions.cs:61-116,143-171`): no `additionalProperties: false` or incoming-filter rejection for `actor`/`surface` tool argument keys. |
| BH-5 | `ITokenSource.AcquireTokenAsync` called separately in `OperationExecutor` and `StaticBearerTokenHandler`, unbinding JWT `sub` from sent header on rotating sources | medium | patch | Verified (`OperationExecutor.cs:372-391`, `StaticBearerTokenHandler.cs:13`): 3 separate calls per actor command allow token rotation drift between payload `Actor` and HTTP `Authorization`. |
| BH-6 | `JwtSubjectExtractor` accepts whitespace-padded `" none "` `alg`, Unicode format/line-separator chars in `sub`, and leading UTF-8 BOM | medium | patch | Verified (`JwtSubjectExtractor.cs:84-91,122-159`): no whitespace/control check on `alg`, no `UnicodeCategory.Format`/`LineSeparator`/`ParagraphSeparator` check on `sub`, no BOM rejection. |
| BH-7 | `OperationExecutor.EvaluateConnectedPreflightAsync` wildcard switch arm returns raw `NonExecutableReason` instead of `"internal_error"` | low | patch | Verified (`OperationExecutor.cs:367`): trivial 1-line fix ensures unexpected reasons cannot emit schema-invalid error codes. |
| BH-8 | Profile-management verbs in `CliRunner` read `EVENTSTORE_ACTOR`/`EVENTSTORE_SURFACE` twice (in `RejectDisallowedOverrides` and `ResolvePresentation`) | low | patch | Verified (`CliRunner.cs:588,630,648,689,789-798,818,861`): breaks single-capture environment invariant on management verbs. |
| BH-9 | `README.md` and `HexalithCommandAttribute.cs:47` still document `--actor`/`EVENTSTORE_ACTOR`/`config set actor` and omit new error codes | medium | patch | Verified (`README.md:388,394,403,405,410,620,630,632,664,673,687,694,700`, `HexalithCommandAttribute.cs:47`): user docs contradict Story 3.8 refusal behavior. |
| BH-10 | Missing tests for persistent MCP fresh metadata fetch, `RouteKeyMatcher` ambiguity/null-digest, profile-verb overrides, and `bearer-env`/`bearer-stdin` JWT `sub` | medium | patch | Verified across `ConnectedExecutionGatingAndJwtActorTests.cs` and `CliMcpExecutionGatingParityTests.cs`; aligns with VG-1, VG-2, VG-3. |
| BH-11 | Duplicated `Reflection.Emit` platform-scope fixture boilerplate across 3 test files | low | reject | Verified test-only duplication avoiding `Catalog.Routing.Contracts` catalog-count churn; low everyday impact and non-trivial refactor. |
| ECH-1 | Actor-bearing op with invalid `aggregateId` or non-string `Actor` runs output preflight and metadata GET | medium | patch | Verified (same root cause as BH-3). |
| ECH-2 | `RouteKeyMatcher.MatchServed` returns `digest_mismatch` instead of `not_served` on unserved/primary-claimed colliding keys | medium | patch | Verified (same root cause as BH-2). |
| ECH-3 | `CatalogService` emits duplicate operation entries when gateway serves both full-name primary key and short-name fallback key | medium | patch | Verified (`CatalogService.cs:225-256`): both served entries match the same local operation into `reconciled`, causing duplicate names and overcounted modules. |
| ECH-4 | `ReplayGateway` leaves `default_catalog_bytes` and `catalog_bytes` as `None` | high | patch | Verified (same root cause as BH-1). |
| ECH-5 | Rotating `ITokenSource` can send a different token header than the token whose `sub` filled `Actor` | medium | patch | Verified (same root cause as BH-5). |
| ECH-6 | `JwtSubjectExtractor` accepts whitespace-padded `" none "` in JWS header `alg` | medium | patch | Verified (same root cause as BH-6). |
| ECH-7 | Loopback conformance runner claim broken because `ReplayGateway` never populates catalog bytes at lines 1084/1125/1149 or `run_packaged_process_fixture.py:192` | high | patch | Verified (same root cause as BH-1). |
| VG-1 | `RouteKeyMatcher` primary/fallback ambiguity guards and query short-name non-matching are untested | medium | patch | Pre-verified: deleting ambiguity guards or `kind != OperationKind.Command` passes all current tests. |
| VG-2 | Fresh per-call routing-catalog metadata fetch across repeated executions in one `OperationExecutor` / MCP session is untested | high | patch | Pre-verified: caching first metadata document on singleton `OperationExecutor` passes all current tests. |
| VG-3 | Profile-management CLI verbs (`config profile *`, `config use`, `config set`) lack tests for `--actor`/`--surface`/`EVENTSTORE_ACTOR`/`EVENTSTORE_SURFACE` | medium | patch | Pre-verified: removing `RejectDisallowedOverrides` on all six management verbs passes all current tests. |
| VG-4 | `ReplayGateway.do_GET` catalog endpoint and `run_catalog` catalog wiring are unexercised by `test_loopback.py` | high | patch | Pre-verified: no test in `test_loopback.py` sends `GET /api/v1/routing/catalog` to `ReplayGateway` or checks catalog population. |
| VG-O1 | `ReplayGateway.default_catalog_bytes` never populated, breaking `run-sample-loopback.sh`, `check_enrolled.py`, and `run_packaged_process_fixture.py` | high | patch | Verified (same root cause as BH-1). |
| VG-O2 | `Integration.Tests` (`LiveGatewayForwarder.cs`, `SharedHeadBoundaryTests.cs`, `ProjectsReadQualificationTests.cs`) hardcode POST/barrier on GET and pass `--actor` | high | patch | Verified (`LiveGatewayForwarder.cs:47-69`, `SharedHeadBoundaryTests.cs:145,175-177,205`, `ProjectsReadQualificationTests.cs:425-426`): breaks CI `run-boundary`/`run-remaining`. |
| VG-O3 | `scripts/smoke-paired-tool.py:153-186` asserts removed `actor` field and v1 profile schema in `config_smoke` | medium | patch | Verified (`scripts/smoke-paired-tool.py:153-186`): breaks CI `linux-packages` `config_smoke` against v2/no-actor `config current`. |

## Verification

**Commands:**
- `dotnet test` in `../mcpcli-story-3-8-slice-1` across `Core.Tests`, `Cli.Tests`, `Mcp.Tests`, `Manifest.Tests`, `Analyzers.Tests`, `Abstractions.Tests` -- expected: 0 failures, 0 warnings, `DependencyPolicyTests` and §G schema parity green.
- `python3 -m unittest` on `tools/conformance-vectors/v1/test_loopback.py` and `tools/live-topology/test_live_runner.py` in `../mcpcli-story-3-8-slice-1` -- expected: 100% pass.
- `git status` in `/home/administrator/projects/hexalith/platform` and `references/Hexalith.McpCli` -- expected: `references/*` clean; Platform holds only spec and `../../../deferred-work.md`.

## v6 story contract

As a developer or agent,
I want CLI and stdio MCP invocations to execute permitted agent-eligible operations and refuse everything else,
So that McpCli is a safe, consistent route to module operations.

**Repo:** Hexalith.Platform, Hexalith.McpCli (owner review) · **Covers:** FR-12, AR-26, AR-46 · **Prerequisites:** EventStore original-actor and originating-surface attestation (for cross-module steps)

**Acceptance Criteria:**

**Given** an agent-eligible command or query the user is permitted to run
**When** it is invoked through the CLI head and through the stdio MCP head
**Then** it executes through the local gateway with the expected result

**Given** a UI-only or confirmation-required operation, an operation of a disabled module, a mismatched contract, or an operation outside the user's permissions
**When** it is invoked through either head
**Then** it is refused, even for a user permitted to perform it elsewhere

**Given** an actor or surface value supplied by a flag, an environment variable or a profile
**When** an invocation runs
**Then** McpCli refuses the value, and the gateway derives actor and surface from the authenticated token
**And** a Contracts-declared actor property that differs from the token subject is rejected

**Given** each client in the surface map
**When** its tokens are used outside its class, directly or through one cross-module hop
**Then** the call is denied, including a token carrying a confidential client's audience and an exchanged token replayed to an internal host
