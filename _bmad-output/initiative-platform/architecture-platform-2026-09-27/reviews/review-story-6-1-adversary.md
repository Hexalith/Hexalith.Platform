# Story 6.1 adversarial recheck

Offline review of the Story 6.1 amendment and production spine. Two interpretations still need clarification.

1. **Concurrent smoke checks.** The [smoke row](../decision-record-story-6-1-rehearsal-fault-injection.md#fault-injection-points) says an intervening result breaks the pair. One executor could abort when check B completes between check A and A’s linked retry. Another could ignore B under the [spine’s same-check rule](../architecture-platform-2026-09-27.md#release-and-recovery-acceptance). Scope the intervening result to the targeted check’s execution stream. Test both a different check and an extra scheduled run of A.
2. **Planned failure followed by unsuccessful recovery.** The [planned report rule](../decision-record-story-6-1-rehearsal-fault-injection.md#github-delivery-by-event) joins a proven effect and its successful recovery. A reporter might wait for success before posting either issue, leaving only the recovery incident if recovery fails or never starts. The [spine](../architecture-platform-2026-09-27.md#release-and-recovery-acceptance) requires every deployment failure to reach both recipients. Require the proven effect’s labelled issue independently, even for retain-and-report, then route each recovery result separately. Test one planned failure issue plus one deputy-mentioned incident when recovery fails.

No execution or qualification was performed. All operational holds remain in effect.

**Resolution, 2026-12-17.** The adopted amendment limits interruption of the pair to the same check and requires immediate failure reporting independent of recovery. Confirmation cases cover both distinctions.
