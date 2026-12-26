---
type: "epic"
title: "Promote releases to production automatically (G3)"
parent: "initiative-platform"
covers: ["R6", "R8", "R10", "R13"]
sources: ["_bmad-output/initiative-platform/archive-v6/epics.md", "_bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md"]
after: ["epic-recover-production-from-disaster-and-open-it-to-users-g2"]
risk: "medium"
status: "in-progress"
---

# Promote releases to production automatically (G3)

## Description

Releases with valid compatibility evidence against the current baseline, and a passing shared-infrastructure currency check, promote automatically. The SM-5 rehearsals, run on the shared harness from Epic 6, prove every failure trigger and every recovery, stop and approval rule. With complete recovery points now available, they also qualify successful shared-infrastructure execution and forward revert. Any policy change suspends automatic promotion until the affected rehearsals repeat.

## Outcome

G3 proves compatibility, currency and promotion-stop behavior before automatic promotion is enabled.

## Requirements

- R1 (parent R6; FR-6): Gate production promotion on critical-flow E2E tests. Platform must require passing staging E2E results for all designated critical flows before promoting a release to production in either release mode.
- R2 (parent R8; FR-8): Restore and verify the previous working release. When FR-7 detects a failed compatible production deployment over a working baseline, other than an approved empty or degraded attempt, Platform must make one automatic recovery attempt to the recorded previous working application with compatible current environment configuration. FR-8 also defines the promotion stop and the Administrator-approved attempts that do not use automatic recovery.
- R3 (parent R10; FR-10): Provide isolated staging and production environments. Platform must host the supported MVP modules in staging under `hexalith.com` and production under `tache.ai` on the designated installation at `192.168.1.30`.
- R4 (parent R13; NFR-1): Preserve data through application rollback. Application rollback must preserve business data, event history, credential rotations, revocations and current security authority. It restores the previous application and compatible current environment configuration without rewinding those resources or shared infrastructure.
- R5 (AR-31): (Production profile) *Profile and qualification:
- R6 (AR-39): (Production entry gates) *G1, G2 and G3:
- R7 (AR-44): (Lost window / After DR) these follow FR-9, NFR-2 and the reduced-recovery posture. Administrator verifies signed target-lineage recovery history and reviews every report applicable to the observed stop. The history includes interrupted attempts. Unknown history or a missing required report refuses clearance or approval. Record the review as not applicable only when history establishes that no recovery capable of producing a lost window occurred. The reduced-recovery operating policy (automatic-promotion resumption, drill cadence while capacity is consumed, staging re-establishment) is fixed before G2.
- R8 (AR-58): First production attempt* (Platform, Builds, Administrator): the production store instance reachable from the production executor and off-site monitor, with Story 6.9's authenticated, read-only store probe from the designated Story 8.1 recovery host before Story 6.7. Story 8.9 commissions that host after usable recovery points and the other recovery inputs exist. Release-state controls also include provenance, interruption, epoch and timing, takeover fencing with revocable per-job credentials and a Kubernetes drain, revision-conditioned stop clears, one recovery, the in-place recovery entry point, signed records, executor runner updates and version monitoring, and stale-attempt detection. *First approved retained-data attempt:* valid compatibility or named-recovery qualification and availability of Story 8.7's complete point capability. Each such attempt cuts and verifies its own point under its lock before workload mutation.
- R9 (AR-61): G3 row:* shared-infrastructure currency policy (inventory, cadence, allowed lag, effect on approved attempts). *Triggers, outside the MVP:* GitHub Team controls once anyone beyond the named writers gains write; additional McpCli transports, step-up, mocks and traffic-metric rollback; broker change, standby, regions, scale and universal in-transit TLS.
- R10 (AR-62): First shared versions:* dependencies owned outside Platform that module adoption waits for.

## Constraints

- C1 (parent C4): Platform composes owner capabilities and respects declared owner boundaries.
- C2 (parent C5): Preserve case-specific evidence requirements and distinguish preparation or local checks from acceptance.
- C3: Keep the mapped PRD non-functional guarantees in this epic’s acceptance.

## Done when

- G3 proves compatibility, currency and promotion-stop behavior before automatic promotion is enabled.
- The original epic evidence and acceptance scope in the v6 breakdown are covered, with every required owner prerequisite evidenced.

## Boundaries

- Do not claim acceptance from migration status or a local check.

## References

- parent — [initiative-platform.md](../../initiative-platform.md)
- v6 breakdown — [epics.md](../../archive-v6/epics.md)
- retained evidence — [9-1](../../../implementation-artifacts/evidence/9-1)
- retained evidence — [9-2](../../../implementation-artifacts/evidence/9-2)

## Notes

- Sequencing: Currency policy/evaluator work is available to earlier gates. G3 activation waits for G2 and completed qualifying rehearsals.
- Decision: 2026-12-26. Cleared the Epic 6 ↔ Epic 9 cycle (`6.14 → 9.2` vs `9.8 → 8.19`) by honoring Story 9.2's frozen approach: Story 6.14 implements the evaluator and admission integration, while Story 9.2 waits on `6.14`, `6.23`, and `8.17` for drill and weekly qualification. Declared Epics 6 and 8 in the initiative breakdown and gated Epic 9 on Epic 8.
- Refinement carry-forwards (from archived 2026-09-28/29 readiness log): add the remaining deputy prohibitions (clear stop, grant/revoke admission, reopen pre-G2 ingress) and accepted-cause recurrence check to Story 9.5 (`C-13`) when refining Epic 9.
