---
title: "Authenticate the issuer and opt-in candidate workflow"
ticket: 15
status: built
interactive: true
review: medium
baseline_revision: "a54cba6b066a9564f3b6e71504a6af532e8943a5"
---

# Story 3.15 offline result

**Built offline on 2026-12-27.** The signed PR and dispatch fixtures selected the exact candidate. The final gate authenticated a second consumer proof, then refused unavailable independent qualification. [Story 3.9](story-prove-candidate-artifact-identity-in-ci-evidence-result.md) stays blocked. [Story 3.14](story-run-the-dedicated-suite-through-one-candidate-mapping-result.md) remains local service evidence only.

## Owner decision and handoff

The owner approved an exception to CiCd AD-20 and Story 27-1 before implementation. CiCd retains HXP301, both reusable workflows and their governed helpers through legacy deletion. The active retirement entry (271), module inventory, architecture and both owners’ guidance record this decision. CiCd controls the opt-in caller and the managed release pin. Builds independently resolves the immutable tag and authenticates enrollment from its exact workflow commit. No repository is enrolled.

The owner authorized work on main with the existing local changes and no commits. I made no commit, push, settings change, publication, dispatch, enrollment, gitlink or package change. During the work, concurrent commits captured parts of the implementation in Builds `96db0e89c` and CiCd `9400b3c1`. Platform `537908bb` and `e03089e8` independently advanced the checkout to Builds 6.25.1. I preserved those changes. The offline checks cover working files including later edits. No commit alone represents the verified set.

## Verification & AC Proof

Paths below refer to the sibling Builds and CiCd repositories. In Builds, G denotes `Github/governed-provenance`, T denotes `src/libraries/Hexalith.Builds.Tooling` and Gate denotes `T/CandidatePolicy/CandidateGateClient.cs`.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R9 · Delivery | CiCd `tools/render.py:711`, `tools/check_global.py:213`, `templates/.github/workflows/candidate.yml.j2:1` | `test_candidate_caller_requires_independent_opt_in`, cross-repository render | Explicit module opt-in produced a separate exact-tag caller. Ordinary bytes stayed identical. Unsupported and overridden pins refused. |
| R11 · Trust | `G/candidate_authority.py:92`, Gate:463 | `test_signed_consumer_bootstrap_requires_the_distinct_job`, `CallerWorkflowSubstitutionsRefuseAsync` | Both roles checked the workflow commit and complete caller. Wrong job, mutable release and caller drift refused. |
| R11 · Approval | `G/candidate_authority.py:130`, Gate:484 | `RefusesAmbiguousAttemptAsync`, `test_signed_issuer_refusals` | Required enrolled reviewer, protected branches, exact attempt, gated job and deployment. Missing, stale, rejected or ambiguous approval refused. |
| R11 · Issuance | `G/candidate_policy.py:98`, `G/candidate_authority.py:54` | `IssuanceAuthenticationRefusesSubstitutionsAsync`, `SigningKeyRejectionRemainsAuthenticationFailureAsync` | RS256 fixtures bound the raw payload digest. Altered key, signature, claims or audience failed. |
| R11 · Consumer | Gate:116, `T/CandidatePolicy/CandidatePolicyValidator.cs:61` | `ConsumerProofBindsEveryExecutionClaimAsync`, `CompleteFixtureStillRequiresAuthenticToolQualificationAsync` | Fresh nonce and decision proof required at both boundaries. Replay failed even with incomplete suite evidence. |
| R5 · Merge | Gate:325, Gate:99 | `PrMergeRequiresSignedMergeContextAndApiHeadAsync`, `MergeRechecksSuccessfulAttemptAndExactPairAsync` | Only the current signed merge with ordered base and head qualified for selection. Changed state failed the merge recheck. |
| R5 · Release | `G/candidate_policy.py:86`, Gate:386 | `test_release_dispatch_independent_exact_revision`, `ReleaseDispatchRequiresMainAsync` | Only the enrolled actor and exact committed main dispatch matched. |
| R11 · Freshness | Gate:337 | `test_reopen_after_request_refuses`, `NewReleaseDispatchRequiresFreshDecisionAsync` | Reopen invalidated the earlier request. A new decision at identical bytes got a new identity. |
| R11 · Retry | `G/candidate_policy.py:47`, Gate:416 | `RetryKeepsDecisionAndSupersedesEarlierPassingAttemptAsync` | Request ID persisted. Both producer IDs changed with the GitHub attempt. |
| R11 · Supersession | Gate:367, `T/Runtime/ModuleCommandExecutionService.cs:1407` | `IncompleteWorkflowPaginationRefusesAsync`, `ValidateResultCommandRefetchesSupersedingAttemptAsync` | Missing history or a successor blocked the earlier result regardless of conclusion. |
| R11 · Lineage | `T/CandidatePolicy/CandidatePolicyValidator.cs:109` | `PassingLabelCannotOverrideMissingOrMismatchedProofAsync`, `PublicValidatorNamesRawPolicyViolationsAsync` | Missing or foreign producers, decisions and reuse failed. |
| R10 · Binding | `T/CandidatePolicy/CandidatePolicyValidator.cs:109` | `DescriptorAndTerminalWritersPreserveSameIssuedCandidateAsync` | Both v1 documents kept the same issued candidate, attempt, job and decision with empty reuse lineage. |
| R9 · Isolation | `.github/workflows/candidate-consumer.yml:30`, `G/candidate_worker.py:75`, `T/Runtime/CompositionEngine.cs:2744` | `test_isolated_failure_no_credential_or_owner`, `PublicCandidateCommandRefusesReplayAndInvalidGitInputsAsync` | Failure prevented allocation. A second state directory could not reuse the run. Synthetic credentials stayed out of test environment variables. |
| R9 · Cleanup | `.github/workflows/candidate-consumer.yml:174`, `G/candidate_worker.py:50` | `test_one_invocation_real_supervisor_and_retryable_exact_down`, integration lifecycle suite | Exact owner down ran twice. Cancellation, timeout and missing receipt cases preserved the first outcome. Reports retained only leftover counts. |
| R11 · Refusal | Gate:246, `T/CandidatePolicy/CandidatePolicyValidator.cs:90` | `CompleteFixtureStillRequiresAuthenticToolQualificationAsync`, CLI pipe check | HXP301 denied forged or absent authority. Complete signed fixtures reached `tool-qualification-authentication-unavailable`. |
| C1 | CiCd `docs/candidate-policy.md:3`, Builds `G/governed_provenance.py:425` | `render.py --check`, closure collector, ticket lookup 1.271 | Existing render unchanged. Retained both workflows, with four issuer and eleven consumer helper inputs. |
| C2 | `T/CandidatePolicy/CandidatePolicyValidator.cs:96` | `DescriptorAndTerminalWritersPreserveSameIssuedCandidateAsync`, Platform contracts | No qualification credit. Attachment semantics, ordinary CI and existing publication gates stayed separate. |
| R9 · Render | CiCd `tools/check_global.py:302` | `actionlint` and offline global document validation | Both reusable files and both caller variants passed. Only dedicated jobs request candidate authority. |
| R5, R11 · Authority | Gate:116, Gate:484 | `LocalReplayAndUnapprovedConsumerProofRefuseAsync`, `ExecutionUsesRealHostedRunnerLabelsAsync` | Copied environment, saved JSON, wrong runner and consumer-only retry refused. |
| R5, R11 · Source | `G/candidate_workspace.py:48`, Gate:353 | `test_direct_reference_must_be_clean_even_for_ignored_inputs`, public command source cases | Dirty, ignored and nested inputs, wrong revision and incorrect parents refused. |
| R10, R11 · Race | Gate:99, Gate:367 | `AttemptIssuanceRaceIsRecheckedAsync`, `SuccessorHistoryTraversesFullPageAndTerminalPageAsync` | Re-read the current decision before allocation, verdict and simulated merge. Older attempts stayed ineligible. |
| R9 · Finalization | `G/candidate_consumer.py:97`, `Github/run-module-integration/run_module_integration.py:969` | `PartialStartupPreservesIssuedBindingsAndSequenceAsync`, `test_interrupted_execution_keeps_first_outcome_and_only_leftover_counts` | A failed cleanup stays retryable and blocks validation. No attachment was requested. Existing withdrawal and cleanup order stayed intact. |

## Executed checks

- Builds at initial `03c4106ee` with pre-existing 3.14 work. Built a disposable copy of `test/Hexalith.Builds.Module.Tests` with `dotnet build -m:3 -p:Version=6.25.0`. The candidate and Memories candidate xUnit filters passed 190 tests with zero skips. The compiled CLI consumed the single-use pipe and refused a duplicate field without printing the sentinel.
- Builds `python3 -B -m unittest discover -s Github/governed-provenance/tests` passed 99 tests. The same command for `Github/run-module-integration/tests` passed 85.
- CiCd at initial `fb7e972d`. Ran `uv run --offline --locked --script --python 3.12 tools/tests/test_render.py` with 65 passes and `tools/render.py --check` with no drift. A disposable tag fixture used the actual Builds workflows and caller bytes with synthetic PR and dispatch enrollment. Both passed document validation and lint.
- Platform `python3 -B -m unittest discover -s tests/contracts` passed four tests. `python3 -B eng/verify-platform-pins.py` passed on the concurrent checkout. Scoped whitespace checks passed.

## Review

Medium review covered delivery, workflow isolation and the gate independently. Accepted all findings. Corrected duplicate release configuration, job permissions and topology, incomplete PR history, branch restrictions, proof ordering, merge-time revalidation, producer byte preservation and separation of worker and validator. Targeted regressions and the suites above passed. No rejected findings.

**NOT VERIFIED live.** Hosted environment and deployment API visibility under the four allowed permissions, rootless Docker provisioning, actual merge integration and live suite, producer and tool qualification remain open. No hosted service run or authenticated global audit ran. The future issuer requires the reviewer comment `candidate-policy RUN_ID/ATTEMPT` on each approval. The prior review cannot authorize a retry. The [enrollment ticket](story-enroll-one-consumer-and-prove-a-live-candidate-decision.md) records these prerequisites. Do not broaden permissions to make a missing observation pass.
