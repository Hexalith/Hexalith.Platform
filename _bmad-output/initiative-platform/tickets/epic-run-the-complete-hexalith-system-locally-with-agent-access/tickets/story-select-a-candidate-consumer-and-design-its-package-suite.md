---
id: 13
type: story
title: "Select a candidate consumer and design its package suite"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R3, R5, R9, R10, R11, R16]
invariants: [C1, C2]
context:
  - docs/contracts/candidate-and-attachment-policy-v1.md
  - docs/contracts/test-environment-v1.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-prove-candidate-artifact-identity-in-ci-evidence-result.md
after: [1, 2, 3, '1.4', '2.2']
refined: true
hitl: false
risk: medium
---

# Select a candidate consumer and design its package suite

## Description

Select one consumer for implementation. Evaluate **Hexalith.Memories first**. It has a real ingest-and-search flow, four mapped services and a declared source test. It has no eligible candidate profile today. Produce a reproducible design and an offline check in Platform. Defer product changes, enrollment and live proof to the following stories.

## Requirements

- **R3 · Selection.** WHEN reviewing direct owners, the maintainer shall record an eligibility matrix at exact commits covering declaration, test entry, real service flow, Platform identity, package boundaries, required consumers and protected CI feasibility.
- **R11 · Exclusions.** IF a proposed path uses Parties, Projects or EventStore’s hosted baseline diagnostics as the candidate, THEN the check shall reject it before ranking.
- **R5 · Inputs.** WHEN evaluating Memories, the check shall distinguish the owner’s committed source from the Platform-pinned release, the Builds catalog and the actual tool selection.
- **R3 · Suite.** WHEN selecting a design, the maintainer shall specify a separate tracked test project with one named package profile, a measured Release entry and a repeatable success and refusal against real isolated services.
- **R10 · Test identity.** WHEN defining the suite, the maintainer shall specify the exact declaration, configuration inputs, nonempty stable required IDs, native report mapping, digest inputs, timeouts and expected outcomes.
- **R5 · Inventory.** WHEN tracing transitive dependencies, the maintainer shall map each consumed artifact to its owner, kind, version source, candidate project or released pin, build order, archive or image proof, entry assemblies and required load roles.
- **R16 · Generic client.** IF the design relies on a legacy CLI, private MCP host or newly granted agent eligibility for load proof, THEN the check shall refuse it.
- **R9 · Feasibility.** WHEN selecting a consumer, the maintainer shall give a reproducible test and owning repository for each change needed to achieve the complete mapping under the protected workflow.
- **R11 · Stop.** IF no allowed consumer has a demonstrated implementation path under v1, THEN the maintainer shall leave selection blocked with the specific unsatisfied condition.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. The [epic decisions](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#candidate-qualification) apply throughout.
- Distinguish **eligible for implementation** from **eligible to accept evidence**. The first requires a feasible design with reproducible checks. The second requires the live decision. A list of unassigned gaps cannot pass selection.
- Keep Memories’ `functional-retention` source/Python profile intact. The proposed `platform-candidate` profile uses MTP and TRX. Plan a synthetic ingest followed by a search for the new item and a separate denial or isolation check. Use only declared operations, runner endpoints and private credentials. Specify equivalent owner-declared behavior if another consumer wins.
- If Memories cannot meet a hard constraint, record the reason first. Apply the same matrix to a permitted alternative such as Tenants. Never silently reroute to another owner. A missing workflow or proof producer already assigned to a later story is a delivery dependency.
- Keep technical-module source/debug evidence Platform-rooted. Distinguish the caller repository, exact candidate checkout and Platform composition identity. Prove the package root can honor all three. No standalone module AppHost counts.

## Verification

| Case | Input | Required observation |
| --- | --- | --- |
| R3, R10 · Owner comparison | Compare the exact main manifest with the released snapshot. Evaluate the proposed package entry in an isolated copy. | Inventory reports the existing profile as source-only. Show a distinct selectable entry, finite budgets, required IDs and a test-by-test mapping. Demonstrate rejection of an empty set or source alias. |
| R5 · Selection | Replay the proposed dependency graph using only direct references. Vary the Platform pin, a package boundary and the declaration in turn. | Report each mismatch by name. Identify how to admit only a verified active declaration through selection and replay while preserving other release snapshots. |
| R5, R16 · Coverage | Remove a service, a transitive library, a gateway or reader consumer, the McpCli load or the test entry. Try a frozen CLI. | Each mutation fails by ID. Every proposed load names a real execution path. A restore, generated manifest or dummy load cannot fill a cell. |
| R9, R11 · Decision | Repeat the check at identical inputs, then exclude all feasible owners. | Same selection and ordered inventory on repeat. No match leaves the work blocked. No live authority or acceptance record is created. |

Keep the decision and a runnable replay command in the story result. Put the versioned inventory, check and negative cases in a dedicated Platform engineering directory referenced by that result. The next story must be able to build the suite from these inputs without guessing which artifacts or tests count.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [blocked candidate result](story-prove-candidate-artifact-identity-in-ci-evidence-result.md#consumer-decision).
- Architecture — [AD-4, AD-5, AD-10 and AD-11](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md) and [real-service acceptance](../../../acceptance-criteria.md#r26--real-service-integration-tests-locally-and-in-ci).
- Contracts — [candidate mapping](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md#candidate-revision-and-gated-decision) and [artifact production](../../../../../docs/contracts/test-environment-v1.md#candidate-artifact-production).
- Owner — [Memories declaration at the observed main revision](https://github.com/Hexalith/Hexalith.Memories/blob/a3e72d37149838834c89703927538691d4221887/module/hexalith.module-manifest.v2.json).

## Notes

- Medium risk. A wrong selection wastes cross-repository work. Refresh these observations on pickup and retain the original comparison.
- On 2026-12-27 Memories main `a3e72d37` selected Builds `4abb3245` (6.25.0) and Platform `986d16de` (6.24.3 tuple), with no committed local tool manifest. Platform selected Memories `a198050c` (4.3.0). Compare bound stream read, bound command and workload issuer inputs. The release manifest cannot stand in for the candidate.
- Check `CompositionDeclarationClosure` snapshot equality, `CandidateRelease` tracked project and private feed rules, `PlatformCandidateProof` and `PlatformServerBindings`. Trace server, domain, clock, telemetry, Contracts, EventStore, EventStoreExtensions, all other consumed libraries, tools and the measured test. Resolve non-packable `AccessTelemetry.Contracts`, referenced by three services and absent from the pinned catalog. Never drop it to make the inventory fit.
- The pinned McpCli marks Projects, Parties and Tenants Contracts. Establish genuine Memories consumption by the run-scoped client and distinguish the private reader from the gateway. Check the actual extension set. Where a path does not exist, use a disposable experiment to show a feasible change or reject the design. Keep all probes under `run-with-temp`.
