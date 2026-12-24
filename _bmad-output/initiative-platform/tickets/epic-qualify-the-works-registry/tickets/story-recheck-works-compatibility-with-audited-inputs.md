---
id: 22
type: story
title: "Recheck Works compatibility with audited inputs"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-02, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-prove-works-compatibility-and-supply-caller-cases-plan.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-rehearse-the-released-registry-binding-offline-result.md, docs/package-catalog-qualification.md, docs/works-host-parity.md]
after: [11]
refined: true
hitl: false
risk: high
---

# Recheck Works compatibility with audited inputs

## Description

Works checks both reader directions on the reviewed package rehearsal inputs and reports dependency audit failures to readiness.

**Works · offline only.** Use the [13.11 reviewed package input](story-rehearse-the-released-registry-binding-offline-result.md#scope-and-input-reconciliation). The pinned IntegrationTests restore refused YamlDotNet 18.1.1 with NU1903. The scratch 18.1.2 run is diagnostic. Make the real G5 driver repeatable against a clean, explicitly identified successor while preserving that refusal.

## Requirements

- **E13-REQ-01 — Inputs** WHEN Works rehearses a successor, G5 shall identify the exact clean sources, independent dependency expectations and actually loaded assemblies for both readers.
- **E13-REQ-02 — Compatibility** WHEN the offline build passes audit, G5 shall exercise both historical-to-successor and successor-to-historical reads against the frozen vectors.
- **E13-REQ-02 — Restart inputs** WHEN checking the caller cases, Works shall verify the two distinct start sequences against the selected catalog and validators.
- **E13-REQ-06 — Audit** IF the audit fails or its inputs are unavailable, THEN G5 shall return a sanitized nonzero refusal.
- **E13-REQ-06 — Completeness** IF a source, vector, direction, suite or protected ingress check differs unexpectedly, THEN G5 shall reject the rehearsal.
- **E13-REQ-06 — Clearance** WHEN reporting any offline result, Works shall withhold writer clearance.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Follow the [offline limits](../epic-qualify-the-works-registry.md#offline-follow-up-inputs). No publication, push, dispatch, live execution, parity invocation or race. Leave 13.18 blocked, 13.1 open, 13.2 on HOLD and Step 5b NO-GO.

## Verification

| Input or condition | Expected observation |
| --- | --- |
| Reconstruct the six-file reviewed delta over `f52027da` and verify the 13.11 fixture identity | Distinguish the clean disposable input from dirty worktrees and other Works variants. Preserve historical `7e7d622e` and its documented Builds substitution for EventStore 7.0.1. No sparse or dirty G5 checkout. |
| Pinned dependency set, missing audit data, scratch override and a separately recorded successor fixture | Retain the original refusal and the proposed audited dependency delta separately. Require real cached audit with no suppression or local version override. No changed shipping pins. If no clean audited input passes, record the remaining owner action and leave the check blocked. |
| Clean audited selection with known old and new binaries | Check four frozen shapes, eleven additions, six missing-fence refusals, six occurrence vectors, protected ingress, catalogs and validators both ways. Record actual SDK identities. Exclude incompatible old readers. |
| Release suite inventory, missing direction, altered source or frozen vector | Require all 15 policy, 22 golden and four harness-refusal rows plus the 19 existing verifier tests and added controls, no skips. A missing row or drift must fail. Exercise only refusal methods, never a live harness. |

Run from a clean disposable Works successor under [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). Use full local checkouts of the required direct inputs and cached audit pages. Retain the source comparison and sanitized G5 report for 13.13.

```bash
python3 -B -m unittest discover -s scripts/tests -p 'test_verify_registry_g5.py' -v
python3 -B scripts/verify-registry-g5.py --offline --candidate "$(git rev-parse HEAD)" --output "$TMPDIR/g5"
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), [Platform AD-6 and AD-14](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)
- Review — [13.10 review resolution](story-prove-works-compatibility-and-supply-caller-cases-plan.md#2026-12-24--review-resolution) and [input reproduction](../../../../../docs/package-catalog-qualification.md#works-registry-offline-rehearsal)
- Gate — [Checks before live work](../epic-qualify-the-works-registry.md#checks-before-live-work)

## Notes

Keep `../works-registry-13-10-review` read-only. Work separately from package staging. Reconcile the independent source and tool expectations in `scripts/verify-registry-g5.py` and `scripts/registry-g5/Probe.cs`. Do not infer expected values from the candidate. Describe any required owner catalog or Platform input change for review. Repeat G5 on actual released inputs under 13.14 and 13.15. An offline pass has no release or fleet authority.

High risk. A changed SDK could retain a familiar version label. Also substitute the loaded client while preserving that label.
