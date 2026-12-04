---
type: "sprint-change-proposal"
created: "2026-12-03"
title: 'Sprint Change Proposal — Upgrade the Forgejo server to the latest stable release'
date: '2026-12-03'
status: approved
review_mode: batch
scope: minor
story: '6.6'
approved_on: '2026-12-03'
approved_by: Administrator
---

# Sprint Change Proposal — Upgrade the Forgejo server to the latest stable release

## 1. Issue summary

Administrator requested the latest Forgejo release. On December 3, the [live version API](https://repository.tache.ai/api/v1/version) reported `16.0.5+gitea-1.22.0`. That is a Forgejo 16.0.5 server, not a Gitea installation. The Forgejo 16.x line went out of support on October 29. The latest stable release is **17.0.2**, published November 18, with 17.x support scheduled to end January 28, 2027. The latest LTS, 15.0.12, is a different release track and is not the requested target. Forgejo 18.0 is scheduled for January 14, 2027. [Releases](https://forgejo.org/releases/) · [16.x support](https://forgejo.org/releases/16.x/) · [Release schedule](https://forgejo.org/docs/latest/admin/release-schedule/)

The December 2 Kubernetes closeout records a completed Forgejo Velero backup and a read-only consistency check reporting five existing orphaned OAuth2 authorization codes and no new warnings. That is a useful baseline, not evidence that the planned Forgejo migration or a matching restore has been rehearsed. The subsequent Story 4.3 closeout records the rootless runner at `v12.13.3` and removal of the privileged in-cluster runner. [Kubernetes closeout](../../implementation-artifacts/evidence/epic-4/4-1/20261202t1310z-hop2/summary.md) · [Runner relocation closeout](../../implementation-artifacts/evidence/epic-4/4-3/20261202t1735z-relocation/summary.md)

## 2. Impact analysis

| Area | Impact |
| --- | --- |
| Epic 6 and G1 | Add Forgejo server currency and upgrade evidence to existing Story 6.6. Story 6.23 consumes that evidence when evaluating the existing G1 currency requirement. No new epic or story and no change to G1 release mode or admission rules. |
| Epic 4 | Stories 4.1 and 4.3 stay done. Use their evidence as baselines. Do not combine with Story 4.28 Rancher rollout or add a new gate to 4.14 staging. Story 4.9 should incorporate the approved target and owner in the shared-facet inventory through its normal ratification path. |
| Epics 8 and 9 | Reuse existing recovery and currency policy. This is a standalone infrastructure change, not a production release admission. Once ratified in the shared facet, the Forgejo server inherits the existing Story 9.2 coverage. The service-specific restore rehearsal grants no Epic 8 disaster-recovery or G3 credit. |
| PRD, architecture and UX | Clarify the G1 ownership and currency lists in the PRD addendum and Platform architecture spine. The core PRD, profiles and contracts retain their existing rules. No project UX specification or Hexalith API, application schema, topology, or runner trust-boundary change is needed. Forgejo's own database migration and user-facing behavior are covered by the operational smoke checks. |
| Other epics | No changes or resequencing proposed. Plan a bounded window around CI and repository activity so the outage does not interrupt work across epics. |

## 3. Recommended approach

**Direct adjustment of Story 6.6.** Pull the Forgejo work forward as a service-scoped window. Keep `17.0.2` as the exact planning target. Recheck upstream before freezing execution inputs. If a newer stable release is available, review its migration and support impact and update the version and immutable pin explicitly. Do not use a floating `latest` tag. Read-only preparation confirmed the standard server variant and verified its candidate digest. Confirm the authoritative deployment source before applying the prepared image change through its normal management path.

Forgejo documents a direct upgrade with automatic migration once relevant release notes have been checked. The isolated rehearsal must prove the direct `16.0.5 → 17.0.2` path for this instance. In particular, verify repository-relative rendering of absolute links, impacted LFS flows, and any receivers still using deprecated Actions run events before changing webhook subscriptions. [Upgrade guide](https://forgejo.org/docs/latest/admin/upgrade/) · [17.0 release changes](https://forgejo.org/2026-10-release-v17-0/) · [17.x release notes index](https://forgejo.org/releases/17.x/)

**Effort and risk:** One preparation and rehearsal session plus a separate maintenance window. Set its length and recovery cutoff from the measured restore and migration, including pre/post checks. Planning impact is small, but operational risk is medium because the major-version migration touches persistent state and the service runs repositories and CI. Reverting completed cluster or runner work would not address the unsupported server. Reducing the MVP would not help. Recovery after a failed migration uses the prior release with a compatible pre-upgrade data cut, not an image-only downgrade against migrated data. [Forgejo upgrade and downgrade behavior](https://forgejo.org/docs/latest/admin/upgrade/#unexpected-database-version)

## 4. Proposed edits

### A. Epics and stories

- **Story 6.6 acceptance criteria in [epics.md](../archive-v6/epics.md).** Old → the component list ends with “Zot and Velero” and requires actual versions as evidence. New → add “Forgejo server, on the Administrator-approved latest stable release at change freeze, pinned to its deployed artifact identity.” Add a Forgejo-specific criterion requiring a matching recoverable backup, a passing isolated migration rehearsal, authenticated service and existing runner checks, and retained exact-version evidence. This makes the server upgrade measurable without reopening Story 4.3.
- **Story 6.23 G1 evidence in [epics.md](../archive-v6/epics.md).** Old → records “the G1 exposure, currency, Forgejo and bound decisions in place.” New → keep that criterion and explicitly cite Story 6.6's Forgejo server currency evidence alongside the separately accepted Story 4.3 runner evidence. Do not change the currency policy's admission or named-failure rules.
- **Story 4.9 inventory handoff.** Old → Forgejo is not named in the current G1 infrastructure list. New → supply its exact deployed artifact, approved pin, named currency owner, authoritative support and advisory sources, and independently observable shared-facet identity to the normal Story 4.9 ratification. Story 9.2 consumes the ratified scope under the existing policy. No evaluator or policy change is proposed. [Currency policy v1](../../../docs/contracts/shared-infrastructure-currency-policy-v1.md)

### B. PRD and architecture

- **PRD addendum, “Exposure/DNS/certificates, monitor and infrastructure currency” row.** Old → lists examples of infrastructure to verify and separately specifies runner relocation. New → add “Forgejo server” to the infrastructure examples while leaving the runner wording intact. This clarifies ownership before G1 without changing the MVP. [PRD addendum](../prd-platform-2026-09-27/addendum.md)
- **Platform architecture spine, `G1 | Infrastructure currency` row.** Old → requires supported Kubernetes and other named infrastructure but does not name the Forgejo server. New → add “Forgejo server on a supported, security-current release, with Story 6.6 version and recovery evidence.” Mirror this in the epics' AR-59 currency bullet. Keep the adjacent runner row, architecture diagrams, and AD-7 boundaries unchanged. [Platform architecture spine](../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)
- **UX.** No edit. Verify any changed upstream rendering or behavior that current users and integrations depend on during rehearsal and smoke testing.

## 5. Implementation handoff and acceptance

**Minor scope, direct Developer handoff.** After approval, the Developer applies the planning edits and prepares the exact desired-source change, recovery procedure and evidence checklist. Administrator is the service owner for the live window, recovery decision and final operational acceptance. The Platform maintainer feeds the result into Stories 4.9 and 6.23. Keep Story 6.6's current status until work starts and do not close the whole story on Forgejo evidence alone. This proposal is not an instruction to mutate the live service.

1. **Baseline and freeze.** Confirm the active controller and source of truth, current image identity, data stores, ingress and integrations. Identify database, Git repositories, LFS, attachments, Actions data, packages or OCI storage where enabled, and recoverable configuration and secret references. Record active and queued jobs, running version, storage identities, and authenticated Git/API, Keycloak OIDC and relevant integration baselines. Plan to quiesce writes and drain Actions and background queues before the cut.
2. **Prove recovery and migration.** Restore a coordinated off-node copy to a fenced environment with no production job scheduling, outbound webhooks, mail or mirror writes. Prove the old release starts on the restored cut, then rehearse the exact candidate and measure both recovery and migration. Refresh the read-only database check and have Administrator record the disposition of any reproduced baseline warnings before cutover. Stop for unexplained or new findings, failed migration, incomplete backup coverage or failed restore. Do not repair or delete records as part of this upgrade. [Forgejo backup and restore guide](https://forgejo.org/docs/latest/admin/setup/backup/)
3. **Cut over and prove service behavior.** With the exact pin, window and recovery cutoff agreed, take and verify a fresh consistent pre-upgrade cut after quiescence. Roll the server through its authoritative source. Before reopening normal writes and scheduling, verify version **and** running digest, migration health, data counts or representative readbacks, authenticated UI/API and Keycloak OIDC, Git clone/fetch and a controlled push to a designated canary, plus LFS/registry/webhooks as used. Run a freshly identified job on the existing allowlisted `.forgejo/workflows/runner-validation.yml` with the active runner identity and approved label. Preserve its run ID and isolation result. Leave the runner binary, registration, allowed job scope and placement unchanged. If a required check fails or the recovery cutoff is reached, keep traffic fenced and use the rehearsed recovery pair. [Existing runner validation workflow](../../../.forgejo/workflows/runner-validation.yml)
4. **Close the Forgejo work item.** Retain redacted before/after identities, backup and restore receipts, rehearsal duration, consistency disposition, smoke and runner receipts and the reopen or recovery decision. Assign Administrator to track the 17.x support deadline and schedule the next supported cut before it expires. Leave credentials and sensitive diagnostics outside Git. Record only the Forgejo result in Story 6.6 and feed it to the existing G1 evidence path.

## Review and handoff log

- [x] Trigger, epic and artifact impact, alternatives and handoff documented.
- [N/A] New epic or story, MVP change, UX redesign or sprint-status structural change.
- [x] Administrator reviewed in Batch mode, continued to the approval gate, and approved implementation preparation on December 3. Approval covers the planning edits and preparation. The live window is separate.
- [x] Applied the approved Epic 6 story and G1 evidence edits, Story 4.9 inventory handoff, PRD addendum and architecture spine wording. No sprint-status restructuring or story closure was needed.
- [x] Routed the upgrade to Developer and Administrator operations with the [implementation handoff](../archive-v6/6-6-forgejo-server-upgrade-handoff.md). The handoff verifies the current deployment and candidate OCI identity and records the outstanding desired-source confirmation, isolated recovery rehearsal and cutover prerequisites. No backup job, CI dispatch or live mutation was performed.
