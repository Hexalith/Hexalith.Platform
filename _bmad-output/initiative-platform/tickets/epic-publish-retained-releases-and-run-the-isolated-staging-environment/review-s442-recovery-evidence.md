# Story 4.42 · Recovery evidence

**31 December 2026 · Offline review · HOLD**

The reported arrangement fails both evidence checks. Keep the archive sealed. No new authorized record since the [December 31 reconciliation](tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md#notes) establishes either guarantee. This finding covers the documented arrangement only. Other capabilities of the equipment remain unknown.

## Option A · Evidence checks

**FAIL · Independent recording.** The [reported release path](tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md#private-evidence-review) permits another reader. A cancelled opening and actual decryption followed by immediate device loss before sign-in can leave identical grant records. Recovery and Identity lack proof that every usable copy and path either prevents opening or preserves an independent, durable record at decryption.

**FAIL · Timely acknowledgment.** The [watcher](../../../../eng/admin-exposure/keycloak-mfa.md#watch-a-private-export) emits a notice on request. The [rehearsal](tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#recovery-supplement) ended at a local outbox. The owners have yet to agree on a receipt rule and deadline. No independent receipt shows acknowledgment of the same opening through an outage without sign-in, restart or operator help. [Timing](solution-design-s442-archive-opening/solution-design-s442-archive-opening.md#integration-and-data-flows) runs from earliest possible decryption to latest possible acknowledgment, including clock uncertainty.

**What would change the result.** Recovery, Identity and Audit can use one sanitized note citing existing authorized records for both checks. Include only opaque references, scope, validity and stop conditions. Keep identifying details outside Git. No new test or collection.

## Option B · Offline review brief

**Product review first.** Assess treating every key release as possible exposure, requiring independent acknowledgment before release, refusing release if confirmation fails and deferring human review during absence. Identify the risks of false alarms, unobserved later openings, blocked recovery and delayed response. Preserve deputy duties.

**Architecture review second.** Check those assumptions against documented controls on existing equipment. Identify any unenforced paths and report residual risks to the Administrator. A receipt before release cannot attest to later decryption. Keep the custom design parked. No provider search or prototype.

**No policy change.** Any substitution requires separate Administrator approval after review. Decisions 1–45, standing AD-6 and [all operational holds](staging-sequence.md#administrator-mfa-holds) stand. Preparation stays deferred. Withhold both 4.43 recovery and 4.44 baseline and audit.
