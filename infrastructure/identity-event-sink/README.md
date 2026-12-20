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

## Reproducible verification

Use Linux and Python 3.11 or later. Run the commands from the repository root under `run-with-temp`. The [implementation notes](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prove-the-s3-sink-and-checkpoint-lineage-adapter-offline-plan.md#implementation-notes) retain the expected report digest independently of the generated bundle. Use a trusted copy of that plan when checking a different checkout.

Both captures cover event loss after commit, generation loss before commit, and head loss before and after commit. The unit suite separately exercises event loss before commit and generation loss after commit. Run both checks to cover all six outcomes.

Replay checks the dropped head response against the committed version and compares the prepared inventory with the publication after restart. The probes retain the stale and current validators, conditional request checksums, malformed receipts, marker history, truncated page and corrupted readback digests. The fixture joins its request threads on shutdown. The harness requires connection refusal and an empty workspace before recording successful cleanup.

```bash
# 1. Story 4.33 unit & integration suite (0 skips)
run-with-temp python3 -B -m unittest discover -s infrastructure/identity-event-sink -p 'test_*.py' -v

# 2. Verify retained captures, deterministic replay, report digest, and in-memory Story 4.30 handoff
plan=_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prove-the-s3-sink-and-checkpoint-lineage-adapter-offline-plan.md
digest=$(awk -F'`' '$2 == "infrastructure/identity-event-sink/evidence/report.json" {print $4}' "$plan")
run-with-temp python3 -B infrastructure/identity-event-sink/handoff.py --expected-digest "$digest"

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

These commands replace the retained captures and generate a new report digest. Run them in a disposable copy for experiments. For an intentional refresh, review the new report and update the four evidence digests in the plan before running the retained verification suite. Generation never updates the plan.

Generation and verification take an exclusive lock on the evidence directory. If publication stops between replacements, the next invocation restores the previous report and index from `.handoff-rollback.json` before proceeding. Keep the journal until recovery succeeds. This protects the report and index only. Finish both capture commands before starting publication.

```bash
run-with-temp python3 -B infrastructure/identity-event-sink/harness.py \
  --output infrastructure/identity-event-sink/evidence/ledger.json \
  --attempt-id s433-capture-a --bucket hx433-offline-bucket-a \
  --epoch epoch-a-01 --baseline baseline-a-01
run-with-temp python3 -B infrastructure/identity-event-sink/harness.py \
  --output infrastructure/identity-event-sink/evidence/comparison.json \
  --attempt-id s433-capture-b --bucket hx433-offline-bucket-b \
  --epoch epoch-b-02 --baseline baseline-b-02
run-with-temp python3 -B infrastructure/identity-event-sink/handoff.py --generate
```
