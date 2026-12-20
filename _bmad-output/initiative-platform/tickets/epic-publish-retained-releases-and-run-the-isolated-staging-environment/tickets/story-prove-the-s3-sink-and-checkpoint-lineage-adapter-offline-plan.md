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
  - `infrastructure/identity-event-sink/evidence/report.json`: `sha256:60469ade515b323a1f5e4a1d3b3de487e31c3791964ddbeafb214d17c8349713`
  - `infrastructure/identity-event-sink/evidence/preflight.json`: `sha256:074d07c93a3178fc1e737f71b9e3e476abe3bc3e7d10ee00f17cfac04298d4c7`
  - `infrastructure/identity-event-sink/evidence/ledger.json`: `sha256:17d28f6f1c8e034ecf9f43a59d0f90725430557d590c85e4a910e153b8a5b2fc`
  - `infrastructure/identity-event-sink/evidence/comparison.json`: `sha256:f62985bd72151f97582e1f9f9d8e4c69c7c90c1f95e0c55ede03c55e8050c579`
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
- Use the [retained verification command](../../../../../infrastructure/identity-event-sink/README.md#reproducible-verification) with the report digest in Implementation Notes. Both captures must replay identically and all 12 Story 4.30 gaps must remain withheld.
- `run-with-temp python3 -B infrastructure/identity-event-exporter/preflight/verify_preflight.py` -- expected: exits 0, `WITHHELD_INCOMPLETE_EVIDENCE`, 10 pins, 12 unresolved bindings, holds intact.
- `run-with-temp python3 -B -m unittest discover -s infrastructure/identity-event-exporter -p 'test_*.py' -v` -- expected: 61 passed (27 Story 4.29 + 34 Story 4.30), 0 skips.
- `run-with-temp bash -eu -c 'c=infrastructure/identity-event-exporter; python3 -B "$c/build.py" --output "$TMPDIR/c"; for f in build-receipt.json isolated-offline.json staging-intended.json identity-event-exporter.pyz; do cmp "$TMPDIR/c/$f" "$c/evidence/$f"; done; "$TMPDIR/c/identity-event-exporter.pyz" demo --workspace "$TMPDIR/s" --evidence "$TMPDIR/o.json"; cmp "$TMPDIR/o.json" "$c/evidence/observations.json"; "$TMPDIR/c/identity-event-exporter.pyz" replay "$c/evidence/observations.json" --state "$TMPDIR/m.sqlite"'` -- expected: exits 0, byte-for-byte match.
- `run-with-temp python3 -B _bmad-output/specs/spec-identity-event-capture-lag-measurement/verify_synthetic_evidence.py` -- expected: exits 0, 30 fixture verdicts match, 13 template bindings unresolved, holds unchanged.
- `run-with-temp python3 -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/provisioning/check_package.py` -- expected: exits 0, 17 planned denials, 0 live checks, Stage 1 held.

## Code Review

### 2026-12-19 (Group 1: `adapter.py`, `s3_fixture.py`)

> **Code review complete.** 1 `decision-needed`, 34 `patch`, 0 `defer`, 6 rejected.

- [ ] [Review][Patch] Align `GetObject` `x-amz-checksum-mode: ENABLED` and `PutObject`/`GetObject` absent-or-`STANDARD` `x-amz-storage-class` responses with documented Amazon S3 wire semantics (resolved from Decision Option 1) [infrastructure/identity-event-sink/adapter.py:273-321, 516; infrastructure/identity-event-sink/s3_fixture.py:601, 672-673]
- [ ] [Review][Patch] Malformed `preparedAt` in uncommitted generations crashes publisher and observer instead of refusing [infrastructure/identity-event-sink/adapter.py:949-951, 1157-1159]
- [ ] [Review][Patch] `S3Exporter.prepare_next()` accepts epoch-0 genesis fence and permanently bricks the attempt prefix [infrastructure/identity-event-sink/adapter.py:988-990]
- [ ] [Review][Patch] `S3Exporter.prepare_next()` writes immutable objects before validating cut horizon, scope, and monotonic records [infrastructure/identity-event-sink/adapter.py:986-1023]
- [ ] [Review][Patch] `head_history()` allows non-adjacent writer token reuse across takeovers (`A -> B -> A`) [infrastructure/identity-event-sink/adapter.py:758-762]
- [ ] [Review][Patch] Truncated HTTP response body raises plain `Refused` instead of `Uncertain`, skipping PUT reconciliation [infrastructure/identity-event-sink/adapter.py:255-260]
- [ ] [Review][Patch] Python `bool`/`int` equality bypass accepts JSON booleans for revision, genesis, horizon, and config integers [infrastructure/identity-event-sink/adapter.py:144, 154, 724, 744, 1097]
- [ ] [Review][Patch] `_parse_loopback_endpoint()` raises unhandled `ValueError` on out-of-range/non-numeric port or malformed IPv6 brackets [infrastructure/identity-event-sink/adapter.py:117-131]
- [ ] [Review][Patch] Transient read/inventory errors or missing readback during write reconciliation in `create_immutable()` and `_cas()` raise plain `Refused` instead of `Uncertain` [infrastructure/identity-event-sink/adapter.py:641-652, 847-856]
- [ ] [Review][Patch] Unbounded pagination loop in `_S3RoleClient.inventory_pages()` on truncated empty or `for_key`-filtered pages [infrastructure/identity-event-sink/adapter.py:357-449]
- [ ] [Review][Patch] Missing XML envelope/prefix/`..` validation and `IsLatest` consistency checks in `inventory_pages()` [infrastructure/identity-event-sink/adapter.py:381-432]
- [ ] [Review][Patch] Versioned `GET` omits `vid == version` check on `404`/`405` delete-marker responses [infrastructure/identity-event-sink/adapter.py:293-306]
- [ ] [Review][Patch] `_S3RoleClient.get()` accepts HTTP `200` carrying `x-amz-delete-marker: true` as a live object [infrastructure/identity-event-sink/adapter.py:305-315]
- [ ] [Review][Patch] `S3Exporter.__init__()` does not verify `object_writer.scope == publisher.client.scope` [infrastructure/identity-event-sink/adapter.py:972-984]
- [ ] [Review][Patch] `event_object()` does not validate `key`, and `object-writer` accepts bare `events/` or `generations/` directory keys [infrastructure/identity-event-sink/adapter.py:93-94, 564-565; infrastructure/identity-event-sink/s3_fixture.py:389]
- [ ] [Review][Patch] `CapturedVersionView.__init__()` raises unhandled `KeyError`/`TypeError`, coerces string `"false"` to `True`, and omits `..`/live-ETag checks [infrastructure/identity-event-sink/adapter.py:1049-1071]
- [ ] [Review][Patch] `reconcile_snapshot()` allows negative or non-int `historical["horizon"]`, indexing `accepted` from the end [infrastructure/identity-event-sink/adapter.py:1133-1137]
- [ ] [Review][Patch] Fixture `_handle_put()` consumes armed `conflict-409`/`conflict-412` fault before checking DB conflict state [infrastructure/identity-event-sink/s3_fixture.py:449-500]
- [ ] [Review][Patch] Fixture `_handle_put()` consumes `post_fault` outside `self._lock`, creating a race on concurrent PUTs [infrastructure/identity-event-sink/s3_fixture.py:521]
- [ ] [Review][Patch] Missing header-injection/whitespace/control-char validation on `kms_key_ref`, `role`, `token`, and `if_match` [infrastructure/identity-event-sink/adapter.py:151, 218-223, 472]
- [ ] [Review][Patch] Verification gap: `S3CheckpointPublisher._cas()` `412`/`409` conflict reconciliation and `head-cas-conflict` path untested [infrastructure/identity-event-sink/adapter.py:843-857]
- [ ] [Review][Patch] Verification gap: `S3CheckpointPublisher.publish()` direct fence, epoch-0, predecessor, and successor-horizon preconditions untested [infrastructure/identity-event-sink/adapter.py:886-899, 684-698]
- [ ] [Review][Patch] Verification gap: unaccepted `generations/` validation in `_verify_prefix_inventory()` and `reconcile_snapshot()` untested [infrastructure/identity-event-sink/adapter.py:947-962, 1155-1171]
- [ ] [Review][Patch] Verification gap: exact-version delete-marker readback (HTTP 405) and generation/head referencing a delete marker untested [infrastructure/identity-event-sink/adapter.py:303-306, 608-617; infrastructure/identity-event-sink/s3_fixture.py:615-635]
- [ ] [Review][Patch] Verification gap: `S3CheckpointPublisher.initialize()` `drop-before-commit` (`genesis-write-unresolved`) and concurrent `Conflict` race untested [infrastructure/identity-event-sink/adapter.py:811-819]
- [ ] [Review][Patch] Verification gap: fixture cross-role token binding and `object-writer` create-only (`If-Match`/unconditional PUT) denials untested [infrastructure/identity-event-sink/s3_fixture.py:226-232, 388-392]
- [ ] [Review][Patch] Unsanitized S3 XML `<Code>` interpolated verbatim into refusal reasons [infrastructure/identity-event-sink/adapter.py:107-114]
- [ ] [Review][Patch] Duplicate HTTP response headers silently overwritten in `_S3RoleClient._request()` [infrastructure/identity-event-sink/adapter.py:254]
- [ ] [Review][Patch] Missing ETag consistency check against inventory in `create_immutable()` recovery and `_verify_prefix_inventory()` [infrastructure/identity-event-sink/adapter.py:649-652, 944-949]
- [ ] [Review][Patch] `reconcile_snapshot()` uses `recs.get(k) == ev`, missing key deletion if a prior value were `None` [infrastructure/identity-event-sink/adapter.py:1099-1103]
- [ ] [Review][Patch] `S3ReadOnlyObserver` inherits `_put_once()` without overriding it to fail closed [infrastructure/identity-event-sink/adapter.py:540-550]
- [ ] [Review][Patch] HTTP framing hygiene in fixture `_handle_put()` (pre-auth read, missing `Content-Length`/`Transfer-Encoding`/short-read checks) and `Content-Length: 0` on `GET` [infrastructure/identity-event-sink/s3_fixture.py:354-366; infrastructure/identity-event-sink/adapter.py:246]
- [ ] [Review][Patch] Fixture lifecycle/logging hygiene (`mkdtemp` leak on init error, missing `400`/mislabeled `DELETE` wire-log entries, `inject_*` key validation) [infrastructure/identity-event-sink/s3_fixture.py:98-137, 298-355, 693-741, 787-804]
- [ ] [Review][Patch] `LocalVersionedS3Fixture.__init__()` allows `default_max_keys > 1000` or boolean `True` [infrastructure/identity-event-sink/s3_fixture.py:93-94]
- [ ] [Review][Patch] `LocalVersionedS3Fixture._consume_fault()` executes `FaultRule` with `remaining <= 0` once before removal [infrastructure/identity-event-sink/s3_fixture.py:173-186]

#### Rejected

- `R14` (`low`): `S3AuditObserver.collect()` only re-checks `head.json` — torn non-head reads already fail closed without advancing frontier, mirrors Story 4.29 `observer.py`, and re-scanning full inventory adds unnecessary complexity.
- `R23` (`low`): Redundant S3 readbacks in `_verify_prefix_inventory()` — zero correctness impact on local fixtures, and refactoring alters captured wire counts without fixing a defect.
- `R48` (`false`): Companion Story 4.33 files missing from Group 1 diff — artifact of user-selected Group 1 chunking; `harness.py`, `replay.py`, `handoff.py`, `test_sink.py`, `README.md`, and `evidence/*` exist in commit `043cdad1` and are queued for Groups 2–4.
- `R49` (`false`): Custom capability auth, loopback-only HTTP, and stdlib no-SDK design — explicitly approved by Story 4.33 Decision 2026-12-19 and the frozen plan; live AWS/Scaleway custody and transport remain open in Story 4.30 Row 7.
- `R53` (`false`): `If-None-Match: *` returning 200 over a delete marker without a fault hook — intentional Amazon S3 semantics matching Story 4.29 `storage.py` and pass-1 review triage log.
- `R54` (`false`): Caller-provided `workspace` lifecycle in `LocalVersionedS3Fixture` — `close()` cleanly deletes `s3_versions.sqlite` while leaving caller-owned directory cleanup to the caller's `TemporaryDirectory` context manager.

### 2026-12-20 (Group 2: `harness.py`, `replay.py`)

> **Code review complete.** 0 `decision-needed`, 22 `patch`, 0 `defer`, 3 rejected.

All 23 existing tests passed and the retained handoff matched its pinned digest. In-memory comparison still accepted exchanged pagination records and HTTP 409 version IDs. A fresh capture replayed all 13 main steps with the event response drop disabled. These findings concern what replay can prove before the report is pinned. The retained files were unchanged.

#### High severity

- [ ] [Review][Patch] Require the recovered cut-1 head to be the exact publication immediately before takeover, and reject coordinated substitution of an older ancestor [infrastructure/identity-event-sink/replay.py:433-445, 476-481]
- [x] [Review][Patch] Bind each pagination cursor and page size to the corresponding inventory entries and reject pages swapped between captures [infrastructure/identity-event-sink/replay.py:136-162]
- [ ] [Review][Patch] Retain the 409 probe’s inventory and exact readback so fabricated or exchanged version IDs fail reconciliation [infrastructure/identity-event-sink/replay.py:197-225, 494-514, 630-702; infrastructure/identity-event-sink/harness.py:649-679]
- [ ] [Review][Patch] Require evidence of the dropped event acknowledgement and its committed version, and test that disabling the drop invalidates the proof [infrastructure/identity-event-sink/harness.py:385-390, 422-425, 458-462; infrastructure/identity-event-sink/replay.py:391-407]
- [x] [Review][Patch] Distinguish wrong version IDs from wrong digests by inspecting the affected member and reject reuse of the same evidence for both [infrastructure/identity-event-sink/replay.py:543-569, 601-608]
- [ ] [Review][Patch] Verify that the duplicate-version probe contains a duplicate and that the extra-object probe names the actual unexplained key [infrastructure/identity-event-sink/replay.py:609-617]
- [ ] [Review][Patch] Require the prepared cut-1 generation and unchanged head in the lost-head-before-commit probe [infrastructure/identity-event-sink/replay.py:596-600]
- [x] [Review][Patch] Verify the exact new event bytes and delete-marker history after the successful PUT over a marker [infrastructure/identity-event-sink/replay.py:572-595]
- [x] [Review][Patch] Retain malformed version receipts and the truncated page so replay can derive each refusal [infrastructure/identity-event-sink/replay.py:516-533]
- [ ] [Review][Patch] Record and verify individual event and generation PUT headers and checksums so an empty log cannot pass [infrastructure/identity-event-sink/harness.py:372-379]
- [ ] [Review][Patch] Validate each inventory entry’s isLatest flag against version order and the observed head, accounting for the intentional older-head probe [infrastructure/identity-event-sink/replay.py:165-173]
- [ ] [Review][Patch] Reject ETag changes for the same key and version across observations of one fixture [infrastructure/identity-event-sink/replay.py:322-329]
- [ ] [Review][Patch] Check the source instance and recompute each stream’s count and cursor range from the captured events [infrastructure/identity-event-sink/replay.py:176-194]

#### Medium severity

- [ ] [Review][Patch] Check the local adapter digest during standalone replay even when both captures declare the same digest [infrastructure/identity-event-sink/replay.py:273-278]
- [x] [Review][Patch] Retain the prepared generation and predecessor for replay and check them across restart even under Python optimization [infrastructure/identity-event-sink/harness.py:542-560]
- [ ] [Review][Patch] Close the fixture if probe setup fails and test cleanup when initialization raises [infrastructure/identity-event-sink/harness.py:617-653]
- [x] [Review][Patch] Distinguish connection refusal from inconclusive socket errors and verify the whole fixture workspace before reporting cleanup [infrastructure/identity-event-sink/harness.py:124-142]
- [ ] [Review][Patch] Derive foreign bucket and prefix examples that cannot collide with the active fixture [infrastructure/identity-event-sink/harness.py:291-311]
- [ ] [Review][Patch] Require exact JSON types for protocol values, teardown flags, counters and recorded decisions [infrastructure/identity-event-sink/replay.py:243-290, 309-321]
- [ ] [Review][Patch] Send an otherwise valid conditional PUT in the writer-to-head denial probe so a missing header cannot account for the 403 [infrastructure/identity-event-sink/harness.py:312]
- [ ] [Review][Patch] Convert excessive nesting in embedded head and generation JSON into a controlled replay refusal [infrastructure/identity-event-sink/replay.py:228-235]
- [ ] [Review][Patch] Capture and replay the publisher’s response to a head delete marker alongside the low-level CAS conflict and observer refusal [infrastructure/identity-event-sink/harness.py:716-726]

#### Rejected

- `R40` (`false`) — Handoff absent from partial diff. The chosen group excludes handoff.py, retained evidence and tests. They are present and the pinned handoff verified successfully.
- `R44` (`false`) — No wrong generation reference in a head. AC5 allows a generation or head. The generation-member variant is captured and separate head-reference tests exist at test_sink.py:563. A second specific pointer variant is not required.
- `R46` (`false`) — Temporary location does not establish wrapper use. The recorded field is allTempScoped. It reports temp directory containment, not wrapper identity. The approved commands supply run-with-temp externally, and TemporaryDirectory selects that root.

### 2026-12-20 (Group 3: `handoff.py`, `test_sink.py`, `README.md`, `report.json`, `preflight.json`)

> **Code review complete.** 0 `decision-needed`, 19 `patch`, 0 `defer`, 2 rejected.

All 23 sink tests and 61 exporter and preflight tests passed. The retained report matched the digest in the implementation notes. The five offline boundary checks passed, all 12 preflight gaps remain open, and Stage 1 remains on HOLD.

In disposable copies, the original report still verified after a historical verifier and all its digest references in the draft changed together. Regeneration accepted genesis as the recovered publication in both captures and carried an unexpected scope field into the report. An interrupted generation left the report and index on different revisions. These reproduction checks left the retained evidence unchanged.

#### Patch verification

Applied all 19 Group 3 patches on 2026-12-20. Regenerated the two fixture captures with HTTP 409 inventory and readbacks, observer head PUT denial and drop evidence. Updated the report, preflight index and four retained digests in Implementation Notes. The independent verification command checks the plan digest. Publication now serializes access and restores interrupted report and index updates on the next invocation.

All 35 sink tests and 61 exporter and preflight tests passed with no skips. Both captures reproduced the same 13 steps and 9 probes. All 10 historical pins verified, the five exporter artifacts matched byte for byte, and all 30 synthetic cases matched. All 12 gaps remain open, owner review is pending and Stage 1 stays on HOLD with 17 outstanding access checks. No live checks ran.

The checks below refer to the reviewed revision. The independent review of the two captures remains in Group 4.

#### High severity

- [x] [Review][Patch] Bind the ten historical path and digest pairs to the reviewed baseline and reject a changed input even when the draft pin and citations change with it [infrastructure/identity-event-sink/handoff.py:305-310,378-381; infrastructure/identity-event-sink/test_sink.py:829-844]
- [x] [Review][Patch] Use an independently retained report digest for verification and test that a regenerated bundle with exchanged captures fails against it [infrastructure/identity-event-sink/README.md:32-34; infrastructure/identity-event-sink/test_sink.py:791-793]
- [x] [Review][Patch] Distinguish the four replayed socket losses from the two cases covered only in tests, event loss before commit and generation loss after commit [infrastructure/identity-event-sink/handoff.py:114-116,286-298; infrastructure/identity-event-sink/evidence/report.json:125-130; infrastructure/identity-event-sink/test_sink.py:350-427]
- [x] [Review][Patch] Assert that the recovered receipt is the exact writer-1 publication immediately preceding takeover, with the expected generation and fence. Cover the coordinated genesis substitution from Group 2 [infrastructure/identity-event-sink/test_sink.py:422-427; infrastructure/identity-event-sink/handoff.py:215-216]
- [x] [Review][Patch] Extend the Group 2 HTTP 409 regression coverage to reject a fresh version ID absent from the probe’s inventory, even when its key and digest match [infrastructure/identity-event-sink/test_sink.py:771-789]
- [x] [Review][Patch] Reject unexpected scope fields in either capture before copying metadata into the sanitized report [infrastructure/identity-event-sink/handoff.py:258-272]
- [x] [Review][Patch] Serialize generation through backup, replacement, verification and rollback so a failed publisher cannot overwrite another publisher’s successful result [infrastructure/identity-event-sink/handoff.py:440-471]
- [x] [Review][Patch] Attempt both restores if one fails and preserve unrecovered backups outside automatic cleanup [infrastructure/identity-event-sink/handoff.py:464-472]

#### Medium severity

- [x] [Review][Patch] Recover an interrupted publication before consuming the report and index so they cannot remain on different revisions after a crash [infrastructure/identity-event-sink/handoff.py:439-463; infrastructure/identity-event-sink/handoff.py:451-472]
- [x] [Review][Patch] Include the handoff generator and test suite in the report’s source digests so reviewers can identify the code behind test-only results [infrastructure/identity-event-sink/handoff.py:134-142]
- [x] [Review][Patch] Register fixture and workspace cleanup as each resource is allocated so a client setup failure cannot leave a listener or database behind [infrastructure/identity-event-sink/test_sink.py:45-81; infrastructure/identity-event-sink/test_sink.py:60-69]
- [x] [Review][Patch] Make the isolation test record and refuse socket attempts without calling the real connector [infrastructure/identity-event-sink/test_sink.py:100-108]
- [x] [Review][Patch] Exercise an otherwise valid observer PUT to the head and require HTTP 403 with unchanged version history [infrastructure/identity-event-sink/test_sink.py:188-200]
- [x] [Review][Patch] Accept the takeover in the observer first, then replay the previous writer’s head at the same horizon and verify the accepted fence and frontier stay unchanged [infrastructure/identity-event-sink/test_sink.py:507-518]
- [x] [Review][Patch] Test the head delete marker in a clean prefix so an unexplained object cannot mask the observer’s response [infrastructure/identity-event-sink/test_sink.py:604-618]
- [x] [Review][Patch] Exercise the Group 1 stale-fence check directly at the publisher, with a current predecessor, zero head PUTs and unchanged history [infrastructure/identity-event-sink/test_sink.py:507-511; infrastructure/identity-event-sink/handoff.py:80-82]
- [x] [Review][Patch] Exercise the Group 1 publisher conflict paths with a competing takeover and HTTP 409 and 412 responses. Verify that the losing write reports a conflict and creates no version [infrastructure/identity-event-sink/test_sink.py:292-348; infrastructure/identity-event-sink/handoff.py:110-112]
- [x] [Review][Patch] Alter a temporary preflight index and require verification to reject the changed review status with the correct report digest [infrastructure/identity-event-sink/handoff.py:396-403; infrastructure/identity-event-sink/test_sink.py:791-844]
- [x] [Review][Patch] Inject a failure after report replacement and assert byte-for-byte restoration of the previous report and index [infrastructure/identity-event-sink/handoff.py:439-472; infrastructure/identity-event-sink/test_sink.py:791-844]

#### Rejected

- `R11` (`false`) — An earlier corrupt digest may mask a bad version ID. The second head links directly to the bogus version, never through the corrupt digest head. Both readers follow that pointer first and refuse the missing version before inspecting disconnected history.
- `R33` (`false`) — The handoff omits results of the five separate boundary commands. The story requires running the checks, not embedding their results in the handoff. The README documents them and all five passed.

### 2026-12-20 (Group 4, retained S3 captures)

> **Code review complete.** 0 `decision-needed`, 11 `patch`, 0 `defer`, 3 rejected.

The two retained captures match their plan digests. Both replayed 13 steps and nine probes, and their pagination markers matched their inventory entries. The pinned handoff, 35 sink tests, 61 exporter and preflight tests, and all five offline boundary checks passed. All 12 preflight gaps remain open and Stage 1 remains on HOLD.

Replay accepted an ordinary HTTP 200 response in place of a lost head acknowledgement during a fresh fixture run. A second run returned two empty version IDs and produced the same probe as the empty and literal `null` pair. In memory, replay also accepted pagination records from the other capture and checksum evidence substituted for the wrong-version case. These checks concern what a new report can certify before its digest is pinned. The retained files were unchanged.

#### Patch verification

Applied all 11 Group 4 patches on 2026-12-20. Regenerated the two captures, report and preflight index and updated the four digests in Implementation Notes. Both captures replayed 13 steps and nine probes. The new tests reject the successful head response, duplicated empty receipts, exchanged pagination records and substituted member faults described above. A fresh run with Python assertions disabled also rejected a changed restart predecessor.

All 43 sink tests and 61 exporter and preflight tests passed with no skips. All 10 historical pins verified. The five exporter artifacts matched byte for byte, all 30 synthetic cases matched, and Stage 1 remains on HOLD with 17 outstanding access checks. Owner review remains pending, all 12 preflight gaps and nine custody bindings remain open, and no live checks ran.

The line references below identify the two captures before regeneration. Six matching Group 2 items are also checked off for pagination, member faults, delete markers, malformed responses, restart and teardown.

#### High severity

- [x] [Review][Patch] Retain the dropped head response, verify its committed version against the recovered publication immediately before takeover, and reject a normal HTTP 200 control [infrastructure/identity-event-sink/evidence/ledger.json:514-529]
- [x] [Review][Patch] Capture the stale CAS request’s If-Match, current head ETag and HTTP status. Verify that the validators differ and the conflict preserves the head [infrastructure/identity-event-sink/evidence/ledger.json:699-704]
- [x] [Review][Patch] Retain the prepared cut-2 generation, predecessor and unchanged head before restart. Verify that publication reuses that generation [infrastructure/identity-event-sink/evidence/ledger.json:875-883]
- [x] [Review][Patch] Preserve the marker inventory immediately after the injected 412. Check that the subsequent 200 added the expected event bytes over that same marker [infrastructure/identity-event-sink/evidence/ledger.json:2202-2215,2337]
- [x] [Review][Patch] Retain the target and returned VersionId for each malformed receipt. Reject two empty values in place of the empty and literal `null` pair [infrastructure/identity-event-sink/evidence/ledger.json:2581-2591]
- [x] [Review][Patch] Capture the truncated page, missing continuation markers and accepted baseline. Derive the refusal and verify the observer keeps the prior head and horizon [infrastructure/identity-event-sink/evidence/ledger.json:2593-2601]
- [x] [Review][Patch] Retain the corrupted GET target, advertised checksum and digest of received bytes so replay can verify the wire failure independently of the bad generation reference [infrastructure/identity-event-sink/evidence/ledger.json:3083]

#### Medium severity

- [x] [Review][Patch] Retain both HTTP 409 request keys and body digests. Compare each with the observed object to derive the matching and conflicting outcomes [infrastructure/identity-event-sink/evidence/ledger.json:1992-2004]
- [x] [Review][Patch] Check the full fixture workspace and remaining connections before reporting zero surviving files and sockets. Treat inconclusive socket errors as unverified [infrastructure/identity-event-sink/evidence/ledger.json:4221-4226]
- [x] [Review][Patch] Exchange only the HTTP 409 probe’s pagination records between captures in a regression test. Require each cursor to match its own inventory boundary [infrastructure/identity-event-sink/evidence/ledger.json:2058-2083]
- [x] [Review][Patch] Substitute the checksum probe’s snapshots and decisions for the wrong-version case in a regression test. Require replay to distinguish the two member faults [infrastructure/identity-event-sink/evidence/ledger.json:2717,2958]

#### Rejected

- `R1` (`false`) — The lost-event PUT count covers one create call. The adapter reconciles that call through reads. Later export attempts are separate operations.
- `R20` (`false`) — Group 4 covers only the two captures. The companion verifier, tests and independent report digest exist and the pinned verification passed.
- `R21` (`false`) — The separate handoff and preflight files contain the claim partition and withheld status. All five boundary checks passed.
