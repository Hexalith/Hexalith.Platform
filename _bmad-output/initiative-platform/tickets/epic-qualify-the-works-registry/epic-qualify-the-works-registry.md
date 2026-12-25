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

**Next offline build · [13.20 — Stage the immutable Works product](tickets/story-stage-the-immutable-works-product-for-package-checks.md).** The [package binding](tickets/story-rehearse-the-released-registry-binding-offline-result.md) and [two simulated starts](tickets/story-exercise-both-caller-starts-without-the-race-result.md) are in review. The [13.18 decision](../../../../docs/implementation/story-13-18-release-decision.md) withholds release and delivery. The [owner request](../../../../docs/implementation/story-13-18-release-approval-request.md) is unsigned and unsent. Follow the [caller work order](#caller-work-order) and [development prompt](#next-development-prompt).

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

## Caller work order

All rows bind INV-1–INV-4. The completed offline builds remain in review. They supply evidence to [13.1 · Development caller](tickets/story-authorize-a-development-ui-caller-across-works-restarts.md), whose plan and acceptance criteria remain unchanged. Review satisfies ordinary board dependencies only. The original caller, deployment and joint acceptance sequence still governs live work.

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
| [13.18 · Qualify Works package inputs independently of the race](tickets/story-qualify-works-package-inputs-independently-of-the-race.md) | Works, CiCd, Builds | 13.11 | E13-REQ-01, E13-REQ-06 |
| [13.12 · Exercise both caller starts without the race](tickets/story-exercise-both-caller-starts-without-the-race.md) | Platform | 13.8, 13.11 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.19 · Gate both Works release paths in Builds](tickets/story-gate-both-works-release-paths-in-builds.md) | Builds | 13.11 | E13-REQ-01, E13-REQ-06 |
| [13.20 · Stage the immutable Works product for package checks](tickets/story-stage-the-immutable-works-product-for-package-checks.md) | Works, Builds | 13.19 | E13-REQ-01, E13-REQ-06 |
| [13.21 · Verify the proposed Works delivery without dispatch](tickets/story-verify-the-proposed-works-delivery-without-dispatch.md) | CiCd, Works, Builds, Platform | 13.20 | E13-REQ-01, E13-REQ-06 |
| [13.22 · Recheck Works compatibility with audited inputs](tickets/story-recheck-works-compatibility-with-audited-inputs.md) | Works | 13.11 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.23 · Reconcile the two caller reports offline](tickets/story-reconcile-the-two-caller-reports-offline.md) | Platform | 13.12 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.13 · Check Registry readiness and redact evidence automatically](tickets/story-check-registry-readiness-and-redact-evidence-automatically.md) | Platform | 13.12, 13.18, 13.21, 13.22, 13.23 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.14 · Release the approved owner inputs in dependency order](tickets/story-release-the-approved-owner-inputs-in-dependency-order.md) | EventStore, Builds, Works and CiCd | 13.13 | E13-REQ-01, E13-REQ-06 |
| [13.15 · Align and qualify the exact Registry source selection](tickets/story-align-and-qualify-the-exact-registry-source-selection.md) | Platform | 13.14 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.16 · Qualify the isolated Development infrastructure](tickets/story-qualify-the-isolated-development-infrastructure.md) | Platform | 13.15 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |
| [13.17 · Witness the protected two-start caller matrix](tickets/story-witness-the-protected-two-start-caller-matrix.md) | Platform | 13.16 | E13-REQ-01, E13-REQ-02, E13-REQ-06 |

- **Offline engineering · 13.19 → 13.20 → 13.21.** For one contributor, follow table order from 13.19. In parallel, 13.22 can check the dependency audit and 13.23 can check the caller reports. Use separate copies. The [13.18 findings](tickets/story-qualify-works-package-inputs-independently-of-the-race-result.md) are available as input. None of these builds changes the blocked receipt or authorizes operations.
- **Readiness · 13.13 waits.** Integrate the delivery comparison, audit and two-start findings only after the [release dependency](#release-dependency) is resolved. A fixture result never releases a hold.
- **Explicit authorization · 13.14–13.16.** Owner releases and final source qualification precede the separately authorized component rehearsal. Clear a ticket’s board hold only after checking its specific authorization. A status change grants no operational authority. No human caller, selected run realm or Works writer in this phase.
- **Protected live qualification · 13.17.** Require the [approval records](../../../../docs/implementation/story-13-1-approval-templates.md), complete [readiness checks](../../../../docs/implementation/story-13-1-readiness.md) and fresh human login on each start. The review owner checks both reports against the original matrix and confirms independent cleanup before considering completion. No automatic progression to 13.2, Step 5b or the race.

## Release dependency

**Contributor approval · 25 December 2026.** The contributor replied “I approve” to the [13.18 Platform decision](../../../../docs/implementation/story-13-18-release-decision.md) (SHA-256 `c652987cafe51895a8ad12d6c1f6841dc526d92de98d07bd30db784181df35cd`). This approves the offline design for the five Works packages, the Builds create-only check and manual CiCd qualification on main. Check EventStore 7.6.0 first for reuse. The three protected owner decisions remain outstanding.

**[13.18 stays blocked](tickets/story-qualify-works-package-inputs-independently-of-the-race-result.md).** Withhold release and delivery. Reject Works `v2.2.1` and the three-file delivery proposal. All 53 checks on the 13.19 Builds changes passed locally. The pinned release path still lacks enforcement and independent product staging. Works CI still selects the held race even for delivery and coordinator changes.

1. Use the [Works, Builds and CiCd decision request](../../../../docs/implementation/story-13-18-release-approval-request.md) to review reuse first. Without a verified stable alternative, require three applicable, independently authenticated decisions on one product, scope, dependency graph, eligible checks and delivery. A requirement for full parity before those packages can be released keeps this route closed. Do not waive it.
2. Return the offline resolver, staging and renderer results from 13.19–13.21 to the reviewer of 13.18. Check the real resolver on both paths before any delivery change. Check staging without prefilled adapter values. Inspect every trigger and the actual release and publish pins. Require a reviewed, compliant route before explicitly re-evaluating the blocked receipt. These checks cannot self-approve a policy or prove hosted operation.
3. For 13.13 require the owner disposition, evidence above and the independent 13.22 and 13.23 findings. Separate readiness to request an action from evidence produced by that action. Actual release, delivery, CI, component runs and human use each retain their own authorization. Never feed an offline report into a live decision as a pass.
4. Preserve [canonical parity](../../../../docs/works-host-parity.md#canonical-local-and-ci-profiles) and the [later Works race](tickets/story-record-joint-acceptance-of-the-works-registry-candidate.md#downstream-contract-for-works-only). Require all 44 proofs across R1–R11, callbacks, restart, exactly one passing race, same-run evidence and complete-fleet rollback in their original gate. No race as a prerequisite to approve Step 5b. The release owners cannot supply the later joint acceptance by Works, Platform and EventStore.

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

## Next development prompt

```text
$bmad-agent-dev 13.20 — Stage the immutable Works product for package checks. Work from Platform on this story only, high review, no commits. Read the Epic 13 release dependency, the 13.11, 13.18 and 13.19 results and docs/implementation/story-13-18-release-decision.md. Preserve the existing Works and Builds worktrees. Use isolated successors and the frozen 13.18 fixture with the 13.19 resolver changes. Prove preparation stages the product independently of the coordinator without prefilled adapter values. Keep all release authority withheld. Use run-with-temp and only the offline tests in the story. No remote access, active workflow or delivery changes, publication, pushes, dispatch, listeners, live runs, parity, race or recovery XML. Report exact inputs, tests, refusals and remaining gates. Leave 13.18 blocked, 13.13 waiting, 13.1 open, 13.2 held and Step 5b NO-GO. Stop after 13.20.
```
