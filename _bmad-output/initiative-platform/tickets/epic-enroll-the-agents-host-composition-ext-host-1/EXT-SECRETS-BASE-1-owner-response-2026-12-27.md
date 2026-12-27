# EXT-SECRETS-BASE-1 · Platform owner response

**2026-12-27 · Agents Story 5.26 · Uncommitted.** Return to the Agents Product Owner with fields 4, 5 and 6 open. No full decision, run authority or Level 4 receipt exists in the reviewed material. There is no complete commitment to approve yet.

**Approval on record.** On 2026-12-27 the Platform Maintainer replied “approve” to the scope, compatibility cases and timing review. The [decision inventory][scope] identifies `EXT-SECRETS-BASE-1-scope-approved-2026-12-27.md` by SHA-256 `907403161b1caa8a1c0cff5af97810b5d15fd93a5955f214e46f50d6a2de277d`. This response follows the [reconciled Agents handoff][agents]. Full nine-field approval date and source remain absent.

## Nine-field return

| Field | Value |
| --- | --- |
| Owner | Platform Maintainer |
| Repository | `Hexalith.Platform` |
| RequiredArtifact | Operational OpenBao 2.6.2 through Dapr, trusted-envelope HMAC and replay profile, versioned tenant DigestKey, distinct reserved-system observation and SoloOperatorV1 manifest keys, authenticated opaque Provider reference resolution |
| TargetVersionOrCommit | **TBD**. No nominated exact adapter package or immutable delivery commit with a compatible profile and pinned independent verifier. |
| TargetIntegrationDate | **TBD**. No supported date for consumable delivery and compatibility evidence. See [scheduling](#work-before-approval). |
| CompatibilityContractAndVerificationCommand | Agents AD-9/14/16/17/21/22/29/30 and all [Secrets cases](operational-control-plane.md#secrets-cases). **Command TBD**. [12.5](tickets/story-verify-the-operational-secrets-component-independently.md) must supply the executable, verified working directory and immutable input references below. |
| RequiredEvidenceLevel | Live installed Level 4 for availability. Separate consuming Level 5 at release. |
| AcceptedStatus | `Uncommitted` |
| ConsumingStories | Agents 5.26, prospective local 5.27, 5.5 manifest, 5.6 installed proof for 5.25, 5.7 activation, 5.8 vault digests, 6.1, 6.3, 6.4, 7.3, 8.4, RQ-R0, RQ-R1a and RQ-R1b with all additional profile gates |

## Work before approval

1. **Platform custody and Agents.** Complete review of [12.3's local result](tickets/story-verify-solooperatorv1-manifests-with-a-dedicated-system-key-result.md). The dedicated [manifest verifier](../../../../src/Hexalith.Platform.Custody/ReleaseManifestHmacVerifier.cs) now exists at `8970f9465355d533a106bae8774cad74641967e4`. Its 55 manifest tests used synthetic authority. Confirm shared wire vectors for 64 hex digits, UTC `Z` issuance and nonempty decision and evaluation arrays. The fixture establishes no production encoding. Agents 5.5 retains startup and every-readiness `OpenDecision` refusal.
2. **Platform operational owner and Agents, [12.4][work].** Bind the [Dapr adapter](../../../../src/Hexalith.Platform.Secrets.Runtime/DaprHmacAuthorityAdapter.cs) to the current inventory, including both system purposes. The [existing enrollment](../../../../eng/ext-secrets-1/provision_operational_hmac.py) covers tenant TrustedEnvelope and ContentDigest. The [single credential case](../../../../src/Hexalith.Platform.Secrets.Runtime/QualificationProviderCredentialWorkflow.cs) cannot supply the [Agents observer](../../../../references/Hexalith.Agents/src/Hexalith.Agents.Server/Ports/IProviderSecretReferenceObserver.cs). Bind authenticated caller scope independently of the Provider, model and opaque handle arguments. Confirm the adapter replaces the unavailable fallback.
3. **Platform verifier owner, 12.5 after 12.4.** Nominate the immutable delivery, real executable revision and harness prerequisites. Proposed working directory is the root of a clean Hexalith.Platform checkout at the verifier revision. Confirm it with offline preflight before submission. Supply the literal invocation, versioned complete case list and independently pinned sanitized manifest. Pin the credential-free public references for each required input and independently verify the expected digests. The [existing qualifier](../../../../eng/ext-secrets-1/qualify.py) reads EXT-SECRETS-1 and requires the old Host/protection cohort. Its Local checks and prepared packets cannot fill field 6.
4. **Platform Maintainer scheduling.** Obtain dated windows from inventory/HMAC, OpenBao and cluster owners for current profile, workload access and any separately approved recovery. Match these against Agents interoperability, 12.4 delivery and 12.5 verifier readiness. Select a calendar date covering installation, owner verification and delivery of reviewable evidence while the approved versions and grants are valid. No such overlapping window is documented. Host and Parties need no reservation if no required case exercises them.

### Inputs to pin and evidence to collect later

The [owner form][form] has six null references in `mvpOperationalInputs.currentOperationalProfile`. Pin public inputs before acceptance. Collect effective installed observations after commitment. These open references track both stages.

| Contributor | Pin for the command | Reconcile against installed evidence |
| --- | --- | --- |
| Platform inventory and HMAC | `currentAcceptedProfileReference` with exact bytes and digest, issuer, audience, version, validity, two hosts, two callers, four current tenant versions and technical windows, retained versions and two distinct system keys | `timestampFormatCompatibilityEvidenceReference` for strict UTC `Z`. Preserve retained `+00:00` bytes. |
| OpenBao and cluster credential owners | Separate data and metadata workload identities and policy revisions. Pin the public record for the intended metadata-only workload, object revision and authenticated provenance under `ownerMetadataCredentialRecordReference`. | `credentialAndScopeEvidenceReference` with independent effective grant readback, scope, lease, expiry and revocation |
| Platform operational service and key owners | Dapr transport, OpenBao image digest, immutable inventory and authority installations, public trust digests, observer contract, two-tenant cases and controlled rotation/outage inputs | `freshAuthorizedReadinessEvidenceReference` including inventory, plus `rotationAndRevocationEvidenceReference` |

Exclude credentials, keys, vault locations, personal data and content. Historical `exactKeyInventoryEvidenceReference` (SHA-256 `13cc18a07a6e19e4615f21f8f230bf5dbcfd2f1b2a92aa882aa6a76fe9a8e9a1`) covered four tenant paths on October 29. The profile and verified leases expired October 28, version 2 verification ended November 3 and the temporary grant was reversed. Neither system key is evidenced.

The [preservation gap](operational-control-plane.md#canonical-gaps) remains open from revision 36774577 through retirement. Revision 53260889 predates deletion. Cluster and provider owners owe authenticated history and fresh facts, Memories and Agents owe separate dispositions, and dependent maintenance requires accepted preservation evidence. No recovery, extension, grant, backup change or baseline rewrite is authorized.

## Installation comparison

Use the [five-owner comparison](EXT-HOST-BASE-1-owner-response-2026-12-27.md#installation-comparison) for shared identities. Platform `1068515721e6d8fbb6d3a315584c627dfb5cec3c` with direct Agents `5c38aab5f4eca0ce15aba142c602b2db4b187f85` is a review baseline only. Offline Release restore resolved EventStore 8.1.0, Parties 4.2.0 in the Host and Tenants 8.2.6 in Secrets.Inventory. The lock and sibling Agents projects differ. No installed bundle, current image set or operational profile reconciles these inputs.

| Review input | SHA-256 |
| --- | --- |
| Secrets.Runtime, 26 restored packages | `18a04d3909415e056e02b59cafb5fd1877d43a06206c8de0c9783e53ecec6195` |
| Secrets.Inventory, 74 restored packages | `da175b703e8cdd16cbbc4efbfdc99ac3b86d224756bd74f0acd7305aec0a59ac` |
| Agents observer interface at both reviewed roots | `f34883dc1551dee4702e5a8b16705ea0c57ed99bc5439d5b86eb85eda133e963` |
| [October OpenBao 2.6.2 observation][history] | `11fd73a2102cda9c55d5d881a8c3210303146a7ec1e8ac76f526e175c6d24641` |

## Independent installed check

Exercise real Dapr, OpenBao, inventory, authority and the observer through the pinned harness. Declare which services are actually invoked, including any Tenants, EventStore or gateway calls. Package references alone do not establish a live dependency. A complete Secrets-only run can precede Host and Parties. Host owns persisted replay. Never skip a case to avoid an unavailable dependency.

- Verify canonical HMAC-SHA-256 in constant time. Enforce lifetime ≤300 s, future skew ≤30 s, exclusive expiry, healthy-key overlap ≤600 s inside technical validity, immediate revocation, recovery 86400 s and exact retention 604800 s. The floor is max(300 + 30 + 600, 86400) = 86400 s. Redispatch preserves logical ID, idempotency tuple and payload fingerprint with fresh nonce, times, healthy key and tag.
- Exercise two tenants, exact purpose/version refusal, retained digest verification after rotation, system-only observations and a separate system manifest key over RFC 8785 bytes excluding only the root `HmacTag`. Reject export-key substitution, malformed, tampered, revoked and unknown inputs.
- Return only UTC time and one of `Resolvable`, `Missing`, `Denied`, `Unresolved`, `Unavailable`. Only a fresh valid positive supports `Configured`. Absent handle or Missing means `NotConfigured` for selection and activation. Other failures yield `Unavailable`. Test wrong scope, rotation, stale authority, revocation and outage. Sweep events, projections, Workflow state, responses, logs, traces and evidence with synthetic canaries. No inference or content execution.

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
