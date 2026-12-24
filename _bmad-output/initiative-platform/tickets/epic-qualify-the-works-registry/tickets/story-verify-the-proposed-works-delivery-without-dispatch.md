---
id: 21
type: story
title: "Verify the proposed Works delivery without dispatch"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-18-release-approval-request.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, docs/contracts/candidate-and-attachment-policy-v1.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-qualify-works-package-inputs-independently-of-the-race-result.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-record-joint-acceptance-of-the-works-registry-candidate.md]
after: [20]
refined: true
hitl: false
risk: high
---

# Verify the proposed Works delivery without dispatch

## Description

CiCd joins the staged package evidence to the Builds checks in an offline render. The owners and readiness checker receive a trigger comparison and the delivery gaps.

**CiCd with Works, Builds and Platform · offline only.** Use the [13.20 staged package](story-stage-the-immutable-works-product-for-package-checks.md) with the [13.19 resolver](story-gate-both-works-release-paths-in-builds.md). Give the owners a reproducible comparison of current, transitional and proposed delivery. No proposed render becomes active.

## Requirements

- **E13-REQ-01 — Delivery** WHEN CiCd renders the selected setup, the rehearsal shall report the exact workflow, action, configuration and Builds pin differences from the corresponding delivered bytes.
- **E13-REQ-01 — Selection** WHEN simulating manual qualification on main, the proposed renderer shall select only the named job with package inputs as the default.
- **E13-REQ-06 — Triggers** IF a transition could implicitly invoke held work or reach an ungated release path, THEN the rehearsal shall classify it as blocked.
- **E13-REQ-06 — Integrity** IF an owner delta, accepted delivery, staged export or evidence digest differs from the selected inputs, THEN the joined check shall refuse the result.
- **E13-REQ-06 — Parity** WHEN the canonical validator receives package evidence, it shall reject that evidence as incomplete parity.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Follow the [offline limits](../epic-qualify-the-works-registry.md#offline-follow-up-inputs). No publication, push, dispatch, live execution, parity invocation or race. Leave 13.18 blocked, 13.1 open, 13.2 on HOLD and Step 5b NO-GO.

## Verification

| Input or condition | Expected observation |
| --- | --- |
| Current delivery, PR to main, push to main, delivery-only change, coordinator-only change or manual CI | Identify automatic `custom-platform-parity` after CI on the current graph. Show why the current path stays held. Compare the v6.22.4 rehearsal and v6.23.2 Platform gitlink with their respective local CiCd renders. Recompute the same comparison on any intended selection. |
| Proposed PR, push, schedule, non-main dispatch, missing or invalid selector, main manual default and explicit choices | Preserve ordinary blocking CI. No automatic qualification. Only main manual selection may identify `custom-package-inputs` or explicit `custom-platform-parity`. An invalid choice cannot select parity. Check read-only permissions, no package access to secrets and no package Aspire or Dapr setup. Inspect job conditions without invoking either workflow. |
| Original three-file proposal, ungated or mixed release and publish pins, rollback, marked draft or CiCd nightly release dispatch | Flag every unguarded path. Verify enforcement before any delivery transition, including job preparation. No implicit switch change, forced success or skip marker. |
| Staged report through real resolver, then canonical validator, then missing or substituted report | Record only offline comparison and refusals. Check latest attempt and job identity. A green package job cannot qualify parity or release. No fabricated recovery output. |
| Parity action and coordinator compared with the reviewed versions | Keep the original invocation and [complete Works proof contract](story-record-joint-acceptance-of-the-works-registry-candidate.md#downstream-contract-for-works-only). Require R1–R11, all 44 proofs, both callbacks, restart, exactly one passing race, six ordered state records, same-run hashes and complete rollback. |

Use [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions) with local direct-only owner exports. Run the CiCd tests with the Works export present. From a separate fresh Platform copy run the [13.18 adapter](story-qualify-works-package-inputs-independently-of-the-race-result.md#verification--ac-proof) with the reviewed deltas. Require actual test discovery, no skips and sanitized reports outside scratch.

```bash
(cd "$CICD_ROOT" && python3 -B tools/tests/test_works_package_qualification.py -v)
bash eng/rehearse_works_package_inputs.sh
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), [Platform AD-6 and AD-14](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)
- Decisions — [Three-owner request](../../../../../docs/implementation/story-13-18-release-approval-request.md), [release cards](../../../../../docs/implementation/story-13-1-approval-templates.md#purpose-specific-request-cards) and [candidate policy](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md)
- Baseline — [13.18 delivery delta](story-qualify-works-package-inputs-independently-of-the-race-result.md#delivery-delta-and-order) and [full parity](../../../../../docs/works-host-parity.md#canonical-local-and-ci-profiles)
- Contract — [Qualification cadence](../../../../../docs/works-host-parity.md#qualification-cadence-and-command-evidence)

## Notes

Use the real CiCd renderer and in-memory setup. Extend the explicit copy inventory in `eng/rehearse_works_package_inputs.sh` for the modified resolver, preparation, actions and tests. Verify the loaded sources by digest. Keep a negative control with the original adapter inputs. Distinguish the old three-file delta from the complete proposed pin change, including `release.yml`. Export the comparison for 13.18 review and 13.13 readiness. Preserve all active and generated files.

High risk. A successful workflow may contain a skipped required job. Also replace the package check with a successful parity-labelled check in inert data and require rejection.
