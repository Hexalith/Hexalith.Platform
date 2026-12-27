# Operational control plane acceptance for [Platform Epic 12](epic-enroll-the-agents-host-composition-ext-host-1.md)

**2026-12-27 · Planning only.** The Platform maintainer approved scope, compatibility cases and timing. No base command, target, date, current installation, registered acceptance or installed receipt is supplied here. No access, deployment, execution or register edit is authorized.

## Separate owner returns

Read each column as a separate draft for the Agents register. Keep unresolved fields explicit. The [source inventory](#decision-sources) records the dated scope decisions. A later nine-field decision needs its own date and source.

| Field | EXT-SECRETS-BASE-1 | EXT-HOST-BASE-1 |
| --- | --- | --- |
| Owner | Platform Maintainer | Platform Maintainer |
| Repository | Hexalith.Platform | Hexalith.Platform |
| RequiredArtifact | Operational OpenBao 2.6.2 through Dapr, envelope and replay profile, tenant DigestKey, distinct system observation and manifest keys, authenticated opaque Provider lookup | Platform DomainService/UI, authenticated authority, EventStore, Dapr Workflow, private replay, replicated denial spool, restricted recovery, health and safe telemetry |
| TargetVersionOrCommit | TBD pending immutable adapter and verifier selection | TBD pending immutable host, UI and verifier selection |
| TargetIntegrationDate | TBD pending current profile, workload access and any separately scoped recovery schedule | TBD pending Secrets, Tenants, Parties, EventStore and storage delivery windows |
| CompatibilityContractAndVerificationCommand | Agents AD-9/14/16/17/21/22/29/30 and [Secrets cases](#secrets-cases). Command, working directory and sanitized pins TBD in 12.5 | Agents AD-3/16/17/23/30 and [Host cases](#host-cases). Command, working directory and sanitized pins TBD in 12.8 |
| RequiredEvidenceLevel | Live installed Level 4 for availability, separate consuming Level 5 | Live installed Level 4 for availability, separate consuming Level 5 |
| AcceptedStatus | **Uncommitted** | **Uncommitted** |
| ConsumingStories | Agents 5.26, prospective local 5.27, 5.5, 5.6 including installed proof for 5.25, 5.7, 5.8, 6.1, 6.3, 6.4, 7.3, 8.4 and RQ-R0/R1a/R1b | Agents 5.26, prospective local 5.27, 5.5–5.7, 5.8, 6.1, 8.9 and RQ-R0/R1a/R1b |

## Commitment and execution

1. **Prepare independently.** Stories 12.5 and 12.8 deliver actual base-specific executable commands with documented working directories, versioned case inventories, sanitized input manifests and refusal diagnostics. Test preflight offline against missing, changed, self-approved and old bundled inputs, including an incomplete or skipped case. Expect refusal before live effects and no availability claim. Local tests, prepared packets, LocalScaffold, the old Full runner and the old Secrets qualifier cannot pass either new record.
2. **Commit per ID.** Require the named owner to accept all nine fields explicitly in the Agents register with a dated source, exact package version or immutable commit, supported integration date, executable command and pinned inputs. Missing, partial or declined decisions stay Uncommitted. Commitment may precede delivery and live evidence. A change to owner, artifact, target, behavior, command or evidence level returns the record to Uncommitted pending renewed acceptance.
3. **Qualify per ID.** Only the named owner may exercise a Committed component via its registered command on the accepted installation. Every other dependency actually exercised must be Available and passing there. Mutually dependent Committed records need separate prior owner approval and registration of participants, exact targets, inputs, commands, order and pass criteria. Only those owners may run that bounded procedure. **None is approved.** Keep consumers closed. A complete Secrets-only run can precede Host and Parties if it exercises neither. Never use a fixture to omit a required installed case.
4. **Accept per ID.** Only a complete, live, out-of-process Level 4 pass over real transport supports Available. Retain harness and environment identities, target and input digests, timestamps, case outcomes, persisted end state and sanitized receipt links. Missing, skipped, fixture-only, stale, mismatched and refusal-only evidence fails. Drift or failed verification blocks use even after a previous pass. No verifier writes its own acceptance.
5. **Reconcile in 12.9.** Apply the preceding gates as soon as each record is eligible. The final comparison never delays an eligible individual run. Reuse an existing receipt only if still valid on the exact shared target. Complete outstanding authorized component checks, compare loaded identities and persisted results across owners, and withhold the integrated handoff on any gap. Include Parties' own identity receipt for Party-dependent paths. Report separate decisions to Agents. A passing Platform story cannot change a register or open a consumer route.

### Consumer boundary

- Parties owns the third record, `EXT-PARTIES-IDENTITY-1`, including its commitment and proof. All three records remain Uncommitted. Each must reach at least Committed before Agents splits and refines local 5.27. That story covers matrix v9, 110 routes and both prefixes, Server ports and retired-route HTTP 422. It permits no external execution. At that split Agents sets 5.26 to `after = [2, 23, 24, 25, 27]`.
- Live 5.26 requires 5.27 and all other prerequisites complete plus **all three Available and passing** on the exact installed targets. Preserve the four-record filter, `CommittedAgentDependencyAvailability`, `DependencyNotAvailable`, `PayloadProtectionUnavailable` and FR-34. Keep 5.6 topology, 6.1 Workflow and consuming Level 5 separate. RQ-R0, RQ-R1a, RQ-R1b and RQ-1 remain **NOT READY**. Later profiles retain every additional gate.
- Preserve the bundled Platform records at `abbec4093715c1db854433119b32d4e16df20d08`, Committed with missed 2026-10-08 date, commands, bindings, hashes, phase order and journals. D9 withdrew the estimates. OQ-5.4-1 grants no authority to these replacements. Story 5.4 remains incomplete.

## Secrets cases

**12.3 → 12.4 → 12.5.** First prove the [manifest contract](tickets/story-verify-solooperatorv1-manifests-with-a-dedicated-system-key.md) offline. Then bind the authenticated operational services and observer. Repeat every case in the installed Secrets verifier, including independent current inventory and effective access readback.

| Exercise | Required result |
| --- | --- |
| Exact profile and delivery | Bind issuer, audience, version, validity and canonical HMAC-SHA-256. Compare tags in constant time. Accept lifetime up to 300 s and future skew up to 30 s. Reject wrong audience, expired delivery at the exclusive end, stale profile and tampering. Healthy retired envelope keys verify only inside 600 s overlap and their technical window. Emergency revocation takes effect immediately. |
| Recovery | Recovery horizon 86400 s. Retention floor is max(300 + 30 + 600, 86400) = 86400 s. Require exactly 604800 s for the Agents replay contract. Redispatch with a healthy key, fresh nonce, times and tag preserves logical ID, idempotency tuple and payload fingerprint. Host owns persisted admission. |
| Isolation and rotation | Prove two tenants cannot interchange purposes, keys or versions. A retained tenant DigestKey still verifies its recorded digest across routine rotation. Only reserved `system` supplies observation digests. Use a distinct system manifest key for RFC 8785 bytes excluding `HmacTag`. Test missing, malformed, tampered, unknown-version and revoked inputs. Agents 5.5 owns startup and every-readiness `OpenDecision` refusal. |
| Provider observation | Bind authenticated caller, Provider, model and opaque handle through the Agents observer. Only UTC observation time and one of `Resolvable`, `Missing`, `Denied`, `Unresolved`, `Unavailable` leave the adapter. Only a fresh valid positive supports `Configured`. For selection/activation, absent handle or Missing means `NotConfigured`. Denied, Unresolved and Unavailable mean `Unavailable`. Exercise wrong scope, rotation, stale authority, revocation and outage. No inference. |

Use synthetic canaries to check events, projections, Workflow state, responses, logs, traces and retained evidence for leaked credentials, key material, content and vault locations. Apply the same check to Host. Pin actual Dapr transport, OpenBao image digest, inventory and authority installations, public trust digests, exact profile bytes, versions/windows, policy references, observer contract and case plan. A single enrolled credential lookup does not implement the observer.

## Host cases

**12.1 + 12.4 → 12.6 → 12.7 → 12.8.** Use synthetic inputs and simulated persistence only in isolated development tests for 12.6 and 12.7. Neither demonstrates installed ingress or replication. Compose existing owner services without an Agents AppHost, Aspire project or ServiceDefaults. Bind host/UI bundles, service versions, release and signing profiles, transport, tenant and principal scopes, gateway trust, private ACL revisions, storage topology and epoch, harness and case digests. Require all cases below from the independent installed Host command. Its exercised Secrets and Parties seams require exact-target availability or the separately registered owner procedure. A Committed Host alone cannot exercise them.

| Exercise | Required result |
| --- | --- |
| 12.6 · Authenticated composition | From real ingress through the gateway, verify two tenants, fresh subject/role and applicable Party authority, revocation and expiry. Reject forged extensions, stale or mismatched bindings, cross-tenant access and wrong role, stream or event. Party-free administrators need no Party. Confirm Platform Operator against Tenants' `global-administrators` projection. Supplied test context and process-local proof cannot establish cross-process trust. Bind Dapr Workflow with scoped access policies, health and safe telemetry. Test the existing UI authorization policies and confirm disabled or incomplete configuration exposes no new route. |
| 12.6 · Replay admission | Verify the current Secrets envelope and use the distinct system observation key for denials. Only a private registrar may conditionally append `TrustedEnvelopeFirstSeen` with expected `NoStream` to `system/TrustedEnvelopeReplay(Issuer, DeliveryNonce)` before target construction. Race first uses. Inspect one persisted canonical-plus-tag digest, tenant, logical ID, key version, first-seen time and original 604800 s deadline. Exact retry alone reaches domain idempotency without renewal. Recover by authenticated exact lookup after lost acknowledgement and restart. Changed fields, tag, tenant, ledger outage or uncertainty cause zero dispatch. |
| 12.7 · Durable denial | Before a classified response, persist one deterministic content-free `SecurityObservationId` using strong conditional writes with current authority and epoch. Route by authenticated actor tenant, authenticated Workflow target or reserved `system`, never the claimed foreign tenant. Verify exact retry, conflict, unavailable store, replica loss, daily partition load and outage backlog. Inspect actual replica count, placement, persistence, accepted failure model, workload, capacity and measured limits. No invented rate target. A single PVC or pilot label proves no replication. |
| 12.7 · Drain and recovery | With distinct restricted recorder, drain and recovery identities, persist exactly one `SecurityEventRecorded` per ID on `SecurityEventLog(RoutingTenantId, UtcDay)` before acknowledging. Reconcile lost spool and recorder acknowledgements by exact lookup after restart, outage and recovery. Reject stale epochs and duplicate or divergent outcomes. Deny private calls to public, handler and Workflow principals. Spool refusal yields `SecurityAuditUnavailable` before construction. Keep tenant-access and audit readiness blocked until drained. Check recovery releases only those blockers. |

Until 12.7 supplies durable denial, 12.6 must fail closed on missing audit capability. Keep `system/provider-catalog` writes refused without dispatch while the status reader excludes `system`. Report this to Agents 5.6 alongside installed gateway enrollment, query verifier, catalog observation and Dapr concurrency proof. Keep `OD-DAPR-SECURITY-1` open with Security and Builds for the exact tuple and 6.1 Workflow evidence.

## Owner prerequisites

| Owner | Return before relying on the integration |
| --- | --- |
| Agents | Review the 12.1 declaration and dependency contracts. Supply exact Server, UI and EventStore extension builds, observer and manifest interoperability cases, canonical delivery and retry identity, authenticated subject mapping, operation requirements and gateway proof contract. Own domain idempotency, adapter adoption, 5.5–5.7, the register and consuming gates. |
| EventStore | Confirm the supported extension API and actual package graph. Provide authenticated gateway trust, private registrar/recorder permissions, conditional append and authoritative exact lookup for both stream families, including persisted restart and lost-ack results. Exclude public, handler and Workflow access. |
| Tenants | Supply authoritative tenant membership, current roles and global administrator projection bound to authenticated subjects, including freshness, expiry, revocation and two-tenant denial evidence. |
| Parties | Independently accept and prove EXT-PARTIES-IDENTITY-1. Supply versioned Branch B provisioning by the Agents Service Principal, immutable tenant/Agent ULID → one `hexa` Organization with exact retry, conflict and restart proof. Supply current classification, liveness and unique active Human binding, including authorized PartyId-only approver lookup without caller assertions. Return non-PII actor ID, source position, observation time, binding version and validity through admission. Test rebind, revocation, ambiguity, rollback, stale and cross-tenant refusal. Match package and source over the gateway. An Organization cannot act as a Human. Keep historical `ResolveAtAsync` closed. |
| Platform | Own composition, authenticated adapter binding, trust and ACL isolation, operational inventory, accepted storage failure model and both verifiers. Coordinate Conversations where applicable. Do not reproduce owner behavior. |

### Canonical gaps

Read [owner-decisions.json](../../../../docs/implementation/story-5-4-coupled-delivery-2026-10-25/owner-decisions.json) under `mvpOperationalInputs`. All 13 references below are null. Collect public input pins for acceptance separately from the installed results that follow commitment. Preserve the form's legacy custody restrictions, independent issuer, backup and maintenance decisions.

| Group | Accountable contributors | Outstanding references |
| --- | --- | --- |
| currentOperationalProfile | Platform inventory/HMAC | `currentAcceptedProfileReference` for two hosts, two callers, four exact current tenant versions and technical windows plus separate system keys. `timestampFormatCompatibilityEvidenceReference` for strict UTC Z without rewriting retained +00:00 bytes. |
| currentOperationalProfile | OpenBao and cluster credential owners | `credentialAndScopeEvidenceReference` for distinct effective data and metadata grants, policies, expiry and revocation. `ownerMetadataCredentialRecordReference` for the metadata-only workload identity, object revision and authenticated provenance. |
| currentOperationalProfile | Operational service and key owners | `freshAuthorizedReadinessEvidenceReference` including current inventory and `rotationAndRevocationEvidenceReference`. |
| currentIdentityAndApprovers | Platform identity, Tenants and Parties | `currentAuthorityAndBindingEvidenceReference`, `acceptedIntegrationReference` |
| authenticatedIngressAndReplay | Platform host/identity and EventStore registrar | `installedAdaptersAndAclEvidenceReference`, `persistedReplayRecoveryEvidenceReference` |
| durableDenialAndRecovery | Platform storage/host and EventStore recorder | `acceptedReplicaPlacementAndFailureModelReference`, `installedWorkerAndAclEvidenceReference`, `persistedDenialRecoveryEvidenceReference` |

The retained `exactKeyInventoryEvidenceReference` describes four tenant paths on October 29. The profile and verified leases expired October 28, version 2 verification ended November 3 and the temporary operator grant was reversed. Neither system key is evidenced. The old Host profile has 14 unfilled slots and five checkout paths. None establishes current authority.

Preservation remains open. Cluster owners lack continuous authenticated Secret write evidence from revision 36774577 through retirement. Revision 53260889 was a pre-deletion observation. Require fresh provider facts, separate Memories PostgreSQL/TLS and Agents register dispositions and accepted preservation evidence before any dependent maintenance. No baseline rewrite, extension, grant or recovery follows. Backup lifetime, privileged restore and recovery acceptance remain with the existing owners.

## One installation

The [approved reviews](#decision-sources) compared Platform `504e7ebf429db1c8c3ef6599db01f528dcb1c13d` with these direct sources. These are comparison inputs only.

| Component | Reviewed source |
| --- | --- |
| Agents | `0484b9f6eea650e19094951586a40240ba49d4c8` |
| EventStore | `062e2d883c616e4ac04f3b6b30ece28e7c869020` |
| Parties | `b4aa462828315a977c35206c11f5bfb3082d79bd` |
| Tenants | `f7c7b7e6d1bee245c89ba09f8a8ef492aceea8d6` |
| Platform Builds | `4abb324547789db4f304f0a56fda67b3f90f1866` |
| [Platform owner package lock](../../../../eng/owner-packages.lock.json) | SHA-256 `11d50edf0829c9edfa2c0c7e6774a694fa014128d5d53490a7eedb7f9c4819f0` |

- **Platform Release** and its direct Agents reference select EventStore **8.0.0** from the [Platform Builds catalog](../../../../references/Hexalith.Builds/Props/Directory.Packages.props). The [direct Agents import](../../../../references/Hexalith.Agents/Directory.Packages.props) finds that catalog with nested submodules absent. The lock covers eight EventStore packages and no Agents packages.
- **Sibling Agents Release** selects **7.6.0** from [its own Builds catalog](../../../../../agents/references/Hexalith.Builds/Props/Directory.Packages.props) at `f2b7186a7c9e95a74236320d12aa7ef2db4b38e5`. The opt-in [Host](../../../../src/Hexalith.Platform.Agents.Host/Hexalith.Platform.Agents.Host.csproj) and [UiHost](../../../../src/Hexalith.Platform.Agents.UiHost/Hexalith.Platform.Agents.UiHost.csproj) default `HexalithAgentsRoot` to that sibling. A common EventStore gitlink does not fix a package version. Both catalogs select Parties 4.1.0, Tenants 8.2.6, Dapr.Workflow 1.19.1 and Dapr runtime 1.19.3.
- **Release provenance.** EventStore tags and cached Gateway package metadata identify 8.0.0 at `2ecaf16cdea445be8310d0a1666528f8ddfd50a5` and 7.6.0 at `7642e92e54ded6f5337a0ab8f86929b34c1ce515`. Neither is the direct EventStore source revision above.
- **Source histories differ.** Agents refers back to Platform `5981ffab` (itself referencing Agents `7e612f99`, EventStore `2ecaf16c` and Parties `86cb1bad`) and Tenants `cc98de9f`. Parties references EventStore `1885c4e8`. Preserve these relationships without initializing nested submodules.
- **Decision for 12.5, 12.8 and 12.9.** Keep pins unchanged. Record the explicit active root, direct revisions, Builds catalog, Release restore graph including transitives, package identities/hashes, extension API, loaded assemblies per process, host/UI bundles, images, transport and installed profile digests. Compare both submissions and actual installation with the owners. Require [exact-source CI evidence](../../../../docs/contracts/candidate-and-attachment-policy-v1.md) for candidate claims and live proof for installed behavior. Refuse silent sibling fallback, unexplained substitution, drift or unproven compatibility. The catalog split alone establishes neither runtime failure nor compatibility. A required pin change needs separate work.

## Decision sources

These SHA-256 values identify the reviewed documents only. The Agents working tree contains the approved sequence. Its earlier committed handoff at `7195fb70` predates the clarification.

| Input as reviewed on 2026-12-27 | SHA-256 |
| --- | --- |
| `/mnt/data/EXT-SECRETS-BASE-1-scope-approved-2026-12-27.md` | `907403161b1caa8a1c0cff5af97810b5d15fd93a5955f214e46f50d6a2de277d` |
| `/mnt/data/EXT-HOST-BASE-1-scope-approved-2026-12-27.md` | `d71e269135cbfb69f856a1e1a2166f4f98f8c7668323e1a9dd864b7cfb7caa9b` |
| [Agents 5.26 handoff](../../../../../agents/_bmad-output/initiative-agents/tickets/epic-live-governed-setup-and-honest-readiness/evidence/story-5-26-owner-commitments-2026-12-27.md#acceptance-and-sequencing) | `0f6c13d34c0835fd61ec170b856ae0c798e324b1b3697e7d7a918ae88e5b629a` |
| [Agents register](../../../../../agents/_bmad-output/initiative-agents/external-dependency-register.md#accepted-status-semantics) | `50fe86cf40c3d48b521c6f71c7a93c23823fbd46bd38ee877b6b50d49ab29287` |
| [Platform owner form](../../../../docs/implementation/story-5-4-coupled-delivery-2026-10-25/owner-decisions.json) | `ea866998010074dcd85d12a4c396d6cde0732d2e91add68f83c1461f6ba5a604` |
