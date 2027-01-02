---
type: epic
title: "Qualify the Works Registry"
parent: "initiative-platform"
covers: ["R4", "R12"]
sources: ["_bmad-output/initiative-platform/initiative-platform.md", "_bmad-output/initiative-platform/plan-works-registry-parent-admission.md", "../works/.artifacts/platform-61-step5b-review-20261219T204523Z-C4f8/final/RESULTS.md", "../works/_bmad-output/initiative-works/tickets/epic-authoritative-work-trees-and-child-recovery/epic-authoritative-work-trees-and-child-recovery.md"]
companions: ["docs/contracts/realm-contract-v1.md", "docs/works-host-parity.md", "docs/contracts/candidate-and-attachment-policy-v1.md", "_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md"]
after: []
refined: true
risk: high
status: in-progress
---

# Qualify the Works Registry

## Description

**31 December 2026 · [Campaign policy approved](#owner-decisions-for-readiness) for replanning and offline engineering preparation only.** EventStore 8.1.0 passed producer qualification. [13.18 package eligibility](#reassess-1318) remains blocked on exact inputs, enforcement and protected review. Keep [13.13 readiness](tickets/story-check-registry-readiness-and-redact-evidence-automatically.md) held and Step 5b **NO-GO**. See the [offline work order](#offline-engineering-preparation) and [board](#board-reconciliation).

## Outcome

Works can decide whether to resume Story 6.1 from a reviewed, independently qualified deployment. **Step 5b remains NO-GO** until all three owners accept the evidence.

## Invariants

- **INV-1 — Authority:** Platform shall preserve issuer, audience, surface, tenant, permission, workload and delegation enforcement.
- **INV-2 — Deployment:** Platform shall preserve the single-writer Development boundary and all source, readiness, isolation, retention and rollback guards.
- **INV-3 — Evidence:** Each owner shall exclude credentials, delegations, private keys, raw receipts, payloads and event bodies from evidence.
- **INV-4 — Ownership:** Platform shall leave topology decisions to Works and receipt enforcement to EventStore.

## Requirements

- **E13-REQ-01 — Caller:** WHEN an operator activates an approved run, Platform shall restrict the ordinary UI subject to the selected tenant's qualification operations.
- **E13-REQ-02 — Restart:** WHEN the host restarts, Platform shall require renewed authority for the recomposed realm before further requests.
- **E13-REQ-03 — Deployment:** WHEN qualification starts, Platform shall verify the live writer and remote actor against one candidate before dispatch.
- **E13-REQ-04 — Proof:** WHEN qualification finishes, Platform shall report persisted admission, creation, retry and isolation results independently of the race.
- **E13-REQ-05 — Decision:** WHEN all prerequisites pass, the three owners shall record their decisions against one immutable selection.
- **E13-REQ-06 — Refusal:** IF any prerequisite is missing, inconsistent or stale, THEN the responsible owner shall withhold the handoff.

## Story Coverage Matrix

| Story in build order | Requirements | Invariants |
| --- | --- | --- |
| [13.1 · Development caller](tickets/story-authorize-a-development-ui-caller-across-works-restarts.md) | E13-REQ-01, E13-REQ-02, E13-REQ-06 | INV-1–INV-4 |
| [13.2 · Independent deployment](tickets/story-qualify-the-live-registry-before-the-works-race.md) | E13-REQ-03, E13-REQ-04, E13-REQ-06 | INV-1–INV-4 |
| [13.3 · Joint acceptance](tickets/story-record-joint-acceptance-of-the-works-registry-candidate.md) | E13-REQ-05, E13-REQ-06 | INV-1–INV-4 |

## Done when

- An authorized operator demonstrates permitted access and denials on both starts, then removes the disposable access.
- A fresh hosted deployment independently proves every A1, A2, C1, C2 and C3 case plus the policy controls. Verify zero race invocations.
- Works, Platform and EventStore each accept the same manifest and evidence. A reviewer can reproduce the refusal by removing one approval.

## Boundaries

Keep Works 6.1 in progress, 6.2 on hold and competing writers disabled. No Step 6 execution, recovery XML creation, Resume credit, cutover, promotion or production access. Preserve the approved Works plan and the frozen Platform admission plan. No new UI screens.

## Selection to reproduce before engineering

The [Step 5b review](../../../../../works/.artifacts/platform-61-step5b-review-20261219T204523Z-C4f8/final/RESULTS.md) and [input handoff](../../../../../works/.artifacts/platform-61-step5b-20261219T2007Z/final/RESULTS.md) describe local inputs only. The planning checkout at `bc7a7d74` pins older Works, SDK and Builds revisions. Never infer deployment from a sibling checkout, branch name or prior diagnostic.

| Input | Reviewed identity |
| --- | --- |
| Works deployed source | `c64fd8387379d8ab3fe06978d135f79d5032e7f5` · tree `ef5911124abeb0606ba36071786009c78df545c7` |
| Platform | `5943841526f68eb754888c7069035d765b874da7` · tree `c97341e6ac999500b807327cd2b6512e28560f58` |
| [Incremental bundle](../../../../../works/.artifacts/platform-61-step5b-20261219T2007Z/final/platform.bundle) | Base `dac6d23a5a25b7547a311d4da4016b697c3c1726` · SHA-256 `c26f2d83f5a9c436a1da1a66850b916752525214ccffdbe43d422b3d5d7012f2` |
| EventStore 7.4.0 | `713f7c77071133f39b4246d3fc15b7ec63d9880f` |
| Builds 6.22.2 | `13b0e048675ee8e3aa2a97eaa9e322d87bad680c` |
| CiCd delivery | `521297ea0e7869803f3c1c9707484cb9983c01b0` |
| Works test reference to Platform | `5c9e5cabe0d923a0bc2187c0567e0effe203d9d7` · no later coordinator selected |

Verify the bundle digest, prerequisite, commit, tree and [eight guard hashes](../../../../../works/.artifacts/platform-61-step5b-review-20261219T204523Z-C4f8/final/guards.sha256) in isolation. Keep implementation changes on an isolated successor with durable source outside scratch. Record every delta. Re-review affected inputs and requalify the resulting exact candidate. Stop on missing inputs or unexplained drift. Use `run-with-temp` for disposable copies, builds and tests. Preserve shared indexes, direct-only references, generated-file discipline and sanitized logs outside scratch.

## Checks before live work

- Before distributed integration, verify EventStore G1 and AD-26 on the selected release. Require purpose-bound dispatch, stable identity and digest vectors, atomic target events, metadata and receipts, exact replay, collision quarantine and retained-floor refusal.
- Before any new writer, verify the Works G5 N↔N+1 rerun for four historical shapes, eleven new types, validators and catalogs. Require frozen bytes, missing-fence refusal, six occurrence vectors and protected ingress checks. Exclude old readers. Recheck source bindings and repeat affected checks after changes.
- Require Works and Platform to agree on the source to exercise. These checks permit only the approved exercise. They confer no acceptance. Keep offline engineering open if a prerequisite is missing, record the gap and stop before live work.

## References

- Parent — [Platform R4, R12 and SM-3](../../initiative-platform.md)
- Architecture — [AD-6 and AD-14](../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)
- Contracts — [realm](../../../../docs/contracts/realm-contract-v1.md), [host parity](../../../../docs/works-host-parity.md), [candidate policy](../../../../docs/contracts/candidate-and-attachment-policy-v1.md)
- Proof cases — [frozen admission matrix](../../plan-works-registry-parent-admission.md), [Works Epic 6 owner handoffs, Steps 2–6](../../../../../works/_bmad-output/initiative-works/tickets/epic-authoritative-work-trees-and-child-recovery/epic-authoritative-work-trees-and-child-recovery.md)

## Notes

- Decision: 2026-12-20. The user approved the scope, acceptance criteria and order of Stories 13.1–13.3 in commit `2a47d1a9`. Provisioning, hosted execution and joint candidate acceptance remain pending.

- Decision: 2026-12-19. The caller enables live submissions. Independent hosted proof supplies the evidence for joint acceptance. Preparing the review checklist can proceed in parallel. No ticket authorizes provisioning, hosted dispatch or a race by itself.
- Decision: 2026-12-19. Follow the later Step 5b selection for source identity. Older deployment notes describe historical pins. Preserve the admission matrix, owner boundaries and guard behavior.

- Decision: 2026-12-20. Keep the approved caller intent, verification matrix and built plan unchanged. The contributor requested autonomous preparation. Split the remaining provider, owner and evidence work into separately verifiable follow-ups. No ticket was dropped and no product, screen or architecture change is needed.
- Decision: 2026-12-20. Verify protected decisions first. Enrollment feeds private transport, whose resources must be recoverable before automating allocation. Owner evidence and cases can proceed independently. Join both owners at package rehearsal before wiring the two-start driver and readiness check.
- Decision: 2026-12-20. Require explicit owner release and CI scope before adoption, exact source before component preparation and protected decisions before the caller exercise. A review state satisfies the board's ordinary dependencies. Keep a separate hold on 13.2 until explicit 13.1 completion and release of that hold. Step 5b stays NO-GO.

- Decision: 2026-12-20. Add 13.18 before readiness. Works CI currently requires canonical parity, which requires the held race. Builds requires successful CI for the selected release commit. Rehearse a separate package check offline. No release policy changes or waivers are authorized by this replan.

- Decision: 2026-12-24. The user approved five local offline stories and their checks only. Keep the 13.11 and 13.12 results in review and the 13.18 receipt blocked. This approval grants no authority to commit, publish, push, open a PR, dispatch a workflow, deliver changes, execute live work or decide for any owner. No story was dropped. No product, UX or architecture requirement changed.
- Decision: 2026-12-24. Test the Builds resolver first because removing automatic parity alone would leave generic CI and marked drafts insufficiently checked. Bind immutable staging to that rule, then test the complete CiCd change. Run the independent G5 and caller evidence checks in parallel. These stories use existing rehearsal results without requiring 13.18 to pass. Require all five outputs and explicit resolution of 13.18 before 13.13.
- Decision: 2026-12-24. Preserve full parity and the protected production gate. Manual-only qualification is an offline test case. Neither the earlier nightly proposal nor the current rehearsal decides eligibility. Keep 13.1 open, 13.2 on HOLD and Step 5b NO-GO.

- Decision: 2026-12-25. Adopt [1B, 2B and 3B](#release-dependency) for planning and preparation only. Preserve the full runtime contract, production safeguards and every operational hold. The six requirements and four invariants stand. No new product, UI or architecture scope.
- Decision: 2026-12-25. Consolidate staging and resolver fixes in 13.24 because they protect the same artifact. Check Works dependencies in 13.25 before rendering the complete delivery in 13.26. Prepare all three records together in 13.27. Reuse 13.18 for the explicit policy decision. Schedule its human review after the records, preserving its criteria and blocked result. Hold 13.13 separately because board review alone satisfies ordinary dependencies. No story dropped or duplicated.

- Decision: 2026-12-25. The user approved the four offline stories 13.24–13.27 and their verification checks. Keep the planning changes uncommitted. No implementation has started. This approval supplies none of the protected owner decisions.

- Decision: 2026-12-25. The user approved the three CiCd 3B offline stories 13.28–13.30 and their verification criteria only. Use the unsigned 13.27 packet to check controller fallback first because a renderer change cannot protect an old controller. Bind the complete render to those stops before comparing package evidence. The comparison informs the existing 13.18 review. No prior story, receipt, requirement or invariant changes. No story was dropped.
- Decision: 2026-12-25. Keep Works 1B, Builds 2B and CiCd 3B WITHHELD. This approval starts no implementation and grants no operational authority. Preserve the separate 13.13–13.17 holds, 13.1 open, 13.2 HOLD, Step 5b NO-GO and every release and runtime restriction.
- Decision: 2026-12-26. Accepted all 21 offline stories (`13.4`–`13.12`, `13.19`–`13.30`) as `done`; preserved `13.1` open in review until `13.17` live two-start caller evidence and cleanup pass; preserved `13.27` untouched as a completed historical artifact whose hashes `13.30` pins. Parked Epic 13 cleanly at `13.18` rather than cutting a `13.31` refresh packet against `5e4a1974 / v6.24.0`, because `review/13-30-advisory-comparison.json` proves owner enforcement gaps remain on that baseline and active `main` branches (`Builds v6.24.3+` / `CiCd 63365fc1`) already lifted the standard-release Works hold. Require owner confirmation on whether the 1B/2B/3B pre-parity route is still wanted before replanning any refreshed packet. Keep `13.18` blocked, `13.13`–`13.17` / `13.2` / `13.3` held, and Step 5b NO-GO.

- Source conflict: 2026-12-31. The standard Builds and CiCd hold lifts allow draft completion and automatic delivery. The Works publication requirement still requires exact-candidate parity. Neither change establishes permission to qualify packages ahead of the held race.
- Decision: 2026-12-31. Resume 13.18 for reassessment only under the [December 27 handoff](../../../../../works/_bmad-output/initiative-works/tickets/epic-authoritative-work-trees-and-child-recovery/epic-authoritative-work-trees-and-child-recovery.md#story-61-cross-repository-qualification). Apply E13-REQ-06 and withhold until the owners resolve the scope and enforcement together. Preserve the 21 completed stories, existing plans, requirements, invariants, companions and order. No new story, packet, implementation, rollback or operational approval. Align the held deployment and joint review with 21 intents, seven grants and both 55-row starts. Carry the seventh Works observation forward after the original six.

- Decision: 2026-12-31. The owner of Works, Builds and CiCd approved [1B, 2B and 3B](#release-dependency) for the Works 6.1 campaign. Retain EventStore 8.1.0 at `9a7bdde3d0a35aca1f08101754628cdf54eaeacf`. Limit the exception to the five packages and one reviewed immutable Works product. This resolves the policy direction raised on December 26. Authorize replanning and offline engineering preparation only. Preserve full runtime qualification, all existing holds, plans, requirements and story order. Reuse 13.18 for this preparation. No new story or release selection.
- Decision: 2026-12-31. Retain the 13.18 block first recorded December 24 and the independent 13.13 hold recorded December 26. Update their reasons to reflect the settled scope. The three protected records and independent review remain outstanding.

## Caller work order

All rows bind INV-1–INV-4. The 21 completed offline stories remain done. They supply evidence to [13.1 · Development caller](tickets/story-authorize-a-development-ui-caller-across-works-restarts.md), whose plan and acceptance criteria remain unchanged. Review satisfies ordinary board dependencies only. The original caller, deployment and joint acceptance sequence still governs live work.

| Follow-up in build order | Repository | Requires | Covers |
| --- | --- | --- | --- |
| [13.4 · Verify protected Registry decisions in the operator service](tickets/story-verify-protected-registry-decisions-in-the-operator-service.md) | Platform | 13.1 | E13-REQ-01, E13-REQ-06 |
| [13.5 · Enroll and revoke the ordinary Registry subject](tickets/story-enroll-and-revoke-the-ordinary-registry-subject.md) | Platform | 13.4 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.6 · Connect the confidential host and gateway privately](tickets/story-connect-the-confidential-host-and-gateway-privately.md) | Platform | 13.5 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.7 · Recover abandoned Registry resources independently](tickets/story-recover-abandoned-registry-resources-independently.md) | Platform | 13.6 | E13-REQ-02, E13-REQ-06 |
| [13.8 · Prepare two isolated Development starts](tickets/story-prepare-two-isolated-development-starts.md) | Platform | 13.7 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.9 · Observe gateway effects and test archive ownership](tickets/story-observe-gateway-effects-and-test-archive-ownership.md) | EventStore | 13.1 | E13-REQ-01, E13-REQ-06 |
| [13.10 · Prove Works compatibility and supply caller cases](tickets/story-prove-works-compatibility-and-supply-caller-cases.md) | Works | 13.1 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.11 · Rehearse the released Registry binding offline](tickets/story-rehearse-the-released-registry-binding-offline.md) | Platform | 13.6, 13.9, 13.10 | E13-REQ-01, E13-REQ-06 |
| [13.12 · Exercise both caller starts without the race](tickets/story-exercise-both-caller-starts-without-the-race.md) | Platform | 13.8, 13.11 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.19 · Gate both Works release paths in Builds](tickets/story-gate-both-works-release-paths-in-builds.md) | Builds | 13.11 | E13-REQ-01, E13-REQ-06 |
| [13.20 · Stage the immutable Works product for package checks](tickets/story-stage-the-immutable-works-product-for-package-checks.md) | Works, Builds | 13.19 | E13-REQ-01, E13-REQ-06 |
| [13.21 · Verify the proposed Works delivery without dispatch](tickets/story-verify-the-proposed-works-delivery-without-dispatch.md) | CiCd, Works, Builds, Platform | 13.20 | E13-REQ-01, E13-REQ-06 |
| [13.22 · Recheck Works compatibility with audited inputs](tickets/story-recheck-works-compatibility-with-audited-inputs.md) | Works | 13.11 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.23 · Reconcile the two caller reports offline](tickets/story-reconcile-the-two-caller-reports-offline.md) | Platform | 13.12 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.24 · Enforce create-only Works releases with artifact reuse](tickets/story-enforce-create-only-works-releases-with-artifact-reuse.md) | Builds | 13.21 | E13-REQ-01, E13-REQ-06 |
| [13.25 · Align the five Works packages with verified dependencies](tickets/story-align-the-five-works-packages-with-verified-dependencies.md) | Works | 13.22, 13.24 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.26 · Render manual Works qualification on main with parity held](tickets/story-render-manual-works-qualification-on-main-with-parity-held.md) | CiCd | 13.21, 13.25 | E13-REQ-01, E13-REQ-06 |
| [13.27 · Prepare the three Works package policy records](tickets/story-prepare-the-three-works-package-policy-records.md) | Platform · unsigned requests | 13.24, 13.25, 13.26 | E13-REQ-01, E13-REQ-06 |
| [13.28 · Stop Works delivery and release even on controller fallback](tickets/story-stop-works-delivery-and-release-even-on-controller-fallback.md) | CiCd | 13.27 | E13-REQ-01, E13-REQ-06 |
| [13.29 · Verify the complete held Works delivery on the new baseline](tickets/story-verify-the-complete-held-works-delivery-on-the-new-baseline.md) | CiCd | 13.28 | E13-REQ-01, E13-REQ-06 |
| [13.30 · Reject stale Works package evidence before owner review](tickets/story-reject-stale-works-package-evidence-before-owner-review.md) | CiCd · advisory comparison | 13.29 | E13-REQ-01, E13-REQ-06 |
| [13.18 · Qualify Works package inputs independently of the race](tickets/story-qualify-works-package-inputs-independently-of-the-race.md) | Works, CiCd, Builds | 13.11, 13.27 + protected decisions | E13-REQ-01, E13-REQ-06 |
| [13.13 · Check Registry readiness and redact evidence automatically](tickets/story-check-registry-readiness-and-redact-evidence-automatically.md) | Platform | 13.12, 13.18, 13.21, 13.22, 13.23, 13.27 + explicit resolution | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.14 · Release the approved owner inputs in dependency order](tickets/story-release-the-approved-owner-inputs-in-dependency-order.md) | EventStore, Builds, Works and CiCd | 13.13 | E13-REQ-01, E13-REQ-06 |
| [13.15 · Align and qualify the exact Registry source selection](tickets/story-align-and-qualify-the-exact-registry-source-selection.md) | Platform | 13.14 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.16 · Qualify the isolated Development infrastructure](tickets/story-qualify-the-isolated-development-infrastructure.md) | Platform | 13.15 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.17 · Witness the protected two-start caller matrix](tickets/story-witness-the-protected-two-start-caller-matrix.md) | Platform | 13.16 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |

- **Offline results · 13.4–13.12, 13.19–13.30 (all `done`, 2026-12-26).** Preserve the [original inputs](#implementation-inputs), [final delivery comparison](review/13-26-final.md), [unsigned 13.27 packet](review/requests/proposal.json) (historical/obsolete across 9 bindings), and [13.30 advisory comparison](review/13-30-advisory-comparison.json) intact. Note `13.23`'s comparator helper sits in uncommitted worktree `../platform-registry-13-23` for future `13.13`, and `13.25`/`13.26` hardening items are logged in `deferred-work.md`.
- **Policy and readiness · 13.18 → 13.13.** Keep both holds. [Reassessment](#reassess-1318) distinguishes standard releases from pre-parity eligibility. No signing or reuse of the 13.27 packet.
- **Explicit authorization · 13.14–13.16.** Owner releases and final source qualification precede the separately authorized component rehearsal. Clear a ticket’s board hold only after checking its specific authorization. A status change grants no operational authority. No human caller, selected run realm or Works writer in this phase.
- **Protected live qualification · 13.17.** Require the [approval records](../../../../docs/implementation/story-13-1-approval-templates.md), complete [readiness checks](../../../../docs/implementation/story-13-1-readiness.md) and fresh human login on each start. The review owner checks both reports against the original matrix and confirms independent cleanup before considering completion. No automatic progression to 13.2, Step 5b or the race.

## Release dependency

**31 December 2026 · Approved campaign scope.** The owner adopted the following rules for offline preparation. The [December 25 design](../../../../docs/implementation/story-13-18-release-decision.md) and [unsigned request](../../../../docs/implementation/story-13-18-release-approval-request.md) remain historical inputs. No protected action is authorized.

| Decision | Required behavior |
| --- | --- |
| **1B · Works** | Qualify `Hexalith.Works.Contracts`, `Hexalith.Works.Server`, `Hexalith.Works.Projections`, `Hexalith.Works.Reactor` and `Hexalith.Works.Testing` together from one immutable product, independently of full runtime parity. Retain the product’s Platform test reference. Platform pins the product before Works selects its later coordinator. No other package or environment inherits this scope. |
| **2B · Builds** | `works-package-create-only/v1` permits consideration of creation only. Build once at the computed stable successor, verify and retain the exact packages and symbols, then use those same bytes for any separately authorized publication. Require the exact current main commit/tree, accepted delivery, ordinary successful push or manual `ci.yml` and a distinct successful `custom-package-inputs` check on the latest issued manual main attempt. Bind the report, provenance, immutable artifact and predecessor. Reject repacks, every draft resumption, direct completion and retries, including nightly requests and older targets. |
| **3B · CiCd** | Ordinary blocking push and PR CI stays automatic. Only manual `qualification.yml` on exact `refs/heads/main` can select `package-inputs` by default or explicitly. No nightly qualification. Full `platform-parity` remains disabled even on explicit dispatch while held. Preserve the future explicit job and all its prerequisites. Block unsafe delivery, central release dispatch and rollback independently. |

**Policy boundary.** Apply the narrow package exception only to this campaign and only under all three controls together. Preserve the [Works publication rule](../../../../../works/_bmad-output/implementation-artifacts/spec-reduce-works-ci-duration.md) for all other cases. 3B supersedes the [earlier nightly proposal](../../../../docs/works-host-parity.md#qualification-cadence-and-command-evidence) for this design. No release may rely on this planning record. Never run the race to clear the hold. Reject Works `v2.2.1`, the three-file proposal and placeholder tags.

**Runtime and production.** Require successful push CI and complete qualification on the exact current main commit before protected production. Preserve [canonical parity](../../../../docs/works-host-parity.md#canonical-local-and-ci-profiles), all R1–R11 and 44 proofs, both SDK callbacks, restart, Agents Full refusal and green LocalScaffold, the [later Works race](tickets/story-record-joint-acceptance-of-the-works-registry-candidate.md#downstream-contract-for-works-only) exactly once, four drained histories, the six ordered state records followed by `child-conflict-replayed`, same-run ledger/XML integrity and complete fleet rollback. Package evidence earns no parity, writer, candidate or production credit.

### Board reconciliation

As of 2026-12-31, all 21 offline stories (`13.4`–`13.12`, `13.19`–`13.30`) are accepted as `done`; `13.1` stays open in review pending live `13.17` proof; `13.18` stays blocked and `13.13`–`13.17`, `13.2`, `13.3` stay held.

| Story | Main board and evidence to reuse | Remaining work |
| --- | --- | --- |
| [13.18 · Eligibility](tickets/story-qualify-works-package-inputs-independently-of-the-race-result.md) | Blocked. Preserve the 919-case diagnostic and the obsolete 13.27 packet as negative controls. | Scope settled. Require [current owner records and independent review](#owner-decisions-for-readiness) before any separate readiness clearance. |
| [13.19–13.27 · Package eligibility prep](epic-qualify-the-works-registry-result.md) | `done` (2026-12-26). Historical offline evidence preserved untouched (`13.27` hashes pinned by `13.30`; `13.23` helper in `../platform-registry-13-23`; `13.25`/`13.26` hardening items in `deferred-work.md`). | No offline work open. |
| [13.28–13.30 · CiCd 3B follow-ups](review/13-30-advisory-comparison.json) | `done` (2026-12-26). Proved controller fallback stop, held delivery on `5e4a1974 / v6.24.0`, and staleness refusal of `13.27` (plus separate assessment of `2e9c56c8 / v6.24.1`). | Complete. No additional build authorized. |

The two missing receipts were copied byte-for-byte from [Platform 13.21](../../../../../platform-registry-13-21/_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-verify-the-proposed-works-delivery-without-dispatch-result.md) and [Platform 13.23](../../../../../platform-registry-13-23/_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-reconcile-the-two-caller-reports-offline-result.md). Use those originals for relative code links. Their implementation files remain in the isolated worktrees. Historical instructions about what comes next in any receipt are superseded by this board.

### Reassess 13.18

**31 December 2026 · Advisory only.** The [Works handoff](../../../../../works/_bmad-output/initiative-works/tickets/epic-authoritative-work-trees-and-child-recovery/epic-authoritative-work-trees-and-child-recovery.md#story-61-cross-repository-qualification) is recorded at local Works commit `19a60e306d523634d7a0afbbc7f769dfee03f4fd`. Use hosted revisions below for release and delivery claims. `qualifying=false`, `publication=withheld`, `allowedActions=[]`. No protected decisions received or sent. The [original result](tickets/story-qualify-works-package-inputs-independently-of-the-race-result.md) stands.

**What changed.** The [Builds standard release change](https://github.com/Hexalith/Hexalith.Builds/commit/f2b7186a7c9e95a74236320d12aa7ef2db4b38e5) in v6.24.3 and [CiCd hold removal](https://github.com/Hexalith/Hexalith.CiCd/commit/63365fc1bdcffc406981d520370208be1cd1eb7e) superseded the old operational stops for ordinary releases. They did not approve the [pre-parity design](#release-dependency). The [17 November decision](https://github.com/Hexalith/Hexalith.Works/blob/b3d9c02febfbdd2c90ac703cb79a919dcc6a46eb/_bmad-output/implementation-artifacts/spec-reduce-works-ci-duration.md#L22), [20 November FR-24](https://github.com/Hexalith/Hexalith.Works/blob/b3d9c02febfbdd2c90ac703cb79a919dcc6a46eb/_bmad-output/initiative-works/prd-works-2026-06-14/prd-works-2026-06-14.md#L437) and [Works release instructions](https://github.com/Hexalith/Hexalith.Works/blob/b3d9c02febfbdd2c90ac703cb79a919dcc6a46eb/README.md#L58) still require ordinary integration and full hosted parity on the exact candidate before publication.

**Disposition.** The owner subsequently selected all three controls for Works 6.1. The ordinary release path cannot enforce this exception. No qualifying stable Works set has been demonstrated for 8.1.0. Stop on any missing binding or proof. Keep full runtime qualification independent.

#### Verified producer evidence

The [December 31 qualification packet](/mnt/data/works61-es810-9a7bdde3/Qualification.md) and [seven-leg review](/mnt/data/works61-es810-9a7bdde3/Review.md) close **handoff step 1 only**. ZIP `works61-es810-9a7bdde3.zip` SHA-256 `f31452071b728dab25cf986732f153086ba8a1b52578f1772ed86db29379f373`. All 106 checksums, both offline audits (`audit.py`, `check-extra.py`) and all 11 XML inventories verified. No live suite was rerun for this review.

- [Stable 8.1.0](https://github.com/Hexalith/Hexalith.EventStore/releases/tag/v8.1.0), [release 52123890191, attempt 1](https://github.com/Hexalith/Hexalith.EventStore/actions/runs/52123890191) and artifact `17981629945` bind `9a7bdde3d0a35aca1f08101754628cdf54eaeacf`. Publication SHA-256 `caa62baf7159eae89050d30d4250d73f82edba59ba9a127d733681faa5377c26`. Fresh NuGet verification matched 14/14 repository signatures, nuspec identities, archive hashes and 129 payload files. The packet also verifies embedded producer IDs. CLI and generator have provenance coverage only.
- [Native CI](https://github.com/Hexalith/Hexalith.EventStore/actions/runs/52120616177) and [test donor](https://github.com/Hexalith/Hexalith.EventStore/actions/runs/52135241348) share src tree `7f287269841bc81f5a51b51ced072057a3ce1bf5`. Only five test files from `4b57d94809536f9158393936cd1400ddcf9e5d53` entered the expanded export. On source and published libraries separately, native G1 passed 3/3, expanded G1 4/4 including missing-parent recovery and protocol 125/125 including 28 receipt cases. Works comparison passed 70/70 on each binding. Additional package checks passed 9 unit, 3 atomic and 8 retry/epoch cases. Zero skips or failures.
- Both profiles agree on all seven effects. The evidence covers receipt-first replay, atomic persistence, floor refusal, three quarantines, current Creating on misses, all six tuple negatives and retryable 503 without terminal receipt. Preserve the exact absent-epoch exception only with a complete control index. Synthetic authority, fixture transitions and separate Works and Platform probes at `cb256c99` and `0765fc3d` leave real issuance, deployment, AD-26 component evidence and joint review open. Keep the selected producer despite [8.2.1](https://github.com/Hexalith/Hexalith.EventStore/releases/tag/v8.2.1).

#### Release and delivery checks

Read-only GitHub release, tag, branch and run checks on 31 December were matched to immutable Git objects. In disposable storage, `dotnet nuget verify --all` and publication inventory comparisons passed on 23 signed archives (14 EventStore, five Works and four Builds). Each comparison covered ID, version, repository commit, signed archive SHA-256 and every payload hash outside the signature envelope. All four original GitHub artifact ZIP digests and their 908 payload files also matched the publication inventories. These results establish provenance only.

| Binding | Finding for this decision |
| --- | --- |
| [Works 2.3.0](https://github.com/Hexalith/Hexalith.Works/releases/tag/v2.3.0) · `cb256c99c4d2cadc7c3fe92eca02196061f8ebb5` · tree `70aa6d317c445aae57c41eaaffc7507e3c74638e` | All five packages and 31 payload files matched. Every nuspec declares EventStore.Contracts 8.0.0. [Push CI](https://github.com/Hexalith/Hexalith.Works/actions/runs/52143044025) passed including parity. The [Works result](../../../../../works/_bmad-output/initiative-works/tickets/epic-authoritative-work-trees-and-child-recovery/tickets/story-one-parent-wins-the-child-result.md) binds coordinator `cb256c99`, Platform `c067b42d`, deployed Works `ca557c76`, Builds 6.25.0 and **Release EventStore 8.0.0** at `2ecaf16c`. Builds and delivery (C) passed for that binding. Preserve the race, restart, conflict, rollback and offline G5 at their recorded scopes. Platform (P), cross-owner protocol (E), hosted isolation (H) and Works (W) remain partial. |
| [Works publication](https://github.com/Hexalith/Hexalith.Works/actions/runs/52149830060) | Artifact `17992146383` came from the failed publish run. [Successful completion](https://github.com/Hexalith/Hexalith.Works/actions/runs/52154242917/job/161274210324) used `mode: complete` for draft `499855343`. The original artifact contains no `.snupkg` files. It supplies no 2B proof. Recompute the reachable predecessor at selection. The old simulated 2.3.0 successor is now a published version. |
| [Builds 6.25.2](https://github.com/Hexalith/Hexalith.Builds/actions/runs/52168780171) · `96db0e89c6733fbc920c36e3dd36e2fdbd9d2939` | Now published. EventStore 8.1.0, Memories 4.5.0, Works 2.2.1. Historical CiCd `335da555` → Works `5f81276e`. |
| [Builds 6.26.0](https://github.com/Hexalith/Hexalith.Builds/actions/runs/52175660139) · `1d72b6423af72badf922eec5fa673f1051e550dd` | Published with EventStore 8.1.0 and Works 2.3.0. Historical CiCd `829f8be5` → Works `fc76391b`. Relative to 6.25.2, recheck Memories 4.6.0, FrontComposer 6.6.2, McpCli 6.0.6, Tenants 8.3.0 and Parties 4.2.1. Neither catalog establishes Works eligibility or a safe rollback. |
| [CiCd release](https://github.com/Hexalith/Hexalith.CiCd/releases/tag/v2026.12.26.1) `73565bb9`, main `33d284fc`, [accepted delivery source](https://github.com/Hexalith/Hexalith.CiCd/tree/9e144d5b96d04326dcb5a4d96491163e774e59d5) `9e144d5b96d04326dcb5a4d96491163e774e59d5` · tree `442135785f2f1e8280d3d522d14e096a9932f6af` | `delivered/Hexalith.Works` matches all four rendered files at [Works main](https://github.com/Hexalith/Hexalith.Works/tree/b3d9c02febfbdd2c90ac703cb79a919dcc6a46eb) `b3d9c02febfbdd2c90ac703cb79a919dcc6a46eb` · tree `8f8c51b4071451af5bbdc30067dd964de005316c`. Config SHA-256 `81b12da834f63ef6e632f0af79f78575275a7bf82d902e78cb9eec28731f0dd1`. Six ordinary pins select [6.27.1](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v6.27.1) `2d3665a6`. Both this and [latest 6.27.2](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v6.27.2) `a075c396` select **8.2.0**. |
| Works and Platform consumers | Works main still pins EventStore source `9a7bdde3`, Platform test reference `c067b42d`, published tool 6.25.1 and 8.0.0 declarations. [CI 52952332518](https://github.com/Hexalith/Hexalith.Works/actions/runs/52952332518/job/163944834529) refused 8.0.0 against 8.2.0 with HXW0003. [Release 52972659524](https://github.com/Hexalith/Hexalith.Works/actions/runs/52972659524/job/164012190100) stopped on failed CI. Local Works `035f72c3` has different gitlinks. Exclude it from hosted findings. |
| [Platform main](https://github.com/Hexalith/Hexalith.Platform/actions/runs/52967188163/job/163994061230) `18108769` and local `047088d0` | Tuple CI refused EventStore source drift on main. Both pin Works `fc76391b`, CiCd `028108d4`, Builds `2d3665a6` and EventStore `23bcf15b`. [works_delivery](../../../../eng/verify_works_registry.py#L681) reproduced three gaps on each. Render and delivery match **each other** at 6.26.0 but disagree with the expected tuple (main 6.25.1, local 6.27.1). Works’ Builds and EventStore gitlinks both differ from Platform’s. The eight locks select 8.0.0 on main and 8.2.0 locally. |

The two Builds releases selecting 8.1.0 each had two signed tools and 374 payload files. Recompute the per-consumer bindings before adoption. SHA-256 values below are reference measurements, with no catalog selected.

| Builds | Catalog | Module CLI archive | Tooling DLL | CLI DLL |
| --- | --- | --- | --- | --- |
| [6.25.2](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v6.25.2) | `89bb601d8caf0815a4e657e6251faf0f4e3f2a6a31dc48ab3a1884f66c26717f` | `eb205edf8a2fd16e417352f1f069d049b49fea991991d51defd5e3f82c58d89a` | `e5c5e3595131c8c3ab1d93b1bf34ac5f7f801557f8f7e6a8c4a12b02959013dd` | `d507f0966254ee50471d0bd6116b8f333b1715e10a5c05441273cb60ea87a91a` |
| [6.26.0](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v6.26.0) | `aeef94c0b1e63fcc8333170b47d706c242ba99a01f1883de24cc1235a94c89cc` | `f7bcf71c457784914ecf1e9f22aac15e78fe96c85006405ebaf0d2d0d74b4a81` | `7909d2dc5e9ccf76db3698b01b6b3f12096db8d261e1c33005727fb8656e2982` | `7b971bff938e8190fcc45de59325c2f6e8a7529efca82e1e339c9362576d7d8f` |

#### Owner decisions for readiness

**All three campaign choices are approved. Protected authorization remains WITHHELD.** The owner confirmed all three roles in one planning decision on 31 December. The exact product, enforcing revision, proposed delivery and common protected selection are still unbound.

| Owner | Approved for this campaign | Still required for protected review |
| --- | --- | --- |
| Works · 1B | Qualify the [five packages](#release-dependency) together before parity on one reviewed immutable product using EventStore 8.1.0 | Bind the scope under FR-24 to that exact product and verified graph |
| Builds · 2B | Create only, verify once and reuse the original packages and symbols | Prove release enforcement and single-use custody for all ten archives |
| CiCd · 3B | Automatic ordinary CI, manual main package qualification only, parity disabled while held | Verify complete delivery, independent trigger restrictions and a safe rollback |

No package version, Git revision of the Works product, operator or release window is approved by implication. Record three separate authenticated role decisions on one fresh request. The [approval procedure](../../../../docs/implementation/story-13-1-approval-templates.md#minimum-human-actions) permits one person to act in each role they hold. Verify each role independently. Keep `qualifying=false`, `publication=withheld` and `allowedActions=[]` throughout preparation.

##### Works release owner · 1B

**Scope settled.** Carry the campaign exception into the protected Works record with its policy reference and the exact immutable inputs.

- For reuse, identify the compliant stable bytes, tag, producer and qualifying delivery.
- For new creation, bind commit/tree, all direct dependencies, retained Platform test reference, versions and predecessors, immutable action and verifier, test inventory, five consumers, operator, fleet rollback owner and old-reader exclusion.
- The [offline action](https://github.com/Hexalith/Hexalith.Works/blob/b3d9c02febfbdd2c90ac703cb79a919dcc6a46eb/.github/actions/package-inputs/action.yml) still uses a [99.0.1 fixture](https://github.com/Hexalith/Hexalith.Works/blob/b3d9c02febfbdd2c90ac703cb79a919dcc6a46eb/scripts/tests/works-package-inputs.json) on 7.6.0. Both current-source markers match `9a7bdde3` on Works main. Reconcile both props, source-debug manifest, published tool and effective catalog. Remeasure the 8.0.0 G5 probe, graphs, binaries and [deferred checks](../../deferred-work.md#L3830). Preserve HXW0003, audits, frozen controls and full runtime gates.

##### Builds release owner · 2B

**Enforce [create only](#release-dependency) before any delivery change.**

- The [hosted resolver](https://github.com/Hexalith/Hexalith.Builds/blob/a075c39633016a6fd249d6afef4a844c9b009f50/Github/lib/release_state.py#L444-L519) supplies no Works review. Create checks delivery and ordinary CI. Complete can select a marked ancestor without those checks. [Package preparation](https://github.com/Hexalith/Hexalith.Builds/blob/a075c39633016a6fd249d6afef4a844c9b009f50/Github/prepare/prepare_linux.py#L34-L35) remains offline.
- Supply enforcing revision/tree, release and pins, trusted issuers, immutable product export, switch owner, operator, rollback owner and stop/revocation procedure.
- Demonstrate separate latest-issued manual job and ordinary CI, one computed stable build, single-use custody of all ten original archives through publication, rechecks after waits, and refusal of competing drafts, replacement CI, completion, retries, repacks and partial publication. Otherwise withhold.

##### CiCd delivery owner · 3B

**Demonstrate the hold across every trigger, transition and rollback.**

- [Delivered CI](https://github.com/Hexalith/Hexalith.Works/blob/b3d9c02febfbdd2c90ac703cb79a919dcc6a46eb/.github/workflows/ci.yml) automatically selects parity after ordinary CI on PR, main push and dispatch, including delivery and coordinator changes. No manual package workflow or seventh preparation pin exists.
- Bind renderer/setup and delivery commits, trees and hashes, seven enforcing pins, isolated SDK guards (currently 11.0.101), controller and [bootstrap](https://github.com/Hexalith/Hexalith.CiCd/blob/33d284fc629d55a2d4e1b0f397afad559a03a40d/.github/workflows/deliver.yml#L220) `03d130f8`, environment, evidence route, operator and rollback owner.
- Prove ordinary blocking CI, manual main package selection only, explicit parity disabled and independent stops for fallback, in-flight work, partial delivery, direct and [nightly release](https://github.com/Hexalith/Hexalith.CiCd/blob/33d284fc629d55a2d4e1b0f397afad559a03a40d/docs/nightly.md), publication and unsafe rollback. Supply a separately tested safe rollback or withhold.
- Revalidate the [four scan fingerprints](https://github.com/Hexalith/Hexalith.CiCd/blob/33d284fc629d55a2d4e1b0f397afad559a03a40d/tools/scan_discovery.py#L349-L355) against the changed workflow, action, preparation and coordinator. [Callback uploads](https://github.com/Hexalith/Hexalith.Works/blob/b3d9c02febfbdd2c90ac703cb79a919dcc6a46eb/.github/actions/platform-parity/action.yml#L53) now include the missing glob. Still require physical same-run proof on both starts.

#### Offline engineering preparation

Use the [December 31 inputs](#release-and-delivery-checks) as comparison points. Reuse the 21 completed stories within their original limits. Work only on isolated exports under `run-with-temp` with local objects, inert readers and recording sinks. No dependency or effective policy change, active workflow edit, commit, push, delivery, release, dispatch, service, Registry write, parity, race or recovery XML.

| Order | Existing work to reuse | Required offline result |
| --- | --- | --- |
| 1 · Builds | 13.19, 13.20, 13.24 | Compare the ordinary resolver with the reviewed path. Demonstrate refusal without trusted evidence on Create, every draft target and publisher handoff. Preserve standard behavior outside the campaign. Exercise missing and superseded attempts, revocation after waits and archive substitution. |
| 2 · CiCd | 13.21, 13.26, 13.28–13.30 | Against the enforcing Builds proposal, repeat the complete seven-pin comparison, 25 trigger cases, 128 pin combinations and eight partial transitions. Verify fallback, nightly, direct dispatch and rollback cannot start held work. Retain ordinary blocking CI. |
| 3 · Works | 13.22, 13.25 | Reconcile the five-package manifest, dependency graph, consumer and G5 inventories against the selected producer. Preserve the Platform test reference and identify harness gaps before freeze. Compare catalog options without adopting one. |
| 4 · Platform | 13.23, 13.27, 13.30 | Recheck caller evidence. Assemble a fresh common selection only after immutable owner inputs exist. Refuse missing values and all historical requests. Keep protected review separate from offline evidence. |

**Offline baseline · 31 December.** In network-isolated exports, 24 tests passed with no skips. Platform `afa3e99b` passed nine worksheet checks, Builds `a075c396` ten staging tests, Works `b3d9c02f` two mocked caller tests and CiCd `33d284fc` three dispatch and identity tests. These check existing components only.

A six-case inert probe of Builds `release_state.resolve` supplied simulated Git history, delivery and CI responses. With no Works review, the enabled standard path selected Create with one delivery and one CI check. It selected Complete for both a current and an ancestor draft with zero such checks. An incomplete review object withheld all three. This reproduces the first enforcement gap. Require the protected route to refuse absent review independently of whether a caller supplies a review object. No artifact was issued or consumed.

#### Independent review and hold sequence

[13.30](review/13-30-advisory-comparison.json) invalidated nine bindings in 13.27. Preserve its five files and the [pinned worksheet](review/story-13-18-reassessment.md) unchanged. Never sign, patch or reuse their digests. The [release card](../../../../docs/implementation/story-13-18-release-approval-request.md#shared-decision-record) requires three unique authenticated `release` records with schema, role, principal and decision references, ID, policy and disposition, UTC validity, revocation, dependencies, conditions and allowed actions. Keep protected data outside the repository. No run or protected digest has been assigned here.

1. **Prepare** fresh records following the format of the [three exact records](tickets/story-prepare-the-three-works-package-policy-records.md) from the reviewed Builds, Works and CiCd outputs. Stop on any missing immutable revision, dependency, proof, operator or rollback owner. Keep the existing accepted delivery separate from the proposed one.
2. **Obtain decisions separately.** Check each [owner decision](#owner-decisions-for-readiness) against the same route. Require three independently authenticated, current decisions on one request digest, selection digest, reserved run, environment and policy scope. A chat reply, rehearsal, prepared card or review state grants nothing.
3. **Record the reviewer’s disposition against the existing [13.18 receipt](tickets/story-qualify-works-package-inputs-independently-of-the-race-result.md).** Preserve its original findings. Record UTC, reviewer and protected references, request and selection digests, evidence for 13.19–13.30, each role’s disposition, remaining conditions and responsible owner. Check the original producer, delivery, authority and separation criteria. Challenge a changed binding and a missing decision. Any refusal, conflict, expiration, revocation, supersession, unsafe trigger or proof gap keeps 13.18 blocked. Return the gap to its owning story. Recheck affected work after changes.
4. **Only a positive, explicit policy resolution** permits a separate board update for 13.18. No automatic progression. This review does not require the future hosted attempt, accepted successor delivery or later coordinator. [13.14 · Owner releases](tickets/story-release-the-approved-owner-inputs-in-dependency-order.md) still requires fresh authorization per action, actual accepted delivery and current exact-source evidence at the applicable step. Release policy decisions cannot replace [13.3 · Joint acceptance](tickets/story-record-joint-acceptance-of-the-works-registry-candidate.md) by Works, Platform and EventStore.

**Readiness remains a separate hold.** Confirm 13.12 simulated starts, 13.21 delivery, 13.22 compatibility and 13.23 caller findings, including five incomplete controls per start. Require fresh records satisfying 13.27 and repeat the 13.28–13.30 refusal checks on the proposed selection. The reviewer must reject a missing decision, a changed binding and a substitution of all three obsolete records. Only a separate clearance permits offline 13.13 work.

**Downstream only.** Preserve all [Works findings and deferrals](../../../../../works/_bmad-output/initiative-works/tickets/epic-authoritative-work-trees-and-child-recovery/tickets/story-one-parent-wins-the-child-result.md#findings-and-remaining-work), F1–F14. Keep 6.1 in progress at 37/40, then 6.2 and 6.3 held in order. Complete Works harness changes before freeze. Bind Works product → Platform pinning that product → later Works coordinator pinning Platform. Recheck C, official package locks, gateway fixture, zero delivery gaps and hosted tuple CI. Require independent hosted cleanup through cancellation, synchronized G5 and actual incompatible-reader exclusion before any Registry write including Platform trials. Repeat G5 and exclusion on final inputs before Works writes. Keep automatic writes closed.

Require 13.16 component and 13.17 two-start proof, separate 13.1 completion and explicit 13.2 clearance. Preserve deployment refusal until official signed remote A1–C3 pass without a race. Only after 13.3 GO and separate authority may Works attempt the synchronized race and remaining profiles, then independent high-depth review. No competing writer, Registry UI, standalone access, production, cutover or recovery credit.

## Source inventory

The 20 December inspection found clean checkouts. For the later rehearsal inputs see [Offline follow-up inputs](#offline-follow-up-inputs). The [eight current guard hashes and Builds comparison](../../../../docs/implementation/story-13-1-readiness.md#1-reproduce-the-engineering-inputs-offline) passed. This table records engineering inputs only. Recompute the final candidate after changes and preserve each delta.

| Repository | Inspected commit | Tree | Gap |
| --- | --- | --- | --- |
| Platform | `7fe0cff7f52e380155f42d9963fa791aa998ffc6` | `1e9c3c1dd20c1be52e14402d367f8c62e1a759f9` | Documentation after `963bdfda`. Still pins historical Works and EventStore |
| Works | `a1c880c9e57913fe6792e041f0d6c36a9072453e` | `fbb81b8ed844a32e820444ce5c52567b2ba416dd` | Has public shape checks and harness refusal. SDK 7.4.0 and coordinator link unchanged |
| EventStore | `4d5a30f2fbb3546f0629cd249819ef69f6e2dcf0` | `9cbf3756c92fe465c58d7aa194d0b64cf9a3b1a0` | Has restricted Gateway and versioned ownership. Provider behavior and stable adoption pending |

Platform and Works point to Builds `13b0e048`. EventStore's producer uses `7f20f3d4`. Verify producer provenance separately from the consumer catalog. Check the delivered Works configuration against the selected CiCd rendering. The historical Works test link is distinct from the deployed product. Resolve a later coordinator only after Platform pins that product.

## Verification conventions

Use the repository named in each ticket. Preserve the shared indexes and detached owner checkouts. Create durable successor branches before owner changes. Never initialize nested submodules. For offline verification use `run-with-temp bash -eu` with the ticket block as input inside a job that first creates clean direct-only copies beneath `$TMPDIR` and enters the named copy. Export `WORKS_ROOT` and `EVENTSTORE_ROOT` to the isolated copies of `../works-registry-13-1` and `../eventstore-registry-13-1`, and `HexalithBuildsRoot` to the matching pinned Builds export for each build. Use cached dependencies or an isolated offline feed and keep all disposable outputs under the wrapper. Save useful sanitized reports in a fresh external `$EVIDENCE` directory. Wait for child work before exit.

Use .NET 11.0.100, Aspire CLI 17.0.0 and the catalog-qualified Dapr toolchain. Require actual test discovery, expected inventory, zero skips and no silent source substitution. Update applicable closed test and project inventories. Keep infrastructure providers outside composition. Reuse the existing host, issuer and Dapr bindings. Any new command in a ticket is an implementation target until its tests pass. No local check constitutes CI qualification. Operational commands require the protected host, independent cleanup and authorization specified in their ticket.

## Offline follow-up inputs

For 13.19–13.23 use the [13.11 input reconciliation](tickets/story-rehearse-the-released-registry-binding-offline-result.md#scope-and-input-reconciliation), [13.12 scope](tickets/story-exercise-both-caller-starts-without-the-race-result.md#scope) and [13.18 worktree inventory](tickets/story-qualify-works-package-inputs-independently-of-the-race-result.md#decision-for-readiness) instead of the earlier detached inputs above. Record baseline and exact overlay digests separately. Preserve the existing review variants and owner worktrees. Use isolated successors for changes. Preserve source deltas and sanitized results outside scratch. Keep local edits unstaged and uncommitted. Reproduce the frozen `dd9e4181` Git fixture only in a disposable copy under the wrapper’s private `$TMPDIR`. Its object is absent from the shared Works checkout. G5 needs a full clean copy, so verify the reconstructed tree and materialize it without sparse checkout. Refuse missing or mismatched inputs. Do not update shipping pins, active workflows, generated deliveries or owner policy. No remote access, services, listeners, operational credentials, pushes, publication, live runs, parity, race or recovery XML. These restrictions apply to all five builds.

## Implementation inputs

**Local observations on 25 December. No pins approved.** Recheck full revisions, trees, direct references and file digests before use. Preserve shared indexes, review worktrees and the frozen products. Use isolated successors. Do not copy historical fixes over newer code. Stop on unexplained drift.

- **Builds.** The former `../builds-registry-13-20-final` path is absent. Its commit `900963445036af34106540601c891476c7ebdf22` is available in `../builds`. All [12 canonical files](tickets/story-stage-the-immutable-works-product-for-package-checks-result.md#isolated-inputs), including the nine resolver files, match local Builds `456508ed108cca32a0ddbae7db6504897e6b1447`, tree `2d33238010dd68000bf467825a7334ef816eb40f`. Use that integrated base for 13.24. Keep its own SDK manifest distinct from the 11.0.100 frozen product and parity SDK. The released v6.23.4 pin lacks these changes.
- **Works.** Use the seven reviewed files at `../works-registry-13-20-final` `81e8a80a98950ba149b5727ac7398f22a4984902`. Reconcile `../works-registry-13-22` with the G5 port in `../works` `fb4afb77` and the separate local tracking revision `85ab423a`. Both point to EventStore `7642e92e54ded6f5337a0ab8f86929b34c1ce515` (local `v7.6.0`), yet both props and `tools/source-debug-dependencies.json` still name 7.5.1. Builds v6.23.4 already declares 7.6.0 and YamlDotNet 18.1.2. Verify actual dependencies and archives before selecting anything.
- **Delivery.** Platform `60cfc464` pins Works `fdc43f6e`. The later local Works `85ab423a` configuration, CI, release and Dependabot blobs match CiCd `9c83133d` with Builds v6.23.4 and automatic parity. Recheck that newer snapshot alongside the frozen 13.21 cases. Use the [13.21 Platform and CiCd inventories](tickets/story-verify-the-proposed-works-delivery-without-dispatch-result.md#independent-controls) from `../platform-registry-13-21` and `../cicd-registry-13-21`. The 13.20 receipt digest observed in 13.21 differs from the current receipt. The source inventories match. Verify code by file digest.
- **Caller.** For readiness take the comparator, fixture and tests from `../platform-registry-13-23` only after matching the [source manifest](tickets/story-reconcile-the-two-caller-reports-offline-result.md#reproduction). Never substitute the joined catalog for the standalone simulation.

For the **historical controls**, the 13.21 adapter expects uncommitted changes on the original bases. In private copies under `$TMPDIR`, apply the [13.20 patches](tickets/story-stage-the-immutable-works-product-for-package-checks-result.md#isolated-inputs) to Works `f52027da` and Builds `27a6f6b1`, and the [13.21 CiCd patch](tickets/story-verify-the-proposed-works-delivery-without-dispatch-result.md#independent-controls) to `22d62df6`. Preserve the adapter’s expected directory names and pin checks. Its export preflight passed on these three copies. Bind successor tests to new exact inventories separately. Never pass a committed successor off as a frozen base.

For 13.24–13.27 apply the [verification conventions](#verification-conventions) with these inputs. Use `run-with-temp`, direct-only local sources, offline caches and inert decisions, transports and sinks. Preserve useful sanitized evidence outside scratch. Show exact source deltas and refusals. Keep edits unstaged and uncommitted. No new framework, production trust, remote access, services, listeners, shipping pin or active workflow changes, pushes, PRs, delivery, publication, dispatch, live work, parity, race or recovery XML. All offline findings remain `qualifying=false` and `publication=withheld`.

## CiCd offline follow-ups

**25 December 2026 · Planning and verification criteria only.** Use these exact local Git objects for the new comparison. Keep the [13.26 historical fixture](review/13-26-final.md) and [13.27 proposed selection](review/requests/proposal.json) intact. Neither a cached ref nor a scratch tree establishes hosted acceptance.

| Input | Commit | Tree |
| --- | --- | --- |
| Works delivery | `5e4a19748d4769f7cae10955adf38a780908adf3` | `a15c6bbe1cd65b8044121c3387e952a7b2136af3` |
| CiCd delivery source | `70f79dd2e33f88eff201333cef294a8257030549` | `2eeec65e8d75e71b48a824cdd3c880d7ecc4e80f` |
| Builds v6.24.0 | `6c46e86d4660713d3091757a8eeaebfdf6d234c4` | `d23e68b3d8279c7656c3dc904edf8c747aa06401` |

- **Delivery.** Works changed its configuration, CI, release caller and Builds gitlink from `e509ba06`. It retains the Platform test reference and separate published Builds tool v6.23.2. Automatic parity remains. Six positions select v6.24.0. Package preparation is absent. The [pinned bootstrap](../../../../../cicd/.github/workflows/deliver.yml#L220) at `03d130f82366dec8ed70a21a14177ae55ea09ca1` predates the stop. Treat this delivery as an unsafe rollback target.
- **Comparison.** Start from the [final 15-file CiCd inventory](review/13-26-final.md#exact-evidence-and-commands), reviewed source tree `175bc427ac0671684f541d44f88b4e095add0593`. Preserve the later runtime, coordinator and Platform candidate checks. Apply only verified deltas in private copies. Compare shared CI, both preparations, configuration, perimeter and product gitlink, reusable release and publish action. A detached v6.24.0 render fills all seven positions. Its five-file tree is `aea43132a1c74b133933e6288f05e30fad422b73` and its bundle with perimeter is `fb601746034d0e473cc7e1acae3cc0aba5482f5f`. Both remain nonqualifying.
- **Enforcement.** The tag fails four competing-draft cases and one replacement-CI case. The fixes at `53a5c9881adb6958b38c109dd7ff45f95f248aab` are outside the tag. Keep the observed tag and later source distinct. Require evidence of enforcement, trusted check identities and protected single-use transfer before considering any transition. Keep the nightly aggregate failed for held Works pending owner policy.
- **Owner review.** Preserve the [recorded decisions](.memlog.md). Works must identify an applicable five-package policy before parity. Builds 2B remains conditional on that scope. CiCd must bind immutable renderer and delivery revisions and trees, the protected controller and bootstrap, seven enforcing pins, environment, evidence route, operator and rollback owner. Require a separately verified safe rollback target. Recompute the common scope for all three owners after any binding changes. The [13.18 worksheet](review/story-13-18-reassessment.md) remains unsigned.

Apply the [verification conventions](#verification-conventions) to these inputs. Use only direct local objects, offline caches and inert observations in disposable copies under `run-with-temp`. Keep sanitized evidence outside scratch. Stop on missing or conflicting inputs. No remote access, active workflow or shipping pin edits, delivery, deployment, release, publication, workflow dispatch, live tests, parity, writer, race or recovery XML. Keep `qualifying=false`, `publication=withheld` and `allowedActions=[]`.

## Next development prompt

**Offline preparation only.** Use the [Builds refusal cases](#offline-engineering-preparation) to assess proposed enforcement. Keep the 13.27 packet sealed. No active implementation or release work is authorized. Keep 13.1 open in review, 13.18 blocked, 13.13–13.17, 13.2 and 13.3 held, and Step 5b **NO-GO**.
