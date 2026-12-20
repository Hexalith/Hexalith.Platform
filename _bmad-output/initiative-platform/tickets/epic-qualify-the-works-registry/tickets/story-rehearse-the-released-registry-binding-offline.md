---
id: 11
type: story
title: "Rehearse the released Registry binding offline"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/candidate-and-attachment-policy-v1.md, eng/tuple-source-preparation.md, docs/package-catalog-qualification.md]
after: [6, 9, 10]
refined: true
hitl: false
risk: high
---

# Rehearse the released Registry binding offline

## Description

**Offline engineering only**

**Repository owner** · Platform · package tooling and EventStoreHost with Builds, Works and EventStore

The prebuild and launcher consume the same rehearsed owner packages and private authority so the standalone exercise can run without sibling fallback.

Requires [13.6 · Connect the confidential host and gateway privately](story-connect-the-confidential-host-and-gateway-privately.md), [13.9 · Observe gateway effects and test archive ownership](story-observe-gateway-effects-and-test-archive-ownership.md), [13.10 · Prove Works compatibility and supply caller cases](story-prove-works-compatibility-and-supply-caller-cases.md).

## Requirements

- **E13-REQ-01 — Binding:** The Release launcher and prebuild shall load the same restricted owner assemblies from the selected package graph.
- **E13-REQ-01 — Parity:** The joined source and package suites shall exercise the same restricted HTTP and startup contracts.
- **E13-REQ-06 — Drift:** IF a required API, producer, revision, archive, authority or intent differs, THEN Platform shall refuse the binding.
- **E13-REQ-06 — Provenance:** The rehearsal shall label every disposable feed result nonqualifying.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Use inert fixtures in isolated copies. No provisioning, listeners, live tests, package publication or activation. Keep Story 13.2 and Step 5b on hold.

## Verification

| Input or condition | Required observation |
| --- | --- |
| Isolated EventStore then Works package feeds, no sibling resolution | Restore the selected Gateway and Server plus matching Works.Server and Contracts. Verify source metadata, package closure, static and generated imports, writer and actor assembly hashes. |
| Joined source versus package-only Release | Exercise real HTTP routing, body binding, all command cases, status, pages and exactly one gateway registration. Compare all 20 intents and catalog digests. |
| Old SDK, absent Works policy, missing compile symbol, stale lock, missing authority or lost joined test | Fail the requested build or startup and CI check. No silent source fallback, disabled test or default enrollment. |
| Normal non-Registry builds | Unchanged default client selection and workload behavior. No shipping pins or generated files changed by rehearsal. |

Verify by running the following checks from Platform under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). New commands and suites are deliverables of this ticket or its prerequisites.

```bash
python3 -B eng/rehearse_works_registry_packages.py --works-root "$WORKS_ROOT" --eventstore-root "$EVENTSTORE_ROOT" --output "$TMPDIR/rehearsal"
python3 -B -m unittest discover -s eng -p 'test_rehearse_works_registry_packages.py'
for check in verify_sdk_gates verify_catalog_builder verify_owner_package_lock_reader
do
  python3 -B "tests/catalog-builder/$check.py" --builds-root "$HexalithBuildsRoot" --evidence "$TMPDIR/$check"
done
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), Platform AD-6 and AD-14
- Acceptance — [Story 13.1 verification](story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
- Scope — [Proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md) and [readiness checks](../../../../../docs/implementation/story-13-1-readiness.md)

## Notes

Adapt the existing manifest packers and Works candidate feed switches. Add an offline rehearsal command in Platform that consumes exact isolated exports of both successors, restores before packing, builds disposable feeds and checks actual imports. Reuse `WorksRegistry.props`, `WriteWorksRegistry` and the Identity joined tests. Resolve source-only linked enrollment access for package mode. Keep the clean Works product gitlink for deployment identity. Bind the writer to the same Works.Server bytes as the actor.

Implement missing Builds catalog support for Works.Server alongside Contracts, scoped owner-lock generator and reader coverage, catalog checks and CI class selection in isolated successors. Do not rely on the current Works-absent lock or file-existence checks. Keep release pins for the adoption ticket. No edits to generated locks or delivered workflows by hand. Preserve source-mode checks and make absent package-mode coverage fatal.

Reuse the preparation from `eng/check-works-registry-owner.sh` without its live diagnostic. Build Works IntegrationTests in Release, export `WorksRegistryOwnerRoot`, `WorksRegistryOwnerBin` from that build, `WorksRegistryOwnerRevision` from that checkout, `HEXALITH_PLATFORM_ROOT` and the verified Builds tool root. Compile the conditional Works tests with `HexalithWorksRegistryQualification=true` and run only `WorksRegistryStartupTests` from that assembly. Require all five existing startup cases plus new positive joined cases separately. Never invoke Live or explicit suites. Retain the package and source selection report for the owner CI rehearsal.

High risk. A green joined build can mask missing package code. Also remove the sibling exports before loading the package consumer.
