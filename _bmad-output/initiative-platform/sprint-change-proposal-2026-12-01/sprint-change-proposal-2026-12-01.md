---
type: "sprint-change-proposal"
created: "2026-12-01"
title: 'Sprint Change Proposal — December 1 implementation readiness'
date: '2026-12-01'
project: 'platform'
status: 'approved'
approved_date: '2026-12-01'
approved_by: 'Administrator'
review_mode: 'Batch'
scope_classification: 'Moderate'
---

# Sprint Change Proposal — December 1 implementation readiness

## 1. Issue summary

The December 1 implementation-readiness gate failed before tracker refresh. The checked Platform commit is `6d09b38d64cc4de37f71cb0a4f8f579e5c08b69b`. The tracker validates and matches 12 epics and 151 stories by numeric ID. It records 42 done, 9 in progress and 100 in backlog. The clean-checkout tuple audit, AppHost pin check and owner package lock check passed at the readiness check. [Sprint tracker](../archive-v6/sprint-status.yaml) · [Current tuple](../../../eng/current-tuple-source.json)

| ID | Severity | Finding and evidence |
| --- | --- | --- |
| IR-2026-12-01-1 | High | Platform Story 12.2 requires live evidence from Agents Story 5.6 to make `EXT-HOST-1` Available. Pinned Agents Story 5.6 requires the exact Available dependencies and passing compatibility commands before live execution. Platform Story 12.1 and the Epic 12 summary also name Agents 5.6 as a prerequisite. [Platform Stories 12.1–12.2](../archive-v6/epics.md#story-121-declare-agents-and-its-dependencies-through-the-platform-schema) · [Pinned Agents Story 5.6](https://github.com/Hexalith/Hexalith.Agents/blob/a6964ff2e378e46131ec87a32c0beff7f02db335/_bmad-output/planning-artifacts/epics.md#story-56-compose-agents-in-the-platform-owned-production-like-host) · [Approved OQ-5.4-1](https://github.com/Hexalith/Hexalith.Agents/blob/a6964ff2e378e46131ec87a32c0beff7f02db335/_bmad-output/planning-artifacts/external-dependency-register.md#oq-541--bounded-owner-qualification-cohort) |
| IR-2026-12-01-2 | Medium | The AD-26 handoff describes `b100b81c` as the pin, and the 4.9 code map calls it current. The hosted `Publication authority fixtures` job completed successfully on that SHA at 16:34:37 UTC on November 29. The Platform gitlink and tuple now bind `d8f53d92d44596fe1648b54817a291f51ccb5826`. On December 1 the GitHub Actions API returned zero Publication authority runs filtered by that full head SHA. [AD-26 handoff](../sprint-change-proposal-2026-11-29-eventstore-ad26-alignment/sprint-change-proposal-2026-11-29-eventstore-ad26-alignment.md#action-plat-2-ordered-submodule-pin-advance-tuple-locks-and-re-gate) · [November 29 fixture job](https://github.com/Hexalith/Hexalith.EventStore/actions/runs/46280144410/job/141400239815) · [Current tuple](../../../eng/current-tuple-source.json) |
| IR-2026-12-01-3 | Medium | At the gate, the 4.17 intake still directed the team to commit, tag and dispatch a run that had already consumed its single authorization. The hosted run passed 10 of 12 Kafka vectors and failed `kafka/cancellation-backpressure` and `kafka/secret-rotation`. The retained packet records integrity PASS, credited cleanup, technical FAIL and expected authority rejection as distinct outcomes. [Attempt record](../../../docs/implementation/story-4-17-next-candidate-intake.md#hosted-attempt-1-observed-result--2026-12-01-run-46678385439) · [Instructions at the reviewed revision](https://github.com/Hexalith/Hexalith.Platform/blob/6d09b38d64cc4de37f71cb0a4f8f579e5c08b69b/docs/implementation/story-4-17-next-candidate-intake.md#remaining-blockers-and-single-attempt-approval-binding) · [Hosted job](https://github.com/Hexalith/Hexalith.Platform/actions/runs/46678385439/job/142752562584) |

## 2. Impact analysis

- **Epic 12** needs one-way sequencing across the AR-51 summary, External Prerequisites Register, epic summary and both stories. Agents owner review supplies the declaration contract. Platform owns composition and its qualification handoff. The Agents register owner accepts joint evidence before Agents 5.6 consumes the host. Epic 11 still uses module parity and applicable removal authority for retirement. [Platform epics](../archive-v6/epics.md) · [EXT-HOST-1 composition](../../../docs/ext-host-1-agents-composition.md)
- **Epic 4** needs a current-source fixture evidence requirement in the AD-26 handoff and 4.9 code map, plus a dated Phase A disposition and successor work in Story 4.17. Story 4.22 still admits staging on the accepted profile and evidence-validated server package. Story 6.14 verifies production prerequisites under the lock. EventStore 3.21 owns broker/profile/verifier remediation and EventStore 3.19 owns profile publication. [Approved staging and production correction](../sprint-change-proposal-2026-11-29-ad26-staging-and-promotion/sprint-change-proposal-2026-11-29-ad26-staging-and-promotion.md) · [Platform sequencing](../spec-platform/sequencing.md#owned-work-by-gate)
- **PRD, architecture and UX.** The PRD's seven-module MVP, staging requirements and production success measures still apply. The architecture already defines Platform-owned module composition, exact profile binding and separate staging and production gates. The change concerns qualification and evidence. Agents retains ownership of its module UI, flows and accessibility criteria. [PRD](../prd-platform-2026-09-27/prd-platform-2026-09-27.md#confirmed-mvp-scope) · [Architecture composition](../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#ad-1--modular-composition-root-adopted-amended) · [Architecture qualification](../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#owned-work) · [Platform UX requirements](../archive-v6/epics.md#ux-design-requirements)
- **Technical scope.** The planning patch is documentary. Hosted fixture verification, installed cohort execution and broker remediation are downstream engineering evidence. The latest tuple checks establish source and package consistency for their inputs. Existing owner contracts govern qualification, authority and release decisions. [Candidate evidence policy](../../../docs/contracts/candidate-and-attachment-policy-v1.md) · [Hosted profile binding](../../../docs/contracts/hosted-profile-binding-v2.md)

## 3. Recommended approach

Apply a direct adjustment within the existing stories. Use the approved owner cohort as the host availability gate, date the earlier AD-26 pass and require current-pin hosted fixture evidence, and carry the two failed vectors into the Kafka successor. Reuse the existing approval and evidence protocols. All three corrections fit the existing epic order and MVP.

The planning edit and source check should fit one working session. Cross-owner coordination makes the overall change moderate. Hosted runner availability, installed owner inputs and a supported Kafka durability path determine the follow-on schedule. Rolling back the tuple would discard later owner inputs and leave the other findings open. Revising MVP scope would leave the evidence and sequencing issues unresolved.

## 4. Detailed change proposals

### A. Epic 12 and EXT-HOST-1

**Before.** AR-51 assigned full wiring and Level 4/5 evidence to Agents 5.6. The external-prerequisites row and Epic 12 summary made that evidence upstream. Story 12.1 listed Agents 5.6 as a prerequisite, and Story 12.2 moved the register to Available from the same consumer story's Level 4/5 evidence. [Story 12.2 at the reviewed revision](https://github.com/Hexalith/Hexalith.Platform/blob/6d09b38d64cc4de37f71cb0a4f8f579e5c08b69b/_bmad-output/planning-artifacts/epics.md#story-122-compose-agents-from-a-clean-checkout-and-pass-the-ext-host-1-verification)

**After.** Apply these edits together in `../archive-v6/epics.md`:

1. **AR-51, External Prerequisites Register and both Epic 12 summaries.** Record Platform as composition owner and name the Agents declaration contract and owner review as inputs. State that the approved exact-target `OQ-5.4-1` joint owner compatibility qualification and the register owner's acceptance gate availability. Name Agents 5.6 as a downstream consumer.
2. **Story 12.1, prerequisite.** Use “Agents owner-reviewed declaration and dependency contracts.” Keep the declaration checks and frozen-hosting inventory criteria.
3. **Story 12.2, prerequisites and availability criterion.** Use “Story 12.1 and the installed prerequisites for the accepted `OQ-5.4-1` target set.” Keep the clean-checkout composition criterion and specify the register-pinned Full verification route. Replace the Level 4/5 precondition with:
   > **Given** the accepted exact target set and installed cohort prerequisites
   >
   > **When** the register-pinned owner compatibility command records a complete passing OQ-5.4-1 joint run and the Agents register owner accepts its evidence
   >
   > **Then** the register moves `EXT-HOST-1` and `EXT-SECRETS-1` together from `Committed` to `Available`, making the accepted host eligible for Agents Story 5.6 once that story's other exact dependencies and compatibility commands also pass.
4. **Consumer and refusal evidence.** The cohort keeps its ordered protection, standalone secrets, host-with-consumers-refusing and mutual phases. It uses the exact accepted commits, profiles, configuration, plan and trust anchors, with one attempt per accepted target set and retained journals. Incomplete or failed qualification leaves both records non-Available and consuming paths return `DependencyNotAvailable`. Agents 5.6 and the consuming launch-readiness gate and `RQ-1` collect their live and Level 5 evidence downstream. Component and scaffold results retain their documented diagnostic roles. [Approved cohort and register semantics](https://github.com/Hexalith/Hexalith.Agents/blob/a6964ff2e378e46131ec87a32c0beff7f02db335/_bmad-output/planning-artifacts/external-dependency-register.md#oq-541--bounded-owner-qualification-cohort) · [Platform verification modes](../../../docs/ext-host-1-agents-composition.md#verification-modes)

**Rationale.** Story 12.1 can deliver the declarations used by 12.2 before Agents 5.6 opens its live fixture. Register acceptance gives the owner qualification a single observable handoff to the consumer.

### B. AD-26 hosted evidence for the current EventStore pin

**Before.** PLAT-2 calls the previously qualified SHA “the pinned EventStore revision” and states that the current-looking gitlink and tuple match the hosted fixture SHA. The 4.9 code map calls its November 29 source comparison current. [PLAT-2 handoff](../sprint-change-proposal-2026-11-29-eventstore-ad26-alignment/sprint-change-proposal-2026-11-29-eventstore-ad26-alignment.md#action-plat-2-ordered-submodule-pin-advance-tuple-locks-and-re-gate) · [Story 4.9 code map](../archive-v6/spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md#code-map)

**After.**

1. In PLAT-2, date the success and pin match **November 29, 2026**. Keep the exact `b100b81c756c257dd3b58fe21a465890323d1680` SHA, job link, historical readiness PASS and ordered lock procedure. Add a dated current-pin disposition immediately after the historical paragraph.
2. In the 4.9 code map, identify `b100b81c` and the 48/56 comparison as the **November 29 reviewed baseline**. Add the separate current `d8f53d92d` CI evidence gap and link to PLAT-2. Keep the existing decision to check owner-source compatibility against the actual profile publication commit and record a replacement identity where required. [Owner identity requirements](../../../docs/contracts/hosted-profile-binding-v2.md)
3. Use this current-pin disposition in the handoff and readiness entry:
   > On December 1, Platform bound EventStore `d8f53d92d44596fe1648b54817a291f51ccb5826`. The GitHub Actions lookup returned zero Publication authority workflow runs for that exact SHA. Before closing the current-pin readiness finding, record the successful completed hosted `Publication authority fixtures` job from `.github/workflows/publication-authority.yml` with that exact EventStore head SHA, the run and job IDs/link, and successful fixture steps. If the owner elects to qualify a replacement revision, bind the passing job to that revision and advance the Platform gitlink and derived locks in repository order before re-gating.

The fixture job must cover the structural controls and authority refusals, fixed bridge execution controls, pinned Builds input, genuine Contracts profile tests including v2 and both digest domains, and genuine bridge isolation. Keep candidate-specific qualification CI, profile publication and approval, staging admission and production promotion under their existing separate checks. [Exact pinned workflow](https://github.com/Hexalith/Hexalith.EventStore/blob/d8f53d92d44596fe1648b54817a291f51ccb5826/.github/workflows/publication-authority.yml) · [Historical fixture job](https://github.com/Hexalith/Hexalith.EventStore/actions/runs/46280144410/job/141400239815)

**Rationale.** The historical pass remains traceable to the revision tested. The evidence on the current pin has its own completion criterion.

### C. Story 4.17 and the Kafka Phase A successor

**Before.** The intake's frozen-input table shows the dispatch commit as pending. The section “Remaining blockers and single-attempt approval binding” follows the observed result but still asks for the original commit, tag and dispatch. The November 26 table describes the earlier Produce error 89 approach. [Dispatch preparation](../../../docs/implementation/story-4-17-next-candidate-intake.md#dapr-1192-kafka-phase-a-dispatch-preparation--2026-12-01) · [Approved December 1 admission](https://github.com/Hexalith/Hexalith.EventStore/blob/d8f53d92d44596fe1648b54817a291f51ccb5826/_bmad-output/planning-artifacts/sprint-change-proposal-2026-12-01-story-3-21-kafka-phase-a-admission.md)

**After.**

1. Mark the preparation and original dispatch instructions **Historical — Phase A attempt 1 consumed**. Put the actual SHA `78dbcb81ab2643e3d2a3a7006744029eabcefc8b`, tag `qualification/kafka-phase-a/attempt-1-78dbcb81` and run `46678385439` at the point where the pending binding was stated. Keep the original instructions in past tense as provenance and remove their imperative wording. Preserve the observed receipt and its 10/12 technical FAIL.
2. Add a December 1 disposition to the Story 4.17 narrative, linked to the attempt and successor. In the intake, label the November 26 pressure approach as historical and point to EventStore's approved December 1 `diagnosticVersion: 2` A1/B1-lean/C1 criteria.
3. Carry the following two work items into the current successor plan:

   | Failed vector | Evidence from attempt 1 | Successor acceptance |
   | --- | --- | --- |
   | `kafka/cancellation-backpressure` | `min.insync.replicas=2` was active. All three fault-window publishes still returned HTTP 204. Bounded cancellation passed and acknowledged loss was zero. | EventStore 3.21 establishes supported Dapr Kafka producer configuration or component support that actually uses `acks=all`, then proves the approved A1 attributable `NOT_ENOUGH_REPLICAS` (error 19) rejection through the real Dapr path. Retain the pinned verifier's fault-window predicates, bounded cancellation, pre/post-fault positive controls, exact-ID readback, zero rejected effects and zero acknowledged loss. |
   | `kafka/secret-rotation` | The old live publisher was denied and produced zero stale effects. The pinned matcher missed the genuine Kafka 4.3.1 `operation = WRITE` DENY audit form. | EventStore 3.21 corrects the narrowly scoped matcher in the producer and independent verifier with retained positive and negative audit fixtures. Keep the same live old-publisher identity, exact Dapr denial, principal/topic/Produce correlation, no stale effect and the new-generation positive control. |

4. EventStore versions successor profile/verifier inputs. Platform 4.17 binds the exact EventStore and Platform revisions, workflow, supported runtime/components, configuration, Builds/SDK readback and worker guard. Require offline admission and independent verifier checks before requesting a fresh one-attempt decision. A newly authorized run must pass all 12 Kafka vectors as one packet before Phase B. Preserve `selectedBroker: null`, `productionEligibility: FAIL`, Candidate-02's historical 20/24 FAIL, RabbitMQ DW-28 deferral and both parent stories' in-progress status. [Attempt result and independent replay](../../../docs/implementation/story-4-17-next-candidate-intake.md#hosted-attempt-1-observed-result--2026-12-01-run-46678385439) · [Pre-ratification evidence order](../spec-platform/sequencing.md#owned-work-by-gate)

**Rationale.** The original authorization was used. The successor needs both the durability correction and the audit-verification correction, while preserving the original evidence and full qualification threshold.

### D. Readiness log

**Before.** The latest entry recorded the November 29 re-gate and matched tracker at the then-current tuple. [Readiness history](../implementation-readiness/implementation-readiness.md#november-29-re-gate-after-hosted-eventstore-fixture-qualification)

**After.** Append a dated December 1 FAIL entry with the three findings and evidence links from Section 1, the reported tuple/AppHost/lock passes, the validated 12-epic and 151-story tracker counts, and the stopped refresh. Link this proposal. Record a separate re-gate result once the planning corrections and exact-pin fixture evidence are verified.

## 5. Implementation handoff

| Owner | Work and completion evidence |
| --- | --- |
| Platform Product Owner and Developer | Apply the approved planning edits in Sections A–D and verify the host prerequisites point from declaration to owner qualification to consumer. The tracker carries the same story IDs, status values, comments and action items through the failed gate. |
| Platform, Secrets, EventStore and Agents register owners | Use the existing host cohort prerequisites and exact-target commands. Record a complete passing cohort and register acceptance before enabling consumption. Agents 5.6 then runs under its own dependency and compatibility checks. |
| EventStore maintainer, with CiCd if workflow ownership requires it | Supply the completed hosted publication fixture receipt for the exact EventStore pin. Platform records the receipt and verifies the tuple binding. |
| EventStore 3.21 and Platform 4.17 maintainers | Resolve both vectors, verify the versioned inputs offline, and seek separate authorization for a newly bound 12-vector attempt. Carry a verified pass into Phase B, then the existing 4.9 and 4.22 sequence. |
| Platform readiness owner | Recheck the approved correction, pinned owner contract, exact hosted fixture result and tracker IDs and statuses. Refresh the tracker only after the readiness gate passes. Host and broker live acceptance remains delivery work for the respective stories. |

### Checklist and handoff record

- [x] Reproduced the source and artifact conflicts and identified their owners.
- [x] Assessed epic sequencing, PRD, architecture, UX and technical impact.
- [x] Selected direct adjustment and drafted before/after edits and handoff criteria.
- [x] Administrator approved this proposal on 2026-12-01.
- [x] Platform applied the approved planning edits and appended the December 1 readiness findings.
- [x] Platform rechecked the planning corrections and the hosted fixture run lookup. The gate remains failed on the exact-pin hosted evidence gap. [December 1 re-gate](../implementation-readiness/implementation-readiness.md#december-1-re-gate-after-the-approved-planning-correction)
- [x] EventStore maintainer supplies the exact-pin hosted fixture receipt. Platform then rechecks readiness and refreshes the tracker after a pass. Closed on `2026-12-01` via Section 4.B's replacement-revision path (`d8f53d92d` had zero hosted runs) onto EventStore `main` SHA `d118c1f86b53b1bc723fcecb7107335b993f5951` (hosted `main` push run `46698401056` / `Publication authority fixtures` job `142824745664`, `conclusion: success` at `2026-12-01T17:19:04Z`), whose gitlink and tuple binding landed via PR #63 (`f61055a6` / `594beee5`) and were independently verified on `main` `3176ef63` alongside the passing readiness re-gate and in-place tracker timestamp refresh. [Hosted fixture job](https://github.com/Hexalith/Hexalith.EventStore/actions/runs/46698401056/job/142824745664) · [December 1 passing re-gate](../implementation-readiness/implementation-readiness.md#december-1-re-gate-after-exact-pin-hosted-eventstore-fixture-qualification)
