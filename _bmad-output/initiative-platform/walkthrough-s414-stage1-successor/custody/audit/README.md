# Story 4.14 · Independent archive audit

**Authorization 23 · December 15, 2026 · Offline design and synthetic rehearsal only**

**Hold provisioning.** Before the retention witness can rely on an archive, the collector must independently account for each required operation and every change to the controls that protect it. The [Paris preflight](../PROVIDER-PREFLIGHT-20261215.md) established neither form of complete coverage. A successful rehearsal leaves both unresolved.

This supplement preserves the [resource plan](../provisioning/store-plan.draft.json), [access policy](../provisioning/access-policy.draft.json), all [17 planned access checks](../provisioning/verification.draft.json) and the [receipt trust contract](../../../../../eng/staging-foundation/STAGE-1-RECEIPT-TRUST.md). The existing receipt checker cannot enforce this supplement. Do not treat a successful receipt check as evidence that the collector ran.

## Collection and custody

| Source | Evidence the collector needs | Independence requirement |
|---|---|---|
| Protected registry | Unique run, decision and policy pins, job and signer identities, approved paths and classes, exact resource and window | Controlled outside apply, observer and storage administration. Derive required objects from reviewed inputs, independently of the submitted inventory. |
| Provider request logs | Transaction ID, UTC time, action, project, bucket, exact key and outcome for each operation | Direct delivery to a protected destination. Obtain source coverage and delivery evidence. The [preflight](../provider-preflight-20261215.json) gives no such assurance. |
| Protected intake and readers | Authenticated actor, run, policy, transaction ID, request and response version evidence, byte digest, size, encryption, retention and result | Capture separately at intake, witness reader and seal reader. The registry preserves their original records before correlation. Neither worker can write these records. |
| Independent policy monitor | Effective configuration digest and generation, all policy and privilege changes, privileged use and source interruptions through final disposition | Cover bucket policy, IAM, owner access, audit routing, retention, versioning, encryption, signer and registry control. A gap or a change followed by a reversal stops acceptance. |
| Independent collector | Source checkpoints, correlation results, exceptions, collection times and phase digests | Read protected evidence, publish results outside the receipt bucket, and have no authority over workers, evidence signing or source configurations. |

A checkpoint must identify the source, exact stream and interval, ordered records, sequence range, count, digest and delivery time. The authority must independently attest that the interval is complete, including an interval with zero changes. An export's local row numbers and a hash calculated after download cannot prove completeness. Establish trusted time, clock uncertainty, source authenticity, uninterrupted delivery and an independent destination with at least the same retention protection as the receipts. Stop if a source can silently omit records, reset the sequence, or be redirected by the actor it monitors.

### Administrator separation

The organization owner retains policy-edit powers. Keep this identity outside routine operation and custody of the external evidence. Review its independent authentication, delegated rights, recovery channels and emergency use. A separately authenticated policy Administrator approves exact policy bytes. A temporary provisioner must relinquish access before qualification. The routine Administrator cannot edit bucket policy. Preserve the routine denial check with that identity. Privileged intervention during a run invalidates the run and requires review.

The [single-operator arrangement](../../../../../eng/staging-foundation/CONTINUATION-PACKAGE.md#L190) can continue only when effective technical controls support these boundaries. Different account names alone are insufficient. Verify who can impersonate each role, change job definitions or triggers, recover access, replace a signer or control the log destination. If the owner can silently alter both the archive and its audit evidence, require a separately controlled destination or leave the design blocked.

## Order and refusal rules

1. **Register before collection.** Pin the trusted source identities and intervals, exact run and target, approved byte inventory, policy digest, effective authority boundaries and verification deadlines. Start coverage before the first object or control action. Require the exact scope through both phases.
2. **Reconcile primary evidence.** Join independent records by unique transaction ID within the pinned scope. Require one accepted conditional creation, one explicit version read and one retention read per expected object. Compare the protected version and actual bytes. Require encryption and compliance retention of at least 2,592,000 seconds from the protected write. Reject duplicate IDs, unmatched entries, unknown actors, ambiguous times, stale versions, failed operations or extra activity. Preserve all exceptions for review. Qualification conflicts and expected denials belong in their own registered qualification run.
3. **Close the primary interval.** Require complete source checkpoints before depositing the audit and inventory. Protect the primary correlation digest and the exact audit reference in the external registry before allowing the retention witness to sign. Keep the existing audit object and inventory formats unchanged. Require the witness to check both the external correlation record and the v1 audit reference.
4. **Reconcile the four closing objects.** Use the separate seal reader for the inventory, audit record, witness statement and detached signature. Preserve the exact versions and a separate closing digest. Bind both phase digests and the exact audit and inventory hashes in the protected registry. Storing this final entry outside the four archived objects avoids a circular dependency.
5. **Close before expiry.** End object activity under independently verified controls, collect the final request and reader checkpoints, and maintain policy monitoring through disposition. A missing closure guarantee, expired window, delayed event or unverifiable source keeps the run held. Late evidence cannot extend a decision. A later contradiction requires incident review and preservation of the original evidence.

## Offline rehearsal

From the repository root, run

```sh
run-with-temp python3 -I -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/audit/test_audit_model.py -v
```

The [model](audit_model.py) uses the existing version validator. The [fixture and tests](test_audit_model.py) use eight dummy objects and 24 transactions. They compare three simulated streams in each phase, bind primary versions to the v1 audit and inventory fields, and check the four closing records. The [review record](review.json) pins the inputs and reports the result.

The fixture supplies synthetic control domains, source commitments, normalized times, a shared transaction ID, protected version summaries and an instantaneous final policy checkpoint. The registry's operation rows represent reconciled request and response data. The dummy witness and signature are inert bytes. No keys or signatures are generated. The fixture models successful operations only. The full operational packet, independent source attestations, real identities, unobserved activity beyond closure and actual delivery latency remain outside this test. Simultaneous omission by all sources cannot be excluded by matching rows.

## Next decision

Authorize a public-documentation-only feasibility review of source completeness, shared transaction IDs, independent policy-change coverage including owner interventions, delivery timing and destination isolation. Record a supported path or an explicit gap for each. If any requirement lacks evidence, keep provisioning held. No provider account access, collection deployment, test traffic, signing, issuance or stage decision is included.
