---
epic: epic-test-modules-against-real-services-locally-and-in-ci
date: 2026-12-27
verdict: accepted-with-open-items
criteria: declared
headless: false
---

# Epic 2 retrospective — Test modules against real services, locally and in CI

## Verdict

**Accepted with open items for the Parties reference composition.** Recommend closure to Sofia under the [December 26 owner decision, renegotiation 4][decision]. The runner demonstrated ownership, isolation, finite attachment, retention and cleanup. Isolated tests run first and package integration blocks CI. The approved evidence spans several releases. **Fresh end-to-end qualification on Builds 6.24.3 remains open.**

The [epic’s Done when][epic] includes candidate identity. For Epic 2 that means the policy, descriptor fields, source and tool bindings, and explicit limits on baseline evidence. The [v6 scope][context] assigns proof of the artifacts actually loaded for a candidate to Epic 3. This verdict grants no candidate, release, staging, strict Folders or all-module SM-3 acceptance.

## Epic summary

At Platform `b34cda92`, `tickets.py status initiative-platform` and `find 2.10` show Epic 2 **in-progress**. Of [14 stories][tickets], 2.1–2.9 and 2.11–2.14 are **done**. Only 2.10 is **built** (state **review**). `pending_tickets: []`. Epic 1 is done. No status changed.

Reviewed all 14 plans against the [original criteria][v6], [initiative R4/R5 and R26](../../initiative-platform.md), [success measures](../../success-measures.md), retained records, review findings, [deferred work][deferred] and merge diff. The table maps the epic’s own requirements to the evidence.

| Story | Requirement | What the record establishes |
|---|---|---|
| [2.1](tickets/story-decide-the-candidate-and-attachment-policy-plan.md) | R8 | [Policy v1][policy] binds each decision to its exact source and limits holds to 30 minutes by default and four hours maximum. |
| [2.2](tickets/story-define-the-test-environment-descriptor-and-result-contract-plan.md) | R1, R5, R6 | [Descriptor and result v1](../../../../docs/contracts/test-environment-v1.md) separate ownership, identities, outcomes and cleanup. Review pass 4 records 230 reader cases. |
| [2.3](../../../implementation-artifacts/evidence/2-3/README.md) | R3, R7 | Two concurrent sessions reached readiness with separate ports, storage and state. Each cleaned up its own resources. |
| [2.4](../../../implementation-artifacts/evidence/2-4/README.md) | R1, R5, R7 | Two live owners waited for readiness and required tasks before descriptor handoff. Both inventories ended empty. |
| [2.5](../../../implementation-artifacts/evidence/2-5/live-requalification-20261028/README.md) | R1, R5 | Success cleaned automatically. Three failures retained survivors until explicit cleanup. Bounded retries succeeded and the peer stayed intact. |
| [2.6](tickets/story-attach-a-run-to-a-compatible-environment-plan.md) | R1, R5, R8 | Admission checks compatibility, owner state and CI context. Retrying preserves the deadline. A live hold delays successful owner cleanup. |
| [2.7](tickets/story-withdraw-attached-runs-and-keep-failure-retention-plan.md#sixth-pass-resolution-2026-10-30) | R1, R5 | Expiry or owner stop withdraws active attachments. Withdrawal gives no integration credit. Earlier failures still trigger retention. |
| [2.8](../../../implementation-artifacts/evidence/2-8/focused-hosted-proof-20261108/row-index.json) | R1, R2, R4, R10 | Six rows combine workflow controls and hosted runs. Isolated failure blocked provisioning in workflow tests. [Shared CI][ci] orders unit tests before integration and always finalizes prepared runs. |
| [2.9](../../../implementation-artifacts/evidence/2-9/README.md) | R1, R2, R5 | EventStore and Parties fixtures consumed the descriptor without starting AppHost. The source run verified persisted events and empty cleanup. |
| [2.10][proof] | R1, R2 | The amended matrix below supports reference lifecycle acceptance and the recorded tool decision. |
| [2.11](tickets/story-supervise-attached-runs-and-report-the-missing-lifecycle-producers-plan.md#final-resumed-run-verification-and-delivery-2026-11-12) | R1, R2, R5 | Builds supervised attached work and reported termination. Parties and EventStore supplied collision and expiry checks. Story 2.10 exercised them. |
| [2.12](../../../implementation-artifacts/evidence/2-12/delta-review-20261115/verification.json) | R9 | Disposable Keycloak enrollment tested caller and tenant scope, TLS trust, refusal and cleanup. No labeled containers or private run directories remained. |
| [2.13](../../../implementation-artifacts/evidence/2-13/README.md) | R4 | Hosted run `43771691347` passed source resolution, current tuple and verdict with 565 Composition executions and zero skips. Historical replay lanes retired. |
| [2.14](tickets/story-pin-builds-and-owner-modules-by-released-version-plan.md#L206-L211) | R4 | Released versions and generated locks replaced compiled allowlists. The local closeout recorded 496 executions. [Later hosted evidence](../../spec-unblock-platform-tuple-ci-builds-6-24-3-result.md#L44-L45) covers Platform `239c87ad` on Builds 6.24.3. |

### Story 2.10 and [merged PR #103](https://github.com/Hexalith/Hexalith.Platform/pull/103)

On December 27, `b913180f` and `f48012f5` merged into main as `b34cda92`. The six files record acceptance, correct the matrix revision and add offline checks. The [review][proof] records six fixes and 13 detected evidence mutations. The PR left workflows, pins, gitlinks, the driver and the local campaign unchanged.

The [local campaign](tickets/story-qualify-the-runner-lifecycle-on-the-reference-composition-plan.md#L25-L29) exposed a version mismatch. Builds 6.9.1 failed the last three scenarios with `HXT006`. The owner approved 6.10.0 because it carried the fix and matched the published Parties image’s EventStore version. On December 26 Platform accepted the already-pinned **Hexalith.Builds.Module.Cli 6.24.3** (`f2b7186a`, range `[6.24.3, 7.0.0-0)`) under 2.14. Parties main used that pin. Platform’s Parties gitlink stayed at `20531655`.

| Retained evidence | Original subject | Result and limit |
|---|---|---|
| [December 1 local package run][local] | Parties `ed7cebc8` (local only), Platform `5b2102ec`, Builds 6.10.0 | 9/9 expected verdicts across success, failure, startup timeout, cancellation, collision, owner finish during hold, owner cancellation, attached failure with expiry, and failure then cancellation. Zero flakes or leftovers, foreign resources unchanged. The review reconciled 14 terminal results and 15 issued IDs including one hold-only attachment. |
| [Story 2.8 hosted audits][audit] | Builds 4.44.13. Matrix `42521615234` on Parties `566b9bfc`. Startup and execution cancellations `42526256372` and `42528046681` on `926c1c3f`. | Successful finalizers and empty inventories for five matrix owners and both cancellation owners. No startup durations, override states or observed Dapr identities in these audits. |
| [Normal Parties CI successes][audit] | 6.24.3 runs `51998897303` and `51993378473` | All three package profiles passed on each run. |
| [Normal Parties CI Stage 4 failures][audit] | `51805592357` on 6.23.4, attached startup failure `HXT008`. `51621807991` on 6.23.2, timeout `HXR021`. | Both jobs failed. Cleanup succeeded. The timeout occurred before readiness at 600.34 s on the default 600 s deadline. The fallback label `apphost-start` leaves the precise stage unknown. |

All four normal CI finalizers reported verified empty inventories and zero leftovers. The [audit summary][summary] retains artifact IDs and digests, without independent per-owner cleanup receipt IDs. Dapr prerequisites were CLI 1.19.1 with runtime 1.19.2 locally and 1.19.3 in normal CI. Raw probes were unavailable. The timeout’s catalog and composition remained unpopulated.

**Fresh verification was offline.** All 66 lifecycle tests and `eng/verify-platform-pins.py` passed. All 18 Story 2.8 checksums matched. Five Platform pin hashes, the Builds gitlink and all five catalog/owner-lock hash pairs matched Git. For the timeout, the workflow revision identifies the source input only. GitHub inspection was read-only. No services started, hosted workflows dispatched or artifacts downloaded.

## Outstanding actions

1. **Platform, Builds and Parties** — Keep the live rerun open. The original local commit was unavailable at review. For a separately authorized run, record the exact available inputs and a new nine-row summary. A 6.24.3 Stage 4 failure remains unverified because its failures stopped at Stage 2. Neither gap blocks the [approved scope][decision].
2. **CiCd owner** — Track Parties migration 1.21, including 1.313, 1.314 and 1.320, independently per the [acceptance boundaries][audit].
3. **Epic 3 owners** — Use completed 3.1 for selection, 3.9 for expected versus loaded identities and 3.12 for all-module SM-3 and lifecycle repeats after changes. [Policy v1][policy] requires fresh qualifying CI for each committed merge result at its exact head/base pair and each exact release revision, even for unchanged modules. Local and baseline-only results cannot qualify. See the [Epic 3 tickets](../epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/tickets.toml).
4. **Platform maintainer** — Check the final [PR tuple](https://github.com/Hexalith/Hexalith.Platform/actions/runs/52076066795) and [main tuple](https://github.com/Hexalith/Hexalith.Platform/actions/runs/52076820446) conclusions separately. Both were running at the 07:52 UTC snapshot. The merge alone establishes no CI verdict.

## Environment improvements

Ranked proposals only. No changes applied.

1. **Add the existing offline [lifecycle suite](../../../../eng/lifecycle-qualification/test_acceptance.py) to [tuple CI controls](../../../../.github/workflows/tuple-ci.yml#L232-L241).** [Review Q3–Q5][review] found that totals could hide duplicate scenarios, reused owner IDs and a changed deadline. PR #103 tightened checks. Run them on evidence changes without launching services.
2. **Tighten rerun evidence.** Let the driver check an explicitly supplied approved tuple before startup. Retain per-owner cleanup receipt IDs and distinguish observed startup stages from fallback labels. See [GA-BH-1](../../deferred-work.md#L3673-L3675) and [Q1–Q2][review].
3. **Remove stale guidance.** Replace the copied `6.13.1` in [AGENTS.md](../../../../AGENTS.md#L34) with the [manifest](../../../../.config/dotnet-tools.json) pointer. Link the [historical preparation index](../../../implementation-artifacts/evidence/2-10/README.md) to the [dated decision][audit] so its old in-progress wording cannot be mistaken for current status.

## Optional code follow-ups

- **bmad-agent-dev with Builds and Parties** — Test interrupted attachment receipt attribution, surviving CLI descendants and cancellation ordering before changing behavior. These are [driver follow-ups](../../deferred-work.md#L3677-L3683) and [unverified timing risks](../../deferred-work.md#L2711-L2720).
- **Platform** — Keep failed-run private material cleanup and reference inventory drift on [Backlog 3](../../../backlog/bug-clean-up-failed-run-keys-and-fix-declaration-matrix-count.md). Empty runner inventories alone cannot settle file retention.

## Handoff to Sofia

Use `bmad-agent-po` to validate [Epic 2][epic] against both Done when clauses and the December 26 amendment. Reconcile 2.10’s built/review state with the merged proof, confirm the above carryovers with the owner, then obtain confirmation before closing the epic. Preserve the reference-only scope and separate candidate gates. This retrospective leaves the closure decision and all ticket transitions to Sofia.

[epic]: epic-test-modules-against-real-services-locally-and-in-ci.md
[tickets]: tickets/tickets.toml
[v6]: ../../archive-v6/epics.md#L1300-L1759
[context]: ../../archive-v6/epic-2-context.md
[policy]: ../../../../docs/contracts/candidate-and-attachment-policy-v1.md
[ci]: https://github.com/Hexalith/Hexalith.Builds/blob/f2b7186a7c9e95a74236320d12aa7ef2db4b38e5/.github/workflows/ci.yml#L129-L185
[decision]: tickets/story-qualify-the-runner-lifecycle-on-the-reference-composition-plan.md#L72-L75
[review]: tickets/story-qualify-the-runner-lifecycle-on-the-reference-composition-plan.md#L391-L400
[proof]: tickets/story-qualify-the-runner-lifecycle-on-the-reference-composition-plan.md#L409-L431
[local]: ../../../implementation-artifacts/evidence/2-10/local-6-10-0-20261201/README.md
[audit]: ../../../implementation-artifacts/evidence/2-10/ci-and-tool-acceptance-6-24-3-20261226/README.md
[summary]: ../../../implementation-artifacts/evidence/2-10/ci-and-tool-acceptance-6-24-3-20261226/summary.json
[deferred]: ../../deferred-work.md
