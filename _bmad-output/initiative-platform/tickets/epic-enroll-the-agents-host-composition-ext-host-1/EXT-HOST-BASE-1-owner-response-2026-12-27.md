# EXT-HOST-BASE-1 · Platform owner response

**2026-12-27 · Agents Story 5.26 · Uncommitted.** Return to the Agents Product Owner with fields 4, 5 and 6 open. The installed Host verifier, delivery target and evidence window are unresolved. No complete commitment is ready for approval. No owner run or Level 4 pass is claimed.

**Approval on record.** On 2026-12-27 the Platform Maintainer replied “approve” to the scope and compatibility review, including 604800-second replay retention. The [decision inventory][scope] identifies `EXT-HOST-BASE-1-scope-approved-2026-12-27.md` by SHA-256 `d71e269135cbfb69f856a1e1a2166f4f98f8c7668323e1a9dd864b7cfb7caa9b`. This response follows the [reconciled Agents handoff][agents]. Full nine-field approval date and source remain absent.

## Nine-field return

| Field | Value |
| --- | --- |
| Owner | Platform Maintainer |
| Repository | `Hexalith.Platform` |
| RequiredArtifact | Opt-in Platform Agents DomainService and UI composition with authenticated ingress, fresh Tenants and Parties authority, EventStore, scoped Dapr Workflow, private first-use registration, replicated content-free denial spool, restricted drain and recovery, readiness and safe telemetry. Content Vault only under the separate R1b gate. |
| TargetVersionOrCommit | **TBD**. No immutable R0 Host and UiHost delivery with matching services, bundles and verifier has been nominated. |
| TargetIntegrationDate | **TBD**. No confirmed window for delivery and consumable compatibility evidence across the owners below. |
| CompatibilityContractAndVerificationCommand | Agents AD-3/16/17/23/30 and all [Host cases](operational-control-plane.md#host-cases). **Command TBD**. [12.8](tickets/story-verify-the-authenticated-host-component-independently.md) must supply the executable, verified working directory and immutable input references below. |
| RequiredEvidenceLevel | Live installed Level 4 for availability. Separate consuming Level 5 at release. |
| AcceptedStatus | `Uncommitted` |
| ConsumingStories | Agents 5.26, prospective local 5.27, 5.5–5.7 readiness through activation, 5.8 vault binding, 6.1 Workflow recovery, 8.9 cleanup, RQ-R0, RQ-R1a and RQ-R1b with all additional profile gates |

## Work before approval

| [Epic 12 work][work] | Accountable return |
| --- | --- |
| 12.1 declaration after Epic 3 | Platform and Agents review the opt-in declaration, operation scopes, exact Server, UI and EventStore extension builds and retry identity. No Agents AppHost, Aspire project or ServiceDefaults. |
| 12.4 operational keys | Platform supplies current envelope verification and the isolated system observation key. Match [Secrets](EXT-SECRETS-BASE-1-owner-response-2026-12-27.md) timing and profile. |
| 12.6 admission after 12.1 and 12.4 | Platform identity and Agents bind authenticated ingress, current subject and role sources, UI policy enforcement and cross-process gateway proof. EventStore confirms the extension API, gateway registration, private registrar ACL, conditional append and exact lookup. |
| 12.7 denial recovery after 12.6 | Platform storage and Host specify actual replication, placement, persistence, failure model, capacity, epoch and restricted worker identities. EventStore supplies private recorder permissions and authoritative outcome lookup. Until durability exists, admission stays closed on missing audit capability. |
| 12.8 verifier after 12.7 | Platform supplies the standalone installed command, exact executable and harness versions, complete case list, independent sanitized input pins and a separate submission. Proposed working directory is the clean Hexalith.Platform root at the verifier revision. Confirm with offline preflight before submission. |

**Scheduling.** The Platform Maintainer needs dated delivery windows for the Epic 3 prerequisite, declaration review, Host bundles, Secrets, Tenants, Parties, EventStore, replicated storage and verifier. Coordinate installation, identity validity, permitted restart and failure tests, recovery, reconciliation and evidence review. Set the calendar date by which the target and evidence can be consumed. No such schedule is documented. Actual installed results follow acceptance.

**Implementation reviewed.** [Admission](../../../../src/Hexalith.Platform.Agents.Host/PlatformAgentTrustedCommandAdmission.cs) and [profile validation](../../../../src/Hexalith.Platform.Composition/AgentsDeploymentProfile.cs) still use bundled IDs. [Bootstrap](../../../../src/Hexalith.Platform.Agents.Host/PlatformAgentsOwningProcessBootstrap.cs) requires protection and guard bindings. [Composition](../../../../src/Hexalith.Platform.Agents.Host/PlatformAgentsHostComposition.cs) defaults authority backends to unavailable. A supplied test context and process-local proof ledger cannot establish trust across the installed gateway. Preserve these legacy controls while providing the approved base path. The [Full runner](../../../../eng/ext-host-1/verify_full.py) reserves success for the old cohort. A component pass still exits 1. [LocalScaffold](../../../../docs/ext-host-1-agents-composition.md#verification-modes) cannot qualify Host.

[EventStore gateway admission](../../../../references/Hexalith.EventStore/src/Hexalith.EventStore/Controllers/CommandsController.cs) requires a single claiming extension policy. The [Agents policy](../../../../references/Hexalith.Agents/src/Hexalith.Agents.EventStore/AgentsTrustedCommandExtensionPolicy.cs) requires admitted proof. Confirm registration and authenticated proof across processes in 12.6 and test both through the installed gateway in 12.8. The [Tenants global administrator authority](../../../../references/Hexalith.Tenants/src/Hexalith.Tenants/Authorization/TenantsGlobalAdministratorAuthority.cs) still needs a Host binding.

## Installation comparison

**No compatible installation established.** This is the common comparison for both returns. The [scope review](operational-control-plane.md#one-installation) recorded an earlier EventStore 8.0.0 versus 7.6.0 split. The following later revisions and package observations supersede that comparison for planning only.

| Source | Platform review revision or direct gitlink |
| --- | --- |
| Platform | `1068515721e6d8fbb6d3a315584c627dfb5cec3c` |
| Builds | `03c4106ee81a09161a16dc63940cc9a95d08ae7a` |
| Agents | `5c38aab5f4eca0ce15aba142c602b2db4b187f85` |
| EventStore | `4b57d94809536f9158393936cd1400ddcf9e5d53` |
| Parties | `6ab8ae75d79afec3f6d4c4c3f2d8c84813748c79` |
| Tenants | `bb8d3feccfb4086af5202a77cd744b0f7edb2065` |

Both [Host](../../../../src/Hexalith.Platform.Agents.Host/Hexalith.Platform.Agents.Host.csproj) and [UiHost](../../../../src/Hexalith.Platform.Agents.UiHost/Hexalith.Platform.Agents.UiHost.csproj) default to `../agents` (reviewed at `a42705773d781dc2905b44af8d2f008b3539f3a0`, Builds `4abb324547789db4f304f0a56fda67b3f90f1866`). The two Agents revisions differ only in planning documents. Their catalog paths differ. Compare the explicit in-tree `HexalithAgentsRoot=references/Hexalith.Agents/` resolved from Platform with that default. Keep nested submodules absent and preserve CI's [foreign-reference refusal](../../../../Directory.Build.targets).

Offline `dotnet restore` used disposable Git archives, SDK 11.0.100, Release, `UseHexalithProjectReferences=false`, `UseNuGetDeps=true`, local cached packages and separate artifacts per root. Only the project package counts and hashes in the next table and the two Secrets project rows in the companion response describe the transitive package inventory in `project.assets.json`. Sort the package entries in `libraries` ordinally as `ID/version`, one space, NuGet `sha512`, then LF, UTF-8. Exclude project entries. These identify package sets only. No generated gateway extension import, build, publish, installation or candidate qualification was performed.

| Project and root | Resolved packages of interest | Count and SHA-256 |
| --- | --- | --- |
| Platform Agents.Host, either | EventStore 8.1.0 including Gateway, Parties Client and Contracts 4.2.0, Dapr.Workflow 1.19.1 | 106 · `cb3a69aaf2846ccb3d9830a4bca374ef47f9824a1fabd23fb76224caaf0c9f48` |
| Platform Agents.UiHost, either | EventStore.Contracts 8.1.0, FrontComposer 6.6.1 | 48 · `44511718f7f22bd1c0e735c7ebda4b5870f90c6a9a918498f45a8aefb9dcbf95` |
| Agents.Server, direct | EventStore 8.1.0, Parties 4.2.0, McpCli.Abstractions 6.0.5 | 58 · `96dac05350bdb42cffe0d801f5c75625d03463ec9211ac501f0f21cc75b89441` |
| Agents.Server, sibling | EventStore 8.0.0, Parties 4.1.0, McpCli.Abstractions 6.0.4 | 58 · `144fa951c6631d83e5b02b61ab2f23a51ff43cb4216425b1bf0c8173c0112869` |
| Agents.EventStore, direct | EventStore 8.1.0 | 66 · `18c2b38fd014ef15e6f0393f0b5fbea1bd8038ef81e60ea72d42f2e695110701` |
| Agents.EventStore, sibling | EventStore 8.0.0 | 66 · `b911698070493de503473a54da667daf91116b19513c784b2d6cc5567a8e0361` |
| Platform EventStoreHost alone | EventStore 8.1.0 | 97 · `965f45a3ba52f6164fbbff66693f08047b00e69c99686b641bdc44a0691d0c66` |
| [Secrets.Inventory](EXT-SECRETS-BASE-1-owner-response-2026-12-27.md#installation-comparison) | Tenants Server and Contracts 8.2.6, EventStore 8.1.0 | 74 · `da175b703e8cdd16cbbc4efbfdc99ac3b86d224756bd74f0acd7305aec0a59ac` |

SDK selection also matters. Repeating the UiHost restore with the repository’s latest-patch selection, 11.0.101, produced 48 packages with a different inventory SHA-256, `a1966fcedb05b0a8c7a3056d759da793d66b1694b0a346ccdd2c37ead1ee585c`. Pin the SDK used for both bundles.

The [owner lock](../../../../eng/owner-packages.lock.json) SHA-256 `11d50edf0829c9edfa2c0c7e6774a694fa014128d5d53490a7eedb7f9c4819f0` retains eight EventStore 8.0.0 packages, Parties Contracts and EventStoreExtensions 4.1.0 and Tenants 8.2.6. It omits Agents and Parties.Client. The [current source binding](../../../../eng/current-tuple-source.json) also omits Agents. Compare [release provenance](../../../../src/Hexalith.Platform.Composition/Declarations/provenance.json) with the cached archives below. Matching top-level Host packages cannot settle subproject or loaded assembly compatibility.

| Cached package | Declared repository commit | Archive SHA-256 |
| --- | --- | --- |
| EventStore.Gateway 8.1.0 | `9a7bdde3d0a35aca1f08101754628cdf54eaeacf` | `2826db8bc62bd1b82a856eedc0ff8a8142626802f290dd4e44b5eb7ad146b37d` |
| Parties.Client 4.2.0 | `b4aa462828315a977c35206c11f5bfb3082d79bd` | `4236829cfac0c5fc103f6b460c3fcf7a2eb1967dd1f0f2bc88958240a2809103` |
| Parties.Contracts 4.2.0 | `b4aa462828315a977c35206c11f5bfb3082d79bd` | `ed525d473495062cdded4000dbff7a13c878c43962318b4a86673b5b34c4b1e6` |
| Tenants.Server 8.2.6 | `f7c7b7e6d1bee245c89ba09f8a8ef492aceea8d6` | `0485b5a912a569094ff6b47e34f82da2bd7865b4e3cb5463e74572fe81437105` |

**Reconciliation required.** Platform and Builds must identify one active root and supported Release graph with each owner, explain the lock differences, pin the generated gateway bindings and extension API, and obtain [exact-source CI evidence](../../../../docs/contracts/candidate-and-attachment-policy-v1.md) for any candidate claim. The direct route aligns the observed project versions but establishes no runtime verdict. Any necessary pin change belongs in separate work.

Before approval, name immutable public references and digests for the selected services, Host and UiHost bundles, images, transport, release, signing and operational profiles, harness, case manifest and owner inputs. Include synthetic tenant and workload scopes only. Exclude credentials, private material, vault locations, personal data and content. The [old Host profile][history] had 14 empty slots and five checkout paths. No accepted base bundle hashes or current service image digests were found. The Dapr runtime catalog version 1.19.3 and historical daprd SHA-256 `b7f7d296f01f0b4b82bf3c5f087ecf26165ce08caf3e87f94b8c72b9e11873f8` supply no current installation. After commitment, compare actual process assemblies, bundles, image IDs and profile bytes to the selected targets in both submissions. Reject substitutions or unexplained differences.

## Verifier prerequisites and later proof

Seven references in [mvpOperationalInputs][form] remain null. The command needs public identities, revisions and digests for the inputs below. Installed readbacks and recovery outcomes follow commitment. Preserve the legacy form and its custody restrictions.

| Owners and group | Pin before acceptance | Installed observations and references |
| --- | --- | --- |
| Platform identity, Tenants, Parties · `currentIdentityAndApprovers` | Subject mapping, two synthetic tenants, principal scopes, freshness rules, global-administrator projection, Party versions and `acceptedIntegrationReference` | `currentAuthorityAndBindingEvidenceReference` with membership, expiry, revocation and unique fresh Human binding through admission |
| Platform Host, Agents and EventStore · `authenticatedIngressAndReplay` | Gateway trust, extension policy, operation matrix, private registrar scope, ACL revisions, restart controls and authoritative state reader | `installedAdaptersAndAclEvidenceReference`, `persistedReplayRecoveryEvidenceReference` |
| Platform storage and Host, EventStore recorder · `durableDenialAndRecovery` | `acceptedReplicaPlacementAndFailureModelReference`, workload, capacity, epoch, distinct recorder, drain and recovery scopes, fault controls | `installedWorkerAndAclEvidenceReference`, `persistedDenialRecoveryEvidenceReference` |

Require [Secrets](EXT-SECRETS-BASE-1-owner-response-2026-12-27.md) and [Parties identity](https://github.com/Hexalith/Hexalith.Parties/blob/8d57904c37f6f53165382ba3834bda75aeef9888/_bmad-output/initiative-parties/EXT-PARTIES-IDENTITY-1-scope-approved-2026-12-27.md) on the exercised paths under the rules below. Both remain Uncommitted. Confirm EventStore and Tenants services and any exercised Conversations dependency. Parties owns Branch B provisioning, classification, liveness and PartyId-only approver selection. Its [current Human read](../../../../references/Hexalith.Parties/src/Hexalith.Parties/Queries/PartyIdentityQueryService.cs) still depends on custody and an expected actor. The [Agents adapter](../../../../references/Hexalith.Agents/src/Hexalith.Agents.Server/Ports/PartiesAgentPartyDirectory.cs) retains bundled checks and source-only identity behavior. Require released-client parity. Separate caller proof from candidate lookup, verify revision through admission, deny Organization-as-Human and keep historical `ResolveAtAsync` closed.

**Installed acceptance cases.** Retain all [Host cases](operational-control-plane.md#host-cases), including the following persisted observations.

- Show real authenticated gateway and UI policy enforcement, two-tenant isolation, Party-free administrators, Tenants global administrators, revoked or forged authority refusal, scoped Workflow and safe telemetry. No private writes by public, handler or Workflow identities.
- Race private `NoStream` appends of `TrustedEnvelopeFirstSeen` to `system/TrustedEnvelopeReplay(Issuer, DeliveryNonce)` before construction. Inspect one canonical-plus-tag digest, tenant, logical ID, key version, first-seen time and original 604800 s deadline. Exact retries reach domain idempotency without renewal. Reconcile lost acknowledgement after restart. Changed fields, uncertain outcomes and ledger outage dispatch nothing.
- Confirm one deterministic content-free `SecurityObservationId` before a classified denial. Route by authenticated actor tenant, Workflow target or reserved system. Test replica loss, stale epoch, conflict, measured daily load and outage backlog. Require exactly one `SecurityEventRecorded` per ID on `SecurityEventLog(RoutingTenantId, UtcDay)` before acknowledgement. Recover lost spool and recorder responses by exact lookup. Spool refusal yields `SecurityAuditUnavailable` before construction. Block tenant-access and audit readiness until drained. Check canaries across responses, events, projections, Workflow state, logs, traces and evidence.

Keep `system/provider-catalog` writes refused without dispatch while the status reader excludes system. Agents 5.6 retains gateway enrollment, query verifier, catalog observation and Dapr concurrency proof. Keep OD-DAPR-SECURITY-1 open with Security and Builds. R0 permits no inference or content execution.

## Decision and handoff

The Platform Maintainer must explicitly accept all nine fields for this ID in the [Agents register][register]. Record the date and source link for that separate decision. Delivery and live proof may follow commitment. A partial return stays `Uncommitted`. Changes to owner, artifact, target, behavior, command or evidence level require renewed acceptance. A failed check or drift blocks use.

Only the named owner may then run the registered command at the exact accepted installation. Check every additional dependency actually exercised. Missing or `Uncommitted` blocks execution. Require `Available` and passing at that target, or, for mutually dependent `Committed` records, prior explicit owner approval and registration of a bounded joint procedure naming participants, targets, inputs, commands, order and pass criteria. Only those owners may execute it. **None is approved.** Keep consumers closed.

Only a complete out-of-process pass on real transport supports `Available`. Retain harness and environment identities, target and input digests, UTC timestamps, individual outcomes, persisted end state and sanitized receipt links. Reject skips, stale results, fixtures and refusal-only runs. Story 12.9 compares actual loaded artifacts and independent receipts on one installation. It need not delay an eligible individual check.

For the Agents PO, preserve the [consumer gates](operational-control-plane.md#consumer-boundary). Both Platform records and Parties identity must reach at least `Committed` before local 5.27. Live 5.26 requires 5.27 and all prerequisites complete plus all three `Available` and passing there. Preserve the four-record filter, `CommittedAgentDependencyAvailability`, `AgentLaunchReadinessPolicy`, `DependencyNotAvailable`, `PayloadProtectionUnavailable` and FR-34. Keep 5.6 topology, 6.1 Workflow and Level 5 separate. RQ-R0, RQ-R1a, RQ-R1b and RQ-1 remain **NOT READY**. RQ-R2 stays closed.

The bundled Platform records remain Committed and unavailable at `abbec4093715c1db854433119b32d4e16df20d08`. Preserve the missed 2026-10-08 date, commands, bindings, hashes, phase order and journals. D9 withdrew prior estimates. Dropped 12.2 and OQ-5.4-1 grant no authority here.

[agents]: https://github.com/Hexalith/Hexalith.Agents/blob/a42705773d781dc2905b44af8d2f008b3539f3a0/_bmad-output/initiative-agents/tickets/epic-live-governed-setup-and-honest-readiness/evidence/story-5-26-owner-commitments-2026-12-27.md
[register]: https://github.com/Hexalith/Hexalith.Agents/blob/a42705773d781dc2905b44af8d2f008b3539f3a0/_bmad-output/initiative-agents/external-dependency-register.md#accepted-status-semantics
[form]: ../../../../docs/implementation/story-5-4-coupled-delivery-2026-10-25/owner-decisions.json
[scope]: operational-control-plane.md#decision-sources
[work]: tickets/tickets.toml
[history]: ../../../../docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-decision.md
