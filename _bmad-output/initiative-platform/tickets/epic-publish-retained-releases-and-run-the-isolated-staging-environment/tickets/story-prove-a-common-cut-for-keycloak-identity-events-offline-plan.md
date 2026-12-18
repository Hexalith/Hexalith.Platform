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
