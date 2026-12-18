---
title: "Story 4.14 · Independent archive authority"
template: solution-design
version: 1.1.0-draft
category: decisions
status: draft
created: "2026-12-18"
updated: "2026-12-18"
author: Winston
story: "4.14"
operationalStatus: design-commissioned-operationally-held
offlinePrototypeAuthorized: false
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
  - ../../../walkthrough-s414-stage1-successor/custody/authority/check_authority_package.py
  - ../design-s414-independent-archive-authority.md
  - ../staging-sequence.md
  - ../tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md
  - ../tech-evaluation-s414-replacement-archive.md
  - ../../../walkthrough-s414-stage1-successor/custody/receipt-configuration-review-20261214.json
  - ../../../walkthrough-s414-stage1-successor/custody/receipt-role-review-20261214.json
  - ../../../walkthrough-s414-stage1-successor/custody/provisioning/store-plan.draft.json
  - ../../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json
  - ../../../walkthrough-s414-stage1-successor/custody/audit/signed_audit.py
  - ../../../walkthrough-s414-stage1-successor/custody/registry/README.md
  - ../../../walkthrough-s414-stage1-successor/custody/registry/signed_registry.py
  - ../../../../../eng/staging-foundation/STAGE-1-RECEIPT-TRUST.md
  - ../../../../../eng/staging-foundation/staging_stage1_receipt_trust.py
  - ../../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md
  - ../../../../../eng/staging-foundation/candidate.py
  - ./adversarial-review-2026-12-18.md
---

# Story 4.14 · Independent archive authority

> **Status: `draft` (`1.1.0-draft`, revised after the [2026-12-18 adversarial offline review](adversarial-review-2026-12-18.md)).** Not approved, not ready for a 4-service offline prototype, and not authorized for provisioning, live qualification, credential issuance, Stage 1, or Timesheets deployment. All four pinned v1 inputs remain preserved unchanged.

## Table of Contents

- [Executive summary](#executive-summary)
- [Problem and constraints](#problem-and-constraints) · [Open Administrator decision gates](#open-administrator-decision-gates)
- [Options considered](#options-considered)
- [Proposed solution](#proposed-solution) · [Effect paths](#effect-paths)
- [Integration and data flows](#integration-and-data-flows) · [Transaction binding](#transaction-binding) · [Two proof phases](#two-proof-phases) · [Overlapping fences](#overlapping-fences)
- [Operational and security posture](#operational-and-security-posture) · [Sole operator and recovery](#sole-operator-and-recovery) · [Retention and observation](#retention-and-observation) · [Decision clock](#decision-clock)
- [Rollout and risks](#rollout-and-risks) · [Verifier handoff](#verifier-handoff)
- [Cost and effort](#cost-and-effort)
- [Companion drafts](#companion-drafts)

## Executive summary

**The independent verifier and Administrator are asked to review this offline draft only.** Keep Story 4.14 `in-progress`. Offline prototype execution, provisioning, storage changes, live qualification, signer enrollment, credential issuance, Stage 1, namespaces, and Timesheets deployment remain on **HOLD**.

This draft proposes a dedicated **object engine** backed by PostgreSQL 18 (primary + synchronous standby) publishing immutable archive versions into a private Amazon S3 Object Lock bucket (`eu-west-3`), paired with an **audit custody** service storing signed proof in Google Cloud Storage (`europe-west9`) under a separate organization, key hierarchy, and recovery path, a separate **protected run registry**, and a registry-controlled **client recorder** (double-hop mTLS proxy with signed inner client assertions). To prevent single-point trust in the object engine, an isolated read-only **direct S3 readback reader** verifies exact bytes, encryption, and retention directly against S3 outside engine control, alongside a metadata-only **run-prefix version inventory reader**.

This costs two cloud environments, three separate PostgreSQL 18 primary/standby pairs with STONITH, four custom services (estimated **49–80 person-days** solo through an offline prototype), and writers that can remain frozen during a partition. It still **cannot** satisfy its original `v1.0.0` acceptance axioms on AWS and Google Cloud without explicit Administrator decisions:

1. **Unfenceable external control planes (`DEC-01`):** AWS IAM/KMS/S3, Google Cloud IAM/KMS/GCS, DNS, CA/TLS, NTP/clock, and Kubernetes do **not** implement a synchronous transactional prepare/freeze/drain write barrier with signed fence tokens.
2. **Sole-operator convergence (`DEC-02`):** One human (Jérôme Piquot) controls both cloud roots, GCP Cloud Identity Super Admin, the DNS registrar, billing, recovery contacts, and both primary and sealed spare hardware authenticators. Technical separation alone yields *single-credential/compromised-process containment*, not resistance to a malicious sole operator.
3. **Hardware-backed non-v1 signing (`DEC-03`):** Google Cloud KMS `EC_SIGN_ED25519` is **`SOFTWARE`-only** (no Cloud HSM support), and AWS KMS `ECC_NIST_EDWARDS25519` caps `RAW` messages at 4,096 bytes.
4. **Stage 1 identity & timing collisions (`DEC-04`, `DEC-05`):** Existing Stage 1 successor tooling executes apply as `prep.ADMIN` (`hexalith-admin-jpiquot-20261206`, `routineAdministrator`), and the pinned `900 s` target-freshness cap is too tight for strictly sequential `N = 43` archive operations plus unhurried offline human exact-byte signing.

If the Administrator declines to relax or resolve `DEC-01` and `DEC-02`, **reject this 4-service AWS+GCP profile via the negative-feasibility exit** instead of investing in a prototype.

## Problem and constraints

The [December 18 commission](../staging-sequence.md#administrator-decision) assigns the Platform owner the evidence-source duty. Jérôme Piquot also acts as Administrator. A policy change followed by reversal can leave the same end state and request journal as an untouched run; the [registry rehearsal](../../../walkthrough-s414-stage1-successor/custody/registry/README.md) demonstrates why a final snapshot alone fails.

Use the [review package](../verifier-review-s414-independent-archive-authority.md) and **all four** pinned v1 inputs unchanged. Externally assert all four SHA-256 values before applying this proposal (note that [check_authority_package.py](../../../walkthrough-s414-stage1-successor/custody/authority/check_authority_package.py) currently prints digests and exits `0` without asserting them).

| Pinned v1 input | SHA-256 (preserved unchanged) |
| --- | --- |
| [Principal and coverage map (v1)](../../../walkthrough-s414-stage1-successor/custody/authority/principal-and-coverage-map.draft.json) | `56d9717241695b2d248626d6e48c7aa08c9625680d7861c709e3261d4609d375` |
| [Verifier checklist (v1)](../../../walkthrough-s414-stage1-successor/custody/authority/verifier-review-checklist.draft.json) | `2419b7e36c397a41425388f3be5d4c10e0f71373a13553bab7310afebde40e97` |
| [Historical 17-check verification draft](../../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json) | `9cac451954b76a8a53f685c97297d106c7aa707911b8d4be74cc28ea070c684b` |
| [Confirmed v1 role review](../../../walkthrough-s414-stage1-successor/custody/receipt-role-review-20261214.json) | `b56a17774c62ee35ac50e70229faf1e7de56896cdb87c6850cb1ebc1fe0d15b5` |

Only public synthetic markers in a separate qualification run and the [Stage 1 v1 receipt inventory](../../../../../eng/staging-foundation/STAGE-1-RECEIPT-TRUST.md) are in scope. Exclude production, Timesheets data, `hexalith-staging-attempt-store`, and `hexalith-recovery-points`. Keep native storage operations inside external infrastructure services. No Platform application dependency, new orchestration framework, or reuse of erasure keys is needed.

### Open Administrator decision gates

Every gate below is **open and ungranted**. None may be assumed by engineering or closed by this document.

| Gate | Trigger | Options before proceeding |
| --- | --- | --- |
| **`DEC-01`** | C-01 · External control-plane fences & provider residual risks | **(A)** Accept explicit separation between self-hosted transactional-barrier authorities and non-fenceable external planes (AWS/GCP/DNS/CA/NTP/K8s) + pre-run immutable denials + bounded IAM propagation drain + explicit trust assumptions covering AWS management-account root, account closure, KMS disable/delete, GCP billing suspension, removable project-deletion lien, and provider support; **OR (B) Negative-feasibility exit** — reject the 4-service AWS+GCP profile. |
| **`DEC-02`** | C-02 · Sole-operator threat model | **(A)** Scope the threat model to single-credential, compromised-process, and accidental-tampering containment (with root/Super Admin/DNS registrar/billing/spare-key separation hygiene); **(B)** add a second independent human/organization; **(C)** anchor commitments to an independent third-party append-only transparency witness/log; **OR (D) Negative-feasibility exit.** |
| **`DEC-03`** | C-04, H-06 · Non-v1 hardware-backed signing | **(A)** External HSM / YubiHSM / Cloud EKM for Ed25519 on non-v1 signers; **OR (B)** Cloud HSM ECDSA P-256 / P-384 for non-v1 signers. In **both** options, keep the three v1 receipt signers (`applySigner`, `observerSigner`, `retentionWitness`) and `stage1DecisionSigner` on standard 51-byte `ssh-ed25519` (no `sk-ssh-ed25519`). |
| **`DEC-04`** | H-02 · Stage 1 `apply` identity & decision key | **(A)** Update `staging_stage1_successor.py` and `STAGE-1-SUCCESSOR-HANDOFF.md` to use a dedicated apply credential separate from `hexalith-admin-jpiquot-20261206`; **OR (B)** record a bounded exception allowing `apply` to use `prep.ADMIN` on Kubernetes while keeping zero archive/custody rights. Also confirm `jpiquot@itaneo.com` does not share a key with `s414-policy-administrator`. |
| **`DEC-05`** | H-03 · `900 s` timing window & human signing | **(A)** Extend `staging_stage1_prep.py` `FRESHNESS` (e.g., `1800 s`) or split pre-rendered manifest review from live collision-check freshness; **OR (B)** retain `900 s` only after a measured `N >= 43` rehearsal (including genuine offline human review & signing and `150 s` uncertainty reserve) demonstrates positive margin. |
| **`DEC-06`** | Provider replacement & cost ceiling | Separate decision replacing confirmed Scaleway `fr-par` with AWS `eu-west-3` + GCP `europe-west9`, approving 31-day defaults, forking pinned provisioning artifacts, and setting inventory, request, storage, and monetary caps. *(Withheld; only after `DEC-01`–`DEC-05` and prototype/verifier re-review.)* |

## Options considered

| Option | Strength | Cost and constraint |
| --- | --- | --- |
| Keep [Scaleway fr-par](../../../walkthrough-s414-stage1-successor/custody/receipt-configuration-review-20261214.json) held | No new trust or spend. Preserves the confirmed baseline. | Existing evidence cannot prove privileged history or timely complete delivery. No archive acceptance. |
| S3 with CloudTrail alone | Managed immutable versions and fewer components. | The [replacement evaluation](../tech-evaluation-s414-replacement-archive.md) found no bounded per-partition closure or guard through acknowledgement. |
| **Independent archive engine, S3, direct S3 readback, and separate Google custody** | Commits a single version mapping with authorization result; separates proof recovery from archive recovery; direct S3 readback removes single-point trust in the engine. | Requires two cloud orgs, 3 PG 18 primary/standby pairs, 4 custom services, 49–80 person-days through offline prototype, and `DEC-01`–`DEC-06`. **Draft only; reject if `DEC-01`/`DEC-02` cannot be resolved.** |

## Proposed solution

Names below are proposed logical assignments. They allocate no accounts, endpoints, keys, or permissions.

```mermaid
flowchart LR
  subgraph Jobs["Isolated jobs"]
    I["archiveIntake"]
    W["Witness and seal readers"]
    V["independentVerifier"]
    DR["archiveDirectReadbackReader"]
    IV["archiveVersionInventoryReader"]
  end
  subgraph Registry["Protected registry host and trust root"]
    PXY["protectedClientRecorder"]
    R["protectedRunRegistry"]
  end
  subgraph Archive["Archive authority"]
    A["Object engine and PostgreSQL 18 log"]
    S["S3 locked versions and AWS KMS"]
    A --> S
  end
  subgraph Custody["Independent off-cluster GCP org"]
    C["auditCustody intake and signer"]
    G["GCS Bucket Lock and Object Retention"]
    D["auditVersionReader"]
    C --> G
    D --> G
  end
  F["Self-hosted fenceable controls"]

  I -->|intents| R
  W -->|intents| R
  I -->|mTLS + inner assertion| PXY
  W -->|mTLS + inner assertion| PXY
  PXY -->|mTLS hop 2| A
  PXY -->|captures| R
  PXY -->|recorder cutoffs| C
  A -->|source cutoffs| C
  C -->|range acks| A
  C -->|range and receipt refs| D
  D -->|signed readbacks| V
  C -->|durable disposition ack| V
  V -->|challenges| A
  V -->|challenges| PXY
  V -->|challenges| F
  V -->|challenges| C
  V -->|invoke readback| DR
  V -->|invoke list| IV
  V -->|invoke readback| D
  DR -->|direct read-only| S
  IV -->|metadata list only| S
  V -->|attestation and final check| R
  R -->|final disposition cert| V
  R -->|committed receipt and final cert| C
  R -->|anchors| C
  R -->|prepare and release| F
  R -->|prepare and release| A
  R -->|prepare and release| PXY
  R -->|prepare and release| C
  F -->|fence tokens| R
  F -->|control cutoffs| C
```

**Archive (AWS `eu-west-3`).** Propose a dedicated **member account** inside an AWS Organization (separate management account, noting SCPs apply to member-account root users but **never** to the management account or its root — `DEC-01`). Use one private general-purpose bucket `A` accessed via a dedicated **VPC Endpoint (PrivateLink)** (not the public internet endpoint), verified against pinned Amazon root CA trust stores (never rotating leaf/intermediate certs), and one customer-managed [SSE-KMS key](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingKMSEncryption.html) (`PendingWindowInDays = 30`, automatic rotation disabled during active runs, `kms:ViaService` + `kms:EncryptionContext:aws:s3:arn`). Enable versioning, Object Lock at creation, default `COMPLIANCE` for **31 days**, and no lifecycle deletion, public access, replication, or alternate access points. Apply S3 Legal Hold if an incident `HOLD` outlasts 31 days.

Use the [planned key layout](../../../walkthrough-s414-stage1-successor/custody/provisioning/store-plan.draft.json) under `s414/stage1/{qualification|runs}/{runId}/{class}/{pathSha256}/{sha256}` with canonical POSIX UTF-8 NFC paths and `/` excluded from `runId`. Enforce bucket and SCP policies (draft JSON in [implementation-spec-pack.draft.md §8](implementation-spec-pack.draft.md#8-draft-cloud-policies-do-not-apply)): require `aws:SecureTransport: true`, `aws:SourceVpce`, `s3:if-none-match: "*"`, `s3:ObjectCreationOperation: "PutObject"` (blocking multipart uploads, which share the `s3:PutObject` IAM action), `Null: {"s3:x-amz-copy-source": "false"}` (blocking `CopyObject`), `s3:x-amz-checksum-algorithm: "SHA256"`, exact SSE-KMS key ARN, and `Null` denies for client `s3:object-lock-mode`, `s3:object-lock-retain-until-date`, and `s3:object-lock-legal-hold`. Deny deletes, delete markers (note: in versioned S3, a delete marker causes `If-None-Match: *` to succeed and create a new version), `PutBucketObjectLockConfiguration` (default retention is mutable for future uploads), `PutObjectRetention`, `BypassGovernanceRetention`, `PutObjectAcl`, `PutObjectTagging`, `AbortMultipartUpload`, `ListMultipartUploadParts`, `CreateAccessPoint*`, and `PutBucketReplication`. Restrict S3 access exclusively to three principals: `archiveBackendEngine`, `archiveDirectReadbackReader` (read-only), and `archiveVersionInventoryReader` (metadata list only).

**Known AWS residual limits (`DEC-01`):** KMS `DisableKey` is immediate; `ScheduleKeyDeletion` permits a 7-day minimum (`< 30 d`); **AWS account closure** immediately terminates access and purges `COMPLIANCE`-locked objects; AWS KMS keys have no native WORM lock.

**Stateful persistence (PostgreSQL 18).** Each of the **three** stateful services (`object-engine`, `protected-run-registry`, and `audit-custody`) owns its own PostgreSQL 18 primary + synchronous standby on **isolated hosts/hypervisors/credentials**, with WAL archiving, **zero automatic promotion**, and **mandatory STONITH** before manual promotion. Set `synchronous_commit = 'remote_apply'` and assert `current_setting('synchronous_commit') = 'remote_apply'` inside commit-critical functions (since `synchronous_commit` is `PGC_USERSET`). After `COMMIT` and **before** calling any signing key or returning a result, verify `pg_current_wal_lsn() <= pg_stat_replication.flush_lsn` to guard against cancel-during-wait local commits. Never invoke a signing key inside an uncommitted transaction (prevents log equivocation). Loss of replication stops progress.

**Audit custody (GCP `europe-west9`).** Propose a separate Google Cloud organization, dedicated storage project, dedicated custody-only KMS key project, and private bucket `C` accessed via **Private Service Connect** / regional endpoints bounded by **VPC Service Controls**, verifying pinned Google root CA trust stores (no leaf-cert pinning). Enable uniform bucket-level access, public access prevention, Object Versioning, **Object Retention Lock** at creation (irreversible), **and a locked 31-day Bucket Lock** (`retentionPolicy.retentionPeriod = 2678400`, coexisting with Object Versioning and Object Retention Lock to provide a server-side minimum deletion floor).

*Critical GCS limitation:* GCS Object Retention Lock has no bucket-level default, and GCS IAM Conditions cannot inspect `retention.mode`, `retainUntilTime`, or `ifGenerationMatch`. Consequently, IAM alone cannot prove `auditCustody` never omits or weakens per-object retention; enforcement relies on the **locked 31-day Bucket Lock** plus independent rejection by `auditVersionReader` of any generation with missing `Locked` mode, `metageneration > 1`, or short retention. Deny `compose`, `rewrite`, `copy`, XML HMAC keys, `overrideUnlockedRetention`, `delete`, and `patch`. Set `encryption.defaultKmsKeyName` to the custody-only [Cloud KMS key](https://docs.cloud.google.com/storage/docs/encryption/customer-managed-keys), disable automatic rotation during active runs, and enforce `constraints/cloudkms.minimumDestroyScheduledDuration >= 31 days` (default is 30 days; minimum configurable without Org Policy is **24 hours**). Apply GCS Event-Based Hold if an incident `HOLD` outlasts 31 days.

**Known GCP residual limits (`DEC-01`):** `DisableCryptoKeyVersion` is immediate; the automatic project-deletion lien is **best-effort** and removable by `roles/resourcemanager.projectLiensAdmin`; disabling or closing the billing account immediately suspends access.

### Effect paths

Every row in [principal-and-coverage-map.v2.draft.json](principal-and-coverage-map.v2.draft.json) classifies authorities into **self-hosted transactional-barrier** (can natively run `Prepare`/`Release`) vs. **external non-fenceable plane** (cannot; relies on irreversible pre-run denials, bounded IAM propagation drain, and `DEC-01`). **Never place a sham local proxy in front of an unfenceable cloud console or provider operator.**

| Path | Authority class | Enforcement and required independent observation |
| --- | --- | --- |
| EP-01 · Objects | Hybrid | Engine enforces registry intent and rechecks control lock **before** `PutObject` and before Read commit. Double-hop `protectedClientRecorder` captures digests. `archiveDirectReadbackReader` (direct S3) and `archiveVersionInventoryReader` (full-run-prefix list) remove single-point trust in the engine. |
| EP-02 · Configuration | Hybrid | Engine authorization changes serialize with `control_head` (including reversals). AWS bucket/Object Lock defaults are denied by member-account SCP/bucket policy + pre/post readback (external plane; management-account root cannot be restricted by SCP — `DEC-01`). |
| EP-03 · Backend & emergency | External / host | Deny direct DB, volume, snapshot, restore, host shell, KMS admin, alternate endpoints, and support access; enforce STONITH. AWS account closure, KMS disable/delete, GCP billing suspension, removable lien, and provider interventions are explicit non-fenceable residual risks (`DEC-01`). |
| EP-04 · IAM & bootstrap | External / host | Deny cross-domain role assumption; apply a **bounded pre-run IAM propagation-drain interval** plus short token TTLs and `aws:TokenIssueTime` checks so surviving ~1-hour STS/OAuth2 sessions cannot bypass newly applied denials. Independently verify termination of **all six** bootstrap provisioners (`CTRL-BOOTSTRAP-01..06`) before registration. |
| EP-05 · External controls | Hybrid | Pin runtime/definition/trigger/source-revision digests for all jobs (including `auditVersionReader`, direct readback, and inventory reader) **and** all four core services. `R` separates frozen `control_head` from append-only operational/invalidation writes. Signer revocation remains **append-only** (exempt from freeze) and races against Step 4 ack. |
| EP-06 · Delivery & custody | Hybrid | Verifier-challenged cutoffs per source/recorder/control partition (rejecting both missing and extra split partitions; `epoch == pinned_epoch` on quiet intervals). `C` separates frozen `control_head` from exempted append-only GCS proof writes so `P = C` cannot self-deadlock. DNS/CA/GCP IAM are external non-fenceable planes (`DEC-01`). |

## Integration and data flows

**Two-stage append-only registration** (replacing ambiguous single-shot wording in `v1.0.0`):

1. **`RESERVE` (before `observe-target`):** Allocate a unique `runId`, enforce `N <= N_MAX` and `M <= M_MAX` plus `D - obs.upper >= MIN_MARGIN`, stamp `observationStartBounds` directly from `R`’s clock (preventing retroactive backdating), pin initial stream heads and epochs, and **synchronously anchor externally** in `C` before returning.
2. **`BIND_SCOPE` (after observation and signing, strictly before `windowStartUtc`):** Attach exact target, `attemptId`, collision evidence, decision, `decisionSha256`, packet, plan, manifests, policy, authority map, roster, and expiries. Require unchanged heads/epochs, unique `(attemptId, decisionSha256)`, and `now.upper <= windowStartUtc.lower` (matching [staging_stage1_receipt_trust.py](../../../../../eng/staging-foundation/staging_stage1_receipt_trust.py#L252) and [staging_stage1_successor.py](../../../../../eng/staging-foundation/staging_stage1_successor.py#L377-L379)).

### Transaction binding

Use a **true 3-stream signed join** (pre-invocation registry intent, authoritative engine source row, and registry-controlled client recorder capture). *Note:* existing [signed_audit.py](../../../walkthrough-s414-stage1-successor/custody/audit/signed_audit.py) is a **2-stream, single-partition** fixture without intent streams, `txid != protectedId` checks, or non-200/child records ([audit_model.py](../../../walkthrough-s414-stage1-successor/custody/audit/audit_model.py#L89-L101)) and must be extended/replaced before prototyping. Full wire schemas and crash tables live in [implementation-spec-pack.draft.md §§1–5](implementation-spec-pack.draft.md#2-wire-apis-four-services).

1. **Protected intent.** `R` allocates `protectedId = "pid-" + 64 lowercase hex` per unique `(runId, phase, index)` (idempotent on identical digest; `409` on mismatch), commits `requestDigest` covering `(runId, phase, index, caller, op, key, bodySha256OrCommittedVersion)`, requires a committed create for read intents, and **externally anchors** the intent before acknowledging. Clients call the engine exclusively through `protectedClientRecorder` (double-hop mTLS proxy carrying an end-to-end signed client assertion / hop-1 SPKI attestation).
2. **Effect & pre-dispatch guard.** Engine reserves `txid = "tx-" + 64 lowercase hex` (`txid != protectedId`), consumes the intent once, checks a unique index covering **both** `PENDING` and `PUBLISHED` keys, and **rechecks admission, authorization generation, and `D` under the PG control lock *before* calling S3 `PutObject`** (avoiding unnecessary 31-day locked orphans at the final key). Persist `PENDING` before one native dispatch. Disable automatic retries and redirects. On restart, lingering `PENDING` rows transition to `UNCERTAIN_DISPATCH` and latch `TERMINAL_HOLD` so drain cannot hang.
3. **Publication & child verification.** Because S3 `PutObject` does **not** return `Last-Modified` or `x-amz-object-lock-*` headers (and SSE-KMS `ETag` is not plaintext MD5), run single-part `PutObject` (`If-None-Match: *`, `x-amz-checksum-algorithm: SHA256`), then ordered child calls `HeadObject` and `GetObjectRetention` (logged in `operation_children`). Reject empty, `"null"`, or `"latest"` native `versionId` **before** hashing. Commit the immutable mapping, dual timestamp bounds, and hash-chain head under `remote_apply` + `flush_lsn`; journal any failed-after-`PutObject` version into `orphan_versions` and latch `TERMINAL_HOLD`. S3 `409`/`500`/`503`/timeout → `UNCERTAIN_DISPATCH`; normal `412` → `REFUSED` + `HOLD`.
4. **Read.** For exact-version `GetObject` and `GetObjectRetention`, resolve the committed `v<64hex>` mapping, enforce `MAX_OBJECT_BYTES` and `MAX_TOTAL_BUFFERED_BYTES`, **recheck admission/generation/`D` under the PG control lock before committing `200`**, and handle S3 `GetObjectRetention` `404` as `UNLOCKED_REFUSAL` + `HOLD`. Persist read response bytes in `response_blobs` until capture confirmation so authenticated lost-response lookup never reissues a native `GET` (if absent, return `HOLD`).
5. **Post-commit signing & capture.** Sign `hexalith-s414-env-v2` envelopes (fixed `< 256 B` digest input, staying below AWS KMS’s 4,096-byte `RAW` cap, RFC 8785 JCS canonicalization with no floats/`NaN`/`Infinity`, 26 disjoint purpose tags) **only after** PostgreSQL commit durability + `flush_lsn` succeed. `protectedClientRecorder` computes `responseDigest`, records it in its own hash-chained `recorder` stream, submits it to `R` (deduplicating matching lost-response lookups; latching `TERMINAL_HOLD` on conflicting digests), and forwards the response. Unauthenticated, forged, or `VR-07` negative probes without a `protectedId` write to a separate `security_refusals` stream (excluded from the intent bijection unless explicitly registered).

**Authority version ID & identifier compatibility.** Reject empty/`"null"`/`"latest"` native versions first, then compute `v` + lowercase SHA-256 of the pinned 8-field RFC 8785 JCS object `(schema, provider, region, endpoint, ownerAccountId [12-digit], bucket, key, nativeVersionId)` with a bidirectional unique mapping. Because cloud IDs containing `:`, `/`, `=`, or `> 128` chars (AWS ARNs, STS assumed-role ARNs, GCP `serviceAccount:`, `x-amz-id-2`, and `scaleway:iam:app/hexalith-staging-recovery`) fail `staging_stage1_receipt_trust.py`’s `identifier()` regex, bind a reversible logical alias in the pinned public manifest.

**Conflict control (`CTRL-CONFLICT-01`).** In qualification only, enter a **temporary admission pause** (distinct from permanent seal close). Execute full-run-prefix paginated `ListObjectVersions` (`s3:prefix`, `s3:delimiter`, `Versions` and `DeleteMarkers`) before and after a fresh registered `QualConflictPut` intent (same key/bytes, `If-None-Match: *`) that exercises the real S3 precondition (`412 Precondition Failed`). Exempt that registered `412` row from the strict 1-create rule. Because `ListObjectVersions` is metadata-only, pair it with `archiveDirectReadbackReader` to prove unchanged bytes, KMS encryption, and retention. Also run full-run-prefix `ListObjectVersions` and direct S3 readback in real Stage 1 runs to detect sibling keys, orphans, or direct writes.

### Two proof phases

| Order | Completion condition |
| --- | --- |
| Primary | Retain signed apply evidence before observer collection. Retain separately signed observer evidence and `permissions.json` (all 257 reviews). Reproduce v1 validation. `archiveWitnessReader` reconciles `inputs`, `apply`, `observer`, and `validation` (plus `archiveDirectReadbackReader` direct S3 verification). Close, drain, and acknowledge all primary request, recorder, security-refusal, and control partitions. **Lock primary classes permanently and revoke `archiveWitnessReader` for this run** so late requests cannot enter Seal. Pin correlation proof, inventory object-map hash, and exact GCS audit references in `R` before closing deposits. |
| Seal | Deposit **`audit.json` first, then `inventory.json`** (since `inventory.json` embeds `audit.json`’s SHA-256), then `witness.json` and `witness.sig` (enforcing both deposit completion timestamps precede `witness.signedAt`). `archiveSealReader` and `archiveDirectReadbackReader` reconcile those four exact versions against external `sealedVersions`; `archiveVersionInventoryReader` checks the full run prefix. Recheck signer status. **Permanently close archive admission** (logged in the control stream), drain, and acknowledge final request and recorder ranges. |

For **each** phase, `V` issues a fresh unpredictable challenge per source and partition using half-open intervals `[from, through)` with `watermark.lower >= through.upper`. Require the **exact** pinned partition set (reject both missing and extra split partitions) and `epoch == pinned_epoch` even on quiet zero-event intervals. Custody verifies signature, scope, nonce, epoch, and hash chain **before** inserting GCS payload generation `g1` (`ifGenerationMatch=0`, `retention.mode=Locked`) and separate ack generation `g2` (handling `412` retries idempotently). `auditVersionReader` executes two calls per generation (`alt=json&projection=full` and `alt=media`, `ifMetagenerationMatch=1`, `timeDeleted is None`, `metageneration == 1`).

### Overlapping fences

Applies **only** to self-hosted authorities capable of enforcing a durable local transactional write barrier (external planes are handled under `DEC-01`). `P = C` and `P = R` each split a frozen `control_head` (policy, keys, IAM, routing) from an exempted append-only `data_head` (proof/anchor/receipt/ack/final-cert/invalidation/release writes, readbacks, KMS, STS), and `P = C` never drain-waits on peer closures. Signer revocation remains append-only (exempt from freeze).

```mermaid
sequenceDiagram
    participant V as independentVerifier
    participant R as protectedRunRegistry
    participant P as Self-hosted control P
    participant C as auditCustody
    participant D as auditVersionReader
    V->>R: Pin final proof, roster, verifierNonce
    R->>P: Prepare(run, round, verifierNonce, expectedHeads, D)
    P->>P: Freeze control_head, drain, persist head
    P->>C: Signed control closure through frozen head
    C->>V: Durable closure ack
    C->>D: Closure and ack generation refs
    D->>V: Signed dual-call readbacks
    P->>R: Signed fence token
    V->>R: Complete vector, attestation, raw envelopes
    R->>R: Verify raw envelopes; commit COMMITTED_PENDING_ACK
    R->>C: Committed receipt and vector digest
    C->>C: Store receipt (g1) and signed ack (g2)
    C->>D: Exact g1 and g2 refs
    D->>V: Signed readbacks for g1 and g2
    C->>V: Durable disposition ack
    V->>R: Final check and original envelopes (C + both D)
    R->>R: Lock runs; ACK_PENDING_TIME -> ACKNOWLEDGED or HOLD
    R->>V: Signed final disposition certificate
    R->>C: Archive final disposition certificate
    R->>P: Signed terminal Release certificate (pullable)
```

1. **Prepare.** `R` freezes roster, `round`, and **verifier-supplied** `verifierNonce`. Each `P` rejects `round + 1` or a second run while an existing freeze is unreleased. After draining, `P` compares approved head/generation, persists the freeze, and signs a fence token (idempotent on retry; crash during drain resumes on restart; head mismatch returns signed refusal while staying frozen until `HOLD` release).
2. **Prove overlap.** Require exact roster, acked control closures, and dual-call `D` readbacks. Establish acquisition-before-commit via the **cryptographic happens-before chain** (`verifierNonce` in `Prepare` → signed fence token → Step 3 commit), avoiding the `v1.0.0` `max(acq.upper) < commit.lower` flaw that rejects every fast run completing in `< 2ε`. (If a wall-clock check is also retained, budget a `> 2ε` wait.) **Expiry ends eligibility; it does not itself reopen writers** while `R` is reachable (superseding v1 map/review/`signed_registry.py` auto-reopen wording).
3. **Commit once.** Under `R`’s lock, `R` independently verifies raw `P`/`C`/`D` closure envelopes, fence vector, `runId`, `round`, `verifierNonce`, `rosterDigest`, signer status, and `now.upper < D`, then commits one immutable `COMMITTED_PENDING_ACK` row.
4. **Acknowledge & finalize.** `C` verifies the commitment and `V` attestation under its control freeze, stores receipt (`g1`) and ack (`g2`) in separate locked generations, and returns the ack to `V`. `D` reads back **both** `g1` and `g2`. `R` verifies original `C`, **both** `D`, and `V` envelopes, rechecks live signer revocation (racing against append-only revocation), locks the `runs` table against emergency invalidation, transitions `COMMITTED_PENDING_ACK → ACK_PENDING_TIME`, waits for `remote_apply` + `flush_lsn`, and in a second check transitions to `ACKNOWLEDGED` **only if** post-durability `clock.upper < D` (else `TERMINAL_HOLD`). `R` returns its signed final disposition certificate to `V` **and** archives it in `C`.
5. **Release or break-glass.** `R` emits and persists a pullable signed `Release` certificate (`GET /v1/runs/{runId}/release`) carrying either `vectorDigest` (`ACKNOWLEDGED`) or `partialVectorDigest` (`TERMINAL_HOLD` / partial `Prepare` failure). `P` accepts `Release` even after fence expiry. If `R` is permanently destroyed or its key revoked past `expiry.upper + cooldown`, participants use the break-glass release rule in [implementation-spec-pack.draft.md §5.3](implementation-spec-pack.draft.md#53-overlapping-fence-self-freeze-and-break-glass-recovery-c-06-h-04) (never yielding acceptance).

**Emergency race.** Invalidation locks the **`runs` table** (not only the disposition row, which does not exist before Step 3), invalidates **all** active runs, blocks new reservations, and returns an idempotent signed invalidation cert **plus** a `HOLD` release cert so the emergency operator can unblock the frozen participant. Contradictions append to a **per-run** `contradictions` table (never a singleton `id = 1` row) and latch incident `HOLD` even post-release.

**Ordering model note.** The `v1.0.0` 6-event permutation check (`4/0`, `6/2`, `15/11`) is arithmetically exact but **insufficient** to prove protocol safety (it models only 2 instantaneous-event authorities and collapses `C`/`D`/`V`/`R` into one point `K`). Before writing prototype service code, verify the full protocol against the 7 invariants in [implementation-spec-pack.draft.md §10](implementation-spec-pack.draft.md#10-formal-state-machine-verification-invariants) using TLA+ / TLC.

## Operational and security posture

### Sole operator and recovery

The pinned v1 map lists 18 principals, and `v1.0.0` flagged only two missing capabilities (client recorder and qualification-only `s3:ListBucketVersions`). Under *"never infer a grant from a duty name,"* [principal-and-coverage-map.v2.draft.json](principal-and-coverage-map.v2.draft.json) proposes a **non-mutating v2 amendment** expanding the roster to **34 entries** (18 retained/amended + 15 added concrete principals + 1 external-control template):

- **Added archive & verification principals:** `archiveBackendEngine` (engine’s S3/KMS role), `archiveDirectReadbackReader` (direct read-only S3/KMS outside engine — fixes C-03), `archiveVersionInventoryReader` (metadata-only run-prefix `s3:ListBucketVersions` for qualification & Stage 1 — fixes H-10), `protectedClientRecorder` (double-hop mTLS proxy — missing capability #1).
- **Added signing namespaces on existing readers:** `archiveWitnessReader` and `archiveSealReader` gain distinct signing namespaces so `sealedVersions` are cryptographically attested (fixes H-02).
- **Added workflow, GCP, recovery, and bootstrap principals:** `stage1DecisionSigner` (`jpiquot@itaneo.com`, reconciled under `DEC-04`), `stage1TargetObserver`, `gcpStorageServiceAgent`, `gcpCustodyKeyAdmin`, `awsArchiveRecovery`, `gcpCustodyRecovery`, five additional domain-scoped bootstrap provisioners (`awsKmsBootstrapProvisioner`, `custodyBootstrapProvisioner`, `gcpKmsBootstrapProvisioner`, `hostBootstrapProvisioner`, `registryBootstrapProvisioner` — since `temporaryProvisioner` forbids custody admin), and `externalControlFenceSignerTemplate` (to be expanded per concrete self-hosted fenceable controller under `DEC-01`).
- **Added missing operations & denials:** explicit registry intent/lookup, `Prepare`/`Release`, receipt submission, emergency invalidation, verifier envelope submission, `apply`/`observer`/`retentionWitness` workflow/signer-invocation ops, and `archive-direct-object-access` in `forbiddenDomains` for `archiveIntake`, `archiveWitnessReader`, `archiveSealReader`, `independentVerifier`, and `auditCustody`.

**Hardware-backed signing (`DEC-03`).** Because Google Cloud KMS `EC_SIGN_ED25519` is `SOFTWARE`-only, the 12 non-v1 signing entries in the v2 draft (11 concrete roles plus the `externalControlFenceSignerTemplate`, which expands per concrete fenceable controller) await `DEC-03` (external HSM/YubiHSM/Cloud EKM for Ed25519 vs. Cloud HSM ECDSA P-256/P-384). Keep the 4 v1/decision keys (the 3 v1 receipt signers plus `stage1DecisionSigner`) on 51-byte `ssh-ed25519` (no `sk-ssh-ed25519`).

**Recovery & external anchoring.** Synchronously anchor `runId` reservations, `protectedId` intents, fence rounds, dispositions, and `HOLD`s externally before `R` acknowledges callers so backup restoration cannot rewind them. Recovering `R` after total permanent loss **never** requires a signature from the dead registry; it uses an offline `policyAdministrator`-signed recovery decision plus external high-water marks (including a third independent immutable witness) and resumes under a new fenced epoch. Custody recovery uses a dedicated off-host terminal, custody-only hardware authenticator, and separately sealed spare; audit AWS root email, GCP Cloud Identity Super Admin, DNS registrar, billing, and physical spare custody explicitly under `DEC-02`.

### Retention and observation

Canonical retention floor for **both** domains (reconciling `v1.0.0` lines 166 and 253): **`retainUntil.lower >= writtenAt.upper + 2592000 s`** from each version’s actual backend write time (plus conservative 30-day clock-drift margin). Publication delay is separately bounded by the decision window and absorbed by the 31-day default. When projecting subsecond timestamps into whole-second v1 fields (`prep.utc()` floors subseconds), use `writtenAtUtc = ceil(rawWrittenAt)` and `retainUntilUtc = floor(rawRetainUntil)` while checking raw bounds externally (see [implementation-spec-pack.draft.md §7](implementation-spec-pack.draft.md#7-timestamps-rounding-and-clock-bounds)).

| Reader | Scope and required checks |
| --- | --- |
| `archiveWitnessReader` | All primary classes (`inputs`, `apply`, `observer`, `validation`) via engine + recorder; signs readback; revoked at primary close. |
| `archiveSealReader` | Closing 4 objects (`audit.json`, `inventory.json`, `witness.json`, `witness.sig`) against `sealedVersions`; signs readback. |
| `archiveDirectReadbackReader` | **Direct S3** (`HeadObject`, `GetObjectVersion`, `GetObjectRetention`, `kms:Decrypt`) outside engine control — at minimum the 4 closing objects, ideally all 47 objects, plus `CTRL-CONFLICT-01` post-conflict verification. |
| `archiveVersionInventoryReader` | Metadata-only `ListObjectVersions` over full run prefix `s414/stage1/{qualification\|runs}/{runId}/` (all pages, `Versions` + `DeleteMarkers`). |
| `auditVersionReader` | All 16 custody proof kinds in [principal-and-coverage-map.v2.draft.json](principal-and-coverage-map.v2.draft.json) via two-call GCS exact-generation readback (`alt=json&projection=full` + `alt=media`, `ifMetagenerationMatch=1`, `metageneration == 1`, `timeDeleted is None`, pinned `kmsKeyName` version, `Locked` → `COMPLIANCE`). |

### Decision clock

Use **`CLOCK_BOOTTIME`** (does not pause on VM suspend/live-migration) paired with `boot_id`, cross-checked against `>= 3` independent authenticated UTC sources (Marzullo intersection + `MAX_SYNC_AGE` + drift check). On `boot_id` change, permit transition **only** to `TERMINAL_HOLD` + `Release`. Bracket AWS/GCP backend writes with local bounded UTC + `max_provider_skew` (refuse if exceeded). Clamp every external subprocess/HTTP call timeout to `min(per_op_cap, D - now.upper - reserve)` (overriding static `20 s` caps such as `staging_stage1_prep.py:172`).

Measured against [test_staging_stage1_receipt_trust.py](../../../../../eng/staging-foundation/test_staging_stage1_receipt_trust.py), the Stage 1 primary inventory is **`N = 43`** (`257` reviews inside `permissions.json`) + `4` closing = **`47`** objects (`129` primary + `12` seal = `141` logical ops). Strictly sequential execution (`K = 1`) requires **~860 primary hops** (`~69–172 s` at `80–200 ms`/hop before cutoffs, GCS dual-writes, or direct readbacks) and is **non-viable** inside `900 s`. **Bounded pipelining (`K = 4..8`) with batched wave intents is required.** Full hop math and an indicative `1800 s` extended option live in [timing-and-effort-model.draft.md](timing-and-effort-model.draft.md).

| Critical-path segment from `RESERVE`-stamped `observationStart` | V1 baseline | V2 rebalanced (`900 s` pinned) | Cumulative |
| --- | ---: | ---: | ---: |
| 1. `RESERVE`, `observe-target`, render/plan/validate, offline human review & signing, `BIND_SCOPE` | 120 s | **180 s** *(DEC-05 risk)* | 180 s |
| 2. Apply, early apply-bundle deposit, observer (257 SARs), signers, `validate-readback` | 240 s | **210 s** | 390 s |
| 3. Primary reconciliation (`K >= 4`), direct S3 readback, cutoffs, GCS dual-writes & `D` readbacks | 145 s | **160 s** | 550 s |
| 4. Seal (12 ops: `audit` → `inventory` → witness), seal + direct S3 readbacks, list, final closure | 145 s | **60 s** | 610 s |
| 5. Control fences (`M <= 6`), commit, GCS dual-write, dual `D` readbacks, finalize, archive, `Release` | 100 s | **140 s** | 750 s |

**Unmeasured allocation (`illustrativeNotMeasured: true`).** Reserve = `150 s` (`750 + 150 = 900 s`). Compute monotonically non-increasing `D = min(D_prev, observationStart.lower + 900 s, every expiry.lower)`, including target/collision freshness, decision window, prior credential disposition, recovery attestation, signer-status validity, **all signing-key expiries (incl. `R` and `stage1DecisionSigner`)**, **all short-lived credentials (mTLS, AWS STS, GCP OAuth2, K8s certs)**, signed-policy expiry, challenges, proofs, and every fence. Require upper bounds of durable acknowledgement and post-durability `R` check **strictly below `D`**. "Recovery paths" measured inside the timing receipt cover **lost-response lookup only** (never manual PG failover or off-host custody recovery, which leave the run held). Run a dedicated `N >= 43` timed rehearsal separate from small-marker qualification.

## Rollout and risks

### Verifier handoff

All eight review areas (`VR-01`–`VR-08`) remain **unreviewed and independently blocking** with `verifierOutcome: null`, `liveTestsRun: 0`, and `verifierSignOff: null` in the pinned v1 checklist (and in [verifier-review-checklist.v2.draft.json](verifier-review-checklist.v2.draft.json), which aligns all 10 hold flags and adds missing evidence slots).

| Area | Draft design status (`v1.1.0-draft`) | Open decisions / evidence still required |
| --- | --- | --- |
| **VR-01** · Change history | Hybrid authority classification + SCP/Org Policy/Bucket Lock drafts + PG 18 hardening. | `DEC-01`, `DEC-02`; effective AWS/GCP/KMS policies, recursive denial-owner inventory, hosting/hypervisor isolation. |
| **VR-02** · Complete delivery | Control/data split (`P = C`/`R`), happens-before, archived final cert, `ACK_PENDING_TIME`, break-glass `R` recovery, 7 TLA+ invariants. | TLA+/TLC pass; cross-authority fault traces (restart, partition, partial `Prepare`, lost/late `Release`, emergency race, revocation race); IAM propagation-drain proof. |
| **VR-03** · Exact join | 3-stream join spec, double-hop mTLS recorder, `PutObject` after lock, post-commit signing, pre-hash `null` rejection, RFC 8785 JCS, `hexalith-s414-env-v2`. | `DEC-03`; 3-stream verifier implementation; native/protected captures + `CTRL-CONFLICT-01` direct S3 readback. |
| **VR-04** · Independent retention | Unified `writtenAt.upper + 2592000 s` floor, direct S3 readback reader, GCS 31-day Bucket Lock + Object Retention Lock, KMS destroy windows, incident holds. | `DEC-02`, `DEC-03`; live signed readbacks from `archiveSealReader`, `archiveDirectReadbackReader`, `archiveVersionInventoryReader`, `auditVersionReader`; off-host recovery proof. |
| **VR-05** · Sole operator | Expanded v2 map draft (34 entries), 6 bootstrap provisioners, reader signing namespaces, `stage1DecisionSigner`. | `DEC-02`, `DEC-03`, `DEC-04`; concrete public manifest with `identifier()` aliases, hardware-backing proofs, job + 4 core-service pins. |
| **VR-06** · Timing | `N = 43` hop math, rebalanced `900 s` pipelined draft + indicative `1800 s` option, `CLOCK_BOOTTIME` + Marzullo, full `D` expiry list. | `DEC-05`; measured `N >= 43` rehearsal receipt (normal, delayed delivery, lost-response lookup) with protected clock uncertainty. |
| **VR-07** · Qualification held | Preserves all 17 exact pinned denial checks + 44 expanded dual-cloud negative checks + `CTRL-CONFLICT-01`, `CTRL-FENCE-01`, `CTRL-EMERGENCY-01`, `CTRL-BOOTSTRAP-01..06`, `CTRL-DIRECT-READ-01`. Unexpected `200` halts immediately and latches `HOLD`. | Separately signed qualification run with fresh public markers, positive controls, and explicit permission/denial outcomes (missing targets, timeouts, generic errors remain inconclusive). |
| **VR-08** · Stage 1 held | Even accepted archive qualification cannot release Stage 1. | Separate signed [Stage 1 successor packet](../../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#prerequisites-for-a-new-packet): Dec 8/12/13 prior cert expiry/fencing & private custody accounting; absence of CSRs `s414-op-shared-20261213`, `s414-op-env-20261213`, `s414-op-observer-20261213`; fresh separately authorized issuance & authenticated readback for `shared`, `env`, and `observer` (application identity unissued/unbound); separate observer custody; fresh signed external-etcd recovery attestation with fenced restore; corrected 16-object target/collision receipt with repeat pre-dry-run & pre-create checks; separate exact-byte Administrator decision + independent observer readback for `staging-shared-deploy` and `staging-verification-observer` ClusterRoles/ClusterRoleBindings. |

**Offline checks & known fixture divergences (all existing code untouched):**

- Authority package: `python3 -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/authority/check_authority_package.py` + `unittest discover` → **9 passed** (caller must externally verify all 4 printed SHA-256 digests).
- Provisioning package: **6 passed**. Note: pinned `store-plan.draft.json` and `check_package.py` assert Scaleway `fr-par`, `30` days, and `AES256` — **fork rather than mutate** them under `DEC-06`.
- Signed audit (`30` tests) and protected registry (`40` tests): **must run under `run-with-temp`** (`run-with-temp python3 -B -m unittest discover -s ...`); plain `python3` fails with 14 and 18 errors respectively at `signed_fixture.py:28–30`. *(Note: companion docs `design-s414:70`, `staging-sequence:29`, and `tech-evaluation:108` still report the stale `37` registry count and were left untouched.)*
- v1 receipt trust: **10 passed** (`run-with-temp python3 -B -m unittest discover -s eng/staging-foundation -p 'test_staging_stage1_receipt_trust.py'`).
- **Known `signed_registry.py` divergences from `v1.1.0-draft`:** lines 45–46 auto-unlock on `expires <= when`; lines 179–183 write `'synthetic-only'` instead of `'COMMITTED_PENDING_ACK'`; lines 219–223 commit `acknowledgement_checked_at` before verifying `durable + uncertainty < expires`; line 95 uses a singleton `id = 1` `terminal_hold`.
- **Known `signed_audit.py` / `audit_model.py` divergences:** 2-stream/1-partition only, no intent stream or `txid != protectedId`, hardcoded `"domain": "s414-fixture-v1"` ignoring `Signer.domain`, single-object `audit_version`, `qualification/`-only key helper (`audit_model.py:30`), exact `at == written` (`audit_model.py:100`), rejects non-200 rows (`audit_model.py:101`).

**Failure posture.** On any failure stop admission, preserve locked evidence (applying S3 Legal Hold / GCS Event-Based Hold if > 31 days) and the original disposition, invalidate the run, and review the incident. Resume only under a newly approved run with fresh pins. No fallback to the held Scaleway route, rollback of protected state, or automatic cleanup.

## Cost and effort

- **Operation volume:** For `N` primary objects (`N = 43` in Stage 1 fixture), budget at least `3 × (N + 4)` logical archive operations (`141`), plus `N + 4` child `HeadObject` and `GetObjectRetention` calls (`94`), `12–141` direct S3 readback calls, full-run-prefix `ListObjectVersions`, control/recorder/source cutoffs, GCS dual-writes, dual-call `auditVersionReader` readbacks, external registry anchors, locked orphan bytes, cross-cloud transfer, KMS operations, 3 isolated PostgreSQL 18 primary/standby pairs, 15+ concrete hardware-backed signing keys (16+ namespaces including expanded fence signers), and recovery drills.
- **Engineering effort (unmeasured planning estimate):** **49–80 person-days** solo (~10–16 weeks) across Phases 0–4 to reach a fault-injected offline prototype (see [timing-and-effort-model.draft.md §4](timing-and-effort-model.draft.md#4-engineering-effort-estimate--phased-offline-prototype-plan-m-04)), excluding ongoing post-provisioning operations and cloud fees.
- **Spend authorization:** **None.** Require inventory, request, storage, and monetary caps under `DEC-06` before any provisioning.

## Companion drafts

All companion files below are **uncommissioned, non-mutating drafts** that preserve the pinned v1 artifacts and HOLD boundaries unchanged:

- [adversarial-review-2026-12-18.md](adversarial-review-2026-12-18.md) — recorded severity-ranked review (`C-01`–`C-06`, `H-01`–`H-10`, `M-01`–`M-05`, `L-01`–`L-02`), lens trace (84 raw findings), and resolution mapping.
- [principal-and-coverage-map.v2.draft.json](principal-and-coverage-map.v2.draft.json) — proposed 34-entry principal roster, classified `EP-01`–`EP-06`, expanded retention domains, rebalanced `N = 43` timing budget, 17 pinned + 44 expanded negative checks, and `CTRL-BOOTSTRAP-01..06` + `CTRL-DIRECT-READ-01`.
- [verifier-review-checklist.v2.draft.json](verifier-review-checklist.v2.draft.json) — proposed checklist with all 10 hold flags aligned, `DEC-01`–`DEC-06` decision slots, 12 null live-evidence slots, and `run-with-temp` commands.
- [implementation-spec-pack.draft.md](implementation-spec-pack.draft.md) — wire APIs, double-hop mTLS recorder, RFC 8785 JCS, `hexalith-s414-env-v2`, 26 purpose tags, `v<sha256>` schema, PG 18 DDL, state-transition tables, closed GCS path enums, draft AWS/GCP policies, cross-host staging, and 7 TLA+ invariants.
- [timing-and-effort-model.draft.md](timing-and-effort-model.draft.md) — `N = 43` hop math (sequential vs. pipelined), segment comparison (`900 s` vs. indicative `1800 s`), and 49–80 person-day phased effort estimate.
