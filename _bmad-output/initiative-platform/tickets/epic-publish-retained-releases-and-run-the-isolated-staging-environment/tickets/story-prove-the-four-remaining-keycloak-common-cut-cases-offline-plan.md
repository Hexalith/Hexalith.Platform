---
title: "Prove the four remaining Keycloak common cut cases offline"
type: feature
ticket: 32
created: 2026-12-18
status: built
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

- Ledger `sha256:51b03444b5927c846675ba01aec1912290abe6579c5643a35ef8708e15566720`
- Comparison `sha256:f01d5fc4ef5b9c6791df764549d1778611243320312fa4fcd4cc9f9da7da3432`
- Report `sha256:dc6f573ca1b3900f3ec59362a6f1032a55667705f36926d10de317f1d17281d5`

### 2026-12-19 · Offline implementation

After the initial compiler refusal, the exact JDK was available under `/usr/lib/jvm/java-21-openjdk-amd64/bin`. Prepending that directory to PATH for each job allowed fresh offline builds. Two diagnostic runs stopped after source edits. After review, fresh captures replaced the original pair. One database timed out before probing and was disposed of before retry. Both retained captures completed against the same source with fresh builds and six distinct realms each. See the [recipe](../../../../../infrastructure/identity-event-source/v3/README.md#reproduction), [case results](../../../../../infrastructure/identity-event-source/v3/evidence/report.json) and [withheld preflight](../../../../../infrastructure/identity-event-source/v3/evidence/preflight.json).

The reader saves the pending enrollment, worker transaction, original event alias, payload digest and subsequent login alongside the last proven frontier. A restart cannot silently discard the pending operation or reset its clock. A separate SQL check exercises the actual schema in an isolated PostgreSQL container with no network. The handoff takes both cursors from the last closed cut, including secondary and error transactions.

Continuation checks now require the committed issuing transaction and original generation. A fresh baseline after a breach requires renewed inventory and hook receipts. The server loaded both JARs and produced matching hook receipts across boots.

A disconnected PostgreSQL client could still commit after lock release with default connection checks. The disposable fixture now sets and verifies `client_connection_check_interval=200ms` and includes the setting in the database evidence. The [SQL check](../../../../../infrastructure/identity-event-source/v3/check_schema.py) interrupts a loopback TCP client during the deferred commit, observes the same transaction abort before unlock and verifies the event and join are absent before retry.

## Plan Change Log

## Review Triage Log

| Quick finding | Verdict | Evidence and route |
|---|---|---|
| AC4 · Sealed timestamp zero | High | A validly paged sealed row changed to time zero yielded `unresolved-tie` and left the invalidation list empty. Restoring it then closed the old baseline. Patch the prior-seal check in `v3/replay.py`. |
| AC3 · Absent membership | Medium | Adding the committed event receipt produced by `Gate.retain` alongside a surplus row and join gave `extra-attempt` instead of `coverage-failure`. Patch the zero-count check in `v3/replay.py`. |
| AC3 · Logout refresh | Medium | Moving the observed refresh from 1174 to 1172, before request 1173, still closed the paged cut. Patch `v3/replay.py` to check the session transaction against its issuer. |
| R3 C3 · SQL check cancellation | Medium | The standalone `v3/check_schema.py` process had no handler for SIGTERM. Default termination skips its cleanup and the scratch wrapper only removes local files. Patch the entry point to unwind through owned disposal. |

All four findings were patched. Targeted tests and the full suite passed on the revised source. The review digests above identify the new captures and regenerated report.

## Design Notes

Isolate changes because historical replay checks disk hashes. A missing callback alone cannot establish closure.

## Verification

Use the exact JDK and cached images and dependencies from the [reproduction recipe](../../../../../infrastructure/identity-event-source/v3/README.md#reproduction).

- Repeat [original replay and comparison tests](../../../../../infrastructure/identity-event-source/README.md#replay-and-reproduce) with [independent digests](story-prove-a-common-cut-for-keycloak-identity-events-offline-plan.md#implementation-notes). Expect 13 decisions each.
- Run two fresh builds and captures in separate workspaces. Independently rehash and replay each. Compare distinct realms and epochs, identical artifacts, hooks, statuses and frontier transitions. Run `run-with-temp python3 -B -m unittest discover -s infrastructure/identity-event-source/v3 -v`.
- Run all [five offline checks](../../../../../infrastructure/identity-event-exporter/preflight/README.md#usage-and-verification). Confirm 17 outstanding access checks and [all holds](../administrator-review-s430-measurement-preflight.md#held-gates-and-preserved-boundaries). Record exclusions, skips and independent findings. Leave incomplete proof open.

### Results on 2026-12-19

- All 20 v3 tests passed with no skips. Two independent builds matched all three binaries byte for byte. The two retained ledgers each reproduced 40 decisions with matching hooks, statuses and frontiers. Their 12 realms and epochs are distinct. Cleanup found no remaining fixture containers or networks.
- Isolation and continuation tests confirmed zero foreign connections, original enrollment across rotation and refusal of missing, substituted, ambiguous and reused proof.
- Delivery and restart tests traced the pending age to the original removal. Both streams held at 1 across restarts and through disposal without retry. One retry closed both at 4. Audit, reversal and contradiction tests checked the outcome mapping through 9 and refused the missing mandatory event at 10.
- All three breach runs refused restored history after restart. Each required a distinct baseline with complete ranges, inventory, receipts and effects. The independent capture test rejected omissions, alterations and exchanges for both ledgers. Tie, interleaving and empty and quiet range checks passed. The report distinguishes all seven fixture observations from open claims. Staging equivalence and Administrator review remain open.
- From `infrastructure/identity-event-source/`, `run-with-temp python3 -B -m v3.check_schema` passed. PostgreSQL 15.15 retained the original enrollment after rotation, refused reused or inconsistent proof, reported aborted transactions and committed the retry with the saved event ID. This check uses placeholder inputs.
- Both historical ledgers reproduced 13 decisions each and the retained handoff verified. All 51 historical tests passed. The five boundary checks passed, including 61 exporter and preflight tests, byte parity, 30 matching synthetic verdicts, 17 outstanding access checks and zero live checks.
- The draft kept ten historical pins, twelve gaps, pending appointment and placement, empty detached authorization, false readiness, null freeze digest and null maximum. All holds remain unchanged.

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

- [ ] [Review][Patch] AC2 · Save pending enrollment even when range checks fail [infrastructure/identity-event-source/v3/replay.py:481]
  Removing the first blocked read’s user terminal page returned `incomplete-range` with no saved pending operation. After a reader restart, a retry with a changed payload digest closed both streams at 4. A count mismatch followed by the intervening login and restarts reproduced the same result. Persist independently witnessed enrollment and outbox identity before validating both ranges.
- [ ] [Review][Patch] AC2 and AC3 · Remember a contradicted removal across restart [infrastructure/identity-event-source/v3/replay.py:554]
  After the generation 10 coverage failure, I reloaded the reader state and supplied generation 9 history with a later observation time, a higher transaction ID and horizon 10. The reader closed both streams at 10 without operation `o19`. Retain the witnessed operation until its required event reconciles. The scheduled capture ends at the original failure.
- [ ] [Review][Patch] AC4 · Preserve evidence of a sealed row changing or disappearing when the other stream is incomplete [infrastructure/identity-event-source/v3/replay.py:481]
  A complete admin range showed the change or deletion. Removing the user terminal page made the reader return `incomplete-range` before recording the breach. After restoration and restart the original baseline closed at 3. Check each complete stream for proven loss before returning a range error.
- [ ] [Review][Patch] AC4 · Record an epoch change at the initial generation [infrastructure/identity-event-source/v3/replay.py:437]
  A reset to generation 1 leaves horizon 0. The positive-horizon test returned `snapshot` before checking the epoch. After restoration and restart the old baseline closed at 3. Check the observed epoch after validating the snapshot scope and before rejecting an empty horizon.

#### Medium severity

- [ ] [Review][Patch] AC3 · Report a missing mandatory callback as a coverage failure [infrastructure/identity-event-source/v3/replay.py:245]
  With the committed request and delete audit intact, removing the event receipt and join from the final missing-row case produced `malformed` when the receipt lookup failed. Both streams held at 9. Compare the witnessed outcome with the empty range before requiring a receipt for a write that never ran.
- [ ] [Review][Patch] AC1 and AC5 · Require distinct refusal transactions for each invalid form [infrastructure/identity-event-source/v3/replay.py:849]
  Reusing the first refusal transaction and witness interval under the next two labels passed all 40 decisions in semantic comparison. Require strictly increasing transaction IDs and separate ordered observation intervals.
- [ ] [Review][Patch] AC4 and AC5 · Verify that restoration presents the original baseline [infrastructure/identity-event-source/v3/replay.py:472]
  Replacing the restored scope with null passed semantic comparison because scope mismatch and baseline revocation both return `invalidated`. Check the original scope separately before crediting refused reuse.
- [ ] [Review][Patch] AC1 · Separate operational errors from invalid continuations [infrastructure/identity-event-source/v3/provider/Gate.java:140]
  The POST handler catches every exception from recovery and enrollment. An unrelated SQL failure can produce the same refusal receipt and 403 as invalid proof if the subsequent insert succeeds. Record only expected refusals and fail the capture on operational errors.
- [ ] [Review][Patch] AC5 · Present a previously consumed writer permit [infrastructure/identity-event-source/v3/fixture.py:816]
  The driver deletes the unused permit before the reuse probe. Repeat a successful scheduled request with its original permit and verify rejection without new enrollment or a membership change.
- [ ] [Review][Patch] AC3 · Reject a repeated session alias after logout [infrastructure/identity-event-source/v3/replay.py:206]
  Substituting the first login’s alias consistently in the second login’s witness and event still closed generation 6. Track issued aliases across logout to establish a fresh session.
- [ ] [Review][Patch] AC4 · Record confirmed sealed-row loss when a replacement key is malformed [infrastructure/identity-event-source/v3/reader.py:166]
  An empty native ID raises `alias-exhausted` before the decision process runs. Capture stops with the previous reader file intact. Test restoration after that failure and persist independently confirmed history loss.
- [ ] [Review][Patch] AC6 · Protect report and index publication from termination [infrastructure/identity-event-source/v3/handoff.py:329]
  In a disposable directory, SIGTERM between replacements left the new report beside the old index. Defer termination during replacement and rollback, then verify the pair.
- [ ] [Review][Patch] AC5 · Add a same-origin foreign-realm regression [infrastructure/identity-event-source/v3/test_source.py:356]
  The suite varies host, scheme and port. Additional login and form probes on another realm at the same origin passed with zero observations or submissions. Keep both checks in the suite.
- [ ] [Review][Patch] AC3 · Test wrong event type at unchanged multiplicity [infrastructure/identity-event-source/v3/test_source.py:666]
  Replacing the retry deletion with a creation while retaining its join and transaction produced `coverage-failure` and held both streams at 1. Add that case alongside the existing count changes.
- [ ] [Review][Patch] AC3 · Test error records sharing the request transaction [infrastructure/identity-event-source/v3/test_source.py:639]
  Aligning the receipt, join and event transaction with the request produced `event-transaction` for both LOGIN_ERROR and LOGOUT_ERROR. Preserve both negative tests.
- [ ] [Review][Patch] AC1 · Change only the stored continuation generation in the SQL test [infrastructure/identity-event-source/v3/check_schema.py:38]
  The existing SQL probe alters the issuer’s generation. Add the independently checked case that changes the saved generation alone, checks refusal and unspent state, restores the generation and resumes successfully.

#### Low severity

- [ ] [Review][Patch] AC6 · Document the manual progress summary [infrastructure/identity-event-source/v3/handoff.py:307]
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
