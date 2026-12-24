---
id: 13
type: story
title: "Check Registry readiness and redact evidence automatically"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-02, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/candidate-and-attachment-policy-v1.md, docs/implementation/story-13-18-release-approval-request.md]
after: [12, 18, 21, 22, 23]
refined: true
hitl: false
risk: high
---

# Check Registry readiness and redact evidence automatically

## Description

**Offline engineering only**

**Repository owner** · Platform · engineering verification

The read-only readiness check joins the reviewed package policy and delivery, G5 findings and caller evidence with the records for each stage. It identifies missing prerequisites for release owners.

Requires [13.12 · Exercise both caller starts without the race](story-exercise-both-caller-starts-without-the-race.md), [13.18 · Qualify Works package inputs independently of the race](story-qualify-works-package-inputs-independently-of-the-race.md).

**Wait for the explicit 13.18 review.** Also require [13.21 · Delivery checks](story-verify-the-proposed-works-delivery-without-dispatch.md) including the Builds resolver and immutable staging, [13.22 · Audited G5](story-recheck-works-compatibility-with-audited-inputs.md) and [13.23 · Caller evidence](story-reconcile-the-two-caller-reports-offline.md). Reuse those checks here. No board status or local comparison grants authority.

## Requirements

- **E13-REQ-01 — Scope:** The checker shall derive the required case inventory from the approved caller matrix and selected owner catalog.
- **E13-REQ-02 — Closure:** The checker shall require independently verified renewal, transition and cleanup evidence for both starts.
- **E13-REQ-06 — Stages:** The checker shall identify every missing prerequisite for the requested stage using constant reason codes.
- **E13-REQ-06 — Evidence:** The checker shall emit only allowlisted nonsecret facts bound to the exact attempt and input digests.
- **E13-REQ-06 — Invalidation:** IF a newer attempt fails or inputs drift, THEN the checker shall reject earlier success for that selection.
- **E13-REQ-06 — Package gate:** IF the selected release route lacks an applicable owner decision or an enforced prerequisite, THEN the checker shall withhold the release recommendation.
- **E13-REQ-06 — Rehearsal:** WHEN evaluating the simulated starts, the checker shall preserve the incomplete local controls from the caller evidence check.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Use inert fixtures in isolated copies. No provisioning, listeners, live tests, package publication or activation. Keep Story 13.2 and Step 5b on hold.

## Verification

| Input or condition | Required observation |
| --- | --- |
| Current engineering trees and retained old pins | Offline inventory distinguishes historical hashes and actual successors. Report package and authorization gaps without a launch, network, private file read or fabricated decision. |
| Offline, release, candidate, infrastructure, execution and closure fixtures | Exit zero only for the requested complete stage. Produce next actions and unsigned request fields. Never confer permission or require a later stage as an input. |
| Rehearsal-only package report, unguarded creation or draft completion, missing staging, unsafe trigger or lapsed policy | Withhold release. Distinguish prerequisites to request a job from its actual evidence. Never promote the 13.18 report or infer permission from a green workflow. |
| Scratch audit substitution, older reader, simulated caller or missing separate repetition | Report the G5 or caller gap at its applicable stage. No writer clearance, live evidence or completion claim. |
| Tamper with a guard, tree, CI run, role, time, component digest, case boundary, start or removal flag | Nonzero with specific missing prerequisite. Reject edits, stale signatures, duplicates, unknown fields, replay and mixed attempts. |
| Seed canaries in malformed input, callback, trace, failure, cancellation and nested observer reports | No canary or private path in stdout, stderr, retained reports or logs. Missing, skipped or unexecuted cases remain incomplete. |

Verify by running the following checks from Platform under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). New commands and suites are deliverables of this ticket or its prerequisites.

```bash
python3 -B -m unittest discover -s eng -p 'test_*works_registry*.py'
python3 -B -m unittest discover -s infrastructure/works-registry -p 'test_*.py'
python3 -B eng/verify_works_registry_readiness.py --stage offline --output "$TMPDIR/offline"
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), Platform AD-6 and AD-14
- Acceptance — [Story 13.1 verification](story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
- Scope — [Proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md) and [readiness checks](../../../../../docs/implementation/story-13-1-readiness.md)
- Decision — [Works, Builds and CiCd request](../../../../../docs/implementation/story-13-18-release-approval-request.md)

## Notes

Deliver `eng/verify_works_registry_readiness.py` and offline tests. Reuse `works_host_snapshot`, `works_toolchain`, `works_registry_evidence`, `verify_works_registry` source, delivery and archive checks, and authenticated operator observations. Never invoke their live paths. Use a strict versioned report with stage, exact commits/trees, selected coordinator, tool and catalog hashes, eight guard comparisons, source deltas, policy and issuer references, UTC, role and evidence references, bounded case IDs, decisions, counts, head equality, renewal, cleanup and refusal codes. Never serialize raw models or exception text.

Build an authenticated evidence chain from the protected immutable attempt register and independent observer. Reject edited attachments or missing provenance. Write atomically to a fresh external directory. Offline uses local objects and inert fixtures only. Release checks stable archives, candidate checks source agreement and CI, infrastructure checks component reports, execution checks both decisions and release, closure checks the latest run. Feed the protected generator and gate each privileged transition immediately before use. Document refusal outputs and add offline suites to CI. Check the exact Works CI trigger graph and applicable release policy before suggesting any release, delivery or coordinator update. A missing race-independent path is a release blocker, never permission to skip parity.

High risk. Ambiguous evidence could authorize the wrong run. Also substitute a successful earlier report after a later cancelled attempt.
- Story 13.18 — Treat works-package-inputs.json as nonqualifying. Require independent Works, Builds and CiCd decisions for the exact accepted delivery, product, check and latest unique attempt before any release change. Both creation and draft completion stay held. See the 13.18 result.
