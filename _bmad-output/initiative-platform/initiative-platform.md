---
type: "initiative"
title: "Hexalith Platform"
status: "in-progress"
sources: ["_bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md"]
companions: ["_bmad-output/initiative-platform/architecture-ext-protection-1-custody-2026-10-18/architecture-ext-protection-1-custody-2026-10-18.md", "_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md", "_bmad-output/initiative-platform/spec-platform/spec-platform.md", "_bmad-output/initiative-platform/brief-platform-2026-09-27/brief-platform-2026-09-27.md"]
risk: "high"
---

# Hexalith Platform

## Description

Hexalith Platform gives the team one common solution for deploying the environments needed for development, testing, staging, and production across Hexalith. Platform owns shared hosting, while modules retain their domain behavior.

## Outcome

Developers can run declared module environments and the complete supported system locally. Platform can carry exact, qualified releases through isolated staging and the production gates while owner modules retain their domain behavior.

## Requirements

- R1 (FR-1): Start the complete local environment. A developer can start the MVP module set and its required supporting components through Platform.
- R2 (FR-2): Debug the active module checkout. A developer can run and debug a domain module (Tenants, Parties, Folders, Projects) from that module's workspace using Platform and only the components specified by the module configuration. EventStore, Memories, and McpCli must be directly declared in Platform and run and debugged from source in the Platform workspace; this is an enrollment requirement, not a claim that every declaration already exists.
- R3 (FR-3): Run the developer-defined minimum environment. A module developer can define the servers required for development and testing in the module configuration, and Platform uses that configuration to compose the minimum environment.
- R4 (FR-4): Provision real-service integration tests locally and in CI. A developer or automated CI workflow can provision the configured environment through Platform and execute integration tests against its real services.
- R5 (FR-5): Keep isolated tests independent of Platform. A module developer can run isolated tests directly from the module's test project, using lightweight test doubles where needed, without starting Platform.
- R6 (FR-6): Gate production promotion on critical-flow E2E tests. Platform must require passing staging E2E results for all designated critical flows before promoting a release to production in either release mode.
- R7 (FR-7): Verify production deployment and detect failure. Platform must verify that the intended release becomes ready and performs the required production-safe operations before declaring it a working release.
- R8 (FR-8): Restore and verify the previous working release. When FR-7 detects a failed compatible production deployment over a working baseline, other than an approved empty or degraded attempt, Platform must make one automatic recovery attempt to the recorded previous working application with compatible current environment configuration. FR-8 also defines the promotion stop and the Administrator-approved attempts that do not use automatic recovery.
- R9 (FR-9): Back up and restore production state. Administrator or the deputy can restore production from usable recovery points outside the primary server/storage failure domain and verify the restored service against the targets in NFR-2.
- R10 (FR-10): Provide isolated staging and production environments. Platform must host the supported MVP modules in staging under `hexalith.com` and production under `tache.ai` on the designated installation at `192.168.1.30`.
- R11 (FR-11): Require explicit production-user access. A staging user must be denied production access unless explicitly declared as a production user.
- R12 (FR-12): Access enabled-module operations in the selected environment. A user can discover and invoke the commands and queries published by enabled modules through McpCli, subject to the user's permissions in the selected environment. In the MVP, McpCli executes only operations that their owning module declares eligible for agent use; operations restricted to a module UI or requiring human confirmation remain available only through that UI.
- R13 (NFR-1): Preserve data through application rollback. Application rollback must preserve business data, event history, credential rotations, revocations and current security authority. It restores the previous application and compatible current environment configuration without rewinding those resources or shared infrastructure.
- R14 (NFR-2): Bound production data loss and disaster recovery time. For major production server or storage failure requiring backup restoration:
- R15 (NFR-3): Enforce isolation on shared infrastructure. Sharing infrastructure must not give staging users, workloads, pods or automation access to production data, credentials or administrative authority. Deployment, smoke-test, backup, recovery and identity-management identities have only their declared environment and purpose permissions; CI receives no hosted-environment credentials. Access enforcement holds at direct service, data, routing and administration boundaries. Restored production copies remain restricted production data even in a recovery environment.

## Constraints

- C1 (NFR-1): Preserve durable application data across rollback. Use the compatible release and exact evidence for the selected recovery route.
- C2 (NFR-2): Keep production restore within the documented loss and recovery windows. Verify complete, usable recovery points.
- C3 (NFR-3): Preserve application, data and credential isolation across environments on shared infrastructure.
- C4 (Platform repository boundary): Compose owner modules. Do not reproduce their domain behavior or domain-owned deployment mechanisms.
- C5 (Gate scope): Local builds and isolated tests do not establish candidate or runtime acceptance. Keep exact-release and owner prerequisites explicit.

## Done when

These measures operationalize the five brief outcomes and the disaster recovery outcome added during coaching. They are acceptance targets; this PRD does not claim they have been achieved. Platform owns combined acceptance evidence, module developers supply their readiness/operation/critical-flow checks, and Administrator owns recovery evidence. Record the release or source revision, environment, result, and supporting diagnostics with each demonstration.

- **SM-1 — Complete local environment:** all seven MVP modules and required supporting resources become ready under the effective FR-4 startup deadline; CLI and MCP demonstrations execute enabled modules' agent-eligible commands and queries with the expected results. Validates FR-1 and FR-12 at MVP acceptance.
- **SM-2 — Module workspace development:** each domain-module workspace (Tenants, Parties, Folders, Projects) demonstrates its developer-defined minimum environment and a breakpoint or source change in the active checkout affecting the running module; EventStore, Memories, and McpCli demonstrate the same source-debugging outcome from the Platform workspace. Only direct root-declared dependencies are initialized. Validates FR-2 and FR-3 at MVP acceptance.
- **SM-3 — Test execution and lifecycle:** every MVP module demonstrates its declared minimum environment and required local Aspire/CI integration checks from its FR-2 workspace. Success, failure, startup-timeout, cancellation, collision and attachment scenarios demonstrate the FR-4 ownership/retention/cleanup rules, leftover reporting and accessible diagnostics without affecting another environment. Attachment scenarios include the owner finishing or being cancelled first, an attached run failing and an attached run reaching its hold limit. CI evidence identifies the candidate's artifacts and source revision; evidence for another artifact or revision is refused, and a labelled baseline-only run cannot satisfy candidate acceptance. Validates FR-4 and FR-5 at MVP acceptance and after lifecycle changes.
- **SM-4 — Hosted access and isolation:** staging and production expose declared supported interfaces and named agent-eligible McpCli operations; allowed operations succeed and every FR-11/FR-12/NFR-3 refusal check passes for users, workloads and automation. The SM-4 admission test identity, admitted through the human production-admission path, supplies positive production evidence before general user admission; its grant expires by G2 and its revocation is followed by a denial check. Validates FR-10 through FR-12 and NFR-3 before G2, after access changes and during recovery verification.
- **SM-5 — Promotion and recovery:** rehearsals validate FR-6 through FR-8, FR-10's shared-infrastructure rules and NFR-1 before G3 and after recovery-policy changes. They demonstrate:
  - exact-release staging E2E evidence for the complete enrolled composition in both release modes, and automatic promotion rejecting invalid compatibility evidence and requiring a candidate-to-current-baseline rehearsal;
  - controlled deployment failures exercising FR-7 and one FR-8 recovery within its budgets, preserving NFR-1 state, plus interruption, routing-only changes, first deployment and failed/unverified recovery;
  - each trigger sets a durable stop. Monitoring can set the stop and cannot clear it. After the FR-8 reviews, an authenticated Administrator clearance record or a verified successful Administrator-approved empty/degraded attempt can clear only the observed stop. A later stop prevails.
  - an approved empty/degraded attempt leaves the stop in place until verification succeeds. Failure removes the candidate workloads, keeps data and sets a new stop. The deputy cannot approve a release or clear the stop.
  - on the same healthy working baseline with all common gates satisfied, refuse an attempt invoking the empty/degraded exception and accept an otherwise eligible pre-G3 release with authenticated Administrator approval for that attempt. Rehearse the passing case with exact-release staging E2E evidence, provenance, isolation, serialization and successful production verification. An incompatible release must also satisfy the FR-8 named recovery requirements.
  - Administrator's reviews before clearing, and a persisting condition not marked accepted being re-recorded after a clear;
  - both approved retained-data branches refuse before mutation if the post-lock point is missing, incomplete, unusable or bound to another attempt. An otherwise eligible compatible repair can proceed when a complete point is cut and verified under its own lock;
  - a failed approved incompatible release closing user ingress and its planned recovery completing, with an admission revoked and a Memories erasure acknowledged during the attempt both preserved;
  - a failed shared-infrastructure verification setting the stop and recovering by forward revert, and the policy v1 currency scenarios proving both modes, the exact final result binding and stop preservation on a currency-only refusal;
  - GitHub delivery and the deputy's recovery access.
- **SM-6 — Recoverable production data:** an isolated drill proves complete recovery sets, continuous RPO at most one hour and RTO at most four hours under declared coverage. It includes worst-case response, capacity, security, erasure, data and smoke-test checks, and denial of an admission revoked just before the failure. The drill record lists every lost-window category and any grants to re-apply, and shows the reduced-recovery state with the promotion stop still set. Verify backup cadence/retention, independent availability/freshness monitoring, monitor-silence detection and GitHub delivery to Administrator and deputy. Record full outage duration and coverage status; monitor recovery-point age between exercises. Validates FR-9 and NFR-2 before G2, monthly, and after material backup, storage or recovery-mechanism changes.



## Boundaries

- A generic Platform mocking subsystem, fake-service catalog, or per-service real/fake configuration switches. Lightweight doubles belong in module-owned isolated tests.
- Automatic rollback based on production error-rate or latency baselines in the MVP; revisit when operating evidence supports useful thresholds.
- Standalone module workspaces for EventStore, Memories, or McpCli, and execution of UI-only or human-confirmation operations through McpCli. Their source debugging and permitted operations remain in scope through the specified surfaces.
- Automatic reversal of business data or event history during application rollback, or indefinite automatic switching between application releases.
- A standby production installation or automatic infrastructure failover as an MVP recovery requirement; the selected disaster recovery approach is independent backups and a tested restore procedure.

## References

- prd — [prd-platform-2026-09-27.md](prd-platform-2026-09-27/prd-platform-2026-09-27.md)
- brief — [brief-platform-2026-09-27.md](brief-platform-2026-09-27/brief-platform-2026-09-27.md)
- architecture — [architecture-ext-protection-1-custody-2026-10-18.md](architecture-ext-protection-1-custody-2026-10-18/architecture-ext-protection-1-custody-2026-10-18.md)
- architecture — [architecture-platform-2026-09-27.md](architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)
- spec — [spec-platform.md](spec-platform/spec-platform.md)
- v6 breakdown — [epics.md](archive-v6/epics.md)
- v6 status — [sprint-status.yaml](archive-v6/sprint-status.yaml)
- ledger — [deferred-work.md](deferred-work.md)
- retained shared evidence — [sm-2](../implementation-artifacts/evidence/sm-2)
- retained shared evidence — [workspace](../implementation-artifacts/evidence/workspace)

## Notes

- Decision: The approved v7 migration keeps plan provenance and the nine active board statuses.
- Migration note: The archived sprint board and breakdown are the historical sources, not running status.

- Action item: Item 2. Verify the 1 MiB Kestrel limit and route exceptions in both hosts before deployment. · Epic 3 · Owner Platform host maintainer · open.
- Action item: Item 3. Restore direct OpenBao metadata transport and verify it on .NET 11 with a configured proxy. · Epic 4 · Owner Secrets.Inventory maintainer · open.
- Action item: Item 4. Resolve the picomatch advisory or track the remaining exposure and review date. · Epic 4 · Owner Release-tooling maintainer · open.
- Action item: Item 5. Measure tenant enrollment read cost and preserve current-state checks. · Epic 5 · Owner Secrets.Inventory maintainer · open.
- Action item: Item 6. Propagate HTTP cancellation through to the profile authority. · Epic 5 · Owner Secrets.Inventory maintainer · open.
- Action item: Item 7. Remove temporary private keys after a failed run while retaining useful diagnostics. · Epic 1 · Owner Platform composition maintainer · open.
- Action item: Item 8. Validate the complete local snapshot before replacing the current Custody volume. · Epic 5 · Owner Custody maintainer · open.
- Action item: Item 9. Synchronize saturation-test workers before advancing the test clock. · Epic 5 · Owner Identity maintainer · open.
- Action item: Item 10. Extract signed-response encoding and covered transitions after the reliability fixes. · Epic 5 · Owner Secrets.Runtime maintainer · open.
- Action item: Item 11. Supply explicit script and EventStore paths and verify the five out-of-tree Protection cases. · Epic 5 · Owner Protection maintainer · open.
- Action item: Item 12. Record ext4 and native Protection results and investigate Custody recovery in the full suite. · Epic 5 · Owner QA and Custody maintainer · open.
- Action item: Item 13. Record the permanent-loss decision and verify restart with the intact volume before using the profile. · Epic 4 · Owner Data owner and platform operator · open.
- Action item: F1: Derive active v2 module identity from the declaration and verify renamed-root source binding plus duplicate guards; close the existing Story 1.3 deferral. · Epic 1 · Owner Builds maintainer · open.
- Action item: F2: Document and verify the Platform executable/configuration/routing registration handoff before enrollment run/debug and SM-2. · Epic 1 · Owner Platform maintainer · open.
- Action item: F3: Resolve the existing Parties catalog-fallback ledger item during owner-led enrollment and gate real pinned-consumer dependency-selectors after build-file changes. · Epic 1 · Owner Parties maintainer · open.
- Action item: F4: Repair package and owner negative fixtures without weakening provenance guards; complete the reference matrix and meaningful broad composition verification; retain the unresolved live timeout. · Epic 1 · Owner Platform test maintainer · open.
- Action item: F5: Add final integrated runtime-tuple and reachable-source evidence checks to Stories 2.8/3.11; require rerun or explicit accepted deviation for current-pin live claims. · Epic 1 · Owner Platform and Builds maintainers · open.
- Action item: F6: Resolve the existing local-versus-deployed parties GET /ready grant decision and align declaration scope, deploy ACL and tests before hosted qualification. · Epic 1 · Owner Tenants maintainer · open.

- Decision: 2026-12-19. [Epic 13](tickets/epic-qualify-the-works-registry/epic-qualify-the-works-registry.md) owns Works 6.1 Step 5b under R4 and R12. Pin completed deliverables from Epics 2 and 3 because their broader qualification work remains open. Preserve their gates and the Works plan.
