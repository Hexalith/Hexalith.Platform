---
id: 28
type: story
title: "Stop Works delivery and release even on controller fallback"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/13-26-final.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/requests/cicd-release-request.json, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/story-13-18-reassessment.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/requests/proposal.json, docs/implementation/story-13-18-release-approval-request.md, docs/works-host-parity.md]
after: [27]
refined: true
hitl: false
risk: high
---

# Stop Works delivery and release even on controller fallback

## Description

CiCd uses the unsigned 13.27 packet to replay the 13.26 stops on delivery 70f79dd2 and its pinned bootstrap in isolation. The renderer review receives the controller, bootstrap and rollback checks, including independent central nightly refusal.

## Requirements

- **E13-REQ-01 — Isolation** WHEN the controller evaluates a held Works target, CiCd shall preserve independent eligibility checks for other targets.
- **E13-REQ-06 — Bootstrap** WHILE Works is held, the bootstrap shall deny the Works slot before token issuance.
- **E13-REQ-06 — Fallback** IF validation selects a historical controller, THEN the bootstrap shall withhold the Works operation from that controller.
- **E13-REQ-06 — Delivery** WHILE Works is held, CiCd shall refuse every Works write at the transport boundary.
- **E13-REQ-06 — Dispatch** WHILE Works is held, the central scheduler shall refuse Works release dispatch.
- **E13-REQ-06 — Drafts** WHILE Works is held, the central publisher shall refuse every Works draft.
- **E13-REQ-06 — Reporting** WHEN a registered Works target is withheld, CiCd shall report aggregate failure.
- **E13-REQ-06 — Rollback** IF a transition lacks a separately verified target preserving all holds, THEN CiCd shall retain the stop.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Use the [CiCd offline inputs and limits](../epic-qualify-the-works-registry.md#cicd-offline-follow-ups). Simulate the bootstrap and controller together with inert credentials and recording transports. Leave the protected bootstrap pin, App permissions, active workflows and all switches unchanged.

## Verification

| Offline case | Required observation |
| --- | --- |
| Ready Works slot on the recorded delivery, then the isolated successor | Reproduce the pinned bootstrap's active result without requesting credentials. The successor denies the same slot and case variants. An eligible control module stays eligible. |
| Failed global validation, old accepted target, historical repair or missing setup | No Works token request, controller invocation for the module, delivered-ref advance or module push. Verify the refusal at both permission and write boundaries. |
| Central nightly selection, direct transport call, retry or ready draft | No Works dispatch or publication, including previously completed rows. Report the failed Works row and failed aggregate. A passing Builds control remains independently successful. |
| Work already in flight, interrupted handoff, mixed bootstrap and controller, or rollback to automatic parity | Stop further writes. Preserve the original evidence, invalidate stale authority in the fixture and identify the unresolved owner or target. No repack, draft resumption or rollback to an unguarded caller. |

Pass the controller, bootstrap, fixture and App policy identities, the refusal cases and the remaining protected bindings to [13.29 · Complete delivery](story-verify-the-complete-held-works-delivery-on-the-new-baseline.md). A simulated stop supplies no proof of an active hold.

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements)
- Evidence — [13.26 transition, custody and rollback](../review/13-26-final.md#transition-artifact-custody-and-rollback)
- Scope — [13.27 CiCd worksheet](../review/requests/cicd-release-request.json) and [13.18 review](../review/story-13-18-reassessment.md)

## Notes

High risk. A prior controller can outlive a renderer change. Also replay a previously positive permit after the hold takes effect and require zero Works transport calls.
