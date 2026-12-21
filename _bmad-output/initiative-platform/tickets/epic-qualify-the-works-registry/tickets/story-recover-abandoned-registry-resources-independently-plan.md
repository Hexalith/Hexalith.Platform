---
title: 'Recover abandoned Registry resources independently'
type: feature
ticket: '7'
created: '2026-12-21'
status: built
baseline_revision: '7b00a38119076c1c9fc40454dbebe56c726816d9'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 1
context:
  - docs/implementation/story-13-1-readiness.md
  - docs/implementation/story-13-1-operator-decision.md
  - docs/implementation/story-13-1-approval-templates.md
  - docs/works-host-parity.md
  - _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md
  - docs/contracts/realm-contract-v1.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E13-REQ-02, E13-REQ-06, INV-1, INV-2, INV-3, INV-4

**Problem** Existing receipts cover three of nine checks. A crash can strand a writer or private access.

**Approach** Replay protected ownership records with cleanup-only authority. Verify removal independently.

## Boundaries & Constraints

**Always** Preserve authorization and delegation (INV-1), single-writer Development isolation and guards (INV-2), sanitized evidence excluding secrets, identities, paths and payloads (INV-3), Works topology and EventStore receipt ownership (INV-4).

**Never** Provision, install units, listen, publish, activate or run live tests. Leave allocation to 13.8 and the caller exercise to 13.12. Keep 13.1 open and 13.2, Step 5b and the race on hold.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| E13-REQ-02, INV-2 | Crash | Interrupt either side of every allocation, failed bind, timeout, cancellation, owner loss, reboot or expiry | Recover without parent, caller or active grants | Block new work until reconciled |
| E13-REQ-02, INV-1 | Restart | Delayed callback after recreation | Verify original triple. Keep server across starts, inode until replacement and inactive scope one until closure | Refuse unverified transition |
| E13-REQ-06, INV-4 | Concurrent retries | Reused PID, moved or linked file, foreign container or mismatched realm | Serialize retries and preserve foreign material | Quarantine against reuse |
| E13-REQ-02, INV-3 | Lost response or observer | Interrupt after removal before acknowledgement, replay twice | Obtain independent readback for both starts without repeating confirmed effects | Withhold incomplete closure |

</frozen-after-approval>

## Code Map

- `infrastructure/works-registry/operator_service.py` binds inventory, recovery, observer, scopes and deadlines. Capture these while approved. Reuse protected file checks.
- `infrastructure/works-registry/enrollment.py` locks its closed inventory. Keep `remove`, `observe`, retired receipts and `keycloak_admin.py` realm fences. Reuse lease patterns from `infrastructure/keycloak-workload-binding/run_owned.py`.
- `src/Hexalith.Platform.Identity/WorksRegistryCleanup.cs` checks the triple and flags within 30 seconds. A command exception skips readback. `WorksRegistryPeerTransport.ServerAsync` permits revocation only.

## Tasks & Acceptance

**Execution**
- [x] `infrastructure/works-registry/{recovery,enrollment,operator_service}.py` — Sync intents and identities to a separate protected journal outside scratch. Gate enrollment and reads on arming, withdrawal and quarantine under consistent locks.
- [x] `infrastructure/works-registry/recovery.py` and `infrastructure/works-registry/systemd/works-registry-recovery.{service,timer}` — Implement cleanup-only boot, owner-loss and expiry recovery, bounded retries, writer shutdown, transition and final teardown. Fence by boot and start identity, owner labels, exact IDs and file identity. Independently check realm deletion, secrets, staging links, private connections, DNS, trust, scopes and shared resources.
- [x] `src/Hexalith.Platform.Identity/WorksRegistry{CredentialFile,Server,PeerTransport,Cleanup}.cs` and `infrastructure/works-registry/peers.py` — Register staging before creation and track publication. Bind `RevokeAndVerifyAsync` and `RemoveAndVerifyAsync` to distinct idempotent commands and read-only observations even after lost replies. Deny full removal to server and gateway.
- [x] `infrastructure/works-registry/{test_recovery,enrollment_fixtures}.py` and `tests/Hexalith.Platform.Identity.Tests/WorksRegistryServerTests.{Authority,Peers}.cs` — Exercise the matrix with simulated systemd, controlled time, filesystem fixtures and private peer exchanges. Omit each flag independently on each start.

**Revision tasks for the same files**

- [x] `infrastructure/works-registry/{recovery,enrollment,enrollment_fixtures}.py` — Use the protected cleanup provider for original-triple revocation and an independent observer for the receipt without enrollment admin credentials. Require the exact realm, subject ownership and original enrollment proof. Preserve partial import conflict refusal. Simulate lost boot files and expired credentials without refreshing them. Track and retire each secret file individually.
- [x] `infrastructure/works-registry/recovery.py` — Release the journal lock during external allocation. Durably record cancellation despite contention. Fence outstanding allocations before teardown so a delayed effect cannot follow closure. Bound pending work and verify the deadline, approved binding and ownership immediately before forward effects and positive returns. Quarantine observed identity failures across all checks.
- [x] `infrastructure/works-registry/recovery.py` and `src/Hexalith.Platform.Identity/WorksRegistryCredentialFile.cs` — Verify the original access name, parent, single link and inode across handoff while allowing a legitimate pending rename. Keep independent retired file proof per start across rotation and verify it at closure. Prove staging ownership even if creation acknowledgement never ran, without adopting files by name.
- [x] `src/Hexalith.Platform.Identity/WorksRegistry{Cleanup,PeerTransport}.cs` — Align peer command and readback budgets under the shared deadline. Retry transiently busy observations within bounds. Extend the existing Python and .NET test files to demonstrate each correction, including contention, late callbacks and expiry during checks. Keep fixtures inert. Use the epic verification conventions.

**Acceptance Criteria**
- E13-REQ-02 — Before each allocation the operator shall persist intent under run, enrollment and realm IDs with recovery verified.
- E13-REQ-02 — When recovery starts the job shall verify writer quiescence before teardown.
- E13-REQ-02 — Before realm replacement the observer shall confirm original grant and session revocation.
- E13-REQ-02 — When reporting final closure the observer shall independently verify all nine removal flags per start.
- E13-REQ-06 — If ownership or removal remains uncertain the job shall quarantine the run against reuse.

## Implementation Notes

The timer and operator use the same persistent journal. The private peer protocol registers staging, creation and publication with device and inode metadata. The confidential host supplies this callback in `src/Hexalith.Platform.WorksRegistryHost/Program.cs`. Full removal has a separate recovery peer. The protected host must provide independent observation and retirement programs. Absence of either prevents arming. Tests use simulated programs, clocks, processes, systemd and realms.

The historical selection and eight hashes reproduced separately. The current Works pin advanced in the recorded source sync before this work. Both owner engineering copies, 18 direct checkouts, current guards, Builds 6.22.2 and platform pins passed verification. The disabled standalone check refused before launch without writing evidence. No units were installed.

The independent SDK 11.0.100 run passed 80 Python tests, including 19 recovery tests, and 142 Release Identity cases with zero skips. Discovered cases cover interruption on both starts, withdrawal and expiry, original revocation, offline scope and inode handoffs, serialized retries, foreign resources, loss of the observer followed by two replays and each missing removal flag on either start. These are local results only.

Revision 1 passed 92 Python cases including all 30 focused recovery tests and 146 Release Identity cases with zero skips on SDK 11.0.100. The two isolated runs agreed. Each review finding now has a regression covering the affected behavior, including interrupted secret removal, cancellation while locked, an allocation that outlives its lease, expiry during a provider check and busy readback. The filesystem must support anonymous Linux temporary inodes. Protected host programs must provide one-use allocation fencing and drain confirmation, original enrollment ownership checks, revocation and durable independent removal records. Their simulation cannot establish runtime acceptance.

The second review led to separate denial fixtures, durable cancellation even when the first observation meets a busy journal, quarantine on identity drift, a check immediately before the profile write and a bounded recheck during publication. The worker must pass health and import checks. The host requests revocation on bootstrap failure and the timer requires the first server read within 30 seconds. The recovery service skips an empty journal directory. A local systemd condition check confirmed that a torn journal still selects the worker.

Final offline verification on SDK 11.0.100 passed all 98 Python cases, including 34 focused recovery cases, and all 146 Release Identity cases with zero skips. The discovered counts and names matched the expected inventories. All four matrix rows had passing tests. The systemd units passed static validation. Platform pins, guard hashes and the disabled launch check passed again.

The [Story 13.8 handoff](story-prepare-two-isolated-development-starts.md#notes) records the remaining host integration. No provisioning, listeners, live tests or activation took place. Story 13.1 stays open. Story 13.2, Step 5b and the race remain on hold.

## Plan Change Log

### Revision 1

Quick review uncovered nine failure paths listed below. The revision tasks specify independent authority, interruptible allocation and individual resource proof to prevent false closure or stranded resources. KEEP the two protected inventories and lock order, exact selection and original triple receipts, process start and boot checks with pidfds, owner labels, shared and per-start resources, writer-first shutdown, preserved inactive scope, positive nine-flag readback for both starts, denied full teardown for server and gateway, verified private TLS exchanges, disabled entry point, uninstalled units and all first-pass tests. Correct the misleading fixtures identified below.

## Review Triage Log

### Quick review 1

Nine verified findings, seven high and two medium. The recovery protocol needs a revised plan. The local corrections below are included in that revision.

| Finding | Verdict | Route and evidence |
|---|---|---|
| Recovery authority | High | Bad plan. The only path to a new revocation receipt uses the enrollment token, which expires after at most 300 seconds. The expiry fixture renews it. |
| Cancellation under contention | High | Bad plan. The allocation context holds the journal lock while the caller works. A stalled caller prevents both timer and cancellation from recording withdrawal. |
| Approval freshness | High | Patch. Provider calls between decision validation and mutation or return leave a withdrawal window. Recheck after these calls. |
| Old inode | High | Patch. An observer can see a live inode even after rename or linking. Verify the pinned directory, name and link count before handoff. |
| Staging crash | Medium | Bad plan. The fixture supplies a witness outside the production path. Early creation needs independent attribution before any deletion. |
| Secret inventory | High | Bad plan. One identity for three files leaves a partial creation or deletion without a valid recovery state. |
| Prior publication | High | Bad plan. Replacing the list destroys the earlier file proof used for final per-start verification. |
| Transient mismatch | High | Patch. Identity, preallocation and staging checks outside the quarantine handler can fail and then resume work. |
| Readback deadline | Medium | Patch. The 15-second command wait and 30-second wire budget can leave the journal busy on the sole observation attempt. |

### Quick review 2

Seven new findings, four high and three medium. All are local corrections to the approved checks.

| Finding | Verdict | Route and evidence |
|---|---|---|
| Initial peer observation | High | Patch. A busy journal can block all preliminary reads. Validate the existing reservation independently and return incomplete flags so cancellation can be sent. |
| Realm and subject drift | High | Patch. The protected journal checks the host but some Keycloak ownership checks still run outside its quarantine guard. Persist identity loss, keeping ordinary session denial separate. |
| Profile update | High | Patch. A final profile GET sits between authorization and PUT. Repeat the approval and ownership check immediately before mutation. |
| Publication during observation | Medium | Patch. The timer can see different valid names on opposite sides of an atomic rename. Recheck the bounded pending transition. |
| Worker readiness | High | Patch. The timer and unit definitions can be correct while the service is failed or the installed worker cannot import dependencies. Check both. |
| Bootstrap failure | Medium | Patch. Failure before server construction can skip the revocation callback. Use the existing matching cleanup and limit unconfirmed bootstrap. |
| Shared denial fixtures | Medium | Patch. A first failure quarantines the fixture and masks subsequent checks. Use independent fixture state for each denial. |

### Post-patch check

| Finding | Verdict | Route and evidence |
|---|---|---|
| Timer before arming | High | Patch. An empty directory before the first reservation would fail the worker and block arming. Run the timer job only when the directory has entries. |

## Design Notes

Retain revocation proof and failed attempts across retries. A missing path alone cannot prove removal.

## Verification

Use [isolated offline checks](../epic-qualify-the-works-registry.md#verification-conventions) with SDK 11.0.100. Check guards, pins, inert refusal, discovery and zero skips.

- `python3 -B -m unittest discover -s infrastructure/works-registry -p 'test_recovery.py' -v` and repeat with `test_*.py`.
- `dotnet test --project tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj -c Release --artifacts-path "$TMPDIR/cleanup" -- --filter-class Hexalith.Platform.Identity.Tests.WorksRegistryServerTests --minimum-expected-tests 1`
