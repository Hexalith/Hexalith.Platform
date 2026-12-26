---
title: "Works Registry offline package review"
status: blocked
blocked_reason: "Epic 13 parked at Story 13.18 (2026-12-26). All 21 offline stories (13.4-13.12, 13.19-13.30) are done; 13.30 invalidated the 13.27 packet across 9 bindings; await owner policy confirmation on 1B/2B/3B vs Builds v6.24.3+ / CiCd 63365fc1 before any further Epic 13 work."
interactive: false
review: high
review_model: "session model"
baseline_revision: "673c7d4d2ec6a5a3de28a47273b5c0a42676b716"
---

# Epic 13 Works Registry qualification

**Offline engineering complete for all 21 offline stories (`13.4`–`13.12`, `13.19`–`13.30`, accepted `done` 2026-12-26). Epic 13 parked cleanly at `13.18`.** [Story 13.30's advisory comparison](review/13-30-advisory-comparison.json) proved the unsigned `13.27` requests are obsolete across 9 bindings against `Works 5e4a1974 / Builds v6.24.0` and that hosted enforcement bindings remain absent; active `main` branches (`Builds v6.24.3+`, `CiCd 63365fc1`) have moved past `v6.24.0`. `qualifying=false`, `publication=withheld`, `allowedActions=[]`. The [13.18 decision](tickets/story-qualify-works-package-inputs-independently-of-the-race-result.md) remains in force. [Reassessment preparation](review/story-13-18-reassessment.md) lists historical evidence requirements. Leave 13.13 waiting, 13.1 open in review, 13.2 held and Step 5b **NO-GO**.

| Story and isolated branch | Verified offline outcome |
| --- | --- |
| [13.24 Builds](tickets/story-enforce-create-only-works-releases-with-artifact-reuse-result.md#final-integration-selection) · `fix/registry-13-24-sealed` | 16 paths. All four NU1900 cases passed with the inert base. 296 historical methods, 299 after adding three regressions. Zero skips. No audit bypass, listener or remote service. |
| [13.25 Works](tickets/story-align-the-five-works-packages-with-verified-dependencies-result.md) · `feat/registry-13-25-final` | [Final graph and archive evidence](review/13-25-final.md#final-integrated-inputs). 159 producer cases, 35 G5 verifier tests, 41 policy, golden and refusal cases, 60 staging controls and 919 product cases. The joined recording passed 25 executions of 15 distinct cases. Count every cohort separately. |
| [13.26 CiCd](tickets/story-render-manual-works-qualification-on-main-with-parity-held-result.md) · `fix/registry-13-26-bound` | [Final comparison](review/13-26-final.md). 156 distinct methods, zero skips. PR and main push CI remain blocking. Two manual main package choices out of 25 trigger cases. No parity selection. All 128 pin combinations and eight file subsets withheld. |
| [13.27 Platform](tickets/story-prepare-the-three-works-package-policy-records-result.md) · integration branch `feat/registry-13-27` | [Works](review/requests/works-release-request.json), [Builds](review/requests/builds-release-request.json) and [CiCd](review/requests/cicd-release-request.json) share [one offline proposal](review/requests/proposal.json). [Known gaps](review/requests/gaps.json) remain explicit. Nine Platform tests and 17 inert controls passed. Seven additional Builds repeats already count in 13.24. Preserved as completed historical artifact (invalidated across 9 bindings by `13.30`). |
| [13.28 CiCd](tickets/story-stop-works-delivery-and-release-even-on-controller-fallback-result.md) · `fix/registry-13-28-offline` | Stopped Works delivery and release even on controller fallback; 240 methods / 12 suites passed, zero skips. |
| [13.29 CiCd](tickets/story-verify-the-complete-held-works-delivery-on-the-new-baseline-result.md) · `fix/registry-13-29-offline` | Bound 13.28 controller to held render on `5e4a1974 / 70f79dd2 / v6.24.0` and separately assessed `2e9c56c8 / v6.24.1`; 448 distinct methods / 13 suites passed, zero skips. |
| [13.30 CiCd](tickets/story-reject-stale-works-package-evidence-before-owner-review-result.md) · `fix/registry-13-30-offline` | Committed [advisory comparison](review/13-30-advisory-comparison.json) proving `13.27` is stale across 9 bindings and hosted owner enforcement remains absent; 115 distinct methods / 6 suites passed, zero skips. |

## Ruling

Use the existing Works product `e509ba0644442ad62c91f2a83b6e92668e896c3f`, tree `068823f24e49c648a771da47c007c745aa5d5c83`, for offline evaluation. It aligns the two 7.5.1 declarations with the actual EventStore 7.6.0 gitlink at `7642e92e54ded6f5337a0ab8f86929b34c1ce515`. The exact producer and signed archive checks support this comparison. Owner adoption remains open. The five 2.3.0 versions were calculated locally. The G5 and staging verifier edits remain separate from the underlying product. The package exercise used a scratch Create verifier and one recording publisher. Both modes consumed the same original bytes. A signed owner decision cannot be inferred from any local result.

Use the 15-file CiCd comparison in the final selection. The full render and accepted predecessor comparison matched before and after the late evidence fixes. All seven pins still select v6.23.4, which lacks the enforcing preparation. The active delivery bootstrap predates the hold. **A registered held Works row makes the central nightly aggregate fail** in the inert simulation. Builds remains independently eligible. Preserve the refusal until the owner decides the reporting policy. The existing Works parity upload also misses the physical callback files. A proposed correction passed a path check only in scratch. No active workflow or shipping reference was changed.

## Review

High review ran on each story and at integration with four independent perspectives and a fresh gap sweep. Session-model reviewers covered control flow, removed behavior and cross-file interactions, verification gaps, contracts and standards. The late upstream CiCd comparison received the same independent review and a final sweep. Findings were verified with local reproductions. Tests for the failed conditions now pass.

- Builds fixes cover draft ownership, CI changes while waiting or transferring, local Git fixtures, container commands, failed release state, handoff and owned cleanup.
- Works checks cover source alignment, both G5 readers, loaded transitive bytes, same-label replacement, stale requests, audit scope, missing or linked results and the caller index. Old readers lose authority or cannot read required types. Fleet exclusion remains mandatory.
- CiCd checks cover omitted dispatch provenance, shallow history, stale and mixed deliveries, scheduler paths and report custody. The final sweep removed an unguarded privileged CI copy from the future-only test graph. It also replaced workflow-head inference with the actual Platform host bootstrap candidate.
- Platform verification covers the common selection, original ZIP, exact inventories, action and verifier, joined observations, producer bytes, owner roles and incomplete inputs. Replacing the complete packet with obsolete cards fails. The final helpers never grant permission.

## Evidence fingerprints

| Measure | SHA-256 |
| --- | --- |
| `offlineSelectionSha256` | `bfec6581fe28337030a89f8bbd3ca90f8f84e80fe2eb1b6ee6f67860399646a6` |
| `offlineRequestSha256` | `66d4f25a8ad4a4f2a8748e68d9e8b28157f1c2edf028bbaaf5e81e3ea0af8569` |
| [`bound-policy/final.sha256`](/home/administrator/.local/state/epic13.L2V86rSb/bound-policy/final.sha256) | `3fb3e9cfd70d39f06722c34bcd18dbd83401f40e993ec7a4a53af1b18ec6e813` |
| [`bound-owners.sha256`](/home/administrator/.local/state/epic13.L2V86rSb/bound-owners.sha256) | `7d673a822042c8f1c796ac386d2fb957b92ccd9a0eb81532acf355129bb9f3f5` |
| [`close/count-sealed.json`](/home/administrator/.local/state/epic13.L2V86rSb/close/count-sealed.json) | `923355e6c5c0d7dcfc2ce873492a8eb9e28be71e434a163bb61343b06caa8437` |
| [`producer25/SHA256SUMS`](/home/administrator/.local/state/epic13.L2V86rSb/producer25/SHA256SUMS) | `ced1039ba0a0d7a33d74e6ef050d48b190ba97f1b9f8a3b7e3a85d0c7bd5e7af` |
| [`g525/integrate25/report.json`](/home/administrator/.local/state/epic13.L2V86rSb/g525/integrate25/report.json) | `3a2a38feb97d192d508b45611875c3b307306043508ebf01a37e2c4dbb750585` |
| [`last/packages25/sealed.sha256`](/home/administrator/.local/state/epic13.L2V86rSb/last/packages25/sealed.sha256) | `450707cc59b417426ff59849e06da26d7b30e287347e24d1838763cff586fe18` |
| [`last/packages25/sealed/joined.json`](/home/administrator/.local/state/epic13.L2V86rSb/last/packages25/sealed/joined.json) | `3c6dadb236be1faeffb3b338ec0dfb3186a7db56173ccfd0ab28845bfe998cb3` |
| [`bound26/verify-full/review.json`](/home/administrator/.local/state/epic13.L2V86rSb/bound26/verify-full/review.json) | `944cf9b170c7d09e3028598f9b3d7d1c687aab67a3fc14ed0e894b4371784ae4` |
| [`extended26/all.json`](/home/administrator/.local/state/epic13.L2V86rSb/extended26/all.json) | `9882534b3d22fb570f297f67e33c0a0834ffa9040691f663a713f34f2b1b49f8` |

## Blocker matrix

The minimum authorization in a row covers only that row. No decision or offline result activates a later step.

| Blocker | Resolution and remaining evidence | Responsible owner | Minimum authorization to proceed |
| --- | --- | --- | --- |
| 13.24 container exclusions and review defects | The isolated reviewed implementation passes the inert image, local Git, retry and release-state checks. The local base fixture does not establish a registry pull. | Builds | None for offline review. Any hosted use requires protected approval of the exact source and operation. |
| 13.25 EventStore discrepancy | Local producer, signed package and behavior checks support evaluating 7.6.0 on the aligned Works source. Supply trusted release provenance, current signed inventory and exact-source CI before actual reuse. | EventStore and Works | Owner attestation and separate dependency adoption permission. No downgrade or adoption inferred. |
| 13.25 Works stable graph | The candidate has five packages at the computed 2.3.0 in the isolated exercise. Recheck reachable tags and version, audited dependencies, original ZIP, issued attempt and all ten archives on the authorized source. | Works and Builds | Applicable 1B policy and subsequent action-specific release permission. No reservation or publication here. |
| Historical-reader incompatibility | Confirmed loss of authority or required types. Require a fleet inventory, exclusion of incompatible readers, drained histories and evidence of complete fleet rollback before a new writer. | Works deployment owner | Explicit fleet and writer change authority after compatibility review. |
| 13.26 automatic parity and unsafe dispatch | The isolated renderer applies exact preflight, keeps automatic blocking CI and holds parity and release. No active protection changed. Require the exact controller and delivery revision, accepted source proof and complete blocking CI on the final main SHA. | CiCd | Separately authorized controller and delivery changes after 3B and the enforcing Builds release. |
| 13.26 enforcement and artifact custody | All seven positions still reference v6.23.4. No released enforcing tag or hosted reader/transport exists in the checked inputs. Bind issuance, trusted checks, original artifact retention and single-use handoff across jobs. Recheck rollback and independently held draft, release, delivery and nightly paths. | Builds release and CiCd delivery owners | Protected 2B and 3B decisions, switch owner, operator and rollback owner, then fresh action authority per change. |
| Central nightly and historical bootstrap | The inert aggregate remains red when Works is held. The active bootstrap `03d130f82366dec8ed70a21a14177ae55ea09ca1` may retain an older controller on global failure. Recheck in-flight runs, all older controllers and any policy for reporting a held target. | CiCd controller owner | Explicit protected controller replacement and approved stop or rollback plan. Any new skip rule requires a separate policy change. |
| Future parity artifact completeness | Scratch upload-pattern correction covers the previously omitted physical callbacks. The current action still lacks them. Require an owner-reviewed action hash, protected evidence route and complete artifact review before parity can be reconsidered. | Works action owner and CiCd | Authorize a separate action revision and rebind all consumers. No authority to execute parity. |
| 13.27 and 13.18 policy | Three incomplete unsigned requests. Missing revision and protected authority bindings prevent final request and selection digests. The November rule still applies. | Works, Builds and CiCd separately, then independent reviewer | One protected reservation and three independently authenticated current policy decisions on the same completed proposal. Explicit reviewer ruling before any board change. |
| 13.13 readiness and 13.1 caller | 13.13 waits. 13.1 remains open. Confirm the independent caller comparator, G5 exclusion and five outstanding controls per simulated start. No readiness invocation here. | Platform readiness and Identity owners | Positive 13.18 disposition and explicit clearance of that hold before offline readiness. |
| 13.14 owner releases and 13.15 source qualification | No shipping pin, delivery or coordinator change. Establish actual accepted delivery, approved stable bytes, lock regeneration, candidate attachments and exact-source CI. Platform pins the product before Works selects the later coordinator. | Owner maintainers, Platform and Works | Fresh authorization per build, adoption, delivery and publication action in dependency order. |
| 13.16 G1 and AD-26 | Provider durability, interrupted operations, strong reads, physical expiry, rollback, restore and deployment evidence remain unverified. | EventStore and component operators | Separate disposable component window. Production controls require their own owner and environment evidence. |
| 13.17 protected starts, 13.2 deployment | Fresh login on each start, restricted subject, live writer, remote actor, independent cases A1–C3, both reports, revocation and cleanup unverified. | Platform Identity, realm operator, execution owner and independent reviewer | Exact candidate, approved run records, isolated live window and independent cleanup authority. 13.2 remains held. |
| 13.3 acceptance, Step 5b, parity, race and production | No joint acceptance. Keep Step 5b **NO-GO**. No R1–R11, 44 proofs, SDK callbacks, restart, Agents, ledger, XML or race credit. Production requires green push CI and complete qualification on the exact current main commit. | Works, Platform and EventStore, then parity and production owners | Three separate acceptance decisions on one immutable candidate. Any parity, race or production operation needs its own later authorization. |

## Verification & AC Proof

These are the Epic 13 criteria. Live, policy and production gaps below remain open. The local methods, simulated rows and negative controls are different units of evidence.

| Criterion | Proof and boundary |
| --- | --- |
| E13-REQ-01 · caller | [13.25](review/13-25-final.md) checks the selected graph in source and package mode. [13.23](tickets/story-reconcile-the-two-caller-reports-offline-result.md) records 54 observations and five incomplete controls on each start. The restricted live subject is **NOT VERIFIED**. |
| E13-REQ-02 · restart | The two G5 directions, four historical shapes and both simulated starts passed under [13.25](review/13-25-final.md). Renewed authority against a recomposed live realm is **NOT VERIFIED**. |
| E13-REQ-03 · deployment | [13.24](tickets/story-enforce-create-only-works-releases-with-artifact-reuse-result.md) and [13.26](tickets/story-render-manual-works-qualification-on-main-with-parity-held-result.md) exercise the independent stops. The actual live writer, remote actor and one deployed candidate are **NOT VERIFIED**. |
| E13-REQ-04 · proof | The producer and consumer evidence distinguishes admission, storage and caller observations. Independent persisted A1, A2, C1, C2 and C3 results remain **NOT VERIFIED**. |
| E13-REQ-05 · joint acceptance | [13.27](tickets/story-prepare-the-three-works-package-policy-records-result.md) covers unsigned package policy only. The three registry candidate decisions are **NOT VERIFIED**. |
| E13-REQ-06 · refusal | [Builds](tickets/story-enforce-create-only-works-releases-with-artifact-reuse-result.md) rejected unsafe drafts and replay. [CiCd](tickets/story-render-manual-works-qualification-on-main-with-parity-held-result.md) rejected mixed transitions. [Policy review](review/story-13-18-reassessment.md) retains the block after a missing decision, expired record or modified proposal. |
| INV-1 · authority | [13.25](review/13-25-final.md) preserves the six protected ingress paths and refuses incomplete authority. No decisions or credentials were created. Live enforcement is **NOT VERIFIED**. |
| INV-2 · deployment | No active workflow or shipping pin changed in the four successors. Existing writer, rollback, version, isolation, draft and delivery holds remain in force. Live deployment is **NOT VERIFIED**. |
| INV-3 · evidence | The [review materials](review/offline-replay.md) use source inventories, test IDs, local hashes and inert observations. No protected decisions, login material, raw event bodies or operational credentials are required by the worksheets. |
| INV-4 · ownership | Builds owns enforcement, Works the product and reader exclusion, CiCd rendering and delivery, EventStore receipt behavior and Platform the review assembly. No new domain implementation or provider entered Platform. |
| Done 1 · two authorized starts and access removal | **NOT VERIFIED**. 13.17 requires an isolated window and independent cleanup. |
| Done 2 · fresh hosted proof, controls and zero races | **NOT VERIFIED**. No live execution took place. No race was invoked. |
| Done 3 · common manifest, three acceptances, refusal challenge | **NOT VERIFIED**. Inert release-record mutations cannot establish the 13.3 acceptance evidence. |

## Reproduction and limits

Use [the offline commands](review/offline-replay.md) on this host. [The owner inventories and patches](/home/administrator/.local/state/epic13.L2V86rSb/bound-owners/) bind local source deltas to existing bases. Each patch was applied to a direct-only private checkout and compared with its full changed-file inventory. An overlay tree is a content measurement. It does not issue a commit, tag, artifact or delivery.

The workspace changed concurrently. The initial Platform revision was `673c7d4d2ec6a5a3de28a47273b5c0a42676b716`. The LAN DNS commits through `21665a47c3acba64194c491902d9601cbfc5f0eb` did not touch the registry inputs. Another process staged a larger set of Platform files, including interim Epic 13 reports, in [the observed index](/home/administrator/.local/state/epic13.L2V86rSb/close/concurrent-index.log) and committed it as `59e27350bd7c2cbfae3da1f20baab938a4f7dd9d`. That intermediate report does not represent completion. No staging, commit, reset, undo or remote operation was performed by this review. A parallel 13.25 handoff remains in its shared receipt. Use only the final source and attempt selected here for the three worksheets.

Concurrent activity also committed interim evidence as `c273dc6d53ad8b76b3a108bb23c2bdb23ac61711`, rebased intermediate Builds work from `d4953dd7b20a8920ef9a05d6cc00eba2c1840d17` to `468ed355acd0a89d772edc55239b699ea2c88e12` and removed earlier checkouts. Pinned objects and saved patches recovered the comparisons. The parallel 13.25 and 13.26 receipts remain on the board. The linked final supplements identify the only sources selected for the policy packet. The current selected worktree edits are unstaged and uncommitted. No prior user changes were reverted.

Observed friction included shared storage pressure, an SDK parallel worker attempting a local socket under isolation, a missing caller import in an early copy, and a closed source-path scan that rejected the first comparator change. Incomplete runs and negative reproductions received no pass credit. Serial SDK workers, isolated scratch mounts and explicit source inventories allowed fresh verification. ShellCheck and the hosted uv version were unavailable. All verification here used cached advisories and signing material. Refresh through an authorized process if those snapshots expire.

## Closeout checks

All four receipts show `built` for offline review. The [ticket trace](/home/administrator/.local/state/epic13.L2V86rSb/close/trace-final.json) has SHA-256 `efa3d4addafdb6bc4e159e5f7cd6aa289cb1c21adb17ba2ec962df5359e73297`. Epic 13 has complete coverage of the six requirements and four invariants. The wider initiative still reports unrelated uncovered R16–R34. The board remains in progress and 13.18 is blocked. The [delivered-file recheck](/home/administrator/.local/state/epic13.L2V86rSb/close/check-delivered.log) reproduced the final worksheet set byte for byte. Its SHA-256 is `63872ada7bdf0425c8369b2f3e5a324319eeee8d650a1ffe612870b3ed06c309`.
