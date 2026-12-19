---
title: 'Story 4.33 · Prove the S3 sink and checkpoint-lineage adapter offline'
type: feature
ticket: 33
created: '2026-12-19'
status: built
baseline_revision: 'b9119f091e94408cbba7e8eee5acde4d8a79517c'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - infrastructure/identity-event-exporter/README.md
  - infrastructure/identity-event-exporter/evidence/staging-intended.json
  - infrastructure/identity-event-exporter/evidence/isolated-offline.json
  - infrastructure/identity-event-exporter/preflight/README.md
  - infrastructure/identity-event-exporter/preflight/attempt-manifest.draft.json
  - docs/contracts/attempt-store-v1.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-the-isolated-identity-event-measurement-preflight-offline.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/administrator-review-s430-measurement-preflight.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** R3, R15, C1, C2, C3

**Problem:** Story 4.30's preflight lacks offline S3 wire-protocol adapter and fenced checkpoint-publisher proof for rows 6 (`checkpoint-lineage-unproven`) and 7 (`durable-inventory-unproven`); Story 4.29 ran only on local SQLite.

**Approach:** Deliver an isolated pure-Python S3 wire-protocol adapter, fenced checkpoint publisher, fresh disposable local versioned S3 HTTP/XML fixture, deterministic replay verifier, and in-memory Story 4.30 handoff under `infrastructure/identity-event-sink/`, retaining two independent captures for Administrator review.

## Boundaries & Constraints

**Always:** Enforce `C1` (isolate under `infrastructure/identity-event-sink/`; zero vendor SDKs or edits in `src/`), `C2` (separate offline adapter claims from open live-custody bindings), and `C3` (isolation/non-functional guarantees). Disable PUT retries (`sdkWriteRetries=0`), treat ETags strictly as conditional validators while binding content to explicit SHA-256 digests, run scratch/fixtures under `run-with-temp` with zero surviving resources, and preserve `ownerReview: "pending"`, all 12 Story 4.30 gaps open, monitor pending, `runReady=false`, `ratifiedMaximumMs=null`, `frozenManifestSha256=null`, row #13 unset, and Story 4.14 Stage 1 strictly on HOLD (`17` access checks, Scaleway `fr-par` on HOLD, `replacementApproved=false`, `downstreamGatesOpen=false`).

**Never:** Touch `src/`, Story 4.29 (`4.29`, `infrastructure/identity-event-exporter/` + 5 `evidence/*`), Story 4.30 (`4.30`, `preflight/*`, 10 historical pins, monitor appointment, placement, freeze, row #13), Stories 4.31–4.32 (`4.31`, `4.32`, `infrastructure/identity-event-source/`), or Story 4.14 (`4.14`, `walkthrough-s414-stage1-successor/*`). Never contact live AWS/Scaleway accounts, hosted/shared buckets (`4.7`), live KMS/OpenBao (`4.15`), live measurement (`4.19`), ratification (`4.9`), staging deploy (`4.22`), or real credentials.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R3, C3 | Isolation & roles (AC1) | Foreign endpoint/port/bucket, out-of-prefix key, head PUT from object writer, PUT/DELETE from observer | Zero sockets opened to foreign targets; distinct capabilities enforce prefix and verb scope | Refuse pre-contact or HTTP 403 without store mutation |
| R15 | Creates, readback & paging (AC2) | Event/generation PUT (`If-None-Match: *`, SHA-256, `STANDARD`, SSE-KMS); empty/`"null"` `VersionId`; multi-page versions + delete markers | Valid PUTs return non-empty `VersionId` verified via exact `GetObject(versionId)` + SHA-256; `ListObjectVersions` walks `NextKeyMarker` + `NextVersionIdMarker` preserving delete markers | Refuse empty/`"null"` `VersionId`, digest mismatch, or truncated scan |
| R15 | Conflicts & uncertain writes (AC3) | `412`/`409` conflicts (including against a delete marker) and lost responses before/after commit on event, generation, and head PUTs (`sdkWriteRetries=0`) | Unique committed immutable versions reconcile cleanly; lost head acks walk prior `head.json` versions (accepting a committed transition even after a later takeover) | Halt fail-closed on unprovable outcome, content mismatch, or delete-marker conflict with zero duplicate PUTs |
| R15 | Genesis, restart & takeover (AC4) | Genesis `If-None-Match: *`; reinit and missing-head transitions; discard local state before commit, before head CAS, after head CAS; takeover, stale writer, older-head replay | Genesis succeeds once on empty prefix; restart recovers authoritative head & lineage from S3; takeover advances epoch via `If-Match`; replaying an older valid head cannot regress or fork lineage | Refuse reinit, missing head, stale epoch/ETag, reused writer token, or regressed head with history intact |
| R15 | Wrong versions & extras (AC5) | Generation/head referencing wrong `VersionId`, mismatched SHA-256, non-unique key version, delete marker, or unexplained prefix object | Publisher and independent read-only observer reject tampered/unexplained state | Hold frontier at last proven cut; fail closed |
| R3, C2 | Replay & 4.30 handoff (AC6) | Two independent captures (distinct prefixes/epochs); omitted, altered, or swapped records; in-memory `verify_preflight.py` for rows 6–7 + `providerIdentities.sink` | Captures replay identically; report covers all 11 row 6–7 claims and partitions 4 offline adapter fields from 9 open custody bindings while keeping all 12 Story 4.30 gaps withheld | Refuse missing, altered, swapped, or mismatched-digest captures; refuse pin or 4.14 hold drift |

</frozen-after-approval>

## Code Map

- `infrastructure/identity-event-exporter/common.py` (L9–25) -- Reuse canonical JSON (`encode`), raw 64-hex `digest`, `Refused`, `require` semantics; never edit.
- `infrastructure/identity-event-exporter/storage.py` (L21–150) & `exporter.py` (L10–156) -- Authoritative `HEAD_FIELDS`, `GENERATION_FIELDS`, `GENESIS`, `hx419/<run>/<attempt>/` keys, `head_history`, `verify_members`, and `Publisher` rules; mirror over S3 HTTP/XML without editing.
- `infrastructure/identity-event-exporter/observer.py` (L18–170) -- Read-only inventory, exact-version readback, and lineage non-regression invariants (`accepted-head-regressed`, `unexplained-object-version`); mirror without editing.
- `infrastructure/identity-event-exporter/preflight/verify_preflight.py` (L149–215, L1040–1260, L1291–1370) -- Import in memory (`verify_manifest`, `load_json_file`, `canonical_json_bytes`, `sha256_bytes`) for rows 6–7 (`BINDING_FIELDS`, `INTEGRATION_CLAIMS`, `PROVIDER_BINDINGS["sink"]`); never edit.
- `infrastructure/identity-event-source/v3/handoff.py` (L1–380) -- Sibling Story 4.32 pattern for two captures (`ledger.json`/`comparison.json`), atomic `report.json` + `preflight.json` (`--generate`, `--expected-digest`), and in-memory preflight check; never edit.
- `src/Hexalith.Platform.AttemptStore/S3AttemptObjectStore.cs` (L33–134) & `docs/contracts/attempt-store-v1.md` -- Reference for zero-retry S3 conflict/uncertain classification (`412`/`409` vs known refusals vs uncertain writes); read-only.

## Tasks & Acceptance

**Execution:**
- [x] `infrastructure/identity-event-sink/s3_fixture.py` -- Build disposable local S3 HTTP/XML server (`ThreadingHTTPServer` on `127.0.0.1:<ephemeral-port>`, per-run SQLite in `run-with-temp`) supporting path-style `PutObject`, `GetObject(versionId)`, paginated `ListObjectVersions`, role-separated capability auth (`object-writer`, `head-publisher`, `read-only-observer`, test-only `fault-admin`), conditional/checksum/SSE-KMS/storage-class headers, opaque ETags, deterministic fault hooks, and clean teardown -- Provides offline S3 target (AC1–AC5).
- [x] `infrastructure/identity-event-sink/adapter.py` -- Implement stdlib `http.client` role-separated S3 clients (`S3ObjectWriter`, `S3HeadPublisherClient`, `S3ReadOnlyObserver`), pre-contact isolation guard, zero-retry conditional PUTs, exact `VersionId` + SHA-256 readback, paginated version/delete-marker scan, `S3CheckpointPublisher` (genesis, fenced takeover/CAS, lost-ack head-history walk, empty-state recovery), and read-only observer -- Delivers Story 4.29 protocol over S3 wire semantics (AC1–AC5).
- [x] `infrastructure/identity-event-sink/harness.py` -- Run the full AC1–AC5 matrix against fresh disposable fixtures under `run-with-temp`, emitting sanitized captures with distinct attempt prefixes/epochs and asserting zero surviving fixture resources -- Generates reproducible captures (AC2–AC6).
- [x] `infrastructure/identity-event-sink/replay.py` -- Implement strict JSON parsing (no duplicate keys, non-finite floats, or deep nesting) and deterministic replay reproducing all publisher/observer decisions and post-takeover non-regression from both captures, refusing omission, alteration, or cross-run swaps -- Enforces R3 replay integrity (AC6).
- [x] `infrastructure/identity-event-sink/handoff.py` -- Generate/verify (`--generate`, `--expected-digest`) `report.json` (`hexalith.identity-sink.review.v1`) and `preflight.json` (`hexalith.story-433.fixture-handoff.v1`), partitioning all 11 row 6–7 claims and 4 offline adapter fields from the 9 open custody bindings, and verify the in-memory Story 4.30 draft via `verify_preflight.verify_manifest` -- Delivers Administrator handoff (AC6).
- [x] `infrastructure/identity-event-sink/evidence/{ledger.json,comparison.json,report.json,preflight.json}` & `infrastructure/identity-event-sink/README.md` -- Capture two independent runs, publish `report.json` + `preflight.json`, and document reproducible verification commands -- Retains offline review evidence (AC6).
- [x] `infrastructure/identity-event-sink/test_sink.py` -- Add `unittest` suite covering every matrix row (socket-spy isolation, role denials, wire headers, multi-page markers/delete markers, `412`/`409`/delete-marker conflicts, lost acks + post-takeover head recovery, 3 empty-state restarts, stale writers, older-head replay, wrong versions/extras, capture tamper/swap, and in-memory 4.30 handoff) -- Verifies AC1–AC6 with 0 skips.

**Acceptance Criteria:**
- R3, C3: WHEN running captures or tests, the harness shall keep all scratch under `run-with-temp`, leave zero surviving fixture sockets/files, and make zero connections outside the bound disposable fixture.
- R15, C2: WHEN replaying both retained captures and verifying `handoff.py`, every row 6–7 claim and adapter field shall match exact observed wire decisions while leaving all 9 custody bindings open and all 12 Story 4.30 gaps, 10 pins, 5 Story 4.29 artifacts, and Story 4.14 holds intact.

## Implementation Notes

- Implemented isolated pure-Python stdlib S3 sink adapter, disposable versioned S3 HTTP/XML fixture, capture harness, strict deterministic replay verifier, Administrator handoff generator/verifier, README, retained captures, and `unittest` suite under `infrastructure/identity-event-sink/`.
- Loaded `infrastructure/identity-event-exporter/preflight/verify_preflight.py` via `importlib.util.spec_from_file_location` in `handoff.py` so `sys.path` is never polluted with `infrastructure/identity-event-exporter/` (avoiding `harness` module name shadowing).
- Retained artifact digests:
  - `infrastructure/identity-event-sink/evidence/report.json`: `sha256:1ec244a5de8638680606dda4a89adb453b1de49afa80b76af6b14e5c8cb2d6cb`
  - `infrastructure/identity-event-sink/evidence/preflight.json`: `sha256:fc94d73ef63b9b4db51bbafe9f7cc16595da33612fdcdc20fceee179f995e5fb`
  - `infrastructure/identity-event-sink/evidence/ledger.json`: `sha256:58e8926d10edbbf9336ccb309b78a8531aaaf87fc5e1c74eb69a52dbfce21526`
  - `infrastructure/identity-event-sink/evidence/comparison.json`: `sha256:946a72b2708f5912dba28bf84d113cf12218c355023d45ea30565c54b814d97f`
  - `infrastructure/identity-event-sink/adapter.py`: `sha256:926a7f4b0d2a00d67ac0ebcddabea1f230436b686710db0ad158c45633aab7f5`
- Verification results (2026-12-19, post-review fixes, under `run-with-temp`):
  - Story 4.33 `unittest` suite: 23 passed, 0 skips.
  - `handoff.py --expected-digest sha256:1ec244a5de8638680606dda4a89adb453b1de49afa80b76af6b14e5c8cb2d6cb`: passed (both captures replayed identically, `provider-identity-unbound:sink` cleared in-memory, 11 claims + 4 offline adapter fields partitioned from 9 open custody bindings, all 12 Story 4.30 gaps withheld, Story 4.14 holds intact).
  - `verify_preflight.py`: `WITHHELD_INCOMPLETE_EVIDENCE`, 10 verified pins, 12 unresolved bindings, holds intact.
  - Story 4.29 + 4.30 `unittest` suite: 61 passed, 0 skips.
  - Story 4.29 `build.py` + `demo` + `replay`: byte-for-byte match across all 5 artifacts, 7 observations reconciled.
  - Story 4.19 `verify_synthetic_evidence.py`: 30/30 fixture verdicts matched, 13 template prerequisites unresolved.
  - Story 4.14 `check_package.py`: 20 inputs checked, 8 synthetic version cases passed, 17 planned denials, 0 live tests, Stage 1 held.

## Plan Change Log

## Review Triage Log

Quick review (pass 1) classified 4 high, 3 medium, 0 low, 0 false, and 0 maybe-false findings.

| Verdict | Route | Evidence and action |
| --- | --- | --- |
| High | Patch | `replay.py` (`_replay_checked`, `compare_captures`) left recorded proof fields (`generationRef`, `reconciledGenerationRef`, `headRef`, `lostEventAck.reconciledRef`, `lostGenBeforeCommit.key`, `putProof.etag`, `snap.headVersion == replayedHeadVersion`, `conflict-409` `reconciledRef` version/sha256, `rogueKey` presence in inventory) and `negativeProbes` version-ID disjointness unchecked. Add strict verification for all of them in `replay.py` and cover tamper/swap cases in `test_sink.py`. |
| High | Patch | `adapter.py` (`S3CheckpointPublisher.publish`), `harness.py` (Probes 6, 7, 9), and `test_sink.py` allowed `publish()` to advance `head.json` when unexplained prefix objects or stray delete markers existed, and omitted `publish()` assertions in Probe 9 / `test_sink.py` plus tampered-`sha256` head checks. Enforce prefix-wide unexplained-object and delete-marker refusal in `S3CheckpointPublisher.publish()`, exercise `publisher.publish()` on extra objects/delete markers in `harness.py` and `test_sink.py`, and add a head tampered-`sha256` test. |
| Medium | Patch | `adapter.py` (`document`, `CapturedVersionView.__init__`, `S3AuditObserver.collect`) let non-finite JSON constants (`NaN`/`Infinity`) and non-ASCII bytes raise raw `ValueError`/`UnicodeError` instead of failing closed with `Refused`. Reject non-finite JSON constants inside `document()` and convert ASCII encode/decode errors to `Refused` in `collect()` and `CapturedVersionView.__init__`, with unit tests. |
| High | Patch | `s3_fixture.py` (`_handle_put`) returned 412 on `If-None-Match: *` over a delete marker instead of Amazon S3's 200-creates-new-version semantics (matching Story 4.29 `storage.py`), leaving the post-200 `require_unique_version` delete-marker refusal and `head.json` `If-Match` 412-against-delete-marker path untested. Fix `s3_fixture.py` to match S3 semantics (plus an explicit `conflict-412` fault rule to also inject 412 against a delete marker), update `harness.py` Probe 2 / `replay.py`, and test all three delete-marker conflict paths in `test_sink.py`. |
| High | Patch | `adapter.py` (`S3CheckpointPublisher.initialize`) issued `put_head_genesis` before validating `source_scope` (poisoning the prefix on invalid scope) and checked `latest.body != genesis_bytes` before walking `self.history()` on `Uncertain` (failing genesis recovery after a concurrent takeover). Validate `source_scope` before PUT, walk `self.history()` in `except Uncertain`, and add unit tests in `test_sink.py`. |
| Medium | Patch | `adapter.py` (`S3AuditObserver.collect`) did not re-read `head.json` after scanning inventory/exact versions (unlike Story 4.29 `observer.py`), misclassifying benign concurrent head updates as `unexplained-object-version`. Re-read `head.json` after the scan and raise `Refused("observation-overlapped-change")` if it changed, with a unit test. |
| Medium | Patch | `adapter.py` (`S3TargetScope.__post_init__`, `_valid_version_id`) accepted broad/non-canonical prefixes (`hx419/`, `hx419/run/./attempt/`) and whitespace-padded `" null "`. Enforce exact `hx419/<run>/<attempt>/` (`identifier` segments) in `S3TargetScope` and reject leading/trailing whitespace in `_valid_version_id`, with unit tests. |

## Design Notes

- **Sibling layout (`infrastructure/identity-event-sink/`):** Mirrors Stories 4.31–4.32 (`infrastructure/identity-event-source/`) so Story 4.29 `build.py` `FILES`, Story 4.30 `unittest discover` (61 tests), and Story 4.31/4.32 disk hashes stay untouched.
- **Stdlib S3 HTTP/XML fixture:** No `boto3`/`moto` or S3 container image is installed, and Decision 2026-12-19 delegates local fixture choice to this plan. Python stdlib (`http.server`, `http.client`, `xml.etree.ElementTree`, `sqlite3`) requires no network pulls, keeps `src/` vendor-free (`C1`), exercises real S3 headers/XML (`If-None-Match`, `If-Match`, `x-amz-checksum-sha256`, `x-amz-storage-class: STANDARD`, `x-amz-server-side-encryption: aws:kms`, `x-amz-version-id`, `NextKeyMarker`, `NextVersionIdMarker`, `<DeleteMarker>`), and supports exact post-commit socket-drop / post-takeover fault injection with `sdkWriteRetries=0`.
- **Story 4.30 row 6–7 `covers` partition:** `providerIdentities.sink` pins `infrastructure/identity-event-sink/adapter.py`. Row 6 `covers` includes offline fields (`headProtocol`, `generationLineage`) + 5 claims (`lost-event-and-head-acks`, `empty-local-state-restart`, `stale-writers`, `wrong-versions`, `fenced-takeover`), omitting `checkpointStoreId` (`owner-proof-missing:checkpointStoreId`). Row 7 `covers` includes offline fields (`provider`, `durableCommit`) + 6 claims (`checksum-bound-conditional-create`, `exact-version-readback`, `version-and-delete-marker-pagination`, `fenced-head-publication`, `conditional-conflicts`, `uncertain-writes`), omitting the 9 open custody bindings (`sinkStoreId`, `checkpointStoreId`, `account`, `region`, `endpoint`, `bucket`, `prefix`, `kmsKeyRef`, `retention`) so `verify_preflight.py` clears `provider-identity-unbound:sink` while keeping `unresolvedCount == 12` and naming all 9 open custody fields plus `missing-offline-owner-evidence`.

## Verification

**Commands:**
- `run-with-temp python3 -B -m unittest discover -s infrastructure/identity-event-sink -p 'test_*.py' -v` -- expected: all Story 4.33 tests pass, 0 skips.
- `run-with-temp python3 -B infrastructure/identity-event-sink/handoff.py --expected-digest "$(sha256sum infrastructure/identity-event-sink/evidence/report.json | awk '{print "sha256:"$1}')"` -- expected: exits 0, both captures replay identically, digests match (also verify verbatim digest recorded in Implementation Notes), and in-memory Story 4.30 handoff keeps all 12 gaps withheld.
- `run-with-temp python3 -B infrastructure/identity-event-exporter/preflight/verify_preflight.py` -- expected: exits 0, `WITHHELD_INCOMPLETE_EVIDENCE`, 10 pins, 12 unresolved bindings, holds intact.
- `run-with-temp python3 -B -m unittest discover -s infrastructure/identity-event-exporter -p 'test_*.py' -v` -- expected: 61 passed (27 Story 4.29 + 34 Story 4.30), 0 skips.
- `run-with-temp bash -eu -c 'c=infrastructure/identity-event-exporter; python3 -B "$c/build.py" --output "$TMPDIR/c"; for f in build-receipt.json isolated-offline.json staging-intended.json identity-event-exporter.pyz; do cmp "$TMPDIR/c/$f" "$c/evidence/$f"; done; "$TMPDIR/c/identity-event-exporter.pyz" demo --workspace "$TMPDIR/s" --evidence "$TMPDIR/o.json"; cmp "$TMPDIR/o.json" "$c/evidence/observations.json"; "$TMPDIR/c/identity-event-exporter.pyz" replay "$c/evidence/observations.json" --state "$TMPDIR/m.sqlite"'` -- expected: exits 0, byte-for-byte match.
- `run-with-temp python3 -B _bmad-output/specs/spec-identity-event-capture-lag-measurement/verify_synthetic_evidence.py` -- expected: exits 0, 30 fixture verdicts match, 13 template bindings unresolved, holds unchanged.
- `run-with-temp python3 -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/provisioning/check_package.py` -- expected: exits 0, 17 planned denials, 0 live checks, Stage 1 held.
