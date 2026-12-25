---
id: 37
type: story
title: "Clear the Tenants checks for retained publication"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R11, R15]
invariants: [C1, C2, C3]
context:
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - checks/reference/README.md
  - checks/reference/registry.json
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-define-the-check-suite-contract-and-own-the-reference-suites-plan.md
after: [36]
refined: true
hitl: true
risk: high
---

# Clear the Tenants checks for retained publication

## Description

Platform and Tenants use the EventStore decision to resolve the three outstanding reference checks. The publication workflow receives complete validated suite packages without claiming hosted execution.

## Requirements

- **R11 — Lifecycle.** Platform shall map `tenant-management` to a non-empty check using the Tenants-reviewed run-scoped flow from 4.36.
- **R15 — Positive coverage.** The Tenants owner and Administrator shall record the authorized positive `global-administrator-management` scenario without granting synthetic clients administrator or cross-tenant rights in any environment.
- **R11 — Read.** The Tenants owner shall identify an authorized read-only `tenant-read-smoke` against the designated synthetic tenant.
- **R11 — Inventory.** Platform shall record the owner, source location, stable check IDs, surfaces, smoke cadences and exact mappings of each required non-empty critical-flow and production-safe smoke suite.
- **R11 — Package.** Platform shall provide 4.12 with immutable digests of the exact byte- and schema-validated packages for Parties, EventStore, Tenants, Memories and McpCli.
- **R11 — Refusal.** IF any suite is empty or lacks an owner, source, required positive coverage, valid package or complete mapping, THEN the publication workflow shall refuse publication.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — isolation.
- This is the prepublication part of 4.11. Its built plan and hosted evidence obligation stand. Keep all original declarations. A denial check cannot stand in for positive coverage. Never grant a suite administrative credentials.
- If the required positive case has no authorized route, return the precise gap to Tenants, EventStore and the Administrator. Keep the affected mapping blocked.

## Verification

| Case | Input | Expected result | Check |
| --- | --- | --- | --- |
| R11 | All declared flows and smokes | Five validated packages with full coverage and immutable identities | Review actual Builds package, validation and coverage output |
| R15 | Denial-only case or unresolved tenant read | Publication withheld | Check registry and owner disposition |
| R11 | Missing mapping | Coverage refusal `HXS006` | Inspect the Builds coverage result against the retained inputs |

Verify: The publication reviewer can run Builds coverage over the real registry, declarations and exact packaged bytes and resolve every required check. The trusted executor later supplies served-release evidence to 4.11.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Decisions — [Staging realm sequence](../staging-sequence.md#story-419-staging-realm)
- Prepublication checks — [README.md](../../../../../checks/reference/README.md)
- Declared blockers — [registry.json](../../../../../checks/reference/registry.json)
- Existing suite scope — [story-define-the-check-suite-contract-and-own-the-reference-suites-plan.md](story-define-the-check-suite-contract-and-own-the-reference-suites-plan.md#tasks--acceptance)

## Notes

- High risk because publishing a release without usable tenant checks would leave a required access path untested.
- Additional check — compare the published suite digests with the accepted package inventory before accepting any release-bound realm input.
- Hold publication for the [4.36 owner evidence and flow review](story-obtain-the-eventstore-staging-admission-predicate-result.md#437-publication-checks). Builds refused coverage with HXS006. Positive administrator coverage and a safe fixed-tenant read also remain open. The [local 4.36 flow](../local-owner-evidence-s436.md) is a separate proposal. Keep all three mappings empty pending review.
