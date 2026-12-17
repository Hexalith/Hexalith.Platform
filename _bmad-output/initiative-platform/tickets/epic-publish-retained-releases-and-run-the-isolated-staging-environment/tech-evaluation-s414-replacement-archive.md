---
title: "Story 4.14 · Offline replacement archive evaluation"
template: tech-evaluation
status: final
created: "2026-12-16"
updated: "2026-12-16"
sources:
  - administrator-review-s414-offline-feasibility.md
  - solution-design-s414-alternative-audit-evidence.md
  - staging-sequence.md
  - tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md
  - ../../walkthrough-s414-stage1-successor/custody/AUDIT-FEASIBILITY-20261215.md
  - ../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json
  - ../../../../eng/staging-foundation/STAGE-1-RECEIPT-TRUST.md
  - ../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md
---

# Story 4.14 · Offline replacement archive evaluation

## Table of Contents

- [Executive summary](#executive-summary)
- [Decision scope and disqualifiers](#decision-scope-and-disqualifiers)
- [Candidates](#candidates)
- [Evaluation matrix](#evaluation-matrix)
- [TCO and lock-in](#tco-and-lock-in)
- [Spike and verification](#spike-and-verification)
  - [Exact outstanding access checks](#exact-outstanding-access-checks)
- [Recommendation](#recommendation)

## Executive summary

**Recommendation. Keep the confirmed Scaleway `fr-par` proposal on HOLD. No candidate warrants separately authorized live qualification on the available evidence.** Amazon S3 is the strongest documented storage component for a future design because it supports policy-enforced conditional writes, per-version COMPLIANCE retention and a plausible CloudTrail request join. CloudTrail's delivery model cannot establish the two required cutoffs within the decision window. A service that records effects at the enforcement boundary has the clearest route to proving both cutoffs and guarding the disposition. The current model is synthetic and has no qualified deployment or independent retention domain. [Administrator review](administrator-review-s414-offline-feasibility.md) · [Alternative evidence design](solution-design-s414-alternative-audit-evidence.md) · [S3 conditional-write enforcement](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes-enforce.html) · [CloudTrail delivery](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/get-and-view-cloudtrail-log-files.html)

The evaluation uses repository evidence and public product documentation. The recorded Scaleway support findings come from the retained Administrator review and staging sequence. The evaluation involved no provider account access, support request, provisioning or live test. Provisioning, credential issuance, live qualification, Stage 1 and application deployment remain on **HOLD**. [Staging sequence](staging-sequence.md#story-414-archive-qualification)

## Decision scope and disqualifiers

| Evidence requirement | What must be established for one exact run |
| --- | --- |
| **Complete privileged change history** | Independently record every effective change or prove the path is technically denied. Cover bucket policy, IAM, Object Lock and retention defaults, versioning, encryption and keys, and audit routing. Include reversals and interruptions by owners, delegates, support/provider, recovery and emergency authorities, plus administrators of jobs, signers, registry, sources and custody. Bind every remaining effect path to the disposition guard. |
| **Complete request and control delivery** | Independently prove contiguous delivery through fresh, authenticated source cutoffs for every request, reader and control partition. Require a signed zero-event closure on quiet streams, detection of gaps, resets, outages and delayed events, and separate durable acknowledgements for exact ranges. Close primary collection before audit and inventory deposit and witnessing, and close final object reconciliation before disposition. Cover controls through a serialized or effectively fenced disposition. |
| **Exact actor, bytes and version** | Join the source transaction one-to-one to a protected request or response identifier for conditional creation with `If-None-Match: *`, exact-version read and exact-version retention read. Bind the authenticated actor, immutable version, SHA-256, full byte count and actual write time to the pinned run, target, inventory and policy. |
| **Independent retention** | Independently read the exact encrypted archive versions, including inventory, audit record, witness statement and detached signature. Verify COMPLIANCE retention for those versions and separately controlled audit proof for at least **2,592,000 seconds from each actual write**. Require independent detection of delivery interruption or redirection. |

Every row is mandatory. The complete sequence, including approval time inside the window, all drains, custody, verification, guarded commit and its independent acknowledgement, must finish **strictly before 900 seconds from target observation start** and every earlier expiry, including clock uncertainty. The clock starts once. A missing proof on any row keeps the candidate on HOLD. Keep the v1 receipt contract and assign no weighted score because strength in one row cannot offset a missing mandatory proof. [Proof and timing requirements](solution-design-s414-alternative-audit-evidence.md#budget-the-entire-decision) · [Receipt retention contract](../../../../eng/staging-foundation/STAGE-1-RECEIPT-TRUST.md#retention-evidence)

## Candidates

The shortlist includes the confirmed Scaleway proposal as the baseline, the AWS and MinIO alternatives already identified in the feasibility review, Azure Blob Storage and Google Cloud Storage as managed WORM alternatives, and the proposed independently operated archive authority. Google Cloud's XML API exposes a COMPLIANCE mode. Azure's locked version-level policy and Google's generation-based precondition and readback would require explicit review of compatibility with the v1 contract. [Prior feasibility comparison](../../walkthrough-s414-stage1-successor/custody/AUDIT-FEASIBILITY-20261215.md#alternatives-under-the-same-test) · [Azure version-level policies](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-version-level-worm-policies) · [Google Object Retention Lock](https://docs.cloud.google.com/storage/docs/object-lock) · [Google request preconditions](https://docs.cloud.google.com/storage/docs/request-preconditions)

## Evaluation matrix

### Scaleway Object Storage `fr-par` with Cockpit and independent custody · HOLD

| Requirement | Evidence and gap |
| --- | --- |
| Privileged changes | Support ticket #1646762 identifies Audit Trail and confirms its incompatibility with Object Storage. The review credits supported IAM and exporter changes. Bucket-policy changes and the full owner, provider, key and recovery effect history and guard remain uncovered. [Retained support findings](staging-sequence.md#story-414-archive-qualification) · [Supported endpoints](https://www.scaleway.com/en/docs/audit-trail/reference-content/adt-supported-endpoints/) |
| Delivery | Cockpit exports can be stopped. Audit Trail exports the previous day's events. Neither supplies a timely source barrier, signed quiet interval, contiguous delivery proof or guarded-commit bound for this design. [Cockpit export controls](https://www.scaleway.com/en/docs/cockpit/how-to/manage-data-exports/) · [Audit Trail concepts](https://www.scaleway.com/en/docs/audit-trail/concepts/) |
| Actor, bytes and version | Support confirms a unique Cockpit `txid` per API request and API-key/IAM authentication. No qualified mapping joins protected create, exact-version read and retention-read identifiers to the `txid`, authenticated actor and immutable version. The exact byte and digest binding remains open. [Support evidence recap](staging-sequence.md#two-requirements-remain-open) |
| Retention | Object Lock and an external Cockpit receiver are available. The reviewed Cockpit defaults retain logs for seven days. The proposed project, bucket, effective policies and independent destination remain unverified. Separate encrypted COMPLIANCE readbacks from actual write time and independent interruption detection are missing. [Object Lock](https://www.scaleway.com/en/docs/object-storage/data-protection/object-lock/) · [Paris feasibility assessment](../../walkthrough-s414-stage1-successor/custody/AUDIT-FEASIBILITY-20261215.md#scaleway-evidence-assessment) |

### Amazon S3 general-purpose buckets with CloudTrail · HOLD

| Requirement | Evidence and gap |
| --- | --- |
| Privileged changes | CloudTrail documents bucket management events such as policy, encryption, Object Lock configuration and versioning changes. Member accounts cannot change an organization trail. The record still needs a complete effect map and guard covering organization management and delegated administrators, provider/support, account and key recovery, and external job, signer, registry and custody authorities. [S3 CloudTrail event coverage](https://docs.aws.amazon.com/AmazonS3/latest/userguide/cloudtrail-logging-s3-info.html) · [Organization trails](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/creating-trail-organization.html) |
| Delivery | S3 data events require configuration. CloudTrail averages about five minutes with no delivery guarantee, and signed digests cover log files delivered during the preceding hour. An empty digest proves only that no log files arrived during that interval. Later backfill can contain delayed files. AWS also documents S3 logging omissions on some VPC endpoint failures and denials. No fresh signed source drain, complete quiet closure or guarded-disposition bound is established. [Delivery timing](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/get-and-view-cloudtrail-log-files.html) · [Digest structure](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-log-file-validation-digest-file-structure.html) · [S3 logging limitations](https://docs.aws.amazon.com/AmazonS3/latest/userguide/logging-with-S3.html) |
| Actor, bytes and version | Bucket policy can enforce conditional writes, and CloudTrail lists `PutObject`, `GetObject` and `GetObjectRetention` data events. Caller identity and service `requestID` provide a plausible join to protected S3 responses. The general CloudTrail schema allows omitted fields. The exact three-operation join, actor and immutable version binding, and independent SHA-256 and length reconciliation need evidence for the selected scope. [Conditional-write enforcement](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes-enforce.html) · [S3 API events](https://docs.aws.amazon.com/AmazonS3/latest/userguide/cloudtrail-logging-s3-info.html) · [CloudTrail record contents](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-event-reference-record-contents.html) · [GetObjectRetention](https://docs.aws.amazon.com/AmazonS3/latest/API/API_GetObjectRetention.html) |
| Retention | S3 encrypts new objects by default. Per-version COMPLIANCE lock protects against deletion even by account root, with account deletion documented as an exception. Organization trails support delivery to a separate account. Exact dual-domain write-time readbacks, independent account and key recovery control, and detection of routing interruption remain to be shown. [S3 encryption and events](https://docs.aws.amazon.com/AmazonS3/latest/userguide/cloudtrail-logging-s3-info.html) · [Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) · [Trail and account closure](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-account-closure.html) |

### MinIO AIStor with external audit receiver · HOLD

| Requirement | Evidence and gap |
| --- | --- |
| Privileged changes | AIStor exports API audit events to webhooks or Kafka. The published export does not establish independent effect coverage for changes to host or deployment configuration, IdP, KMS, disks and snapshots, restored state or emergency access. Those paths need enforced denial or authoritative coverage and a guard. [AIStor audit logging](https://docs.min.io/aistor/operations/monitoring/audit-logging/) |
| Delivery | AIStor retries and queues failed audit sends. Its documentation allows permanent loss if the queue fills. Receiver acknowledgement covers delivered records. The documented queue supplies neither fail-closed admission and source drain nor a signed quiet interval and a bounded disposition. [AIStor audit queue](https://docs.min.io/aistor/operations/monitoring/audit-logging/) |
| Actor, bytes and version | The example audit record shows an access-key field and matching `requestID` and `X-Amz-Request-Id`. The S3 API supports conditional create and retention readback. The example does not establish a qualified join for all three operations, including the authenticated principal behind a key or delegated session, exact version, bytes and digest. [AIStor audit record](https://docs.min.io/aistor/operations/monitoring/audit-logging/) · [S3 compatibility](https://docs.min.io/aistor/developers/s3-api-compatibility/) |
| Retention | AIStor supports per-version COMPLIANCE Object Lock. Independent protection against host, disk, snapshot, key and recovery administrators, plus encrypted exact-version readbacks in both custody domains, needs separate evidence. A remote webhook alone supplies no audit retention guarantee. [AIStor Object Lock](https://docs.min.io/aistor/administration/object-locking-and-immutability/) |

### Azure Blob Storage with Azure Monitor · HOLD

| Requirement | Evidence and gap |
| --- | --- |
| Privileged changes | Azure Activity Log covers management operations. Blob resource logs require diagnostic settings. Blob change feed orders successful changes per blob. Those sources do not establish complete effect coverage and a guard over tenant or subscription ownership, role and key changes, logging settings, recovery and the off-cloud authorities. [Activity Log](https://learn.microsoft.com/en-us/azure/azure-monitor/platform/activity-log) · [Diagnostic settings](https://learn.microsoft.com/en-us/azure/azure-monitor/data-collection/diagnostic-settings) · [Blob change feed](https://learn.microsoft.com/en-us/azure/storage/blobs/storage-blob-change-feed) |
| Delivery | Microsoft gives a typical **3–20 minute** Activity Log availability range for analysis and alerting. Change feed normally appears within minutes and covers successful blob changes. Reads and failed requests still need another source. No reviewed combination supplies a fresh signed quiet interval, complete cutoff and independently acknowledged guard commit inside the window. [Ingestion time](https://learn.microsoft.com/en-us/azure/azure-monitor/logs/data-ingestion-time) · [Change feed coverage](https://learn.microsoft.com/en-us/azure/storage/blobs/storage-blob-change-feed) |
| Actor, bytes and version | Put Blob supports `If-None-Match: *` and returns a service request ID and version ID when versioning is enabled. Blob logs document OAuth requester identity, client request ID, conditions and ETag. Get Blob Properties supports version-specific immutability metadata. The modern log fields do not establish the protected one-to-one join across all three operations. Require named Entra role identities, effective restriction of alternate authentication paths and independent full-byte and SHA-256 evidence. [Put Blob](https://learn.microsoft.com/en-us/rest/api/storageservices/put-blob) · [Conditional requests](https://learn.microsoft.com/en-us/rest/api/storageservices/specifying-conditional-headers-for-blob-service-operations) · [StorageBlobLogs schema](https://learn.microsoft.com/en-us/azure/azure-monitor/reference/tables/storagebloblogs) · [Get Blob Properties](https://learn.microsoft.com/en-us/rest/api/storageservices/get-blob-properties) · [Shared Key controls](https://learn.microsoft.com/en-us/azure/storage/common/shared-key-authorization-prevent) |
| Retention | Locked version-level WORM and immutability metadata are available. The documented upload combinations can produce unlocked or unprotected versions, so check effective policy and each exact write. The locked-mode mapping to v1 COMPLIANCE, separate custody and encryption, write-time retention and independent routing checks are unproven. [Version-level WORM policy behavior](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-version-level-worm-policies) · [Get Blob Properties](https://learn.microsoft.com/en-us/rest/api/storageservices/get-blob-properties) |

### Google Cloud Storage with Cloud Audit Logs · HOLD

| Requirement | Evidence and gap |
| --- | --- |
| Privileged changes | Admin Activity and selected Data Access and System Event records cover documented storage operations. Cloud Storage excludes Object Lifecycle Management and Autoclass changes from audit logs. Require evidence that such paths are effectively disabled where relevant, plus independent effect coverage and a guard for organization, project, keys, sink, provider, recovery and external controls. [Cloud Storage audit coverage and restrictions](https://docs.cloud.google.com/storage/docs/audit-logging) |
| Delivery | Data Access logging requires configuration for this scope. Log Router buffers temporary disruptions and can route to separate destinations, while configuration errors remain outside that buffering guarantee. Public accesses also have documented omissions and must be excluded by effective policy. The reviewed mechanisms do not supply a verifier-chosen signed drain, quiet interval or bounded guarded disposition. [Cloud Audit Logs](https://docs.cloud.google.com/logging/docs/audit/) · [Storage audit restrictions](https://docs.cloud.google.com/storage/docs/audit-logging) · [Log Router](https://docs.cloud.google.com/logging/docs/routing/overview) |
| Actor, bytes and version | `ifGenerationMatch=0` supports create only when no live object exists. The object API can select a generation and return its bytes or retention metadata. Private authenticated calls can carry principal information in Audit Logs. Establish the exact protected transaction join for each operation, including the retention read, byte count and SHA-256. Contract review must confirm the precondition and retention operation mapping and rule out extra versions. [Request preconditions](https://docs.cloud.google.com/storage/docs/request-preconditions) · [Generation-specific read](https://docs.cloud.google.com/storage/docs/json_api/v1/objects/get) · [Object retention fields](https://docs.cloud.google.com/storage/docs/json_api/v1/objects) · [Cloud Storage audit fields and restrictions](https://docs.cloud.google.com/storage/docs/audit-logging) |
| Retention | Object-level Locked mode maps to XML API COMPLIANCE, and Cloud Storage encrypts stored data. Project deletion protection includes a best-effort lien, making project and key recovery controls part of the proof. Require encrypted exact-generation readbacks of both custody domains, retention from each actual write and independent interruption detection. [Object Retention Lock](https://docs.cloud.google.com/storage/docs/object-lock) · [Standard encryption](https://docs.cloud.google.com/storage/docs/encryption/default-keys) |

### Independently operated archive authority with effect-time recording · Offline design only

| Requirement | Evidence and gap |
| --- | --- |
| Privileged changes | The fixture atomically advances a local control head on effective change and checks that head at disposition. It rejects reversals under the modeled authority. An actual service must show that every storage and control effect is ordered with its record or separately fenced. Uncovered host, key, job, signer, registry, restore or emergency paths block qualification. [Guarded disposition design](solution-design-s414-alternative-audit-evidence.md#order-the-primary-and-final-phases) · [Executed reversal cases](administrator-review-s414-offline-feasibility.md#executed-offline-cases) |
| Delivery | The fixture verifies signed source cutoffs, signed zero-event intervals and separate durable acknowledgements, then rejects gaps, expiry and conflicting evidence. A deployed authority must enforce admission and drain, prove partition continuity and independent custody, and bound the whole window including recovery and the guarded commit. [Cutoff protocol](solution-design-s414-alternative-audit-evidence.md#prove-each-cutoff) · [Executed delivery cases](administrator-review-s414-offline-feasibility.md#executed-offline-cases) |
| Actor, bytes and version | Signed fixture evidence joins exact transactions and rejects altered actor, version, bytes or condition. The real operations need an enforcement-point identity and independently captured protected responses for conditional create, exact-version read and retention read. A proxy or a ledger receipt can attest to the records it receives. Any backend path outside its authority still needs coverage. [Fixture assumptions and cases](administrator-review-s414-offline-feasibility.md#assumptions-of-the-offline-model) · [Example committed-entry receipt](https://learn.microsoft.com/en-us/azure/confidential-ledger/write-transaction-receipts) |
| Retention | The fixture rejects mismatched readbacks, missing encryption, GOVERNANCE mode and a retention floor missed by one second for every closing object and the separate audit proof. Real archive and audit custody, independently controlled keys and recovery, immutable versions and actual-write readbacks remain unqualified. [Executed retention cases](administrator-review-s414-offline-feasibility.md#executed-offline-cases) |

The retained suites passed **30 audit and 37 registry tests with zero skips**. They exercise signed quiet intervals, hidden reversals, gaps or delays, uncertain outcomes and replay, actor/version/bytes/retention substitutions, effects around disposition, and ordering or expiry failures. Fixture keys, clocks, effects, custody and retention are synthetic. All fixture authorization and live acceptance fields stayed false. [Recorded commands, results and assumptions](administrator-review-s414-offline-feasibility.md#executed-offline-cases)

## TCO and lock-in

| Candidate | Main cost drivers and switching implications |
| --- | --- |
| Scaleway baseline | Object Storage requests, capacity and transfer plus independent collection and proof retention. Retain the historical versions and Cockpit transaction references during any migration. [Scaleway storage pricing](https://www.scaleway.com/en/pricing/storage/) |
| Amazon S3 | Two storage domains, request and transfer charges, CloudTrail data events and any chosen key service. S3 APIs fit the current operation contract. CloudTrail events, IAM policy and historical version IDs remain provider-specific. [S3 pricing](https://aws.amazon.com/s3/pricing/) · [CloudTrail pricing](https://aws.amazon.com/cloudtrail/pricing/) |
| MinIO AIStor | Licensed software, host capacity, maintenance, recovery and independent custody. The free edition is single-node. S3 operation semantics aid portability, while runtime controls and audit schemas must be requalified after a move. [AIStor licenses](https://docs.min.io/aistor/operations/licenses/) · [AIStor pricing](https://www.min.io/pricing) |
| Azure Blob Storage | Versioned Blob capacity, operations, transfer and Monitor ingestion, export or retention as configured. Azure role, diagnostic, version and WORM evidence require a provider-specific mapping. [Blob pricing](https://azure.microsoft.com/en-us/pricing/details/storage/blobs/) · [Monitor pricing](https://azure.microsoft.com/en-us/pricing/details/monitor/) |
| Google Cloud Storage | Versioned storage, operations and transfer plus logging and independent custody. Generations, audit schema, IAM and retention evidence require a provider-specific mapping. [Storage pricing](https://cloud.google.com/storage/pricing) · [Logging pricing](https://cloud.google.com/products/observability/pricing) |
| Independent archive authority | Engineering and operational ownership for the effect boundary, verification, incident recovery and two custody domains. Proof portability depends on carrying the original version IDs, signed ranges, trust roots and disposition references. [Alternative evidence design](solution-design-s414-alternative-audit-evidence.md#cost-and-effort) |

No exact resource scope, approved run volume, retained bytes, region, operational staffing estimate or commercial terms are available for a replacement. A multi-year total remains unestimated. Any later cost estimate should price both custody domains and preserve the original evidence and its trust roots through the retention window. [Administrator qualification scope](administrator-review-s414-offline-feasibility.md#proposed-qualification-under-separate-signed-scope)

## Spike and verification

Before recommending a live qualification, require the evidence-source owner and audit custodian to provide an independently reviewable design for the exact archive, source and destination identities. The Administrator reviews the effect map, technical denials, trust roots, role separation, effective control of keys and recovery, and per-authority guard coverage before a separate provisioning decision. A claimed equivalent needs a source and enforcement contract for each row above. Continue HOLD if any path can act or suppress delivery outside the proof. [Authority boundaries](solution-design-s414-alternative-audit-evidence.md#operational-and-security-posture) · [Administrator qualification sequence](administrator-review-s414-offline-feasibility.md#proposed-qualification-under-separate-signed-scope)

A later, separately signed qualification would use fresh public synthetic markers in an exact, dedicated scope, excluding the existing attempt and recovery stores. End temporary provisioner access before the run. Pin approved policy and independent effective readbacks for private access, TLS, versioning, encryption, immutable defaults, absence of expiry rules and external audit delivery. Pin signer status, registry and guard, stream anchors, time bounds and inventory. Require all of the following. [Administrator qualification sequence](administrator-review-s414-offline-feasibility.md#proposed-qualification-under-separate-signed-scope)

1. Retain the signed apply bundle before observer collection. Retain the independent observer's signed evidence, readback and all **257 permission reviews**. Replay v1 validation and reconcile conditional create, exact-version read and retention read for every primary object. Verify all primary cutoff ranges and separate durable acknowledgements before depositing the audit record and inventory or witnessing.
2. Bind the primary proof to the external protected registry. Retain the independently signed witness statement and detached signature. Have the seal reader reconcile the four closing versions, including bytes, encryption and COMPLIANCE retention, and recheck signer status. Fence new admission, drain remaining work and close final delivery. Independently read back the retained audit proof in its own custody domain.
3. Exercise hidden reversals, emergency changes, quiet intervals, missing or delayed ranges, interruption or redirection, lost acknowledgements and retries, exact-object substitutions, policy changes during disposition and expiry. Require the guard to refuse when coverage fails or an effect falls outside the proven interval. Bind both phase proofs, original v1 audit and inventory hashes, exact closing versions, independent custody and final control coverage to a durable disposition. The independent verifier authenticates its acknowledgement within the full **900-second ceiling** and every earlier deadline.
4. Repeat an otherwise authorized conditional create against the same key. Require a conditional conflict and independent version inventory proving **no second version**. A policy denial does not prove a conditional conflict. Record each of the **17 outstanding access checks** with effective permission evidence and an approved safe fixture operation. A missing target, timeout or generic error is inconclusive.

[Phase and cutoff protocol](solution-design-s414-alternative-audit-evidence.md#order-the-primary-and-final-phases) · [Qualification and access conditions](administrator-review-s414-offline-feasibility.md#proposed-qualification-under-separate-signed-scope)

### Exact outstanding access checks

All results remain **outstanding** for every candidate. [Administrator checklist](administrator-review-s414-offline-feasibility.md#exact-outstanding-access-checks) · [Verification draft](../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json)

| Principal role | Prohibited operation |
| --- | --- |
| `apply` | `write-archive` |
| `apply` | `read-archive` |
| `apply` | `invoke-observer-signer` |
| `apply` | `change-observer-trigger` |
| `observer` | `write-archive` |
| `observer` | `invoke-apply-signer` |
| `intake` | `write-unregistered-key` |
| `intake` | `write-without-create-condition` |
| `intake` | `supply-retention-override` |
| `intake` | `overwrite-or-delete-version` |
| `witnessReader` | `write-archive` |
| `witnessReader` | `change-retention` |
| `sealReader` | `write-archive` |
| `sealReader` | `change-audit` |
| `routineAdministrator` | `change-archive-policy` |
| `attemptStoreWriter` | `write-archive` |
| `recoveryPrincipal` | `read-archive` |

## Recommendation

Reopen the qualification decision when an evidence-source owner demonstrates an enforceable path to complete privileged history, timely authenticated closure and guarded disposition, and independently reviewable designs for the exact operation join and both retention domains. Amazon S3 can remain under consideration as the storage component of such a design. The independently operated authority is the offline design path to investigate if an owner can substantiate its enforcement boundary. [Administrator decision criteria](staging-sequence.md#evidence-for-the-administrators-decision) · [Authority and guard design](solution-design-s414-alternative-audit-evidence.md#proposed-solution)

Story 4.14 stays in progress with its original acceptance criteria, built plan and dependency order. Stage 1 still requires prior credential expiry or effective fencing and private custody accounting, separate observer custody, separately authorized fresh shared, environment and observer credential issuance with authenticated readback, fresh corrected target and collision evidence, and signed current recovery evidence covering the window. Its separate exact-byte Administrator decision covers the ClusterRole and ClusterRoleBinding for `staging-shared-deploy` and the ClusterRole and ClusterRoleBinding for `staging-verification-observer`, with independent readback. Namespace creation, later stages and application authority remain withheld. [Story plan](tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md) · [Stage 1 prerequisites](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#prerequisites-for-a-new-packet)
