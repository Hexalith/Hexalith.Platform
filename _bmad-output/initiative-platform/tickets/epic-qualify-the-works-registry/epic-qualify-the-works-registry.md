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
---

# Qualify the Works Registry

## Description

The 19 December review stopped before launch. The Development realm lacks an eligible UI caller. The Registry verifier runs diagnostics and refuses deployment. The host verifier goes straight from preflight and input checks to the Works race.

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

## First build prompt

```text
bmad-build 13.1 — Authorize a Development UI caller across Works restarts in Hexalith.Platform. Read Epic 13, Story 13.1 and ../works/.artifacts/platform-61-step5b-review-20261219T204523Z-C4f8/final/RESULTS.md. Verify the reviewed bundle and work on an isolated successor of Platform 5943841526f68eb754888c7069035d765b874da7. Preserve shared work and use run-with-temp for disposable jobs.

Implement only the default-off confidential UI caller, least-privilege grants, secure renewal across both starts, operator instructions and tests. Preserve every authentication, authorization and deployment guard. Stop before real provisioning or live access without explicit Identity and realm-operator approval. Report any custody or permission gap, test results and outstanding approvals. No hosted dispatch, race, competing writers or cutover. Keep Works 6.1 in progress and 6.2 on hold.
```
