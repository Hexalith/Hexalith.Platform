---
type: "sprint-change-proposal"
created: "2026-11-29"
title: 'Sprint Change Proposal: Reconcile AD-26 Approval Path, Break Hosted Qualification Cycle, and Specify G2 Memories Adapter Conformance'
date: '2026-11-29'
project: 'platform'
trigger_gate: '_bmad-output/initiative-platform/implementation-readiness/implementation-readiness.md (November 29, 2026 readiness gate: IR-2026-11-29-1, IR-2026-11-29-2, IR-2026-11-29-3)'
status: 'approved'
approved_date: '2026-11-29'
review_mode: 'Batch'
scope_classification: 'Moderate'
---

# Sprint Change Proposal — Hosted Release Handoff & G2 Conformance Reconciliation (2026-11-29)

**Date:** 2026-11-29 · **Mode:** Batch · **Scope:** Moderate · **Approach:** Option 1 — Direct Adjustment within existing epics and stories (12 epics / 151 stories preserved)

---

## 1. Issue Summary

The [November 29, 2026 implementation readiness gate](../implementation-readiness/implementation-readiness.md#november-29-2026-readiness-gate) reviewed Platform revision `76e63499` and its pinned EventStore revision `0eaa531ad` and returned **FAIL** with two High conflicts blocking the hosted release handoff and one Medium gap blocking G2 readiness:

| Finding ID | Severity | Core Problem | Supporting Evidence |
| --- | --- | --- | --- |
| **IR-2026-11-29-1** | High | **AD-26 approval paths conflict.** Platform's Kafka-only handoff and broker intake still require separate authenticated Architecture and Platform deployment decisions (and reference the retired custom seal/registry/24-hour cooldown preparation package). Pinned EventStore AD-26 (`2026-11-29` simplification) retires custom ratification seals, `owner-role-registry.json`, JSON issue-comment approvals, line-range digests, and 24-hour main-push windows, replacing AD-26 ratification with a GitHub PR updating `AD-26` from `[ASSUMPTION]` to `[ADOPTED]` carrying passing qualification CI evidence and explicit maintainer approval/merge (peer review via GitHub once ≥2 human maintainers exist). | [Platform Kafka handoff](../sprint-change-proposal-2026-11-26-kafka-only/sprint-change-proposal-2026-11-26-kafka-only.md#approved-changes) · [Broker intake](../../../docs/implementation/story-4-17-next-candidate-intake.md#kafka-only-successor--2026-11-26) · [EventStore AD-26](../../../references/Hexalith.EventStore/_bmad-output/planning-artifacts/architecture.md#ad-26---production-runs-only-on-a-proven-fail-closed-profile-assumption) · [EventStore 2026-11-29 proposal](../../../references/Hexalith.EventStore/_bmad-output/planning-artifacts/sprint-change-proposal-2026-11-29.md) |
| **IR-2026-11-29-2** | High | **Hosted runtime qualification has a circular dependency.** Story 4.9's `ProductionProfileV2` inventory cannot be ratified until Story 4.16 (staging Dapr envelope) and Story 4.17 (broker qualification) pass. Story 4.17's broker selection needs staging evidence from Story 4.16 (and intake text also cites Story 4.9's inventory). Story 4.16 explicitly consumes "the Dapr inventory from Story 4.9". No pre-ratification candidate inputs or suppliers are formally bound for 4.16 and 4.17, nor is exact constituent-digest convergence enforced at Story 4.9 and Story 4.22. | [Story 4.9 handoff](../archive-v6/spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md#implementation-notes) · [Story 4.16](../archive-v6/epics.md#story-416-apply-the-staging-dapr-trust-domain-and-runtime-policy) · [Story 4.17](../archive-v6/epics.md#story-417-select-and-qualify-the-durable-production-broker) · [Broker intake](../../../docs/implementation/story-4-17-next-candidate-intake.md#kafka-only-successor--2026-11-26) · [Story 4.5 lock](../../../eng/helm-qualification/dapr-1.19.2.json) |
| **IR-2026-11-29-3** | Medium | **G2 lacks an explicit acceptance check for Memories adapter conformance.** The External Prerequisites Register points to a nonexistent "Epic 8 adapter-conformance story". Story 8.13 owns `AR-60 (Memories conformance)` and Story 8.19 references it for G2, but Story 8.13's AC only checks migration of transitional direct Redis coordination to Dapr and specifies neither how to prove containment of the three named AD-9 adapter boundaries (`memories-falkordb-graph`, `memories-redis-search-vector`, `memories-set-nx-preflight-dedup`) nor what concrete evidence G2 requires. | [External Prerequisites Register](../archive-v6/epics.md#external-prerequisites-register) · [Story 8.13](../archive-v6/epics.md#story-813-preserve-memories-erasure-continuity-through-recovery) · [Story 8.19](../archive-v6/epics.md#story-819-open-production-to-users-g2) · [G2 sequencing](../spec-platform/sequencing.md#g2--users-admitted-ingress-open) · [AD-9](../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#ad-9--dapr-runtime-boundary-with-named-capability-exceptions-adopted-amended) · [Memories manifest](../../../references/Hexalith.Memories/module/hexalith.module-manifest.v2.json) |

**Issue Category:** Cross-repository governance alignment (`IR-2026-11-29-1`), specification/dependency deadlock (`IR-2026-11-29-2`), and acceptance-criteria/traceability gap (`IR-2026-11-29-3`).

---

## 2. Impact Analysis

### Epic Impact

- **Epic 4 (Publish retained releases and run the isolated staging environment — `in-progress`):**
  - Directly affected stories: **Story 4.9** (`backlog`), **Story 4.16** (`backlog`), **Story 4.17** (`in-progress`), and **Story 4.22** (`backlog`). **Story 4.5** (`done`) is unchanged and serves as the named supplier of the pre-ratification Dapr candidate lock (`eng/helm-qualification/dapr-1.19.2.json`, record `a8a65dec...`).
  - No epic resequencing or story renumbering is needed. Breaking the 4.9 ↔ 4.16 ↔ 4.17 cycle turns Epic 4's runtime qualification track into an acyclic DAG converging in Story 4.9 before Story 4.22.
- **Epic 8 (Recover production from disaster and open it to users (G2) — `backlog`):**
  - Directly affected stories: **Story 8.13** (`backlog`) and **Story 8.19** (`backlog`).
  - Keeping Memories AD-9 adapter-boundary conformance inside Story 8.13 (which already covers `AR-60 (Memories conformance)`) avoids adding a 152nd story while supplying explicit G2 acceptance criteria, prerequisites, and retained evidence requirements.
- **Remaining Epics (Epics 1–3, 5–7, 9–12):**
  - **Epics 5, 6, 9, 10:** Downstream consumers of Story 4.9's ratified `ProductionProfileV2` inventory and Story 4.22's staging release remain unchanged in scope and benefit from exact constituent-digest binding and the simplified AD-26 ratification path.
  - **Epics 1–3, 7, 11, 12:** Unaffected.

### Artifact Conflicts & Hash-Integrity Constraints

- **PRD (`prd.md`, `addendum.md`):** No conflicts (`[N/A]` for edits). MVP goals, FR-1–FR-12, NFR-1–NFR-3, and G1–G3 boundaries remain 100% intact. `addendum.md` already specifies the named Memories AD-9 adapter exceptions and G2 conformance boundary.
- **Architecture (`ARCHITECTURE-SPINE.md`):** Two rows in `Owned work` require targeted alignment:
  - `Shared runtime and profile evidence` (L568): record the acyclic candidate-to-ratification sequence and reconciled EventStore AD-26 PR+CI+maintainer ratification path.
  - `G2 / Memories conformance and continuity` (L587): align adapter-boundary conformance with Story 8.13's exact-release declaration, automated boundary-containment, and hosted binding checks.
- **Platform Spec (`_bmad-output/initiative-platform/spec-platform/sequencing.md`):** Two sections require targeted alignment:
  - `Owned work by gate` → `First staging deployment` (L114): clarify candidate inputs for 4.16 and 4.17 before 4.9 ratifies the inventory consumed by 4.22.
  - `G2 — Users admitted, ingress open` (L55): tie Memories adapter-boundary conformance explicitly to Story 8.13's release-bound G2 evidence.
- **Epics (`../archive-v6/epics.md`) & Sprint Tracker (`sprint-status.yaml`):** Update External Prerequisites Register (L678, L688), Epic 4 & Epic 8 notes, Stories 4.9, 4.16, 4.17, 4.22, 8.13, and 8.19; refresh evidence comments in `sprint-status.yaml` without altering any of the 12 epic IDs, 151 story keys, or statuses.
- **Planning & Implementation Handoff Docs:** Update `../sprint-change-proposal-2026-11-26-kafka-only/sprint-change-proposal-2026-11-26-kafka-only.md`, `docs/implementation/story-4-17-next-candidate-intake.md`, non-frozen sections of `spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md`, and `epic-4-context.md`.
- **UI/UX:** No conflicts (`N/A` — Platform exposes no product UI for these paths).
- **Hash-Locked Historical Records (MUST REMAIN UNTOUCHED byte-for-byte):**
  - `docs/contracts/ad26-preparation/*` — bound by SHA-256 in `docs/contracts/ad26-preparation/design-approval.json` and `approved-review-index.json`. Preserved intact as historical records of the earlier 24-vector / custom-seal preparation package.
  - `docs/contracts/hosted-profile-binding-v2.md` and `docs/contracts/hosted-profile-v2-adoption.json` — bound by SHA-256 `00bc3998...`. Preserved intact; this proposal supersedes only the retired custom-ratification wording via `sprint-change-proposal-2026-11-29.md` (mirroring how `../sprint-change-proposal-2026-11-27/sprint-change-proposal-2026-11-27.md` superseded its delivery-order notes without mutating the adopted file).
  - `<frozen-after-approval>` block (lines 14–45) of `spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md` — bound by `adoptedFrozenIntentSha256` in `hosted-profile-v2-adoption.json`. Preserved intact; reconciliation is recorded in a dated handoff section below `</frozen-after-approval>`.

### Technical & Operational Impact

- **Zero weakening of technical safety gates:** All 12 Kafka vectors (including attributable Produce error 89 pressure rejection and stale-publisher rotation attribution), Story 4.5 chart/CRD/image qualification, Story 4.16 staging mTLS/deny-by-default/WorkflowAccessPolicy/restart envelope, NFR7 class (c) append protection and authorized-erasure semantics, restore posture, canonical `ProductionProfileV2` (`deploy/dapr/production-profile.yaml`) validation (`ProductionProfileV2Codec` / `ProductionProfileV2Validator` / `tools/validate-publication-authority.py`), immutable OCI digests, and exact-release G2 Memories conformance remain mandatory.
- **No parallel profile schema introduced:** Pre-ratification candidate locks (`eng/helm-qualification/dapr-1.19.2.json` and EventStore 3.21's versioned Kafka-only execution profile) are non-authorizing execution inputs. `ProductionProfileV2` remains the sole canonical hosted profile schema.
- **Acyclic Qualification DAG:**

```mermaid
flowchart TD
    Builds["Builds Catalog & SDK Pins"] --> S45["Story 4.5 (done): Dapr Candidate Lock\neng/helm-qualification/dapr-1.19.2.json"]
    ES321["EventStore 3.21: Versioned Kafka-Only Lock\n& Independent Verifier"] --> S417A["Story 4.17 Phase A: Disposable Hosted\n12-Vector Kafka Qualification"]
    S45 -->|"Exact Dapr chart, CRDs, images,\nembedded components, Helm 4.2.0"| S416["Story 4.16: Staging Dapr Envelope\n(+ Stories 4.14–4.15 foundation)"]
    S45 -->|"Runtime & components-contrib parity"| S417A
    P417Cfg["Platform 4.17: Bounded Candidate Config\n& Frozen Dispatch Revision"] --> S417A
    S417A -->|"Verified 12/12 Kafka packet"| S417B["Story 4.17 Phase B: Staging Broker\nQualification (+ Subscription Renderer)"]
    S416 -->|"Observed staging Dapr envelope\n(bound to 4.5 lock SHA-256)"| S417B
    S45 --> S49["Story 4.9: Ratified ProductionProfileV2\n& Canonical deploy/dapr/production-profile.yaml"]
    S416 --> S49
    S417B --> S49
    Other["Stories 4.14, 4.15, 4.18, 4.19 slice,\n4.26/4.28 & EventStore AD-26 PR\n(passing CI + maintainer approval/merge)"] --> S49
    S49 -->|"Exact infrastructureDigest &\nstaging resolvedDigest (zero drift)"| S422["Story 4.22: Deploy Reference Release\nto Staging"]
```

---

## 3. Recommended Approach

**Selected Path:** **Option 1 — Direct Adjustment** within existing epics and stories.

| Option | Viability | Effort | Risk | Rationale |
| --- | --- | --- | --- | --- |
| **Option 1: Direct Adjustment** (Reconcile AD-26 approval path, define acyclic pre-ratification candidate inputs & convergence rule for 4.16/4.17/4.9/4.22, and add explicit AD-9 adapter-boundary conformance ACs & evidence to Story 8.13 / 8.19) | **Viable (Selected)** | Low (~2–3 hours planning edits) | Low | Resolves all three Nov 29 readiness gate findings in one coherent pass, preserves all 12 epics / 151 stories and hash-locked records, removes the circular dependency without introducing a parallel profile schema, and keeps 100% of technical quality gates intact. |
| **Option 2: Potential Rollback** | Not viable | High | High | Rolling back EventStore's `2026-11-29` governance simplification or Story 4.5's Dapr 1.19.2 qualification would reintroduce deadlocked 24-hour custom seals or discard valid qualification evidence. |
| **Option 3: PRD MVP Review** | Not viable | N/A | N/A | No MVP requirement or user capability needs reduction; all three findings are governance, sequencing, and acceptance-evidence clarifications. |

**Checklist Completion Summary:**
- Section 1 (Trigger & Context): `1.1` `[x]`, `1.2` `[x]`, `1.3` `[x]`
- Section 2 (Epic Impact): `2.1` `[x]`, `2.2` `[x]`, `2.3` `[x]`, `2.4` `[x]`, `2.5` `[x]`
- Section 3 (Artifact Conflict & Impact): `3.1` `[N/A]` (no PRD conflict), `3.2` `[x]`, `3.3` `[N/A]` (no Platform UI), `3.4` `[x]`
- Section 4 (Path Forward): `4.1` Viable (Selected), `4.2` Not viable, `4.3` Not viable, `4.4` `[x]`

---

## 4. Detailed Change Proposals (Batch)

### 4.1 Epics & Stories (`_bmad-output/initiative-platform/archive-v6/epics.md`)

#### Edit E-1: External Prerequisites Register (lines 678 & 688)

**OLD (line 678):**
```markdown
| Profile template and per-release binding split (EventStore AD-26) | EventStore with Platform | Epic 4 | First staging deployment |
```

**NEW (line 678):**
```markdown
| Profile template, per-release binding split, and AD-26 ratification PR (passing qualification CI + maintainer approval/merge; canonical `deploy/dapr/production-profile.yaml` publication via PR/release review) | EventStore with Platform | Epic 4 (Stories 4.9, 4.17) | First staging deployment (Story 4.22) |
```

**OLD (line 688):**
```markdown
| Qualify the Memories AD-9 adapter boundary and migrate remaining direct Redis coordination to Dapr | Memories with EventStore | Epic 8 adapter-conformance story; G2 opening | G2 |
```

**NEW (line 688):**
```markdown
| Qualify the Memories AD-9 adapter boundary and migrate remaining direct Redis coordination to Dapr | Memories with EventStore | Story 8.13 (Memories erasure continuity and AD-9 conformance); Story 8.19 (G2 opening) | G2 |
```

**Rationale:** Reconciles the AD-26 prerequisite with pinned EventStore AD-26 (`IR-2026-11-29-1`) and resolves the broken register pointer (`IR-2026-11-29-3`) by naming Story 8.13 and Story 8.19 explicitly.

---

#### Edit E-2: Epic 4 Notes & Epic 8 Prerequisites Summary (lines 790–795 & line 837)

**OLD (Epic 4 Notes, lines 790–795):**
```markdown
- **Notes:**
  - The dated exporter probe selected the maintained chart. Story 4.5 qualifies its rendering, tier ownership and isolated lifecycle. Story 4.12 proves the published package OCI digest and attestation. Story 4.13 restores that same digest from the off-site replica.
  - The record encoding, the recovery hook contract and the check-suite contract precede the first publication, because the release record binds their versions.
  - The identity-event capture-lag bound is decided before the staging realm implements bounded event export.
  - The reference composition's critical-flow, E2E and smoke suites have explicit Platform-accountable ownership in this epic and block staging-gate validation.
  - The staging in-place data restore needs a deployed release, so it is proven on the first staging deployment, which holds only synthetic data, before Epic 5 accepts any candidate evidence. Module hook implementations are not needed here.
```

**NEW (Epic 4 Notes, adding explicit pre-ratification candidate flow bullet):**
```markdown
- **Notes:**
  - The dated exporter probe selected the maintained chart. Story 4.5 qualifies its rendering, tier ownership and isolated lifecycle. Story 4.12 proves the published package OCI digest and attestation. Story 4.13 restores that same digest from the off-site replica.
  - Hosted runtime qualification is acyclic: Story 4.16 consumes Story 4.5's versioned Dapr candidate lock, the Builds catalog and Stories 4.14–4.15; Story 4.17 consumes EventStore 3.21's versioned Kafka-only lock, Platform's bounded candidate configuration, Builds readback, Story 4.5 runtime parity and (for staging broker proof) Story 4.16's envelope evidence. Story 4.9 reconciles those passing qualification results and EventStore's AD-26 ratification PR into the ratified `ProductionProfileV2` inventory before Story 4.22 deploys the reference release.
  - The record encoding, the recovery hook contract and the check-suite contract precede the first publication, because the release record binds their versions.
  - The identity-event capture-lag bound is decided before the staging realm implements bounded event export.
  - The reference composition's critical-flow, E2E and smoke suites have explicit Platform-accountable ownership in this epic and block staging-gate validation.
  - The staging in-place data restore needs a deployed release, so it is proven on the first staging deployment, which holds only synthetic data, before Epic 5 accepts any candidate evidence. Module hook implementations are not needed here.
```

**OLD (Epic 8 Prerequisites, line 837):**
```markdown
- **Prerequisites:** the Memories tombstone mirror, lineage, tenant-key and fence foundations precede their first key-restore consumer. Erasure continuity and the AD-9 adapter-boundary migration are separate G2 qualifications. Module recovery-hook implementations and Administrator-confirmed recovery inventories also precede the drill.
```

**NEW (Epic 8 Prerequisites, line 837):**
```markdown
- **Prerequisites:** the Memories tombstone mirror, lineage, tenant-key and fence foundations precede their first key-restore consumer. Story 8.13 owns both erasure continuity and the separate G2 Memories AD-9 adapter-boundary conformance and transitional Redis-to-Dapr migration checks. Module recovery-hook implementations and Administrator-confirmed recovery inventories also precede the drill.
```

**Rationale:** Makes both the Epic 4 acyclic qualification flow (`IR-2026-11-29-2`) and Epic 8's ownership of Memories AD-9 adapter conformance (`IR-2026-11-29-3`) explicit at epic level.

---

#### Edit E-3: Story 4.9 — Ratify the hosted runtime and identity-event contracts (`epics.md#L2346-2356`)

**OLD:**
```markdown
**Repo:** Hexalith.Platform, with EventStore · **Covers:** AR-11, AR-29, AR-31, AR-56 (shared runtime and profile), AR-62 · **Prerequisites:** the EventStore profile template and per-release binding split (EventStore AD-26)

**Acceptance Criteria:**

**Given** the EventStore-ratified profile template
**When** the profile inventory is created
**Then** it pins the environment-layer and shared-infrastructure providers and topology, including the Dapr control plane with sidecar drop-all-capabilities, and separately pins the deploy toolchain (including the exact Helm version)
**And** the Dapr entry records the exact version and digest of the chart, the CRD bytes, the injector, control-plane and sidecar images, the embedded component revision and the configuration submitted for qualification. Bind the Story 4.5 result to these same identities.
**And** the owner v2 codec supplies the invariant infrastructure digest and the exact environment-specific resolved digest. Verify the adopted owner source identities or explicitly accept and qualify a replacement. Record both, the independent composing-inventory coverage and the qualified management/workload pairing
**And** the exact Helm pin is shared by every executor, supported upstream and qualified against each target Kubernetes version. Link the separate toolchain qualification to Story 4.5's chart evidence. [Helm version support](https://helm.sh/docs/topics/version_skew/)
```

**NEW:**
```markdown
**Repo:** Hexalith.Platform, with EventStore · **Covers:** AR-11, AR-29, AR-31, AR-56 (shared runtime and profile), AR-62 · **Prerequisites:** the EventStore profile template and per-release binding split, passing candidate qualification inputs from Stories 4.5, 4.16 and 4.17, staging infrastructure/pairing inputs (Stories 4.14, 4.15, 4.18, 4.19 export measurement slice, 4.26/4.28), and EventStore AD-26 ratification via GitHub PR with passing qualification CI and explicit maintainer approval/merge

**Acceptance Criteria:**

**Given** the adopted EventStore `ProductionProfileV2` format, EventStore's AD-26 ratification PR (updating `AD-26` from `[ASSUMPTION]` to `[ADOPTED]` with passing qualification CI and explicit maintainer approval/merge; custom ratification seals, `owner-role-registry.json` comments, line-range digests and 24-hour push windows retired), and passing candidate qualification outputs from Stories 4.5, 4.16 and 4.17
**When** the hosted profile inventory is ratified and canonical `deploy/dapr/production-profile.yaml` is published through EventStore Story 3.19 via PR/release review
**Then** it pins the environment-layer and shared-infrastructure providers and topology, including the Dapr control plane with sidecar drop-all-capabilities and the selected qualified broker, and separately pins the deploy toolchain (including the exact Helm version)
**And** the Dapr and broker entries match by exact version, revision and digest the candidate lock qualified in Story 4.5 (`eng/helm-qualification/dapr-<ver>.json` and chart record), the live runtime identities observed in Story 4.16's staging envelope, and the runtime/broker identities verified in Story 4.17's Kafka-only technical pass and staging broker proof; any drift invalidates affected evidence and blocks ratification until requalified
**And** the owner v2 codec supplies the invariant infrastructure digest and the exact environment-specific resolved digest. Verify the adopted owner source identities or explicitly accept and qualify a replacement. Record both, the independent composing-inventory coverage and the qualified management/workload pairing
**And** the exact Helm pin is shared by every executor, supported upstream and qualified against each target Kubernetes version. Link the separate toolchain qualification to Story 4.5's chart evidence. [Helm version support](https://helm.sh/docs/topics/version_skew/)
```

**Rationale:** Reconciles Story 4.9 with EventStore's simplified AD-26 PR+CI+maintainer approval path while preserving canonical `production-profile.yaml` publication/validation (`IR-2026-11-29-1`), and formally establishes Story 4.9 as the convergence point that reconciles exact constituent digests from Stories 4.5, 4.16, and 4.17 before Story 4.22 (`IR-2026-11-29-2`).

---

#### Edit E-4: Story 4.16 — Apply the staging Dapr trust domain and runtime policy (`epics.md#L2573-2576`)

**OLD:**
```markdown
**Given** the Dapr inventory from Story 4.9
**When** the staging envelope is qualified
**Then** the evidence binds that inventory and the observed runtime identities to mTLS caller identity, deny-by-default invocation, component scope, the scoped WorkflowAccessPolicy, readiness, restricted sidecar privileges and both restart cases below
```

**NEW:**
```markdown
**Given** the pre-ratification Dapr candidate inputs supplied before Story 4.9 ratifies the hosted inventory — specifically Platform Story 4.5's versioned Dapr candidate lock (`eng/helm-qualification/dapr-<ver>.json`, currently `dapr-1.19.2.json`) and chart qualification record (`qualification.json` + canonical CRDs and submitted values), the released Builds catalog CLI/SDK pins (`eng/builds-tuple.json`), and the staging namespaces, Pod Security, NetworkPolicy and OpenBao foundation from Stories 4.14–4.15
**When** the staging envelope is qualified
**Then** the evidence binds that candidate lock SHA-256, the Story 4.5 qualification record SHA-256, the observed live cluster Dapr chart, CRD, injector/control-plane/sidecar image and embedded-component digests, and any explicitly recorded staging-specific configuration deltas (such as staging trust domain and persistent Scheduler storage) to mTLS caller identity, deny-by-default invocation, component scope, the scoped WorkflowAccessPolicy, readiness, restricted sidecar privileges and both restart cases below
**And** these exact observed runtime identities feed Story 4.17's staging broker proof and Story 4.9's ratified inventory; consuming the candidate lock grants no Story 4.9 ratification authority, and any identity drift before Story 4.9 ratification or Story 4.22 requires requalification
```

**Rationale:** Breaks the circular dependency (`IR-2026-11-29-2`) by naming the exact immutable candidate inputs and suppliers Story 4.16 consumes before Story 4.9 ratifies `ProductionProfileV2`, while enforcing exact identity binding into 4.17, 4.9, and 4.22.

---

#### Edit E-5: Story 4.17 — Select and qualify the durable production broker (`epics.md#L2591-2608`)

**OLD:**
```markdown
**Given** the broker candidates
**When** one is selected
**Then** it is not Redis pub/sub (excluded by EventStore AD-26), and the choice is recorded in the profile inventory

**Given** the selected broker in staging
**When** qualified
**Then** at-least-once unordered delivery, message identity, deduplication, dead-letter capture, delivery retention and backlog recovery are each demonstrated

**Given** a declared topic
**When** composed in a hosted environment
**Then** Platform renders its Subscription with the bound component and dead-letter policy

**Given** a Kafka-only successor is proposed on the supported Dapr tuple
**When** it enters qualification intake
**Then** EventStore Story 3.21 owns its versioned runtime lock, the source provenance of claimed broker fixes, and the independent verifier. Platform owns the candidate configuration and authorization request.
**And** intake checks the outstanding Kafka pressure and rotation predicates against the supported inputs before an attempt is allocated. An authorized successor must run and pass all 12 Kafka vectors through the independent verifier. RabbitMQ is deferred until separately qualified.
**And** broker selection requires the staging proof above and EventStore AD-26 acceptance. [Approved Dapr adoption](sprint-change-proposal-2026-11-23.md) · [Approved Kafka-only scope](sprint-change-proposal-2026-11-26-kafka-only.md)
```

**NEW:**
```markdown
**Given** the broker candidates
**When** one is selected
**Then** it is not Redis pub/sub (excluded by EventStore AD-26), and the final selection is recorded in Story 4.9's ratified `ProductionProfileV2` inventory and EventStore's AD-26 ratification PR

**Given** a Kafka-only successor is proposed on the supported Dapr tuple before Story 4.9 ratifies the hosted inventory (Phase A — disposable hosted 12-vector qualification)
**When** it enters qualification intake
**Then** it consumes exact pre-ratification candidate inputs from named suppliers:
- **EventStore Story 3.21:** the versioned Kafka-only execution profile and runtime lock (`deploy/dapr/qualification/<kafka-profile>.json`), source provenance for claimed Kafka pressure/rotation remedies, and the independent verifier;
- **Platform Story 4.17:** the hash-bound candidate configuration JSON, frozen dispatch revision/gitlink, and one-attempt execution authorization;
- **Hexalith.Builds (adopted in EventStore and Platform):** reconciled Builds tool/catalog and .NET SDK package readback;
- **Platform Story 4.5:** exact Dapr runtime and embedded `components-contrib` parity with `eng/helm-qualification/dapr-<ver>.json`
**And** intake verifies the outstanding Kafka pressure and rotation predicates against those supported inputs before an attempt is allocated, and an authorized successor must run and pass all 12 Kafka vectors through the independent verifier. RabbitMQ is deferred under DW-28 until separately qualified.

**Given** a verified Phase A 12/12 Kafka technical pass, Story 4.16's staging Dapr envelope evidence (bound to the same Story 4.5 Dapr candidate lock), Stories 4.14–4.15's staging foundation, and Platform Composition's declaration-derived Subscription renderer (Phase B — staging broker qualification)
**When** the Kafka candidate is qualified in staging before Story 4.9 ratifies the inventory
**Then** at-least-once unordered delivery, message identity, deduplication, dead-letter capture, delivery retention and backlog recovery are each demonstrated on those exact bound runtime and broker identities
**And** for every declared topic composed in a hosted environment, Platform renders its Subscription with the bound component and dead-letter policy

**Given** passing Phase A and Phase B qualification results
**When** broker selection and production eligibility are evaluated
**Then** final broker selection requires: (1) the verified 12/12 Kafka technical pass and matching staging proof bound to the exact Story 4.5 / 4.16 Dapr identities, (2) EventStore AD-26 ratification via a GitHub PR updating `AD-26` from `[ASSUMPTION]` to `[ADOPTED]` with passing qualification CI evidence and explicit maintainer approval/merge (custom ratification seals retired), and (3) convergence into Story 4.9's ratified `ProductionProfileV2` inventory and EventStore Story 3.19's canonical `deploy/dapr/production-profile.yaml` via PR/release review before Story 4.22. Until all three complete, broker selection remains `null` and production eligibility remains `FAIL`. [Approved Dapr adoption](sprint-change-proposal-2026-11-23.md) · [Approved Kafka-only scope](sprint-change-proposal-2026-11-26-kafka-only.md) · [2026-11-29 reconciliation](sprint-change-proposal-2026-11-29.md)
```

**Rationale:** Specifies the exact pre-ratification candidate inputs and suppliers for both Phase A and Phase B of Story 4.17 (`IR-2026-11-29-2`), and reconciles broker-selection/AD-26 closure with pinned EventStore AD-26 (`IR-2026-11-29-1`).

---

#### Edit E-6: Story 4.22 — Deploy the reference release to staging (`epics.md#L2797-2807`)

**OLD:**
```markdown
**Acceptance Criteria:**

**Given** a published release
**When** a staging deployment is requested
**Then** an environment-layer attempt first applies, forward-only, the objects rendered from the union of the baseline's and the candidate's release records
**And** a release attempt then takes the lock and a new epoch and runs `helm upgrade` on the retained package by digest, never with `aspire publish` or `aspire deploy`
```

**NEW:**
```markdown
**Acceptance Criteria:**

**Given** a published release and Story 4.9's ratified `ProductionProfileV2` inventory (binding its exact `infrastructureDigest`, staging `resolvedDigest`, and the matching Dapr and broker constituent digests qualified in Stories 4.5, 4.16 and 4.17)
**When** a staging deployment is requested
**Then** admission verifies the deployment binds Story 4.9's ratified inventory rather than an unratified candidate lock and refuses any drift from the qualified Dapr or broker constituent digests
**And** an environment-layer attempt first applies, forward-only, the objects rendered from the union of the baseline's and the candidate's release records
**And** a release attempt then takes the lock and a new epoch and runs `helm upgrade` on the retained package by digest, never with `aspire publish` or `aspire deploy`
```

**Rationale:** Closes the end of the `IR-2026-11-29-2` chain by binding Story 4.22 strictly to Story 4.9's ratified inventory and rejecting drifted or unratified candidate inputs.

---

#### Edit E-7: Story 8.13 — Preserve Memories erasure continuity through recovery (`epics.md#L4549-4579`)

**OLD:**
```markdown
**Repo:** Hexalith.Platform, with Memories and EventStore · **Covers:** FR-9, AR-40 (Memories erasure continuity), AR-60 (Memories conformance) · **Prerequisites:** the Memories tombstone mirror and lineage protocol, tenant-key store, per-tenant principals, operator artifact and tombstone-mirror fence hook
...
**Given** the remaining direct Redis coordination in Memories
**When** G2 is evaluated
**Then** it has migrated to Dapr, as the AD-9 transition requires
```

**NEW:**
```markdown
**Repo:** Hexalith.Platform, with Memories and EventStore · **Covers:** FR-9, AR-40 (Memories erasure continuity), AR-60 (Memories conformance) · **Prerequisites:** the Memories tombstone mirror and lineage protocol, tenant-key store, per-tenant principals, operator artifact and tombstone-mirror fence hook; qualification of the named Memories AD-9 adapter boundary and migration of remaining direct Redis coordination to Dapr (Memories with EventStore)
...
**Given** Memories' named AD-9 adapter exceptions (`memories-falkordb-graph`, `memories-redis-search-vector`, `memories-set-nx-preflight-dedup`) and its remaining transitional direct Redis coordination (`memories-redis-coordination`)
**When** G2 conformance is evaluated on the exact release candidate
**Then** a retained, release-bound Memories G2 conformance record (binding exact Memories source revision and package digests, Platform release ID, and verification run references) proves all four checks:
1. **Declaration and exception audit:** the enrolled `hexalith.module-manifest.v2.json` declares only the three spine-adopted permanent AD-9 exceptions (`transitional: false`) or an exception carrying recorded Administrator acceptance in `ARCHITECTURE-SPINE.md` AD-9, and removes the transitional `memories-redis-coordination` entry;
2. **Automated adapter-boundary containment proof:** Memories-owned automated architecture/dependency tests run against the exact candidate revision/packages prove that direct provider SDK references (`StackExchange.Redis`, FalkorDB client), native provider queries, and direct connection details exist strictly inside the three named adapter boundaries, with zero direct provider SDK usage or fallback in non-adapter application, domain, handler, or coordination code, and no custom or pluggable Dapr component wrapping a named exception;
3. **Transitional Redis-to-Dapr migration:** all remaining direct Redis coordination has migrated to Dapr through declared logical roles with passing integration verification;
4. **Hosted secret and component binding parity:** the rendered hosted composition and `deploy/dapr/openbao-secret-contract.yaml` bind direct Redis/FalkorDB connection credentials solely to the declared surfaces hosting the three named adapters, while every other Memories state, messaging, workflow, and secret operation routes through bound Dapr components
**And** missing, stale, or mismatched conformance evidence refuses G2 opening in Story 8.19
```

**Rationale:** Directly resolves `IR-2026-11-29-3` by placing the explicit AD-9 adapter-boundary check, exact verification mechanics, and release-bound G2 evidence contract inside Story 8.13 (which already owns `AR-60 (Memories conformance)`).

---

#### Edit E-8: Story 8.19 — Open production to users (G2) (`epics.md#L4748`)

**OLD:**
```markdown
- Memories conformance, including the migration of its remaining direct Redis coordination to Dapr (Story 8.13);
```

**NEW:**
```markdown
- Memories conformance (Story 8.13): the release-bound G2 conformance record proving both containment of the named AD-9 adapter boundaries (declaration audit, automated dependency/boundary-containment proof, no custom Dapr wrapper, hosted secret/component binding parity) and completed migration of transitional direct Redis coordination to Dapr;
```

**Rationale:** Ensures the G2 gate checklist in Story 8.19 enforces the exact Story 8.13 adapter-boundary conformance evidence (`IR-2026-11-29-3`).

---

### 4.2 Architecture & Platform Spec

#### Edit A-1: Architecture Spine (`_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md`, lines 568 & 587)

**OLD (line 568):**
```markdown
| First staging deployment | Shared runtime and profile evidence | EventStore and Platform with consumers | Ratify the owner v2 profile and exact supported Helm pin at the target Kubernetes versions; create the catalog and secret-contract instances; select and qualify the durable production broker (Redis pub/sub excluded per EventStore AD-26) with delivery retention, dead-letter and backlog recovery; confirm EventStore's actor-exposure assumption; qualify component layouts, upgrades, the Dapr skew rule and Dapr activation with one policy-only and one HTTPEndpoint-only update. |
```

**NEW (line 568):**
```markdown
| First staging deployment | Shared runtime and profile evidence | EventStore and Platform with consumers | Qualify pre-ratification candidate inputs acyclically — Story 4.5's Dapr candidate lock (`eng/helm-qualification/dapr-<ver>.json`) feeds Story 4.16's staging Dapr envelope (with Stories 4.14–4.15 and Builds pins), while EventStore 3.21's versioned Kafka-only lock, Platform's candidate configuration, Builds readback and Story 4.5 runtime parity feed Story 4.17's 12-vector qualification and (with Story 4.16) staging broker proof (Redis pub/sub excluded per EventStore AD-26) with delivery retention, dead-letter and backlog recovery. Reconcile exact constituent digests and EventStore's AD-26 ratification PR (passing qualification CI + explicit maintainer approval/merge; custom ratification seals retired) in Story 4.9 to ratify the owner v2 profile (`deploy/dapr/production-profile.yaml` via PR/release review), exact supported Helm pin at target Kubernetes versions, catalog and secret-contract instances before Story 4.22; confirm EventStore's actor-exposure assumption; qualify component layouts, upgrades, the Dapr skew rule and Dapr activation with one policy-only and one HTTPEndpoint-only update. |
```

**OLD (line 587):**
```markdown
| G2 | Memories conformance and continuity | Memories, EventStore, Platform | Tombstone and key continuity, tenant-key store, per-tenant principals and operator artifact, fence hook for the tombstone mirror, the adapter boundary, and migration of other Redis coordination to Dapr; repeat whenever recovery mechanisms change. |
```

**NEW (line 587):**
```markdown
| G2 | Memories conformance and continuity | Memories, EventStore, Platform | Tombstone and key continuity, tenant-key store, per-tenant principals and operator artifact, fence hook for the tombstone mirror, and Story 8.13's release-bound G2 conformance record proving the named AD-9 adapter boundaries (declaration audit, automated dependency/boundary-containment tests, no custom Dapr wrapper, hosted secret/component binding parity) and completed migration of other Redis coordination to Dapr; repeat whenever recovery mechanisms change. |
```

**Rationale:** Keeps the authoritative spine `Owned work` table aligned with all three findings. No diagram updates are required (`AD-9` diagram already shows `Apps --> Adapters["Named AD-9 adapters"]`).

---

#### Edit S-1: Platform Sequencing Spec (`_bmad-output/initiative-platform/spec-platform/sequencing.md`, lines 55 & 114)

**OLD (line 55):**
```markdown
  - *Memories conformance and continuity:* tombstone and key continuity, tenant-key store, per-tenant principals and operator artifact, the tombstone-mirror fence hook, the adapter boundary, and migration of other Memories Redis coordination to Dapr (transitional until G2 under AD-9).
```

**NEW (line 55):**
```markdown
  - *Memories conformance and continuity:* tombstone and key continuity, tenant-key store, per-tenant principals and operator artifact, the tombstone-mirror fence hook, and Story 8.13's release-bound G2 conformance record proving the named AD-9 adapter boundaries (declaration audit, automated boundary-containment tests, no custom Dapr wrapper, hosted secret/component binding parity) and migration of other Memories Redis coordination to Dapr (transitional until G2 under AD-9).
```

**OLD (line 114):**
```markdown
| First staging deployment | Shared runtime and profile evidence (profile ratification; durable broker, Redis pub/sub excluded). Before the Story 4.22 reference release, use the Story 4.9 Dapr inventory that passed the Story 4.5 chart checks, Story 4.16 staging envelope checks and Story 4.17 broker qualification for the same runtime candidate. | EventStore and Platform with consumers | CAP-6–CAP-8, CAP-10 |
```

**NEW (line 114):**
```markdown
| First staging deployment | Shared runtime and profile evidence (EventStore AD-26 PR ratification + canonical profile publication; durable broker, Redis pub/sub excluded). Stories 4.16 and 4.17 qualify pre-ratification candidate inputs supplied by Story 4.5 (`eng/helm-qualification/dapr-<ver>.json`), Builds, Stories 4.14–4.15, EventStore 3.21 (Kafka-only lock) and Platform 4.17 (candidate config). Story 4.9 reconciles those exact passing constituent digests and EventStore's AD-26 ratification PR into the ratified `ProductionProfileV2` inventory consumed by Story 4.22 with zero drift. | EventStore and Platform with consumers | CAP-6–CAP-8, CAP-10 |
```

**Rationale:** Eliminates the circular wording in `sequencing.md` and binds G2 directly to Story 8.13's conformance evidence.

---

### 4.3 Handoff, Intake, Context & Tracker Artifacts

#### Edit H-1: Platform Kafka-Only Sprint Change Proposal (`_bmad-output/initiative-platform/sprint-change-proposal-2026-11-26-kafka-only/sprint-change-proposal-2026-11-26-kafka-only.md`, line 27 & footer)

**OLD (line 27):**
```markdown
| Future AD-26 evidence package | The retained, hash-bound preparation package describes the earlier 24-vector plan | Use a Kafka-only technical pass, the existing staging and recovery evidence and the authenticated Architecture and Platform deployment decisions on the exact subject. Retain the earlier package as a record of its original scope. |
```

**NEW (line 27):**
```markdown
| Future AD-26 evidence package | The retained, hash-bound preparation package describes the earlier 24-vector plan | Use a Kafka-only technical pass, the existing staging, append-protection and recovery evidence, and EventStore's simplified AD-26 ratification PR (updating `AD-26` from `[ASSUMPTION]` to `[ADOPTED]` with passing qualification CI and explicit maintainer approval/merge; custom ratification seals retired per [2026-11-29 reconciliation](sprint-change-proposal-2026-11-29.md)), followed by canonical `deploy/dapr/production-profile.yaml` publication/validation via PR/release review. Retain the earlier hash-bound preparation package as a historical record of its original scope. |
```

**NEW (appended reconciliation note after line 59):**
```markdown
## AD-26 approval reconciliation — 2026-11-29

Pinned EventStore revision `0eaa531ad` retired custom AD-26 ratification seals, `owner-role-registry.json`, JSON issue-comment approvals, line-range digests and 24-hour main-push windows in favor of a GitHub PR with passing qualification CI and explicit maintainer approval/merge (peer review once ≥2 human maintainers exist). All technical qualification gates (12 Kafka vectors, staging envelope, append protection, restore posture) and canonical `deploy/dapr/production-profile.yaml` publication/validation remain binding. See [sprint-change-proposal-2026-11-29.md](sprint-change-proposal-2026-11-29.md).
```

**Rationale:** Reconciles the exact document cited in `IR-2026-11-29-1` while keeping historical Candidate-02 dispositions untouched.

---

#### Edit H-2: Broker Candidate Intake (`docs/implementation/story-4-17-next-candidate-intake.md`, lines 1057–1061)

**OLD (lines 1057–1061):**
```markdown
| Broker selection and production | A Kafka technical pass, matching staging and recovery evidence and the authenticated AD-26 decisions on the exact subject. The owner approved qualification scope, and selection remains null and production eligibility FAIL. |

The existing AD-26 preparation package is a hash-bound record of the earlier
24-vector plan. The eventual ratification package must bind the new Kafka-only
evidence and the existing AD-26 subject and authority requirements. [Retained AD-26 review index](../contracts/ad26-preparation/review-index.json)
```

**NEW (lines 1057–1061 + candidate-input table):**
```markdown
| Broker selection and production | Phase A verified 12/12 Kafka technical pass, Phase B matching staging broker proof (consuming Story 4.16's staging Dapr envelope bound to Story 4.5's Dapr candidate lock), matching recovery/append-protection evidence, EventStore's AD-26 ratification PR (updating `AD-26` from `[ASSUMPTION]` to `[ADOPTED]` with passing qualification CI and explicit maintainer approval/merge; custom ratification seals retired), and convergence into Story 4.9's ratified `ProductionProfileV2` inventory and canonical `deploy/dapr/production-profile.yaml` via PR/release review before Story 4.22. Selection remains null and production eligibility FAIL. |

### Pre-ratification candidate inputs and AD-26 reconciliation — 2026-11-29

Before Story 4.9 ratifies `ProductionProfileV2`, Story 4.17 consumes immutable, non-authorizing candidate inputs (breaking the former 4.9 ↔ 4.16 ↔ 4.17 cycle):

| Phase | Exact candidate inputs | Supplier |
| --- | --- | --- |
| Phase A (disposable 12-vector Kafka run) | Versioned Kafka-only execution profile & runtime lock (`deploy/dapr/qualification/<kafka-profile>.json`), Kafka fix provenance, independent verifier; hash-bound candidate configuration JSON & frozen dispatch revision; reconciled Builds CLI/SDK readback; Dapr runtime/embedded-component parity with `eng/helm-qualification/dapr-1.19.2.json` | EventStore 3.21; Platform 4.17; Hexalith.Builds; Platform 4.5 |
| Phase B (staging broker qualification) | Verified Phase A 12/12 Kafka packet; Story 4.16 staging Dapr envelope evidence (bound to Story 4.5's candidate lock); Stories 4.14–4.15 staging foundation; declaration-derived Subscription renderer | Platform 4.17 + EventStore 3.21; Platform 4.16; Platform 4.14–4.15; Platform Composition |

Story 4.9 reconciles these exact observed Dapr and Kafka constituent digests into `ProductionProfileV2` before Story 4.22 deploys; any drift invalidates affected evidence. Earlier dated sections above mentioning separate authenticated AD-26 role decisions or Story 4.9's inventory as a pre-selection input are superseded by [sprint-change-proposal-2026-11-29.md](../../_bmad-output/planning-artifacts/sprint-change-proposal-2026-11-29.md). The existing `docs/contracts/ad26-preparation/` files remain preserved byte-for-byte as a historical record of the superseded 24-vector / custom-seal design package. [Retained AD-26 review index](../contracts/ad26-preparation/review-index.json)
```

**Rationale:** Reconciles the exact intake section cited by both `IR-2026-11-29-1` and `IR-2026-11-29-2` while preserving all historical dated records and hash-locked preparation files.

---

#### Edit H-3: Story 4.9 Spec (`_bmad-output/initiative-platform/archive-v6/spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md`, non-frozen sections only)

**Preservation constraint:** Lines 14–45 (`<frozen-after-approval>`) MUST NOT be modified so `adoptedFrozenIntentSha256` in `docs/contracts/hosted-profile-v2-adoption.json` stays valid.

**OLD (Task line 69):**
```markdown
- [ ] `references/Hexalith.EventStore/deploy/dapr/production-profile.yaml` — publish complete resolved bytes through the owner flow only after qualification and authenticated ratification; no partial substitute.
```

**NEW (Task line 69):**
```markdown
- [ ] `references/Hexalith.EventStore/deploy/dapr/production-profile.yaml` — publish complete resolved bytes through the EventStore 3.19 PR/release flow only after passing Stories 4.5, 4.16 and 4.17 qualification (with exact constituent-digest equality) and EventStore's AD-26 ratification PR (passing qualification CI + maintainer approval/merge); no partial substitute.
```

**NEW (section added after `## November 27 architecture handoff`, lines 78–80):**
```markdown
## November 29 readiness reconciliation

The [November 29 sprint change proposal](../planning-artifacts/sprint-change-proposal-2026-11-29.md) supersedes the retired custom AD-26 ratification-seal wording in this spec's historical notes and in `docs/contracts/hosted-profile-binding-v2.md` / `docs/contracts/ad26-preparation/` (whose bytes remain preserved intact as hash-bound historical records, along with this spec's frozen intent block):

- **AD-26 ratification path:** Follows pinned EventStore AD-26 — a GitHub PR updating `AD-26` from `[ASSUMPTION]` to `[ADOPTED]` carrying passing qualification CI evidence and explicit maintainer approval/merge (peer review once ≥2 human maintainers exist), followed by canonical `deploy/dapr/production-profile.yaml` publication/validation via PR/release review. Custom ratification seals, `owner-role-registry.json` comments, line-range digests and 24-hour push windows are retired. All technical qualification gates remain binding.
- **Acyclic qualification sequence:** Stories 4.16 and 4.17 consume explicit pre-ratification candidate inputs (Story 4.5's Dapr candidate lock `eng/helm-qualification/dapr-1.19.2.json`, Builds pins, Stories 4.14–4.15, EventStore 3.21's Kafka-only lock and Platform 4.17's candidate configuration) before this story ratifies `ProductionProfileV2`. This story reconciles exact constituent-digest equality across Stories 4.5, 4.16 and 4.17 before Story 4.22 deploys.
```

**OLD (Verification line 121):**
```markdown
- Next, establish actual qualified inventory, hosted catalog and secret-contract inputs, renewal ownership, measured capture-lag policy and authenticated owner publication against the adopted v2 format. Full 4.9 acceptance remains outstanding; this parent is not ready for full implementation.
```

**NEW (Verification line 121):**
```markdown
- Next, establish actual qualified inventory (reconciling exact constituent digests from Stories 4.5, 4.16 and 4.17), hosted catalog and secret-contract inputs, renewal ownership, measured capture-lag policy, EventStore's AD-26 ratification PR (passing qualification CI + maintainer approval/merge) and owner PR/release publication of `deploy/dapr/production-profile.yaml` against the adopted v2 format. Full 4.9 acceptance remains outstanding; this parent is not ready for full implementation.
```

**Rationale:** Resolves `IR-2026-11-29-1` and `IR-2026-11-29-2` in Story 4.9's active handoff document without breaking `hosted-profile-v2-adoption.json`'s frozen-intent hash.

---

#### Edit H-4: Epic 4 Context (`_bmad-output/initiative-platform/archive-v6/epic-4-context.md`, lines 60 & 76) & Sprint Tracker (`_bmad-output/initiative-platform/archive-v6/sprint-status.yaml`)

- **`epic-4-context.md` (line 60 & line 76):** Update the Runtime bullet and Cross-Story Dependencies so they state the acyclic pre-ratification candidate flow (`4.5 lock -> 4.16 & 4.17 -> 4.9 ratified ProductionProfileV2 -> 4.22`) and the reconciled EventStore AD-26 PR+CI+maintainer approval path.
- **`sprint-status.yaml`:** Preserve all 12 epic IDs, 151 story keys, and current statuses (`39 done`, `12 in-progress`, `100 backlog`); add concise dated reconciliation comments on `4-9`, `4-16`, `4-17`, and `8-13` pointing to `sprint-change-proposal-2026-11-29.md`, and update `last_updated` after applying the approved edits.

---

## 5. Implementation Handoff

- **Change Scope Classification:** **Moderate** — reconciles cross-repository governance alignment, Epic 4 hosted qualification sequencing, and Epic 8 G2 acceptance criteria across planning/handoff artifacts without altering MVP scope, epic structure, or story counts (12 epics / 151 stories preserved).
- **Handoff Recipients & Responsibilities:**
  1. **Product Owner / Architect (`Administrator` + Planning Update):** Review and approve this Sprint Change Proposal; apply Edits `E-1`–`E-8`, `A-1`, `S-1`, and `H-1`–`H-4`; verify that hash-locked historical files (`docs/contracts/ad26-preparation/*`, `docs/contracts/hosted-profile-binding-v2.md`, `docs/contracts/hosted-profile-v2-adoption.json`, and `spec-4-9` `<frozen-after-approval>`) remain byte-identical; re-run `bmad-sprint-planning` readiness re-gate to confirm PASS.
  2. **Platform Hosted Maintainer & EventStore 3.21 / 3.19 Owner (Epic 4 delivery):** Execute Story 4.16 against Story 4.5's Dapr candidate lock (`eng/helm-qualification/dapr-1.19.2.json`) + Builds + Stories 4.14–4.15; execute Story 4.17 Phase A (Kafka-only 12-vector qualification on EventStore 3.21's versioned lock + Platform candidate config + Story 4.5 runtime parity) and Phase B (staging broker proof consuming 4.16); converge exact constituent digests and EventStore's AD-26 ratification PR into Story 4.9's ratified `ProductionProfileV2` / `deploy/dapr/production-profile.yaml` before Story 4.22.
  3. **Memories & Platform Maintainers (Epic 8 / G2 delivery):** Deliver Memories' automated AD-9 adapter-boundary containment test suite, remove `memories-redis-coordination` from `hexalith.module-manifest.v2.json` after completing Redis-to-Dapr migration, verify hosted secret/component binding parity, and produce Story 8.13's release-bound G2 conformance record consumed by Story 8.19.
- **Success Criteria:**
  - All three November 29 readiness gate findings (`IR-2026-11-29-1`, `IR-2026-11-29-2`, `IR-2026-11-29-3`) are resolved across `../archive-v6/epics.md`, `ARCHITECTURE-SPINE.md`, `sequencing.md`, `../sprint-change-proposal-2026-11-26-kafka-only/sprint-change-proposal-2026-11-26-kafka-only.md`, `story-4-17-next-candidate-intake.md`, `spec-4-9-...md`, `epic-4-context.md`, and `sprint-status.yaml`.
  - All hash-locked historical artifacts (`ad26-preparation/*`, `hosted-profile-binding-v2.md`, `hosted-profile-v2-adoption.json`, `spec-4-9` frozen intent block) remain unmodified.
  - No circular dependency remains between Stories 4.5, 4.9, 4.16, 4.17, and 4.22, and every pre-ratification candidate input names its exact artifact and supplier.
  - Story 8.13 and Story 8.19 explicitly define the exact G2 Memories AD-9 adapter-boundary checks and required release-bound evidence.
  - `sprint-status.yaml` validates cleanly against all 12 epics and 151 stories.

---

## Workflow Execution Log

- **2026-11-29 — Approval & Application:** Owner approved this Sprint Change Proposal in **Batch** mode and directed immediate application of all proposed planning edits (`E-1`–`E-8`, `A-1`, `S-1`, `H-1`–`H-4`).
- **Artifacts updated:**
  - `_bmad-output/initiative-platform/archive-v6/epics.md` (External Prerequisites Register L678 & L688, Epic 4 notes, Epic 8 prerequisites, Stories 4.9, 4.16, 4.17, 4.22, 8.13, 8.19)
  - `_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md` (`Owned work` rows for Shared runtime/profile evidence and G2 Memories conformance)
  - `_bmad-output/initiative-platform/spec-platform/sequencing.md` (G2 Memories conformance row and First staging deployment row)
  - `_bmad-output/initiative-platform/sprint-change-proposal-2026-11-26-kafka-only/sprint-change-proposal-2026-11-26-kafka-only.md` (AD-26 approval path reconciliation)
  - `docs/implementation/story-4-17-next-candidate-intake.md` (AD-26 reconciliation and Phase A / Phase B pre-ratification candidate inputs & suppliers)
  - `_bmad-output/initiative-platform/archive-v6/spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md` (non-frozen handoff section, task, and verification line)
  - `_bmad-output/initiative-platform/archive-v6/epic-4-context.md` (Runtime and Cross-Story Dependencies)
  - `_bmad-output/initiative-platform/archive-v6/sprint-status.yaml` (reconciliation comments on `4-9`, `4-16`, `4-17`, `8-13` and `last_updated` refresh; all 12 epics / 151 story keys and statuses preserved)
- **Verification passed:**
  - `sprint-status.yaml` YAML validation: **12 epics, 151 stories** (`39 done`, `12 in-progress`, `100 backlog`).
  - Hash-locked historical artifacts preserved byte-for-byte: `docs/contracts/hosted-profile-binding-v2.md` (`00bc3998...`), `spec-4-9` `<frozen-after-approval>` block (`23aac5a3...`), and all 7 files bound by `docs/contracts/ad26-preparation/design-approval.json`.
  - `git diff --check`: clean.
- **Checklist completion:** Sections 1–6 complete (`3.1` and `3.3` N/A — no PRD MVP conflict or Platform UI change).
- **Next step:** Run `/bmad-sprint-planning` (implementation readiness re-gate) to verify `IR-2026-11-29-1` through `IR-2026-11-29-3` clear to **PASS**.
