# Stage 1 receipt trust and retention check

**Offline consistency check. Stage 1 stays held.** This proposed contract
extends the [observer readback check](STAGE-1-SUCCESSOR-HANDOFF.md#offline-observer-receipt-validation).
It verifies three detached OpenSSH Ed25519 signatures against an externally
pinned policy and compares the evidence with an externally pinned controller
record. No operational trust policy, registry or store is configured here.

## Using the checker

Supply regular repository-relative JSON paths. Obtain both SHA-256 pins from
a protected source independent of the receipt bundle. Computing the pins from
the files under review cannot establish trust. The checker has no native
client, storage API or signing operation.

```sh
run-with-temp python3 -B eng/staging-foundation/staging_stage1_receipt_trust.py \
  --policy <policy.json> --policy-sha256 <approved-policy-digest> \
  --record <run.json> --record-sha256 <protected-run-digest>
```

The check revalidates the signed decision, current source, exact packet,
apply and readback receipts and 257 permission reviews. It requires the
active decision window and current signer-status evidence. It cannot renew
an expired window. Supply the original repository bytes under the approved
checkout. Keep private artifacts outside that checkout. If required inputs
are unsuitable for a protected evidence record, stop for review before
publishing or signing anything.

Exit 2 means the check refused the evidence. A successful result contains
only digests, the protected version count and status flags. It leaves
`receiptProvenanceVerified`, `independentObserverCustody`, `effectiveFenceVerified`,
`issuanceAuthorized` and `stage1Released` false. The caller still has to
authenticate the two pins, the clock, the registry's uniqueness and revocation
checks, independent job controls and actual storage enforcement. Offline
rechecks of the same approved record do not consume or register a run ID.

## Policy and controller inputs

The [validator](staging_stage1_receipt_trust.py) enforces exact JSON fields.
Use whole-second UTC timestamps ending in `Z`, lowercase SHA-256 hex digests
and references containing exactly `path` and `sha256`. The [test builder](test_staging_stage1_receipt_trust.py)
constructs a full disposable fixture. Its policy choices and times are test
values only.

| Input | Required binding |
|---|---|
| `s414-receipt-policy-v1` | Policy version, authority, registry, store, audit authority, retention version, positive integer `minimumRetentionSeconds` from `writtenAtUtc`, two job definitions and three signers |
| Job pins | Distinct service identities, source revision and digests for definition, runtime, trigger and approved inputs |
| Signer pins | Exact role namespace, principal, canonical base64 Ed25519 public key blob, OpenSSH SHA-256 fingerprint, validity covering the window and named revocation authority. Each role has a different key and principal. The Administrator decision key is excluded. |
| `s414-protected-run-v1` | Pre-window registration, one run ID, approved policy digest, cluster and attempt, decision and signature, packet, plan and manifest digests, UTC window, current active status for every signer and independent control evidence |
| Workload records | Each authenticated `s414-protected-workload-v1` binds a distinct job run, the same anchor, policy pins and actual receipt times. Protect the references in the run record. |
| Validation evidence | Preserve the exact bytes emitted by `validate-readback` and the controller's validation time. The checker recomputes the result. |

## Signing order

Use separate `s414-evidence-statement-v1` files. Each carries its role,
anchor and signing time. Each run record entry holds separate statement and
signature references and the trusted signing time. Sign the original bytes.
The validator verifies those bytes before parsing the statement.

| Role and namespace | Additional signed evidence |
|---|---|
| `apply` · `hexalith-s414-stage1-apply-evidence-v1` | Job run, times, workload digest, apply receipt and both pre-submission digests |
| `observer` · `hexalith-s414-stage1-observer-evidence-v1` | Job run, times, workload digest, apply receipt, apply statement and signature, observer readback, permission file, observer fingerprint and expiry |
| `retentionWitness` · `hexalith-s414-stage1-retention-evidence-v1` | Inventory digest, independent readback time and exact protected audit reference |

Deposit the signed apply bundle before observation starts. The observer signs
after collection. Preserve the validation result after both signatures.
The witness signs after archive readback. The controller checks all signer
statuses after witnessing and supplies a status deadline. The checker refuses
an expired status or decision window at entry or completion.

## Retention evidence

The `s414-protected-inventory-v1` object maps original paths to version
records. It covers the policy, packet, decision and signature, all five
manifests, packet evidence, issuance decision and referenced inputs,
prior fence references, target sources, both prechecks, workload records,
job statements and signatures, receipts, reviews and validation output.
The checker derives the mandatory paths independently. A repeated reference
to identical bytes needs one inventory entry.

Each entry must match the immutable version and its independent readback,
original SHA-256 and readback SHA-256, byte count, protected write time,
encryption flag, `COMPLIANCE` mode and retain-until time. A duration even
one second below the policy minimum fails. The audit record binds the
canonical inventory object map, job evidence and signing fingerprints.
The controller's separate `sealedVersions` map covers the inventory,
audit record, witness statement and witness signature, avoiding self-reference.

## Offline regression tests

```sh
run-with-temp python3 -B -m unittest discover -s eng/staging-foundation \
  -p 'test_staging_stage1_receipt_trust.py' -v
```

Tests use synthetic target and Administrator decision fixtures and disposable
OpenSSH key pairs for the three evidence roles. No retained signer, real
credential or live evidence service is involved.
