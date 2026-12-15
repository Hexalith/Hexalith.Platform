# Story 4.14 · Receipt signing and protected retention

**Unsigned proposal for Administrator review · December 14, 2026 · Stage 1 held**

**Recommendation.** Keep the Administrator’s four-object decision separate from the evidence that each job ran. Give each job its own signing identity through a protected service outside the workers. Require a third, independently controlled record of which evidence versions were retained. No keys, jobs or evidence store have been provisioned. The [review index](receipt-trust.draft.json) records the source versions and unresolved choices.

## What this would establish

The [decision verifier](../../../../eng/staging-foundation/staging_stage1_successor.py#L418) checks the Administrator’s signature and scope. The [offline readback validator](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#offline-observer-receipt-validation) checks consistency across the packet, receipts, object observations and 257 permission reviews. It returns `receiptProvenanceVerified: false`. Two consistent files could come from the same process.

Under the [sole-operator model](../../../../eng/staging-foundation/CONTINUATION-PACKAGE.md#L151), one Administrator can supervise both jobs. The [independent verifier requirements](../../../../eng/staging-foundation/CONTINUATION-PACKAGE.md#L190) place execution, signer trust, trigger inputs and retained evidence outside apply authority. A signature identifies the signing key. Evidence of which workload could use that key and who controlled its execution is also necessary.

## Proposed trust assignments

Use detached OpenSSH Ed25519 signatures over exact statement bytes. The last three namespaces below are proposals. The existing [Administrator trust pin](../../../../eng/staging-foundation/staging_stage1_prep.py#L530) remains exclusive to its approved purposes.

| Role | Statement and signing namespace | Control boundary |
|---|---|---|
| Administrator | Existing decision in `hexalith-s414-stage1-successor-access-bootstrap` | Human review of the packet, exact operations and UTC window. The decision key stays outside both workers. |
| Apply evidence signer | Apply statement in `hexalith-s414-stage1-apply-evidence-v1` | Accept only the reviewed apply workload for this run. No authority to sign observer or archive evidence. |
| Observer evidence signer | Observer statement in `hexalith-s414-stage1-observer-evidence-v1` | Accept only the independently triggered verifier with its pinned inputs. Apply cannot invoke this signer or change its policy. |
| Retention witness | Archive statement in `hexalith-s414-stage1-retention-evidence-v1` | Independent reader verifies immutable versions, protection and audit records. Neither worker can issue this statement. |

**Before the window**, the Administrator reviews a versioned trust policy in a protected control plane outside the target cluster. Pin its digest independently in the verifier and the protected run record. For each signer bind one role, principal, public key and fingerprint, signature namespace, effective interval and revocation authority. Reject key reuse across roles, including the decision key. Never reuse a Kubernetes client identity for signing. Ignore trust material supplied by a receipt or workspace.

Pin each job’s service identity, definition digest, source revision, runtime image digest, trigger and approved input digests. Require independently authenticated run evidence for those values before signing. Keep private keys outside both workspaces. Use separate permissions for policy administration, evidence signing and storage. Record which controls prevent the apply identity, including its cluster privileges, from changing the observer, signing policy or archive. Verify those controls in the intended environments before relying on them.

For rotation, approve a new policy version and activation time independently. Preserve old versions and revocation history. A changed pin during a run, unknown key status or unavailable trusted time stops acceptance. On suspected compromise, hold affected runs for Administrator review from the earliest affected time. Do not silently substitute a new signer or re-sign past evidence.

## What each signature covers

Keep the existing decision, [apply receipt](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#apply-receipt) and [observer readback](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#observer-readback) unchanged. Use separate, versioned JSON statements and detached signatures. Verify the exact captured bytes before parsing the statements. Reject duplicate keys, unknown fields and incomplete references. Signatures and their own storage locations stay outside the bytes they authenticate.

1. **Anchor one run.** Before execution, a protected controller binds a unique run ID to the approved policy digest, cluster UID, target attempt ID, decision and signature digests, packet, plan and manifest digests, and exact UTC window. Check these values against the signed decision and packet. Both job statements repeat this binding and identify their role, job run, verified workload evidence digest, start, completion and signing time. Use trusted controller times to check chronology. Reject reused run IDs or a second different statement for the same role and run.
2. **Apply first.** Bind the exact apply receipt digest and both pre-submission evidence digests. Independently retain the receipt, statement and signature. The observer verifies this bundle and run binding before accepting the apply receipt as input. The [separate jobs](SEPARATE-JOBS.draft.md) obtain the packet through independently approved inputs.
3. **Observe independently.** Bind the apply statement and signature digests, apply receipt digest, observer readback digest, permission file digest, observer certificate fingerprint and expiry. Include the verifier source and runtime pins. Require the exact observer identity and target before and after the checks. Run offline readback validation on the same captured bytes. Complete both jobs, their signatures and the active-window check before the signed deadline. Preserve the validation result with its timestamp and digest.
4. **Witness retention.** Bind the run, policy digest, immutable inventory digest, independent readback time and protected audit reference. The inventory covers original inputs, both statements and signatures, workload evidence, receipts, referenced public evidence and the validation result. The witness signs only after independent verification. Store the witness statement and signature under the same protections and record their version references in the protected run record. No file contains its own digest.

## Protected retention and refusal rules

- Select an encrypted, versioned store outside the workload cluster. An independent intake service writes each evidence object once under the run ID. Neither worker may replace, delete, shorten retention, redirect audit records or administer access. Keep the audit trail under separate protection.
- Pin the store identity, policy revision, minimum duration and retention start event before execution. **The duration is undecided.** For each object record its immutable version, SHA-256, byte length, protected write time, retention mode and retain-until time. Require the full approved duration. Do not borrow the recovery snapshot’s retention period.
- Have the witness retrieve each exact version independently, recompute its digest, compare byte counts, confirm enforced retention and correlate audit events with the job and signer. Never select a mutable latest version. Retain the protected witness record before final disposition. Later archival checks cannot extend the decision window.
- Limit the bundle to reviewed public evidence. Exclude credentials, private paths, kubeconfigs, raw terminal output and unrestricted diagnostics. If required bytes are unsafe to retain, stop before signing and resolve the evidence format under separate review.
- Preserve partial results on failure. Refuse missing evidence, unexpected signers, mismatched hashes, inconsistent chronology, expired authority or incomplete retention. Do not replay a create, issue credentials, change the cluster or release Stage 1 as a consequence of verification.

## Administrator decision and acceptance tests

**Next decision.** Review the three proposed evidence roles and identify the authority that can pin their trust policy independently of apply. Name the protected store, retention owner, duration and start event before any live enrollment. These choices remain open in the [index](receipt-trust.draft.json).

| Future synthetic test | Expected result |
|---|---|
| Both independently bound job statements, valid decision, matching version readback and adequate retention | Report consistent evidence only. Preserve every hold. |
| Correct bytes with swapped roles, a caller-supplied key, revoked signer or wrong namespace | Refuse signer trust. |
| Replayed run, changed trigger, worker image, input, receipt or permission file | Refuse the run binding. |
| Missing version, incorrect byte count, altered audit reference or retention one second short | Refuse archival verification. |
| Signatures valid but apply controls the observer signer or retention settings | Hold pending independent separation evidence. |

This proposal grants no implementation or live authority. Prior credential fencing or expiry, independent observer custody, fresh operational issuance and authenticated readback, current recovery evidence and the separate Stage 1 decision remain outstanding under the [successor handoff](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#prerequisites-for-a-new-packet).
