---
title: "Story 4.42 · Recovery evidence"
updated: "2026-12-31"
status: final
operational_status: HOLD
live_authority_granted: false
sources:
  - tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md
  - tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md
  - solution-design-s442-archive-opening/solution-design-s442-archive-opening.md
  - staging-sequence.md
  - ../../../../eng/admin-exposure/keycloak-mfa.md
  - ../../../../eng/admin-exposure/recovery_watcher.py
---

# Story 4.42 · Recovery evidence

**31 December 2026 · Offline review · HOLD**

**No action required from the Administrator.** Keep the archive sealed. Neither the documented arrangement nor the proposed simpler process meets both requirements. No new authorized evidence changes the [December 31 finding](tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md#notes). Other equipment capabilities remain unknown.

## Option A · Evidence checks

**FAIL · Independent recording.** The [reported release path](tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md#private-evidence-review) permits another reader. A cancelled opening and actual decryption followed by immediate device loss before sign-in can leave identical grant records. Recovery and Identity lack proof that every usable copy and path either prevents opening or preserves an independent, durable record at decryption.

**FAIL · Timely acknowledgment.** The [watcher](../../../../eng/admin-exposure/keycloak-mfa.md#watch-a-private-export) emits a notice on request. The [rehearsal](tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#recovery-supplement) ended at a local outbox. The owners have yet to agree on a receipt rule and deadline. No independent receipt shows acknowledgment of the same opening through an outage without sign-in, restart or operator help. [Timing](solution-design-s442-archive-opening/solution-design-s442-archive-opening.md#integration-and-data-flows) runs from earliest possible decryption to latest possible acknowledgment, including clock uncertainty.

## Option B · Product and architecture findings

**Product risk.** Treating each release as possible exposure would flag cancellations and could miss repeated openings. Refusing release during a receipt outage could block emergency recovery. Deferring human review could leave an incident unattended. A technical receipt cannot perform deputy duties.

**Enforcement.** The [watcher implementation](../../../../eng/admin-exposure/recovery_watcher.py) writes local notices. It neither controls key release nor verifies an independent receipt. Even a verified receipt before release would only confirm advance notice. It could not prove a later opening.

**No policy change.** Retain decisions 1–45, standing AD-6 and [all operational holds](staging-sequence.md#administrator-mfa-holds). Keep the custom design parked, defer preparation and withhold 4.43 recovery and 4.44 baseline and audit. Only a separate Administrator decision could approve a substitution.

**When to reassess.** Revisit only when new authorized records address [both checks](tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md#reopening-evidence). Extract one sanitized summary for Recovery, Identity and Audit from those records. Include opaque references, scope, validity and stop conditions. No owner questionnaire, live collection or test.
