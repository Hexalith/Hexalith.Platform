---
title: 'Prepare two isolated Development starts'
type: feature
ticket: '8'
created: '2026-12-23'
status: built
baseline_revision: '5193541ca940870d0722c81e7d91270c6c4f281f'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 4
context:
  - docs/implementation/story-13-1-readiness.md
  - docs/implementation/story-13-1-operator-decision.md
  - docs/implementation/story-13-1-approval-templates.md
  - docs/works-host-parity.md
  - _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md
  - docs/contracts/realm-contract-v1.md
  - docs/works-development-catalog-profile.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E13-REQ-01, E13-REQ-02, E13-REQ-06, INV-1, INV-2, INV-3, INV-4

**Problem** Shared storage could corrupt prior evidence. Recovery lacks Linux providers.

**Approach** Prepare two empty Aspire fleets under signed authority with independent recovery.

## Boundaries & Constraints

**Always:** INV-1 preserve issuer, audience, tenant, surface, workload and delegation enforcement. INV-2 preserve single-writer Development isolation and all guards. INV-3 exclude credentials, identities, paths, receipts and payloads from evidence. INV-4 leave topology and receipts to Works and EventStore.

**Never** Provision, listen, activate, publish or test live in this build. Leave package rehearsal to 13.11, caller exercise to 13.12 and component qualification to 13.16. Keep 13.1 open and 13.2, Step 5b and the race on hold.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| E13-REQ-01, INV-3 | Plan twice | Same fixture | Identical value-free plan, no sockets, writes outside scratch, certificate generation or changes | Reject conflicts before apply |
| E13-REQ-01, INV-1 | Infrastructure only | Signed VM changes and disposable probes | Only listed operations | Deny selected realm, subject, writer and UI |
| E13-REQ-02, INV-2 | Two starts | Simulated execution release | Same server, loopback context and tenant sdk415-tree-q131-01, one writer, depth 32, quota one | Preserve first fleet offline until closure |
| E13-REQ-06, INV-4 | Unsafe input | External Redis, shared volume, existing profile targeting other Redis, public listener or stale decision | No fallback or reuse | Stop before affected action |
| E13-REQ-06, INV-2 | Interrupted apply | Either side of each allocation | Reverse only owned DNS, trust, files and resources | Quarantine unconfirmed cleanup |

</frozen-after-approval>

## Code Map

- `infrastructure/works-registry/operator_service.py` — Reuse signature, history and freshness checks separately from caller `read_run`.
- `infrastructure/works-registry/recovery.py` — Implement `_call` providers. Reuse `arm`, `allocation`, `authorize_allocation` and `transition`.
- `src/Hexalith.Platform.Composition/WorksPreviewModel.cs` — Preserve policy and ordinary Compose, AddResource, verifier and harness refusals.

## Tasks & Acceptance

**Execution**
- [x] Keep ordinary login and restart guards intact. Give the same restricted preparation host a distinct internal transition from the first bound, pre-login state to the second fresh realm without user operations. Reuse the protected peer transport, claim checks, revocation confirmation, absent credential path check and fresh authority callback. Never simulate a login or grant access. Verify this path in WorksRegistryServerTests with the existing in-memory peer transport on one real bound server. Model the manager's matching actions for both starts in Python and document the separate 13.12 caller path.
- [x] Match the complete SDK bootstrap for each receiver, including isolated AuthorityRole, actual DeclaredInvocations from the effective ACL, technical HTTP ReceiverProfile and correct per-receiver Role. Inspect DevelopmentRouteCatalogAspireExtensions, DevelopmentRouteCatalogInputs and WorksPreviewModel. Reject missing or changed authority, invocation or role settings before credential delivery and handover. Keep raw material private and provider receipts compact.
- [x] Reuse the independent drain and fence protocol for every external probe, credential delivery and handover. Persist a bounded one-use command intent before each, recheck the selected signed authority immediately before submission, and send an active label distinct from the lifetime references. On loss or interruption, recovery must fence any outstanding command before removal. Preserve the original deadline, independent timer and authentic server callbacks during handover. Withhold all unrelated forward work during a command. Enforce this in the fixture and test owner loss.
- [x] Support lost replies during cleanup of an interrupted scope. Verify remaining original resources, files and previous stage records independently, including a volume-only scope and actual stop, container removal and volume removal. Handle a lost shared lease release via durable intent and independent exact readback. Test these cases and maintain refusal on replacement or unsolicited changes.
- [x] Complete the gateway view with the exact selected Works owner, adapter and sibling DLLs, read-only for the gateway alone. Use the direct EventStore DevelopmentRouteCatalogOwnerPreparationExtensions receipt and actual 0400 snapshot files. Verify contents, source paths within the private snapshot, the receiver bootstrap settings and access. Keep the receipt and logs private. Use compact directory evidence and bounded streaming digests so real-sized assembly sets fit all protocol, journal and receipt limits. Test drift and missing access with inert files.
- [x] Require empty stores before startup. Check actual dependencies in DaprSelfHostedMtls and the EventStore owner-read observer. Permit only positively identified new control-plane initialization on handover. Verify ownership and isolation of the bound directories, including an independently verified empty logical Scheduler with no jobs or reminders on the exact new instance. Preserve refusal of retained or unknown state. Model actual initialization before the late Admin observation. Keep Redis and discovery empty of business state.
- [x] Persist and verify NSS ownership progress, including the original directory, private file identities and exact trust, to retire confirmed interrupted creation after a fence. Refuse foreign files. Reconcile a lost Docker stop reply during transition through durable intent and exact independent container and volume observations. Account for lost replies during related scope removal without weakening ownership or active running checks.
- [x] Use the bounded atomic journal snapshot for rollback and preserve cancellation under contention. After a fence accept confirmed unused external labels with a matching intent only on independent exact evidence and no contrary record. Add focused regression cases for all six third-review findings.
- [x] Keep the protected operator and recovery peer available for a fresh mutually authenticated observe-all after closure and a lost reply. Independent supervisor facilities may own their private endpoint and pinned machine credentials outside the disposable lease and run files. Verify their identity and reservation before allocation. Separate the lifetimes explicitly in the actual handlers and tests. Deny forward access after closure. Keep no application credential alive to support readback.
- [x] Provide the actual SDK bootstrap catalog to non-root enrolled processes. Inspect DevelopmentRouteCatalogAspireExtensions and DevelopmentRouteCatalogBootstrap. Use an owned per-scope private temp root for AppHost SDK outputs. Have the protected process manager supply a private per-process mapped view or equivalent access to the precise runtime files and coordination directory for enrolled receivers. Prove matching files and effective access under the target UID before handover. Never expose the overall fleet, digest ring, administration or peer keys. Cover missing access, changed inputs and cleanup on interruption.
- [x] Persist mount and installed role-file progress, including inode and digest, before continuing. After fencing recover positively identified partial tmpfs, role directories and files on withdrawal, and quarantine only what cannot be proven. Recheck installed bytes at each start. Validate lost retire replies by independently observing exact labelled identities during cleanup. Test real partial failures and in-place changes.
- [x] Pass the current admin allocation label during token delivery and supply the realm as a separate reference. Use the existing bounded atomic journal snapshot to poll the first-read marker without taking the server lock. Revalidate under lock on success within the original deadline. Normalize the Aspire version banner and metadata as Builds does, still requiring the exact release. Add regression tests for these cases.
- [x] Distinguish initial emptiness from the state after composition. Before handover require the SDK's exact matching private owner.json and empty owner.lock only, without any generation or retained business state. Inspect the direct EventStore DevelopmentRouteCatalogCustody. Model both writes in the simulated command. Keep discovery and Scheduler free of business state and the private workspace separate.
- [x] Give the gateway a separate, per-scope 0700 audit and delegation directory under the protected runtime root, accessible to its actual UID. Bind the same location to the Works delegation path. Retain and verify its ownership for cleanup without opening the fleet, profiles or role keys to other users. Verify the Dapr image repositories and tags against DaprSelfHostedMtls and the direct Builds catalog before arming.
- [x] Automate the protected VM realm-local bootstrap under the labelled realm allocation before requesting a token. Explicitly establish and verify the three distinct admin clients, principals, exact realm-management role sets, issuer and admin-event policy via the independent realm facility and actual realm observations. Ensure teardown covers them. Keep human administration distinct from the ordinary subject and application grants. Do not add password grants, master credentials or service accounts. Model a fresh realm without pre-existing admin clients in the fixture.
- [x] In each allocation recheck recovery arming and existing leases before the next effect. Keep the original deadline and bounded contention semantics. Verify the active enrollment with its original first-read deadline at both credential delivery and handover. Refuse --verify for incomplete or open journals. Simulate loss, delay and withdrawal at these boundaries.
- [x] Make cleanup independent of forward source, build, evidence and catalog availability. Retain the signed host policy and enough original component identity to inspect the scope offline. Reconcile interrupted volume, container and profile creation through durable progress and exact independent ownership checks after fencing. Never treat a missing receipt as proof of absence. Quarantine foreign or uncertain state, including an unacknowledged inode pin. Test interruption inside the provider, disappearing build roots and orphan pin targets.
- [x] `infrastructure/works-registry/{prepare,operator_service,recovery}.py` and `eng/works_toolchain.py` — Implement `--plan-only`, separately signed `--components-only` and idempotent apply, verify and rollback. Check VM, source, clock, tenant, images, tools and catalog-pinned daprd hash.
- [x] `infrastructure/works-registry/{works-registry-observe,works-registry-retire,recovery.py,peers.py}` — Wire the recovery peer, one-use fences, drain confirmation, independent revocation, O_TMPFILE and retained inode proofs. Roll back every exit.
- [x] `infrastructure/works-registry/{prepare,linux_host,enrollment}.py` — Reserve endpoints through handover. Automate private DNS, browser trust, distinct role certificates, protected run secrets and realm-only administration. Mount private server tmpfs and bootstrap outside checkouts and evidence. Disable proxies and request capture.
- [x] `src/Hexalith.Platform.Composition/{WorksPreviewModel,PlatformLocalRealm,WorksDevelopmentCatalogProfile}.cs` and `src/Hexalith.Platform.WorksRegistryHost/Program.cs` — Gate standalone Aspire and PreparedRealm internals at each effect. Bind private gateway HTTPS and exact read-only attribute prefix. Use DaprSelfHostedMtls, independent private profiles, digest rings, catalog custody, SQLite discovery, Scheduler and owned Redis per start. Copy statestore, pubsub and configstore preserving ACLs, both subscriptions and actor state.
- [x] `infrastructure/works-registry/test_prepare.py`, `eng/test_works_toolchain.py` and `tests/Hexalith.Platform.Composition.Tests/PlatformLocalRealmTests.cs` — Cover matrix, lost replies and withdrawal. Simulate external commands only.

**Acceptance Criteria**
- E13-REQ-01 — Before creation the tool shall verify both approved private non-loopback names, trusted SAN chains and port reservations.
- E13-REQ-01 — On each start the tool shall verify certificate validity and Keycloak 26.6.4 discovery at the exact loopback issuer on 19090.
- E13-REQ-02 — Before mutation the supervisor shall confirm arming and durable ownership intent.
- E13-REQ-02 — Before handover the tool shall prove the selected fleet empty and distinct.
- E13-REQ-06 — If authority, recovery, isolation or identity fails the tool shall withhold the action.
- E13-REQ-06 — If the first server authority read exceeds 30 seconds the supervisor shall initiate cleanup.

## Implementation Notes

The [Linux preparation guide](../../../../../infrastructure/works-registry/README.md) defines the signed host policy, four installed handlers and the independently supplied VM services. The tests simulate the external facilities and use the real approval, allocation, enrollment, recovery and readback paths. Infrastructure authority admits one disposable scope and three named probes only. The caller reservation retains its first scope offline until closure. No process listened or provisioned a VM.

The [caller exercise handoff](story-exercise-both-caller-starts-without-the-race.md#notes) records where to connect the driver before automatic rollback. [Infrastructure qualification](story-qualify-the-isolated-development-infrastructure.md) remains held. Verify the independent adapters and signed host policy there before any authorized component execution. The probes close on exit and their storage cannot be reused.

The historical incremental bundle, Platform and Works trees, current baseline and 18 direct checkouts were compared before implementation. This change moves no owner pin. Seven of the eight [readiness guards](../../../../../docs/implementation/story-13-1-readiness.md) remain byte-identical. The dedicated entry changes the SHA-256 of `WorksPreviewModel.cs` from `8eca9857f73e841b0b3bb1654f37ce1fd15129813948c85dbdcbb20859882af7` to `b021a328124ca82b6e2bbfe145e34cc57e58a6efa86e217affe47a0755618d45`. Require owner review of this delta and eventual exact-source CI. The ordinary activation paths still refuse.

The first review changes are implemented. The SDK may write only its lock and matching owner record before handover. The gateway gets an isolated audit directory. The VM adapter bootstraps the realm administration clients, and Platform checks the actual configuration before enrollment. Recovery retains the signed host policy and records intermediate ownership for partial allocations. Verification requires positive closure.

The supervisor now holds separate credentials and a reserved endpoint for independent verification after run teardown. Recovery checks mount and file identities and installed bytes, and confirms lost replies independently. Token delivery uses the active admin label. First-read polling waits for the atomic marker before taking the callback lock. The Aspire version probe accepts the pinned release with its CLI banner and build metadata.

The SDK writes the initial catalog at composition and the Admin observation only when its dependencies start. The process manager must map the exact inputs into four private receiver views. The observer checks effective access, process identity, namespace and content before handover. These facilities still require integration on the approved host.

The gateway alone receives read-only access to the verified owner DLLs. Handover checks the new Scheduler instance, isolated mount and initialization data against the independent observer, with zero jobs or reminders. Rollback persists cancellation before taking the journal lock. Recovery now records the NSS directory, database files and trust import, and verifies drained unused allocations and lost Docker replies against actual state.

Preparation advances the same bound server to the second realm through an internal pre-login operation. The ordinary restart still requires a login. The receiver check reconstructs the SDK's invocation grants from the selected ACLs using PyYAML. Each probe, credential delivery and handover now has an independent one-use command label. The observer reconciles a lost lease release or interrupted Redis removal against its original identity and progress.

All five final review corrections are in place. The receiver check verifies the complete Dapr spec and both effective authority coordinates. Key delivery uses the active private allocation. The independent observer confirms ownership of live processes before retirement. The audit and fleet directories each have their own removal record and absence check.

## Plan Change Log

1. The first review exposed mismatches between the VM simulation, the actual SDK files and process permissions, and missing authority and recovery checks during multi-step effects. Expand the execution tasks and fixtures to cover all ten review rows. KEEP deterministic planning, separate approval roots, the single protected server across both starts, exact scoped identity, reserved control ports, independent drain and readback, rollback on every exit, denial tests and ordinary activation guards. Retain the full offline matrix and do not weaken ownership checks to accommodate legitimate SDK state.

2. The second review exposed a dependency on credentials being destroyed, missing SDK file access and recoverable partial effects. Separate the observation service from the disposable assets, verify actual SDK access, and close the authority and readback gaps in the second table. KEEP all first-review protections, owner-private files, fresh enrollment, exact client and process identity checks, independent verification, original time bounds, retained partial progress, and ordinary refusals.

3. The third review found missing gateway inputs, an impossible empty directory check after Scheduler startup, and gaps under cancellation or interrupted operations. Verify the complete owner snapshot and the fresh logical Scheduler. Recover only independently confirmed partial effects. KEEP every earlier protection, the two-stage Admin receipt check, independent supervisor lifetime, strict isolated views, exact mounted identities, readback and all earlier tests. Preserve the frozen matrix, including empty business state, through both starts.

4. The fourth review identified a difference between the simulated and bound pre-login server, omitted bootstrap settings, commands missing from recovery, and interrupted cleanup cases. Extend the restricted handover and the existing verification and recovery paths to cover the fourth table. KEEP all earlier constraints and tests, ordinary restart and login enforcement, approval separation, the original deadline, single confidential process, isolated assembly and Scheduler checks, and positive independent verification.

## Review Triage Log

| First review | Verdict and route | Evidence |
|---|---|---|
| SDK custody | High · bad plan | DevelopmentRouteCatalogCustody creates owner.lock and owner.json during composition. The later empty-directory check refuses both starts. |
| Gateway access | High · bad plan | The gateway runs as a non-root UID. WorksRegistryActorServices requires the audit directory under the inaccessible 0700 root profile. |
| Realm capabilities | High · bad plan | An operator token request alone supplies no bootstrap for the three realm-local clients. KeycloakAdmin requires their exact authorized parties and the operator CREATE event. |
| Interrupted Redis allocation | High · bad plan | A fenced intent with a labelled container and volume but no final receipt blocks all further cleanup. Only DNS could previously be recovered from an interrupted write. |
| Server deadline | High · bad plan | Handover omitted the enrollment entry required by require_server_read_deadline. Credential delivery could overrun the original window. |
| Reservation checks | High · bad plan | The multi-step recheck uses current alone. It misses loss of the timer or lease between Docker operations. |
| Cleanup dependencies | High · bad plan | The observer loads source and build directories even for a recorded writer. A missing build root blocks process retirement. |
| Dapr images | High · patch | Preflight compares only the supplied digest. AddSentry and AddControlPlane select fixed repositories and a Builds version. Check both. |
| Open verification | High · patch | An armed empty journal has no pending identities to inspect. A successful verify must require completed preparation. |
| Inode pin | High · patch | A crash after touch or mount can leave an unrecorded target. The unused branch must refuse any such target. |

| Second review | Verdict and route | Evidence |
|---|---|---|
| Recovery peer lifetime | High · bad plan | OperatorCleanup opens a second connection after remove-all. The run has already removed both the operator key and endpoint required by serve_inherited. |
| SDK bootstrap access | High · bad plan | DevelopmentRouteCatalogAspireExtensions creates a private temporary directory and 0600 files as the AppHost user. The non-root gateway reads these files directly, separately from its audit directory. |
| Lost removal reply | High · patch | The external observer can prove the original identity removed after a command timeout. The inspect branch still demands owned on that retry. |
| Installed role bytes | High · patch | The installed copies used by Kestrel can change without a different inode. The trust check reads the original inputs only. |
| Bootstrap contention | High · patch | The poller holds the same nonblocking journal lock through provider checks as the server callback. The callback has no retry on that path. |
| Admin label | High · patch | Token delivery uses the earlier fenced realm label, even though its separate admin allocation is active. |
| Interrupted mounts | High · bad plan | Before a final receipt, local mounts and role files have no progress records for recovery to check. A recoverable withdrawal can leave them quarantined indefinitely. |
| CLI version output | Medium · patch | The direct Builds version probe accepts an Aspire prefix and build metadata. Comparing the complete output to the bare release string rejects the same version. |

| Third review | Verdict and route | Evidence |
|---|---|---|
| Gateway assembly access | High · bad plan | WorksPreviewModel selects a prepared owner. RunScopedRouteCatalogGateway loads its required assemblies and dependencies from the private metadata directory. The receiver mapping omits that directory. |
| Scheduler initialization | High · bad plan | Admin waits for a healthy Scheduler which initializes etcd in the scope's scheduler-data/dapr/scheduler. Requiring no directory entries after startup rejects this valid state. |
| Rollback under contention | High · patch | The CLI takes the journal lock to look up the first resource. A busy lock prevents remove_all from persisting the cancellation signal. |
| Interrupted trust | High · bad plan | The NSS database has no progress record between creation and the final provider receipt. The fallback cannot prove the identity of this local database after interruption. |
| Unused external allocation | High · patch | A durable intent precedes the first gate. Withdrawal there leaves an unused label that the drained observer confirms but the intent check rejects. |
| Lost Redis stop | High · bad plan | The Redis running check derives its expectation only from the final inactive receipt. A successful stop with a lost reply therefore strands a provably owned scope. |

| Fourth review | Verdict and route | Evidence |
|---|---|---|
| Pre-login server transition | High · bad plan | BindAsync reads authority before login. RestartAsync and ChangeRealmAsync require a started login. The fixture reads the new authority directly, masking the inability to advance the retained server during preparation. |
| Receiver settings | High · bad plan | The SDK sets AuthorityRole, DeclaredInvocations and receiver-specific Role and ReceiverProfile. The expected view omits them, losing the ability to detect drift before credential delivery. |
| Interrupted scope removal | High · bad plan | The partial proof includes the prior running flag. Stopping changes it, and the removal branch forbids partial proofs even for a recorded volume-only allocation. |
| Lost lease release | High · patch | The release command can time out after the broker drops the lease. A subsequent inspect still requires a held lease because shared has no retiring record. |
| In-flight commands | High · bad plan | Probes run after the scope label is fenced. Interactive delivery and handover also run without an outstanding drainable intent, leaving recovery unaware of an interrupted command. |

| Fifth review | Verdict and route | Evidence |
|---|---|---|
| Receiver isolation | High · patch | The effective configuration check compared only accessControl. The passing fixture retained Sentry on 50001 and lacked the scope's SQLite configuration. Compare the mTLS and discovery sections with the existing standalone selection. |
| Authority coordinates | High · patch | The SDK supplies StateStore and StateKey outside DevelopmentBootstrap. Include both existing profile values in the observed receiver view to catch a different authority cell. |
| Recorded process | High · patch | The recorded path checked process lifetime alone before _stop. Apply the existing exact inspect-allocation check to recorded live PIDs as well. |
| PKI delivery | High · patch | The gate checks the private allocation but the PKI request omits its label. Pass the same active label and deadline to the service. |
| Final directory removal | High · patch | After audit.rmdir or rmtree, the volume stage still requires the removed path on retry. Extend the existing removal records to both deletions and confirm absence independently before crediting either. |

## Verification

Run [story checks](story-prepare-two-isolated-development-starts.md#verification) and `python3 -B -m unittest discover -s infrastructure/works-registry -p 'test_*.py' -v` under [isolated verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). Check discovery, zero skips, guard deltas, pins and inert refusal. No CI credit.

Offline verification on 23 December passed 412 distinct cases with zero skips on the final implementation. The registry suite ran 153 cases including all 55 preparation checks. The toolchain ran 13, PlatformLocalRealmTests ran 93 and WorksRegistryServerTests ran 153. The isolated copy matched all 25 implementation, guide and test file hashes.

The audit matched passing tests to all five matrix rows, including both sides of allocation and owner loss. Two plans were byte-identical. Direct pins, Builds 6.22.2, .NET SDK 11.0.100, service unit validation, and refusal before launch without evidence all passed.
