---
type: "sprint-change-proposal"
created: "2026-11-29"
title: 'Sprint Change Proposal — AD-26 staging and production evidence'
date: '2026-11-29'
project: platform
status: approved
approved_date: '2026-11-29'
approved_by: Administrator
review_mode: batch
scope_classification: moderate
trigger: IR-2026-11-29-1
---

# Sprint Change Proposal — AD-26 staging and production evidence

## 1. Issue summary

The readiness gate for Platform Stories 4.9 and 4.17 failed on Platform `1453709f`. Both stories require a qualification PR that changes the AD-26 heading from `[ASSUMPTION]` to `[ADOPTED]`. In EventStore `971a4971`, AD-26 already adopts Kafka as the architectural target. It requires passing qualification CI, an approved canonical profile and explicit maintainer approval for production promotion. Requiring `production-promoted` before the first staging deployment would block the staging evidence used by production admission. [Readiness re-gate](../implementation-readiness/implementation-readiness.md#november-29-re-gate-against-the-updated-eventstore-and-cicd-checkouts) · [EventStore AD-26](../../../references/Hexalith.EventStore/_bmad-output/planning-artifacts/architecture.md#ad-26---production-runs-only-on-a-proven-fail-closed-profile-adopted) · [Platform lifecycle ordering](../spec-platform/sequencing.md#other-ordering-rules)

Two delivery dependencies remain. The EventStore publication workflow still invokes the deleted `test_phase_4_transition.py`, which exits 5 with no tests. The CiCd owner patch applies cleanly to `971a4971`. All 37 publication-authority and 25 bridge-build Python tests passed locally on that revision. Platform's committed EventStore gitlink and current tuple both still bind `0eaa531ad`. [Publication workflow](../../../references/Hexalith.EventStore/.github/workflows/publication-authority.yml#L29) · [CiCd owner patch](../../../references/Hexalith.CiCd/docs/proposals/eventstore-cicd-1/README.md) · [Tuple binding](../../../eng/current-tuple-source.json#L5)

## 2. Impact analysis

| Area | Impact |
| --- | --- |
| Epic 4 | Stories 4.16 and 4.17 keep their candidate-input sequence. Story 4.9 accepts the qualified profile under the adopted AD-26 target. Story 4.22 consumes it in staging alongside an evidence-validated server package. |
| Epics 5 and 6 | Exact-release staging evidence and release-available subjects remain required for production admission. Story 6.14 checks the owner publication and promotion prerequisites applicable to the candidate under the production lock. The production attempt issues the candidate's `production-promoted` record at rollout under the existing invalidation rule. |
| Epics 7–10 | The existing access, disaster recovery, automatic promotion and full-composition gates consume the resulting accepted evidence at their existing milestones. The G2 Memories conformance proof remains required. |
| Epics 1–3 and 11–12 | The local development, runner, composition, legacy retirement and post-MVP enrollment plans have no dependency on an AD-26 heading change. |
| PRD and UX | FR-6–FR-8, FR-10–FR-12 and NFR-3 already cover release sequencing, environment isolation and hosted access. The correction affects maintainer evidence and admission checks. User journeys and MVP scope are unaffected. |
| Architecture, specs and contracts | The Platform spine, sequencing companion, active Epic 4 context, Story 4.9 spec and broker intake use the earlier governance wording. The Story 4.9 frozen block, the hash-bound construction-format contract and the approved AD-26 preparation packet are retained as historical sources referenced by the current handoff. |
| Delivery | CiCd owns the workflow repair. EventStore owns the profile validator and PR/release evidence. Platform owns the pinned tuple and its composition. The correction requires no provider, API, schema, or deployment-topology change. |

Sources for the impact assessment. [Platform PRD](../prd-platform-2026-09-27/prd-platform-2026-09-27.md) · [Architecture spine](../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#release-and-recovery-acceptance) · [Story 4.9 spec](../archive-v6/spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md) · [Broker intake](../../../docs/implementation/story-4-17-next-candidate-intake.md#pre-ratification-candidate-inputs-and-ad-26-reconciliation--2026-11-29)

## 3. Recommended approach

Adjust the existing stories and handoffs in place. Use the adopted EventStore target as the design input, exact runtime and broker evidence to qualify the hosted profile, and ordinary maintainer PR/release review to approve the exact subject at the applicable gate. Preserve all 12 epics and 151 story IDs. Local planning edits and verification should fit one focused session. Delivery remains on the critical path until the CiCd-owned fix passes the full hosted workflow and Platform adopts that exact EventStore revision. Overall effort and risk are moderate because those steps cross repository and CI ownership boundaries.

The checklist considered rollback and MVP scope reduction. A rollback would revive retired approval machinery and leave the publication workflow failing. Scope reduction would defer required staging and production safeguards. Direct adjustment retains the accepted product scope and technical proofs.

## 4. Detailed changes for approval

### A. Platform staging and broker stories

| Artifact | Current acceptance | Proposed acceptance | Rationale |
| --- | --- | --- | --- |
| [Story 4.17](../archive-v6/epics.md#story-417-select-and-qualify-the-durable-production-broker) | The final selection requires a PR that flips the AD-26 heading. | Given the adopted Kafka target, Phase A supplies the verified 12/12 disposable Kafka pass. Phase B supplies the matching staging broker proof against Story 4.16's envelope and Story 4.5's exact Dapr identity. Hand the exact qualified runtime and broker evidence to Story 4.9 for profile review. The selected broker stays unset until that review accepts the matching inventory. Production eligibility stays failed until the separate owner promotion gates are met. | Gives Story 4.9 upstream evidence before hosted acceptance and preserves all 12 vectors. |
| [Story 4.9](../archive-v6/epics.md#story-49-ratify-the-hosted-runtime-and-identity-event-contracts) | Consumes an AD-26 heading-change PR before the EventStore owner publishes the profile. | Given the adopted AD-26 architecture at the accepted EventStore revision and passing 4.5, 4.16 and 4.17 results, reconcile their exact constituent digests. EventStore 3.19 publishes and validates the complete canonical `deploy/dapr/production-profile.yaml` through maintainer PR/release review with passing qualification CI bound to the exact subject. Record the invariant `infrastructureDigest`, the separately resolved staging identity and the matching Dapr and Kafka digests using the accepted owner codec. | Retains canonical ownership, exact inputs and review while giving staging an evidence requirement it can meet before any production rollout. |
| [Story 4.22](../archive-v6/epics.md#story-422-deploy-the-reference-release-to-staging) | Requires a published release and the ratified profile. | Given the retained published release, the exact evidence-validated EventStore server package and Story 4.9's accepted profile, verify the exact staging `resolvedDigest`, `infrastructureDigest` and reviewed Dapr and Kafka identities before deployment. Refuse an unreviewed candidate lock, missing evidence or digest drift. Staging admission grants staging authority only. | Makes the existing AD-11 staging lifecycle threshold explicit. |

Replace the AD-26 heading-change prerequisite in the epic dependency register and Epic 4 notes with the adopted target, passing exact-input evidence and owner profile review. Record production eligibility at the production gate. Update the current broker intake table and its reconciliation so the heading-change requirement is superseded and Phase A and B still precede profile acceptance. Record the same dependency in the live Epic 4 context and the non-frozen Story 4.9 task and reconciliation sections. [External prerequisites](../archive-v6/epics.md#external-prerequisites-register) · [Epic 4 context](../archive-v6/epic-4-context.md) · [Story 4.9 spec](../archive-v6/spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md) · [Active intake](../../../docs/implementation/story-4-17-next-candidate-intake.md)

### B. Architecture and production admission

**Current.** The Platform spine and sequencing companion name the superseded ratification PR in the first-staging row. The production checklist already requires release-available subjects and exact target profile identities. [Spine](../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#deferred-and-qualification-work) · [Sequencing](../spec-platform/sequencing.md#owned-work-by-gate)

**Proposed.** The first-staging row references the adopted AD-26 target and the staging proof in A. The production admission row and Story 6.14 make the pre-rollout checks explicit. Under the existing production lock and epoch, verify the release-available server and composed-host subjects, exact-release staging evidence, the canonical profile and both current production profile digests, EventStore's applicable exact-subject technical proofs and authenticated maintainer PR/release approval. Preserve the owner prerequisites for append protection, restore posture, component, catalog, workload-issuer and build/publisher evidence. Record `production-promoted` at rollout under the existing state transition and invalidate it on a non-working outcome. Treat missing or mismatched owner proofs as admission failures before workload mutation. [Production admission story](../archive-v6/epics.md#story-614-refuse-production-attempts-that-fail-a-precondition) · [EventStore Story 3.19](../../../references/Hexalith.EventStore/_bmad-output/planning-artifacts/epics.md#story-319-publication-authority-record-and-canonical-production-profile)

**Rationale.** Profile publication under Story 3.19 is a prerequisite for hosted consumption. Production record issuance consumes the qualified profile and staging evidence later in the sequence. This interpretation preserves EventStore's own build-versus-issuance boundary and avoids requiring production qualification to start staging. Active planning text will link to this decision. Prior approved proposals and hash-bound evidence preserve their dated terms.

### C. CiCd workflow and Platform tuple

| Owner | Current | Proposed | Verification |
| --- | --- | --- | --- |
| CiCd and EventStore | `publication-authority.yml` runs the deleted Phase 4 fixture before the retained bridge and profile checks. | Deliver the approved `CICD-1` repair through the CiCd-owned EventStore route. Remove the obsolete test invocation and retain the authority, bridge-build, genuine Contracts and bridge-isolation checks. For the companion Phase 4 workflow retirement in the owner patch, use the separately approved EventStore governance scope and verify its required-check status before delivery. | Confirm the complete required Publication authority fixtures job succeeds on the exact merged EventStore revision. [Owner repair](../../../references/Hexalith.CiCd/docs/proposals/eventstore-cicd-1/README.md) |
| Platform | Gitlink and tuple bind `0eaa531ad`. | Adopt the merged and qualified EventStore revision. Commit the direct gitlink advance first, regenerate `eng/owner-packages.lock.json` and its provenance with `eng/owner_packages_lock.py`, then generate `eng/current-tuple-source.json` from the exact staged tree with `eng/prepare_tuple_sources.py binding`. | Check resulting pins, run the three catalog-builder verifiers and current suite graph audit, and confirm the owner evaluator reports the v2 approval and technical refusals applicable to the inputs. [Ordered handoff](../sprint-change-proposal-2026-11-29-eventstore-ad26-alignment/sprint-change-proposal-2026-11-29-eventstore-ad26-alignment.md#action-plat-2-ordered-submodule-pin-advance-tuple-locks-and-re-gate) · [Tuple procedure](../../../eng/tuple-source-preparation.md) |

## 5. Implementation handoff

**Moderate.** After batch approval, the Platform developer applies A and B and verifies the dependency chain. The CiCd maintainer and EventStore maintainer deliver and qualify C's workflow change through the owning route. The Platform developer then completes the ordered pin and lock handoff and reruns `bmad-sprint-planning`. The Product Owner records the disposition of `IR-2026-11-29-1` from the new evidence.

Success requires a staging path from 4.5 through 4.16, both 4.17 phases, 4.9 and 4.22 with no dependency on a `production-promoted` record. The promotion path must refuse an absent or mismatched staging result, runtime or broker identity, profile binding, required owner evidence or authenticated approval. The exact EventStore fixture job and Platform tuple checks must pass for the adopted source. Refresh the existing tracker after the readiness gate passes and verify that its 12 epic IDs, 151 story IDs, statuses and action items are preserved.

### Checklist and approval

- [x] 1.1–1.3 Trigger, affected stories and failure evidence verified.
- [x] 2.1–2.5 Epic scope, dependencies, priority and sequencing assessed.
- [x] 3.1–3.4 PRD, architecture, UX and technical artifact impacts assessed.
- [x] 4.1–4.4 Direct adjustment selected after checking rollback and MVP scope.
- [x] 5.1–5.5 Proposed edits, ownership and success criteria recorded.
- [x] 6.1–6.2 Proposal checked against the current readiness findings and owner contracts.
- [x] 6.3 Administrator approved the complete batch on 2026-11-29.
- [x] 6.5 Platform applied the planning edits. The workflow handoff landed on EventStore main as `b100b81c756c257dd3b58fe21a465890323d1680` and passed the exact hosted fixture job. Platform committed the gitlink in `32abd721` and the regenerated binding in `71393465`. The readiness gate passed and `IR-2026-11-29-1` closed. [Publication authority run](https://github.com/Hexalith/Hexalith.EventStore/actions/runs/46280144410) · [Readiness re-gate](../implementation-readiness/implementation-readiness.md#november-29-re-gate-after-hosted-eventstore-fixture-qualification)
- [x] 6.4 Refreshed the tracker timestamp in place after the pass and verified the existing keys and statuses.
