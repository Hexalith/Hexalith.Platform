---
title: "Architecture decision record — Story 6.2 monitor and admission-check bounds"
template: decision-record
status: draft
created: '2026-12-17'
reviewer: Administrator
---

# Story 6.2 — Decide the monitor and admission-check bounds

**Draft for Administrator review, pending Story 4.9 ratification.** Platform and Administrator own the G1 policy decision. Story 6.2 remains open until the approved capture-lag policy is incorporated and the record is accepted. This is offline preparation. Story 4.14 provisioning, live qualification, credential issuance and Stage 1 remain on **HOLD**. [Epic 6 handoff](../tickets/epic-deploy-to-production-with-verification-and-one-shot-recovery-g1/epic-deploy-to-production-with-verification-and-one-shot-recovery-g1.md#next-offline-work) · [Story 6.2 ticket](../tickets/epic-deploy-to-production-with-verification-and-one-shot-recovery-g1/tickets/tickets.toml) · [Story 4.14 holds](../tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#story-414-archive-qualification)

## Off-site probe stop

**[ASSUMPTION] Set the production promotion stop on two consecutive genuine failures of the same required check, with a 60-second confirmation interval.** From G1 the off-site monitor probes production ingress and readiness through the declared, authorized probe path every five minutes, including when user ingress is intentionally closed. Start a confirmation of the failed check 60 seconds after recording the first failure. Allow up to 10 seconds per probe. Record the stop when the confirmation fails. A target timeout from a valid probe counts as failure. A passing observation for that check breaks the pair. A missed probe or invalid observation leaves coverage inconclusive and breaks an unconfirmed pair. Report that as a monitoring fault through the existing notification path. [FR-9 monitoring](../prd-platform-2026-09-27/prd-platform-2026-09-27.md#fr-9-back-up-and-restore-production-state) · [Architecture acceptance rules](architecture-platform-2026-09-27.md#release-and-recovery-acceptance)

**[ASSUMPTION] Keep one failure sequence per production instance and required check across lock acquisition, phase changes, takeover and release.** Record each result with its check, target, time and outcome, and correlate to the attempt and epoch when known. A fail before the lock can pair with a genuine fail during it, and a fail during the lock can pair with one after it. Use live observations throughout deployment, recovery and rehearsals. Restrict Story 6.1 substitutions to the candidate verifier and report genuine or uncertain monitor incidents separately from planned rehearsal reports. [Adopted Story 6.1 amendment](decision-record-story-6-1-rehearsal-fault-injection.md#classification-and-recovery)

The monitor records the cause immediately through the signed stop-store transition, even while the lock is held. A new cause advances the stop revision. Preserve a continuing cause under FR-8’s deduplication and clearance rules. If the write is unconfirmed, retain the qualifying evidence and reconcile the write before retrying. A stop committed before final admission invalidates admission against an older revision. After final admission the current attempt follows its ordinary lifecycle, and a later successful result preserves the new stop. The stop suspends further promotion. Only Administrator can clear it under FR-8. Send the incident to Administrator and the deputy through the private GitHub issue path. [FR-8 promotion stop](../prd-platform-2026-09-27/prd-platform-2026-09-27.md#fr-8-restore-and-verify-the-previous-working-release) · [Attempt-store transitions](../../../docs/contracts/attempt-store-v1.md#transitions)

### FR-7 candidate verification

The production executor checks the intended release for readiness within 10 minutes of deployment start, then verifies it for five minutes. It samples availability at intervals of at most 10 seconds and fails verification on 60 continuous seconds of unavailability for a required service, two consecutive failures of a required smoke check with the retry 30 seconds after the first failure, or a missing required passing result at the deadline. The monitor’s two observations establish the operational stop condition. The executor alone evaluates FR-7 and follows FR-8’s one-shot recovery rules for eligible failures. [FR-7 thresholds](../prd-platform-2026-09-27/prd-platform-2026-09-27.md#fr-7-verify-production-deployment-and-detect-failure)

## Two-way admission comparison

**[ASSUMPTION] Every five minutes from G1, compare live production admission with the effective state derived from Administrator’s verified signed grant and revocation chain.** Check both human and synthetic admission. Use read-only live membership and scope observations and a complete, verified record chain. If the record head changes during the read, repeat the comparison against the new head or report the result as inconclusive. [AR-59](../archive-v6/epics.md#additional-requirements) · [Stories 6.11 and 6.12](../archive-v6/epics.md#story-612-detect-admission-drift-in-both-directions)

| Direction | Detect |
| --- | --- |
| Live admission → signed records | A live membership or scope without a current signed grant, including access left active after a signed revocation or expiry. |
| Signed records → live admission | A signed grant whose effective membership or scope is missing or incorrect, or a signed revocation whose removal has yet to take effect. |

Match every exported production admission-group change to its signed record. Review events even when the current snapshot matches, so a change reversed between scans remains visible. On any confirmed mismatch, immediately set the admission cause on the durable promotion stop and notify Administrator and the deputy. Before clearing the stop or approving an attempt, run a fresh comparison and require a verified match. Refuse either action while a mismatch persists or evidence is inconclusive, including an unreadable live source or an invalid or incomplete signed chain. The monitor has read-only admission access. [FR-8 clearance and approval](../prd-platform-2026-09-27/prd-platform-2026-09-27.md#fr-8-restore-and-verify-the-previous-working-release) · [FR-11 admission authority](../prd-platform-2026-09-27/prd-platform-2026-09-27.md#fr-11-require-explicit-production-user-access)

## Open dependency — identity-event capture lag

**Capture-lag maximum remains open.** Use the isolated Story 4.19 export measurement as the input to Story 4.9. Story 4.9 records the approved finite maximum, measurement point, accountable owner and revisit condition. Story 6.12 applies that policy to determine how far back event evidence must be complete at each comparison. The measurement proposal follows a source event from authoritative occurrence to independent durable readback and requires checkpoint evidence that older events were covered. An event still within the ratified capture window may be pending export. A confirmed live mismatch sets the stop as soon as it is observed. [Story 4.9 ratification](../archive-v6/spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md) · [Capture-lag measurement proposal](../../../docs/implementation/identity-event-capture-lag-measurement-proposal.md)

Apply FR-9’s breach notification to Administrator and the deputy if capture lag exceeds the approved bound. Treat an unproven export frontier or unknown lag as inconclusive evidence. The FR-9 loss window applies to non-admission identity-provider removals. Signed records remain authoritative for production admission and revocations during recovery. [FR-9 recovery and reopening](../prd-platform-2026-09-27/prd-platform-2026-09-27.md#fr-9-back-up-and-restore-production-state)

## Confirmation for later qualification

- Check a single failure followed by a pass, failures of different checks, two failures of one check across lock transitions, and a missed observation. Verify that only the qualifying pair sets the probe cause and that a stop racing final admission is honored. Include the confirmation interval in the probe-to-issue measurement for disaster recovery.
- Check a confirmed rehearsal with healthy live probes and a rehearsal with a concurrent genuine probe incident. Verify the separate stop causes, notification paths and unchanged recovery eligibility.
- Check both admission mismatch directions, an unrecorded change reversed between scans, a signed-chain gap, an event still within its capture window and an export breach. Verify stop setting and delivery, and the refusal to clear or approve without a verified match. Run capture-lag cases against the Story 4.9 policy once ratified.
