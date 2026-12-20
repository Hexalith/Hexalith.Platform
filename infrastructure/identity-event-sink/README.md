# Story 4.33 offline S3 sink and checkpoint-lineage adapter proof

This isolated directory proves the S3 wire-protocol adapter and fenced checkpoint-lineage publisher offline for Story 4.30 rows 6 (`checkpoint-lineage-unproven`) and 7 (`durable-inventory-unproven`) using only Python's standard library (`http.server`, `http.client`, `xml.etree.ElementTree`, `sqlite3`). Zero vendor SDKs or edits touch `src/` (`C1`).

## Scope and preserved holds

- **Owner review:** `ownerReview: "pending"`. All 12 Story 4.30 technical bindings remain unresolved, `freezeStatus` stays `WITHHELD_INCOMPLETE_EVIDENCE`, `runReady` stays `false`, `ratifiedMaximumMs` stays `null`, `frozenManifestSha256` stays `null`, the independent monitor appointment stays pending, and detached row #13 (`separate-authorization-absent`) remains unset.
- **Offline vs custody partition (`C2`):** `providerIdentities.sink` pins [`adapter.py`](adapter.py). Row 6 `covers` records offline fields (`headProtocol`, `generationLineage`) plus all 5 integration claims (`lost-event-and-head-acks`, `empty-local-state-restart`, `stale-writers`, `wrong-versions`, `fenced-takeover`), leaving `checkpointStoreId` open (`owner-proof-missing:checkpointStoreId`). Row 7 `covers` records offline fields (`provider`, `durableCommit`) plus all 6 integration claims (`checksum-bound-conditional-create`, `exact-version-readback`, `version-and-delete-marker-pagination`, `fenced-head-publication`, `conditional-conflicts`, `uncertain-writes`), leaving all 9 live custody bindings (`account`, `bucket`, `checkpointStoreId`, `endpoint`, `kmsKeyRef`, `prefix`, `region`, `retention`, `sinkStoreId`) open.
- **Story 4.14 and live boundaries (`C3`):** Story 4.14 Stage 1 and Scaleway `fr-par` remain strictly on `HOLD` (`17` outstanding access checks, `replacementApproved=false`, `downstreamGatesOpen=false`). No live AWS/Scaleway accounts, hosted/shared buckets, live KMS/OpenBao custody, live measurements, ratifications, staging deployments, or real credentials are contacted.
- **Unmodified baselines:** Story 4.29 (`infrastructure/identity-event-exporter/` and its 5 `evidence/*` files), Story 4.30 (`preflight/*` and its 10 historical pins), Stories 4.31–4.32 (`infrastructure/identity-event-source/`), and Story 4.14 (`walkthrough-s414-stage1-successor/`) remain untouched on disk.

## Components

| File | Purpose |
| --- | --- |
| [`s3_fixture.py`](s3_fixture.py) | Disposable loopback `127.0.0.1:<ephemeral-port>` S3 HTTP/XML server backed by per-run SQLite under `run-with-temp`, enforcing role-separated capability auth (`object-writer`, `head-publisher`, `read-only-observer`, test-only `fault-admin`), `If-None-Match: *` / `If-Match`, SHA-256 checksums, `STANDARD`, SSE-KMS, opaque ETags, paginated `ListObjectVersions` with `<DeleteMarker>` entries, deterministic fault hooks, and clean teardown. |
| [`adapter.py`](adapter.py) | Pure-Python stdlib role-separated S3 clients (`S3ObjectWriter`, `S3HeadPublisherClient`, `S3ReadOnlyObserver`), pre-contact isolation guard (`S3TargetScope`), zero-retry (`sdkWriteRetries=0`) conditional creates and CAS updates, exact `GetObject(versionId)` + SHA-256 readback, paginated version/delete-marker scan, `S3CheckpointPublisher`, stateless `S3Exporter`, and independent `S3AuditObserver`. |
| [`harness.py`](harness.py) | Executes the full AC1–AC5 matrix against fresh disposable fixtures under `run-with-temp`, verifies zero surviving sockets/files after every teardown, and emits sanitized captures. |
| [`replay.py`](replay.py) | Strict JSON parser (rejects duplicate keys, non-finite floats, and nesting `>= 128`) and deterministic offline replay reproducing every publisher/observer decision and post-takeover non-regression from both captures while refusing omission, alteration, or cross-run swaps. |
| [`handoff.py`](handoff.py) | Generates and verifies (`--generate`, `--expected-digest`) [`evidence/report.json`](evidence/report.json) (`hexalith.identity-sink.review.v1`) and [`evidence/preflight.json`](evidence/preflight.json) (`hexalith.story-433.fixture-handoff.v1`), exercising the checked-in Story 4.30 draft strictly in memory via `verify_preflight.verify_manifest`. |
| [`test_sink.py`](test_sink.py) | `unittest` suite covering every AC1–AC6 matrix row with zero skips. |
| [`evidence/`](evidence/) | Two independent captures (`ledger.json`, `comparison.json`) with distinct prefixes/epochs/buckets, plus `report.json` and `preflight.json`. |

## Capture v3

The harness and replay accept only `hexalith.identity-sink.capture.v3`. Each capture uses twelve disposable fixtures for one main lineage and eleven probes. The report and handoff remain v1. To review a historical v1 or v2 capture, use the matching Git revision.

- Each observation includes the validated bucket, version inventory, page boundaries and exact readbacks. The harness separates writer operations from subsequent observer reads. It retains only selected synthetic request fields, checksums, conditions, receipts and fault outcomes. No authorization headers or capability tokens are exported.
- Replay checks the captured digests of the local harness, fixture and adapter, reconstructs the five source cuts and verifies conditional writes against the observed versions and predecessor ETags. It checks all six event, generation and head drops before and after commit, including the exact head recovered after takeover. The fixture logs the takeover callback's completed PUT before recording the interrupted PUT.
- Replay validates the evidence for each refusal as well as the refusal code. A prepared generation must survive restart unchanged. A rollback observation may select the older head but must preserve every inventory entry and body.
- Semantic checks alone cannot authenticate a capture. Verify the retained report against the independently recorded digest in the story plan. Hashing the current local report only checks consistency.

## Handoff and recovery

The sink checks the approved Story 4.30 draft digest before assigning the scope or enriching rows 6 and 7 in memory. The index lists all 14 inputs, comprising the ten historical pins plus the two captures, adapter and report. The report also records the draft and the source files used for verification. A change to the draft requires review before updating its independent pin.

Both publication and takeover recheck each accepted generation against its sealed source cut and exact event versions. The prefix scan must include every referenced version. It allows valid preparations and partial next-cut writes left by an interrupted writer. Each truncated page must continue from its last raw entry, including when a key filter hides that entry.

The report credits only claims supported by replay of both captures. A `proven` timeline entry can mean the observer still verifies a previous checkpoint after an operation failed. Read the corresponding claim for the attempted operation and its outcome.

On Linux, `--generate` takes an exclusive lock on the evidence directory. Verification takes a shared lock. Publication installs the report before the index so Story 4.30 can read the exact bytes. After verifying both files, the generator checks for cancellation one last time. Cancellation detected by that check rolls back the pair. A signal received after the check can still result in successful publication, even if the recovery record is still present. Removing the recovery record commits the verified pair and the generator returns its digest.

The only publication state beside the outputs is the durable prior pair in `.handoff-recovery.json` and the same-filesystem rename slot `.handoff-install`. If interrupted, rerun `--generate` to recover before publishing. Verification refuses a pending recovery. If recovery fails, preserve the record and correct the filesystem error before retrying. Readers that bypass the lock may see a partial pair. Regenerate captures separately, with no concurrent publication. Recovery covers the report and index only.

## Reproducible verification

Run all commands from the repository root under `run-with-temp`:

```bash
# 1. Story 4.33 unit & integration suite (0 skips)
run-with-temp python3 -B -m unittest discover -s infrastructure/identity-event-sink -p 'test_*.py' -v

# 2. Verify retained captures, deterministic replay, report digest, and in-memory Story 4.30 handoff
plan=_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prove-the-s3-sink-and-checkpoint-lineage-adapter-offline-plan.md
pin=$(awk -F'`' '$2 == "infrastructure/identity-event-sink/evidence/report.json" {print $4}' "$plan")
run-with-temp python3 -B infrastructure/identity-event-sink/handoff.py --expected-digest "$pin"

# 3. Verify Story 4.30 withheld preflight remains intact
run-with-temp python3 -B infrastructure/identity-event-exporter/preflight/verify_preflight.py

# 4. Verify Story 4.29 (27) + Story 4.30 (34) tests remain untouched (61 passed, 0 skips)
run-with-temp python3 -B -m unittest discover -s infrastructure/identity-event-exporter -p 'test_*.py' -v

# 5. Verify Story 4.29 build and replay byte-for-byte parity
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

# 6. Verify Story 4.19 synthetic evidence baseline
run-with-temp python3 -B _bmad-output/specs/spec-identity-event-capture-lag-measurement/verify_synthetic_evidence.py

# 7. Verify Story 4.14 Stage 1 holds remain unchanged
run-with-temp python3 -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/provisioning/check_package.py
```

### Regenerating fresh captures and review artifacts

Recapture both runs when the harness, fixture or adapter changes. Run the commands as one chain so generation requires two successful captures. If either capture fails, rerun the entire chain. Review the new report and its digest before refreshing the retained pins in the story plan and test suite. A freshly generated packet cannot pass verification against a different approved digest.

```bash
run-with-temp python3 -B infrastructure/identity-event-sink/harness.py \
  --output infrastructure/identity-event-sink/evidence/ledger.json \
  --attempt-id s433-capture-a --bucket hx433-offline-bucket-a \
  --epoch epoch-a-01 --baseline baseline-a-01 &&
run-with-temp python3 -B infrastructure/identity-event-sink/harness.py \
  --output infrastructure/identity-event-sink/evidence/comparison.json \
  --attempt-id s433-capture-b --bucket hx433-offline-bucket-b \
  --epoch epoch-b-02 --baseline baseline-b-02 &&
run-with-temp python3 -B infrastructure/identity-event-sink/handoff.py --generate
```
