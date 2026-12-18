---
title: "Story 4.14 · Independent archive authority"
template: solution-design
version: 1.0.0
category: decisions
status: final
created: "2026-12-18"
updated: "2026-12-18"
author: Winston
story: "4.14"
operationalStatus: design-commissioned-operationally-held
authorizationGranted: false
provisioningAuthorized: false
liveQualificationAuthorized: false
storageChangesAuthorized: false
signerEnrollmentAuthorized: false
credentialIssuanceAuthorized: false
liveAcceptance: false
stage1Released: false
timesheetsDeploymentAuthorized: false
applicationDeploymentAuthority: withheld
liveTestsRun: 0
verifierSignOff: null
sources:
  - ../verifier-review-s414-independent-archive-authority.md
  - ../../../walkthrough-s414-stage1-successor/custody/authority/principal-and-coverage-map.draft.json
  - ../../../walkthrough-s414-stage1-successor/custody/authority/verifier-review-checklist.draft.json
  - ../design-s414-independent-archive-authority.md
  - ../staging-sequence.md
  - ../tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md
  - ../tech-evaluation-s414-replacement-archive.md
  - ../../../walkthrough-s414-stage1-successor/custody/receipt-configuration-review-20261214.json
  - ../../../walkthrough-s414-stage1-successor/custody/receipt-role-review-20261214.json
  - ../../../walkthrough-s414-stage1-successor/custody/provisioning/store-plan.draft.json
  - ../../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json
  - ../../../walkthrough-s414-stage1-successor/custody/audit/signed_audit.py
  - ../../../walkthrough-s414-stage1-successor/custody/registry/signed_registry.py
  - ../../../../../eng/staging-foundation/STAGE-1-RECEIPT-TRUST.md
  - ../../../../../eng/staging-foundation/staging_stage1_receipt_trust.py
  - ../../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md
---

# Story 4.14 · Independent archive authority

## Table of Contents

- [Executive summary](#executive-summary)
- [Problem and constraints](#problem-and-constraints)
- [Options considered](#options-considered)
- [Proposed solution](#proposed-solution) · [Effect paths](#effect-paths)
- [Integration and data flows](#integration-and-data-flows) · [Transaction binding](#transaction-binding) · [Overlapping fences](#overlapping-fences)
- [Operational and security posture](#operational-and-security-posture) · [Decision clock](#decision-clock)
- [Rollout and risks](#rollout-and-risks) · [Verifier handoff](#verifier-handoff)
- [Cost and effort](#cost-and-effort) · [Open questions](#open-questions)

## Executive summary

**The independent verifier and Administrator are asked to review the offline design only.** Keep Story 4.14 `in-progress`. Provisioning, storage changes, live qualification, signer enrollment, credential issuance, Stage 1, namespaces and Timesheets deployment remain on **HOLD**.

Use a dedicated PostgreSQL 18 service to publish immutable archive versions over private Amazon S3 Object Lock storage. Keep signed proof in Google Cloud Storage under an independent organization, key hierarchy and recovery path. A separate protected registry records each intent and at most one disposition. Every authority that can change the result must block changes through independent durable acknowledgement.

This costs a second storage and recovery environment and can leave writers blocked during a partition. It gives the verifier an exact answer to two questions. Which protected request produced this version? Who could still change the answer before custody confirmed it?

**The deciding gap is privileged bypass.** Neither cloud supplies an established participant in this fence protocol on the evidence available. A provider, owner or recovery path that can skip a guard disqualifies this profile even when all object checks pass. The [six review findings](#verifier-handoff) have proposed design responses and refusal tests. All live outcomes remain unknown.

## Problem and constraints

The [December 18 commission](../staging-sequence.md#administrator-decision) assigns the Platform owner the evidence-source duty. Jérôme Piquot also acts as Administrator. Technical controls must prevent one effective authority from changing evidence and suppressing its history. A policy change followed by reversal can leave the same end state and request journal as an untouched run. The [registry rehearsal](../../../walkthrough-s414-stage1-successor/custody/registry/README.md) demonstrates why a final snapshot alone fails.

Use the [review package](../verifier-review-s414-independent-archive-authority.md) and its pinned inputs unchanged. Recheck these SHA-256 values before applying this proposal.

| Input | SHA-256 |
| --- | --- |
| [Principal and coverage map](../../../walkthrough-s414-stage1-successor/custody/authority/principal-and-coverage-map.draft.json) | `56d9717241695b2d248626d6e48c7aa08c9625680d7861c709e3261d4609d375` |
| [Verifier checklist](../../../walkthrough-s414-stage1-successor/custody/authority/verifier-review-checklist.draft.json) | `2419b7e36c397a41425388f3be5d4c10e0f71373a13553bab7310afebde40e97` |

Only public synthetic markers in a separate qualification run and the [Stage 1 v1 receipt inventory](../../../../../eng/staging-foundation/STAGE-1-RECEIPT-TRUST.md) are in scope. Exclude production, Timesheets data, `hexalith-staging-attempt-store` and `hexalith-recovery-points`. Keep native storage operations inside external infrastructure services. No Platform application dependency, new orchestration framework or reuse of erasure keys is needed.

## Options considered

| Option | Strength | Cost and constraint |
| --- | --- | --- |
| Keep [Scaleway fr-par](../../../walkthrough-s414-stage1-successor/custody/receipt-configuration-review-20261214.json) held | No new trust or spend. Preserves the confirmed baseline. | Existing evidence cannot prove privileged history or timely complete delivery. No archive acceptance. |
| S3 with CloudTrail alone | Managed immutable versions and fewer components | The [replacement evaluation](../tech-evaluation-s414-replacement-archive.md) found no bounded per-partition closure or guard through acknowledgement. Delayed logs can aid incident review. |
| **Independent archive engine, S3 and separate Google custody** | Commits a single version mapping with the authorization result. Separates proof recovery from archive recovery. | Requires two provider control inventories and durable gates at every effective writer. Select for offline analysis only. Reject if any path lacks proof. |

## Proposed solution

Names below are proposed logical assignments. They allocate no accounts, endpoints, keys or permissions. Replacing the confirmed provider requires a separate Administrator decision.

```mermaid
flowchart LR
  subgraph Jobs["Isolated jobs"]
    I[Intake]
    W[Witness and seal readers]
    V[Independent verifier]
  end
  subgraph Archive["Archive authority"]
    A[Object engine and ordered PostgreSQL log]
    S[S3 locked versions and AWS KMS]
    A --> S
  end
  subgraph Registry["Separate off-cluster host and trust root"]
    R[Protected run registry]
  end
  subgraph Custody["Independent off-cluster organization"]
    C[Audit intake and acknowledgement signer]
    G[Cloud Storage locked generations and Cloud KMS]
    D[Audit version reader]
    C --> G
    D --> G
  end
  I --> A
  W --> A
  I --> R
  W --> R
  A -->|signed ranges| C
  V -->|challenges| A
  D -->|signed readbacks| V
  V -->|attestation| R
  R -->|committed receipt| C
  C -->|durable acknowledgement| R
  F[All control authorities] -->|signed fences| R
  F -->|control ranges| C
```

**Archive.** Propose a dedicated AWS account in [Paris, `eu-west-3`](https://docs.aws.amazon.com/general/latest/gr/s3.html), one private general-purpose bucket `A`, regional TLS endpoint `A.s3.eu-west-3.amazonaws.com` and one customer-managed [SSE-KMS key](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingKMSEncryption.html). Use versioning, Object Lock from creation, default COMPLIANCE for **31 days** and no lifecycle deletion, public access, replication or alternate access points. The extra day covers bounded staging and timestamp uncertainty. Verify the actual duration for every version.

Use the [planned key layout](../../../walkthrough-s414-stage1-successor/custody/provisioning/store-plan.draft.json) under `s414/stage1/{qualification|runs}/{runId}/{class}/{pathSha256}/{sha256}`. Pin the exact bucket owner, region, endpoint, TLS identity, key ARN and path bytes. Reject aliases, redirects, unregistered paths, client retention headers and multipart or copy operations. Enforce [conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes-enforce.html) at both intake and bucket. Deny deletes including markers, overwrites, null versions and access by any direct client. [Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) protects individual versions and still permits new versions or delete markers without additional controls.

**Archive publication.** The object engine owns one PostgreSQL 18 primary with synchronous standby and no automatic promotion. Each authority, including the registry, has its own durable store, administrators and recovery credentials. Use [row locking](https://www.postgresql.org/docs/18/explicit-locking.html) on the admission and control rows, a transactional head counter and unique indexes. Require [synchronous durability](https://www.postgresql.org/docs/18/warm-standby.html) before releasing results. Loss of replication stops progress. A database lock covers only cooperating writers.

**Audit custody.** Propose a separate Google Cloud organization, dedicated storage project and private bucket `C` in [Paris, `europe-west9`](https://docs.cloud.google.com/storage/docs/locations), using `storage.googleapis.com` over pinned TLS. Require uniform bucket access, public access prevention, versioning, no expiry or replication rule and [Object Retention Lock](https://docs.cloud.google.com/storage/docs/object-lock). Custody alone may [insert](https://docs.cloud.google.com/storage/docs/json_api/v1/objects/insert) under `s414/audit/{runId}/{phase}/{kind}/{digest}` with `ifGenerationMatch=0`. Set [object metadata](https://docs.cloud.google.com/storage/docs/json_api/v1/objects) fields `retention.mode=Locked` and `retention.retainUntilTime` at upload, conservatively 31 days beyond the upper write estimate. Require proof the intake cannot omit or weaken retention. Refuse any unlocked generation even if fixed later. Pin the returned generation, metageneration and independent [Cloud KMS key](https://docs.cloud.google.com/storage/docs/encryption/customer-managed-keys) in a custody-only key project.

### Effect paths

Expand every [map row](../../../walkthrough-s414-stage1-successor/custody/authority/principal-and-coverage-map.draft.json) into a signed inventory of effective resources, endpoints, operations, actor IDs, delegation chains, denial owners and recovery paths. For each path pin the effective rule and independent test, or its effect-time source, epoch, partition, reader and fence participant. Inventory who can lift each denial recursively. Unknown membership blocks registration.

| Path | Enforcement and required independent observation |
| --- | --- |
| EP-01 · Objects | Engine checks the registry intent and class at admission and publication. Separate protected client captures and the verifier reconcile every terminal outcome. Fence all admissions and drain native calls. |
| EP-02 · Configuration | Serialize authorization changes with the archive control head. Record actor, delegation, old and new digest and next generation for every change, including restoration. Deny direct bucket, retention, versioning, encryption, lifecycle and public policy edits. The verifier compares independent readbacks and the entire signed history. |
| EP-03 · Backend and emergency | Deny direct database, volume, snapshot, restore, host shell, KMS grant, key disable/delete, alternate endpoint and support access. Cover database superusers, hypervisors, organization roots, account closure and provider intervention. Independently prove the denials and fence their owners. Any exceptional path requires prior registry invalidation. |
| EP-04 · IAM | Deny cross-role assumption, impersonation, token minting outside approved issuance and surviving bootstrap sessions. Each identity authority serializes changes with its own generation. Verifier checks delegated grants, sessions, revocation and bootstrap absence before registration. |
| EP-05 · External controls | Policy, trust, runtime, trigger, signer, clock and registry controllers each fence mutations locally. Verifier checks independent pins, pre/post signer status and forward-only registry recovery. Registry guards its own head atomically with disposition. |
| EP-06 · Delivery | Fence source signing and epoch, DNS, transport, destination, routing, custody policy, keys and recovery. Custody confirms exact ranges. Independent reader verifies stored generations. Missing delivery, reroute or interruption invalidates the run. |

These rules are acceptance conditions. A local policy proxy cannot fence a native cloud console, provider operator or database superuser. If an exception cannot be denied, require a separately reviewed map revision with an independent source and gate at that effect boundary. Until then **HOLD**.

## Integration and data flows

**Register once.** Reserve a unique run before the window, pin initial heads before observation and start the clock at the first target observation. Bind the exact target, cluster, attempt, collision evidence, decision, packet, plan, manifests, policy, authority map, inventory rules, source roster and expiries before use. Obtain policy and protected run pins outside the submitted bundle. Freeze each derived inventory digest before its phase closes. Never predict the hash of a future signature.

### Transaction binding

Use the [signed join model](../../../walkthrough-s414-stage1-successor/custody/audit/signed_audit.py) with three independently retained records. Give each operation a separate ID pair. Never join by timestamp, path, ETag or provider request ID alone.

1. **Protected intent.** The registry allocates a fresh random 256-bit `protectedId` per `(run, phase, index)`. It commits the request digest and acknowledges the exact intent before invocation. The authenticated client stores the acknowledgement and sends the ID, digest and scope over mutual TLS. The engine verifies the registry signature and caller against the approved intent.
2. **Effect.** The engine reserves a distinct `txid` and consumes the intent once. Enforce global uniqueness on each ID separately and on the intent slot. Persist the pair and pending state before one native dispatch. Record every provider attempt, response ID, endpoint, principal, version and outcome under that pair. Native validation calls are separate ordered child records. Disable automatic retries and redirects.
3. **Publication.** For create, verify bytes and SHA-256, stage with [PutObject](https://docs.aws.amazon.com/AmazonS3/latest/API/API_PutObject.html) and `If-None-Match: *`, then verify the exact encrypted version and retention. Only the engine can address unpublished bytes. Under the control lock, recheck admission, authorization generation and deadline. In one transaction publish the immutable mapping, write time, result, ID pair and next signed-stream record. The unique logical key prevents a second publication. S3 staging is a separate physical effect. Journal and retain orphan versions, refuse the run and never adopt them silently.
4. **Read.** For each exact-version GET and [retention GET](https://docs.aws.amazon.com/AmazonS3/latest/API/API_GetObjectRetention.html), resolve the requested committed mapping, supply its native `versionId` and check returned identity. Buffer results until the engine commits the outcome and stream head. The reader independently hashes and counts the full body. Bind the retention response to those bytes via the same version. Record refusals and conflicts with their real outcome.
5. **Protected response.** Sign the committed result over both IDs, request digest, authenticated actor and delegation, operation, condition, scope, key, version, byte count, SHA-256, encryption, retention, time, policy generation and outcome. Echo the original `protectedId`. A protected client recorder outside source control submits the exact response digest and its own observations to the registry before advancing. Preserve original bytes and sign purpose-specific envelopes with pinned Ed25519 keys. Use [the existing encoding](../../../../../eng/staging-foundation/candidate.py) for structured digests.

The verifier derives the expected set independently. Require exactly one create, one version GET and one retention GET per required path. Require a bijection between acknowledged intents, terminal source rows and authenticated client captures across both phases. Each successful create must resolve to one native PUT. Each protected read must resolve to one matching native GET. Classify additional validation calls separately and reconcile all child records before closure. Compare every bound field and the final inventory digest. Reject missing, duplicate, malformed, extra, reused or conflicting rows. A lost operation response permits only authenticated lookup of that same committed pair and original result. Missing independent byte evidence or uncertain dispatch stays held. Never reissue the effect.

Use `v` plus lowercase SHA-256 of the encoded owner, bucket, key and native version tuple as the immutable authority version. Enforce a unique mapping both ways. Preserve the native ID verbatim outside v1. This fits the [validator's identifier restriction](../../../../../eng/staging-foundation/staging_stage1_receipt_trust.py) without truncating opaque IDs. Preserve actual backend creation time and the protected publication time separately. Set `writtenAtUtc` from native creation metadata for the exact version. Use [S3 Last-Modified](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingMetadata.html) only for the immutable single-part original and Google `timeCreated` for the audit generation. Preserve raw timestamps and uncertainty, including subsecond precision lost in the whole-second v1 representation. Bound publication time independently across commit and require retention through the later upper bound plus the minimum duration. Never substitute request start for write time.

**Conflict control.** In qualification only, authorize a fresh intent for the same key and bytes with the same otherwise permitted condition. Exercise the real storage precondition. Require `412 Precondition Failed` for that condition, a distinct ID pair and zero new mappings. An independent verifier-controlled inventory capture must reconcile every page of [ListObjectVersions](https://docs.aws.amazon.com/AmazonS3/latest/API/API_ListObjectVersions.html) before and after under closed admission. Require the exact same sole original version, no delete marker and unchanged bytes and retention. Pin the metadata-only inventory permission separately in the reviewed qualification scope. Absent authority, a cached conflict, 403, 409, timeout or a partial list is inconclusive.

### Two proof phases

| Order | Completion condition |
| --- | --- |
| Primary | Retain signed apply evidence before observer collection. Retain the separately signed observer evidence and all 257 reviews. Reproduce v1 validation. The witness reader reconciles `inputs`, `apply`, `observer` and `validation`. Close and acknowledge all primary partitions. Pin correlation, the inventory object-map hash and exact audit reference externally before depositing inventory or audit or allowing witness signing. |
| Seal | Deposit inventory and audit, then witness statement and detached signature. The separate seal reader reconciles those four exact versions in `sealedVersions`. Recheck signer status. Permanently close archive admission for this run, drain and acknowledge final request and reader ranges. Continue monitoring controls to their fence heads. |

For **each** phase the verifier sends a new unpredictable challenge per source and partition. Close phase admission, settle every admitted operation and sign the scope, phase, nonce, source, partition, epoch, start and end sequence and hash heads, ordered record digest, count, generation, watermark and closure time. Recompute the chain from pinned heads, then from the prior accepted end. Require the lower watermark to cover the upper cutoff. Quiet partitions sign zero records with unchanged position and head. Missing members, stale challenges, resets, gaps, contradictory intervals, late delivery and unresolved work latch HOLD.

Custody verifies the range and stores its exact signed bytes. It signs an acknowledgement binding that range, challenge, digest, store, generation, receipt and durability times. Store the acknowledgement separately and confirm its durability before returning it. The audit reader verifies both generations. Keep correlation and the eventual disposition receipt outside the four v1 objects. Pin each subsequent receipt by digest and generation in the registry. Never require an object to contain its own storage receipt.

### Overlapping fences

Use a **durable local write barrier at every effective authority** and one registry decision. Each local writer must check the same persistent barrier in the transaction that admits its mutation. For external effects keep the admission outstanding through terminal completion. A restart reloads barriers before enabling writers. Sessions, cached permissions and queued work must obey the same rule.

```mermaid
sequenceDiagram
    participant V as Verifier
    participant R as Registry
    participant P as Every control authority
    participant C as Audit custody
    participant D as Audit reader
    V->>R: Pin final proof and participant set
    R->>P: Prepare run, round, nonce, expected heads, deadline
    P->>P: Block mutations, drain, persist frozen head
    P->>C: Signed control closure through frozen head
    C->>D: Retained range and acknowledgement references
    D->>V: Signed exact generation readback
    P->>R: Signed fence token
    V->>R: Complete vector and evidence attestation
    R->>R: Guarded commit once, pending acknowledgement
    R->>C: Exact committed receipt and vector digest
    C->>C: Retain receipt and signed acknowledgement
    C->>D: Exact generation references
    D->>V: Signed receipt and acknowledgement readbacks
    C->>V: Durable acknowledgement
    V->>R: Signed final check and original envelopes
    R->>R: Serialize final checks against HOLD
    R->>P: Signed terminal release
```

1. **Prepare.** Registry freezes the participant roster, round and fresh nonce. In one local transaction each participant blocks new changes and records the round. After draining, atomically compare the approved generation and head, persist the freeze and sign a token. Bind run, scope, participant, source epoch, partition, head, generation, monotonically increasing fence number, round, nonce, acquisition time and expiry. Reject stale or mixed rounds. An identical request can recover only its existing token.
2. **Prove overlap.** Require the exact roster, acknowledged control ranges through every frozen head and independently checked readbacks. Verify the latest acquisition upper bound precedes the earliest commit lower bound. Keep all guards active through acknowledgement and its registry check. Expiry ends eligibility. It cannot itself reopen a writer. Permit only the pinned append-only proof, readback and decision operations during the freeze. Separate the control head from these writes so acknowledgement cannot advance its own prerequisite.
3. **Commit once.** Under the registry's own writer lock compare state, epochs, heads, signer validity, verifier attestation, token vector and deadline. Atomically insert one immutable disposition per run in `COMMITTED_PENDING_ACK`. Bind both phase proofs, original audit and inventory hashes, four exact versions, custody references, control vector and protected commit time. A unique run constraint rejects any replacement. This state grants no permission.
4. **Acknowledge.** Custody verifies the exact commitment under its own freeze. Retain the receipt and signed acknowledgement in separate locked generations. Bind commitment, roster and fence-vector digests, destination and durability evidence. The verifier authenticates both readbacks and signs a fresh check over the commitment, vector, round and exact generations. The registry independently validates the original reader, custody and verifier signatures using the public manifest pinned outside the bundle at registration. It serializes acknowledgement against invalidation, recomputes commitment and vector digests, rechecks all guards, clock and signer status, then durably records the result. A successful result is evidence for review only.
5. **Release or refuse.** Release only on a signed registry certificate for that run, round and vector after timely checked acknowledgement or durable terminal HOLD. Persist the terminal state before unblocking. Drop stale tokens. A partitioned participant remains frozen until it authenticates the result. Missing participants, uncertain persistence, expired guards, clock loss or lost disposition acknowledgement leave HOLD. Recovery reads the same commitment for incident review only. Never recommit or retroactively accept.

**Emergency race.** Before exercising any emergency capability, obtain a durable, signed registry invalidation for the affected run. Invalidation and acknowledgement contend on the same row. If invalidation wins, reject even an in-flight acknowledgement. If acknowledgement already won, require confirmed terminal release before a later change. Preserve any authenticated contradiction and latch incident HOLD even after release. Refuse emergency activation when invalidation cannot be established. A bypass disqualifies the authority.

**Offline ordering check.** Enumerate all permutations of two acquisitions `A B`, commit `C`, checked acknowledgement `K` and releases `a b`. Always require `A<C<K<a` and `B<b`. Count a gap whenever `B<C<K<b` fails.

| Additional constraint | Permitted orders | Orders with a gap |
| --- | ---: | ---: |
| Both held through acknowledgement, `B<C` and `K<b` | 4 | 0 |
| Release B at commit, `B<C<b` | 6 | 2 |
| Omit B from the guard | 15 | 11 |

In `ABCbKa`, authority B can change policy after commit and before acknowledgement. The enumeration checks ordering only. It assumes participants enforce their gates.

## Operational and security posture

### Sole operator and recovery

Adopt the [18 proposed identities and signing namespaces](../verifier-review-s414-independent-archive-authority.md) exactly. The following groups use the map's role IDs. No listed name proves enrollment.

**Two proposed capabilities remain disabled.** Assign protected client capture to a registry-controlled recorder on the authenticated intake and reader channels. Assign qualification-only `s3:ListBucketVersions` to an isolated verifier job scoped to the exact marker prefix, with no payload rights. Neither capability appears explicitly in the current allowlists. Require an independently reviewed map amendment covering those grants, their execution identities, recovery paths, event streams and fences before use. Do the same for any native adapter or control signer outside the pinned roster. Never infer a grant from a duty name.

| Map roles | Required separation |
| --- | --- |
| `policyAdministrator`, `evidenceSource`, `protectedRunRegistry`, `independentVerifier` | Offline approval, effect signing, monotonic journal and read-only verification each have distinct hosts, identities and keys. Source can submit proof and retrieve acknowledgements only at custody. Verifier challenges and attests outside source and apply jobs. |
| `archiveIntake`, `archiveWitnessReader`, `archiveSealReader` | Run-scoped conditional create, primary reads and closing reads respectively. No direct backend credentials. |
| `auditCustody`, `auditVersionReader` | Custody writes proof and signs acknowledgements. A separate read-only job signs exact generation readbacks under a different Ed25519 key. Neither can write archive objects. |
| `apply`, `observer`, `applySigner`, `observerSigner`, `retentionWitness` | No direct store access. Separate job controllers, triggers and signer invocation rights. Preserve all [three confirmed v1 namespaces](../../../walkthrough-s414-stage1-successor/custody/receipt-role-review-20261214.json). |
| `routineAdministrator`, `attemptStoreWriter`, `recoveryPrincipal`, `temporaryProvisioner` | First three have zero rights in either domain. Bootstrap access is separately scoped, never includes custody administration and must terminate before qualification registration. |

Require an independently pinned **public** manifest before qualification. For every role bind the exact issuer, immutable subject and service identity, allowed audience, delegation and recovery graph, key ID, public key and fingerprint where applicable, namespace, validity and revocation source. Pin source revision, definition, trigger, runtime, approved input digests and execution identities for apply, observer, witness, seal, custody reader and verifier. Check actual job runs against these pins. Check signers before and after witnessing and again at disposition. Separate apply and observer credentials, trigger editors and signing paths in both directions.

Use distinct hardware-backed signing keys per signing role, separate from encryption keys. Restrict AWS key use to the pinned archive service and bucket context. Restrict Google key use to the custody storage service agent. Keep custody key administration outside the storage project. Deny direct key release, policy edits, routing, disablement, destruction or recovery to apply, source, routine Administrator and archive recovery. Keep old key versions usable throughout retention and incident holds. Record rotation as a control change.

Recover custody only from a dedicated off-host terminal using a custody-only hardware authenticator and separately sealed spare. Exclude shared federation, password resets, organization management, CI secrets and backup administrators across domains. Require registry invalidation before recovery, independent authentication evidence and a new fenced epoch before resuming. Compare restored state to independent retained high-water marks for run IDs, heads, signer revocations, tokens, dispositions and HOLDs. Refuse rollback, divergent histories or missing anchors. Inventory every human, service agent and privileged recovery path alongside the 18 roles. Reject a common override even if it uses different usernames.

### Retention and observation

For **each** version require encryption with the pinned key, an independently verified immutable ID, original and readback SHA-256, full byte count, COMPLIANCE and `retainUntil.lower >= writtenAt.upper + 2592000 s`. Honor a longer policy minimum. Use the actual write of each object, including late acknowledgements. Compare original bytes and exact retention metadata independently. One second short fails.

| Reader | Required objects |
| --- | --- |
| Witness reader | Every independently derived primary path, including policy, packet, workloads, signatures, reviews and validation |
| Seal reader | Inventory, audit, witness statement and detached signature against external `sealedVersions` |
| Audit version reader | Signed source cutoffs and records, durable acknowledgements, correlation proof and protected disposition receipt. Fetch metadata and media by [exact generation](https://docs.cloud.google.com/storage/docs/json_api/v1/objects/get). Verify creation time, metageneration, key and [Locked to COMPLIANCE mapping](https://docs.cloud.google.com/storage/docs/object-lock). |

Compare reader signatures to independent pins and the registry's original version commitments. Replacing both submitted version fields must fail. Keep credentials, private keys, kubeconfigs and payloads out of logs and public receipts. Alert the verifier and Administrator on missing partitions, head changes, unknown outcomes, key or clock changes, recovery, fence loss and deadline exhaustion. Retain the signed contradiction, bounded timestamps, digests and refusal reason.

### Decision clock

Pin a registry monotonic clock and boot identity with independent authenticated UTC observations. Record lower and upper time bounds at every transition. Measure offset, round-trip delay, resolution and drift over each interval. Refuse unbounded uncertainty, clock reversal or replacement. Never restart on retry or recovery.

| Critical path from first target observation | Planned seconds | Cumulative |
| --- | ---: | ---: |
| Observation, exact decision and registration | 120 | 120 |
| Apply, independent observation and v1 review | 240 | 360 |
| Primary reconciliation, drain, closure and acknowledgement | 145 | 505 |
| Witness, four readbacks and final request closure | 145 | 650 |
| Control fences, verification, commit, custody acknowledgement and checked readback | 100 | 750 |

**Unmeasured allocation.** The 150 s reserve covers uncertainty and variance within 900 s. Compute `D = min(observationStart.lower + 900 s, every expiry.lower)`. Include target and collision freshness, decision window, credentials, prior custody and fencing, recovery evidence, signer status and validity, challenges, sources, custody proofs and every fence. Require the upper bounds of durable acknowledgement and completed registry verification **strictly below D**. Equality fails. If an earlier credential expires at 800 s and completion is bounded by 798–801 s, HOLD.

For a future measurement receipt pin the approved inventory count and bytes, source count, build, clock identity, uncertainty samples, every segment, drain and acknowledgement bound, earliest expiry and remaining margin. Exercise normal, delayed delivery and recovery paths at that size. Record worst observed elapsed time and timeouts. A synthetic eight-object trace cannot establish the bound.

## Rollout and risks

### Verifier handoff

The following closes the **design questions** for offline review. Preserve null verifier outcomes, null live evidence references and zero live runs in the [checklist](../../../walkthrough-s414-stage1-successor/custody/authority/verifier-review-checklist.draft.json). Each row is independently blocking.

| Review | Offline refusal case | Evidence still required |
| --- | --- | --- |
| VR-01 · Change history | [Effect paths](#effect-paths) reject a hidden reversal, shared root or unguarded provider recovery. | Effective provider, host, IAM and KMS policies, denial owners and independent effect records |
| VR-02 · Complete delivery | [Overlapping fences](#overlapping-fences) reject an omitted quiet partition, stale round or release between commit and acknowledgement. | Separate-authority fault traces including restart, partition, emergency and measured drain through durable acknowledgement |
| VR-03 · Exact join | [Transaction binding](#transaction-binding) rejects a shared protected ID, actor substitution, second version or replay after lost response. | Native and protected captures for all three operations plus independent repeat-conflict inventory |
| VR-04 · Independent retention | [Readbacks](#retention-and-observation) reject substituted generations, short lock or shared key recovery. | Both exact-version proof sets and authenticated isolation and recovery evidence |
| VR-05 · Sole operator | [Role controls](#sole-operator-and-recovery) reject a common reset path, mutable trigger or surviving bootstrap session. | Concrete principal and key manifest, runtime and trigger pins, off-host recovery and effective denial checks |
| VR-06 · Timing | [Decision clock](#decision-clock) refuses an uncertain bound crossing any expiry. | Measured critical path with protected time, delay and recovery at approved size |

**Offline checks performed.** The [authority checker](../../../walkthrough-s414-stage1-successor/custody/authority/check_authority_package.py) matched all four input pins. Python unittest discovery passed 9 authority, 30 audit, 40 registry, 6 provisioning and 10 v1 receipt tests. The [registry fixture](../../../walkthrough-s414-stage1-successor/custody/registry/signed_registry.py) serializes SQLite writers locally. Neither these tests nor the ordering check establishes cloud enforcement.

**VR-07 · Qualification remains held.** Preserve all 17 exact [prohibited actor-operation pairs](../../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json) and four extra map controls. Require bootstrap termination before registration, conditional conflict with no second version, a failed cross-authority fence and emergency intervention during commit-to-acknowledgement. Only a separate signed qualification using fresh public markers could collect results. Require a working positive control and explicit effective permission or denial per case. Missing targets, wrong routes, timeouts and generic errors remain inconclusive.

**VR-08 · Stage 1 remains held.** Even accepted archive qualification cannot release [the successor packet](../../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#prerequisites-for-a-new-packet). Require prior credential expiry or effective fencing and private custody accounting, separate observer custody, fresh separately authorized issuance and authenticated readback, and a fresh signed external-etcd recovery attestation with fenced restore. Require corrected 16-object target and collision evidence with repeat checks before dry-run and create. Require a separate exact-byte decision for the four RBAC objects in `00-access-cluster.yaml` and independent observer readback. Keep the application identity unissued and unbound.

| Review owner | Decision | Status |
| --- | --- | --- |
| Platform owner and audit custodian | Substantiate controls and recovery independently | Proposed only |
| Independent verifier | Review complete evidence and issue a signed recommendation | Pending |
| Administrator | Decide provider replacement, then any provisioning and qualification under separate scopes | Withheld |
| Administrator | Credential issuance, Stage 1, namespace creation and Timesheets deployment | HOLD |

On any failure stop admission, preserve locked evidence and the original disposition, invalidate the run and review the incident. Resume only under a newly approved run with fresh pins. No fallback to the held Scaleway route, rollback of protected state or automatic cleanup.

## Cost and effort

For `N` distinct primary paths budget at least `3 × (N + 4)` logical archive operations, plus native validation, version listing, control ranges, proof writes and independent reads. Add locked orphan bytes, cross-provider transfer, key operations, isolated hosts, synchronous replication and recovery drills. The main engineering cost is proving each privileged path can be denied or fenced. No spend is authorized. Require an inventory, request and storage ceiling plus a monetary cap before provisioning.

## Open questions

- **Platform owner and custodian, before any provisioning proposal.** Can each provider substantiate denial or enforced participation for all privileged paths, including support and account recovery? If either cannot, reject this profile.
- **Administrator, before provider selection.** Are the two proposed locations, 31-day defaults, key and recovery arrangements, and cost ceiling acceptable? The [existing draft](../../../walkthrough-s414-stage1-successor/custody/provisioning/store-plan.draft.json) has no approved cost limit.
- **Independent verifier, before a qualification recommendation.** Can the actual roster, immutable job pins, independent recovery evidence and measured timing satisfy every row above? Missing evidence keeps the recommendation withheld.
