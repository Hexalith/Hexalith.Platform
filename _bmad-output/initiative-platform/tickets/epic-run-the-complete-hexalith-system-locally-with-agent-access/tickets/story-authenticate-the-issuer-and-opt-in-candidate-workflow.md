---
id: 15
type: story
title: "Authenticate the issuer and opt-in candidate workflow"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R5, R9, R10, R11]
invariants: [C1, C2]
context:
  - docs/contracts/candidate-and-attachment-policy-v1.md
  - docs/contracts/test-environment-v1.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-prove-candidate-artifact-identity-in-ci-evidence-result.md
after: [14, '2.8']
refined: true
hitl: true
risk: high
---

# Authenticate the issuer and opt-in candidate workflow

## Description

Connect the [package invocation](story-run-the-dedicated-suite-through-one-candidate-mapping.md) to protected issuance in Builds. The owner resolves the CiCd delivery and retirement decision for the dedicated API. Implement the workflows and caller template with signed fixtures. Leave live enrollment disabled.

## Requirements

- **R9 · Delivery.** WHEN an owner opts in, CiCd shall render a separate caller for the approved Builds issuer and consumer with the exact managed release reference.
- **R11 · Trust.** WHEN either workflow starts, Builds shall resolve independent per-repository enrollment at its own authenticated workflow commit.
- **R11 · Approval.** BEFORE issuing a request, the issuer shall verify the caller repository’s protected `candidate-policy` environment and a genuine approval by an enrolled required reviewer for that issuance.
- **R11 · Issuance.** WHEN the protected job issues a request, Builds shall authenticate its exact payload by a GitHub OIDC signature with audience bound to the payload digest.
- **R11 · Consumer.** AT selection and final validation, the runner shall authenticate a fresh nonce and decision-bound consumer OIDC proof for the distinct enrolled workflow at the same Builds commit.
- **R5 · Merge.** WHEN targeting a PR, the gate shall select only the committed merge result with ordered parents [base, head] for the current open PR epoch and exact head/base pair.
- **R5 · Release.** WHEN the existing release authority dispatches on `refs/heads/main`, the gate shall select only the exact independently verified committed dispatch revision.
- **R11 · Freshness.** IF a target, PR epoch or decision changes, THEN the gate shall require a new request and a fresh run even at identical bytes.
- **R11 · Retry.** WHEN the same pending request retries, the gate shall preserve its request ID with distinct producing run and attempt IDs ordered by GitHub’s attempt number.
- **R11 · Supersession.** IF the decision is no longer current or its latest attempt cannot be proven, THEN the gate shall deny it regardless of an earlier pass.
- **R11 · Lineage.** IF the evidence omits the producing run or decision, permits reuse or references another source run or decision, THEN the gate shall refuse it.
- **R10 · Binding.** WHEN launching a candidate, the runner shall preserve the authenticated request, issuer, repository, module, policy, kind, target, job and producing identities in both v1 documents with explicit empty reuse lineage.
- **R9 · Isolation.** AFTER successful isolated tests without Platform, the consumer shall execute one blocking package invocation in a fresh runner-owned environment on a disposable Linux GitHub-hosted runner.
- **R9 · Cleanup.** ON every terminal path, the consumer shall finalize only the exact recorded owner with retryable cleanup and redacted diagnostics.
- **R11 · Refusal.** IF authority is missing, forged, ambiguous or stale, THEN the gate shall return a stable refusal before allocation or before granting the pending decision.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. The [epic decisions](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#candidate-qualification) apply throughout.
- Keep `domain-ci.yml`, `domain-ci-v2.yml`, ordinary managed CI and existing publication gates separate. No implicit opt-in, blanket permission increase, privileged PR execution, inherited secrets or deployment authority. Only the dedicated jobs get required `contents: read`, `actions: read`, `pull-requests: read` and `id-token: write`. Registry access is pull-only. Keep API and OIDC authority outside untrusted builds, tests and service processes. Check isolation using a harmless fixture that attempts to read only synthetic sentinel values.
- CiCd owns the managed caller, configuration and Builds gitlink. Extend its setup, render, validation, perimeter and delivery together. Record the owner’s disposition of the legacy deletion under CiCd 27-1 before relying on the API. Preserve the candidate gate through a supported workflow and helper inventory. Do not edit managed files from the module.
- Independently bind the exact immutable release tag to its approved Builds SHA. Bind both reusable paths, their resolved commits, the repository/module, complete caller path and bytes at `workflow_sha`, consumer job ID and exact API job name. Avoid a circular pin by rendering an enrolled caller template with the independently verified release reference before hashing every byte. Reject mutable aliases and candidate-supplied configuration.
- Check GitHub signatures against its published keys, issuer, algorithm, audience, timestamps, exact ref, event, SHA, caller and reusable workflow claims. Bind the issuer audience to the exact payload bytes and each fresh consumer audience to a new nonce and the decision digest. Cross-check authenticated API state at selection and validation, including a unique consumer job for this attempt with `ubuntu-latest` in the GitHub Actions runner group.
- Preserve the approval model in the [owner checklist](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#github-settings-and-human-actions). Re-read GitHub state including reviewer, deployment, run, attempt and job. Run-level history alone cannot prove a retry was approved. Require an unambiguous gated issuer job for this attempt. If missing, refuse. An archived signed issuance attests original facts only. Never persist fresh consumer credentials.
- No attachment or matrix for this invocation. Keep attachment semantics unchanged. Require one invocation even across state directories. Use the exact owner receipt, independent finalizer and verified cleanup on success, failure, cancellation, timeout and partial startup.

## Verification

| Case | Input | Required observation |
| --- | --- | --- |
| R9 · Render | Validate opted-in and ordinary callers, workflow lints, effective permissions and governed helper inventory. | Only the opt-in caller requests candidate authority. Its fixed consumer job is unambiguous. Existing read-only callers still start. |
| R5, R11 · Authority | Signed GitHub fixtures for PR and dispatch. Alter caller bytes, reusable ref, JWKS signature, issuer, audience, freshness, nonce, repository, module, environment, approval, job, runner or attempt. | Valid inputs select one exact request. Every mutation fails. Copied variables, archived JSON, bypass, rejected review and rerunning just the consumer all fail. |
| R5, R11 · Source | Vary PR head, base tip, parent order, epoch, signed SHA/ref, dispatched branch, tracked files, ignored inputs and nested checkouts. | PR API head H never substitutes for signed merge M. No caller-supplied revision, retarget, reopen, dirty tree, tag or non-main dispatch qualifies. |
| R10, R11 · Race | Interleave two attempts, a newer queued PR request, cancellation, an older late pass, incomplete pagination and a closed decision. | Only the latest pending attempt remains eligible. A queued, running, failed or cancelled successor also invalidates the older pass. New decisions require fresh identities even for identical bytes. Re-read state just before verdict and at the actual merge decision. Retain all attempts. |
| R9 · Finalization | Fail isolated tests, then separately interrupt provisioning and test execution. | No integration after isolated failure. Verify owner receipt and exact down, withdrawal before cleanup, first outcome preserved and leftovers reported. Missing qualification still blocks validation. |

Deliver signed positive and refusal fixtures through the real selection and validation entry points. Demonstrate that the protected path reaches the independent proof checks without enabling a live consumer.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [blocked candidate result](story-prove-candidate-artifact-identity-in-ci-evidence-result.md#consumer-decision).
- Contract — [candidate selection and acceptance](../../../../../docs/contracts/test-environment-v1.md#candidate-selection-and-acceptance-enforcement) and [CI recovery](../../../../../docs/contracts/test-environment-v1.md#ci-ownership-recovery-and-finalization).
- Decision — [Story 3.1 review](story-apply-the-candidate-selection-policy-to-the-runner-contract-plan.md#review-findings) and [CiCd AD-4, AD-10 and AD-20](../../../../../references/Hexalith.CiCd/_bmad-output/initiative-cicd/architecture-cicd-2026-11-07/architecture-cicd-2026-11-07.md).
- GitHub — [OIDC claims](https://docs.github.com/en/actions/reference/security/oidc), [workflow permissions](https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations) and [run approval history](https://docs.github.com/en/rest/actions/workflow-runs#get-the-review-history-for-a-workflow-run).

## Notes

- High risk. The wrong caller could authorize a different commit. Also replay the job under a second state directory and duplicate job name.
- Extend the existing Builds `candidate-policy.yml` and `candidate_policy.py` path. Replace the `domain-ci.yml` assumption in `CandidateGateClient` with the distinct opt-in consumer. Protect `HEXALITH_CANDIDATE_GATE_CONFIG` and the read-only API capability independently of module code. Include `candidate_workspace.py` and its checked workflow-owned exclusion in provenance. Keep the existing baseline-only integration helper intact.
