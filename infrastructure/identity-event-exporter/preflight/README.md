# Story 4.30 offline measurement preflight packet

This directory holds the value-free Story 4.30 offline preflight packet and verifier for Story 4.19's isolated identity-event capture-lag measurement. Verifying a completed appointment uses OpenSSH. Draft and digest checks use Python's standard library. The preflight files sit outside Story 4.29's build inputs so the accepted archive and evidence reproduce byte for byte. [Story 4.29 build](../build.py)

## Current status — WITHHELD

The checked-in preflight packet is explicitly **withheld from freeze** (`freezeStatus: "WITHHELD_INCOMPLETE_EVIDENCE"`, `frozenManifestSha256: null`):

- All 12 technical bindings remain unresolved pending owner-supplied Keycloak/PostgreSQL integration, S3 provider adapter and custody bindings, failure-domain placement map, access policies, workload/fault budgets, clock/monitor bounds, and disposal inventory.
- The independent read-only monitor appointment (`monitor-appointment-request.draft.json`) is `PENDING_ADMINISTRATOR_APPOINTMENT`.
- `runReady` is `false`, `ratifiedMaximumMs` is `null`, and detached row #13 (`separate-authorization-absent`) remains unset (`owner`, `binding`, and `evidence` all `null`).
- Story 4.14 holds remain verbatim (`in-progress`, `provisioning`/`liveQualification`/`credentialIssuance`/`stage1`/`scalewayFrPar` on `HOLD`, 17 outstanding access checks, `replacementApproved=false`, `downstreamGatesOpen=false`).

## Packet contents

| File | Purpose |
| --- | --- |
| [`monitor-appointment-request.draft.json`](monitor-appointment-request.draft.json) | Pending Administrator appointment record and read-only permissions matrix separating the independent monitor from the exporter and checkpoint publisher. |
| [`attempt-manifest.draft.json`](attempt-manifest.draft.json) | Value-free 13-row preflight manifest (12 technical bindings + detached row #13) pinning Story 4.29 digests, `attempt-manifest.template.json`, Story 4.14 `verification.draft.json`, available offline evidence, offline limits, missing owner/provider evidence with responsible roles, deferred isolated-attempt proof, excluded staging regimes, and placement reconciliation state. |
| [`verify_preflight.py`](verify_preflight.py) | Offline verifier and freezer covering pinned inputs, structured owner evidence, the signed monitor appointment, placement, holds, and frozen-packet rehash. |
| [`test_preflight.py`](test_preflight.py) | `unittest` suite exercising the checked-in draft plus synthetic fixtures for monitor separation, single-item withholding, placement independence, canonical freeze/rehash, authority/hold guards, and 1-byte tamper invalidation. |
| [`administrator-review-s430-measurement-preflight.md`](../../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/administrator-review-s430-measurement-preflight.md) | Administrator review brief summarizing the Story 4.29 candidate, all 12 bindings, pending monitor appointment, placement reconciliation, and held gates. |

## Usage and verification

The verifier checks both accepted Story 4.29 revisions and the original receipt and observations independently of the manifest. The receipt binds the archive and both profiles. All size declarations must match the archive's byte length. The Story 4.14 checklist digest comes from its [review index](../../../_bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/provisioning/review-index.json). Changing packet pins alone cannot replace those records.

Preflight JSON requires finite numbers and permits at most 128 levels of nesting. Digests use exactly `sha256:` followed by 64 lowercase hexadecimal digits. Supply each value once and use repository-relative pins without `..` segments. Use `--manifest` for a draft check or freeze, `--write-frozen` only with `--freeze`, and `--verify-frozen` only with its `--expected-digest`. An unreadable frozen file or bound input requires fresh review.

Run all commands from the repository root using `run-with-temp` and CPython 3.11+:

```bash
# 1. Verify the checked-in withheld preflight packet
run-with-temp python3 -B infrastructure/identity-event-exporter/preflight/verify_preflight.py

# 2. Run Story 4.29 (27 tests) and Story 4.30 preflight tests together
run-with-temp python3 -B -m unittest discover -s infrastructure/identity-event-exporter -p 'test_*.py' -v

# 3. Verify Story 4.29 build and replay byte-for-byte parity
run-with-temp bash -eu -c '
  c=infrastructure/identity-event-exporter
  python3 -B "$c/build.py" --output "$TMPDIR/c"
  for f in build-receipt.json isolated-offline.json staging-intended.json identity-event-exporter.pyz; do
    cmp "$TMPDIR/c/$f" "$c/evidence/$f"
  done
  "$TMPDIR/c/identity-event-exporter.pyz" demo --workspace "$TMPDIR/s" --evidence "$TMPDIR/o.json"
  cmp "$TMPDIR/o.json" "$c/evidence/observations.json"
  "$TMPDIR/c/identity-event-exporter.pyz" replay "$c/evidence/observations.json" --state "$TMPDIR/m.sqlite"
'

# 4. Verify Story 4.19 synthetic evidence and template baseline
run-with-temp python3 -B _bmad-output/specs/spec-identity-event-capture-lag-measurement/verify_synthetic_evidence.py

# 5. Verify Story 4.14 holds remain unchanged
run-with-temp python3 -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/provisioning/check_package.py
```

### Preparing binding evidence and the appointment

1. Copy the draft into an attempt packet. Set its `runId` and `attemptId` and name an accountable owner on each technical row. Fill each row's `binding.scope` with the same IDs and use the exact fields listed in `BINDING_FIELDS`. The source, exporter, sink, and monitor rows carry the same `provider` identity as their respective `providerIdentities` entry. Bind the independent destination and its path, both store IDs, the observer runtime, and the canonical digest of `evidenceDestinationAndPlacement` in the relevant rows. Preserve the healthy-path claim limit until the isolated exercise supplies primary-loss proof. [Required fields and claims](verify_preflight.py#L138)
2. Keep the ten historical pins from the draft and pin the new owner reports in `pinnedInputs`. Historical inputs cannot serve as current owner reports. Each row's `evidence` entry records the report `path`, `sha256`, accountable `owner`, attempt `scope`, `bindingSha256`, and the required claims that the report `covers`. Use the field names, the applicable `INTEGRATION_CLAIMS`, and `producer:<path>` for each claimed path on the effect and common-cut rows. Compute the two canonical JSON digests using UTF-8 bytes, sorted keys and compact separators `(",", ":")` with Python's default ASCII escaping. An owner may cite one report for several claims. The reviewer reads each report before clearing the row's `missingOfflineOwnerEvidence`. [Binding and evidence checks](verify_preflight.py)
3. Keep the pending request as historical evidence. The monitor owner and principal must be distinct from those of the operator, exporter, checkpoint publisher and cleanup owner. Include the exact `kmsKeyRef` in the sink placement map’s `kmsKeyArnsOrRefs`. Prepare a separate copy for the Administrator using schema `hexalith.story-430.monitor-appointment.v1` and status `APPOINTED`. Record the exact `runId`, `attemptId`, owner, principal, `ref:` credential reference and read-only permissions. Replace the resource patterns with the actual `realm` and `sinkPrefix`, add the `sourceId`, `issuer`, `sinkStoreId`, `checkpointStoreId`, `endpoint`, `bucket` and `kmsKeyRef`, and retain the excluded scopes and verdict boundary. The Administrator signs the exact file using the OpenSSH namespace `hexalith-s430-monitor-appointment`. Point the packet's `monitorAppointment.requestPath` at the signed record, match its status, owner and principal, and record the detached signature's `path` and `sha256` under `monitorAppointment.signature`. Pin both files. [Pending request](monitor-appointment-request.draft.json)

### Freezing and rehashing a complete manifest

Supply the independently approved OpenSSH Ed25519 public key from outside the packet repository. Use a retained output path for the exact reviewed manifest. Keep detached authorization row 13 unset.

```bash
run-with-temp python3 -B infrastructure/identity-event-exporter/preflight/verify_preflight.py \
  --manifest path/to/complete-manifest.json \
  --administrator-public-key /absolute/path/to/approved-administrator.pub \
  --freeze \
  --write-frozen /absolute/path/to/review/frozen-manifest.json

run-with-temp python3 -B infrastructure/identity-event-exporter/preflight/verify_preflight.py \
  --administrator-public-key /absolute/path/to/approved-administrator.pub \
  --verify-frozen /absolute/path/to/review/frozen-manifest.json \
  --expected-digest "sha256:<frozen-digest>"
```

Each freeze writes a new file. Rehash verifies the original bytes, all pinned inputs and the signed appointment. A changed input requires fresh review.
