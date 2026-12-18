---
title: "Architecture decision record — Story 6.2 monitor and admission-check bounds"
template: decision-record
status: draft
created: '2026-12-17'
updated: '2026-12-18'
reviewer: Administrator
approved_in_principle_by: Administrator
approved_in_principle_on: '2026-12-18'
sources:
  - ../tickets/epic-deploy-to-production-with-verification-and-one-shot-recovery-g1/tickets/tickets.toml
  - ../prd-platform-2026-09-27/prd-platform-2026-09-27.md
  - architecture-platform-2026-09-27.md
  - decision-record-story-6-1-rehearsal-fault-injection.md
  - ../../../docs/contracts/attempt-store-v1.md
  - ../../../docs/implementation/identity-event-capture-lag-measurement-proposal.md
  - ../../specs/spec-identity-event-capture-lag-measurement/measurement-evidence.md
  - ../tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
---

# Story 6.2 — Decide the monitor and admission-check bounds

**Administrator approved decisions A, B and C in principle on 2026-12-18, including the safeguards below.** [Story 6.2](../tickets/epic-deploy-to-production-with-verification-and-one-shot-recovery-g1/tickets/tickets.toml) remains open. Platform must incorporate Story 4.9’s ratified capture-lag policy before Administrator accepts the complete record. [Epic 6 handoff](../tickets/epic-deploy-to-production-with-verification-and-one-shot-recovery-g1/epic-deploy-to-production-with-verification-and-one-shot-recovery-g1.md#next-offline-work) · [G1 responsibilities](architecture-platform-2026-09-27.md#release-and-recovery-acceptance)

This offline decision grants no execution authority or runtime qualification. All [Story 4.14 HOLD restrictions](../tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#next-offline-action) remain in force, including Stage 1 and downstream deployment.

## Off-site probe stop

**A — Availability.** From G1 the off-site monitor probes production ingress and readiness on a fixed five-minute schedule, including while user ingress is closed. Use the declared authorized probe path. Allow up to 10 seconds per probe. Start a confirmation of the same required check 60 seconds after recording its first genuine failure. Keep the regular schedule unchanged. Two consecutive genuine failures of that check set the production promotion stop.

A valid probe that times out against the target counts as a failure. A pass for that check breaks the pair. Other checks have independent sequences. A missed or invalid observation breaks an unconfirmed pair and leaves coverage inconclusive. Report the monitoring fault separately. [FR-9 monitoring](../prd-platform-2026-09-27/prd-platform-2026-09-27.md#fr-9-back-up-and-restore-production-state)

One failure risks stopping on a transient fault. Waiting for the next regular probe can delay confirmation to 10 minutes 10 seconds. With valid probes and on-time starts, the chosen interval allows **300 + 10 + 60 + 10 = 380 seconds** from sustained outage to confirmation. This budget excludes stop persistence and issue delivery. Measure the full probe-to-issue delay, including confirmation, for the four-hour recovery objective. The clock starts at outage onset.

### FR-7 candidate verification

Two failed observations cannot establish 60 continuous seconds of unavailability. The executor alone evaluates [FR-7](../prd-platform-2026-09-27/prd-platform-2026-09-27.md#fr-7-verify-production-deployment-and-detect-failure) and applies one-shot recovery to eligible failures. A failed pre-update baseline health check immediately sets the stop and establishes degraded production.

The intended release must reach readiness within 10 minutes of deployment start. During the next five minutes, sample availability at intervals of at most 10 seconds. Fail on 60 continuous seconds of required-service unavailability, two consecutive failures of the same required smoke check, or a missing required pass at deadline. Start the smoke retry 30 seconds after the first failure. A verification gap invalidates the window. Monitor results cannot trigger rollback or extend these deadlines.

### Locked attempts and promotion stops

**B — Continuous counting.** Keep one sequence per production instance and stable logical check across lock acquisition, deployment, recovery, takeover and release. Resetting at a lock boundary could hide a genuine outage. Pair failures across either boundary, including across epochs. Preserve observation identity, check, target, time, outcome and pending confirmation timing across monitor restarts. Correlate attempt and epoch when known. Never combine observations from different target definitions.

Use live signals throughout rehearsals. Restrict [Story 6.1 substitutions](decision-record-story-6-1-rehearsal-fault-injection.md#classification-and-recovery) to the candidate verifier. Report genuine or uncertain incidents separately through private GitHub issues assigned to Administrator and mentioning the deputy.

Immediately submit the signed stop cause even under lock. Reconcile an uncertain write against durable evidence before retrying. Each new cause advances the revision. Record a continuing condition once. After clearance, record a persisting unaccepted condition again. An accepted condition must resolve and recur before re-recording. A qualifying probe failure establishing that production no longer works means degraded production. Admission drift alone does not establish degradation.

| Commit order | Required outcome |
| --- | --- |
| Stop before final admission | Refuse admission against the older revision, even under a one-attempt approval. Check lock, epoch and exact stop revision at commit. |
| Stop after final admission | Let the attempt follow its ordinary lifecycle. Preserve the newer stop even on success. Suspend further promotion. |

A passing probe never clears a stop. Only Administrator can clear directly, by signed action against the unchanged observed revision naming the reason, verified working attempt and each cause’s disposition. The sole alternative is verified success of an Administrator-approved empty or degraded attempt, clearing only its observed revision. Both paths require the admission checks below and review of signed recovery history and all applicable lost-window reports. Unknown history or missing required reports or reviews block the action. [FR-8 stop and clearance](../prd-platform-2026-09-27/prd-platform-2026-09-27.md#fr-8-restore-and-verify-the-previous-working-release)

## Two-way admission comparison

**C — Reconciliation.** From G1 the monitor compares live production admission with Administrator’s signed authority every five minutes. Run a fresh comparison before clearing a stop or approving an attempt. A longer interval increases exposure to persistent drift. Faster polling alone cannot reveal changes reversed between scans.

Check human and synthetic membership and scope, including the temporary SM-4 human-group grant, its expiry by G2 and denial after revocation. The monitor has read-only admission access. Verify the complete signed chain and a consistent view of both sides. Administrator signs before applying changes in Keycloak, so an unchanged record head alone cannot prove application. Retry an inconsistent read promptly. Treat unresolved inconsistency or unreadable evidence as inconclusive. A chain gap requires intervention. [AD-6 admission authority](architecture-platform-2026-09-27.md#ad-6--environment-specific-identity-realms-adopted-amended) · [Story 6.12 drift detection](../archive-v6/epics.md#story-612-detect-admission-drift-in-both-directions)

| Comparison | Detect |
| --- | --- |
| Live admission → signed records | Unauthorized membership, excessive scope or access remaining after revocation or expiry. |
| Signed records → live admission | Missing or incorrectly scoped grants and unapplied revocations. |
| Exported changes → signed history | Match every admission-group change to authority effective at that time, including changes reversed between scans. |

On any confirmed mismatch, immediately set the admission cause and notify Administrator and the deputy. No second failure or export grace period applies. Refuse clearance or approval until a fresh comparison verifies agreement. Inconclusive evidence cannot pass. Recovery removes unauthorized access and preserves even the latest signed revocations. It lists post-cut grants for Administrator to reapply and never grants access. [FR-11 authority](../prd-platform-2026-09-27/prd-platform-2026-09-27.md#fr-11-require-explicit-production-user-access) · [Recovery sequence](architecture-platform-2026-09-27.md#recovery-sequence)

## Open dependency — identity-event capture lag

**No capture-lag maximum is approved.** Story 4.19 supplies the [isolated export measurement](../../specs/spec-identity-event-capture-lag-measurement/measurement-evidence.md). Platform and Administrator must ratify the finite maximum, measurement point, accountable owner and revisit condition in [Story 4.9](../archive-v6/spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md). Incorporate that policy here before Story 6.2 acceptance. Story 6.12 must use it to establish the required event coverage at each comparison.

For a change reversed between scans, budget the ratified lag plus up to five minutes and comparison time, assuming proven coverage and timely scans. An event inside the ratified window may still be pending. Require independent durable readback and checkpoint evidence covering older events. Unknown lag or unproven coverage is inconclusive. [Measurement proposal](../../../docs/implementation/identity-event-capture-lag-measurement-proposal.md)

A proven breach alerts Administrator and the deputy under [FR-9](../prd-platform-2026-09-27/prd-platform-2026-09-27.md#fr-9-back-up-and-restore-production-state). Lag alone creates no additional stop cause. The accepted loss window covers only non-admission identity-provider removals.

## Confirmation for later qualification

- Exercise pass after failure, target timeout, different checks, target changes, missed confirmation, monitor restart and pairs spanning lock boundaries or takeover. Measure detection and delivery separately.
- Stories 6.9 and 6.14 must prove both commit orders above, including a stop between validation and reservation. The [current store’s separate production read and staging write](../../../docs/contracts/attempt-store-v1.md#transitions) alone cannot prove the [conditional admission guarantee](architecture-platform-2026-09-27.md#currency-evidence-authority). Test uncertain writes, stale clearance and recurrence after acceptance of a cause.
- Verify a rehearsal with healthy live probes and another with a genuine concurrent incident. Confirm separate reporting, stop causes and unchanged recovery eligibility.
- Check both drift directions, a reversed change, a changing live view or signed head, a chain gap and the temporary grant’s revocation. Verify delivery and refusal to clear or approve. After ratification, test pending export, incomplete coverage and a breach against Story 4.9’s policy.
