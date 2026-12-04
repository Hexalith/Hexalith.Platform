---
ticket: 7
status: "in-review"
type: "feature"
v6_key: "3-7-discover-enabled-operations-through-connected-mcpcli"
v6_source: "_bmad-output/implementation-artifacts/spec-3-7-onboard-a-run-scoped-folders-probe-caller.md"
baseline_revision: "f8f2f6963d44b03817143f760aa8c0af46970ea4"
v6_record_status: "done"
title: '3.7: Onboard a run-scoped Folders probe caller'
created: '2026-12-04'
route: 'dispatch'
baseline_commit: 'f8f2f6963d44b03817143f760aa8c0af46970ea4'
story_key: '3-7-discover-enabled-operations-through-connected-mcpcli'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-platform/archive-v6/epic-3-context.md'
  - '{project-root}/docs/contracts/realm-contract-v1.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** A complete local run can generate the McpCli login client, but not a human identity whose signed tenant and command grants let it attempt the Folders probe.

**Approach:** Add opt-in onboarding for one human test caller in the interactive complete Development run. Prove real PKCE sign-in and the exact EventStore gateway admission boundary independently of whole-environment readiness.

## Boundaries & Constraints

**Always:** Bind the identity to the runner-owned realm and synthetic tenant and enroll it in `hexalith-synthetic-admission`. Expose one predictable username and require a caller-supplied password through the Aspire secret parameter `folders-probe-password`, never a default password. Keep the existing public McpCli client, RS256 issuer and audience, and PKCE S256 loopback-only login. Issue only the Folders domain and the exact CreateFolder wire permission to the enrolled human. Other identities must not inherit these grants.

**Never:** Put credential values in import files, descriptors, arguments, or logs. Do not grant the caller a service credential, operator/admin role, wildcard permissions, password grant, or authority to write token attributes. Do not change hosted, individual-module, Works, native-test, or candidate profiles. Tenant membership and Folders organization ACL provisioning remain owner-controlled. This increment does not implement McpCli login/keyring, automate owner provisioning, or mark either story accepted.

## I/O & Edge-Case Matrix

| State | Expected behavior |
|---|---|
| Opt-in absent | Realm behavior stays unchanged and no human or credential resource is added |
| Opt-in with a valid complete Development run and credential | The new caller can sign in and receives only the signed run tenant, Folders domain and exact command grant |
| Opt-in in another profile or without a required credential | Refuse before adding resources, using a constant diagnostic with no credential value |
| Another subject, tenant, route, or unapproved flow | No new grants for another subject; wrong target and unsupported authentication flow are refused |

</frozen-after-approval>

## Code Map

- `src/Hexalith.Platform.Composition/PlatformAppModel.cs` owns `ComposeRun`, profile preflight and `PrepareDevelopment`. Gate `Platform:FoldersProbe:Enabled` before graph mutation on a valid complete interactive Development run with no test, candidate, or qualification attachment. Use the existing run identity and tenant, not a configurable tenant override.
- `src/Hexalith.Platform.Composition/PlatformLocalRealm.cs` owns `PrepareDevelopment`, `PrepareLocal`, `RenderImport` and `PreparedRealm.AddResource`. Thread a typed opt-in through this path. Use the existing Keycloak env-placeholder and secret-parameter pattern, keeping the probe password Keycloak-only. Map only protected subject attributes, not client-wide static grants. Preserve the committed value-free realm contract.
- EventStore's `ClaimsTenantValidator` and `ClaimsRbacValidator` consume `eventstore:tenant`, `eventstore:domain=folders` and the wire-type permission `Hexalith.Folders.Commands.CreateFolder`. Folders' owner declaration identifies CreateFolder as agent-eligible. Folders' `FoldersTenantEventHandler` consumes `UserAddedToTenant`, and its authorization also requires a Folders organization ACL. Keycloak membership alone does not establish either owner-side authorization condition.
- `tests/Hexalith.Platform.Composition.Tests/PlatformLocalRealmLiveTests.cs` already exercises disposable Keycloak browser login and token exchange. Reuse its PKCE helper and the render and resource assertions in `PlatformLocalRealmTests.cs`; run the focused live test with the existing live smoke switch.

## Tasks & Acceptance

- [x] In `PlatformAppModel.cs` and `PlatformLocalRealm.cs`, add the profile gate, one human subject, scoped claims and password binding. Keep owner and operator paths unchanged.
- [x] In `PlatformLocalRealmTests.cs` and `PlatformLocalRealmLiveTests.cs`, test all matrix cases, including actual signed access-token claims, another user, wrong tenant/command, and no secret in rendered artifacts. Exercise the EventStore validators on the resulting claims.
- [x] In `docs/contracts/realm-contract-v1.md`, document opt-in, secret configuration, identity teardown, and owner-side setup. Document Tenants `AddUserToTenant`, waiting for the Folders membership projection, and Folders `InitializeOrganizationAclBaseline` under a separate projected TenantOwner, never the probe caller. Group ownership in the generated realm is not a gateway authorization check.

**Acceptance criteria**

- Given one interactive complete Development run, when the operator opts in and the human signs in via PKCE, then the signed token binds the real subject to that run's issuer, tenant, agent surface, and exact CreateFolder permission without admin or workload authority.
- Given that token and the standard gateway validators, when CreateFolder targets its own tenant it passes gateway admission. When the tenant, route, or identity is outside scope, the same policy refuses the requested grant. Neither outcome claims owner-side or end-to-end Folders acceptance.

## Implementation Notes

- The Builds runner filters arbitrary environment inputs. The opt-in can use the dedicated per-user Development settings store without adding its contents to general host configuration. The password stays a secret parameter bound only to Keycloak.
- Pinned 6.13.1 Release build passed. 80 realm, transport and operator cases, two complete source graph cases, and two isolated live Keycloak/PKCE cases passed with no skips. All fixture containers and temporary workspaces were removed. The tracked test inventory is unchanged.
- Post-review verification passed 88 pinned Release tests with no failures or skips, including two complete source graph cases and two isolated Keycloak/PKCE cases. The live non-admin control persisted an ordinary profile attribute, received Keycloak's read-only refusal for changes to each protected attribute, and then obtained a fresh token with the original grants. The verification workspace and fixture containers were removed. No whole-environment acceptance is claimed.

## Spec Change Log

## Review Triage Log

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| Blind 1. Dedicated setting remains enabled for a second run | Low | Reject | Operator-managed settings persist until cleared, as the runbook states. Each invocation gets a separate realm and subject bound to its own tenant. Consuming a shared setting once adds concurrency and launch-state complexity to the documented opt-in. |
| Blind 2. Run plan cannot attest terminal/TTY state | Low | Reject | The Builds plan distinguishes ordinary run mode from attached test, qualification and publish modes, not how the operator invokes an ordinary run. A separate runner attestation would expand this probe's contract. |
| Blind 3. Bad dedicated store affects unrelated startup | Medium | Patch | The optional JSON provider still throws on malformed JSON before the topology gate. Keep unrelated startup independent of an unreadable optional store. |
| Blind 4. Whitespace in alternate profile flags and incomplete negatives | Medium | Patch | `string.Equals` rejects padded true as a flag match while existing settings parsers accept it, and null-plan tests do not reach the flag check. |
| Blind 5. Documented local-store handoff untested | Medium | Patch | The positive test sets both keys on the builder, and the absence case can observe a developer's real user settings. |
| Blind 6. End-user grant attribute edits untested | High | Patch | The realm test only checks initial token grants. Keycloak's actual account-profile validator needs a boundary test. |
| Blind 7. Route eligibility test uses a constructed operation | Medium | Patch | The isolated test constructs its route policy input. Assert the real selected Folders operation in the complete graph verification too. |
| Blind 8. Failed setup still launches | Medium | Patch | A non-zero exit from the setup subshell does not stop the next statement and can reuse stale inputs. |
| Blind 9. Bare tool command bypasses the repository pin | Medium | Patch | The README resolves the pinned local tool via `dotnet tool run`; a stale global executable could run different code. Include the run-owned issuer receipt path. |
| Edge 1. Keycloak read-only wildcard includes a literal dot | High | Patch | Keycloak 26.6.4 quotes all prefix characters and treats only the trailing asterisk as special. The configured dot means none of the protected grant attributes match. |
| Edge 2. Missing user-settings root can abort unchanged startup | Medium | Patch | The framework path lookup runs before opt-in, so a host without a resolvable local directory needs the same treatment as an absent optional store. |
| Edge 3. Default-off test consumes ambient opt-in | Medium | Patch | The absence test has no builder opt-in override and currently falls back to operator configuration. Cover it with the same isolated store fixture. |
| Edge 4. Failed setup still launches | Medium | Patch | The setup and launch are independent shell commands. Make the launch conditional. |
| Gap 1. User Secrets opt-in not verified | Medium | Patch | No existing test populated the same file loader used by the documented runner flow. |
| Gap 2. Default CI does not verify Keycloak-issued grants | Medium | Patch | The live test is opt-in. Add access-token switch assertions to the registered complete graph check and retain the explicit live smoke, rather than enrolling additional Docker jobs in this slice. |
| Gap 3. Keycloak's read-only profile behavior not verified | High | Patch | The prior binding test reused production constants and only checked starting grants in signed tokens. Assert the live protection after a profile update attempt. |

## Verification

- Run the focused Release realm/composition tests and the isolated Keycloak/PKCE case with `HEXALITH_PLATFORM_LIVE_SMOKE=1` under `run-with-temp`. Wait for teardown. If changing the count of a tracked test selection, synchronize the tuple suite and count checks.

## v6 story contract

As a developer or agent,
I want McpCli to discover exactly the operations the selected environment can execute,
So that I never see or call an operation that environment cannot run.

**Repo:** Hexalith.Platform (integration), Hexalith.McpCli (owner review) · **Covers:** FR-12, AR-46, AR-48, AR-62 · **Prerequisites:** EventStore gateway metadata endpoint; McpCli contract amendments

**Acceptance Criteria:**

**Given** a McpCli profile for the local environment
**When** it is created
**Then** it binds one gateway, issuer, audience and token source, with no mixing or fallback between environments

**Given** connected mode
**When** McpCli discovers operations
**Then** an operation is executable only if the gateway metadata serves it as executable, with a contract-schema digest matching McpCli's Contracts and an eligibility that admits McpCli
**And** McpCli uses the served eligibility, not its bundled copy

**Given** an unknown operation, or one whose contract digest does not match
**When** it is discovered
**Then** it is shown as non-executable
**And** offline contract inspection never marks anything as executable

**Given** a disabled module
**When** discovery runs
**Then** its operations are unavailable, and discovery never enables the module or routes to another environment

## Prior builds

### [spec-3-7-discover-enabled-operations-through-connected-mcpcli.md](../../../archive-v6/spec-3-7-discover-enabled-operations-through-connected-mcpcli.md)

- Original build status: done.
- Recorded baseline: 29d7845c784923ae4c8a03897f8c99b0af9c4252.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `Hexalith.McpCli` discovers operations offline from bundled `*.Contracts`, marks them submittable from a URL alone, and stores plaintext tokens with per-setting source mixing (`flag > env > profile`). Although `Hexalith.EventStore` `5.8.0` already serves `GET /api/v1/routing/catalog`, McpCli never consults gateway metadata, contract-schema digests, or served eligibility, and never binds an environment's connection settings atomically.

**Approach:** In an isolated `Hexalith.McpCli` candidate worktree branched from `origin/main` (`4dea2534`), bind `(gateway, issuer, audience, tokenSource)` atomically behind `ITokenSource`, add a bounded `GET /api/v1/routing/catalog` client, reconcile served operations against `[RouteCatalogDeclarationSource]` `RouteOperationContract.Digest` values in loaded `*.Contracts`, and amend closed §G CLI/MCP discovery schemas to report connected executability accurately.

**Decisions (2026-12-02, `1A + 2B + 3A`):**
- **Scope (`1A`):** Implement Slice 1 in isolated worktree `../mcpcli-story-3-7-slice-1` from `origin/main` (`4dea2534`), kept by `refs/hexalith-candidates/story-3-7-slice-1`; keep `references/Hexalith.McpCli` and Platform code untouched. Slice 2 (OIDC PKCE + OS keyring + source-mapped `ModuleAssemblyManifest.targets`) and Slice 3 (Platform profile descriptor + local-realm dev user + live 7-module run) are recorded in `deferred-work.md`.
- **Auth (`2B`):** Bind `(gateway, issuer, audience, tokenSource)` atomically from one source with zero cross-environment mixing/fallback; refuse plaintext tokens for non-loopback gateways; expose `ITokenSource` with local non-hosted token acquisition (`bearer-env` / `bearer-stdin` / loopback token) and fail cleanly if `oidc` login is requested before Slice 2.
- **Discovery output (`3A`):** Amend closed §G schemas (`OperationSummary`, `OperationDescriptionDocument`) replacing `submittable`/`reason` with `executable`, `nonExecutableReason` (`offline`, `not_served`, `digest_mismatch`, `eligibility_denied`, `unknown_operation`, `read_only`), `servedEligibility`, and `contractDigestMatch`. Connected `modules`/`operations` list only gateway-served public operations (omitting disabled modules); `describe` on a disabled-module operation returns `executable: false`, `nonExecutableReason: "not_served"`; offline inspection always returns `executable: false`, `nonExecutableReason: "offline"`.

**Decision (approved follow-up):** Keep known canonical module and operation names unchanged. Group gateway-only operations under separate, stable, clearly labeled routing-domain names such as `gateway-domain-party`, even when a verified local module uses that domain. Do not infer ownership. Reconcile command aliases only when the matching local owner route explicitly admits the local discriminator. Preserve the digest and served eligibility gates, and do not change the gateway schema or the execution path.

**Decision (approved ambiguity follow-up):** In connected discovery, `describe` on a bundled name that ambiguously claims a served route returns the existing `catalog_invalid` error with a fixed message. Keep the route discoverable and non-executable under its gateway-only name. Keep `not_served` for absent routes, offline behavior unchanged, and the closed CLI/MCP schema unchanged.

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
| Owner-declared command alias | Served command uses an owner's canonical short discriminator; the loaded Contracts uses its admitted fully qualified discriminator | Reconcile to the unchanged local operation name, and evaluate the verified operation digest and served eligibility normally | Never infer ownership or accept a global short-name match |
| Gateway-only grouping | The gateway serves an unmatched route in the same domain as a matched route, or a domain resembles a local module name | Use a separate deterministic gateway-domain group and preserve the gateway-only description and refusal | Do not merge the group into a known or disabled module |
| Ambiguous bundled bindings | Two bundled descriptors claim a served route but cannot be uniquely associated with it | Keep the served route visible as non-executable under its gateway-only name | Describing either ambiguous bundled name returns `catalog_invalid`; describing a genuinely absent route still returns `not_served` |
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

Approved follow-up:
- `src/Hexalith.McpCli.Core/Catalog/CatalogBuilder.cs` and `OperationDescriptor.cs` -- Keep the exact match behavior, but also attach canonical discovery identity when the same attributed owner source's verified operation has a unique, corresponding `Routes` declaration with the same route ID, kind, routing domain, canonical discriminator, and version. Reuse EventStore Contracts' `CommandDiscriminatorCompatibility.Matches` for explicitly declared command aliases and continue to send the original local wire name on execution. No new dependencies.
- `src/Hexalith.McpCli.Core/Catalog/CatalogService.cs` -- Use the verified canonical discovery identity on the alias path, retain fail-closed handling for ambiguity, and keep gateway-only group names distinct from all local module names and each other. Preserve the closed MCP/CLI result shapes.
- `tests/Hexalith.McpCli.Core.Tests/ConnectedDiscoveryTests*.cs`, `tests/Hexalith.McpCli.Cli.Tests/CliMcpDiscoveryParityTests.cs`, and `README.md` -- Cover the owner-authorized short-name case, undeclared short names, digest or eligibility refusals, shared-domain grouping, and unchanged local names. Replay the captured Story 3.3 Parties discovery response locally without treating it as live acceptance.

Approved ambiguity and pending integration follow-up (all paths in the same isolated owner worktree):
- `CatalogService.FetchAndReconcileAsync` and `DescribeAsync` -- Retain the requested bundled name's effective claim through exact or route-ID-qualified alias reconciliation, including duplicate literal bindings. When that claim actually reaches a served ambiguous key, return the existing closed `catalog_invalid` error with a fixed message. Keep gateway-only projection, literal fallback, eligibility, digest and execution unchanged. Observe cancellation after fetch, during reconciliation, and before connected success.
- `GatewayCatalogMetadataClient.ParseAndValidate` -- Keep kind in the validated row and digest, but share the uniqueness namespace between public commands and queries for `(domain, messageType)`, as EventStore does. Verify the cross-kind duplicate, independently malformed root digest, exact and alias ambiguity, absent-route fallback, and post-fetch cancellation in `ConnectedDiscoveryTests*.cs`.
- `ITokenSource.cs` and a private stdin I/O helper -- Keep the bounded strict decoder, exclusive single read, one-token-to-EOF rule, and failure latch. Make actual Linux redirected pipe reads cancellable without changing inherited descriptor flags or stranding a blocking reader. Cover the open pipe with a synthetic credential and verify no dispatch or disclosure. `CliRunner.cs` and `ConfigCommandTests.cs` -- Resolve the protected profile path only when output needs it, translate unsafe/invalid profile-home configuration to the existing safe `configuration_invalid`, and preserve output preflight before metadata.
- `scripts/smoke-paired-tool.py` and `scripts/tests/test_paired_smoke.py` -- Exercise authenticated connected discovery in the installed package against a private loopback v3 fixture, keeping offline capture bytes and receipt compatibility. Assert credential redaction on both retained channels for completed and timed-out processes. `SharedHeadBoundaryTests.cs` -- Record an HTTP status only for an observed gateway response.
- `CliMcpDiscoveryParityTests.cs` and its process harness -- Exercise a connected executable TSV row and the regular-file payload/stdin identity guard on each supported desktop OS. Keep Linux-only descriptor alias cases conditional. `README.md`, the §G addendum, and `tools/inventory-coverage/v1/README.md` -- Explain the fixed ambiguity response, metadata surface requirement and pre-execution discovery check, and name the current async coverage API.

## Tasks & Acceptance

**Execution:**
- [x] Create candidate worktree `../mcpcli-story-3-7-slice-1` from `references/Hexalith.McpCli` `origin/main` (`4dea2534`) and anchor `refs/hexalith-candidates/story-3-7-slice-1`.
- [x] `src/Hexalith.McpCli.Core/Settings/{ConnectionProfile,ProfileSnapshot,ProfileStore,SettingsInput,ResolvedSettings,SettingsResolver,ITokenSource}.cs` -- Implement atomic v2 profile storage, single-source resolution, hosted plaintext refusal, and `ITokenSource`.
- [x] `src/Hexalith.McpCli.Core/Catalog/{GatewayCatalogMetadataClient,CatalogBuilder,OperationDescriptor,ICatalog,CatalogService,ExecutionAvailability,OperationSummary,OperationDescriptionDocument}.cs` -- Implement bounded metadata client, `[RouteCatalogDeclarationSource]` digest verification, and connected/offline discovery reconciliation.
- [x] `src/Hexalith.McpCli.Core/Serialization/ResultDocumentSchema.cs` & `McpCliCoreServiceCollectionExtensions.cs` -- Update closed §G schemas and DI wiring.
- [x] `src/Hexalith.McpCli/{Hosting,Cli}/*` & `src/Hexalith.McpCli.Mcp/McpToolHandlers.cs` -- Wire atomic profile flags/verbs, `ITokenSource` handler, and async discovery across CLI and stdio MCP.
- [x] `_bmad-output/prds/prd-mcpcli-2026-09-21/addendum.md` -- Record versioned §G connected-discovery amendment.
- [x] `tests/Hexalith.McpCli.{Core,Cli,Mcp,Manifest}.Tests/` -- Cover all I/O matrix cases, CLI/MCP parity, closed schemas, and `DependencyPolicyTests`.

- [x] Apply and verify the approved owner-alias reconciliation and separate gateway-only groups in the isolated McpCli worktree. Preserve the already-verified profile/token edits. Do not take on the other integration review items in this follow-up.
- [x] Apply and verify the approved ambiguity behavior and remaining Slice 1 integration fixes listed above. Keep the prior verified candidate as the local baseline. Do not advance to Slices 2 or 3, change Platform code or gitlinks, publish, or present local checks as candidate acceptance.

**Acceptance Criteria:**
- Given a local profile in `Hexalith.McpCli`, when settings resolve, then gateway, issuer, audience, and token source bind atomically from one source with no mixing or fallback.
- Given connected discovery against `GET /api/v1/routing/catalog` on CLI and stdio MCP, when operations are listed or described, then only served public operations with matching `RouteOperationContract.Digest` and served `eligibility == "agent-eligible"` report `executable: true`; non-agent-eligible, digest-mismatched, and unknown operations report `executable: false` with exact closed reasons.
- Given offline inspection or a disabled module, when discovery runs, then offline marks every operation `executable: false` (`offline`), and disabled modules are omitted from connected lists and reported `executable: false` (`not_served`) on `describe` without enabling or rerouting.
- Given connected metadata serving a route with ambiguous local bindings, when either ambiguous bundled operation is described, then both heads return the existing fixed `catalog_invalid` error and the gateway-only discovery row stays non-executable. Given no served route for those bindings, the bundled descriptions still report `not_served`.

### Review Findings

Connected-discovery group, 2026-12-03. Reviewed McpCli `4dea2534..9db85ec2` across 17 files (+2,309/−121) against the frozen Slice 1 spec and Epic 3 context. All four layers reported. The remaining review groups are profile/token binding and CLI/MCP integration.

The Administrator resolved the output-contract decision and chose to leave all 13 patches open as action items. No candidate code changed.

The resumed build applied and verified all 13 connected-discovery patches locally. Profile/token binding and CLI/MCP integration still require review.

- [x] [Review][Patch] Omit the envelope from gateway-only descriptions in both CLI and MCP. For `unknown_operation`, keep the served request schema and closed refusal fields. All other successful descriptions still require the envelope. [src/Hexalith.McpCli.Core/Catalog/CatalogService.cs:384]
- [x] [Review][Patch] Bound the metadata body read and return `gateway_unavailable` on deadline expiry while preserving caller cancellation [src/Hexalith.McpCli.Core/Catalog/GatewayCatalogMetadataClient.cs:160]
- [x] [Review][Patch] Allow connected discovery with no usable local operations, including at MCP startup, without weakening offline, strict-mode, or execution rules [src/Hexalith.McpCli.Core/Catalog/CatalogService.cs:21]
- [x] [Review][Patch] Validate wire domains with EventStore's grammar and keep canonical display naming separate [src/Hexalith.McpCli.Core/Catalog/GatewayCatalogMetadataClient.cs:267]
- [x] [Review][Patch] Normalize malformed Unicode to `invalid_metadata` without exposing decoder details [src/Hexalith.McpCli.Core/Catalog/GatewayCatalogMetadataClient.cs:330]
- [x] [Review][Patch] Enforce EventStore's v3 maximum generation and operation count before processing entries [src/Hexalith.McpCli.Core/Catalog/GatewayCatalogMetadataClient.cs:234]
- [x] [Review][Patch] Keep generated gateway-only operation names bound to the same route as catalog membership changes [src/Hexalith.McpCli.Core/Catalog/CatalogService.cs:260]
- [x] [Review][Patch] Normalize expected reflection and schema lifetime failures into owner-declaration diagnostics [src/Hexalith.McpCli.Core/Catalog/CatalogBuilder.cs:284]
- [x] [Review][Patch] Correct and validate the sample owner route declarations used by discovery parity tests [tests/Hexalith.McpCli.Sample.Contracts/SampleCatalogDeclarations.cs:27]
- [x] [Review][Patch] Update CLI and MCP discovery documentation for gateway requests, the new output fields, and metadata errors [README.md:650]
- [x] [Review][Patch] Make the discovery subprocess test drain both output streams and guarantee bounded child teardown [tests/Hexalith.McpCli.Cli.Tests/CliMcpDiscoveryParityTests.cs:315]
- [x] [Review][Patch] Have size-limit tests assert how much of the response body was actually opened or read [tests/Hexalith.McpCli.Core.Tests/ConnectedDiscoveryTests.cs:234]
- [x] [Review][Patch] Cover rejection of duplicate served route IDs and reconciliation keys at the HTTP parser boundary [tests/Hexalith.McpCli.Core.Tests/ConnectedDiscoveryTests.cs:212]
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

#### Profile & token binding group (2026-12-03)

Reviewed McpCli `4dea2534..f0e32b76` across 15 files (`+1,863 / −544`) against the frozen Slice 1 spec and Epic 3 context. All four layers reported (Blind Hunter: 13, Edge Case Hunter: 6, Verification Gap: 5 gaps + 2 other, Acceptance Auditor: 0). The remaining unreviewed group is CLI/MCP integration, runners & smoke (45 files).

The Administrator resolved the profile-read decision (defer `_readProfile()` into the profile/offline branch) and chose to leave all 17 patches open as action items. No candidate code changed.

The resumed build applied all 17 profile and token binding patches in the isolated McpCli worktree. A fresh Release snapshot built with zero warnings and errors. All six unit suites passed with 2,609 passing tests and 16 baseline skips, including CLI/MCP discovery parity, the Linux credential-input terminal scenario, the metadata refusals, and dependency policy. Focused reruns passed 65 connected discovery cases, 23 CLI/MCP parity cases, and 124 dependency policy cases, all without skips. This is local verification only.

- [x] [Review][Patch] Defer `_readProfile()` in `SettingsResolver.Resolve` into the profile/offline branch so self-contained atomic flag and environment invocations succeed independently of on-disk `mcpcli.json` state (decision resolved by Administrator) [src/Hexalith.McpCli.Core/Settings/SettingsResolver.cs:48]
- [x] [Review][Patch] Latch terminal failed stdin reads in `BearerStdinTokenSource` so a second `AcquireTokenAsync` call cannot consume unread tail bytes of a rejected input as a valid bearer token [src/Hexalith.McpCli.Core/Settings/ITokenSource.cs:134]
- [x] [Review][Patch] Disable HTTP proxies in `HostFactory` for all loopback gateways (`SettingsResolver.IsLoopbackTokenAllowed`), not only `http` scheme URLs [src/Hexalith.McpCli/Hosting/HostFactory.cs:72]
- [x] [Review][Patch] Reject whitespace, control characters, and empty `@` userinfo delimiters in `SettingsResolver.IsAbsoluteHttpUri` [src/Hexalith.McpCli.Core/Settings/SettingsResolver.cs:435]
- [x] [Review][Patch] Restore `JsonSerializer.Serialize` redaction assertions on `SettingsInput` and `ResolvedSettings` and add `ToString()`/`JsonSerializer` redaction tests for `TokenAcquisitionResult` and `TokenAcquisitionException` [tests/Hexalith.McpCli.Core.Tests/SettingsAndRegistrationTests.cs:500]
- [x] [Review][Patch] Add a `bearer-stdin` PTY test in `profile-token-terminal.py` verifying unredirected stdin fails closed with `unauthorized` [tests/Hexalith.McpCli.Cli.Tests/profile-token-terminal.py:166]
- [x] [Review][Patch] Add tests verifying `ProfileStore.ValidateAdd` / `config profile add --token-input` rejects non-`loopback-token` sources upfront before prompting or touching the profile file [tests/Hexalith.McpCli.Cli.Tests/ConfigCommandTests.cs:481]
- [x] [Review][Patch] Extend management-verb environment isolation tests to set invalid/partial `EVENTSTORE_GATEWAY`, `EVENTSTORE_ISSUER`, `EVENTSTORE_AUDIENCE`, and `EVENTSTORE_TOKEN_SOURCE` [tests/Hexalith.McpCli.Cli.Tests/ConfigCommandTests.cs:3775]
- [x] [Review][Patch] Add a resolution test verifying flag-supplied `bearer-env` captures `EVENTSTORE_TOKEN` with `Sources["token"] == "EVENTSTORE_TOKEN"` [tests/Hexalith.McpCli.Core.Tests/SettingsAndRegistrationTests.cs:526]
- [x] [Review][Patch] Update `ConfigCommandTests.CurrentNamesInvalidProfileAllowlistSourceAsync` from a stale v1 fixture to a valid v2 profile so it exercises `allowedExtensions` validation again [tests/Hexalith.McpCli.Cli.Tests/ConfigCommandTests.cs:1139]
- [x] [Review][Patch] Update `ProfileStoreTests.HostileTargetsFailWithoutMutation` fixtures to v2 base fields for unknown-field/extra-root/duplicate-key cases and `version: 3` for unsupported version [tests/Hexalith.McpCli.Core.Tests/ProfileStoreTests.cs:548]
- [x] [Review][Patch] Add rotation-TOCTOU test for `tokenSource` changing from `loopback-token` to `bearer-env` with unchanged `(gateway, issuer, audience)` and tighten `configuration_invalid` message assertions [tests/Hexalith.McpCli.Core.Tests/TokenSourceTests.cs:188]
- [x] [Review][Patch] Use `volatile` (or `Volatile.Read`/`Volatile.Write`) on the double-checked cached token field in `BearerStdinTokenSource` [src/Hexalith.McpCli.Core/Settings/ITokenSource.cs:134]
- [x] [Review][Patch] Reject leading/trailing whitespace in `SettingsResolver.IsValidAudience` and include the 256-character cap in audience error messages [src/Hexalith.McpCli.Core/Settings/SettingsResolver.cs:450]
- [x] [Review][Patch] Distinguish legacy v1 profile documents in `ProfileStore.Read` with an actionable message explaining that v1 is retired and how to recreate v2 profiles [src/Hexalith.McpCli.Core/Settings/ProfileStore.cs:103]
- [x] [Review][Patch] Reject non-null `profile.Token` when `tokenInputPending` is true in `ProfileStore.ValidateProfile`, remove the redundant blank-token check, and remove stale `"with a token"` gateway wording [src/Hexalith.McpCli.Core/Settings/ProfileStore.cs:500]
- [x] [Review][Patch] Add positive `EVENTSTORE_URL` alias resolution coverage and `BearerStdinTokenSource` boundary/concurrency/empty/BOM/cancellation unit tests [tests/Hexalith.McpCli.Core.Tests/TokenSourceTests.cs:52]

| ID | Layer | Verdict | Evidence and routing |
|---|---|---|---|
| 1 | Blind Hunter | medium | `_acquired` is only set on success; after partial stdin consumption on failure, a second `AcquireTokenAsync` call reads unread tail bytes and can accept them as a valid token. Patch. |
| 2 | Blind Hunter | low | `_acquired` is read outside `_gate` without `volatile`; direct `volatile` fix (skipping `IDisposable` since `SemaphoreSlim.AvailableWaitHandle` is never allocated). Patch. |
| 3 | Blind Hunter | medium | `HostFactory` disables `UseProxy` only for `http` scheme, leaving `HTTPS_PROXY` active for `https://` loopback gateways permitted by `IsLoopbackTokenAllowed`. Patch. |
| 4 | Blind Hunter | medium | `_readProfile()` runs before `hasFlagConnection`/`hasEnvConnection`, blocking self-contained flag/env runs when a v1/corrupt `mcpcli.json` exists even though `snapshot` is unused. Decision resolved by Administrator: defer `_readProfile()` to the profile/offline branch. Patch. |
| 5 | Blind Hunter | medium | Verified in .NET 11: `Uri.TryCreate` accepts surrounding whitespace, `\r\n`, `\t`, and `https://@host/` (`UserInfo == ""`), persisting raw strings into `mcpcli.json` and `ToString()`. Patch. |
| 6 | Blind Hunter | low | `IsValidAudience` accepts leading/trailing `' '` (risking silent JWT `aud` mismatch) and error messages omit the 256-char limit. Patch. |
| 7 | Blind Hunter | low | `ProfileStore.Read` rejects v1 with a generic message without telling upgrading operators v1 is retired or how to recover. Patch. |
| 8 | Blind Hunter | low | `ValidateProfile` skips token checks when `tokenInputPending == true` even if `profile.Token` is non-null, leaves dead line 526, and emits stale `"with a token"` wording on tokenless sources. Patch. |
| 9 | Blind Hunter | false | See Rejected. |
| 10 | Blind Hunter | low | See Rejected. |
| 11 | Blind Hunter | medium | Baseline `4dea2534` had `JsonSerializer.Serialize` redaction assertions on `SettingsInput` and `ResolvedSettings` that this diff deleted; `TokenAcquisitionResult` also lacks redaction tests. Patch. |
| 12 | Blind Hunter | low | Four integration sub-claims exist in `CliMcpDiscoveryParityTests.cs` (refuted); positive `EVENTSTORE_URL` alias and `BearerStdinTokenSource` boundary/concurrency/empty/BOM/cancellation tests are missing. Patch. |
| 13 | Blind Hunter | medium | `RotateToken` TOCTOU when `tokenSource` changes with identical `(gateway, issuer, audience)` (`ProfileStore.cs:265`) is untested, and `SettingsAndRegistrationTests` only asserts `configuration_invalid`. Patch. |
| 14 | Edge Case Hunter | medium | Same root cause as 1 (unlatched failed stdin reads). Patch. |
| 15 | Edge Case Hunter | medium | Same root cause as 5 (whitespace/control characters accepted by `Uri.TryCreate`). Patch. |
| 16 | Edge Case Hunter | medium | Same root cause as 5 (empty `@` userinfo bypasses `parsed.UserInfo.Length > 0`). Patch. |
| 17 | Edge Case Hunter | medium | Same root cause as 3 (`HTTPS_PROXY` enabled for HTTPS loopback gateways). Patch. |
| 18 | Edge Case Hunter | low | Same root cause as 8 (`ValidateAdd(..., tokenInput: true)` with non-null `profile.Token`). Patch. |
| 19 | Edge Case Hunter | medium | Same root cause as 11 (deleted `JsonSerializer.Serialize` redaction assertions). Patch. |
| 20 | Verification Gap | medium | Pre-verified: `!Console.IsInputRedirected` in `BearerStdinTokenSource.ReadDefaultStdinAsync` has no PTY test. Patch. |
| 21 | Verification Gap | medium | Pre-verified: `ValidateAdd` pre-input rejection of `--token-input` for non-`loopback-token` profiles is untested. Patch. |
| 22 | Verification Gap | medium | Pre-verified: `SettingsBootstrap.ResolvePresentation` stripping of `EVENTSTORE_GATEWAY`/`ISSUER`/`AUDIENCE`/`TOKEN_SOURCE` is untested. Patch. |
| 23 | Verification Gap | medium | Pre-verified: flag-supplied `bearer-env` capturing `EVENTSTORE_TOKEN` is untested. Patch. |
| 24 | Verification Gap | medium | Pre-verified (same root cause as 11): deleted JSON redaction checks and missing `TokenAcquisitionResult` redaction checks. Patch. |
| 25 | Verification Gap | medium | Verified: `CurrentNamesInvalidProfileAllowlistSourceAsync` uses `"version":1` and fails on version check before reaching `allowedExtensions`. Patch. |
| 26 | Verification Gap | medium | Verified: `HostileTargetsFailWithoutMutation` uses `"version":1` on parser-defense cases (masking parser regressions) and `"version":2` instead of `"version":3`. Patch. |

##### Rejected (Profile & token binding group)

- 9 (Blind Hunter, false). `SettingsResolver.ResolveAtomicConnection` already validates `TokenSourceKinds.IsValid(rawTokenSource)` at line 305, restricting `tokenSource` to the exact four handled constants; a `default:` arm is unreachable today.
- 10 (Blind Hunter, low). Partially refuted: `CliMcpDiscoveryParityTests.cs:527-542` directly unit-tests `StaticBearerTokenHandler` malformed-token rejection. The remaining constructor null guard is on an `internal` class only constructed via `GetRequiredService<ITokenSource>()`, which does not warrant adding an unreached guard.

#### CLI/MCP wiring & tests group (Group 3A, 2026-12-03)

Reviewed McpCli `4dea2534..a223dcfd` across 30 files (`+587 / −255`, 1,820 diff lines) against the frozen Slice 1 spec and Epic 3 context. All four layers reported (Blind Hunter: 14, Edge Case Hunter: 5, Verification Gap: 3, Acceptance Auditor: 0). Remaining unreviewed follow-up groups: Group 3B (scripts, conformance/live runners & docs, 9 files) and Group 3C (CLI integration, config & discovery parity tests, 16 files).

The Administrator chose to leave all 6 patches open as action items. No candidate code changed.

- [x] [Review][Patch] Inspect fd 0 directly via `SafeFileHandle(0, ownsHandle: false)` (`fstat` / `statx(..., AT_EMPTY_PATH)`) in `OutputFileType.IsStandardInput` on Unix instead of path-based `/dev/fd/0` and `/proc/self/fd/0`, treating `EBADF` (closed stdin) as `false` [src/Hexalith.McpCli/Cli/OutputFileType.cs:55]
- [x] [Review][Patch] Restore `BoundaryHeads.AssertDocument(..., isError: true)`, `error.message`, and `HeadDiagnostics.AssertNoGateway(..., process: true)` assertions on the `missing-token` local-refusal branch in `SharedHeadBoundaryTests` (and `BoundaryProcessHarnessTests`), and clear dead `Status: 401` / `Reason` constants from the `missing-token` tuple [tests/Hexalith.McpCli.Integration.Tests/SharedHeadBoundaryTests.cs:68]
- [x] [Review][Patch] Add direct `OperationExecutor.ExecuteAsync` unit tests in `ExecutionFailureTests` throwing `TokenAcquisitionException` for both commands and queries (`unauthorized` and `oidc` `configuration_invalid`) asserting exact serialized `OperationError` JSON (`code` + `message`) and single gateway call [tests/Hexalith.McpCli.Core.Tests/ExecutionFailureTests.cs:25]
- [x] [Review][Patch] Validate a real connected `read_only` `describe_operation` document in `McpOutputSchemaTests.GatewayAndAvailabilityErrorsValidateAsync` (`hasUrl: true, readOnly: true`) and cover `gateway_unavailable`, `unauthorized`, and `invalid_metadata` in `ErrorCodesDiscriminateTheirDocumentShapesAsync` [tests/Hexalith.McpCli.Mcp.Tests/McpOutputSchemaTests.cs:274]
- [x] [Review][Patch] Add cancellation-propagation tests in `McpExecutionTests` for MCP discovery tools (`list_modules`, `list_operations`, `describe_operation`) verifying `CancellationToken` forwarding to `ICatalog` and `OperationCanceledException` propagation [tests/Hexalith.McpCli.Mcp.Tests/McpExecutionTests.cs:24]
- [x] [Review][Patch] Add caller-cancellation tests in `ExecutionFailureCommandTests` for connected CLI discovery commands (`modules`, `operations`, `describe`) verifying exit `130`, empty stdout, and single gateway request [tests/Hexalith.McpCli.Cli.Tests/ExecutionFailureCommandTests.cs:55]

| ID | Layer | Verdict | Evidence and routing |
|---|---|---|---|
| 1 | Blind Hunter | high | On macOS `stat("/dev/fd/0")` inspects the `devfs` character device (`OutputTargetKind.Device`) rather than the redirected regular file's dev/ino, always returning `false` and defeating `--payload @<file>` stdin separation; on Linux `/proc/self/fd/0` breaks under `PR_SET_DUMPABLE=0` or missing `/proc`. Patch. |
| 2 | Blind Hunter | false | See Rejected. |
| 3 | Blind Hunter | low | See Rejected. |
| 4 | Blind Hunter | low | See Rejected. |
| 5 | Blind Hunter | low | See Rejected. |
| 6 | Blind Hunter | false | See Rejected. |
| 7 | Blind Hunter | medium | Confirmed gap: zero Core unit tests cover `OperationExecutor.ExecuteAsync` catching `TokenAcquisitionException` (same root cause as 20). Second sub-claim (`catalog_empty` vs `unknown_operation` on execution with 0 local contracts) is disproved: spec explicitly preserves execution rules. Patch. |
| 8 | Blind Hunter | false | See Rejected. |
| 9 | Blind Hunter | false | See Rejected. |
| 10 | Blind Hunter | medium | Splitting `scenario.Token is null` out of `AssertGatewayRefusal` dropped CLI exit code `2`, MCP `IsError`, text/structured parity, `error.message`, and `HeadDiagnostics.AssertNoGateway`, and left dead `Status: 401`/`Reason` metadata on `missing-token`. Patch. |
| 11 | Blind Hunter | medium | Keeping `Settings(hasUrl: false, readOnly: true)` makes both operations return `offline` under v2, so `GatewayAndAvailabilityErrorsValidateAsync` no longer validates a real connected `read_only` `describe_operation` document; `ErrorCodesDiscriminateTheirDocumentShapesAsync` omits the 3 new error codes on advertised MCP schemas. Patch. |
| 12 | Blind Hunter | false | See Rejected. |
| 13 | Blind Hunter | low | See Rejected. |
| 14 | Blind Hunter | false | See Rejected. |
| 15 | Edge Case Hunter | low | See Rejected. |
| 16 | Edge Case Hunter | false | See Rejected. |
| 17 | Edge Case Hunter | false | See Rejected. |
| 18 | Edge Case Hunter | medium | Same root cause as 1: path-based `/proc/self/fd/0` lookup fails with `IOException` on restricted `/proc` or closed fd 0 (`EBADF`) and returns `Missing` without `/proc`. Patch. |
| 19 | Edge Case Hunter | medium | Same root cause as 10: removed `AssertGatewayRefusal` dropped CLI exit code `2`, MCP `IsError`, and text/structured parity checks on `missing-token`. Patch. |
| 20 | Verification Gap | medium | Pre-verified: no Core unit test covers `OperationExecutor.cs:43-46` (`TokenAcquisitionException` forwarding for command/query, `error.message`, and `oidc` `configuration_invalid`), and `BoundaryProcessHarnessTests.cs:192-198` / `SharedHeadBoundaryTests.cs:68-77` only check `error.code == "unauthorized"`. Patch. |
| 21 | Verification Gap | medium | Pre-verified: `McpExecutionTests` only tests cancellation on `send_command`; dropping `cancellationToken` in `McpToolHandlers.cs:18,40,56` or `GuardAsync` passes every test. Patch. |
| 22 | Verification Gap | medium | Pre-verified: `ExecutionFailureCommandTests` only tests cancellation on `send`; dropping `token` in `CliRunner.cs:334,367,393` passes every test. Patch. |

##### Rejected (Group 3A)

- 2 (Blind Hunter, false). On Windows, a closed or absent stdin handle returns `IsInvalid == true` or `GetFileType == 0`, so `Inspect(handle)` is never invoked; if `GetFileType == 1` (`FILE_TYPE_DISK`) and `GetFileInformationByHandle` fails, failing closed protects stdin separation rather than silently bypassing it. `GetStdHandle` has no A/W alias and its last error is unread.
- 3 (Blind Hunter, low). Embedded NUL bytes in `@path` cannot be passed via OS `argv` (`execve`/`CreateProcess`), so adding a NUL guard only affects synthetic in-process calls; the generic `"Unable to read the payload file."` message is intentional and pinned by `CliMcpDiscoveryParityTests.cs:524`.
- 4 (Blind Hunter, low). Simultaneous unwritable `--output` and `--strict` catalog diagnostics rarely coincide, both fail locally with exit `2` and zero gateway requests, and reordering would add a preflight callback parameter to the public `ICatalog` interface.
- 5 (Blind Hunter, low). Pre-existing recursive global operator flags on `list`/`remove`/`use`/`set` are unlikely to cause harm and would require new guards across four verbs; per-field missing-flag messages in `AddProfileAsync` are intentional and pinned by `ConfigCommandTests.cs:2376,3054,3064`.
- 6 (Blind Hunter, false). `AddMcpCliCore` accepts `ResolvedSettings` produced by `SettingsResolver`, which enforces absolute query/fragment-free `Gateway` URIs and atomic 4-tuples; in offline mode `CatalogService` short-circuits on `!availability.HasGatewayUrl` before touching `IGatewayCatalogMetadataClient`, matching `IEventStoreGatewayClient`, and hypothetical invalid inputs already fail loudly.
- 8 (Blind Hunter, false). The 5-column TSV format (`NAME\tKIND\tEXECUTABLE\tREASON\tDESCRIPTION`) is the intentionally documented and tested compact table summary (`README.md:663`, `CliOutputContractTests.cs:1157`); full fields (`servedEligibility`, `contractDigestMatch`) are provided in default JSON output and `describe`.
- 9 (Blind Hunter, false). MCP tool descriptions are concise summaries under the 8,000-character advertisement budget (`McpOutputSchemaTests.cs:33`), while the advertised JSON `OutputSchema` is the normative contract for conditional `envelope` omission on non-executable `unknown_operation`.
- 12 (Blind Hunter, false). `McpProtocolTests.cs:133-134,156` already asserts full `JsonElement.DeepEquals` between MCP responses and `ICatalog` documents, whose fields (`servedEligibility`, `contractDigestMatch`, `executable`, `nonExecutableReason`) are pinned by `ConnectedDiscoveryTests` and `ResultDocumentSchemaTests`.
- 13 (Blind Hunter, low). `InventoryCoverageGate` is a test-only helper whose `ICatalog` is always an offline `CatalogService` or completed mock `Task.FromResult` (zero async I/O), and making it async would cascade across `EnrolledInventoryCoverageGate`, `ConformanceHost`, and ~20 synchronous test methods for negligible benefit.
- 14 (Blind Hunter, false). Literal issuer/audience assertions in `TopologyLaunchTests.cs:402-404` independently detect drift in `TopologyConfiguration`, and `StdioGateway.cs:40-42` produces identical digest and `JsonElement` values in a test fixture with zero behavioral harm.
- 15 (Edge Case Hunter, low). `null` `call.Operation` does not throw unhandled `NullReferenceException` (caught at `OperationExecutor.cs:51` as `internal_error`), and both CLI (`CliRunner.cs:419,508`) and MCP (`McpCliMcpServiceCollectionExtensions.cs:74-83`) reject null/whitespace before `ExecuteAsync`, so adding an executor guard addresses an unreachable state for real callers.
- 16 (Edge Case Hunter, false). Same refutation as 6: `SettingsResolver.IsAbsoluteHttpUri` guarantees `ResolvedSettings.Gateway` is an absolute HTTP(S) URI without query or fragment, and relative URIs already fail loudly.
- 17 (Edge Case Hunter, false). Same refutation as 6: `CatalogService` short-circuits on `!availability.HasGatewayUrl` in offline mode, so `IGatewayCatalogMetadataClient.FetchAsync` is never called offline, and direct misuse fails loudly.

#### Scripts, conformance/live runners & docs group (Group 3B, 2026-12-03)

Reviewed McpCli `4dea2534..a223dcfd` across 9 files (`+665 / −176`, 1,528 diff lines) against the frozen Slice 1 spec and Epic 3 context. All four layers reported (Blind Hunter: 12, Edge Case Hunter: 6, Verification Gap: 2 gaps + 1 other, Acceptance Auditor: 2). Remaining unreviewed follow-up group: Group 3C (CLI integration, config & discovery parity tests, 16 files).

The Administrator chose to leave all 15 patches open as action items. No candidate code changed.

- [x] [Review][Patch] Fix `exposes_fixture_credential` so JSON-escaped fixture credentials inside `Bearer `, JWT, PEM, or private-key fields are still detected (rather than comparing equal after generic `_BEARER`/syntactic redaction), and add an escaped `Bearer ` leak test in `scripts/tests/test_paired_smoke.py` [scripts/smoke-paired-tool.py:155]
- [x] [Review][Patch] Add CLI stderr-only and MCP stderr-only connected credential leak test modes (with valid discovery output on stdout) asserting token-exposure refusal, redacted retained stderr captures, and absence of `smoke.json` [scripts/tests/test_paired_smoke.py:706]
- [x] [Review][Patch] Record unexpected non-GET requests (`POST`/`HEAD`/`PUT`, etc.) as `False` in `Gateway` inside `connected_smoke` (protecting `requests` updates and bounding `worker.join(timeout=10)`) so non-GET traffic cannot bypass `require_metadata_requests` [scripts/smoke-paired-tool.py:199]
- [x] [Review][Patch] Use `not exposes_fixture_credential(result.stdout, tokens)` instead of raw substring checks in `config_smoke` so JSON-escaped token leaks report the explicit token-exposure error [scripts/smoke-paired-tool.py:308]
- [x] [Review][Patch] Preserve custom `issuer`, `audience`, `token_source`, and `token` passed to `HeadProcess.allow_extensions` when `_invocation_env(url)` writes `mcpcli-call-*.json`, and pass `encoding="utf-8"` on both profile `write_text` calls [tools/conformance-vectors/v1/run_loopback.py:384]
- [x] [Review][Patch] Validate `(token_source, token)` consistency in `HeadProcess.allow_extensions` (reject `loopback-token` without `token`, non-`loopback-token` with `token`, and unused `token_source`/`token` when `gateway is None`) [tools/conformance-vectors/v1/run_loopback.py:351]
- [x] [Review][Patch] Add unit tests in `tools/conformance-vectors/v1/test_loopback.py` covering `HeadProcess.allow_extensions(..., gateway=..., issuer=..., audience=..., token_source='bearer-env')` with non-empty mixed-case extension keys, `_invocation_env(None)`, and per-call `mcpcli-call-*.json` unlinking on `cli()`/`mcp()` success and failure [tools/conformance-vectors/v1/test_loopback.py:419]
- [x] [Review][Patch] Validate `MCPCLI_LIVE_ISSUER` (HTTPS or loopback IP HTTP without whitespace/controls/userinfo/query/fragment, normalizing `http://localhost` if accepted) and `MCPCLI_LIVE_AUDIENCE` (1–256 printable ASCII without surrounding whitespace) before `preflight()` in `run_live.py`, and expand `test_live_entry_guards_fail_before_preflight_or_execution` [tools/live-topology/run_live.py:207]
- [x] [Review][Patch] Replace the stale v1 error message (`A gateway URL with a token must use HTTPS or a loopback IP address.`) and outdated HTTP-only token refusal sentence in `README.md` troubleshooting and profile-mutation docs with the exact v2 `SettingsResolver` messages and hosted plaintext-token ban [README.md:520]
- [x] [Review][Patch] Add issuer URL, audience, and token source to the `README.md` quick-start prerequisites and environment-owner handoff, include `tokenSource` in the Step 2 prompt check, and resolve the contradiction between Step 0 stripping `EVENTSTORE_*` and Step 3 hosted HTTPS `EVENTSTORE_TOKEN` guidance [README.md:241]
- [x] [Review][Patch] Restore the dropped non-connection settings precedence rules (`--profile`, `tenant`, `actor`, `allowTenantOverride`, `allowedExtensions`, `format`, `output`, `read-only`, `strict`, FR-16 per-call MCP `tenant`, and flag/env tuples skipping profile loading) in `addendum.md` §E, remove the duplicate `(§E above)` paragraph, clarify `EVENTSTORE_TOKEN` is allowed on hosted HTTPS with `bearer-env`, and note `EVENTSTORE_GATEWAY` + `EVENTSTORE_URL` conflict refusal [_bmad-output/planning-artifacts/prds/prd-mcpcli-2026-09-21/addendum.md:280]
- [x] [Review][Patch] Include `tokenSource` alongside `(gateway, issuer, audience)` in `addendum.md` §E's private credential entry drift-protection contract for `rotate-token` [_bmad-output/planning-artifacts/prds/prd-mcpcli-2026-09-21/addendum.md:346]
- [x] [Review][Patch] Update `addendum.md` §G `unknown_module.suggestions` to allow derived gateway-only module names (`gateway-domain-*`) in connected mode instead of only `declared canonical Module Name strings` [_bmad-output/planning-artifacts/prds/prd-mcpcli-2026-09-21/addendum.md:570]
- [x] [Review][Patch] Document `--token` activating flag connection mode, `EVENTSTORE_TOKEN` refusal with non-`bearer-env` sources, `https://localhost` acceptance for `loopback-token`, exact `bearer-stdin`/`oidc` error codes, and lowercase `true`/`false` `EXECUTABLE` table values in `README.md` [README.md:406]
- [x] [Review][Patch] Update stale `CatalogProvider.Get(true)` reference in `tools/inventory-coverage/v1/README.md` to `CatalogProvider.GetForDiscovery(true, availability.HasGatewayUrl)` [tools/inventory-coverage/v1/README.md:77]

| ID | Layer | Verdict | Evidence and routing |
|---|---|---|---|
| 1 | Blind Hunter | medium | Reproduced in Python: `exposes_fixture_credential` returns `False` for `{"error":"Authorization: Bearer \u0073ynthetic-..."}` because `sanitize_capture(value, {})` already redacts `Bearer ...` via `_BEARER` identically to `redact_capture(value, credentials)`. Patch. |
| 2 | Blind Hunter | low | `config_smoke` line 308 uses raw `token not in result.stdout` instead of `exposes_fixture_credential`; `checked_json == document` still catches mismatched output, but switching to `exposes_fixture_credential` is a direct 1-line fix so escaped leaks report the token-exposure error. Patch. |
| 3 | Blind Hunter | medium | `Gateway` in `connected_smoke` only overrides `do_GET`, so non-GET requests return 501 without recording `False` in `requests` (missing matched/error/table smoke cases are intentional package-decoupled scope, not defects). Patch. |
| 4 | Blind Hunter | medium | Two distinct `HeadProcess` defects: (a) `_invocation_env(url)` hardcodes `LOOPBACK_ISSUER`/`DEFAULT_AUDIENCE`/`loopback-token`/`LOOPBACK_TOKEN` instead of preserving `allow_extensions` arguments and omits `encoding="utf-8"`; (b) `allow_extensions` accepts invalid `(token_source, token)` pairs (writing plaintext tokens for `bearer-env` or invalid `loopback-token` profiles without `token`). Patch (both). |
| 5 | Blind Hunter | medium | `test_loopback.py:419-450` only tests `allow_extensions` with `gateway=None` and never tests the `gateway is not None` branch or `mcpcli-call-*.json` cleanup on `cli()`/`mcp()` success/failure. Patch. |
| 6 | Blind Hunter | medium | `run_live.py:207-210` only checks `.strip()` on `MCPCLI_LIVE_ISSUER` and `MCPCLI_LIVE_AUDIENCE`, letting remote HTTP, `http://localhost`, userinfo/query/fragment, surrounding whitespace, or invalid audiences bypass the entry guard until after `preflight()`, and `test_live_runner.py:320` only checks two cases. Patch. |
| 7 | Blind Hunter | medium | `addendum.md` §E diff deleted non-connection precedence rules (`--profile`, `tenant`, `actor`, etc., FR-16 MCP `tenant`, flag/env skipping profile loading), duplicated the atomic paragraph with `(§E above)`, misstated `EVENTSTORE_TOKEN` as loopback-only, and omitted `EVENTSTORE_GATEWAY`+`EVENTSTORE_URL` conflict. Patch. |
| 8 | Blind Hunter | low | `addendum.md:571` says `unknown_module.suggestions` contains only `declared canonical Module Name strings`, contradicting `CatalogService.cs:107-112` and line 445 which include `gateway-domain-*` modules in connected mode (frontmatter slug is acceptable since the spec lives in Platform). Patch. |
| 9 | Blind Hunter | medium | `README.md:520` quotes deleted v1 error `A gateway URL with a token must use HTTPS or a loopback IP address.`, and `README.md:711` says profile mutations only refuse tokens paired with non-loopback HTTP instead of banning plaintext tokens on all non-loopback gateways and non-loopback HTTP on gateway/issuer. Patch. |
| 10 | Blind Hunter | medium | `README.md:241, 303` omit `issuer`, `audience`, and `tokenSource` from quick-start prerequisites and owner handoff (needed by Step 3), line 263 omits `tokenSource`, and Step 3 hosted HTTPS `EVENTSTORE_TOKEN` contradicts Step 0 stripping all `EVENTSTORE_*`. Patch. |
| 11 | Blind Hunter | low | `README.md:406-410, 663` omits `--token` activating flag mode, `EVENTSTORE_TOKEN` mixing refusal, `https://localhost` for `loopback-token`, `bearer-stdin`/`oidc` error codes, and `EXECUTABLE` `true`/`false` formatting (`allowedExtensions` non-inheritance is already covered at line 407; `REASON` is a closed identifier enum). Patch. |
| 12 | Blind Hunter | low | `tools/inventory-coverage/v1/README.md:77` still names `CatalogProvider.Get(true)` while `CatalogService` now calls `CatalogProvider.GetForDiscovery(strict, availability.HasGatewayUrl)`. Patch. |
| 13 | Edge Case Hunter | medium | Same root cause as 1 (escaped fixture credential after `Bearer ` or inside a private-key field passes `exposes_fixture_credential` undetected). Patch. |
| 14 | Edge Case Hunter | medium | Same root cause as 3 (non-GET HTTP request bypasses `requests` accounting in `Gateway`). Patch. |
| 15 | Edge Case Hunter | false | See Rejected. |
| 16 | Edge Case Hunter | medium | Same root cause as 4(b) (`allow_extensions` accepts invalid `(token_source, token)` combinations). Patch. |
| 17 | Edge Case Hunter | medium | Same root cause as 4(a) (`_invocation_env(url)` drops custom `issuer`/`audience`/`token_source` from `allow_extensions`). Patch. |
| 18 | Edge Case Hunter | medium | Same root cause as 6 (`MCPCLI_LIVE_ISSUER`/`MCPCLI_LIVE_AUDIENCE` bypass entry guard before `preflight()`). Patch. |
| 19 | Verification Gap | medium | Pre-verified: existing CLI and MCP connected leak fixtures leak on stdout too, so dropping `result.stderr` at `smoke-paired-tool.py:241` and deleting lines `427-428` still passes every test in `test_paired_smoke.py`. Patch. |
| 20 | Verification Gap | medium | Pre-verified (same root cause as 5): zero unit tests execute `HeadProcess.allow_extensions` with `gateway is not None` and no live vector declares `envelope.extensions`, so dropping `allowedExtensions` there escapes all suites. Patch. |
| 21 | Verification Gap | medium | Verified (same root cause as 1): `exposes_fixture_credential` misses JSON-escaped credential after `Bearer `. Patch. |
| 22 | Acceptance Auditor | medium | Same root cause as 9 (`README.md:711` and `README.md:520` retain stale v1 HTTP-only token rule and retired error message). Patch. |
| 23 | Acceptance Auditor | low | `addendum.md:346-347` specifies rotation drift protection for `(gateway, issuer, or audience)` and omits `tokenSource` from the 4-tuple enforced by `ProfileStore.RotateToken:265`. Patch. |

##### Rejected (Group 3B)

- 15 (Edge Case Hunter, false). `HostFactory.cs:54-69` intentionally routes `GatewayPipelineHttpLogger` and `GatewayHandlerHttpLogger` HTTP request diagnostics to stderr on every connected metadata fetch (documented at `README.md:423`); asserting `not result.stderr` in `connected_smoke` would break every real connected CLI run.

#### CLI integration, config & discovery parity tests group (Group 3C, 2026-12-03)

Reviewed McpCli `4dea2534..a02a9625` across 16 files (`+1,772 / −405`, 3,937 diff lines) against the frozen Slice 1 spec and Epic 3 context. All four layers reported (Blind Hunter: 14, Edge Case Hunter: 7, Verification Gap: 0, Acceptance Auditor: 2).

The Administrator chose to leave all 13 patches open as action items. No candidate code changed.

- [x] [Review][Patch] Restore connected `--read-only` / `EVENTSTORE_READ_ONLY=true` discovery coverage across CLI and CLI/MCP parity (verifying writes report `executable: false`, `nonExecutableReason: "read_only"`, `contractDigestMatch: true`, reads stay `executable: true`, and connected `operations --format table` renders `read_only`) [tests/Hexalith.McpCli.Cli.Tests/CliMcpDiscoveryParityTests.cs:103]
- [x] [Review][Patch] Restore `BothHeads.AssertDocument(..., isError: true)` and `HeadDiagnostics.AssertNoGateway(...)` assertions on the missing-token local-refusal branches in `ConfigCommandTests.OneSourceGatewayUrlAndTokenReachOnlyThatGatewayAsync` (also updating its stale v1 XML doc) and `PartiesRetirementSafetyTests.CredentialRefusalsPreserveTheCompleteGatewayErrorAsync` [tests/Hexalith.McpCli.Cli.Tests/ConfigCommandTests.cs:3409]
- [x] [Review][Patch] Restore exact `error.message` assertions per `(urlSource, tokenSource)` combination in `ConfigCommandTests.MixedGatewayUrlAndTokenSourcesFailBeforeTheGatewayAsync` so unrelated `configuration_invalid` regressions cannot pass silently [tests/Hexalith.McpCli.Cli.Tests/ConfigCommandTests.cs:3287]
- [x] [Review][Patch] Add CLI tests in `ConfigCommandTests` verifying `config profile rotate-token` rejects `bearer-env`, `bearer-stdin`, and `oidc` profiles with `configuration_invalid` (`"Token rotation applies only to loopback-token profiles."`) before reading stdin/prompting or modifying `mcpcli.json`, and add a `--gateway` inline case to `InvalidRotationArgumentsDoNotChangeProfileAsync` [tests/Hexalith.McpCli.Cli.Tests/ConfigCommandTests.cs:405]
- [x] [Review][Patch] Assert `"decoder-secret"` does not appear in `cli.AllChannels` or `mcp.AllChannels` in the `"invalid-unicode"` scenario of `CliMcpDiscoveryParityTests.HostWiredCliAndMcpDiscoveryFailClosedOnTokenSourceAndMetadataErrorsAsync` [tests/Hexalith.McpCli.Cli.Tests/CliMcpDiscoveryParityTests.cs:381]
- [x] [Review][Patch] Assert every discovery invocation (`modules`, `operations`, both `describe` calls) contacts the gateway and verify `"local-tok"` does not appear in stdout or stderr in `DiscoveryCommandTests.ConnectedDiscoveryFailsClosedWhenGatewayIsUnreachableAsync` [tests/Hexalith.McpCli.Cli.Tests/DiscoveryCommandTests.cs:609]
- [x] [Review][Patch] Raise `ProfileTokenInputTests.RunLinuxProbeAsync`'s outer deadline above `verify_redirected_descriptors`'s 62s inner budget (e.g. 75s), report `returncode`/`stderr` on non-JSON failure in `profile-token-terminal.py`'s `invoke()`, and assert `b"Sending HTTP request" not in stderr` in the open-socket deadline timeout case [tests/Hexalith.McpCli.Cli.Tests/ProfileTokenInputTests.cs:38]
- [x] [Review][Patch] Assert `mcp.Tool.Content` single `TextContentBlock` equality in `CliMcpDiscoveryParityTests.AssertBothHeadsEqualAsync`, extend `HostWiredCliAndMcpDiscoveryFailClosedOnTokenSourceAndMetadataErrorsAsync` to cover `operations` and `describe` fail-closed parity, and assert `HeadDiagnostics.AssertNoGateway` on local-refusal scenarios (`bearer-env-missing`, `oidc-refusal`) [tests/Hexalith.McpCli.Cli.Tests/CliMcpDiscoveryParityTests.cs:767]
- [x] [Review][Patch] Add `EVENTSTORE_GATEWAY`, `EVENTSTORE_ISSUER`, `EVENTSTORE_AUDIENCE`, and `EVENTSTORE_TOKEN_SOURCE` inline cases to `ConfigCommandTests.CurrentNamesInvalidEnvironmentSourceAsync` and add positive `--url` alias coverage [tests/Hexalith.McpCli.Cli.Tests/ConfigCommandTests.cs:1098]
- [x] [Review][Patch] Remove unused constant `DifferentDigest` in `CliMcpDiscoveryParityTests.cs` [tests/Hexalith.McpCli.Cli.Tests/CliMcpDiscoveryParityTests.cs:29]
- [x] [Review][Patch] Restore multi-byte UTF-8 / JSON-escaped (`"caf\u00E9\""`) size-boundary coverage via the filler profile's `actor` field in `ConfigCommandTests.ProfileCreationSizeBoundaryEnforcesLimitThroughCliAsync` and update the stale `"nine"` XML doc/name in `HostBuildingVerbsIgnoreAdminStateAndReadOnlyTheNineVariablesAsync` [tests/Hexalith.McpCli.Cli.Tests/ConfigCommandTests.cs:2557]
- [x] [Review][Patch] Assert `"stdio-test-token"` is absent from captured transcripts and stderr diagnostics in `McpStdioProcessTests.cs` (`lines 38, 145, 248`) and verify a non-empty `Bearer ` `Authorization` header on `GET /api/v1/routing/catalog` in `QueryCliHarness.RespondAsync` [tests/Hexalith.McpCli.Cli.Tests/McpStdioProcessTests.cs:111]
- [x] [Review][Patch] Reject unrecognized CLI flags in `profile-token-terminal.py` (`elif not sys.argv[2:]: ../../../../implementation-artifacts/verify(...)` / `else: raise SystemExit(...)`) instead of silently running `verify()` [tests/Hexalith.McpCli.Cli.Tests/profile-token-terminal.py:287]

| ID | Layer | Verdict | Evidence and routing |
|---|---|---|---|
| 1 | Blind Hunter | medium | Both `DiscoveryCommandTests` and `ReadOnlyCommandTests` dropped their connected read-only cases, and `CliMcpDiscoveryParityTests` omits `--read-only`/`EVENTSTORE_READ_ONLY`, leaving zero CLI or parity tests for connected `nonExecutableReason: "read_only"` or table rendering. Patch. |
| 2 | Blind Hunter | medium | `ProfileStore.ValidateRotation` non-`loopback-token` refusal is only unit-tested in `Core.Tests/TokenSourceTests.cs:406`; `ConfigCommandTests` has no CLI test for `rotate-token` rejecting `bearer-env`/`bearer-stdin`/`oidc` profiles before reading input, and `InvalidRotationArgumentsDoNotChangeProfileAsync:472` only passes `--url` (not `--gateway`). Patch. |
| 3 | Blind Hunter | medium | `MixedGatewayUrlAndTokenSourcesFailBeforeTheGatewayAsync:3287,3302` only checks `code == "configuration_invalid"`, omitting exact `error.message` assertions per `(urlSource, tokenSource)` pair so unrelated config failures pass undetected. Patch. |
| 4 | Blind Hunter | medium | Early returns in `ConfigCommandTests:3409` (`!withToken`) and `PartiesRetirementSafetyTests:57` (`credential is null`) check only `error.code == "unauthorized"` and empty gateway requests, dropping `BothHeads.AssertDocument` (CLI exit `2`, MCP `IsError`, text/structured parity, `error.message`) and `HeadDiagnostics.AssertNoGateway`. Patch. |
| 5 | Blind Hunter | medium | `CliMcpDiscoveryParityTests:381` embeds `"decoder-secret"` in the `"invalid-unicode"` payload, but `AssertBothHeadsEqualAsync:762-763` only checks `ShouldNotContain(SecretToken)`, leaving the canary unchecked. Patch. |
| 6 | Blind Hunter | low | `CurrentNamesInvalidEnvironmentSourceAsync:1098` omits `EVENTSTORE_GATEWAY`, `EVENTSTORE_ISSUER`, `EVENTSTORE_AUDIENCE`, and `EVENTSTORE_TOKEN_SOURCE`, and positive `--url` alias usage is untested in `ConfigCommandTests` (`EVENTSTORE_GATEWAY`+`EVENTSTORE_URL` conflict and remote HTTP issuer are already covered in `Core.Tests`). Direct test-only addition. Patch. |
| 7 | Blind Hunter | medium | `ConnectedDiscoveryFailsClosedWhenGatewayIsUnreachableAsync:603-629` runs 4 discovery commands, discards `stderr`, never checks `"local-tok"` absence, and asserts only `connections > 0` across the loop instead of per invocation. Patch. |
| 8 | Blind Hunter | medium | `ProfileTokenInputTests.RunLinuxProbeAsync:38` sets a 55s outer deadline while `verify_redirected_descriptors` runs three sequential `dotnet` calls with `10 + 10 + 42 = 62s` inner timeouts; `invoke():244` also parses JSON without surfacing `returncode`/`stderr`, and line 274 omits `b"Sending HTTP request" not in stderr`. Patch. |
| 9 | Blind Hunter | medium | `AssertBothHeadsEqualAsync:767` checks only `StructuredContent` (omitting `TextContentBlock` parity), and `HostWiredCliAndMcpDiscoveryFailClosedOnTokenSourceAndMetadataErrorsAsync:400` tests only `modules`/`list_modules` (omitting `operations`/`describe`) and omits `HeadDiagnostics.AssertNoGateway` on local refusals. Patch. |
| 10 | Blind Hunter | low | See Rejected. |
| 11 | Blind Hunter | low | `CliMcpDiscoveryParityTests.cs:29` declares `DifferentDigest` and never references it; direct 1-line deletion. Patch. |
| 12 | Blind Hunter | low | `ProfileCreationSizeBoundaryEnforcesLimitThroughCliAsync:2551` dropped multi-byte UTF-8 / JSON-escaped bytes (still covered in `ProfileStoreTests:298`, trivially restored via filler `actor`), and `HostBuildingVerbsIgnoreAdminStateAndReadOnlyTheNineVariablesAsync:3435` still says `"nine"` for 13 variables. Direct correction. Patch. |
| 13 | Blind Hunter | low | See Rejected. |
| 14 | Blind Hunter | low | `McpStdioProcessTests.cs:38,145,248` passes `"stdio-test-token"` without asserting its absence from captured transcript/stderr, and `QueryCliHarness.cs:179` ignores `Authorization` on `GET /api/v1/routing/catalog`. Direct 4-line correction. Patch. |
| 15 | Edge Case Hunter | low | See Rejected. |
| 16 | Edge Case Hunter | low | See Rejected. |
| 17 | Edge Case Hunter | low | `profile-token-terminal.py:287-290` falls through to `verify()` on any unrecognized `sys.argv[2:]` flag and exits 0; direct 2-line fix to fail fast on unknown arguments. Patch. |
| 18 | Edge Case Hunter | medium | Same root cause as 8 (55s outer deadline in `ProfileTokenInputTests.cs:38` is shorter than the 62s inner timeout budget). Patch. |
| 19 | Edge Case Hunter | medium | Same root cause as 1 (`ReadOnlyCommandTests.cs:147-176` dropped connected read-only discovery test without replacement). Patch. |
| 20 | Edge Case Hunter | medium | Same root cause as 4 (`ConfigCommandTests.cs:3409-3417` early return dropped `BothHeads.AssertDocument` and channel assertions). Patch. |
| 21 | Edge Case Hunter | medium | Same root cause as 4 (`PartiesRetirementSafetyTests.cs:57-67` early return dropped `BothHeads.AssertDocument` and channel assertions). Patch. |
| 22 | Acceptance Auditor | medium | Same root cause as 1 (connected `--read-only` CLI and parity discovery coverage removed without replacement). Patch. |
| 23 | Acceptance Auditor | medium | Same root cause as 4 (missing-token local-refusal branches drop closed error document, exit-code, MCP `IsError`, parity, and no-gateway assertions; `ConfigCommandTests.cs:3318-3320` XML doc still describes v1 no-token behavior). Patch. |

##### Rejected (Group 3C)

- 10 (Blind Hunter, low). `confirmation-required`/`step-up`, connected `unknown_operation` suggestions, `--kind` filtering, and `--lint` are already verified in `Core.Tests/ConnectedDiscoveryTests*.cs` and offline CLI tests; adding redundant CLI/MCP parity fixtures adds test boilerplate for negligible defect risk.
- 13 (Blind Hunter, low). `McpStdioProcessTests.StartWithInputFile` is an `internal` test helper with a single caller (`CliMcpDiscoveryParityTests.cs:516`) that passes fixed non-empty CLI flags and temp paths without `"`; adding Windows `cmd.exe` escaping/rejection guards handles an unreached state.
- 15 (Edge Case Hunter, low). Same as 13: no caller passes `"` or a trailing `\` to `StartWithInputFile`; adding guards handles an unreached state in a test-only helper.
- 16 (Edge Case Hunter, low). Same as 13: no caller passes an empty string argument to `StartWithInputFile`; adding special-case quoting handles an unreached state in a test-only helper.

## Implementation Notes

- Candidate worktree `/home/administrator/projects/hexalith/mcpcli-story-3-7-slice-1` (branched from `Hexalith.McpCli` `origin/main` `4dea2534d4b5e20765acb16753f884e43bb6160d`) holds commit `9b30527f0eca7760bb2e7d9fd4ee592c993725f0`, anchored at `refs/hexalith-candidates/story-3-7-slice-1`. `references/Hexalith.McpCli` (`d696329c9de74769127bef25a7a85164b9c10ef9`) and Platform source code remain untouched.
- Implemented atomic v2 `(gateway, issuer, audience, tokenSource)` profiles (`ProfileSnapshot.CurrentVersion = 2`) and `ITokenSource` (`bearer-env`, `bearer-stdin`, `loopback-token`, fail-closed `oidc` refusal), bounded `GET /api/v1/routing/catalog` client (`GatewayCatalogMetadataClient`, 4 MiB cap, closed 4-root/9-op v3 validation, `Cache-Control: no-store`), `[RouteCatalogDeclarationSource]` digest verification in `CatalogBuilder`, connected/offline reconciliation in `CatalogService` and `ExecutionAvailability`, and closed §G schema updates in `ResultDocumentSchema`, CLI, and stdio MCP.
- The normative §G amendment in `Hexalith.McpCli` lives at `_bmad-output/planning-artifacts/prds/prd-mcpcli-2026-09-21/addendum.md` (not `_bmad-output/prds/...`).
- Independent verification in `../mcpcli-story-3-7-slice-1`: `ConnectedDiscoveryTests` 20/20, `TokenSourceTests` 3/3, `SettingsAndRegistrationTests` 56/56, `ProfileStoreTests` 96/96 (4 baseline Windows-only skips), `CliMcpDiscoveryParityTests` 3/3, `Mcp.Tests` 107/107, `Manifest.Tests` 455/455 (zero skips, all `DependencyPolicyTests` green). Implementer full-solution run also passed `Core.Tests` 1033/1033 (5 baseline skips), `Cli.Tests` 815/815 (11 baseline skips), `Analyzers.Tests` 19/19, `Abstractions.Tests` 20/20, and Release `ConformanceHost` build with 0 warnings.
- Review patches (iteration 0, all 33 findings triaged -> 17 grouped patches, 0 deferred, 0 loopbacks): committed at `9db85ec2827cf088059b785c74ed3f254aab7a3c` in `/home/administrator/projects/hexalith/mcpcli-story-3-7-slice-1`, anchored at `refs/hexalith-candidates/story-3-7-slice-1`. Full post-patch verification passed with 0 warnings and 0 failures: `Core.Tests` 1079/1079 (5 baseline OS/perf skips), `Cli.Tests` 831/831 (11 baseline OS skips), `Mcp.Tests` 107/107, `Manifest.Tests` 455/455 (all `DependencyPolicyTests` green), `test_loopback.py` 65/65, `test_live_runner.py` 29/29.


- Resumed connected-discovery build applied the 13 patches above in the isolated McpCli worktree. Gateway-only descriptions omit the envelope, keep the served request schema and closed refusal fields, and use stable aliases. Only connected discovery allows an empty local catalog. The metadata reader applies a request-wide deadline, bounded streaming, EventStore v3 domain and inventory validation, safe Unicode errors, and duplicate identity refusal. The sample declarations are validated against the owner contract and the CLI/MCP docs and subprocess tests were updated.
- Fresh local Release verification: 2,530 passed and 16 existing skips across all six unit suites (Core 1,096, CLI 833, MCP 107, Manifest 455, Abstractions 20, Analyzers 19). All 57 focused connected discovery cases and DependencyPolicy passed. The full Core suite passed on retry after an initial existing profile file-lock test timeout. Sample validation passed 231 Python checks, all three conformance vectors, and all packaged loopback scenarios. This does not constitute live Platform or exact-source CI acceptance.
- Matrix audit: atomic source, hosted plaintext refusal, and no mixing are covered by settings, profile, and config tests. Eligibility precedence, digest mismatch, unknown and disabled operations, offline discovery, and read-only coverage passed in connected discovery and CLI/MCP parity tests. HTTP, schema-shape, Unicode, deadline, and size refusals passed at the parser and head boundaries. The MCP schema tests verify that gateway-only descriptions forbid an envelope and known operations require one.

- All patch groups from the resumed Slice 1 review were applied and verified. The pinned candidate is `f0e32b76b677c229650057a2b2566031c715a9c9` at `refs/hexalith-candidates/story-3-7-slice-1`. Its Git tree `d3ac6fa89742b429e7dddb9db1f0fe3fd022220b` exactly matches the disposable verification snapshot. The Platform McpCli gitlink remains `d696329c9de74769127bef25a7a85164b9c10ef9`.
- Final clean-snapshot verification: Release solution build with no warnings or errors, 2,549 passed and 16 existing skips across all six local unit suites (Core 1,106, CLI 842, MCP 107, Manifest 455, Abstractions 20, Analyzers 19). The final run corrected two stale assertions in the pre-existing environment-override test to expect the approved v2 incomplete-tuple error without relaxing its no-write and no-leak checks. The paired-smoke and live-runner fixtures passed 41 Python tests. The locally staged package pair passed package validation and the installed-tool smoke, including its v2 config flow. No live Platform topology, hosted CI qualification, or publication was run.
- Slice 1 is ready for human review. OIDC and source-mapped enrollment (Slice 2), Platform integration and live acceptance (Slice 3), and deferred review follow-ups remain in `../../../deferred-work.md`.

- The approved follow-up retains local operation names and execution routing. Discovery accepts the owner-declared alias only when a verified operation and a unique corresponding route from the same owner source agree, and the served canonical route ID matches. Gateway-only entries use separate `gateway-domain-*` groups without attributing ownership to a local module. Exact matching, digest checks, and served eligibility retain their previous behavior.
- Fresh Release verification for this follow-up passed 2,628 unit tests with 16 baseline skips, including 84 focused connected discovery and 23 focused CLI/MCP parity cases. The unmodified 44-row Story 3.3 replay resolves `parties.create-party` to its canonical local description but correctly reports `digest_mismatch`. The pinned `Hexalith.Parties.Contracts` 4.0.3 assembly adds the result-schema property `resultPayloadOmissionReason`. A separate v3 fixture exported from that exact assembly reports matching digest, `agent-eligible`, and `executable: true` through the candidate CLI. Neither replay qualifies as a live Platform run.

- The approved ambiguity and integration follow-up is applied in the isolated McpCli worktree. Both heads return the existing `catalog_invalid` for an ambiguous bundled binding to a served route, retain the non-executable gateway-only row, and reserve `not_served` for absent routes. Linux bearer stdin now reads the inherited pipe or stream socket without reopening it or modifying its flags. The review fixes also cover cancellation, strict wire identity, result preflight, and authenticated installed-tool smoke with token redaction and per-call request checks.
- The final disposable source tree `3e810de6cdf83843c77af4edd6c6cddab112dc0f` built in Release with zero warnings and errors. The Core, CLI, MCP, Manifest, Abstractions, and Analyzers suite results account for 2,650 passes, 16 baseline skips and one cold-catalog benchmark failure. All 15 paired-smoke Python tests, authenticated installed-package CLI/MCP smoke, and both Parties replays passed on that tree. The 500 ms benchmark measured 581 ms on the first run and 708 ms on the isolated retry. The unchanged `f74c8ca142a2d99df17d1276e293892fe20fe344` baseline separately measured 504 ms against the same gate. The measured `CatalogBuilder.Build` path and benchmark were not changed. Keep Slice 1 in review pending a passing timing gate. [Verification logs](../../../../../../verification-story-3-7-integration-20261203/)
- The McpCli edits are uncommitted in the isolated worktree. The candidate ref and Platform gitlink are unchanged. Windows, macOS, the native boundary suite, live Platform acceptance, and exact-source CI were not run.

- Applied all 21 Group 3A/3B patches in the isolated McpCli worktree. Unix payload identity now uses fd 0 directly. Local credential failures keep their closed error document and do not emit gateway HTTP diagnostics. The installed smoke detects escaped credential exposure on either stream, rejects extra non-GET traffic, and bounds fixture teardown. Conformance preserves per-call connection settings and cleans up temporary profiles. The native runner validates issuer and audience before preflight. The README and §E/§G addendum now describe the shipped v2 rules.
- The reviewed candidate tree `ec29cf3c0ae659252829239d6a1221dfe6177540` matches the fresh Release verification snapshot. Build produced zero warnings and errors. All six .NET suites passed with 2,661 passing tests and 16 baseline skips. All 11 frozen acceptance-matrix rows had passing cases. Sample validation (234 checks), packaged sample conformance, 17 paired-smoke tests, 68 loopback tests, 30 targeted live-runner tests, installed connected CLI/MCP smoke, and both Parties metadata replays passed. The optional whole topology fixture suite was stopped after starting and was not counted as passed. The native boundary case was discovered, not run. [Verification evidence](../../../../../../verification-story-3-7-groups-3ab-20261203/)
- The Group 3A/3B edits are uncommitted in the isolated owner worktree. The candidate ref and Platform gitlink are unchanged. Group 3C review, native Windows/macOS execution, deferred Slices 2–3, live Platform acceptance, and exact-source CI are not closed by this local run.

## Spec Change Log

- Approved follow-up resolves R2-BH-2 with separate stable groups and addresses R2-BH-1/R2-BH-6 on the alias path. Match only owner-declared aliases tied to a verified operation identity, avoiding the reproduced false `not_served` for `parties.create-party`. Keep open review items unrelated to the approved choices, the closed response contract, and the verified profile and token changes.
- The approved ambiguity decision resolves R2-BH-5/R2-EC-2/R3-BH-7/R4-BH-4. Track active ambiguity separately from absence and reuse the already supported `catalog_invalid` error for affected bundled names. KEEP gateway-only visibility, stable names, exact and owner-verified alias lookup, fail-closed eligibility and digest gates, and unmodified execution. The pending integration patches from R2 and R4 belong to the same Slice 1 follow-up; they add no public feature or deployment step.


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

Resumed build review (2026-12-03), against the McpCli Slice 1 owner baseline `4dea2534d4b5e20765acb16753f884e43bb6160d` and the connected-discovery fixes. Three review layers reported 22 findings.

| Finding | Claim | Verdict | Route | Evidence |
|---|---|---|---|---|
| R1-BH-1 | Installed tool smoke uses v1 profile syntax and shape | high | patch | The Release CLI refused the smoke's actual arguments at config-add. Product CI and central release both call this smoke. |
| R1-BH-2 | An inherited bearer-env credential can be reused after selecting another gateway | medium | defer | The operator-supplied token is the credential for the intentionally selected `bearer-env` provider, not a member of the atomic tuple. Both profiles can invoke that provider. Automatic prevention would change the approved bearer-env contract and needs a binding policy, preferably with the credential work in Slice 2. |
| R1-BH-3 | Discovery contacts the gateway before result output preflight | medium | patch | All three CLI handlers called the catalog before checking output. The shared output contract requires predictable destination failures to prevent gateway requests. |
| R1-BH-4 | A payload-file alias for stdin bypasses the bearer-stdin literal guard | medium | patch | `ReadPayloadAsync` opens any `@path` before authentication, including Unix aliases to redirected stdin. |
| R1-BH-5 | Missing profile-add tuple members return invalid_arguments | medium | patch | Four explicit branches returned `Invalid` before profile validation. The frozen matrix specifies `configuration_invalid`. |
| R1-BH-6 | Live runner substitutes conformance identity metadata | medium | patch | The native runner selected the live URL and bearer token but populated issuer and audience through loopback defaults. Pass through the fixture's known binding without running live qualification. |
| R1-BH-7 | A verified owner declaration may not match the McpCli DTO schema | maybe-false | defer (carried) | The previous report remains open: route-tuple lookup alone does not establish shape equivalence, but neither an enrolled stale pair nor a comparison under the effective serializer was provided. |
| R1-BH-8 | A unique digest should disambiguate duplicate local descriptors | false | reject | The catalog intentionally refuses to associate one served route with ambiguous local operation identities before digest comparison. `DuplicateLocalRouteKeysAreAmbiguousAndNonExecutableAsync` explicitly verifies this fail-closed policy. |
| R1-BH-9 | Owner declaration exceptions can leak their message | medium | patch | Getter/enumeration exception text was copied into a diagnostic, and `CatalogProvider` logs diagnostics. |
| R1-BH-10 | Intermediary can deliver a cached response despite request no-store | maybe-false | reject (carried) | The supported EventStore origin sets response no-store and every discovery call makes a fresh request. No stale intermediary response in that supported path was shown. |
| R1-BH-11 | Nearest-name scoring is unbounded across connected names | medium | patch | A missed lookup applies full edit distance for each served candidate, multiplying request name length by candidate length and catalog size, without cancellation. |
| R1-BH-12 | README operations table omits two columns | low | patch | The CLI table header contains `EXECUTABLE` and `REASON` between `KIND` and `DESCRIPTION`. |
| R1-EC-1 | Long unknown operation scoring can ignore cancellation | medium | patch | Same root cause as R1-BH-11. |
| R1-EC-2 | Injected stdin reader exception text can reach unauthorized output | medium | patch | The injectable reader was allowed to throw `InvalidDataException`, and the handler returned its message unredacted. |
| R1-EC-3 | Native issuer/audience do not reach the live profile | medium | patch | Same root cause as R1-BH-6. |
| R1-EC-4 | Repository agent guidance still mentions old discovery fields | low | defer | Agent-context guidance mentions the old fields despite the §G amendment. This fix belongs in a separate agent-context maintenance change. |
| R1-EC-5 | Missing tuple members use the wrong error code | medium | patch | Same root cause as R1-BH-5. |
| R1-EC-6 | A gateway-only domain can inherit an unrelated bundled module description | medium | patch | Summaries looked up descriptions using the rendered module name rather than a reconciled local operation. A matching name alone is not evidence that the bundled module contributed to the group. |
| R1-EC-7 | Declaration getter/enumerator errors can include credentials | medium | patch | Same root cause as R1-BH-9. |
| R1-VG-1 | Extra-field fixture also contains an invalid digest | medium | patch | The fixture still returns `invalid_metadata` with that extra field removed. Exercise just the extra field on a known-good row and assert the field-inventory denial. |
| R1-VG-2 | No clean acceptance case at the inclusive body limit | medium | patch | The pre-verified cases assert rejection and read counts only above the cap. A `>` to `>=` regression at the header or parser boundary would survive. |
| R1-VG-3 | Installed product smoke's fake misses v1/v2 breakage | high | patch | Same root cause as R1-BH-1. The unit fixture imitates v1, while the actual installed CLI refuses that configuration. |

### Resumed integration review (2026-12-03)

All three review layers reported against the McpCli Slice 1 owner baseline `4dea2534d4b5e20765acb16753f884e43bb6160d` and the current candidate worktree. The profile and token patches were verified independently. The fresh sample validation passed 231 Python tests and all three conformance vectors. Packaged sample loopback passed its enrollment, replay, and refusal scenarios. The verified worktree delta from `f0e32b76b677c229650057a2b2566031c715a9c9` has `git diff --binary` SHA-256 `cca33cba740c4c61ba009ba6a6b301094777bec495217764e51abf722d103886`. The candidate ref still points at that base commit. No live Platform or exact-source CI acceptance was claimed.

| ID | Claim | Verdict | Route | Evidence |
|---|---|---|---|---|
| R2-BH-1 | Exact discriminator join reports an enabled Parties command as not served | high | bad_spec | Replaying the retained Story 3.3 v3 catalog returned `not_served` for `parties.create-party`. The served row is `party-create-party-composite` with `CreatePartyComposite` and `agent-eligible`. The installed operation uses the fully qualified wire name, explicitly accepted by the owner's `clr-short-name-v1` rule. The Code Map needs to account for the verified owner route and preserve digest and eligibility checks. |
| R2-BH-2 | A gateway-only domain can appear as an unrelated local module, or under a second name for the same domain | medium | intent_gap | `CatalogService` uses `Module.Name` for matched rows and the wire domain for unmatched rows. The metadata contract does not carry owner module identity. The frozen output agreement says to show unknown operations but does not choose between inferring a module from the domain or using a separate stable namespace. |
| R2-BH-3 | Different public kinds can reuse the same domain and discriminator | medium | patch, pending loopback | EventStore's validator uses the shared `message` namespace for commands and queries. The McpCli wire parser includes kind in the uniqueness key, so it admits a response the producer cannot commit. |
| R2-BH-4 | Successful reconciliation can ignore cancellation after fetch | medium | patch, pending loopback | `CatalogService.FetchAndReconcileAsync` does not check the caller token after the fetch returns or while projecting the served inventory. The cancellation checks in `Suggest` only run on misses. |
| R2-BH-5 | Describing either of two local descriptors for a served route says `not_served` | medium | bad_spec | `CatalogService` removes ambiguous keys and then takes the ordinary local fallback. The route was served, but cannot safely be attached to a local operation. Preserve refusal and distinguish local ambiguity from an absent served route. |
| R2-BH-6 | Verified operation digests are not tied to their owner route inventory | medium | bad_spec, grouped with R2-BH-1 | `CatalogBuilder` checks the digest and public tuple, but does not bind it to a unique owner route ID. EventStore's compiled reader joins the two inventories. Alias reconciliation must not trust an unpaired operations row. |
| R2-BH-7 | Switching profiles can reuse the caller's inherited bearer | medium | defer, carried | R1-BH-2 already tracks the explicit `bearer-env` credential-binding policy. No runtime credential-policy change was approved for this slice. |
| R2-BH-8 | Request `no-store` does not require revalidation of cached content | maybe-false | reject, carried | Finding 9 and R1-BH-10 already verified the supported origin returns `no-store` and each lookup makes a fresh request. No stale intermediary response in that path was demonstrated. |
| R2-BH-9 | The operator guide omits the metadata surface-claim requirement | medium | patch, pending loopback | EventStore's metadata controller forbids requests without a resolved surface. The connected guide describes bearer sources but does not tell operators how to distinguish this refusal. |
| R2-BH-10 | The installed paired smoke checks only offline discovery | medium | patch, pending loopback | `smoke-paired-tool.py` runs offline discovery before the config smoke, which removes the profile before stdio validation. The Release subprocess suite and sample loopback exercise connected discovery, but those do not run the installed distribution. |
| R2-BH-11 | Boundary evidence records an HTTP 401 for a local refusal | medium | patch, pending loopback | `SharedHeadBoundaryTests` checks zero gateway requests on missing token but records the scenario's constant status 401. Keep that status only for responses that actually crossed the gateway boundary. |
| R2-EC-1 | A valid bearer stdin line without EOF can outlast the configured request deadline on Linux | medium | patch, pending loopback | The real subprocess remained blocked past 30 seconds with redirected stdin still open. `ReadBoundedStdinAsync` requires EOF and the console pipe read does not observe cancellation while awaiting it. Preserve the one-token-to-EOF contract and propagate the caller cancellation. |
| R2-EC-2 | A served route with ambiguous local descriptors is mislabeled absent | medium | bad_spec, grouped with R2-BH-5 | Same local fallback. Ambiguity is a catalog problem and does not make the served route disappear. |
| R2-EC-3 | Repo guidance still documents the removed discovery fields | low | defer, carried | R1-EC-4 already records the same stale agent-context guidance. |
| R2-VG-1 | Connected operations TSV has no positive executable-row test | medium | patch, pending loopback | All asserted TSV rows are offline. A renderer that always writes false would pass the existing tests. |
| R2-VG-2 | Paired smoke redaction is unpinned for stderr and partial timeout output | medium | patch, pending loopback | The smoke fixtures assert token canaries only in stdout and do not supply them in timeout output. |
| R2-VG-3 | Windows stdin-file identity guard has no applicable regression test | medium | patch, pending loopback | The same-file and separate-file cases are Linux-only. They never reach the distinct Windows handle comparison. |

The approver chose separate, stable groups for gateway-only operations. This follow-up covers that decision and the owner-declared command alias regression. Keep known operation names stable and preserve the already-verified profile/token patches, the closed response contract, and fail-closed eligibility and digest rules. The full Story 3.7 remains in progress.

### Focused review of the approved alias and grouping follow-up

| ID | Claim | Verdict | Route | Evidence |
|---|---|---|---|---|
| R3-BH-1 | Canonical alias indexing discards literal discovery when only the original wire name is served | medium | patch | The index replaces the original key before looking at the response. Preserve literal lookup without borrowing the digest of a different canonical owner route. |
| R3-BH-2 | An alias for a different route ID can suppress a valid exact match | medium | patch, grouped with R3-BH-1 | The initial index discards competing entries by tuple before checking whether an alias's route ID is served. |
| R3-BH-3 | Separate canonical keys can hide duplicate original outbound identities | medium | patch, grouped with R3-BH-1 | Commands with one outbound key can be inserted under different alias keys. Keep the existing raw-key ambiguity refusal regardless of alias. |
| R3-BH-4 | Nonpublic or unpaired declarations can also claim an alias | maybe-false | defer for owner inventory validation | The module checks unique publicly verified operation candidates, and the EventStore commit validator rejects competing handler aliases in its assembled declaration set. No supported committed catalog with conflicting owner declarations was demonstrated. A case where enrollment admits such a local owner assembly alongside an otherwise valid catalog would settle the cross-inventory question. |
| R3-BH-5 | Local owner sources can reuse a route ID across distinct tuples | maybe-false | defer for owner inventory validation | Compiled upstream certification rejects duplicate owner route IDs. The new alias path requires unique pairing within the same attributed source and a served route-ID and digest match. Whether duplicate IDs across sources can reach a supported enrolled candidate with a misleading public result has not been demonstrated. |
| R3-BH-6 | A nonterminating optional Routes enumerable can stall catalog construction | low | reject | The newly read getter and enumerable run trusted owner code just as Operations already does. No enrolled owner source exhibits this behavior. An inventory count limit would not bound a blocked getter or iterator. |
| R3-BH-7 | Ambiguous local descriptions use the same reason as an absent gateway route | medium | bad_spec, carried | R2-BH-5 and R2-EC-2 already record the existing ambiguity-output decision. This follow-up preserves fail-closed behavior and does not change the closed output contract. |
| R3-BH-8 | A long synthetic name can exceed the optional typo-suggestion input budget | low | reject | Some names grow beyond the existing suggestion cutoff. Exact invocation still works and the schema does not promise a suggestion for every miss. Keep the bounded edit-distance workload. |
| R3-BH-9 | Gateway-only operation text implies no local Contracts are loaded | low | patch | A valid local catalog may exist even when a served row cannot be matched. Describe the lack of a match instead. |
| R3-EC-1 | Original wire lookup disappears for an alias when only the original route is served | medium | patch, grouped with R3-BH-1 | Same replacement of the original lookup key. |
| R3-VG-1 | The mismatched-kind fixture exercises the validator instead of the join | medium | patch | Use an independently valid query declaration so that removing the kind check would allow the wrong association. |
| R3-VG-2 | Exact owner matches are not tested with a changed served route ID | medium | patch | Exact tuple matching must retain the local name and report a digest mismatch. Only the alias path binds the served route ID. |
| R3-VG-3 | No test proves a throwing optional Routes inventory preserves exact matching | medium | patch | The existing tests omit Routes or throw from Operations. Check that the alias-local failure leaves otherwise verified exact discovery intact. |

Final follow-up verification passed with a clean Release build, 2,635 unit tests, 16 baseline skips, and both Parties replays. The review patch preserves literal lookup when only the original wire discriminator is served, without reusing the canonical alias digest. When both forms are served, the verified canonical match keeps the local name once. Duplicate outbound identities still refuse execution. The initial concurrent run and immediate retry exceeded the 500 ms cold-catalog benchmark. Interleaved measurements from fresh candidate and baseline builds showed no candidate slowdown: candidate 418–474 ms and baseline 452–525 ms. The candidate then passed the full Core rerun. [Local verification](../../../../../../verification-story-3-7-final-20261203/final-core.log)

The verified follow-up is locally committed as `f74c8ca142a2d99df17d1276e293892fe20fe344` (tree `1eb47445aa4d606261c65c0e3abaa327241ad918`) and anchored at `refs/hexalith-candidates/story-3-7-slice-1`. The Platform McpCli gitlink remains `d696329c9de74769127bef25a7a85164b9c10ef9`. No publication, live Platform qualification, or exact-source CI acceptance was performed.

### Resumed Slice 1 triage

All three review lenses examined the committed McpCli diff from `4dea2534d4b5e20765acb16753f884e43bb6160d` to `f74c8ca142a2d99df17d1276e293892fe20fe344`. A disposable copy built in Release with zero warnings and errors. The review did not change candidate code or repeat live or exact-source qualification.

| ID | Claim | Verdict | Route | Evidence |
|---|---|---|---|---|
| R4-BH-1 | Redirected bearer stdin can outlast the request deadline | medium | patch, pending loopback | carried R2-EC-1. The clean candidate CLI still waited after 36 seconds when the synthetic token line was flushed but the pipe remained open. The probe terminated the child. |
| R4-BH-2 | Catalog parser accepts cross-kind duplicate wire identities | medium | patch, pending loopback | carried R2-BH-3. `GatewayCatalogMetadataClient.cs` scopes the duplicate key by kind, unlike EventStore's shared public-message namespace. |
| R4-BH-3 | Successful discovery can ignore cancellation after metadata fetch | medium | patch, pending loopback | carried R2-BH-4. `CatalogService.cs` checks for cancellation in suggestion paths but not in successful reconciliation after the fetch. |
| R4-BH-4 | Ambiguous local bindings report `not_served` for a served route | medium | bad_spec, carried | carried R2-BH-5/R2-EC-2/R3-BH-7. `DuplicateLocalRouteKeysAreAmbiguousAndNonExecutableAsync` pins the false absence for both bundled names and the correct non-executable gateway-only row. The previous amendment deliberately left this output decision open. |
| R4-BH-5 | Boundary evidence records HTTP 401 for a local refusal | medium | patch, pending loopback | carried R2-BH-11. `SharedHeadBoundaryTests.cs` asserts zero gateway requests but serializes the scenario's synthetic HTTP status. |
| R4-BH-6 | The installed tool smoke covers only offline discovery | medium | patch, pending loopback | carried R2-BH-10. `smoke-paired-tool.py` deletes the smoke profile before the stdio run and never exercises the installed tool's connected catalog request. |
| R4-BH-7 | The discovery guide omits the authenticated surface requirement | medium | patch, pending loopback | carried R2-BH-9. EventStore's controller rejects an identity with no resolved surface before returning metadata. |
| R4-BH-8 | The copyable setup prompt invokes a write without checking its connected discovery verdict | medium | patch, pending loopback | `README.md` goes straight from listing modules to calling named operations. The list has no per-operation executability, and this slice does not change execution. Have the prompt describe the intended operations and stop if any is non-executable. |
| R4-BH-9 | Windows file-backed stdin identity is not verified | medium | patch, pending loopback | carried R2-VG-3. `CliMcpDiscoveryParityTests.cs` skips the regular-file pair on Windows. |
| R4-BH-10 | The connected table renderer lacks a positive executable case | medium | patch, pending loopback | carried R2-VG-1. Offline assertions cannot distinguish the intended renderer from one that always emits `false`. |
| R4-BH-11 | No retained stderr or timeout canary protects smoke redaction | medium | patch, pending loopback | carried R2-VG-2. Completed subprocess redaction tests only assert stdout and timeout fixtures carry no credential canaries. |
| R4-EC-1 | EOF waiting with redirected bearer stdin can overrun the deadline | medium | patch, pending loopback | carried R2-EC-1. Same blocking read as R4-BH-1. A separate .NET 11 probe confirmed cancellation does not interrupt the underlying console pipe read. |
| R4-EC-2 | Invalid `MCPCLI_HOME` returns an opaque error when explicit connection flags and `--output` are used | medium | patch, pending loopback | Reproduced on the clean Release CLI. The explicit tuple resolves, then `CliRunner.cs` resolves the protected profile path for output preflight, where `InvalidDataException` becomes `internal_error`. Keep preflight and return the safe `configuration_invalid` diagnostic before contacting the gateway. |
| R4-EC-3 | Inventory coverage documentation names the removed synchronous API | low | patch, pending loopback | `tools/inventory-coverage/v1/README.md` refers to `ICatalog.ListOperations`. The shipped interface and inventory implementation now use `ListOperationsAsync`. |
| R4-VG-1 | Neither macOS nor Windows tests cover the regular-file stdin guard | medium | patch, pending loopback | Windows carries R2-VG-3. The same test also skips macOS, where the guard uses `/dev/fd/0`. Cover refusal for the same file and successful submission for a separate file on both platforms. |
| R4-VG-2 | Timed-out release smoke captures are not checked for credential redaction | medium | patch, pending loopback | carried R2-VG-2. Same missing canary as R4-BH-11. |
| R4-VG-3 | An otherwise valid catalog with a non-hexadecimal root digest is not tested | medium | patch, pending loopback | The host-wired malformed Unicode test fails before the digest shape check. A syntactically valid string with one non-hexadecimal character on an otherwise valid catalog is needed to detect a weakened check. |

The outstanding output decision was resolved by the user. `describe` returns the existing `catalog_invalid` error with a fixed message when multiple bundled descriptors claim the served route. Keep the non-executable gateway-only listing and `not_served` for genuinely absent routes.

### Review of the approved ambiguity and integration follow-up

All three lenses reviewed the isolated follow-up delta from `f74c8ca142a2d99df17d1276e293892fe20fe344`.

| ID | Claim | Verdict | Route | Evidence |
|---|---|---|---|---|
| R5-BH-1 | Reopening an inherited Linux pipe can be denied despite readable stdin | medium | patch | Reproduced across UIDs and with an already-open named FIFO whose filesystem access was revoked. Read the inherited handle without changing its flags. |
| R5-BH-2 | Linux socket stdin can still block past the metadata deadline | medium | patch | A flushed synthetic line on a socketpair with its writer held open outlasted the 30-second limit. Use a per-read nonblocking operation for the inherited socket. |
| R5-BH-3 | Linux regular-file stdin gains a mandatory `statx` dependency | medium | patch | Descriptor inspection gates even the fallback, so an unavailable syscall can reject a readable regular file. Detect special descriptors without requiring `statx`. |
| R5-BH-4 | Windows and macOS open-writer deadlines are not proven | maybe-false | defer | Those native paths still use the existing console stream. The Linux probe establishes neither native behavior nor a regression on those OSes. Run a real redirected open-writer test on each before extending the transport change. |
| R5-BH-5 | Fixed error text falsely says distinct canonical aliases claim one route | medium | patch | The duplicate outbound fixture has two different served route IDs with an ambiguous common local wire binding. State binding ambiguity without claiming there is exactly one served route. |
| R5-BH-6 | A stalled HTTP peer can block private smoke teardown | medium | patch | The single-threaded loopback server waits in HTTP request parsing and `shutdown()` waits on that thread. Bound accepted sockets. |
| R5-BH-7 | The v1 receipt does not hash separate connected diagnostics | low | reject | The new connected smoke is a gate before writing the receipt, and authenticated request and response checks run regardless of capture retention. The closed v1 cross-platform comparison intentionally binds offline captures, not all smoke logs. |
| R5-BH-8 | An escaped synthetic token can remain in connected smoke evidence | medium | patch | Literal byte replacement misses JSON escapes. Apply the existing escape-aware sanitizer with the supplied fixture credentials before retaining both connected channels. |
| R5-BH-9 | An aggregate HTTP request count does not prove a fetch per connected call | medium | patch | Repeated and skipped requests can cancel out when results are identical. Check the request delta on each discovery invocation. |
| R5-BH-10 | Reconciliation-loop cancellation checks are not independently exercised | low | patch | The current substitute cancels before reconciliation starts. Test cancellation after enumeration begins and before the next item can be processed. |
| R5-BH-11 | Operator handoff and troubleshooting omit the discovery surface authorization check | low | patch | The overview names the requirement but the handoff does not ask owners to verify it for the actual operator identity. Align the two short instructions. |
| R5-EC-1 | The gateway can serve both aliases of one owner route as distinct executable routes | false | reject | EventStore requires each declaration's primary discriminator in its aliases, and its committed catalog rejects a competing exact alias with the same normalized key as a CLR-short-name route. The accepted discovery precedence stays unchanged. |
| R5-EC-2 | Existing readable pipe can fail to reopen under procfs | medium | patch | Same root cause as R5-BH-1. Retain the inherited authorization rather than requiring pathname access. |
| R5-EC-3 | Redirected Windows or macOS stdin may outlast the deadline | maybe-false | defer | Same native-runtime gap as R5-BH-4. Add native reproducibility evidence before changing the non-Linux read path. |
| R5-EC-4 | Unfinished loopback peer can block `shutdown()` | medium | patch | Same smoke server lifecycle issue as R5-BH-6. |
| R5-VG-1 | Connected MCP token disclosure is not covered by a redaction and refusal regression | medium | patch | Existing leaking-tool cases exercise connected CLI or ambient MCP credentials, not the synthetic connected MCP credential. Check both retained stream canaries and absence of a success receipt. |
| R5-VG-2 | Explicit `send` and `query` invalid-home output preflight lacks direct coverage | medium | patch | Discovery uses a different path from the executor callback. Exercise valid explicit calls with and without `--output` and assert that refusal does not dispatch or create an output file. |
| R5-VG-3 | Named FIFO access can be lost when an inherited read handle is reopened | medium | patch | Same root cause as R5-BH-1. Add a Linux regression with a readable inherited descriptor and inaccessible FIFO inode. |

Slice 1 review patches are complete on the local McpCli candidate `a223dcfd0356d558eba54841c86b4272f320fbef` (tree `b968cdacc2f95c697b12c96f35b554f63149fcaf`), anchored at `refs/hexalith-candidates/story-3-7-slice-1`. The fixed ambiguity message no longer implies a single served route. Linux inherited pipe, FIFO, and stream-socket tests passed, as did cancellation, protected output preflight, and authenticated discovery smoke with per-call request and redaction checks.

The identical source tree built in Release with zero warnings and errors. The isolated Core rerun cleared the only initial failure, measuring 403.5 ms against the unchanged 500 ms cold-catalog limit. Across all six suites, 2,651 tests passed with 16 baseline skips after the rerun. Sample conformance, 15 paired-smoke tests, the installed CLI/MCP package smoke, and both Parties metadata replays passed. The Platform gitlink is unchanged. Windows and macOS native deadline checks remain deferred with Slices 2 and 3. No live Platform qualification, exact-source CI acceptance, or publication was run. [Local verification](../../../../../../verification-story-3-7-resume-20261203/)

### Group 3A/3B follow-up review (2026-12-03)

Three independent lenses reviewed the full isolated Slice 1 owner diff from `4dea2534d4b5e20765acb16753f884e43bb6160d` through the working tree `ec29cf3c0ae659252829239d6a1221dfe6177540`. The shipped McpCli package still uses the pinned EventStore client 5.7.1. The Platform gateway producer is a separate pin.

| ID | Claim | Verdict | Route | Evidence |
|---|---|---|---|---|
| GAB-BH-1 | Smoke detects some reversible credential spellings but still retains them | high | patch | The detector sees escaped ASCII outside valid JSON and at nested escape boundaries. `redact_capture` only runs the general sanitizer, then the CLI and MCP capture writers retain the result unchecked. |
| GAB-BH-2 | Served metadata does not prove the gateway's current command alias policy | low | patch | The served digest attests the canonical route, not execution aliases. The approved join deliberately trusts a unique alias in local owner Contracts and cannot detect a gateway-only alias-policy change in the v3 response. Explain the boundary in the operator guide without changing the execution wire name or schema. |
| GAB-BH-3 | Same route ID under distinct verified local wire keys may attest an exact binding | maybe-false | defer, carried | Carried R3-BH-5. Exact binding is a tuple plus matching digest against a single served ID. Upstream certification rejects duplicate IDs and no admitted owner package with conflicting identities was established. |
| GAB-BH-4 | Async discovery can ignore cancellation before or during local catalog lookup | medium | patch | The three entry points touch the lazy provider before checking the caller token, and offline suggestions omit it entirely. Honor cancellation at the boundary and on the offline suggestion path without changing valid offline documents. |
| GAB-BH-5 | The metadata deadline can expire during parsing yet produce success | medium | patch | `FetchAsync` checks the linked deadline before parsing. The digest recomputation iterates the served inventory and returns without checking that token. Keep the deadline active through validation and distinguish caller cancellation from timeout. |
| GAB-BH-6 | A long synthetic name can exceed the optional suggestion limit | low | reject, carried | Carried R3-BH-8. Exact local invocation is unaffected and the documented bounded suggestions do not promise a result for all misspellings. |
| GAB-BH-7 | Preflight can see a malformed native gateway URL | medium | defer | The gateway URL guard is the unchanged baseline logic and is separate from the newly guarded issuer and audience. `urlparse` permits empty query or fragment delimiters and the port is read only on the localhost normalization branch. |
| GAB-BH-8 | The live runner's final string replacement misses encoded credentials | medium | defer | The receipt and final print use the unchanged baseline literal replacement. Upstream sanitization covers normal process diagnostics, but encoded error text in the report is not independently checked. |
| GAB-BH-9 | The v1 migration guide omits saved format and active-profile selection | low | patch | The old guide restored format via the add flag. The current guide tells operators to restore each setting but omits format and `config use`. The first add creates a v2 record but does not select it. |
| GAB-BH-10 | Global help describes the runtime environment token as loopback-only | low | patch | `GlobalOptionsBinding.Token` couples `EVENTSTORE_TOKEN` to the loopback-only flag. The environment value is also the normal hosted `bearer-env` source. |
| GAB-BH-11 | No regular-file cross-path test pins equality by inode | low | patch | The regular case uses one path and the symbolic-link case covers a pipe. Add a regular-file hard-link case on Linux using the existing fixture approach. |
| GAB-EC-1 | Windows and macOS open-writer stdin may not honor the discovery deadline | maybe-false | defer, carried | Carried R5-BH-4 and R5-EC-3. Linux uses another read path. The native cross-platform check remains deferred and a native failure was not demonstrated here. |
| GAB-EC-2 | Normalizing a gateway base with no trailing slash changes relative submission URLs from v1 | medium | patch | The pinned v5.7.1 client assigns the supplied BaseAddress and resolves relative operation paths. V2 intentionally normalizes both discovery and submission to the configured path prefix. Document the migration for v1, which requires recreating its settings, and verify both heads' use of the same normalized base. Do not send discovery and execution to different prefixes. |
| GAB-VG-1 | Native deadline behavior is not exercised by the two desktop lanes | maybe-false | defer, carried | Carried R5-BH-4. The only open-pipe test is Linux-only and the platform runner accepts baseline skips. Actual native execution remains required before changing native I/O. |
| GAB-VG-2 | The advertised schema is not tested against a gateway-only digest match | medium | patch | The existing invalid gateway-only descriptions fail for an envelope, and correctly emitted summaries always set false. Add contradictory digest fixtures for both advertised schemas without the envelope confounder. |

The seven review patch groups are resolved in the isolated McpCli worktree. Smoke retains a fixed redaction marker when sanitization does not remove a reversible fixture credential. Discovery checks caller cancellation around catalog lookup and during metadata validation. The guide and help cover v2 migration, path prefixes, and the alias-attestation boundary. Regression tests cover the shared gateway prefix, Linux hard-link identity, and closed gateway-only digest claims.

The final candidate tree is `03983b40558fbafa5163239ae6a30ebeb998cce1`. Its fresh Release build completed with zero warnings and errors, and its full CLI suite passed after removing a stale assertion about the previous help text. The other five suites, sample conformance, authenticated installed package smoke, and both Parties replays passed on `3b529a7f4153a216691b83aa986aeb5a38e85be3`. The two trees differ only in that CLI test assertion. Final local evidence totals 2,666 passing .NET tests, 16 baseline skips, and zero failures, including all 11 frozen matrix rows, plus 234 sample validation checks, 17 paired-smoke, 68 loopback, and 30 targeted live-runner tests. The owner worktree is clean at local commit `a02a9625a9e72f233b9003708a803ea39e64be3f`, anchored by `refs/hexalith-candidates/story-3-7-slice-1`. The Platform gitlink remains `d696329c9de74769127bef25a7a85164b9c10ef9`. No native Windows/macOS or live Platform execution, exact-source hosted CI, or publication was performed. [Verification summary](../../../../../../verification-story-3-7-groups-3ab-20261203/review-followup/summary.txt)

### Group 3C patch verification review (2026-12-03)

The 13 Group 3C patches applied cleanly in the isolated McpCli worktree. Three independent layers reviewed the eight-file delta from the prior verified candidate `a02a9625a9e72f233b9003708a803ea39e64be3f`. The initial snapshot `b5cc26acb4d679e5b8f6f694554d744c853c426e` passed 2,680 .NET tests with 16 baseline skips and zero failures, including all 11 frozen matrix rows. [Initial verification](../../../../../../verification-story-3-7-group-3c-20261203/summary.txt)

| ID | Finding | Verdict | Route | Evidence |
|---|---|---|---|---|
| 3C-BH-1 | Rotation refusal is tested only with a closed pipe | medium | patch | The helper closes empty redirected stdin before waiting for the child, so an input probe can hit EOF without detection. Keep stdin idle and open during the refusal. The existing redirected prompt case already detects entry into the prompt through its distinct error. |
| 3C-BH-2 | Catalog fixture accepts any bearer credential | low | patch | The header check accepts any non-empty value. Supply the two known synthetic tokens to the fixture and assert the exact header without printing it on failure. |
| 3C-BH-3 | Catalog fixture faults before finishing a rejected response | low | patch | An assertion runs before any response is closed, delaying test failures until the client deadline. Complete the response before asserting. |
| 3C-BH-4 | Connected error fixture checks only a combined request count | medium | patch | An error fixture answers any request and observes the two heads as a pair. Check request deltas, GET path, and authentication for each head. |
| 3C-BH-5 | Connected parity does not pin every metadata diagnostic message | low | reject | These scenarios freeze the error code, result schema, and cross-head parity, but do not freeze metadata error wording. The explicitly fixed ambiguity and credential refusals have exact-document tests. |
| 3C-BH-6 | The profile fixture does not exercise literal multibyte input | low | patch | The default encoder converts non-ASCII actor text to ASCII escapes. Exercise a literal UTF-8 actor on input while preserving the escaped serialization limit check. |
| 3C-BH-7 | Unreachable-gateway test sees socket accepts, not request lines | low | reject | The test checks a transport failure and socket contact per invocation. The host-wired catalog errors separately verify HTTP request method, path, and credential. |
| 3C-BH-8 | Connected read-only coverage omits module counts | low | patch | The new tests cover operation listing and description but do not assert that connected module counts retain the served write. Add a module-list assertion for both read-only settings. |
| 3C-EC-1 | Escaped actor does not cover UTF-8 bytes | low | patch | The same default-encoder behavior as 3C-BH-6. Input needs actual UTF-8 bytes to distinguish the two boundaries. |
| 3C-EC-2 | Missing-token case does not seed a credential in the decoy profile | medium | patch | The lower-priority flag and environment decoys have no credential when `withToken` is false. Use a stored decoy token in those cases to detect fallback. |
| 3C-EC-3 | The new query transcript path drains stdout after waiting for exit | low | patch | Child output after MCP transport disposal could fill the pipe. Drain stdout and await exit concurrently in the newly recorded path. |
| 3C-EC-4 | A JSON escape of the stdio canary evades a raw match | low | reject | The selected ASCII alphanumeric and hyphen canary does not require escaping in the SDK serializer. The review did not identify a production path that produces an escaped representation of this canary. |
| 3C-EC-5 | One head's repeated request could mask the other's missing request | medium | patch | Same combined-count blind spot as 3C-BH-4. Check immediately after each head. |
| 3C-VG-1 | Rotation test cannot detect reading before refusal | medium | patch | Pre-verified against the subprocess helper and core tests. An open idle pipe plus a bounded exit wait removes the EOF false pass. |
| 3C-VG-2 | Unknown probe arguments have only manual regression evidence | low | patch | Neither automated invocation exercises the invalid mode. Add a negative launch beside the two supported invocations. |

All eight follow-up patch groups are resolved, with no new deferrals. The exact verified tree `2c9ce600acfacb91f4633a743d024037dc19fbcf` is anchored at local McpCli commit `98a042204a46b694e15242f5bbc905106dc33152` by `refs/hexalith-candidates/story-3-7-slice-1`. The Release build had zero warnings and errors. The final runs passed 2,682 .NET tests with 16 baseline skips and zero failures, including all 11 frozen acceptance scenarios. The unchanged 500 ms catalog benchmark measured 504.0624 ms once and passed with the full Core rerun. Packaged conformance, authenticated installed CLI/MCP smoke, and both Parties catalog replays passed. The Platform gitlink is unchanged. No native Windows/macOS run, live Platform acceptance, exact-source hosted CI, or publication was performed. [Final verification](../../../../../../verification-story-3-7-group-3c-20261203/review-followup/summary.txt)

## Verification

**Commands:**
- `dotnet test` in `../mcpcli-story-3-7-slice-1` across `Core.Tests`, `Cli.Tests`, `Mcp.Tests`, and `Manifest.Tests` -- expected: 100% pass, zero skips, `DependencyPolicyTests` and closed output-schema tests green.
- `git status` in `/home/administrator/projects/hexalith/platform` and `references/Hexalith.McpCli` -- expected: `references/Hexalith.McpCli` clean; Platform holds only the spec and `../../../deferred-work.md` updates.
- For the ambiguity/integration follow-up, build a disposable Release snapshot through `run-with-temp`, run the six ordinary test projects individually (Core, CLI, MCP, Manifest, Analyzers, Abstractions), run paired-smoke Python tests and a private installed Release package smoke, and replay the historical and pinned Parties fixtures. Keep existing platform/performance skips visible. Preserve useful logs outside the disposable directory. Windows/macOS regression execution and the native boundary suite are separate verification lanes; do not claim they ran on Linux.

