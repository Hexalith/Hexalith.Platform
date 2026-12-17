# Story 4.30 offline measurement preflight packet

This directory holds the value-free Story 4.30 offline preflight packet and stdlib-only verifier for Story 4.19's isolated identity-event capture-lag measurement. Keeping preflight artifacts under `infrastructure/identity-event-exporter/preflight/` leaves Story 4.29's `FILES` list in [`../build.py`](../build.py) untouched so the accepted `.pyz` archive and evidence files reproduce byte for byte.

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
| [`verify_preflight.py`](verify_preflight.py) | Stdlib-only offline verifier, canonical sorted-key freezer, and independent rehasher enforcing duplicate-key refusal, pinned-input digests, monitor independence, 12-binding completeness/withholding, evidence-destination placement independence, Story 4.14 holds, canonical freeze digests, and changed-input invalidation. |
| [`test_preflight.py`](test_preflight.py) | `unittest` suite exercising the checked-in draft plus synthetic fixtures for monitor separation, single-item withholding, placement independence, canonical freeze/rehash, authority/hold guards, and 1-byte tamper invalidation. |
| [`administrator-review-s430-measurement-preflight.md`](../../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/administrator-review-s430-measurement-preflight.md) | Administrator review brief summarizing the Story 4.29 candidate, all 12 bindings, pending monitor appointment, placement reconciliation, and held gates. |

## Usage and verification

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

### Freezing and rehashing a complete manifest

Once all 12 technical bindings, owner evidence digests, placement independence proof, and the Administrator's independent monitor appointment are supplied on a complete manifest (with detached row #13 still unset):

```bash
# Emit canonical frozen bytes and SHA-256 digest (refuses if any single gap remains)
run-with-temp python3 -B infrastructure/identity-event-exporter/preflight/verify_preflight.py \
  --manifest path/to/complete-manifest.json \
  --freeze \
  --write-frozen "$TMPDIR/frozen-manifest.json"

# Independently rehash frozen bytes and re-verify every pinned input on disk
run-with-temp python3 -B infrastructure/identity-event-exporter/preflight/verify_preflight.py \
  --verify-frozen "$TMPDIR/frozen-manifest.json" \
  --expected-digest "sha256:<frozen-digest>"
```

Any 1-byte mutation to the frozen manifest or to any pinned input file fails closed with `fresh-review-required`, invalidating prior review.
