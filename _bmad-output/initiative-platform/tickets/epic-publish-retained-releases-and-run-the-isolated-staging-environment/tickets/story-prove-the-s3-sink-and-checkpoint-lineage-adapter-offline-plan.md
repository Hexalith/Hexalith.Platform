---
title: 'Story 4.33 · Prove the S3 sink and checkpoint-lineage adapter offline'
type: feature
ticket: 33
created: '2026-12-19'
status: in-review
baseline_revision: 'b9119f091e94408cbba7e8eee5acde4d8a79517c'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 1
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

- [x] `infrastructure/identity-event-sink/adapter.py` and callers in `harness.py`, `test_sink.py` — Validate sealed cuts and exact members for every accepted generation before publication and takeover. Check the complete prefix including pending records, required versions and raw pagination boundaries. Enforce canonical field types, history budget before CAS and controlled deep JSON refusal. Add targeted regression cases for each.
- [x] `infrastructure/identity-event-sink/s3_fixture.py` and `harness.py` — Reserve a fresh database exclusively, close pending connections, join handlers, check closure without connecting to a released port and reconcile all denied writes with explicit role probes. Test workspace reuse and incomplete requests.
- [x] `infrastructure/identity-event-sink/test_sink.py` and `README.md` — Complete all 17 approved Group 4 items below. Regenerate both captures and derived files, inspect the report and update the independent test and plan pins. Run all seven verification commands.

**Acceptance Criteria:**
- R3, C3: WHEN running captures or tests, the harness shall keep all scratch under `run-with-temp`, leave zero surviving fixture sockets/files, and make zero connections outside the bound disposable fixture.
- R15, C2: WHEN replaying both retained captures and verifying `handoff.py`, every row 6–7 claim and adapter field shall match exact observed wire decisions while leaving all 9 custody bindings open and all 12 Story 4.30 gaps, 10 pins, 5 Story 4.29 artifacts, and Story 4.14 holds intact.

## Implementation Notes

- Implemented isolated pure-Python stdlib S3 sink adapter, disposable versioned S3 HTTP/XML fixture, capture harness, strict deterministic replay verifier, Administrator handoff generator/verifier, README, retained captures, and `unittest` suite under `infrastructure/identity-event-sink/`.
- Loaded `infrastructure/identity-event-exporter/preflight/verify_preflight.py` via `importlib.util.spec_from_file_location` in `handoff.py` so `sys.path` is never polluted with `infrastructure/identity-event-exporter/` (avoiding `harness` module name shadowing).
- Publication and takeover now verify all accepted cuts and members against a complete prefix inventory before CAS. The publisher accepts valid partial preparations and requires the sealed cut provider on takeover. Tests cover missing inventory rows, raw pagination boundaries, canonical fence and cut types, excessive nesting and the last readable history revision.
- The fixture reserves its database exclusively, drains accepted sockets and joins handler threads. Teardown inspects the listener and connections directly. Harness role probes reconcile each denial to its wire request and unexpected denied writes halt capture.
- Completed all 17 Group 4 patches and retained the approved cancellation cutoff. Failure injection confirmed the README command chain skips generation if either capture fails. Both v3 captures replayed with matching decisions for 13 steps and 11 probes each. Across 24 fixtures no sockets or files survived.
- Retained artifact digests (refreshed after Group 4 and review iteration 1):
  - `infrastructure/identity-event-sink/evidence/report.json`: `sha256:9421e49cc68ed5b4470833ed71c7f5cce4c9e6f5a6f76d10db3f37348718956b`
  - `infrastructure/identity-event-sink/evidence/preflight.json`: `sha256:54fa7e58562040e1aa0156389c73e9314ad3eb1eb9e149a957ce0dbb9832084b`
  - `infrastructure/identity-event-sink/evidence/ledger.json`: `sha256:affcd075f6ac46815b4b656e1996ee811d8e0b1c4d33b487869a95c8c8a1486e`
  - `infrastructure/identity-event-sink/evidence/comparison.json`: `sha256:ce46183b595382169fac1afff2d23cf5c60de036c1a057a71dba2f605b56062d`
  - `infrastructure/identity-event-sink/adapter.py`: `sha256:785eb9dcd4092430d1d1d632990352cf4aa3b2d7e5a77f07ffca1b41278007bb`
- Verification results (2026-12-19, after Group 4 and review iteration 1, under `run-with-temp`):
  - Story 4.33 `unittest` suite: 67 passed, 0 skips. All 23 replay, handoff and publication tests also passed with Python optimization enabled.
  - `handoff.py --expected-digest sha256:9421e49cc68ed5b4470833ed71c7f5cce4c9e6f5a6f76d10db3f37348718956b`: passed (both captures replayed identically, `provider-identity-unbound:sink` cleared in-memory, 11 claims + 4 offline adapter fields partitioned from 9 open custody bindings, all 12 Story 4.30 gaps withheld, Story 4.14 holds intact).
- Reconciled with `main` (2026-12-20): merged `origin/story/4-33-group1-review-patches` (`5fdb433f`) into `main` (`7205c58d`), keeping the unified v3 sink code, Group 1 `adapter.py` hardening, socket-drain fixture shutdown, 67-test suite, and pinned evidence bundle (superseding the earlier `main` commit `7eecfcc1` which omitted `adapter.py` Group 1 fixes).
  - `verify_preflight.py`: `WITHHELD_INCOMPLETE_EVIDENCE`, 10 verified pins, 12 unresolved bindings, holds intact.
  - Story 4.29 + 4.30 `unittest` suite: 61 passed, 0 skips.
  - Story 4.29 `build.py` + `demo` + `replay`: byte-for-byte match across all 5 artifacts, 7 observations reconciled.
  - Story 4.19 `verify_synthetic_evidence.py`: 30/30 fixture verdicts matched, 13 template prerequisites unresolved.
  - Story 4.14 `check_package.py`: 20 inputs checked, 8 synthetic version cases passed, 17 planned denials, 0 live tests, Stage 1 held.

## Plan Change Log

### Review iteration 1 · 2026-12-19

A takeover could commit despite damaged inventory, and teardown could leave a live handler. The original tasks omitted the corresponding checks. No uncommitted implementation edits existed to revert on resume. Rework the affected paths from the checked-in implementation. KEEP the approved protocol, valid pending generations and lost-ack reconciliation after takeover, distinct capabilities, zero retries, independent observer, existing capture format, locked publication and approved final cancellation cutoff. Keep all earlier review fixes and historical boundaries.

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

Quick review on resumption, before iteration 1. The Group 4 list below contains the previously approved test and documentation changes.

| Verdict | Route | Evidence and action |
| --- | --- | --- |
| High | Bad plan | Takeover calls history then CAS without checking accepted event references or prefix extras. Publication skips previously accepted generations. Verify both transitions against sealed cuts and the full inventory. |
| High | Patch | Python equality equates true to epoch or count 1. Compare canonical generation fences and cuts on publisher and observer paths. |
| High | Bad plan | Pagination trusts arbitrary fresh cursors and ignores final continuations. The prefix scan only checks returned rows. Bind cursors to raw page boundaries and require all known references. |
| Medium | Patch | A revision equal to the history limit commits one more version than restart can read. Refuse before CAS. |
| Medium | Patch | document omits RecursionError and verify_snapshot handles only Refused. Normalize excessive nesting. |
| High | Bad plan | Daemon handlers can outlive shutdown while blocked in read. Drain accepted sockets and join workers before removing scratch. Checking the released port can contact a different listener. |
| High | Patch | Caller workspace initialization failure unlinks an existing database. Reserve the path exclusively before acquiring cleanup responsibility. |
| Medium | Patch | Test setup constructs clients before teardown registration. Register cleanups on acquisition. |
| High | Patch | _writes silently drops any denied PUT. Isolate the explicit role checks and reject any other denied PUT. |
| High | Patch | Independent shell commands can feed one stale capture to generation after a failure. Require both successful captures. |
| Medium | Patch | README promises cancellation up to commit despite the approved earlier cutoff. Correct the wording and test the gap. |
| Medium | Patch | Concurrent reader accepts crashes and timeouts. Require the precise verification refusal and exit. |
| Medium | Patch | Missing checksum, short body, lost acknowledgement and 409 cases permit unrelated outcomes. Isolate each input and assert the exact result. |

### Review iteration 1 verification

All 13 findings above were addressed. All seven verification commands passed on rerun, including 67 sink tests and 61 historical tests with no skips. The six acceptance cases ran in `TestAC1IsolationAndRoles`, `TestAC2CreatesReadbackAndPaging`, `TestAC3ConflictsAndUncertainWrites`, `TestAC4GenesisRestartTakeoverAndNonRegression`, `TestAC5WrongVersionsAndExtras` and `TestAC6ReplayAndStory430Handoff`. The lifecycle, wire, protocol and publication suites also passed. The two retained captures each reported 12 closed fixtures and zero surviving sockets or files.

The initial Quick review completed. An automated safety check stopped the independent post-change review and its limited coverage follow-up before either returned a result. The plan stays in review pending that check. Administrator review remains pending separately.

## Design Notes

- **Sibling layout (`infrastructure/identity-event-sink/`):** Mirrors Stories 4.31–4.32 (`infrastructure/identity-event-source/`) so Story 4.29 `build.py` `FILES`, Story 4.30 `unittest discover` (61 tests), and Story 4.31/4.32 disk hashes stay untouched.
- **Stdlib S3 HTTP/XML fixture:** No `boto3`/`moto` or S3 container image is installed, and Decision 2026-12-19 delegates local fixture choice to this plan. Python stdlib (`http.server`, `http.client`, `xml.etree.ElementTree`, `sqlite3`) requires no network pulls, keeps `src/` vendor-free (`C1`), exercises real S3 headers/XML (`If-None-Match`, `If-Match`, `x-amz-checksum-sha256`, `x-amz-storage-class: STANDARD`, `x-amz-server-side-encryption: aws:kms`, `x-amz-version-id`, `NextKeyMarker`, `NextVersionIdMarker`, `<DeleteMarker>`), and supports exact post-commit socket-drop / post-takeover fault injection with `sdkWriteRetries=0`.
- **Story 4.30 row 6–7 `covers` partition:** `providerIdentities.sink` pins `infrastructure/identity-event-sink/adapter.py`. Row 6 `covers` includes offline fields (`headProtocol`, `generationLineage`) + 5 claims (`lost-event-and-head-acks`, `empty-local-state-restart`, `stale-writers`, `wrong-versions`, `fenced-takeover`), omitting `checkpointStoreId` (`owner-proof-missing:checkpointStoreId`). Row 7 `covers` includes offline fields (`provider`, `durableCommit`) + 6 claims (`checksum-bound-conditional-create`, `exact-version-readback`, `version-and-delete-marker-pagination`, `fenced-head-publication`, `conditional-conflicts`, `uncertain-writes`), omitting the 9 open custody bindings (`sinkStoreId`, `checkpointStoreId`, `account`, `region`, `endpoint`, `bucket`, `prefix`, `kmsKeyRef`, `retention`) so `verify_preflight.py` clears `provider-identity-unbound:sink` while keeping `unresolvedCount == 12` and naming all 9 open custody fields plus `missing-offline-owner-evidence`.

## Verification

**Commands:**
- `run-with-temp python3 -B -m unittest discover -s infrastructure/identity-event-sink -p 'test_*.py' -v` -- expected: all Story 4.33 tests pass, 0 skips.
- `run-with-temp python3 -B infrastructure/identity-event-sink/handoff.py --expected-digest sha256:9421e49cc68ed5b4470833ed71c7f5cce4c9e6f5a6f76d10db3f37348718956b` verifies both retained captures and the in-memory Story 4.30 handoff against the independent report digest. All 12 gaps remain withheld.
- `run-with-temp python3 -B infrastructure/identity-event-exporter/preflight/verify_preflight.py` -- expected: exits 0, `WITHHELD_INCOMPLETE_EVIDENCE`, 10 pins, 12 unresolved bindings, holds intact.
- `run-with-temp python3 -B -m unittest discover -s infrastructure/identity-event-exporter -p 'test_*.py' -v` -- expected: 61 passed (27 Story 4.29 + 34 Story 4.30), 0 skips.
- `run-with-temp bash -eu -c 'c=infrastructure/identity-event-exporter; python3 -B "$c/build.py" --output "$TMPDIR/c"; for f in build-receipt.json isolated-offline.json staging-intended.json identity-event-exporter.pyz; do cmp "$TMPDIR/c/$f" "$c/evidence/$f"; done; "$TMPDIR/c/identity-event-exporter.pyz" demo --workspace "$TMPDIR/s" --evidence "$TMPDIR/o.json"; cmp "$TMPDIR/o.json" "$c/evidence/observations.json"; "$TMPDIR/c/identity-event-exporter.pyz" replay "$c/evidence/observations.json" --state "$TMPDIR/m.sqlite"'` -- expected: exits 0, byte-for-byte match.
- `run-with-temp python3 -B _bmad-output/specs/spec-identity-event-capture-lag-measurement/verify_synthetic_evidence.py` -- expected: exits 0, 30 fixture verdicts match, 13 template bindings unresolved, holds unchanged.
- `run-with-temp python3 -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/provisioning/check_package.py` -- expected: exits 0, 17 planned denials, 0 live checks, Stage 1 held.

## Code Review

### 2026-12-19 (Group 1: `adapter.py`, `s3_fixture.py`)

> **Code review complete.** 1 `decision-needed`, 34 `patch`, 0 `defer`, 6 rejected.

- [x] [Review][Patch] Align `GetObject` `x-amz-checksum-mode: ENABLED` and `PutObject`/`GetObject` absent-or-`STANDARD` `x-amz-storage-class` responses with documented Amazon S3 wire semantics (resolved from Decision Option 1) [infrastructure/identity-event-sink/adapter.py:273-321, 516; infrastructure/identity-event-sink/s3_fixture.py:601, 672-673]
- [x] [Review][Patch] Malformed `preparedAt` in uncommitted generations crashes publisher and observer instead of refusing [infrastructure/identity-event-sink/adapter.py:949-951, 1157-1159]
- [x] [Review][Patch] `S3Exporter.prepare_next()` accepts epoch-0 genesis fence and permanently bricks the attempt prefix [infrastructure/identity-event-sink/adapter.py:988-990]
- [x] [Review][Patch] `S3Exporter.prepare_next()` writes immutable objects before validating cut horizon, scope, and monotonic records [infrastructure/identity-event-sink/adapter.py:986-1023]
- [x] [Review][Patch] `head_history()` allows non-adjacent writer token reuse across takeovers (`A -> B -> A`) [infrastructure/identity-event-sink/adapter.py:758-762]
- [x] [Review][Patch] Truncated HTTP response body raises plain `Refused` instead of `Uncertain`, skipping PUT reconciliation [infrastructure/identity-event-sink/adapter.py:255-260]
- [x] [Review][Patch] Python `bool`/`int` equality bypass accepts JSON booleans for revision, genesis, horizon, and config integers [infrastructure/identity-event-sink/adapter.py:144, 154, 724, 744, 1097]
- [x] [Review][Patch] `_parse_loopback_endpoint()` raises unhandled `ValueError` on out-of-range/non-numeric port or malformed IPv6 brackets [infrastructure/identity-event-sink/adapter.py:117-131]
- [x] [Review][Patch] Transient read/inventory errors or missing readback during write reconciliation in `create_immutable()` and `_cas()` raise plain `Refused` instead of `Uncertain` [infrastructure/identity-event-sink/adapter.py:641-652, 847-856]
- [x] [Review][Patch] Unbounded pagination loop in `_S3RoleClient.inventory_pages()` on truncated empty or `for_key`-filtered pages [infrastructure/identity-event-sink/adapter.py:357-449]
- [x] [Review][Patch] Missing XML envelope/prefix/`..` validation and `IsLatest` consistency checks in `inventory_pages()` [infrastructure/identity-event-sink/adapter.py:381-432]
- [x] [Review][Patch] Versioned `GET` omits `vid == version` check on `404`/`405` delete-marker responses [infrastructure/identity-event-sink/adapter.py:293-306]
- [x] [Review][Patch] `_S3RoleClient.get()` accepts HTTP `200` carrying `x-amz-delete-marker: true` as a live object [infrastructure/identity-event-sink/adapter.py:305-315]
- [x] [Review][Patch] `S3Exporter.__init__()` does not verify `object_writer.scope == publisher.client.scope` [infrastructure/identity-event-sink/adapter.py:972-984]
- [x] [Review][Patch] `event_object()` does not validate `key`, and `object-writer` accepts bare `events/` or `generations/` directory keys [infrastructure/identity-event-sink/adapter.py:93-94, 564-565; infrastructure/identity-event-sink/s3_fixture.py:389]
- [x] [Review][Patch] `CapturedVersionView.__init__()` raises unhandled `KeyError`/`TypeError`, coerces string `"false"` to `True`, and omits `..`/live-ETag checks [infrastructure/identity-event-sink/adapter.py:1049-1071]
- [x] [Review][Patch] `reconcile_snapshot()` allows negative or non-int `historical["horizon"]`, indexing `accepted` from the end [infrastructure/identity-event-sink/adapter.py:1133-1137]
- [x] [Review][Patch] Fixture `_handle_put()` consumes armed `conflict-409`/`conflict-412` fault before checking DB conflict state [infrastructure/identity-event-sink/s3_fixture.py:449-500]
- [x] [Review][Patch] Fixture `_handle_put()` consumes `post_fault` outside `self._lock`, creating a race on concurrent PUTs [infrastructure/identity-event-sink/s3_fixture.py:521]
- [x] [Review][Patch] Missing header-injection/whitespace/control-char validation on `kms_key_ref`, `role`, `token`, and `if_match` [infrastructure/identity-event-sink/adapter.py:151, 218-223, 472]
- [x] [Review][Patch] Verification gap: `S3CheckpointPublisher._cas()` `412`/`409` conflict reconciliation and `head-cas-conflict` path untested [infrastructure/identity-event-sink/adapter.py:843-857]
- [x] [Review][Patch] Verification gap: `S3CheckpointPublisher.publish()` direct fence, epoch-0, predecessor, and successor-horizon preconditions untested [infrastructure/identity-event-sink/adapter.py:886-899, 684-698]
- [x] [Review][Patch] Verification gap: unaccepted `generations/` validation in `_verify_prefix_inventory()` and `reconcile_snapshot()` untested [infrastructure/identity-event-sink/adapter.py:947-962, 1155-1171]
- [x] [Review][Patch] Verification gap: exact-version delete-marker readback (HTTP 405) and generation/head referencing a delete marker untested [infrastructure/identity-event-sink/adapter.py:303-306, 608-617; infrastructure/identity-event-sink/s3_fixture.py:615-635]
- [x] [Review][Patch] Verification gap: `S3CheckpointPublisher.initialize()` `drop-before-commit` (`genesis-write-unresolved`) and concurrent `Conflict` race untested [infrastructure/identity-event-sink/adapter.py:811-819]
- [x] [Review][Patch] Verification gap: fixture cross-role token binding and `object-writer` create-only (`If-Match`/unconditional PUT) denials untested [infrastructure/identity-event-sink/s3_fixture.py:226-232, 388-392]
- [x] [Review][Patch] Unsanitized S3 XML `<Code>` interpolated verbatim into refusal reasons [infrastructure/identity-event-sink/adapter.py:107-114]
- [x] [Review][Patch] Duplicate HTTP response headers silently overwritten in `_S3RoleClient._request()` [infrastructure/identity-event-sink/adapter.py:254]
- [x] [Review][Patch] Missing ETag consistency check against inventory in `create_immutable()` recovery and `_verify_prefix_inventory()` [infrastructure/identity-event-sink/adapter.py:649-652, 944-949]
- [x] [Review][Patch] `reconcile_snapshot()` uses `recs.get(k) == ev`, missing key deletion if a prior value were `None` [infrastructure/identity-event-sink/adapter.py:1099-1103]
- [x] [Review][Patch] `S3ReadOnlyObserver` inherits `_put_once()` without overriding it to fail closed [infrastructure/identity-event-sink/adapter.py:540-550]
- [x] [Review][Patch] HTTP framing hygiene in fixture `_handle_put()` (pre-auth read, missing `Content-Length`/`Transfer-Encoding`/short-read checks) and `Content-Length: 0` on `GET` [infrastructure/identity-event-sink/s3_fixture.py:354-366; infrastructure/identity-event-sink/adapter.py:246]
- [x] [Review][Patch] Fixture lifecycle/logging hygiene (`mkdtemp` leak on init error, missing `400`/mislabeled `DELETE` wire-log entries, `inject_*` key validation) [infrastructure/identity-event-sink/s3_fixture.py:98-137, 298-355, 693-741, 787-804]
- [x] [Review][Patch] `LocalVersionedS3Fixture.__init__()` allows `default_max_keys > 1000` or boolean `True` [infrastructure/identity-event-sink/s3_fixture.py:93-94]
- [x] [Review][Patch] `LocalVersionedS3Fixture._consume_fault()` executes `FaultRule` with `remaining <= 0` once before removal [infrastructure/identity-event-sink/s3_fixture.py:173-186]

#### Rejected

- `R14` (`low`): `S3AuditObserver.collect()` only re-checks `head.json` — torn non-head reads already fail closed without advancing frontier, mirrors Story 4.29 `observer.py`, and re-scanning full inventory adds unnecessary complexity.
- `R23` (`low`): Redundant S3 readbacks in `_verify_prefix_inventory()` — zero correctness impact on local fixtures, and refactoring alters captured wire counts without fixing a defect.
- `R48` (`false`): Companion Story 4.33 files missing from Group 1 diff — artifact of user-selected Group 1 chunking; `harness.py`, `replay.py`, `handoff.py`, `test_sink.py`, `README.md`, and `evidence/*` exist in commit `043cdad1` and are queued for Groups 2–4.
- `R49` (`false`): Custom capability auth, loopback-only HTTP, and stdlib no-SDK design — explicitly approved by Story 4.33 Decision 2026-12-19 and the frozen plan; live AWS/Scaleway custody and transport remain open in Story 4.30 Row 7.
- `R53` (`false`): `If-None-Match: *` returning 200 over a delete marker without a fault hook — intentional Amazon S3 semantics matching Story 4.29 `storage.py` and pass-1 review triage log.
- `R54` (`false`): Caller-provided `workspace` lifecycle in `LocalVersionedS3Fixture` — `close()` cleanly deletes `s3_versions.sqlite` while leaving caller-owned directory cleanup to the caller's `TemporaryDirectory` context manager.

### 2026-12-19 (Group 2: `harness.py`, `replay.py`)

> **Code review complete.** 9 `decision-needed`, 16 `patch`, 0 `defer`, 4 rejected.

Reviewed `b9119f09..2993bb16` including Group 1 fixes against AC1–AC6. All four reviewers completed. The 25 findings comprise 13 high and 12 medium. The findings and line numbers below refer to the reviewed revision.

Before the changes, all 32 sink tests and the pinned Group 1 handoff passed. The failures below concern what semantic replay can certify during evidence generation or comparison. The pinned handoff still detects changes to retained bytes. Reproductions used in-memory copies or disposable loopback fixtures under `run-with-temp`. Regression tests now exercise the altered evidence alongside the positive cases.

#### Resolution on 2026-12-19

The user approved the recommendations after the walkthrough. All nine decisions and sixteen direct patches are resolved. No work was deferred.

- **A1** — Capture v2 is mandatory. The fixture records selected validated request and readback fields. Replay checks writer operations separately from observer reads. Both regenerated captures produced matching decisions for 13 steps and 11 probes each, including all six before/after commit cases. Each run closed 12 disposable fixtures with zero surviving sockets or files.
- **B1** — Standalone replay verifies the local adapter digest. The adapter bytes and the report and handoff schema versions are unchanged. The refreshed artifact digests and offline checks are recorded in Implementation Notes.
- The mutation tests cover coordinated substitutions, wrong receipts, suppressed faults, pagination swaps, missing and malformed evidence, and restart and lineage drift. Injected failures during client setup, publication and observation released the database and listener. Administrator review remains pending.

#### Decisions on new evidence

**Capture format (eight findings, AC2–AC6)**

1. **Selected** — Version the capture schema as v2 and regenerate the pair and derived handoff after approval. A distinct version makes the stronger evidence requirements explicit. Refuse v1 for the new claims.
2. Require the same added evidence in v1 and replace both retained captures in lockstep. This keeps the schema identifier but makes earlier v1 captures incompatible.

Use only allowlisted synthetic fields. Exclude credentials, capability tokens, raw HTTP traffic and scratch paths. Both captures, the derived report and the preflight index were regenerated and verified together.

- [x] [Review][Patch] **High** · Prove the 409 receipt. A never-issued version passed. Keep the seeded inventory and exact body, prove the unique matching receipt, then verify the conflicting payload digest and unchanged inventory after refusal. [infrastructure/identity-event-sink/harness.py:649-682, infrastructure/identity-event-sink/replay.py:495-535]
- [x] [Review][Patch] **High** · Prove the event acknowledgement was lost. Disabling only that drop still produced a passing capture. Require a consumed post-commit fault, no response, one PUT for that attempt, and inventory and exact GET for the committed version. Reject the suppressed-fault run. [infrastructure/identity-event-sink/harness.py:452-469, infrastructure/identity-event-sink/replay.py:392-432, infrastructure/identity-event-sink/harness.py:390-425, infrastructure/identity-event-sink/replay.py:391-408]
- [x] [Review][Patch] **High** · Verify each wire operation. The cut-0 header flag and resulting snapshots cannot prove each conditional write or exact readback. Retain sanitized per-operation roles, keys, conditions, checksums, storage and encryption settings, status and version IDs. Check each CAS against the preceding ETag and each exact GET against its reference. [infrastructure/identity-event-sink/harness.py:359-380, infrastructure/identity-event-sink/harness.py:485-513, infrastructure/identity-event-sink/replay.py:381-390]
- [x] [Review][Patch] **High** · Reproduce publisher refusals independently of observer decisions. The marker case calls the CAS client directly and other probes trust reason strings. Call `publisher.publish()` against the marker, retain the attempted fence, predecessor and candidate where relevant, and derive rejection and unchanged history from captured state. [infrastructure/identity-event-sink/harness.py:714-725, infrastructure/identity-event-sink/replay.py:572-616]
- [x] [Review][Patch] **High** · Complete the retained fault matrix. The event drop before commit and generation drop after commit are tested separately but absent from both timelines. Capture both, prove no duplicate PUT per attempt and verify all six before/after outcomes for event, generation and head. [infrastructure/identity-event-sink/harness.py:385-470, infrastructure/identity-event-sink/harness.py:751-780]
- [x] [Review][Patch] **Medium** · Derive malformed-response refusals. Keep sanitized empty and literal `"null"` version receipts and the incomplete list response with its absent markers. Reject a normal receipt or complete page even if the recorded refusal still matches. [infrastructure/identity-event-sink/harness.py:782-828, infrastructure/identity-event-sink/replay.py:515-533]
- [x] [Review][Patch] **Medium** · Preserve the restart boundary. Only an `assert` compares the prepared cut-2 generation and predecessor with recovery. Use an unconditional check and retain both pre-restart references for comparison with the recovered result. [infrastructure/identity-event-sink/harness.py:544-560]
- [x] [Review][Patch] **Medium** · Bind the bucket to observed operations. Changing only the bucket name passed. Record the observed fixture bucket in the sanitized operation evidence and validate it before comparing independent scopes. [infrastructure/identity-event-sink/replay.py:238-255, infrastructure/identity-event-sink/replay.py:635-646]

**Standalone adapter identity (one finding, AC6)**

1. **Selected** — Require the local adapter hash for standalone replay and comparison. This matches the current handoff.
2. Require an independent adapter pin for historical replay. This permits historical evidence to be checked against a separately trusted digest. Identify the executing implementation separately.

- [x] [Review][Patch] **Medium** · Verify the adapter identity in standalone replay. Two equal incorrect hashes passed comparison. The handoff already checks disk bytes. Require replay to compare the capture with a trusted implementation digest. [infrastructure/identity-event-sink/replay.py:273-278]

#### Direct patches using existing evidence

- [x] [Review][Patch] **High** · Require the exact cut-1 publication before takeover. Compare the receipt to the immediate predecessor of the epoch-2 head, its writer-1 fence, accepted generation and prior cut-0 head. Reject substituting genesis in all three receipt and rollback fields. [infrastructure/identity-event-sink/replay.py:433-445, infrastructure/identity-event-sink/replay.py:476-482]
- [x] [Review][Patch] **High** · Bind pagination to inventory. Swapping only cut-0 pages across runs passed. Rebuild the fixture’s two-entry slices, require empty initial and terminal cursors, and match each continuation pair to the last row of its page. [infrastructure/identity-event-sink/replay.py:136-162]
- [x] [Review][Patch] **High** · Require preparation before the failed head CAS. The unchanged baseline passed as the result. Verify both new events, the unique cut-1 generation anchored to cut 0 and unchanged head history. [infrastructure/identity-event-sink/replay.py:596-600]
- [x] [Review][Patch] **High** · Distinguish a missing version from a bad digest. Copying probe 7’s snapshots and decisions into probe 6 passed. Resolve each offending member and require the specific defect claimed, including the correct digest when only the version is wrong. [infrastructure/identity-event-sink/replay.py:535-608]
- [x] [Review][Patch] **High** · Distinguish a duplicate from an extra key. Probe 9’s evidence satisfied probe 8 and a baseline event passed as the rogue key. Verify each expected inventory change against the prepared cut and baseline. [infrastructure/identity-event-sink/replay.py:609-617]
- [x] [Review][Patch] **High** · Verify the successful create above the marker. Replacing the returned event with a second marker passed. Require the exact new live event above the original marker and only the expected head marker above unchanged history. [infrastructure/identity-event-sink/replay.py:572-594]
- [x] [Review][Patch] **High** · Validate evidence before returning a refusal. Replay accepted an altered exact body in the rollback snapshot and an invented head version in the marker probe. Require the final inventory and bytes to remain unchanged during rollback and validate the selected head against the marker in the probe. [infrastructure/identity-event-sink/replay.py:476-482, infrastructure/identity-event-sink/replay.py:557-570]
- [x] [Review][Patch] **High** · Rebuild all five fixture cuts from the expected source instance and scope. Replay accepted a fresh capture that reported 999 admin records for the first cut’s single admin event. Compare canonical records, ranges, positions and digests before accepting lineage. [infrastructure/identity-event-sink/replay.py:176-194]
- [x] [Review][Patch] **Medium** · Protect fixture setup immediately after construction. A forced seed publication error left the listener reachable. Ensure closure on client, seed or observation failure and test that the listener and database are gone before the caller resumes. [infrastructure/identity-event-sink/harness.py:617-652]
- [x] [Review][Patch] **Medium** · Enforce typed capture fields. Missing step kind and `false` in place of zero retries both passed. Validate required fields by step and probe, enforce exact JSON types for flags, counts and epochs, and reject unexpected proof fields. [infrastructure/identity-event-sink/replay.py:257-290, infrastructure/identity-event-sink/replay.py:309-322]
- [x] [Review][Patch] **Medium** · Enforce latest-version flags. Removing `isLatest` passed. Require one boolean latest entry per key consistent with fixture ordering, with the older-head override limited to the designated read. [infrastructure/identity-event-sink/replay.py:165-173]
- [x] [Review][Patch] **Medium** · Preserve immutable metadata. A different ETag for genesis at reinitialization passed. Track each key and version within its own fixture and reject changes to the opaque ETag, body or deletion state across snapshots. [infrastructure/identity-event-sink/replay.py:322-329]
- [x] [Review][Patch] **Medium** · Choose distinct negative targets. The bucket name `foreign-bucket` or the run/attempt pair `other/attempt` can collide with hardcoded test inputs. Derive and check distinct bucket and prefix values before each probe. [infrastructure/identity-event-sink/harness.py:291-311]
- [x] [Review][Patch] **Medium** · Isolate the writer’s head-key restriction. A missing conditional header independently triggers 403. Use an otherwise valid immutable create with checksum, storage and encryption headers and verify no mutation. [infrastructure/identity-event-sink/harness.py:311-314]
- [x] [Review][Patch] **Medium** · Bound embedded JSON parsing. A deeply nested head string escaped as `RecursionError`. Apply the depth limit to embedded documents and normalize decoding failures to `ReplayRefusal`. [infrastructure/identity-event-sink/replay.py:228-235]
- [x] [Review][Patch] **Medium** · Make the zero-contact spy block connections. It currently forwards calls to the real connector. Count and fail immediately on any connection attempt during the refusal block, before network I/O. [infrastructure/identity-event-sink/harness.py:275-282]

#### Offline boundaries

Story 4.30 preflight remains withheld with 10 historical pins and all 12 gaps open. All nine custody bindings remain open. Owner review and monitor appointment remain pending, `runReady=false`, ratification and freeze remain unset, and row #13 remains detached and unset. The Story 4.14 package check reported 17 planned denials and zero live tests. Stage 1 and Scaleway `fr-par` remain on **HOLD** with no replacement approval or downstream release.

#### Rejected

- `R13` (Teardown metric scope, `false`) — The harness creates the workspace with `TemporaryDirectory` and removes its contents before returning.
- `R44` (Digest verification placement, `false`) — `verify_file` verifies raw bytes and `handoff.verify` pins the report including capture digests. Parsed comparison is a semantic operation with no original bytes.
- `R46` (Related deliverables absent from selected diff, `false`) — These files are present at HEAD outside the two-file review scope.
- `R47` (Teardown proof extent, `false`) — The harness creates the workspace with `TemporaryDirectory` and removes its contents before returning.

### 2026-12-19 (Group 3: `handoff.py` and the four retained evidence files)

> **Code review complete.** 8 `decision-needed`, 13 `patch`, 0 `defer`, 4 rejected.

Reviewed the five files from `b9119f09` through the working tree at `2993bb16`, including the Group 2 capture v2 refresh. All four reviewers completed. Seven findings are high and fourteen medium. **Recommendation** — withhold handoff sign-off until the evidence checks and publication recovery are corrected. The retained packet passed the pinned verification. The failures below concern what could be incorrectly certified or lost on a subsequent generation, and how the report describes the observations.

#### Independent checks

- Rehashed both captures, report, index, sources, ten historical pins and four handoff additions. The plan digests, binding digests, five row 6 claims, six row 7 claims, four offline fields and nine open custody bindings agree. Both timelines match the decisions in their captures.
- For each capture, checked 32 snapshots, 138 pages, 261 exact readbacks, 156 recorded PUTs and six distinct before/after drop cases. The two sets of 111 version IDs are disjoint. The nine replay and handoff tests passed. Direct changes to any one of the four evidence files were refused against the original report pin.
- Used disposable copies under `run-with-temp` for publication tests and in-memory changes for the historical draft and pin checks. No report, capture, preflight or implementation file in the checkout was changed during this review.
- Story 4.30 preflight remains withheld with 10 historical pins, all 12 gaps open, monitor pending and `runReady=false`. The Story 4.14 package check confirmed 17 planned denials, zero live tests and no release. Stage 1 and Scaleway `fr-par` remain on **HOLD**.

#### Approved decisions and implementation results

The user selected A1, B1, C1 and D1 and approved all 13 direct patches. All 21 findings are addressed. The original findings and line references below describe the reviewed v2 revision.

- **A1** — The generator takes an exclusive Linux directory lock. Readers use a shared lock and refuse a pending recovery. The generator saves the prior report and index before replacing either, then installs the index last and verifies both. Removing the recovery record commits the verified pair. Recovery retries on the next generation, including after an abrupt exit. Durable recovery state and one named same-filesystem rename slot replace checkout scratch directories. Unlocked readers may observe a partial pair. Capture regeneration remains separate.
- **B1** — The sink independently pins the approved Story 4.30 draft at `sha256:5d508fdb37139a3d7981b7c5cafc8df68c3e17d4bef0a902d7c88f2bc6427ea1`. Scope, owner, binding and evidence must be unset before enrichment. The v1 index lists all ten historical pins plus the four new inputs. The report records eight sources including the draft, generator and imported verifier. The enriched sink identity must match the pinned row 7 provider and clear all sink identity blockers.
- **C1** — The v1 report distinguishes attempted operations from the checkpoint the observer could still prove. It records the actual role denials, restart inputs, corrupt GET, member digest failure and delete-marker outcomes. Claim credit requires the exact Story 4.30 claim and field sets and corresponding replay outcomes from both runs.
- **D1** — Both fresh v3 captures bind the harness and fixture in addition to the adapter. Replay refuses missing or changed producer digests and earlier schemas. The report and handoff stay at v1.

The verification results and current independent pins are in Implementation Notes. Each fresh capture has 32 snapshots, 138 pages, 261 exact readbacks, 156 PUTs and six drop cases. The 111 version IDs per run are disjoint. Both timelines agree. The twelve new tests cover recovery and lock contention, source and artifact drift, claim credit, provider identity, digest arguments and independent verification. No recovery files remained. Administrator review is pending. All nine custody bindings and all twelve preflight gaps remain open. Story 4.14 Stage 1 and Scaleway `fr-par` remain on **HOLD**.

#### Decisions before implementation

**A · Publication and recovery**

- [x] [Review][Decision] **High · Interrupted pair.** An abrupt child exit immediately after the report replacement left the new report with the old index. Verification rejects the mixed pair but generator startup has no recovery. Keep a recoverable publication boundary for both files and verify recovery on restart. [infrastructure/identity-event-sink/handoff.py:451-463, infrastructure/identity-event-sink/handoff.py:452-461]
- [x] [Review][Decision] **High · Recovery stops early.** When restoration of the old index failed after both replacements, the report was never restored and all backups were deleted. Attempt every pending restore independently. Preserve the previous generation if any restore fails, sync directory changes and surface the original and recovery failures. [infrastructure/identity-event-sink/handoff.py:464-472]
- [x] [Review][Decision] **Medium · Termination during commit.** A deferred termination signal during index building installed a valid new pair but returned 143 without a digest. The resulting evidence state is unclear to automation. Define a single commit point. Before commit roll back on cancellation. After verified commit report the installed digest and an unambiguous successful publication. [infrastructure/identity-event-sink/handoff.py:433-474]
- [x] [Review][Decision] **Medium · Publication scratch location.** A forced exit left the staging directory and two backups under the checkout outside wrapper cleanup. Keep disposable staging and test scratch under the wrapper and ensure interrupted generation leaves no unmanaged temporary directories in evidence. [infrastructure/identity-event-sink/handoff.py:440-445]

1. Keep the existing paths, serialize publication, use the index as the commit record, and recover incomplete pairs under the lock before reuse. Keep disposable files under the wrapper and retain only explicit recovery state when necessary.
2. Publish immutable generation directories and atomically switch a single pointer, updating consumers and their pinned paths.

**Recommendation** — Choose 1 to preserve existing paths. Readers must verify both files and refuse a mixed pair. This supports recovery. Readers that ignore the lock can still see an intermediate state.

**B · Draft identity and pin inventory**

- [x] [Review][Decision] **High · Historical inputs not independently bound.** An in-memory historical verifier byte change with updated draft pin and citations passed verification against the original report pin. Substituting draft run and attempt IDs or an existing row 6 owner also passed. The draft itself is not bound. Check the reviewed draft digest before enrichment and preserve all ten original pins. Verify the input scope and target rows are still unset before applying the in-memory overlay. [infrastructure/identity-event-sink/handoff.py:307-310, infrastructure/identity-event-sink/handoff.py:367-381, infrastructure/identity-event-sink/handoff.py:307-316]
- [x] [Review][Decision] **Medium · Four listed pins for fourteen verifications.** The combined 14 pins all rehashed successfully, but the index names four without identifying them as additions to ten historical entries. Make all fourteen verified paths identifiable in the preflight index and test the exact ten-plus-four union. [infrastructure/identity-event-sink/handoff.py:367-392]

1. Anchor the approved draft digest independently in the sink verifier, include it in the report source map and list all fourteen paths in the existing index pin map.
2. Anchor the same draft digest, retain the four-entry map, and explicitly label the ten inherited pins and the four handoff additions separately.

**Recommendation** — Choose 1 so the existing pin map reconciles directly to the verified count. An intentional draft change would need review.

**C · Outcome presentation**

- [x] [Review][Decision] **Medium · Ambiguous timeline.** Lost event and head writes and stale submissions show proven with null reason for the retained frontier. The same timeline uses refused for other publisher outcomes, and readers cannot distinguish them. Distinguish attempted write results from the observer’s retained frontier for failed attempts and refusals. [infrastructure/identity-event-sink/evidence/report.json:172-174, infrastructure/identity-event-sink/evidence/report.json:214-216, infrastructure/identity-event-sink/evidence/report.json:285-287]

1. Keep the report structure and clarify the existing claim descriptions with the publisher outcome, observer outcome and last proven horizon for each affected scenario.
2. Add separate structured publisher and observer outcomes to the report timeline and update its consumers.

**Recommendation** — Choose 1 for the current Administrator report. The detailed operation evidence is already retained in both captures.

**D · Capture producer identity**

- [x] [Review][Decision] **Medium · Producer provenance drift.** After editing the producer in the disposable copy, regeneration changed the reported source digest without recapturing either file. The captures identify only the adapter. Distinguish code present at review from code that produced each capture. [infrastructure/identity-event-sink/handoff.py:134-142, infrastructure/identity-event-sink/handoff.py:257]

1. Record harness and fixture digests in each capture, check them during replay and regenerate both captures and derived files.
2. Label harness and fixture digests as review-time files only. Continue to bind just the adapter at capture time.

**Recommendation** — Choose 1 for reproducible attribution. Make the new fields mandatory and explicitly version the format if existing v2 readers require it.

#### Recommended patches

- [x] [Review][Patch] **High · Concurrent publication.** A second generator exited successfully, then the first rolled back its own failure over that result, producing a mixed pair. Serialize backup, replacement, verification and rollback under one exclusive lock. Make verification readers use the same lock in shared mode. [infrastructure/identity-event-sink/handoff.py:440-471, infrastructure/identity-event-sink/handoff.py:439-472]
- [x] [Review][Patch] **High · Premature rollback registration.** Persistent refusal of renames onto preflight.json made rollback retry that untouched file before report restoration. The new report remained with the old index. Register each destination for rollback only after its replacement succeeds. Test a persistent index rename failure. [infrastructure/identity-event-sink/handoff.py:451-469, infrastructure/identity-event-sink/handoff.py:451-460]
- [x] [Review][Patch] **High · Unbounded claim set.** In a disposable copy one extra row 6 claim was published as demonstrated and verified without a new observation. The actual retained eleven claims match the expected sets. Compare the exact claim keys with Story 4.30 INTEGRATION_CLAIMS, the four offline fields with BINDING_FIELDS minus custody fields, and require the expected replay cases for each claim before awarding credit. [infrastructure/identity-event-sink/handoff.py:286-297]
- [x] [Review][Patch] **High · Wire checksum attribution.** The report groups the corrupted readback with the failures rejected by both roles. Only the object writer got the corrupted response. Publisher and observer instead refused the bad member digest. Describe the writer’s corrupted GET separately from the publisher and observer’s rejection of the wrong member digest. Verify both observations in each capture. [infrastructure/identity-event-sink/handoff.py:85]
- [x] [Review][Patch] **Medium · Unpinned reporting logic.** Changing the generator bytes left the trusted report verifiable. Neither handoff.py nor the imported preflight verifier is in the recorded source set. Add the generator and imported verifier to the existing report source digest map. Test source drift with the original report pin. [infrastructure/identity-event-sink/handoff.py:134-142]
- [x] [Review][Patch] **Medium · Deleted-key create omitted.** Both captures show an injected 412 followed by a separate HTTP 200 that created a version before the adapter refused. The summary describes only conflicts. State the outcomes separately for the injected 412, the natural 200 followed by uniqueness refusal and the rejected head CAS. Verify the new live version and unchanged accepted horizon. [infrastructure/identity-event-sink/evidence/report.json:104-106]
- [x] [Review][Patch] **Medium · Publication regression tests absent.** The suite exercises verification but never runs the generator or checks rollback, concurrent generators or interrupted publication. Add disposable tests for successful publication, failures before and after each replacement, failed verification, failed restoration, process interruption and competing writers. [infrastructure/identity-event-sink/handoff.py:439-472]
- [x] [Review][Patch] **Medium · Drift test gaps.** Isolated index drift is detected today, but removing the disk comparison would leave the sink tests green. Test a changed on-disk index with an unchanged report pin, plus independent capture-byte and report-content changes. Require the specific refusal for each. [infrastructure/identity-event-sink/handoff.py:396-403, infrastructure/identity-event-sink/handoff.py:401-403]
- [x] [Review][Patch] **Medium · Restart limits.** The exporter is reconstructed with the same fence each time. The report can be read as proof of recovering that fence from the store. Describe exactly which local state is discarded and which writer identity and fence are supplied to each fresh exporter. [infrastructure/identity-event-sink/handoff.py:77]
- [x] [Review][Patch] **Medium · Observer head PUT.** The observer PUT denial covers events and its DELETE denial covers the head. The fenced-head claim fails to specify the actual targets. Name the actual denied targets and verbs in the report. Keep the claim within the recorded event PUT and head DELETE checks for the observer. [infrastructure/identity-event-sink/handoff.py:107]
- [x] [Review][Patch] **Medium · Conflicting digest flags.** Passing an incorrect expected digest then the correct one exited zero. The first supplied pin is silently ignored. Reject repeated expected-digest arguments before verification and test both conflicting orderings. [infrastructure/identity-event-sink/handoff.py:484-490]
- [x] [Review][Patch] **Medium · No independent test pin.** Computing the expected report digest from report.json cannot detect substitution of an entirely consistent regenerated packet with a different plan pin. Pass the independently recorded plan digest to the retained-packet test. Verify that a different internally consistent packet fails the original pin. [infrastructure/identity-event-sink/handoff.py:396-400, infrastructure/identity-event-sink/test_sink.py:944-946]
- [x] [Review][Patch] **Medium · Provider blocker coverage.** Removing the digest solely from the enriched sink identity produced provider-identity-digest-missing:sink and still returned providerIdentitySinkBound=true. Normal generation currently copies a valid identity. Reject any unresolved sink identity blocker including a missing digest. Check identity equality with the pinned row 7 provider and exercise the real verifier with only the sink identity incomplete. [infrastructure/identity-event-sink/handoff.py:158-162, infrastructure/identity-event-sink/handoff.py:356-359, infrastructure/identity-event-sink/handoff.py:380]

#### Rejected

- `R7` (Partial staging checks, `false`) — The preflight verifier independently anchors the accepted build receipt and exact rendered staging profile, so an altered retry count or protocol setting cannot pass full verification.
- `R9` (Ambiguous event PUT counts, `false`) — The single PUT is counted for the original lost-ack call. A subsequent exporter pass encounters 412 for the same key with no second committed version. Both operations are present.
- `R26` (Fixture execution outside diff, `false`) — The reviewed file group deliberately consumes the Group 1 and Group 2 implementation and tests available in the checkout.
- `R29` (External checks outside diff, `false`) — The five independent offline checks are separate verification commands in the plan and README. Running them inside the handoff is not required.

### 2026-12-19 (Group 4: `test_sink.py` and `README.md`)

> **Code review complete.** 1 `decision-needed`, 16 `patch`, 0 `defer`, 10 rejected.

All four reviewers completed. The two files changed by 2,212 additions and no deletions from `b9119f09` through the working tree at `2993bb16`. One finding is high, fourteen are medium and two are low.

#### Independent checks

The seven documented offline steps passed under `run-with-temp`. All 48 sink tests and 61 historical tests passed without skips. The pinned handoff verified, all five exporter artifacts matched, the synthetic evidence check passed and Stage 1 remains on HOLD. All twelve preflight gaps and nine custody bindings remain open. No live provider was contacted.

Separate fault injections exposed false passes in the tests and the regeneration instructions. The retained evidence in the checkout was unchanged. Review the report and refresh its independent pin after any README change because the report includes its digest.

#### Approved cancellation decision

The user selected option 1. The final cancellation check is the cutoff for rollback on cancellation. A signal received after that check can still result in a successful publication, even before the generator removes the recovery record. Removing that record remains the commit point. The generator stays unchanged. This decision brings the total to 17 recommended patches.

#### Recommended patches

- [x] [Review][Patch] **High · Failed recapture can publish mixed runs.** The shell commands continue after either capture fails. A prior valid file can be reused by generation. Require both commands to succeed first. In a disposable copy a failed second capture left the prior comparison intact. The snippet published a new report and exited 0, silently presenting an old run as freshly captured. [infrastructure/identity-event-sink/README.md:86-94]
- [x] [Review][Patch] **Medium · Cancellation cutoff.** Document the final cancellation check and add a regression test that sends SIGTERM immediately before recovery record removal. Verify successful exit and the reported digest against the installed pair. [infrastructure/identity-event-sink/README.md:39, infrastructure/identity-event-sink/test_sink.py:1249-1276]
- [x] [Review][Patch] **Medium · Failed setup leaks fixture.** A client or publisher construction error after binding skips tearDown. Register workspace and fixture cleanups at acquisition. Forcing client construction to fail left the fixture open and its database present after unittest returned. [infrastructure/identity-event-sink/test_sink.py:50-86, infrastructure/identity-event-sink/test_sink.py:51-74]
- [x] [Review][Patch] **Medium · Missing checksum never omitted.** Every failing checksum example supplies a checksum. A fixture accepting absent checksums can pass. Check rejection without a created version. [infrastructure/identity-event-sink/test_sink.py:274-294]
- [x] [Review][Patch] **Medium · Lost acknowledgement accepts any history entry.** The test permits genesis or takeover as the returned publication receipt. Match the precise committed head, generation and writer fence. Returning genesis from publish after the real write kept this test green. The separate harness checks a different run. [infrastructure/identity-event-sink/test_sink.py:444-456, infrastructure/identity-event-sink/test_sink.py:451-456]
- [x] [Review][Patch] **Medium · Head marker follows a rogue object.** Observer refusal already has the same reason before adding the marker, so the second case does not isolate it. [infrastructure/identity-event-sink/test_sink.py:633-647]
- [x] [Review][Patch] **Medium · Aggregate coverage counts.** A row can have the wrong fields or claims despite correct totals. Compare exact expected sets by row. [infrastructure/identity-event-sink/test_sink.py:983-1000]
- [x] [Review][Patch] **Medium · Reader failures accepted as expected refusal.** Timeout kills or crashes satisfy the nonzero assertion. Check exit status and refusal reason and fail on timeout. A reader exiting 75 after announcing contention passed. Killed readers satisfy the same check. [infrastructure/identity-event-sink/test_sink.py:1310-1319, infrastructure/identity-event-sink/test_sink.py:1309-1318]
- [x] [Review][Patch] **Medium · Short body has unrelated header defects.** Missing checksum, storage and encryption headers can also cause 400. Supply valid headers for the actual bytes and isolate framing. [infrastructure/identity-event-sink/test_sink.py:1528-1541]
- [x] [Review][Patch] **Medium · Substitution also duplicates version IDs.** Copying the source probe into another leaves duplicate fixture versions. The generic refusal assertion would accept the unrelated duplicate guard. Swap evidence or bind exact refusal. Both substitutions currently give malformed-capture. Since source IDs remain duplicated, reused-probe-fixture could replace that reason unnoticed after a regression. [infrastructure/identity-event-sink/test_sink.py:909-915]
- [x] [Review][Patch] **Medium · Boolean revision masks epoch.** Both fields are False at genesis. Takeover tests True revision only. Test each epoch separately with valid revision. [infrastructure/identity-event-sink/test_sink.py:1951-1984]
- [x] [Review][Patch] **Medium · Stray marker bypasses tested path.** Deleting the head fails before the prefix inventory scan. Test an unrelated marker with valid references, unchanged history and observer horizon zero. [infrastructure/identity-event-sink/test_sink.py:633-647]
- [x] [Review][Patch] **Medium · Wrong version on successful GET.** 404 and 405 or missing references do not exercise a 200 with a valid body and different receipt ID. Exercise conflict reconciliation and require exact-version-mismatch with unchanged inventory. [infrastructure/identity-event-sink/test_sink.py:562-575, infrastructure/identity-event-sink/test_sink.py:1605-1613]
- [x] [Review][Patch] **Medium · Head conflict status unverified.** A natural 412 also raises head-cas-conflict. Check the injected 409 status on the exception and one wire PUT and confirm history is unchanged. [infrastructure/identity-event-sink/test_sink.py:2008-2029]
- [x] [Review][Patch] **Medium · Epoch reuse not isolated.** Identical captures fail other checks. Individually replay two independent captures that share only their epoch and require comparison to refuse. [infrastructure/identity-event-sink/test_sink.py:714-722, infrastructure/identity-event-sink/test_sink.py:830-839, infrastructure/identity-event-sink/test_sink.py:1024-1041]
- [x] [Review][Patch] **Low · Depth boundary untested.** The parser test only tries nesting beyond the documented threshold. Check 127 and 128 levels. [infrastructure/identity-event-sink/test_sink.py:710-712]
- [x] [Review][Patch] **Low · Single socket read for status.** A partial TCP status line causes spurious failures. Parse complete status lines before checking status. [infrastructure/identity-event-sink/test_sink.py:1481-1545, infrastructure/identity-event-sink/test_sink.py:1491-1541]

#### Rejected

- `R4` (Client objects survive restarts, `false`) — The reused clients hold scope, role, token and timeout only. Each request opens a new connection. No checkpoint data survives in the clients.
- `R5` (Two malformed heads share a history, `false`) — The latest head references the original cut directly with a bogus version. Both readers follow that reference before inventory reconciliation and cannot reach the earlier corrupt digest.
- `R12` (Invalid generation members confound anchor checks, `false`) — Both paths validate anchor and fence before members. Bad members yield checkpoint-membership-mismatch instead of the specifically asserted unexplained-generation.
- `R26` (Companion deliverables outside the diff, `false`) — The selected group deliberately omits the previously reviewed modules and artifacts, all present and exercised by the seven verification steps.
- `R27` (Restart retains transport and fence, `false`) — The reused clients hold scope, role, token and timeout only. Each request opens a new connection. No checkpoint data survives in the clients.
- `R28` (Baseline replay separate from compatibility, `false`) — The ticket requires offline protocol behavior and separate preservation of the historical exporter. It does not require the exporter to run against the new fixture. The baseline byte checks passed.
- `R29` (Stale exact transition returns receipt, `false`) — The original publication was already accepted. Reconciliation returns its receipt without advancing history. Competing stale transitions are refused.
- `R30` (Marker create leaves a version, `false`) — The fixture creates a version over a marker and the adapter refuses the nonunique result, as documented in the approved Group 1 and 3 decisions.
- `R31` (Head version follows digest fault, `false`) — The latest head references the original cut directly with a bogus version. Both readers follow that reference before inventory reconciliation and cannot reach the earlier corrupt digest.
- `R33` (Fresh and retained evidence checked separately, `false`) — The ticket permits independent offline checks. The two retained runs replayed and the documented boundary checks all passed. Only the draft is required to remain in memory.

---

_Historical review logs from superseded `main` track (`7eecfcc1`, before merging `origin/story/4-33-group1-review-patches`):_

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
