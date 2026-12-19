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
