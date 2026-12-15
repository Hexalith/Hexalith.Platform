# Story 4.14 · Administrator custody review

**Unsigned draft · Stage 1 held**

Public inventory prepared 2026-12-14T09:24:59Z for cluster `b5860674-1d1e-4a3b-b413-e1bb3b9a4557` from commit `681321c24e91e0dfedb3293b80fecf5d7a44f089`.

The [prior credential disposition draft](prior-custody.draft.json) lists 14 distinct certificates. Ten have expired. The four December 8 originals still need direct evidence of effective fencing or expiry. Current custody, independent observer custody and completeness across later attempts remain unverified. No operational authority is granted.

## Local possession check

The [sanitized local inventory](local-inventory.json) at 2026-12-14T09:29:39Z matched all four signed public-key digests. The directory was owner-only (0700). Each expected key was a regular file owned by the checking account, with mode 0600 and one hard link. None of the four expected certificate files was present.

Inventory SHA-256 `0823c1b8f8c91054dccf6d6d49fdc3e2c6556a0c95975f1f67bce27148c2a214`

The [offline checker](../../../../eng/staging-foundation/staging_stage1_custody.py) checked only these exact names. This establishes local key possession at that instant. Keep the four fence drafts open.

## Administrator custody report · December 14

The [unsigned Administrator report](administrator-custody-report-20261214.json) covers the four December 8 originals. The Administrator accounts for all four keys, every copy and backup, and reports that only the Administrator can use them. The Administrator reports no additional requests or issuance attempts beyond the retained December 8, 12 and 13 batches. This statement does not assert that no copies exist. The public inventory still needs reconciliation with any additional evidence found before a future decision.

**Observer separation remains unverified.** The Administrator could not confirm that the apply job lacks access to observer material. The [r3](../../../implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213-r3/issuance-readback.json) and [r4](../../../implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213-r4/issuance-readback.json) historical issuance records passed the [offline issuance checks](../../../../eng/staging-foundation/staging_stage1_successor.py#L83) at their respective readback times. Their signed decisions specify distinct observer destinations. The [issuer](../../../../eng/staging-foundation/staging_stage1_prep.py#L1179) moves the observer key and writes its kubeconfig there. Directory separation alone leaves the apply job’s actual access unresolved.

The [sole-operator arrangement](../../../../eng/staging-foundation/CONTINUATION-PACKAGE.md#L151) permits one Administrator. Review the [independent job](../../../../eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md#L405) and the [observer readback](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#L128) separately. Keep the draft verification flags false pending the necessary evidence and a fresh receipt.

### Observer rehearsal · December 14

The [eight-case rehearsal](lab/README.md#observer-custody-rehearsal) showed that two jobs under one file owner can read each other’s dummy files even in separate owner-only directories. With independent read restrictions, each job read its own markers and received explicit denials for the other job’s markers. All four shared-access cases were detected. Three cases with missing data or failed controls were inconclusive. The [result](lab/observer-rehearsal-result.json) grants no authority.

For the actual jobs, review the public definitions of both execution environments. Identify which job receives each credential and which identity controls the verifier source, runtime, trigger, signer and evidence. Keep real observer material out of the apply job. Before relying on the arrangement, collect evidence from the intended environments using harmless markers and review the separate [authenticated readback requirements](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#L128).

The [unsigned proposal for separate jobs](SEPARATE-JOBS.draft.md) describes the two environments, public receipt handoff, execution order and acceptance checks. The current renderer pairs each role with its binding. Follow the exact manifest order. The historical permission helper can accept an omitted boolean as a denial. The [offline successor checker](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#offline-permission-review-validation) rejects this case. The [offline readback check](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#offline-observer-receipt-validation) binds that matrix to reported observer and apply evidence. Actual job independence and authenticated readback remain open.

### Receipt signing and retention proposal

The [unsigned proposal](RECEIPT-TRUST.draft.md) separates the Administrator decision from the apply, observer and retention evidence. The [review index](receipt-trust.draft.json) pins the reviewed source files and leaves signer identities, trusted policy, runtime, store and retention decisions unresolved. No keys were created and no receipts were signed. The existing consistency check leaves receipt provenance and actual job separation unverified.

The [offline trust and retention checker](../../../../eng/staging-foundation/STAGE-1-RECEIPT-TRUST.md) validates three detached role signatures and compares the archive versions with the evidence bytes. Its tests use disposable role keys. It requires independently trusted policy and controller record digests. The unsigned review index cannot supply those pins. No real workload, signer, isolation boundary or store has been verified.

### Administrator review of evidence roles · December 14

The [Administrator confirmation](receipt-role-review-20261214.json) approves the design assignments for the apply signer, observer signer and retention witness. The Administrator retains the separate four-object decision. No public key or provider account is enrolled by this confirmation. The original unsigned index remains unchanged.

| Reviewed precedent | Relevance to Story 4.14 |
|---|---|
| [Sole-operator control](../../../../eng/staging-foundation/CONTINUATION-PACKAGE.md#L190) | The Administrator can own policy review through independent authentication. Keep the protected registry, verifier, signing and retention controls outside apply authority. |
| [Story 4.7 hosting record](../../../implementation-artifacts/evidence/story-4-7/scaleway-staging-store.md#L13) and [attempt store contract](../../../../docs/contracts/attempt-store-v1.md#L53) | Scaleway Object Storage in `fr-par` has a precedent for encryption, versioning, compliance retention and a separate reader. The recorded writer permissions cover attempt records. No Stage 1 receipt enrollment was found. |
| [Story 4.14 recovery custody](../../../../eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md#L30) | The existing recovery principal and protected storage support recovery. Keep them separate from receipt policy, signing, intake and witness operations. |

### Confirmed archive design · December 14

The [Administrator’s configuration confirmation](receipt-configuration-review-20261214.json) resolves the following design choices in the original unsigned proposal. The existing review indexes remain historical snapshots.

| Decision | Confirmed design |
|---|---|
| Policy authority | Administrator using a separate off-cluster identity and a protected run registry outside apply control |
| Evidence store | Dedicated Story 4.14 Scaleway Object Storage project and bucket in `fr-par`, with independent audit and version readback |
| Minimum retention | `COMPLIANCE` for 30 days (2,592,000 seconds) from each protected version’s `writtenAtUtc` |

The [retention check](../../../../eng/staging-foundation/staging_stage1_receipt_trust.py#L174) accepted the exact duration on a synthetic version. It refused 2,591,999 seconds and a 30-day `GOVERNANCE` version. Operational enrollment still needs independently verified public identities, resource references, signer and job separation evidence, policy and run record pins, and protected readback. The confirmation grants no authority to provision, enroll, sign or issue credentials.

### Offline provisioning package · December 14

The [archive review package](provisioning/README.md) includes the proposed resource names, [access requirements](provisioning/access-policy.draft.json) and [independent verification procedure](provisioning/verification.draft.json). Its [unsigned index](provisioning/review-index.json) covers the drafts, local checks and source records. All 17 provider and job access checks remain outstanding. The next archive decision covers a read-only preflight only. Provisioning, qualification and operational use each require separate approval.

### Read-only archive preflight · December 15

The [provider report](PROVIDER-PREFLIGHT-20261215.md) and [sanitized observations](provider-preflight-20261215.json) confirm the intended organization and no matching visible project. The Paris Audit Trail catalog did not establish object or bucket policy coverage. Hold provisioning pending independent audit design review, effective owner separation, account quota and cost confirmation. The December 14 package remains unchanged.

### Independent archive audit · December 15

The [offline supplement](audit/README.md) defines independent collection, Administrator separation, correlation with protected object versions and final policy coverage. The [synthetic rehearsal](audit/review.json) leaves live audit coverage, source independence and provisioning unresolved. Review source feasibility before considering resource creation.

### Public audit feasibility review · December 15

The [source comparison](AUDIT-FEASIBILITY-20261215.md) confirms the Object Storage gap in Scaleway Audit Trail. Cockpit can forward request logs, but timely proof of complete coverage and owner activity remains open. The comparison also covers Amazon S3, MinIO and independently committed receipts. Keep provisioning held. No provider change was selected.

### Offline registry rehearsal · December 15

The [registry prototype](registry/README.md) records intents, versions and outcomes for the eight dummy objects. Two different simulated owner histories yielded the same visible records. Both runs stayed held. Review the [test results](registry/review.json) and seek independent provider evidence before considering live qualification.

## Read-only access review · December 14

The [sanitized access review](retired-access-20261214T093331Z.json) ran from 09:33:31 through 09:33:53 UTC under a separate one-session authorization. The cluster UID, serving certificate, Administrator and client matched the pinned target. No retired credential was used. No Secret was read and no persistent operation was performed.

| Check | Observation |
|---|---|
| Original CSR names | All four absent on complete, name-filtered lists |
| Bindings | Zero direct grants to the four retired names and four inherited authenticated-group bindings |
| Calico permission reviews | 128 explicit denials |
| Core and foundation permission reviews | 56 explicit denials |
| Self-review controls | Four allows |

The Administrator modeled permissions for the four retired usernames with their recorded group. These results leave actual certificate authentication and fencing unresolved. The review does not qualify as a successor target observation or an issuance preflight.

Access review SHA-256 `0b7f3cc17bbb5b962b5bab6667a616429e401be94fbca9c1a7d90adbd7e6ac48`

## Authorization settings · December 14

The [sanitized configuration observation](authorization-modes-20261214T130030Z.json) at 2026-12-14T13:00:30Z records one read of the named API server mirror Pod. The target and Administrator matched before and after the read. The separate session is closed.

The explicit authorization modes were `Node,RBAC`. The client CA flag was present. Neither a separate authorization configuration flag nor a webhook configuration flag was present. No raw Pod, configuration content or certificate was retained. This check provides no evidence of an enforced restriction for any of the four certificate fingerprints. The [cluster qualification guide](../../../../eng/cluster-management/QUALIFICATION.md#L168) distinguishes removal of a role binding from expiry of a certificate.

Observation SHA-256 `289ec5e2f51c8fe9297c74a3ff5ae093d93fb95065b2fa50c1db5b8369dc6e86`

## Isolated verification · December 14

The [lab report](lab/README.md) and [recorded results](lab/result.json) document a disposable Kubernetes v1.36.7 test. All four synthetic retired certificates were denied on both operations with the test authorizer running. All six controls retained access, including a replacement with the same username. A simulated outage returned eight HTTP 500 errors. Stop on those errors. Explicit denials returned after recovery.

Lab receipt SHA-256 `7f6b5ccd0a90edfcfbf68e54ee83e43399fd6bfc7481ee30618162c9ae4a089e`

**The test did not fence the real credentials.** No original certificate was presented. No change was made to the live API server. A later proposal must address availability, independent proof for each real fingerprint, and recovery before any separate live authorization. Keep all four fence drafts open.

## Configuration transition and recovery · December 14

An [independent Administrator check](lab/README.md#transition-and-recovery-rehearsal--authorization-6) succeeded with the restricted configuration, after a failed reload and after recovery. Restarting the lab API server with invalid configuration prevented startup. Recovery required an action outside the API. The same restricted configuration and independent role binding were verified after restoration.

The [rehearsal receipt](lab/rehearsal-result.json) has SHA-256 `547c82ed696122f7a94632f578f2d1410a456b23dac57c8facd632f90cd48c8c`. All 80 matrix outcomes, independent controls and five source hashes were rechecked. Temporary resources were removed. The [historical host recovery route](../../../../eng/cluster-management/QUALIFICATION.md#L33) still needs current qualification before a shared control-plane change. No live change is authorized by this rehearsal.

## Preflight and change proposal · December 14

The [offline preflight](lab/README.md#offline-preflight--authorization-7) rejected an invalid startup without restarting the baseline API. The [unsigned change and recovery plan](CHANGE-AND-RECOVERY.draft.md) and [public evidence index](change-and-recovery.draft.json) identify the remaining decisions. No live bytes were qualified.

## Independent access to node1 · December 14

The [first SSH attempt](host-readiness-refusal-20261214.json) ended before login. The [separately approved second check](host-readiness-20261214.json) used the matching profile and enforced the [signed host pin](../../../implementation-artifacts/evidence/epic-4/4-14/s414-node1-mount-guard-20261213/authorization.json#L12). The historical signature supplies host identity information only.

At 14:28:47 UTC the check confirmed the expected hostname and non-root account. Kubelet was active. The API server manifest was present with owner and group IDs 0 and mode `0600`. Access stopped at the read denial. The SHA-256 field is empty. No elevation, Kubernetes calls, changes or restarts occurred.

The [separate checksum attempt](host-manifest-digest-20261214.json) at 14:37:45 UTC confirmed the hostname and account. It stopped before invoking sudo. The metadata check combined the recorded owner, group and mode with additional conditions on directory ownership, permissions, file type, link count and size. Its single refusal code cannot identify which condition failed. The earlier observation lacks a baseline for those additional checks. No change to the manifest can be inferred.

The [follow-up diagnostic](host-manifest-diagnostic-20261214.json) at 14:39:27 UTC found that the owner UID of `/etc/kubernetes` was nonzero. The probe stopped there before checking deeper paths or running sudo. Root ownership of this directory was a precaution in the probe. The [successor handoff](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#prerequisites-for-a-new-packet) does not prescribe that owner. The [historical recovery procedure](../../../../eng/kubernetes-upgrade/recovery-20261015t140709z/PROCEDURE.md#L147) identifies the directory as recovery material and gives no approved owner for it. The observation establishes neither ownership drift nor compromise.

### Ownership review for the node1 custodian

The [unprivileged metadata observation](host-path-metadata-20261214.json) ended on December 14 at 14:45:35 UTC. The session used no elevation, directory listings, file contents, checksums or Kubernetes calls.

| Path on node1 | Type | Owner UID | Group GID | Mode |
|---|---|---|---|---|
| `/etc` | Directory | 0 | 0 | `0755` |
| `/etc/kubernetes` | Directory | 997 | 0 | `0755` |
| `/etc/kubernetes/manifests` | Directory | 997 | 0 | `0755` |
| `/etc/kubernetes/manifests/kube-apiserver.yaml` | Regular file | 0 | 0 | `0600` |

UID 997 differs from the SSH account. On December 14 the Administrator confirmed in this review that UID 997 is the intended owner of both Kubernetes directories. This confirmation covers intended ownership only. No independent custodian record or signed configuration reference was supplied.

The [Authorization 13 checksum attempt](host-manifest-checksum-20261214.json) ended at 14:53:12 UTC. The pinned host, account and four path types, owners, groups and modes matched before the command ran. The single noninteractive checksum command returned a nonzero status. The observation cannot distinguish a sudo refusal from a checksum error. No digest or file contents were returned. The session ended without retry, configuration changes, Kubernetes calls or restarts.

The [Authorization 14 diagnostic](host-checksum-diagnostic-20261214.json) ended at 14:55:42 UTC. The pinned host, account and observed path metadata matched before the command. Sudo required interactive authentication. No prompt, retry, digest or raw diagnostic was retained. The session is closed.

### Administrator checksum step

**Received.**

The [Administrator observation](host-manifest-operator-20261214T145954Z.json) reports the SHA-256 of the node1 API server manifest at 2026-12-14 14:59:54 UTC.

```text
d21b1d6573b0260b24795d21b82fca37137d17c1fb7b430f14d1a7e501bab1a8
```

The two local workstation attempts inspected a different host. The subsequent interactive command checked the remote hostname and account. Its reported path matches the [earlier observation](host-path-metadata-20261214.json). No independent recomputation or concurrent metadata check accompanied this result. The digest identifies a single reported file. The [unsigned plan](CHANGE-AND-RECOVERY.draft.md#conditions-before-requesting-a-live-change) still needs verification of the deployed configuration and recovery material, including the ability to restore independently of the Kubernetes API.

### Remaining decisions after the checksum

**Recovery evidence expired.** The [retained attestation](../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-recovery-20261213/current-recovery-point.json#L7) expired on December 14, 2026 at 17:45:39 UTC. At 17:54:04 UTC the [offline check](../../../../eng/staging-foundation/staging_stage1_prep.py#L871) verified the [signature](../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-recovery-20261213/current-recovery-point.json.sig) and refused the stale evidence. A new window requires a fresh external-etcd recovery point, independently verified fenced restore and signed public attestation covering the entire window. The receipt archive retention period cannot extend this deadline.

The [retained inventory](prior-custody.draft.json) matches all 14 fingerprints reconstructed by the [successor](../../../../eng/staging-foundation/staging_stage1_successor.py#L103). Ten had expired. The four December 8 originals still require effective fencing or expiry. The manifest digest provides no evidence of enforcement. The host checks concern the proposed change pathway. The [successor handoff](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#prerequisites-for-a-new-packet) accepts independently verified enforcement evidence for each still-valid fingerprint.

**Next Administrator action.** Establish how the independent observer job will hold its credential outside the apply job. Review evidence of the actual job boundaries before claiming separation. Keep signing, issuance, authenticated readback, host changes and Stage 1 execution held.

## Administrator checklist

- [x] Record the Administrator’s account of the four original keys, all copies and backups, and any additional attempts.
- [ ] Reconcile the complete inventory and prior custody for the proposed window, including any later evidence. Keep private material, kubeconfigs and private locations outside this record.
- [ ] For each unexpired original, review direct enforcement for the exact cluster, username and full certificate fingerprint. Record a sanitized evidence reference and the actual verification and expiry times in a separate completed copy of its draft. An absent request, absent certificate file or retired username alone cannot establish fencing.
- [ ] Confirm separate observer custody outside the apply job. Keep shared and environment credentials fenced until their respective stages are authorized. Do not issue or bind an application credential.
- [ ] Obtain separate authorization for the fresh preflight and operational issuance with authenticated readback. Confirm the fresh credential works where an earlier credential is fenced, especially if usernames recur.
- [ ] After readback and before target collection, bind the completed disposition to the exact public issuance receipt. Reference completed fence records by repository-relative path and SHA-256. Verify that every fence and the disposition cover the entire proposed window. Set each verification flag only when supported by evidence.

Use the [successor handoff](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#L41) for the public disposition contract. Preserve these drafts as a starting point. Only completed, reviewed copies belong in a future packet.

## Inventory

The linked fence drafts and disposition contain full SHA-256 values. The prefixes below are for navigation only. Expiry describes certificate validity. Custody review remains open for all entries.

| Batch | Username | SHA-256 prefix | Expires UTC | Certificate status |
|---|---|---|---|---|
| Dec 8 | `hexalith-staging-shared` | `68d2e9603f21a0ff` | 2027-12-08T20:21:46Z | [Fence evidence pending](fence-shared.draft.json) |
| Dec 8 | `hexalith-staging-env` | `bf5876211c5c2fb2` | 2027-12-08T20:21:46Z | [Fence evidence pending](fence-env.draft.json) |
| Dec 8 | `hexalith-staging-app` | `c3d079f5b330c039` | 2027-12-08T20:21:46Z | [Fence evidence pending](fence-app.draft.json) |
| Dec 8 | `hexalith-staging-observer` | `4cf18f1921613331` | 2027-12-08T20:21:46Z | [Fence evidence pending](fence-observer.draft.json) |
| Dec 12 | `hexalith-staging-shared-20261212` | `5aeab2eadc089342` | 2026-12-12T20:20:14Z | Expired |
| Dec 12 | `hexalith-staging-env-20261212` | `e1222c10928c6a73` | 2026-12-12T20:20:15Z | Expired |
| Dec 12 | `hexalith-staging-app-20261212` | `c24adbb114e15e4f` | 2026-12-12T20:20:15Z | Expired |
| Dec 12 | `hexalith-staging-observer-20261212` | `7dcf85f06a7ea228` | 2026-12-12T20:20:16Z | Expired |
| Dec 13 r3 | `hexalith-staging-shared-20261212` | `9d1ca786dc9063db` | 2026-12-13T20:30:15Z | Expired |
| Dec 13 r3 | `hexalith-staging-env-20261212` | `a9fbf1908398f0a7` | 2026-12-13T20:30:16Z | Expired |
| Dec 13 r3 | `hexalith-staging-observer-20261212` | `fef6f68d3a47c270` | 2026-12-13T20:30:16Z | Expired |
| Dec 13 r4 | `hexalith-staging-shared-20261212` | `5014fe27541ecd93` | 2026-12-13T23:29:14Z | Expired |
| Dec 13 r4 | `hexalith-staging-env-20261212` | `fa9978dfddc12f41` | 2026-12-13T23:29:15Z | Expired |
| Dec 13 r4 | `hexalith-staging-observer-20261212` | `94b17f89a8ad66f8` | 2026-12-13T23:29:15Z | Expired |

## Public sources

- [December 8 issuance readback](../../../implementation-artifacts/evidence/epic-4/4-14/s414-issuance-readback-20261208t203133z/observation.json#L14)
- [December 12 historical custody review](../../../implementation-artifacts/evidence/epic-4/4-14/s414-administrator-read-only-review-20261212t104628z/observation.json#L12) and [signed retirement record](../../../implementation-artifacts/evidence/epic-4/4-14/s414-qualification-20261212/authorization.json#L36)
- [December 12 qualification](../../../implementation-artifacts/evidence/epic-4/4-14/s414-qualification-readback-20261212/qualification-observation.json#L89)
- [December 13 r3](../../../implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213-r3/issuance-readback.json) and [r4](../../../implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213-r4/issuance-readback.json)
