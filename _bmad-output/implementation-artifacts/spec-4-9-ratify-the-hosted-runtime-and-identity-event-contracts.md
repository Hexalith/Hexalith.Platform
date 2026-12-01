---
title: '4.9 Ratify the hosted runtime and identity-event contracts'
type: 'feature'
created: '2026-11-16'
status: 'draft'
route: 'dispatch'
review_loop_iteration: 0
story_key: '4-9-ratify-the-hosted-runtime-and-identity-event-contracts'
context:
  - '{project-root}/docs/contracts/ad26-preparation/README.md'
  - '{project-root}/docs/contracts/shared-infrastructure-currency-policy-v1.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Story 9.2 needs Story 4.9's actual ratified hosted inventory. The approved AD-26 draft design supplies neither that inventory nor its qualification and authority.

**Approach:** Establish the jointly owned template/binding implementation, then populate and qualify the inventory, hosted catalog, secret contract, renewal ownership and capture-lag decision. Retain the approved draft bytes. This readiness plan does not approve a replacement schema or technical target.

**Decisions (2026-11-16, user: “apply recommended”):** Prepare a focused EventStore 3.19 profile-schema/validator construction spec; consume an adopted owner implementation if identified before coding. Prepare a measured capture-lag proposal without assigning a numeric bound. Keep the existing 9.2 history intact. These select preparation work, not an infrastructure target, final encoding or production authority. Schema construction does not wait for the capture-lag decision or issue-step qualification.

**Subsequent mapping decision (2026-11-16, user: “apply recommended”):** Check the completed v1 against a standalone provider, bundled constituent and management/workload pair. Adopt only if clean; prepare focused owner v2 if a concrete gap is found. The node-level containerd mapping fails because v1 requires inapplicable namespace/configuration facts. Withhold v1 adoption and prepare the focused v2 construction spec; actual inventory and final contract adoption still follow owner implementation and review.

**Format adoption (2026-11-16, user: “adopt v2”):** Adopt `docs/contracts/hosted-profile-binding-v2.md` as the owner-based construction format for Platform 4.9, using EventStore v2 schema, canonical encoding, codec/validator and digest domains at reviewed source `57459e03bfe4cdbcbf0ecc1435c7aeb49d60812e`. `docs/contracts/hosted-profile-v2-adoption.json` binds the exact reviewed proposal and source identities. This resolves final construction-format selection only; actual technical selections, qualified inventory, authenticated AD-26 ratification, production authority and parent-story acceptance remain outstanding. Earlier pending-adoption statements are historical.

## Boundaries & Constraints

**Always:** Keep Platform's infrastructure digest (template plus provider/topology and deploy-tool pins) distinct from EventStore's complete resolved-profile digest. Publish accepted resolved bytes only at EventStore's `deploy/dapr/production-profile.yaml`. Retain actual component scopes, immutable identities, supported/qualified sets, renewal/currency owners, authoritative upstream sources and management/workload pairing. Credentials are references only. Reuse the owning catalog generator and codecs.

Schema/validator construction may precede issue-step qualification. Acceptance still requires qualified runtime/broker, mandatory append/erasure protection, restore posture and authenticated owner records under existing issuance/assurance rules. Draft approval and content hashes do not provide them.

**Never:** Invent pins, topology, qualification, numeric capture-lag policy or authentication. Modify the approved package, install infrastructure, issue authority, change release writers, implement the rejected standalone currency checker or mark 4.9/9.2 complete from fixtures.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- |
| Complete | Qualified inputs and adopted contracts | Exact inventory and linked acceptance evidence | Validate all required coverage |
| Draft only | Null target, empty inventory or unissued records | Preparation remains unaccepted | Name missing inputs |
| Wrong identity | Mixed digest domains, missing constituent or different pairing | Refuse acceptance | Identify affected input |
| Missing authority | No owner codec, role proof or issuance prerequisite | No publication authority | Preserve refusal |

</frozen-after-approval>

## Code Map

- `docs/contracts/ad26-preparation/design-approval.json` — binds 7 approved draft files (`approved-review-index.json` + 6 drafts; 7/7 match current bytes); excludes technical selection and ratification. Do not modify any bound byte.
- `docs/contracts/ad26-preparation/release-binding-contract.draft.md` — approved preparation draft with unset selections; the adopted structural format is recorded separately in `docs/contracts/hosted-profile-binding-v2.md`.
- `_bmad-output/planning-artifacts/epics.md` (L2341–L2381) — Story 4.9 owns inventory, catalog, secrets, renewal owners, capture lag and exact-subject staging acceptance for 4.22; 6.14 gates production promotion and 8.17 integrates the evaluator afterward.
- November 29 reviewed EventStore baseline `b100b81c756c257dd3b58fe21a465890323d1680` (`v5.7.1-13-gb100b81c7`) — AD-26 `[ADOPTED]` (Kafka MVP, PR+CI+maintainer approval, custom seals retired). The hosted `Publication authority fixtures` job passed on this exact revision on 2026-11-29, covering the v2 publication authority implementation. [Hosted fixture job](https://github.com/Hexalith/Hexalith.EventStore/actions/runs/46280144410/job/141400239815)
- December 1 EventStore pin `d118c1f86b53b1bc723fcecb7107335b993f5951` (`v5.8.0-54-gd118c1f86`, replacing `d8f53d92d44596fe1648b54817a291f51ccb5826` which had zero hosted workflow runs) — `deploy/dapr/production-profile.yaml` remains absent. Hosted `.github/workflows/publication-authority.yml` run `46698401056` / `Publication authority fixtures` job `142824745664` completed on `2026-12-01T17:19:04Z` with `conclusion: success` on exact `main` head SHA `d118c1f86b53b1bc723fcecb7107335b993f5951`, passing all structural, bridge-snapshot, pinned-Builds, genuine Contracts v2 / digest-domain, and genuine bridge-isolation steps. Carry forward the source-compatibility check at the actual profile publication commit and record a replacement identity where required. [Hosted fixture job](https://github.com/Hexalith/Hexalith.EventStore/actions/runs/46698401056/job/142824745664) · [Current tuple](../../eng/current-tuple-source.json) · [PLAT-2 handoff](../planning-artifacts/sprint-change-proposal-2026-11-29-eventstore-ad26-alignment.md#action-plat-2-ordered-submodule-pin-advance-tuple-locks-and-re-gate)
- `references/Hexalith.EventStore/src/Hexalith.EventStore.Contracts/Deployment/ProductionProfileV2.cs` (L19–L34), `ProductionProfileV2Codec.cs`, `ProductionProfileV2Validator.cs` — owner v2 schema/codec/validator; all 15 root sections and inventory lists required non-empty with no partial/candidate mode; consume directly and never fork.
- `docs/contracts/hosted-profile-binding-v2.md`, `docs/contracts/hosted-profile-v2-adoption.json`, `_bmad-output/implementation-artifacts/evidence/9-2/profile-v2-implementation-20261116.json` — adopted v2 format binding `57459e03` / `107e50e3` (56 files): both the November 29 comparison with EventStore `b100b81c7` and the December 1 comparison with EventStore `d118c1f86` (`v5.8.0-54-gd118c1f86`) found the exact same 48/56 matches (38/38 `ProductionProfile*.cs` + `production-profile-v2.md` byte-identical) and 8/56 drifted (`tools/production-profile.cs` deleted; `publication_authority.py`, `publication-authority-v1.md`, `publication-authority.yml`, `check_production_profile_bridge.py`, `test_publication_authority.py`, `ProductionProfileTests.cs`, `ProductionProfileV2Tests.cs` changed); `hosted-profile-binding-v2.md:37-38` requires a recorded compatibility check and explicit replacement identity at actual profile publication.
- `docs/contracts/hosted-profile-binding-v1.md`, `docs/implementation/hosted-profile-v1-mapping-assessment.md` — historical unadopted v1 assessment (node-scope gap); do not adopt or revive.
- `eng/helm-qualification/dapr-1.19.2.json`, `eng/helm-qualification/toolchain.json`, `_bmad-output/implementation-artifacts/evidence/4-5/dapr-1.19.2-approved-graph-20261123T101709Z/qualification.json` — current qualified Dapr `1.19.2` candidate lock, Gateway API CRD `1.5.1`, and Helm `4.2.0` (qualified on `kindest/node:v1.35.0` only; separate qualification against exact target K8s `1.36.5` still open).
- `src/Hexalith.Platform.Composition/PlatformRoutingCatalog.cs`, `src/Hexalith.Platform.CatalogBuilder/Program.cs` (L110–L158), `references/Hexalith.EventStore/src/Hexalith.EventStore.Client/Routing/DevelopmentIdempotencyBindings.cs` (L6–L34) — declaration-driven generator still hardcoded to `"Development"` / `development-v1` (`deferred-work.md:2688-2691`).
- `references/Hexalith.Builds/schemas/hexalith.module-manifest.v2.json` (L693–L728), `references/*/module/hexalith.module-manifest.v2.json`, `eng/staging-secrets/MISSING-INPUTS.md` (L165–L166) — manifest secret schema lacks AD-24 metadata, 4 modules omit `DAPR_API_TOKEN`, 5 modules still declare symmetric JWT keys (`deferred-work.md:2673-2686`), and renewal owners remain unassigned.
- `docs/contracts/shared-infrastructure-currency-policy-v1.md` (L248, L263, L280), `docs/implementation/identity-event-capture-lag-measurement-proposal.md` — delegate per-component currency owners to Story 4.9 and define capture-lag measurement without any implemented exporter/sink/checkpoint or approved bound.

## Tasks & Acceptance

**Execution, ordered by dependency:**
- [x] `references/Hexalith.EventStore/_bmad-output/implementation-artifacts/spec-3-19-production-profile-validation.md` — prepare the focused owner construction spec, preserving all publication/qualification gates.
- [x] `docs/implementation/identity-event-capture-lag-measurement-proposal.md` — prepare timing, measurement cases and decision path without fabricating observations or a bound.
- [x] `references/Hexalith.EventStore/_bmad-output/implementation-artifacts/spec-3-19-production-profile-v2-infrastructure-scope.md` — complete the approved focused owner scope revision at `57459e03bfe4cdbcbf0ecc1435c7aeb49d60812e`.
- [x] `docs/contracts/hosted-profile-binding-v2.md`, `docs/contracts/hosted-profile-v2-adoption.json` — record the user-adopted owner v2 schema/encoding/validator identities and digest domains after implementation and review. V1 remains unadopted; this completes format selection only.
- [ ] `deploy/dapr/hosted-profile-inventory.json` — proposed Platform inventory path; populate actual qualified providers/topology, management/workload pairing, support sources, deploy tools and owners once available.
- [ ] `deploy/dapr/eventstore-routing-catalog.json` — generate the hosted catalog through Story 3.3 with actual environment bindings; preserve retention entries.
- [ ] `deploy/dapr/openbao-secret-contract.yaml` — enumerate value-free environment/static/dynamic namespaces and sole writers from owning declarations.
- [ ] `docs/contracts/identity-event-capture-lag-v1.md` — record the finite policy decision after measurements, including breach notification to Administrator/deputy.
- [ ] `references/Hexalith.EventStore/deploy/dapr/production-profile.yaml` — publish and validate the complete canonical profile through the EventStore 3.19 maintainer PR/release flow under the adopted AD-26 target. Bind the exact subject, passing qualification CI and matching constituent digests from 4.5, 4.16 and 4.17. Supply the owner-verified infrastructure digest and separately resolved staging digest to 4.22.
- [ ] `_bmad-output/implementation-artifacts/evidence/4-9/` — retain owner-validator refusal/acceptance cases and actual qualified-input/authority references; resume 9.2 only against accepted inputs.

**Acceptance Criteria:**
- Given the ratified template and qualified actual inputs, when 4.9 is accepted, then provider/topology/tool pins, complete management inventory and both distinct profile identities are recorded and validated.
- Given the hosted composition, when catalog/secrets are generated, then the owner generator supplies the catalog and the value-free secret contract identifies environment, namespaces and sole writers.
- Given time-bound inputs and identity events, when the inventory is ratified, then every renewal owner and the finite capture-lag decision are recorded.
- Given missing qualification or authority, when acceptance is attempted, then it refuses with named missing evidence and leaves 4.9/9.2 incomplete.

## November 27 architecture handoff

The [hosted-profile delivery order](../planning-artifacts/sprint-change-proposal-2026-11-27.md#hosted-profile-v2-delivery-order) supersedes the historical caller-order note in the adoption evidence. Story 6.14 consumes the ratified owner v2 inventory before the first release, and 8.17 integrates the evaluator afterward. The Story 4.19 isolated export measurement slice can run before this story ratifies the capture-lag bound. Final staging acceptance consumes that bound. Qualify the common Helm pin against each exact target Kubernetes version and bind that proof separately from Story 4.5's chart evidence. [Helm version support](https://helm.sh/docs/topics/version_skew/)

## November 29 readiness reconciliation

The current handoff governs the approval wording in this spec's historical notes and the hash-bound construction and preparation records. These records retain their original source identities. [Earlier November 29 proposal](../planning-artifacts/sprint-change-proposal-2026-11-29.md) · [Current AD-26 course correction](../planning-artifacts/sprint-change-proposal-2026-11-29-ad26-staging-and-promotion.md)

- **Hosted profile review.** EventStore AD-26 already adopts Kafka as the MVP durable broker. EventStore 3.19 publishes and validates the canonical profile through exact-subject PR/release review with passing qualification CI and explicit maintainer approval. Story 4.22 verifies the accepted profile digests and the exact evidence-validated server package. [EventStore AD-26](../../references/Hexalith.EventStore/_bmad-output/planning-artifacts/architecture.md#ad-26---production-runs-only-on-a-proven-fail-closed-profile-adopted)
- **Qualification sequence.** Stories 4.16 and 4.17 consume the candidate inputs from Story 4.5's Dapr lock `eng/helm-qualification/dapr-1.19.2.json`, Builds pins, Stories 4.14–4.15, EventStore 3.21's Kafka-only lock and Platform 4.17's candidate configuration. Story 4.9 reconciles exact constituent-digest equality across 4.5, 4.16 and 4.17 before Story 4.22 deploys.
- **Production promotion.** Story 6.14 verifies passing qualification CI on the exact candidate, including all 12 Kafka vectors, Dapr 1.19.2 parity, Story 4.16 append/conflict proof, and Platform Story 4.17 rehearsal, plus explicit maintainer PR approval and merge. It checks those requirements under the production lock before the production attempt issues `production-promoted` at rollout. [AD-26 course correction](../planning-artifacts/sprint-change-proposal-2026-11-29-ad26-staging-and-promotion.md)

## Implementation Notes

- 2026-11-23 Story 4.5 handoff. Use qualification record SHA256 `a8a65dec91542830255ba2a650716b728e3b797295c1c3cd04b75d236aef8c3a` as the single current Story 4.5 result; earlier 1.19.2 records are superseded. It qualified application archive SHA256 `17286620cfe3c7d83efe72e7c5ad3db6af1a1c9b23b5e534604c1446a5466514`, built from the owner-approved hosted graph SHA256 `4a1441cd251cc7bc40beb5a5e44a11ce6fe190bb26590e68b9e70b41f61b5922` (EventStore `d810b7a9a4db5454783a5eb776d60b708264ea45`, Tenants `465f0b36afeeb880c4b66144547a127e5bc57208`, Memories `2b82cb36cba33b41cff8fb83f15924e24ca64002`, Parties `cc691319b8ee622198f7d8d93a87f85a86b9fd8a`). That graph adds the `conversations-api` EventStore ACL caller to the Story 1.17 graph. The candidate lock, SHA256 `4d245c228e0cab47e5f0df22bd1746daa83a0c8c79dbe802345dc26565981087`, binds the official Helm archive `3c0e68d61dccf6dc30bf153cb7bd47b50dbe5f8cb889ec2d72b2ec38fa725efa`. It also binds all seven CRD hashes and the Linux amd64 injector, operator, Placement, Scheduler, Sentry and sidecar manifest digests. Runtime source is `66efc169ba72dca18ab73394c98381d68cda88f0`, and its embedded components-contrib 1.19.2 tag resolves to `ab395ab88023febfb824de46d474c6d299e74fb1`. The record holds the binary checksum, Go dependency checksum, verified Helm 4.2.0 identity and Builds 6.6.2 alignment. [Qualification record](evidence/4-5/dapr-1.19.2-approved-graph-20261123T101709Z/qualification.json) · [Versioned lock](../../eng/helm-qualification/dapr-1.19.2.json) · [Canonical CRDs](evidence/4-5/dapr-1.19.2-approved-graph-20261123T101709Z/dapr-crds/)
- Bind the submitted fixture configuration SHA256 `5d296a71c2ac6925990aa681e4abbf8fbb9c563f6ead0e4f05a5d42e22ddb5cf` to that result. It uses standalone actor placement and in-memory Scheduler storage. All render, admission and live application ownership checks passed. These gates remain open:
  - upgrading an existing shared control plane and persistent Scheduler storage;
  - the Story 4.16 staging envelope;
  - Story 4.17 and EventStore broker evidence;
  - the existing production profile, capture-lag and authenticated ratification gates.

  [Submitted configuration](evidence/4-5/dapr-1.19.2-approved-graph-20261123T101709Z/dapr-values.json)
- Planning only. Root baseline: `96383a27d1f79cb5d9e057e8acd8c07df444346f`; EventStore: `df976e0051b9e2eaa9d3592b3054a0317d83d0cb`. Both stories remain backlog; the canonical profile is absent. Broker/runtime, append-protection and restore qualification remain engineering dependencies, not facts a generic approval can supply.
- 2026-11-16: Applied the user's selected preparation path. Both prior Open Questions are resolved; final contract adoption, measured policy and qualified actual inputs remain future acceptance requirements. This parent readiness plan stays draft.
- 2026-11-16 prerequisite refresh from Platform `575aa1889b0dc654b36de2e6958878c5eadbc871`: EventStore's profile construction and publication-authority-validator specs are both done at `54f83e3b6a6eca3c8cf0caeb734cbcad30e18e41`. Prepared `docs/contracts/hosted-profile-binding-v1.md` for the next adoption decision without changing the approved package. Full execution-input proof, Builds codec integration, actual inventory/qualification, ratification and owner publication remain outstanding. This parent stays draft, and no acceptance task is newly marked complete.
- 2026-11-16: The subsequent “apply recommended” selects conditional adoption after the three-case mapping check. Its containerd case establishes a representation gap, so the binding proposal now withholds v1 adoption and the next construction spec targets focused v2 scope. The frozen block adds only this authorized decision; prior decisions and approved-package bytes are unchanged. No parent acceptance is claimed.
- 2026-11-16: User approved the focused v2 construction spec and requested a stop. Its status is `ready-for-dev` with reviewed body unchanged; implementation has not started. This parent remains draft/backlog and actual inventory/final adoption remain outstanding.

- 2026-11-16 resumed prerequisite execution: approved owner v2 construction is done at local EventStore commit `57459e03bfe4cdbcbf0ecc1435c7aeb49d60812e`. Three review layers completed; topology cardinality and namespace defects were fixed, regression coverage expanded, and all 235 profile cases, 25 authority tests and 48 genuine bridge controls pass. V1 golden bytes, fixed refusals and approval-bound preparation bytes remain unchanged. Four external/unverified follow-ups are recorded in the deferred-work ledger.
- Prepared `docs/contracts/hosted-profile-binding-v2.md` and `evidence/9-2/profile-v2-implementation-20261116.json` as the concrete next format-adoption package. It is proposed, not adopted. Actual qualified inventory, runtime/broker/append/restore proof, authenticated ratification, owner publication and admission/drill callers remain outstanding; no live currency checker was implemented. This parent remains draft/backlog, and owner parent 3.19 remains in-progress. The owner commit is local; no remote operation or superproject commit was performed.

- 2026-11-16: User said “adopt v2”. Recorded Platform's v2 construction-format adoption against the exact reviewed proposal and 56 owner-source identities, completed only the format-selection prerequisite, and retained the earlier readiness observation and approved preparation bytes. No component/provider selection, accepted inventory, capture-lag bound, qualification, authenticated ratification, production publication or live currency caller was created; parent story status remains draft/backlog.

- 2026-11-16 post-v2 investigation at Platform `71436c7c3dd9af88253b5cc46b9ffe3511a7f2a1` and EventStore `107e50e39cf2545cbc6546e60e02252251aca274`: actual qualified inventory, hosted catalog, secret contract, capture-lag evidence and authenticated publication remain outstanding. Proposed next engineering slice: `references/Hexalith.EventStore/_bmad-output/implementation-artifacts/spec-3-19-isolate-the-production-profile-bridge-build.md`. This draft isolates verified application build inputs, retains the authenticated build-proof refusal and needs its own checkpoint approval. It accepts no inventory or production target and completes none of this parent's open acceptance tasks. Existing frozen decisions and approved preparation bytes are preserved.

- 2026-11-17: The user approved and continued the focused bridge-isolation prerequisite; it is done at local EventStore commit `0c2c09ed4279473570d3243d5c01e48301c8e46e`. Verified private SDK-only snapshots preserve all 38 profile sources and both digest domains. Three-layer review, 15 snapshot/25 publication/43 lifecycle tests, 52 genuine bridge controls and preservation/lint checks pass; two separate SDK/diagnostic follow-ups are deferred. This engineering result accepts no inventory, establishes no full toolchain/qualification/ratification proof and creates no production profile. This parent remains draft/backlog with all actual-input and publication tasks outstanding. The owner commit is unpushed and the superproject gitlink is not committed.

- 2026-11-24 `/bmad-build 4.9` re-investigation at Platform `21e3718a7d4a6436d9293f10e9c74b2cc6baa5eb` (EventStore gitlink and checkout `d810b7a9a4db5454783a5eb776d60b708264ea45`). No acceptance task can be built yet:
  - **Inventory:** every `ProductionProfileV2` section is required (`references/Hexalith.EventStore/src/Hexalith.EventStore.Contracts/Deployment/ProductionProfileV2.cs:19`). The owner model has no candidate or partial state, so a Platform partial inventory would be the parallel schema that `docs/contracts/hosted-profile-binding-v2.md` forbids. The Story 4.5 record and lock supply only the Dapr chart, CRD, image, embedded-component and configuration identities, plus Helm 4.2.0. Still missing: broker (4.17), OpenBao (4.15), Rancher and the management/workload pairing (4.26/4.28), Gateway (4.18) and staging topology (4.14).
  - **Hosted catalog:** the Story 3.3 generator and EventStore's idempotency binder are Development-only. No hosted predecessor exists, so a first hosted generation would carry no retention entries.
  - **Secret contract:** module declarations carry only a logical name and a configuration key. The symmetric JWT keys, the missing `DAPR_API_TOKEN` declarations and the absent per-secret consumer and rotation facts are owner gaps.
  - **Renewal owners:** none are named per credential. `docs/contracts/shared-infrastructure-currency-policy-v1.md:196` leaves component currency owners to this story.
  - **Capture lag:** no exporter, sink or checkpoint exists. A conforming measurement needs the 4.19 staging realm, while 4.19 consumes the bound (readiness N-03). The number remains an Administrator decision.
  - The user chose to record the blockers and stop. The four owner gaps are in `deferred-work.md` under "Deferred from: planning of spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md (2026-11-24)". This parent stays draft, the story stays backlog, and no task is newly checked.
- 2026-11-29 `/bmad-build 4.9` re-investigation at Platform `3740f9494861f7b085a0f7fac511a7c463b61325` and `references/Hexalith.EventStore` `b100b81c756c257dd3b58fe21a465890323d1680` (`v5.7.1-13-gb100b81c7`):
  - **Progressed since 2026-11-24:** EventStore AD-26 (`[ADOPTED]`, Kafka MVP, PR+CI+maintainer approval, custom seals retired) and `publication_authority.py` v2 landed at `b100b81c7` (`PLAT-2` done; hosted `Publication authority fixtures` passed `runs/46280144410`; `IR-2026-11-29-1` PASS), and Story `4.8` admitted EventStore `5.7.1` (`b6d127e8`).
  - **Still blocking all 6 acceptance tasks (`L65–L70`):** `deploy/dapr/` is absent in Platform and `deploy/dapr/production-profile.yaml` is absent in EventStore. Upstream prerequisites remain incomplete: `4.17` (`in-progress`, `selection: null`, Kafka-only 12/12 Phase A + Phase B open), `4.16` (`backlog`), `4.14` (`in-progress`, offline prep only behind `4.1`/`4.27`), `4.15` (`backlog`, offline prep only), `4.18` (`backlog`), `4.28` (`backlog`), separate Helm `4.2.0` qualification against target K8s `1.36.5` (currently `v1.35.0` only), `4.19` (`backlog`, capture-lag exporter/sink/checkpoint + bound), unassigned per-credential renewal and per-component currency owners, and all 4 open `deferred-work.md` (2026-11-24) catalog/secret owner gaps.
  - **Newly surfaced unblocked prerequisite gap:** `docs/contracts/hosted-profile-v2-adoption.json` still binds the 2026-11-16 EventStore snapshot (`57459e03` / `107e50e3`), where 48/56 files match `b100b81c7` (38/38 `ProductionProfile*.cs` + `production-profile-v2.md` byte-identical) and 8/56 drifted (`tools/production-profile.cs` deleted; 7 publication-authority/bridge/test files updated, already verified by EventStore PR #411 / `runs/46280144410`). `hosted-profile-binding-v2.md:37-38` and `epics.md:2357` require a recorded compatibility check and explicit replacement identity.
  - **Decision (2026-11-29, user: "apply recommended"):** Record the 2026-11-29 blocker and owner-identity drift status and stop without splitting `spec-4-9` or issuing an intermediate adoption receipt for `b100b81c7`. Verify the owner source identity once against the actual EventStore publication commit when Story 4.9 ratifies `production-profile.yaml`. This parent stays `draft`, Story 4.9 stays `backlog`, no acceptance task is newly checked, and no adoption or approved-package files were modified.

## Spec Change Log

## Review Triage Log

## Verification

- Full 4.9 acceptance requires the actual qualified inventory, exact matching constituent digests from 4.5, 4.16 and 4.17, hosted catalog and secret-contract inputs, renewal owners, the measured capture-lag policy and exact-subject owner approval and publication of `deploy/dapr/production-profile.yaml` under the adopted v2 format.
- Validate exact approved-package hashes and preserved intent, dependency paths, JSON parsing and `git diff --check` under `run-with-temp`. These checks establish preparation consistency only.
