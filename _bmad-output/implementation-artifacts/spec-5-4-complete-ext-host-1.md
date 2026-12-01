---
title: 'Complete EXT-HOST-1 Platform Host Composition and Verification for Hexalith.Agents Story 5.4'
type: 'feature'
created: '2026-12-01'
status: 'draft'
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

**Approach:** Complete Platform-owned `EXT-HOST-1` host composition, port bindings, `eng/verify-agents-host.sh --mode Full` persisted evidence, and detached replacement immutable-target packet generation for Hexalith.Agents Story 5.4 per the `EXT-HOST-1` contract, `owner-inputs.md`, and settled Open Questions.

## Boundaries & Constraints

**Always:**
- Keep domain logic in owner modules; Platform owns composition, policy, host wiring, and private bindings only.
- Enforce exact installed-target availability (`DependencyNotAvailable` fail-closed when prerequisites are absent); never self-accept register commitments or fabricate `dependencyAvailable: true`.
- Verify AD-30 HMAC/timing (`300/30/600/86400/604800`s) and register reserved-`system` `TrustedEnvelopeReplay(Issuer, DeliveryNonce)` before target-command construction, passing proof via `IAgentsTrustedCommandProofReader`.
- Keep stream-scoped registrar, denial-spool, security-log drain worker (`SecurityEventLog(RoutingTenantId, UtcDay)`), and compromise-registrar capabilities private outside general DI, public, Workflow, and target-handler paths.
- Keep credentials reference-only outside the repo; never leak secrets or untrusted payloads into logs, events, or errors.
- Preserve default scaffold, Works preview, and `tuple-ci` invariants (syncing `eng/tuple-ci-current-suites.json` and `eng/run_tuple_ci.py` if tracked test counts change).

**Never:**
- Add `Hexalith.Agents.{AppHost,Aspire,ServiceDefaults}`, reference `infrastructure/Hexalith.Platform.Custody.Dapr`, or hardcode Dapr component names / `[Topic]` / `WithTopic` / `/dapr/subscribe`.
- Equate local/component passes with `Available` status or claim backup-resistant erasure from OpenBao software key deletion (`ObservedRevival` remains authoritative).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Missing/invalid profile | `Platform:Agents:Enabled=true`, absent or invalid profile | Zero Agents resources added | Throws `DependencyNotAvailable: EXT-HOST-1` |
| Valid Agents profile | Valid profile + required sibling/host bindings | Composes Agents DomainService, FrontComposer UI host, EventStore, Tenants, Parties, Conversations, Workflow, Dapr, provider/safety/protection | Missing binding fails closed before startup |
| Valid AD-30 ingress | Signed AD-30 envelope, fresh authority, ready spool | Verifies HMAC/timing, registers first-seen replay, attaches proof before command build | Unready spool blocks with `SecurityAuditUnavailable` |
| Denied/replayed ingress | Reused nonce w/ changed fields, bad tag, stale/cross-tenant | Persists content-free denial in replicated spool before returning; drains only to `SecurityEventLog(RoutingTenantId, UtcDay)` | Spool failure blocks with `SecurityAuditUnavailable` |
| Outage/restart/restore/lost-ack | Store outage, restart, restore, dropped ack | Retains pending denials, reconciles by deterministic ID lookup with zero duplicates, blocks cross-tenant/wrong-stream ACL writes | Unknown state fails closed |
| `verify-agents-host.sh --mode Full` | Run with or without `--profile` / joint config | Persists ACL/isolation/outage/restart/restore/lost-ack evidence and emits detached packet/status | Missing external inputs recorded; fails closed unless full cohort passes |

</frozen-after-approval>

## Open Questions

- **Delivery & qualification scope** — `owner-decisions.json` has `installationAuthorized: false`, `qualificationAuthorized: false`, 28 null `mvpOperationalInputs`, expired `2026-10-28` OpenBao credentials, and `EXT-PROTECTION-1` is `Uncommitted` (`TBD`). Options: **A (Recommended):** Complete all Platform source, host composition, port bindings, and local/containerized persisted `--mode Full` verification, emitting a detached candidate/blocked replacement packet (`dependencyAvailable: false`). **B:** Also provision/install on `192.168.1.30` and run live `OQ-5.4-1` (requires supplying the missing `owner-decisions.json` inputs, Committed `EXT-PROTECTION-1`, 13 installed artifact descriptors, and explicit authorization now).
- **Composition & FrontComposer UI wiring** — `Hexalith.Agents.UI` is a Razor library, not an executable host. Options: **A (Recommended):** Keep `Platform:Agents:Enabled` opt-in in `PlatformAppModel.ComposeEntry`, upgrade `AgentsHostComposition` with Dapr/EventStore/Parties/Conversations/Tenants/Workflow/provider/safety/protection wiring, and add thin Platform-owned host wrappers (FrontComposer UI host over `Hexalith.FrontComposer.Shell` + `Hexalith.Agents.UI`, plus Agents DomainService/Gateway bridge) strictly in `Hexalith.Platform`. **B:** Enroll Agents in the default declaration pipeline (`Declarations/agents.json`, `eng/module-intake.json`) with coordinated edits in `../agents` and `../conversations`.
- **Agents source version** — `references/Hexalith.Agents` is at `a6964ff`, while `../agents` is at `6a7485e` (Story 5.4 authority + `IAgentsTrustedCommandProofReader`). Options: **A (Recommended):** Bind against profile-configured `../agents` (`6a7485e`) without bumping submodules/tuple locks. **B:** Also bump `references/Hexalith.Agents` to `6a7485e` and regenerate Platform tuple locks.
- **Immutable launch contract** — Production `AcceptedLaunchArtifactLease.cs` requires `SelfContainedStaticElfV1`, which rejects dynamic .NET/Blazor hosts. Options: **A (Recommended):** Keep Production `SelfContainedStaticElfV1` intact and add a digest-pinned immutable .NET bundle check for composed host verification. **B:** Amend Production `AcceptedLaunchArtifactLease.cs` to accept digest-pinned immutable/fs-verity .NET bundles.

## Code Map

- `src/Hexalith.Platform.Composition/PlatformAppModel.cs:22-41` -- `ComposeEntry` routes `Platform:Agents:Enabled` to `AgentsHostComposition.TryCompose`.
- `src/Hexalith.Platform.Composition/AgentsHostComposition.cs:12-245` -- Profile-gated 7-project composition, `BindPrivateCapabilities`, `AdmitAsync`; needs full infra/Dapr/Workflow/FrontComposer UI host wiring.
- `src/Hexalith.Platform.Composition/AgentsDeploymentProfile.cs`, `AcceptedLaunchArtifactLease.cs`, `AcceptedListenerBindings.cs` -- Reference-only profile, static-ELF lease, and `uiHost` contract (`IndependentlyAcceptedFrontComposerUiHostHttpV1`); preserve fail-closed guards.
- `src/Hexalith.Platform.Custody/` -- AD-29/30 `TrustedEnvelopeAuthenticator`, `TrustedEnvelopeReplayVerifier`, `PlatformSecurityDenialRecorder`, `ReplicatedSecurityObservationSpool`, `ReplicatedSecurityObservationSpoolWorker`, `Fr34ProtectionGate`, `DeletionBatchExecutionCoordinator`; reuse directly.
- `src/Hexalith.Platform.Secrets.Runtime/AgentsOwningProcessComposition.cs:13-55` -- `AddInstalledAgentsOwningProcess` (Dapr replay, spool authority, recorder, worker, FR-34, credential independence); currently uncalled by any host.
- `src/Hexalith.Platform.EventStoreHost/PlatformGatewayProtection.cs` -- EventStore gateway host; target for `AddAgentsEventStore` + `IAgentsTrustedCommandProofReader`.
- `src/Hexalith.Platform.Protection/` -- `ErasureRootCustody`, `DaprErasureRootGovernanceGuard`, `EventStoreFr34CanaryEngine`, `QualificationGuardRecipeCatalog`.
- `../agents/src/Hexalith.Agents.{Server,EventStore,UI}` & `references/Hexalith.FrontComposer/src/Hexalith.FrontComposer.Shell/` -- Owner ports (`ICurrentTenantAuthoritySource`, `ICurrentHumanActorSource`, `ICurrentApproverEvidenceSource`, `IAgentInteractionAuditAuthority`, `IAgentTrustedCommandAdmission`, `IAgentsTrustedCommandProofReader`, `IAgentDependencyAvailability`) and `AgentsFrontComposerRegistration`.
- `eng/verify-agents-host.sh`, `eng/ext-host-1/{verify_full.py,prepare_acceptance.py}`, `eng/ext-secrets-1/coordinated_packets.py` -- Full verifier and detached `EXT-HOST-1.replacement-acceptance.v2` packet generator.
- `eng/tuple-ci-current-suites.json` & `eng/run_tuple_ci.py` -- Exact test counts for `Agents*` and `AcceptedLaunchBoundaryTests`.

## Tasks & Acceptance

**Execution:**
- [ ] `src/Hexalith.Platform.Composition/{AgentsHostComposition.cs,PlatformAppModel.cs}` -- Compose Agents DomainService, runnable FrontComposer UI host, EventStore, Parties, Conversations, Tenants, Workflow, Dapr/ACLs, and provider/safety/protection resources per settled Open Questions -- closes H1 gaps while preserving fail-closed refusal.
- [ ] Platform host/bridge runtime project(s) (path finalized after Open Questions) -- Bind Agents current-authority ports, exact installed-target availability, immutable provisioning checks, AD-30 admission & `IAgentsTrustedCommandProofReader`, private stream-scoped registrar/spool/worker (`AddInstalledAgentsOwningProcess`), and FR-34 gate -- replaces `Unavailable*`/`Deferred*` stubs with real bindings.
- [ ] `src/Hexalith.Platform.EventStoreHost/` & `src/Hexalith.Platform.Protection/` -- Wire `AddAgentsEventStore` + proof reader and close applicable host guard/evidence source gaps -- completes AD-30 and protection/guard integration.
- [ ] `eng/verify-agents-host.sh` & `eng/ext-host-1/verify_full.py` -- Persist authenticated ACL/isolation/outage/restart/restore/lost-ack evidence for composed host verification -- satisfies Full verifier evidence requirements without faking live availability.
- [ ] `tests/Hexalith.Platform.{Composition,Custody,Secrets.Runtime}.Tests/` & `eng/ext-host-1/test_verify_full.py` -- Test all I/O matrix cases and sync `eng/tuple-ci-current-suites.json` / `eng/run_tuple_ci.py` -- guarantees regression and CI coverage.
- [ ] `eng/ext-host-1/prepare_acceptance.py` & `docs/ext-host-1-agents-composition.md` -- Emit detached replacement immutable-target packet (or honest `blocked-inputs.json`) and update docs -- delivers Story 5.4 acceptance handoff.

**Acceptance Criteria:**
- Given `Platform:Agents:Enabled=true` with a valid profile, when `PlatformAppModel.ComposeEntry` runs, then Agents DomainService, runnable FrontComposer UI host, EventStore, Tenants, Parties, Conversations, Workflow, Dapr/ACLs, and provider/safety/protection resources compose without module-owned AppHost/ServiceDefaults.
- Given a signed AD-30 request at ingress, when admitted, then HMAC/timing verification, reserved-`system` replay registration, and spool readiness finish before command construction and Gateway proof check; denials persist content-free in the replicated spool and drain only to `SecurityEventLog(RoutingTenantId, UtcDay)`.
- Given `eng/verify-agents-host.sh --mode Full`, when run, then authenticated persisted ACL/isolation/outage/restart/restore/lost-ack evidence is written and `prepare_acceptance.py` emits a clean-checkout detached replacement immutable-target packet (reporting `dependencyAvailable: false` and exact blockers whenever external prerequisites remain uninstalled).

## Implementation Notes

## Spec Change Log

## Review Triage Log

## Verification

**Commands:**
- `python3 eng/verify-platform-pins.py` -- expected: exit 0
- `bash eng/verify-agents-host.sh --mode LocalScaffold --artifacts-path /tmp/ext-host-1-local-scaffold` -- expected: exit 0
- `bash eng/verify-agents-host.sh --mode Full --artifacts-path /tmp/ext-host-1-full` -- expected: persists ACL/isolation/outage/restart/restore/lost-ack evidence; exits per settled scope
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj` -- expected: pass
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj` -- expected: pass
- `dotnet test --project tests/Hexalith.Platform.Secrets.Runtime.Tests/Hexalith.Platform.Secrets.Runtime.Tests.csproj` -- expected: pass
- `python3 -m unittest discover -s eng/ext-host-1 -p 'test_*.py' -v` -- expected: pass
- `python3 eng/run_tuple_ci.py --audit-only --suite current --evidence /tmp/tuple-ci-audit-ext-host-1` -- expected: exit 0
