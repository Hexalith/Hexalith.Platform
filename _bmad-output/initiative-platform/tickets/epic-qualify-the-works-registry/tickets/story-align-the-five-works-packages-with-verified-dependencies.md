---
id: 25
type: story
title: "Align the five Works packages with verified dependencies"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-02, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-18-release-decision.md, docs/implementation/story-13-18-release-approval-request.md, docs/works-host-parity.md, docs/contracts/candidate-and-attachment-policy-v1.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-rehearse-the-released-registry-binding-offline-result.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-stage-the-immutable-works-product-for-package-checks-result.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-recheck-works-compatibility-with-audited-inputs-result.md]
after: [22, 24]
refined: true
hitl: false
risk: high
---

# Align the five Works packages with verified dependencies

## Description

Works uses the Builds handoff to evaluate EventStore 7.6.0 and verify one audited product. CiCd receives the selected graph, action and evidence or an explicit blocker.

Use [13.24 artifact reuse](story-enforce-create-only-works-releases-with-artifact-reuse.md) and [13.22 compatibility](story-recheck-works-compatibility-with-audited-inputs-result.md). The existing G5 result used EventStore 7.4.0 with the adopted YamlDotNet 18.1.2 fix. The current Works source and package versions disagree. Evaluate 7.6.0 first. No version is preapproved for adoption.

## Requirements

- **E13-REQ-01 — Reuse** WHEN assessing EventStore 7.6.0, Works shall verify the provenance and required behavior of the stable Gateway and Server pair against its exact producer.
- **E13-REQ-01 — Alignment** WHEN preparing the Works product, Works shall reconcile every declared, restored and loaded dependency with the reviewed graph.
- **E13-REQ-01 — Package scope** WHEN staging the product through Builds, Works shall verify the five manifest packages together on one immutable selection.
- **E13-REQ-02 — Compatibility** WHEN the audited restore succeeds, Works shall repeat both reader directions and both start sequences on the selected binaries.
- **E13-REQ-06 — Refusal** IF provenance, behavior, audit, dependency identity or coverage is incomplete, THEN Works shall withhold the graph with the responsible owner and missing proof.
- **E13-REQ-06 — Exclusion** IF the historical reader loses authorization or required types, THEN Works shall require fleet exclusion before a new writer.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Follow [implementation inputs](../epic-qualify-the-works-registry.md#implementation-inputs). Keep product and later test coordinator distinct. No shipping pin changes, audit bypass, source fallback, live sidecar, writer clearance or release. Leave actual stable adoption and exact-source CI to 13.14–13.15.

## Verification

| Input | Expected check |
| --- | --- |
| Local tag `v7.6.0`, signed archives, producer evidence and dependency closure | Verify tag target, commit/tree, package hashes, metadata, actual loaded SDK and catalog/tool identities independently. Reuse [13.9 gateway and storage checks](story-observe-gateway-effects-and-test-archive-ownership-result.md) for restricted human access, observations and version-bound status ownership. Compile live-only checks without execution. Record outstanding G1 and AD-26 evidence. Markers alone or absent trusted provenance cannot establish reuse. |
| Isolated Works successor on the selected Builds catalog | Match both props, EventStore gitlink, source-debug manifest, revision markers, consumer validators, serializer source/package pair, published tool and retained Platform reference. Check the real audited restore including IntegrationTests. Preserve the 18.1.1 NU1903 refusal and catalog 18.1.2 correction. Reject missing advisories, overrides, same-label DLL swaps and mismatched source/package pins. |
| Historical and selected readers, full clean copies | Repeat four frozen shapes, eleven additions, catalogs, validators, six incomplete fences, six occurrence vectors, protected ingress and all 20 intents on both starts. Retain the expected old-reader incompatibility. Require the 31 G5 verifier tests and 15 policy, 22 golden and four harness-refusal rows plus any reviewed additions, zero skips. |
| Isolated Works action entry | Exercise the composite with `python3 -IB`. Reject the old action digest, a changed verifier and a stale pending request. Rebind the new inputs before retry. |
| Independent product and changed coordinator through the 13.24 path | Verify the exact named inventory, five primary packages, five symbol archives, DLL/PDB and provenance, five independent package-only consumers and restore graphs. Recheck the [13.11 joined binding](story-rehearse-the-released-registry-binding-offline-result.md) in both modes. Keep the 919-case fixture as a control. Explain every successor inventory delta. A second pack, substituted coordinator or mixed ledger fails. |
| Missing capability, untrusted archive or unavailable graph | Report the smallest required owner correction or successor and stop the handoff. No implied downgrade, release request or silent use of disposable feeds. |

Reuse the [13.22 rehearsal](story-recheck-works-compatibility-with-audited-inputs-result.md#implementation-notes) and [13.20 preparation suite](story-stage-the-immutable-works-product-for-package-checks-result.md#reproduction-and-handoff-to-1321) on reviewed successor inputs under [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). Run from the isolated Works root with a clean candidate. Include staging discovery in the package suite.

```bash
python3 -B -m unittest discover -s scripts/tests -p 'test_verify_registry_g5.py' -v
python3 -B scripts/verify-registry-g5.py --offline --candidate "$(git rev-parse HEAD)" --output "$TMPDIR/g5"
```

## References

- Parent — [Epic 13 release dependency](../epic-qualify-the-works-registry.md#release-dependency)
- Baselines — [EventStore inspection](../../../../../docs/implementation/story-13-18-release-decision.md#evidence-checked-locally), [dependency adoption](story-recheck-works-compatibility-with-audited-inputs-result.md#final-result-for-readiness)
- Handoff — [CiCd integration](story-render-manual-works-qualification-on-main-with-parity-held.md)

## Notes

Reconcile the G5 port, staging suite and current delivery before changing anything. Reuse `scripts/verify-registry-g5.py`, `scripts/registry-g5/Probe.cs`, `scripts/verify-package-inputs.py`, the existing packer and package validators. Adopt `python3 -IB` at the Works package composite entry, preserving child isolation. Recompute the action, verifier, manifest and pending request digests. Give CiCd the exact proposed tree, graph, version basis, action and test inventory. Rebind the final product if rendering changes it.

High risk. Mixed references can conceal an older Gateway. Also prove a correctly labelled Server paired with a different producer fails before handoff.
