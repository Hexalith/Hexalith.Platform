---
title: "Prove the four remaining Keycloak common cut cases offline"
type: feature
ticket: 32
created: 2026-12-18
status: done
baseline_revision: c23cf5e16eb95dd3ea358e5c02469d22b4c79dbd
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - infrastructure/identity-event-source/README.md
  - infrastructure/identity-event-source/evidence/report.json
  - infrastructure/identity-event-source/evidence/preflight.json
  - infrastructure/identity-event-exporter/evidence/staging-intended.json
  - infrastructure/identity-event-exporter/preflight/README.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-the-isolated-identity-event-measurement-preflight-offline.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prove-a-common-cut-for-keycloak-identity-events-offline-plan.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** R3, R15, C1, C2, C3

Prove that a later login cannot hide a lost removal across requests, transactions or restarts. Deliver two independent captures for Administrator review.

## Boundaries & Constraints

**Always:** C1 keeps implementation under `infrastructure/identity-event-source/`. C2 preserves the original files, evidence, ten pins and [preflight restrictions](story-prepare-the-isolated-identity-event-measurement-preflight-offline.md#invariants--boundaries). C3 limits each fixture to one synthetic ordinary group, witnessed removal and re-add, fresh browser login and RP-initiated logout. Use [option A](story-prove-the-four-remaining-keycloak-common-cut-cases-offline.md#notes) and the historical comparator’s PostgreSQL 15.15 digest. Require `javac 21.0.13.1`. Keep raw values private under `run-with-temp`, join children and verify disposal.

**Never:** Fetch tools, dependencies or images, touch existing realms, real identities, shared or hosted services, Platform composition, realm providers, exporter, S3, checkpoints or Story 4.14 resources. No deployment, measurement, appointment, freeze, authorization, ratification or downstream gate change. Story 4.30 owns sign-off.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| R3 C3 | Isolation | Foreign target | Harness shall refuse before contact | Zero connections |
| R15 | AC1 | Generation rotates between requests | On resume Keycloak shall recover original operation, generation and start from server state | Missing, ambiguous, inconsistent or reused evidence shall prevent continuation and advancement |
| R15 | AC2 | Removal committed, event interrupted, later login visible | On separate producer and reader restarts enrollment and pending age shall persist | Either stream missing proof shall hold both at the last proven cut |
| R15 | AC2 | Late delivery and retry | When all registered outcomes reconcile with both complete ranges the reader shall seal one horizon | Permanent loss shall remain open |
| R15 | AC3 | Deferred, error, rollback, no effect and secondary commits | Witness shall identify membership and session outcomes independently of events | A closed range contradicting a proven outcome shall fail coverage |
| R15 | AC4 | Sealed row changed, deleted or epoch reset in separate runs | Reader shall invalidate the baseline across restart | Restoration shall never revive old seals. Resumption requires a distinct complete baseline |
| R3 C2 | AC5 | Two sanitized ledgers | Replay shall reproduce all decisions | Missing, altered or exchanged evidence shall be refused |

</frozen-after-approval>

## Code Map

Under `infrastructure/identity-event-source/` reuse `fixture.workspace`, cleanup, `reader.witness`, audit, Hibernate keys from `provider/Pages.java`, `replay.parse` and digest helpers. Replace driver-seeded registration and volatile `Trial.cut` history only in `v3/`.

## Tasks & Acceptance

- [x] `v3/provider/{Fence,Gate}.java`, `v3/schema.sql` and `v3/fixture.py` — Enroll under the realm lock before mutation. Bind one-use continuations to native browser state. Rotate between requests and independently observe registration and unchanged state before release.
- [x] `v3/fixture.py` and `v3/provider/Gate.java` — Persist retry state with removal. Witness absence before reversal. Interrupt the blocked worker by stopping only the owned producer, verify abort, restart separately from the reader and retry delivery once without repeating removal. Exercise permanent loss independently.
- [x] `v3/reader.py` and `v3/replay.py` — Compare audited effects and per-attempt transaction receipts against retained writes. Exercise LOGIN_ERROR, LOGOUT_ERROR, login rollback, admin errors and secondary writes. Check event tx and session tx+1 separately.
- [x] `v3/reader.py` — Persist scope, aliases, prior seals and invalidations outside event rows. Restart decision process and JVM. Try old seals after restoration with identical membership. Require fresh identity, inventory, both cursor ranges and outcomes.
- [x] `v3/test_source.py` — Cover every matrix edge, reversal guard, tied pages, concurrent commits, quiet and empty cuts. Perturb both ledgers and verify independent digest and semantic refusals.
- [x] `v3/handoff.py`, `v3/evidence/` and `v3/README.md` — Bind both runs, artifacts, source, loaded hooks, declaration, settings and image comparison to row 2. Use identical producer sets for rows 4 and 5. Document outcome matrix, recipe and open staging equivalence.

**AC3 · R15** — For each witnessed outcome the verifier shall compare event types and counts with the predeclared mapping, including zero.

**AC6 · R3 R15 C1 C2** — For each of the seven integration cases the report shall distinguish demonstrated results from open claims. In-memory preflight shall retain all twelve gaps, pending appointment and placement, empty row 13, false readiness and null freeze digest and maximum.

## Implementation Notes

### 2026-12-19 · Independent review digests

- Ledger `sha256:c039e81d7226c8f209ccd2843f7f5fb33152a8c9f5f018f0402ca21d67b9af99`
- Comparison `sha256:936e9a1a5369fde92623c1df0b09e87b6507a574ac9e36f321373e4577872771`
- Report `sha256:e6ac2a43735fe5d10bf5c9069893498d0fed29c5aa912803cb3c8f0556fe2ebc`

### 2026-12-19 · Offline implementation

After the initial compiler refusal, the exact JDK was available under `/usr/lib/jvm/java-21-openjdk-amd64/bin`. Prepending that directory to PATH for each job allowed fresh offline builds. Two diagnostic runs stopped after source edits. After review, fresh captures replaced the original pair. One database timed out before probing and was disposed of before retry. Both retained captures completed against the same source with fresh builds and six distinct realms each. See the [recipe](../../../../../infrastructure/identity-event-source/v3/README.md#reproduction), [case results](../../../../../infrastructure/identity-event-source/v3/evidence/report.json) and [withheld preflight](../../../../../infrastructure/identity-event-source/v3/evidence/preflight.json).

The reader saves the pending enrollment, worker transaction, original event alias, payload digest and subsequent login alongside the last proven frontier. A restart cannot silently discard the pending operation or reset its clock. A separate SQL check exercises the actual schema in an isolated PostgreSQL container with no network. The handoff takes both cursors from the last closed cut, including secondary and error transactions.

Continuation checks now require the committed issuing transaction and original generation. A fresh baseline after a breach requires renewed inventory and hook receipts. The server loaded both JARs and produced matching hook receipts across boots.

A disconnected PostgreSQL client could still commit after lock release with default connection checks. The disposable fixture now sets and verifies `client_connection_check_interval=200ms` and includes the setting in the database evidence. The [SQL check](../../../../../infrastructure/identity-event-source/v3/check_schema.py) interrupts a loopback TCP client during the deferred commit, observes the same transaction abort before unlock and verifies the event and join are absent before retry.

### 2026-12-19 · Post-review patch pass

All 17 open `[Review][Patch]` findings from the 2026-12-19 code review were patched across `v3/replay.py`, `v3/reader.py`, `v3/provider/Gate.java`, `v3/schema.sql`, `v3/fixture.py`, `v3/handoff.py`, `v3/check_schema.py`, `v3/test_source.py`, `v3/README.md`, and `v3/evidence/status.json`:

- **Reader persistence and breach detection (`v3/replay.py`, `v3/reader.py`):** Per-stream seals (`streamSeals`) now detect confirmed sealed-row loss on any complete or suspect-tie stream (including malformed empty native IDs preserved via `SafeAliases`) before returning a range error. Independent witness validation persists witnessed pending and contradicted operations across range errors, `coverage-failure`, and restarts so a later snapshot cannot silently drop `o19` or alter pending outbox identity. Epoch checks now run after validating scope and before rejecting `horizon == 0`; scope mismatch returns `scope` separately from baseline revocation (`invalidated`). Missing mandatory callbacks no longer raise `malformed` before comparison and instead report `coverage-failure`. Issued session aliases are tracked across logout (`reused-session`), and refusal intervals/transactions for `invalid` require strictly increasing, disjoint intervals.
- **Provider, SQL, fixture, and handoff hardening (`v3/provider/Gate.java`, `v3/schema.sql`, `v3/fixture.py`, `v3/handoff.py`, `v3/check_schema.py`):** `hx_enter` distinguishes `unknown-realm` from continuation `no_data_found` (`P0002`), and `Gate.enter` records refusal receipts only on `ForbiddenException` and `SQLException` (`P0002`), failing the capture on operational errors. The fixture presents genuinely consumed `DELETE` and `PUT` writer permits from scheduled requests and verifies 403 rejection with unchanged membership and zero new enrollments. `handoff.publish()` defers `SIGTERM` across replacement, readback verification, and rollback. `v3/evidence/status.json` is documented as a dated manual progress summary outside the verified `report.json` and `preflight.json` outputs.
- **Fresh captures and regressions:** Two independent builds matched all three binaries (`provider.jar`, `gate.jar`, `Pages.class`) byte for byte, two fresh independent captures replaced `ledger.json` and `comparison.json`, and `report.json` and `preflight.json` were regenerated and verified with the updated digests above.

### 2026-12-19 · PR #98 follow-up patch pass

All 20 open `[Review][Patch]` items from the PR #98 follow-up review were patched across `v3/replay.py`, `v3/reader.py`, `v3/provider/Gate.java`, `v3/fixture.py`, `v3/handoff.py`, `v3/test_source.py`, and `v3/README.md`:

- **Continuity, witness, and refusal persistence (`v3/replay.py`, `v3/reader.py`):** Added `witness_seal()` to bind sealed `operations`, `entries`, `effects`, `changes`, and `joins` inside `stream_seal()` and per-stream `streamSeals["witness"]`, catching tampered sealed witness records even when one or both streams have range errors before `record_pending()` can run. Populated `suspect[stream]` on both `jpa-page-disagreement` and all `unresolved-tie` failures (with `e.get("op")` in seal filters) so confirmed sealed-row loss cannot be bypassed. Persisted witnessed `refusals` (`hx_refusal`) inside `state["pending"]` (enforcing `isinstance(item["refusals"], list)` and prefix preservation in `verify_pending()`) so `invalid-continuation` cuts cannot close after restart. Fixed the fallback continuity check without `streamSeals` to use `complete[s] if s in complete else suspect[s]` so an empty complete stream does not raise `KeyError`. Re-raised `Refusal("pending-drift")` inside the `range_error` persistence block instead of swallowing it. Narrowed `SafeAliases.rank()` to return `""` only for `""` and raise `TypeError` for `None`/non-string IDs.
- **Provider, fixture, and handoff hardening (`v3/provider/Gate.java`, `v3/fixture.py`, `v3/handoff.py`):** Checked `hx_fence` realm membership in `Gate.enter` before calling `recover()` so foreign-realm `-post` requests fail with `IllegalStateException("unknown-realm")` without writing `hx_refusal`. Verified `inventory()` probe cleanup deletes `rowcount == 1` so rejected route/verb probes are proven to leave the permit unconsumed. Surfaced per-run `permitReuse` under `captures[*]["runs"][case]` in `report.json` (Option A). Hardened `handoff.publish()` to defer `SIGTERM`, `SIGINT`, and `SIGHUP` while preserving `SIG_IGN`, record `replaced` before `staged.replace(path)`, and `fsync` backups, staged files, and the evidence directory on commit and rollback.
- **Expanded verification and fresh captures (`v3/test_source.py`, `v3/evidence/`):** Populated `streamSeals` in `Tests.decide()`/`state_for()`, added tests for all 20 items (including a real JVM behavioral test against `v3/evidence/gate.jar` for `Gate.enter` and unmocked `reader.read()` -> `reader.snapshot()` -> `SafeAliases` wiring), rebuilt all three binaries with byte-for-byte parity on `javac 21.0.13.1`, captured two fresh independent ledgers (`ledger.json`, `comparison.json`), and regenerated `report.json` and `preflight.json` with the updated digests above.

## Plan Change Log

Story 4.32 closed on 2026-12-19 after Administrator acceptance of the offline fixture evidence (`ledger.json` `sha256:c039e81d7226c8f209ccd2843f7f5fb33152a8c9f5f018f0402ca21d67b9af99`, `comparison.json` `sha256:936e9a1a5369fde92623c1df0b09e87b6507a574ac9e36f321373e4577872771`, `report.json` `sha256:e6ac2a43735fe5d10bf5c9069893498d0fed29c5aa912803cb3c8f0556fe2ebc`, `preflight.json` `sha256:2620047a425750b1f65f739350995d529214f87322a72ca562c0ef7e29baf143`). Both captures replayed 40 decisions identically across 12 distinct disposable realms and epochs with matching hooks, binaries, and consumed-permit reuse proofs. All 26 v3 tests, 61 exporter and preflight tests, 30 Story 4.19 synthetic verdicts, and the Story 4.14 hold check (`17` planned denial checks, `0` live tests) passed.

Closure covers the offline disposable fixture only for Story 4.30 rows 2, 4, and 5. Story 4.30 remains in review with all 12 owner gaps open, independent monitor appointment pending, staging equivalence open (`26.6.4` vs historical `26.7.4`), `runReady=false`, `ratifiedMaximumMs=null`, `frozenManifestSha256=null`, and detached row #13 unset. Story 4.14 remains in progress with Stage 1, provisioning, live qualification, credential issuance, Scaleway `fr-par`, and all downstream gates strictly on HOLD.

## Review Triage Log

| Quick finding | Verdict | Evidence and route |
|---|---|---|
| AC4 · Sealed timestamp zero | High | A validly paged sealed row changed to time zero yielded `unresolved-tie` and left the invalidation list empty. Restoring it then closed the old baseline. Patch the prior-seal check in `v3/replay.py`. |
| AC3 · Absent membership | Medium | Adding the committed event receipt produced by `Gate.retain` alongside a surplus row and join gave `extra-attempt` instead of `coverage-failure`. Patch the zero-count check in `v3/replay.py`. |
| AC3 · Logout refresh | Medium | Moving the observed refresh from 1174 to 1172, before request 1173, still closed the paged cut. Patch `v3/replay.py` to check the session transaction against its issuer. |
| R3 C3 · SQL check cancellation | Medium | The standalone `v3/check_schema.py` process had no handler for SIGTERM. Default termination skips its cleanup and the scratch wrapper only removes local files. Patch the entry point to unwind through owned disposal. |
| AC2, AC3 · Mid-reconcile event/join refusal drops pending witness | High | In `v3/replay.py`, `decide()` only called `record_pending()` for the four terminal refusals (`pending-event`, `coverage-failure`, `invalid-continuation`, `pending-writer`), skipping it when an earlier event/join check (`unregistered-write`, `ambiguous-join`, `orphan`, `pending-write`, `retained-transaction`, `delivery-identity`, `projection`, leftover-join `inventory`, or `malformed`) failed after `witness_reconcile()` succeeded. Patch `decide()` to persist witnessed operations with `events=None` whenever `witness_state["ok"] and not fresh`, add regression tests for both `unregistered-write` on `blocked` and `orphan` on `contradiction`, and recapture both independent ledgers. |

All findings were patched (four initial quick findings, all 17 PR #97 code-review patches, the post-patch quick finding, and all 20 PR #98 follow-up review patches). A final `quick` review lens pass on the PR #98 follow-up diff reported zero findings. Targeted tests, two fresh independent captures, regenerated handoff artifacts, and the full offline verification suite passed on the revised source. The review digests above identify the final captures and regenerated report.

## Design Notes

Isolate changes because historical replay checks disk hashes. A missing callback alone cannot establish closure.

## Verification

Use the exact JDK and cached images and dependencies from the [reproduction recipe](../../../../../infrastructure/identity-event-source/v3/README.md#reproduction).

- Repeat [original replay and comparison tests](../../../../../infrastructure/identity-event-source/README.md#replay-and-reproduce) with [independent digests](story-prove-a-common-cut-for-keycloak-identity-events-offline-plan.md#implementation-notes). Expect 13 decisions each.
- Run two fresh builds and captures in separate workspaces. Independently rehash and replay each. Compare distinct realms and epochs, identical artifacts, hooks, statuses and frontier transitions. Run `run-with-temp python3 -B -m unittest discover -s infrastructure/identity-event-source/v3 -v`.
- Run all [five offline checks](../../../../../infrastructure/identity-event-exporter/preflight/README.md#usage-and-verification). Confirm 17 outstanding access checks and [all holds](../administrator-review-s430-measurement-preflight.md#held-gates-and-preserved-boundaries). Record exclusions, skips and independent findings. Leave incomplete proof open.

### Results on 2026-12-19

- All 26 v3 tests passed with no skips (both with explicit `V3_*_SHA256` environment pins and with plan pins). Two independent builds matched all three binaries (`provider.jar`, `gate.jar`, `Pages.class`) byte for byte (`provider.jar` `sha256:4563ab64741aaa41b946356e1931517b17d0822fe1d91c8fe979726017584b60`, `gate.jar` `sha256:d6b03335612d237ae486896c352022a3d50d0aa79597adfb1c4ac8a26830a893`, `Pages.class` `sha256:269e89f80520df628fa9d66cb1dae155864567bf2bc3680c4f512f672bf54e40`). The two fresh retained ledgers each reproduced 40 decisions with matching hooks, statuses, frontiers, and consumed-permit reuse proofs surfaced under `captures[*]["runs"][case]["permitReuse"]` in `report.json` (Option A). Their 12 realms and epochs are distinct. `v3.handoff --expected-digest` validated rows 2, 4, and 5 with all 12 owner gaps open (`preflight.json` `sha256:2620047a425750b1f65f739350995d529214f87322a72ca562c0ef7e29baf143`). Cleanup found zero remaining fixture containers or networks (`label=hexalith.identity-source.owner`).
- Isolation and continuation tests confirmed zero foreign connections (including same-origin foreign-realm login, form, and admin probes), original enrollment across rotation, refusal of missing, substituted, ambiguous and reused proof with strictly ordered disjoint refusal intervals (rejecting overlapping intervals even with distinct txids), behavioral separation in compiled `gate.jar` of foreign-realm `-post` (`unknown-realm`, zero `hx_refusal`), in-realm `ForbiddenException`/`P0002` refusals, and operational SQL errors (`40001`/`P0001`, non-`-post` `P0002`), persistence of witnessed `hx_refusal` rows across restarts and range errors, and genuinely consumed `DELETE`/`PUT` writer permit rejection (plus unconsumed probe-permit verification in `inventory()` and tampered `permitReuse` validation in `verify_run`).
- Delivery and restart tests traced the pending age to the original removal, persisted witnessed enrollment across range errors (`incomplete-range` and count mismatch), propagated `pending-drift` instead of swallowing it when `state["pending"]` is non-empty, verified retained-event drift and `prior` event preservation across intermediate range errors/restarts, verified `post_loop` prevents mid-reconcile refusals from freezing empty `events` on unresolved `o19`, and preserved contradicted operation `o19` across restart. Both streams held at 1 across restarts and through disposal without retry; one retry closed both at 4. Audit, reversal, session-reuse, and contradiction tests checked the outcome mapping through 9, refused wrong event kind at unchanged multiplicity, refused missing `"event"` receipts on `rollback` and `login-rollback`, refused error records sharing the request transaction, reported missing mandatory callbacks as `coverage-failure`, and held at 9 on generation 10 contradiction.
- All three breach runs refused restored history after restart, including breaches detected when the other stream is incomplete, tampered sealed witness records during single- or dual-stream range errors (`witness_seal`/`stream_seal`), sealed-row loss on `jpa-page-disagreement` and non-`bad` `unresolved-tie`, fallback continuity checks without `streamSeals` on empty complete streams, malformed empty native replacement keys via unmocked `reader.read()` -> `reader.snapshot()` -> `SafeAliases` wiring (with `SafeAliases.rank()` rejecting `None`/non-string IDs), clearing `streamSeals` on fresh baselines, and epoch reset at horizon 0; null/mismatched scope is rejected as `scope` rather than `invalidated`. Each required a distinct baseline with complete ranges, inventory, receipts and effects. The independent capture test rejected omissions, alterations and exchanges for both ledgers. `handoff.publish()` deferred `SIGTERM`, `SIGINT`, and `SIGHUP` while preserving `SIG_IGN`, ordered `replaced` before `replace()`, and `fsync`ed backups, staged files, and directory across pair replacement, verification, and rollback. Tie, interleaving and empty and quiet range checks passed. The report distinguishes all seven fixture observations from open claims (`status.json` is documented as a dated manual record outside verified outputs). Staging equivalence and Administrator review remain open.
- From `infrastructure/identity-event-source/`, `run-with-temp python3 -B -m v3.check_schema` passed. PostgreSQL 15.15 retained the original enrollment after rotation, refused reused or inconsistent proof (including altering only stored `hx_continuation.generation` while leaving it unspent, and distinguishing `unknown-realm` from `no_data_found`), reported aborted transactions on TCP disconnect before unlock, and committed the retry with the saved event ID. This check uses placeholder inputs.
- Both historical Story 4.31 ledgers reproduced 13 decisions each and the retained handoff verified. All 51 historical tests passed (0 skipped). All five offline boundary checks passed: `verify_preflight.py` (`pinnedInputsVerified=10`, `unresolvedCount=12`, `runReady=false`, `ratifiedMaximumMs=null`, `frozenManifestSha256=null`), 61 exporter and preflight tests (0 skipped), Story 4.29 build and replay byte-for-byte parity, 30 matching Story 4.19 synthetic verdicts (`runReady=false`), and Story 4.14 `check_package.py` (`plannedDenialChecks=17`, `liveTestsRun=0`, `providerConfigurationVerified=false`, `authorizationGranted=false`, `stage1Released=false`).
- The draft kept ten historical pins, twelve gaps, pending appointment and placement, empty detached authorization row 13, false readiness, null freeze digest and null maximum. All Story 4.30 and Story 4.14 holds and offline boundaries remain unchanged.

## Code Review

### 2026-12-19

**Code review complete.** 0 `decision-needed`, 17 `patch`, 0 `defer`, 6 rejected.

**Request changes before closing Story 4.32.** The four high-severity findings concern the reader’s decision after a refusal and restart. I reproduced each with observations derived from both retained captures. The normal replay schedule passes. It does not include these combinations of failures or a read after the final contradiction.

Reviewed PR #97 from `c23cf5e1` to `f2363b9e`. The merge at `61645e17` has the same tree. All four review lenses completed offline. The plan supplied the three expected digests. The additional replay checks below changed in-memory observations or disposable reader state. The original digest checks rejected changed bytes. For the duplicated refusal and null scope cases, supplying a new digest let the altered observations pass all 40 decisions in each ledger.

| Criterion | Offline result | Remaining work |
| --- | --- | --- |
| AC1 · Request continuation | Rotation preserved the original login. The four form probes returned 403. A separate PostgreSQL check rejected a changed saved generation and left the proof unspent. | Distinguish expected denials from operational errors and require separate evidence for each denial. |
| AC2 · Pending and late writers | Both streams held at 1 through separate restarts and advanced to 4 after retry. The no-retry case held at 1 through disposal. | Persist earlier observations when the first range is incomplete or a contradictory cut is followed by another read. |
| AC3 · Asynchronous and error transactions | The scheduled paths reconciled through generation 9. Removing the mandatory event produced a coverage failure at 10. | Classify a missing callback correctly, preserve the contradiction and ensure a second login has a fresh session. |
| AC4 · Reset and retention loss | All three isolated breaches invalidated the baseline under the scheduled conditions. | Ensure a second fault cannot mask a confirmed breach. Prove restoration used the original scope. |
| AC5 · Reproducibility | Each retained ledger replayed 40 decisions. Two independent builds matched both JARs and the reader class byte for byte. Same-origin foreign-realm probes produced zero calls. | Strengthen semantic checks on refusal and restoration records. Exercise a genuinely spent writer permit. |
| AC6 · Handoff | The report separates observed and open claims for all seven cases. Ties, interleaving, quiet cuts and terminal pages replayed. The draft retained ten pins and twelve gaps. | Protect report and index publication against interruption and identify the manual progress summary. |

#### High severity

- [x] [Review][Patch] AC2 · Save pending enrollment even when range checks fail [infrastructure/identity-event-source/v3/replay.py:481]
  Removing the first blocked read’s user terminal page returned `incomplete-range` with no saved pending operation. After a reader restart, a retry with a changed payload digest closed both streams at 4. A count mismatch followed by the intervening login and restarts reproduced the same result. Persist independently witnessed enrollment and outbox identity before validating both ranges.
- [x] [Review][Patch] AC2 and AC3 · Remember a contradicted removal across restart [infrastructure/identity-event-source/v3/replay.py:554]
  After the generation 10 coverage failure, I reloaded the reader state and supplied generation 9 history with a later observation time, a higher transaction ID and horizon 10. The reader closed both streams at 10 without operation `o19`. Retain the witnessed operation until its required event reconciles. The scheduled capture ends at the original failure.
- [x] [Review][Patch] AC4 · Preserve evidence of a sealed row changing or disappearing when the other stream is incomplete [infrastructure/identity-event-source/v3/replay.py:481]
  A complete admin range showed the change or deletion. Removing the user terminal page made the reader return `incomplete-range` before recording the breach. After restoration and restart the original baseline closed at 3. Check each complete stream for proven loss before returning a range error.
- [x] [Review][Patch] AC4 · Record an epoch change at the initial generation [infrastructure/identity-event-source/v3/replay.py:437]
  A reset to generation 1 leaves horizon 0. The positive-horizon test returned `snapshot` before checking the epoch. After restoration and restart the old baseline closed at 3. Check the observed epoch after validating the snapshot scope and before rejecting an empty horizon.

#### Medium severity

- [x] [Review][Patch] AC3 · Report a missing mandatory callback as a coverage failure [infrastructure/identity-event-source/v3/replay.py:245]
  With the committed request and delete audit intact, removing the event receipt and join from the final missing-row case produced `malformed` when the receipt lookup failed. Both streams held at 9. Compare the witnessed outcome with the empty range before requiring a receipt for a write that never ran.
- [x] [Review][Patch] AC1 and AC5 · Require distinct refusal transactions for each invalid form [infrastructure/identity-event-source/v3/replay.py:849]
  Reusing the first refusal transaction and witness interval under the next two labels passed all 40 decisions in semantic comparison. Require strictly increasing transaction IDs and separate ordered observation intervals.
- [x] [Review][Patch] AC4 and AC5 · Verify that restoration presents the original baseline [infrastructure/identity-event-source/v3/replay.py:472]
  Replacing the restored scope with null passed semantic comparison because scope mismatch and baseline revocation both return `invalidated`. Check the original scope separately before crediting refused reuse.
- [x] [Review][Patch] AC1 · Separate operational errors from invalid continuations [infrastructure/identity-event-source/v3/provider/Gate.java:140]
  The POST handler catches every exception from recovery and enrollment. An unrelated SQL failure can produce the same refusal receipt and 403 as invalid proof if the subsequent insert succeeds. Record only expected refusals and fail the capture on operational errors.
- [x] [Review][Patch] AC5 · Present a previously consumed writer permit [infrastructure/identity-event-source/v3/fixture.py:816]
  The driver deletes the unused permit before the reuse probe. Repeat a successful scheduled request with its original permit and verify rejection without new enrollment or a membership change.
- [x] [Review][Patch] AC3 · Reject a repeated session alias after logout [infrastructure/identity-event-source/v3/replay.py:206]
  Substituting the first login’s alias consistently in the second login’s witness and event still closed generation 6. Track issued aliases across logout to establish a fresh session.
- [x] [Review][Patch] AC4 · Record confirmed sealed-row loss when a replacement key is malformed [infrastructure/identity-event-source/v3/reader.py:166]
  An empty native ID raises `alias-exhausted` before the decision process runs. Capture stops with the previous reader file intact. Test restoration after that failure and persist independently confirmed history loss.
- [x] [Review][Patch] AC6 · Protect report and index publication from termination [infrastructure/identity-event-source/v3/handoff.py:329]
  In a disposable directory, SIGTERM between replacements left the new report beside the old index. Defer termination during replacement and rollback, then verify the pair.
- [x] [Review][Patch] AC5 · Add a same-origin foreign-realm regression [infrastructure/identity-event-source/v3/test_source.py:356]
  The suite varies host, scheme and port. Additional login and form probes on another realm at the same origin passed with zero observations or submissions. Keep both checks in the suite.
- [x] [Review][Patch] AC3 · Test wrong event type at unchanged multiplicity [infrastructure/identity-event-source/v3/test_source.py:666]
  Replacing the retry deletion with a creation while retaining its join and transaction produced `coverage-failure` and held both streams at 1. Add that case alongside the existing count changes.
- [x] [Review][Patch] AC3 · Test error records sharing the request transaction [infrastructure/identity-event-source/v3/test_source.py:639]
  Aligning the receipt, join and event transaction with the request produced `event-transaction` for both LOGIN_ERROR and LOGOUT_ERROR. Preserve both negative tests.
- [x] [Review][Patch] AC1 · Change only the stored continuation generation in the SQL test [infrastructure/identity-event-source/v3/check_schema.py:38]
  The existing SQL probe alters the issuer’s generation. Add the independently checked case that changes the saved generation alone, checks refusal and unspent state, restores the generation and resumes successfully.

#### Low severity

- [x] [Review][Patch] AC6 · Document the manual progress summary [infrastructure/identity-event-source/v3/handoff.py:307]
  The reproduction procedure refreshes the report and index while `status.json` retains earlier digests and test counts. Identify it as a dated manual record outside the verified outputs.

#### Offline verification

The 20 v3 tests, 51 historical tests and 61 exporter and preflight tests passed without skips. Both historical ledgers reproduced 13 decisions each. The PostgreSQL check passed, including disconnect and retry. The five boundary checks passed, including byte parity, 30 matching synthetic verdicts, 17 outstanding access checks and zero live checks.

Two fresh captures using the cached Keycloak and PostgreSQL images each replayed all 40 scheduled decisions in six disposable realms. The second also passed the handoff comparison against the retained primary ledger. Both temporary workspaces were removed. The final ownership check found zero fixture containers and zero fixture networks. The checked-in evidence is unchanged.

Administrator review and staging equivalence remain open. Appointment and placement remain pending. Row 13 is empty, readiness is false and the freeze digest and ratified maximum remain null. No downstream gate changed.

#### Rejected

- `false` · Missing per-boot hook logs. Capture independently checks each boot’s loaded artifacts, hook count and matching digests before retaining the common set.
- `false` · Fault queries could affect another realm. The selected operations each write a single admin event in a dedicated fixture database with one target realm. No conflicting native ID in that table was established.
- `false` · The interrupted outcome must declare zero events. The declared count of one is required for closure. The no-retry case stays open and the report records the missing event.
- `false` · Recovery must survive loss of the driver. The required restarts cover the producer and reader. The driver remains the independent witness.
- `false` · Every route and stream needs a separate breach run. The ticket specifies selected browser and retention cases. The report describes the bounded coverage.
- `false` · The two captures require separate verifier implementations. The ticket requires independent executions and an independent effect witness. Both runs use the same replay rules.

### 2026-12-19 · PR #98 follow-up review

**Code review complete.** 0 `decision-needed`, 20 `patch`, 0 `defer`, 2 rejected.

**Request changes before closing Story 4.32.** All 17 prior `[Review][Patch]` findings plus the post-patch quick finding were verified offline alongside the regenerated capture/report digests, byte-for-byte Java 21 build parity, isolated PostgreSQL check, Story 4.31 historical regressions, and all Story 4.30/4.14 holds. However, four-lens independent inspection of PR #98 (`61645e17..9c938820`) surfaced four empirically reproduced high-severity defects in the new reader/replay logic (`stream_seal` witness omission poisoning `state["pending"]`, `continuity-loss` bypass on `jpa-page-disagreement` and non-`bad` `unresolved-tie`, dropped `hx_refusal` across restarts on `invalid-continuation`, and `KeyError` in the empty-stream fallback path), plus 14 medium-severity defects/verification gaps (including Option A chosen to surface `permitReuse` in `report.json`) and 2 low-severity items.

#### Patch

- [x] [Review][Patch] High · `stream_seal()` omits sealed witness records, missing witness continuity loss and allowing tampered sealed ops to poison `state["pending"]` during a range error [infrastructure/identity-event-source/v3/replay.py:114]
- [x] [Review][Patch] High · Confirmed sealed-row loss is bypassed on `jpa-page-disagreement` and non-`bad` `unresolved-tie` failures [infrastructure/identity-event-source/v3/replay.py:618]
- [x] [Review][Patch] High · `state["pending"]` does not persist witnessed `refusals` (`hx_refusal`), allowing `invalid-continuation` cuts to close after restart [infrastructure/identity-event-source/v3/replay.py:495]
- [x] [Review][Patch] High · Fallback continuity check without `streamSeals` treats an empty complete stream as falsy and raises `KeyError` [infrastructure/identity-event-source/v3/replay.py:655]
- [x] [Review][Patch] Medium · Surface per-run `permitReuse` under `captures[*]["runs"][case]` in `report.json` (Option A) and regenerate `report.json`/`preflight.json` [infrastructure/identity-event-source/v3/handoff.py:169]
- [x] [Review][Patch] Medium · `Gate.enter` evaluates `recover()` before checking realm membership, allowing foreign-realm `-post` requests to write into `hx_refusal` [infrastructure/identity-event-source/v3/provider/Gate.java:140]
- [x] [Review][Patch] Medium · The `range_error` persistence block swallows `Refusal("pending-drift")` from `verify_pending()` [infrastructure/identity-event-source/v3/replay.py:661]
- [x] [Review][Patch] Medium · `handoff.publish()` signal deferral and atomic pair rollback are incomplete (`SIGINT`/`SIGHUP`, `replaced` ordering, `SIG_IGN`, `fsync`) [infrastructure/identity-event-source/v3/handoff.py:318]
- [x] [Review][Patch] Medium · `Tests.decide()` leaves `state["streamSeals"]` empty, bypassing per-stream seal checks in unit tests [infrastructure/identity-event-source/v3/test_source.py:563]
- [x] [Review][Patch] Medium · Range-error `verify_pending` guard is untested when `state["pending"]` is non-empty [infrastructure/identity-event-source/v3/test_source.py:788]
- [x] [Review][Patch] Medium · Clearing `streamSeals` on a fresh baseline is untested [infrastructure/identity-event-source/v3/test_source.py:921]
- [x] [Review][Patch] Medium · Missing `"event"` receipt guard for `"rollback"` and `"login-rollback"` is untested [infrastructure/identity-event-source/v3/test_source.py:669]
- [x] [Review][Patch] Medium · Retained-event drift verification in `verify_pending` and `prior` event preservation in `record_pending` are untested [infrastructure/identity-event-source/v3/test_source.py:617]
- [x] [Review][Patch] Medium · `post_loop` guard preventing mid-reconcile refusals from freezing empty `events` on unresolved operations is untested [infrastructure/identity-event-source/v3/test_source.py:878]
- [x] [Review][Patch] Medium · `reader.read()` wiring of `SafeAliases` is masked by mocking `reader.snapshot()` [infrastructure/identity-event-source/v3/test_source.py:1031]
- [x] [Review][Patch] Medium · `Gate.enter` separation of operational SQL errors from `P0002` continuation refusals has no behavioral test [infrastructure/identity-event-source/v3/provider/Gate.java:146]
- [x] [Review][Patch] Medium · `verify_run` validation of tampered `permitReuse` records is untested [infrastructure/identity-event-source/v3/test_source.py:998]
- [x] [Review][Patch] Medium · Missing negative tests for overlapping `denial-proof` intervals and `Driver.reuse_permit()` `PUT`/`after_reqs` branches [infrastructure/identity-event-source/v3/test_source.py:973]
- [x] [Review][Patch] Low · `SafeAliases.rank()` collapses `None`/non-string IDs to `""` across all snapshot queries [infrastructure/identity-event-source/v3/reader.py:99]
- [x] [Review][Patch] Low · `inventory()` probe cleanup does not verify that rejected route/verb probes left the permit unconsumed [infrastructure/identity-event-source/v3/fixture.py:851]

#### Rejected

- `low` · Consumed-permit reuse lacks a server-side DB refusal xid in `Gate.authorize` and extra count checks in `Driver.reuse_permit()`. Cumulative event/audit/join invariants are already checked by `reconcile()`, `before["tx"] < after["tx"]` is checked by `verify_run()`, and adding a DB refusal receipt to a fixture-internal admin gate creates schema/Java/ledger complexity beyond AC5.
- `false` · `Driver.reuse_permit()` raising `AttributeError` when called before any writer `submit()`. Every call site in `fixture.py` (`669`, `690`, `745`) executes strictly after a completed writer `DELETE`/`PUT` `submit()`.
