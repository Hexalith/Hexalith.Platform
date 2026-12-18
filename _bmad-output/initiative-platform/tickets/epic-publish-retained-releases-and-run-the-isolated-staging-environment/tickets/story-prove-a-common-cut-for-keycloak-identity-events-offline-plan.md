---
title: Prove a common cut for Keycloak identity events offline
type: feature
ticket: 31
created: 2026-12-18
status: built
baseline_revision: f8e0c1393922c20573c31a0280ad416b3ba24df6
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
  - infrastructure/identity-event-exporter/preflight/README.md
  - docs/contracts/realm-contract-v1.md
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/execution-plan.md
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/solution-design-story-4-19.md
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/measurement-evidence.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-the-isolated-identity-event-measurement-preflight-offline.md
---

<frozen-after-approval reason="human-owned intent">

## Intent

**Traces:** R3, R15

Prove both retained streams stop at the last closed generation while a removal event is outstanding, even after a later login commits. Reproduce the hold and eventual shared cut from independent, sanitized fixture observations.

## Boundaries & Constraints

**Always:** C1 infrastructure-only provider and harness. C2 disposable pinned components, SQLite for comparison only. C3 synthetic ordinary group, witnessed re-add, fresh OIDC browser login and RP-initiated logout. Build and exercise under `run-with-temp`, keep raw bodies and credentials in private scratch, and wait for cleanup.

**Decision:** Use Keycloak 26.6.4 at `sha256:0aae0de7fca85525f727d3354df17896092de8bb26ae4c12d89c77e5df8cbce4` for the fixture only. Report the historical 26.7.4 digest separately and preserve all ten original pins.

**Never:** Use an existing realm, deploy, publish checkpoints, access S3 or Story 4.14 resources, appoint the monitor, authorize measurement or change accepted exporter bytes. Owner review stays with the Administrator.

## I/O & Edge-Case Matrix

| ID | When or if | Required observation |
| --- | --- | --- |
| R3, C3 | Configuration names a foreign or existing target | The fixture shall refuse before connection. |
| R15 | Each covered request pauses before mutation | A separate transaction shall see the committed operation, generation and unchanged membership or session. |
| R15 | A request resumes or an event commits separately | The provider shall retain the original registration and age. |
| R15 | A re-add precedes the independent absence witness | The writer shall refuse it. Runs ending with identical membership shall distinguish a witnessed reversal from no change. |
| R15 | A newer login commits during a delayed removal | Both streams shall hold their prior cut until all registered outcomes and both ranges reconcile. |
| R15 | A later write commits between tied pages of two | Fixed read-only snapshots shall enumerate each eligible key once, strictly after the cursor, deferring the new write. An unresolved tie shall hold both streams. |
| R15 | One or both streams are quiet | Closure shall require epoch, baseline, both complete ranges and independent outcomes. |
| R15 | A writer bypasses registration, a join is ambiguous, or a timeout is unresolved | The decision shall identify the gap and preserve only historical proof. |
| R15 | A proved closed range contradicts a mandatory outcome | The decision shall report coverage failure. |
| R15 | Epoch resets or a sealed range changes or loses records | Readback shall invalidate continuity. |
| R3, R15 | A required record is missing, modified or swapped between fixtures | Replay shall refuse it against an independently supplied evidence digest. |

</frozen-after-approval>

## Code Map

- `infrastructure/identity-event-exporter/source.py` defines the accepted cumulative cut, stable keys, page size and model outcome map. Derive actual multiplicities from the reviewed real paths.
- `infrastructure/keycloak-workload-binding/component_fixture.py` illustrates Docker ownership and teardown. Keep the new provider separate.
- `infrastructure/identity-event-exporter/preflight/verify_preflight.py` defines binding fields, canonical digests, producer paths and seven integration claim names.

## Tasks & Acceptance

New paths below sit under `infrastructure/identity-event-source/`.

- [x] `fixture.py` and `provider/` — Build and hash the provider reproducibly. Create only fresh private components and a scoped writer, compare effective versions, event storage, listeners, filters, privileges and retention with the declaration.
- [x] `provider/` and `schema.sql` — Enroll at each server entry before effect, serialize assignment and rotation on the realm fence, propagate registration through browser continuation and retained JPA writes. Coordinate pauses at actual commit boundaries.
- [x] `reader.py` — Independently witness membership and session transitions through read-only access. Read both retained JPA ranges under PostgreSQL repeatable read. Inventory uncorrelated writes, verify reopened seals and distinguish pending from closed contradiction.
- [x] `replay.py` and `test_source.py` — Predeclare path, outcome, projection and multiplicity for success, no effect, rollback, error and secondary events. Exercise the matrix, including concurrent commits, before and after releasing the older writer. Bind fixture identity, ordering, end-of-range observations and seals across cuts.
- [x] `evidence/` and `README.md` — Retain a versioned sanitized ledger, report, immutable references and build/replay recipe. Map row 2 to source inventory and loaded digests, row 4 to authoritative outcomes and row 5 to cuts. Use the same four producer names for 4 and 5. Index all seven verifier cases and identify uncovered hooks/transactions.

**Acceptance criteria**

- R3, C1–C3 — When submitted for review, the report shall bind the source, artifact, hooks, database, effective settings and synthetic scope to observed results.
- R15 — When replayed in fresh scratch, each decision shall match the fixture result from the underlying evidence.
- R3 — When the handoff is checked using the existing verifier, the real draft shall retain ten pins, twelve gaps, pending appointment and placement, null freeze digest and maximum, false readiness and empty authorization.

## Implementation Notes

The fixture uses the approved Keycloak 26.6.4 correction with PostgreSQL 15.15. A Java agent instruments the exact server entry and retained-write methods. The ordinary membership removal commits in transaction 1088, then a worker waits at JPA commit in 1089. The newer browser session appears in 1104. The held snapshot includes one user event and zero admin events. Both frontiers remain at generation 1 until the worker finishes, then advance to generation 3. The [sanitized ledger](../../../../../infrastructure/identity-event-source/evidence/ledger.json) records the source observations.

The standalone JPA reader shares the projection reader’s exported PostgreSQL snapshot. The [review guide](../../../../../infrastructure/identity-event-source/README.md) documents the controlled dispatch and clock ties, the outcome map, remaining exclusions and replay commands. The [three evidence entries](../../../../../infrastructure/identity-event-source/evidence/preflight.json) use a fixture scope. The verifier applies them in memory and requires all twelve gaps to stay open.

The recapture after resumed review supersedes the earlier ledgers. The failed login and LOGIN_ERROR use transactions 1184 and 1185. The 13 observations include a separate timeout and both tied interleaves. The ledger SHA-256 is `becf060be4bd5a4c0ff5c5c09b545c1234504a7475ad111f377de8d3d83a138e`.

## Plan Change Log

## Review Triage Log

Quick review identified two high, four medium and one false finding. Each patch applies to an existing fixture path.

| Finding | Verdict and route | Evidence |
| --- | --- | --- |
| Tied admin pages | Medium, patch | The first two admin events preceded the three tied rows. The interleave must cross the actual tie on pages two and three. |
| New generation before snapshot | False, reject | The only fixture writer calls the next operation inside the page callback, after snapshot export. Between rotation and opening the snapshot the fixture admits no new request. Shared-server concurrency beyond this schedule stays excluded. |
| Swapped removals | High, patch | Both direct deletions have the same kind. The authoritative mutation transaction and the request interval disambiguate them even if the native joins are exchanged. |
| Error transaction | Medium, patch | The registration transaction alone does not identify the failed form transaction. Record the request transaction and compare it with LOGIN_ERROR. |
| Timeout evidence | High, patch | The in-memory missing-effect perturbation lacks an observed deadline. Exercise the outstanding removal future before collecting its authoritative witness. |
| Unchanged control | Medium, patch | Compare the witnessed empty baseline in the other realm against the first run's reversal, including the identical end state. |
| Lost Docker create acknowledgements | Medium, patch | Cleanup registered after ID return misses an interrupted creation. Recover resources by fixture ownership and verify absence. |

All six verified findings were patched. Two independent disposable runs reproduced the same provider bytes, transformed classes and 13 decisions. All 17 source tests and 61 existing tests passed. The five preflight checks reproduced the accepted bytes, ten pins and 30 synthetic verdicts. The real draft retains all 12 gaps, pending appointment and placement, 17 outstanding access checks and zero live checks.

### Resumed quick review

| Finding | Verdict and route | Evidence |
| --- | --- | --- |
| Native IDs exchanged with their join transactions | High, patch | The earlier swap test kept transactions fixed. Both transaction reads used hx_join, so moving the operation and its transaction together passed the request interval check. |
| Missing event with surviving join | Medium, patch | Exact join equality ran before outcome reconciliation. A unique committed join with no event masked a closed contradiction. |
| Accumulating refusal faults | Medium, patch | The later observations retained the first deletion and the bypass row. Isolate each mutation and check its inverse against a valid cut. |
| Admin details on first closure | Medium, patch | The reader captured representation presence but initial reconciliation ignored it. All covered membership mutations had details in the original fixture. |
| Provider binding | Medium, patch | The in-memory draft left the source provider null, skipping the artifact pin and provider equality checks. |
| Story 4.14 work in the review diff | False, reject | Git shows the archive files were local edits before this run. The committed identity change contains only the plan and the source fixture. |
| Archive permission consistency | Medium, defer | The separate local archive validator checks required prohibitions but only constrains operations for three excluded principals. |
| Archive inventory coverage | Medium, defer | The same prior work checks family membership and list lengths without checking each required effect and retained class. |

The five source findings were patched. Each disposable event row records its original transaction independently of the join. The refusal tests reverse each fault separately and reproduce the same generation 8 seal in memory. The fixture preflight pins the loaded agent and rejects a substituted provider digest. Two fresh builds matched on binaries, hooks and 13 decisions. All 21 source tests, 61 exporter and preflight tests and five boundary checks passed. The 30 expected synthetic verdicts matched. All 12 bindings and 17 access checks remain open, with zero live checks.

## Design Notes

Use separate connections for registration, target mutation, effect observation and snapshot reads. Keep stable native-ID aliases in database sort order for tied timestamps. A replay verifies range completion and evidence provenance before computing the shared frontier.

## Verification

Run the new fixture and component tests under `run-with-temp`. Rebuild and replay in a second private workspace, compare decisions, then remove, alter and swap records independently. Run all five commands in the [preflight guide](../../../../../infrastructure/identity-event-exporter/preflight/README.md#usage-and-verification), checking accepted bytes, 30 fixture verdicts, all 17 outstanding access checks, zero live checks and preserved holds.

## Code Review

### 2026-12-18

> **Code review complete.** 0 `decision-needed`, 87 `patch` (17 resolved from `decision-needed` via recommended options), 0 `defer`, 12 rejected.

Reviewed `740acfc0..914f3eac` (`d87cb1bb` + `914f3eac`; 16 files, +3,380/−0) in `thorough` mode (`review_mode: full`) with all four lenses (`blind-hunter`, `edge-case-hunter`, `verification-gap`, `intent-alignment`; 0 failed) plus coordinator checks. Excluded `e2985c46` (unrelated Story 4.14 archive-authority package and `references/*` submodule bumps). Offline checks verified: `handoff.py` (pass, 12 gaps open), `replay.py` (13/13 decisions match), `test_source.py` (21/21 under `run-with-temp`), byte-for-byte rebuild of `provider.jar` (`eb81749b…`), `gate.jar` (`643d35bf…`), and `Pages.class` (`38c37971…`) on `javac 25.0.5.1 --release 21`, and all five Story 4.30 offline checks (10 pins, 12 unresolved, 61/61 tests, 30/30 synthetic verdicts, 17 outstanding access checks, 0 live checks, all holds intact). **Recommendation:** not ready for Administrator review until the 9 `high` findings (and associated `decision-needed` items) are resolved and evidence is recaptured/regenerated where `inventory.source` or `report.json` changes.

#### Patch

- [ ] [Review][Patch] F2 (high; intent-alignment; resolved decision): handoff.py populates all 7 integration claims and all 4 producer:* claims in covers despite fixture-only mechanisms — Option (b): omit fixture-only/unproved claims (request-continuation, pending-and-late-writers, async-and-error-transactions, reset-and-retention-loss) from covers so verify_preflight.py keeps owner-proof-missing:<claim> explicit alongside missing-offline-owner-evidence. [infrastructure/identity-event-source/handoff.py:106-109]
- [ ] [Review][Patch] F3 (high; blind-hunter+intent-alignment; resolved decision): Undocumented and unverified split transaction between LOGIN/LOGOUT events and offline_user_session — Option (a): explicitly document and assert the tx vs tx+1 LOGIN/LOGOUT-to-offline_user_session split in README.md, report.json['uncovered'], and replay.py. [requires recapture] [infrastructure/identity-event-source/replay.py:223-227]
- [ ] [Review][Patch] F5 (high; blind-hunter+edge-case-hunter+intent-alignment+verification-gap; resolved decision): handoff.verify() leaves report.json authority-hold/metadata fields and disk source hashes unchecked, with no --expected-digest anchor — Option (b): add internal report.json authority/metadata and on-disk inventory.source hash checks in handoff.verify(), plus an explicit --expected-digest CLI flag on handoff.py. [infrastructure/identity-event-source/handoff.py:147-166]
- [ ] [Review][Patch] F14 (medium; blind-hunter; resolved decision): operations() and read_stream() omit generation <= horizon, blocking sealing on concurrent horizon+1 enrollment — Option (a): keep the single-driver exclusion documented at README.md:71 and mirror it explicitly in report.json['uncovered']. [infrastructure/identity-event-source/reader.py:81-83]
- [ ] [Review][Patch] F26 (medium; blind-hunter; resolved decision): gate.jar and Pages.class are not committed in evidence/ or pinned in preflight.json pinnedInputs — Option (b): also commit gate.jar and Pages.class (or reader.jar) in evidence/, pin them in preflight.json['pinnedInputs'], and add cmp checks in README.md. [infrastructure/identity-event-source/handoff.py:35-40]
- [ ] [Review][Patch] F27 (medium; intent-alignment; resolved decision): In-memory preflight manifest mixes Keycloak 82a77884 (story429Candidate) and 0aae0de7 (row 2) without cross-check — Option (a): keep the 10 Story 4.29/4.30 pins unchanged and prominently flag the 82a77884 (candidate/26.7.4) vs 0aae0de7 (row 2/26.6.4) mismatch for Administrator reconciliation in Story 4.30. [infrastructure/identity-event-source/handoff.py:42-45]
- [ ] [Review][Patch] F31 (medium; blind-hunter; resolved decision): Pages.java registers zero JPA entities and runs native SQL returning only (time, id), overstating JPA keyset paging — Option (a): narrow wording in README.md, report.json, and preflight.json to Hibernate EntityManager native-SQL keyset pages (time, id) and list unverified Keycloak entity mappings under uncovered. [infrastructure/identity-event-source/provider/Pages.java:12-59]
- [ ] [Review][Patch] F46 (medium; blind-hunter; resolved decision): Unpinned host javac 25.0.5.1 threatens cross-JDK reproducibility; README omits java and run-with-temp prerequisites — Option (a): rebuild provider.jar/gate.jar/Pages.class with Java 21, enforce a pinned javac version check, and add java and run-with-temp to README.md:20. [requires recapture] [infrastructure/identity-event-source/evidence/report.json:106]
- [ ] [Review][Patch] F48 (medium; blind-hunter; resolved decision): 32-bit pg_locks.transactionid compared to 64-bit txid_current(), and txid_current() called on read-only connections — Option (a): keep txid_current() for the disposable single primary, explicitly document the single-primary / pre-2^32-wraparound assumption, and mask the 32-bit comparison. [requires recapture] [infrastructure/identity-event-source/reader.py:48-51]
- [ ] [Review][Patch] F51 (medium; intent-alignment; resolved decision): Standalone fixed-scenario schema/verifier diverges from Story 4.29 source.py contract (non-contiguous horizons, per-stream budget, no adapter) — Option (a): confirm the offline-probe reading and list every delta from Story 4.29 source.py in report.json['uncovered']. [infrastructure/identity-event-source/replay.py:10-39]
- [ ] [Review][Patch] F52 (medium; intent-alignment; resolved decision): Registration/continuation relies on driver-seeded hx_request and client-supplied X-Fixture-Ticket; omits attachSession/finishBrowserLogout/EventBuilder and LOGOUT_ERROR/login rollback/admin error — Option (a): keep driver-seeded continuation and X-Fixture-Ticket, explicitly keeping request-continuation and unexercised error/rollback paths open in report.json and preflight.json. [infrastructure/identity-event-source/fixture.py:379-383]
- [ ] [Review][Patch] F53 (medium; intent-alignment; resolved decision): Delayed write is paused via synthetic split+lock (not interrupted) and Pages JVM subprocess is not reopened after pause — Option (a): reopen the Pages JVM subprocess after the pause and keep the synthetic split+lock pause explicitly disclosed as not covering real post-commit crash/interrupt. [requires recapture] [infrastructure/identity-event-source/fixture.py:323]
- [ ] [Review][Patch] F54 (medium; intent-alignment; resolved decision): Outcome classification depends on hardcoded CASES/HTTP status/lock 431; reversal guard is Python flag only; single-use hx_rollback; no live secondary event — Option (a): keep the fixture-probe outcome/reversal simplifications explicitly disclosed in report.json. [infrastructure/identity-event-source/replay.py:131]
- [ ] [Review][Patch] F55 (medium; intent-alignment; resolved decision): Ledger omits independent JPA keys (count only), no partial unresolved tie group is exercised, and pending age is never computed — Option (a): record independent JPA page keys (or disclose count-only), emit elapsed pending age, and document that only duplicate-key ties are tested. [requires recapture] [infrastructure/identity-event-source/reader.py:178-195]
- [ ] [Review][Patch] F56 (medium; intent-alignment; resolved decision): Refusal cases use direct SQL mutations restored without a persistent breached latch — Option (a): keep direct SQL refusal mutations disclosed as fixture limits and document non-latching probes (or add a persistent breached latch). [requires recapture] [infrastructure/identity-event-source/fixture.py:600-627]
- [ ] [Review][Patch] F57 (medium; intent-alignment; resolved decision): No standalone build.py/buildSha256 or generator script for report.json/preflight.json; report lacks per-path observed breakdown — Option (a): add a --build-only mode / generator script for report.json and preflight.json (adding handoff.py/test_source.py to inventory.source, explicit ZipInfo create_system/external_attr, and a per-path observed summary). [requires recapture] [infrastructure/identity-event-source/fixture.py:55-93]
- [ ] [Review][Patch] F86 (low; blind-hunter+intent-alignment; resolved decision): deferred-work.md appends two Story 4.14 items with bare names attributed to Story 4.31 plan — Option (a): keep both entries in deferred-work.md, add the full repo-relative path and line numbers for check_authority_package.py, and clarify they arose while excluding Story 4.14 edits. [_bmad-output/initiative-platform/deferred-work.md:3799-3804]
- [ ] [Review][Patch] F1 (high; blind-hunter+edge-case-hunter+verification-gap): audit(driver) queries hx_change on a separate autocommit connection outside the repeatable-read snapshot [requires recapture] [infrastructure/identity-event-source/reader.py:91-104]
- [ ] [Review][Patch] F4 (high; coordinator): report.json baseRevision (and plan baseline_revision) references unreachable dangling commit f8e0c139 [infrastructure/identity-event-source/evidence/report.json:3]
- [ ] [Review][Patch] F6 (high; blind-hunter+edge-case-hunter): reconcile() masks a committed orphan join on a pending remove as pending-event [requires recapture] [infrastructure/identity-event-source/replay.py:214-248]
- [ ] [Review][Patch] F7 (high; blind-hunter): reconcile() checks pending-event before coverage-failure, hiding a completed operation's missing mandatory event [requires recapture] [infrastructure/identity-event-source/replay.py:253-255]
- [ ] [Review][Patch] F8 (high; blind-hunter+edge-case-hunter): hooks() and replay.py do not validate expected hook class names, prevent overwrite, check original!=loaded, or bind hooks into cut seals [requires recapture] [infrastructure/identity-event-source/fixture.py:740-749]
- [ ] [Review][Patch] F9 (high; edge-case-hunter): Released X-Fixture-Ticket remains permanently valid in Fence.retain, allowing event misattribution on unhooked endpoints [requires recapture] [infrastructure/identity-event-source/provider/Fence.java:125-138]
- [ ] [Review][Patch] F10 (medium; blind-hunter+edge-case-hunter): Missing request-tx correlation checks (login, non-login, logout-post) and non-strict inequality on split remove event tx [requires recapture] [infrastructure/identity-event-source/replay.py:181-229]
- [ ] [Review][Patch] F11 (medium; blind-hunter): hx_join and replay.py key solely on native without stream/realm scope [requires recapture] [infrastructure/identity-event-source/schema.sql:7]
- [ ] [Review][Patch] F12 (medium; blind-hunter+edge-case-hunter): watch_membership and watch_session triggers omit UPDATE/TRUNCATE, offline_flag='0', and realm_id filtering [requires recapture] [infrastructure/identity-event-source/schema.sql:58-72]
- [ ] [Review][Patch] F13 (medium; blind-hunter+edge-case-hunter+verification-gap): Aliases sentinel '~' bounds and 300-bit halving exhaustion under the 2x256 per-stream cap [requires recapture] [infrastructure/identity-event-source/reader.py:56-67]
- [ ] [Review][Patch] F15 (medium; blind-hunter): Skipped LogoutEndpoint.logout() no-arg overload and other unhooked overloads are not named in README.md or report.json [infrastructure/identity-event-source/provider/Fence.java:63]
- [ ] [Review][Patch] F16 (medium; blind-hunter+edge-case-hunter): replay.py accepts duplicate JSON keys and NaN/Infinity without allow_nan=False [requires recapture] [infrastructure/identity-event-source/replay.py:46-47]
- [ ] [Review][Patch] F17 (medium; blind-hunter+edge-case-hunter+verification-gap): replay.decide() catches only ValueError, letting missing keys (e.g. 'reverses', 'realm') or wrong types escape as crashes [requires recapture] [infrastructure/identity-event-source/replay.py:292]
- [ ] [Review][Patch] F18 (medium; edge-case-hunter): replay.decide() accepts matching empty/null realm values [requires recapture] [infrastructure/identity-event-source/replay.py:262-269]
- [ ] [Review][Patch] F19 (medium; edge-case-hunter): replay.py accepts boolean True/False as valid integers for counts, baseline, horizon, and generation [requires recapture] [infrastructure/identity-event-source/replay.py:61-68]
- [ ] [Review][Patch] F20 (medium; blind-hunter+edge-case-hunter): reconcile()/flatten() omit GET-before-POST entry ordering, operation/snapshot tx bounds, pre-rollback check, strict rowDigest hex, and boolean is True checks [requires recapture] [infrastructure/identity-event-source/replay.py:70]
- [ ] [Review][Patch] F21 (medium; blind-hunter+edge-case-hunter): Injected tie timestamp precedes o['started'] of all six tied operations and lacks backward-clock guard [requires recapture] [infrastructure/identity-event-source/fixture.py:579-583]
- [ ] [Review][Patch] F22 (medium; blind-hunter): vector() slices changes by count instead of correlating to ops and hardcodes literal 'abort' [requires recapture] [infrastructure/identity-event-source/replay.py:97-102]
- [ ] [Review][Patch] F23 (medium; blind-hunter): reconcile() hardcodes op=='remove', mislabels extra effects key as unresolved-timeout, and decide() ignores deadlineMs [requires recapture] [infrastructure/identity-event-source/replay.py:116]
- [ ] [Review][Patch] F24 (medium; blind-hunter): replay.replay() omits changed-vs-retention count distinction, single-fault isolation, and monotonic snapshotTx checks [requires recapture] [infrastructure/identity-event-source/replay.py:311-429]
- [ ] [Review][Patch] F25 (medium; blind-hunter): handoff() omits explicit result hold assertions (e.g. pinnedInputsVerified==13), indexes bindings positionally, and omits repo_root=REPO [infrastructure/identity-event-source/handoff.py:104]
- [ ] [Review][Patch] F28 (medium; blind-hunter+edge-case-hunter): Gate.{authorize,ticket,dispatch} dereference null HttpRequest/RequestHeaders outside HTTP request context [requires recapture] [infrastructure/identity-event-source/provider/Gate.java:25-27]
- [ ] [Review][Patch] F29 (medium; blind-hunter+edge-case-hunter): Gate.dispatch blocks on worker .get() without timeout, reads X-Fixture-Mode header, and skips null check on realm [requires recapture] [infrastructure/identity-event-source/provider/Gate.java:57]
- [ ] [Review][Patch] F30 (medium; blind-hunter+edge-case-hunter): Fence.enter lacks JDBC connect/socket timeouts, hardcodes 'kc', and does not restore interrupt flag [requires recapture] [infrastructure/identity-event-source/provider/Fence.java:107-122]
- [ ] [Review][Patch] F32 (medium; blind-hunter+edge-case-hunter): compare_keys uses select.select on buffered text stdout with unescaped space/'/' framing [requires recapture] [infrastructure/identity-event-source/reader.py:15-19]
- [ ] [Review][Patch] F33 (medium; blind-hunter): read_stream omits auth_realm_id check, hardcodes resource=true on user events, and ignores exact error code [requires recapture] [infrastructure/identity-event-source/reader.py:115-120]
- [ ] [Review][Patch] F34 (medium; blind-hunter+intent-alignment): Env denylist omits PGOPTIONS, JAVA_TOOL_OPTIONS, and other PG*/DOCKER*/JAVA* override variables [requires recapture] [infrastructure/identity-event-source/fixture.py:200-217]
- [ ] [Review][Patch] F35 (medium; blind-hunter+edge-case-hunter): Scratch-directory check follows symlinks, omits S_ISDIR/st_uid, and raises raw KeyError when TMPDIR is unset [requires recapture] [infrastructure/identity-event-source/fixture.py:194-199]
- [ ] [Review][Patch] F36 (medium; blind-hunter+edge-case-hunter): Driver.submit uses raw startswith URL check (allowing unnormalized '..'/'%2e%2e') and clears cookie.secure without checking domain [requires recapture] [infrastructure/identity-event-source/fixture.py:366-387]
- [ ] [Review][Patch] F37 (medium; blind-hunter+edge-case-hunter): remove_owned() aborts before removing the Docker network when container cleanup fails [requires recapture] [infrastructure/identity-event-source/fixture.py:167-190]
- [ ] [Review][Patch] F38 (medium; blind-hunter): docker() subprocess omits start_new_session=True, risking premature termination of cleanup calls on group signal [requires recapture] [infrastructure/identity-event-source/fixture.py:41-52]
- [ ] [Review][Patch] F39 (medium; blind-hunter): Driver.submit leaks unreleased hx_request on failure, stalling ThreadPoolExecutor teardown before container removal [requires recapture] [infrastructure/identity-event-source/fixture.py:389-431]
- [ ] [Review][Patch] F40 (medium; blind-hunter): fixture.py __main__ reports require:38 and discards constant refusal codes (including cleanup-residue/target-override) [requires recapture] [infrastructure/identity-event-source/fixture.py:36-38]
- [ ] [Review][Patch] F41 (medium; blind-hunter+edge-case-hunter): create() compares {{.Image}} to manifest digest, failing on classic Docker overlay2 image stores [requires recapture] [infrastructure/identity-event-source/fixture.py:244-247]
- [ ] [Review][Patch] F42 (medium; blind-hunter+intent-alignment): Fixture bridge network omits --internal, Keycloak runs start-dev, and realm omits admissionGroups/pkce:S256 without disclosure [infrastructure/identity-event-source/fixture.py:224]
- [ ] [Review][Patch] F43 (medium; blind-hunter+edge-case-hunter): ready() executes non-idempotent autocommit DDL inside wait_for, failing with DuplicateObject on retry [requires recapture] [infrastructure/identity-event-source/fixture.py:285-294]
- [ ] [Review][Patch] F44 (medium; blind-hunter+edge-case-hunter): Driver.finish inspects entries[-1] and Trial.exercise sets witnessed='remove' unconditionally without checking HTTP 204 [requires recapture] [infrastructure/identity-event-source/fixture.py:436-449]
- [ ] [Review][Patch] F45 (medium; blind-hunter+edge-case-hunter+intent-alignment+verification-gap): Incomplete witness/writer privilege checks and missing fullScopeAllowed:false on writer client [requires recapture] [infrastructure/identity-event-source/fixture.py:115-121]
- [ ] [Review][Patch] F47 (medium; blind-hunter): README.md uv run commands leave requests unpinned and omit --offline [infrastructure/identity-event-source/README.md:26]
- [ ] [Review][Patch] F49 (medium; edge-case-hunter): Slow fixture run can exceed Keycloak's default 60s client-credentials access token lifespan without refresh [requires recapture] [infrastructure/identity-event-source/fixture.py:316]
- [ ] [Review][Patch] F50 (medium; edge-case-hunter): wait_for swallows task.result() RequestException in enrolled(), masking transport failure as a 20s deadline [requires recapture] [infrastructure/identity-event-source/fixture.py:423-427]
- [ ] [Review][Patch] F58 (medium; verification-gap): test_missing_quiet_proofs masks jpaPagesMatched and trailing empty-page checks; page-size bounds untested [infrastructure/identity-event-source/test_source.py:139-145]
- [ ] [Review][Patch] F59 (medium; verification-gap): test_tied_cursor_does_not_repeat_or_advance masks sort-order enforcement; len(rows)==count untested [infrastructure/identity-event-source/test_source.py:147-158]
- [ ] [Review][Patch] F60 (medium; verification-gap): test_generation_and_unregistered_effect stays inside horizon, leaving wrong-generation untested [infrastructure/identity-event-source/test_source.py:207-209]
- [ ] [Review][Patch] F61 (medium; intent-alignment+verification-gap): test_missing_modified_swapped_and_wrong_digest stops at evidence-digest, leaving replay.replay and snapshot['realm'] unchecked [infrastructure/identity-event-source/test_source.py:96-125]
- [ ] [Review][Patch] F62 (medium; verification-gap): replay.replay cross-cut proof checks have no negative tests [infrastructure/identity-event-source/test_source.py]
- [ ] [Review][Patch] F63 (medium; verification-gap): SourceTests.expect masks seal-readback; baseline and snapshot guards in replay.decide are untested [infrastructure/identity-event-source/test_source.py:28-34]
- [ ] [Review][Patch] F64 (medium; verification-gap): replay.reconcile continuation-path and pre-mutation entry-proof clauses are untested [infrastructure/identity-event-source/test_source.py:201-209]
- [ ] [Review][Patch] F65 (medium; verification-gap): Reversal witness-before-re-add transaction ordering in replay.reconcile is untested [infrastructure/identity-event-source/test_source.py:204-205]
- [ ] [Review][Patch] F66 (medium; verification-gap): Orphan-join rejection clauses, orphan-join tx check, and dangling-join guard are untested [infrastructure/identity-event-source/test_source.py:170-175]
- [ ] [Review][Patch] F67 (medium; verification-gap): membership-transaction check in replay.reconcile is untested [infrastructure/identity-event-source/test_source.py:254-260]
- [ ] [Review][Patch] F68 (medium; verification-gap): pending-writer and result['status'] is None guards in replay.reconcile are untested [infrastructure/identity-event-source/test_source.py]
- [ ] [Review][Patch] F69 (medium; verification-gap): test_refuse_target_before_opening_any_connection omits 4 target-override env vars and private-scratch-required [infrastructure/identity-event-source/test_source.py:213-233]
- [ ] [Review][Patch] F70 (medium; verification-gap): Driver.submit scope/reversal/declaration guards and fixture.port loopback check have no unit tests [infrastructure/identity-event-source/test_source.py]
- [ ] [Review][Patch] F71 (medium; verification-gap): Gate.authorize route, HTTP-verb, and single-use ticket predicates are never exercised on refusal [requires recapture] [infrastructure/identity-event-source/fixture.py:677-680]
- [ ] [Review][Patch] F72 (medium; verification-gap): reader.compare_keys disagreement/timeout and read_stream record-budget refusals have no tests [infrastructure/identity-event-source/test_source.py]
- [ ] [Review][Patch] F73 (medium; verification-gap): test_owner_handoff does not exercise handoff.py's handoff, preflight, or verify refusal paths [infrastructure/identity-event-source/test_source.py:68-76]
- [ ] [Review][Patch] F74 (medium; verification-gap): test_comparison_if_supplied silently passes instead of skipping when SECOND_LEDGER is unset or empty [infrastructure/identity-event-source/test_source.py:306-332]
- [ ] [Review][Patch] F75 (medium; blind-hunter): Additional untested CLI, helper, and perturbation paths (replay CLI, Aliases, remove_owned failure, psycopg/requests mocks, cross-run inventory/freshRebuild) [infrastructure/identity-event-source/test_source.py:68-76]
- [ ] [Review][Patch] F76 (low; blind-hunter+edge-case-hunter): Missing singleton, NOT NULL, PK, and WHERE realm constraints in schema.sql / reader.py:203 [requires recapture] [infrastructure/identity-event-source/schema.sql:2-74]
- [ ] [Review][Patch] F77 (low; blind-hunter): Restoring remove re-fires deferred delay trigger while pause fault remains in hx_fault [requires recapture] [infrastructure/identity-event-source/fixture.py:624]
- [ ] [Review][Patch] F78 (low; blind-hunter): CLAIMS and report.json['cases'] omit missing and bypass cuts [infrastructure/identity-event-source/handoff.py:19-27]
- [ ] [Review][Patch] F79 (low; blind-hunter): README.md:38 says report binds rendered configuration with placeholders, while report.json stores only its digest [infrastructure/identity-event-source/README.md:38]
- [ ] [Review][Patch] F80 (low; blind-hunter): Gate static initializer hashes hardcoded /opt/keycloak/providers/gate.jar instead of CodeSource location [requires recapture] [infrastructure/identity-event-source/provider/Gate.java:14-15]
- [ ] [Review][Patch] F81 (low; blind-hunter+edge-case-hunter): --output existence/parent checked only after full Docker run and write is non-atomic [requires recapture] [infrastructure/identity-event-source/fixture.py:797-798]
- [ ] [Review][Patch] F82 (low; blind-hunter): Fixed filenames in $TMPDIR and plaintext realm JSON retained until run-with-temp exits [requires recapture] [infrastructure/identity-event-source/fixture.py:76-89]
- [ ] [Review][Patch] F83 (low; blind-hunter): fixture.py imports psycopg and requests at module top level [requires recapture] [infrastructure/identity-event-source/fixture.py:20-21]
- [ ] [Review][Patch] F84 (low; edge-case-hunter): pg_locks advisory lock query omits classid=0, objsubid=1, database, and ORDER BY [requires recapture] [infrastructure/identity-event-source/reader.py:208-211]
- [ ] [Review][Patch] F85 (low; edge-case-hunter): re.search(...)[1] raises TypeError when HTML form lacks action or session_code [requires recapture] [infrastructure/identity-event-source/fixture.py:477-489]
- [ ] [Review][Patch] F87 (low; coordinator): report.json hooks digests omit the 'sha256:' prefix [infrastructure/identity-event-source/evidence/report.json:61-89]

#### Rejected

- `R10` (blind-hunter, `false`): hx_insert_tx has no trigger rejecting caller-supplied values or updates [infrastructure/identity-event-source/schema.sql:10-11, fixture.py:606, 624] — Disproved: schema.sql:8-9 and fixture.py:606, 624 intentionally restore exact retained rows including their original hx_insert_tx from saved_admin between fault probes; rejecting explicit values would break fault restoration.
- `R15` (blind-hunter, `false`): Fence.java does not check EventStoreProvider.onEvent descriptor in AdminEventBuilder.send [infrastructure/identity-event-source/provider/Fence.java:52-58] — Disproved on pinned Keycloak 26.6.4: javap -c on AdminEventBuilder confirms protected void send() has exactly one EventStoreProvider.onEvent call site with descriptor (Lorg/keycloak/events/admin/AdminEvent;Z)V.
- `R46` (blind-hunter, `low`): Startup wait_for loops do not check whether container exited [infrastructure/identity-event-source/fixture.py:294, 300-304] — Verified at fixture.py:294, 300-304: minor developer delay on startup crash; rejected as low because adding container-exit polling adds complexity without changing correctness.
- `R62` (edge-case-hunter, `low`): Initial cursor (-1, '') skips negative/(-1,'')/NULL timestamp [infrastructure/identity-event-source/provider/Pages.java:46-47] — Keycloak timestamps are non-negative epoch millis; NULL timestamp is not generated by Keycloak. Rejected as low/defensive adding tuple-predicate branching.
- `R64` (edge-case-hunter, `low`): Pages.main unguarded args length, port range, or EOF before password [infrastructure/identity-event-source/provider/Pages.java:15-20] — Internal subprocess invoked solely by reader.py:15 with valid port, realm, and password; rejected as low/unreachable defensive check.
- `R65` (edge-case-hunter, `low`): Pages.read EOF on stdin throws NPE via Objects.requireNonNull [infrastructure/identity-event-source/provider/Pages.java:48] — Internal subprocess invoked solely by reader.py; reader.py checks exit status and kills on error. Rejected as low defensive formatting.
- `R69` (edge-case-hunter, `false`): AdminEventBuilder.send EventStoreProvider.onEvent(Event) descriptor unchecked [infrastructure/identity-event-source/provider/Fence.java:52-58] — Disproved via javap -c on pinned Keycloak 26.6.4: AdminEventBuilder.send() calls only onEvent(AdminEvent, boolean).
- `R70` (edge-case-hunter, `false`): transform does not guard against static/bridge/synthetic overloads [infrastructure/identity-event-source/provider/Fence.java:62-63] — Disproved via javap -p on all 7 pinned Keycloak 26.6.4 classes: zero static, bridge, or synthetic methods match the hooked names, and private logout(...) is already skipped by ACC_PUBLIC.
- `R120` (intent-alignment, `false`): Claim that 0aae0de7 is absent elsewhere in repo and 26.7.4 unverifiable [infrastructure/identity-event-source/fixture.py:27, evidence/report.json:103, 107] — Disproved: git grep shows 0aae0de7 across Story 2.12 and Story 3.6 evidence as Keycloak 26.6.4, and brownfield.md:44 plus 4-0-recovery-run-20260929t124806z.md:37 document Keycloak 26.7.4.
- `R121` (intent-alignment, `false`): Keycloak fixture pin 0aae0de7 differs from literal Story 4.29 pin 82a77884 [infrastructure/identity-event-source/fixture.py:27, story-4.31-plan.md:38] — Rejected per Step 3 rule 3d: plan line 38 is inside <frozen-after-approval> human-owned intent explicitly deciding to use 0aae0de7 for the fixture only while preserving all 10 original pins (including 82a77884).
- `R123` (intent-alignment, `false`): No import/execution of Story 4.29 SQLite model comparison cases [infrastructure/identity-event-source/] — Disproved: C2 ('The SQLite model supplies comparison cases only') restricts SQLite from substituting for Keycloak/PostgreSQL; it does not mandate importing source.py into identity-event-source.
- `R140` (intent-alignment, `false`): handoff.py does not execute the other 4 of the 5 offline checks or unmodified draft [infrastructure/identity-event-source/handoff.py:126] — Disproved: Story 4.31 directs running the five offline checks documented in preflight/README.md (all 5 were run and passed), not embedding them inside handoff.py.
