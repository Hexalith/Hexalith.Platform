# Story 4.14 · Stage 1 successor for Administrator review

Commit `681321c24e91e0dfedb3293b80fecf5d7a44f089` · Offline review · Stage 1 held

## 1. Intent

- [x] Accepted · Unchanged during review

> The current full Build continuation covers the offline packet only. The older
> sections remain historical context. The user authorized an additive successor
> and explicitly kept Stage 1 held. The live story stays `in-progress`.

From the [December 14 continuation of Story 4.14](../tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md#L354). The [r4 record](../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213-r4/README.md#L22) describes overlapping client identities and four inconclusive policy lookups.

## 2. Broad strokes

- [x] Accepted · Unchanged during review

1. The [handoff](../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#L11) orders the Administrator checks.
2. The [unsigned packet](../../../eng/staging-foundation/stage1-successor.template.json#L5) lists seven public evidence references and four RBAC objects.
3. The [successor validator](../../../eng/staging-foundation/staging_stage1_successor.py#L362) reconstructs the blocked plan and binds the packet bytes.
4. The [separate decision](../../../eng/staging-foundation/stage1-successor-decision.template.json#L1) specifies the Administrator, window, packet digest and exact operations.

## 3. Prior credentials and custody

- [x] Accepted · Unchanged during review

Start with the 14 fingerprints in the [retained inventory](../../../eng/staging-foundation/staging_stage1_successor.py#L103). Include later attempts and [additional issued credentials visible during either check](../../../eng/staging-foundation/staging_stage1_successor.py#L189), even expired ones.

| Issuance | Count | Last recorded expiry in UTC |
|---|---:|---|
| [December 8 originals](../../implementation-artifacts/evidence/epic-4/4-14/s414-issuance-readback-20261208t203133z/observation.json#L14) including app | 4 | 2027-12-08 20:21:46 |
| [December 12 qualification](../../implementation-artifacts/evidence/epic-4/4-14/s414-qualification-readback-20261212/qualification-observation.json#L89) including app | 4 | 2026-12-12 20:20:16 |
| [December 13 r3](../../implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213-r3/issuance-readback.json#L16) | 3 | 2026-12-13 20:30:16 |
| [December 13 r4](../../implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213-r4/issuance-readback.json#L16) | 3 | 2026-12-13 23:29:15 |

Use each certificate’s own expiry. The [December 12 record](../../implementation-artifacts/evidence/epic-4/4-14/s414-qualification-20261212/authorization.json#L36) describes retired usernames and retained keys. [Missing CSRs and absent certificate files](../../../eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md#L489) leave revocation and copy history unresolved.

The [disposition contract](../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#L41) requires the exact username, public certificate fingerprint and expiry. For an expired certificate, expiry must precede or equal verification and window start, with null fence evidence. Otherwise review direct enforcement covering that fingerprint on this cluster through the entire window. When usernames recur, review a positive control for the fresh credential. A username-wide control affects both generations.

Account for custody before pursuing issuance. Once authenticated readback exists, [bind the public disposition](../../../eng/staging-foundation/staging_stage1_successor.py#L123) to the exact issuance and cluster. Verify inventory completeness, private custody and separate observer custody. Verify at or after readback and by the start of target collection. Keep private originals, keys and kubeconfigs outside the packet.

## 4. Separate operational issuance and authenticated readback

- [x] Accepted · Unchanged during review

A separately authorized preflight must establish the fresh target, Administrator, expected RBAC baseline, no direct staging grants and absence of all three fixed CSR names. Stop on any collision. [Certificate expiry and CSR name availability](../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#L21) are independent.

* [Scope and custody](../../../eng/staging-foundation/staging_stage1_prep.py#L710) cover only shared, environment and independent observer. Keep the application identity unissued and unbound. Use fresh CN-only P-256 keys, restricted external directories and independent observer custody. Fence shared and environment until separately authorized.
* [Issuance contract](../../../eng/staging-foundation/staging_stage1_prep.py#L763) binds the fresh target, inputs, executor and three exact requests to a separately signed time window. Create only, approve against UID and resourceVersion, retain CSRs. Check client-only usage, CA, subject, key and 14,700-second validity including 300 seconds of backdating. Authenticate each via native mTLS SelfSubjectReview.
* [Public verification](../../../eng/staging-foundation/staging_stage1_successor.py#L83) checks the issued receipt, signed authorization, detached signature and artifact hashes at readback time. [Live CSR checks](../../../eng/staging-foundation/staging_stage1_prep.py#L395) match approved UIDs, principals, fingerprints, request hashes, public keys and validity. All three certificates must outlast the proposed window.

## 5. Fresh target and recovery

- [x] Accepted · Unchanged during review

The [signed recovery contract](../../../eng/staging-foundation/staging_stage1_prep.py#L871) requires an independently read encrypted immutable external-etcd snapshot and a matching fenced restore to a distinct cluster and member. Recheck all deadlines through the proposed window. The [retained attestation](../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-recovery-20261213/current-recovery-point.json#L7) ends at 2026-12-14 17:45:39 UTC.

[Separately authorized full observation](../../../eng/staging-foundation/staging_stage1_successor.py#L316) follows issuance and disposition. It brackets 16 typed, complete, empty name-filtered lists with identity and TLS checks, including the corrected policy route. Allow at most 15 minutes from collection start. [Offline validation](../../../eng/staging-foundation/staging_stage1_successor.py#L374) binds the fresh evidence, source revision, exact five-file plan and [first manifest](../../../eng/staging-foundation/staging_stage1_successor.py#L395). All holds remain.

## 6. Four-object authority and independent verification

- [x] Accepted · Unchanged during review

Only a later [Administrator signature](../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#L95) can authorize a ClusterRole and ClusterRoleBinding each for staging-shared-deploy and staging-verification-observer. It must bind the validated digest and same UTC window. Namespace creation, later stages and application authority remain withheld.

The [read-only gate](../../../eng/staging-foundation/staging_stage1_successor.py#L418) must run before strict server dry-run and again immediately before create in one separately reviewed, authorized submission sequence. Stop without that integration or on errors, drift, collision, expiry or partial results. The [independent observer](../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#L128) checks target, credential, object identities, content, ownership and explicit permission results within the window. Bind the receipt to decision, plan, apply receipt and time.

## 7. Periphery

- [x] Accepted · Unchanged during review

* [Foundation guide](../../../eng/staging-foundation/README.md#L108) identifies the superseded collision checks.
* [Fixture coverage](../../../eng/staging-foundation/test_staging_stage1_successor.py#L171) illustrates the distinction between synthetic fences and public evidence.
* [Local refusal cases](../../../eng/staging-foundation/test_staging_stage1_successor.py#L294) check that insufficient evidence stops the process before any native client opens.
* [Decision checks](../../../eng/staging-foundation/test_staging_stage1_successor.py#L401) reject an invalid signature or a decision bound to a different packet.
* [Credential checks](../../../eng/staging-foundation/test_staging_stage1_successor.py#L443) cover incomplete custody records, certificate expiry, reused keys and additional earlier certificates.
