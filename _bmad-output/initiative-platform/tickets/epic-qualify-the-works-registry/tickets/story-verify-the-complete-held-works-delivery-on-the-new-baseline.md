---
id: 29
type: story
title: "Verify the complete held Works delivery on the new baseline"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/13-26-final.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/requests/cicd-release-request.json, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/story-13-18-reassessment.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/requests/proposal.json, docs/implementation/story-13-18-release-approval-request.md, docs/works-host-parity.md]
after: [28]
refined: true
hitl: false
risk: high
---

# Verify the complete held Works delivery on the new baseline

## Description

CiCd binds the controller checks to a scratch render against Works 5e4a1974 and Builds v6.24.0, keeping the old comparison separate. The handoff review receives the full file and pin inventory and the tested trigger matrix.

## Requirements

- **E13-REQ-01 — CI** WHEN a pull request targets main or a push reaches main, CiCd shall preserve automatic blocking ordinary CI.
- **E13-REQ-01 — Selection** WHEN an exact manual main dispatch resolves to the default or explicit `package-inputs` choice, qualification shall select only `custom-package-inputs`.
- **E13-REQ-06 — Preflight** IF the event, ref, raw inputs or effective inputs fail the approved comparison, THEN CiCd shall refuse qualification before preparation.
- **E13-REQ-06 — Parity** WHILE parity is held, CiCd shall prevent every trigger from starting the parity job.
- **E13-REQ-06 — Release** WHILE delivery is held, the rendered caller shall prevent direct release and publication.
- **E13-REQ-06 — Transition** IF any required pin lacks verified enforcement, THEN CiCd shall reject the delivery.
- **E13-REQ-06 — Preservation** IF any prerequisite of the future explicit parity job is missing, THEN the comparison shall reject the render.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Use [13.28 · Controller stops](story-stop-works-delivery-and-release-even-on-controller-fallback.md) and the [CiCd offline inputs and limits](../epic-qualify-the-works-registry.md#cicd-offline-follow-ups). Render to scratch only. Keep the historical comparison independently reproducible. Never execute the rendered workloads.

## Verification

| Offline case | Required observation |
| --- | --- |
| Compare the delivered snapshot, legacy three-file move and complete render | Match four Works files to the recorded delivery and verify its perimeter. The proposal changes configuration, ordinary CI, qualification and release only. Verify deterministic generation, workflow lint, all 13 module interfaces and unchanged unrelated outputs. |
| PR, push, delivery-only, coordinator-only and manual ordinary CI | Preserve blocking jobs, permissions and failure propagation without path exemptions. No implicit qualification. |
| Replay the 25 trigger cases against the new preflight | Only `workflow_dispatch` on exact `refs/heads/main` with the resolved default or explicit package choice selects the package job. Reject aliases, schedule, wrong refs, missing effective choice, extra or conflicting inputs and explicit parity. The workflow default and preflight grant no permissions. Both qualification jobs have read-only contents access. The package job inherits no secrets and needs no registry access, Aspire or Dapr. |
| Disable one of the parity SDK checks or change the coordinator | Refuse. Preserve isolated SDK 11.0.100, checkout and scratch checks, `DOTNET_ROOT_X64`, 180 minutes, Aspire, Dapr, the action and command. Keep the future requirement for explicit parameters and separate successful ordinary CI. |
| Exercise all 128 combinations of v6.23.4 and v6.24.0 at the seven positions | Reject 126 mixed states and both uniform states. Verify the referenced source and behavior. Matching labels or the presence of a release helper cannot establish enforcement. Retain the unissued-tag refusal. |
| Replay all eight subsets of the old three-file move and challenge the complete caller | Reject every subset, including the complete three-file move. The proposed release gate must fail closed even if upstream outputs suggest publication. Preserve the independent controller stops. |

Give [13.30 · Evidence review](story-reject-stale-works-package-evidence-before-owner-review.md) the separate baseline and scratch trees, file and action digests, exact pin inventory, controller checks and case results. Identify absent actions explicitly. A skipped job or workflow-level success supplies no package evidence.

## References

- Parent — [Epic 13 release dependency](../epic-qualify-the-works-registry.md#release-dependency)
- Evidence — [13.26 integrated comparison](../review/13-26-final.md) and [13.27 proposal](../review/requests/proposal.json)
- Contract — [Canonical parity](../../../../../docs/works-host-parity.md#canonical-local-and-ci-profiles) and [CiCd scope](../review/requests/cicd-release-request.json)

## Notes

High risk. The historical comparison fixes an earlier product and catalog. Also present the new inputs to the frozen comparison and verify that it still refuses drift.
