---
id: 18
type: story
title: "Enroll one consumer and prove a live candidate decision"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R3, R5, R9, R10, R11, R16]
invariants: [C1, C2]
context:
  - docs/contracts/candidate-and-attachment-policy-v1.md
  - docs/contracts/test-environment-v1.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-prove-candidate-artifact-identity-in-ci-evidence-result.md
after: [17, 30]
refined: true
hitl: true
risk: high
---

# Enroll one consumer and prove a live candidate decision

## Description

Enroll exactly one selected consumer after the [complete verification path](story-verify-required-tests-and-measured-candidate-artifacts.md) exists. The repository owner configures the environment, authorizes the target and manually reviews the deployment. Run a fresh protected decision and retain enough evidence to audit the original Story 3.9 criteria.

## Requirements

- **R9 · Preparation.** BEFORE releasing the supported Builds version, the maintainer shall freeze the reviewed per-repository enrollment definition in Builds with the implemented verification capabilities.
- **R9 · Delivery.** BEFORE activating the caller, the maintainer shall verify the delivered workflow, executable, Platform composition, direct references, catalog and protected consumer configuration at their exact approved revisions.
- **R11 · Enrollment.** WHEN enabling the selected caller, Builds shall supply the reviewed per-repository workflow, suite and artifact inventory independently of the candidate.
- **R11 · Human action.** WHEN GitHub pauses the protected issuer, the owner shall review the actual decision and approve only the intended repository, module, revision, workflow and attempt through the configured environment.
- **R3 · Live execution.** AFTER isolated tests pass without Platform, the authenticated consumer shall run the dedicated suite against fresh, ready, isolated real services in blocking Release/package CI on disposable GitHub-hosted Linux.
- **R5 · Identity.** WHEN evaluating that attempt, the gate shall verify the independently retained producer identities against the exact committed inputs and every required measured consumer.
- **R16 · Client.** WHEN checking McpCli, the reviewer shall verify the run-scoped client’s actual load and the absence of a legacy client substitution.
- **R10 · Completion.** WHEN the suite finishes, the verifier shall reconcile its original descriptor, inspected individual results, terminal bindings and original tool qualifications against the protected records.
- **R11 · Live decision.** WHILE the request remains pending, the enrolled consumer shall obtain a positive public validation verdict with fresh authority and latest-attempt checks in the actual producing job.
- **R9 · Retention.** WHEN the hosted run ends, the maintainer shall record an auditable, redacted receipt for every attempt including failures and final cleanup.
- **R11 · Stop.** IF any required proof, final job success or verified cleanup is missing, THEN the maintainer shall keep Story 3.9 blocked with the specific failure.
- **R9 · Handoff.** ONLY AFTER a successful live decision, the maintainer shall deliver the verified receipt for a separate Story 3.9 closure check.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. The [epic decisions](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#candidate-qualification) apply throughout.
- Follow the [GitHub checklist](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#github-settings-and-human-actions). Re-read live state before use. Planning grants no dispatch, publication, credential, PR merge, release or settings authority.
- Preserve the 6.25.0 adoption record. If changed binaries or workflows require a successor, use the existing separately authorized upstream release, reference qualification, Platform acceptance and managed pin delivery processes **after** the missing capabilities exist. Verify generated locks, exact-source checks for changed inputs and all three authenticated records for the actual executor before the candidate. A fixture, unpublished local tool or older tuple cannot fill a gap.
- For the first demonstration stay on `main` and use a genuine release-authority decision through `workflow_dispatch` at its exact commit. No invented dispatch input, implicit publication or merge credit. If no such pending decision is authorized, stop. A PR decision needs a separate fresh run and a recheck at merge. Preserve all existing release, publication and staging controls.
- Retain the protected issuance via its authenticated reference. Keep bearer credentials, fresh tokens, private keys, raw logs and private handoff files out of the evidence. Re-reading a receipt audits the original verdict only.

## Verification

| Case | Input | Required observation |
| --- | --- | --- |
| R9, R11 · Preflight | Read back settings, resolved workflow references and approved source hashes, verified tool records, caller digest, package profile and load matrix. | Reconcile the selected design with delivered commits, including every approved change. Reject drift from the final reviewed inputs. Missing review protection, ambiguous authority or changed bytes stop before acceptance. |
| R3, R10 · Hosted run | Observe the isolated tier and the exact selected package invocation. | Record actual runner, run, attempt, job, owner, environment, readiness, synthetic isolation, startup tasks, deadlines, durations and required IDs. All required tests executed, completed and passed once, with zero failed or skipped. |
| R5, R16 · Producer comparison | Compare each candidate artifact and each pinned dependency with the approved matrix and observed loads. | Every candidate body has exact Release origin. The reader, composed host, services, generic McpCli and test loads match all expected hashes. Retain the protected aggregate and full per-ID map. |
| R9, R11 · Public verdict | Invoke validation in the enrolled consumer before the dispatch completes. Inspect the final Actions conclusion and cleanup receipt afterwards. | Positive verdict for the latest pending attempt, successful blocking job and workflow, no reuse, verified termination and cleanup with zero leftovers. No later superseding attempt. |
| R5, R11 · Controls | Retain rejection results for missing or substituted identity, wrong revision, stale attempt, missing qualification, skipped required test and baseline evidence. | Each control identifies the failure. Use isolated negative fixtures where needed. Only the live positive attempt counts for acceptance. |

### Live commands

Use the approved installed CLI and the protected workflow’s resolved paths. Require successful exit and an explicit positive verdict. The finalizer must still run after any failure. Supply the verified request from outside the checkout. Preserve the original descriptor before cleanup. Validate against that snapshot and the terminal result with the independently retained proof available to the gate. The commands belong in the enrolled job only.

```bash
dotnet hexalith-module test --manifest "$OWNER_MANIFEST" --mode package \
  --profile "$APPROVED_PROFILE" --candidate-request "$ISSUANCE" \
  --ci-owner-receipt "$OWNER_RECEIPT"
dotnet hexalith-module validate-result --candidate-request "$ISSUANCE" \
  --environment "$ORIGINAL_DESCRIPTOR" --result "$TERMINAL_RESULT" --output json
```

### Closure receipt

Record the repository and full SHAs for owner, Builds, Platform and caller, tool manifest digest, policy, decision kind and ID, target, OIDC verification outcome, environment/review reference, GitHub run and attempt URLs, job identity, artifact IDs and SHA-256 digests. Include the descriptor, result, suite and tool evidence references, producer comparison, cleanup and stable refusal records.

Keep the receipt with this story. Hand it to Story 3.9 for the [original acceptance check](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#candidate-qualification). Do not change the earlier result or close Story 3.9 from this ticket.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [blocked candidate result](story-prove-candidate-artifact-identity-in-ci-evidence-result.md#consumer-decision).
- Policy — [acceptance and rejection examples](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md#acceptance-and-rejection-examples).
- Protocol — [live validation](../../../../../docs/contracts/test-environment-v1.md#candidate-selection-and-acceptance-enforcement).
- Original scope — [Story 3.9 acceptance criteria](../../../archive-v6/epics.md#story-39-prove-candidate-artifact-identity-in-ci-evidence) and [adoption evidence](story-prove-candidate-artifact-identity-in-ci-evidence-result.md#platform-adoption-evidence).

## Notes

- High risk. A false positive would authorize the wrong candidate. Also have the evidence verifier independently retrieve the retained artifact IDs and compare their digests after CI cleanup without reopening the decision.
- Story 3.15 retained HXP301 under the AD-20 exception. Before enabling the CiCd caller, verify deployment and review visibility with the scoped token, approval comment `candidate-policy RUN_ID/ATTEMPT`, rootless worker isolation and independent proof inputs. Require RecheckMergeAsync at merge before PR opt-in.
- On 2026-12-27 the owner approved the [Story 3.16 trust design](story-authenticate-all-three-qualifications-of-the-executing-tool-result.md#authority-and-owner-decision). Verify the delivered revisions, key pins, cross-repository reads and fresh records before use. Separate authorization remains necessary for live actions and the specific attempt.
- Use eng/candidate-consumer/README.md#story-318-handoff and comparison.v1.json with the Builds candidate-observations-v1.json vector. Require fresh Suite pins and protected first-outcome capture before validate-result. Historical McpCli lacks a separate process-map snapshot. No live authority from 3.17.
