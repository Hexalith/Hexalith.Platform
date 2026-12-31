---
id: 3
type: story
title: "Record joint acceptance of the Works Registry candidate"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-05, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/contracts/candidate-and-attachment-policy-v1.md, docs/works-host-parity.md, _bmad-output/initiative-platform/plan-works-registry-parent-admission.md]
after: [2]
refined: true
hitl: true
risk: high
---

# Record joint acceptance of the Works Registry candidate

## Description

Works, Platform and EventStore assess the independent deployment evidence against one exact selection. Works receives a recorded decision on whether Step 6 may proceed.

## Requirements

- **E13-REQ-05 — Selection:** Platform shall bind the independent deployment results to the exact candidate and its authenticated decision request.
- **E13-REQ-05 — Review:** Each owner shall record a disposition for each of the four protocols against the same manifest digest.
- **E13-REQ-05 — Handoff:** WHEN all three owners accept the eligible attempt, Platform shall deliver the verified Step 6 prerequisites to Works.
- **E13-REQ-06 — Refusal:** IF a decision, proof or required test is absent, THEN Platform shall record NO-GO with the precise gap.
- **E13-REQ-06 — Drift:** IF the selected inputs change, THEN Platform shall require fresh qualification before handoff.

## Engineering work

1. Assemble a reproducible manifest and validation procedure **outside the candidate source**. Start with the [final synchronized inputs](../epic-qualify-the-works-registry.md#independent-review-and-hold-sequence). Identify deployed Works first, then the Platform commit pinning it, then any later Works coordinator and its test reference separately. Verify clean physical checkout, trees, gitlinks, exact Release binaries and catalogs again at decision time. No circular gitlinks or coordinator substitution.
2. Bind EventStore, Builds, CiCd delivery, generated locks, official package inventory and producer proofs, guard hashes, effective routing and grants, operator approval references, 13.1 renewal evidence and 13.2 hosted ledger. Reconcile expected and loaded artifacts, declared and executed suites, configuration hashes and required counts. Report prior exclusions and unexecuted tests with their actual disposition. Archive comparison never counts as execution.
3. Enforce candidate policy v1. Verify policy adoption, accepted tooling and integration qualification. Require authenticated exact-source package-mode CI on a disposable GitHub-hosted runner with runner ownership and cleanup. Validate decision issuer, repository, module, target, run, attempt and no-reuse lineage. A merge decision requires the committed merge result for the current head/base pair. A release decision needs its own fresh exact-commit run. Only the latest gate-issued attempt for the pending request can qualify. Every newer attempt supersedes earlier passes, even if pending, failed, cancelled or withdrawn.
4. Record the outcome, manifest hash, immutable run links, supporting file hashes, reviewer identities, roles, UTC times, dispositions, limitations and any blocker with its owner. Validate all bindings before handoff. No new code commit may inherit an earlier decision. If the review itself changes candidate bytes, review the delta and rerun qualification.

## Human approvals and actions

**Pending.** Works, Platform and EventStore each explicitly accept or reject the same selection and all four rows below through an attributable owner record. Works confirms producer semantics and the later race boundary. Platform confirms caller custody, topology and deployment. EventStore confirms SDK delivery, remote enforcement and receipts. Check each reviewer's authority. A maintainer listing, technical review, green job or silence grants no approval.

| Protocol | Evidence each owner reviews |
| --- | --- |
| Admission | A1 and A2 on the exact committed request. One intended parent admitted. Neither wrong authority nor another valid parent advances a target. |
| Effect identity | All seven mappings including admission, reservation, authorization, creation, attachment, winning bookkeeping and conflict (`RecordChildConflict`). Fresh verified retry with stable identity, exact bytes and refusal of altered bindings. |
| Receipts and creation | C1–C3 with separate stale miss, outage and replay evidence. Require signed conflict replay and collision quarantine on the same deployment. Include EventStore G1 vectors for atomicity, collision quarantine, retained floor and lost-ack success, refusal and no-op replay. |
| Wait occurrence | Bookkeeping follows matching attachment. Preserve prior waits. Step 6 must show one winning wait and no losing wait. Story 6.3 owns the installation witness, digest binding, serialized comparison and obsolete no-op replay after same-child reinstall. |

## Invariants & Boundaries

- INV-1 — Authority. Confirm the operator's scope and renewal procedure remain available for the eventual race. Never transfer a credential with the dossier.
- INV-2 — Deployment. Require one writer and no older Registry readers. A GO permits only the handoff to Works.
- INV-3 — Evidence. Keep sanitized decision records separate from diagnostic output. Never combine attempts.
- INV-4 — Ownership. No race, Works status transition, Resume acceptance, tenant cutover, release authorization or competing writer.

## Verification

| Case | Input | Required observation and check |
| --- | --- | --- |
| E13-REQ-05 | One complete policy-compliant attempt, all four rows accepted by each authorized owner | Independently recompute artifact hashes and verify decision bindings. Produce GO with the exact deployed Works, Platform and coordinator identities and the remaining Works checks. |
| E13-REQ-06 | Omit a leg or reject one row, alter a pin, base, grant, loaded artifact or coordinator, or pair an earlier pass with a newer failed attempt | NO-GO. Identify the changed input or missing owner and the required rerun or decision. Stop before Works dispatch. |
| E13-REQ-06 | Local bundle review, preparation, baseline-only, withdrawn or cancelled run, unexecuted required case or diagnostic receipt | Refuse acceptance. Preserve supporting results under their original labels. |

### Downstream contract for Works only

After GO, Works rechecks the handoff under the existing 6.1 plan, including G1 and G5. It owns exactly one passing `TwoParentsRaceThroughRegistryAndPersistOneChildAndAttachedEdge` in `gate/platform-recovery.xml`. Keep the two leases across restart and drain all four histories. Rebuild the Registry and replay both parents. Require one fenced reservation, authorization, child, attachment, winning spawn and wait, with durable losing refusal and no losing spawn or wait.

Preserve the six original observations and the subsequent conflict replay required by the [December 27 handoff](../../../../../../works/_bmad-output/initiative-works/tickets/epic-authoritative-work-trees-and-child-recovery/epic-authoritative-work-trees-and-child-recovery.md#story-61-cross-repository-qualification). Require each once in order after binary preflight in `gate/persisted-states.jsonl`.

1. `registry-before-restart`
2. `registry-race-after-restart`
3. `registry-exact-retries`
4. `registry-fresh-pair`
5. `registry-consumed-authorization-denied`
6. `registry-ordinary-denials`
7. `child-conflict-replayed`

Hold Registry, child, winner and loser heads at 6/1/6/4 from settlement through retries and denials. The seventh observation must show 7/1/7/4 after one additional Registry refusal and one parent conflict. Preserve prefixes, owner and fence with no extra creation or wait.

Require the same run's `gate/ledger.json` SHA-256 bindings to XML and states, R1–R11 and complete fleet rollback. These are future Works checks. Do not generate them or require the race to approve Step 5b.

## References

- Parent — [Works Registry qualification](../epic-qualify-the-works-registry.md)
- Contracts — [candidate decision and reuse](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md), [host parity and rollback](../../../../../docs/works-host-parity.md)
- Owner — [Works Epic 6, Steps 5 and 6](../../../../../../works/_bmad-output/initiative-works/tickets/epic-authoritative-work-trees-and-child-recovery/epic-authoritative-work-trees-and-child-recovery.md#6-works-live-qualification)
- Matrix — [Platform admission and creation plan](../../../plan-works-registry-parent-admission.md)

## Notes

High risk because reusing a decision could admit an untested build. Additionally verify that a reopened request for identical bytes cannot reuse the previous GO.
