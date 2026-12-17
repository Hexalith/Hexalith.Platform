# Story 6.1 amendment rubric review

The adopted [amendment](../decision-record-story-6-1-rehearsal-fault-injection.md) and [spine](../architecture-platform-2026-09-27.md) cover the [ticket](../../tickets/epic-deploy-to-production-with-verification-and-one-shot-recovery-g1/tickets/tickets.toml) at lines 4–6. No critical or high findings.

## Medium · Clarify which result interrupts a smoke retry

Amendment line 49 says an intervening result breaks the planned pair. Spine line 361 evaluates consecutive failures of the same check. If check B passes between check A's first failure and its linked retry, a harness that inspects the global result stream could reject a valid pair. Specify that only an intervening execution of A breaks A's pair. In the line 106 fixtures, compare an unrelated check's pass with a same-check cadence pass. Keep genuine faults independently reportable.

## Scope and evidence

- Lines 47–54 preserve all four FR-7 thresholds, the AD-2 release identity and the distinction between simulated observations and actual rollout state.
- Lines 58–87 bind authority, durable use and classification to the locked attempt. They preserve fencing, promotion stop, reservation, data and recovery rules in spine lines 346–364.
- Lines 91–94 and spine line 264 limit the deputy mention exception to evidenced planned events and verified successful recovery. The incident route remains independent.
- The amendment introduces no new provider, technology version or deployment environment. Implementation and delivery qualification have named owners at lines 100–109. Offline architecture review supplies no runtime evidence. Story 4.14 provisioning, live qualification, credential issuance and Stage 1 remain on HOLD.

**Resolution, 2026-12-17.** The adopted smoke rule and confirmation cases now distinguish an intervening execution of the target from an unrelated check.
