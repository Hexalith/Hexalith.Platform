---
id: 19
type: story
title: "Gate both Works release paths in Builds"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-18-release-approval-request.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, docs/contracts/candidate-and-attachment-policy-v1.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-rehearse-the-released-registry-binding-offline-result.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-qualify-works-package-inputs-independently-of-the-race-result.md]
after: [11]
refined: true
hitl: false
risk: high
---

# Gate both Works release paths in Builds

## Description

Builds evaluates creation and marked-draft completion against one exact selection offline. The staging and delivery rehearsals consume its decision checks.

**Builds · offline only.** Use the [13.11 selection](story-rehearse-the-released-registry-binding-offline-result.md) and the frozen 13.18 test inputs. Deliver a Works-only check in an isolated copy of the real release path. The current matcher assumes authenticated input. It cannot grant an action.

## Requirements

- **E13-REQ-01 — Target** WHEN Builds selects a Works release, the resolver shall bind the frozen product commit and tree to the accepted delivery and package policy for that request.
- **E13-REQ-01 — Creation** WHEN evaluating creation, Builds shall require successful ordinary exact-source CI in addition to the selected package check.
- **E13-REQ-01 — Owners** WHEN evaluating eligibility, Builds shall require separate authenticated, current Works, Builds and CiCd decisions on the [shared selection](../../../../../docs/implementation/story-13-18-release-approval-request.md#shared-decision-record).
- **E13-REQ-06 — Proof** IF the unique latest issued attempt lacks exactly one successful approved package check bound to its report digest, THEN Builds shall refuse eligibility.
- **E13-REQ-06 — Completion** WHEN a marked Works draft selects completion under the proposed create-only rule, Builds shall refuse the handoff for its frozen target.
- **E13-REQ-06 — Drift** IF the computed version, predecessor, decisions or actual artifact differ from the approved selection at handoff, THEN Builds shall withhold the draft and publication handoff.
- **E13-REQ-06 — Isolation** WHEN running any offline fixture, Builds shall withhold operational release authority.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Follow the [offline limits](../epic-qualify-the-works-registry.md#offline-follow-up-inputs). No publication, push, dispatch, live execution, parity invocation or race. Leave 13.18 blocked, 13.1 open, 13.2 on HOLD and Step 5b NO-GO.

## Verification

| Input or condition | Expected observation |
| --- | --- |
| Inert trusted request with matching exact CI, product, accepted delivery, three decisions and latest successful `qualification.yml` / `custom-package-inputs` job | Only the synthetic create comparison matches. Observe the selected identities and refusal status separately. No writes, draft creation, publication output or enabled runtime path. |
| Generic green CI alone, PR evidence, package-only workflow success with skipped job, parity job or local report | Refuse each. Preserve the existing CI workflow allowlist, delivery checks and full parity gate. |
| Missing or forged role, duplicate owner, stale signature, revocation, expired window, mismatched operator, earlier decision, changed tree or delivery | Fail before an actionable handoff. No request-supplied trust or fallback to a permissive policy. |
| Duplicate checks or attempts, new pending, failed, cancelled or withdrawn attempt, changed report, artifact or predecessor | Reject the earlier pass in each case. Recheck after version computation and before the draft or outcome could authorize publication. |
| Marked draft with same SHA or older SHA than dispatch, valid trailer, including an old delivery or nightly request | Refuse even with a green dispatch SHA. No resume via skipped create checks. Keep disabled-switch behavior and unrelated repositories unchanged. |

Run the existing 34 filtered checks plus the new resolver cases from a disposable Builds copy under [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). Use Python 3.12+ with inert local Git, authenticated-decision fixtures, an in-memory API and a recording output sink. Include the new tests in the filtered class. Use the actual `Hexalith/Hexalith.Works` repository identity with inert inputs and a local accepted delivery, alongside an unchanged `Example/ReleaseFixture` control. Require exact discovery and zero skips. Exclude the HTTP server classes.

```bash
python3 -B -m unittest discover -s Github/lib/tests -p 'test_release_state.py' -k ReleaseStateTests -v
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), [Platform AD-6 and AD-14](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)
- Decisions — [Three-owner request](../../../../../docs/implementation/story-13-18-release-approval-request.md), [release cards](../../../../../docs/implementation/story-13-1-approval-templates.md#purpose-specific-request-cards) and [candidate policy](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md)
- Baseline — [13.18 delivery delta](story-qualify-works-package-inputs-independently-of-the-race-result.md#delivery-delta-and-order) and [full parity](../../../../../docs/works-host-parity.md#canonical-local-and-ci-profiles)
- Review — [13.12 remaining gates](story-exercise-both-caller-starts-without-the-race-result.md#remaining-gates)

## Notes

Use `../builds-registry-13-18` as a read-only source at `27a6f6b1123fdc961388b149a0145ffa406a9f97`. Check both local inputs before copying them into the successor.

| Path in Builds | Expected SHA-256 |
| --- | --- |
| `Github/lib/works_package_rehearsal.py` | `4c7db34514376596fbee829275d1f271168e5181f3fbd18bb48b6786af992287` |
| `Github/lib/tests/test_release_state.py` | `2be1fd0432eecddf1553de6d93e5646fc808fab60160a30ce46c5c96166077f2` |

Follow Builds guidance, using the exact direct AI.Tools gitlink from local `../aitools` if needed. No nested references. Exercise `Github/lib/release_state.py` through `resolve` and test the downstream handoff against the shared release contract. Keep fixture trust outside the runtime. No changes to active workflows, delivery or switches. Record the source delta and a reproducible fixture for 13.20 and 13.21.

High risk. A draft can bypass the create lookup. Also withdraw a decision between the first successful comparison and final handoff.
