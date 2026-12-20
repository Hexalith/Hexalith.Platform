---
id: 7
type: story
title: "Recover abandoned Registry resources independently"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-02, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/realm-contract-v1.md]
after: [6]
refined: true
hitl: false
risk: high
---

# Recover abandoned Registry resources independently

## Description

**Offline engineering only**

**Repository owner** · Platform · operator infrastructure

A separate cleanup job retires the enrolled resources and private connections after interruption or expiry and supplies verified closure to the host.

Requires [13.6 · Connect the confidential host and gateway privately](story-connect-the-confidential-host-and-gateway-privately.md).

## Requirements

- **E13-REQ-02 — Inventory:** Before allocation, the operator shall persist each intended resource under its run, enrollment and realm identifiers.
- **E13-REQ-02 — Recovery:** WHEN cancellation, owner loss, reboot or expiry occurs, the independent job shall quiesce the writer before teardown.
- **E13-REQ-02 — Transition:** Before realm replacement, the operator shall independently confirm original grant and session revocation.
- **E13-REQ-02 — Closure:** The observer shall verify every removal flag for both starts independently of the removal response.
- **E13-REQ-06 — Quarantine:** IF ownership or removal remains uncertain, THEN the job shall quarantine the run against reuse.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Use inert fixtures in isolated copies. No provisioning, listeners, live tests, package publication or activation. Keep Story 13.2 and Step 5b on hold.

## Verification

| Input or condition | Required observation |
| --- | --- |
| Interrupt before and after each allocation, failed bind, timeout, lost process, reboot or expired decision | Replay a durable inventory with a separate cleanup-only identity. Stop new operations and recover even without the caller, parent process or active access. |
| First realm retired, delayed callback after recreation | Return verified original revocation against the original triple. Preserve the confidential process, old private inode and inactive scope one until their respective handoffs. |
| Concurrent retries, PID reuse, moved or linked file, foreign container or mismatched realm | Use owner labels, process start identity and file identity. Never remove foreign material. Report uncertainty and block reuse. |
| Final closure or lost removal response | Require all nine WorksRegistryRemoval flags for each start, observed independently. Account for secrets, staging links, DNS, trust, scopes and shared resources. |

Verify by running the following checks from Platform under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). New commands and suites are deliverables of this ticket or its prerequisites.

```bash
python3 -B -m unittest discover -s infrastructure/works-registry -p 'test_recovery.py' -v
dotnet test --project tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj -c Release --artifacts-path "$TMPDIR/cleanup" -- --filter-class Hexalith.Platform.Identity.Tests.WorksRegistryServerTests --minimum-expected-tests 1
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), Platform AD-6 and AD-14
- Acceptance — [Story 13.1 verification](story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
- Scope — [Proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md) and [readiness checks](../../../../../docs/implementation/story-13-1-readiness.md)

## Notes

Connect `WorksRegistryCleanup.RevokeAndVerifyAsync` and `RemoveAndVerifyAsync` to distinct idempotent commands and read-only inventory observations. Reuse the protected write, ownership and lease patterns of `infrastructure/keycloak-workload-binding/run_owned.py`. Supply a separate systemd service with boot, expiry timer and owner-loss recovery, durable journal outside scratch, bounded retries and positive readback after realm deletion. Arm and verify recovery before any allocation. Keep cleanup authority independent of expired grants. Test with simulated systemd, filesystem fixtures and a controlled clock. Do not install units.

High risk. A false cleanup report could permit reuse. Also lose the observer between removal and acknowledgement, then replay twice.
