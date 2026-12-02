---
title: '3.7 slice 1: Connected McpCli discovery and atomic profile binding'
type: 'feature'
created: '2026-12-02'
status: 'in-progress'
route: 'dispatch'
baseline_commit: '29d7845c784923ae4c8a03897f8c99b0af9c4252'
story_key: '3-7-discover-enabled-operations-through-connected-mcpcli'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-3-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `Hexalith.McpCli` discovers operations offline from bundled `*.Contracts`, marks them submittable from a URL alone, and stores plaintext tokens with per-setting source mixing (`flag > env > profile`). Although `Hexalith.EventStore` `5.8.0` already serves `GET /api/v1/routing/catalog`, McpCli never consults gateway metadata, contract-schema digests, or served eligibility, and never binds an environment's connection settings atomically.

**Approach:** In an isolated `Hexalith.McpCli` candidate worktree branched from `origin/main` (`4dea2534`), bind `(gateway, issuer, audience, tokenSource)` atomically behind `ITokenSource`, add a bounded `GET /api/v1/routing/catalog` client, reconcile served operations against `[RouteCatalogDeclarationSource]` `RouteOperationContract.Digest` values in loaded `*.Contracts`, and amend closed §G CLI/MCP discovery schemas to report connected executability accurately.

**Decisions (2026-12-02, `1A + 2B + 3A`):**
- **Scope (`1A`):** Implement Slice 1 in isolated worktree `../mcpcli-story-3-7-slice-1` from `origin/main` (`4dea2534`), kept by `refs/hexalith-candidates/story-3-7-slice-1`; keep `references/Hexalith.McpCli` and Platform code untouched. Slice 2 (OIDC PKCE + OS keyring + source-mapped `ModuleAssemblyManifest.targets`) and Slice 3 (Platform profile descriptor + local-realm dev user + live 7-module run) are recorded in `deferred-work.md`.
- **Auth (`2B`):** Bind `(gateway, issuer, audience, tokenSource)` atomically from one source with zero cross-environment mixing/fallback; refuse plaintext tokens for non-loopback gateways; expose `ITokenSource` with local non-hosted token acquisition (`bearer-env` / `bearer-stdin` / loopback token) and fail cleanly if `oidc` login is requested before Slice 2.
- **Discovery output (`3A`):** Amend closed §G schemas (`OperationSummary`, `OperationDescriptionDocument`) replacing `submittable`/`reason` with `executable`, `nonExecutableReason` (`offline`, `not_served`, `digest_mismatch`, `eligibility_denied`, `unknown_operation`, `read_only`), `servedEligibility`, and `contractDigestMatch`. Connected `modules`/`operations` list only gateway-served public operations (omitting disabled modules); `describe` on a disabled-module operation returns `executable: false`, `nonExecutableReason: "not_served"`; offline inspection always returns `executable: false`, `nonExecutableReason: "offline"`.

## Boundaries & Constraints

**Always:**
- Enforce atomic single-source resolution for `(gateway, issuer, audience, tokenSource)` in `ProfileStore` and `SettingsResolver`; refuse partial flag/env/profile overrides or fallback to another profile/environment.
- Validate `GET /api/v1/routing/catalog` strictly: 4 MiB cap, closed 4-field root (`schemaVersion: 3`, `generation`, `rootDigest`, `operations`) and 9-field operations (`routeId`, `contractVersion`, `eligibility`, `digest`, `requestSchema`, `resultSchema`, `kind`, `domain`, `messageType`), with no cross-invocation caching.
- Verify local `RouteOperationContract.Digest` via `RouteCatalogCodec.ComputeOperationContractDigest` from `[RouteCatalogDeclarationSource]` on loaded `*.Contracts`; mark `executable: true` only when connected metadata serves it as public, `served.Digest == local.Digest`, `served.Eligibility == "agent-eligible"` (served, never bundled), and `--read-only` does not block commands.
- Keep `Hexalith.McpCli` stdio-only, zero new NuGet packages (`DependencyPolicyTests` green), zero bearer tokens in logs/errors, and identical CLI/MCP JSON schemas via `ResultDocumentSchema`.

**Never:**
- Implement interactive PKCE login, OS keyring storage, source-mapped `ModuleAssemblyManifest.targets`, Platform `PlatformAppModel`/`PlatformLocalRealm` changes, or Story 3.8 execution/cross-module denial scope.
- Fall back to offline discovery or another environment on metadata errors (`401`/`403`/`503`), malformed payloads, or missing modules.
- Push, tag, or modify `references/Hexalith.McpCli` in-place.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Atomic profile | `config profile add` with gateway, issuer, audience, tokenSource | Stored as v2 profile; `SettingsResolver` resolves all four from one source | Refuse missing field, hosted plaintext token, or mixed sources (`configuration_invalid`) |
| Eligible op | Connected; served public op with `eligibility: "agent-eligible"` and matching `digest` | `executable: true`, `servedEligibility: "agent-eligible"`, `contractDigestMatch: true` | N/A |
| Served eligibility wins | Bundled op is `agent-eligible`; gateway serves `UI-only`, `confirmation-required`, or `step-up` | `executable: false`, `nonExecutableReason: "eligibility_denied"`, `servedEligibility: <served>` | N/A |
| Digest mismatch | Served op matches `(kind, domain, messageType)` with `served.Digest != local.Digest` | `executable: false`, `nonExecutableReason: "digest_mismatch"`, `contractDigestMatch: false` | N/A |
| Unknown op | Gateway serves op absent from loaded `*.Contracts` | Shown in connected `modules`/`operations`/`describe` with `executable: false`, `nonExecutableReason: "unknown_operation"`, `contractDigestMatch: false` | N/A |
| Disabled module | Bundled module/op absent from gateway metadata | Omitted from connected `modules`/`operations`; `describe` returns `executable: false`, `nonExecutableReason: "not_served"` | N/A |
| Offline mode | No connected gateway fetch | Bundled contracts inspectable; every op has `executable: false`, `nonExecutableReason: "offline"` | N/A |
| Metadata error | `401`/`403`/`503`, malformed/extra fields, `schemaVersion != 3`, or >4 MiB | Fails closed; no offline fallback and no token leakage | Safe structured error (`gateway_unavailable` / `unauthorized` / `invalid_metadata`) |

</frozen-after-approval>

## Code Map

Paths relative to `../mcpcli-story-3-7-slice-1` (from `references/Hexalith.McpCli` `origin/main` `4dea2534`):

- `src/Hexalith.McpCli.Core/Settings/{ConnectionProfile,ProfileSnapshot,ProfileStore,SettingsInput,ResolvedSettings,SettingsResolver}.cs` -- Atomic v2 `(Gateway, Issuer, Audience, TokenSource)` binding; preserve `ProfileFileTransaction` + `BoundedWriteStream`; refuse hosted plaintext tokens and cross-source mixing.
- `src/Hexalith.McpCli.Core/Settings/ITokenSource.cs` (new) & `src/Hexalith.McpCli/Hosting/{SettingsBootstrap,StaticBearerTokenHandler,HostFactory}.cs` -- Pluggable `ITokenSource` seam for local bearer sources and clean refusal for unimplemented `oidc`.
- `src/Hexalith.McpCli.Core/Catalog/GatewayCatalogMetadataClient.cs` (new) -- Bounded `GET /api/v1/routing/catalog` client (4 MiB cap, closed 4-root/9-op schema v3 validation matching `PlatformRoutingCatalogMetadata.cs`).
- `src/Hexalith.McpCli.Core/Catalog/{CatalogBuilder,OperationDescriptor,ICatalog,CatalogService,ExecutionAvailability,OperationSummary,OperationDescriptionDocument}.cs` -- Read `[RouteCatalogDeclarationSource]` `Operations` via `Hexalith.EventStore.Contracts.Routing`; join on `(Kind, Domain, MessageType)`; async `ICatalog` connected/offline reconciliation.
- `src/Hexalith.McpCli.Core/Serialization/ResultDocumentSchema.cs` -- Closed JSON output schema single source of truth for `OperationSummary` and `OperationDescriptionDocument`.
- `src/Hexalith.McpCli/Cli/{CliRunner,CliOutput,GlobalOptionsBinding}.cs` & `src/Hexalith.McpCli.Mcp/McpToolHandlers.cs` -- Atomic profile CLI verbs, async discovery on both heads, and JSON/table rendering.
- `_bmad-output/prds/prd-mcpcli-2026-09-21/addendum.md` -- Record versioned §G connected-discovery amendment.
- `tests/Hexalith.McpCli.{Core,Cli,Mcp,Manifest}.Tests/` & `tests/Hexalith.McpCli.Sample.Contracts/` -- `[RouteCatalogDeclarationSource]` fixture, full I/O matrix tests, schema/CLI/MCP parity, and `DependencyPolicyTests`.

## Tasks & Acceptance

**Execution:**
- [x] Create candidate worktree `../mcpcli-story-3-7-slice-1` from `references/Hexalith.McpCli` `origin/main` (`4dea2534`) and anchor `refs/hexalith-candidates/story-3-7-slice-1`.
- [x] `src/Hexalith.McpCli.Core/Settings/{ConnectionProfile,ProfileSnapshot,ProfileStore,SettingsInput,ResolvedSettings,SettingsResolver,ITokenSource}.cs` -- Implement atomic v2 profile storage, single-source resolution, hosted plaintext refusal, and `ITokenSource`.
- [x] `src/Hexalith.McpCli.Core/Catalog/{GatewayCatalogMetadataClient,CatalogBuilder,OperationDescriptor,ICatalog,CatalogService,ExecutionAvailability,OperationSummary,OperationDescriptionDocument}.cs` -- Implement bounded metadata client, `[RouteCatalogDeclarationSource]` digest verification, and connected/offline discovery reconciliation.
- [x] `src/Hexalith.McpCli.Core/Serialization/ResultDocumentSchema.cs` & `McpCliCoreServiceCollectionExtensions.cs` -- Update closed §G schemas and DI wiring.
- [x] `src/Hexalith.McpCli/{Hosting,Cli}/*` & `src/Hexalith.McpCli.Mcp/McpToolHandlers.cs` -- Wire atomic profile flags/verbs, `ITokenSource` handler, and async discovery across CLI and stdio MCP.
- [x] `_bmad-output/prds/prd-mcpcli-2026-09-21/addendum.md` -- Record versioned §G connected-discovery amendment.
- [x] `tests/Hexalith.McpCli.{Core,Cli,Mcp,Manifest}.Tests/` -- Cover all I/O matrix cases, CLI/MCP parity, closed schemas, and `DependencyPolicyTests`.

**Acceptance Criteria:**
- Given a local profile in `Hexalith.McpCli`, when settings resolve, then gateway, issuer, audience, and token source bind atomically from one source with no mixing or fallback.
- Given connected discovery against `GET /api/v1/routing/catalog` on CLI and stdio MCP, when operations are listed or described, then only served public operations with matching `RouteOperationContract.Digest` and served `eligibility == "agent-eligible"` report `executable: true`; non-agent-eligible, digest-mismatched, and unknown operations report `executable: false` with exact closed reasons.
- Given offline inspection or a disabled module, when discovery runs, then offline marks every operation `executable: false` (`offline`), and disabled modules are omitted from connected lists and reported `executable: false` (`not_served`) on `describe` without enabling or rerouting.

### Review Findings

Connected-discovery group, 2026-12-03. Reviewed McpCli `4dea2534..9db85ec2` across 17 files (+2,309/−121) against the frozen Slice 1 spec and Epic 3 context. All four layers reported. The remaining review groups are profile/token binding and CLI/MCP integration.

The Administrator resolved the output-contract decision and chose to leave all 13 patches open as action items. No candidate code changed.

- [ ] [Review][Patch] Omit the envelope from gateway-only descriptions in both CLI and MCP. For `unknown_operation`, keep the served request schema and closed refusal fields. All other successful descriptions still require the envelope. [src/Hexalith.McpCli.Core/Catalog/CatalogService.cs:384]
- [ ] [Review][Patch] Bound the metadata body read and return `gateway_unavailable` on deadline expiry while preserving caller cancellation [src/Hexalith.McpCli.Core/Catalog/GatewayCatalogMetadataClient.cs:160]
- [ ] [Review][Patch] Allow connected discovery with no usable local operations, including at MCP startup, without weakening offline, strict-mode, or execution rules [src/Hexalith.McpCli.Core/Catalog/CatalogService.cs:21]
- [ ] [Review][Patch] Validate wire domains with EventStore's grammar and keep canonical display naming separate [src/Hexalith.McpCli.Core/Catalog/GatewayCatalogMetadataClient.cs:267]
- [ ] [Review][Patch] Normalize malformed Unicode to `invalid_metadata` without exposing decoder details [src/Hexalith.McpCli.Core/Catalog/GatewayCatalogMetadataClient.cs:330]
- [ ] [Review][Patch] Enforce EventStore's v3 maximum generation and operation count before processing entries [src/Hexalith.McpCli.Core/Catalog/GatewayCatalogMetadataClient.cs:234]
- [ ] [Review][Patch] Keep generated gateway-only operation names bound to the same route as catalog membership changes [src/Hexalith.McpCli.Core/Catalog/CatalogService.cs:260]
- [ ] [Review][Patch] Normalize expected reflection and schema lifetime failures into owner-declaration diagnostics [src/Hexalith.McpCli.Core/Catalog/CatalogBuilder.cs:284]
- [ ] [Review][Patch] Correct and validate the sample owner route declarations used by discovery parity tests [tests/Hexalith.McpCli.Sample.Contracts/SampleCatalogDeclarations.cs:27]
- [ ] [Review][Patch] Update CLI and MCP discovery documentation for gateway requests, the new output fields, and metadata errors [README.md:650]
- [ ] [Review][Patch] Make the discovery subprocess test drain both output streams and guarantee bounded child teardown [tests/Hexalith.McpCli.Cli.Tests/CliMcpDiscoveryParityTests.cs:315]
- [ ] [Review][Patch] Have size-limit tests assert how much of the response body was actually opened or read [tests/Hexalith.McpCli.Core.Tests/ConnectedDiscoveryTests.cs:234]
- [ ] [Review][Patch] Cover rejection of duplicate served route IDs and reconciliation keys at the HTTP parser boundary [tests/Hexalith.McpCli.Core.Tests/ConnectedDiscoveryTests.cs:212]
- [x] [Review][Defer] Check whether an enrolled DTO's serialized shape can diverge from its verified operation declaration at the same route key [src/Hexalith.McpCli.Core/Catalog/CatalogBuilder.cs:252] — deferred as unverified, medium if confirmed. Compare an actual enrolled descriptor and its owner's declaration under the same serializer settings, accounting for intentionally omitted envelope properties.

Verification ran against the candidate worktree's existing Debug binaries. All 185 focused Core tests and 12 CLI/MCP discovery parity tests passed. Replaying a historical 44-operation Story 3.3 metadata response to the CLI over loopback also completed. This was not live Platform or exact-source CI acceptance.

| ID | Layer | Verdict | Evidence and routing |
|---|---|---|---|
| 1 | Blind Hunter | high | With `ResponseHeadersRead`, the client timeout ends at the headers. The body read has only the caller token. Patch. |
| 2 | Blind Hunter | medium | Each connected entry point returns `catalog_empty` before fetching if there are no local operations. Patch. |
| 3 | Blind Hunter | medium | Deferred JSON Unicode decoding can throw outside the `JsonException` catch and becomes `internal_error`. Patch. |
| 4 | Blind Hunter | medium | EventStore accepts consecutive interior hyphens in domains. McpCli's display grammar rejects the entire response. Patch. |
| 5 | Blind Hunter | medium | The client omits the committed v3 producer bounds on generation and operation count. Patch. |
| 6 | Blind Hunter | maybe-false | Tuple lookup proves attachment, not schema equivalence. No stale enrolled DTO/declaration pair was demonstrated. Defer. |
| 7 | Blind Hunter | medium | Order is stable for an unchanged inventory, but adding or removing a colliding route can assign its former name to a different route. Patch. |
| 8 | Blind Hunter | medium | The gateway does not supply the envelope rules that the unknown description asserts. Decision resolved by Administrator. Omit the envelope for gateway-only descriptions and enforce the distinction in the closed output schema. Patch. |
| 9 | Blind Hunter | maybe-false | See Rejected. |
| 10 | Blind Hunter | low | The `Operations` reflection lookup is outside its diagnostic boundary even though it can throw on ambiguous members. Patch. |
| 11 | Blind Hunter | low | The fixture uses an unprefixed platform admission namespace that the EventStore declaration validator rejects. The parity stub serializes operation rows without validating admission. Patch. |
| 12 | Blind Hunter | medium | The shipped guide documents removed fields and explicitly says connected discovery never makes gateway requests. Patch. |
| 13 | Edge Case Hunter | high | Headers can arrive before an indefinitely stalled body read without a private deadline. Same root cause as 1. |
| 14 | Edge Case Hunter | medium | Invalid Unicode is not normalized by the parser catch. Same root cause as 3. |
| 15 | Edge Case Hunter | medium | Wire-domain syntax is narrower than the producer contract. Same root cause as 4. |
| 16 | Edge Case Hunter | low | Schema elements from a disposed document can throw during owner digest computation, faulting the lazy catalog. Same incomplete declaration diagnostic boundary as 10. |
| 17 | Edge Case Hunter | low | See Rejected. |
| 18 | Edge Case Hunter | low | Sequential pipe draining can deadlock on child output and process disposal does not terminate a child. Patch. |
| 19 | Edge Case Hunter | medium | The operations guide and usage examples still show the removed discovery fields. Same root cause as 12. |
| 20 | Edge Case Hunter | medium | The local-empty gate also blocks MCP startup before any discovery tools can be called. Same root cause as 2. |
| 21 | Verification Gap | medium | The parser's final byte-length guard can satisfy both current tests even if body reading is no longer bounded. Patch. |
| 22 | Verification Gap | medium | Existing duplicate cases only exercise local descriptor or declaration conflicts. Neither wire duplicate guard is covered. Patch. |
| 23 | Verification Gap | medium | Gateway-only discovery is tested with a nonempty local catalog, hiding the early return. Same root cause as 2. |
| 24 | Verification Gap | medium | The publisher emits the EventStore domain unchanged. Same root cause as 4. |
| 25 | Verification Gap | medium | Both heads can emit generic `internal_error` instead of `invalid_metadata`. Same root cause as 3. |
| 26 | Acceptance Auditor | medium | The empty-local short circuit violates the frozen unknown-operation scenario. Same root cause as 2. |
| 27 | Acceptance Auditor | medium | A valid served domain can invalidate all discovery. Same root cause as 4. |
| 28 | Acceptance Auditor | medium | Malformed Unicode bypasses the specified metadata error. Same root cause as 3. |
| 29 | Acceptance Auditor | medium | A generation or inventory impossible in a committed v3 snapshot is accepted. Same root cause as 5. |

#### Rejected

- 9 (Blind Hunter, low if confirmed). Request `no-store` does not force revalidation, but the supported EventStore origin sets response `no-store` on successful metadata responses, and the client performs a request on every discovery call. No stale intermediary response in the supported path was shown.
- 17 (Edge Case Hunter, low). Collision retries are quadratic, but no material slowdown was shown for the byte-bounded, producer-limited inventory. Address correctness of name stability separately.

## Implementation Notes

- Candidate worktree `/home/administrator/projects/hexalith/mcpcli-story-3-7-slice-1` (branched from `Hexalith.McpCli` `origin/main` `4dea2534d4b5e20765acb16753f884e43bb6160d`) holds commit `9b30527f0eca7760bb2e7d9fd4ee592c993725f0`, anchored at `refs/hexalith-candidates/story-3-7-slice-1`. `references/Hexalith.McpCli` (`d696329c9de74769127bef25a7a85164b9c10ef9`) and Platform source code remain untouched.
- Implemented atomic v2 `(gateway, issuer, audience, tokenSource)` profiles (`ProfileSnapshot.CurrentVersion = 2`) and `ITokenSource` (`bearer-env`, `bearer-stdin`, `loopback-token`, fail-closed `oidc` refusal), bounded `GET /api/v1/routing/catalog` client (`GatewayCatalogMetadataClient`, 4 MiB cap, closed 4-root/9-op v3 validation, `Cache-Control: no-store`), `[RouteCatalogDeclarationSource]` digest verification in `CatalogBuilder`, connected/offline reconciliation in `CatalogService` and `ExecutionAvailability`, and closed §G schema updates in `ResultDocumentSchema`, CLI, and stdio MCP.
- The normative §G amendment in `Hexalith.McpCli` lives at `_bmad-output/planning-artifacts/prds/prd-mcpcli-2026-09-21/addendum.md` (not `_bmad-output/prds/...`).
- Independent verification in `../mcpcli-story-3-7-slice-1`: `ConnectedDiscoveryTests` 20/20, `TokenSourceTests` 3/3, `SettingsAndRegistrationTests` 56/56, `ProfileStoreTests` 96/96 (4 baseline Windows-only skips), `CliMcpDiscoveryParityTests` 3/3, `Mcp.Tests` 107/107, `Manifest.Tests` 455/455 (zero skips, all `DependencyPolicyTests` green). Implementer full-solution run also passed `Core.Tests` 1033/1033 (5 baseline skips), `Cli.Tests` 815/815 (11 baseline skips), `Analyzers.Tests` 19/19, `Abstractions.Tests` 20/20, and Release `ConformanceHost` build with 0 warnings.
- Review patches (iteration 0, all 33 findings triaged -> 17 grouped patches, 0 deferred, 0 loopbacks): committed at `9db85ec2827cf088059b785c74ed3f254aab7a3c` in `/home/administrator/projects/hexalith/mcpcli-story-3-7-slice-1`, anchored at `refs/hexalith-candidates/story-3-7-slice-1`. Full post-patch verification passed with 0 warnings and 0 failures: `Core.Tests` 1079/1079 (5 baseline OS/perf skips), `Cli.Tests` 831/831 (11 baseline OS skips), `Mcp.Tests` 107/107, `Manifest.Tests` 455/455 (all `DependencyPolicyTests` green), `test_loopback.py` 65/65, `test_live_runner.py` 29/29.

## Spec Change Log

## Review Triage Log

Iteration 0 (2026-12-02): `blind-hunter` (14), `edge-case-hunter` (12), `verification-gap` (7) against `../mcpcli-story-3-7-slice-1` diff `4dea2534..9b30527f`.

| Finding | Claim | Verdict | Route | Evidence |
|---|---|---|---|---|
| BH-1 | `GatewayCatalogMetadataClient.ParseAndValidate` skips recomputing `served.Digest` over served operation fields | high | patch | Verified (`GatewayCatalogMetadataClient.cs:1127`): only checks 64 lowercase hex chars; tampered served fields with a replayed digest pass as `contractDigestMatch: true`. |
| BH-2 | Leading `/` in `EndpointPath` drops gateway URL path prefix | medium | patch | Verified (`GatewayCatalogMetadataClient.cs:986`, `McpCliCoreServiceCollectionExtensions.cs:1466`): `"/api/v1/routing/catalog"` strips path prefixes unlike `EventStoreGatewayClientOptions` (`"api/v1/commands"`). |
| BH-3 | `GatewayCatalogMetadataClient.FetchAsync` misses `IOException` during body streaming | medium | patch | Verified (`GatewayCatalogMetadataClient.cs:1065`): catches only `HttpRequestException`/`TaskCanceledException`; mid-stream TCP reset/EOF escapes as `internal_error`. |
| BH-4 | `BearerStdinTokenSource` uses unbounded `ReadLineAsync`, uncaught `DecoderFallbackException`, ignores extra lines | medium | patch | Verified (`ITokenSource.cs:1807-1847`): `ReadLineAsync` buffers unboundedly before cap check, ignores trailing lines, and `DecoderFallbackException` (`ArgumentException`) escapes `AcquireTokenAsync`. |
| BH-5 | `tokenSource: bearer-stdin` not rejected on `mcp` stdio or `send`/`query --payload -` | high | patch | Verified (`CliRunner.cs:431,502,820-871`): `RunMcpAsync` never rejects `bearer-stdin` (collides with JSON-RPC stdio); `--payload -` drains stdin before token acquisition. |
| BH-6 | Missing visible-ASCII/length validation on `loopback-token` and `bearer-env` causes `FormatException` | medium | patch | Verified (`SettingsResolver.cs`, `ProfileStore.cs`, `ITokenSource.cs`, `StaticBearerTokenHandler.cs:20`): only `IsNullOrWhiteSpace` checked; CR/LF/spaces/non-ASCII throw uncaught `FormatException`. |
| BH-7 | Remote cleartext `http://` accepted for `issuer` | medium | patch | Verified (`ProfileStore.cs:2060-2079`, `SettingsResolver.cs:2465-2483`): `RequiresHttps` checked on `gateway` only, allowing non-loopback `http://` issuers. |
| BH-8 | `SettingsBootstrap.ResolvePresentation` strips connection flags so `list`/`remove`/`use`/`set` silently ignore them | low | patch | Verified (`SettingsBootstrap.cs:47-60`, `CliRunner.cs:568-775`): unlike `rotate-token`, explicit `--gateway`/`--issuer`/`--audience`/`--token-source`/`--token` flags are silently dropped. |
| BH-9 | `CatalogBuilder.ReadVerifiedOperationDigests` skips missing `Operations`, enumerates outside `try/catch`, lacks diagnostic tests | medium | patch | Verified (`CatalogBuilder.cs:260-335`): missing `Operations` silently `continue`s, `foreach` runs outside `try/catch`, null `SourceType` unguarded, diagnostic branches untested. |
| BH-10 | Singleton `CatalogService` captures transient typed `HttpClient`; `HostFactory` assumes `ITokenSource` whenever `Gateway` non-null | medium | patch | Verified (`McpCliCoreServiceCollectionExtensions.cs:1448-1467`, `HostFactory.cs:70-79`): typed transient client captured by singleton; `HostFactory` should also guard `settings.TokenSource is not null`. |
| BH-11 | `DeriveUnknownOperationName` depends on server array order; `localByRouteKey.TryAdd` silently drops duplicate local route keys | low | patch | Verified (`CatalogService.cs:566,572`): raw server order can swap `-2` suffixes across calls; second local op with identical `(kind, domain, wireType)` is silently dropped. |
| BH-12 | `ResultDocumentSchema` omits `servedEligibility: "agent-eligible"` on `digest_mismatch` rule | low | patch | Verified (`ResultDocumentSchema.cs:1565-1573`): `EvaluateConnected` checks eligibility first, so `digest_mismatch` only occurs with `agent-eligible`, but schema admits `UI-only` + `digest_mismatch`. |
| BH-13 | Authenticated gateway `HttpClient` handlers leave `AllowAutoRedirect` enabled | medium | patch | Verified (`HostFactory.cs:72-76`): `SocketsHttpHandler` only disables proxy on `http` and leaves `AllowAutoRedirect = true` on `http`/`https`, following 3xx redirects instead of failing closed. |
| BH-14 | Stale v1 contradictions in `addendum.md:328-334` and missing end-to-end `oidc`/`bearer-stdin`/metadata-error parity tests | medium | patch | Verified (`addendum.md:328-334`): still states a URL may be used without a token and cites legacy `--url` add syntax; end-to-end coverage gaps match VG-2. |
| ECH-1 | Leading slash on `EndpointPath` strips gateway path prefix | medium | patch | Verified (same root cause as BH-2). |
| ECH-2 | Mid-stream `IOException` after 200 OK escapes `FetchAsync` as `internal_error` | medium | patch | Verified (same root cause as BH-3). |
| ECH-3 | Invalid UTF-8 on `bearer-stdin` throws uncaught `DecoderFallbackException` | medium | patch | Verified (same root cause as BH-4). |
| ECH-4 | Unbounded `ReadLineAsync` on `bearer-stdin` buffers arbitrarily large stdin before length check | medium | patch | Verified (same root cause as BH-4). |
| ECH-5 | Invalid characters in `bearer-env`/`loopback-token` throw uncaught `FormatException` in `StaticBearerTokenHandler` | medium | patch | Verified (same root cause as BH-6). |
| ECH-6 | `mcp` stdio + `bearer-stdin` collides on stdin | high | patch | Verified (same root cause as BH-5). |
| ECH-7 | `send`/`query --payload -` + `bearer-stdin` collides on stdin | high | patch | Verified (same root cause as BH-5). |
| ECH-8 | `ProfileStore.RotateToken` checks only `Gateway`, not `Issuer`/`Audience`, during concurrent modification | medium | patch | Verified (`ProfileStore.cs:1981-2020`): concurrent `profile add` changing issuer/audience on same loopback gateway silently writes rotated token to the changed binding. |
| ECH-9 | Remote `http://` issuer accepted alongside `https://` gateway | medium | patch | Verified (same root cause as BH-7). |
| ECH-10 | Lazy `RouteCatalogDeclarationSource.Operations` enumerable throwing during iteration crashes `CatalogBuilder.Build` | medium | patch | Verified (same root cause as BH-9). |
| ECH-11 | Duplicate local `(kind, domain, wireType)` silently dropped by `localByRouteKey.TryAdd` | low | patch | Verified (same root cause as BH-11). |
| ECH-12 | `ResolvePresentation` silently drops malformed connection flags on `list`/`remove`/`use`/`set` | low | patch | Verified (same root cause as BH-8). |
| VG-1 | `CatalogBuilder.ReadVerifiedOperationDigests` rejection/filtering branches untested | medium | patch | Pre-verified: no fixture assembly tests tampered local digest, non-public ingress, duplicate keys, null entry, or throwing `Operations`. |
| VG-2 | `TokenAcquisitionException` catch in `GatewayCatalogMetadataClient` and `oidc`/`bearer-stdin` host wiring untested end-to-end | medium | patch | Pre-verified: deleting `catch (TokenAcquisitionException)` in `FetchAsync` leaves every test green; `ReadDefaultStdinAsync` never exercised through `HostFactory`. |
| VG-3 | 4 MiB streaming cap `ReadBoundedAsync` bypassed by `ByteArrayContent`'s `Content-Length` header in test | medium | patch | Pre-verified: `MetadataExceedingFourMiBFailsClosedAsync` returns at header check before `ReadBoundedAsync`. |
| VG-4 | `DeriveUnknownOperationName` non-kebab wire type, sanitization fallback, and `-2` collision untested | medium | patch | Pre-verified: all tests use kebab `"create-widget"`, bypassing `KebabCase.FromTypeName`, `SanitizeCanonicalPart`, and collision disambiguation. |
| VG-5 | `SettingsResolver` token-source conflict rules (`bearer-stdin`/`oidc` token refusal, `EVENTSTORE_GATEWAY`+`EVENTSTORE_URL`, orphan `EVENTSTORE_TOKEN`) untested | medium | patch | Pre-verified: deleting those four guards leaves `SettingsAndRegistrationTests` and `ConfigCommandTests` green. |
| VG-6 | `SharedHeadBoundaryTests.cs` still uses v1 `EVENTSTORE_URL` and expects unauthenticated request to reach forwarder | medium | patch | Pre-verified: live `[Trait("Category","Integration")]` boundary test fails immediately under v2 atomic resolution. |
| VG-7 | `tools/conformance-vectors/v1/run_loopback.py` and `tools/live-topology/run_live.py` still write v1 profiles and partial `--url`/`EVENTSTORE_URL` | high | patch | Pre-verified: mocked Python unit tests hide immediate `configuration_invalid` breakage on real runs. |

## Verification

**Commands:**
- `dotnet test` in `../mcpcli-story-3-7-slice-1` across `Core.Tests`, `Cli.Tests`, `Mcp.Tests`, and `Manifest.Tests` -- expected: 100% pass, zero skips, `DependencyPolicyTests` and closed output-schema tests green.
- `git status` in `/home/administrator/projects/hexalith/platform` and `references/Hexalith.McpCli` -- expected: `references/Hexalith.McpCli` clean; Platform holds only the spec and `deferred-work.md` updates.
