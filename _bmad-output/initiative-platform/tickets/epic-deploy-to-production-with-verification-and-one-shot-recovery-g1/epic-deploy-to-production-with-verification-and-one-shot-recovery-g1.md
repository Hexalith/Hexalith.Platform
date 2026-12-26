---
type: "epic"
title: "Deploy to production with verification and one-shot recovery (G1)"
parent: "initiative-platform"
covers: ["R7", "R8", "R10", "R13"]
sources: ["_bmad-output/initiative-platform/archive-v6/epics.md", "_bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md"]
after: ["epic-gate-every-release-on-exact-release-staging-evidence"]
risk: "medium"
status: "in-progress"
---

# Deploy to production with verification and one-shot recovery (G1)

## Description

Administrator deploys a staged release to `tache.ai` through the Administrator-approved path, with user ingress closed. Platform verifies it against the readiness deadline, the five-minute window and the smoke triggers. On an eligible compatible failure it recovers exactly once automatically without rewinding data. G1 supports an in-place baseline redeploy. Compatible retained-data repair requires a complete post-lock recovery point. Named recovery and in-place data restore are qualified after G1. G1 keeps a durable per-cause promotion stop that only Administrator clears and reports every outcome through GitHub to Administrator and the deputy. G1 is reached with the off-site monitor, exposure controls, current infrastructure, the production realm and admission records in place. The named first-production foundation follows Story 6.22's create-only bootstrap under both locks. Ordinary shared-infrastructure mutation and forward-revert qualification require complete recovery points.

## Outcome

The G1 path demonstrates verification, approved modes and exactly one safe recovery attempt where eligible.

## Requirements

- R1 (parent R7; FR-7): Verify production deployment and detect failure. Platform must verify that the intended release becomes ready and performs the required production-safe operations before declaring it a working release.
- R2 (parent R8; FR-8): Restore and verify the previous working release. When FR-7 detects a failed compatible production deployment over a working baseline, other than an approved empty or degraded attempt, Platform must make one automatic recovery attempt to the recorded previous working application with compatible current environment configuration. FR-8 also defines the promotion stop and the Administrator-approved attempts that do not use automatic recovery.
- R3 (parent R10; FR-10): Provide isolated staging and production environments. Platform must host the supported MVP modules in staging under `hexalith.com` and production under `tache.ai` on the designated installation at `192.168.1.30`.
- R4 (parent R13; NFR-1): Preserve data through application rollback. Application rollback must preserve business data, event history, credential rotations, revocations and current security authority. It restores the previous application and compatible current environment configuration without rewinding those resources or shared infrastructure.
- R5 (AR-20): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R6 (AR-23): (AD-8) *Environment separation:
- R7 (AR-24): (Hosted interfaces) *Gateway and naming:
- R8 (AR-25): (AD-6) *Identity realms and admission:
- R9 (AR-27): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R10 (AR-28): (AD-7) *Executors and triggers:
- R11 (AR-29): (Secrets) follows EventStore AD-24 — Dapr `secretstores.hashicorp.vault` against the environment's OpenBao, with per-app tokens mounted per pod and a pod restart on rotation. The value-free `deploy/dapr/openbao-secret-contract.yaml` has an environment dimension and module-owned dynamic namespaces. Required generations gate readiness.
- R12 (AR-30): (Data protection) node-level volume encryption, with keys under Administrator and deputy custody, and native TLS on data services where supported (CloudNativePG included).
- R13 (AR-31): (Production profile) *Profile and qualification:
- R14 (AR-32): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R15 (AR-33): (AD-3/AD-15) *Rollback sets:
- R16 (AR-35): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R17 (AR-36): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R18 (AR-37): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R19 (AR-38): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R20 (AR-39): (Production entry gates) *G1, G2 and G3:
- R21 (AR-44): (Lost window / After DR) these follow FR-9, NFR-2 and the reduced-recovery posture. Administrator verifies signed target-lineage recovery history and reviews every report applicable to the observed stop. The history includes interrupted attempts. Unknown history or a missing required report refuses clearance or approval. Record the review as not applicable only when history establishes that no recovery capable of producing a lost window occurred. The reduced-recovery operating policy (automatic-promotion resumption, drill cadence while capacity is consumed, staging re-establishment) is fixed before G2.
- R22 (AR-45): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R23 (AR-58): First production attempt* (Platform, Builds, Administrator): the production store instance reachable from the production executor and off-site monitor, with Story 6.9's authenticated, read-only store probe from the designated Story 8.1 recovery host before Story 6.7. Story 8.9 commissions that host after usable recovery points and the other recovery inputs exist. Release-state controls also include provenance, interruption, epoch and timing, takeover fencing with revocable per-job credentials and a Kubernetes drain, revision-conditioned stop clears, one recovery, the in-place recovery entry point, signed records, executor runner updates and version monitoring, and stale-attempt detection. *First approved retained-data attempt:* valid compatibility or named-recovery qualification and availability of Story 8.7's complete point capability. Each such attempt cuts and verifies its own point under its lock before workload mutation.
- R24 (AR-59): G1 rows:
- R25 (AR-63): Observed infrastructure to classify or remediate before reuse:

## Constraints

- C1 (parent C4): Platform composes owner capabilities and respects declared owner boundaries.
- C2 (parent C5): Preserve case-specific evidence requirements and distinguish preparation or local checks from acceptance.
- C3: Keep the mapped PRD non-functional guarantees in this epic’s acceptance.

## Done when

- The G1 path demonstrates verification, approved modes and exactly one safe recovery attempt where eligible.
- The original epic evidence and acceptance scope in the v6 breakdown are covered, with every required owner prerequisite evidenced.

## Boundaries

- Do not claim acceptance from migration status or a local check.

## References

- parent — [initiative-platform.md](../../initiative-platform.md)
- v6 breakdown — [epics.md](../../archive-v6/epics.md)
- retained evidence — [timesheets-6-8](../../../implementation-artifacts/evidence/timesheets-6-8)

## Notes

- 2026-12-17 · [Story 6.1 rehearsal fault injection](tickets/story-decide-how-rehearsal-faults-are-injected-plan.md) is done for the architecture decision. Harness implementation, delivery verification and rehearsals remain open.

### Next offline work

- Decision: 2026-12-18. The offline replan and seven acceptance criteria for Story 6.2 (monitor and admission-check bounds) are approved. The story remains open for independent offline work. Administrator approved [decisions A–C](../../architecture-platform-2026-09-27/decision-record-story-6-2-monitor-and-admission-check-bounds.md) in principle. Story 4.9 gates completion only. [G1 ordering](../../sequencing.md#other-ordering-rules)

| Administrator review | Rule from G1 |
| --- | --- |
| Availability and counting under lock · Story 6.10 promotion stop | Probe every five minutes with a 10-second timeout. Start confirmation 60 seconds after recording the first failure. Two consecutive genuine failures of the same check stop promotion even across lock boundaries. Keep [candidate verification](../../prd-platform-2026-09-27/prd-platform-2026-09-27.md#fr-7-verify-production-deployment-and-detect-failure) separate. |
| Admission · Story 6.12 drift detection | Compare live access and signed records in both directions every five minutes and again before clearance or approval. A confirmed mismatch stops promotion immediately. Inconclusive evidence blocks clearance and approval. |

**Final Administrator decision pending.** The capture-lag maximum is unset. Story 4.19 supplies the [isolated export measurement](../../../specs/spec-identity-event-capture-lag-measurement/measurement-evidence.md#ratification-remains-a-separate-decision) before Platform and Administrator ratify the policy in Story 4.9. Once Platform incorporates that policy in the draft, Administrator can accept the complete record against the [Story 6.2 criteria](tickets/tickets.toml) or return it with the unresolved criteria.

This decision covers monitoring policy only. [Story 4.14 staging foundation, Stage 1 and all deployment approvals remain on HOLD](../epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#next-offline-action).

### G1 sequencing

- Sequencing: The G1 gate needs first-install evidence, not completed Epic 5 baseline-dependent rehearsal. If an approved attempt would retain data, require the applicable Epic 8 recovery point before any mutation.
- Decision: 2026-12-26. Reconciled cross-epic cycles: moved former Story 5.8 into Epic 6 as Story 6.25 (ordered after 6.23, covering `R2, R4, R15`); moved former Story 8.1 into Epic 6 as Story 6.26 (ordered before 6.9, covering `R10, R23, R24`); dropped `9.2` from Story 6.14's prerequisites per Story 9.2's frozen approach (6.14 delivers the evaluator/admission integration, while 9.2 follows `6.14`, `6.23`, and `8.17`). Added whole-epic gate on Epic 5.
- Refinement carry-forwards (from archived 2026-09-28/29 readiness log): split Story 6.6 into its 4 approved bounded change windows (`C-16`) and pin Stories 6.3 and 6.4 after Story 4.4 (`C-04a`) when refining Epic 6.
