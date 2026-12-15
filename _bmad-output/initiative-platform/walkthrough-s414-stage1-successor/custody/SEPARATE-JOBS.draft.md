# Story 4.14 · Separate apply and observer jobs

**Administrator review · December 14, 2026 · Unsigned · Stage 1 held**

**Decision requested.** Review a design with two short-lived, separately administered execution environments. The same Administrator can supervise both under the [sole-operator model](../../../../eng/staging-foundation/CONTINUATION-PACKAGE.md#L151). Give the apply process no control over the observer’s execution, credentials, signing or retained evidence. Approval of this design would authorize no implementation or live operation.

## What the two jobs would receive

| Boundary | Apply | Independent observer |
|---|---|---|
| Execution | Dedicated isolated worker with a private workspace and its own service identity | Different isolated worker, service identity and private workspace. Start from an independently pinned verifier image. |
| Trigger | Administrator releases the reviewed, signed four-object decision to the approved submission path | Administrator or a protected verifier controller starts the reviewed observer within the same window. Apply cannot start, replace or configure it. |
| Native identity | The exact Administrator actor in the [decision template](../../../../eng/staging-foundation/stage1-successor-decision.template.json). Keep the signing key outside the worker. | Only the fresh observer credential, delivered directly to this worker. It receives no Administrator, shared, environment or application credential. |
| Public inputs | Signed decision, detached signature, packet and referenced public evidence, including the issuance receipt and exact manifest | Independently obtained copies of those same reviewed inputs, plus an immutable copy of the apply receipt |
| Output | One sanitized apply receipt and digest. The apply identity cannot replace the retained copy. | A separate readback bound to that receipt. Verifier signing and retention remain outside apply authority. |

**Proposed implementation.** Use two disposable VMs with separate identities, independent credential delivery and no shared writable disks, home directories, caches, credential agents or inherited handles. This is a design choice. No runner or VM has been provisioned. The [dummy-file rehearsal](lab/README.md#observer-custody-rehearsal) showed that owner-only directories can still share access under a common identity.

Keep issuance outside both jobs. The [issuer](../../../../eng/staging-foundation/staging_stage1_prep.py#L1179) moves the observer key into separate custody and writes the observer kubeconfig there. Verify the handoff and any retained copies. Do not mount the issuer’s workspace in either job. Keep observer delivery, verifier control and retained evidence independent of the cluster authority used for apply. The only job-to-job input is the public receipt accepted through protected storage. Treat its contents as data. It cannot select the verifier, target, signer, commands or credential location.

## Before requesting execution

1. **Establish job separation.** Review the two job definitions, service identities, runtime digests, credential delivery, trigger, signer trust and evidence retention. In a separately authorized rehearsal using those actual environments, send harmless markers through the intended delivery paths. Require each job to read its own marker, require observer access to both observer markers and require explicit cross-job denials. Missing files and failed controls leave separation unverified. Review job authority and retained copies independently of the marker test. Record only sanitized references and digests.
2. **Resolve prior custody.** Reconcile the [Administrator report](README.md#administrator-custody-report--december-14) and any further attempts. Require expiry or direct effective fencing of each of the four December 8 originals through the window. Keep the application identity unissued and unbound. The [host manifest checksum](host-manifest-operator-20261214T145954Z.json) provides no enforcement evidence.
3. **Keep issuance separate.** Obtain distinct approval for the [preflight and fresh issuance with authenticated readback](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#L21). Require absence of all three fixed CSR names. Retain the signed issuance decision, signature and public receipt for shared, environment and observer. Verify a fresh positive control wherever a prior credential is fenced. Bind the completed disposition to this receipt before target collection. Keep shared and environment credentials restricted until separately authorized.
4. **Bind the window.** Verify current signed external-etcd recovery and fenced restore through the window. Collect the [separately authorized full target](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#L60) last. Its lifetime is at most 15 minutes from collection start. Validate the seven [packet references](../../../../eng/staging-foundation/stage1-successor.template.json), exact five-file plan and four objects offline. Require the Administrator’s separate decision on the packet digest, exact operations and UTC window. Independently review and authorize the submission integration. Stop if either job cannot finish within the window.

## Proposed execution and receipt handoff

| Step | Evidence required to proceed |
|---|---|
| Apply preflight | Verify decision and packet before connecting. In the same execution sequence run the [successor check](../../../../eng/staging-foundation/staging_stage1_successor.py#L428) before strict server dry-run and again immediately before creating anything. Each check must confirm the same actor, target and all 16 typed, complete, empty collision lists. |
| Apply scope | Dry-run all four documents successfully first. Use the same exact bytes, target, field manager and order for create-only requests. Follow the [rendered file order](../../../../eng/staging-foundation/candidate.py#L695). The current renderer emits the ClusterRole and then the ClusterRoleBinding for `staging-shared-deploy`, followed by the same pair for `staging-verification-observer`. The decision template groups objects by kind for inventory only. Never reorder the signed manifest to match that list. No namespace or later-stage operations. |
| Receipt | Retain decision, packet, plan and manifest digests, exact window, check times, actor, target, operation outcomes and object observations. Identify each object by kind, name, UID and resource version. Include labels, rules or role reference and subjects, and field ownership. A receipt cannot itself grant authority. |
| Observer | Independently check the signature, time, target TLS leaf, SAN and `kube-system` UID. Match observer identity, certificate fingerprint and expiry against the fresh issuance. Compare all four live objects to both the receipt and exact manifest. Recheck target and actor after observation. |
| Verification | Collect [permission reviews](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#L128) as the observer. The shared namespace-create check is a permission review only. Bind the readback to decision, packet, plan, manifest, apply receipt digest, target, observation times and verifier identity. Preserve it independently for Administrator disposition. |

**Stop conditions.** Any collision, timeout, drift, malformed response, partial result or expiry stops the sequence. Preserve the observed state and report which operations completed or have unknown outcomes. Never rerun creates automatically. A missing or failed readback keeps later stages held. Recovery mutations require a separate forward-only decision.

## Integration blockers and acceptance checks

The [successor CLI](../../../../eng/staging-foundation/staging_stage1_successor.py#L625) includes read-only checks and offline validation. It has no submission or independent observer command. The [historical executor](../../../../eng/staging-foundation/staging_stage1_prep.py#L1036) uses its earlier authorization contract. Neither supplies the complete reviewed job pair.

**Explicit booleans are essential.** The [historical matrix](../../../../eng/staging-foundation/staging_stage1_prep.py#L999) has 257 reviews, including three positive controls and 254 expected denials. In an offline comparison with fabricated responses, omitting `status.allowed` on review four produced the same historical result as explicit `false`. The [fallback](../../../../eng/staging-foundation/staging_stage1_prep.py#L1024) masks the missing value. The proposed observer must reject an incomplete response.

| Offline acceptance case | Required result |
|---|---|
| All 257 distinct requested checks match, with explicit booleans and no evaluation error | Permission checks pass. Other evidence remains required. |
| Remove `allowed` from the fourth response while every other response matches | Refuse the readback. Never record a denial for this row. |
| Null, number, string, conflicting result, evaluation error, missing or duplicate review | Refuse the readback. |
| Wrong receipt digest, observer fingerprint, object UID, rule, ownership or target | Refuse the readback and retain a sanitized discrepancy. |
| Apply can access observer markers or change verifier inputs, execution, signer or retained results | Reject the design before credential delivery. |

## Offline implementation status

The [successor permission checker](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#offline-permission-review-validation) now checks the exact 257 request and response pairs without opening a native client. [Regression tests](../../../../eng/staging-foundation/test_staging_stage1_successor.py#L38) compare all historical request specifications against the new checker. A synthetic fourth status with no `allowed` field returned exit 2 with no result on stdout. The historical issuer and signed evidence remain unchanged.

The [offline observer receipt validator](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#offline-observer-receipt-validation) checks the Administrator decision and packet, both pre-submission results, exact manifest sequence, target, identities, object content, ownership, receipt chronology and underlying permission reviews. It requires two distinct pre-submission receipt digests. The [synthetic tests](../../../../eng/staging-foundation/test_staging_stage1_successor.py) use fixture signatures and fake target data. The validator checks reported observations only. It cannot authenticate either producer or demonstrate separation between the actual jobs.

Both execution environments and a trusted way to authenticate and retain their receipts remain open. The observer still needs to capture original request specifications and response statuses and bind the checked bytes to its own independently collected evidence. No job ran during this review.

**Next Administrator decision.** Review the [proposed signer roles and protected retention](RECEIPT-TRUST.draft.md#proposed-trust-assignments) together with the two intended execution environments. The design has no enrolled signers or live store. Authorize implementation or testing separately. No job deployment, credential use, signature or cluster operation is authorized here.
