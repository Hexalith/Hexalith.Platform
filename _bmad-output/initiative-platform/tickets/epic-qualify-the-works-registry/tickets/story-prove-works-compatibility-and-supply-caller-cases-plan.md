---
title: 'Prove Works compatibility and supply caller cases'
type: feature
ticket: 10
created: '2026-12-20'
status: draft
baseline_revision: '56ec483194a6efc7481c750fb8d1a88c7e24e5c7'
route: full
route_source: auto
risk: high
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/candidate-and-attachment-policy-v1.md, docs/contracts/realm-contract-v1.md, _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md, ../works/docs/work-tree-shape-guard.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E13-REQ-01, E13-REQ-02, E13-REQ-06, INV-1, INV-2, INV-3, INV-4

Malformed commands can masquerade as policy denials. Supply reusable typed caller cases and independently test compatibility of the selected Works writer against the historical reader.

## Boundaries & Constraints

**Always:** Preserve INV-1 authority, INV-2 deployment guards, INV-3 value-free evidence and INV-4 Works topology ownership. Use inert isolated copies and exact source identities.

**Never:** Change domain semantics, frozen fixtures, CI or dependencies. No credentials, listeners, provisioning, live dispatch, publication, activation or race. Leave 13.11 package rehearsal and 13.12 caller execution separate. Keep 6.1 in progress, 6.2 and 13.2 on hold, Step 5b NO-GO.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected behavior | Failure handling |
|---|---|---|---|---|
| E13-REQ-01, INV-4 | Each isolated start | Proposal 1 tenant, q131-s1 or q131-s2, subject and message identities | Create, assign and claim task, create separate parent, request one child at work-tree/registry | Reject identity or state mismatch |
| E13-REQ-01, INV-1 | Public policy | 20 concrete types, parented Create, wrong targets | Four allowed intents, sixteen excluded, six protected legs denied | Reject address before payload access and private shapes before dispatch |
| E13-REQ-02, INV-2 | Two binaries | Four additive shapes and eleven additions | Old bytes survive, old reader drops authorization and lacks additions | Exclude old readers |
| E13-REQ-06, INV-3 | Drift | Bad source, missing vector, incomplete fence or unexpected result | Withhold clearance | Nonzero exit with sanitized source and check IDs |

</frozen-after-approval>

## Code Map

Paths below are relative to Works. Reuse Server's RegistryUiCommandPolicy, RegistryEffectEvidence.Translate and the pure replay pattern in WorkTreeAggregateTests. Compare against host WorksCatalogDeclarations and WorksCatalogAdapters. Use SchemaEvolution corpora, EventStorePayloadSerialization.Options and options-free concrete writers.

## Tasks & Acceptance

- [ ] `src/Hexalith.Works.Server/Aggregates/RegistryUiCallerCases.cs` and case type — supply in-memory factories with explicit expected decisions and exact identity bindings.
- [ ] `tests/Hexalith.Works.UnitTests/RegistryUiCommandPolicyTests.cs` — exercise both sequences, state, address ordering and independent serializer checks for every exclusion.
- [ ] `tests/Hexalith.Works.IntegrationTests/SchemaEvolution/WorkTreeGoldenTests.cs` — verify catalog equality and ordinary ingress refusal for all trusted legs in process.
- [ ] `scripts/verify-registry-g5.py` and `scripts/registry-g5/` — verify source trees, run separate binary readers and writers, check validators, frozen vectors, catalogs, protected ingress and harness refusals. Emit sanitized results.
- [ ] `scripts/tests/test_verify_registry_g5.py` and `docs/work-tree-shape-guard.md` — cover refusal, evidence contents, reproduction and release rerun.

**Acceptance criteria**

- E13-REQ-01 WHEN either start runs offline, every excluded case shall round-trip through its own contract before counting.
- E13-REQ-02 WHEN the candidate reads historical records, absent authorization shall confer no Registry edge.
- E13-REQ-06 IF any required vector, validator, catalog, ingress check or test inventory differs unexpectedly, the driver shall fail closed.

## Implementation Notes

## Plan Change Log

## Review Triage Log

## Design Notes

Pin Works history at `7e7d622e746625ea7df54068b8acf1de0dd7a47a`, tree `c41b46eacf559ff591ef993316c224c1c6badb29`. Record the historical rehearsal's Builds `bfa7787108f7abf82c518681b70740e893147e99` for EventStore 7.0.1 separately from its gitlink. Bind candidate Builds to the selected commit. Preserve all six occurrence vectors and missing-field refusals. Distinguish offline results from final released inputs and CI.

## Verification

Run the [ticket commands](story-prove-works-compatibility-and-supply-caller-cases.md#verification) in isolated direct-only copies under `run-with-temp bash -eu` with SDK 11.0.100 and cached packages. Require full selected inventory and zero skips. Run `python3 -B -m unittest discover -s scripts/tests -p test_verify_registry_g5.py`. Check that changed sources and missing vectors fail with bounded diagnostics. Save sanitized reports outside scratch.
