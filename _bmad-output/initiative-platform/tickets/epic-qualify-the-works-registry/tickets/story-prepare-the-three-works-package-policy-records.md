---
id: 27
type: story
title: "Prepare the three Works package policy records"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-18-release-decision.md, docs/implementation/story-13-18-release-approval-request.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, docs/contracts/candidate-and-attachment-policy-v1.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-qualify-works-package-inputs-independently-of-the-race-result.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-verify-the-proposed-works-delivery-without-dispatch-result.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-recheck-works-compatibility-with-audited-inputs-result.md]
after: [24, 25, 26]
refined: true
hitl: false
risk: high
---

# Prepare the three Works package policy records

## Description

Prepare one unsigned request for each of Works, Builds and CiCd on the same verified proposal. The existing 13.18 review receives the records and any missing inputs.

Use the [13.24 enforcement evidence](story-enforce-create-only-works-releases-with-artifact-reuse.md), [13.25 dependency decision](story-align-the-five-works-packages-with-verified-dependencies.md) and [13.26 render](story-render-manual-works-qualification-on-main-with-parity-held.md). Prepare the exact review inputs offline. The three authorized role holders decide separately after preparation.

## Requirements

- **E13-REQ-01 — Selection** WHEN all proposal inputs are verified, the preparer shall bind one immutable request and selection to the same reserved run reference for all roles.
- **E13-REQ-01 — Records** WHEN preparing policy review, the preparer shall produce one distinct unsigned `release` request per role using the existing shared envelope.
- **E13-REQ-06 — Gaps** IF a required input is unknown, inconsistent or stale, THEN the preparer shall identify the missing binding and owner without presenting a complete request.
- **E13-REQ-06 — Authority** WHEN exporting review material, the preparer shall leave every disposition `WITHHELD` with `allowedActions = []`.
- **E13-REQ-06 — Review** IF any decision is absent, unverified, superseded or outside the common scope, THEN the reviewer shall retain the 13.18 block.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

[Offline limits](../epic-qualify-the-works-registry.md#implementation-inputs) apply. No submission, signature, real reservation, approval, activation or readiness CLI. Keep identities, signatures, trust material and decision bytes in the protected system. Use opaque references and inert test data only. Preparation does not depend on a future hosted run.

## Verification

| Input or review | Expected output |
| --- | --- |
| Common proposal | Recompute identical request and selection digests from exact producer commit/tree, retained Platform reference, gitlinks, manifest, dependency versions and provenance, Builds catalog/tool, proposed delivery revision and tree, rendered bytes, actions, checks, policy, environment, operator and rollback owner. Distinguish the existing accepted delivery. |
| Works card · 1B | List all five package IDs, intended stable versions, highest reachable stable tag and target, predecessor constraints, test and consumer inventory, archive/symbol policy and older-reader exclusion. Ask which applicable policy permits this exact pre-parity scope given the November publication rule. |
| Builds card · 2B | Bind the enforcing revision, trusted check identities, issuance order, exact ordinary CI, version, original artifact transport and rechecks, create-only rule, draft refusal, switch owner, revocation and stop conditions. |
| CiCd card · 3B | Bind renderer, setup, delivery proposal, all seven pins, exact manual selectors, permissions, SDK preservation, automatic CI, evidence route, nightly and delivery holds, transition and rollback. |
| Three inert cards plus mutated copies | Check schema and purpose, distinct decision IDs, role and principal authority, shared run/digests, decision and approver references, UTC decision and validity window, revocation reference, dependencies and actions. Reject duplicate roles, mixed products or deliveries, expired or withdrawn decisions, missing fields, scope expansion and replay. No simulated record can authorize anything. |
| Missing proposed revision, enforcing pin, operator or other protected input | Return a gap list per role, leave the set pending and stop. Never invent references, signatures, versions, future artifact hashes or approval dates. |

Review each field against the [shared decision record](../../../../../docs/implementation/story-13-18-release-approval-request.md#shared-decision-record) and repeat the [Builds decision tests](story-enforce-create-only-works-releases-with-artifact-reuse.md#verification) with inert records. Verify that changing one proposal hash invalidates all three. Supply the unsigned set or exact gaps for [13.18 reassessment](../epic-qualify-the-works-registry.md#reassess-1318). Only the protected process can supply actual decision fields. Keep policy review separate from future action records and issued job results.

## References

- Parent — [Epic 13 release dependency](../epic-qualify-the-works-registry.md#release-dependency)
- Forms — [shared envelope](../../../../../docs/implementation/story-13-1-approval-templates.md#shared-envelope), [release card](../../../../../docs/implementation/story-13-1-approval-templates.md#purpose-specific-request-cards)
- Current disposition — [blocked 13.18 result](story-qualify-works-package-inputs-independently-of-the-race-result.md#decision-for-readiness)

## Notes

Reuse the existing request, hashing, role checks and refusal fixtures. Do not build another approval system or fill the reference templates in place. The three role holders may review the same selection in parallel. Each must authenticate separately. A policy decision cannot supply later action permission or Works, Platform and EventStore acceptance.

High risk. A coherent but obsolete set can pass internal consistency checks. Also replace all three cards together with a prior selection and compare against the independently selected current proposal.
