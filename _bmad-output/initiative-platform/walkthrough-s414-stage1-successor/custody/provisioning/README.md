# Story 4.14 · Evidence archive provisioning package

**Offline review only · Unsigned · Stage 1 held · December 14, 2026**

The [Administrator confirmed](../receipt-configuration-review-20261214.json) a dedicated Scaleway Object Storage project and bucket in `fr-par`, a separate off-cluster Administrator policy identity, a protected run registry, independent audit and version readback, and 30 days of `COMPLIANCE` retention from each protected write. The [three evidence roles](../receipt-role-review-20261214.json) remain distinct from the Administrator decision signer.

**Next decision.** Authorize a separate read-only provider preflight for the intended organization. Confirm the organization, regional service availability, proposed names, applicable quotas, estimated charges, effective policy controls and available independent audit destination. Return sanitized public identifiers and a dated report. No creates, policy edits, credentials, test objects or enrollment are included in that decision.

## Package contents

| File | Purpose |
|---|---|
| [Resource plan](store-plan.draft.json) | Confirmed choices, proposed resource labels, object layout, unresolved approvals and operational holds |
| [Access policy draft](access-policy.draft.json) | Allowed capabilities by role, mandatory request conditions and prohibited operations |
| [Verification worksheet](verification.draft.json) | Ten review steps, 17 planned negative cases, exact version fields and uncollected evidence |
| [Review index](review-index.json) | SHA-256 references to this review and the input contracts |
| [Offline checker](check_package.py) | Checks draft integrity and exercises the existing retention validator with synthetic bytes |
| [Regression tests](test_package.py) | Check that incomplete review inputs, weaker controls and wider access fail review |

The proposed labels `hexalith-s414-receipts` and `hexalith-s414-receipts-fr-par` have no availability or ownership claim. Default AES256 encryption, the object layout and the separation between the two reader identities are proposed choices. The access policy describes required behavior. Provider request syntax, actual principal IDs, endpoint and effective permissions await preflight. Do not send these draft JSON files to an API.

## Provisioning sequence for a later signed decision

1. **Review the preflight.** Pin the exact organization, region, resource names, estimates, spending limit, operations, actor, deadlines, stop conditions and package digest. Record the protected registry and independent policy and audit authorities. Exclude both the [release attempt store](../../../../../docs/contracts/attempt-store-v1.md#L53) and the [recovery store](../../../../../eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md#L30). Stop if any proposed resource already exists or its ownership is uncertain.
2. **Freeze the provider mapping.** Translate the logical policy to reviewed provider IAM, bucket policy and intake controls. Bind actual IDs and exact policy bytes before authorizing their use. If project or principal IDs are allocated during initial creation, stop after that bounded step. Return those identifiers and request separate approval for policies bound to them. Never broaden a grant to work around an unsupported condition.
3. **Establish protection before data.** Under explicit creation authority, establish the dedicated project and private bucket with Object Lock at creation. Enable versioning, encryption, TLS-only access, default 30-day compliance retention and independent audit delivery. No automatic deletion or replication is proposed. Read back the effective configuration before any marker. Suspend use on a missing or ambiguous control.
4. **Separate administration from operation.** Apply only the reviewed runtime bindings. End temporary provisioning access. Independently confirm the effective permissions including inherited grants, administrative exceptions and audit controls. Do not issue access keys to either worker. Keep policy approval, job control, signature services, archive access and audit administration distinct.
5. **Qualify separately.** Obtain explicit approval for a bounded synthetic qualification run, including retained object count and cost. Complete the worksheet and retain sanitized evidence. Any use for actual receipts, signer enrollment, live job execution or Stage 1 release needs its own review.

If a step fails or times out, stop and inventory confirmed effects. Resolve uncertain writes against exact versions and audit events before any retry. Preserve protected versions. Do not delete, weaken retention, adopt unrelated resources or attempt automated rollback. Any corrective mutation needs a new decision. Retention expiry alone does not delete data.

## Access and object layout

The [Story 4.7 provider record](../../../../implementation-artifacts/evidence/story-4-7/scaleway-staging-store.md#L35) illustrates conditional writes and separate readback in another project. It provides no authority over this archive.

| Identity | Proposed boundary |
|---|---|
| Policy Administrator and protected registry | Approve exact policy pins and record unique runs independently of the workers. No routine object access. |
| Temporary provisioner | Configure only the signed new resources. End the grant before qualification. Record any residual owner powers for independent review. |
| Intake writer | Create a single registered object with `If-None-Match: *`. No version reads, retention overrides, overwrites or deletes. |
| Witness reader | Read only the pinned input, apply, observer and validation versions and their retention metadata. The witness signer receives verified results, with no bucket permission. |
| Seal reader | Independently read the pinned inventory, audit record, witness statement and detached signature versions. Report to the protected registry. |
| Audit authority | Verify event delivery outside the archive and correlate write, read and policy events. Intake stores the sanitized audit record. Workers cannot administer or redirect audit records. |
| Apply, observer and signer services | No direct bucket access. Submit only their role’s evidence through controlled intake. The observer receives the retained apply bundle through a protected channel. |

Restrict every mapping to the reviewed new project and bucket. At provider review, check the exact grants needed for conditional object creation, explicit version reads and retention reads. Enforce the run ID, object class, allowed source, approved path and digest at intake. Determine which conditions the provider can independently enforce. Require evidence that a worker cannot bypass intake. Block unresolved permissions, unqualified administrative access and delegation across roles.

Use the [layout](store-plan.draft.json) under `s414/stage1/`. The protected registry supplies the run ID. Use the SHA-256 of the UTF-8 repository-relative path for `pathSha256` and the SHA-256 of the exact bytes for `sha256`. Keep qualification runs separate from real evidence. The inventory maps original public paths to immutable versions. Record the registry’s version references independently. Do not include private keys, credentials, kubeconfigs, private locations or raw terminal logs. Stop if the required original bytes cannot be retained safely.

## Independent verification procedure

1. Compare the signed scope with provider configuration readback and effective identity bindings. Confirm a separate audit destination and registry. Confirm bootstrap access ended. Pin witness inputs before collection.
2. In a separately authorized qualification window, use only public dummy markers. For each class require a successful conditional creation, a nonempty immutable version and a trusted write timestamp. Confirm that a repeated conditional create conflicts without producing another version. A policy denial alone does not demonstrate conditional write semantics.
3. Record an explicit outcome for each [negative case](verification.draft.json). Use effective policy review and, only when authorized and safe, isolated disposable checks. Do not attempt destructive checks against retained evidence. Expect an explicit authorization denial for a valid prohibited request. Missing objects, unsupported actions, timeouts and generic failures remain inconclusive. Record the positive control for the same service and correlate the result with independent audit evidence.
4. The witness reader independently retrieves each approved original version. Compare exact version, bytes, SHA-256, encryption, retention mode and protected timestamps. Require `retainUntilUtc - writtenAtUtc >= 2592000` seconds for **each** version, including the final four sealed objects. Use trusted actual times and never round a short duration upward. A mutable latest version or a missing control fails review.
5. For a future authorized receipt run, follow the [trust contract](../../../../../eng/staging-foundation/STAGE-1-RECEIPT-TRUST.md). Deposit the signed apply bundle before observation. The witness verifies the primary objects and binds the inventory and audit reference. The seal reader checks the final four versions. The registry records their references without a self-referential digest. Require separate, trusted policy and controller record pins. Synthetic qualification cannot substitute for real job provenance.

## Offline check

From the repository root, run

```sh
run-with-temp python3 -I -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/provisioning/check_package.py
run-with-temp python3 -I -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/provisioning/test_package.py -v
```

Compare the reported index digest with the independently reviewed digest. The index is unsigned. The local check verifies file consistency, policy requirements and eight synthetic version cases. It cannot verify the provider, actual denial behavior, signer custody or job isolation. The 17 negative cases remain unexecuted. No operation here renews external-etcd recovery evidence or fences prior certificates.
