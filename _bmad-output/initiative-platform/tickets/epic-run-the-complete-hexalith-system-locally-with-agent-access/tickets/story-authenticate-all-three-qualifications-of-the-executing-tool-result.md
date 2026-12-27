---
title: "Authenticate all three qualifications of the executing tool"
ticket: 16
status: built
interactive: true
review: medium
baseline_revision: "0765fc3d40b62c146fce2268a9d6a51e8a44877b"
---

# Story 3.16 offline result

**Built offline on 2026-12-27.** The public validator authenticated three independently signed records against the original executor. It reached the suite, inventory and producer checks, then refused complete fixture documents with HXP301 `candidate-observation-authentication-unavailable`. [Story 3.17](story-verify-required-tests-and-measured-candidate-artifacts.md) owns that remaining check. [Story 3.18](story-enroll-one-consumer-and-prove-a-live-candidate-decision.md) requires live evidence. [Story 3.9](story-prove-candidate-artifact-identity-in-ci-evidence-result.md) stays blocked.

Platform and sibling Builds remain on main. The Builds baseline was `96db0e89c6733fbc920c36e3dd36e2fdbd9d2939`. This work preserves existing local changes, [3.14](story-run-the-dedicated-suite-through-one-candidate-mapping-result.md), [3.15](story-authenticate-the-issuer-and-opt-in-candidate-workflow-result.md), both v1 contracts, protected workflows, ordinary CI, attachment rules and the 6.25.1 pins. No commit, push, publication, workflow dispatch, settings change or enrollment.

## Authority and owner decision

The [issuer guide and refusal matrix](../../../../../eng/tool-qualification/README.md) specify the three commands, report inputs, trust pins, wire encoding and [public interoperability vector](../../../../../../builds/test/fixtures/module/tool-qualification-v1.json). Each producer checks its own evidence. Platform checks all earlier signed prerequisites. The runner and validator each resolve the three records against an independently provisioned read-only policy and original ZIPs. They check the current publication index before and after each resolution. If any record fails, the runner credits none of the three. The index is [empty](../../../../../eng/tool-qualification/active.v1.json).

**Owner approval · 2026-12-27.** The owner approved the three protected issuer workflows, separate signing custody and public key pins, protected report collection, read-only trust provisioning for the executor and validator, and cross-repository read access as described in the issuer guide.

For Story 3.18, verify the exact delivered workflow revisions and key pins, confirm read access from the authorized hosts and obtain fresh records for the delivered binaries and accepted tuple. The approval covers the design. Live enrollment, GitHub settings changes, publication and dispatch remain outside this authorization. The owner must review the specific live attempt separately.

[Story 1.9](../../epic-develop-a-module-against-its-minimum-environment/tickets/story-ratify-and-pin-the-first-platform-accepted-tool-version-plan.md) first accepted 4.33.0. [Story 2.10](../../epic-test-modules-against-real-services-locally-and-in-ci/tickets/story-qualify-the-runner-lifecycle-on-the-reference-composition-plan.md) used 6.10.0 for nine local cases, 6.24.3 for hosted success, 6.23.4 and 6.23.2 for failure and 4.44.13 for cancellation. Parties remains a released reference only. The 6.25.0 adoption receipt and 544 Platform tests with `candidateAcceptance=false` confer no successor credit.

## Verification & AC Proof

P denotes [Platform issuers](../../../../../eng/tool-qualification/), B denotes [Builds issuer code](../../../../../../builds/Tools/tool-qualification/), T denotes [Builds Tooling](../../../../../../builds/src/libraries/Hexalith.Builds.Tooling/) and X denotes [Builds module tests](../../../../../../builds/test/Hexalith.Builds.Module.Tests/). Matrix denotes [ValidateResultAuthenticatesOriginalExecutorAsync](../../../../../../builds/test/Hexalith.Builds.Module.Tests/CandidateRunnerTests.Qualification.cs#L56). It calls the public `validate-result` command with an isolated file provider and HTTP transport.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R10 · Measurement | T/Runtime/ModuleCommandExecutionService.cs:179, T/TestEnvironment/ExecutingToolIdentity.cs:36 | CaptureUsesActualVersionAndTwoNamedExecutingBinaries, HashFailureRefusesBeforeProvisioningAsync | Measured both assemblies in ordinal order. Failed measurement prevented provisioning. |
| R9 · Adoption | B/adopt.py:9, B/qualification.py:198 | P/test_records.py test_chain, test_report_substitution | Checked CI, source, workflow bytes and mandatory test results. Refused missing cases, altered reports and failed conformance. |
| R9 · Integration | P/platform_records.py:64,84,145 | test_chain, test_local_hold_and_hosted_cleanup, test_report_substitution | Nine local and four hosted fixture scenarios passed their expected outcomes. Wrong reference, hold, cleanup, timeout and changed archive refused. |
| R9 · Acceptance | P/platform_records.py:219,240 | test_chain, test_unsupported_generation, test_different_dispatched_tuple_source, test_release_member_substitution, test_registration_transport | Checked release markers, original and published package members, catalog, range, tuple source and prior records. Substitutions refused. |
| R11 · Authenticity | T/CandidatePolicy/ToolQualification.cs:96,133 | Matrix, test_rejects_small_rsa_key | Wrong origin, signer, workflow path or bytes, source, run attempt, conclusion, archive or ID refused. |
| R10 · Applicability | T/Runtime/ModuleCommandExecutionService.cs:1409, T/TestEnvironment/ExecutingToolIdentity.cs:72 | DescriptorAndTerminalWritersPreserveSameIssuedCandidateAsync, Matrix | Three distinct digests bound to the policy, measured version and manifest. Catalog and Platform gitlink substitutions refused. |
| R10 · Preservation | T/TestEnvironment/TestResultWriter.cs:456 | PartialStartupPreservesIssuedBindingsAndSequenceAsync | Partial startup and cleanup retry preserved the original binding. Changed reference refused. |
| R11 · Recheck | T/CandidatePolicy/CandidatePolicyValidator.cs:73, T/CandidatePolicy/ToolQualification.cs:55,77 | Matrix original, revoked, superseded | Original executor verified after its files disappeared. Later status changes refused. |
| R11 · Refusal | T/CandidatePolicy/CandidatePolicyValidator.cs:77,85,119 | Matrix, CompleteFixtureStillRequiresAuthenticToolQualificationAsync | HXP301 for missing, ambiguous or self-asserted authority. Complete authenticated tool proof reached the remaining refusal. |
| C1 | B/qualification.py:71, P/platform_records.py:145 | test_chain, governed-provenance tests | Separate issuer keys and workflow purposes. Candidate could not act as the reference. |
| C2 | T/CandidatePolicy/ToolQualification.cs:34, T/CandidatePolicy/CandidatePolicyValidator.cs:119 | DescriptorWithoutCandidateRequestIsBaselineOnlyAsync, attachment and contract tests | Baselines retained diagnostic scope. No new attachment qualification requirement. |
| R9, R10 · Positive | X/ToolQualificationFixture.cs:38, X/CandidateRunnerTests.cs:220 | Matrix original, suite, inventory, producer, aggregate | Python and C# reproduced the same digest. The tool check passed. Missing downstream evidence triggered the specific remaining checks. |
| R11 · Substitution | X/CandidateRunnerTests.Qualification.cs:56 | Matrix cli, tooling, swapped, policy, scope, release, signer | Either changed binary at the same version refused. A different authority, purpose, policy, release or scope refused. |
| R10, R11 · Independence | X/CandidateRunnerTests.cs:172, X/CandidateRunnerTests.Qualification.cs:56 | Matrix adoption-only, missing roles, duplicate, redirect, revoked, superseded | Owner approval and submitted references gave no credit. Changed authority invalidated the earlier capture. |
| R9 · Bootstrap | B/qualification.py:182,198 | test_chain, all three production commands without provisioned inputs | No acceptance issued before integration, after revocation or from a candidate result. Unprovisioned commands refused without output. |

## Checks and limits

- Used `TMPDIR="$HOME/.cache" run-with-temp` and disposable copies. An initial run under an unrelated parent Git directory failed workspace discovery. The clean parent removed that interference.
- Built `dotnet build test/Hexalith.Builds.Module.Tests -m:2 -p:Version=6.99.1 -p:InformationalVersion=6.99.1` with zero warnings and errors. Ran the resulting DLL with `-parallelMode none` and repeated `-class Hexalith.Builds.ModuleTool.Tests.<class>` arguments. The 12 classes were CandidateRunnerTests, CandidateArtifactTests, CandidatePolicyTests, MemoriesCandidateTests, ExecutingToolIdentityTests, TestEnvironmentContractReaderTests, TestEnvironmentProvisioningTests, TestResultCombinationTests, TestResultWriterTests, AttachAdmissionTests, AttachedSuiteExecutionTests and PlannedAttachedSuiteExecutionTests. All 769 passed without skips. A separate 7.1.2 validator build passed 150 tests in CandidateRunnerTests, ExecutingToolIdentityTests and TestResultWriterTests with the 6.99.1 vector. Both versions are synthetic.
- Ran `python3 -B -m unittest discover -s <directory>` for P (8), `tests/contracts` (4), `eng/lifecycle-qualification` (66), Builds `Github/governed-provenance/tests` (99) and `Github/run-module-integration/tests` (85). Ran `python3 -B -m unittest discover -s eng -p 'test_builds_*.py'` (48) and `python3 -B eng/verify-platform-pins.py`. All passed. The integration harness emitted a subprocess ResourceWarning. The process exited.
- A separate disposable producer run replaced both vector binaries with the compiled 6.99.1 Debug assemblies, rebuilt the fixture archive and reports, and ran all three issuers. All three signed `sha256:79dd940b81ba033210ab704dbaaf1d7006c2beade757de3c58014851e36edf1a`. This was local measurement only.
- The synthetic producer tests use isolated API responses and substitute the NuGet signature subprocess. The production signature check separately passed against the cached signed 6.25.0 package with offline certificate revocation checks. The unconfigured CLI returned HXP301 `issuer-not-enrolled`.

## Review

Medium, two independent reviewers for the producer and validator changes and their shared boundary. Fixed the Platform gitlink substitution reproduced through the validator, conformance and lifecycle report checks, release and tuple source checks, supported generation and signer validation. No rejected findings. Offline checks passed. **NOT VERIFIED** on hosted infrastructure are the protected mounting and read permissions, live roles and signing custody, fresh lifecycle and release evidence for the delivered executor, and candidate acceptance.
