---
title: "Qualify Works package inputs independently of the race"
ticket: 18
status: blocked
interactive: false
review: high
review_model: "session model"
baseline_revision: "f52027da10aa4ae0c4f3f605bd77339b50854c4d"
blocked_at: "2026-12-31"
blocked_reason: "1B/2B/3B approved for Works 6.1 offline preparation only. Missing immutable EventStore 8.1.0-aligned Works product, enforcing Builds and safe CiCd delivery, three authenticated records for one selection and independent positive review."
---

## Decision for readiness

**Withhold publication and delivery.** The current Works CI graph requires the held race. The checked local stable tag `v2.2.1` lacks the Registry UI caller and policy, and the cache has no Works.Server archive. This local inventory establishes no compliant stable alternative. We made no remote queries.

The offline check used the [13.11 selection](story-rehearse-the-released-registry-binding-offline-result.md) for product `dd9e418155152473615bfa30c990529276ba56f0`, tree `5b26cffe51ce5cbe212add033bb6662989817dec`. This is a reproducible engineering fixture. The owner check uses that product's declared EventStore 7.4.0, PolymorphicSerializations 2.0.7 and Builds v6.22.4 inputs. It does not establish restricted Gateway availability on those shipping versions. The 13.11 joined rehearsal uses a different, disposable EventStore feed.

The three durable local worktrees use branch `feat/registry-13-18`. Changes remain uncommitted. No existing checkout or rendered workflow was updated.

| Owner | Successor relative to Platform | Baseline |
| --- | --- | --- |
| Works | `../works-registry-13-18` | `f52027da10aa4ae0c4f3f605bd77339b50854c4d` |
| CiCd | `../cicd-registry-13-18` | `22d62df6ce9fc4a7816c70e97b8132be537571fe` |
| Builds | `../builds-registry-13-18` | `27a6f6b1123fdc961388b149a0145ffa406a9f97` |

## Delivery delta and order

1. Preserve the current delivery. Both the reviewed delivery and Platform's recorded Works commit `c3845823` run `custom-platform-parity` after CI on PRs and pushes to main, including delivery and coordinator-only changes. Dispatch also selects parity. Do not push this proposal.
2. Works, Builds and CiCd must explicitly agree on the [release decision](../../../../../docs/implementation/story-13-1-approval-templates.md#purpose-specific-request-cards) for the exact product, tree, versions, predecessors, eligible workflow, delivery revision, authorized operator, rollback owner and scope. No such decision was supplied. The offline model tests applicability after authentication. It grants no authority.
3. **Builds must enforce the approved rule before any delivery change.** A generic successful `ci.yml` can satisfy the current create resolver even if the proposed manual jobs never ran. Marked draft completion bypasses this CI lookup. Withhold both paths until the exact policy covers them. The fixture refuses draft completion. It requires the exact current product, tree, accepted delivery, package job, latest unique run and attempt, check result and approved report digest. Keep canonical full parity independent.
4. Stage a verified immutable product export separately from the coordinator and provide a private job directory. Hosted preparation currently supplies neither this export nor its approved revision. The offline adapter explicitly supplies both. Missing staging refuses the action.
5. The in-memory CiCd proposal moves the existing parity action to explicit main-branch manual qualification and adds a separate manual package action. Package selection is the default. No schedule or automatic triggers select either job. The only rendered deltas are `.github/hexalith-ci.json`, `.github/workflows/ci.yml` and `.github/workflows/qualification.yml`. The held parity command stays unchanged. Re-render and recheck actual delivery and prerequisite revisions before adoption.

## Verification & AC Proof

Run [the isolated adapter](../../../../../eng/rehearse_works_package_inputs.sh) from a Platform copy inside `run-with-temp bash -eu` with SDK 11.0.100, local dependency and advisory caches, the [13.11 source variables](../../../../../docs/package-catalog-qualification.md#works-registry-offline-rehearsal) and absolute paths to the three proposal worktrees. Set `WORKS_PROPOSAL`, `CICD_PROPOSAL`, `BUILDS_PROPOSAL`, `POLYMORPHIC_REPO` and a fresh external `EVIDENCE`. Run `bash eng/rehearse_works_package_inputs.sh`. The adapter executes the three [ticket commands](story-qualify-works-package-inputs-independently-of-the-race.md#verification), invokes the staged composite step, and feeds the actual report to the full validator without calling the parity entry point.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| E13-REQ-01 — Producer | Works scripts/verify-package-inputs.py:37,63,94 | Staged .github/actions/package-inputs/action.yml | 919 unit tests passed, zero skips. Exact test-name inventory, five primary packages, five symbol archives and five independent package consumers verified. |
| E13-REQ-01 — Delivery | CiCd tools/works_package_qualification.py:15 | tools/tests/test_works_package_qualification.py | Three export checks passed. Two standalone locked fixture checks passed without WORKS_ROOT. |
| E13-REQ-06 — Authority | Builds Github/lib/works_package_rehearsal.py:7 and Github/lib/tests/test_release_state.py:262,275 | ReleaseStateTests | 34 tests passed. Real resolver exercised with inert API data. Missing, stale, cancelled, conflicting and superseded observations refused by the independent fixture. |
| E13-REQ-06 — Separation | Works scripts/verify-platform-parity-ci.py:353 and scripts/tests/test_platform_parity_ci.py:439,758 | test_platform_parity_ci.py | 40 tests passed. All R1–R11 proof requirements, callback, restart, rollback and exactly one race remain mandatory. |
| INV-1 — Authority | Builds Github/lib/works_package_rehearsal.py:7 | Missing-owner and changed-delivery fixtures | All three decisions required. Publication withheld. |
| INV-2 — Deployment | CiCd tools/tests/test_works_package_qualification.py:77,95,125 | Compare actual and proposed triggers, missing staging | No active delivery edits. Current pushes remain unsafe during the hold. |
| INV-3 — Evidence | Works scripts/verify-package-inputs.py:37,94 | Verify report, archive ledger and reflected identity | Local package evidence only. No test XML, live services or operational credentials involved in the package job. |
| INV-4 — Ownership | Platform eng/rehearse_works_package_inputs.sh:13 | Isolated copies, real renderer and owner verifiers | Preserved generated files, policy and shared owner indexes. |
| Current delivered graph | Works scripts/verify-platform-parity-ci.py:394 and Builds Github/lib/release_state.py:277,409 | Exact-SHA CI fixtures and rendered trigger comparison | The present graph cannot qualify a release under the race hold. |
| Rehearsed package-only job on disposable owner exports | Works scripts/tests/test_platform_parity_ci.py:780,805 | Coordinator-only gitlink, changed product, stale ledger, altered revision, DLL and PDB fixtures | Coordinator kept deployed identity. Changed product and substituted archives refused. |
| Proposed delivery and latest-run fixtures | Builds Github/lib/tests/test_release_state.py:275 | Real create and resume decisions plus offline policy | Replaying coherent old approvals against a new accepted delivery failed. |
| Feed the package report to full parity validation | Platform eng/rehearse_works_package_inputs.sh:40 | require_complete_gate on the real report | Refused at the Release/package CI profile check. |

## Evidence contract

Retain [works-package-inputs.json](/home/administrator/.local/state/registry-13-11.C7vV9WmC/works-package-inputs.json) with scope, immutable product and tree, dependency source pairs, version, sorted test-name digest and counts, archive SHA-256 values and consumer IDs. Require `qualifying=false` and `publication=withheld`. The combined run report SHA-256 is `b64ec069150ae717dfddc46ba236e3a13997424fceb3ec7d6062fd0ac855b006`. Its test inventory hashes to `ee53a23208f663e16e7ca8066c7bc8e9a05c40f1612a811c11dff8375eb9e27c`. Two isolated builds agreed on all report fields except archive hashes. Bind evidence to a single run and its actual archive bytes. No byte-for-byte reproducibility or release eligibility claim follows.

## Review

High review used four independent session-model reviewers for flow, cross-file interactions, verification and contract coverage, then one fresh gap sweep. Fixed CiCd fixture isolation, dependency locking and independent trigger assertions. Added explicit staging and missing-input controls, archive substitution coverage, actual report rejection and a temporary-directory fixture for the coordinator. Extracted the separate release model, exercised the real resolver, checked draft completion and refused conflicting attempts and stale delivery or tree selections. The sweep found no further gaps. No rejected findings.

The Works script lint ran Bash syntax checks, Python compilation and Ruff. ShellCheck was unavailable. The CiCd repository-input checks passed for the new scripts. Hosted staging, approved policy enforcement, exact-source hosted CI and any live action remain unverified and unauthorized. Keep 13.2 and Step 5b on hold.
