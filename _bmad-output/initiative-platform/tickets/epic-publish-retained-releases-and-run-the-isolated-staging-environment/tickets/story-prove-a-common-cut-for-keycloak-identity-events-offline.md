---
id: 31
type: story
title: "Prove a common cut for Keycloak identity events offline"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15]
invariants: [C1, C2, C3]
context:
  - infrastructure/identity-event-exporter/README.md
  - infrastructure/identity-event-exporter/evidence/staging-intended.json
  - infrastructure/identity-event-exporter/preflight/README.md
  - docs/contracts/realm-contract-v1.md
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/execution-plan.md
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/solution-design-story-4-19.md
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/measurement-evidence.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-the-isolated-identity-event-measurement-preflight-offline.md
after: [29, 30]
refined: true
hitl: false
risk: high
---

# Prove a common cut for Keycloak identity events offline

## Description

Use the accepted Story 4.29 source contract to reconcile retained admin and user events with independent evidence of membership and session changes on disposable Keycloak and PostgreSQL components. Use the existing Story 4.30 verifier to check the handoff while owner review stays open.

## Requirements

- **R3 — Isolation.** The offline harness shall limit synthetic operations to a disposable realm and its private PostgreSQL store.
- **R3 — Target refusal.** IF a configuration names an existing or out-of-scope target, THEN the harness shall refuse it before contact.
- **R15 — Registration.** WHEN a covered operation begins, Keycloak shall durably register its operation ID and realm generation before any membership or session change.
- **R15 — Continuation.** WHEN work resumes across requests or transactions, the source shall preserve its original registration through completion.
- **R15 — Independent outcome.** The effect reader shall resolve each operation from authoritative membership or session state independently of the event log and exporter.
- **R15 — Reversal.** IF the removal lacks an independent witness, THEN the fixture writer shall refuse the re-add.
- **R15 — Retained reads.** WHEN paging a fixed read-only snapshot, the JPA reader shall resume strictly after each stream’s timestamp and native ID pair.
- **R15 — Common cut.** WHEN both streams reconcile with all registered outcomes through one generation, the source shall seal their shared horizon.
- **R15 — Incomplete proof.** IF registration, an outcome, correlation or either stream remains unproved, THEN the source shall withhold advancement beyond the last proved horizon.
- **R15 — Contradiction.** IF a closed range contradicts the expected events for a witnessed outcome, THEN the verifier shall report a coverage failure.
- **R15 — History loss.** IF the source resets or sealed history changes, THEN the reader shall invalidate continuity from the prior baseline.
- **R15 — Replay.** The offline verifier shall reproduce each cut or refusal from digest-bound sanitized evidence.
- **R3 — Evidence integrity.** IF a required record is missing, altered or from another fixture, THEN the verifier shall refuse replay.

## Invariants & Boundaries

- C1 — Module ownership. Keep the provider integration under infrastructure. Leave Platform composition, existing realm providers and the accepted exporter unchanged.
- C2 — Evidence scope. Exercise Keycloak 26.6.4 and PostgreSQL 15.15 through disposable offline component tests using the [confirmed pins](story-prepare-the-two-stream-identity-event-exporter-candidate-offline.md#confirmed-offline-build-inputs). The SQLite model supplies comparison cases only.
- C3 — Isolation. Use one ordinary non-admission group, its witnessed removal and re-add, fresh OIDC browser login and RP-initiated logout. Exclude real identities, shared or existing realms, hosted services, real credentials and Story 4.14 resources.
- Produce source evidence for preflight rows 2, 4 and 5 only. Owner sign-off, the S3 adapter, checkpoint publication, monitor appointment, deployment, measurement and ratification are outside this story. Preserve the [preflight holds and downstream gates](story-prepare-the-isolated-identity-event-measurement-preflight-offline.md#invariants--boundaries).

## Verification

| Case | Input or condition | Expected observation | Check |
| --- | --- | --- | --- |
| R3 — Scope | Compare a fresh fixture with configurations naming an existing or foreign realm. | Only the new fixture runs. The writer is fixture-scoped. Event and effect readers have read-only access. Rejected cases make zero connections. | Inspect the local target log and permissions. Compare effective user, admin and admin-detail storage and filters with the pinned declaration. |
| R15 — Registration | Pause each provider path before mutation. Interrupt an event write after the effect commits. | An independent transaction already sees the registration before mutation. The interrupted write stays pending in that generation until reconciled. | Read the committed registration and unchanged state before release. Reopen the reader after interruption and check the same operation ID. |
| R15 — Outcomes | Remove, observe absence, re-add, observe membership, log in and log out. Include rollback, no effect, error and secondary events. | Each operation joins its own independently witnessed outcome to the declared event types, projections and multiplicities. Both halves of the reversal are visible. | Compare the predeclared operation map with membership and session evidence and retained admin and user records. |
| R15 — Ordering | Delay the older removal event across rotation. Commit a newer login. Resume a request and complete asynchronous and error writes in separate transactions. | The pending operation keeps its original generation and age. No newer proof crosses the gap. After resolution, each registered write appears in its own generation. | Compare the cuts before and after releasing the delayed writer under concurrent commits. |
| R15 — Paging | Commit a later write between tied pages of two on a PostgreSQL repeatable-read snapshot. | Each eligible key (instance, realm, stream, native ID) occurs once. The later write waits for its own cut. An unresolved tie group holds the horizon. | Check exclusive cursor continuation in both streams. Reopen the sealed range and compare keys and cut digests. |
| R15 — Quiet interval | Repeat with one quiet stream and then with both empty. | A closed baseline, epoch, both cursor ranges and independent outcomes establish one common cut. Silence alone cannot close it. | Repeat with one stream’s proof missing and verify no advance. |
| R15 — Refusals | Try an unwitnessed re-add, ambiguous join, unresolved timeout, unregistered writer, late change to a sealed range, reset or retention loss. | Refuse the unsafe reversal or hold the last proved cut as historical. Record the exact gap. A proved missing mandatory event fails coverage. | Exercise each case separately. Contrast a pending write with a witnessed commit missing its event in a closed range. |
| R15, R3 — Handoff | Rebuild the provider and replay the evidence in fresh disposable scratch. Remove, alter or swap one record across fixtures. | The valid replay reproduces the cuts and refusals. Each invalid replay stops. The report identifies build, provider, hook, database and settings digests, covered paths and exclusions. | Follow a documented offline command under `run-with-temp`. Compare the sanitized ledger and report independently. |
| R3 — Boundaries | Repeat the [five offline checks](../../../../../infrastructure/identity-event-exporter/preflight/README.md#usage-and-verification). | Accepted bytes and ten pins match. The real draft still has 12 gaps, pending appointment and placement, null digest and maximum, false readiness and empty authorization. | Confirm all 30 fixture verdicts, all 17 outstanding access checks, zero live checks and unchanged holds. |

Verify: Replay a delayed removal followed by a newer login. Confirm that neither stream advances past the gap until both streams and the effect witness agree, then reproduce the same cut from sanitized evidence.

### Evidence for owner review

Return a versioned source report with a reproducible build and replay recipe, immutable artifact and evidence references, synthetic scope, source inventory and per-path results. Use the same producer list for effects and common cuts. Follow the [preflight evidence format](../../../../../infrastructure/identity-event-exporter/preflight/README.md#preparing-binding-evidence-and-the-appointment) for `producer:removal`, `producer:witnessed-re-add`, `producer:login` and `producer:logout`.

Index the seven cases under `request-continuation`, `tied-pages`, `pending-and-late-writers`, `async-and-error-transactions`, `concurrent-commits`, `quiet-and-empty-cuts` and `reset-and-retention-loss`. Identify any uncovered hook or transaction explicitly. Missing provider proof keeps the affected claim open. Fixtures cannot clear an attempt binding.

Retain only synthetic aliases, sanitized projections and digests. Keep raw representations in private scratch. Wait for child processes before cleanup. The Administrator retains source and identity-policy review in Story 4.30.

## References

- Parent — [Epic 4 isolation and identity](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Provider — [Source owner handoff](../../../../../infrastructure/identity-event-exporter/README.md#source-owner-handoff) and [staging intent](../../../../../infrastructure/identity-event-exporter/evidence/staging-intended.json)
- Isolation — [Realm and principals](../../../../specs/spec-identity-event-capture-lag-measurement/execution-plan.md#realm-and-principals) and [v1 event settings](../../../../../docs/contracts/realm-contract-v1.md#exchange-and-session-settings)
- Design — [Effect and common-cut contract](../../../../specs/spec-identity-event-capture-lag-measurement/solution-design-story-4-19.md#integration-and-data-flows) and [event accounting](../../../../specs/spec-identity-event-capture-lag-measurement/measurement-evidence.md#what-counts-as-one-event)
- Preflight — [Owner evidence before freeze](story-prepare-the-isolated-identity-event-measurement-preflight-offline.md#owner-evidence-before-freeze) and [Administrator review](../administrator-review-s430-measurement-preflight.md#reconciliation-of-all-twelve-technical-bindings)

## Notes

- Risk is high because a missed removal could make an incomplete event history appear safe.
- Additional check — Compare two runs ending with identical group membership. Only the run with a witnessed removal and re-add may report both effects.
