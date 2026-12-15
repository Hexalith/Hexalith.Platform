---
title: 'Render the Platform 4.17 EventStore 5.16 state-store split'
type: feature
ticket: ''
created: '2026-12-14'
status: built
baseline_revision: 'e9977146823422c270004ae594e18e1f207a38bb'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - docs/implementation/story-4-17-phase-b-approval-package.md
  - docs/platform-apphost-form.md
  - eng/helm-qualification/README.md
---

<frozen-after-approval reason="human-owned intent">

## Intent

The retained 4.5 graph shares a single Redis state component. Platform 4.17 needs an isolated hosted proposal that implements the 5.16 logical bindings before EventStore 5.7 can qualify the loaded topology. Success means an offline render agrees with the pinned 5.16 contract and the approval package records its digest and outstanding owner decisions.

## Boundaries & Constraints

**Always.** Application configuration uses logical Dapr component names. Phase B uses stock PostgreSQL v1 metadata with an actor store for EventStore, an operational store for EventStore and read-only Admin, and a Tenants store. All three are independently scoped with `keyPrefix: none`. One PostgreSQL service can host disjoint data and metadata tables. Credential material remains behind OpenBao references.

**Never.** Cluster access, rehearsal, attempt signature, approved-profile claims, declaration snapshot or pin edits, provider SDK dependencies, or changes to the retained 4.5 graph.

## I/O & Edge-Case Matrix

| Scenario | Input | Expected |
| --- | --- | --- |
| Split | Phase B graph and isolated environment | Exact 5.16 state store types, flags, scopes, names, configuration keys, and resiliency targets |
| Invocation only | Workload without approved state | No state capability scope or state environment key |
| Shared PostgreSQL service | Separate tables, metadata tables, and app grant references | Render succeeds with value-free references |
| Boundary violation | Missing or extra binding, aliased relation or grant, shared baseline | Reject before returning the Component render |

</frozen-after-approval>

## Code Map

- `src/Hexalith.Platform.Composition/PlatformApplicationGraph.cs` resolves enabled workloads. `PlatformDaprBindings.cs` indexes scopes and config by app. `PlatformHostedPublishing.cs` exports the same graph to the chart.
- `eng/helm-qualification/environment_components.py` owns the Component render. The application chart owns Deployments, Configurations and Subscriptions. Its historical `reference-graph.json` is hash-pinned by 4.5.
- `docs/implementation/story-4-17-phase-b-attempt-manifest.draft.json` reserves deployed and signed evidence references. The owner package is the record for this offline proof.

## Tasks & Acceptance

**Execution**

- [x] Add Phase B selection to the shared graph and hosted export. Resolve only the declared/selected EventStore, Admin and Tenants state bindings; reject unrelated state access that lacks an approved disposition. Keep legacy selection available.
- [x] Make the environment writer render exact PostgreSQL v1 Components from value-free target and app grant references, with physical relation isolation and no baseline union. Render scoped, outbound default resiliency policies in the hosted chart using the graph. Use OpenBao for candidate state and Kafka metadata refs.
- [x] Add focused offline checks for the shared C# graph and real Helm and Component renders against pinned EventStore commit `d66002db98ba5147decff3c10739f293bd16a240`. Exercise unsafe targets, scopes and bindings. Retain the synthetic fixture evidence.
- [x] Record render hashes, workload dispositions, read-only Admin credential assumptions and the remaining workload, DBA, Lifecycle, Security, and staging decisions in the Phase B package. Keep signed and live evidence pending.

**Acceptance criteria**

- When Phase B is selected, the shared graph shall emit only the 5.16 state bindings for eligible workloads.
- When the Phase B environment renders, it shall reject a baseline union and overlapping physical tables or conflicting grant declarations.
- When the offline verifier reads the pinned contract, it shall compare the rendered scopes, application settings, and resilient Component targets field by field.
- While owner and staging evidence is pending, the approval package shall retain `BLOCKED_NOT_FOR_EXECUTION`.

## Implementation Notes

- `eventstore-5.16-phase-b` selects the declared bindings in the hosted graph and chart. The synthetic workload set contains the gateway, Admin, Tenants domain and the invocation-only Tenants API.
- The operational PostgreSQL Component disables background TTL cleanup for both consumers. Startup on pre-provisioned tables, per-app OpenBao credential resolution, Admin read-only access and ownership of expired-row cleanup remain pending.
- The offline verifier reproduces the retained graph, values, application manifests and environment Components from local contract bytes. The proof index binds their hashes and source inputs. [Offline proof](../implementation-artifacts/evidence/4-17/phase-b-state-store-split/proof.json)

## Plan Change Log

## Review Triage Log

Review found two high-risk defects, four medium-risk defects and one low-risk defect. All have a focused correction.

| Finding | Verdict and route | Evidence |
| --- | --- | --- |
| Tenants persistence switch | Medium, patch | The retained owner declares `PersistToStateStore` and the pinned owner defaults to ephemeral protection without it. Supply the switch only to the Tenants domain. |
| Admin startup writes | High, patch | Stock PostgreSQL v1 locks and writes the metadata relation during init. Clarify why read-only startup remains blocked and require an approved reconciliation. |
| SQL relation keywords | Medium, patch | The state provider uses unquoted relation names and the identifier regex permits PostgreSQL keywords such as `select`. Reject unsupported identifiers. |
| Kafka literal credentials | High, patch | The provider accepts credential metadata outside the generic denylist. Close the Phase B literal metadata set. |
| Resiliency graph drift | Medium, patch | Neither standalone render verifies exact policy values, and Helm can omit orphaned targets. Validate both. |
| Duplicate rendered YAML keys | Medium, patch | PyYAML discards repeated mapping keys in the default loader. Use duplicate-refusing parsing for the evidence check. |
| Composition producer identity | Low, patch | The source inventory records checkout bytes independently of the executed assembly. Record the observed producer identity and state the attribution limit. |

## Design Notes

Use an explicit Phase B graph so historical Redis behavior and the 4.5 graph digest survive. Admin is currently absent from Platform's retained owner declarations. Use an explicitly synthetic Admin declaration in proof fixtures and record owner approval of its production image, policy, and workload bindings as pending. The operational Component's value-free connection reference needs app-bound OpenBao resolution to enforce distinct database privileges. Offline checks can verify intended grants and isolation inputs; actual credentials, grants, database initialization, and Admin behavior require owner proof.

## Verification

- Run the focused Composition tests with .NET 11 and pinned packages in a disposable artifacts directory.
- Run the Phase B offline verifier and existing Helm tests with pinned Helm 4.2.0 using local contract bytes.
- Verify raw-byte digests and the unchanged attempt authorization boundary, then run `git diff --check`.

**Final result**

- The Release Composition and Dapr binding tests passed with .NET 11 and pinned Builds 6.17.6.
- Pinned Helm 4.2.0 reproduced the application, Component, graph and values bytes. All 40 Helm and Python regression checks passed.
- The raw evidence hashes match the approval package. The attempt draft and retained 4.5 graph match the baseline bytes. All review rows were addressed within this slice.
- The Admin startup conflict and the unresolved owner, staging and signing decisions remain recorded in the approval package. The render boundary remains `BLOCKED_NOT_FOR_EXECUTION`.
