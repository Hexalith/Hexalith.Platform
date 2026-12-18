---
id: 32
type: story
title: "Prove the four remaining Keycloak common cut cases offline"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15]
invariants: [C1, C2, C3]
context:
  - infrastructure/identity-event-source/README.md
  - infrastructure/identity-event-source/evidence/report.json
  - infrastructure/identity-event-source/evidence/preflight.json
  - infrastructure/identity-event-exporter/evidence/staging-intended.json
  - infrastructure/identity-event-exporter/preflight/README.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-the-isolated-identity-event-measurement-preflight-offline.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prove-a-common-cut-for-keycloak-identity-events-offline-plan.md
after: [31]
refined: true
hitl: false
risk: high
---

# Prove the four remaining Keycloak common cut cases offline

## Description

Prove that a delayed or lost identity event cannot make either retained stream appear complete across requests, transaction boundaries or restarts. Return reproducible offline evidence for Story 4.30 rows 2, 4 and 5 for separate Administrator review.

## Requirements

- **R3 — Isolation.** IF a target falls outside the fresh disposable fixture, THEN the harness shall refuse it before contact.
- **R15 — Continuation.** WHEN a request resumes, Keycloak shall recover the original operation, generation and start time from server state.
- **R15 — Invalid continuation.** IF continuity is missing, ambiguous, reused or inconsistent, THEN Keycloak shall refuse the continuation.
- **R15 — Gap.** IF either stream lacks proof for a registered operation, THEN the reader shall hold both streams at the last proven cut.
- **R15 — Restart.** WHEN the producer or reader restarts, the source shall preserve the original enrollment and pending age.
- **R15 — Recovery.** WHEN the reader reconciles every registered outcome with both complete ranges, the reader shall seal their shared horizon.
- **R15 — Transactions.** The independent witness shall identify each membership or session outcome without consulting the event log.
- **R15 — Accounting.** The verifier shall compare retained event types and multiplicities with the predeclared mapping for each witnessed outcome.
- **R15 — Contradiction.** IF a closed range contradicts a proven outcome, THEN the verifier shall report coverage failure.
- **R15 — History loss.** IF sealed history changes, disappears or crosses an epoch reset, THEN the reader shall invalidate the prior baseline across restarts.
- **R15 — New baseline.** The reader shall require a new complete baseline before resuming after continuity loss.
- **R3 — Replay.** The verifier shall reproduce every decision from each of two independent sanitized captures.
- **R3 — Integrity.** IF evidence is missing, altered or from another capture, THEN the verifier shall refuse replay.
- **R3 — Handoff.** The report shall distinguish demonstrated claims from open claims for all seven Story 4.30 integration cases.

## Invariants & Boundaries

- C1 — Infrastructure ownership. Preserve Platform composition, existing realm providers and the accepted exporter.
- C2 — Offline component evidence. Preserve the ten historical pins and the original Story 4.31 evidence. Keep owner sign-off in Story 4.30.
- C3 — Isolation. Use one synthetic ordinary group, witnessed removal and re-add, fresh browser login and RP-initiated logout in disposable components only.
- Exclude hosted or shared services, existing realms, real identities or credentials, S3, checkpoint publication, deployment, measurement and all Story 4.14 resources.
- Preserve the [preflight restrictions and downstream gates](story-prepare-the-isolated-identity-event-measurement-preflight-offline.md#invariants--boundaries). No appointment, freeze, authorization or ratification.

## Verification

| Case | Input | Expected observation | Independent check |
| --- | --- | --- | --- |
| AC1 · request-continuation | Rotate generations between browser requests. Omit, substitute or reuse continuation evidence. | Valid requests keep the original enrollment without a driver-supplied operation ID. Invalid requests cannot advance the cut. | Compare durable server registration before mutation with the resumed request and both stream positions. |
| AC2 · pending-and-late-writers | Interrupt the producer after witnessed removal but before durable event commit. Commit a later login. Restart the producer and reader separately. | Both streams hold through restart. A reconciled late write allows joint closure. An unresolved loss stays open. | Compare original age and operation identity across recovery and permanent-loss cases. |
| AC3 · async-and-error-transactions | Exercise deferred delivery, LOGIN_ERROR, LOGOUT_ERROR, login rollback, admin errors and secondary writes. | Each observed path matches its own outcome map. Missing mandatory events in closed ranges fail coverage. | Compare membership, session and transaction witnesses with events, including zero events and separate commits. |
| AC4 · reset-and-retention-loss | In separate runs alter or lose a sealed row or reset the epoch. Restart after restoring visible data. | The old baseline remains invalid. A complete new baseline starts a distinct history. | Replay the breach, restart, refused reuse and new baseline. Check the previous cut remains historical. |
| AC5 · reproducibility | Repeat in two fresh realms. Remove, alter and exchange records between ledgers. | Decisions agree across valid runs. Each invalid input fails. Foreign targets receive zero connections. | Independently rehash artifacts, replay both ledgers and repeat prior offline regression checks. |
| AC6 · handoff | Recheck tied pages, concurrent commits and quiet or empty cuts alongside AC1–AC4. | All seven cases have explicit results and limits. Unproved cases remain outside coverage. | Compare the report with the unchanged draft and its twelve unresolved bindings. |

Verify: Replay two independent captures. Check both streams hold across a lost write and restart, then refuse the old baseline after a sealed record disappears.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Source — [Story 4.31 case index](../../../../../infrastructure/identity-event-source/README.md#row-5--review-index) and [open claims](../../../../../infrastructure/identity-event-source/evidence/preflight.json)
- Owner review — [Story 4.30 evidence requirements](story-prepare-the-isolated-identity-event-measurement-preflight-offline.md#owner-evidence-before-freeze)
- Baseline — [Historical staging intent](../../../../../infrastructure/identity-event-exporter/evidence/staging-intended.json)

## Notes

- Decision: 2026-12-18. The Administrator selected option A for further offline work. Use Keycloak 26.6.4 at `sha256:0aae0de7fca85525f727d3354df17896092de8bb26ae4c12d89c77e5df8cbce4` with PostgreSQL 15.15. Retain the historical 26.7.4 image (`82a77884…`) for comparison. Staging equivalence remains open.
- Risk is high because silent loss of a removal could conceal an incomplete history. Additional check — replay an older valid seal after a reset with identical final membership and verify that it cannot restore continuity.
