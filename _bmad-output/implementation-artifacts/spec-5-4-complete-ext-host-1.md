---
title: 'Complete EXT-HOST-1 Platform Host Composition and Verification for Hexalith.Agents Story 5.4'
type: 'feature'
created: '2026-12-01'
status: 'in-progress'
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
- [ ] `src/Hexalith.Platform.Agents.Host/` (new opt-in project, excluded from `Hexalith.Platform.slnx`) -- Create thin Platform Agents DomainService host wrapping `Hexalith.Agents.Server` that binds current-authority ports (`ICurrentTenantAuthoritySource`, `ICurrentHumanActorSource`, `ICurrentApproverEvidenceSource`, `IAgentInteractionAuditAuthority`), exact installed-target availability (`IAgentDependencyAvailability`), immutable bundle verification, AD-30 admission (`IAgentTrustedCommandAdmission`), gateway proof-reader bridge (`IAgentsTrustedCommandProofReader` + `AddAgentsEventStore`), private stream-scoped registrar/spool/worker (`AddInstalledAgentsOwningProcess`), Workflow opt-in, and FR-34 protection gate -- replaces `Unavailable*`/`Deferred*` stubs with real Platform bindings without domain logic or `.slnx` Release CI breakage.
- [ ] `src/Hexalith.Platform.Agents.UiHost/` (new opt-in project, excluded from `Hexalith.Platform.slnx`) -- Create runnable ASP.NET Core Blazor FrontComposer UI host referencing `Hexalith.FrontComposer.Shell` + `Hexalith.Agents.UI`, registering `AgentsFrontComposerRegistration`, the 5 `Agents.*` authorization policies, and gateway bindings -- fixes the non-runnable Razor-library `agents-ui` enrollment gap.
- [ ] `src/Hexalith.Platform.Composition/{AgentsHostComposition.cs,AgentsBundleImmutabilityVerifier.cs,PlatformAppModel.cs}` -- Upgrade `AgentsHostComposition` to wire `Platform.Agents.Host`, `Platform.Agents.UiHost`, EventStore, Tenants, Parties, Conversations, Workflow, Dapr/mTLS/ACLs, declarative subscriptions, and applicable provider/safety/protection config/env bindings, plus `AgentsBundleImmutabilityVerifier` -- completes H1 host composition while keeping Production `SelfContainedStaticElfV1` and fail-closed refusal intact.
- [ ] `tests/Hexalith.Platform.Agents.Host.Tests/` (new opt-in test project, excluded from `Hexalith.Platform.slnx`) & `tests/Hexalith.Platform.Composition.Tests/` -- Implement authenticated persisted ACL, tenant-isolation, outage, restart, restore, lost-ack, AD-30 replay/proof-reader, denial-spool/worker, FR-34, and FrontComposer UI registration tests; keep `eng/tuple-ci-current-suites.json` / `eng/run_tuple_ci.py` synchronized -- proves every I/O matrix scenario against real persisted state across restarts.
- [ ] `eng/verify-agents-host.sh`, `eng/ext-host-1/verify_full.py`, `eng/ext-host-1/test_verify_full.py` -- Extend `--mode Full` component/persisted qualification to execute `Hexalith.Platform.Agents.Host.Tests` alongside Custody & Guard suites, emit authenticated persisted `acl`/`isolation`/`outage`/`restart`/`restore`/`lost-ack` evidence with tamper-checked attempt receipts, and preserve fail-closed `OQ-5.4-1` gating -- delivers real persisted Full verification evidence.
- [ ] `eng/ext-host-1/prepare_acceptance.py` & `docs/ext-host-1-agents-composition.md` -- Verify/run detached packet preparation on the final clean commit to emit the candidate replacement-target handoff (`blocked-inputs.json` / packet status) and update docs -- delivers auditable Story 5.4 acceptance handoff.

**Acceptance Criteria:**
- Given `Platform:Agents:Enabled=true` with a valid deployment profile, when `PlatformAppModel.ComposeEntry` runs, then `Platform.Agents.Host`, runnable `Platform.Agents.UiHost` (FrontComposer + `AgentsFrontComposerRegistration`), EventStore, Tenants, Parties, Conversations, Workflow, Dapr/ACL infrastructure, and provider/safety/protection bindings compose without module-owned AppHost/ServiceDefaults or `Hexalith.Platform.slnx` breakage.
- Given a signed AD-30 request at `Platform.Agents.Host`, when admitted, then HMAC/timing verification, reserved-`system` replay registration, and spool readiness finish before target-command construction and EventStore Gateway `IAgentsTrustedCommandProofReader` verification; denials persist content-free in the replicated spool across outage/restart/restore and drain strictly to `SecurityEventLog(RoutingTenantId, UtcDay)`.
- Given `eng/verify-agents-host.sh --mode Full`, when executed, then authenticated persisted ACL/isolation/outage/restart/restore/lost-ack evidence is recorded from real persisted stores, `prepare_acceptance.py` emits a clean-checkout detached replacement-target handoff (`dependencyAvailable: false` naming only external prerequisites), and `tuple-ci` audit passes.

## Implementation Notes

## Spec Change Log

## Review Triage Log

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
