---
type: migration
title: BMad Method v6 to v7 migration
status: done
created: 2026-12-04
---

# BMad Method v6 to v7 migration

The user approved this scope in chat after confirming that active work carries into v7. Execute locally on the migration branch.

## Scope and decisions

- **Confirmed.** Carry the seven in-progress and two in-review stories into v7. Do not finish, downgrade or close them as part of the migration.
- **Proposed.** Keep the store in this repository. Use the configured source folders and one initiative, `initiative-platform`. The two architecture spines share Platform ownership and scope. No separate store, new workspace, submodule change or push.
- **Proposed.** Keep dated documents and spec versions. Fold unstarted numbered records into their entries and archive the originals. Keep loose standalone builds as direct inputs rather than inventing tickets. Preserve the existing evidence paths as explained below.
- **Proposed.** Work on the local `bmad/method-v7-migration` branch so the dependency fixes outside the migration can follow before integration. Commit the approved plan as the pre-move checkpoint. Commit each migration step that changes the tree, staging only approved paths. Never stage the backup, credentials or ignored build products.
- **Out of scope.** No edits outside the store except the named BMad customization. The engineering consumers listed in this plan need a separate update before merge. No unrelated application, CI, module or deployment change.

## Baseline and verified backup

- Baseline `18bf101a50fc93043394ee6d3b40505c3b1bbc8c`.
- Backup `.v6-v7-migration-backup-20261204-1954` contains the complete `_bmad/` and `_bmad-output/` trees, including ignored and hidden data. Recursive byte comparison with symlinks preserved passed for both trees. Git ignores the backup.
- Source `_bmad-output/planning-artifacts` contains 252 files. It includes the PRD, product brief, platform and custody architectures, sprint proposals and epic breakdown.
- Source `_bmad-output/implementation-artifacts` contains 27,842 files, including 127 numbered build records, the sprint board and retained evidence.
- The separate specs and party-mode trees contain 60 and 1 files respectively.
- Detected the v6 breakdown, sprint board, v6 build frontmatter, dated planning folders and SPEC.md runs. No active initiative, direct preview-layout breakdown, stories.yaml spec tree or 6.13 pre-release spec-and-memlog pair was found.
- A sorted walk of the verified backup reproduces the full file inventory. The folder mappings apply to every descendant, including single-run companion files and embedded evidence.

## Document and evidence moves

Unless marked unchanged or otherwise specified, destinations are relative to `_bmad-output/initiative-platform/`. Keep document run names and all descendants. For each main document that moves, add missing type, title and created metadata. Preserve dated and numbered versions.

| Source (under the output folder) | Destination | Treatment |
| --- | --- | --- |
| `planning-artifacts/prds/prd-platform-2026-09-27` | `prd-platform-2026-09-27/prd-platform-2026-09-27.md` | Move whole run. Rename `prd.md`. |
| `planning-artifacts/briefs/brief-platform-2026-09-27` | `brief-platform-2026-09-27/brief-platform-2026-09-27.md` | Move whole run. Rename `brief.md`. |
| `planning-artifacts/architecture/architecture-ext-protection-1-custody-2026-10-18` | `architecture-ext-protection-1-custody-2026-10-18/architecture-ext-protection-1-custody-2026-10-18.md` | Move whole run. Rename `ARCHITECTURE-SPINE.md`. |
| `planning-artifacts/architecture/architecture-platform-2026-09-27` | `architecture-platform-2026-09-27/architecture-platform-2026-09-27.md` | Move whole run. Rename `ARCHITECTURE-SPINE.md`. |
| `planning-artifacts/epics.md` | `archive-v6/epics.md` | Archive unchanged. |
| `planning-artifacts/implementation-readiness.md` | `implementation-readiness/implementation-readiness.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-09-27.md` | `sprint-change-proposal-2026-09-27/sprint-change-proposal-2026-09-27.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-09-28.md` | `sprint-change-proposal-2026-09-28/sprint-change-proposal-2026-09-28.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-10-01.md` | `sprint-change-proposal-2026-10-01/sprint-change-proposal-2026-10-01.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-08.md` | `sprint-change-proposal-2026-11-08/sprint-change-proposal-2026-11-08.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-09.md` | `sprint-change-proposal-2026-11-09/sprint-change-proposal-2026-11-09.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-15.md` | `sprint-change-proposal-2026-11-15/sprint-change-proposal-2026-11-15.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-18.md` | `sprint-change-proposal-2026-11-18/sprint-change-proposal-2026-11-18.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-19-architecture-validation.md` | `sprint-change-proposal-2026-11-19-architecture-validation/sprint-change-proposal-2026-11-19-architecture-validation.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-19-prd-acceptance.md` | `sprint-change-proposal-2026-11-19-prd-acceptance/sprint-change-proposal-2026-11-19-prd-acceptance.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-19.md` | `sprint-change-proposal-2026-11-19/sprint-change-proposal-2026-11-19.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-22-production-requirements.md` | `sprint-change-proposal-2026-11-22-production-requirements/sprint-change-proposal-2026-11-22-production-requirements.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-22.md` | `sprint-change-proposal-2026-11-22/sprint-change-proposal-2026-11-22.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-23.md` | `sprint-change-proposal-2026-11-23/sprint-change-proposal-2026-11-23.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-26-kafka-only.md` | `sprint-change-proposal-2026-11-26-kafka-only/sprint-change-proposal-2026-11-26-kafka-only.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-26.md` | `sprint-change-proposal-2026-11-26/sprint-change-proposal-2026-11-26.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-27.md` | `sprint-change-proposal-2026-11-27/sprint-change-proposal-2026-11-27.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-29-ad26-staging-and-promotion.md` | `sprint-change-proposal-2026-11-29-ad26-staging-and-promotion/sprint-change-proposal-2026-11-29-ad26-staging-and-promotion.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-29-eventstore-ad26-alignment.md` | `sprint-change-proposal-2026-11-29-eventstore-ad26-alignment/sprint-change-proposal-2026-11-29-eventstore-ad26-alignment.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-11-29.md` | `sprint-change-proposal-2026-11-29/sprint-change-proposal-2026-11-29.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-12-01-forgejo-runner-same-host-rootless.md` | `sprint-change-proposal-2026-12-01-forgejo-runner-same-host-rootless/sprint-change-proposal-2026-12-01-forgejo-runner-same-host-rootless.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-12-01.md` | `sprint-change-proposal-2026-12-01/sprint-change-proposal-2026-12-01.md` | Move into its own run folder. |
| `planning-artifacts/sprint-change-proposal-2026-12-03.md` | `sprint-change-proposal-2026-12-03/sprint-change-proposal-2026-12-03.md` | Move into its own run folder. |
| `specs/spec-5-4-coupled-installation-decision` | Same path | Keep independent or versioned spec unchanged. No story conversion. |
| `specs/spec-ext-secrets-1-interaction-custody` | `spec-ext-secrets-1-interaction-custody/spec-ext-secrets-1-interaction-custody.md` | Move whole run referenced by the planning or implementation sources. Rename SPEC.md. |
| `specs/spec-kubesphere-to-rancher` | `spec-kubesphere-to-rancher/spec-kubesphere-to-rancher.md` | Move whole run referenced by the planning or implementation sources. Rename SPEC.md. |
| `specs/spec-plat-es416-qh-q2-contract-implementation` | Same path | Keep independent or versioned spec unchanged. No story conversion. |
| `specs/spec-plat-es416-qh-q2-contract-implementation-r3` | Same path | Keep independent or versioned spec unchanged. No story conversion. |
| `specs/spec-plat-es416-qh-q2-contract-implementation-r4` | Same path | Keep independent or versioned spec unchanged. No story conversion. |
| `specs/spec-platform` | `spec-platform/spec-platform.md` | Move whole run referenced by the planning or implementation sources. Rename SPEC.md. |
| `specs/spec-production-actor-history-custody` | Same path | Keep independent or versioned spec unchanged. No story conversion. |
| `implementation-artifacts/sprint-status.yaml` | `archive-v6/sprint-status.yaml` | Archive unchanged. Move open and in-progress action items to initiative Notes, preserving epic and owner. |
| `implementation-artifacts/epic-*-context.md` | `archive-v6/` | Archive cached context unchanged. |
| `implementation-artifacts/deferred-work.md` | `deferred-work.md` | Move as a single ledger. Preserve IDs, statuses and historical provenance. |
| `implementation-artifacts/epic-1-retro-2026-10-22.md` | `tickets/epic-develop-a-module-against-its-minimum-environment/epic-develop-a-module-against-its-minimum-environment-retrospective.md` | Attach to Epic 1. Preserve the recorded rejected verdict. |
| `implementation-artifacts/evidence/ and implementation-artifacts/tests/` | Same paths | Proposed exception. Keep path-dependent verification receipts and evidence untouched. Link the evidence from the owning epic, or the initiative when scope is shared or unclear. |
| Unnumbered builds and other unrecognized implementation artifacts | Same paths | Existing direct build inputs and historical data keep their identities. No new tickets inferred. |
| `party-mode/` | Same path | Party Mode still reads it here. |

Create `initiative-platform/`, `backlog/`, `archive/`. Add .gitkeep only for created empty folders and remove only emptied legacy grouping folders. Use git mv for tracked artifacts. Preserve frozen intent and attestations. Never normalize qualification artifacts or rewrite checksums.

## Ticket tree and epic acceptance

The initiative and epics use the installed PO ticket template. Carry PRD FR-1 through FR-12 into initiative Requirements. Keep non-functional requirements and success measures traceable through the initiative and epic Requirements, Constraints and Done when. Preserve architecture and owner obligations as separately sourced local requirements where they do not map to a PRD FR.

| Epic | Destination under tickets/ | Board state | Coverage and proposed Done when |
| --- | --- | --- | --- |
| 1 | `epic-develop-a-module-against-its-minimum-environment` | in-progress | FR-2, FR-3. The reference workspace runs the declared minimum with direct-source debugging. Source/package identity, readiness and failure checks pass. |
| 2 | `epic-test-modules-against-real-services-locally-and-in-ci` | in-progress | FR-4, FR-5. Local and CI run ownership, candidate identity, isolation, attachment and cleanup are evidenced. Isolated tests run first. |
| 3 | `epic-run-the-complete-hexalith-system-locally-with-agent-access` | in-progress | FR-1, FR-2, FR-4, FR-12. The seven-module target and connected McpCli behavior are proven locally. SM-1–3 are evidenced. |
| 4 | `epic-publish-retained-releases-and-run-the-isolated-staging-environment` | in-progress | FR-10, FR-12, NFR-3. Retained release publication and receipts pass. Staging isolation, required foundations and readiness are evidenced. |
| 5 | `epic-gate-every-release-on-exact-release-staging-evidence` | in-progress | FR-6, NFR-1. Exact-release staging checks gate each promotion path with required provenance, scan and compatible-baseline evidence. |
| 6 | `epic-deploy-to-production-with-verification-and-one-shot-recovery-g1` | backlog | FR-7, FR-8, FR-10, NFR-1. The G1 path demonstrates verification, approved modes and exactly one safe recovery attempt where eligible. |
| 7 | `epic-control-production-access-explicitly` | backlog | FR-11, FR-12, NFR-3. Production-user access is explicit and reconciled. Permitted and denied operations and relevant isolation controls are evidenced. |
| 8 | `epic-recover-production-from-disaster-and-open-it-to-users-g2` | backlog | FR-8, FR-9, FR-10, NFR-1, NFR-2, NFR-3. Coverage, point recovery, erasure continuity and recovery drills meet the stated RPO/RTO and G2 criteria. |
| 9 | `epic-promote-releases-to-production-automatically-g3` | in-progress | FR-6, FR-8, FR-10, NFR-1. G3 proves compatibility, currency and promotion-stop behavior before automatic promotion is enabled. |
| 10 | `epic-complete-the-mvp-across-every-environment` | backlog | FR-6, FR-7, FR-9, FR-10, FR-12. All seven modules are enrolled where required and pass the full local, hosted and recovery acceptance criteria. |
| 11 | `epic-retire-legacy-hosting-and-module-specific-mcp-cli-surfaces` | backlog | FR-12. Legacy surfaces retire only after inventory parity, owner approval and verified cutover. |
| 12 | `epic-enroll-the-agents-host-composition-ext-host-1` | backlog | AR-51, owner composition contract. Owner declarations and exact-target joint qualification support availability of EXT-HOST-1 and EXT-SECRETS-1 together. |

Encode only explicit whole-epic dependencies as epic after edges. Preserve phase-specific gates as entry dependencies or explicit guards, notably the Epic 5 first-install gate preceding Epic 6 and the baseline-dependent staging tail needing Epic 6. Preserve early independent work and keep external owner prerequisites by name. Do not infer dependencies from list order.

### Active work carried forward

The sprint board controls classic story-level status. Any completed build slice under an open story stays visible as completed slice evidence, with original records preserved. The joined plan uses the board status.

| Ticket | Board → v7 | Proposed seed build record | Seed record status |
| --- | --- | --- | --- |
| 2.10 | in-progress → **in-progress** | `spec-2-10-qualify-the-runner-lifecycle-on-the-reference-composition.md` | in-progress |
| 3.6 | in-progress → **in-progress** | `spec-3-6-adopt-and-verify-the-released-local-mvp-tuple.md` | in-progress |
| 3.7 | review → **in-review** | `spec-3-7-onboard-a-run-scoped-folders-probe-caller.md` | done |
| 3.8 | review → **in-review** | `spec-3-8-execute-and-refuse-operations-through-local-mcpcli-cli-and-mcp.md` | done |
| 4.4 | in-progress → **in-progress** | `spec-4-4-apply-publication-and-operations-repository-controls.md` | in-progress |
| 4.11 | in-progress → **in-progress** | `spec-4-11-define-the-check-suite-contract-and-own-the-reference-suites.md` | done |
| 4.14 | in-progress → **in-progress** | `spec-4-14-build-staging-namespaces-storage-and-pod-and-network-isolation-2.md` | done |
| 4.17 | in-progress → **in-progress** | `spec-4-17-select-and-qualify-the-durable-production-broker-7.md` | done |
| 5.1 | in-progress → **in-progress** | `spec-5-1-decide-the-staging-evidence-policies.md` | in-progress |

### Entry and plan manifest

Each row creates one story entry under its epic, retaining the original ID and exact v6 board key in v6_key. Full acceptance criteria survive either in the joined plan or in an entry without a plan. Verification and covers trace to the original criteria and epic Requirements. Use the highest numbered build revision as the plan seed or the most recent committed record otherwise. Archive other original files unchanged and merge their criteria and history into the live plan. Do not create epic story leaf files.

| ID | Title | v6 key | v7 state | Plan seed or disposition | Other original records archived |
| --- | --- | --- | --- | --- | --- |
| 1.1 | Validate module declarations against the Platform declaration schema | `1-1-validate-module-declarations-against-the-platform-declaratio` | done | `story-validate-module-declarations-against-the-platform-declaration-schema-plan.md` ← `spec-1-1-validate-module-declarations.md` | — |
| 1.2 | Make the Builds catalog the single version authority | `1-2-make-the-builds-catalog-the-single-version-authority` | done | `story-make-the-builds-catalog-the-single-version-authority-plan.md` ← `spec-1-2-make-the-builds-catalog-the-single-version-authority.md` | — |
| 1.3 | Resolve one active-root source mapping | `1-3-resolve-one-active-root-source-mapping` | done | `story-resolve-one-active-root-source-mapping-plan.md` ← `spec-1-3-resolve-one-active-root-source-mapping.md` | — |
| 1.4 | Enforce the Platform identity and support package mode | `1-4-enforce-the-platform-identity-and-support-package-mode` | done | `story-enforce-the-platform-identity-and-support-package-mode-plan.md` ← `spec-1-4-enforce-the-platform-identity-and-support-package-mode.md` | — |
| 1.5 | Declare EventStore, Memories and Tenants for the reference composition | `1-5-declare-eventstore-memories-and-tenants-for-the-reference-co` | done | `story-declare-eventstore-memories-and-tenants-for-the-reference-composition-plan.md` ← `spec-1-5-declare-eventstore-memories-and-tenants-for-the-reference-composition.md` | — |
| 1.6 | Compose environments from declarations with one Platform Aspire model | `1-6-compose-environments-from-declarations-with-one-platform-asp` | done | `story-compose-environments-from-declarations-with-one-platform-aspire-model-plan.md` ← `spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md` | — |
| 1.7 | Ratify local Dapr conventions and bind component names | `1-7-ratify-local-dapr-conventions-and-bind-component-names` | done | `story-ratify-local-dapr-conventions-and-bind-component-names-plan.md` ← `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md` | — |
| 1.8 | Run and debug with readiness-aware startup and useful diagnostics | `1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagno` | done | `story-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics-plan.md` ← `spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md` | — |
| 1.9 | Ratify and pin the first Platform-accepted tool version | `1-9-ratify-and-pin-the-first-platform-accepted-tool-version` | done | `story-ratify-and-pin-the-first-platform-accepted-tool-version-plan.md` ← `spec-1-9-ratify-and-pin-the-first-platform-accepted-tool-version.md` | — |
| 1.10 | Run and debug EventStore and Memories from the Platform workspace | `1-10-run-and-debug-eventstore-and-memories-from-the-platform-work` | done | `story-run-and-debug-eventstore-and-memories-from-the-platform-workspace-plan.md` ← `spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md` | — |
| 1.11 | Run and debug McpCli from the Platform workspace | `1-11-run-and-debug-mcpcli-from-the-platform-workspace` | done | `story-run-and-debug-mcpcli-from-the-platform-workspace-plan.md` ← `spec-1-11-run-and-debug-mcpcli-from-the-platform-workspace.md` | — |
| 1.12 | Adopt Parties as the reference domain module | `1-12-adopt-parties-as-the-reference-domain-module` | done | `story-adopt-parties-as-the-reference-domain-module-plan.md` ← `spec-1-12-adopt-parties-as-the-reference-domain-module.md` | — |
| 1.13 | Publish the domain-module enrollment kit | `1-13-publish-the-domain-module-enrollment-kit` | done | `story-publish-the-domain-module-enrollment-kit-plan.md` ← `spec-1-13-publish-the-domain-module-enrollment-kit.md` | — |
| 2.1 | Decide the candidate and attachment policy | `2-1-decide-the-candidate-and-attachment-policy` | done | `story-decide-the-candidate-and-attachment-policy-plan.md` ← `spec-2-1-decide-the-candidate-and-attachment-policy.md` | — |
| 2.2 | Define the test environment descriptor and result contract | `2-2-define-the-test-environment-descriptor-and-result-contract` | done | `story-define-the-test-environment-descriptor-and-result-contract-plan.md` ← `spec-2-2-define-the-test-environment-descriptor-and-result-contract.md` | — |
| 2.3 | Make local composition resources run-scoped | `2-3-make-local-composition-resources-run-scoped` | done | `story-make-local-composition-resources-run-scoped-plan.md` ← `spec-2-3-make-local-composition-resources-run-scoped.md` | — |
| 2.4 | Provision a run-owned environment for a test suite | `2-4-provision-a-run-owned-environment-for-a-test-suite` | done | `story-provision-a-run-owned-environment-for-a-test-suite-plan.md` ← `spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md` | — |
| 2.5 | Apply outcome, retention and cleanup rules to local runs | `2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs` | done | `story-apply-outcome-retention-and-cleanup-rules-to-local-runs-plan.md` ← `spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md` | `spec-2-5-live-lifecycle-requalification.md` |
| 2.6 | Attach a run to a compatible environment | `2-6-attach-a-run-to-a-compatible-environment` | done | `story-attach-a-run-to-a-compatible-environment-plan.md` ← `spec-2-6-attach-a-run-to-a-compatible-environment.md` | — |
| 2.7 | Withdraw attached runs and keep failure retention | `2-7-withdraw-attached-runs-and-keep-failure-retention` | done | `story-withdraw-attached-runs-and-keep-failure-retention-plan.md` ← `spec-2-7-withdraw-attached-runs-and-keep-failure-retention.md` | — |
| 2.8 | Run CI integration on disposable runners with guaranteed cleanup | `2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cle` | done | `story-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup-plan.md` ← `spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md` | — |
| 2.9 | Migrate EventStore and Parties test fixtures to the environment descriptor | `2-9-migrate-eventstore-and-parties-test-fixtures-to-the-environm` | done | `story-migrate-eventstore-and-parties-test-fixtures-to-the-environment-descriptor-plan.md` ← `spec-2-9-migrate-eventstore-and-parties-fixtures-to-the-environment-descriptor.md` | — |
| 2.10 | Qualify the runner lifecycle on the reference composition | `2-10-qualify-the-runner-lifecycle-on-the-reference-composition` | in-progress | `story-qualify-the-runner-lifecycle-on-the-reference-composition-plan.md` ← `spec-2-10-qualify-the-runner-lifecycle-on-the-reference-composition.md` | — |
| 2.11 | Supervise attached runs and report the missing lifecycle producers | `2-11-supervise-attached-runs-and-report-the-missing-lifecycle-pr` | done | `story-supervise-attached-runs-and-report-the-missing-lifecycle-producers-plan.md` ← `spec-2-11-complete-the-parties-lifecycle-caller.md` | `spec-2-11-report-lifecycle-observations.md`, `spec-2-11-supervise-attached-declared-suite-runs.md` |
| 2.12 | Provision a run-owned workload-binding authority for disposable test environments | `2-12-provision-a-run-owned-workload-binding-authority-for-dispos` | done | `story-provision-a-run-owned-workload-binding-authority-for-disposable-test-environments-plan.md` ← `spec-2-12-provision-a-run-owned-workload-binding-authority.md` | — |
| 2.13 | Retire the historical tuple-replay lanes from Platform CI | `2-13-retire-the-historical-tuple-replay-lanes-from-platform-ci` | done | `story-retire-the-historical-tuple-replay-lanes-from-platform-ci-plan.md` ← `spec-2-13-retire-the-historical-tuple-replay-lanes-from-platform-ci.md` | — |
| 2.14 | Pin Builds and owner modules by released version | `2-14-pin-builds-and-owner-modules-by-released-version` | done | `story-pin-builds-and-owner-modules-by-released-version-plan.md` ← `spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md` | `spec-2-14-retire-sdk42-catalog-views.md`, `spec-2-14-reconcile-the-five-dependency-revisions.md`, `spec-2-14-admit-owner-packages-by-lock.md`, `spec-2-14-retire-package-admission-allowlists.md`, `spec-2-14-pin-builds-and-owner-modules-by-released-version.md` |
| 3.1 | Apply the candidate-selection policy to the runner contract | `3-1-apply-the-candidate-selection-policy-to-the-runner-contract` | done | `story-apply-the-candidate-selection-policy-to-the-runner-contract-plan.md` ← `spec-3-1-apply-the-candidate-selection-policy-to-the-runner-contract.md` | — |
| 3.2 | Compose the eventstore host with enrolled extension packages | `3-2-compose-the-eventstore-host-with-enrolled-extension-packages` | done | `story-compose-the-eventstore-host-with-enrolled-extension-packages-plan.md` ← `spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md` | `spec-3-2-extension-module-diagnostics.md`, `spec-3-2-extension-registration-owner.md` |
| 3.3 | Generate the run-scoped routing catalog | `3-3-generate-the-run-scoped-routing-catalog` | done | `story-generate-the-run-scoped-routing-catalog-plan.md` ← `spec-3-3-generate-the-run-scoped-routing-catalog.md` | — |
| 3.4 | Generate the local realm from the realm contract | `3-4-generate-the-local-realm-from-the-realm-contract` | done | `story-generate-the-local-realm-from-the-realm-contract-plan.md` ← `spec-3-4-generate-the-local-realm-from-the-realm-contract.md` | — |
| 3.5 | Provide the synthetic tenant in local and CI environments | `3-5-provide-the-synthetic-tenant-in-local-and-ci-environments` | done | `story-provide-the-synthetic-tenant-in-local-and-ci-environments-plan.md` ← `spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` | — |
| 3.6 | Run all seven MVP modules together locally | `3-6-run-all-seven-mvp-modules-together-locally` | in-progress | `story-run-all-seven-mvp-modules-together-locally-plan.md` ← `spec-3-6-adopt-and-verify-the-released-local-mvp-tuple.md` | `spec-3-6-qualify-the-complete-package-environment.md`, `spec-3-6-wire-the-complete-local-platform-environment.md`, `spec-3-6-create-the-synthetic-tenant-in-the-complete-run.md`, `spec-3-6-select-complete-environment-in-builds.md`, `spec-3-6-adopt-projects-in-local-composition.md`, `spec-3-6-run-all-seven-mvp-modules-together-locally.md` |
| 3.7 | Discover enabled operations through connected McpCli | `3-7-discover-enabled-operations-through-connected-mcpcli` | in-review | `story-discover-enabled-operations-through-connected-mcpcli-plan.md` ← `spec-3-7-onboard-a-run-scoped-folders-probe-caller.md` | `spec-3-7-discover-enabled-operations-through-connected-mcpcli.md` |
| 3.8 | Execute and refuse operations through local McpCli CLI and MCP | `3-8-execute-and-refuse-operations-through-local-mcpcli-cli-and-m` | in-review | `story-execute-and-refuse-operations-through-local-mcpcli-cli-and-mcp-plan.md` ← `spec-3-8-execute-and-refuse-operations-through-local-mcpcli-cli-and-mcp.md` | — |
| 3.9 | Prove candidate artifact identity in CI evidence | `3-9-prove-candidate-artifact-identity-in-ci-evidence` | backlog | Entry only | — |
| 3.10 | Record SM-1 evidence for the complete local environment | `3-10-record-sm-1-evidence-for-the-complete-local-environment` | backlog | Entry only | — |
| 3.11 | Record SM-2 evidence across every workspace | `3-11-record-sm-2-evidence-across-every-workspace` | backlog | Entry only | — |
| 3.12 | Record SM-3 evidence across every MVP module | `3-12-record-sm-3-evidence-across-every-mvp-module` | backlog | Entry only | — |
| 4.0 | Prove off-node backups and isolated restores | `4-0-prove-off-node-backups-and-isolated-restores` | done | `story-prove-off-node-backups-and-isolated-restores-plan.md` ← `4-0-prove-off-node-backups-and-isolated-restores.md` | `spec-4-0-prove-off-node-backups-and-isolated-restores.md`, `spec-4-0-4-3-start-urgent-kubernetes-upgrade-track.md` |
| 4.1 | Upgrade the cluster off Kubernetes 1.34 after verified backups | `4-1-upgrade-the-cluster-off-kubernetes-1-34-after-verified-backu` | done | `story-upgrade-the-cluster-off-kubernetes-1-34-after-verified-backups-plan.md` ← `4-1-upgrade-the-cluster-off-kubernetes-1-34-after-verified-backu.md` | — |
| 4.2 | Close public admin exposure and anonymous registry reads | `4-2-close-public-admin-exposure-and-anonymous-registry-reads` | done | `story-close-public-admin-exposure-and-anonymous-registry-reads-plan.md` ← `4-2-close-public-admin-exposure-and-anonymous-registry-reads.md` | — |
| 4.3 | Relocate the privileged Forgejo runner | `4-3-relocate-the-privileged-forgejo-runner` | done | `story-relocate-the-privileged-forgejo-runner-plan.md` ← `4-3-relocate-the-privileged-forgejo-runner.md` | — |
| 4.4 | Apply publication and operations repository controls | `4-4-apply-publication-and-operations-repository-controls` | in-progress | `story-apply-publication-and-operations-repository-controls-plan.md` ← `spec-4-4-apply-publication-and-operations-repository-controls.md` | — |
| 4.5 | Qualify the Aspire-to-Helm export with the reference composition | `4-5-qualify-the-aspire-to-helm-export-with-the-reference-composi` | done | `story-qualify-the-aspire-to-helm-export-with-the-reference-composition-plan.md` ← `spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md` | — |
| 4.6 | Encode release, attempt, qualification and Administrator records | `4-6-encode-release-attempt-qualification-and-administrator-recor` | done | `story-encode-release-attempt-qualification-and-administrator-records-plan.md` ← `spec-4-6-encode-release-attempt-qualification-and-administrator-records.md` | `spec-4-6-sign-staging-evidence-v2-decisions.md` |
| 4.7 | Provide the staging attempt, lock and promotion-stop store | `4-7-provide-the-staging-attempt-lock-and-promotion-stop-store` | done | `story-provide-the-staging-attempt-lock-and-promotion-stop-store-plan.md` ← `spec-4-7-provide-the-staging-attempt-lock-and-promotion-stop-store.md` | — |
| 4.8 | Maintain the module intake manifest | `4-8-maintain-the-module-intake-manifest` | done | `story-maintain-the-module-intake-manifest-plan.md` ← `spec-4-8-maintain-the-module-intake-manifest-2.md` | `spec-4-8-maintain-the-module-intake-manifest.md` |
| 4.9 | Ratify the hosted runtime and identity-event contracts | `4-9-ratify-the-hosted-runtime-and-identity-event-contracts` | backlog | Entry only · archive all | `spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md` |
| 4.10 | Define the recovery hook contract | `4-10-define-the-recovery-hook-contract` | done | `story-define-the-recovery-hook-contract-plan.md` ← `spec-4-10-define-the-recovery-hook-contract.md` | — |
| 4.11 | Define the check-suite contract and own the reference suites | `4-11-define-the-check-suite-contract-and-own-the-reference-suites` | in-progress | `story-define-the-check-suite-contract-and-own-the-reference-suites-plan.md` ← `spec-4-11-define-the-check-suite-contract-and-own-the-reference-suites.md` | — |
| 4.12 | Publish retained releases with provenance | `4-12-publish-retained-releases-with-provenance` | backlog | Entry only | — |
| 4.13 | Retain artifacts off the primary failure domain | `4-13-retain-artifacts-off-the-primary-failure-domain` | backlog | Entry only | — |
| 4.14 | Build staging namespaces, storage and pod and network isolation | `4-14-build-staging-namespaces-storage-and-pod-and-network-isolati` | in-progress | `story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md` ← `spec-4-14-build-staging-namespaces-storage-and-pod-and-network-isolation-2.md` | `spec-4-14-harden-offline-foundation-gates.md`, `spec-4-14-unblock-staging-foundation-approval.md`, `spec-4-14-live-apply-approval-package.md`, `spec-4-14-build-staging-namespaces-storage-and-pod-and-network-isolation.md` |
| 4.15 | Provide staging secrets through a per-environment OpenBao and tenant-key store | `4-15-provide-staging-secrets-through-a-per-environment-openbao-an` | backlog | Entry only · archive all | `spec-4-15-offline-staging-secrets.md` |
| 4.16 | Apply the staging Dapr trust domain and runtime policy | `4-16-apply-the-staging-dapr-trust-domain-and-runtime-policy` | backlog | Entry only | — |
| 4.17 | Select and qualify the durable production broker | `4-17-select-and-qualify-the-durable-production-broker` | in-progress | `story-select-and-qualify-the-durable-production-broker-plan.md` ← `spec-4-17-select-and-qualify-the-durable-production-broker-7.md` | `spec-4-17-select-and-qualify-the-durable-production-broker-6.md`, `spec-4-17-select-and-qualify-the-durable-production-broker-5.md`, `spec-4-17-select-and-qualify-the-durable-production-broker-4.md`, `spec-4-17-select-and-qualify-the-durable-production-broker-3.md`, `spec-4-17-select-and-qualify-the-durable-production-broker-2.md`, `spec-4-17-verify-the-prepared-broker-toolchain.md`, `spec-4-17-intake-dapr-1-19-2-broker-candidate.md`, `spec-4-17-prepare-rabbitmq-package-b-submission.md`, `spec-4-17-rabbitmq-package-b-local-contribution.md`, `spec-4-17-submit-rabbitmq-package-a-upstream-pr.md`, `spec-4-17-rabbitmq-package-a-local-contribution.md`, `spec-4-17-preserve-broker-qualification-packets-off-site.md`, `spec-4-17-apply-broker-remediation-recommendations.md`, `spec-4-17-offline-broker-remediation-successor.md`, `spec-4-17-select-and-qualify-the-durable-production-broker.md`, `spec-4-17-reconcile-candidate-01-startup-evidence.md`, `spec-4-17-investigate-broker-candidate-01-startup-failure.md`, `spec-4-17-run-and-assess-the-first-hosted-broker-candidate.md`, `spec-4-17-execute-the-first-platform-broker-candidate.md`, `spec-4-17-first-platform-broker-configuration-candidate.md`, `spec-4-17-local-ci-broker-guarantee-dispositions.md` |
| 4.18 | Serve staging through its own Gateway, hostnames and certificates | `4-18-serve-staging-through-its-own-gateway-hostnames-and-certific` | backlog | Entry only | — |
| 4.19 | Generate the staging realm and register staging clients | `4-19-generate-the-staging-realm-and-register-staging-clients` | backlog | Entry only | — |
| 4.20 | Run the staging executor and the module-code sandbox | `4-20-run-the-staging-executor-and-the-module-code-sandbox` | backlog | Entry only | — |
| 4.21 | Send staging telemetry to a per-environment sink | `4-21-send-staging-telemetry-to-a-per-environment-sink` | backlog | Entry only | — |
| 4.22 | Deploy the reference release to staging | `4-22-deploy-the-reference-release-to-staging` | backlog | Entry only | — |
| 4.23 | Restore staging data in place | `4-23-restore-staging-data-in-place` | backlog | Entry only | — |
| 4.24 | Use McpCli against staging | `4-24-use-mcpcli-against-staging` | backlog | Entry only | — |
| 4.25 | Prove staging-side isolation controls | `4-25-prove-staging-side-isolation-controls` | backlog | Entry only | — |
| 4.26 | Qualify Rancher and the management migration | `4-26-qualify-rancher-and-the-management-migration` | done | `story-qualify-rancher-and-the-management-migration-plan.md` ← `4-26-qualify-rancher-and-the-management-migration.md` | `spec-4-26-qualify-rancher-and-the-management-migration.md` |
| 4.27 | Retire KubeSphere without changing workload data | `4-27-retire-kubesphere-without-changing-workload-data` | done | `story-retire-kubesphere-without-changing-workload-data-plan.md` ← `4-27-retire-kubesphere-without-changing-workload-data.md` | `spec-4-27-retire-kubesphere-without-changing-workload-data.md`, `spec-4-27-record-drain-publisher-absence.md`, `spec-4-27-native-client-certificate-delivery.md`, `spec-4-27-independent-immutable-provider-transport.md`, `spec-4-27-recovery-execution-boundary.md`, `spec-4-27-recovery-adapter-preparation.md`, `spec-4-27-telemetry-postgresql-recovery-proposal.md` |
| 4.28 | Deploy Rancher and register the existing cluster | `4-28-deploy-rancher-and-register-the-existing-cluster` | backlog | Entry only · archive all | `4-28-deploy-rancher-and-register-the-existing-cluster.md` |
| 5.1 | Decide the staging evidence policies | `5-1-decide-the-staging-evidence-policies` | in-progress | `story-decide-the-staging-evidence-policies-plan.md` ← `spec-5-1-decide-the-staging-evidence-policies.md` | — |
| 5.2 | Decide the image and dependency vulnerability policy | `5-2-decide-the-image-and-dependency-vulnerability-policy` | done | `story-decide-the-image-and-dependency-vulnerability-policy-plan.md` ← `spec-5-2-decide-the-image-and-dependency-vulnerability-policy.md` | — |
| 5.3 | Validate critical-flow and smoke declarations for every included module | `5-3-validate-critical-flow-and-smoke-declarations-for-every-incl` | backlog | Entry only | — |
| 5.4 | Review tenant-lifecycle flows and handle leftover synthetic tenants | `5-4-review-tenant-lifecycle-flows-and-handle-leftover-synthetic` | backlog | Entry only · archive all | `spec-5-4-complete-ext-host-1.md`, `spec-5-4-oq-platform-host-binding.md`, `spec-5-4-enroll-agents-audit-queries-caller-authority.md`, `spec-5-4-ext-secrets-1-completion.md`, `spec-5-4-complete-coupled-secrets-host-delivery.md`, `spec-5-4-retained-operational-security-handoff.md`, `spec-5-4-shared-target-completion.md`, `spec-5-4-resolve-non-aws-custody-resources.md`, `spec-5-4-production-custody-lifecycle-foundation.md`, `spec-5-4-ext-secrets-1-ext-host-1-shared-delivery.md`, `spec-5-4-ext-host-1-full-qualification-verifier.md`, `spec-5-4-ext-host-1-runtime-composition.md`, `spec-5-4-ext-secrets-1-runtime-delivery.md` |
| 5.5 | Scan module and composed images against the vulnerability policy | `5-5-scan-module-and-composed-images-against-the-vulnerability-po` | backlog | Entry only | — |
| 5.6 | Run exact-release staging E2E in a serialized staging attempt | `5-6-run-exact-release-staging-e2e-in-a-serialized-staging-attemp` | backlog | Entry only | — |
| 5.7 | Rehearse a fresh install when production has no baseline | `5-7-rehearse-a-fresh-install-when-production-has-no-baseline` | backlog | Entry only | — |
| 5.8 | Rehearse the rollback set and record compatibility evidence | `5-8-rehearse-the-rollback-set-and-record-compatibility-evidence` | backlog | Entry only | — |
| 5.9 | Qualify the named recovery for a retained-data approved attempt | `5-9-qualify-the-named-recovery-for-a-retained-data-approved-atte` | backlog | Entry only | — |
| 5.10 | Reset staging for unadopted incompatible candidates | `5-10-reset-staging-for-unadopted-incompatible-candidates` | backlog | Entry only | — |
| 5.11 | Evaluate staging evidence for promotion | `5-11-evaluate-staging-evidence-for-promotion` | backlog | Entry only | — |
| 6.1 | Decide how rehearsal faults are injected | `6-1-decide-how-rehearsal-faults-are-injected` | backlog | Entry only | — |
| 6.2 | Decide the monitor and admission-check bounds | `6-2-decide-the-monitor-and-admission-check-bounds` | backlog | Entry only | — |
| 6.3 | Name the recovery deputy | `6-3-name-the-recovery-deputy` | backlog | Entry only | — |
| 6.4 | Stand up the off-site monitor, GitHub notification delivery and the dead-man check | `6-4-stand-up-the-off-site-monitor-github-notification-delivery-a` | backlog | Entry only | — |
| 6.5 | Complete G1 exposure, DNS and certificate controls | `6-5-complete-g1-exposure-dns-and-certificate-controls` | backlog | Entry only | — |
| 6.6 | Bring shared infrastructure current for G1 | `6-6-bring-shared-infrastructure-current-for-g1` | backlog | Entry only · archive all | `6-6-forgejo-server-upgrade-handoff.md` |
| 6.7 | Build the production environment layer | `6-7-build-the-production-environment-layer` | backlog | Entry only | — |
| 6.8 | Run the production executor outside the application cluster | `6-8-run-the-production-executor-outside-the-application-cluster` | backlog | Entry only · archive all | `spec-6-8-timesheets-staging-foundation-review.md`, `spec-6-8-timesheets-staging-composition.md` |
| 6.9 | Provide the production attempt, lock and stop store | `6-9-provide-the-production-attempt-lock-and-stop-store` | backlog | Entry only | — |
| 6.10 | Keep a durable per-cause promotion stop | `6-10-keep-a-durable-per-cause-promotion-stop` | backlog | Entry only | — |
| 6.11 | Generate the production realm and record admission grants | `6-11-generate-the-production-realm-and-record-admission-grants` | backlog | Entry only | — |
| 6.12 | Detect admission drift in both directions | `6-12-detect-admission-drift-in-both-directions` | backlog | Entry only | — |
| 6.13 | Report every attempt outcome through GitHub | `6-13-report-every-attempt-outcome-through-github` | backlog | Entry only | — |
| 6.14 | Refuse production attempts that fail a precondition | `6-14-refuse-production-attempts-that-fail-a-precondition` | backlog | Entry only | — |
| 6.15 | Bound every attempt's timing and fence takeovers | `6-15-bound-every-attempt-s-timing-and-fence-takeovers` | backlog | Entry only | — |
| 6.16 | Roll out and verify a production release | `6-16-roll-out-and-verify-a-production-release` | backlog | Entry only | — |
| 6.17 | Recover once automatically from a failed compatible deployment | `6-17-recover-once-automatically-from-a-failed-compatible-deployme` | backlog | Entry only | — |
| 6.18 | Run Administrator-approved attempts into empty or degraded production | `6-18-run-administrator-approved-attempts-into-empty-or-degraded-p` | backlog | Entry only | — |
| 6.19 | Redeploy the working baseline in place as Administrator or the deputy | `6-19-redeploy-the-working-baseline-in-place-as-administrator-or-t` | backlog | Entry only | — |
| 6.20 | Enforce the G1 recovery boundary | `6-20-enforce-the-g1-recovery-boundary` | backlog | Entry only | — |
| 6.21 | Build the shared rehearsal harness | `6-21-build-the-shared-rehearsal-harness` | backlog | Entry only | — |
| 6.22 | Guard shared-infrastructure changes with one controlled procedure | `6-22-guard-shared-infrastructure-changes-with-one-controlled-proc` | backlog | Entry only | — |
| 6.23 | Deploy the reference release to production with ingress closed and reach G1 | `6-23-deploy-the-reference-release-to-production-with-ingress-clos` | backlog | Entry only | — |
| 6.24 | Run the pre-G2 fault rehearsals in approved mode | `6-24-run-the-pre-g2-fault-rehearsals-in-approved-mode` | backlog | Entry only | — |
| 7.1 | Enforce production admission at every boundary | `7-1-enforce-production-admission-at-every-boundary` | backlog | Entry only | — |
| 7.2 | Administer production admission as Administrator only | `7-2-administer-production-admission-as-administrator-only` | backlog | Entry only | — |
| 7.3 | Re-check admission for asynchronous cross-module steps | `7-3-re-check-admission-for-asynchronous-cross-module-steps` | backlog | Entry only | — |
| 7.4 | Prove the SM-4 positive case with the temporary synthetic grant | `7-4-prove-the-sm-4-positive-case-with-the-temporary-synthetic-gr` | backlog | Entry only | — |
| 7.5 | Prove calling-surface restrictions in production | `7-5-prove-calling-surface-restrictions-in-production` | backlog | Entry only | — |
| 7.6 | Run the NFR-3 production isolation matrix | `7-6-run-the-nfr-3-production-isolation-matrix` | backlog | Entry only | — |
| 7.7 | Use McpCli against production | `7-7-use-mcpcli-against-production` | backlog | Entry only | — |
| 7.8 | Record SM-4 evidence for the reference composition | `7-8-record-sm-4-evidence-for-the-reference-composition` | backlog | Entry only | — |
| 8.1 | Procure prepared replacement capacity and select the recovery executor host | `8-1-procure-prepared-replacement-capacity-and-select-the-recover` | backlog | Entry only | — |
| 8.2 | Decide the reduced-recovery operating policy | `8-2-decide-the-reduced-recovery-operating-policy` | backlog | Entry only | — |
| 8.3 | Publish response coverage and record incident timing | `8-3-publish-response-coverage-and-record-incident-timing` | backlog | Entry only | — |
| 8.4 | Build the recovery inventory | `8-4-build-the-recovery-inventory` | backlog | Entry only | — |
| 8.5 | Back up production every 30 minutes with complete chains | `8-5-back-up-production-every-30-minutes-with-complete-chains` | backlog | Entry only | — |
| 8.6 | Keep tenant keys in separate custody | `8-6-keep-tenant-keys-in-separate-custody` | backlog | Entry only | — |
| 8.7 | Record usable recovery points at one declared cut | `8-7-record-usable-recovery-points-at-one-declared-cut` | backlog | Entry only | — |
| 8.8 | Monitor recovery-point freshness and coverage off-site | `8-8-monitor-recovery-point-freshness-and-coverage-off-site` | backlog | Entry only | — |
| 8.9 | Fence the failed environment and rebuild it on prepared capacity | `8-9-fence-the-failed-environment-and-rebuild-it-on-prepared-capa` | backlog | Entry only | — |
| 8.10 | Restore keys and data into quarantine with module recovery hooks | `8-10-restore-keys-and-data-into-quarantine-with-module-recovery-h` | backlog | Entry only | — |
| 8.11 | Rotate credentials and reconcile production admission after restore | `8-11-rotate-credentials-and-reconcile-production-admission-after` | backlog | Entry only | — |
| 8.12 | Verify, record the lost window and reopen service | `8-12-verify-record-the-lost-window-and-reopen-service` | backlog | Entry only | — |
| 8.13 | Preserve Memories erasure continuity through recovery | `8-13-preserve-memories-erasure-continuity-through-recovery` | backlog | Entry only | — |
| 8.14 | Prove the deputy's recovery capability | `8-14-prove-the-deputy-s-recovery-capability` | backlog | Entry only | — |
| 8.15 | Operate the reduced-recovery state after a disaster restore | `8-15-operate-the-reduced-recovery-state-after-a-disaster-restore` | backlog | Entry only | — |
| 8.16 | Qualify in-place data restore and named retained-data recovery | `8-16-qualify-in-place-data-restore-and-named-retained-data-recove` | backlog | Entry only | — |
| 8.17 | Run the isolated DR drill and prove RPO and RTO | `8-17-run-the-isolated-dr-drill-and-prove-rpo-and-rto` | backlog | Entry only | — |
| 8.18 | Retain production telemetry off-site for incident analysis | `8-18-retain-production-telemetry-off-site-for-incident-analysis` | backlog | Entry only | — |
| 8.19 | Open production to users (G2) | `8-19-open-production-to-users-g2` | backlog | Entry only | — |
| 9.1 | Decide the shared-infrastructure currency policy | `9-1-decide-the-shared-infrastructure-currency-policy` | done | `story-decide-the-shared-infrastructure-currency-policy-plan.md` ← `spec-9-1-decide-the-shared-infrastructure-currency-policy.md` | — |
| 9.2 | Run the shared-infrastructure currency check | `9-2-run-the-shared-infrastructure-currency-check` | backlog | Entry only · archive all | `spec-9-2-run-the-shared-infrastructure-currency-check.md` |
| 9.3 | Verify EventStore's G3 confirmations | `9-3-verify-eventstore-s-g3-confirmations` | backlog | Entry only | — |
| 9.4 | Rehearse deployment verification and one-shot recovery (SM-5, part 1) | `9-4-rehearse-deployment-verification-and-one-shot-recovery-sm-5` | backlog | Entry only | — |
| 9.5 | Rehearse the promotion-stop and approval rules (SM-5, part 2) | `9-5-rehearse-the-promotion-stop-and-approval-rules-sm-5-part-2` | backlog | Entry only | — |
| 9.6 | Rehearse release-mode, retained-data and infrastructure rules (SM-5, part 3) | `9-6-rehearse-release-mode-retained-data-and-infrastructure-rules` | backlog | Entry only | — |
| 9.7 | Suspend automatic promotion when policy changes | `9-7-suspend-automatic-promotion-when-policy-changes` | backlog | Entry only | — |
| 9.8 | Reach G3 and enable automatic promotion | `9-8-reach-g3-and-enable-automatic-promotion` | backlog | Entry only | — |
| 10.1 | Enroll Folders into staging | `10-1-enroll-folders-into-staging` | backlog | Entry only | — |
| 10.2 | Enroll Projects into staging | `10-2-enroll-projects-into-staging` | backlog | Entry only | — |
| 10.3 | Promote the full seven-module release to production | `10-3-promote-the-full-seven-module-release-to-production` | backlog | Entry only | — |
| 10.4 | Re-verify SM-4 across all seven modules | `10-4-re-verify-sm-4-across-all-seven-modules` | backlog | Entry only | — |
| 10.5 | Repeat the affected SM-5 rehearsals for the full composition | `10-5-repeat-the-affected-sm-5-rehearsals-for-the-full-composition` | backlog | Entry only | — |
| 10.6 | Repeat the DR drill with all seven modules | `10-6-repeat-the-dr-drill-with-all-seven-modules` | backlog | Entry only | — |
| 10.7 | Record MVP acceptance | `10-7-record-mvp-acceptance` | backlog | Entry only | — |
| 11.1 | Enforce the legacy-surface freeze in every composition | `11-1-enforce-the-legacy-surface-freeze-in-every-composition` | backlog | Entry only | — |
| 11.2 | Remove a retired legacy MCP/CLI surface from compositions and routes | `11-2-remove-a-retired-legacy-mcp-cli-surface-from-compositions-an` | backlog | Entry only | — |
| 11.3 | Retire a frozen domain-module AppHost after parity | `11-3-retire-a-frozen-domain-module-apphost-after-parity` | backlog | Entry only | — |
| 11.4 | Move the Works lane onto the declaration schema and retire the Works preview | `11-4-move-the-works-lane-onto-the-declaration-schema-and-retire-t` | backlog | Entry only | — |
| 12.1 | Declare Agents and its dependencies through the Platform schema | `12-1-declare-agents-and-its-dependencies-through-the-platform-sch` | backlog | Entry only | — |
| 12.2 | Compose Agents from a clean checkout and pass the EXT-HOST-1 verification | `12-2-compose-agents-from-a-clean-checkout-and-pass-the-ext-host-1` | backlog | Entry only | — |

Classic totals: 98 backlog, 44 done, 7 in-progress, 2 in-review.
Minimal plans with no matching source record: none.
Seed records without a locally resolvable recorded Platform baseline: 1.8, 4.26. A baseline recorded in a different repository remains historical evidence and is not converted into a Platform revision. Never infer a baseline from current HEAD.

### Numbered records outside the classic board

All numbered build records resolve to an existing classic ticket. No extra entry is proposed.

### Open action items

Carry 18 open or in-progress action items into initiative Notes. Keep the originals in the archived board.

- `audit-2026-11-19-host-request-limit` · Epic 3 · Platform host maintainer · Item 2. Verify the 1 MiB Kestrel limit and route exceptions in both hosts before deployment.
- `audit-2026-11-19-openbao-inventory-transport` · Epic 4 · Secrets.Inventory maintainer · Item 3. Restore direct OpenBao metadata transport and verify it on .NET 11 with a configured proxy.
- `audit-2026-11-19-release-tooling-advisory` · Epic 4 · Release-tooling maintainer · Item 4. Resolve the picomatch advisory or track the remaining exposure and review date.
- `audit-2026-11-19-tenant-inventory-reads` · Epic 5 · Secrets.Inventory maintainer · Item 5. Measure tenant enrollment read cost and preserve current-state checks.
- `audit-2026-11-19-profile-cancellation` · Epic 5 · Secrets.Inventory maintainer · Item 6. Propagate HTTP cancellation through to the profile authority.
- `audit-2026-11-19-composition-key-cleanup` · Epic 1 · Platform composition maintainer · Item 7. Remove temporary private keys after a failed run while retaining useful diagnostics.
- `audit-2026-11-19-custody-snapshot-restore` · Epic 5 · Custody maintainer · Item 8. Validate the complete local snapshot before replacing the current Custody volume.
- `audit-2026-11-19-identity-test-synchronization` · Epic 5 · Identity maintainer · Item 9. Synchronize saturation-test workers before advancing the test clock.
- `audit-2026-11-19-authority-receiver-maintenance` · Epic 5 · Secrets.Runtime maintainer · Item 10. Extract signed-response encoding and covered transitions after the reliability fixes.
- `audit-2026-11-19-protection-test-paths` · Epic 5 · Protection maintainer · Item 11. Supply explicit script and EventStore paths and verify the five out-of-tree Protection cases.
- `audit-2026-11-19-supported-qualification-runs` · Epic 5 · QA and Custody maintainer · Item 12. Record ext4 and native Protection results and investigate Custody recovery in the full suite.
- `audit-2026-11-19-erasure-root-decision` · Epic 4 · Data owner and platform operator · Item 13. Record the permanent-loss decision and verify restart with the intact volume before using the profile.
- `epic-1-retro-active-identity` · Epic 1 · Builds maintainer · F1: Derive active v2 module identity from the declaration and verify renamed-root source binding plus duplicate guards; close the existing Story 1.3 deferral.
- `epic-1-retro-enrollment-bindings` · Epic 1 · Platform maintainer · F2: Document and verify the Platform executable/configuration/routing registration handoff before enrollment run/debug and SM-2.
- `epic-1-retro-parties-catalog` · Epic 1 · Parties maintainer · F3: Resolve the existing Parties catalog-fallback ledger item during owner-led enrollment and gate real pinned-consumer dependency-selectors after build-file changes.
- `epic-1-retro-verification-fixtures` · Epic 1 · Platform test maintainer · F4: Repair package and owner negative fixtures without weakening provenance guards; complete the reference matrix and meaningful broad composition verification; retain the unresolved live timeout.
- `epic-1-retro-final-tuple-evidence` · Epic 1 · Platform and Builds maintainers · F5: Add final integrated runtime-tuple and reachable-source evidence checks to Stories 2.8/3.11; require rerun or explicit accepted deviation for current-pin live claims.
- `epic-1-retro-tenants-readiness-scope` · Epic 1 · Tenants maintainer · F6: Resolve the existing local-versus-deployed parties GET /ready grant decision and align declaration scope, deploy ACL and tests before hosted qualification.

### Retained evidence and other implementation inputs

Keep every descendant in place, byte for byte. The original source URIs are kept with the evidence. This avoids silently invalidating exact-source inventories, checksums and re-run scripts.

| Retained evidence root under implementation-artifacts/ | Files |
| --- | ---: |
| `evidence/1-10` | 38 |
| `evidence/1-11` | 33 |
| `evidence/1-12` | 199 |
| `evidence/1-13` | 405 |
| `evidence/2-10` | 237 |
| `evidence/2-11` | 168 |
| `evidence/2-12` | 122 |
| `evidence/2-13` | 407 |
| `evidence/2-14` | 17 |
| `evidence/2-14-reconcile` | 1 |
| `evidence/2-3` | 370 |
| `evidence/2-4` | 422 |
| `evidence/2-5` | 1,681 |
| `evidence/2-7` | 5 |
| `evidence/2-8` | 6,948 |
| `evidence/2-9` | 1,760 |
| `evidence/3-2` | 5,376 |
| `evidence/3-3` | 2,133 |
| `evidence/4-11` | 9 |
| `evidence/4-17` | 332 |
| `evidence/4-5` | 2,876 |
| `evidence/9-1` | 1 |
| `evidence/9-2` | 34 |
| `evidence/epic-1-retro-2026-10-22` | 72 |
| `evidence/epic-1-retro-remediation` | 51 |
| `evidence/epic-4` | 3,100 |
| `evidence/sm-2` | 188 |
| `evidence/story-1-7` | 571 |
| `evidence/story-3-6` | 18 |
| `evidence/story-4-6` | 13 |
| `evidence/story-4-6-delta-review` | 4 |
| `evidence/story-4-6-staging-evidence-v2` | 11 |
| `evidence/story-4-7` | 1 |
| `evidence/story-4-8` | 1 |
| `evidence/timesheets-6-8` | 49 |
| `evidence/workspace` | 2 |
| `tests/story-5-4-coupled-delivery-2026-10-25` | 1 |
| `tests/story-5-4-coupled-delivery-2026-10-29-plan` | 3 |
| `tests/story-5-4-coupled-delivery-resume-2026-10-29` | 3 |

The following top-level files also stay in place as standalone inputs or unrecognized historical artifacts.

- `handoff-2-12-stop-save-20261113.md`
- `handoff-2-8-stop-save-20261108.md`
- `spec-bind-run-scoped-catalog-consumer.md`
- `spec-builds-v2-module-test-runner-prerequisite.md`
- `spec-cicd-13-platform-handoff.md`
- `spec-epic-1-retro-remediation.md`
- `spec-explicit-gateway-query-binding.md`
- `spec-ext-protection-1-custody-guard-admission.md`
- `spec-ext-protection-1-custody-provider.md`
- `spec-ext-protection-1-production-engine.md`
- `spec-ext-secrets-1-approved-custody-continuation.md`
- `spec-ext-secrets-1-authority-admin-channel-hardening.md`
- `spec-ext-secrets-1-custody-current-inventory-binding.md`
- `spec-ext-secrets-1-custody-permitted-reference-startup-hardening.md`
- `spec-ext-secrets-1-exact-target-runtime-qualification.md`
- `spec-ext-secrets-1-f1-analyzer-build-fix.md`
- `spec-ext-secrets-1-f1-dapr-contract.md`
- `spec-ext-secrets-1-f1-local-transport.md`
- `spec-ext-secrets-1-f1-transport-completion.md`
- `spec-ext-secrets-1-isolated-custody-maintenance-recovery-hardening.md`
- `spec-ext-secrets-1-isolated-provider-inventory-installation.md`
- `spec-ext-secrets-1-isolated-runtime-provisioning.md`
- `spec-ext-secrets-1-live-delivery.md`
- `spec-ext-secrets-1-next-maintenance-baseline-reconciliation.md`
- `spec-ext-secrets-1-runtime-delivery.md`
- `spec-ext-secrets-1-semantic-custody-provider.md`
- `spec-ext-secrets-1-story-5-4-completion.md`
- `spec-fix-parties-attached-lifecycle-package.md`
- `spec-ir-2026-12-01-2-close-eventstore-publication-authority-gap.md`
- `spec-next-ten-deferred-items-2.md`
- `spec-next-ten-deferred-items.md`
- `spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
- `spec-plat-es416-qh-qualification-handoff.md`
- `spec-reconcile-retained-routing-catalog-work.md`
- `spec-staging-foundation-sole-operator.md`
- `spec-synchronize-and-release-current-platform.md`
- `spec-ten-selected-runtime-deferred-items.md`
- `spec-timesheets-3-6-deployment-enrollment-prerequisite.md`
- `spec-timesheets-opt-in-host-binding.md`
- `spec-timesheets-staging-upgrade-handoff.md`
- `spec-update-and-release-workspace.md`
- `story-2-8-session-handoff-20261106-0749.md`
- `story-2-8-session-handoff-20261108.md`
- `story-3-3-session-handoff.md`

## References and configuration

- Compute the full file relocation map. Rewrite live references within the store, including project-relative input fields and links in moved documents. Verify targets. Leave archived and unmoved records unchanged, and separately list already-dead paths and path-bound artifacts.
- Set `[core].active_initiative = "initiative-platform"` in `_bmad/custom/config.user.toml` while keeping existing personal answers. Keep core.output_folder, module topology settings and the installer-managed BMM paths unchanged. The configured TEA folder is outside the moved tree. No existing PO template override needs retirement.
- `eng/verify-platform-pins.py:70` and `eng/works_host_snapshot.py:33` hard-code the old main architecture path. They need a separately authorized follow-up before merging. The migration itself will report these and other external paths. Do not blanket-rewrite historical references in JSON receipts or source snapshots.
- The index below contains 6,765 tracked line hits across 302 files outside the store and BMad install trees. These are review locations, not all actionable references.

<details>
<summary>External path references by file and line</summary>

- `.claude/skills/bmad-spec/SKILL.md` · 158
- `.claude/skills/bmad-workflow-builder/assets/sample-customize-product-brief.toml` · 27
- `.gitattributes` · 28, 31, 32, 33, 34, 123, 126, 129, 130, 152, 153, 154, 171, 174, 175, 178, 179, 185, 209, 210
- `.gitignore` · 96
- `AGENTS.md` · 6, 28
- `README.md` · 352, 354, 356, 484, 490, 500
- `checks/reference/README.md` · 60
- `docs/contracts/ad26-preparation/README.md` · 55, 99, 100, 102, 103
- `docs/contracts/ad26-preparation/approved-review-index.json` · 10, 18, 26, 34, 50, 58
- `docs/contracts/ad26-preparation/architecture-ratification.draft.json` · 12
- `docs/contracts/ad26-preparation/platform-deployment-ratification.draft.json` · 12
- `docs/contracts/ad26-preparation/profile-template.draft.json` · 15
- `docs/contracts/ad26-preparation/review-index.json` · 10, 18, 26, 34, 50, 58
- `docs/contracts/attempt-store-v1.md` · 53
- `docs/contracts/candidate-and-attachment-policy-v1.md` · 19, 20, 21
- `docs/contracts/hosted-profile-binding-v1.md` · 114
- `docs/contracts/hosted-profile-binding-v2.md` · 35
- `docs/contracts/hosted-profile-v2-adoption.json` · 23, 70, 76
- `docs/contracts/image-and-dependency-vulnerability-policy-v1.md` · 77
- `docs/contracts/shared-infrastructure-currency-policy-v1.md` · 13, 22, 23
- `docs/contracts/staging-evidence-policy-v1.md` · 23, 24, 25, 26
- `docs/contracts/staging-evidence-policy-v2.md` · 3, 15, 35, 43
- `docs/contracts/test-environment-v1.md` · 462, 527, 529
- `docs/contracts/test-environment-v2.md` · 4, 6, 233
- `docs/current-tuple-preparation.md` · 266, 274
- `docs/domain-module-enrollment.md` · 153
- `docs/implementation/actor-history-lifecycle-2026-10-07.md` · 13
- `docs/implementation/custody-lifecycle-foundation-2026-10-25/REVIEWED-DELIVERY.md` · 46
- `docs/implementation/custody-lifecycle-foundation-2026-10-25/reviewed-source-inventory.json` · 24
- `docs/implementation/custody-lifecycle-foundation-2026-10-25/source-inventory.json` · 8, 20, 2028
- `docs/implementation/custody-lifecycle-foundation-2026-10-25/verification/independent-review-input.diff` · 2393, 2405, 4413
- `docs/implementation/custody-lifecycle-foundation-2026-10-25/verification/parent-final-0jlkab4n/commands.json` · 200
- `docs/implementation/custody-lifecycle-foundation-2026-10-25/verification/parent-final-l3qf1w_t/commands.json` · 200
- `docs/implementation/custody-lifecycle-foundation-2026-10-25/verification/pre-review-snapshot/source-inventory.json` · 8, 20, 2028
- `docs/implementation/ext-host-1-continuation-2026-11-02/README.md` · 17, 18
- `docs/implementation/ext-host-1-gap-evidence-2026-11-02/README.md` · 11, 12
- `docs/implementation/ext-parties-1-custody-direction-2026-10-25.md` · 3, 21
- `docs/implementation/ext-parties-1-custody-proposal-2026-10-25/FINAL-RESULT.json` · 68, 73, 78, 83, 146
- `docs/implementation/ext-parties-1-custody-proposal-2026-10-25/input-sources.json` · 9, 13, 17
- `docs/implementation/ext-parties-1-custody-proposal-2026-10-25/preservation-after.json` · 1374, 1381, 1388, 1395, 1402, 1409, 1416, 1423, 1430, 1437, 1444, 1451, 1458, 1465, 1472, 1479, 1486, 1493, 1500, 1507, 1514, 1521, 1528, 1535, 1542, 1549, 1556, 1563, 1570, 1577, 1584, 1591, 1598, 1605, 1612, 1619, 1626, 1633, 1640, 1647, 1654, 1661, 1668, 1675, 1682, 1689, 1696, 1703, 1710, 1717, 1724, 1731, 1738, 1745, 1752, 1759, 1766, 1773, 1780, 1787, 1794, 1801, 1808, 1815, 1822, 1829, 1836, 1843, 1850, 1857, 1864, 1871, 1878, 1885, 1892, 1899, 1906, 1913, 1920, 1927, 1934, 1941, 1948, 1955, 1962, 1969
- `docs/implementation/ext-parties-1-custody-proposal-2026-10-25/preservation-before.json` · 9, 25, 33, 820, 824, 828, 832, 836, 840, 844, 848, 852, 856, 860, 864, 868, 872, 876, 880, 884, 888, 892, 896, 900, 904, 908, 912, 916, 920, 924, 928, 932, 936, 940, 944, 948, 952, 956, 960, 964, 968, 972, 976, 980, 984, 988, 992, 996, 1000, 1004, 1008, 1012, 1016, 1020, 1024, 1028, 1032, 1036, 1040, 1044, 1048, 1052, 1056, 1060, 1064, 1068, 1072, 1076, 1080, 1084, 1088, 1092, 1096, 1100, 1104, 1108, 1112, 1116, 1120, 1124, 1128, 1132, 1136, 1140, 1144, 1148, 1152, 1156, 1160
- `docs/implementation/ext-parties-1-custody-proposal-2026-10-25/review-repairs/before-manifest.json` · 4
- `docs/implementation/ext-parties-1-custody-proposal-2026-10-25/review-repairs/verifier-before-review.ps1` · 9
- `docs/implementation/ext-parties-1-custody-proposal-2026-10-25/source-verification/evidence-reservation-dtdg71_p/original/eng/verify-ext-parties-1.ps1` · 9
- `docs/implementation/ext-parties-1-custody-proposal-2026-10-25/source-verification/evidence-reservation-dtdg71_p/provenance-after.json` · 24, 48, 72
- `docs/implementation/ext-parties-1-custody-proposal-2026-10-25/source-verification/evidence-reservation-dtdg71_p/provenance-before.json` · 24, 48, 72
- `docs/implementation/ext-parties-1-custody-proposal-2026-10-25/source-verification/evidence-reservation-dtdg71_p/verified-source/eng/verify-ext-parties-1.ps1` · 9
- `docs/implementation/ext-parties-1-custody-proposal-2026-10-25/source-verification/lifecycle-hardening-1pt6kz0x/manifest.json` · 4
- `docs/implementation/ext-parties-1-custody-proposal-2026-10-25/source-verification/lifecycle-hardening-1pt6kz0x/provenance-after.json` · 24, 72
- `docs/implementation/ext-parties-1-custody-proposal-2026-10-25/source-verification/lifecycle-hardening-1pt6kz0x/provenance-before.json` · 25, 115
- `docs/implementation/ext-parties-1-platform-prerequisites-2026-10-18/README.md` · 30, 48
- `docs/implementation/ext-parties-1-platform-prerequisites-2026-10-18/preservation.json` · 17, 21, 22, 40, 44, 45, 88, 89, 100, 114, 119, 120, 149
- `docs/implementation/ext-parties-1-platform-prerequisites-2026-10-18/sources.json` · 69, 78, 105, 114, 141, 177, 186, 204, 213
- `docs/implementation/ext-parties-1-platform-prerequisites-2026-10-18/validation.json` · 450
- `docs/implementation/ext-protection-1-custody-design-2026-10-18.md` · 7, 22
- `docs/implementation/ext-protection-1-erc-component-delivery-2026-10-29.md` · 171
- `docs/implementation/ext-protection-1-erc-components-2026-10-29/source-inventory.json` · 9
- `docs/implementation/ext-protection-1-erc-final-source-2026-10-29/source-inventory.json` · 20, 21
- `docs/implementation/ext-protection-1-loop10/current-graph-314ddb04c56c/git-after.json` · 6, 7, 8, 15, 31, 32, 33, 34
- `docs/implementation/ext-protection-1-loop10/current-graph-314ddb04c56c/git-before.json` · 6, 7, 8, 14, 30, 31, 32, 33
- `docs/implementation/ext-protection-1-loop10/current-graph-314ddb04c56c/package.py` · 25, 26
- `docs/implementation/ext-protection-1-loop10/current-graph-314ddb04c56c/selected-source/platform/.gitattributes` · 26, 29, 30, 31, 32
- `docs/implementation/ext-protection-1-loop10/current-graph-314ddb04c56c/verification.json` · 116, 121
- `docs/implementation/ext-protection-1-loop10/deferred-rows-af01b493fa91/git-after.json` · 6, 7, 8, 21, 22, 23, 24, 25, 26, 27, 48, 49, 50, 51
- `docs/implementation/ext-protection-1-loop10/deferred-rows-af01b493fa91/package.py` · 23, 214
- `docs/implementation/ext-protection-1-loop10/ext-protection-loop10-resume-27fe4f343c1a/package.py` · 57, 58
- `docs/implementation/ext-protection-1-loop10/ext-protection-loop10-resume-27fe4f343c1a/selected-source/platform/.gitattributes` · 26, 29, 30, 31, 32
- `docs/implementation/ext-protection-1-loop10/ext-protection-loop10-resume-27fe4f343c1a/spec-context.json` · 3, 8
- `docs/implementation/ext-protection-1-loop10/native-fixtures-44662c3e1c3a/evidence-scripts/finish_handback.py` · 19
- `docs/implementation/ext-protection-1-loop10/native-fixtures-44662c3e1c3a/parent-preservation/before.json` · 4
- `docs/implementation/ext-protection-1-loop10/source-gaps-7b5a4e938648/implementation-baseline.json` · 7, 11
- `docs/implementation/ext-protection-1-loop10/source-gaps-7b5a4e938648/parent-verification/verify-v2.py` · 43
- `docs/implementation/ext-protection-1-loop10/source-gaps-7b5a4e938648/parent-verification/verify.py` · 43
- `docs/implementation/ext-protection-1-loop10/source-gaps-7b5a4e938648/spec-before.md` · 11
- `docs/implementation/ext-protection-1-loop2-2026-10-29/authority-inputs-before-handback.json` · 4
- `docs/implementation/ext-protection-1-loop2-2026-10-29/handback-document-inventory.json` · 3
- `docs/implementation/ext-protection-1-loop3-2026-10-29/handback-documents.json` · 4
- `docs/implementation/ext-protection-1-loop3-2026-10-29/original-baseline-task-delta.patch` · 2831
- `docs/implementation/ext-protection-1-loop4/freezes/v1/source-manifest.json` · 17940
- `docs/implementation/ext-protection-1-loop4/freezes/v2/source-manifest.json` · 17940
- `docs/implementation/ext-protection-1-loop4/freezes/v3/source-manifest.json` · 17940
- `docs/implementation/ext-protection-1-loop4/freezes/v4/source-manifest.json` · 17940
- `docs/implementation/ext-protection-1-loop4/handback-document-inventory.json` · 3
- `docs/implementation/ext-protection-1-loop4/original-baseline-task-delta.patch` · 17184
- `docs/implementation/ext-protection-1-loop5/verification-tools/ext-protection-loop5-finalize.py` · 20
- `docs/implementation/ext-protection-1-loop5/verification-tools/ext-protection-loop5-seal-audit.py` · 17
- `docs/implementation/ext-protection-1-loop6/verification/finalize-packet.py` · 32
- `docs/implementation/ext-protection-1-loop6/verification/keep-preservation-audit-final.json` · 10
- `docs/implementation/ext-protection-1-loop6/verification/keep-preservation-audit.json` · 10
- `docs/implementation/ext-protection-1-loop6/verification/register-preservation.json` · 2
- `docs/implementation/ext-protection-1-loop7/acceptance-artifact-inventory.json` · 3
- `docs/implementation/ext-protection-1-loop7/verification/initial-authorities.json` · 3, 11
- `docs/implementation/ext-protection-1-parent-merged-2026-10-30/loop5/review6/escalation.md` · 9
- `docs/implementation/ext-protection-1-parent-merged-2026-10-30/loop5/review6/final-source-check.json` · 6, 18
- `docs/implementation/ext-protection-1-parent-merged-2026-10-30/loop5/verification.json` · 483, 495
- `docs/implementation/ext-protection-1-parent-merged-2026-10-30/loop6/eventstore-candidate-preflight.json` · 2
- `docs/implementation/ext-protection-1-parent-merged-2026-10-30/loop6/platform-candidate-preflight.json` · 2
- `docs/implementation/ext-protection-1-parent-merged-2026-10-30/loop7/audit-original-diff.py` · 18
- `docs/implementation/ext-protection-1-parent-merged-2026-10-30/loop7/eventstore-candidate-preflight.json` · 2
- `docs/implementation/ext-protection-1-parent-merged-2026-10-30/loop7/original-baseline-diff-audit.json` · 109, 1886
- `docs/implementation/ext-protection-1-parent-merged-2026-10-30/loop7/platform-candidate-preflight.json` · 2
- `docs/implementation/ext-protection-1-rederived-2026-10-29/rederived-file-inventory.json` · 4
- `docs/implementation/ext-protection-1-rederived-2026-10-29/source-file-inventory.json` · 10
- `docs/implementation/ext-protection-1-rederived-2026-10-29/verification.json` · 102
- `docs/implementation/ext-secrets-1-completion-2026-10-19/INPUTS.md` · 30
- `docs/implementation/ext-secrets-1-completion-2026-10-19/input-resolution-ledger.json` · 1
- `docs/implementation/ext-secrets-1-completion-2026-10-19/input-resolution-provisioning-requests.json` · 1
- `docs/implementation/ext-secrets-1-continuation-2026-10-20/input-resolution-ledger.json` · 1
- `docs/implementation/ext-secrets-1-continuation-2026-10-20/input-resolution-provisioning-requests.json` · 1
- `docs/implementation/ext-secrets-1-erasure-authority-2026-10-20/OWNER-APPROVAL.md` · 18
- `docs/implementation/ext-secrets-1-erasure-authority-2026-10-20/SHA256SUMS` · 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
- `docs/implementation/ext-secrets-1-erasure-authority-2026-10-20/VALIDATION.md` · 15
- `docs/implementation/ext-secrets-1-erasure-authority-2026-10-20/approval-basis/decision.md` · 13
- `docs/implementation/ext-secrets-1-erasure-authority-2026-10-20/approval-basis/pre-approval-SHA256SUMS` · 1, 2, 3, 4, 5, 6, 7
- `docs/implementation/ext-secrets-1-erasure-authority-2026-10-20/source-bindings.json` · 83, 88, 91, 96, 104, 109
- `docs/implementation/ext-secrets-1-erasure-authority-decision-2026-10-20.md` · 17
- `docs/implementation/ext-secrets-1-operational-security-2026-11-02/README.md` · 3
- `docs/implementation/ext-secrets-1-operational-security-2026-11-02/source-gate-repair-verification.json` · 67, 68
- `docs/implementation/ext-secrets-1-semantic-provider-2026-10-22/final-source-inventory.json` · 1520, 1535, 1540
- `docs/implementation/ext-secrets-1-semantic-provider-2026-10-22/source-inventory.json` · 392, 404, 408
- `docs/implementation/g1-durable-task-scope-decision.md` · 7
- `docs/implementation/hosted-profile-v1-mapping-assessment.md` · 69
- `docs/implementation/identity-event-capture-lag-measurement-proposal.md` · 11, 15
- `docs/implementation/story-1-17-readiness-qualification-2026-10-17.json` · 147, 686, 693
- `docs/implementation/story-1-17-readiness-qualification-2026-10-17/preservation-audit.txt` · 8
- `docs/implementation/story-4-17-broker-candidate-01-hosted-attempt-2.md` · 13
- `docs/implementation/story-4-17-broker-candidate-01-hosted.md` · 42, 43, 72, 73, 74, 75, 76, 77, 82, 86, 91, 93
- `docs/implementation/story-4-17-broker-candidate-01-packet-diagnosis.md` · 9
- `docs/implementation/story-4-17-broker-candidate-01-startup-investigation.md` · 18, 20, 36, 59, 61, 109, 110, 121, 126, 130, 142, 145, 154, 155, 164, 236
- `docs/implementation/story-4-17-broker-candidate-01-startup-reconciliation.md` · 13, 14, 99, 151, 154
- `docs/implementation/story-4-17-broker-candidate-01.md` · 233
- `docs/implementation/story-4-17-broker-candidate-02-hosted-attempt-1.md` · 9
- `docs/implementation/story-4-17-broker-candidate-02-proposal.md` · 14, 47
- `docs/implementation/story-4-17-custody/final-local-checks.json` · 7
- `docs/implementation/story-4-17-custody/plan.md` · 4
- `docs/implementation/story-4-17-custody/unchanged-inputs.json` · 6, 11, 16, 21, 36, 41, 46
- `docs/implementation/story-4-17-local-broker-dispositions-2026-11-10.md` · 57, 95
- `docs/implementation/story-4-17-next-candidate-intake.md` · 32, 34, 520, 762, 763, 764, 771, 865, 866, 875, 876, 981, 988, 1025, 1034, 1165, 1198, 1199, 1218
- `docs/implementation/story-4-17-upstream/package-a-local-2026-11-14/artifact-manifest.json` · 17
- `docs/implementation/story-4-17-upstream/package-a-local-2026-11-14/preservation-before.json` · 5, 6, 8, 9, 10
- `docs/implementation/story-4-17-upstream/package-a-local-2026-11-14/review.md` · 22
- `docs/implementation/story-4-17-upstream/package-a-local-2026-11-14/verify-artifacts.py` · 63, 64
- `docs/implementation/story-4-17-upstream/package-a-pr-2026-11-14/eventstore-submission-records.patch` · 1, 3, 4, 13
- `docs/implementation/story-4-17-upstream/package-b-submission-2026-11-14/preservation-baseline.json` · 3, 400
- `docs/implementation/story-4-17-upstream/package-b-submission-2026-11-14/publication/submission-receipt.json` · 314
- `docs/implementation/story-4-17-upstream/plan.json` · 14
- `docs/implementation/story-4-17-upstream/receipts.json` · 12
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/D2-provisioning-request-2026-10-28.md` · 5
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/SHA256SUMS` · 1
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-commands.md` · 129
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-decision.md` · 40
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/d2-resource-verification-2026-10-28.json` · 35, 36, 67
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/metadata-transport-reconciliation-2026-10-29/prior-README.md` · 5
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/metadata-transport-reconciliation-2026-10-29/prior-owner-decisions.json` · 172, 447, 451, 455, 459, 463, 467, 963
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/metadata-transport-reconciliation-2026-10-29/prior-spec.md` · 14, 15
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/metadata-transport-reconciliation-2026-10-29/provenance.json` · 17, 329, 333
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/metadata-transport-reconciliation-2026-10-29/provider-resume/evidence-manifest.json` · 125
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/metadata-transport-reconciliation-2026-10-29/verification.json` · 291, 295, 1395, 2427, 2431, 2547, 2551, 2555
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/metadata-transport-reconciliation-2026-10-29/verification.workspace-2026-10-29.json` · 291, 295, 1395, 2467, 2471, 2587, 2591, 2595
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/metadata-transport-reconciliation-2026-10-29/verify_reconciliation.py` · 17, 18
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/mvp-scope-amendment-2026-10-28.json` · 9, 49, 124
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/operational-priority-2026-10-29/decision.json` · 177
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/operational-priority-2026-10-29/owner-decisions.validation-observation.json` · 172, 447, 451, 455, 459, 463, 467
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/operational-priority-2026-10-29/prior-README.md` · 5
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/operational-priority-2026-10-29/prior-owner-decisions.json` · 172, 447, 451, 455, 459, 463, 467
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/operational-priority-2026-10-29/prior-spec-5-4-complete-coupled-secrets-host-delivery.md` · 12, 13
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/operational-priority-2026-10-29/verification.json` · 242, 246, 339
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/owner-decisions.before-ext-parties-1-handoff-2026-10-29.json` · 172
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/preservation-observation.json` · 5, 11, 17
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/reuse-adoption-2026-10-28.json` · 43, 44, 45, 46
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/source-and-enrollment-observation.json` · 6, 12, 18, 24
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/superseded-aws-proposal/SHA256SUMS.original` · 1
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/superseded-aws-proposal/SPEC.md.original` · 5
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/superseded-aws-proposal/installation-commands.md.original` · 248
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/superseded-aws-proposal/installation-decision.md.original` · 40
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/superseded-aws-proposal/legacy-draft.md.original` · 10, 11
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/installation-evidence/superseded-aws-proposal/snapshot-index.json` · 31
- `docs/implementation/story-5-4-coupled-delivery-2026-10-25/owner-decisions.json` · 198, 327, 516, 520, 524, 528, 532, 536, 1035
- `docs/implementation/story-5-4-operational-security-2026-10-28/README.md` · 5
- `docs/implementation/story-5-4-operational-security-2026-10-28/accepted-scope-snapshot.md` · 5, 26, 51
- `docs/implementation/story-5-4-operational-security-2026-10-28/preparation-evidence/bound-inputs-invocations.json` · 20
- `docs/implementation/story-5-4-operational-security-2026-10-28/preparation-evidence/clean-invocations.json` · 25, 116
- `docs/implementation/story-5-4-operational-security-2026-10-28/preparation-evidence/invocations.json` · 23, 42, 52
- `docs/implementation/story-5-4-operational-security-2026-10-28/prior-platform-documents/SHA256SUMS` · 1
- `docs/implementation/story-5-4-operational-security-2026-10-28/prior-platform-documents/installation-commands.md` · 127
- `docs/implementation/story-5-4-operational-security-2026-10-28/prior-platform-documents/installation-decision.md` · 38
- `docs/implementation/story-5-4-operational-security-2026-10-28/provenance.json` · 13, 17, 44, 48
- `docs/implementation/story-5-4-operational-security-2026-10-28/verification.before-review.json` · 86, 90
- `docs/implementation/story-5-4-operational-security-2026-10-28/verification.json` · 151, 155, 295, 299, 491
- `docs/implementation/story-5-4-operational-security-2026-10-28/verify_handoff.py` · 22
- `docs/implementation/story-5-4-owner-continuation-2026-10-26/README.md` · 5
- `docs/implementation/story-5-4-owner-continuation-2026-10-26/accepted-records.json` · 2, 18, 32
- `docs/implementation/story-5-4-owner-continuation-2026-10-26/packet-preparation-commands.json` · 19, 41
- `docs/implementation/story-5-4-owner-continuation-2026-10-26/source-inventory.json` · 9, 15, 21
- `docs/implementation/story-5-4-owner-validation-2026-11-02/accepted-contracts.json` · 2
- `docs/implementation/story-5-4-owner-validation-2026-11-02/baseline.historical-observation.json` · 6, 7
- `docs/implementation/story-5-4-owner-validation-2026-11-02/baseline.json` · 6, 7, 13, 14
- `docs/implementation/story-5-4-owner-validation-2026-11-02/external-dependency-register.snapshot.md` · 60, 71, 95, 151, 175, 238, 296, 368
- `docs/implementation/story-5-4-owner-validation-2026-11-02/owner-decisions.before.json` · 172, 465, 469, 473, 477, 481, 485, 984
- `docs/implementation/story-5-4-owner-validation-2026-11-02/owner-decisions.nomination-before-review.json` · 172, 301, 488, 492, 496, 500, 504, 508, 1007
- `docs/implementation/story-5-4-owner-validation-2026-11-02/source-and-prior-evidence.before-review.json` · 125, 130
- `docs/implementation/story-5-4-owner-validation-2026-11-02/source-and-prior-evidence.json` · 125, 130
- `docs/implementation/story-5-4-owner-validation-2026-11-02/verify-package.py` · 141, 142, 144
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/CONTINUE.md` · 14, 26
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/accepted-records-preserved.json` · 8, 24
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/current-source-verification.json` · 1902, 1903, 1985, 1986, 2095, 2096, 2204, 2205
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/packet-refusal-verification.json` · 21, 125
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/planning-verification.json` · 4, 8, 12
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/preservation-verification.json` · 6, 12, 18
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/review-setup-pass-11.json` · 6
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-and-installation-audit.json` · 11, 17, 33, 65, 70, 75
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-captured-public-map-pass-21.json` · 14188, 14189, 14190
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-dependencies-pass-13.json` · 480, 481, 482, 483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493, 494, 495, 496, 497, 498, 499, 500, 501, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518, 519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550, 551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575, 576, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607, 608, 609, 610, 611, 612, 613, 614, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627, 628, 629, 630, 631, 632, 633, 634, 635, 636, 637, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649, 650, 651, 652, 653, 654, 655, 656, 657, 658, 659, 660, 661, 662, 663, 664, 665, 666, 667, 668, 669, 670, 671, 672, 673, 674, 675, 676, 677, 678, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688, 689, 690, 691, 692, 693, 694, 695, 696, 697, 698, 699, 700, 701, 702, 703, 704, 705, 706, 707, 708, 709, 710, 711, 712, 713, 714, 715, 716, 717, 718, 719, 720, 721, 722, 723, 724, 725, 726, 727, 728, 729, 730, 731, 732, 733, 734, 735, 736, 737, 738, 739, 740, 741, 742, 743, 744, 745, 746, 747, 748, 749, 750, 751, 752, 753, 754, 755, 756, 757, 758, 759, 760, 761, 762, 763, 764, 765, 766, 767, 768, 769, 770, 771, 772, 773, 774, 775, 776, 777, 778, 779, 780, 781, 782, 783, 784, 785, 786, 787, 788, 789, 790, 791, 792, 793, 794, 795, 796, 797, 798, 799, 800, 801, 802, 803, 804, 805, 806, 807, 808, 809, 810, 811, 812, 813, 814, 815, 816, 817, 818, 819, 820, 821, 822, 823, 824, 825, 826, 827, 828, 829, 830, 831, 832, 833, 834, 835, 836, 837, 838, 839, 840, 841, 842, 843, 844, 845, 846, 847, 848, 849, 850, 851, 852, 853, 854, 855, 856, 857, 858, 859, 860, 861, 862, 863, 864, 865, 866, 867, 868, 869, 870, 871, 872, 873, 874, 875, 876, 877, 878, 879, 880, 881, 882, 883, 884, 885, 886, 887, 888, 889, 890, 891, 892, 893, 894, 895, 896, 897, 898, 899, 900, 901, 902, 903, 904, 905, 906, 907, 908, 909, 910, 911, 912, 913, 914, 915, 916, 917, 918, 919, 920, 921, 922, 923, 924, 925, 926, 927, 928, 929, 930, 931, 932, 933, 934, 935, 936, 937, 938, 939, 940, 941, 942, 943, 944, 945, 946, 947, 948, 949, 950, 951, 952, 953, 954, 955, 956, 957, 958, 959, 960, 961, 962, 963, 964, 965, 966, 967, 968, 969, 970, 971, 972, 973, 974, 975, 976, 977, 978, 979, 980, 981, 982
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-dependencies-pass-14.json` · 480, 481, 482, 483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493, 494, 495, 496, 497, 498, 499, 500, 501, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518, 519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550, 551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575, 576, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607, 608, 609, 610, 611, 612, 613, 614, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627, 628, 629, 630, 631, 632, 633, 634, 635, 636, 637, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649, 650, 651, 652, 653, 654, 655, 656, 657, 658, 659, 660, 661, 662, 663, 664, 665, 666, 667, 668, 669, 670, 671, 672, 673, 674, 675, 676, 677, 678, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688, 689, 690, 691, 692, 693, 694, 695, 696, 697, 698, 699, 700, 701, 702, 703, 704, 705, 706, 707, 708, 709, 710, 711, 712, 713, 714, 715, 716, 717, 718, 719, 720, 721, 722, 723, 724, 725, 726, 727, 728, 729, 730, 731, 732, 733, 734, 735, 736, 737, 738, 739, 740, 741, 742, 743, 744, 745, 746, 747, 748, 749, 750, 751, 752, 753, 754, 755, 756, 757, 758, 759, 760, 761, 762, 763, 764, 765, 766, 767, 768, 769, 770, 771, 772, 773, 774, 775, 776, 777, 778, 779, 780, 781, 782, 783, 784, 785, 786, 787, 788, 789, 790, 791, 792, 793, 794, 795, 796, 797, 798, 799, 800, 801, 802, 803, 804, 805, 806, 807, 808, 809, 810, 811, 812, 813, 814, 815, 816, 817, 818, 819, 820, 821, 822, 823, 824, 825, 826, 827, 828, 829, 830, 831, 832, 833, 834, 835, 836, 837, 838, 839, 840, 841, 842, 843, 844, 845, 846, 847, 848, 849, 850, 851, 852, 853, 854, 855, 856, 857, 858, 859, 860, 861, 862, 863, 864, 865, 866, 867, 868, 869, 870, 871, 872, 873, 874, 875, 876, 877, 878, 879, 880, 881, 882, 883, 884, 885, 886, 887, 888, 889, 890, 891, 892, 893, 894, 895, 896, 897, 898, 899, 900, 901, 902, 903, 904, 905, 906, 907, 908, 909, 910, 911, 912, 913, 914, 915, 916, 917, 918, 919, 920, 921, 922, 923, 924, 925, 926, 927, 928, 929, 930, 931, 932, 933, 934, 935, 936, 937, 938, 939, 940, 941, 942, 943, 944, 945, 946, 947, 948, 949, 950, 951, 952, 953, 954, 955, 956, 957, 958, 959, 960, 961, 962, 963, 964, 965, 966, 967, 968, 969, 970, 971, 972, 973, 974, 975, 976, 977, 978, 979, 980, 981, 982
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-dependencies-pass-15.json` · 480, 481, 482, 483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493, 494, 495, 496, 497, 498, 499, 500, 501, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518, 519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550, 551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575, 576, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607, 608, 609, 610, 611, 612, 613, 614, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627, 628, 629, 630, 631, 632, 633, 634, 635, 636, 637, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649, 650, 651, 652, 653, 654, 655, 656, 657, 658, 659, 660, 661, 662, 663, 664, 665, 666, 667, 668, 669, 670, 671, 672, 673, 674, 675, 676, 677, 678, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688, 689, 690, 691, 692, 693, 694, 695, 696, 697, 698, 699, 700, 701, 702, 703, 704, 705, 706, 707, 708, 709, 710, 711, 712, 713, 714, 715, 716, 717, 718, 719, 720, 721, 722, 723, 724, 725, 726, 727, 728, 729, 730, 731, 732, 733, 734, 735, 736, 737, 738, 739, 740, 741, 742, 743, 744, 745, 746, 747, 748, 749, 750, 751, 752, 753, 754, 755, 756, 757, 758, 759, 760, 761, 762, 763, 764, 765, 766, 767, 768, 769, 770, 771, 772, 773, 774, 775, 776, 777, 778, 779, 780, 781, 782, 783, 784, 785, 786, 787, 788, 789, 790, 791, 792, 793, 794, 795, 796, 797, 798, 799, 800, 801, 802, 803, 804, 805, 806, 807, 808, 809, 810, 811, 812, 813, 814, 815, 816, 817, 818, 819, 820, 821, 822, 823, 824, 825, 826, 827, 828, 829, 830, 831, 832, 833, 834, 835, 836, 837, 838, 839, 840, 841, 842, 843, 844, 845, 846, 847, 848, 849, 850, 851, 852, 853, 854, 855, 856, 857, 858, 859, 860, 861, 862, 863, 864, 865, 866, 867, 868, 869, 870, 871, 872, 873, 874, 875, 876, 877, 878, 879, 880, 881, 882, 883, 884, 885, 886, 887, 888, 889, 890, 891, 892, 893, 894, 895, 896, 897, 898, 899, 900, 901, 902, 903, 904, 905, 906, 907, 908, 909, 910, 911, 912, 913, 914, 915, 916, 917, 918, 919, 920, 921, 922, 923, 924, 925, 926, 927, 928, 929, 930, 931, 932, 933, 934, 935, 936, 937, 938, 939, 940, 941, 942, 943, 944, 945, 946, 947, 948, 949, 950, 951, 952, 953, 954, 955, 956, 957, 958, 959, 960, 961, 962, 963, 964, 965, 966, 967, 968, 969, 970, 971, 972, 973, 974, 975, 976, 977, 978, 979, 980, 981, 982
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-dependencies-pass-16.json` · 491, 492, 493, 494, 495, 496, 497, 498, 499, 500, 501, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518, 519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550, 551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575, 576, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607, 608, 609, 610, 611, 612, 613, 614, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627, 628, 629, 630, 631, 632, 633, 634, 635, 636, 637, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649, 650, 651, 652, 653, 654, 655, 656, 657, 658, 659, 660, 661, 662, 663, 664, 665, 666, 667, 668, 669, 670, 671, 672, 673, 674, 675, 676, 677, 678, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688, 689, 690, 691, 692, 693, 694, 695, 696, 697, 698, 699, 700, 701, 702, 703, 704, 705, 706, 707, 708, 709, 710, 711, 712, 713, 714, 715, 716, 717, 718, 719, 720, 721, 722, 723, 724, 725, 726, 727, 728, 729, 730, 731, 732, 733, 734, 735, 736, 737, 738, 739, 740, 741, 742, 743, 744, 745, 746, 747, 748, 749, 750, 751, 752, 753, 754, 755, 756, 757, 758, 759, 760, 761, 762, 763, 764, 765, 766, 767, 768, 769, 770, 771, 772, 773, 774, 775, 776, 777, 778, 779, 780, 781, 782, 783, 784, 785, 786, 787, 788, 789, 790, 791, 792, 793, 794, 795, 796, 797, 798, 799, 800, 801, 802, 803, 804, 805, 806, 807, 808, 809, 810, 811, 812, 813, 814, 815, 816, 817, 818, 819, 820, 821, 822, 823, 824, 825, 826, 827, 828, 829, 830, 831, 832, 833, 834, 835, 836, 837, 838, 839, 840, 841, 842, 843, 844, 845, 846, 847, 848, 849, 850, 851, 852, 853, 854, 855, 856, 857, 858, 859, 860, 861, 862, 863, 864, 865, 866, 867, 868, 869, 870, 871, 872, 873, 874, 875, 876, 877, 878, 879, 880, 881, 882, 883, 884, 885, 886, 887, 888, 889, 890, 891, 892, 893, 894, 895, 896, 897, 898, 899, 900, 901, 902, 903, 904, 905, 906, 907, 908, 909, 910, 911, 912, 913, 914, 915, 916, 917, 918, 919, 920, 921, 922, 923, 924, 925, 926, 927, 928, 929, 930, 931, 932, 933, 934, 935, 936, 937, 938, 939, 940, 941, 942, 943, 944, 945, 946, 947, 948, 949, 950, 951, 952, 953, 954, 955, 956, 957, 958, 959, 960, 961, 962, 963, 964, 965, 966, 967, 968, 969, 970, 971, 972, 973, 974, 975, 976, 977, 978, 979, 980, 981, 982, 983, 984, 985, 986, 987, 988, 989, 990, 991, 992, 993
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-dependencies-pass-17.json` · 494, 495, 496, 497, 498, 499, 500, 501, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518, 519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550, 551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575, 576, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607, 608, 609, 610, 611, 612, 613, 614, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627, 628, 629, 630, 631, 632, 633, 634, 635, 636, 637, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649, 650, 651, 652, 653, 654, 655, 656, 657, 658, 659, 660, 661, 662, 663, 664, 665, 666, 667, 668, 669, 670, 671, 672, 673, 674, 675, 676, 677, 678, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688, 689, 690, 691, 692, 693, 694, 695, 696, 697, 698, 699, 700, 701, 702, 703, 704, 705, 706, 707, 708, 709, 710, 711, 712, 713, 714, 715, 716, 717, 718, 719, 720, 721, 722, 723, 724, 725, 726, 727, 728, 729, 730, 731, 732, 733, 734, 735, 736, 737, 738, 739, 740, 741, 742, 743, 744, 745, 746, 747, 748, 749, 750, 751, 752, 753, 754, 755, 756, 757, 758, 759, 760, 761, 762, 763, 764, 765, 766, 767, 768, 769, 770, 771, 772, 773, 774, 775, 776, 777, 778, 779, 780, 781, 782, 783, 784, 785, 786, 787, 788, 789, 790, 791, 792, 793, 794, 795, 796, 797, 798, 799, 800, 801, 802, 803, 804, 805, 806, 807, 808, 809, 810, 811, 812, 813, 814, 815, 816, 817, 818, 819, 820, 821, 822, 823, 824, 825, 826, 827, 828, 829, 830, 831, 832, 833, 834, 835, 836, 837, 838, 839, 840, 841, 842, 843, 844, 845, 846, 847, 848, 849, 850, 851, 852, 853, 854, 855, 856, 857, 858, 859, 860, 861, 862, 863, 864, 865, 866, 867, 868, 869, 870, 871, 872, 873, 874, 875, 876, 877, 878, 879, 880, 881, 882, 883, 884, 885, 886, 887, 888, 889, 890, 891, 892, 893, 894, 895, 896, 897, 898, 899, 900, 901, 902, 903, 904, 905, 906, 907, 908, 909, 910, 911, 912, 913, 914, 915, 916, 917, 918, 919, 920, 921, 922, 923, 924, 925, 926, 927, 928, 929, 930, 931, 932, 933, 934, 935, 936, 937, 938, 939, 940, 941, 942, 943, 944, 945, 946, 947, 948, 949, 950, 951, 952, 953, 954, 955, 956, 957, 958, 959, 960, 961, 962, 963, 964, 965, 966, 967, 968, 969, 970, 971, 972, 973, 974, 975, 976, 977, 978, 979, 980, 981, 982, 983, 984, 985, 986, 987, 988, 989, 990, 991, 992, 993, 994, 995, 996
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-dependencies-pass-18.json` · 494, 495, 496, 497, 498, 499, 500, 501, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518, 519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550, 551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575, 576, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607, 608, 609, 610, 611, 612, 613, 614, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627, 628, 629, 630, 631, 632, 633, 634, 635, 636, 637, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649, 650, 651, 652, 653, 654, 655, 656, 657, 658, 659, 660, 661, 662, 663, 664, 665, 666, 667, 668, 669, 670, 671, 672, 673, 674, 675, 676, 677, 678, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688, 689, 690, 691, 692, 693, 694, 695, 696, 697, 698, 699, 700, 701, 702, 703, 704, 705, 706, 707, 708, 709, 710, 711, 712, 713, 714, 715, 716, 717, 718, 719, 720, 721, 722, 723, 724, 725, 726, 727, 728, 729, 730, 731, 732, 733, 734, 735, 736, 737, 738, 739, 740, 741, 742, 743, 744, 745, 746, 747, 748, 749, 750, 751, 752, 753, 754, 755, 756, 757, 758, 759, 760, 761, 762, 763, 764, 765, 766, 767, 768, 769, 770, 771, 772, 773, 774, 775, 776, 777, 778, 779, 780, 781, 782, 783, 784, 785, 786, 787, 788, 789, 790, 791, 792, 793, 794, 795, 796, 797, 798, 799, 800, 801, 802, 803, 804, 805, 806, 807, 808, 809, 810, 811, 812, 813, 814, 815, 816, 817, 818, 819, 820, 821, 822, 823, 824, 825, 826, 827, 828, 829, 830, 831, 832, 833, 834, 835, 836, 837, 838, 839, 840, 841, 842, 843, 844, 845, 846, 847, 848, 849, 850, 851, 852, 853, 854, 855, 856, 857, 858, 859, 860, 861, 862, 863, 864, 865, 866, 867, 868, 869, 870, 871, 872, 873, 874, 875, 876, 877, 878, 879, 880, 881, 882, 883, 884, 885, 886, 887, 888, 889, 890, 891, 892, 893, 894, 895, 896, 897, 898, 899, 900, 901, 902, 903, 904, 905, 906, 907, 908, 909, 910, 911, 912, 913, 914, 915, 916, 917, 918, 919, 920, 921, 922, 923, 924, 925, 926, 927, 928, 929, 930, 931, 932, 933, 934, 935, 936, 937, 938, 939, 940, 941, 942, 943, 944, 945, 946, 947, 948, 949, 950, 951, 952, 953, 954, 955, 956, 957, 958, 959, 960, 961, 962, 963, 964, 965, 966, 967, 968, 969, 970, 971, 972, 973, 974, 975, 976, 977, 978, 979, 980, 981, 982, 983, 984, 985, 986, 987, 988, 989, 990, 991, 992, 993, 994, 995, 996
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-dependencies-pass-19.json` · 494, 495, 496, 497, 498, 499, 500, 501, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518, 519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550, 551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575, 576, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607, 608, 609, 610, 611, 612, 613, 614, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627, 628, 629, 630, 631, 632, 633, 634, 635, 636, 637, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649, 650, 651, 652, 653, 654, 655, 656, 657, 658, 659, 660, 661, 662, 663, 664, 665, 666, 667, 668, 669, 670, 671, 672, 673, 674, 675, 676, 677, 678, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688, 689, 690, 691, 692, 693, 694, 695, 696, 697, 698, 699, 700, 701, 702, 703, 704, 705, 706, 707, 708, 709, 710, 711, 712, 713, 714, 715, 716, 717, 718, 719, 720, 721, 722, 723, 724, 725, 726, 727, 728, 729, 730, 731, 732, 733, 734, 735, 736, 737, 738, 739, 740, 741, 742, 743, 744, 745, 746, 747, 748, 749, 750, 751, 752, 753, 754, 755, 756, 757, 758, 759, 760, 761, 762, 763, 764, 765, 766, 767, 768, 769, 770, 771, 772, 773, 774, 775, 776, 777, 778, 779, 780, 781, 782, 783, 784, 785, 786, 787, 788, 789, 790, 791, 792, 793, 794, 795, 796, 797, 798, 799, 800, 801, 802, 803, 804, 805, 806, 807, 808, 809, 810, 811, 812, 813, 814, 815, 816, 817, 818, 819, 820, 821, 822, 823, 824, 825, 826, 827, 828, 829, 830, 831, 832, 833, 834, 835, 836, 837, 838, 839, 840, 841, 842, 843, 844, 845, 846, 847, 848, 849, 850, 851, 852, 853, 854, 855, 856, 857, 858, 859, 860, 861, 862, 863, 864, 865, 866, 867, 868, 869, 870, 871, 872, 873, 874, 875, 876, 877, 878, 879, 880, 881, 882, 883, 884, 885, 886, 887, 888, 889, 890, 891, 892, 893, 894, 895, 896, 897, 898, 899, 900, 901, 902, 903, 904, 905, 906, 907, 908, 909, 910, 911, 912, 913, 914, 915, 916, 917, 918, 919, 920, 921, 922, 923, 924, 925, 926, 927, 928, 929, 930, 931, 932, 933, 934, 935, 936, 937, 938, 939, 940, 941, 942, 943, 944, 945, 946, 947, 948, 949, 950, 951, 952, 953, 954, 955, 956, 957, 958, 959, 960, 961, 962, 963, 964, 965, 966, 967, 968, 969, 970, 971, 972, 973, 974, 975, 976, 977, 978, 979, 980, 981, 982, 983, 984, 985, 986, 987, 988, 989, 990, 991, 992, 993, 994, 995, 996
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-dependencies-pass-20.json` · 494, 495, 496, 497, 498, 499, 500, 501, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518, 519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550, 551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575, 576, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607, 608, 609, 610, 611, 612, 613, 614, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627, 628, 629, 630, 631, 632, 633, 634, 635, 636, 637, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649, 650, 651, 652, 653, 654, 655, 656, 657, 658, 659, 660, 661, 662, 663, 664, 665, 666, 667, 668, 669, 670, 671, 672, 673, 674, 675, 676, 677, 678, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688, 689, 690, 691, 692, 693, 694, 695, 696, 697, 698, 699, 700, 701, 702, 703, 704, 705, 706, 707, 708, 709, 710, 711, 712, 713, 714, 715, 716, 717, 718, 719, 720, 721, 722, 723, 724, 725, 726, 727, 728, 729, 730, 731, 732, 733, 734, 735, 736, 737, 738, 739, 740, 741, 742, 743, 744, 745, 746, 747, 748, 749, 750, 751, 752, 753, 754, 755, 756, 757, 758, 759, 760, 761, 762, 763, 764, 765, 766, 767, 768, 769, 770, 771, 772, 773, 774, 775, 776, 777, 778, 779, 780, 781, 782, 783, 784, 785, 786, 787, 788, 789, 790, 791, 792, 793, 794, 795, 796, 797, 798, 799, 800, 801, 802, 803, 804, 805, 806, 807, 808, 809, 810, 811, 812, 813, 814, 815, 816, 817, 818, 819, 820, 821, 822, 823, 824, 825, 826, 827, 828, 829, 830, 831, 832, 833, 834, 835, 836, 837, 838, 839, 840, 841, 842, 843, 844, 845, 846, 847, 848, 849, 850, 851, 852, 853, 854, 855, 856, 857, 858, 859, 860, 861, 862, 863, 864, 865, 866, 867, 868, 869, 870, 871, 872, 873, 874, 875, 876, 877, 878, 879, 880, 881, 882, 883, 884, 885, 886, 887, 888, 889, 890, 891, 892, 893, 894, 895, 896, 897, 898, 899, 900, 901, 902, 903, 904, 905, 906, 907, 908, 909, 910, 911, 912, 913, 914, 915, 916, 917, 918, 919, 920, 921, 922, 923, 924, 925, 926, 927, 928, 929, 930, 931, 932, 933, 934, 935, 936, 937, 938, 939, 940, 941, 942, 943, 944, 945, 946, 947, 948, 949, 950, 951, 952, 953, 954, 955, 956, 957, 958, 959, 960, 961, 962, 963, 964, 965, 966, 967, 968, 969, 970, 971, 972, 973, 974, 975, 976, 977, 978, 979, 980, 981, 982, 983, 984, 985, 986, 987, 988, 989, 990, 991, 992, 993, 994, 995, 996
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-dependencies-pass-21.json` · 494, 495, 496, 497, 498, 499, 500, 501, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518, 519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550, 551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575, 576, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607, 608, 609, 610, 611, 612, 613, 614, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627, 628, 629, 630, 631, 632, 633, 634, 635, 636, 637, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649, 650, 651, 652, 653, 654, 655, 656, 657, 658, 659, 660, 661, 662, 663, 664, 665, 666, 667, 668, 669, 670, 671, 672, 673, 674, 675, 676, 677, 678, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688, 689, 690, 691, 692, 693, 694, 695, 696, 697, 698, 699, 700, 701, 702, 703, 704, 705, 706, 707, 708, 709, 710, 711, 712, 713, 714, 715, 716, 717, 718, 719, 720, 721, 722, 723, 724, 725, 726, 727, 728, 729, 730, 731, 732, 733, 734, 735, 736, 737, 738, 739, 740, 741, 742, 743, 744, 745, 746, 747, 748, 749, 750, 751, 752, 753, 754, 755, 756, 757, 758, 759, 760, 761, 762, 763, 764, 765, 766, 767, 768, 769, 770, 771, 772, 773, 774, 775, 776, 777, 778, 779, 780, 781, 782, 783, 784, 785, 786, 787, 788, 789, 790, 791, 792, 793, 794, 795, 796, 797, 798, 799, 800, 801, 802, 803, 804, 805, 806, 807, 808, 809, 810, 811, 812, 813, 814, 815, 816, 817, 818, 819, 820, 821, 822, 823, 824, 825, 826, 827, 828, 829, 830, 831, 832, 833, 834, 835, 836, 837, 838, 839, 840, 841, 842, 843, 844, 845, 846, 847, 848, 849, 850, 851, 852, 853, 854, 855, 856, 857, 858, 859, 860, 861, 862, 863, 864, 865, 866, 867, 868, 869, 870, 871, 872, 873, 874, 875, 876, 877, 878, 879, 880, 881, 882, 883, 884, 885, 886, 887, 888, 889, 890, 891, 892, 893, 894, 895, 896, 897, 898, 899, 900, 901, 902, 903, 904, 905, 906, 907, 908, 909, 910, 911, 912, 913, 914, 915, 916, 917, 918, 919, 920, 921, 922, 923, 924, 925, 926, 927, 928, 929, 930, 931, 932, 933, 934, 935, 936, 937, 938, 939, 940, 941, 942, 943, 944, 945, 946, 947, 948, 949, 950, 951, 952, 953, 954, 955, 956, 957, 958, 959, 960, 961, 962, 963, 964, 965, 966, 967, 968, 969, 970, 971, 972, 973, 974, 975, 976, 977, 978, 979, 980, 981, 982, 983, 984, 985, 986, 987, 988, 989, 990, 991, 992, 993, 994, 995, 996, 6687
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-dependency-hashes-pass-22.json` · 494, 495, 496, 497, 498, 499, 500, 501, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518, 519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550, 551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575, 576, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607, 608, 609, 610, 611, 612, 613, 614, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627, 628, 629, 630, 631, 632, 633, 634, 635, 636, 637, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649, 650, 651, 652, 653, 654, 655, 656, 657, 658, 659, 660, 661, 662, 663, 664, 665, 666, 667, 668, 669, 670, 671, 672, 673, 674, 675, 676, 677, 678, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688, 689, 690, 691, 692, 693, 694, 695, 696, 697, 698, 699, 700, 701, 702, 703, 704, 705, 706, 707, 708, 709, 710, 711, 712, 713, 714, 715, 716, 717, 718, 719, 720, 721, 722, 723, 724, 725, 726, 727, 728, 729, 730, 731, 732, 733, 734, 735, 736, 737, 738, 739, 740, 741, 742, 743, 744, 745, 746, 747, 748, 749, 750, 751, 752, 753, 754, 755, 756, 757, 758, 759, 760, 761, 762, 763, 764, 765, 766, 767, 768, 769, 770, 771, 772, 773, 774, 775, 776, 777, 778, 779, 780, 781, 782, 783, 784, 785, 786, 787, 788, 789, 790, 791, 792, 793, 794, 795, 796, 797, 798, 799, 800, 801, 802, 803, 804, 805, 806, 807, 808, 809, 810, 811, 812, 813, 814, 815, 816, 817, 818, 819, 820, 821, 822, 823, 824, 825, 826, 827, 828, 829, 830, 831, 832, 833, 834, 835, 836, 837, 838, 839, 840, 841, 842, 843, 844, 845, 846, 847, 848, 849, 850, 851, 852, 853, 854, 855, 856, 857, 858, 859, 860, 861, 862, 863, 864, 865, 866, 867, 868, 869, 870, 871, 872, 873, 874, 875, 876, 877, 878, 879, 880, 881, 882, 883, 884, 885, 886, 887, 888, 889, 890, 891, 892, 893, 894, 895, 896, 897, 898, 899, 900, 901, 902, 903, 904, 905, 906, 907, 908, 909, 910, 911, 912, 913, 914, 915, 916, 917, 918, 919, 920, 921, 922, 923, 924, 925, 926, 927, 928, 929, 930, 931, 932, 933, 934, 935, 936, 937, 938, 939, 940, 941, 942, 943, 944, 945, 946, 947, 948, 949, 950, 951, 952, 953, 954, 955, 956, 957, 958, 959, 960, 961, 962, 963, 964, 965, 966, 967, 968, 969, 970, 971, 972, 973, 974, 975, 976, 977, 978, 979, 980, 981, 982, 983, 984, 985, 986, 987, 988, 989, 990, 991, 992, 993, 994, 995, 996, 6687
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-prior-body-preservation-pass-21.json` · 2468, 2473, 2478, 2483, 2488, 2493, 2498, 2503, 2508, 2513, 2518, 2523, 2528, 2533, 2538, 2543, 2548, 2553, 2558, 2563, 2568, 2573, 2578, 2583, 2588, 2593, 2598, 2603, 2608, 2613, 2618, 2623, 2628, 2633, 2638, 2643, 2648, 2653, 2658, 2663, 2668, 2673, 2678, 2683, 2688, 2693, 2698, 2703, 2708, 2713, 2718, 2723, 2728, 2733, 2738, 2743, 2748, 2753, 2758, 2763, 2768, 2773, 2778, 2783, 2788, 2793, 2798, 2803, 2808, 2813, 2818, 2823, 2828, 2833, 2838, 2843, 2848, 2853, 2858, 2863, 2868, 2873, 2878, 2883, 2888, 2893, 2898, 2903, 2908, 2913, 2918, 2923, 2928, 2933, 2938, 2943, 2948, 2953, 2958, 2963, 2968, 2973, 2978, 2983, 2988, 2993, 2998, 3003, 3008, 3013, 3018, 3023, 3028, 3033, 3038, 3043, 3048, 3053, 3058, 3063, 3068, 3073, 3078, 3083, 3088, 3093, 3098, 3103, 3108, 3113, 3118, 3123, 3128, 3133, 3138, 3143, 3148, 3153, 3158, 3163, 3168, 3173, 3178, 3183, 3188, 3193, 3198, 3203, 3208, 3213, 3218, 3223, 3228, 3233, 3238, 3243, 3248, 3253, 3258, 3263, 3268, 3273, 3278, 3283, 3288, 3293, 3298, 3303, 3308, 3313, 3318, 3323, 3328, 3333, 3338, 3343, 3348, 3353, 3358, 3363, 3368, 3373, 3378, 3383, 3388, 3393, 3398, 3403, 3408, 3413, 3418, 3423, 3428, 3433, 3438, 3443, 3448, 3453, 3458, 3463, 3468, 3473, 3478, 3483, 3488, 3493, 3498, 3503, 3508, 3513, 3518, 3523, 3528, 3533, 3538, 3543, 3548, 3553, 3558, 3563, 3568, 3573, 3578, 3583, 3588, 3593, 3598, 3603, 3608, 3613, 3618, 3623, 3628, 3633, 3638, 3643, 3648, 3653, 3658, 3663, 3668, 3673, 3678, 3683, 3688, 3693, 3698, 3703, 3708, 3713, 3718, 3723, 3728, 3733, 3738, 3743, 3748, 3753, 3758, 3763, 3768, 3773, 3778, 3783, 3788, 3793, 3798, 3803, 3808, 3813, 3818, 3823, 3828, 3833, 3838, 3843, 3848, 3853, 3858, 3863, 3868, 3873, 3878, 3883, 3888, 3893, 3898, 3903, 3908, 3913, 3918, 3923, 3928, 3933, 3938, 3943, 3948, 3953, 3958, 3963, 3968, 3973, 3978, 3983, 3988, 3993, 3998, 4003, 4008, 4013, 4018, 4023, 4028, 4033, 4038, 4043, 4048, 4053, 4058, 4063, 4068, 4073, 4078, 4083, 4088, 4093, 4098, 4103, 4108, 4113, 4118, 4123, 4128, 4133, 4138, 4143, 4148, 4153, 4158, 4163, 4168, 4173, 4178, 4183, 4188, 4193, 4198, 4203, 4208, 4213, 4218, 4223, 4228, 4233, 4238, 4243, 4248, 4253, 4258, 4263, 4268, 4273, 4278, 4283, 4288, 4293, 4298, 4303, 4308, 4313, 4318, 4323, 4328, 4333, 4338, 4343, 4348, 4353, 4358, 4363, 4368, 4373, 4378, 4383, 4388, 4393, 4398, 4403, 4408, 4413, 4418, 4423, 4428, 4433, 4438, 4443, 4448, 4453, 4458, 4463, 4468, 4473, 4478, 4483, 4488, 4493, 4498, 4503, 4508, 4513, 4518, 4523, 4528, 4533, 4538, 4543, 4548, 4553, 4558, 4563, 4568, 4573, 4578, 4583, 4588, 4593, 4598, 4603, 4608, 4613, 4618, 4623, 4628, 4633, 4638, 4643, 4648, 4653, 4658, 4663, 4668, 4673, 4678, 4683, 4688, 4693, 4698, 4703, 4708, 4713, 4718, 4723, 4728, 4733, 4738, 4743, 4748, 4753, 4758, 4763, 4768, 4773, 4778, 4783, 4788, 4793, 4798, 4803, 4808, 4813, 4818, 4823, 4828, 4833, 4838, 4843, 4848, 4853, 4858, 4863, 4868, 4873, 4878, 4883, 4888, 4893, 4898, 4903, 4908, 4913, 4918, 4923, 4928, 4933, 4938, 4943, 4948, 4953, 4958, 4963, 4968, 4973, 4978
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-remote-observation-pass-22.json` · 41, 42
- `docs/implementation/story-5-4-shared-target-completion-2026-10-25/source-verification-history.json` · 1112, 1116, 1120
- `docs/implementation/story-7-2-platform-handoff/reference-bindings.json` · 209
- `docs/platform-apphost-form.md` · 199, 217
- `docs/works-host-parity.md` · 46, 50, 61, 71, 82, 88, 91, 97, 541, 543
- `eng/admin-exposure/README.md` · 3, 126, 134, 157
- `eng/ci-registry-reader/README.md` · 7
- `eng/ci-registry-reader/prepare.py` · 13
- `eng/cluster-management/MEMORIES-DRAIN-OWNER-HANDOFF.md` · 16, 105, 116, 130, 144, 151
- `eng/cluster-management/NEXT-OPERATOR-ACTION.md` · 54, 69, 112, 380, 399, 522, 570, 587, 637, 690, 695, 700, 751, 791, 825, 851, 859, 868, 893, 899, 907, 939, 967, 991, 998, 1004, 1018, 1039, 1058, 1085, 1123, 1176, 1228, 1289, 1343, 1380, 1428, 1444, 1485, 1523, 1565, 1610, 1651, 1711, 1761, 1833, 1879, 1924, 1969, 1982, 1996, 2010, 2017
- `eng/cluster-management/QUALIFICATION.md` · 7, 9, 11, 13, 17, 19, 21, 33, 37, 41, 43, 47, 51, 53, 70, 112, 114, 118, 120, 122, 126, 130, 134, 136, 140, 142, 146, 148, 150, 154, 160, 166, 183, 187, 189
- `eng/cluster-management/RANCHER.md` · 3, 7, 17, 29, 33, 35, 50, 69, 73, 75, 87
- `eng/cluster-management/README.md` · 7, 22, 24, 26, 28, 34, 49, 64, 75, 77, 79, 83
- `eng/cluster-management/RETIRE-KUBESPHERE.md` · 112, 114, 116, 128, 130, 134, 142, 144, 146, 148, 150, 158, 160, 162, 172, 174, 185, 187, 189, 191, 203, 228, 285, 292, 298, 299, 300, 301, 302, 303, 304, 305, 306, 307, 311, 337, 341, 378
- `eng/cluster-management/STAGING-PREREQUISITES.md` · 39, 68, 388, 410, 468, 516, 533, 591, 631, 665, 699, 715, 768, 817, 870, 941, 1013, 1059, 1083, 1128, 1141, 1155, 1169, 1176
- `eng/cluster-management/evidence.py` · 199
- `eng/cluster-management/test_evidence.py` · 114, 156
- `eng/cluster-management/test_retire.py` · 195
- `eng/cluster-management/test_review_loop4.py` · 279
- `eng/ext-host-1/verify_full.py` · 539
- `eng/ext-secrets-1/README.md` · 35
- `eng/ext-secrets-1/install_isolated_registry.py` · 20
- `eng/ext-secrets-1/preservation-baseline.json` · 5, 10, 15, 20
- `eng/ext-secrets-1/qualify.py` · 1237
- `eng/ext-secrets-1/recover_expired_hmac.py` · 578
- `eng/helm-qualification/README.md` · 143, 158, 225, 240
- `eng/helm-qualification/dapr_candidate.py` · 23
- `eng/helm-qualification/qualify.py` · 25
- `eng/kubernetes-upgrade/MAINTENANCE-V2.md` · 9
- `eng/kubernetes-upgrade/MAINTENANCE-V3.md` · 17
- `eng/kubernetes-upgrade/MAINTENANCE.md` · 11, 32
- `eng/kubernetes-upgrade/README.md` · 3, 11, 13, 18, 25, 32, 44, 94, 95, 96, 97, 98, 99, 134, 149, 158, 213, 215, 275
- `eng/kubernetes-upgrade/test_verify_prerequisites.py` · 1040, 1470
- `eng/kubernetes-upgrade/verify_prerequisites.py` · 1493, 1736
- `eng/lifecycle-qualification/README.md` · 94
- `eng/lifecycle-qualification/test_scenarios.py` · 972
- `eng/mcpcli-operator-setup/preparation-status.json` · 134
- `eng/mcpcli-operator-setup/v1/README.md` · 3, 5, 111
- `eng/mcpcli-operator-setup/v1/evidence/admission-20261031/README-before-assessment.md` · 3
- `eng/mcpcli-operator-setup/v1/evidence/dns-target.json` · 231, 236, 237, 238, 239
- `eng/mcpcli-operator-setup/v1/evidence/gateway-api-mode.json` · 113, 114, 115, 116
- `eng/mcpcli-operator-setup/v1/evidence/startup-order.json` · 66, 67, 68, 69
- `eng/recovery-preparation/FRESH-PREREQUISITE.md` · 40, 41
- `eng/recovery-preparation/RECOVERY-EXECUTION-BOUNDARY.md` · 218, 219, 251, 255, 306, 325, 326, 373, 411, 464, 516, 577, 631
- `eng/recovery-preparation/verify_enrollment_revision.py` · 21, 36
- `eng/recovery-preparation/verify_native_supplement.py` · 31, 33, 34
- `eng/repository-controls/README.md` · 26
- `eng/repository-controls/test_controls.py` · 15
- `eng/runner-relocation/README.md` · 3, 5
- `eng/runner-relocation/prepare.py` · 27
- `eng/runner-relocation/verify_evidence.py` · 43
- `eng/staging-foundation/APPROVAL-PACKAGE.md` · 22, 68, 157
- `eng/staging-foundation/INPUT-EVIDENCE.md` · 12, 20, 32, 34, 35, 39, 42
- `eng/staging-foundation/UNBLOCKING-REPORT.md` · 50, 114, 193, 215
- `eng/staging-foundation/candidate.py` · 38
- `eng/staging-foundation/gates.assessed.json` · 18, 23, 27, 45, 50, 54, 59, 64, 79, 84, 88, 104, 109, 113, 128, 133, 148, 166, 170, 175
- `eng/staging-foundation/inputs.candidate.json` · 7
- `eng/staging-foundation/inputs.resolved.json` · 67, 72, 84
- `eng/staging-foundation/test_candidate.py` · 308
- `eng/staging-foundation/test_staging_foundation.py` · 261
- `eng/staging-foundation/unblocking.assessed.json` · 195, 200, 220, 664, 669, 673, 691, 696, 700, 705, 710, 725, 730, 734, 750, 755, 759, 774, 779, 794, 812, 816, 821, 930, 936, 942, 948, 954, 960, 966, 972, 978, 984, 990, 996, 1002, 1008, 1014, 1030
- `eng/staging-secrets/APPROVAL-PACKAGE.md` · 95, 114
- `eng/staging-secrets/INPUT-EVIDENCE.md` · 9, 10, 11, 12, 13, 14, 15, 16, 17, 24, 25, 26, 27
- `eng/staging-secrets/inputs.resolved.json` · 130, 138, 146
- `eng/staging-secrets/source-evidence.json` · 144, 153, 162, 171
- `eng/timesheets-deployment/hosted-package-preparation.md` · 13, 91, 94
- `eng/timesheets-deployment/plan.json` · 17, 150, 151, 152, 153
- `eng/timesheets-deployment/platform-managed-operations.json` · 20, 24, 59, 80, 103, 158
- `eng/timesheets-deployment/platform-managed-operations.md` · 6
- `eng/timesheets-deployment/prepare.py` · 25, 26, 44, 52, 53
- `eng/timesheets-deployment/staging-dependency-handoff.md` · 239, 298, 321, 341, 398, 446, 463, 513, 574, 614, 648, 682, 699, 752, 801, 854, 925, 997, 1043, 1067, 1112, 1125, 1139, 1153, 1160
- `eng/verify-platform-pins.py` · 70
- `eng/works_host_snapshot.py` · 33
- `evidence/staging-secrets/4-15-planning-inputs/ARCHITECTURE-SPINE.md` · 17, 18, 355, 356, 357, 359, 360, 361, 362, 518
- `evidence/staging-secrets/4-15-planning-inputs/epics.md` · 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17
- `tests/Hexalith.Platform.Composition.Tests/PlatformConcurrentRunTests.cs` · 22
- `tests/Hexalith.Platform.Composition.Tests/PlatformLocalRunLifecycleTests.cs` · 23
- `tests/Hexalith.Platform.Composition.Tests/PlatformRunIsolationTests.cs` · 517
- `tests/Hexalith.Platform.Composition.Tests/PlatformTestEnvironmentProvisioningTests.cs` · 22

</details>

## Verification after approval

Record the results below. Recheck failures after correction. These checks do not claim candidate or runtime acceptance.

- [x] Every pre-migration file is accounted for in the moved, archived, joined or unchanged paths.
- [x] Each document run kept its name and descendants and has a correctly named main file or router. Required directories exist.
- [x] Dated and numbered document versions survive in the approved locations.
- [x] The tickets.py status command succeeds and reconciles classic and explicitly added story counts and statuses. Backlog is counted separately.
- [x] Find joins each expected plan by ID. Every accepted story is exactly one entry and no epic story leaves were created.
- [x] All plan types, statuses and evidenced baselines are correct. Verify the nine active stories, historic plan dispositions and the retrospective.
- [x] Initiative and epic coverage IDs resolve and the PRD coverage map traces to entry criteria. See disclosed epic-level assignments without direct v6 entry tags below.
- [x] Recheck for eligible pre-release spec folders and folded capability references. No eligible folder was present in the preflight.
- [x] Every live rewritten path resolves. Already-dead paths are listed separately. Retained evidence and archived sources preserve their bytes.
- [x] Personal config names the active initiative and core.output_folder resolves.
- [x] Every configured module folder remains resolvable or has its approved override.
- [x] Git store matches the approved topology. No duplicate repository ownership. No backup path is staged or committed.
- [x] Recursive comparison confirmed the backup covered both source trees before drafting. Reconfirm recovery and unchanged source input at execution.
- [x] Every question, answer, exception and result is recorded. Recheck the preview-to-v7 detector after this migration.

The user approved this plan before any artifacts moved or commits were created.

## Execution and verification results

- User approval recorded on 2026-12-04 after the request to carry active work forward. Applied on local branch `bmad/method-v7-migration`.
- BMad status validated 12 epics and 151 classic tickets. 53 plans joined by ID, including all 9 active plans. The board remains at 98 backlog, 44 done, 7 in progress and 2 in review. Standalone backlog has no new tickets.
- Counted 28,155 pre-migration output files or symlinks. Each has a destination or stays at its original path. Byte verification passed for every retained or archived file, including the sprint board, the epic decomposition, evidence and the deferred-work ledger.
- Verified 401 exact tracked-file renames, the main documents’ names and metadata, the PO coverage targets and the 53 typed plans. Archive versions and companion files remain present.
- The final branch diff passed Git whitespace checks and contains no tracked changes outside `_bmad-output/`.
- Verified the active initiative by running the BMad status command without an explicit folder. Setup-owned legacy files and keys are unchanged. No PO template override needed cleaning, so broad v6 installer cleanup was not run.
- The original source has no eligible pre-release spec. After relocation, a helper pass mistook the renamed Rancher spec for a pre-release spec. Its uncommitted changes were reverted and the original Rancher memlog verified byte for byte. The Method preview ticket-folder detector did not match after migration.
- Validated 1,685 resolved path targets in migrated documents and plan text. The separately listed path-preservation and baseline exceptions below do not change story status.
- Operational and CI compatibility are not verified. The external references in the plan remain unchanged, including the two engineering consumers of the former platform architecture path. Update the live repository consumers before merging this branch.

### Status reconciliation and missing baselines

- 3.7: seed build record `done`, joined board plan `in-review`. The historic record is retained.
- 3.8: seed build record `done`, joined board plan `in-review`. The historic record is retained.
- 4.11: seed build record `done`, joined board plan `in-progress`. The historic record is retained.
- 4.14: seed build record `done`, joined board plan `in-progress`. The historic record is retained.
- 4.17: seed build record `done`, joined board plan `in-progress`. The historic record is retained.
- 4.27: seed build record `in-progress`, joined board plan `done`. The historic record is retained.
- 1.8: no resolvable Platform baseline recorded in `_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`. No baseline inferred.
- 4.26: no resolvable Platform baseline recorded in `_bmad-output/implementation-artifacts/4-26-qualify-rancher-and-the-management-migration.md`. No baseline inferred.

### Coverage not assigned to a specific entry

The PRD FR/NFR coverage map is represented in the initiative and each PRD requirement is traced to at least one entry. The following architecture obligations or epic-local PRD assignments did not have a directly matching v6 story Covers tag in that epic. Their source text and epic requirement remain authoritative. No new claim is inferred from this migration.

- Epic 1 · AR-2
- Epic 1 · AR-4
- Epic 3 · AR-47
- Epic 5 · AR-19
- Epic 5 · AR-46
- Epic 7 · AR-27

### Existing unresolved citations

Found 120 unique local citation candidates not resolvable in the v6 source view. They are reported separately and were not treated as migration-created missing files. External repositories and historical placeholders may be represented here.

<details>
<summary>V6 unresolved citation candidates</summary>

- `_bmad-output/implementation-artifacts/4-27-retire-kubesphere-without-changing-workload-data.md` · `../../../../../hexalith-retirement-investigation-evidence/20261015t140709z-s427-expired-recovery-preparation/TIMESHEETS-REVIEWED-PACKET.md`
- `_bmad-output/implementation-artifacts/4-27-retire-kubesphere-without-changing-workload-data.md` · `../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/memories-drain-publisher-incident/intake-recovery/restore-result.json`
- `_bmad-output/implementation-artifacts/4-27-retire-kubesphere-without-changing-workload-data.md` · `../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/memories-role-order-correction/INCIDENT-ACTION.md`
- `_bmad-output/implementation-artifacts/4-27-retire-kubesphere-without-changing-workload-data.md` · `../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/oidc-listener-correction/INCIDENT-ACTION.md`
- `_bmad-output/implementation-artifacts/4-27-retire-kubesphere-without-changing-workload-data.md` · `../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/intake-recovery-owner-acceptance-20261101t171845z/incident-decision.json`
- `_bmad-output/implementation-artifacts/4-27-retire-kubesphere-without-changing-workload-data.md` · `../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/owner-acceptance-20261101t162030z/incident-decision.json`
- `_bmad-output/implementation-artifacts/4-27-retire-kubesphere-without-changing-workload-data.md` · `../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/role-order-owner-acceptance-20261101t165550z/incident-decision.json`
- `_bmad-output/implementation-artifacts/4-3-relocate-the-privileged-forgejo-runner.md` · `../../references/Hexalith.Folders/.github/workflows/nightly-drift.yml`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/eventstore-3.117.1/audit-refresh.log`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/eventstore-3.117.1/verification.json`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/story-1-1-validation/closure-20261008-287o7ox5/final-verification.json`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/story-1-1-validation/dotnet-test.log`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/story-1-1-validation/packages-0.0.0-story11.20261008.4/g4-tool-package-inventory.json`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/story-1-1-validation/platform-tests.xml`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/story-1-1-validation/resumed-20261008/final-module-tests.log`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/story-1-1-validation/resumed-20261008/final-tests.xml`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/story-1-1-validation/resumed-20261008/final-verification.json`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/story-1-1-validation/review-final-build.log`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/story-1-1-validation/review-final-module-tests.log`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/story-1-1-validation/review-final-package-contracts.log`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/story-1-1-validation/review-final-package-gate.log`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/story-1-1-validation/review-final-tests.xml`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/story-1-1-validation/review-final-verification.json`
- `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md` · `../../references/Hexalith.Builds/artifacts/story-1-1-validation/verification.json`
- `_bmad-output/implementation-artifacts/spec-1-2-make-the-builds-catalog-the-single-version-authority.md` · `../../references/Hexalith.Builds/artifacts/story-1-2-verification-20261008-v3/verification.json`
- `_bmad-output/implementation-artifacts/spec-1-2-make-the-builds-catalog-the-single-version-authority.md` · `../../references/Hexalith.Builds/artifacts/story-1-2-verification-20261008/review1-verification.json`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-current-main`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-current-main/.github/workflows/release.yml`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-current-main/.synthetic-tenant-audit-Server-test.log`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-current-main/.synthetic-tenant-audit-focused-Contracts-test.log`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-current-main/.synthetic-tenant-audit-focused-Testing-test.log`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-current-main/.synthetic-tenant-audit-task.log`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-current-main/.synthetic-tenant-current-main-Contracts-test.log`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-current-main/.synthetic-tenant-current-main-Server-pinned-source-test.log`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-current-main/.synthetic-tenant-current-main-Testing-test.log`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-current-main/.synthetic-tenant-current-main-python.log`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-current-main/.synthetic-tenant-current-main-release-fixture-rerun.log`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-current-main/.synthetic-tenant-current-main-task-hook.log`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-current-main/docs/synthetic-tenant-task.md`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-task/.synthetic-tenant-final-Contracts-test.log`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-task/.synthetic-tenant-final-Server-test.log`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-task/.synthetic-tenant-final-Testing-test.log`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../tenants-synthetic-tenant-task/.synthetic-tenant-python.log`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../worktree-backups/story-3-5-platform-tenants-adoption.diff`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../worktree-backups/story-3-5-platform-tenants-intake.diff`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../worktree-backups/tenants-synthetic-tenant-task-current-main.diff`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../../worktree-backups/tenants-synthetic-tenant-task.diff`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionDeclarationClosure.cs:48`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../src/Hexalith.Platform.Composition/PlatformNativeTestPreparation.cs:149`
- `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md` · `../../tests/Hexalith.Platform.Composition.Tests/PlatformAppModelTests.cs:98`
- `_bmad-output/implementation-artifacts/spec-3-6-adopt-projects-in-local-composition.md` · `../../../projects-story-3-6`
- `_bmad-output/implementation-artifacts/spec-3-6-adopt-projects-in-local-composition.md` · `../../../projects-story-3-6-evidence/debug-final-targets.log`
- `_bmad-output/implementation-artifacts/spec-3-6-adopt-projects-in-local-composition.md` · `../../../projects-story-3-6-evidence/platform-input-refusal.log`
- `_bmad-output/implementation-artifacts/spec-3-6-adopt-projects-in-local-composition.md` · `../../../projects-story-3-6-evidence/projects-implementation.patch`
- `_bmad-output/implementation-artifacts/spec-3-6-adopt-projects-in-local-composition.md` · `../../../projects-story-3-6-evidence/projects-reviewed.patch`
- `_bmad-output/implementation-artifacts/spec-3-6-adopt-projects-in-local-composition.md` · `../../../projects-story-3-6-evidence/release-final-targets.log`
- `_bmad-output/implementation-artifacts/spec-3-6-adopt-projects-in-local-composition.md` · `../../../projects-story-3-6-evidence/reviewed-closure.log`
- `_bmad-output/implementation-artifacts/spec-3-6-adopt-projects-in-local-composition.md` · `../../../projects-story-3-6-evidence/reviewed-debug.log`
- `_bmad-output/implementation-artifacts/spec-3-6-adopt-projects-in-local-composition.md` · `../../../projects-story-3-6-evidence/reviewed-release.log`
- `_bmad-output/implementation-artifacts/spec-3-6-adopt-projects-in-local-composition.md` · `../../../projects-story-3-6-evidence/reviewed-tools.log`
- `_bmad-output/implementation-artifacts/spec-3-6-qualify-the-complete-package-environment.md` · `../../../builds-story-3-6-release-prep.SSJ1zITp/`
- `_bmad-output/implementation-artifacts/spec-3-6-qualify-the-complete-package-environment.md` · `../../../story-3-6-transport-evidence.EdrtCXCK/`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-admission-resume.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-apphost-suite.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-approved-main.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-check.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-ci-gates-resume.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-contracts-confirmed.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-contracts-final-resume.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-final-manifest-workers.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-final-package-closure.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-image-inventory.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-integration-rehearsal.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-live-admission-resume.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-live-baseline-resume.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-main-live-admission.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-main-release-dry-run.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-package-only-host.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-preintegration-live-admission.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-release-dry-run.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-release-identity-fix.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-release-review-tests.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-review-patches-ci.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-review-patches.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-route-parity.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-scaffold-correction.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-scaffold-push.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-server-confirmed.log`
- `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md` · `../../../folders-story-3-6-worker-pd10-review-tests.log`
- `_bmad-output/implementation-artifacts/spec-3-6-select-complete-environment-in-builds.md` · `../../../builds-story-3-6`
- `_bmad-output/implementation-artifacts/spec-3-6-select-complete-environment-in-builds.md` · `../../../builds-story-3-6-commitlint.log`
- `_bmad-output/implementation-artifacts/spec-3-6-select-complete-environment-in-builds.md` · `../../../builds-story-3-6-final-retry.log`
- `_bmad-output/implementation-artifacts/spec-3-6-select-complete-environment-in-builds.md` · `../../../builds-story-3-6-final-verification.log`
- `_bmad-output/implementation-artifacts/spec-3-6-select-complete-environment-in-builds.md` · `../../../builds-story-3-6-implementation.diff`
- `_bmad-output/implementation-artifacts/spec-3-6-select-complete-environment-in-builds.md` · `../../../builds-story-3-6-matrix-tests.log`
- `_bmad-output/implementation-artifacts/spec-3-6-select-complete-environment-in-builds.md` · `../../../builds-story-3-6-release-verification.log`
- `_bmad-output/implementation-artifacts/spec-3-6-select-complete-environment-in-builds.md` · `../../../builds-story-3-6-retry-tests.log`
- `_bmad-output/implementation-artifacts/spec-3-6-select-complete-environment-in-builds.md` · `../../../builds-story-3-6-review-apphost-check.log`
- `_bmad-output/implementation-artifacts/spec-3-6-select-complete-environment-in-builds.md` · `../../../builds-story-3-6-review-tests.log`
- `_bmad-output/implementation-artifacts/spec-3-6-select-complete-environment-in-builds.md` · `../../../builds-story-3-6-tests.log`
- `_bmad-output/implementation-artifacts/spec-3-7-discover-enabled-operations-through-connected-mcpcli.md` · `verify(...`
- `_bmad-output/implementation-artifacts/spec-4-27-retire-kubesphere-without-changing-workload-data.md` · `../../../../../hexalith-retirement-investigation-evidence/20261015t140709z-s427-expired-recovery-preparation/TIMESHEETS-REVIEWED-PACKET.md`
- `_bmad-output/implementation-artifacts/spec-4-27-retire-kubesphere-without-changing-workload-data.md` · `../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/memories-drain-publisher-incident/intake-recovery/restore-result.json`
- `_bmad-output/implementation-artifacts/spec-4-27-retire-kubesphere-without-changing-workload-data.md` · `../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/memories-role-order-correction/INCIDENT-ACTION.md`
- `_bmad-output/implementation-artifacts/spec-4-27-retire-kubesphere-without-changing-workload-data.md` · `../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/oidc-listener-correction/INCIDENT-ACTION.md`
- `_bmad-output/implementation-artifacts/spec-4-27-retire-kubesphere-without-changing-workload-data.md` · `../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/intake-recovery-owner-acceptance-20261101t171845z/incident-decision.json`
- `_bmad-output/implementation-artifacts/spec-4-27-retire-kubesphere-without-changing-workload-data.md` · `../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/owner-acceptance-20261101t162030z/incident-decision.json`
- `_bmad-output/implementation-artifacts/spec-4-27-retire-kubesphere-without-changing-workload-data.md` · `../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/role-order-owner-acceptance-20261101t165550z/incident-decision.json`
- `_bmad-output/planning-artifacts/architecture/architecture-platform-2026-09-27/.memlog.md` · `Hexalith.McpCli`
- `_bmad-output/planning-artifacts/architecture/architecture-platform-2026-09-27/reviews/update-2026-09-27/review-pragmatism.md` · `FR-6–FR-9,`
- `_bmad-output/planning-artifacts/prds/prd-platform-2026-09-27/update-2026-09-28/prd-before-gate-fixes.md` · `../../architecture/architecture-platform-2026-09-27/ARCHITECTURE-SPINE.md`
- `_bmad-output/planning-artifacts/prds/prd-platform-2026-09-27/update-2026-09-28/prd-before-gate-fixes.md` · `../../briefs/brief-platform-2026-09-27/addendum.md`
- `_bmad-output/planning-artifacts/prds/prd-platform-2026-09-27/update-2026-09-28/prd-before-gate-fixes.md` · `../../briefs/brief-platform-2026-09-27/brief.md`
- `_bmad-output/planning-artifacts/prds/prd-platform-2026-09-27/update-2026-09-28/prd-before-gate-fixes.md` · `addendum.md`
- `_bmad-output/planning-artifacts/prds/prd-platform-2026-09-27/update-2026-09-28/prd-before-gate-fixes.md` · `addendum.md#hosted-architecture-questions`
- `_bmad-output/planning-artifacts/prds/prd-platform-2026-09-27/update-2026-09-28/prd-before-gate-fixes.md` · `addendum.md#mcpcli-context`
- `_bmad-output/planning-artifacts/prds/prd-platform-2026-09-27/update-2026-09-28/prd-before-gate-fixes.md` · `addendum.md#module-owned-configuration-example`
- `_bmad-output/planning-artifacts/prds/prd-platform-2026-09-27/update-2026-09-28/prd-before-gate-fixes.md` · `update-2026-09-27/update-summary.md`
- `_bmad-output/planning-artifacts/prds/prd-platform-2026-09-27/update-2026-09-28/prd-before-gate-fixes.md` · `update-2026-09-28/update-summary.md`
- `_bmad-output/planning-artifacts/prds/prd-platform-2026-09-27/update-2026-09-28/prd-before-gate-fixes.md` · `validation-report.md`

</details>

### Frozen cited paths preserved

10 matched references in frozen approved text would have been rewritten in live prose. Retained the original text verbatim for historical provenance. The corresponding current location is recorded here.

<details>
<summary>Frozen citation map</summary>

- `_bmad-output/implementation-artifacts/spec-2-10-qualify-the-runner-lifecycle-on-the-reference-composition.md` · `../planning-artifacts/sprint-change-proposal-2026-11-18.md` → `_bmad-output/initiative-platform/sprint-change-proposal-2026-11-18/sprint-change-proposal-2026-11-18.md`
- `_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md` · `spec-2-14-retire-sdk42-catalog-views.md` → `_bmad-output/initiative-platform/archive-v6/spec-2-14-retire-sdk42-catalog-views.md`
- `_bmad-output/implementation-artifacts/spec-2-14-pin-builds-and-owner-modules-by-released-version.md` · `deferred-work.md` → `_bmad-output/initiative-platform/deferred-work.md`
- `_bmad-output/implementation-artifacts/spec-3-7-discover-enabled-operations-through-connected-mcpcli.md` · `deferred-work.md` → `_bmad-output/initiative-platform/deferred-work.md`
- `_bmad-output/implementation-artifacts/spec-3-8-execute-and-refuse-operations-through-local-mcpcli-cli-and-mcp.md` · `deferred-work.md` → `_bmad-output/initiative-platform/deferred-work.md`
- `_bmad-output/implementation-artifacts/spec-4-27-record-drain-publisher-absence.md` · `evidence/epic-4/4-27/` → `_bmad-output/implementation-artifacts/evidence/epic-4/4-27`
- `_bmad-output/implementation-artifacts/spec-4-8-maintain-the-module-intake-manifest-2.md` · `deferred-work.md` → `_bmad-output/initiative-platform/deferred-work.md`
- `_bmad-output/implementation-artifacts/spec-4-8-maintain-the-module-intake-manifest-2.md` · `spec-4-8-maintain-the-module-intake-manifest.md` → `_bmad-output/initiative-platform/archive-v6/spec-4-8-maintain-the-module-intake-manifest.md`
- `_bmad-output/implementation-artifacts/spec-4-8-maintain-the-module-intake-manifest-2.md` · `sprint-status.yaml` → `_bmad-output/initiative-platform/archive-v6/sprint-status.yaml`
- `_bmad-output/implementation-artifacts/spec-5-4-ext-host-1-full-qualification-verifier.md` · `evidence/` → `_bmad-output/implementation-artifacts/evidence`

</details>

### Local checkpoints

- `7d572a5a7752` · chore(bmad): approve Method v7 migration checkpoint
- `b2329edf6471` · chore(bmad): move initiative document runs
- `fe930bd321d7` · chore(bmad): relocate v6 plans and archive tracking sources
- `21749d1c1654` · chore(bmad): build v7 epic and story ticket tree
- `25835451c385` · chore(bmad): move the deferred work ledger unchanged
- `0fd7bf45e8a1` · chore(bmad): rewrite live references and document metadata
- `5e1edfb14157` · chore(bmad): finalize v7 store layout and empty folders
- `c946b78f` · chore(bmad): normalize migrated plan endings

No files outside the approved migration scope were edited. No commits were pushed. The verified backup is retained and can be removed by the user after review.

## Merge-readiness follow-up

- Updated the default AppHost pin verifier and Works snapshot to use the relocated architecture. Updated the runner relocation sources and live runbook links.
- The Kubernetes prerequisite verifier and Timesheets preparation now resolve live v7 ticket plans. The archived sprint board remains data for historical assertions only. The Timesheets preparation binds the ticket reader, breakdown, plan membership and plan bytes in its input evidence.
- Kept already-issued receipts, historical preservation verifiers, pinned digests and sibling-repository paths unchanged. To reproduce a historical receipt, use its exact recorded source tree.
- Passing local regressions covered pin alignment, Works snapshot inputs, Kubernetes prerequisites, Timesheets preparation, runner relocation and staging foundation. Helm-dependent Timesheets chart cases were skipped because Helm was unavailable. No candidate or live qualification is claimed.
