---
title: 'Complete EXT-HOST-1 Platform Host Composition and Verification for Hexalith.Agents Story 5.4'
type: 'feature'
created: '2026-12-01'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
baseline_commit: '1784567d08fc919db943a737e1a5f5d9b3b2b62e'
context:
  - '{project-root}/docs/ext-host-1-agents-composition.md'
  - '{project-root}/docs/platform-apphost-form.md'
  - '{project-root}/../agents/_bmad-output/planning-artifacts/external-dependency-register.md'
  - '{project-root}/../agents/_bmad-output/implementation-artifacts/tests/owner-delivery-2026-10-08/owner-inputs.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `AgentsHostComposition` registers 7 bare projects with only `Agents__*` env strings—pointing `agents-ui` at the non-runnable `Hexalith.Agents.UI` Razor library, omitting Dapr/EventStore/Parties/Conversations/Tenants/Workflow/provider/safety/protection wiring, passing `capabilities: null`, leaving Agents' server/gateway ports unbound, and exiting fail-closed in `verify-agents-host.sh --mode Full` without persisted composed-host evidence or a replacement immutable-target packet.

**Approach:** Complete Platform-owned `EXT-HOST-1` host composition, thin Platform host wrappers and port bindings, `eng/verify-agents-host.sh --mode Full` persisted evidence, and detached replacement immutable-target packet generation for Hexalith.Agents Story 5.4 strictly inside `Hexalith.Platform`.

## Decisions

1. **Delivery & qualification scope (1A):** Complete all Platform source, host composition, port bindings, and local/persisted `--mode Full` ACL/isolation/outage/restart/restore/lost-ack verification; keep `OQ-5.4-1` live cluster qualification fail-closed (`dependencyAvailable: false`) and emit a detached candidate/blocked replacement packet naming only remaining external prerequisites (`EXT-PROTECTION-1`, trust anchors, `192.168.1.30` owner inputs).
2. **Host composition & FrontComposer UI wiring (2A):** Keep `Platform:Agents:Enabled` opt-in in `PlatformAppModel.ComposeEntry`; upgrade `AgentsHostComposition` with Dapr/mTLS/ACL/EventStore/Parties/Conversations/Tenants/Workflow/provider/safety/protection wiring; add thin Platform-owned host wrappers (`src/Hexalith.Platform.Agents.Host/` and `src/Hexalith.Platform.Agents.UiHost/`, kept out of `Hexalith.Platform.slnx` until Agents/FrontComposer packages enter `owner-packages.lock.json`) strictly inside `Hexalith.Platform`.
3. **Agents source alignment (3A):** Bind Agents host wrappers and composition against the profile-configured sibling checkout (`../agents`, currently `6a7485e`) without bumping `references/*` submodules or Platform tuple locks.
4. **Immutable launch contract (4A):** Preserve existing Production `SelfContainedStaticElfV1` in `AcceptedLaunchArtifactLease.cs` untouched; add a digest-pinned immutable .NET bundle verifier (`AgentsBundleImmutabilityVerifier`) for composed host verification.

## Boundaries & Constraints

**Always:**
- Keep all domain logic in owner modules; Platform owns composition, policy, host wiring, and private infrastructure bindings only.
- Enforce exact installed-target availability (`DependencyNotAvailable` fail-closed when prerequisites are absent); never self-accept register commitments or fabricate `dependencyAvailable: true`.
- Verify AD-30 HMAC/timing (`300/30/600/86400/604800`s) and register reserved-`system` `TrustedEnvelopeReplay(Issuer, DeliveryNonce)` before target-command construction, passing verified proof through `IAgentsTrustedCommandProofReader`.
- Keep stream-scoped registrar, denial-spool, security-log drain worker (`SecurityEventLog(RoutingTenantId, UtcDay)`), and compromise-registrar capabilities private outside general DI, public, Workflow, and target-handler paths.
- Keep credentials reference-only outside the repo; never interpolate secrets or untrusted payloads into logs, events, or errors.
- Preserve default scaffold, Works preview, `Hexalith.Platform.EventStoreHost.csproj` raw bytes/LF endings, and `tuple-ci` invariants (syncing `eng/tuple-ci-current-suites.json` and `eng/run_tuple_ci.py` if tracked test counts change).

**Never:**
- Add `Hexalith.Agents.{AppHost,Aspire,ServiceDefaults}`, reference `infrastructure/Hexalith.Platform.Custody.Dapr`, or hardcode Dapr component names / `[Topic]` / `WithTopic` / `/dapr/subscribe`.
- Modify sibling repositories (`../agents`, `../conversations`, `../parties`, `../eventstore`) or `eng/module-intake.json`.
- Equate local/component passes with `Available` status or claim backup-resistant erasure from OpenBao software key deletion (`ObservedRevival` remains authoritative).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Missing/invalid profile | `Platform:Agents:Enabled=true`, absent/invalid profile | Zero Agents resources added | Throws `DependencyNotAvailable: EXT-HOST-1` |
| Valid Agents profile | Valid profile + sibling roots + host wrappers | Composes Agents DomainService (`Platform.Agents.Host`), FrontComposer UI (`Platform.Agents.UiHost`), EventStore, Tenants, Parties, Conversations, Workflow, Dapr/ACLs, provider/safety/protection | Missing project/binding fails closed before startup |
| Valid AD-30 ingress | Signed AD-30 envelope, fresh authority, ready spool | Verifies HMAC/timing, registers first-seen replay, attaches proof before command build & EventStore Gateway proof check | Unready spool blocks with `SecurityAuditUnavailable` |
| Denied/replayed ingress | Reused nonce w/ changed fields, bad tag, stale/cross-tenant | Persists content-free denial in replicated spool before returning; drains only to `SecurityEventLog(RoutingTenantId, UtcDay)` | Spool failure blocks with `SecurityAuditUnavailable` |
| Outage/restart/restore/lost-ack | Backing store outage, host restart, restore, dropped ack | Retains pending denials across restart/restore, reconciles by deterministic ID with zero duplicates, enforces stream/tenant ACL isolation | Unknown state fails closed |
| Immutable bundle check | Published .NET host bundle + SHA-256 manifest | Verifies exact file inventory, SHA-256 digests, and no extra/tampered files | Mismatch/tampering rejects startup |
| `verify-agents-host.sh --mode Full` | Run with or without `--profile` / joint config | Runs pins, ownership guards, Custody/Guard suites, and persisted composed-host ACL/isolation/outage/restart/restore/lost-ack suite; writes evidence & detached packet | Missing external prerequisites recorded; exits fail-closed unless full `OQ-5.4-1` cohort passes |

</frozen-after-approval>

## Code Map

- `src/Hexalith.Platform.Composition/PlatformAppModel.cs:22-41` -- `ComposeEntry` routes `Platform:Agents:Enabled` to `AgentsHostComposition.TryCompose`.
- `src/Hexalith.Platform.Composition/AgentsHostComposition.cs:12-245` -- Profile-gated composition, `BindPrivateCapabilities`, `AdmitAsync`; replace broken `Hexalith.Agents.UI` entry with `Hexalith.Platform.Agents.UiHost`, wrap DomainService with `Hexalith.Platform.Agents.Host`, and wire Dapr/ACL/EventStore/Parties/Conversations/Tenants/Workflow/provider/safety/protection resources (reuse `WorksPreviewModel.cs` Dapr/mTLS/ACL helpers).
- `src/Hexalith.Platform.Composition/AgentsDeploymentProfile.cs`, `AcceptedLaunchArtifactLease.cs`, `AcceptedListenerBindings.cs` -- Preserve Production `SelfContainedStaticElfV1` and secret/pending guards; add `AgentsBundleImmutabilityVerifier.cs` alongside.
- `src/Hexalith.Platform.Custody/` -- Reuse `TrustedEnvelopeAuthenticator`, `TrustedEnvelopeReplayVerifier`, `PlatformSecurityDenialRecorder`, `ReplicatedSecurityObservationSpool`, `ReplicatedSecurityObservationSpoolWorker`, `Fr34ProtectionGate`, `PlatformPrivateCapabilityComposition`.
- `src/Hexalith.Platform.Secrets.Runtime/AgentsOwningProcessComposition.cs:13-55` -- Reuse `AddInstalledAgentsOwningProcess` inside `Hexalith.Platform.Agents.Host`.
- `src/Hexalith.Platform.EventStoreHost/Program.cs` -- Uses `PlatformEventStoreExtensionBindings` (`Hexalith.Platform.EventStoreHost.csproj` must remain byte-unchanged).
- `../agents/src/Hexalith.Agents.{Server,EventStore,UI}` & `references/Hexalith.FrontComposer/src/Hexalith.FrontComposer.Shell/` -- Target owner ports (`ICurrentTenantAuthoritySource`, `ICurrentHumanActorSource`, `ICurrentApproverEvidenceSource`, `IAgentInteractionAuditAuthority`, `IAgentTrustedCommandAdmission`, `IAgentsTrustedCommandProofReader`, `IAgentDependencyAvailability`, `AddAgentsEventStore`, `AddAgentsInteractionWorkflow`, `AgentsFrontComposerRegistration`).
- `eng/verify-agents-host.sh`, `eng/ext-host-1/{verify_full.py,prepare_acceptance.py}` -- Full verifier, persisted evidence publisher, and detached `EXT-HOST-1.replacement-acceptance.v2` packet generator.
- `eng/tuple-ci-current-suites.json` & `eng/run_tuple_ci.py` -- Exact test counts for `Agents*` and `AcceptedLaunchBoundaryTests`.

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Agents.Host/` (new opt-in project, excluded from `Hexalith.Platform.slnx`) -- Create thin Platform Agents DomainService host wrapping `Hexalith.Agents.Server` that binds current-authority ports (`ICurrentTenantAuthoritySource`, `ICurrentHumanActorSource`, `ICurrentApproverEvidenceSource`, `IAgentInteractionAuditAuthority`), exact installed-target availability (`IAgentDependencyAvailability`), immutable bundle verification, AD-30 admission (`IAgentTrustedCommandAdmission`), gateway proof-reader bridge (`IAgentsTrustedCommandProofReader` + `AddAgentsEventStore`), private stream-scoped registrar/spool/worker (`AddInstalledAgentsOwningProcess`), Workflow opt-in, and FR-34 protection gate -- replaces `Unavailable*`/`Deferred*` stubs with real Platform bindings without domain logic or `.slnx` Release CI breakage.
- [x] `src/Hexalith.Platform.Agents.UiHost/` (new opt-in project, excluded from `Hexalith.Platform.slnx`) -- Create runnable ASP.NET Core Blazor FrontComposer UI host referencing `Hexalith.FrontComposer.Shell` + `Hexalith.Agents.UI`, registering `AgentsFrontComposerRegistration`, the 5 `Agents.*` authorization policies, and gateway bindings -- fixes the non-runnable Razor-library `agents-ui` enrollment gap.
- [x] `src/Hexalith.Platform.Composition/{AgentsHostComposition.cs,AgentsBundleImmutabilityVerifier.cs,PlatformAppModel.cs}` -- Upgrade `AgentsHostComposition` to wire `Platform.Agents.Host`, `Platform.Agents.UiHost`, EventStore, Tenants, Parties, Conversations, Workflow, Dapr/mTLS/ACLs, declarative subscriptions, and applicable provider/safety/protection config/env bindings, plus `AgentsBundleImmutabilityVerifier` -- completes H1 host composition while keeping Production `SelfContainedStaticElfV1` and fail-closed refusal intact.
- [x] `tests/Hexalith.Platform.Agents.Host.Tests/` (new opt-in test project, excluded from `Hexalith.Platform.slnx`) & `tests/Hexalith.Platform.Composition.Tests/` -- Implement authenticated persisted ACL, tenant-isolation, outage, restart, restore, lost-ack, AD-30 replay/proof-reader, denial-spool/worker, FR-34, and FrontComposer UI registration tests; keep `eng/tuple-ci-current-suites.json` / `eng/run_tuple_ci.py` synchronized -- proves every I/O matrix scenario against real persisted state across restarts.
- [x] `eng/verify-agents-host.sh`, `eng/ext-host-1/verify_full.py`, `eng/ext-host-1/test_verify_full.py` -- Extend `--mode Full` component/persisted qualification to execute `Hexalith.Platform.Agents.Host.Tests` alongside Custody & Guard suites, emit authenticated persisted `acl`/`isolation`/`outage`/`restart`/`restore`/`lost-ack` evidence with tamper-checked attempt receipts, and preserve fail-closed `OQ-5.4-1` gating -- delivers real persisted Full verification evidence.
- [x] `eng/ext-host-1/prepare_acceptance.py` & `docs/ext-host-1-agents-composition.md` -- Verify/run detached packet preparation on the final clean commit to emit the candidate replacement-target handoff (`blocked-inputs.json` / packet status) and update docs -- delivers auditable Story 5.4 acceptance handoff.

**Acceptance Criteria:**
- Given `Platform:Agents:Enabled=true` with a valid deployment profile, when `PlatformAppModel.ComposeEntry` runs, then `Platform.Agents.Host`, runnable `Platform.Agents.UiHost` (FrontComposer + `AgentsFrontComposerRegistration`), EventStore, Tenants, Parties, Conversations, Workflow, Dapr/ACL infrastructure, and provider/safety/protection bindings compose without module-owned AppHost/ServiceDefaults or `Hexalith.Platform.slnx` breakage.
- Given a signed AD-30 request at `Platform.Agents.Host`, when admitted, then HMAC/timing verification, reserved-`system` replay registration, and spool readiness finish before target-command construction and EventStore Gateway `IAgentsTrustedCommandProofReader` verification; denials persist content-free in the replicated spool across outage/restart/restore and drain strictly to `SecurityEventLog(RoutingTenantId, UtcDay)`.
- Given `eng/verify-agents-host.sh --mode Full`, when executed, then authenticated persisted ACL/isolation/outage/restart/restore/lost-ack evidence is recorded from real persisted stores, `prepare_acceptance.py` emits a clean-checkout detached replacement-target handoff (`dependencyAvailable: false` naming only external prerequisites), and `tuple-ci` audit passes.

## Implementation Notes

- Implemented `Hexalith.Platform.Agents.Host`, `Hexalith.Platform.Agents.UiHost`, `AgentsBundleImmutabilityVerifier`, upgraded `AgentsHostComposition`, `Hexalith.Platform.Agents.Host.Tests`, `AgentsComposedHostWiringTests`, `verify_full.py`, `verify-agents-host.sh`, and `docs/ext-host-1-agents-composition.md`.
- Step 3 diff audit caught and fixed three concrete defects before Step 4 review:
  1. `PlatformAgentTrustedCommandAdmission.MatchesIntent` and `PlatformTrustedCommandProofLedger.Verify` now strictly compare `expected.PayloadFingerprint == payloadSha256` and `receipt.PayloadSha256 == commandPayloadSha256`, clone `intent.Extensions` instead of mutating in place, and verify `value == actualProofId` for `ProofIdExtensionKey`.
  2. Added `<DisableTransitiveProjectReferences>true</DisableTransitiveProjectReferences>` and `<RestoreUseStaticGraphEvaluation>true</RestoreUseStaticGraphEvaluation>` plus explicit `_AgentsSiblingProperties` direct references on `Hexalith.Platform.Agents.Host.csproj` and `Hexalith.Platform.Agents.UiHost.csproj` so plain `dotnet test --project tests/Hexalith.Platform.Agents.Host.Tests/Hexalith.Platform.Agents.Host.Tests.csproj` builds cleanly without leaking `../agents/references/Hexalith.EventStore` source builds.
  3. Added pre-admission and post-admission payload-tampering and forged-proof-id assertions to `AclRejectsUnadmittedOrTamperedProofAtEventStoreGateway`.

## Spec Change Log

## Review Triage Log

| ID | Layer | Verdict | Route | Evidence |
|---|---|---|---|---|
| BH-1 | blind-hunter | medium | defer | Verified: `PlatformTrustedCommandProofLedger` is an in-process `ConcurrentDictionary` and `AgentsHostComposition` composes sibling `Hexalith.EventStore.csproj`; cross-process Gateway proof transport requires `Hexalith.Agents.EventStore` package intake and installed Dapr authority (excluded by Decisions 1A/2A and `EventStoreHost.csproj` raw-byte freeze). |
| BH-2 | blind-hunter | high | patch | Verified: `MatchesIntent` omits `intent.Domain`/`intent.UserId`; `Verify` omits `CorrelationId`/`IdempotencyKey`; `EventStoreAgentCommandDispatcher` normalizes empty `[]` payload to `"{}"` causing SHA-256 mismatch with `AdmitAsync`. |
| BH-3 | blind-hunter | high | patch | Verified: `AdmitAsync` copies pre-existing `trust:*` keys from `intent.Extensions` into `approvedExtensions` and overwrites `trust:delivery-nonce`/`trust:issuer` after durable replay registration, breaking `PreservesAdmittedIntent`. |
| BH-4 | blind-hunter | high | patch | Verified: `spoolReady`/`ready` initialized to `true` stays `true` when readiness probe throws inside `VerifyForAdmissionAsync` (catching exceptions into `CustodyStatus.Unavailable`); also `CustodyStatus.Denied` mapped to `"unknown-principal"` diverging from `AgentsHostComposition.AdmitAsync`. |
| BH-5 | blind-hunter | medium | patch+defer | Verified: `owningProcessInstallation` without `privateHandles` leaves `UnavailableAgentTrustedCommandAdmission` registered and `privateHandles` omits `Fr34ProtectionStartupGate` (patch); live HTTP envelope extraction middleware awaits installed ingress transport (defer). |
| BH-6 | blind-hunter | high | patch | Verified against `../agents/.../AgentDomainHostComposition.cs`: `RegisterAgentsOrchestratorsAndDefaults` omits read-model options, `EventStoreAgentCommandStatusReader`, `AddPartiesClient`/`AgentPartyIdentityOrchestrator`, `AddAgentsConversationServices`, and `AutomaticInteraction*Orchestrator`; `AgentsHostComposition` emits `Agents__Dapr__StateStoreName` instead of `Agents__ReadModel__StateStoreName`; `AddPlatformAgentsHost` calls `BuildServiceProvider()`. |
| BH-7 | blind-hunter | high | patch | Verified: `PlatformAgentInteractionAuditAuthority` folds 4 ops roles into one `bool hasOpsRole`, omits closed role-vocabulary check and `backendGrant.Audience` validation; `ConfirmAsync` omits `EXT-CONV-AI-1` check and `ObservedAt`/`BindingVersion`/`SourcePosition` checks. |
| BH-8 | blind-hunter | medium | patch+defer | Verified: `UiHost` calls scheme-less `AddAuthentication()` and maps `/ready` with zero registered health checks (patch); `../agents/src/Hexalith.Agents.Client` ships no live HTTP `IAgentsClient` yet (defer live HTTP client wiring). |
| BH-9 | blind-hunter | high | patch | Verified: `RenderPerReceiverAccessControl` omits `PUT` and multi-segment paths for `agents-ui` -> `agents`; `AllowedCallers` omits `tenants-api`; `TopicOverrides` not emitted for `{domain}.events`; infra resource name collisions and partial-failure workspace cleanup missing. |
| BH-10 | blind-hunter | medium | patch | Verified: `VerifyConfiguredBundleImmutability` fails open when only `Agents:Bundle:Root` is set and uses unbounded `File.ReadAllText`; `AgentsBundleImmutabilityVerifier.Verify(string, AgentsBundleManifest)` omits `BundleName`/`MaxFiles` checks and records `stream.Length` instead of bytes read. |
| BH-11 | blind-hunter | high | patch | Verified: `RestartPreservesPersistedReplayAndDrainsPendingDenialsAcrossNewHostProcess` creates a fresh nonce in `host2` and calls `registrar2.SeedFirstSeenConflict` instead of replaying `context1.Envelope.DeliveryNonce` from `host1`. |
| BH-12 | blind-hunter | medium | patch+defer | Verified: `verify_full.py` skips missing `agents_host_project` in `component_inputs` and mutates global `_PREBUILT_SUITES` (patch); Release sibling `HexalithAgentsRoot` references remain until Agents packages enter `owner-packages.lock.json` (defer). |
| BH-13 | blind-hunter | medium | patch | Verified: `AgentsComposedHostWiringTests` is not registered in `eng/tuple-ci-current-suites.json` / `eng/run_tuple_ci.py` and does not clean up `/tmp/hexalith-agents-host/<guid>` temp workspaces. |
| VG-1 | verification-gap | high | patch | Pre-verified gap: `RestartPreservesPersistedReplay...` seeds a post-restart conflict and `RestoreFromPersistedSnapshot...` never admits/restores replay state. |
| VG-2 | verification-gap | high | patch | Pre-verified gap: `AddPlatformAgentsHost`, `UsePlatformAgentsHost`, `AddPlatformAgentsUiHost`, `UsePlatformAgentsUiHost`, `VerifyConfiguredBundleImmutability`, and `/ready` health checks have zero test execution. |
| VG-3 | verification-gap | medium | patch | Pre-verified gap: `AgentsComposedHostWiringTests` is excluded from `eng/tuple-ci-current-suites.json` and `verify-agents-host.sh`. |
| VG-4 | verification-gap | high | patch | Pre-verified gap: `PlatformAgentDependencyAvailability.Check` rejection branches (`Committed`, target mismatch, `EvidencePassed=false`, expired, future observed, non-UTC) are untested. |
| VG-5 | verification-gap | medium | patch | Pre-verified gap: `eng/ext-host-1/test_verify_full.py` does not test `agents_host_project` in `component_inputs` or MTP `suite_command` / `VersionSuffix` / `--no-build` flags. |
| VG-O1 | verification-gap | high | patch | Verified: passing both `owningProcessInstallation` and `privateHandles` registers duplicate `"agents-security-audit"` / `"agents-protection-fr34"` health check names; `owningProcessInstallation` alone leaves admission unavailable. |
| VG-O2 | verification-gap | high | patch | Verified: `PlatformAgentInteractionAuditAuthority.AuthorizeAsync` single `bool hasOpsRole` fold lets revoking one role erase another active role. |
| VG-O3 | verification-gap | high | patch | Verified: `ProjectedProviderCatalogReader` is registered `Singleton` instead of `Scoped` (captive transient `IEventStoreGatewayClient`), and `AgentDomainHostComposition` options/status/Parties/Conversations/AutomaticInteraction registrations are omitted. |
| VG-O4 | verification-gap | low | defer | Verified: `AgentsHostComposition` passes `Agents__Server__BaseUrl` / `Agents__EventStore__BaseUrl` to `UiHost`, while `Hexalith.Agents.Client` ships no HTTP `IAgentsClient` yet; fail-closed `AgentsClient.Unavailable()` stays until owner ships HTTP client. |
| ECH-1 | edge-case-hunter | high | patch | Verified: `PlatformAgentDependencyAvailability.Check` treats `null` `EvidenceObservedAt`/`EvidenceValidUntil` (or `default` observed) as passing permanently instead of failing closed. |
| ECH-2 | edge-case-hunter | medium | patch | Verified: `ConfiguredInstalledAvailabilityStore` accepts null/whitespace `RecordId` and silently overwrites duplicates. |
| ECH-3 | edge-case-hunter | high | patch | Verified: `command.Payload.ValueKind == JsonValueKind.Undefined` throws in `GetRawText()`, and empty `[]` vs `"{}"` mismatches `AdmitAsync`. |
| ECH-4 | edge-case-hunter | high | patch | Verified: `PlatformTrustedCommandProofLedger.Verify` does not verify `command.CorrelationId` or `command.IdempotencyKey`. |
| ECH-5 | edge-case-hunter | medium | patch | Verified: null `context.Envelope`/`ExpectedIdentity`/`UntrustedFields` throws `NullReferenceException` instead of fail-closed `AgentDependencyNotAvailableException`. |
| ECH-6 | edge-case-hunter | high | patch | Verified: `MatchesIntent` skips `intent.Domain`, `intent.UserId`, and pre-existing `trust:*` keys in `intent.Extensions`. |
| ECH-7 | edge-case-hunter | high | patch | Verified: throwing `spoolReadinessProbe` leaves `spoolReady == true`, bypassing `SecurityAuditUnavailableException`. |
| ECH-8 | edge-case-hunter | medium | patch | Verified: `Expired`, `FutureIssued`, `RevokedKey`, `OutsideKeyWindow`, and `UnknownKey` fall through to `"unavailable-owner"` instead of `"stale-authority"` / `"invalid-tag"`. |
| ECH-9 | edge-case-hunter | high | patch | Verified: `PlatformCurrentApproverEvidenceSource.ReadAsync` throws on null `source`, accepts `Unknown`/`Caller`, and drops malformed candidates instead of failing closed all-or-nothing. |
| ECH-10 | edge-case-hunter | high | patch | Verified: `PlatformCurrentApproverEvidenceSource.ConfirmAsync` skips `EXT-CONV-AI-1` check for `ConversationOwner` and skips `ObservedAt`/`BindingVersion`/`SourcePosition` checks. |
| ECH-11 | edge-case-hunter | high | patch | Verified: `PlatformAgentInteractionAuditAuthority` overwrites `hasOpsRole` across roles and ignores unknown role names. |
| ECH-12 | edge-case-hunter | medium | patch | Verified: `PlatformAgentInteractionAuditAuthority` skips `Audience` validation on `backendGrant` and skips clock-rollback check (`now < ObservedAt`). |
| ECH-13 | edge-case-hunter | high | patch | Verified: `AddPlatformAgentsHost` allows conflicting `owningProcessInstallation` + `privateHandles` (duplicate health check names) and leaves admission unavailable when only `owningProcessInstallation` is provided. |
| ECH-14 | edge-case-hunter | high | patch | Verified: `AutomaticInteractionStepOrchestrator`, `AutomaticInteractionIntakeOrchestrator`, `InteractionOutboxRecoveryOrchestrator`, and `AgentPartyIdentityOrchestrator` are unregistered when `Agents:Workflow:Enabled` is true. |
| ECH-15 | edge-case-hunter | medium | patch | Verified: `Agents:EventStore` wiring omits `AgentSetupReadModelOptions`/`ProviderCatalogReadModelOptions` binding and `EventStoreAgentCommandStatusReader`. |
| ECH-16 | edge-case-hunter | high | patch | Verified: `/ready` returns 200 Healthy when no `privateHandles`/`owningProcessInstallation` or `Fr34Gate` is installed because zero `"ready"` health checks are registered. |
| ECH-17 | edge-case-hunter | medium | patch | Verified: `VerifyConfiguredBundleImmutability` silently skips verification when `Agents:Bundle:Root` is set without `ManifestPath` and reads manifests unbounded without symlink check. |
| ECH-18 | edge-case-hunter | high | patch | Verified: `HasExactRole` reads `user.Claims` across all identities including unauthenticated secondary identities; half-configured `Bundle:Root` silently skips verification. |
| ECH-19 | edge-case-hunter | medium | patch | Verified: `ParseManifest` calls `.GetString()` / `.TryGetInt64()` without checking `ValueKind`, throwing `InvalidOperationException` instead of `InvalidDataException`. |
| ECH-20 | edge-case-hunter | medium | patch | Verified: `Verify(string, AgentsBundleManifest)` skips null `Files`/`BundleName`/`Sha256`, `MaxFiles`, and NUL-byte checks. |
| ECH-21 | edge-case-hunter | medium | patch | Verified: `WalkDirectory` checks `stream.Length` once before reading instead of tracking total read bytes against `MaxFileBytes`. |
| ECH-22 | edge-case-hunter | medium | patch | Verified: `ComposePlatformDevelopmentTopology` does not pre-check infra resource name collisions or clean up `workspace`/`certificates` on mid-composition failure. |
| ECH-23 | edge-case-hunter | high | patch | Verified: `RenderPerReceiverAccessControl` omits `PUT`, multi-segment `/api/v1/agents/**`, and `/api/v1/commands/status/*` routes. |
| ECH-24 | edge-case-hunter | low | patch | Verified: module-global `_PREBUILT_SUITES` in `verify_full.py` is avoided by passing an optional flag cleanly. |
| ECH-25 | edge-case-hunter | low | defer | Verified claim: `UiHost` binds `AgentsClient.Unavailable()` because `Hexalith.Agents.Client` ships no HTTP client implementation yet; deferred until owner client exists (auth scheme + `/ready` patched). |
| ECH-26 | edge-case-hunter | high | patch | Verified claim: `RestartPreservesPersistedReplay...` seeds a post-restart conflict instead of replaying `host1`'s persisted nonce. |
| ECH-27 | edge-case-hunter | medium | defer | Verified claim: `PlatformTrustedCommandProofLedger` is in-process; cross-process EventStore Gateway proof store awaits `Hexalith.Agents.EventStore` package intake and installed Dapr authority (deferred per Decisions 1A/2A). |

## Verification

**Commands:**
- `python3 eng/verify-platform-pins.py` -- expected: exit 0
- `bash eng/verify-agents-host.sh --mode LocalScaffold --artifacts-path /tmp/ext-host-1-local-scaffold` -- expected: exit 0
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj` -- expected: pass
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj` -- expected: pass
- `dotnet test --project tests/Hexalith.Platform.Secrets.Runtime.Tests/Hexalith.Platform.Secrets.Runtime.Tests.csproj` -- expected: pass
- `dotnet test --project tests/Hexalith.Platform.Agents.Host.Tests/Hexalith.Platform.Agents.Host.Tests.csproj` -- expected: pass
- `python3 -m unittest discover -s eng/ext-host-1 -p 'test_*.py' -v` -- expected: pass
- `bash eng/verify-agents-host.sh --mode Full --profile <profile> --artifacts-path /tmp/ext-host-1-full` -- expected: all component/persisted suites pass and persist evidence; exits 1 fail-closed with `DependencyNotAvailable: EXT-HOST-1` pending external `OQ-5.4-1` inputs
- `python3 eng/run_tuple_ci.py --audit-only --suite current --evidence /tmp/tuple-ci-audit-ext-host-1` -- expected: exit 0
