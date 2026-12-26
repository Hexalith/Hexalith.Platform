---
type: "epic"
title: "Recover production from disaster and open it to users (G2)"
parent: "initiative-platform"
covers: ["R8", "R9", "R10", "R13", "R14", "R15"]
sources: ["_bmad-output/initiative-platform/archive-v6/epics.md", "_bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md"]
after: ["epic-deploy-to-production-with-verification-and-one-shot-recovery-g1"]
risk: "medium"
---

# Recover production from disaster and open it to users (G2)

## Description

Administrator or the deputy restores production on prepared capacity within one hour of data loss and four hours of recovery for outages that begin within declared response coverage. Recovery never resurrects Memories erasures or revoked admission. Backups run every 30 minutes under independent monitoring. After usable recovery points and Memories continuity exist, this epic qualifies in-place data restore and named retained-data recovery, completes the isolated monthly drill, closes the deferred backup-prefix isolation target, and opens G2 in the prescribed order.

## Outcome

Coverage, point recovery, erasure continuity and recovery drills meet the stated RPO/RTO and G2 criteria.

## Requirements

- R1 (parent R8; FR-8): Restore and verify the previous working release. When FR-7 detects a failed compatible production deployment over a working baseline, other than an approved empty or degraded attempt, Platform must make one automatic recovery attempt to the recorded previous working application with compatible current environment configuration. FR-8 also defines the promotion stop and the Administrator-approved attempts that do not use automatic recovery.
- R2 (parent R9; FR-9): Back up and restore production state. Administrator or the deputy can restore production from usable recovery points outside the primary server/storage failure domain and verify the restored service against the targets in NFR-2.
- R3 (parent R10; FR-10): Provide isolated staging and production environments. Platform must host the supported MVP modules in staging under `hexalith.com` and production under `tache.ai` on the designated installation at `192.168.1.30`.
- R4 (parent R13; NFR-1): Preserve data through application rollback. Application rollback must preserve business data, event history, credential rotations, revocations and current security authority. It restores the previous application and compatible current environment configuration without rewinding those resources or shared infrastructure.
- R5 (parent R14; NFR-2): Bound production data loss and disaster recovery time. For major production server or storage failure requiring backup restoration:
- R6 (parent R15; NFR-3): Enforce isolation on shared infrastructure. Sharing infrastructure must not give staging users, workloads, pods or automation access to production data, credentials or administrative authority. Deployment, smoke-test, backup, recovery and identity-management identities have only their declared environment and purpose permissions; CI receives no hosted-environment credentials. Access enforcement holds at direct service, data, routing and administration boundaries. Restored production copies remain restricted production data even in a recovery environment.
- R7 (AR-28): (AD-7) *Executors and triggers:
- R8 (AR-35): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R9 (AR-39): (Production entry gates) *G1, G2 and G3:
- R10 (AR-40): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R11 (AR-41): (AD-12) *Recovery model and custody:
- R12 (AR-42): (Recovery sequence) *Seven steps, each with an in-place form:
- R13 (AR-43): Recovery hook contract* (Platform-owned, before the first staging deployment; the first drill proves it): cut identity and per-class positions, quarantine admission, purge, re-provisioning and rotation, fence hooks, rebuild, integrity, external-effect reconciliation, the reopen-before-replay declaration, recovery mode, an internal endpoint with attempt- and epoch-bound credentials, epoch-bound task commits and the result shape.
- R14 (AR-44): (Lost window / After DR) these follow FR-9, NFR-2 and the reduced-recovery posture. Administrator verifies signed target-lineage recovery history and reviews every report applicable to the observed stop. The history includes interrupted attempts. Unknown history or a missing required report refuses clearance or approval. Record the review as not applicable only when history establishes that no recovery capable of producing a lost window occurred. The reduced-recovery operating policy (automatic-promotion resumption, drill cadence while capacity is consumed, staging re-establishment) is fixed before G2.
- R15 (AR-45): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R16 (AR-56): First staging deployment* rows:
- R17 (AR-60): G2 rows:

## Constraints

- C1 (parent C4): Platform composes owner capabilities and respects declared owner boundaries.
- C2 (parent C5): Preserve case-specific evidence requirements and distinguish preparation or local checks from acceptance.
- C3: Keep the mapped PRD non-functional guarantees in this epic’s acceptance.

## Done when

- Coverage, point recovery, erasure continuity and recovery drills meet the stated RPO/RTO and G2 criteria.
- The original epic evidence and acceptance scope in the v6 breakdown are covered, with every required owner prerequisite evidenced.

## Boundaries

- Do not claim acceptance from migration status or a local check.

## References

- parent — [initiative-platform.md](../../initiative-platform.md)
- v6 breakdown — [epics.md](../../archive-v6/epics.md)

## Notes

- Sequencing: Keep early capacity and executor preparation independent. Opening G2 requires G1 plus Epic 7 access/isolation evidence and the approved recovery criteria.
- Decision: 2026-12-26. Moved former Story 8.1 (replacement capacity and recovery host selection) to Epic 6 as Story 6.26 to clear the Epic 6 ↔ Epic 8 cycle (`6.9 → 8.1` vs `8.19 → 6.24`); carried `R7` (`AR-28`) on Story 8.9 to keep Epic 8 coverage complete. Declared Epics 6 and 7 in the initiative breakdown and gated Epic 8 on Epic 6.
- Refinement carry-forwards (from archived 2026-09-28/29 readiness log): add explicit Administrator recovery-owner confirmation to Story 8.4 (`C-14`), explicit SM-6 cadence/retention/monitoring checks to Story 8.17 (`C-12`), and prerequisites `8.7`/`8.10`/`8.11`/`8.13` plus failure/stop checks to Story 8.16 (`C-10`) when refining Epic 8.
