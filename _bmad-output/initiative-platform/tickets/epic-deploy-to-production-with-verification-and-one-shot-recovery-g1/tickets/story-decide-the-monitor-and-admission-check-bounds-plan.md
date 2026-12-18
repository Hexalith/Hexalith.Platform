---
title: 'Story 6.2 — Review the monitor and admission-check bounds offline'
type: chore
ticket: 2
created: '2026-12-18'
status: built
baseline_revision: 'd09ea65259fdbcdf3cf314a2d91026b4afd15845'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/decision-record-story-6-2-monitor-and-admission-check-bounds.md
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/measurement-evidence.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** R2 (FR-8 promotion stop), R24 (AR-59 G1 monitoring and admission bounds)

**Problem** — Administrator approved A–C in principle. The draft needs a review against all seven [Story 6.2 criteria](tickets.toml), including worked failure sequences and an explicit handoff for the missing capture-lag policy.

**Approach** — Clarify the existing decision and record offline evidence for each criterion. Leave Story 4.19 measurement, Story 4.9 ratification and incorporation, and final Administrator acceptance pending. Preserve the entire [Story 4.14 HOLD](../../epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#next-offline-action). No implementation, live qualification or deployment authority follows.

</frozen-after-approval>

## Implementation Notes

The approved offline scope fits a single draft amendment and its review evidence. Stories 6.10 and 6.12 retain responsibility for implementing the stop and admission checks.

The [draft decision](../../../architecture-platform-2026-09-27/decision-record-story-6-2-monitor-and-admission-check-bounds.md) now distinguishes replay from a new failure, documents the two clocks and commit order, and lists the evidence for policy incorporation. This plan records the offline review. Its build status applies only to that work.

## Plan Change Log

## Review Triage Log

- Quick review found one medium issue, patched. The architecture’s disaster recovery evidence row and Story 8.17 require the probe interval plus measured probe-to-issue latency. Using only the delay after confirmation could omit 80 seconds. Restored the first probe start and full measurement in decision A and checked the trace below. No findings deferred.

## Verification

- Review the draft against the seven numbered criteria returned by `uv run _bmad/method/scripts/tickets.py --project-root . find 6.2`. Distinguish design evidence from operational proof.
- Run `run-with-temp python3 -B _bmad-output/specs/spec-identity-event-capture-lag-measurement/verify_synthetic_evidence.py` for offline fixture verdicts only.
- Check local links and heading targets, verify the draft and HOLD remain in force, and run `git diff --check`.

## Offline review evidence

**2026-12-18 · Story 6.2 remains open.** Criteria 1–5 are covered in the draft. Criteria 6–7 remain pending. The following are paper traces against the [G1 architecture](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#release-and-recovery-acceptance), with illustrative times in seconds. No probes, writes or notifications ran.

### 1. Availability — covered

Under [decision A](../../../architecture-platform-2026-09-27/decision-record-story-6-2-monitor-and-admission-check-bounds.md#off-site-probe-stop), an outage just after a regular probe waits up to 300 seconds for the next authorized ingress or readiness check, even with user ingress closed. The probe starts at 300 and a valid target timeout at 310 starts the 60-second wait. Confirmation starts at 370 and times out by 380. That second failure sets the stop. The regular check at 600 stays scheduled. Durable commit and issue delivery each have separate, unmeasured delays from confirmation. If the issue arrives at time T, the drill uses 300 + (T − 300) seconds. Using only T − 380 for probe-to-issue latency would omit 80 seconds.

### 2. Continuity — covered

For each independent [decision B](../../../architecture-platform-2026-09-27/decision-record-story-6-2-monitor-and-admission-check-bounds.md#locked-attempts-and-promotion-stops) trace, record F1 at 10 and start the same check at 70. A distinct genuine failure F2 by 80 on the same production instance and target definition confirms the probe cause.

| Between F1 and F2 | Expected result |
| --- | --- |
| Both probes under the same lock | Submit immediately under lock. |
| Lock acquired after F1 | F1 outside and F2 inside form a pair. |
| Lock released after F1 | F1 inside and F2 outside form a pair. |
| Recovery starts | Keep the deadline and record the probe cause separately from recovery entry. |
| Epoch changes on takeover | Keep F1 across owners. Fence the old executor independently. |
| Monitor restarts and replays F1 | Still one observation until F2. Confirmation remains due at 70. |

A pass for that check breaks the pair. Another check evolves independently. A different target definition or instance cannot supply F2. A missed or invalid confirmation breaks the pair and requires an inconclusive coverage report, even if a later probe fails.

### 3. Candidate verification — covered

Compare [FR-7](../../../architecture-platform-2026-09-27/decision-record-story-6-2-monitor-and-admission-check-bounds.md#fr-7-candidate-verification) with [Story 6.1](../../../architecture-platform-2026-09-27/decision-record-story-6-1-rehearsal-fault-injection.md#fault-injection-points). With first mutation at 0 and readiness at 480, readiness was due by 600 and verification ends at 780. A smoke failure at 500 requires the same-check retry at 530. Two live monitor failures cannot prove 60 continuous seconds, replace that retry, supply a missing pass, trigger rollback or extend either deadline. Only the executor substitutes candidate observations during an approved rehearsal.

### 4. Stop ordering — covered

Given observed revision 7, a signed stop committed as 8 between validation and reservation defeats even one-attempt approval at 7. Lock ownership, epoch and revision must all match at commit. If admission commits at 7 first, the attempt proceeds and success preserves 8. A later pass leaves 8 in force. The [store’s separate read and write](../../../../../docs/contracts/attempt-store-v1.md#transitions) leave this guarantee for Stories 6.9 and 6.14 to prove.

### 5. Admission — covered

[Decision C](../../../architecture-platform-2026-09-27/decision-record-story-6-2-monitor-and-admission-check-bounds.md#two-way-admission-comparison) checks human and synthetic membership and scope every five minutes from G1 and afresh before any clearance or attempt approval. Live access exposes unauthorized, excessive, expired or revoked access. Signed history exposes missing or misapplied grants and unapplied revocations. An unauthorized grant at 60 reversed at 120 leaves equal snapshots at 0 and 300. Matching both exports at their effective times exposes the grant. Confirmed drift immediately sets the cause and alerts Administrator and the deputy without a retry threshold or export grace. Retry inconsistent reads promptly. A broken chain or unresolved read blocks clearance and approval until fresh, complete agreement.

### 6. Capture lag — pending

The [incorporation checklist](../../../architecture-platform-2026-09-27/decision-record-story-6-2-monitor-and-admission-check-bounds.md#open-dependency--identity-event-capture-lag) matches the [required policy fields](../../../../specs/spec-identity-event-capture-lag-measurement/measurement-evidence.md#ratification-remains-a-separate-decision). Story 4.19 measurement and the ratified Story 4.9 contract are absent, so no value or owner can be verified. Within a future bound an event may be pending. Older events need independent durable readback and checkpoint coverage. Unknown lag or a gap is inconclusive. A proven breach alerts both responders without a new stop cause. Only non-admission identity-provider removals have a loss allowance.

### 7. Final decision — pending

[Administrator acceptance](../../../architecture-platform-2026-09-27/decision-record-story-6-2-monitor-and-admission-check-bounds.md#final-administrator-decision-pending) requires the complete record after policy incorporation. The in-principle decision, cadence and fixture replay cannot close it. All Story 4.14 restrictions including Stage 1 and every deployment approval remain on HOLD.

### Verification results

- The Story 4.19 synthetic replay matched all 30 expected outcomes. Five fixtures verified, 12 demonstrated failures, 10 were inconclusive and three were refused. The hidden reversal, wrong-version readback and omitted older removal were detected. All 13 attempt prerequisites remain unresolved (`runReady: false`). These results provide no measured lag or runtime qualification.
- Reviewed draft SHA-256 `1d59181314088d2a6dc00ab46e9d44816ffa5a95f3c1b0172981bfbd4669772a`
- Measurement criteria SHA-256 `93fef903723134d5ac9667c83618203f0d8f92af929ce58fa9f53ab43322903d`
- Offline checks passed for all seven criterion headings, timing arithmetic, the two SHA-256 digests, 34 local links including 28 heading targets, draft status, absence of the policy contract and the unchanged HOLD. `git diff --check` passed.
