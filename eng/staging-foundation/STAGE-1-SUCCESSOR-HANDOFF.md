# Story 4.14 Stage 1 successor

Stage 1 is **held** and Story 4.14 remains `in-progress`. The [unsigned packet
template](stage1-successor.template.json) records the four cluster RBAC
identities in `00-access-cluster.yaml`. The decision window and evidence are
uncollected. Namespace creation, later stages and application deployment
authority remain withheld. The r4 observation, manifests, decision draft and
executor are historical records. The four admission-policy lookups in that
observation used the wrong route.

## Prerequisites for a new packet

1. Review the successor code and the four-object scope. Account for all
   earlier staging client certificates from the retained December 8, 12 and 13
   issuances and any later attempts. Confirm expiry or verify effective fencing
   for each still-valid certificate, and account for private custody. Use
   certificate validity and direct evidence of any enforced fence. Record the
   evidence in a public Administrator disposition scoped
   to this cluster and the fresh issuance. Keep private originals in
   restricted custody.
2. Separately authorize fresh operational issuance and authenticated readback
   of the shared, environment and independent observer principals. Keep the
   application principal unissued and unbound. Retain the public
   `s414-operational-certificates-issued-v1` readback with its signed issuance
   decision and detached signature. The successor checks the established
   issuance contract and signed artifact hashes at the recorded issuance
   readback time. It compares all three live CSR UIDs, fingerprints, request
   digests, public keys and validity periods with the new readback. The
   issuance procedure uses `s414-op-shared-20261213`, `s414-op-env-20261213`
   and `s414-op-observer-20261213`. Confirm their absence during the authorized
   issuance preflight and stop if any remain. Certificate expiry and CSR
   availability are independent checks. The observer keeps the kubeconfig in
   custody separate from the apply job.
3. Independently verify the current external-etcd recovery point and fenced
   restore using the [public recovery attestation
   contract](POST-428-ADMINISTRATOR-HANDOFF.md#public-recovery-attestation-for-stage-1).
   Bind the exact signed public attestation and signature. The attestation,
   snapshot and restore evidence must remain current through the proposed
   window.

The disposition uses `kind: s414-stage1-prior-credential-disposition-v1`,
`clusterUid`, `operationalIssuance`, `verifiedAtUtc`, `expiresAtUtc`,
`inventoryComplete`, `custodyVerified`, `independentObserverCustody` and
`credentials`. The three verification flags must be true. Each
`credentials` entry supplies `username`, `credentialPublicIdentitySha256`,
`notAfterUtc`, `disposition` and `fenceEvidence`. An `expired` entry uses
null fence evidence and a certificate expiry at or before verification for
the window. For `fenced`, retain a public reference identifying the same
cluster, username and fingerprint, with `effectiveFenceVerified: true`,
`verifiedAtUtc` and `expiresAtUtc` covering the proposed window. Review the
enforcement evidence for the exact earlier fingerprint and a positive control
for the fresh credential. A username-level control applies to both generations
when they share that username. The Administrator's separate Stage 1 signature
covers the packet and its digest references, including the reviewed disposition.

Repository-relative public evidence references use `{"path":"…","sha256":"…"}`.
The recovery reference contains `attestation` and `signature`, each in that
form. Keep secret values, private keys and kubeconfigs out of all packet files.

## Observe and validate

The following read-only target collection requires separate authorization for
native Administrator access. Use a fresh packet directory and the established
pinned native Kubernetes client and kubeconfig.

```sh
python3 -B eng/staging-foundation/staging_stage1_successor.py observe-target \
  --issuance <issuance-readback.json> --disposition <prior-custody.json> \
  > <target-observation.json>
python3 -B eng/staging-foundation/staging_stage1_successor.py render-inputs \
  --target-observation <target-observation.json> > <render-inputs.json>
python3 -B eng/staging-foundation/candidate.py render \
  --inputs <render-inputs.json> --output <new-manifest-directory>
python3 -B eng/staging-foundation/candidate.py plan \
  --inputs <render-inputs.json> --manifest-dir <new-manifest-directory> > <plan.json>
python3 -B eng/staging-foundation/staging_stage1_successor.py validate --packet <packet.json>
```

The target collector brackets all reads with the Kubernetes target UID, TLS
and Administrator identity checks. It requires successful, correctly typed,
complete and empty name-filtered lists for all 16 names, including the four at
`/apis/admissionregistration.k8s.io/v1/validatingadmissionpolicies`. The
receipt expires at most 15 minutes after collection starts. The legacy target
and supplemental collision receipts have different schemas and cannot fill
this packet. Stop on any error or unexpected result. Keep successful receipt
bytes and discard an empty file left by redirection on refusal.

Fill a copy of the template with the proposed UTC window, `planSha256` from
`plan.json` and the seven evidence references. Use the same target, issuance
and disposition in each reference. Validation reproduces the exact five-file
candidate plan, checks the Stage 1 manifest and binds the live operational
principals separately from the historical qualification pointers in the plan.
Validation runs locally with no native client. Its output retains every hold.

## Separate decision and pre-submission read

After reviewing the completed packet, the Administrator may fill a copy of
the [unsigned four-object decision template](stage1-successor-decision.template.json).
Copy `packetSha256` from offline validation and both UTC endpoints from the
reviewed packet. Set `authorizationGranted` to `true` only when approving the
exact four-object scope. Sign those exact bytes separately in the
`hexalith-s414-stage1-successor-access-bootstrap` namespace with the pinned
Administrator Ed25519 key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`.
Keep the detached signature alongside the decision.

A later authorized operator runs the successor check before the first strict
server dry-run. After all four exact documents pass dry-run, run the check
again **immediately before submitting any create requests**. Both checks run
within the active decision window. The successor verifies the detached
decision and exact packet locally before constructing a native client. Each
run repeats all 16 lists with target and actor checks on both sides. Resource
versions may advance between cuts. Each list must establish absence for the
same exact route and selector. Gateway, storage controller, CSR or RBAC drift,
API errors, pagination and expiry stop the check.

```sh
python3 -B eng/staging-foundation/staging_stage1_successor.py pre-submit \
  --packet <packet.json> --decision <decision.json> \
  --decision-signature <decision.json.sig>
```

The submission path needs separate review and authorization. It must enforce
this check in the same execution sequence, keep the same target and exact
bytes, use create-only requests, and stop on timeout, collision, drift,
window expiry or any partial result. Stop if that integration is unavailable.
Use the fresh check from the same execution sequence immediately before create.

Arrange a separate observer job within the decision window. Match its
credential fingerprint and expiry to the fresh issuance readback, and match
the TLS leaf, SAN and `kube-system` UID to the reviewed target. Independently
check the four objects' UIDs, resource versions, rules, labels, role references,
subjects and field ownership against the exact manifest and apply receipt.
Run the [Stage 1 permission matrix](staging_stage1_prep.py#L999), including
positive shared namespace-create and observer inspection and review controls,
and the cross-role, impersonation, Secret and workload denials. Require an
explicit boolean outcome and no evaluation error for each permission review.
Bind the readback to the decision, plan, apply receipt and observation time.
Keep later stages held on any failed or missing independent readback. Any
recovery mutation needs a separate forward-only decision.

## Offline permission review validation

Run this check on a local JSON file containing the complete matrix. It opens
no native client and supplies no authority to submit requests.

```sh
python3 -B eng/staging-foundation/staging_stage1_successor.py validate-permissions \
  --reviews <reviews.json>
```

Use an object with exactly `kind: s414-stage1-permission-reviews-v1` and
`reviews`. The latter is an array of 257 distinct rows in any order. Each
row pairs the original SubjectAccessReview request's `spec` with its response
`status`. Preserve the request's empty strings and the response's explicit
booleans. Never reconstruct responses from the historical executor's result
rows, which could substitute `false` for a missing `allowed` field.

Example of one synthetic row from the matrix

```json
{
  "spec": {
    "user": "hexalith-staging-observer-20261212",
    "groups": ["system:authenticated"],
    "resourceAttributes": {
      "verb": "create", "group": "", "resource": "namespaces", "namespace": "", "name": ""
    }
  },
  "status": {"allowed": false}
}
```

The [successor checker](staging_stage1_successor.py) requires exactly three
positive controls and 254 negative results for the expected subjects and
attributes. A status may also include a boolean `denied`, an empty string
`evaluationError` and a string `reason`. Omit reasons from public evidence.
Any conflicting decision, evaluation error, missing or duplicate review,
unexpected field or malformed value stops the check with exit code 2.

Success reports counts, the SHA-256 of the supplied bytes and the existing
holds. It establishes only that the supplied matrix matches expectations.
The observer still has to authenticate independently and bind the observations
to the target, signed decision, plan, apply receipt and window.

## Offline observer receipt validation

The proposed successor receipt format supports a local consistency check
within the active decision window. The [validator](staging_stage1_successor.py)
checks the Administrator's detached decision signature, rebuilds the packet
and rechecks each referenced artifact. It opens no native client. Supply
regular repository files from the reviewed checkout. The historical executor's
receipts lack the required evidence.

```sh
python3 -B eng/staging-foundation/staging_stage1_successor.py validate-readback \
  --packet <packet.json> --decision <decision.json> \
  --decision-signature <decision.json.sig> --readback <observer-readback.json>
```

### Shared fields

Both receipts are JSON objects with the following fields plus their own
fields below. Use the existing repository-relative path and SHA-256 reference
format for linked evidence. Supply UTC times in whole seconds ending in `Z`.

| Fields | Required source |
|---|---|
| `packetSha256`, `decisionSha256`, `manifestSha256` | SHA-256 of each exact file, including the original manifest delimiters and whitespace |
| `planSha256`, `windowStartUtc`, `windowEndUtc` | Validated packet and signed window |
| `targetAttemptId`, `server`, `caPemSha256` | Attempt ID, endpoint and CA digest from the packet's target observation |
| `startedAtUtc`, `observedAtUtc` | Start and completion of the respective job |
| `before`, `after` | Bracketing identities with the target's `kubeSystemUid`, `tls` and the job's `selfSubjectReview` containing username, groups and credential fingerprint |
| `objects` | Four observed grants in exact manifest order, with the projection below |

For each grant retain the manifest document fields, adding only `uid` and
`resourceVersion` to `metadata` and a top-level `fieldOwners` map. Derive
ownership from observed managed fields. Map `metadata.labels` and either
`rules` or both `roleRef` and `subjects` to `s414-stage1-access-bootstrap`.
Stop if ownership is incomplete or ambiguous. Preserve labels, rules and
subjects exactly. Require distinct object UIDs and identical observations
from both jobs. Use rendered document order even when the decision's scope
list groups objects by kind.

### Apply receipt

Use `kind: s414-stage1-apply-receipt-v1` and the target's Administrator identity.

- `preDryRun` and `preCreate` reference the two full `pre-submit` results.
  Supply distinct evidence bytes. Each result must bind the same decision
  and packet and show all 16 required absences.
- `dryRunCompletedAtUtc` falls between the first check's completion and
  the second check's start.
- `dryRunDocumentSha256` and `createdDocumentSha256` list the four SHA-256
  values in file order for successful operations. Include the leading
  `---` line and original line endings in every document digest.

### Observer readback

Use `kind: s414-stage1-observer-readback-v1` and the exact observer identity
from the fresh issuance. Include `observerNotAfterUtc` from that certificate
and `builtinClusterRoleRulesSha256` matching the target's inherited rule
inventory. The `applyReceipt` reference binds the original apply receipt.
The `permissionReviews` reference binds the full [permission review file](#offline-permission-review-validation).
The validator repeats all 257 checks. A summary cannot replace the rows.

The observer must start after or at apply completion. Both jobs and the
validation must finish before the signed window closes. An unsuccessful
check returns exit code 2 and no validation result. Success returns digests,
time, counts and holds. The receipt bytes alone cannot prove who produced
them, establish job isolation or prove live execution. Verify the independent
signer, protected execution and retained evidence separately before considering
acceptance. `receiptProvenanceVerified`, `independentObserverCustody` and
`stage1Released` remain false.
