---
id: 20
type: story
title: "Stage the immutable Works product for package checks"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-18-release-approval-request.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, docs/contracts/candidate-and-attachment-policy-v1.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-rehearse-the-released-registry-binding-offline-result.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-qualify-works-package-inputs-independently-of-the-race-result.md, docs/package-catalog-qualification.md]
after: [19]
refined: true
hitl: false
risk: high
---

# Stage the immutable Works product for package checks

## Description

Works and Builds use the resolver selection to stage the product separately from the coordinator. The delivery rehearsal receives the package report and the matching archive inventory.

**Works and Builds · offline only.** Use the [13.19 release selection contract](story-gate-both-works-release-paths-in-builds.md) before any outcome exists. Exercise the preparation that a future hosted job would need with an inert request and local repositories. Staging must work without the Platform adapter pre-populating the product.

## Requirements

- **E13-REQ-01 — Selection** WHEN the package job starts in the fixture, preparation shall export the exact reviewed product into a fresh private job directory separate from the coordinator.
- **E13-REQ-01 — Dependencies** WHEN staging completes, Works shall verify the selected direct dependencies and source-to-package pairs against the reviewed input manifest.
- **E13-REQ-01 — Evidence** WHEN package verification finishes, Works shall bind the report to the actual test inventory, archives and consumers of that attempt.
- **E13-REQ-06 — Refusal** IF the request, physical directory, product, dependency, audit input or evidence binding is missing or inconsistent, THEN preparation shall refuse the handoff.
- **E13-REQ-06 — Isolation** WHEN the job exits, preparation shall retire its owned scratch resources without altering any input checkout.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Follow the [offline limits](../epic-qualify-the-works-registry.md#offline-follow-up-inputs). No publication, push, dispatch, live execution, parity invocation or race. Leave 13.18 blocked, 13.1 open, 13.2 on HOLD and Step 5b NO-GO.

## Verification

| Input or condition | Expected observation |
| --- | --- |
| Start with no product variables, an inert reviewed selection and local direct repositories | Preparation supplies `WORKS_PRODUCT`, `WORKS_PRODUCT_REVISION` and private `TMPDIR` to the real action. Verify clean commit and tree before and after the check. Changing only the coordinator never changes product identity. |
| No approved revision, coordinator substituted, mutable ref, dirty export, linked or reused directory, wrong gitlink, tool, version, advisory or source pair | Refuse without branch, sibling, environment or cache fallback. No launch, network, hosted worker or report claiming success. |
| 13.18 fixture with Builds v6.22.4, EventStore 7.4.0 and serializer 2.0.7 | Reproduce 919 named tests with the recorded inventory digest, zero skips, five primary packages, five symbol archives and five independent package-only consumers. Verify repository metadata, DLL and PDB bytes. Keep disposable constants confined to this fixture. |
| Same product rebuilt, different archive bytes, tampered report, altered consumer or interrupted staging | Bind each report SHA-256, archive ledger and dependency set to its own attempt. Reject mixing or replay. Simulate evidence transport and cleanup on success and failure. Retain `qualifying=false`, `publication=withheld`. |

From the isolated Works coordinator run the offline suite below under [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). Add the preparation-to-action case to this suite with the isolated Builds successor and cache-only fixture inputs. Prove it reaches the actual preparation code without the adapter supplying the export.

```bash
python3 -B -m unittest discover -s scripts/tests -p 'test_platform_parity_ci.py' -v
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), [Platform AD-6 and AD-14](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)
- Decisions — [Three-owner request](../../../../../docs/implementation/story-13-18-release-approval-request.md), [release cards](../../../../../docs/implementation/story-13-1-approval-templates.md#purpose-specific-request-cards) and [candidate policy](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md)
- Baseline — [13.18 delivery delta](story-qualify-works-package-inputs-independently-of-the-race-result.md#delivery-delta-and-order) and [full parity](../../../../../docs/works-host-parity.md#canonical-local-and-ci-profiles)
- Inputs — [13.11 selection](story-rehearse-the-released-registry-binding-offline-result.md#scope-and-input-reconciliation) and [offline source preparation](../../../../../docs/package-catalog-qualification.md#works-registry-offline-rehearsal)

## Notes

Start from the 13.18 Works and Builds copies plus the 13.19 delta. Inspect `Github/prepare/prepare_linux.py`, the Works package composite and `scripts/verify-package-inputs.py`. Reuse existing preparation and owner checks. Keep the approved selection independent of the later report. Treat the coordinator build, Builds workflow pin, published tooling and package graph as separate observations. Give 13.21 the fixture, changed-file digests and evidence contract. No workflow installation or upload.

High risk. The coordinator could be packaged instead of the selected product. Also swap the staged checkout after initial validation and require refusal.
