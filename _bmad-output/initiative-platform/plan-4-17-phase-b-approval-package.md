---
title: 'Prepare Platform 4.17 Phase B for owner sign-off'
type: chore
ticket: ''
created: '2026-12-14'
status: built
baseline_revision: '825c88b78163fa61e989c6bacbf76b5fe3b57d28'
route: oneshot
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - docs/implementation/story-4-17-next-candidate-intake.md
  - docs/implementation/story-4-17-phase-b-attempt-manifest.draft.json
  - references/Hexalith.EventStore/_bmad-output/initiative-eventstore/solution-design-story-5-7-path-c1.md
  - references/Hexalith.EventStore/_bmad-output/initiative-eventstore/tickets/epic-tenants-and-administrators-are-protected-by-fail-closed-boundaries/tickets/story-accept-production-dapr-parity-on-the-bound-path-c1-profile.md
  - references/Hexalith.EventStore/deploy/dapr/qualification/README.md
---

<frozen-after-approval reason="user-scoped preparation through sign-off readiness">

## Intent

**Problem.** The 4.17 draft binds the broker baseline, but the owner-selected Path C1 workload, physical stores, guard, proof custody and restore inputs required by EventStore 5.7 remain unresolved.

**Approach.** Retain the draft as a blocked review input, add the missing owner-bound fields and write the companion sign-off package. Success means the owners can tell which exact bytes and decisions they must supply, which split the current material establishes, and which same-profile evidence must be produced before acceptance. End with preparation and offline verification. Rehearsal, deployment, migration, live probes, signing, profile selection and acceptance remain outside this task.

</frozen-after-approval>

## Implementation Notes

Documentation-only change. The risk is high because accepting a mismatched runtime, guard or trust boundary could misrepresent authorization and durable isolation. Exact owner values are package inputs. Preparation can complete with those fields open and execution disabled. The user authorized working in the existing dirty checkout while preserving existing work.

Updated the draft's 4.28 predecessor status and added value-free owner binding fields. The companion package records the 5.16 split, observed reference render gap, Path C1 decision and same-profile evidence requirements. Read-only Teams, Outlook and GitHub searches did not identify a Phase B owner thread or sign-off from Lifecycle or Security. Their requests are recorded in the package for review.

Offline checks matched the protected baseline blocks, Phase A config/workflow, 4.5 lock/record, v2 lock, Builds publication, verifier and design source bytes. The environment Component writer run used `test_chart.graph()`, `test_chart.fixture_values()` and `environment_components.render_components()` in namespace `reference` and confirmed the negative reference result quoted in the package. EventStore's exact pinned verifier commit passed all ten offline receipt tests in a disposable checkout and rejected the approval draft as an invalid receipt with exit `2`.

## Plan Change Log

## Review Triage Log

| Finding | Verdict and correction |
| --- | --- |
| EventStore source links depended on the advanced local submodule | Medium, corrected with immutable upstream source links. The Platform gitlink remains outside this slice. |
| Signature subject was ambiguous | High, corrected with a standalone raw-byte payload, external approval record and both authenticated role decisions. |
| Secret references could resolve through the wrong store | High, added explicit OpenBao store binding, bootstrap-only exception and overlay scope checks. |
| 5.7 parity controls and change control were implicit | High, added invocation, state-role, Kafka/DLQ, health and resiliency checks plus same-slice declarations, tests and operator docs. |
| AC3/AC4 omitted exact revision and rollback outcomes | High, added predecessor, first/later revision, required controls and coupled readback outcomes. |
| AC7 omitted proof lifecycle and carrier controls | High, added the full transition set, issuer separation, renewal, exact-tuple carrier and proof-free readback. |
| AC10 and performance criteria lacked explicit controls | Medium, pinned independent prevention controls and commit latency/contention measurement. |
| Compatibility and restore cases were underspecified | Medium, added 3.18 compatibility, 5.6 migration readback and pre-later-command restore with scheduled work due. |
| Downstream handoffs omitted required evidence | Medium, added Phase A/B packet routing to 4.9 and loaded evidence for 5.8/5.9. |

## Verification

- Parse the revised draft, compare retained Phase A, runtime, Builds, 4.5 and receipt fields with the baseline, and verify available pinned artifact bytes and pinned EventStore verifier sources.
- Check the new package links, unresolved bindings and execution boundary. Review against the EventStore 5.7, 5.16, 5.17, 7.22 and closed Phase B receipt contracts and inspect the scoped diff.
