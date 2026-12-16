---
title: "Story 4.14 · Alternative audit evidence"
template: solution-design
status: final
created: "2026-12-16"
updated: "2026-12-16"
sources:
  - staging-sequence.md
  - "Scaleway Cloud Support reply to ticket #1646762, supplied by the requester"
  - tickets/tickets.toml
  - tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md
  - ../../walkthrough-s414-stage1-successor/walkthrough-s414-stage1-successor-log.md
  - ../../walkthrough-s414-stage1-successor/custody/AUDIT-FEASIBILITY-20261215.md
  - ../../walkthrough-s414-stage1-successor/custody/audit/README.md
  - ../../walkthrough-s414-stage1-successor/custody/registry/README.md
  - ../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json
  - ../../../../eng/staging-foundation/STAGE-1-RECEIPT-TRUST.md
  - ../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md
---

# Story 4.14 · Alternative audit evidence

## Executive summary

Use an independent authority at the point where archive requests and privileged changes take effect. It must commit those events to an authoritative history and issue signed coverage proofs through verifier-chosen cutoffs. The verifier checks delivery against that history, including a signed zero-event interval. A protected disposition must be ordered with effective policy changes so that a change between the final check and the decision makes the decision fail.

This is a proposed proof design for Administrator review. Scaleway `fr-par` remains the confirmed archive proposal under HOLD. Its current evidence cannot supply the required independent change history or cutoff proofs. If the confirmed archive cannot meet the contract, a replacement archive would require a separate design decision. Provisioning, live qualification and Stage 1 remain **HOLD**. [Architecture handoff](staging-sequence.md#architecture-handoff-to-winston) · [Confirmed archive design](../../walkthrough-s414-stage1-successor/custody/receipt-configuration-review-20261214.json)

## Problem and constraints

The supplied Scaleway support reply for ticket #1646762 identifies Audit Trail as the intended source and independent collector and confirms that it is incompatible with Object Storage in `fr-par`. The reply confirms a unique Cockpit `txid` for each API request and states that Object Storage requests use API-key and IAM authentication. The one-to-one mapping from `txid` to a protected request or response identifier and its binding to the authenticated actor and immutable version remain unverified. Complete privileged change history and authenticated delivery through a cutoff, including quiet intervals, still require an independent source. [Scaleway ticket #1646762](https://console.scaleway.com/support/tickets/1646762) · [December 16 staging record](staging-sequence.md#story-414-archive-qualification) · [Audit Trail integration](https://www.scaleway.com/en/docs/audit-trail/reference-content/resource-integration-with-adt/)

Support recommends Object Lock to protect stored objects and adjusting user or group IAM permissions to restrict changes to delivery. Those controls inform the later qualification plan. The verifier still needs effective coverage of owner and recovery paths, independent audit custody, and exact-version readback of COMPLIANCE retention for the archive and the separately held audit proof. [Object Lock](https://www.scaleway.com/en/docs/object-storage/data-protection/object-lock/) · [S3 and IAM permission mapping](https://www.scaleway.com/en/docs/object-storage/access-control/s3-iam-permissions-equivalence/#objectstoragereadonly)

The verifier needs all four proofs for one exact run.

| Requirement | Evidence the verifier must establish |
| --- | --- |
| Complete privileged change history | Cover every effective owner, delegated, recovery and emergency change to bucket policy, IAM, Object Lock and retention defaults, versioning, encryption and audit routing. Include reversals, interruptions, redirections and changes to the people and systems that control the proof. |
| Complete request and control delivery | Authenticate source coverage and complete delivery through each cutoff, including quiet intervals. Detect gaps, epoch resets, outages and delayed events. Close primary collection before audit deposit and witnessing. Close final object reconciliation before disposition and cover controls through that decision. |
| Exact actor, bytes and version | For every conditional creation, exact-version read and retention read, join the authoritative transaction ID one-to-one with a protected request or response identifier. Independently bind authenticated principals and the immutable version. Match protected write and readback bytes, digest and length for the exact run, target, inventory and policy. |
| Independent retention | Independently read the expected archive versions, including the inventory, audit record, witness statement and detached signature. Verify encrypted storage and COMPLIANCE retention for each version and the separately held audit proof for at least 2,592,000 seconds from its own actual write. |

The window starts at target observation start. Preparation may establish trusted anchors before observation. Every timed step after observation starts, through durable disposition, shares the 15-minute ceiling and any earlier expiry. [Feasibility deadline](../../walkthrough-s414-stage1-successor/custody/AUDIT-FEASIBILITY-20261215.md#decision-deadline) · [Receipt trust contract](../../../../eng/staging-foundation/STAGE-1-RECEIPT-TRUST.md)

## Options considered

| Option | Value | Evidence limit |
| --- | --- | --- |
| Keep Cockpit and independent retention while the gate is held | Preserves useful request records and protected archive versions. | A daily Audit Trail export misses the window, Cockpit forwarding can stop, and the available records lack independently verifiable completeness. |
| Place a protected registry in front of writers and readers | Gives operation intent, acknowledgement, exact-object reconciliation and replay control. | The prototype emitted identical rows for a clean run and an omitted owner change followed by reversal. A write receipt proves the row it covers. |
| Require effect-time recording and authenticated closure | Makes authoritative event history, delivery and guarded disposition testable. Works with a qualified native source or an archive whose actual effect plane enforces the contract. | Requires a demonstrated authority for every path, including storage and evidence recovery, and finite end-to-end bounds. No reviewed provider satisfies the full contract on the available evidence. |

[Feasibility comparison](../../walkthrough-s414-stage1-successor/custody/AUDIT-FEASIBILITY-20261215.md#alternatives-under-the-same-test) · [Registry experiment](../../walkthrough-s414-stage1-successor/custody/registry/README.md) · [Audit Trail exports](https://www.scaleway.com/en/docs/audit-trail/concepts/) · [Cockpit export controls](https://www.scaleway.com/en/docs/cockpit/how-to/manage-data-exports/)

## Proposed solution

Use a **single ordered authority for the dedicated evidence scope** as the reference model. At the actual request and policy enforcement boundary, the authority must durably record request admission and the terminal outcome. For successful operations, the authoritative effect and its event must become visible together. A control transaction commits the new effective state, the before/after digests and a strictly increasing generation together. Its record binds the authenticated actor and delegation path, exact target, effect, outcome and authoritative time. Request records bind the effective policy generation used. A reversal advances the generation again. A failed, denied or interrupted attempt still needs an authoritative outcome. Journal unavailability fences normal effects. Any exceptional path that can act separately needs its own qualified source and final disposition guard.

An archive supplying native, independent evidence can implement the same contract with multiple streams. The verifier then needs every relevant partition, source and epoch, including independent sources for paths outside the archive. An intake proxy or a worker-side collector can contribute independent observations. Effective control of the storage, IAM, job, signer, registry and evidence systems defines the coverage boundary.

Before registration, the off-cluster policy Administrator approves a coverage map. Each row names the exact resource, effect path, principal and impersonation/recovery chain, enforcement point, independent source identity and scope, and final guard. Each path must be technically unavailable under the pinned policy or covered at the point of effect. Protect the map, trust roots, initial configuration generation and source heads independently. Validate any disabled path against effective enforcement and include the authority that can re-enable it.

## Operational and security posture

| Boundary | Control authority and evidence |
| --- | --- |
| Archive and cloud account | Map organization and project owners, delegated IAM, bucket administrators, credential and key lifecycles, key recovery, support/provider overrides, account recovery and emergency access. Cover effective access, bucket policy, Object Lock and retention defaults, versioning, encryption and key use, lifecycle and audit routing. End temporary provisioner access before qualification. The routine Administrator has an explicit policy-edit denial. Privileged intervention during a run invalidates it. |
| Off-cluster policy and jobs | The separately authenticated policy Administrator approves exact policy bytes. A separate job-control authority manages source, runtime, definitions, triggers, inputs and credential release. Pin these for apply and observer independently. Cover editor and runner administrators, credential issuers, impersonation, recovery and emergency access. Apply and observer have distinct identities and custody. Neither can control the other's job or signer. |
| Signers and registry | Separate apply, observer and retention-witness roles sign original bytes with distinct OpenSSH Ed25519 keys and pinned role namespaces. The decision key is separate. Cover enrollment, revocation, key recovery and signer replacement. Registry controllers manage run uniqueness and transitions. Cover registry policy, writers, root access, restore, rollback and status or trust-root changes. Independently pin registry and policy digests outside the supplied bundle. |
| Intake, archive readers and witness | Intake alone conditionally writes approved run keys. The primary witness reader and final seal reader use separate identities for exact-version and retention readback. The retention witness signs the verified primary inventory and audit reference. The collector reads protected evidence. Workers and signers have no direct archive access. |
| Independent source and audit custody | An independently controlled source records actual effects. A distinct audit custodian controls the destination, custody keys, write acknowledgements and retained proof. Cover source signing, stream membership, endpoints, routing, outage and failover controls, destination administration, keys and recovery. Archive owners, routine administrators, workers and archive recovery principals lack audit custody. Any power they retain to redirect or interrupt delivery must be independently observable and invalidate the affected run. Shared recovery or root access that can suppress both sides without detection forces HOLD. |

The same human may hold separately authenticated duties only if effective controls support their separation. Retain sanitized public references, identifiers and hashes. Keep credentials, keys, kubeconfigs and private originals in restricted custody. The dedicated project and private bucket require TLS, encryption, immutable versioning and COMPLIANCE defaults, with expiry rules absent and the attempt and recovery stores excluded. [Access policy draft](../../walkthrough-s414-stage1-successor/custody/provisioning/access-policy.draft.json) · [Store plan](../../walkthrough-s414-stage1-successor/custody/provisioning/store-plan.draft.json) · [Independent verifier boundary](../../../../eng/staging-foundation/CONTINUATION-PACKAGE.md#sole-operator-custody-and-acceptance)

## Integration and data flows

### Prove each cutoff

1. **Register and anchor.** Before the first in-scope action, reserve a unique run and record trusted starting stream heads and effective policy generation. Pin the source roster, scope, time source and uncertainty, approved policy, storage resource and endpoint, signer identities and validity, and job identities and definitions. Record observation start at the target. Bind the resulting exact observation digest, target UID, TLS identity, source revision, packet, plan, manifests, signed decision and UTC window in the protected run before the corresponding authorized operations. Derive and pin the expected inventory as its approved inputs and protected outputs become available. Every addition must extend the same run and preserve earlier pins.
2. **Close at the source.** The verifier requests a fresh, nonce-bound barrier for each checkpoint. The source fences archive request admission for the phase being closed and settles all attempts through the boundary. Control monitoring continues across phase boundaries. The source signs the run, scope, authority, stream and partition IDs, epoch, interval and bound, prior and terminal sequence/head, count, ordered-record digest, effective control generation and source closure time. A UTC cutoff needs a source watermark proving that all effective events through that time, including clock uncertainty, are sequenced. Resolve every admitted request through the cutoff, including in-flight attempts. An ordered barrier covers positions after the previous barrier through the current barrier. Authenticate its relationship to the required time. Failed drains and ambiguous clock boundaries fail closure.
3. **Prove delivery.** The verifier checks signatures, scope, nonce, membership and epoch against independently pinned roots. It recomputes each ordered digest from the received records, checks sequence and head continuity from the trusted anchor across both phases, and reconciles every source and partition with the independently controlled destination's durable acknowledgement of that exact range and digest. Record and verify trusted source, receipt and custody times against the delivery bound. A quiet source must return a fresh closure with zero events and the same event head, backed by the same admission/drain guarantee and custody acknowledgement. An empty query, heartbeat or signed export digest alone cannot establish closure.
4. **Join each object operation.** Record an acknowledged intent before invoking the operation, and its committed outcome before permitting the next index. Match the authority's transaction to separately captured intake or reader evidence via a documented and qualified one-to-one identifier. Bind operation, run, policy, resource and key, invoking and authenticated storage principals, result and exact requested/returned version. Require conditional creation with `If-None-Match: *`, a nonempty immutable version and its protected actual write time. Require exact-version reads and retention reads for that version. Verify SHA-256, full byte count, encryption, COMPLIANCE mode and retain-until against the write time. Time and path alone are ambiguous. Refuse unexplained activity, duplicate identities, extra versions, stale readbacks and all unresolved outcomes. Expected conflicts and denials belong to a separate registered qualification run.

### Order the primary and final phases

| Phase | Gate for the next step |
| --- | --- |
| Primary | Retain the signed apply bundle before observer collection begins. Retain the independent observer statement, detached signature, readback and all 257 permission reviews. Reproduce the receipt validation and derive the mandatory primary objects from the approved inputs. Reconcile conditional creation, exact-version read and retention read for each. Close the request, reader and control intervals and retain the primary proof before depositing the inventory and audit record or allowing witness signing. |
| Witness and final objects | Protect the primary correlation digest and exact audit reference in the external registry. Deposit the audit record and inventory only after primary closure. The witness verifies the primary proof and signs a statement binding the exact inventory digest, readback time and audit reference. Deposit the statement and detached signature. The separate seal reader reconciles the exact versions of all four closing objects. Recheck all signer statuses after witnessing and retain the status deadline. Fence further archive requests, drain in-flight work, and close final request and reader delivery. |
| Disposition | Check both phase digests, the original v1 audit and inventory hashes, the four exact versions in the external `sealedVersions` map and custody of the audit proof. For protected source records, closures and correlation proof, verify exact immutable versions, write times, encryption and COMPLIANCE retention in the separate destination. Bind these and the final control proof to a single guarded, protected disposition outside the four archived objects. Recheck trusted time and all expiries at the commit point. |

The disposition must share a serialization boundary with all control effects, including emergency paths. In the reference model, a single protected transaction checks the expected control heads and generations, seals the control interval through the disposition position, and durably appends the disposition in independent audit custody. The protected commit binds the final head and disposition together. The verifier prepares evidence bytes and checks signatures before the transaction. The transaction refuses if any control event has advanced the verified head, an effect is unresolved, or a deadline has passed. An independent verifier needs a trustworthy commit acknowledgement within the deadline to return a positive result. Later recovery may establish what committed for incident review.

With separate authorities, each atomically fences its effect boundary at the signed control head. The verifier collects the complete range through that head before disposition. The fence prevents effective change, delivery interruption or redirection through the protected disposition commit. Bind the fences and heads to that commit and require guaranteed overlap under the worst clock uncertainty. An emergency action during the fence must first make the run durably ineligible at the disposition guard. A local registry lock or a last policy read cannot guard an external authority. The proof store retains the final commit receipt under the same retention contract. Its own controls are in the coverage map. Commit receipts live outside the archive inventory, so the proof has no self-reference. [Audit order](../../walkthrough-s414-stage1-successor/custody/audit/README.md#order-and-refusal-rules) · [Receipt trust contract](../../../../eng/staging-foundation/STAGE-1-RECEIPT-TRUST.md#retention-evidence)

### Budget the entire decision

The conservative deadline is the earliest of observation start plus 900 seconds, target receipt expiry, the signed window end, operational credential/certificate expiry, prior-custody disposition or fence expiry, recovery evidence expiry, signer-status or signer validity expiry, and any earlier required authority or proof expiry. Keep time and skew margins inside that deadline. Record observation start, source close, evidence arrival, custody acknowledgement, verification and commit in the protected record. Finish strictly before expiry. A cutoff, retry or recovered acknowledgement never restarts the clock.

| Elapsed from observation start | Illustrative allocation for offline fixtures |
| --- | --- |
| 0–5 min | Target observation and timed primary collect, including the applicable signed-window gates. |
| 5–7 min | Primary drain, delivery, independent reconciliation and proof custody. |
| 7–11 min | Inventory and audit deposit, witness, and independent seal readbacks. |
| 11–14 min | Final object drain and delivery, verification, signer status and durable guarded disposition. |
| 14–15 min | Reserve for source and clock uncertainty or earlier expiry. |

These allocations are synthetic planning values. Later qualification needs a measured or enforceable finite bound for the full authorized sequence at the approved inventory size, including approval time inside the window, in-flight resolution, source lag, custody and final commit. Start only when the remaining budget covers the applicable bounds. A late contradiction triggers incident review and preservation of the original evidence.

## Rollout and risks

### Offline verification plan and HOLD rules

Adapt the existing synthetic audit and registry fixtures for the following checks, using independent fixture signers and a controlled clock. Positive controls prove the verifier's logic for the supplied trust assumptions. Every fixture keeps operational authorization flags false. [Audit fixture](../../walkthrough-s414-stage1-successor/custody/audit/README.md#offline-rehearsal) · [Registry fixture](../../walkthrough-s414-stage1-successor/custody/registry/README.md#run-locally)

| Case | Expected verifier result |
| --- | --- |
| Complete normal run and complete quiet interval | Accept the synthetic proof only with a fresh signed zero-event closure on each quiet stream, matching heads and durable custody acknowledgement. A stale empty interval, missing partition or quiet claim across an unaccounted epoch reset yields HOLD. |
| Hidden owner or delegated reversal | Give clean and reversed runs identical registry rows and ending configuration. Both yield HOLD without qualified coverage. With authoritative events, the clean fixture can pass and the reversal yields HOLD even when the last configuration digest matches. Repeat for audit redirection, signer or job edit, and emergency recovery paths. |
| Gap, delayed event or interrupted delivery | Drop a middle event, an entire stream, or the last event before a cutoff. Inject a late event, sequence reset, duplicate, destination change, outage or false acknowledgement. Require HOLD on each unproven interval and preserve contradictory evidence. Include the same cases across primary and final boundary transitions. |
| Uncertain commit or replay | Lose the intent acknowledgement, simulate an external effect with an uncommitted outcome, and reopen the registry. Block invocation or progression while unresolved. Recover only by authenticating the exact original intent, source transaction, outcome and version. A lost acknowledgement for a fully committed outcome or disposition is resolved by reading that exact protected commit. Never reissue an effect or replace a terminal decision. |
| Wrong actor, bytes, version or retention | Reject an ambiguous identifier, substituted principal or version, wrong bytes or length, missing encryption, GOVERNANCE mode, or retention one second short from actual write. Repeat for each of the four closing objects and the protected audit proof. |
| Control change during disposition | Inject effects before the guard, during the commit and after it. Before or during commit, the competing effect must either invalidate the run or be fenced until after a durable disposition. Reject an unguarded source, expiry while committing and a lease with insufficient overlap. Verify rollback and lost-acknowledgement cases leave at most one protected disposition. |
| Ordering, clock and signer expiry | Attempt early audit deposit or witness, skip final readback, revoke or expire a signer after witnessing, and move arrival or commit across an earlier expiry or the 15-minute limit. Require HOLD despite otherwise matching evidence. Unbounded clock uncertainty and a proposed clock restart also yield HOLD. |

An uncovered privilege, unverifiable source or suspendible delivery path without an independent gap signal is a design-level HOLD. Any failed proof, missing prerequisite, ambiguous outcome, out-of-order step, unsafe control change or expired bound is a run-level HOLD. Preserve the refusal reason and exact protected evidence for review. A passing offline fixture supplies no qualification of the provider, actual role separation or deployed controls.

### Administrator review and remaining evidence

The later review package needs the signed scope, exact resource identities, approved and effective policy/configuration readbacks, privilege coverage map, trust pins, source and custody contracts with bounded delivery, both closure and correlation proofs, registry and guard evidence, independent version/retention readbacks, and the protected reviewer disposition. Include the offline case results and the live qualification plan. Both phases need direct evidence for all four requirements. Preserve separate qualification markers, a repeat conditional conflict with no second version, and conclusive results against effective permissions. A missing target, timeout or generic error is inconclusive.

All **17** planned access checks remain outstanding. [Original verification plan](../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json)

| Role | Prohibited operations to verify |
| --- | --- |
| Apply (4) | Archive write and read, observer signer invocation, observer trigger change. |
| Observer (2) | Archive write, apply signer invocation. |
| Intake (4) | Unregistered key write, write without create condition, retention override, overwrite or delete of a version. |
| Witness reader (2) | Archive write, retention change. |
| Seal reader (2) | Archive write, audit change. |
| Routine Administrator (1) | Archive policy change. |
| Attempt-store writer (1) | Archive write. |
| Recovery principal (1) | Archive read. |

The Administrator reviews source ownership, effect-level coverage and retention protections before any separately authorized provisioning decision. The independent verifier reviews cutoff, actor and exact-version binding and timing before qualification can be recommended. The existing offline checker verifies the v1 receipt contract. The proposed source and custody proofs require their own verification. [Receipt checker](../../../../eng/staging-foundation/STAGE-1-RECEIPT-TRUST.md#using-the-checker)

Keep Story 4.14's acceptance criteria, built plan and dependency order. A successor still requires prior credential expiry or effective fencing and private custody accounting, separate observer custody, separately authorized fresh shared/environment/observer issuance with authenticated readback, and current recovery and target evidence. Stage 1 requires a separate exact-byte Administrator decision and independent verification for a ClusterRole and ClusterRoleBinding each for `staging-shared-deploy` and `staging-verification-observer`. Namespace creation, later stages and application authority remain withheld. [Built plan](tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md) · [Stage 1 prerequisites](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#prerequisites-for-a-new-packet) · [Successor walkthrough](../../walkthrough-s414-stage1-successor/walkthrough-s414-stage1-successor-log.md#34--administrator-confirmation-of-archive-design)

## Cost and effort

Effort depends on whether the archive can supply authoritative effect receipts and enforce the final guard. Independent custody, monitoring and retention add ongoing cost. The policy Administrator reviews concrete resource identities and spend limits before authorizing any resources.

## Open questions

- **Coverage and guard.** The policy Administrator and evidence-source owner must identify and substantiate each authoritative source and its effect-level guard before a provisioning decision. This includes paths that restore or replace the source itself.
- **Delivery and custody.** The independent verifier and audit custodian need a qualified actor/version join, bounded cutoff and disposition latency, and effective COMPLIANCE readback for both custody domains before any archive result can qualify.
