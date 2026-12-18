---
title: "Story 4.14 · Archive authority substantiation for the Administrator"
story: "4.14"
created: "2026-12-18"
updated: "2026-12-18"
status: final
scope: offline-architecture-assessment-only
administratorDecision: null
verifierSignOff: null
liveTestsRun: 0
authorizationGranted: false
offlinePrototypeAuthorized: false
provisioningAuthorized: false
liveQualificationAuthorized: false
storageChangesAuthorized: false
signerEnrollmentAuthorized: false
credentialIssuanceAuthorized: false
liveAcceptance: false
stage1Released: false
namespaceCreationAuthorized: false
timesheetsDeploymentAuthorized: false
applicationDeploymentAuthority: withheld
sources:
  - staging-sequence.md
  - design-s414-independent-archive-authority.md
  - verifier-review-s414-independent-archive-authority.md
  - tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md
  - ../../walkthrough-s414-stage1-successor/custody/authority/principal-and-coverage-map.draft.json
  - ../../walkthrough-s414-stage1-successor/custody/authority/verifier-review-checklist.draft.json
  - ../../walkthrough-s414-stage1-successor/custody/provisioning/access-policy.draft.json
  - ../../walkthrough-s414-stage1-successor/custody/provisioning/store-plan.draft.json
  - ../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json
  - ../../walkthrough-s414-stage1-successor/custody/receipt-role-review-20261214.json
  - ../../walkthrough-s414-stage1-successor/custody/receipt-configuration-review-20261214.json
  - ../../walkthrough-s414-stage1-successor/custody/SEPARATE-JOBS.draft.md
  - ../../walkthrough-s414-stage1-successor/custody/audit/signed_audit.py
  - ../../walkthrough-s414-stage1-successor/custody/registry/signed_registry.py
  - ../../../../eng/staging-foundation/staging_stage1_prep.py
  - ../../../../eng/staging-foundation/staging_stage1_successor.py
  - ../../../../eng/staging-foundation/staging_stage1_receipt_trust.py
  - ../../../../eng/staging-foundation/test_staging_stage1_receipt_trust.py
  - ../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md
  - solution-design-s414-independent-archive-authority/solution-design-s414-independent-archive-authority.md
  - solution-design-s414-independent-archive-authority/adversarial-review-2026-12-18.md
  - solution-design-s414-independent-archive-authority/principal-and-coverage-map.v2.draft.json
  - solution-design-s414-independent-archive-authority/verifier-review-checklist.v2.draft.json
  - solution-design-s414-independent-archive-authority/implementation-spec-pack.draft.md
  - solution-design-s414-independent-archive-authority/timing-and-effort-model.draft.md
---

# Story 4.14 · Archive authority substantiation

**18 December 2026 · HOLD. Recommend closing the four-service AWS and Google Cloud proposal as infeasible on the evidence available.** The design can order changes made through participating services. It cannot establish that every privileged path must participate, or that a common recovery authority cannot change evidence and suppress the record. Either gap defeats the [commissioned design](design-s414-independent-archive-authority.md). No live qualification or prototype is recommended.

## Administrator decision pending

Decide the [two feasibility questions](solution-design-s414-independent-archive-authority/solution-design-s414-independent-archive-authority.md#open-administrator-decision-gates) together, before spending effort on the proposed services.

| Choice | Consequence |
| --- | --- |
| **Recommend DEC-01 B and DEC-02 D** | Reject this profile under the existing external-control and sole-operator independence requirements. Preserve the reusable proof and timing criteria below. Reopen only for a materially different enforcement design or new evidence covering both gaps. |
| Defer both decisions | Keep the profile on file without approving it. Require the missing authority and recovery evidence below before reconsideration. |
| Consider a narrower threat model | Trusting unguarded provider actions or limiting protection to one compromised credential changes the acceptance criteria. That needs explicit replanning. It cannot pass the current review. No such change is proposed here. |

**Suggested record, unsigned and unadopted.** “I retain the existing change-history, independence and 900-second requirements. I decline the proposed four-service profile on the current evidence. Keep Story 4.14 in progress and every operational gate closed.”

Only the Administrator can make that decision. Keep signing choices (DEC-03), apply identity and decision-key separation (DEC-04), any clock change (DEC-05), provider replacement and cost ceiling (DEC-06) open. No fallback to Scaleway `fr-par`. Its [audit and cutoff blockers](staging-sequence.md#story-414-archive-qualification) stand. No outside operator, contributor or contact is required for this decision.

## What the repository establishes

The [December 18 package](verifier-review-s414-independent-archive-authority.md) governs. Its [18-role map](../../walkthrough-s414-stage1-successor/custody/authority/principal-and-coverage-map.draft.json) fixes logical identities and intent. The [configuration review](../../walkthrough-s414-stage1-successor/custody/receipt-configuration-review-20261214.json) leaves all 11 unresolved entries null. The [store plan](../../walkthrough-s414-stage1-successor/custody/provisioning/store-plan.draft.json) lacks resource IDs, endpoint, effective permission evidence and policy pins. All nine public references in the [verification plan](../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json) are null. **No effective grant, denial, enrollment or independent recovery boundary can be attested from those records.**

The [adversarial review](solution-design-s414-independent-archive-authority/adversarial-review-2026-12-18.md) and [v2 proposal](solution-design-s414-independent-archive-authority/principal-and-coverage-map.v2.draft.json) are advisory. The latter preserves all 18 names but changes 12 operation lists, adds signing namespaces for both archive readers and adds 16 entries, including a fence-signer template. A project-number placeholder and a template cannot identify deployed principals. The [v2 checklist](solution-design-s414-independent-archive-authority/verifier-review-checklist.v2.draft.json) confers no authority. The four pinned inputs remain unchanged.

### Principal reconciliation

Apply default deny to the [logical policy](../../walkthrough-s414-stage1-successor/custody/provisioning/access-policy.draft.json). Each row describes the maximum intended capability within the archive review. Every effective binding remains unverified. Keep native Kubernetes identities, workload identities, policy approval and signing separate in the evidence.

| Pinned principal | Proposed boundary and evidence needed |
| --- | --- |
| `s414-policy-administrator` | Offline policy digest and trust-root approval. Pin an independent public key and rotation record. No direct object access, execution, custody administration or shared decision key. |
| `s414-archive-evidence-source` | Sign ordered effects and cutoffs, submit to custody and read acknowledgements. No custody keys, retention, routing or verification authority. Identify the native writer separately. |
| `s414-archive-intake` | Registered single-part conditional create only. Match exact run, class, key, digest and `If-None-Match: *`. No client retention settings, replacement or deletion. |
| `s414-archive-witness-reader` | Exact committed version and retention reads for inputs, apply, observer and validation only. |
| `s414-archive-seal-reader` | Same read operations for inventory, audit and both witness files only. Neither reader may mutate evidence or implicitly sign. |
| `s414-audit-custody-authority` | Persist proof and acknowledge durable delivery and disposition in the separate audit domain. No archive writes or source signing. Prove independent off-host recovery. |
| `s414-audit-version-reader` | Independent generation-specific metadata and media reads and signed readback. Separate key and runtime from the writer. |
| `s414-independent-verifier` | Issue challenges, verify joins, controls and time, sign read-only findings. No policy changes, apply, object writes or authority to grant access. |
| `s414-protected-run-registry` | Pin scope, heads and intents, serialize one disposition and latch HOLD. Independently retain high-water marks outside its restore authority. |
| `s414-stage1-apply-job` | Submit apply evidence through intake only. The [successor](../../../../eng/staging-foundation/staging_stage1_successor.py#L405) requires the native Administrator actor. The job name proves no separate credential or isolation. |
| `hexalith-staging-observer-20261212` | Expected observer subject in [prep](../../../../eng/staging-foundation/staging_stage1_prep.py#L43). Require fresh authenticated binding and separate custody. Read four objects and 257 reviews, submit evidence only. |
| `s414-stage1-apply-signer` | Sign only the apply statement under `hexalith-s414-stage1-apply-evidence-v1`. |
| `s414-stage1-observer-signer` | Sign only the observer statement under `hexalith-s414-stage1-observer-evidence-v1`. |
| `s414-stage1-retention-witness` | Sign only the retention statement under `hexalith-s414-stage1-retention-evidence-v1`. |
| `hexalith-admin-jpiquot-20261206` | Expected cluster actor. Zero archive and custody rights. Resolve how its use by apply preserves independent observer, trigger and key controls before relying on separation. |
| `s414-attempt-store-writer` | Exclude the attempt store and all inherited access from its writer. |
| `scaleway:iam:app/hexalith-staging-recovery` | Exclude the recovery store and all archive and custody rights. Preserve the native name outside restricted v1 identifier fields. |
| `s414-archive-bootstrap-provisioner` | Separate setup scope only. Independently verify removal of grants, sessions, delegation and recovery access before registration. No setup authorized. |

The [three confirmed namespaces](../../walkthrough-s414-stage1-successor/custody/receipt-role-review-20261214.json) match the [v1 validator](../../../../eng/staging-foundation/staging_stage1_receipt_trust.py#L15). It checks distinct canonical Ed25519 keys and job pins. Its positive-duration check alone cannot establish 30 days. The [job design](../../walkthrough-s414-stage1-successor/custody/SEPARATE-JOBS.draft.md) requires protected apply-bundle delivery to the observer. The map lacks explicit grants for that delivery, recorder capture, native storage access, direct readback, version listing and per-authority fence signing. Do not silently widen it.

### Effective policy evidence by effect path

For each resource bind provider, organization, account or project, owner, region, endpoint and TLS identity, canonical path, version and encryption key. Bind issuer, immutable subject, audience, session and delegation chain, public key fingerprint, namespace, validity and revocation head. Pair each workload with its source revision and hashes of definition, runtime, trigger and approved inputs. Map opaque IDs bijectively to v1-safe aliases outside the receipt. Obtain trusted pins independently of submitted bytes.

For each actor and operation reconcile inherited and direct policies, resource policies, key grants, role trust, session restrictions and endpoint controls against exact policy bytes and digests. Follow every authority able to change a denial, replace a job, reset an identity or restore a key. Require an authenticated independent readback and positive control. A missing edge, a shared override or unverifiable enforcement keeps the path open.

| Path | Proposed enforcement and decisive missing proof |
| --- | --- |
| EP-01 · Objects | Private archive in the proposed AWS member account, `eu-west-3`. Only `s414-archive-backend-engine` would translate approved operations into conditional PUT, version GET and retention GET under disjoint `s414/stage1/qualification/` and `s414/stage1/runs/` keys. Require separate `s414-protected-client-recorder`, `s414-archive-direct-readback-reader` and metadata-only `s414-archive-version-inventory-reader` captures. No native bindings or independent captures on file. |
| EP-02 · Configuration | Deny direct policy, public access, retention, versioning, encryption, replication and lifecycle edits. Each authorized change and reversal advances the signed generation with actor, delegation and old/new hashes. No proof that native editors obey this boundary. |
| EP-03 · Host, backend and emergency | Cover database superusers, host and volume administrators, backups, restore, alternate endpoints, key grants, disablement, destruction, provider support and account closure. Require enforced denial or a gate at each actual effect. Service database locks cannot establish that coverage. |
| EP-04 · IAM and bootstrap | Prove absence of cross-role assumption, shared federation, surviving tokens and bootstrap control across archive, both key systems, custody, hosts and registry. Pre/post snapshots cannot detect a change followed by reversal. |
| EP-05 · Jobs and registry | Fence policy, trigger editors, issuers, revocation, time, verifier and registry restore. Compare recovery against independent anchors for runs, intents, heads, rounds, dispositions and refusals. No authenticated job, key or rollback evidence. |
| EP-06 · Delivery | Proposed Google custody in a separate organization in `europe-west9`, private `s414/audit/` prefix, separate key project and storage service agent. Require create-only locked generations, independent reads and fenced publishing, epoch, DNS, routing, destination, billing and recovery changes. No proof of these controls or equivalent COMPLIANCE protection. |

The [policy sketches](solution-design-s414-independent-archive-authority/implementation-spec-pack.draft.md) contain example resources. Require proof of refusal for **each** missing or wrong write condition independently. The grouped write-condition sketch supplies no such results. Prove the custody floor even if the writer omits retention metadata. A later reader refusal detects failure after the write. It cannot supply missing protection. Prove both keys remain usable through the last retention deadline and any incident hold.

One human owns Platform and makes Administrator decisions. Treat control of both root accounts, reset channels, registrar, billing, spare authenticators and backups as questions for the recovery graph. Sole operation alone establishes neither shared credentials nor independent control. If one effective authority can both alter evidence and suppress its history, refuse the profile.

## Cross-authority fence contract

**Proposed rule for review.** Every path must be demonstrably denied for the entire interval, or participate at the point where its effect becomes possible. Include the authority able to lift a denial. If the roster is incomplete, refuse registration. A proxy, short lease or post-run comparison cannot supply a missing participant.

1. **Reserve and bind.** The registry anchors a unique run, roster, initial partition heads, generations, epochs and trust pins outside its restore domain before observation. Bind the actual target and attempt, window, plan, manifest, packet, decision, policy and map digests before use. Pin each derived inventory when available. Keep additional proof outside the four v1 closing objects.
2. **Reconcile requests.** For each create, version GET and retention GET, require exactly one pre-acknowledged registry intent, one terminal source row and one independent protected client capture. Join distinct unique protected and transaction IDs to run, phase, slot, authenticated caller, delegation, request and response hashes, resource, exact native version, outcome, SHA-256, full bytes, policy generation and inventory. Record native child calls and refusals separately. Hold any dispatch with unknown outcome, orphaned version or inconsistent capture. Recover only the exact stored result. Never repeat the effect.
3. **Close twice.** Retain the signed apply bundle before observer collection. Reproduce observer readback validation and derive primary files independently. Close primary admission, drain every admitted operation and verify all primary ranges and custody readbacks before audit, inventory or witnessing. Deposit audit then inventory, sign and deposit witness statement and detached signature. Match all four against externally pinned `sealedVersions`, complete v1 validation and recheck signers. Close all archive admission permanently for the run, drain and reconcile final ranges before disposition.
4. **Freeze controls.** Registry starts one durable round with a fresh verifier nonce. Each participant serializes admission and mutation against the same persistent barrier, blocks new changes, drains queued and in-flight work, compares the approved generation and freezes its head. Sign only after durability. Bind participant, scope, roster digest, round, nonce, epoch, partition, head, generation, increasing fence number, acquisition bounds and expiry. Reject a conflicting run or round. Restart restores barriers before enabling writers.
5. **Commit once.** Close control ranges through every frozen head. Registry verifies the exact participant vector, raw signed proofs, reader results, verifier attestation, signer status and deadline under its own barrier. The commit references all tokens, proving acquisition preceded commit. Persist a unique `COMMITTED_PENDING_ACK` record with both proof digests, original v1 audit and inventory hashes, four versions, custody references and vector digest. This grants no authority.
6. **Acknowledge and release.** Custody stores the commitment and its signed acknowledgement as distinct locked versions. Bind the exact commitment, vector, round, destination and durability evidence. The audit reader signs exact readbacks of both. The verifier checks them and returns a fresh signed result. Registry verifies original envelopes and serializes the final check against invalidation. Keep the result pending until durable acknowledgement and registry completion are both bounded before the deadline. Preserve a signed terminal certificate independently. Release only against the authenticated terminal result for this run, round and vector. Late or uncertain completion cannot yield a positive release.

For **each** phase and control closure challenge every pinned source and partition with a fresh nonce. Recompute the ordered digest, count and contiguous start/end sequences and hash heads from the previous accepted boundary. Verify scope, generation, epoch, watermark through the upper cutoff, delivery time and custody signature over the same range and retained version. Quiet intervals require fresh signed zero counts with unchanged position and head. Check the range and acknowledgement independently. Missing or extra partitions, reset, replay, delay, conflict or redirection force HOLD.

Both custody and registry must fence their own **control** changes while allowing only pinned proof appends, readbacks and decision records. These writes cannot advance the frozen control head. Keep revocation and emergency invalidation available through a serialized refusal path. Invalidate affected runs durably before any exceptional change and block new admissions. A revocation racing acknowledgement must either invalidate first or be demonstrably ordered after completion. If that ordering cannot be enforced, HOLD.

| Fault | Mandatory outcome |
| --- | --- |
| Partial prepare, lost token or stale round | No commit. Record terminal HOLD against the full roster and digest of prepared participants. Persist cancellation even for late prepares. Release frozen participants only on matching signed refusal. |
| Partition, restart, lost release or registry loss | Keep the barrier. Recover the exact signed result by lookup against independent high-water marks. Expiry ends eligibility. Silence, timeout and missing records never prove safe release. |
| Privileged change after commit but before checked acknowledgement | Block the change or invalidate first. Keep the single commitment for incident review. A later quiet range cannot clear a contradiction. |
| Lost disposition acknowledgement or uncertain durability | Terminal HOLD. Read the original disposition for investigation only. No replacement commit or retroactive success. |

This stricter release rule needs reconciliation with EP-05's deadline wording and the draft's clock-only recovery option. The [SQLite fixture](../../walkthrough-s414-stage1-successor/custody/registry/signed_registry.py#L39) permits changes at expiry and [writes the acknowledgement marker](../../walkthrough-s414-stage1-successor/custody/registry/signed_registry.py#L202) before the final clock check. It cannot certify this protocol. Safe recovery after permanent registry loss remains unresolved. A bounded check covering multiple runs, rounds, registry and custody as participants, message faults and revocation races remains outstanding.

## Measuring the decision clock

**Unmeasured.** Keep the commissioned allocation. The [timing draft](solution-design-s414-independent-archive-authority/timing-and-effort-model.draft.md) explores other allocations. No extension, parallelism assumption or change to freshness is approved.

| End of segment | Planned seconds | Cumulative seconds |
| --- | ---: | ---: |
| Target collection, exact human review, signing, transfers and registry binding | 120 | 120 |
| Apply checks and operations, early deposit, observer collection, 257 reviews and readback validation | 240 | 360 |
| Primary readbacks, joins, drain, challenged closure and durable custody proof | 145 | 505 |
| Witness, four closing readbacks, v1 validation and final request closure | 145 | 650 |
| Slowest control fence, verification, commit, independent acknowledgement, readbacks and durable registry check | 100 | 750 |

The remaining **150 seconds** cover variation and uncertainty. Record the full critical path, including waits and failed attempts. Do not sum overlapping spans or subtract operator time.

- **Start.** Capture the earliest bound of entry to [observe_target](../../../../eng/staging-foundation/staging_stage1_successor.py#L316), before local checks and native reads. Bracket it with the protected registry clock. If using an earlier reservation stamp, take the earlier bound. Never start at observation completion, approval, a cutoff, retry or recovery.
- **Clock evidence.** Record clock ID, boot ID, suspend-aware monotonic ticks, authenticated independent UTC samples before and after each segment, offset interval, round-trip delay, resolution and drift allowance. Derive outward-rounded UTC lower and upper bounds. Retain raw precision. Reject clock replacement, rewind, missing samples, inconsistent sources or unbounded error.
- **Deadline.** Set `D = min(previous D, start.lower + 900 s, all expiry.lower)`. Include target and collision freshness, earliest issued certificate expiry minus the successor's one-second margin, prior custody and fencing, decision window, recovery, policy, signers and status, all credentials, challenges, sources, proof references and fence tokens. Clamp each wait to remaining time after required downstream work. Stop if no positive budget remains.
- **Finish.** Record post-durability times, including independent acknowledgement, verified readbacks and final registry check. Use the latest upper bound as `finish.upper`. Check monotonic elapsed against UTC bounds. Report `elapsedUpper = finish.upper − start.lower` and `margin = D − finish.upper`. Require positive margin and valid overlap. With 800 seconds to earlier expiry, an observed finish interval of 798–801 seconds fails by one second. Exactly 900 seconds also fails.
- **Receipt.** For any later separately authorized measurement, pin build, run, inventory digest, counts, bytes, largest object, participants, partitions, concurrency, clock evidence, injected delays, per-operation and per-segment bounds, expiry sources, result and refusal reason. Retain every trial including timeouts. Report worst elapsed upper bound and minimum margin for normal delivery, delayed final partition, delayed custody and exact lost-response recovery. Include restart and failover refusal trials. Manual recovery cannot restart this run. An observed maximum alone gives no guaranteed service bound.

The [fixture](../../../../eng/staging-foundation/test_staging_stage1_receipt_trust.py#L117) yielded **43 primary files and four closing files** in this review, totaling 659,803 and 23,332 bytes respectively. That gives 129 primary and 12 closing logical operations before native validation, independent listings, audit writes, anchors and control work. Recalculate with [evidence_files](../../../../eng/staging-foundation/staging_stage1_receipt_trust.py#L138) for every proposed scope. Rehearse at least the reference load and the approved maximum, including actual human review time. Neither small markers nor unit-test runtime can qualify this budget.

## Eight-area assessment

These are architecture findings against the [pinned checklist](../../walkthrough-s414-stage1-successor/custody/authority/verifier-review-checklist.draft.json). All eight verifier outcomes, the six live evidence references and sign-off remain null.

| Area | Finding | Evidence needed to reconsider |
| --- | --- | --- |
| VR-01 · Change history | **Blocked.** Six paths mapped. An owner action followed by reversal can escape a cooperating journal. | Recursive authority inventory, enforced denials or independent effect records and fences including provider and recovery paths. |
| VR-02 · Delivery | **Blocked.** Local ordering and signed quiet fixtures only. | Separate-authority traces of both closures, complete control overlap, failed prepares, restarts, invalidation and durable acknowledgement under delay. |
| VR-03 · Actor and version | **Blocked.** [Synthetic joins](../../walkthrough-s414-stage1-successor/custody/audit/signed_audit.py#L217) lack an independent intent stream and native proof. | Three-way captures for every operation, complete version inventory and repeat conflict with unchanged bytes and retention. |
| VR-04 · Independent retention | **Blocked.** No proof of key separation or either locked domain. | Independent exact-version reads of all primary and closing files, signed ranges, acknowledgements, correlation and disposition. Require encryption, byte and digest equality and COMPLIANCE through at least `writtenAt.upper + 2,592,000 s` per actual write, including late proof, using retain-until lower bounds. Honor any longer floor. |
| VR-05 · Sole operator | **Blocked.** Distinct labels and signer conventions only. | Authenticated issuer and subject manifest, job and service pins, distinct public keys, recovery graph, cross-job denials and verified bootstrap termination. |
| VR-06 · Timing | **Unmeasured.** Workload counted, no protected end-to-end trace. | Signed timing receipts and defensible drain and acknowledgement bounds at approved size with positive margin under delay and recovery. |
| VR-07 · Qualification | **Unexecuted.** All 17 exact pairs and four extra controls preserved. | Separately signed public-marker scope, working positive controls, effective denials and independent conflict, fence, emergency and bootstrap results. |
| VR-08 · Stage 1 | **HOLD preserved.** Archive review releases nothing. | Separate [successor prerequisites](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#prerequisites-for-a-new-packet), exact-byte decision and independent observer evidence. |

For VR-07 retain the exact [17 actor-operation pairs](../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json) in order. Require explicit outcomes against the correct target. Missing resources, timeouts, wrong routes and generic errors are inconclusive. Any unexpected permission stops the run. For an otherwise authorized repeat, use a fresh intent for the same conditional write. Require a native precondition conflict and independently compare every version-list page under paused admission before and after. Require one unchanged original, no second version or delete marker. The 44 additional draft cases cannot substitute for these checks.

For VR-08 account for December 8, 12, 13 and later credentials, expiry or effective fencing and private custody. Require absence of all three fixed CSRs, separate authorization for fresh shared, environment and observer issuance with authenticated readback, separate observer custody, current signed external-etcd recovery and fenced restore. Repeat the corrected 16 collision checks before dry-run and create. Require a separate exact-byte Administrator decision for both ClusterRoles and both ClusterRoleBindings in `00-access-cluster.yaml` and independent readback. Keep the application identity unissued and unbound. Namespace creation, Timesheets and downstream gates stay held.

## Reproducing the offline review

On 2026-12-18 at repository revision `e2985c46a27cc9c29fafb3fbb0ae0c231295202c` with local design drafts, all **95** tests passed with zero skips. Counts were 9 authority, 30 audit, 40 registry, 6 provisioning and 10 v1 receipt tests. The earlier 37 registry results describe a prior run. The checker reports digests. Compare all four independently with the [published pins](verifier-review-s414-independent-archive-authority.md#pinned-offline-artifacts).

```bash
set -e
c=_bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody
sha256sum --check <<PINS
56d9717241695b2d248626d6e48c7aa08c9625680d7861c709e3261d4609d375  $c/authority/principal-and-coverage-map.draft.json
2419b7e36c397a41425388f3be5d4c10e0f71373a13553bab7310afebde40e97  $c/authority/verifier-review-checklist.draft.json
9cac451954b76a8a53f685c97297d106c7aa707911b8d4be74cc28ea070c684b  $c/provisioning/verification.draft.json
b56a17774c62ee35ac50e70229faf1e7de56896cdb87c6850cb1ebc1fe0d15b5  $c/receipt-role-review-20261214.json
PINS
run-with-temp python3 -B "$c/authority/check_authority_package.py"
for suite in authority audit registry provisioning; do
  run-with-temp python3 -B -m unittest discover -s "$c/$suite"
done
run-with-temp python3 -B -m unittest discover -s eng/staging-foundation -p test_staging_stage1_receipt_trust.py
run-with-temp python3 -B - <<'SIZE'
import sys
sys.path.insert(0, "eng/staging-foundation")
from test_staging_stage1_receipt_trust import ReceiptTrustTests

case = ReceiptTrustTests()
try:
    case.setUp()
    case.validate()
    for rows in (case.inventory["objects"], case.record["sealedVersions"]):
        print(len(rows), sum(row["bytes"] for row in rows.values()))
finally:
    case.doCleanups()
SIZE
```

These checks use synthetic local evidence. No live tests, operational keys, service calls or changes to the pinned inputs were needed.
