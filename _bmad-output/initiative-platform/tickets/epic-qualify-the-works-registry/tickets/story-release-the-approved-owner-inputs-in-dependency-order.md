---
id: 14
type: story
title: "Release the approved owner inputs in dependency order"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/candidate-and-attachment-policy-v1.md, eng/tuple-source-preparation.md, docs/package-catalog-qualification.md]
after: [13]
refined: true
hitl: true
risk: high
---

# Release the approved owner inputs in dependency order

## Description

**Owner release and CI authorization required**

**Repository owner** · EventStore, Builds, Works and CiCd · release owners

Authorized owners release the rehearsed package graph identified by readiness for exact Platform adoption.

Requires [13.13 · Check Registry readiness and redact evidence automatically](story-check-registry-readiness-and-redact-evidence-automatically.md).

## Requirements

- **E13-REQ-01 — Release:** Each release owner shall bind its stable packages to the approved producer commit and prerequisite versions.
- **E13-REQ-01 — Delivery:** CiCd shall deliver a Works configuration selecting the approved Builds release.
- **E13-REQ-06 — Artifacts** IF the Works handoff would resume a draft or publish different bytes, THEN the owner shall withhold release.
- **E13-REQ-06 — Refusal:** IF a stable archive, producer identity, release authorization or delivery check fails, THEN the next owner shall stop.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

The board hold and the protected decision are separate. Verify both before acting. Keep Story 13.2 and Step 5b on hold.

## Verification

| Input or condition | Required observation |
| --- | --- |
| Reviewed offline readiness and owner release records | Reuse verified qualifying stable releases. Otherwise release EventStore first, update the Builds SDK selection and verify Builds enforcement before CiCd delivery. Verify accepted delivery before building Works once at the approved version. |
| Works SDK update | Match both props, EventStore gitlink, source-debug manifest, revision markers and consumer validators. Repeat G5 on actual binaries. Preserve the earlier Platform reference in the deployed product. |
| Authorized Works creation | Follow [the proposed package route](../epic-qualify-the-works-registry.md#release-dependency) only after protected policy approval and current action permission. Verify the actual latest issued job, version, predecessor and original artifact and symbol hashes at publication. No repack, replacement or draft resumption. |
| Released Works graph | Verify all five manifest packages including Server and Contracts, then finalize compatible Builds catalog and delivery. Recheck exact Works and Platform selections before adoption. |
| Missing stable tag, stale rendering, unreviewed delivery delta or local feed | No downstream adoption. No parity run, race, caller provisioning or substitution of a development archive. |

Verify by running the following checks from Platform under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). These commands are gated. New commands and suites are deliverables of this ticket or its prerequisites.

```bash
python3 -B eng/verify_works_registry_readiness.py --stage release --output "$EVIDENCE/release"
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), Platform AD-6 and AD-14
- Acceptance — [Story 13.1 verification](story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
- Scope — [Proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md) and [readiness checks](../../../../../docs/implementation/story-13-1-readiness.md)

## Notes

**Human gate.** Release owners must authorize named release actions and exact-source owner workflows. Require the offline report and the [release card](../../../../../docs/implementation/story-13-1-approval-templates.md). Use normal owner pipelines, immutable tags, nuget.org provenance, hashes, signed package checks and exact tested trees. Do not select versions in advance. Use `tools/release-packages.json` in each owner. EventStore must ship the linked Gateway sources and Server storage changes. Verify G1 and AD-26 owner evidence before distributed integration.

Use a staged Builds update if the final catalog needs released Works versions. Reconcile the final delivered Works Builds gitlink and rendered configuration through CiCd, keeping the reviewed product bytes and release provenance consistent. If delivery changes the product, invalidate the old selection and require a fresh review and attempt. Never rebuild a qualified artifact for publication. Do not create a circular coordinator pin or run the Works qualification workflow that invokes the race. A release pipeline requiring held work remains blocked. Require the delivery checks from 13.18 before touching any remote ref. Bind any change of package eligibility to explicit Works, Builds and CiCd approval. Use the command above to verify release receipts.

High risk. A version match can hide a different producer. Also compare the package repository commit to the resolved tag target.
