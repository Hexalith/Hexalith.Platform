---
type: "epic"
title: "Publish retained releases and run the isolated staging environment"
parent: "initiative-platform"
covers: ["R10", "R12", "R15"]
sources: ["_bmad-output/initiative-platform/archive-v6/epics.md", "_bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md"]
companions: ["_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/solution-design-s442-archive-opening/solution-design-s442-archive-opening.md"]
after: []
risk: "medium"
status: "in-progress"
---

# Publish retained releases and run the isolated staging environment

## Description

The publication workflow produces an attested, immutable release: application Helm package, composed image, McpCli candidate and release record. The staging executor deploys it by digest into an isolated staging environment on `hexalith.com`. There, team members use the reference composition's supported interfaces and McpCli with staging permissions, and staging cannot claim production names or authority. Stories 4.0–4.4 and 4.26–4.27 are urgent, date-bound or security-driven work, so sprint planning schedules them first. Stories 4.0, 4.2, 4.3, 4.4 and read-only 4.26 preparation can proceed independently. Story 4.27 retirement requires 4.26 qualification and current validated 4.0 evidence; Story 4.1 upgrade mutation additionally requires completed 4.27 and every existing per-hop gate. Story 4.28 qualifies private Rancher after the supported hop and before staging foundations. Rancher procurement/availability does not block native retirement or upgrade; public closure remains independently urgent.

## Outcome

Retained release publication and receipts pass. Staging isolation, required foundations and readiness are evidenced.

## Requirements

- R1 (parent R10; FR-10): Provide isolated staging and production environments. Platform must host the supported MVP modules in staging under `hexalith.com` and production under `tache.ai` on the designated installation at `192.168.1.30`.
- R2 (parent R12; FR-12): Access enabled-module operations in the selected environment. A user can discover and invoke the commands and queries published by enabled modules through McpCli, subject to the user's permissions in the selected environment. In the MVP, McpCli executes only operations that their owning module declares eligible for agent use; operations restricted to a module UI or requiring human confirmation remain available only through that UI.
- R3 (parent R15; NFR-3): Enforce isolation on shared infrastructure. Sharing infrastructure must not give staging users, workloads, pods or automation access to production data, credentials or administrative authority. Deployment, smoke-test, backup, recovery and identity-management identities have only their declared environment and purpose permissions; CI receives no hosted-environment credentials. Access enforcement holds at direct service, data, routing and administration boundaries. Restored production copies remain restricted production data even in a recovery environment.
- R4 (AR-3): (AD-1) *One composition model:
- R5 (AR-4): (AD-1 Chart) *Chart rules:
- R6 (AR-11): (Catalogs) *Routing catalog:
- R7 (AR-17): (AD-2) *Retained release artifacts:
- R8 (AR-18): (Workflows and provenance) *Publication and repository controls:
- R9 (AR-19): (Module intake) a versioned intake manifest in the Platform repository pins package and image digests, image-attestation identities and evidence references. It uses the single definition of *breaking*, and the effective classification is the maximum over the chain from the working baseline.
- R10 (AR-20): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R11 (AR-21): Shared contracts:
- R12 (AR-22): Image supply chain:* module image attestation (Builds `domain-release`, adopted by EventStore and Memories) precedes the first publication because the publication workflow verifies the intake-pinned attestations. The image and dependency vulnerability policy (scan at intake, a blocking severity, recorded exceptions) precedes the first staging promotion.
- R13 (AR-23): (AD-8) *Environment separation:
- R14 (AR-24): (Hosted interfaces) *Gateway and naming:
- R15 (AR-25): (AD-6) *Identity realms and admission:
- R16 (AR-26): (AD-14) *Calling surfaces:
- R17 (AR-27): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R18 (AR-28): (AD-7) *Executors and triggers:
- R19 (AR-29): (Secrets) follows EventStore AD-24 — Dapr `secretstores.hashicorp.vault` against the environment's OpenBao, with per-app tokens mounted per pod and a pod restart on rotation. The value-free `deploy/dapr/openbao-secret-contract.yaml` has an environment dimension and module-owned dynamic namespaces. Required generations gate readiness.
- R20 (AR-30): (Data protection) node-level volume encryption, with keys under Administrator and deputy custody, and native TLS on data services where supported (CloudNativePG included).
- R21 (AR-31): (Production profile) *Profile and qualification:
- R22 (AR-32): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R23 (AR-36): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R24 (AR-37): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R25 (AR-41): (AD-12) *Recovery model and custody:
- R26 (AR-42): (Recovery sequence) *Seven steps, each with an in-place form:
- R27 (AR-43): Recovery hook contract* (Platform-owned, before the first staging deployment; the first drill proves it): cut identity and per-class positions, quarantine admission, purge, re-provisioning and rotation, fence hooks, rebuild, integrity, external-effect reconciliation, the reopen-before-replay declaration, recovery mode, an internal endpoint with attempt- and epoch-bound credentials, epoch-bound task commits and the result shape.
- R28 (AR-45): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R29 (AR-46): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R30 (AR-55): First publication* (Administrator): apply the `main` ruleset, CODEOWNERS, tag ruleset and Builds bypass; set the organization base permission to read or none (today it is write); create the operations and notification repositories with only the named writers.
- R31 (AR-56): First staging deployment* rows:
- R32 (AR-59): G1 rows:
- R33 (AR-62): First shared versions:* dependencies owned outside Platform that module adoption waits for.
- R34 (AR-63): Observed infrastructure to classify or remediate before reuse:

## Constraints

- C1 (parent C4): Platform composes owner capabilities and respects declared owner boundaries.
- C2 (parent C5): Preserve case-specific evidence requirements and distinguish preparation or local checks from acceptance.
- C3: Keep the mapped PRD non-functional guarantees in this epic’s acceptance.

## Done when

- Retained release publication and receipts pass. Staging isolation, required foundations and readiness are evidenced.
- The original epic evidence and acceptance scope in the v6 breakdown are covered, with every required owner prerequisite evidenced.

## Boundaries

- Do not claim acceptance from migration status or a local check.

## References

- [Story 4.42 archive-opening assessment and handoff](solution-design-s442-archive-opening/solution-design-s442-archive-opening.md)
- [Approved Rancher work order and execution boundaries](../../rancher-migration-approval.md)

- parent — [initiative-platform.md](../../initiative-platform.md)
- v6 breakdown — [epics.md](../../archive-v6/epics.md)
- retained evidence — [4-11](../../../implementation-artifacts/evidence/4-11)
- retained evidence — [4-17](../../../implementation-artifacts/evidence/4-17)
- retained evidence — [4-5](../../../implementation-artifacts/evidence/4-5)
- retained evidence — [epic-4](../../../implementation-artifacts/evidence/epic-4)
- retained evidence — [story-4-6](../../../implementation-artifacts/evidence/story-4-6)
- retained evidence — [story-4-6-delta-review](../../../implementation-artifacts/evidence/story-4-6-delta-review)
- retained evidence — [story-4-6-staging-evidence-v2](../../../implementation-artifacts/evidence/story-4-6-staging-evidence-v2)
- retained evidence — [story-4-7](../../../implementation-artifacts/evidence/story-4-7)
- retained evidence — [story-4-8](../../../implementation-artifacts/evidence/story-4-8)

## Notes

- Decision: 2026-12-27. The Administrator found exclusive control of archive opening unproven (41A) and parked the custom solution (45A). [Story 4.42](tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md#private-evidence-review) remains blocked pending new evidence of independent recording and timely acknowledgment. Keep preparation deferred and [all holds](staging-sequence.md#next-story) in force.

- Decision: 2026-12-27. The Administrator selected 33A and adopted [Winston’s archive-opening assessment](solution-design-s442-archive-opening/solution-design-s442-archive-opening.md#executive-summary) for offline planning. Preserve [recovery answers 1–32](tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md#sole-operator-review). Recovery owns the first gap for [decision 34](tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md#private-evidence-review). Existing records do not establish independent recording of every actual decryption or timely independent acknowledgment if the device fails before sign-in. Keep the archive sealed, 4.42 blocked and 4.43 and 4.44 on HOLD. Preserve [standing AD-6, absence duties and all operational holds](staging-sequence.md#next-story).

- Decision: 2026-12-27. The Administrator and Identity owner authorized an [offline replan under standing AD-6](staging-sequence.md#administrator-mfa-policy-revision) after Winston’s final withdrawal disposition. This supersedes the earlier exception sequence only. Keep the proposal dormant and 4.47 explicitly blocked outside the active path. After accepted 4.41, [4.42](tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md#private-evidence-review) checks independent recovery, then compliant preparation before the WebAuthn and witness decisions. Both 4.43 recovery and 4.44 baseline review depend on 4.42 alone and feed 4.45 with 4.0 and 4.7. Preserve 4.46, separate inventory and LAN acceptance, the [Tenants gates](staging-sequence.md#tenants-backlog-8-zot-identity), accepted evidence, original failures, unsigned §11 and all operational holds. No ticket started, closed or dropped. No purchase, enrollment, qualification or execution authorized.

- Decision: 2026-12-27. The [4.42 withdrawal timing decision](tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md#first-decision-on-withdrawal) supersedes the earlier request to return first to the owners about loss of either method. Send the revised cutoff to Winston for an offline assessment of existing capabilities. Keep the [staging order](staging-sequence.md#from-rehearsal-to-inventory-acceptance), standing AD-6, §11, accepted evidence and all HOLDs. The exception remains inactive and 4.47 uncommissioned.

- Decision: 2026-12-27. The [4.42 records review](tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md#first-decision-on-withdrawal) preserves the owner’s decisions and conditional D3 B choice. Ask Identity and the Administrator first for evidence that both replicas end existing privilege on withdrawal, including loss of the unused method. Return gaps to architecture. Keep [4.47 offline qualification](staging-sequence.md#targeted-offline-qualification) uncommissioned and 4.46 preparation subject to owner review. No change to standing AD-6, dependencies, accepted work or operational HOLD.

- Decision: 2026-12-27. The same person confirmed the Administrator and Identity owner roles and [accepted the 4.42 exception and residual phishing risk in both capacities](staging-sequence.md#owner-review-record). This settles the policy choice. Enforcement evidence, private limits, specialist review and witness arrangements remain open. No independent review, offline exercise or live authority follows. All holds stand.

- Decision: 2026-12-27. The Administrator separately accepted the [4.42 one-account AD-6 exception and residual phishing risk](staging-sequence.md#owner-review-record). At that point Identity acceptance and technical evidence were outstanding. Standing AD-6 remains in force pending joint formalization. Keep all six drafts on HOLD. No scope for an exercise, witness exception or live attempt follows.

- Decision: 2026-12-27. Reconcile the [revised Administrator sheet](staging-sequence.md#administrator-mfa-policy-revision) and [Winston’s draft](solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#handoff-to-sofia) as conditional planning only. Require [4.42 joint disposition of the AD-6 exception and phishing risk](tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md#decision-for-the-administrator-and-identity-owner). The earlier approval does not cover ordinary TOTP. AD-6 and the existing criteria still govern.
- Decision: 2026-12-27. The accepted 4.41 rehearsal cannot qualify retained TOTP and two-choice recovery. Insert [4.47 targeted offline qualification](tickets/story-qualify-both-administrator-mfa-methods-offline.md) after 4.42. Require both the reviewed amendment and accepted qualification for each parallel review, 4.43 recovery and 4.44 baseline and audit. Preserve all prior dependencies, including 4.0 and 4.7 before 4.45, then 4.46. Keep all six drafts unrefined on HOLD. No run commissioned. Preserve 4.41 evidence, the 4.34, Backlog 2 and Tenants Backlog/8 blocks and [independent Registry Operations review](staging-sequence.md#tenants-backlog-8-zot-identity).

- Decision: 2026-12-27. The Administrator approved the [one-account MFA proposal](staging-sequence.md#administrator-mfa-policy-revision) for offline design. Replace the hardware-first planning step with Winston’s amendment, owner review, 4.42 reconciliation and separately authorized [targeted qualification](staging-sequence.md#targeted-offline-qualification) before the parallel reviews. Keep 4.42–4.46 unrefined on HOLD. Preserve the existing dependencies, accepted records and all operational holds.
- Decision: 2026-12-27. Limit the proposed exception to the 4.42–4.46 drafts. [AD-6 Authentication](../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#L140) requires phishing-resistant MFA. Ordinary TOTP needs an explicit exception. Keep AD-6, Backlog 2 REQ-10/11, 4.34 check 3 and the existing plan in force pending reconciliation. No approval to execute either design.

- Decision: 2026-12-27. Following Administrator acceptance of 4.41, [sequence the remaining MFA work](staging-sequence.md#from-rehearsal-to-inventory-acceptance) through offline hardware and witness decisions, parallel recovery and audit evidence, a separate Administrator decision and a gated human change. Defer expiring restore and fence evidence until the owner reviews converge. Keep [4.34 acceptance](staging-sequence.md#post-remediation-acceptance) separate so inventory review can continue offline. No original requirement, build, evidence, approval or hold changes.

- Decision: 2026-12-27. Put [4.41 Administrator MFA remediation](tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak.md) before the blocked 4.34 inventory, using completed 4.2 private access as the common prerequisite. The [signed finding](staging-sequence.md#signed-administrator-reply) rules out closing check 3 from existing records. Reuse the [isolated rehearsal](plan-s434-administrator-mfa-execution-and-recovery-result.md) for recovery and audit work. Keep 4.34 and Backlog 2 on HOLD pending separate remediation and fresh authorized evidence. No change to their criteria, dependencies or live authority.

- Decision: 2026-12-27. Adopt the [verified Administrator response](staging-sequence.md#signed-administrator-reply) in Story 4.34 and Backlog 2. Retain the dated passes for checks 1, 2 and 4. Check 3 failed. Withdraw the browser review. MFA remediation is a separate shared change with no execution authority.

- Decision: 2026-12-27. The Administrator authorized preparation of the [check 3 audit scope](tickets/story-inventory-the-existing-keycloak-server-for-staging.md#proposed-audit-review-for-check-3) for Story 4.34 and Backlog 2. Keep both tickets on HOLD. No inspection, sign-in or realm lookup is authorized.

- Decision: 2026-12-27. Retain the [completed intervention](../../../backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md#change-closeout-and-acceptance) and keep acceptance on HOLD. The [prefilled reply](tickets/story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator) records the remaining gaps for the Administrator without repeating completed checks.

- Decision: 2026-12-27. Credit the first private redirect in [Backlog 2](../../../backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md#wired-and-wi-fi-pilots). Keep the two browser journeys open and retain one [Administrator reply](tickets/story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator) for the outstanding access checks.

- Decision: 2026-12-27. Retain the [recorded issuer continuity and isolated restore](../../../backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md#application-continuity-and-recovery) as partial evidence. Keep sign-in and independent recovery open in Backlog 2. Story 4.34 retains the [provider and event settings comparison](staging-sequence.md#recovery-and-provider-evidence) for 4.39.

- Decision: 2026-12-27. Keep [network exclusion evidence](../../../backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md#network-evidence) with Backlog 2 and the authenticated realm lookup with Story 4.34. The [offline comparison](staging-sequence.md#comparison-of-the-saved-records) leaves both open. Retain the accepted private route and recorded TLS findings.

- Decision: 2026-12-27. Use one existing sign-in audit for Story 4.34 check 3 and Backlog 2 REQ-10. The [Administrator’s method declaration](staging-sequence.md#access-checks-after-closeout) leaves both open pending verification of the successful factor and applicable policy.

- Decision: 2026-12-27. The Administrator accepted the [private route closeout and residual risk](staging-sequence.md#sole-contributor-review) for check 1 of Story 4.34 only. Reuse it for Backlog 2. [Offline TLS verification](staging-sequence.md#access-checks-after-closeout) passed for the recorded observations. Keep both tickets open. Use saved evidence only for MFA and the exact realm name. No live authority or downstream release follows.

- Decision: 2026-12-27. The Administrator approved [sole-contributor review](staging-sequence.md#sole-contributor-review) for the saved evidence in Backlog 2 and Story 4.34 only. Codex completed the offline technical review of the master issuer. The Administrator, also the Network owner, decides whether to accept the [check 1 finding and residual risk](tickets/story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator). Preserve all live action and downstream approval requirements.

- Decision: 2026-12-27. Use the [Administrator’s route continuity confirmation](staging-sequence.md#story-434-keycloak-inventory) for Backlog 2 and Story 4.34. Keep check 1 open for [independent review of the master issuer and observation period](tickets/story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator). No live access or downstream work is released.

- Decision: 2026-12-26. Reuse the [Backlog 2 private HTTPS closeout](staging-sequence.md#story-434-keycloak-inventory) at 20:33:32 UTC. It supersedes the request to establish whether the route existed. Keep [4.34 Keycloak inventory](tickets/story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator) at check 1 for the history since closeout and independent review of the master issuer change. No redeployment or live inspection. Keep the existing acceptance criteria, order and holds on shared realm creation, exporter integration and Zot testing.

- Decision: 2026-12-25. The [Tenants Backlog 8 follow-up](staging-sequence.md#story-434-keycloak-inventory) confirms local HTTP use. Keep 4.34 blocked at check 1. Ask the Platform Administrator and Network owner only for the [existing private HTTPS route match](tickets/story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator) or a named gap. Retain the absence attestation. No live access, change to acceptance criteria, release of downstream work or change in dependency order.

- Decision: 2026-12-25. The later [Administrator validation](staging-sequence.md#story-434-keycloak-inventory) supersedes the earlier uncertainty about disabled realms. Record `hexalith-staging` as absent by attestation. Keep 4.34 blocked pending the [four dated references](tickets/story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator) and separate owner evidence. Reuse existing records first. Only the missing exact-name lookup is proposed for a new read decision. Preserve [Tenants #8 → #5 → #6 → #7](staging-sequence.md#tenants-backlog-8-zot-identity). No change to acceptance criteria, dependencies or authority. Shared creation and exporter integration remain held.

- Decision: 2026-12-25. The user approved the [4.34 shared Keycloak inventory replan](staging-sequence.md#story-434-keycloak-inventory) for Tenants Backlog 8 and the [Administrator request](tickets/story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator). The visible list cannot exclude a disabled realm. Private HTTPS, TLS trust and phishing-resistant MFA remain unverified. Keep 4.34 blocked and `hexalith-staging` unconfirmed. Any live inspection still requires a separate, complete Administrator decision. Keep 4.35 shared creation and 4.39 exporter integration on hold and the [Tenants publisher](staging-sequence.md#independent-owner-decisions) disabled. No change to acceptance criteria, dependencies or operational authority.

- Decision: 2026-12-24. The user approved the [Tenants Backlog 8 Zot identity replan](staging-sequence.md#tenants-backlog-8-zot-identity). Use existing authenticated records first for [4.34 inventory](tickets/story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator). Check the proposed names and callbacks against those records and prefer verified staging-only resources already in place. A missing hosted target keeps the Zot test on hold without blocking the inventory. Preserve the closed 4.35 handoff, the signed 4.38 registration, the 4.14 foundation hold and all 4.19 acceptance criteria. This approval covers planning only.

- Decision: 2026-12-24. The user approved seven follow-ups after reviewing the split for commit `ef7af29a`. [4.19 staging realm](staging-sequence.md#story-419-staging-realm) remains blocked. Start with 4.34 read-only inventory and 4.36 EventStore admission in parallel. Separate 4.35 closed creation from 4.38 signed release registration and isolation. Only an authorized, workable handoff can precede the foundations. No access, mutation or activation is authorized.
- Decision: 2026-12-24. For 4.12 publication use 4.37 to enforce the full prepublication package and mapping obligations of 4.11. Hosted results need a release first and remain required for 4.11 completion. The [4.29–4.33 evidence](staging-sequence.md#identity-event-evidence) feeds 4.39 integration and 4.30 preflight review. Only an authorized 4.40 isolated run supplies measurement to 4.9. Final 4.19 requires 4.38 and the 4.9 bound. Keep 4.14 Stage 1 and dependent work held. No original acceptance criterion, built plan or result changed.

- Decision: 2026-12-19. The Administrator accepted the built offline fixture evidence for [Story 4.32](tickets/story-prove-the-four-remaining-keycloak-common-cut-cases-offline.md) (`report.json` `sha256:e6ac2a43735fe5d10bf5c9069893498d0fed29c5aa912803cb3c8f0556fe2ebc`, `preflight.json` `sha256:2620047a425750b1f65f739350995d529214f87322a72ca562c0ef7e29baf143`) against Story 4.30 rows 2, 4, and 5 and closed Story 4.32 on the board. Story 4.30 stays in review with all 12 owner gaps open, staging equivalence open (`26.6.4` vs historical `26.7.4`), independent monitor appointment pending, `runReady=false`, `ratifiedMaximumMs=null`, `frozenManifestSha256=null`, and detached row #13 unset. Story 4.14 Stage 1 and all downstream gates remain on HOLD.
- Decision: 2026-12-19. [Story 4.33 offline S3 sink and checkpoint-lineage adapter](tickets/story-prove-the-s3-sink-and-checkpoint-lineage-adapter-offline.md) sequences after Stories 4.29 and 4.30 only (independent of Stories 4.31–4.32 source fixtures). It uses the accepted Story 4.29 sink/checkpoint protocol and the in-review Story 4.30 preflight verifier to supply offline adapter evidence for rows 6 and 7 without requiring monitor appointment, manifest freeze, live provider resources, or any change to Story 4.14 Stage 1 HOLD.
- Decision: 2026-12-18. The Administrator acknowledged only the [Story 4.30 offline checks](administrator-review-s430-measurement-preflight.md#administrator-review-on-december-18). Keep measurement preflight in review and the independent read-only monitor appointment pending. No freeze, authorization or gate change follows.
- Decision: 2026-12-18. [Story 4.31 offline source integration](tickets/story-prove-a-common-cut-for-keycloak-identity-events-offline.md) uses the accepted Story 4.29 exporter contract and the built Story 4.30 preflight verifier. It supplies evidence for the source, effects and common cut in rows 2, 4 and 5. The verifier is available in review. Neither appointment nor freeze is a prerequisite for offline component tests.
- Sequencing: The composed host, catalog and local realm are prerequisites for staging consumers, not completion of all Epic 3 work. Keep the early independent safety and logistics track independent.
- Decision: 2026-12-12. Reconcile 4.28 Rancher to done from the signed December 8 closeout. Keep 4.14 staging foundation in progress with Stage 1 held. The December 8–9 evidence replaces the first-issuance handoff with a decision on credential disposition and the scope of a read-only Calico access review. Keep the existing story order and acceptance criteria. [Staging sequence](staging-sequence.md)
- Decision: 2026-12-15. Keep 4.17 broker qualification in progress and Phase B `BLOCKED_NOT_FOR_EXECUTION`. Route the fully read-only Admin startup, restart and runtime decision to EventStore, Platform 4.16, the DBA and Security. Progress Lifecycle issuer, database guard and custody reviews in parallel. Defer the Phase B build slice until owners settle the Admin binding. Live 4.14–4.16 evidence and exact attempt approval remain required. [Admin owner decision brief](../../../../docs/implementation/story-4-17-phase-b-admin-owner-decision.md)
- Decision: 2026-12-15. Supersede the Admin route selection hold and select EventStore-owned queries for the 4.17 Phase B composition slice. Require exact approved workload and declaration inputs, a render with invocation-only Admin and the owner store boundaries, and a bound loaded-policy evidence plan. Phase B remains `BLOCKED_NOT_FOR_EXECUTION` pending live 4.14–4.16 evidence, owner attestations and exact-attempt approval. [Composition slice](../../../../docs/implementation/story-4-17-phase-b-approval-package.md#platform-composition-slice)
- Decision: 2026-12-16. Keep Story 4.14 staging foundation in progress. Scaleway ticket #1646762 confirms Audit Trail is incompatible with Object Storage in `fr-par`, and the reply supplies no proof of complete delivery by the decision deadline. Route the archive evidence design to architecture. Keep provisioning, live qualification and Stage 1 on HOLD. Preserve acceptance criteria and story order. [Qualification decision and architecture handoff](staging-sequence.md#story-414-archive-qualification)
- Decision: 2026-12-16. Record the returned alternative audit evidence design as the basis for Story 4.14's offline feasibility review. The Platform maintainer prepares the four-requirement evidence package and synthetic verifier results. The Administrator decides whether to pursue separately authorized qualification of the current archive or commission a replacement evaluation. Story 4.14 stays in progress. Provisioning, live qualification and Stage 1 remain on HOLD. [Design review and next offline action](staging-sequence.md#replan-decision)
- Decision: 2026-12-17. Adopt the completed replacement archive evaluation as the evidence for the next Administrator decision. Keep Scaleway `fr-par` on HOLD. The Administrator may commission a bounded offline design for an independently operated archive authority by naming the evidence-source owner and separate audit custodian, or continue the hold. Story 4.14 retains its in-progress status, acceptance criteria and dependency order. Provisioning, live qualification, credential issuance and Stage 1 remain on HOLD. [Administrator decision brief](staging-sequence.md#administrator-decision)
- Decision: 2026-12-18. The Administrator commissioned the bounded offline independent archive authority design under Platform's sole-operator model, confirming the Platform owner as evidence-source owner with distinct proposed technical principals for audit custody and independent verification. The offline principal/coverage-map and verifier-review package is prepared (`18` disjoint technical principals, `6` effect-path rows, `17` carried-forward prohibited access checks + repeat conditional-write conflict and cross-authority fence controls, `8` verifier review areas, `9` new offline validation tests). Provisioning, live qualification, credential issuance, Stage 1 (`00-access-cluster.yaml`), namespace creation, and Timesheets deployment remain strictly on HOLD. [Verifier review package](verifier-review-s414-independent-archive-authority.md) · [Staging sequence](staging-sequence.md#administrator-decision)
- **2026-12-18 · Story 4.14.** The Administrator adopted DEC-01 B and DEC-02 D, [rejecting the four-service AWS and Google Cloud archive](decision-record-s414-archive-negative-feasibility.md). The acceptance requirements and dependency order stand. Story 4.14 remains in progress with Stage 1 and dependent execution on [HOLD](staging-sequence.md#next-offline-action).
- **2026-12-18 · Replanning.** The Administrator deferred archive implementation and provider changes pending new evidence of complete fencing and independent recovery. [Story 6.2 draft review](staging-sequence.md#next-offline-action) takes priority for offline work.

### Story 4.14 staging hold and Timesheets handoff

- Decision: 2026-12-27. Keep 4.14 in progress and Stage 1 on **HOLD**. All five predecessors are accepted. Preserve the built plan, acceptance criteria and order. Under the [December 26 Timesheets decision](../../../../references/Hexalith.Timesheets/_bmad-output/initiative-timesheets/initiative-timesheets.md#notes), keep 3.6, 3.7 and 6.8 blocked in progress, Epic 5 open and launch **FAIL**. Reassess only the affected work when an external prerequisite clears. The [dependency runs one way](../../../../eng/staging-foundation/DEPENDENCY-DIRECTION.md).

**First return for 4.14.** The Platform owner and independent audit custodian should supply existing sanitized references or identify the first gap. The [December 18 rejection](decision-record-s414-archive-negative-feasibility.md#conditions-for-reopening-offline-review) stands. The Administrator can reopen **offline review only** if both answers have evidence.

1. For every privileged path, including whoever can lift a denial, reset, restore or use emergency access, what blocks the effect or independently records it and prevents conflicting changes through verified acknowledgement and final registry completion?
2. Who can reset each side, and where do the original proofs, run history and refusals survive a complete restore beyond that authority’s control?

Keep archive implementation, prototyping, provider changes and live work held. [Qualification](staging-sequence.md#evidence-for-the-administrators-decision) still requires complete independent history through both cutoffs, actor and exact version binding, encrypted 30-day COMPLIANCE retention for both stores and completion strictly before 900 seconds and any earlier expiry. All 17 access checks remain outstanding. Signing, apply identity, timing and provider costs remain undecided.

After separately signed qualification, require prior credential disposition, separately authorized issuance and readback for shared, environment and independent observer identities, separate observer custody, current signed recovery and fenced restore, and a fresh authorized target check covering all 16 names. [Stage 1](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md) needs a separate Administrator signature binding the exact packet digest and UTC window for two ClusterRoles and two ClusterRoleBindings, then independent verification. Namespace creation and application deployment remain withheld.

**Parallel work.** [4.42 Administrator access](staging-sequence.md#next-story) is blocked on independent recovery. The custody decision cannot clear 4.14. For [publication and deployment](staging-sequence.md#dependencies-that-need-more-than-a-board-status), close 4.4 repository controls and [4.36 owner admission evidence and 4.37 Tenants coverage](tickets/story-obtain-the-eventstore-staging-admission-predicate-result.md#437-publication-checks). Prepare 4.13 registry controls before 4.12 attested publication and verify retrieval off site afterward. Require 4.9’s accepted profile, the exact retained release and accepted 4.14–4.21 foundations for 4.22’s reference deployment. Consumer enrollment remains separate.

**Release evidence reviewed December 27.** Platform `576d6c5b` pins Timesheets `c8418f98`. The [v3.0.1 release](https://github.com/Hexalith/Hexalith.Timesheets/releases/tag/v3.0.1) identifies `0417ac7c`, before [ledger and catalog changes](https://github.com/Hexalith/Hexalith.Timesheets/compare/0417ac7cd3acd84780b7d4a82db76b355bf1f13f...c8418f985bb900178e33f943a103a32874d86c3e). Its checksum list matches GitHub metadata for six NuGet packages and their symbols. The [Platform test extension](https://github.com/Hexalith/Hexalith.Platform/actions/runs/51622136778/job/159562493950) and [Timesheets package job](https://github.com/Hexalith/Hexalith.Timesheets/actions/runs/51791656256/job/160114324202) establish no staging installation. The [blocked proposal](../../../../eng/timesheets-deployment/platform-managed-operations.json) references historical 0.1.0 archives, has no approved values or dispatcher and cites expired recovery. The [0.2.0 chart trees](../../../../eng/timesheets-deployment/story-6-8-operator-handoff.md#artifact-identities) are source only.

Release must bind selected revisions to attested host, Gateway and dependency images, package and catalog identities, both chart and values digests, compatible rollback and fresh recovery. The [pinned host](../../../../references/Hexalith.Timesheets/src/Hexalith.Timesheets/Program.cs#L42) still registers the Development catalog. Require production trust, approved providers, exact commands, target, operator, effects and recovery authority. Keep ingress closed pending separate opening and withdrawal approval. Verify installed digests and routes before domain checks.

| Parked story | Evidence still needed on that release |
| --- | --- |
| [3.6 magic-link continuity](../../../../references/Hexalith.Timesheets/docs/deployed-magic-link-qualification-handoff.md#bind-the-acceptance-run) | Certified histories, trusted tenant and Party authority, automatic delivery and separate visibility timing, restart and fenced rebuild. |
| [3.7 refusal privacy](../../../../references/Hexalith.Timesheets/_bmad-output/initiative-timesheets/tickets/epic-external-contributor-confirmation/tickets/story-prove-magic-link-no-disclosure-at-the-http-boundary-plan.md) | Separate Release approval for all four confirm and adjust routes, equivalent refusals and sanitized ingress, sidecar and application evidence. |
| [6.8 Project qualification](../../../../eng/timesheets-deployment/story-6-8-operator-handoff.md#owner-inputs-pending) | Tenant approval for one Project, actors and second-tenant fixtures. Legal approval for hold, retention, comment sensitivity and the populated-comment probe. Require signed catalog readback, both opening generations and separate restart and rebuild authority. Check human and SDK parity, comment suppression and unchanged second-tenant state at baseline, after restart and after rebuild. Project scope excludes the four magic-link routes. |

[Historical actor certification and EventStore submit-status evidence](../../../../references/Hexalith.Timesheets/_bmad-output/initiative-timesheets/deferred-work.md#other-open-findings-on-2026-12-25) can independently trigger reassessment. Local AppHost closure supplies no deployed acceptance.
