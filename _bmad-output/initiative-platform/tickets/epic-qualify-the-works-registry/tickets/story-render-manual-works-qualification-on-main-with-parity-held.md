---
id: 26
type: story
title: "Render manual Works qualification on main with parity held"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-18-release-decision.md, docs/implementation/story-13-18-release-approval-request.md, docs/works-host-parity.md, docs/contracts/candidate-and-attachment-policy-v1.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-stage-the-immutable-works-product-for-package-checks-result.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-verify-the-proposed-works-delivery-without-dispatch-result.md]
after: [21, 25]
refined: true
hitl: false
risk: high
---

# Render manual Works qualification on main with parity held

## Description

CiCd binds the aligned Works product to the enforcing Builds revision without delivering it. The owners receive the full render, trigger checks and rollback findings.

Correct the renderer that produced the [13.21 comparison](story-verify-the-proposed-works-delivery-without-dispatch-result.md). Use the [13.25 product](story-align-the-five-works-packages-with-verified-dependencies.md) and its [13.24 Builds contract](story-enforce-create-only-works-releases-with-artifact-reuse.md). Work in isolated copies of the owner sources. Render to scratch only.

## Requirements

- **E13-REQ-01 — CI** WHEN a pull request targets main or a push reaches main, CiCd shall run ordinary blocking CI automatically.
- **E13-REQ-01 — Qualification** WHEN an exact `workflow_dispatch` on `refs/heads/main` selects the declared default or explicit `package-inputs`, qualification shall select only `custom-package-inputs`.
- **E13-REQ-06 — Hold** WHILE parity is held, CiCd shall prevent every trigger from starting `custom-platform-parity`.
- **E13-REQ-06 — Dispatch** IF the effective selector, ref, event or inputs differ from the approved combination, THEN qualification shall refuse before job preparation.
- **E13-REQ-06 — Pins** IF the render lacks the enforcing Builds contract at any required position, THEN CiCd shall block delivery.
- **E13-REQ-06 — Release** IF an automatic delivery, direct release, nightly dispatch or rollback could bypass the hold, THEN CiCd shall prevent the transition.
- **E13-REQ-06 — Runtime** WHEN evaluating the future explicit parity job, the renderer shall retain every prerequisite of the canonical gate.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Follow [implementation inputs](../epic-qualify-the-works-registry.md#implementation-inputs). No active or generated delivery edits, workflow dispatch, CI bypass, switch changes, publication or parity invocation. Preserve unrelated modules and protected production. No package evidence counts toward parity.

## Verification

| Rendered condition or mutation | Required observation |
| --- | --- |
| PR, push, delivery-only, coordinator-only or manual ordinary CI | Preserve blocking jobs, permissions and failure propagation. No implicit qualification, parity or path exemptions. No schedule selects qualification. |
| Main manual package default and explicit package choice | Only the named job can run. Workflow permissions empty, qualification jobs read-only, no inherited secrets, registry access, Aspire or Dapr for packages. Exercise the actual staged product and protected artifact transfer with inert transport. No prefilled exports. |
| Explicit `platform-parity` while held, missing effective choice, blank, unknown, extra parameters, tag, branch, `Main`, `PACKAGE-INPUTS` or `PLATFORM-PARITY` | No qualification workload starts. Check exact case before preparing either job, including expression aliases. A skipped job or workflow-level success supplies no proof. |
| Inspect future separately released parity configuration offline | Only explicit manual main parity could select it after release of the hold. Require exact ordinary CI evidence, explicit parameter provenance, isolated SDK 11.0.100 installation, checkout and scratch checks, `DOTNET_ROOT_X64`, preserved timeout, Aspire, Dapr, action and coordinator command. Pass a package report to the canonical validator and require rejection. |
| Protected production decision with inert CI and qualification records | Reject a green push plus package-only success, manual-only CI, partial parity and a different SHA. Require successful push CI and full qualification on the exact current main commit. No production operation. |
| Current, three-file, mixed, complete and rollback states | Compare shared CI, both preparations, configuration, perimeter/gitlink, reusable release workflow and publish action. Repeat all 128 pin combinations and eight three-file subsets. Require a coherent enforcing revision before transition. Reject synthetic tags and any rollback restoring automatic parity or unguarded creation/completion. Keep old drafts, central nightly, manual release and automatic delivery stopped while held. |

Use the [13.21 reproduction](story-verify-the-proposed-works-delivery-without-dispatch-result.md#reproduction) under [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). Run the locked CiCd suite both standalone and with the Works export, then the joined adapter from its Platform successor. Preserve the 128-check baseline and 27 refusals, update discovery for additions and require zero skips. Inspect the render and inert job paths only.

```bash
(cd "$CICD_ROOT" && uv run --offline --locked --script tools/tests/test_works_package_qualification.py -v)
bash eng/rehearse_works_package_inputs.sh
```

## References

- Parent — [Epic 13 release dependency](../epic-qualify-the-works-registry.md#release-dependency)
- Baseline — [delivery and trigger comparison](story-verify-the-proposed-works-delivery-without-dispatch-result.md#delivery-and-trigger-comparison)
- Contract — [canonical gate](../../../../../docs/works-host-parity.md#canonical-local-and-ci-profiles), [later race](story-record-joint-acceptance-of-the-works-registry-candidate.md#downstream-contract-for-works-only)

## Notes

Correct `tools/render.py` and the Works setup through CiCd. Reuse the pinned contract, desired tree, existing manual dispatch guards, `tools/works_package_qualification.py` and `tools/nightly_runtime.py` checks. Verify the proposed job actually resolves the new action and enforcing Builds code. Retain the old render as a negative control. Give [13.27 owner preparation](story-prepare-the-three-works-package-policy-records.md) the proposed revision, tree, setup, rendered and action hashes, accepted baseline, all pin targets, trigger matrix and stop/rollback procedure. If rendering changes the product or graph, recheck affected 13.24–13.25 inputs before forming one selection.

High risk. An unchanged parity command can lose its toolchain. Also remove the isolated SDK verification from only the manual job and require refusal.
