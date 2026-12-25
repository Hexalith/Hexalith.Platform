---
id: 30
type: story
title: "Reject stale Works package evidence before owner review"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/13-26-final.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/requests/cicd-release-request.json, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/story-13-18-reassessment.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/requests/proposal.json, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/requests/gaps.json, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/13-25-final.md, docs/implementation/story-13-18-release-approval-request.md, docs/works-host-parity.md]
after: [29]
refined: true
hitl: false
risk: high
---

# Reject stale Works package evidence before owner review

## Description

CiCd joins the new render to the actual preparation and release interfaces with inert records. Platform receives an unsigned advisory delivery comparison and missing bindings against 13.27 for the existing blocked 13.18 review.

## Requirements

- **E13-REQ-01 — Selection** WHEN preparing the comparison, CiCd shall identify the observed delivery separately from the proposed render.
- **E13-REQ-01 — Handoff** WHEN the comparison finishes, CiCd shall supply Platform with an unsigned list of missing bindings by owner.
- **E13-REQ-06 — Preparation** IF the selected action or preparation path cannot stage the exact product independently, THEN CiCd shall refuse the package handoff.
- **E13-REQ-06 — Currency** IF the trusted source, delivery, check or latest issued attempt differs from the selection, THEN CiCd shall reject the evidence.
- **E13-REQ-06 — Custody** IF the original archives cannot be accounted for through one authorized use in the fixture, THEN CiCd shall refuse the handoff.
- **E13-REQ-06 — Replay** IF any common binding changes, THEN the comparison shall invalidate the prior worksheet set for that selection.
- **E13-REQ-06 — Separation** WHEN reviewing package evidence, CiCd shall withhold all runtime and production credit.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Use [13.29 · Complete delivery](story-verify-the-complete-held-works-delivery-on-the-new-baseline.md) under the [CiCd offline inputs and limits](../epic-qualify-the-works-registry.md#cicd-offline-follow-ups). Inspect the selected Works and Builds interfaces as inputs. Use only inert records and recording sinks. No owner implementation changes, new protected records or edits to the historical worksheets.

## Verification

| Offline case | Required observation |
| --- | --- |
| Follow the actual generated preparation and release calls against the recorded sources | Report the missing Works package action, verifier and inputs. Identify the offline-only Builds preparation, absent trusted reader and missing protected transfer between jobs. Refuse v6.24.0 without injecting a substitute implementation or prefilled product export. |
| Ordinary CI alone, skipped package job, mismatched source or later pending, failed, withdrawn or cancelled attempt | Refuse. Check the exact current main commit and tree, delivery, trusted issuance order, ordinary successful push or manual CI, and a distinct successful manual package job on the latest issued attempt. |
| Replay one inert create handoff, then replace an archive or consume it again | Compare the original ZIP, report, provenance, predecessor and all five package and five symbol hashes through one recording consumer. Reject substitution, repack, competing drafts, draft completion, retry and second consumption. Keep historical recording results separate from the current refusal. |
| Change one binding, then replay all three internally consistent obsolete worksheets | Refuse both. Report the changed input, responsible owner and missing protected evidence. Keep the existing proposal, digests and protected fields untouched. |
| Present package-only success as runtime or production evidence | Refuse. Preserve exact-current-main push CI and complete qualification for production. Record the missing same-run callback files as Works-owned future work. No parity execution. |

Give the [13.18 reviewer](../review/story-13-18-reassessment.md) the advisory comparison with `qualifying=false`, `publication=withheld` and `allowedActions=[]`. A reproducible refusal with all gaps identified completes this offline story. It leaves the three protected decisions WITHHELD and cannot clear readiness.

## References

- Parent — [Epic 13 reassessment](../epic-qualify-the-works-registry.md#reassess-1318)
- Evidence — [13.25 original archives](../review/13-25-final.md#joined-consumption-on-the-selected-attempt) and [13.26 delivery](../review/13-26-final.md)
- Scope — [13.27 proposal](../review/requests/proposal.json), [owner gaps](../review/requests/gaps.json) and [shared decision record](../../../../../docs/implementation/story-13-18-release-approval-request.md#shared-decision-record)

## Notes

High risk. An obsolete set can agree internally. Also switch the accepted delivery between preparation and consumption in the fixture and require refusal before the recording sink receives bytes.
- 13.29 offline evidence sealed at /home/administrator/.local/state/registry-13-29-replay.s7qVs2Zm/evidence.sha256 (c73c9a66...); CiCd fix/registry-13-29-offline bd22b636; baseline 70f79dd2/5e4a1974/v6.24.0 held (5-file tree aea43132, bundle fb601746), newer 2e9c56c8/v6.24.1 separately assessed without replacing baseline; all holds preserved.
