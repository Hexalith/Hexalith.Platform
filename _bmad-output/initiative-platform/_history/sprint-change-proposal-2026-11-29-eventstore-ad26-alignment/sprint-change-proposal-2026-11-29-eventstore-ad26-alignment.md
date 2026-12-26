---
type: "sprint-change-proposal"
created: "2026-11-29"
title: 'Sprint Change Proposal: Align EventStore Stories 3.19/3.21 and Publication Validator with AD-26 PR Ratification Path'
date: '2026-11-29'
project: 'platform'
trigger_gate: '_bmad-output/initiative-platform/implementation-readiness/implementation-readiness.md (November 29, 2026 re-gate: IR-2026-11-29-1)'
status: 'approved'
approved_date: '2026-11-29'
approved_by: 'Administrator'
review_mode: 'Batch'
scope_classification: 'Moderate'
target_repositories:
  - 'Hexalith.EventStore'
  - 'Hexalith.CiCd'
  - 'Hexalith.Platform'
---

# Sprint Change Proposal — EventStore AD-26 Story & Publication Validator Alignment (2026-11-29)

**Date:** 2026-11-29 · **Mode:** Batch · **Scope:** Moderate · **Approach:** Option 1 — Direct Adjustment (cross-repository alignment handed off to EventStore and `Hexalith.CiCd`, followed by Platform gitlink pin advance and readiness re-gate; all 12 Platform epics / 151 stories preserved)

---

## 1. Issue Summary

### Problem Statement
The [November 29, 2026 implementation readiness re-gate](../implementation-readiness/implementation-readiness.md#november-29-re-gate-after-the-approved-course-correction) resolved Platform's two internal planning findings (`IR-2026-11-29-2` and `IR-2026-11-29-3`), but **kept the verdict at FAIL** on **`IR-2026-11-29-1`** and stopped before refreshing `sprint-status.yaml`.

Although Platform ([sprint-change-proposal-2026-11-29.md](../sprint-change-proposal-2026-11-29/sprint-change-proposal-2026-11-29.md)) and EventStore's own architecture ([AD-26](../../../references/Hexalith.EventStore/_bmad-output/planning-artifacts/architecture.md#L369-L375)) both adopt EventStore's simplified **GitHub PR + required passing qualification CI + explicit maintainer approval/merge** ratification path, **pinned EventStore revision `0eaa531adf6b0442644287c1268c643706d80b54`** retains conflicting pre-simplification requirements across its stories, architecture status table, epic context, and publication validator.

### Discovery Context & Concrete Evidence
1. **EventStore [Story 3.21](../../../references/Hexalith.EventStore/_bmad-output/planning-artifacts/epics.md#L3349-L3415)** still states *"Only authenticated Architecture and Platform deployment AD-26 records explicitly select an eligible broker/runtime"* (L3359) and *"Given valid owner AD-26 records"* (L3388). EventStore [architecture.md](../../../references/Hexalith.EventStore/_bmad-output/planning-artifacts/architecture.md#L590) line 590 similarly retains *"Owner, holding the Architecture and Platform deployment roles, ratifies or replaces AD-26 against its ratification subject digest"*, contradicting AD-26's own Ratification paragraph (L375) and table row L585.
2. **EventStore [Story 3.19](../../../references/Hexalith.EventStore/_bmad-output/planning-artifacts/epics.md#L3272-L3312)** still depends on *"Story 9.2 for the Assurance Control"* (L3282) and requires *"registered issuer roles and the existing Assurance Control"* (L3304), even though EventStore retired Story 9.2 and deleted `owner-role-registry.json` on `2026-11-29` ([EventStore sprint-change-proposal-2026-11-29.md](../../../references/Hexalith.EventStore/_bmad-output/planning-artifacts/sprint-change-proposal-2026-11-29.md)). **Story 3.20** (L3330, L3345) and [epic-3-context.md](../../../references/Hexalith.EventStore/_bmad-output/implementation-artifacts/epic-3-context.md#L45-L61) likewise retain deleted `role-registry`, `24-hour window`, and `Epic 9` / `9.2 Assurance Control` references.
3. **Pinned Publication Validator** ([tools/publication_authority.py](../../../references/Hexalith.EventStore/tools/publication_authority.py)):
   - Hardcodes `REGISTRY = "_bmad-output/implementation-artifacts/owner-role-registry.json"` (L28 — file deleted in `0eaa531ad`), `WINDOW_SECONDS = 24 * 60 * 60` (L41), `changed_push()` / `record_changed_push()` (L320–L378), and `authenticate_records()` checking deleted registry + unedited JSON `/issues/comments/<id>` approvals + 24-hour push window (L381–L410).
   - Running `python3 -B references/Hexalith.EventStore/tools/validate-publication-authority.py evaluate --root references/Hexalith.EventStore` at `0eaa531ad` emits retired/conflicting refusal codes alongside valid technical prerequisites:
     - `AD26_RATIFICATION_VERIFIER_UNAVAILABLE` (hardcoded stub waiting for retired custom seal/digest verifier)
     - `SEALED_PREDECESSOR_VERIFIER_UNAVAILABLE` (retired Story 9.2 sealed predecessor reruns)
     - `CORRECTIVE_AUTHORIZATION_VERIFIER_UNAVAILABLE` (retired custom corrective-seal verifier; PRD §0 now uses PR + CI + maintainer review)
     - `AUTHENTICATED_DEDICATED_CONSUMPTION_REQUIRED` (retired Story 9.2 dedicated sealed-run consumption)
   - These items were explicitly deferred during EventStore's Phase 4 cleanup ([spec-phase-4-governance-simplification.md](../../../references/Hexalith.EventStore/_bmad-output/implementation-artifacts/spec-phase-4-governance-simplification.md#L88-L118), rows `BH-3`, `VG-Other-1`, `ECH-10`, and `BH-1`/`VG-3`/`ECH-11`).
4. **CI Workflow Breakage (`Hexalith.CiCd`-owned):** [.github/workflows/publication-authority.yml](../../../references/Hexalith.EventStore/.github/workflows/publication-authority.yml#L28-L29) still invokes deleted `test_phase_4_transition.py`, causing CI to fail with exit `5` (`NO TESTS RAN`) before `check_production_profile_bridge.py` executes.

**Issue Category:** Incomplete cross-artifact governance migration (`BH-3`/`VG-Other-1`/`ECH-10` follow-up in EventStore) causing a cross-repository implementation-readiness conflict (`IR-2026-11-29-1`) blocking Platform Story 4.9 and Epic 4 staging promotion.

---

## 2. Impact Analysis

### Epic Impact
- **Platform Epic 4 (`Publish retained releases and run the isolated staging environment` — `in-progress`):**
  - **Story 4.9** (`backlog`) and **Story 4.17** (`in-progress`) are already aligned with EventStore AD-26's PR + CI + maintainer approval path via [Platform sprint-change-proposal-2026-11-29.md](../sprint-change-proposal-2026-11-29/sprint-change-proposal-2026-11-29.md). No Platform epic, story, or AC rewrite is needed.
  - Platform Epic 4 remains blocked at readiness re-gate solely until EventStore lands the aligned stories + validator and Platform advances its `references/Hexalith.EventStore` submodule pin (with ordered tuple-lock regeneration).
- **Platform Epics 1–3, 5–12:** Unaffected. All 12 epics and 151 stories (39 done, 12 in-progress, 100 backlog, 19 action items) remain intact with zero additions, removals, or renumbering.
- **EventStore Epic 3 (`Maintainers Can Release Reproducible, Verifiable Artifacts` — `in-progress`):**
  - **Story 3.19** (`in-progress`): Directly impacted — remove retired Story 9.2 Assurance Control / deleted `owner-role-registry.json` / issue-comment seal / 24-hour window machinery while preserving exact canonical profile validation, subject separation, Builds codec verification, and all technical issue-step prerequisites.
  - **Story 3.21** (`in-progress`): Directly impacted — replace separate Architecture/Platform AD-26 deployment record wording with EventStore AD-26's GitHub PR + passing qualification CI + maintainer approval path while preserving all 12 Kafka vectors, Dapr `1.19.2` runtime pin, Story 4.16 capability gate, and Platform Kubernetes rehearsal prerequisites.
  - **Story 3.20** (`backlog`): Minor consistency cleanup — remove residual `role-registry identity` and `Epic 9 truthful-FAIL CI rule` phrases while preserving G-CONSUMER, per-consumer receipts, and non-`N/A` Parties enforcement.
- **EventStore Epics 1–2, 4–9:** Unaffected (Epic 9 is already `done` by supersession).

### Artifact Conflicts & Hash-Integrity Constraints
| Artifact | Repository | Conflict? | Required Action / Integrity Constraint |
| --- | --- | --- | --- |
| Platform PRD (`prd.md`, `addendum.md`) | Platform | No (`N/A`) | No conflict with AD-26 PR path or MVP goals. |
| Platform Architecture Spine, Spec (`sequencing.md`), `../archive-v6/epics.md` | Platform | No (`N/A`) | Already aligned on 2026-11-29 by [sprint-change-proposal-2026-11-29.md](../sprint-change-proposal-2026-11-29/sprint-change-proposal-2026-11-29.md). |
| Platform `references/Hexalith.EventStore` gitlink & tuple locks | Platform | Pin lag | Advance gitlink after EventStore lands fixes; regenerate `eng/owner-packages.lock.json` and `eng/current-tuple-source.json` in exact commit order per Platform `AGENTS.md`. |
| Platform `../implementation-readiness/implementation-readiness.md` & `sprint-status.yaml` | Platform | Re-gate | Re-gate `IR-2026-11-29-1` to PASS after EventStore pin advances; update `sprint-status.yaml` `last_updated` in place preserving all 151 story keys/statuses. |
| EventStore PRD (`prd.md`) | EventStore | No (`N/A`) | §4 and §11.4 already aligned in `0eaa531ad`. |
| EventStore Architecture (`architecture.md`) | EventStore | **Yes** | Fix stale L379 (`per-role ratification`) and L590 (`Architecture and Platform deployment roles ... ratification subject digest`); sync L598 with v2 validator output. |
| EventStore Epics (`../archive-v6/epics.md`) | EventStore | **Yes** | Update Story 3.19 (L3282, L3302–3311), Story 3.20 (L3330, L3345), and Story 3.21 (L3359, L3388, L3415). |
| EventStore `tools/publication_authority.py`, `tools/publication-authority.schema.json`, `docs/architecture/publication-authority-v1.md`, `tools/tests/test_publication_authority.py`, `tools/tests/check_production_profile_bridge.py` | EventStore | **Yes** | Align to PR + passing qualification CI + maintainer approval; replace deleted registry/comment/24h checks and retired refusal codes; preserve 100% of technical & profile gates. |
| EventStore `spec-3-21-...md` & `epic-3-context.md` | EventStore | **Yes** | Preserve `<frozen-after-approval>` (L14–38) in `spec-3-21` byte-for-byte; append dated reconciliation below it; refresh stale L45/47/51/60 in `epic-3-context.md`. |
| EventStore `tools/dapr_broker_qualification.py` & `deploy/dapr/qualification/runtime-lock*.json` | EventStore | **Hash-locked** | **MUST NOT edit in place now:** `runtime-lock*.json` (including `runtime-lock-1.19.2-platform-config-v1.json`) SHA-256-pins `tools/dapr_broker_qualification.py` and `test_dapr_broker_qualification.py`. Update line 800 wording only when authoring the new versioned Kafka-only execution profile lock in Story 3.21. |
| EventStore `.github/workflows/publication-authority.yml` | `Hexalith.CiCd` | **Yes** | Remove L28–29 calling deleted `test_phase_4_transition.py` via `Hexalith.CiCd` PR (EventStore forbids direct `.github/workflows/` edits). |
| UI/UX Specifications | Both | No (`N/A`) | No user-interface changes required. |

### Technical & Operational Impact — Preservation of All Technical Qualification Gates

Every technical qualification, runtime parity, exact-profile binding, and fail-closed safety gate is **preserved untouched** (or strengthened from a dead stub to an executable check):

| Gate / Control | Disposition | Behavior After Alignment |
| --- | --- | --- |
| 5-state lifecycle chain (`built` → `evidence-candidate-published` → `evidence-validated` → `release-available` → `production-promoted`) | **Preserved** | Strict order, no skips/duplicates, cryptographic `predecessor_sha256 == record_digest(prev)` chain, immutable subject/candidate across chain, expiry/revocation/invalidation enforcement. |
| EventStore package vs Platform composed-host subject separation | **Preserved** | `eventstore-package` (`Hexalith/Hexalith.EventStore`) vs `platform-composed-host` (`Hexalith/Hexalith.Platform`); package receipts never transfer; composed hosts retain `PLATFORM_ISSUER_APPROVAL_VERIFIER_UNAVAILABLE` and `EXTENSION_API_APPROVAL_VERIFIER_UNAVAILABLE`. |
| Sole canonical profile (`deploy/dapr/production-profile.yaml`) & composing inventory (`deploy/dapr/production-composing-inventory.json`) | **Preserved** | Genuine Contracts `ProductionProfile{,V2}{Codec,Validator}` via isolated SDK bridge (`profile_bridge_build.py`), exact `resolvedDigest` + `infrastructureDigest`, promotion package/extension/catalog/runtime/rendered-deployment association checks, `PROFILE_BUILD_INPUT_PROOF_UNAVAILABLE` retained (also required by Platform `spec-9-2`). |
| Builds publisher identity & `ReleaseEvidenceCodec` gate | **Preserved** | `.github/workflows/release.yml` + `references/Hexalith.Builds` gitlink verification (`BUILDS_RECORD_IDENTITY_MISMATCH`) and `RELEASE_EVIDENCE_CODEC_UNAVAILABLE` retained. |
| Technical prerequisite verifiers (`G_RUNTIME_PARITY`, `STORY_3_21_QUALIFICATION`, `STORY_5_7_COMPONENTS`, `STORY_5_13_ACTIVATION`, `STORY_7_22_RESTORE`, `APPEND_PROTECTION`, `WORKLOAD_ISSUER_APPROVAL`) | **Preserved** | All 7 technical `*_VERIFIER_UNAVAILABLE` codes remain mandatory fail-closed barriers in `FIXED_MISSING`. |
| AD-26 ratification check | **Upgraded (fail-closed)** | Replaces hardcoded `AD26_RATIFICATION_VERIFIER_UNAVAILABLE` stub with executable inspection of `_bmad-output/planning-artifacts/architecture.md` (bound in `CONTROL_FILES`): fails closed with **`AD26_NOT_ADOPTED`** while `[ASSUMPTION]` (or **`AD26_STATUS_INVALID`** if missing/ambiguous); passes only when `[ADOPTED]` is present and verified on the PR+CI approval path. |
| Approval authentication & assurance monotonicity | **Aligned to PR + CI** | Replaces deleted `owner-role-registry.json`, JSON `/issues/comments/<id>`, and 24-hour `WINDOW_SECONDS` with `verify_pr_approvals()`: merged GitHub PR on `main`, exact `head_sha` & `merge_commit_sha`, passing qualification CI run (`status=completed`, `conclusion=success`), human maintainer identity (`User`, non-GitHub-App, `admin`/`maintain` permission), and automatic `approver_github_id != pr_author_github_id` enforcement when `required == "independent"` (≥2 human maintainers). |
| `SEALED_PREDECESSOR_VERIFIER_UNAVAILABLE` & `CORRECTIVE_AUTHORIZATION_VERIFIER_UNAVAILABLE` | **Retired** | Removed from `FIXED_MISSING`; predecessor integrity is enforced by `validate_chain()` + `verify_pr_approvals()` across every predecessor in the chain; corrective work follows PRD §0 PR + CI + maintainer review. |
| Offline `evaluate` non-authority guard | **Preserved (renamed)** | Replaces `AUTHENTICATED_DEDICATED_CONSUMPTION_REQUIRED` with **`PR_APPROVAL_VERIFICATION_REQUIRED`** so local/offline `evaluate` always fails closed truthfully without live GitHub PR + CI verification. |

```mermaid
flowchart LR
    ES["EventStore PR (in /home/administrator/projects/hexalith/eventstore)\nStories 3.19/3.20/3.21 + architecture.md +\npublication_authority.py v2 + schema + docs + tests"] --> CI1["EventStore CI Green\n(unit tests + bridge check + Release build)"]
    CICD["Hexalith.CiCd PR\nRemove deleted test_phase_4_transition.py\nfrom publication-authority.yml"] --> CI1
    CI1 --> Pin["Platform Submodule Pin Advance\nreferences/Hexalith.EventStore -> new SHA\n+ owner_packages_lock.py + current-tuple-source.json"]
    Pin --> Gate["Platform Readiness Re-Gate\nIR-2026-11-29-1 -> PASS\nRefresh sprint-status.yaml in place"]
    Gate --> S49["Unblocks Platform Story 4.9\n& Hosted Qualification Chain (4.16/4.17 -> 4.9 -> 4.22)"]
```

---

## 3. Recommended Approach

**Selected Path:** **Option 1 — Direct Adjustment** via EventStore alignment slice + `Hexalith.CiCd` workflow cleanup + Platform submodule pin & re-gate.

| Option | Viability | Effort | Risk | Rationale |
| --- | --- | --- | --- | --- |
| **Option 1: Direct Adjustment** (Align EventStore Stories 3.19/3.20/3.21, `architecture.md`, `epic-3-context.md`, `spec-3-21`, and `publication_authority.py` v2 to PR + passing CI + maintainer approval; clean `publication-authority.yml` via `Hexalith.CiCd`; advance Platform gitlink & re-gate) | **Viable (Selected)** | Medium (~3–4 hours across EventStore dev + CiCd + Platform pin) | Low | Closes `IR-2026-11-29-1` cleanly at its actual root cause (`BH-3`/`VG-Other-1`/`ECH-10`), keeps Platform's 12 epics / 151 stories untouched, preserves 100% of technical qualification and profile-binding gates, and respects hash-locked historical qualification files. |
| **Option 2: Potential Rollback** (Revert EventStore `0eaa531ad` and restore custom Phase 4 seal machinery & `owner-role-registry.json`) | Not viable | High | High | Reintroduces 17.3k lines of deadlocked 24-hour single-maintainer seal machinery already explicitly retired by owner decision in both EventStore and Platform on `2026-11-29`. |
| **Option 3: PRD MVP Review** | Not viable | N/A | N/A | Zero MVP features or safety guarantees are reduced; all functional/non-functional requirements and technical gates remain 100% intact. |

### Change Analysis Checklist Status (`checklist.md`)
- **Section 1 — Understand the Trigger and Context:** `1.1` `[x]` (IR-2026-11-29-1 blocking Platform Story 4.9 via EventStore 3.19/3.21/validator), `1.2` `[x]` (incomplete cross-artifact governance migration), `1.3` `[x]` (exact `0eaa531ad` `evaluate` output, line citations, deferred triage rows).
- **Section 2 — Epic Impact Assessment:** `2.1` `[x]`, `2.2` `[x]`, `2.3` `[x]`, `2.4` `[x]` (no epics invalidated or added), `2.5` `[x]` (no epic resequencing).
- **Section 3 — Artifact Conflict and Impact Analysis:** `3.1` `[N/A]` (neither Platform nor EventStore PRD conflicts), `3.2` `[x]` (EventStore `architecture.md` L379/590/598), `3.3` `[N/A]` (no UI/UX impact), `3.4` `[x]` (validator, schema, docs, tests, `epic-3-context.md`, `spec-3-21`, `Hexalith.CiCd` workflow, hash-locked `runtime-lock*.json`, Platform gitlink & tuple locks).
- **Section 4 — Path Forward Evaluation:** `4.1` Viable (Selected), `4.2` Not viable, `4.3` Not viable, `4.4` `[x]`.
- **Section 5 — Sprint Change Proposal Components:** `5.1`–`5.5` `[x]` (compiled below).
- **Section 6 — Final Review and Handoff:** `6.1` `[x]`, `6.2` `[x]`, `6.3` `[x]` (explicitly approved by Administrator on `2026-11-29`), `6.4` `[N/A]` (no epic/story structural changes; all 12 Platform epics / 151 stories preserved; `sprint-status.yaml` timestamp refreshes on post-pin re-gate), `6.5` `[x]` (cross-repo handoff finalized and routed).

---

## 4. Detailed Change Proposals (Batch)

> All EventStore file paths below are relative to the owning repository `/home/administrator/projects/hexalith/eventstore` (currently at `21c245379`, one unrelated test commit ahead of Platform's pinned `0eaa531ad`; none of the target files changed between `0eaa531ad` and `21c245379`).

### 4.1 EventStore Stories & Epics (`_bmad-output/initiative-platform/archive-v6/epics.md`)

#### Edit ES-E1: Story 3.19 — Publication Authority Record And Canonical Production Profile (`epics.md#L3282, L3301-L3311`)

**OLD (Dependencies, L3282):**
```markdown
**Dependencies:** Owner ratification of AD-26 or an approved replacement; Story 5.7 for the production component contents; Story 3.15 (`done` for FR36-C2); Story 9.2 for the Assurance Control; the owner’s scoped authorization recorded in the owning spec under AD-12 for gate G-PUBLICATION-AUTH. **Issue-step prerequisites** (`sprint-change-proposal-2026-10-07-architecture-routing.md`): the build step does not wait for them, but no `release-available` or `production-promoted` record is issued until each is met. They are Story 3.21 (DAPR runtime pin and selected broker); Story 7.22 (restore posture including scheduler state); Story 5.13 (activated route and idempotency catalog digests); and `ReleaseEvidenceCodec`, which the Hexalith.Builds owner delivers in the SHA-pinned shared Builds publisher/validator and EventStore consumes at a pinned gitlink, and which was absent everywhere on 2026-10-07.
```

**NEW (Dependencies, L3282):**
```markdown
**Dependencies:** Adopted EventStore AD-26 ratification PR (updating `AD-26` from `[ASSUMPTION]` to `[ADOPTED]` with passing qualification CI and explicit maintainer approval/merge) or an approved replacement; Story 5.7 for the production component contents; Story 3.15 (`done` for FR36-C2); and standard GitHub PR + required green CI checks on the exact commit SHA + explicit maintainer PR approval/merge under AD-11/AD-12 (Story 9.2 custom Assurance Control retired `2026-11-29`). **Issue-step prerequisites** (`sprint-change-proposal-2026-10-07-architecture-routing.md`): the build step does not wait for them, but no `release-available` or `production-promoted` record is issued until each is met. They are Story 3.21 (DAPR runtime pin and selected broker); Story 7.22 (restore posture including scheduler state); Story 5.13 (activated route and idempotency catalog digests); and `ReleaseEvidenceCodec`, which the Hexalith.Builds owner delivers in the SHA-pinned shared Builds publisher/validator and EventStore consumes at a pinned gitlink, and which was absent everywhere on 2026-10-07.
```

**OLD (4th AC & Reconciliation, L3301-L3311):**
```markdown
**Given** the build steps are complete
**When** registered authenticated issuers issue records for their exact immutable subjects
**Then** EventStore's evidence-validated and release-available records bind its exact qualified server/package subject, while a Platform-composed `platform/eventstore` image starts a new Platform subject at `built` and its Platform-issued release-available/production-promoted records bind the eligible server/package, extension, catalog, runtime, resolved profile and rendered-deployment digests
**And** Story 3.15 and all existing records remain on their original subject; no container receipt or unrelated package authority transfers to a composed subject. Composed-host availability requires owner approval of the subject/issuer split and extension API, registered issuer roles and the existing Assurance Control. Story completion and every issue-step prerequisite remain gated; otherwise the validator reports truthful FAIL.

**Given** the agreed EventStore/Platform template and per-release binding contract
**When** Platform generates a complete value-free resolved profile candidate
**Then** the deployment owner publishes accepted canonical bytes at EventStore's sole `deploy/dapr/production-profile.yaml` slot, Story 3.19 validates the exact bytes, and Platform release/deployment records bind that same digest
**And** templates, partial bindings, development manifests and second profile files cannot substitute for the full actual app/component/physical target/runtime/issuer/catalog/restore/envelope inventory.

**Current reconciliation (2026-10-07):** Backlog. Added by `sprint-change-proposal-2026-10-07.md` as the FR36-C3 owner required by OR29. Issue-step prerequisites named 2026-10-07 by `sprint-change-proposal-2026-10-07-architecture-routing.md`.
```

**NEW (4th AC & Reconciliation, L3301-L3311):**
```markdown
**Given** the build steps are complete
**When** maintainers authorize records for their exact immutable subjects via merged GitHub PRs with required green CI checks and explicit maintainer approval
**Then** EventStore's evidence-validated and release-available records bind its exact qualified server/package subject, while a Platform-composed `platform/eventstore` image starts a new Platform subject at `built` and its Platform-issued release-available/production-promoted records bind the eligible server/package, extension, catalog, runtime, resolved profile and rendered-deployment digests
**And** Story 3.15 and all existing records remain on their original subject; no container receipt or unrelated package authority transfers to a composed subject. Composed-host availability requires explicit maintainer PR approval of the subject/issuer split and extension API plus passing required CI (independent peer review via GitHub once ≥2 human maintainers exist; custom Story 9.2 Assurance Control, `owner-role-registry.json`, JSON issue-comment seals and 24-hour windows retired `2026-11-29`). Story completion, AD-26 adoption, and every technical issue-step prerequisite remain gated; otherwise the validator reports truthful FAIL.

**Given** the agreed EventStore/Platform template and per-release binding contract
**When** Platform generates a complete value-free resolved profile candidate
**Then** the deployment owner publishes accepted canonical bytes at EventStore's sole `deploy/dapr/production-profile.yaml` slot via PR/release review, Story 3.19 validates the exact bytes, and Platform release/deployment records bind that same digest
**And** templates, partial bindings, development manifests and second profile files cannot substitute for the full actual app/component/physical target/runtime/issuer/catalog/restore/envelope inventory.

**Current reconciliation (2026-11-29):** In progress. Aligned with the `2026-11-29` AD-11/AD-12/AD-26 PR + passing CI + maintainer approval path: retired the Story 9.2 Assurance Control dependency, `owner-role-registry.json`, JSON issue-comment seals, 24-hour push windows, and retired `SEALED_PREDECESSOR_VERIFIER_UNAVAILABLE` / `AD26_RATIFICATION_VERIFIER_UNAVAILABLE` stubs. Canonical `deploy/dapr/production-profile.yaml` validation, genuine Contracts bridge build-input proof, subject separation, Builds `ReleaseEvidenceCodec` verification, executable fail-closed `AD-26 [ADOPTED]` verification (`AD26_NOT_ADOPTED` while `[ASSUMPTION]`), and all technical issue-step prerequisites (Stories 3.15, 3.21, 5.7, 5.13, 7.22, 4.16 append protection, AD-36 workload issuer) remain mandatory. *(Historical 2026-10-07 note: added by `sprint-change-proposal-2026-10-07.md` as FR36-C3 / OR29 owner; issue-step prerequisites named by `sprint-change-proposal-2026-10-07-architecture-routing.md`.)*
```

**Rationale:** Removes Story 3.19's dependency on the retired Story 9.2 Assurance Control and deleted role registry while preserving every canonical-profile, subject-separation, codec, and technical prerequisite gate.

---

#### Edit ES-E2: Story 3.20 — Consumer-Removal Authority Manifest And Validator (`epics.md#L3330, L3345`)

**OLD (L3330 & L3345):**
```markdown
**And** each entry binds repository and commit, the canonical production-profile digest, mode matrix, removal-subject digest, role-registry identity, consumer-owner receipt, decision, issuance, validity, and invalidation.
```
```markdown
**And** no consumer removes local infrastructure without one; the validator otherwise reports a truthful FAIL under the Epic 9 truthful-FAIL CI rule.
```

**NEW (L3330 & L3345):**
```markdown
**And** each entry binds repository and commit, the canonical production-profile digest, mode matrix, removal-subject digest, PR/CI approval evidence, consumer-owner receipt, decision, issuance, validity, and invalidation.
```
```markdown
**And** no consumer removes local infrastructure without one; the validator otherwise reports a truthful FAIL in CI.
```

**Rationale:** Eliminates residual references to deleted `owner-role-registry.json` and retired Epic 9 inside Epic 3 without weakening G-CONSUMER or Parties enforcement.

---

#### Edit ES-E3: Story 3.21 — Production DAPR Runtime Pin And Durable Broker Qualification (`epics.md#L3359, L3388-L3391, L3415`)

**OLD (Dependencies and ownership, L3359):**
```markdown
**Dependencies and ownership:** Story 3.17 accepts inventory rows; gate-closing implementation requires the G-PUBLICATION-AUTH owner’s approval for the current subject recorded in the owning spec under AD-12. EventStore owns backend-neutral Dapr requirements, reusable contract tests, application assertions and evaluation of Platform qualification results; Platform owns concrete infrastructure composition and lifecycle, provider/component configuration and execution of local/CI qualification, disposable self-hosted Kubernetes rehearsal through its existing Story 4.17/shared-runtime work, and the later exact deployment/restore bundle. Builds owns CLI/runtime/control-plane catalog, embedded tool and runner alignment. EventStore's own AppHost/fixture proves repository behavior only; Platform tests consume its runner-owned descriptor. Only authenticated Architecture and Platform deployment AD-26 records explicitly select an eligible broker/runtime. Sealed `.github/workflows/integration.yml` and `.github/workflows/ci.yml` pins change only through a planned Story 4.15 reseal; otherwise use the new non-promoting qualification workflow.
```

**NEW (Dependencies and ownership, L3359):**
```markdown
**Dependencies and ownership:** Story 3.17 accepts inventory rows; gate-closing implementation proceeds via standard GitHub PR + required green CI checks on the exact commit SHA + explicit maintainer PR approval/merge under AD-11/AD-12. EventStore owns backend-neutral Dapr requirements, reusable contract tests, application assertions and evaluation of Platform qualification results; Platform owns concrete infrastructure composition and lifecycle, provider/component configuration and execution of local/CI qualification, disposable self-hosted Kubernetes rehearsal through its existing Story 4.17/shared-runtime work, and the later exact deployment/restore bundle. Builds owns CLI/runtime/control-plane catalog, embedded tool and runner alignment. EventStore's own AppHost/fixture proves repository behavior only; Platform tests consume its runner-owned descriptor. Only an adopted EventStore AD-26 ratification PR (updating `AD-26` from `[ASSUMPTION]` to `[ADOPTED]` with passing qualification CI evidence and explicit maintainer approval/merge; peer review via GitHub once ≥2 human maintainers exist) explicitly selects an eligible broker/runtime; technical observations, Platform startup and passing capture tests convey no deployment authority. Sealed `.github/workflows/integration.yml` and `.github/workflows/ci.yml` pins change only through a planned Story 4.15 reseal; otherwise use the new non-promoting qualification workflow.
```

**OLD (6th AC, L3388-L3391):**
```markdown
**Given** valid owner AD-26 records explicitly naming a qualified runtime and broker
**When** accepted selected-component and runtime/profile-input handoff receipts are retained
**Then** Story 5.7 receives the selected component for production parity and Story 3.19 receives the exact runtime/profile inputs
**And** later runtime minor changes require broker requalification and Story 4.16 append/conflict-protection re-proof.
```

**NEW (6th AC, L3388-L3391):**
```markdown
**Given** an adopted EventStore AD-26 ratification PR (with passing qualification CI and explicit maintainer approval/merge) explicitly naming a qualified runtime and broker
**When** accepted selected-component and runtime/profile-input handoff receipts are retained
**Then** Story 5.7 receives the selected component for production parity and Story 3.19 receives the exact runtime/profile inputs
**And** later runtime minor changes require broker requalification and Story 4.16 append/conflict-protection re-proof.
```

**NEW (Append reconciliation paragraph immediately before `**Historical reconciliation (2026-10-20):**` at L3415):**
```markdown
**Current reconciliation (2026-11-29):** In progress. Aligned AD-26 broker/runtime selection handoff with EventStore AD-26's `2026-11-29` GitHub PR + passing qualification CI + maintainer approval path (retiring separate Architecture and Platform deployment ratification records and custom seals). All 12 Kafka vectors (including attributable Produce error 89 pressure rejection and stale-publisher rotation attribution), Dapr `1.19.2` / CLI `1.19.1` / components-contrib `1.19.2` / SDK `1.19.1` pin parity, Story 4.16 append/conflict-protection capability verification, and Platform's Story 4.17 staging/Kubernetes rehearsal remain mandatory before AD-26 adoption.
```

**Rationale:** Resolves the direct conflict flagged by `IR-2026-11-29-1` between EventStore Story 3.21 and EventStore AD-26 / Platform Stories 4.9 & 4.17 while keeping all 12 Kafka vectors and runtime/rehearsal gates intact.

---

### 4.2 EventStore Architecture (`_bmad-output/planning-artifacts/architecture.md`)

#### Edit ES-A1: AD-26 Shared-host proof ownership (`architecture.md#L379`)

**OLD (L379 excerpt):**
```markdown
Infrastructure results, rehearsal or candidate publication alone never satisfy EventStore's contract, select a broker, replace per-role ratification or supply production authority.
```

**NEW (L379 excerpt):**
```markdown
Infrastructure results, rehearsal or candidate publication alone never satisfy EventStore's contract, select a broker, replace AD-26 PR ratification (with passing qualification CI and explicit maintainer approval/merge) or supply production authority.
```

#### Edit ES-A2: Implementation Status And Production Gates table (`architecture.md#L590, L598`)

**OLD (L590):**
```markdown
| Canonical production-profile identity, exact DAPR runtime pin, and AD-26 ratification | No profile currently authorizes promotion; candidate publication and evidence validation are non-authorizing; no production promotion, traffic, migration, or readiness claim; the 2026-09-23 handoff packet binds superseded spine bytes | Owner, holding the Architecture and Platform deployment roles, ratifies or replaces AD-26 against its ratification subject digest, with Story 3.21 supplying the runtime-pin evidence; this unblocks Story 3.19 and final Story 4.16 production-profile proof; bounded disposable candidate falsification may precede ratification and selects no production inputs. Story 3.19 owns the exact-byte validator and sole canonical `deploy/dapr/production-profile.yaml` inventory, populated from Platform's complete value-free resolved candidate and Story 5.7 component contracts; templates or partial bindings confer no authority |
```

**NEW (L590):**
```markdown
| Canonical production-profile identity, exact DAPR runtime pin, and AD-26 ratification | No profile currently authorizes promotion; candidate publication and evidence validation are non-authorizing; no production promotion, traffic, migration, or readiness claim; the 2026-09-23 handoff packet binds superseded spine bytes | Maintainer ratifies or replaces AD-26 via a GitHub PR updating `AD-26` from `[ASSUMPTION]` to `[ADOPTED]` with passing qualification CI evidence and explicit maintainer approval/merge (peer review via GitHub once ≥2 human maintainers exist), with Story 3.21 and Platform Stories 4.16–4.17 supplying runtime-pin, broker, and staging evidence; this unblocks Story 3.19, Platform Story 4.9, and final Story 4.16 production-profile proof; bounded disposable candidate falsification may precede ratification and selects no production inputs. Story 3.19 owns the exact-byte validator and sole canonical `deploy/dapr/production-profile.yaml` inventory, populated from Platform's complete value-free resolved candidate and Story 5.7 component contracts; templates or partial bindings confer no authority |
```

**OLD (L598):**
```markdown
| Publication authority transitions | Story 3.19’s structural schema and evaluator exist. Evaluation returns `FAIL`, with `authority: unproven` and `seal: null` (legacy field emitted by the Story 3.19 structural evaluator). The v2 profile codec represents environment, cluster, node and namespace scope while v1 retains its strict decoder and digest rules. | Qualify the complete resolved profile and composing inventory, then review each predecessor and release/deployment record via PR/release workflows (custom `phase-4-*.yml` seals retired 2026-11-29). [Production profile v2](../../docs/architecture/production-profile-v2.md) |
```

**NEW (L598):**
```markdown
| Publication authority transitions | Story 3.19’s v2 structural schema and evaluator bind GitHub PR + passing CI + maintainer approval and check `AD-26` adoption status directly from `architecture.md`. Evaluation returns `FAIL`, with `authority: unproven`, `AD26_NOT_ADOPTED`, and the remaining open technical qualification prerequisites. The v2 profile codec represents environment, cluster, node and namespace scope while v1 retains its strict decoder and digest rules. | Qualify the complete resolved profile and composing inventory, adopt `AD-26` via PR + passing qualification CI + maintainer approval, and verify each predecessor and release/deployment record via PR/release workflows (custom `phase-4-*.yml` seals, `owner-role-registry.json`, JSON issue-comment approvals, and 24-hour windows retired 2026-11-29). [Production profile v2](../../docs/architecture/production-profile-v2.md) |
```

**Rationale:** Removes the last internal contradictions inside `architecture.md` so lines 375, 379, 585, 590, and 598 state one consistent AD-26 PR ratification and publication-authority contract.

---

### 4.3 EventStore Publication Validator, Schema, Contract & Tests

#### Edit ES-V1: `tools/publication_authority.py`

**OLD (Constants & retired machinery — L20–L50, L77–L83, L194–L214, L307–L455, L569–L571):**
- `SCHEMA = "hexalith.eventstore.publication-authority.v1"` (`version == 1`), `RESULT_SCHEMA = "hexalith.eventstore.publication-authority-result.v1"`
- `REGISTRY = "_bmad-output/implementation-artifacts/owner-role-registry.json"` (deleted file)
- `WINDOW_SECONDS = 24 * 60 * 60`
- `INVALIDATION = ["subject", "source", "workflow", "inputs", "profile", "deployment", "registry", "revocation"]`
- `FIXED_MISSING` includes `"AD26_RATIFICATION_VERIFIER_UNAVAILABLE"`, `"CORRECTIVE_AUTHORIZATION_VERIFIER_UNAVAILABLE"`, `"SEALED_PREDECESSOR_VERIFIER_UNAVAILABLE"`
- `claim_digest()`, `changed_push()`, `lifecycle_subject_at()`, `record_changed_push()`, and `authenticate_records()` checking deleted `REGISTRY`, `/issues/comments/<id>`, and 24-hour `WINDOW_SECONDS`
- `live()` appends `"AUTHENTICATED_DEDICATED_CONSUMPTION_REQUIRED"` and emits `"seal": None`

**NEW (Aligned v2 PR + CI + Maintainer Approval Validator):**
1. **Schema & Constants:**
   - Bump `SCHEMA = "hexalith.eventstore.publication-authority.v2"` (`version == 2`) and `RESULT_SCHEMA = "hexalith.eventstore.publication-authority-result.v2"`.
   - Remove `REGISTRY` and `WINDOW_SECONDS`.
   - Add `ARCHITECTURE = "_bmad-output/planning-artifacts/architecture.md"` and include `ARCHITECTURE` in `CONTROL_FILES`.
   - Update `INVALIDATION = ["subject", "source", "workflow", "inputs", "profile", "deployment", "approval", "revocation"]`.
   - Update `RECORD_KEYS` to remove `"registry"`.
   - Update `FIXED_MISSING` to retain **all 7 technical qualification verifiers only**:
     ```python
     FIXED_MISSING = (
         "G_RUNTIME_PARITY_VERIFIER_UNAVAILABLE",
         "STORY_3_21_QUALIFICATION_VERIFIER_UNAVAILABLE",
         "STORY_5_7_COMPONENTS_VERIFIER_UNAVAILABLE",
         "STORY_5_13_ACTIVATION_VERIFIER_UNAVAILABLE",
         "STORY_7_22_RESTORE_VERIFIER_UNAVAILABLE",
         "APPEND_PROTECTION_VERIFIER_UNAVAILABLE",
         "WORKLOAD_ISSUER_APPROVAL_VERIFIER_UNAVAILABLE",
     )
     ```
     *(Composed-host subjects continue to append `PLATFORM_ISSUER_APPROVAL_VERIFIER_UNAVAILABLE` and `EXTENSION_API_APPROVAL_VERIFIER_UNAVAILABLE`; `RELEASE_EVIDENCE_CODEC_UNAVAILABLE` and `PROFILE_BUILD_INPUT_PROOF_UNAVAILABLE` remain mandatory unchanged.)*
2. **Executable Fail-Closed AD-26 Status Check (`ad26_status_codes(root)`):**
   - Read `ARCHITECTURE` via `read(root, ARCHITECTURE, MAX_PROFILE)` and match multiline `^### AD-26 - Production Runs Only On A Proven Fail-Closed Profile \[(ASSUMPTION|ADOPTED)\]$`.
   - If the heading count is not `1`: return `["AD26_STATUS_INVALID"]`.
   - If the status is `ASSUMPTION`: return `["AD26_NOT_ADOPTED"]`.
   - If the status is `ADOPTED`: return `[]` (passes AD-26 adoption status check; `evaluate_transition()` additionally checks that the bound PR approval & CI evidence cover `ARCHITECTURE` at exact `head`).
   - Invoke `ad26_status_codes(root)` in `missing_prerequisites()` so both `live()` and `evaluate_transition()` fail closed truthfully with `AD26_NOT_ADOPTED` today and pass automatically once the AD-26 ratification PR lands.
3. **Record Schema Validation (`validate_record()` & `validate_chain()`):**
   - Remove `claim_digest()`, `record["registry"]`, and `issuer["authentication_evidence_sha256"]`.
   - `issuer` closed keys: `("id", "role", "github_id")` — retains expected role mapping (`ROLES[STATES.index(state)]`, with `deployment-owner` for `platform-composed-host` `built`).
   - `approval` closed keys: `("repository", "pr_number", "head_sha", "merge_commit_sha", "ci_run_id", "ci_conclusion", "approver_github_id", "approved_at")`:
     - `approval["repository"] == subject["source_repository"]` (`APPROVAL_REPOSITORY_MISMATCH`)
     - `type(pr_number) is int and pr_number > 0`, `type(ci_run_id) is int and ci_run_id > 0`
     - `sha(head_sha, 40)`, `sha(merge_commit_sha, 40)`, `approval["head_sha"] == subject["source_sha"]` (`APPROVAL_SUBJECT_MISMATCH`)
     - `approval["ci_conclusion"] == "success"` (`APPROVAL_CI_FAILED`)
     - `type(approver_github_id) is int and approver_github_id > 0` and `approver_github_id == issuer["github_id"]` (`AUTHENTICATION_MISMATCH`)
     - `moment(validity["issued_at"]) <= moment(approval["approved_at"]) < moment(validity["expires_at"])` (`APPROVAL_TIME_OUT_OF_WINDOW`)
   - In `validate_chain()`: keep all predecessor SHA-256, subject, candidate, publisher, duplicate-ID, monotonic-time, validity, and assurance-monotonicity checks; remove `record["registry"] == records[0]["registry"]`.
4. **GitHub PR + Required CI + Maintainer Approval Verification (`verify_pr_approvals(control, records)`):**
   - Remove `changed_push()`, `lifecycle_subject_at()`, `record_changed_push()`, and comment/registry/24-hour `authenticate_records()`.
   - For each record in `records`:
     - Enforce unique `(approval["pr_number"], record["state"])` (`AUTHENTICATION_REUSED`).
     - Fetch PR `/pulls/{pr_number}` via `control.api.get(...)`: require `state == "closed"`, `merged is True`, `base.ref == "main"`, `head.sha == approval["head_sha"]`, `merge_commit_sha == approval["merge_commit_sha"]` (`PR_NOT_MERGED_OR_MISMATCH`).
     - Fetch CI run `/actions/runs/{ci_run_id}`: require `id == approval["ci_run_id"]`, `head_sha in (approval["head_sha"], approval["merge_commit_sha"])`, `status == "completed"`, `conclusion == "success"` (`CI_CHECK_FAILED_OR_MISMATCH`).
     - Verify maintainer approval & assurance level:
       - Fetch collaborator permission for `approver_github_id` (or `control.maintainers` / `/collaborators/{login}/permission`) requiring human `User` (`performed_via_github_app is None`) with `admin` or `maintain` permission (`APPROVER_NOT_MAINTAINER`).
       - If `record["assurance"]["required"] == "independent"`: require a GitHub PR review on `commit_id == approval["head_sha"]` with `state == "APPROVED"`, `user.id == approval["approver_github_id"]`, `user.type == "User"`, and `user.id != pr["user"]["id"]` (`INDEPENDENT_REVIEW_REQUIRED`).
       - If `record["assurance"]["required"] == "single-maintainer-attested"`: accept either an `APPROVED` review on `head_sha` by `approver_github_id` OR `pr["merged_by"]["id"] == approval["approver_github_id"]` (since GitHub prohibits self-approving one's own PR in a single-maintainer repo while recording explicit maintainer merge attribution).
       - Check `record["assurance"]` matches `control.required` / `control.achieved` and lowest-input monotonicity (`ASSURANCE_MISMATCH`).
5. **Transition & Live Evaluation (`evaluate_transition()`, `live()`, `main()`):**
   - `evaluate_transition(control)` calls `transition_inputs(control)` → `verify_pr_approvals(control, records)` → `profile_check(control.root, records[-1], authenticated=control, proofs=proofs)` → `control.current_head()` → `missing_prerequisites(control.root, control.head, records, build_proof=proofs[0])`.
   - `live(root)` appends `"PR_APPROVAL_VERIFICATION_REQUIRED"` (replacing `"AUTHENTICATED_DEDICATED_CONSUMPTION_REQUIRED"`) and omits legacy `"seal": None` under `RESULT_SCHEMA = "hexalith.eventstore.publication-authority-result.v2"`.

**Rationale:** Eliminates all deleted-registry, JSON issue-comment, 24-hour window, and retired seal-verifier refusals while making AD-26 adoption verification real and fail-closed (`AD26_NOT_ADOPTED`) and preserving every profile-bridge, digest, codec, and technical qualification gate.

---

#### Edit ES-V2: `tools/publication-authority.schema.json`

**OLD:** Closed draft-2020-12 schema for `hexalith.eventstore.publication-authority.v1` requiring `registry`, `issuer.authentication_evidence_sha256`, `approval.{comment_id, body_sha256}`, `invalidation_rules` containing `"registry"`, `composing_inventory.schema` pinned to `v1` only, and `approval_payload` (`hexalith.eventstore.publication-authority-approval.v1`).

**NEW:** Update closed draft-2020-12 schema to `hexalith.eventstore.publication-authority.v2` (`version: 2`):
- Remove `$defs/approval_payload` and `record.properties.registry` / `record.required` entry `"registry"`.
- Remove `issuer.properties.authentication_evidence_sha256`.
- Replace `$defs/approval` with closed PR + CI + maintainer approval object (`repository`, `pr_number`, `head_sha`, `merge_commit_sha`, `ci_run_id`, `ci_conclusion: {const: "success"}`, `approver_github_id`, `approved_at`).
- Update `validity.invalidation_rules` const to `["subject", "source", "workflow", "inputs", "profile", "deployment", "approval", "revocation"]`.
- Allow both `"hexalith.eventstore.production-composing-inventory.v1"` and `"hexalith.eventstore.production-composing-inventory.v2"` in `$defs/composing_inventory.properties.schema.enum` (matching `publication_authority.py:463-464`).
- Preserve `additionalProperties: false` on every `$defs` object and all length/pattern/array bounds.

**Rationale:** Keeps the JSON schema 100% synchronized with `publication_authority.py` v2 and closed against unvalidated fields.

---

#### Edit ES-V3: `docs/architecture/publication-authority-v1.md`

**OLD:** Documents v1 record schema with `owner-role-registry.json`, unedited JSON issue-comment approvals, `claim_digest` hash-cycle avoidance, 24-hour push-based subject window, Story 9.2 read-only transport/sealed-run consumption, and retired verifier list (`AD-26 Architecture/Platform ratification`, `applicable corrective authorization`, `sealed predecessor reruns`).

**NEW:** Update in place (preserving the file path so all links from `prd.md`, `architecture.md`, `../archive-v6/epics.md`, and `CONTROL_FILES` remain valid) to document **Publication Authority v2 (`2026-11-29` PR + CI + Maintainer Approval Alignment)**:
- Document the v2 record schema (`hexalith.eventstore.publication-authority.v2`, `version: 2`) replacing `registry` and JSON issue-comment `approval`/`claim_digest` with GitHub PR + passing qualification CI + maintainer approval (`single-maintainer-attested` merge/review vs `independent` non-author `APPROVED` review once ≥2 human maintainers exist).
- Preserve unchanged the entire **Profile and deployment** section (sole `deploy/dapr/production-profile.yaml`, genuine Contracts v1/v2 bridge, `profile_bridge_build.py` snapshot/seccomp/ptrace input proof, promotion associations, and exact digest domains).
- Update **Fixed authority boundary** to document executable `AD-26` `[ADOPTED]` verification (`AD26_NOT_ADOPTED` while `[ASSUMPTION]`), retained `RELEASE_EVIDENCE_CODEC_UNAVAILABLE`, `PROFILE_BUILD_INPUT_PROOF_UNAVAILABLE`, the 7 retained technical verifiers, composed-host issuer/extension approvals, and `PR_APPROVAL_VERIFICATION_REQUIRED` for offline runs.

**Rationale:** Keeps the normative contract document accurate and bound in `CONTROL_FILES` without breaking cross-document links.

---

#### Edit ES-V4: `tools/tests/test_publication_authority.py` & `tools/tests/check_production_profile_bridge.py`

**OLD:** Synthetic v1 chain helper with `registry`, `comment_id`, `body_sha256`, `authentication_evidence_sha256`; tests for `claim_digest`, `changed_push`, `lifecycle_subject_at`, `record_changed_push`, comment-based `authenticate_records`; mocks `authenticate_records` in `evaluate_transition` and `check_production_profile_bridge.py`.

**NEW:**
1. Update `chain()` in `test_publication_authority.py` and `check_production_profile_bridge.py` to v2 (`version: 2`, `approval` PR+CI object, no `registry`, no `authentication_evidence_sha256`).
2. Replace comment/24-hour/registry tests with positive & negative unit tests for:
   - `ad26_status_codes()`: `[ASSUMPTION]` → `AD26_NOT_ADOPTED`, `[ADOPTED]` → passes, missing/duplicate heading → `AD26_STATUS_INVALID`.
   - `verify_pr_approvals()`: merged PR + passing CI + maintainer (`single-maintainer-attested` and `independent`), unmerged PR, wrong base branch, head/merge SHA mismatch, failed/incomplete CI run, non-maintainer or GitHub-App actor, self-approval rejected under `independent`, approval replay across states, malformed API timestamps (`API_INVALID`, exit 1).
   - `live()` output verification: asserts `AD26_NOT_ADOPTED`, `PR_APPROVAL_VERIFICATION_REQUIRED`, `RELEASE_EVIDENCE_CODEC_UNAVAILABLE`, `PROFILE_BUILD_INPUT_PROOF_UNAVAILABLE`, and all 7 retained technical `FIXED_MISSING` codes are present, and explicitly asserts **`AD26_RATIFICATION_VERIFIER_UNAVAILABLE`**, **`SEALED_PREDECESSOR_VERIFIER_UNAVAILABLE`**, **`CORRECTIVE_AUTHORIZATION_VERIFIER_UNAVAILABLE`**, and **`AUTHENTICATED_DEDICATED_CONSUMPTION_REQUIRED`** are **absent**.
3. Update `evaluate_transition` and `check_production_profile_bridge.py` mocks from `authenticate_records` to `verify_pr_approvals` and include `P.ARCHITECTURE` in authenticated control bindings; keep all genuine Contracts bridge isolation, stopped-compiler mutation, and promotion-association tests 100% intact.

**Rationale:** Proves both removal of retired seal/registry paths and uninterrupted enforcement of AD-26 adoption, PR/CI approval, bridge isolation, and technical qualification gates.

---

### 4.4 EventStore Implementation Specs & Context (Non-Frozen Sections)

#### Edit ES-S1: `_bmad-output/implementation-artifacts/spec-3-21-production-dapr-runtime-pin-and-durable-broker-qualification.md`

- **Hash/Freeze Guard:** Preserve `<frozen-after-approval>` (L14–38) **byte-for-byte untouched**.
- **NEW (Insert dated reconciliation section immediately below `## Approved Kafka-only successor — 2026-11-26` at L60):**
  ```markdown
  ## AD-26 PR Ratification Alignment — 2026-11-29

  Per EventStore AD-26 (`2026-11-29` simplification) and Platform `sprint-change-proposal-2026-11-29-eventstore-ad26-alignment.md`, broker and runtime selection is authorized solely by an adopted EventStore AD-26 ratification PR (updating `AD-26` from `[ASSUMPTION]` to `[ADOPTED]` with passing qualification CI evidence and explicit maintainer approval/merge; peer review via GitHub once ≥2 human maintainers exist). Earlier non-frozen references in this spec to separate authenticated Architecture and Platform deployment AD-26 records or per-role ratification seals are superseded. All technical qualification gates — all 12 Kafka vectors, Dapr `1.19.2` runtime parity, Story 4.16 append/conflict-protection capability verification, and Platform Story 4.17 staging/Kubernetes rehearsal — remain mandatory. Historical locks (`deploy/dapr/qualification/runtime-lock*.json`) and `tools/dapr_broker_qualification.py` remain untouched byte-for-byte; update line 800's non-authorizing refusal wording (`tools/dapr_broker_qualification.py` + `tools/tests/test_dapr_broker_qualification.py:171`) only when authoring the new versioned Kafka-only execution profile lock.
  ```
- **NEW (Update open task L86 & non-frozen AC L97):** Replace `"valid AD-26 records"` / `"valid owner AD-26 records"` with `"an adopted AD-26 ratification PR (with passing qualification CI and explicit maintainer approval/merge)"`.

**Rationale:** Aligns active Story 3.21 implementation guidance without violating `<frozen-after-approval>` or breaking SHA-256 hashes in historical `runtime-lock*.json` files.

---

#### Edit ES-S2: `_bmad-output/initiative-platform/archive-v6/epic-3-context.md` (`L45, L47, L51, L60`)

**OLD (L45, L47, L51, L60):**
- L45 references `role registry`
- L47 references `authenticated Architecture and Platform ratification`
- L51 describes `Guarded transitions consume authenticated dedicated CI runs ... rerunning predecessor validators ... Human owner attestations observe the 24-hour subject-change window`
- L60 lists `9.2 Assurance Control`

**NEW:** Refresh those four lines to reflect PR + passing qualification CI + maintainer approval (independent peer review once ≥2 human maintainers exist), executable `AD-26 [ADOPTED]` verification, and retirement of `owner-role-registry.json`, 24-hour push windows, sealed predecessor reruns, and Story 9.2 Assurance Control, while retaining all technical Story 3.15/3.19/3.20/3.21/5.7/5.13/7.22/Builds codec constraints.

**Rationale:** Prevents future Epic 3 dev/review agents from loading stale retired governance instructions from `epic-3-context.md`.

---

### 4.5 `Hexalith.CiCd` Workflow Alignment

#### Edit CICD-1: EventStore `.github/workflows/publication-authority.yml` (`L28-L29`, owned by `Hexalith.CiCd`)

**OLD (L24-L30):**
```yaml
      - name: Verify structural controls and authority refusals
        run: python3 -B -m unittest discover -s tools/tests -p 'test_publication_authority.py'
      - name: Verify bridge snapshots and fixed execution controls
        run: python3 -B -m unittest discover -s tools/tests -p 'test_profile_bridge_build.py'
      - name: Verify authenticated publication bindings and pre-launch refusals
        run: python3 -B -m unittest discover -s tools/tests -p 'test_phase_4_transition.py' -k publication -k lifecycle_subject
```

**NEW (L24-L28):**
```yaml
      - name: Verify structural controls and authority refusals
        run: python3 -B -m unittest discover -s tools/tests -p 'test_publication_authority.py'
      - name: Verify bridge snapshots and fixed execution controls
        run: python3 -B -m unittest discover -s tools/tests -p 'test_profile_bridge_build.py'
```

**Rationale:** Resolves `BH-1`/`VG-3`/`ECH-11` where invoking deleted `test_phase_4_transition.py` exits `5` (`NO TESTS RAN`) before `check_production_profile_bridge.py` runs in CI.

---

### 4.6 Platform Cross-Repo Pin & Readiness Re-Gate Handoff

#### Action PLAT-1: Platform Planning Artifacts & Sprint Tracker
- **No story/epic/PRD/architecture edits needed in Platform:** Platform's [sprint-change-proposal-2026-11-29.md](../sprint-change-proposal-2026-11-29/sprint-change-proposal-2026-11-29.md) already aligned Stories 4.9, 4.16, 4.17, 4.22, 8.13, 8.19, `ARCHITECTURE-SPINE.md`, `sequencing.md`, `../sprint-change-proposal-2026-11-26-kafka-only/sprint-change-proposal-2026-11-26-kafka-only.md`, `story-4-17-next-candidate-intake.md`, `spec-4-9`, and `epic-4-context.md`.
- All **12 epics and 151 stories** (39 done, 12 in-progress, 100 backlog, 19 action items) remain unchanged.

#### Action PLAT-2: Ordered Submodule Pin Advance, Tuple Locks, and Re-Gate

EventStore AD-26 already adopts Kafka as the MVP durable broker. Production promotion requires passing qualification CI on the exact candidate, including all 12 Kafka vectors, Dapr 1.19.2 parity, Story 4.16 append/conflict proof, and Platform Story 4.17 rehearsal, plus explicit maintainer PR approval and merge. [EventStore AD-26](../../../references/Hexalith.EventStore/_bmad-output/planning-artifacts/architecture.md#ad-26---production-runs-only-on-a-proven-fail-closed-profile-adopted) · [Platform Story 4.9](../archive-v6/epics.md#story-49-ratify-the-hosted-runtime-and-identity-event-contracts)

Once the EventStore alignment PR merges on `main` (and `Hexalith.CiCd` lands `CICD-1`):
1. Advance Platform's `references/Hexalith.EventStore` gitlink to the merged EventStore commit SHA (direct submodule only; never `--recursive` per `AGENTS.md`).
2. Commit the gitlink bump first, then regenerate locks in exact order per Platform `AGENTS.md`:
   - `python3 eng/owner_packages_lock.py` (reads `HEAD`, syncs `Declarations/provenance.json`)
   - `python3 -B eng/prepare_tuple_sources.py binding --source "$(git write-tree)" > eng/current-tuple-source.json`
3. Run `python3 -B references/Hexalith.EventStore/tools/validate-publication-authority.py evaluate --root references/Hexalith.EventStore`. Verify the v2 evaluator recognizes `[ADOPTED]` and returns `FAIL` offline with `PR_APPROVAL_VERIFICATION_REQUIRED` and the applicable missing technical evidence. Expect zero retired seal or registry refusal codes.
4. Record the full hosted `Publication authority fixtures` job result and its exact EventStore SHA. **Passed on 2026-11-29 at 16:34:37 UTC** on `b100b81c756c257dd3b58fe21a465890323d1680`, the EventStore revision pinned on November 29 containing the merged AD-26 alignment PR and the `CICD-1` workflow repair. [EventStore PR #411](https://github.com/Hexalith/Hexalith.EventStore/pull/411) · [Hosted fixture job](https://github.com/Hexalith/Hexalith.EventStore/actions/runs/46280144410/job/141400239815)
5. Re-run Platform's implementation readiness check after the hosted fixture job passes on the exact revision and the ordered pin and lock handoff is verified. Record the re-gate result in `../implementation-readiness/implementation-readiness.md` and refresh `last_updated` in `_bmad-output/initiative-platform/archive-v6/sprint-status.yaml` in place after a pass.

On November 29 the Platform gitlink and tuple binding matched that hosted fixture SHA. The readiness log records the historical **PASS** for `IR-2026-11-29-1` and the tracker refresh for that tuple. [November 29 readiness log](../implementation-readiness/implementation-readiness.md#november-29-re-gate-after-hosted-eventstore-fixture-qualification)

**December 1 current-pin evidence (resolved).** On December 1, Platform initially bound EventStore `d8f53d92d44596fe1648b54817a291f51ccb5826`, for which GitHub Actions returned zero `.github/workflows/publication-authority.yml` runs (`IR-2026-12-01-2`). Closure took the replacement-revision path onto EventStore `main` commit `d118c1f86b53b1bc723fcecb7107335b993f5951` (`v5.8.0-54-gd118c1f86`, aligned on Builds `6.12.2` / `9ebef3185051adc0dc0c0393e9c33998f048d712`). Story 4.17 PR #63 (`f61055a69cdbfa49bd6653d873256c7b22de1bca`, authored `2026-12-01T17:10:16Z`, merged to `main` via `594beee5a7e634a88c82f83f98a0e410c94099a5`) landed both the `references/Hexalith.EventStore` gitlink advance and `eng/current-tuple-source.json` update in one commit; this re-gate independently verified the landed `main` tree `3176ef63c52a990c9bff05051273436315096bb8` after the hosted fixture job passed, confirming byte-identical 24-entry `eng/owner-packages.lock.json` and `src/Hexalith.Platform.Composition/Declarations/provenance.json` (`python3 eng/owner_packages_lock.py --check`), byte-identical `eng/prepare_tuple_sources.py binding` output against committed `eng/current-tuple-source.json`, and `eng/test_current_tuple_source.py` (17/17 PASS). On that exact EventStore `main` head SHA `d118c1f86b53b1bc723fcecb7107335b993f5951`, hosted workflow run `46698401056` completed with `conclusion: success`: the `Publication authority fixtures` job (`142824745664`) completed at `2026-12-01T17:19:04Z` with `conclusion: success` across all fixture steps (structural controls and authority refusals, bridge snapshots and fixed execution controls, pinned Builds root build configuration, genuine owner profile tests with package references, owner profile digest domains and external coverage, and verified SDK-only snapshots / genuine bridge isolation), alongside the non-promoting live evaluation job (`142824746274`, completed `2026-12-01T17:06:03Z`, `conclusion: success`). Candidate-specific qualification CI, profile publication and approval, staging admission and production promotion follow their existing gates. [Hosted workflow run](https://github.com/Hexalith/Hexalith.EventStore/actions/runs/46698401056) · [Hosted fixture job](https://github.com/Hexalith/Hexalith.EventStore/actions/runs/46698401056/job/142824745664) · [Current tuple](../../../eng/current-tuple-source.json) · [Exact pinned workflow](https://github.com/Hexalith/Hexalith.EventStore/blob/d118c1f86b53b1bc723fcecb7107335b993f5951/.github/workflows/publication-authority.yml) · [December 1 re-gate](../implementation-readiness/implementation-readiness.md#december-1-re-gate-after-exact-pin-hosted-eventstore-fixture-qualification)

---

## 5. Implementation Handoff

### Scope Classification
**Moderate** — Spans cross-repository planning alignment (EventStore Epics/Architecture/Context/Spec), non-trivial Python validator/schema/test refactoring in EventStore (`publication_authority.py` v2), a targeted workflow cleanup in `Hexalith.CiCd`, and an ordered submodule pin + tuple-lock refresh + readiness re-gate in Platform.

### Handoff Recipients & Responsibilities
1. **EventStore Developer Agent (working in `/home/administrator/projects/hexalith/eventstore`, NOT inside Platform's `references/` submodule):**
   - Apply edits `ES-E1`–`ES-E3`, `ES-A1`–`ES-A2`, `ES-V1`–`ES-V4`, and `ES-S1`–`ES-S2` on top of EventStore `main` (`21c245379` or latest).
   - Keep `.github/workflows/`, `deploy/dapr/qualification/runtime-lock*.json`, `tools/dapr_broker_qualification.py`, and `<frozen-after-approval>` blocks untouched.
   - Verify with EventStore's required checks (unit tests, bridge isolation check, `validate-publication-authority.py evaluate`, Release build, `scripts/check-committed-files.sh`, commitlint) and merge via PR + passing CI + maintainer approval.
2. **`Hexalith.CiCd` Maintainer:**
   - Apply `CICD-1` removing the deleted `test_phase_4_transition.py` step from EventStore's `.github/workflows/publication-authority.yml` so `Publication authority fixtures` runs end-to-end through `check_production_profile_bridge.py`.
3. **Platform Developer / Product Owner Agent (working in `/home/administrator/projects/hexalith/platform`):**
   - Follow [PLAT-2](#action-plat-2-ordered-submodule-pin-advance-tuple-locks-and-re-gate) for the ordered gitlink and lock handoff. Run `eng/verify-platform-pins.py` and the `tests/catalog-builder/` verifiers. Record the re-gate result when the exact hosted fixture result is available, and refresh the tracker timestamp after a pass.

### Success Criteria
- EventStore `../archive-v6/epics.md` (Stories 3.19, 3.20, 3.21), `architecture.md` (L375, L379, L585, L590, L598), `epic-3-context.md`, and non-frozen `spec-3-21` consistently mandate EventStore's AD-26 PR + passing qualification CI + maintainer approval path with zero remaining references to Story 9.2 Assurance Control, `owner-role-registry.json`, JSON issue-comment approvals, or 24-hour push windows.
- `python3 -B tools/tests/test_publication_authority.py`, `tools/tests/test_profile_bridge_build.py`, `tools/tests/check_production_profile_bridge.py`, `tools/tests/test_dapr_broker_qualification.py`, and `scripts/check-committed-files.sh` all pass in EventStore.
- `python3 -B tools/validate-publication-authority.py evaluate --root <eventstore-root>` recognizes the adopted target and exits `1` offline with `PR_APPROVAL_VERIFICATION_REQUIRED`, `RELEASE_EVIDENCE_CODEC_UNAVAILABLE`, `PROFILE_BUILD_INPUT_PROOF_UNAVAILABLE`, and all seven applicable technical refusals. Expect zero retired seal or registry refusal codes.
- EventStore `.github/workflows/publication-authority.yml` passes end to end on the exact merged revision after `CICD-1`. The hosted result is required to close the readiness re-gate.
- Platform pins the merged EventStore SHA with valid tuple locks, records the readiness result in `../implementation-readiness/implementation-readiness.md` after the hosted fixture job passes, and preserves all 12 epics and 151 stories in `sprint-status.yaml`.

---

## 6. Approval & Handoff Log

- **Approved By:** Administrator (`2026-11-29`)
- **Scope Classification:** `Moderate` (cross-repository Product Owner / Developer / CI-CD Maintainer coordination)
- **Routed To:**
  1. **EventStore Developer Agent** (`/home/administrator/projects/hexalith/eventstore`) — execute `ES-E1`–`ES-E3`, `ES-A1`–`ES-A2`, `ES-V1`–`ES-V4`, `ES-S1`–`ES-S2`
  2. **`Hexalith.CiCd` Maintainer** — execute `CICD-1` (`.github/workflows/publication-authority.yml` L28–29)
  3. **Platform Product Owner / Developer Agent** (`/home/administrator/projects/hexalith/platform`) — follow [PLAT-2](#action-plat-2-ordered-submodule-pin-advance-tuple-locks-and-re-gate) for the ordered tuple handoff and fixture-gated readiness check.
- **`sprint-status.yaml` Disposition:** No structural epic/story changes required (`12` epics / `151` stories unchanged: `39` done, `12` in progress, `100` backlog, `19` action items).

