---
title: "Verify required tests and measured candidate artifacts"
ticket: 17
status: built
interactive: true
review: medium
baseline_revision: "298e50017d4a195be0e3a94f5511cf2e695bdbce"
---

# Story 3.17 offline result

**Built offline on 2026-12-28.** One authenticated fixture passed the public command after [3.16](story-authenticate-all-three-qualifications-of-the-executing-tool-result.md) rechecked the three original executor authorities. All 70 negative variants refused. [Story 3.9](story-prove-candidate-artifact-identity-in-ci-evidence-result.md) remains blocked. Only [3.18](story-enroll-one-consumer-and-prove-a-live-candidate-decision.md) can supply live proof after separate authorization.

Both local branches use `feat/verify-candidate-evidence`. Hexalith.Builds started at `1d72b6423af72badf922eec5fa673f1051e550dd` and delivered `70cc26f58f31ba71506aeea4687ae30ca3558a9e`. No push, publication, enrollment, CI dispatch, GitHub configuration change, lock update or gitlink change.

## Verification & AC Proof

Paths below use the Builds tooling root `src/libraries/Hexalith.Builds.Tooling`, its CandidatePolicy, Runtime and TestEnvironment directories, and `Github/governed-provenance`. The public matrix is `test/Hexalith.Builds.Module.Tests/CandidateRunnerTests.Qualification.cs:26–296`. Its authority transports use offline test fixtures. Platform owns the image producer and comparison.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R10 · Declaration | ModuleCommandExecutionService.cs:1434, TestEnvironmentDescriptorWriter.cs:202, CandidateSuite.cs:37,193 | DigestsMatchIndependentPlatformVector, public matrix | Ordered, unique nonempty facts and approved manifest, project, sources, selector and binary pins. Empty, duplicate and incomplete enrollments refused. |
| R3 · Execution | CandidateSuite.cs:83,121, CandidateLoadObserver.cs:245 | CandidateArtifactTests.cs:200–310, public matrix | Real Linux MTP launch matched measured argv and files. Changed filter, extra source, entry, settings or absent execution budget refused. |
| R10 · Results | SelectedNativeTestReport.cs:31,149,444, CandidateSuite.cs:242 | RequiresMeasuredNativeResults, MapsServicesAndToolsAndPacksHostLibrariesAsync | Joined definitions, results, execution IDs and exact methods before redaction. Wrong codeBase, changed class split, duplicate, summary mismatch and replacement failed. |
| R10 · Snapshot | NativeTestExecutor.cs:818,971, CompositionEngine.cs:954,988 | InterruptedCaptureRetainsOriginalWithoutCompletionAsync, PartialStartupPreservesIssuedBindingsAndSequenceAsync | Startup lacked invented loads and completion. Cancellation and timeout retained declaration and one earlier load through cleanup. No pass envelope. |
| R9 · Independence | TestResultWriter.cs:242, candidate_worker.py:109, candidate_consumer.py:70,91,103 | test_candidate_consumer, public matrix | Per-attempt authenticated first record survived controller handoff. Wrong key, replay, changed producer and lost authority refused. |
| R5 · Origin | CandidateRelease.cs:145,287, CandidateArtifactMap.cs:165, PlatformReleasedImages.cs:62,112 | CandidateArtifactTests, PlatformPartiesPackageEntryTests image methods | Release production, private SHA-512, assembly SHA-256 and image index/manifest/config/loaded ID checked. Same-version archive and DLL substitutions refused. |
| R5 · Consumption | MemoriesCandidate.cs:112, CandidatePolicyValidator.cs:303, CandidateObservation.cs:143 | Public matrix, test_compare.py | 25 assemblies, 75 required pairs, nine processes. Missing reader, gateway, service, test or client and changed roles or pins refused. |
| R16 · Client | PlatformManifestCommand.cs:282, CandidateLoadObserver.cs:111,229 | CandidateArtifactTests, frozen-client, entry-pin | Required exact private discovery path, modules --strict, launched PID and pinned bytes. Missing PID and substituted client refused. |
| R9 · Verdict | CandidatePolicyValidator.cs:62–124, CandidateObservation.cs:96 | Public matrix, test_controller_rechecks_original_before_validation | Fresh decision, independent aggregate, exact per-ID hashes, original bindings and report hash required together. |
| R11 · Refusal | CandidatePolicyValidator.cs:398,551, candidate_consumer.py:250 | Public matrix, test_named_producer_refusal | HXP301 retained the named condition and known safe IDs. Missing testId returned contract-invalid. |
| C1 | PlatformReleasedImages.cs:112, CandidateObservation.cs:96 | verify-platform-pins.py, contract tests, diff inspection | Platform supplied measured images. Builds owned selection, execution, custody and validation. v1 files, workflows and owner behavior unchanged. |
| C2 | [comparison](../../../../../eng/candidate-consumer/comparison.v1.json), compare.py:127 | compare.py piped to cmp, DescriptorWithoutCandidateRequestIsBaselineOnlyAsync | Reproduced historical report with candidateAcceptance=false. A no-request run remained baseline-only. |
| R3, R10 · Required set | CandidateSuite.cs:193,242, CandidateRunnerTests.Observations.cs:25 | Public original, Python vector, real MTP smoke | Fixture required = executed = completed = passed = 2, failed = skipped = 0. Independent single-fact smoke passed. |
| R10, R11 · Negative suite | CandidateRunnerTests.Observations.cs:53, CandidatePolicyValidator.cs:398 | Public matrix, interruption and attached execution tests | Empty, duplicate, missing, extra, skipped, failed, replaced, wrong selector/configuration, foreign report and missing completion rejected. Withdrawals kept attachment semantics. |
| R5, R16 · Loads | CandidateLoadObserver.cs:82, CandidateArtifactMap.cs:165 | test_every_consumer_is_indispensable, public matrix, CandidateArtifactTests | Removed each of 75 pairs in each historical run. All 150 mutations refused. The offline process test distinguished preflight from execution. Last profile could not omit a required earlier consumer. |
| R9, R11 · Retention | CandidateObservation.cs:96, candidate_consumer.py:103 | both-suite, both-dll, foreign-aggregate, member, extra-member, replay, controller tests | Consistent rewrites and isolated substitutions failed. Original capture remained separate from submitted evidence. |
| R9 · End to end | CandidateRunnerTests.Qualification.cs:296 | ValidateResultAuthenticatesOriginalExecutorAsync | Exit 0 and validated once. Removing each tool role, suite, inventory, producer, digest or capture denied acceptance. Baseline refused. |

## Checks and limits

Ran in disposable `run-with-temp` workspaces with local sources only. Builds used .NET 11.0.101, the local NuGet cache and test version 6.99.1. `dotnet build test/Hexalith.Builds.Module.Tests -m:3 -p:Version=6.99.1 -p:InformationalVersion=6.99.1 -p:RestoreSources="$HOME/.nuget/packages"` completed with zero warnings and errors. The test DLL ran with `-parallelMode none` and `-class Hexalith.Builds.ModuleTool.Tests.<class>` per class.

- Builds passed 919/919 for `CandidateRunnerTests`, `CandidateArtifactTests`, `CandidatePolicyTests`, `MemoriesCandidateTests`, `ExecutingToolIdentityTests`, `TestEnvironmentContractReaderTests`, `TestEnvironmentProvisioningTests`, `TestResultCombinationTests`, `TestResultWriterTests`, `AttachAdmissionTests`, `AttachedSuiteExecutionTests`, `PlannedAttachedSuiteExecutionTests`, `NativeTestExecutorTests`, `NativeTestReportLoaderTests`, `NativeTestReportRedactorTests`.
- Builds passed 368/368 for `TestEnvironmentProvisioningReviewTests`, `CompositionProcessTests`, `SelectedRoutingCatalogSnapshotTests`, `CiRunLifecycleTests`, `LocalRunLifecycleTests`, `LocalRunLifecycleReviewTests`, `NativeMetadataPublicationTests`, `NativeEndpointCredentialTests`, `PersistedProfileNativeTestsTests`, `CompositionNativeProcessDiscoveryTests`, `PlatformManifestCommandTests`, `CompositionEngineTests`.
- Platform Release at the current Builds gitlink could not restore Parties.Contracts and Parties.EventStoreExtensions 4.2.1 or Memories.EventStore and Memories.EventStoreExtensions 4.6.0 offline. With the local Builds `v6.25.1` tag source matching the tool pin, `dotnet build tests/Hexalith.Platform.Composition.Tests -c Release` succeeded with 11 existing CS0618 warnings. The three image methods on PlatformPartiesPackageEntryTests plus MemoriesCandidateTests passed 16/16. The broader two-class run passed 16/27 on both baseline and branch. All 11 ChangedFullEntryRefusesBeforeEffectsAsync variants failed before exercising the changed code. Ten lacked the published seed. The production variant required gitlink EventStore 8.1.0 and observed 8.0.0. **NOT VERIFIED** with the exact current dependency set.
- `python3 -B -m unittest discover -s <directory>` passed for Platform `tests/contracts` (4), `eng/tool-qualification` (8), `eng/lifecycle-qualification` (66), Builds `Github/governed-provenance/tests` (103) and `Github/run-module-integration/tests` (85). The latter emitted subprocess and file ResourceWarnings. The identified process exited. Platform `eng` with `-p 'test_builds_*.py'` passed 48, `eng/candidate-consumer` with `-p test_compare.py` passed 4, and `python3 -B eng/verify-platform-pins.py` passed. Legacy test_replay.ReplayTests.setUpClass refused HEAD at the AI.Tools gitlink as designed. All 16 replay tests passed at the recorded Platform revision `6a870ca208faadc75623bfa2de8e7d0ddb3ca3d1`. Total Python checks passed across these scopes and revisions was 334.
- `git diff --cached --check` and `npx --no-install --ignore-scripts commitlint --verbose` passed in both repositories. Local logs are under `$HOME/platform-story317-checks`.

## Review

Medium. Three independent two-pass reviews covered runtime and process measurement, gate and fixture validation, controller custody and shared callers. Reproduced the missing testId exception, incorrect entry name, missing task and deadline, preflight command shape, changed class/method split, stale configuration, incomplete sources and generic controller refusal. Fixed these issues. Replaced the initial console report fixture with a real xUnit MTP build, separated preflight and live observations, and kept deadline checks through post-stop hashing. The first nonzero outcome precedes inspection, so it cannot acquire later completion. No rejected findings or omitted review assignments.

## Story 3.18

Use the [handoff and exact validation command](../../../../../eng/candidate-consumer/README.md#story-318-handoff), [matrix and digests](../../../../../eng/candidate-consumer/comparison.v1.json) and Builds `test/fixtures/module/candidate-observations-v1.json`. Both historical observers matched 75/75. The extra process maps lack McpCli. Require fresh evidence from the reviewed sources for every process, both image receipts and the three tool authorities. Keep the controller key outside retained artifacts.

**Ruling** — Use a per-attempt controller key and separately approved executable and runtime file pins for the dedicated package suite. This binds the first outcome to reviewed inputs. Different builds or changed fixture settings require fresh independent measurements.

**NOT VERIFIED** on hosted infrastructure are controller separation, protected provisioning, the full delivered services and their cleanup, live tool qualifications, enrollment, workflow conclusion and candidate acceptance. Offline fixtures confer no qualification credit.
