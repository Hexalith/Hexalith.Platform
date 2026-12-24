---
id: 23
type: story
title: "Reconcile the two caller reports offline"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-02, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-exercise-both-caller-starts-without-the-race-result.md, docs/implementation/story-13-1-readiness.md, docs/works-host-parity.md]
after: [12]
refined: true
hitl: false
risk: high
---

# Reconcile the two caller reports offline

## Description

Platform compares the simulated caller evidence with the original matrix and passes only sanitized completeness findings to readiness.

**Platform · offline only.** Reuse the [13.12 simulated starts](story-exercise-both-caller-starts-without-the-race-result.md) to check evidence after collection. Distinguish the gateway rows from the five local controls that still need separate releases. Supply the completeness check to 13.13 without starting that ticket or accessing a protected system.

## Requirements

- **E13-REQ-01 — Inventory** WHEN reviewing the two start records, Platform shall reconcile every required gateway case with the approved matrix and independent observations for that start.
- **E13-REQ-02 — Continuity** WHEN checking the transition, Platform shall require independent evidence of prior revocation, stale refusal, renewal, fresh scope and cleanup for the selected attempt.
- **E13-REQ-06 — Local controls** IF a separately released repetition lacks its own evidence, THEN Platform shall report that control as incomplete.
- **E13-REQ-06 — Integrity** IF an observation is missing, duplicated, reordered, superseded or bound to another selection, THEN Platform shall reject the comparison.
- **E13-REQ-06 — Redaction** WHEN returning findings, Platform shall emit only allowlisted case identifiers, bounded observations, digests and constant outcome codes.
- **E13-REQ-06 — Authority** WHEN reviewing simulated results, Platform shall keep the output nonqualifying.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Follow the [offline limits](../epic-qualify-the-works-registry.md#offline-follow-up-inputs). No publication, push, dispatch, live execution, parity invocation or race. Leave 13.18 blocked, 13.1 open, 13.2 on HOLD and Step 5b NO-GO.

## Verification

| Input or condition | Expected observation |
| --- | --- |
| One 13.12 report containing two simulated starts plus inert observer records | Match 54 ordered gateway observations per start, comprising five submissions, five terminal polls, seven reads and 37 denials. Verify all 20 intents, measured counts and four stream heads. Keep both start identities distinct. |
| Original local control entries on each start | Wrong-tenant submission, invalid file, abandoned callback, failed renewal and interrupted publication remain incomplete. No local refusal earns gateway credit. Each later repetition requires a separate linked release, fresh login, independent before and after observations and verified cleanup. |
| Missing transition, stale credential reuse, unverified cleanup, crossed starts, stale attempt or outage recorded as a denial | Reject each case. A report flag alone cannot prove revocation, correct denial or removal. Preserve uncertainty and later failures. |
| Malformed, nested, duplicate or unrecognized fields containing canaries | No payload, secret, personal value, path, exception text or canary in output or logs. Even a complete synthetic comparison grants no readiness, release or live credit. |

Use a disposable Platform copy under [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). Add a focused, non-listening evidence suite alongside the existing row validation tests. Require discovered checks and zero skips. Demonstrate the incomplete result with both unmodified simulated starts.

```bash
python3 -B -m unittest discover -s eng -p 'test_works_host_access.py' -v
python3 -B -m unittest discover -s eng -p 'test_works_registry_caller_evidence.py' -v
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), [Platform AD-6 and AD-14](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)
- Acceptance — [Original caller matrix](story-authorize-a-development-ui-caller-across-works-restarts.md#verification), [standalone evidence](../../../../../docs/works-host-parity.md#registry-access-handoff-for-story-132) and [readiness contract](../../../../../docs/implementation/story-13-1-readiness.md#4-execute-the-standalone-caller-matrix-only-after-release)

## Notes

Reuse the existing inventories and observer comparisons in `eng/works_host_access.py`. Exercise the serialized report boundary with recorded fixtures. Do not duplicate the driver, invoke a host, issue credentials, simulate a real approval or implement the staged readiness CLI. Hand the comparison function, test fixtures and redaction checks to 13.13.

High risk. A cleanup flag could conceal an interrupted attempt. Also inject a newer cancellation after a successful rehearsal and verify the earlier result cannot replace it.
