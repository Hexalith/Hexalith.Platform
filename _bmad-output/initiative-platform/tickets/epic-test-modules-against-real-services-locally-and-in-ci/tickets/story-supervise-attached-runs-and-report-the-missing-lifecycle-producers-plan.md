---
ticket: 11
status: "done"
type: "feature"
v6_key: "2-11-supervise-attached-runs-and-report-the-missing-lifecycle-pr"
v6_source: "_bmad-output/implementation-artifacts/spec-2-11-complete-the-parties-lifecycle-caller.md"
baseline_revision: "34dfbcb9a584fd0c3a71d449c75e8e290b9c47bb"
v6_record_status: "done"
title: '2.11 (part 3) Complete the Parties lifecycle caller'
created: '2026-11-11'
baseline_commit: '34dfbcb9a584fd0c3a71d449c75e8e290b9c47bb'
builds_baseline_commit: 'b1681870d0b08a5fe103133214c67fda7a449eb1'
eventstore_baseline_commit: 'b882c1005050aaebfa70618b5a72c1c8be452281'
parties_baseline_commit: 'fc9ea3f3b7b8544f8a8f7b8f7912ceb45489766c'
story_key: '2-11-supervise-attached-runs-and-report-the-missing-lifecycle-pr'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/docs/contracts/test-environment-v1.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The Parties caller lacks required scenarios; real attached suites encounter runner and SDK refusals.

**Approach:** Extend the caller with the runner/SDK prerequisites below.

**Decision (2026-11-11, user):** Include Builds and EventStore prerequisites, including the fixed-port request and attached fixture support, so part 3 covers every scenario.

## Boundaries & Constraints

**Always:** Preserve scenarios, outcomes/deadlines/expiry, retention, private access and withdrawal-before-teardown. Use same-job owners and real services. Keep the ready-artifact/operator-cancel protocol; failure-before-cancellation proves failure preservation. Finalize each owner; retain classified results and report missing proof.

**Never:** Forge claims, replace collisions with metadata locks, duplicate SDK credential guards in Parties, share owner gates or live access observations, change v1 schemas/policy, raise budgets, dispatch workflows, publish packages, update pins or claim Story 2.10 qualification.

## I/O & Edge-Case Matrix

| Scenario | Input/state | Expected behavior | Failure handling |
| --- | --- | --- | --- |
| Collision | Challenger requests a live owner's endpoint port | HXR031 names blocker; owner and unrelated peer preserved | Other errors do not pass |
| Startup timeout | Pause exact Starting AppHost until original finite deadline | Failed startup timing/override preserved; exact cleanup | Missed window fails |
| Failure then cancellation | Durable failed result before operator cancellation | Same first outcome/time after cleanup/retry | No ordinary cancellation credit |
| Owner cancellation | Running attached suite before owner cancellation | Withdrawn; work/access ended before owner teardown | Failed termination/leftovers fail |
| Attached failure | Real attached child intentionally fails | Failed attached result; original owner outcome preserved | Local retention/CI cleanup unchanged |
| Hold expiry | Live attached child reaches original expiry | Withdrawn/hold-expired; terminated work/access; peer survives | Retry cannot renew expiry |
| Invalid handoff | Expired/ended/foreign hold or mismatched snapshot | No fixture clients or qualifying result | Explicit refusal |

</frozen-after-approval>

## Code Map

Paths use repository-relative aliases: B = `references/Hexalith.Builds`, E = `references/Hexalith.EventStore`, P = `references/Hexalith.Parties`; R = `B/src/libraries/Hexalith.Builds.Tooling/Runtime`.

- `R/CompositionPortAllocator.cs` avoids/retries conflicts; the caller needs an explicit resource request.
- `R/NativeTestExecutor.cs:400` refuses routing-required attachments; `R/SelectedRoutingCatalogSnapshot.cs` validates public owner snapshots.
- `E/src/Hexalith.EventStore.Testing/TestEnvironmentDescriptor.cs:25` rejects attached roles.
- `P/scripts/qualify-disposable-ci.py`: reuse journal/gate, PID checks, startup pause, peer inventory and finalizer.
- `P/tests/Hexalith.Parties.Platform.IntegrationTests/NativeDiagnosticBinding.cs`: preserve owner-only diagnostics; attachments use the shared fixture separately.

## Tasks & Acceptance

Dependency order:

- [x] `B/src/libraries/Hexalith.Builds.Module.Cli/ModuleCommandApplication.cs`, `R/ModuleCommandExecutionService.cs`, `R/CompositionEngineOptions.cs`, `R/CompositionEngine.cs`, `R/CompositionPortAllocator.cs`: add optional `--eventstore-port`; validate, claim and bind it. Preserve independent defaults and blockers.
- [x] `R/NativeTestExecutor.cs`, `R/SelectedRoutingCatalogSnapshot.cs`: permit validated immutable routing snapshots for attachments; retain isolated output, owner/environment checks and gate/access-observation refusals.
- [x] `E/src/Hexalith.EventStore.Testing/TestEnvironmentDescriptor.cs`: consume ready attachments only with matching active unexpired holds; bound fixture requests by expiry using existing client cancellation.
- [x] New `P/tests/Hexalith.Parties.Platform.AttachedLifecycleTests/{Hexalith.Parties.Platform.AttachedLifecycleTests.csproj,AttachedLifecycleQualificationTests.cs}`, `P/scripts/render-platform-declaration.py`, `P/module/hexalith.module-manifest.v2.json`, `P/Hexalith.Parties{,.Standalone}.slnx`: declare a separate attached suite using shared clients and bounded real-service reads; wait finitely for controls and publish atomic markers. Exclude it from ordinary solution builds. Preserve owner persistence assertions.
- [x] `P/scripts/qualify-disposable-ci.py`, `P/.github/workflows/ci-lifecycle-qualification.yml`: expose individual cases and extend matrix accounting. Journal attached launches before release; correlate one exact admission with owner/job/profile/lineage, recover without an owner receipt, retain attached results, and reject ambiguous identities. Add separate failure-then-cancellation dispatch.
- [x] `B/test/Hexalith.Builds.Module.Tests/{AttachedSuiteExecutionTests,NativeTestExecutorTests,StartupReadinessTests,CompositionResourceClaimStoreTests}.cs`, `E/tests/Hexalith.EventStore.Testing.Tests/TestEnvironmentDescriptorReaderTests.cs`, `P/tests/ci-lifecycle/`, `P/scripts/test_platform_declaration.py`: cover every matrix row, launch recovery, invalid port/hold, mismatch and cleanup failure.
- [x] `B/README.md`, `E/docs/reference/nuget-packages.md`, `P/docs/ci-lifecycle-qualification.md`, `_bmad-output/implementation-artifacts/evidence/2-11/part-3/README.md`: document usage, exact revisions, checks and release dependencies.

**Acceptance Criteria:**
- Given supported prerequisites, when a case runs, then its real mechanism and contract records are verified; missing evidence fails.
- Given failure/interruption, when finalization runs, then all issued owners receive exact cleanup and unrelated resources survive.

### Review Findings

Code review pass 2 (2026-11-12) of the delivered commits: Builds `b1681870..bfda07ee`, EventStore `b882c100..04e56e1c`, Parties `fc9ea3f3..e35b8c1e` (33 files, 2,579 diff lines). Platform evidence files were left out. All four layers ran with no failures: blind-hunter, edge-case-hunter, verification-gap and acceptance-auditor. They raised 53 findings. Triage produced 2 decision-needed entries (both resolved to patch), 19 patch, 2 defer, and 12 rejected findings. Line anchors refer to the delivered commits.

- [x] [Review][Patch] `--eventstore-port` is claimed but never bound in Platform v2 compositions, so `collision` proves only a claim conflict [src/Hexalith.Platform.Composition/PlatformAppModel.cs:309] (high; verification-gap+edge-case-hunter; decision resolved 2026-11-12: option (a), bind it in v2)
  - In v2, `RunTopology.ComposePlatform` hands the plan to `PlatformAppModel.ComposeRun`. That model registers eventstore with `WithHttpEndpoint(name: "http")` and no port (`src/Hexalith.Platform.Composition/PlatformAppModel.cs:309`). Nothing in v2 reads `plan.Ports.EventStoreHttp`; only the legacy `RunTopology.ConfigureEventStore` path binds it (`RunTopology.cs:110`).
  - Parties uses a v2 manifest. An owner started with `--eventstore-port N` therefore claims and probes N, while EventStore listens on a port Aspire assigns.
  - The challenger's `HXR031` comes from the runner claim store on an unbound plan port, not from "the live owner's EventStore endpoint". The Builds README and the Parties document both claim the live endpoint.
  - `ExplicitPortCommandForwardsAndNamesManagedOwnerAsync` only covers a v1 manifest with a fake AppHost.
  - Frozen matrix row: "Challenger requests a live owner's endpoint port"; Never: "replace collisions with metadata locks".
  - Options:
    - (a) Bind eventstore HTTP to `plan.Ports.EventStoreHttp` in `PlatformAppModel` when a run plan exists. This is a Platform model change, so it needs a Platform release and the Parties model pin.
    - (b) Refuse `--eventstore-port` for v2 with `HXC002` and choose another genuine resource that v2 binds from the plan.
    - (c) Accept the claim-level conflict and correct the README and docs.
- [x] [Review][Patch] The ten-case `matrix` cannot finish inside the unchanged 45-minute qualification job [references/Hexalith.Parties/.github/workflows/ci-lifecycle-qualification.yml:55] (high; blind-hunter+acceptance-auditor+edge-case-hunter; decision resolved 2026-11-12: option (a), raise only this job's `timeout-minutes` to 90. The user confirmed that the frozen "Never raise budgets" covers lifecycle and policy deadlines, not CI wall-clock time)
  - `timeout-minutes: 45` is unchanged (`ci-lifecycle-qualification.yml:55`).
  - Measured in hosted run 42727219072: the whole job took 15.3 minutes, and the four-case matrix step 827 s. Owner startups took 165–230 s.
  - The six added cases cost roughly 40 more minutes:
    - `startup-timeout` waits the 600 s default deadline plus up to 95 s;
    - `collision` and `hold-expiry` each start two owners;
    - every attached case starts its own owner.
  - So `fullMatrixPassed` can never become true. The `always()` finalizer shares the same budget.
  - Options:
    - (a) Raise the job timeout. This is a CI wall-clock change, not a lifecycle deadline, but it touches the frozen "Never raise budgets".
    - (b) Split the matrix across jobs and aggregate the campaign.
    - (c) Treat the per-case dispatches as the qualification route and re-scope `matrix`.
- [x] [Review][Patch] `collision` and `hold-expiry` start their peer only after the owner suite's 240 s bound has begun [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:1394] (high; edge-case-hunter)
  - `LifecycleQualificationTests` cancels itself 240 s after its test starts.
  - `self.start(owner)` returns once the owner is executing. Only then does `self.start('collision-peer')` or `self.start('expiry-peer')` (`:1433`) run a complete peer startup, which took 165–230 s in hosted CI.
  - `hold-expiry` then adds the attached launch, the 120 s hold and two lineage probes before `pass`, so the owner suite's bound expires first and the case fails deterministically. `collision` leaves roughly 0–55 s for the challenger.
  - Fix: `begin()` both owners and then `ready()` both, as `retry_with_peer` already does (`:1529`). After the fix, `hold-expiry` stays tight at about 160–200 s of about 210 s; record that margin.
- [x] [Review][Patch] `invalid_lineage` accepts any `HXR033`/`HXR036` refusal [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:1490] (medium; blind-hunter+edge-case-hunter)
  - Builds emits a specific reason for each refusal:
    - `HXR036 attachment-ended` / `attachment-expired` from `Retry`;
    - `HXR036 unknown-attachment-request`;
    - `HXR033` for unrelated preconditions such as `owner-not-live` and `attacher-context-unverifiable` (`CompositionAttachAdmission.cs:313-331`, `:241`, `:284`).
  - An unrelated refusal therefore passes the hold-expiry and invalid-handoff lineage proofs.
  - Fix: require `HXR036` with the exact expected reason for each presented lineage: expired, ended or unknown.
- [x] [Review][Patch] The attached CLI's own exit code and public diagnostics are never verified [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:1456] (medium; acceptance-auditor)
  - `attached_case` waits on the attached child but never inspects its return code or diagnostics.
  - `finalize_attached` (`:1376`) checks only the public `runId`.
  - Owners pass through `verify_original_owner_command`. An attached command that reports a cleanup or evidence diagnostic alongside a valid result passes unnoticed.
  - Fix: assert the attached exit code and diagnostic categories for each expected cause, using the Builds attached result mapping.
- [x] [Review][Patch] Builds README: the new section sits under License and earlier passages now contradict it [references/Hexalith.Builds/README.md:1399] (medium; blind-hunter)
  - `:641-643` still says "the Parties caller is not adopted, owners requiring routing-catalog observations fail an attached run as `startup-failure`".
  - `:752-756` says claim conflicts always retry up to 64 attempts; an explicit port never retries.
  - The `--attach-to` incompatibility list at `:635` omits `--eventstore-port`.
  - Fix: edit these in place and move the section. The explicit-port wording depends on the first decision above.
- [x] [Review][Patch] `AttachedExpiryCancelsFixtureRequests` relies on a 1-second hold measured from the wall clock [references/Hexalith.EventStore/tests/Hexalith.EventStore.Testing.Tests/TestEnvironmentDescriptorReaderTests.cs:59] (medium; blind-hunter+verification-gap+edge-case-hunter)
  - The hold starts before the file write, schema evaluation and client creation.
  - On a loaded agent the constructor throws `HXT108`, or `CreateHttpClient` throws `OperationCanceledException`, so the test is flaky.
  - Fix: use a multi-second hold.
- [x] [Review][Patch] The explicit-port parse test cannot tell a refusal from an accepted port [references/Hexalith.Builds/test/Hexalith.Builds.Module.Tests/StartupReadinessTests.cs:37] (medium; verification-gap)
  - The test uses the manifest `unused`, so an accepted port also ends in `HXM005` with exit 1.
  - Fix: assert `HXC001` for each case.
- [x] [Review][Patch] The explicit-port guards with `--attach-to`, `Down` and existing runs are untested [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Module.Cli/ModuleCommandApplication.cs:450] (medium; verification-gap+blind-hunter+acceptance-auditor)
  - Deleting both the CLI guard and the `ModuleCommandExecutionService.cs:119` guard leaves every test passing.
  - Fix: add an attached `--eventstore-port` refusal to `RefusedRequestAdmitsNothingAndStartsNoChildAsync`, plus service-level cases.
  - Not required here: the CLI refuses this case with `HXC001`, while other attach-incompatible options use `HXC002`.
- [x] [Review][Patch] The attached candidate-policy refusal has no test [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/NativeTestExecutor.cs:400] (medium; verification-gap+blind-hunter)
  - This is now the only guard keeping attached suites out of candidate-gated owners. Removing `CandidatePolicy is not null` leaves every test passing.
- [x] [Review][Patch] Only the foreign-`ownerRunId` row of the routing-snapshot identity checks is tested [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/SelectedRoutingCatalogSnapshot.cs:83] (medium; verification-gap+blind-hunter)
  - Add rows for a sibling `runId`, the owner role on an attached identity, and a hold with a foreign owner or environment. Cover the owner-descriptor `role`/`ownerRunId` requirement too.
- [x] [Review][Patch] Controller launch arguments for attached and collision launches are unverified [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:441] (medium; verification-gap+blind-hunter)
  - Mutation check: dropping `--eventstore-port`, `--attach-to`/`--hold-seconds` or the journaled `eventStorePort` leaves all 167 tests passing.
  - Fix: add `launch_owner` argument tests with `gated_exec` patched.
- [x] [Review][Patch] Failure-then-cancellation is only tested at helper level [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:1806] (medium; verification-gap)
  - Mutating the `start-cancellation --phase failure` capture, the `wait-cancellation` tolerance or the failure classification in `finalize_cancellation` leaves all tests passing.
  - Fix: add tests at `main()` level.
- [x] [Review][Patch] The attached control/readiness handshake with the C# fixture is unverified [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:1271] (medium; verification-gap)
  - `attached_control` is always mocked. The success path of `begin_attached` (`:1222`) and its marker checks are untested.
  - Mutation check: trimming the payload or deleting the marker binding leaves all tests passing.
  - Fix: assert the exact control keys, and that a mismatched marker is rejected. The C# compile lane waits for the Testing package release.
- [x] [Review][Patch] The `invalid_lineage`/`invalid_handoff` refusal checks are always mocked [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:1479] (medium; verification-gap+acceptance-auditor)
  - Replacing the whole `require` with `pass` leaves all tests passing.
  - Fix: patch `tool` to return success, an admission, the wrong rule or a changed ledger, and expect each to raise.
- [x] [Review][Patch] The C# owner-label list must match Python `OWNER_LABELS`, but nothing checks it [references/Hexalith.Parties/tests/Hexalith.Parties.Platform.IntegrationTests/NativeDiagnosticBinding.cs:119] (medium; verification-gap+blind-hunter)
  - Drift breaks every later owner's native-diagnostic check in the hosted matrix.
  - Fix: add a test that ties the two sets together.
- [x] [Review][Patch] Both lineage probes overwrite one retained evidence file [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:1486] (low; acceptance-auditor+edge-case-hunter)
  - Both use the tag `invalid-attached-lineage`, and `tool()` writes `<label>-<tag>.json`.
  - Fix: use a distinct tag for each lineage.
- [x] [Review][Patch] The EventStore attached-hold theory does not assert which rule refused each case [references/Hexalith.EventStore/tests/Hexalith.EventStore.Testing.Tests/TestEnvironmentDescriptorReaderTests.cs:21] (low; blind-hunter)
  - The `foreign`, `snapshot` and `missing` rows are refused earlier by reader binding validation, so the new constructor checks are never reached.
  - Fix: assert the expected rule for each row.
- [x] [Review][Patch] The EventStore docs paragraph sits after the Next/Related footer and has no heading [references/Hexalith.EventStore/docs/reference/nuget-packages.md:672] (low; blind-hunter)
  - Move it into the `Hexalith.EventStore.Testing` section and update the "qualifies no attached execution" sentence there (`:541-543`).
- [x] [Review][Patch] Two workflow step names are stale [references/Hexalith.Parties/.github/workflows/ci-lifecycle-qualification.yml:186] (low; blind-hunter)
  - "...passing failing partial-startup and exact retry scenarios" now runs ten cases; "Build the explicit declared lifecycle suites" builds one project.
  - Rename both, together with the name lookups in `test_review_fixes.py`.
- [x] [Review][Patch] The new 8 MiB retained-artifact cap also applies to the journal and `observations.json` [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:315] (low; blind-hunter)
  - `write()` now goes through `write_retained_bytes`. Observed journals are 60–130 KB, so this is latent.
  - Fix: apply the cap only to retained artifact copies.
- [x] [Review][Defer] The owner-cancellation ordering proof may lose its polling race [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:1442] — deferred: unverified, high if confirmed (blind-hunter+edge-case-hunter)
  - Builds calls `StopSessionAsync` immediately after the drain (`CompositionEngine.cs:1572-1585`).
  - The controller re-derives the running inventory with `docker ps`, a per-container `docker inspect` and `/proc` reads after it sees the result.
  - To settle it, measure the interval between attached result publication and the first owner process or container change against one poll cycle in a real run. Alternatively, prove the order from timestamps (`terminal.recordedAt` vs container `State.FinishedAt`).
- [x] [Review][Defer] `cancel-execution` may exhaust the owner suite's 240 s bound before operator cancellation [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:1803] — deferred: unverified, medium if confirmed (edge-case-hunter)
  - The attached launch now precedes readiness. The 2.10 operator took about 94 s from admission to signal, so the estimate fits, but only narrowly.
  - To settle it, measure elapsed owner-suite time at signal in the first hosted run.

**Rejected:**
- `false` — The new project is missing from `test.ps1`, `DocumentationFitnessTests` and `tests/README.md` (blind-hunter): later Parties commits on `main` list it in all three.
- `false` — Raw string comparison of the marker's `expiresAtUtc` (blind-hunter): both the ledger (`CompositionDocumentStore.SerializerOptions`, with no `DateTimeOffset` converter) and the marker use System.Text.Json's default `DateTimeOffset` writer for the same UTC instant. The 2.10 evidence shows `…9096605+00:00`.
- `false` — The hosted `invalid-handoff` never presents foreign or mismatched snapshots (acceptance-auditor): the real runner cannot issue them without forging, which is forbidden. The SDK reader and constructor refusals cover them, as the docs state.
- `false` — `cancel-execution` cannot run at current pins (acceptance-auditor): this is the documented dependency on compatible releases that every new case shares, and Story 2.10 reruns after those releases.
- `false` — `AttributeError` escapes the finalizer on a non-dict hold end or diagnostic (edge-case-hunter): `TestResultWriter` validates v1 before atomic publication, so that input is unreachable and would fail loudly.
- `low` — A `SocketException` maps to generic `HXR020`, and the probe checks IPv4 only (blind-hunter, edge-case-hunter): this affects only an occupied explicit port held by a non-runner process, and the fix needs a new mapping.
- `low` — An explicit port inside the ephemeral range can be taken before bind (edge-case-hunter): this is unlikely, and the fix adds a guard.
- `low` — The attached routing read re-reads the owner's live files instead of its held capture (blind-hunter, edge-case-hunter): this needs an owner child that mutates its own platform-components; the attached bytes are still fully validated; the fix adds comparison logic.
- `low` — The finalizer never signals a live admitted attached CLI after a refused owner drain (blind-hunter): this is the rare `HXR037` path, it fails loudly, and the fix adds a branch.
- `low` — Invalid-lineage probes bypass the attached journal and launch gate (acceptance-auditor): this matters only if the expected refusal regresses, in which case the unchanged-ledger check fails. Journaling the probes adds complexity.

#### Code review pass 3 (2026-11-12)

Pass 3 reviewed the resumed correction run: Platform `3f7659e2` (`src/` and `../../../../implementation-artifacts/tests/` only), Builds `3c2f5944..565b9e63`, EventStore `76f743ba..8934b4f4` and Parties `e2a135cd..9a08b88e`. That is 14 files and 1,257 diff lines; evidence files were left out. All four layers completed: blind-hunter, edge-case-hunter, verification-gap and acceptance-auditor. They raised 42 findings. Triage produced 0 decision-needed, 9 patch, 0 defer and 23 rejected. The acceptance auditor confirmed that all 21 pass-2 patch items are implemented. Line anchors refer to the delivered commits.

- [x] [Review][Patch] `collision` still passes on a claim-only conflict; nothing proves the owner's EventStore listens on the requested port [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:1482] (medium; acceptance-auditor+verification-gap+edge-case-hunter)
  - `collision()` reads `plan['ports']['eventStoreHttp']` and accepts any `HXR031` that names the owner.
  - Builds `AllocateOwned` claims the port before probing it (`CompositionPortAllocator.cs:185-188`). The challenger therefore gets `HXR031` whether or not the port is actually bound.
  - Under the current pins, the Platform composition release lacks `3f7659e2`. The owner's EventStore then listens on an Aspire-assigned port, yet the hosted case still passes. The Parties doc itself says "a claim conflict alone supplies no live-service proof".
  - Fix:
    - Before launching the challenger, read the owner's readiness document (`<workspace>/readiness.json`, `eventStoreEndpoint`) and require its loopback port to equal the plan port.
    - Add a `wrong-bound-port` fault to `test_collision_requires_exact_blocker_and_unchanged_peer`.
- [x] [Review][Patch] `AttachedExpiryCancelsFixtureRequests` can still flake or hang [references/Hexalith.EventStore/tests/Hexalith.EventStore.Testing.Tests/TestEnvironmentDescriptorReaderTests.cs:76] (medium; acceptance-auditor+edge-case-hunter+blind-hunter)
  - **Flake:** the 5 s hold starts at `accepted`. That is before the file write, the reader, client creation, the TCP accept and the 2 s header read. On a loaded agent, either the constructor throws `HXT108` or `IsCompleted.ShouldBeFalse` fails.
  - **Hang:** if the hold expires before the client connects, the request is cancelled. `AcceptTcpClientAsync` (`:83`) waits only on the test-context token, so the test hangs.
  - **Missing assertion:** nothing checks that cancellation happened at or after `expiresAt`, so an early cancellation also passes.
  - Fix: use a longer hold (about 15 s), bound the accept with `WaitAsync`, and assert that the observed cancellation is not earlier than the hold expiry.
- [x] [Review][Patch] The non-`test-failure` branch of `verify_attached_command` is never exercised [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:1428] (medium; verification-gap+blind-hunter)
  - Replacing the branch with the fixed `(4, 'ProductOrTest', 'HXT007', 'ProductOrTest')` tuple leaves the whole suite passing.
  - The `rebound-failure` fault only proves that the branch is not taken.
  - Its `ruleId or 'HXT007'` default mirrors Relay and is correct.
  - Fix:
    - Add finalize cases for failed outcomes with a cause other than test-failure, with exits 3 and 6.
    - Add a mismatched-category counterpart that must refuse.
- [x] [Review][Patch] No test pins the attached public result's `runId` binding [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:1454] (medium; verification-gap)
  - Replacing the `runId` condition with `True` leaves the suite passing. Another run's public output could then be verified and retained as this run's evidence.
  - Fix: add a `foreign-run` fault to `test_attached_exit_public_mapping_and_cleanup_diagnostics_are_verified_for_each_cause`.
- [x] [Review][Patch] No positive test checks the refusal reason that `invalid_handoff` expects [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:1594] (medium; verification-gap)
  - Changing the call to `expected_reason='attachment-expired'` leaves the suite passing.
  - Builds `Retry` returns `attachment-ended` for an ended hold, so with that change the hosted case would fail.
  - Fix: add a positive `invalid_handoff` test.
    - The double returns `HXR036` with `attachment-ended`, then `unknown-attachment-request`.
    - Assert success and both evidence tags.
- [x] [Review][Patch] The failed-outcome mapping in `verify_attached_command` differs from Builds `AttachedSuiteCommand.Relay` [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:1426] (low; blind-hunter+acceptance-auditor+edge-case-hunter)
  - For every failed outcome, Relay uses the ledger's `execution.exitCode` (it maps null, 0 and 130 to `ProductOrTest`) and `execution.ruleId ?? HXT007`.
  - The controller hard-codes `(4, HXT007)` for `test-failure`, which leads to refusals:
    - The host-vanished stamp (`AttachedSuiteTermination.cs:249`: exit 3, `HXT009`) is refused as "public outcome differs".
    - A skipped-test `HXT004` failure is refused the same way.
    - The fallback branch refuses exit codes that Builds maps to 4.
  - Only runs that have already failed are affected. Even so, the finalizer reports a correct CLI result as a contract mismatch.
  - Fix: for every failed outcome, derive the expected tuple from the ledger execution exactly as Relay does.
- [x] [Review][Patch] The identity comparison inside `verify_attached_command` can never fail [references/Hexalith.Parties/scripts/qualify-disposable-ci.py:1445] (low; verification-gap+blind-hunter)
  - `recover_launch` already refuses a changed attached identity. It then copies the record's identity onto the entry, so the second comparison checks the entry against itself.
  - Only `recover_launch` (`:917`) catches a rebound record. The owner-side rebind claim was not demonstrated, because `begin()` refuses a second launch per label.
  - Fix: delete the redundant comparison.
- [x] [Review][Patch] The Platform isolation assertion checks only `Port`, not `TargetPort` [tests/Hexalith.Platform.Composition.Tests/PlatformRunIsolationTests.cs:41] (low; edge-case-hunter)
  - If another resource reused the run-plan EventStore port as its target port, the assertion would still pass.
  - Fix: also require `value.TargetPort != plan.Ports.EventStoreHttp`.
- [x] [Review][Patch] `test_review_pass2.py` imports `json` without using it, and its imports are out of order [references/Hexalith.Parties/tests/ci-lifecycle/test_review_pass2.py:3] (low; blind-hunter)

**Rejected (pass 3):**
- `false` — The service accepts `--eventstore-port` with an attached suite (blind-hunter, edge-case-hunter): the CLI passes `attachTo` as the service `runId` (`ModuleCommandApplication.cs:478`), so the guard `runId is not null` refuses it.
- `false` — The routing-snapshot theory has no rows for descriptor `environmentId` or `catalog.instanceId` (blind-hunter, edge-case-hunter): `SelectedRoutingCatalogSnapshotTests` already covers both, as `wrong-environment` and `wrong-instance`.
- `false` — The binding applies to every v2 run, not only explicit ports; and the Platform test lacks an explicit-port case (blind-hunter, acceptance-auditor): this is resolved decision (a), "when a run plan exists". The runner already claims the plan port for every run. The model only sees `plan.Ports`, so an explicit port and an allocated port reach it as the same input. The unowned-case assertion is vacuous on purpose, because there is no plan port. Proof that the port is actually bound belongs to the collision patch.
- `false` — The proxied endpoint leaves EventStore on an unclaimed DCP target port (edge-case-hunter): EventStore already listened on an Aspire-assigned port before this change. The claimed, published endpoint the challenger requests is now the plan port.
- `false` — A non-object public result or non-dict diagnostics escape the finalizer as `AttributeError` (edge-case-hunter): the file is the typed `ToolCommandResult` output. This is the same unreachable malformed-producer input rejected in passes 1 and 2.
- `low` — `write()` is uncapped for every caller (blind-hunter, verification-gap, edge-case-hunter): `write()` was already uncapped at the pre-part-3 baseline `fc9ea3f3`. Patch 21 restored that and kept the cap on retained artifact copies. A tool output over 8 MiB is unlikely, and a second writer adds surface.
- `low` — The live-child path never cross-checks the durable exit record (blind-hunter): this only matters if the supervisor fails to write its own record, and the fix adds a guard.
- `low` — The same invalid port gets `HXC001` from the CLI and `HXC002` from the service (blind-hunter): this layering predates the change and was already noted in pass 2.
- `low` — The README does not describe the `SocketException` when an unmanaged process holds the port (blind-hunter): pass 2 rejected this same behavior as low.
- `low` — The candidate-policy test covers one of the executor's four refusal conditions (blind-hunter): pass 2 asked only for `CandidatePolicy`. Snapshot and admission tests cover hold identity mismatches, and the CLI refuses observation-requiring suites earlier with `HXC002`.
- `low` — No step-level timeout reserves time for the finalizer (blind-hunter): the structure predates this change, and `always()` steps still run after the job is cancelled.
- `low` — Nothing measures the hold-expiry margin (blind-hunter): `observe()` timestamps every observation, and a missed window still fails loudly.
- `low` — The Parties doc names the pre-binding Platform input and keeps a review log (blind-hunter): it states the binding behavior that is required, following the pattern of the existing preparation paragraph.
- `low` — The EventStore constructor's own foreign, missing and snapshot checks are never reached (acceptance-auditor): the reader refuses those rows first, as pass 2's patch asserted. Reaching the constructor would need a test that bypasses the reader.
- `low` — The main-level failure-then-cancellation test replaces `finalize` (acceptance-auditor): it covers the three mutations pass 2 named. Testing the full chain needs a new harness.
- `low` — A signal arriving between the release write and handler installation kills the supervisor (edge-case-hunter): this microsecond window existed before the change, and the finalizer then fails loudly on the missing admission or exit record.
- `low` — A signal-killed CLI is recorded as `-N` while the supervisor exits `256-N` (edge-case-hunter): both values fail every expected mapping, so no outcome changes.
- `low` — An early signal can reach only the muxer before the tool process exists (edge-case-hunter): this muxer boundary predates the change, and owner withdrawal still ends the attached run. The fix would add waiting and retries.

## Implementation Notes

Approved by the user on 2026-11-11 with “approve and stop”. The frozen intent is locked. The initial implementation and both review passes are complete. All 21 approved review-pass-2 corrections and the three independently identified correction groups were completed in the resumed 2026-11-12 bmad-build run.

Resume from the current checked-out revisions, preserving incoming work and the original baseline identifiers. Execute sequentially with no push or other remote operations. The resolved review decisions authorize binding the Platform v2 EventStore HTTP endpoint to the run-plan port and increasing only the qualification job wall-clock timeout to 90 minutes. Compatible Platform release adoption remains a documented release dependency; do not publish or update pins. Save this run's local verification under `evidence/2-11/part-3/checks/review-pass-2-*` and record exact current input revisions and modified bytes.

Baseline: 106/106 caller tests. Recheck concurrently advancing heads; preserve incoming work. Package/hosted verification requires compatible releases.

## Spec Change Log

## Review Triage Log

### Review pass 1 (2026-11-11)

All three layers completed before triage. B = blind, E = edge-case, V = verification-gap. Every finding is recorded separately before grouping.

| Finding | Verdict | Route | Verified evidence |
| --- | --- | --- | --- |
| B1 | medium | patch G1 | The caller expects owner-cancelled, but the actual CI branch in Builds ModuleCommandExecutionService withdraws and drains as ci-job-cancelled. The hosted case rejects correct behavior. |
| B2 | medium | patch G2 | containers uses docker ps -aq and accepts any remaining container. Builds stops its AppHost before taking provisioning.lock, so that lock and a stopped surviving container cannot prove ordering. Require the exact original running owner inventory at the termination observation and fail missing proof. |
| B3 | medium | patch G3 | attached_result hashes one diagnostic buffer then reopens its path. A changed buffer can be retained under the earlier identity, and a vanished report is skipped. Keep the validated result and diagnostic buffers for retention. |
| B4 | high | patch G4 | Any diagnostic labeled redacted/public or internal with a json/trx suffix passes, including native-endpoint-credentials.json. Reuse the technical helper's exact diagnostic identity/filename allowlist before copying. |
| B5 | medium | patch G5 | attached_case waits for the owner but checks only its archived first status; Builds can preserve a passed first test while reporting later cleanup/evidence failure. Check the original command exit and public diagnostics before any successful retry can hide them. |
| B6 | medium | patch G6 | A failed/test-failure result with any native-report TRX passes the intentional-failure scenario. A service-read failure after readiness is reachable and has the same cause. Require the actual test's identifiable intentional assertion in the held report. |
| B7 | low | reject | The new controller does not independently implement the complete v1 reader, so malformed manually substituted files can satisfy its selected checks. The production publisher calls TestEnvironmentContractReader.ReadResult before atomic publication (TestResultWriter.PublishAsync), and this controller grants no qualification/candidate acceptance. This rare malformed-producer gap would require a new validator/dependency or public surface rather than a direct correction; reject under the low-finding complexity rule. Existing contract-reader validation remains required. |
| B8 | medium | patch G7 | Path.exists treats dangling private-file links as absent. Detect directory entries themselves so a surviving descriptor or credential entry cannot pass termination proof. |
| B9 | medium | patch G8 | The new attached project is built for every selection although its SDK properties are unavailable at unchanged package pins. Old focused/startup selections acquire an unrelated prerequisite. Build it only for attached selections and matrix. |
| B10 | medium | patch G9 | The new accounting test replaces the scenario methods with mocks, leaving orchestration unexecuted. Add focused resource-free method tests covering actual cause selection, preserved command failures and teardown proof, plus collision/timeout flows. |
| E1 | medium | patch G1 | Same verified CI cause mismatch as B1; preserve this separate finding and fix the shared expected-cause selection. |
| E2 | medium | patch G3 | Same verified validated-byte reread as B3, affecting both the result and diagnostic artifacts. |
| E3 | medium | patch G3 | Same reread root cause also lets an artifact disappear before retention without failing. Required validated evidence must be retained from held bytes. |
| V1 | medium | patch G10 | Pre-verified regression gap: malformed port CLI tests and direct allocator tests do not exercise valid CLI-to-engine forwarding. Add command-level exact-port and real managed-conflict assertions. |
| V2 | medium | patch G11 | Pre-verified regression gap: all execution-cancellation inputs omit attachedExecutionCheckpoint. Removing its new identity guard in memory still passed all 154 controls. Cover matching, missing, changed PID and changed birth snapshots. |

The surviving groups all have direct internal corrections or focused test additions, add no public surface, and address demonstrated inputs. No frozen intent or spec amendment is needed; no loopback or deferral applies.

## Verification

Build changed C# projects in Debug with source references and `-nodeReuse:false`; run affected xUnit classes directly. From P run `python3 -B -m unittest discover -s tests/ci-lifecycle -v`, `python3 -B scripts/render-platform-declaration.py --check`, `python3 -B scripts/test_platform_declaration.py`, and `actionlint .github/workflows/ci-lifecycle-qualification.yml`. Confirm schema bytes unchanged.


### Implementation acceptance audit (2026-11-11)

- Read the complete task diff across Platform, Builds, EventStore and Parties using isolated temporary Git indexes, preserving existing staged work and gitlinks. All seven implementation tasks are complete.
- Every frozen matrix row has covering tests in the executed Builds, EventStore or Parties controls. The source hashes match the saved verification inputs; selected xUnit classes report no failures, skips or unexecuted tests.
- Verified saved output: Builds 160/160 focused tests plus the final 47/47 attached-suite run after the two routing cases were added; EventStore 62/62; Parties controller 154/154, declaration 7/7 and focused C# controls 28/28. All recorded Debug builds, declaration renderer and actionlint checks pass.
- Independently compared all five authoritative/mirrored v1 schema files against their recorded hashes and owning repository HEAD bytes; all are unchanged.
- [Evidence and exact verification commands](../../../../implementation-artifacts/evidence/2-11/part-3/README.md) distinguish local controls from the compatible published prerequisites and actual hosted qualification still required. No package publication, pin change, workflow dispatch or Story 2.10 qualification is claimed.

### Review correction verification (2026-11-11)

- All 11 patch groups are corrected and the full correction diff was read. No frozen intent, public contract, dependency pin or schema was changed.
- Final verification from the corrected tree: Builds 163/163; EventStore 62/62; Parties focused C# 28/28, controller 167/167 and declaration 7/7. All 427 final test cases pass, with zero selected xUnit skips or unexecuted tests. Four Debug builds have zero warnings/errors; renderer and actionlint pass.
- [Final matrix audit](../../../../implementation-artifacts/evidence/2-11/part-3/checks/review-pass-1-matrix-audit.json) records executed passing coverage for all seven frozen rows. Final source/document hashes are stable; all five v1 schema files still match owning HEAD bytes.
- The three review layers produced 15 findings, recorded individually above. Fourteen were corrected in 11 groups; B7 was rejected under the low-finding complexity rule. No finding was silently dropped or deferred.
- Local delivery: Builds `bfda07eea7dcc8ef0a6da0fa14643aa70eebec78`, EventStore `04e56e1c1d4657d6fbdea0aa03a5f434c0fe51e5`, Parties `e35b8c1eff0184c95444af9a01a8beba78f87110`. Exact messages passed pinned commitlint 21.2.4. No push or gitlink/pin update. The only source-tree edit after verification removes stale “uncommitted” wording from Parties documentation; all tested code bytes are unchanged.

### Resumed second-review implementation audit (2026-11-12)

- Independently read the complete correction diff across all four owning repositories, including new tests; all 21 approved patch items are complete. The original baseline identifiers remain unchanged, and intervening incoming work is preserved. Private Git indexes captured the original-baseline and resumed-run diffs without altering user staging.
- Verified all modified input bytes against the saved manifest and all 268 selected xUnit results as passing. The 180 controller and 7 declaration controls also pass, totaling 455 local cases. All seven frozen matrix rows have named passing coverage in [the matrix audit](../../../../implementation-artifacts/evidence/2-11/part-3/checks/review-pass-2-matrix-audit.json).
- Five Debug builds, renderer and actionlint pass under the documented local source/framework arrangements. Standard Platform framework drift and the broader generated-reader isolation blocker remain visible; hosted qualification and its timing measurements remain separate.

### Resumed correction review (2026-11-12)

All three independent layers completed before triage: blind hunter (B), edge-case hunter (E) and verification-gap reviewer (V). Their 13 findings are recorded individually below, before grouping. V1/V2 were filed as Other findings and independently reproduced. Review compares the resumed-run delta against the four exact input HEADs; original baseline history, claims and unrelated incoming work are retained separately.

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| B1 | medium | patch G1 | Independently reproduced: write() publishes >8 MiB JSON, but read() and optional_read() reject it; launch_owner and independent Qualification construction use those readers. |
| B2 | medium | patch G2 | Independently reproduced SIGINT during Popen entry: child_birth is unset and forward() makes no delivery; attached process_signal targets only this supervisor. |
| B3 | false | reject | The cached code is itself a genuine Popen OS observation durably saved in the job-bound journal, or a previously verified monitor observation. finalize_attached still recovers the launch and checks its identity; no production writer changes an already-published exit. Editing or removing exit fields does not invalidate the separately persisted observation. |
| B4 | false | reject | Actual public files are generated from Builds typed ToolCommandResult, ToolOutcome and ToolDiagnostic objects. No demonstrated publisher/caller emits the proposed array outcome or string diagnostic; this needs manually substituted malformed output, as with the prior rejected malformed-producer finding. |
| B5 | false | reject | AttachedSuiteCommand.Relay derives status, typed phase/category/rule and top-level outcome from the same final attachment. Its actual publisher cannot emit completed status with a failed outcome, or a non-null rule on Passed(); the proposed inconsistent document has no reachable producing path. |
| B6 | false | reject | Relay assigns RunId and Attachment from the same validated final CompositionAttachment. Existing admission/result/ledger checks bind that hold; the proposed foreign attachment with the original top-level runId requires substituting publisher output. |
| B7 | false | reject | The only writer uses now() after child.wait(); year-2999 content in a present-time record needs forged metadata or an unshown clock change. No demonstrated runtime path publishes the proposed timestamp contradiction. |
| B8 | false | reject | CompositionAttachAdmission.Refuse returns a single HXR036 topology diagnostic and TopologyOrLifecycle exit; AttachedSuiteCommand returns that refusal directly before execution. No real expected-reason refusal adds an evidence failure or another exit mapping. |
| B9 | low | patch G3 | The test only delays on RequestCancellation. Existing disposal tests cover client linkage, but a blocked fixture HTTP request directly verifies the attached-expiry behavior with a small test-only correction. |
| E1 | medium | patch G2 | Same independently reproduced launch-boundary defect as B2; retain this distinct finding and correct the shared pending-signal loss. |
| E2 | medium | patch G1 | Same independently reproduced metadata contract mismatch as B1; the unchanged bounded read_bytes default is still used by metadata readers. |
| V1 | medium | patch G1 | Filed as Other findings, independently verified: the regression uses json.loads(path.read_text()) and misses read()/optional_read() rejecting the writer-created journal. |
| V2 | medium | patch G2 | Filed as Other findings, independently verified: signalling at the Popen boundary is lost, while the existing real-child test waits until the ready marker before interrupting. |

The seven surviving reports share three roots: G1 aligns operational metadata reads/writes, G2 preserves cancellation through child launch, and G3 strengthens the SDK expiry test with an outstanding request. These are direct internal corrections or a focused test change; no public contract, frozen intent, pin or new policy decision is needed. No new deferral or loopback applies.

### Final resumed-run verification and delivery (2026-11-12)

- Re-engaged the original implementer for G1–G3, read the complete patch diff, then independently reran all five Debug builds and the complete local verification set. All 456 cases pass: Builds 176, EventStore 62, Platform 2, Parties C# 28, controller 181 and declaration 7. All five builds have zero warnings/errors; renderer and actionlint pass. Tested source bytes stayed unchanged during this run.
- G1 now reads operational journals through the matching uncapped metadata contract while preserving artifact and held-file/link checks; G2 queues SIGINT/SIGTERM through child construction/birth capture; G3 verifies hold expiry cancels an actual outstanding HTTP request with a longer independent timeout. [Final verification](../../../../implementation-artifacts/evidence/2-11/part-3/checks/review-pass-2-final-verification.json) and [matrix/correction audit](../../../../implementation-artifacts/evidence/2-11/part-3/checks/review-pass-2-final-matrix-audit.json) retain exact named passing evidence.
- All 13 independent findings were triaged individually: seven reports corrected in three groups, six rejected on traced publisher/recovery invariants, with no new deferral. Previously deferred hosted timing/order measurements remain open. Default Platform framework drift and broader catalog isolation remain documented limitations; successful focused validation uses the saved local framework/helper overrides. No hosted qualification, release publication or pin change is claimed.
- Local delivery follows the workflow using pinned commitlint 21.2.4 for every exact full message. Builds, EventStore and Parties local commits are recorded in [the delivery manifest](../../../../implementation-artifacts/evidence/2-11/part-3/checks/review-pass-2-local-commits.json). The Platform commit preserves its original submodule pointers; there is no push or remote operation.

### Review pass 3 corrections (2026-11-12)

The user chose to apply all 9 pass-3 patches.

- **Parties** `f5321450` (`fix(ci): prove the live collision endpoint`) and **EventStore** `bb9e2b51f` (`test(testing): bound the attached expiry request check`):
  - Each was made in a scratch worktree on `fix/2-11-review-pass3`, branched from the delivered heads `9a08b88e` and `8934b4f48`.
  - Pushed to module `main` on 2026-11-13 at the user's request:
    - Parties fast-forwarded `e2a135cd..f5321450`.
    - EventStore merged as `76fe863f1`.
    - Builds `565b9e63` merged as `90263457`.
  - The Platform Parties and EventStore gitlinks now pin exactly `f5321450` and `bb9e2b51f`. The Builds gitlink stays at `565b9e63`.
- **Platform**: the `PlatformRunIsolationTests.cs` `TargetPort` assertion is committed with this record.
- **What changed:**
  - `collision()` now requires the owner readiness `eventStoreEndpoint` to be a loopback `http` URL on the claimed plan port, and to accept a TCP connection, before the challenger runs.
  - `verify_attached_command` mirrors Builds `Relay` for every failed outcome. The hosted `attached-failure` case still requires the intentional `(4, ProductOrTest, HXT007)` test failure.
  - The dead identity re-check was removed.
  - The EventStore expiry test uses a 15 s hold and a bounded accept, and asserts that cancellation is not earlier than the expiry (250 ms tolerance).
- **Local results:**
  - Parties controller: 183/183 pass. Six mutations of the new checks each fail the suite, and the controller was restored byte-identical after each one.
  - EventStore `TestEnvironmentDescriptorReaderTests`: 62/62 pass.
  - Platform `EventStoreEndpointUsesRunPlanPortAndKeepsUnownedAllocationAsync`: 2/2 pass, run with the saved net11 props and `pwsh` on `PATH`.
  - The outputs are in `evidence/2-11/part-3/checks/review-pass-3-*`.
- The Builds sources and tests, the workflow, the declarations and the schemas are unchanged. No hosted qualification, release publication or pin change is claimed.

## v6 story contract

As a Platform maintainer,
I want the runner to own attached test work and report the full lifecycle record,
So that Story 2.10 can qualify every required scenario rather than inferring proof from hold metadata.

**Repo:** Hexalith.Builds (runner, result contract, reusable workflow), Hexalith.Parties (qualification caller) · **Covers:** FR-4 (attachment, withdrawn outcome, cleanup), FR-5, AR-13, SM-C4 · **Unblocks:** Story 2.10

**Origin (2026-11-10):** This story takes over the deferred `attached-test-execution-and-expiry-enforcement` follow-up, which the user split from Story 2.9 on 2026-10-30. It also covers the producer gaps found by the Story 2.10 campaign. Qualification, tool acceptance and pins stay in Story 2.10. Publishing this story's release grants none of them.

**Acceptance Criteria:**

**Given** a declared test suite attached to a compatible owner environment
**When** it runs through the runner
**Then** the runner owns the attached child work and its per-attachment environment access
**And** attached declared-suite execution is no longer refused

**Given** an attached run whose hold expires, or whose owner is cancelled or explicitly stopped
**When** that happens
**Then** its owned work is stopped and its access ended before owner teardown, with the run recorded as withdrawn
**And** the first outcome and the original absolute expiry stay unchanged across retries
**And** a stopping failure is reported without extending the hold and without granting qualification to the withdrawn run

**Given** an attached run
**When** it ends
**Then** its result and termination observations are published in the result contract

**Given** a startup that times out, is partial or is interrupted
**When** its result is recorded
**Then** the record holds its actual startup duration, with the original effective deadline and any override

**Given** a local or hosted result record
**When** inspected
**Then** it binds the executing tool identity and the termination observation

**Given** the Parties qualification caller
**When** invoked
**Then** it can select a genuine exclusive-resource collision case, which is refused with an explicit conflict while unrelated resources are preserved
**And** it can select CI startup-timeout, failure-followed-by-cancellation, owner-cancellation-before-attachment-end and attached-failure/hold-expiry cases

## Prior builds

### [spec-2-11-report-lifecycle-observations.md](../../../archive-v6/spec-2-11-report-lifecycle-observations.md)

- Original build status: done.
- Recorded baseline: d7c74e8a5d5627a8773fb36652813fe743de3d6f.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Partial startup results omit actual duration, some failure timings include teardown, and owner results leave tool identity and termination unavailable. These gaps block Story 2.10.

**Approach:** Capture original execution identity and startup timing, persist observed termination, and project them into existing v1 local and CI records.

## Boundaries & Constraints

**Always:**
- Freeze startup elapsed once at readiness, failure, timeout or observed interruption, before diagnostics/teardown. Preserve original request time, deadline and justified override. Reuse the measurement through result refresh and cleanup. Recovery records its observed interruption; it cannot reconstruct an unobserved death instant.
- Attached startup bindings describe the owner's environment startup, using its measurement and original deadline; they never mislabel attachment preparation as environment startup.
- Capture `hexalith-module`, the actual CLI version and a documented SHA256 manifest of executing CLI/Tooling binary names and hashes before allocation. Retain the manifest as classified diagnostics. Hash failure refuses new provisioning. Preserve original identity through later cleaners, reconnects and attached fallback publication; legacy unknown identities remain unavailable with diagnostics. Attached suites bind the live owner's executor.
- Populate termination from observations: distinguish native child work, environment work and access. Unissued items are `not-applicable`; retained services/access are `pending`; verified stopping/deletion is `terminated`; failed or unverifiable stopping is `failed` with leftovers/diagnostics. A passing test alone proves no termination.
- Preserve first outcomes, holds, failure retention, bounded stopping, ownership checks and part 1's attachment/access rules. All emitted results must pass the unchanged reader.

**Never:** Change policy, v1 schemas/readers, qualification bindings or pins; claim package identity from a binary digest; edit the Parties caller; publish or dispatch hosted runs. Part 3 and Story 2.10 remain separate.

## I/O & Edge-Case Matrix

| Scenario | Input/state | Expected behavior | Failure handling |
| --- | --- | --- | --- |
| Ready | Successful startup | Frozen readiness duration | Exclude execution/cleanup |
| Partial | Timeout, task failure or cancellation, including setup | Duration and original deadline/override in first result | Preserve through deletion |
| Recovery | Interrupted startup, later `down` | Observed interruption duration; original executor | Diagnose unavailable legacy facts |
| Retained | Local test/startup failure | Stopped child distinguished from pending environment/access | Preserve first failure |
| Cleanup | Local/CI stop, partial deletion or discovery failure | Observed termination, explicit failures/leftovers | Never claim complete absence without proof |
| Attached | Execution or fallback publication | Original owner tool/startup; existing attached termination | No expiry extension |

</frozen-after-approval>

## Code Map

Paths below are relative to Builds: B = `src/libraries/Hexalith.Builds.Tooling`, R = `B/Runtime`, W = `B/TestEnvironment`, T = `test/Hexalith.Builds.Module.Tests`.

- `R/CompositionStartupRequest.cs` already preserves request origin/override; `CompositionEngine.cs` computes failure timing too late and `WriteStateAsync` can discard it.
- `W/TestResultWriter.cs`: `PartialBindings` omits known duration; owner termination is unavailable. `TestEnvironmentDescriptorWriter.cs` already projects successful timing.
- `B/Workspace/PlatformIdentityResolver.cs:ToolVersion` obtains actual version. No content-digest producer exists.
- `R/NativeTestExecutionResult.cs` carries launch/survivor/bearer observations; `NativeTestExecutor.cs` has process callbacks. Reuse part 1's recorded attachment termination.
- `Github/run-module-integration/run_module_integration.py` retains receipt-bound results and hash-checked diagnostics; it needs preservation coverage, not a second producer.

## Tasks & Acceptance

**Execution:**
- [x] `R/CompositionEngine.cs`, `CompositionRunState.cs`, `ModuleCommandExecutionService.cs` — freeze/persist startup timing before first publication, handle setup cancellation through the existing timeout issuance pattern, preserve timing on recovery/refresh.
- [x] New `W/ExecutingToolIdentity.cs`; `R/CompositionRunPlan.cs`, `CompositionRunState.cs`, `CompositionRunPlanFactory.cs`, `CompositionEngineOptions.cs` — capture and persist original binary identity at issuance; use actual CLI version logic.
- [x] New `R/CompositionOwnerTermination.cs`; `NativeTestExecutionResult.cs`, `NativeTestExecutor.cs`, `ModuleTestRunRecord.cs`, `CompositionEngine.cs`, `ModuleCommandExecutionService.cs` — persist child/process, access and cleanup observations without changing stop ordering.
- [x] `W/TestEnvironmentDescriptorWriter.cs`, `TestResultWriter.cs` — project original tool/startup and observed owner termination; preserve attached publication and classified diagnostic custody.
- [x] `T/TestResultWriterTests.cs`, `StartupReadinessTests.cs`, `StartupCoordinationTests.cs`, `NativeTestExecutorTests.cs`, `LocalRunLifecycleTests.cs`, `CiRunLifecycleTests.cs`, `AttachedSuiteExecutionTests.cs`; new `T/ExecutingToolIdentityTests.cs` — cover every matrix row, delayed teardown, cleanup under a different executor, changed binary bytes, retained resources and stop/discovery failures.
- [x] `Github/run-module-integration/tests/test_run_module_integration.py` — prove new fields and diagnostic bytes survive hosted-workflow artifact retention/retry.
- [x] `README.md`, Platform `_bmad-output/implementation-artifacts/evidence/2-11/part-2/README.md` — document digest subject/algorithm, observations, revisions and verification limits.

**Acceptance Criteria:**
- Given local or CI runs, when their first and refreshed results are read, then timing, executor and termination agree with recorded observations and validate as v1.
- Given cleanup/reconnect by another process, when it updates results, then original startup/tool/terminal identities remain unchanged while termination advances honestly.

### Review Findings

Code review pass 2 (2026-11-10) of Builds `52ea174c..f118c244` (28 files, +1660/-48). Layers: blind-hunter, edge-case-hunter, verification-gap and acceptance-auditor, with no layer failures. They raised 49 findings: 25 merge into 15 patch entries, 1 is deferred and 23 are rejected, with none needing a decision. Paths are relative to the Builds repository.

- [x] [Review][Patch] Selected-suite prerequisite refusals now create, publish and locally retain an owner run [src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionEngine.cs:80] (medium; acceptance-auditor+blind-hunter+edge-case-hunter)
  - When no run exists yet, `RefuseUnstartedAsync` now mints a run ID and runs `InitializeStateAsync`. That writes state, `owner.json`, the executing-tool diagnostic and any CI receipt. `RefusePreparedRunAsync` then sends the run to `FailAndTearDownAsync`. This applies to Aspire unavailable, Docker/Dapr missing, HXR014 AppHost not built, and Aspire host paths.
  - Before, these refusals returned `unavailable` with no run. Now they report `failed` with cause `startup-failure`. Locally, `RetainOnFailure` leaves a failure-retained ghost owner that needs an explicit `down`. In CI a receipt is written. If `InitializeStateAsync` throws, the generic catch replaces the original prerequisite diagnostic with HXR020.
  - The spec scoped issuance to setup cancellation and timeout, and the evidence README promises "preserving existing refusal behavior".
  - Fix: restore the pre-change no-run refusal when no run identity exists yet. Keep the `_startupObservations.TryAdd` for runs that already have one.
- [x] [Review][Patch] A pre-launch execution timeout or I/O failure is reclassified HXR030 prerequisite-unavailable [src/libraries/Hexalith.Builds.Tooling/Runtime/NativeTestExecutor.cs:569] (medium; blind-hunter+verification-gap+acceptance-auditor+edge-case-hunter)
  - The expired-before-launch branch (`:569`) and both catches (`:608`, `:613`) now set `CompositionProcessResult.Started` from `launchedProcessId`. Baseline set it to `true`.
  - With `Started` false, the immediate first outcome and `Evaluate` return HXR030 / PrerequisiteUnavailable, with the ".NET SDK" hint. `TerminalCause` stays `execution-timeout`, so a first outcome that can never change carries a contradictory rule and cause. Baseline reported HXT007 / ProductOrTest.
  - `Launched` is already derived from `launchedProcessId`, so the change is not needed.
  - Fix: restore `Started: true` in those three branches.
- [x] [Review][Patch] Engine-level setup cancellation can publish the default startup deadline instead of the declared override [src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionEngine.cs:453] (medium; acceptance-auditor)
  - `StartAsync` starts from `Resolve(null, ReadinessTimeout)` and resolves the declared deadline only at `:125`.
  - A cancellation in between reaches `ReportSetupCancellationAsync(requestedAt, deadline)`. That covers the `:97` check and `PlatformManifestValidator.Validate`. The engine handles it internally, so the service's correct `startupDeadline` is never used.
  - The result is an immutable first result showing the default deadline as `not-overridden`. That contradicts the Partial matrix row.
  - Fix: report engine-level setup cancellation with the declared deadline the service already resolved, or let it propagate to the service's wrapper while the declared deadline is still unresolved.
- [x] [Review][Patch] Setup-cancellation recording failures can still escape the cancellation path [src/libraries/Hexalith.Builds.Tooling/Runtime/ModuleCommandExecutionService.cs:1076] (low; blind-hunter+edge-case-hunter)
  - Pass-1 G10 covered only the service call sites. The engine's `:453` call has no wrapper, so an IOException or a timeout from the 5 s recording window leaves the OCE catch. That reports a lifecycle failure instead of HXC130 Cancelled, or mints a second cancellation run.
  - The wrapper's filter also omits `InvalidDataException` and `JsonException`, which CI receipt validation can throw.
  - Fix: route the engine call through the same containment and widen the filter.
- [x] [Review][Patch] Owner termination `observedAt` is re-stamped on every result refresh [src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionOwnerTermination.cs:34] (low; blind-hunter+acceptance-auditor)
  - `Observe` rebuilds the environment and access items, and native items upgraded on cleanup, with `UtcNow` on each `RecordTestOutcomeAsync`. That includes items already `terminated` or `not-applicable`.
  - Refreshes within one run and retried `down`s therefore move the recorded termination time, and each one retains a new content-addressed termination diagnostic.
  - Fix: carry the prior item, including its `ObservedAtUtc`, whenever its status is unchanged.
- [x] [Review][Patch] The pre-launch native ledger read/write sits outside the gate's try/finally [src/libraries/Hexalith.Builds.Tooling/Runtime/NativeTestExecutor.cs:549] (low; blind-hunter+edge-case-hunter)
  - A corrupt ledger (`JsonException`) or a failed write escapes `ExecuteSelectedAsync` after the gate is constructed. The gate is never disposed, and the failure bypasses the existing launch-failure classification.
  - Fix: move both calls inside the existing `try`.
- [x] [Review][Patch] A spurious HXT008 "launch metadata could not be durably retained" persists after the final ledger write succeeds [src/libraries/Hexalith.Builds.Tooling/Runtime/NativeTestExecutor.cs:676] (low; edge-case-hunter)
  - `launchMetadataFailed` is set when the launch-time write is interrupted and is never cleared after the later final write lands.
  - Fix: clear it after a successful final write.
- [x] [Review][Patch] New timing assertions have 50–300 ms margins and will flake under the suite's known cross-session load [test/Hexalith.Builds.Module.Tests/CompositionProcessTests.cs:42] (low; blind-hunter)
  - `ReviewSlowLaunchMetadataDoesNotRenewExecutionAsync` requires a python3 spawn plus a kill in under 400 ms. `StartupObservationExcludesDelayedTeardownAsync` and `ReviewSetupObservationPrecedesDelayedCaptureAsync` compare 0.3 s sleeps against 0.25 s thresholds (`StartupReadinessTests.cs:57,104`).
  - Fix: widen the delay/threshold ratios, for example a 5 s callback delay against a 3 s bound.
  - Applied: the slow-launch test now uses a 5 s callback delay against a 3 s bound. The two startup assertions were left unchanged on re-inspection. Their 0.3 s delays run after the freeze, so load only widens the observed gap; they are lower-bounded, not flaky.
- [x] [Review][Patch] `CompositionRunPlanFactory.CreateInitialState` gains an unused public optional `executingTool` parameter [src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionRunPlanFactory.cs:31] (low; blind-hunter)
  - Every caller sets `with { ExecutingTool = ... }` instead. The new parameter changes the method's compiled signature for no use.
  - Fix: remove it.
- [x] [Review][Patch] No engine-level test covers selected-suite prerequisite refusal or owner cancellation before the run exists [src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionEngine.cs:453] (medium; verification-gap, pre-verified)
  - Deleting the new `RefuseUnstartedAsync` block, or reverting `:453`, fails no test.
  - Fix:
    - Add a declared-suite variant of `MissingPrerequisitesStopBeforeAnyResourceAsync` that asserts the restored refusal (no run, no state).
    - Add an owner-cancelled-during-probe variant that asserts cause `run-cancelled` with the declared deadline/override.
- [x] [Review][Patch] No C# test asserts the owner `termination` diagnostic's `runId`, which the CI helper requires [src/libraries/Hexalith.Builds.Tooling/TestEnvironment/TestResultWriter.cs:166] (medium; verification-gap, pre-verified)
  - Renaming or dropping the field passes every C# and Python test. In hosted CI, `retain_artifacts` would then refuse the diagnostic and `finalize` would exit 1.
  - Fix: assert the field in `CiTerminationDiscoveryFailureAndRetryPreserveFirstIdentityAsync`.
- [x] [Review][Patch] `PopulateOriginalObservations` has no tests for its conflicting-tool and frozen-duration refusals [src/libraries/Hexalith.Builds.Tooling/TestEnvironment/TestResultWriter.cs:452] (medium; verification-gap, pre-verified)
  - Fix: add `tool` and `actualDurationSeconds` rows to `ReviewConflictingKnownStartupBindingIsRejectedAsync`, with state carrying a captured `ExecutingTool`.
- [x] [Review][Patch] No test covers the new kill-and-rethrow catch in `RunCoreAsync` for a throwing launch callback [src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionProcess.cs:319] (low; verification-gap, pre-verified)
  - Fix: add a `CompositionProcessTests` case whose `onStartedAsync` throws `InvalidOperationException`. Assert that the exception propagates and that the child has exited.
- [x] [Review][Patch] No test makes a native ledger write fail and asserts the HXT008 launch-metadata diagnostic [src/libraries/Hexalith.Builds.Tooling/Runtime/NativeTestExecutor.cs:729] (low; verification-gap, pre-verified)
  - Fix: for example, have a child replace `<archive>/native-termination.json` with a directory before it exits.
- [x] [Review][Patch] The Retained matrix row lacks a retained local startup-failure termination assertion [src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionOwnerTermination.cs:32] (low; acceptance-auditor)
  - Environment/access `pending` is asserted only for a retained test failure. No test asserts native `not-applicable` with environment `pending` for a `RetainOnFailure` startup failure, although the evidence README claims every row is covered.
- [x] [Review][Defer] A `down` from another terminal during a live owner's startup freezes an "interruption" duration before waiting for the provisioning lock [src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionEngine.cs:1503] — deferred: maybe-false, medium if confirmed
  - The freeze precedes provisioning-lock acquisition (`:1577`), so a live owner still starting gets down's arrival time recorded as its startup end.
  - Settle by checking whether that owner, after readiness or failure, can refresh a result whose readiness-based descriptor snapshot conflicts with the persisted duration. That conflict would trigger `PopulateOriginalObservations` "frozen startup duration" refusals.

**Rejected** (one line each):
- B3 low: the wrapper's fallback drops the run ID only if `FailAndTearDownAsync` itself throws past its internal guards, which is rare. Fixing it adds return surface.
- B5 false: recovery prefers the `selected-test.json` record's `Termination` and recomputes environment items in `Observe`, and the engine's final write lands after the executor's. No reader depends on the overwritten shape.
- B8/E15 false: contract v1 makes diagnostic references opaque ("never fetched by the reader"). The result writer retains its own manifest copy in the diagnostics directory, which survives workspace deletion.
- B9 false: the CI helper is a custody step. It binds the retained bytes to the declared and tool content identity, and the producer canonicalizes and validates the manifest before writing.
- B10 false: `Capture()` reads the CLI assembly version, which is what the spec asks for. A malformed persisted version requires tampered local state, which is not a demonstrated path.
- B11 low: hash failure already refuses before any state, workspace or receipt (the test asserts all three are absent). A dedicated rule ID would add public diagnostic surface.
- B12/E9 low: the unlocked `MarkEnvironmentIssuedAsync` read-modify-write and the owner.json-only observation persistence can lose an update only in narrow owner/cleaner races. A fix needs new lock coordination.
- B14 false: HXT008 already denotes "could not be durably retained/recorded" evidence failures. See the README cancellation/cleanup sections and the existing service and attached-command uses.
- B15 low: the undocumented items are internal files and fields. The one user-visible change (prerequisite refusals creating runs) is reverted by the first patch.
- B17 false/low:
  - Clearing caller-supplied selections has no demonstrated harm, because the platform path re-selects.
  - The method-wide CA2000 suppression names no concrete leak.
  - The early-selection drift is rejected with E6.
- B18 false: `Capture()` emits the canonical manifest by construction for the fixed shipped file names, so validation in `RetainAsync` cannot fail after allocation on a production path.
- B19 false: the spec scopes the manifest to the executing CLI/Tooling binaries, and the README states exactly that coverage.
- A2/A3/E10 low:
  - The `Observe` issuance heuristics lack a new-versus-legacy discriminator.
  - The wrong output appears only for legacy owners recovered across a tool upgrade, or for a cancellation between Ready and child launch.
  - The fix adds a discriminator branch. The test asserting legacy `not-applicable` is noted as residual risk.
- E6 (+B17 early selection) low: an owner cancellation during setup that publishes a cancelled run for an invocation that later refusals would reject needs cancel-plus-invalid-arguments timing. A fix duplicates the refusal guards.
- E7 low: recreating tracking requires a legacy `owner.json` still in Starting with no duration and a retried `down` after complete cleanup. New runs persist the duration at the first freeze or publication.
- E11 low: the crash window between `Process.Start` and the launch-ledger write is milliseconds. Recording prepared access as issued would reintroduce pass-1 B3/G2.
- E14 low: abandoning a cancellation-ignoring launch write that then lands after the final ledger is a theoretical race. A fix requires tracking and awaiting the abandoned task.
- E16 low: installed dotnet-tool binaries are regular files. Following links would loosen a deliberate no-follow open.
- E17 low: `PreserveDiagnosticsAsync` loses `summary.json` only when owned state is already unverifiable, and the caller then records a recording failure.

#### Code review pass 3 (2026-11-10)

Scope confirmed by the user: **part 2 only**, Builds `52ea174c70f1afe77b52a2ccf06bb53afa5e962d..4ce510b2b263f8e4ea469638a130f08776ba27a3` on `feat/2-11-lifecycle-reporting` in `/tmp/hexalith-builds-2-11-part-2-20261110`. The diff contains 27 files, +1,845/-44 lines. Review mode: full, using this spec and its declared context. Part 1 implementation and the open Parties caller work are outside this review.

All four independent layers completed: blind-hunter (B), edge-case-hunter (E), verification-gap (V), acceptance-auditor (A). Sixteen findings were graded individually before grouping: **0 decision-needed, 5 patch, 0 new defer, 11 rejected**. There are no failed layers. The surviving findings have distinct root causes; two are medium and three are low. No implementation changes were made during review.

- [x] [Review][Patch] R3-P1 — Verify native descendants before declaring native work terminated [src/libraries/Hexalith.Builds.Tooling/Runtime/NativeTestExecutor.cs:604]

  Medium; A1, normalized finding 15. `RunSelectedAsync` returns an empty survivor list after a normal launcher exit without observing its detached descendants. The new `stopObserved` calculation therefore permits `ObserveNative` to publish aggregate `native:<run-id>` work as `terminated` while a tagged native descendant remains alive. An isolated probe against the rebuilt Tooling binary reproduced launcher exit 0, `StopObserved=true`, `nativeStatus=terminated`, and a live detached child. Environment/access correctly remain pending; the defect is the native-work observation and its missing survivor accounting. This violates AC1 and the honest-termination constraint. Track and verify native descendant ownership within the existing bounds; report failed/unverifiable work and known survivors when absence cannot be established. Add a real detached-child regression.

- [x] [Review][Patch] R3-P2 — Preserve full prior termination observations when replaying native results [src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionEngine.cs:813]

  Low; A2, normalized finding 16. Assigning `native.OwnerTermination` replaces the prior full termination record with a native-only ledger. Its environment item is absent and its access item is pending, so `Observe` cannot recover already-recorded environment/access timestamps through `Stable`. Replaying an identical native ledger after completed cleanup leaves both statuses `terminated` but moves both observation times to replay time; the probe measured approximately 155 ms of drift. Ordinary repeated native callbacks also recreate unchanged environment observations. Preserve the full prior record while incorporating native observations, and test unchanged times during repeated publication and cleanup replay. This completes the pass-2 timestamp correction without changing outcomes or cleanup semantics.

- [x] [Review][Patch] R3-P3 — Keep the original timestamp of unchanged pending access [src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionOwnerTermination.cs:160]

  Low; E3, normalized finding 13. Independently of R3-P2, `ObserveNative` constructs a new access item on every call. During an ordinary launch-to-completion transition access remains `pending`, but its timestamp changes from launch to completion. A direct probe using observations one second apart preserved `pending` and advanced its timestamp by exactly one second. Preserve the prior item's timestamp when its status is unchanged, while retaining new bearer-expiry/process observations separately. Add a launch/completion assertion. This is another uncovered path in the pass-2 promise to keep the first observation time of unchanged statuses.

- [x] [Review][Patch] R3-P4 — Assert durable launch metadata while the native child is still running [test/Hexalith.Builds.Module.Tests/LocalRunCommittedReviewTests.cs:426]

  Medium; V1, normalized finding 14, pre-verified regression gap. Executor tests inspect `native-termination.json` only after completion; the recovery test constructs its ledger manually. The existing running-suite test checks activation/listing but not the launch ledger. Removing the callback's durable write at `NativeTestExecutor.cs:596` leaves the final write and these assertions intact, allowing a regression that loses the child PID and credential expiry throughout live execution. Extend the gated running-child test to wait for and assert the durable PID, pending native/access statuses, and issued expiry before releasing the child.

- [x] [Review][Patch] R3-P5 — Capture recovery interruption time before cleanup bookkeeping [src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionEngine.cs:1514]

  Low; B9, normalized finding 9. `DownOwnedCoreAsync` has already read the interrupted Starting state before it durably writes `cleanup-request.json`, but passes a fresh `UtcNow` to `FreezeStartupAsync` afterward. That write includes a durable flush, so its latency becomes startup duration on recovery. Capture the observation before the marker write and pass that timestamp to the existing freeze without changing withdrawal or teardown ordering. This is the recovery equivalent of the already-corrected setup-reporting bookkeeping inclusion.

**Verification:** A fresh `dotnet build test/Hexalith.Builds.Module.Tests -c Debug --no-restore -nodeReuse:false` succeeded with zero warnings/errors. The rebuilt xUnit assembly passed `TestResultWriterTests` 31/31, `ExecutingToolIdentityTests` 10/10, and `CompositionProcessTests` 11/11; XML is at `/tmp/bmad-review-2-11-<class>.xml`. `python3 -m unittest discover -s Github/run-module-integration/tests` passed 70/70. These are focused review checks, not a new full-assembly qualification run. Probe source and output are `/tmp/bmad-211-probe-8ez7ul3i/Program.cs` and `results.jsonl`; the probe references the rebuilt Tooling binary and cleans up its detached children. The Builds worktree remains clean and the Platform gitlink is unchanged.

**Rejected** (individual verdicts before deduplication):

- B1 / finding 1 — low: the launch-before-persistence crash window is real and was already recorded as residual risk in pass 2 (E11); handling this narrow crash interval adds an uncertainty branch and is not worth reopening here.
- B2 / finding 2 — low: null or missing termination collections require a malformed rewrite of runner-owned metadata; the atomic typed writer does not produce them. Additional structural-validation guards are not justified by an ordinary reachable producer state.
- B3 / finding 3 — false: the final ledger write is a bounded metadata commit, which the existing contract expressly permits after stopping is exhausted (`test-environment-v1.md`, Local lifecycle results and cleanup). Processing/cleanup continue to subtract from their original stopping timestamp; no execution or stopping budget is renewed.
- B4 / finding 4 — false: v1 diagnostic references are opaque and are never fetched by the offline reader. The producer retains the manifest in durable diagnostics and CI copies the original bytes; descriptor-relative fetching is not a supported consumer behavior.
- B5 / finding 5 — low: arbitrary secret-bearing termination bytes require replacing a trusted classified producer artifact and its declared hash; the new writer emits a fixed projection. Adding a second shape/custody validator for that hypothetical rewrite is not a direct correction to a demonstrated producer path.
- B6 / finding 6 — false: the original C# producer validates exact canonical manifest bytes before retaining them. The Python helper preserves those original bytes as custody rather than producing a second manifest; the noncanonical mock bypasses that producer and does not demonstrate a normal retention failure.
- B7 / finding 7 — false: each new result writer always appends the manifest diagnostic when the owner identity exists, and the termination diagnostic when termination exists. Manually removing references from a fabricated collector input does not establish that a supported producer omits required evidence.
- B8 / finding 8 — false: a persistent ledger-write failure also prevents the engine's subsequent observed-result publication; a transient failure can be followed by successful durable publication. The first actual test outcome remains immutable and later evidence failures are diagnosed, matching the existing pass-1 B2 disposition.
- B10 / finding 10 — false for the claimed normal CLI publication failure: after a cleaner writes `cleanup-request.json`, `EnsureIssuedStateAsync` returns false and the service refuses native launch, so it does not pass a later readiness-based child snapshot into `PopulateOriginalObservations`. This does not promote the separately recorded deferred live-startup question to a verified defect.
- E1 / finding 11 — low: independently repeats B1's already-recorded launch-persistence crash interval; new uncertainty guards for that narrow interval are not justified here.
- E2 / finding 12 — low: independently repeats B2's malformed runner-owned ledger case; no normal typed writer produces null collections, and additional recovery validation adds guards for that hypothetical state.

## Implementation Notes

- Review pass 3 delivery (2026-11-11): the user authorised committing and pushing all completed changes. Builds [`7461fb05ad170375fc0df66e6a39a4d2432e6247`](https://github.com/Hexalith/Hexalith.Builds/commit/7461fb05ad170375fc0df66e6a39a4d2432e6247) was pushed and remotely verified on `feat/2-11-lifecycle-reporting`; its twelve source hashes match the verified run. This supersedes the earlier no-commit/no-remote instruction for delivery only. No merge, release or Platform gitlink update. [Delivery evidence](../../../../implementation-artifacts/evidence/2-11/part-2/review-pass-3-push.json) retains the exact messages and successful pinned commitlint validation.
- Review pass 3 completion (2026-11-10): R3-P1–R3-P5 and the post-implementation corrections are applied and parent-verified. Final Debug build: zero warnings/errors; eleven affected classes: 339/339 C# cases with no skips; Python: 70/70. All six matrix rows and every added regression ran and passed. Twelve changed file hashes stayed stable; schemas, the v1 contract reader and frozen intent are unchanged. See [pass-3 evidence](../../../../implementation-artifacts/evidence/2-11/part-2/README.md#review-pass-3-corrections-2026-11-10). At verification the changes were uncommitted; subsequent authorised delivery is recorded above. The gitlink remains unchanged. Part 2 is done; whole-story tracking stays in progress for the separately open part 3.
- Review pass 3 action (2026-11-10): the user selected **Apply every patch** for R3-P1 through R3-P5. Implement those five unchecked corrections in the existing Builds worktree on top of `4ce510b2b263f8e4ea469638a130f08776ba27a3`; earlier checked tasks are completed context. Preserve the ordinary Builds checkout and Platform gitlink. Leave the new changes uncommitted; no remote operations. Part 3 and all existing deferred entries remain outside this correction run.
- Approval: user approved implementation on 2026-11-10; the frozen block is locked.
- Use Builds worktree `/tmp/hexalith-builds-2-11-part-2-20261110`, branch `feat/2-11-lifecycle-reporting`, from `builds_baseline_commit`. Preserve the existing Builds checkout and Platform gitlink. No remote operations.
- The worktree is separate from the umbrella; required AI.Tools guidance remains at the Platform context location. Do not initialize nested submodules.
- Builds analyzers are errors. Pass `-nodeReuse:false`; run xUnit v3 DLLs with one filter kind per invocation, and verify binary timestamps. Preserve CRLF source formatting.

- Implementation audit: all seven tasks completed; all six matrix rows matched to passing XML cases. Verified 26 source hashes, unchanged schemas/reader, 260 xUnit and 70 Python passes. Code and evidence were read independently of the implementation report. The implementation was then committed locally after the required final verification.

- Completion: parent Debug build passed with zero warnings/errors; nine affected xUnit classes passed 290 cases and Python passed 70. All 28 source hashes stayed stable; schemas and reader are unchanged. All 12 correction groups are resolved, including every added regression; nothing was deferred.
- Builds local commit: `f118c2440101fe67be2c7f7a569cbe2257223a16`. The complete implementation patch and initial reviewed snapshot remain in [part 2 evidence](../../../../implementation-artifacts/evidence/2-11/part-2/README.md). No push or gitlink change.
- Tracking: this part is done. The established user split leaves Story 2.11 in progress while part 3 remains open; the workflow’s generic whole-story review transition does not apply to this partial-story completion.
- Code review pass 2 (2026-11-10): the user chose to apply every patch.
  - All 15 patch entries are fixed in the worktree on top of `f118c244`. The user approved commit and push: Builds `4ce510b2b263f8e4ea469638a130f08776ba27a3` is on `feat/2-11-lifecycle-reporting` and pushed. Merging it into Builds main and releasing are separate steps.
  - Debug build: zero warnings and errors after one SA1118 test fix.
  - The nine affected classes passed 298/298 and Python passed 70/70. The full assembly passed 3,024/3,029 with 0 failures and 5 pre-existing environment skips.
  - Evidence: [review pass 2](../../../../implementation-artifacts/evidence/2-11/part-2/README.md#review-pass-2-corrections-2026-11-10).
  - One maybe-false item is deferred to `../../../deferred-work.md`.

## Spec Change Log

## Review Triage Log

Pass 1 (2026-11-10): independent blind (B), edge (E), verification-gap (V) reviews of the staged implementation; the spec was excluded from the shared review diff and supplied only to the edge layer.

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| B1 | medium | patch G1 | `RunCoreAsync` awaits launch metadata before arming its timeout; the parent token covers combined execution/stopping and cannot enforce the entry deadline. The isolated reviewer probe reproduced a 100 ms timeout extended by a 300 ms callback. |
| B2 | false | reject | The public selected-owner path subsequently writes observed process/termination facts through `RecordTestOutcomeAsync`; a persistent ledger failure makes that publication fail. A transient prelaunch-ledger warning with successful durable final observations does not invalidate an observed passing test or authorize replacing its immutable outcome. No unrecoverable tracking loss with successful publication was demonstrated. |
| B3 | medium | patch G2 | `Observe` falls back to the prepared ledger expiry/access when `native.Launched` is explicitly false. The prepared-only ledger therefore reports issued access without a credential holder. |
| B4 | medium | patch G3 | Setup reporters initialize/hash/persist before `FailAndTearDownAsync` first freezes timing. That bookkeeping occurs after the interruption was observed; the review probe reproduced its inclusion in startup duration. |
| B5 | medium | patch G4 | The newly inserted selection calls `Validate` before the existing root/recorded-gitlink determination. A cancellation during mapping can consequently publish the stale working-tree selection rather than facts from the authoritative declaration. |
| B6 | medium | patch G5 | `RetainAsync` checks only a self-declared digest. Persisted arbitrary manifest JSON can reach a diagnostic marked redacted; no upstream state validation checks this new field's closed manifest shape or canonical bytes. |
| B7 | medium | patch G6 | `PopulateOriginalObservations` verifies original tool identity but only replaces startup duration. A conflicting, internally valid startup origin/deadline/override remains accepted despite known owner values. |
| B8 | medium | patch G7 | Recovery carries prior native PIDs internally but omits them from leftovers when process discovery is unavailable. The probe preserved PID 12345 while emitting no leftover IDs. |
| B9 | false | reject | The cited branches fail state finalization or result/diagnostic publication after physical cleanup has already been observed. They introduce metadata tracking uncertainty, not new uncertainty about stopped processes or deleted access files. Preserving the independently verified termination while cleanup bookkeeping remains incomplete is intentional. |
| B10 | medium | patch G10 | The new cancellation reporter can throw an I/O/receipt persistence error from inside the cancellation catch; sibling catches cannot handle it. Preserve the cancellation response and diagnose unavailable recording. |
| E1 | medium | patch G1 | Independently reproduced B1's timeout extension with a slow launch callback. |
| E2 | medium | patch G2 | Independently reproduced B3's prepared-access/definitive-nonlaunch contradiction. |
| E3 | medium | patch G2 | A later entry's nonlaunch replaces earlier observed native work with `not-applicable`. Preserve actual launch/access history across batch entries; preparing the next entry must not erase it. |
| E4 | medium | patch G7 | Independently reproduced B8's omission of known unresolved native PIDs during discovery failure. |
| V1 | medium | patch G8 | Pre-verified regression gap: result repair masks a missing tool binding in the descriptor actually received by the child. Assert the captured original descriptor, including owner and attached cases. |
| V2 | medium | patch G8 | Pre-verified regression gap: result repair masks missing attached startup measurements. Assert original owner duration, request and deadline in the child-copied descriptor. |
| V3 | medium | patch G9 | Pre-verified regression gap: no owner result test exercises unobserved native stopping or native survivors; attached survivor tests exercise a different implementation. |
| V-O1 | medium | patch G2 | The verification reviewer independently reproduced prepared access remaining pending after a definitive nonlaunch. |
| P1 | medium | patch G11 | Parent audit of legacy recovery: a previously Ready owner can have no committed outcome, execution timing or new native ledger after its old runner exits mid-test. `DownOwnedCoreAsync` calls `RecordTestOutcomeAsync` without native observations, and the fallback in `Observe` labels that missing history `not-applicable` with "No native child was issued." Missing legacy proof must stay unknown until observed cleanup, rather than claim definite nonissuance. |
| P2 | low | patch G12 | The batch-history correction added a separate bounded ledger write before the already-causal cancellation/timeout/nonzero outcome callback. Reorder that write after the immediate callback, preserving the original first-outcome commit precedence while still persisting every nonfinal entry. |

Surviving entries group into G1 (execution timeout), G2 (prepared versus issued native history), G3 (pre-issuance observation), G4 (authoritative selection), G5 (manifest validation), G6 (startup binding consistency), G7 (known process leftovers), G8 (original descriptor assertions), G9 (owner stop-failure assertions), G10 (recording-failure cancellation). These are direct corrections using demonstrated states and existing internal surfaces; no intent or public API change is needed.

G11 preserves unknown legacy native/access history during recovery; explicit new-run nonlaunch and prelaunch setup cancellation remain definite unissued observations.

G12 restores first-outcome publication before the additional per-entry ledger persistence; this is a direct block reorder with unchanged data and budgets.

Resolution: G1–G12 are fixed and parent-verified. The final nine-class run passed all 290 cases, including child-descriptor, timeout, failed-launch/batch history, legacy recovery, malformed-manifest, conflicting-startup and cancellation-recording regressions. B2 and B9 remain rejected on the documented refutations. No deferred entries resulted from review.

### Pass-3 implementation check (2026-11-10)

After the five approved corrections, the build workflow ran three independent reviews of their incremental Builds diff. All three completed; the verification reviewer resumed after the shared-workspace guidance location was supplied. Seventeen findings were graded individually before grouping: thirteen findings formed nine small correction groups, four were rejected, and none required an intent change or a new deferral. The corrections remain within R3-P1–R3-P5. Final verification is recorded with the completion evidence below.

| Finding | Verdict | Route | Evidence / correction |
| --- | --- | --- | --- |
| Check B1 | medium | patch C1 | An exception from the first outcome callback skipped final durable termination publication. The final ledger write now runs in `finally`, and the fallback first-outcome cache receives the final termination facts without changing its outcome. Both callback cases assert durable output. |
| Check B2 | medium | patch C2 | Mid-scan cancellation discarded already discovered PIDs. Scans now return partial observations with `verified=false`, and stopping checks cancellation before each kill. The real-child cancellation regression asserts that its PID remains reported and the child remains alive after the allowance ends. |
| Check B3 | medium | patch C3 | Exact UID-line matching could exclude a new unreadable descendant with changed credentials. A new live unreadable process now makes private discovery unverified regardless of UID; only a matching pre-launch PID/start identity or a zombie can be excluded. |
| Check B4 | low | reject | Keeping the initial failed-stop observation is conservative and does not claim stopped work. Reconciliation adds a recovery branch for a narrow failed-stop race; existing exact cleanup already advances native termination after verified absence. |
| Check B5 | low | patch C4 | Environment-filtering children can remove the existing ownership tags. The README now explicitly limits discovery proof to tag-preserving work and states that this supplies no process-containment proof; this correction does not introduce a process sandbox or change ownership policy. |
| Check B6 | medium | patch C5 | The pre-launch process baseline was Linux-only. It is now captured on all supported hosts and passed to Windows/macOS discovery, with PID/start identity checked before exclusion. |
| Check B7 | low | patch C6 | The documentation now says selected native entries; the legacy executor is outside this producer's declared-suite behavior. No legacy executor or public contract was changed. |
| Check B8 | low | patch C7 | The child marker could become visible before its JSON was complete. The fixture now writes to a temporary file and atomically renames it before the parent reads it. |
| Check B9 | false | reject | No production caller supplies the proposed older multi-entry native snapshot after a newer one: owner execution/callbacks are awaited sequentially, and foreign cleanup supplies `native=null`. A fabricated stale internal-method argument does not establish that loss in cleanup/reconnect. |
| Check B10 | low | reject | PID reuse between discovery and the existing kill helper is a narrow pre-existing scanner race. Carrying and rechecking an additional identity through every kill adds guards beyond this demonstrated tag-isolation correction; no ordinary reproduction was supplied. |
| Check E1 | medium | patch C3 | Independently identifies the changed-UID unreadable-process exclusion. New unreadable private-scope work now stays unverified. |
| Check E2 | medium | patch C2 | Independently identifies loss of discovered PIDs during cancellation. Partial observations survive and no kill begins after the token is cancelled. |
| Check E3 | low | reject | Same conservative failed-stop case as Check B4; no false terminated observation occurs, and verified exact cleanup remains the retry path. |
| Check E4 | low | patch C7 | Independently identifies the incomplete JSON marker publication; the marker is now published atomically. |
| Check E5 | medium | patch C3 | Claim check independently confirms the same UID-based false-absence path. The private scan no longer excludes new live unreadable processes by their UID line. |
| Check V1 | medium | patch C8 | Pre-verified gap: the supported-host test used only the public run tag. Its public/private theory now checks discovery/removal of the native tag, preserves another native execution, and preserves retained owner work. It runs on Linux here and also targets the Windows/macOS reader on those hosts. |
| Check V2 | medium | patch C9 | Pre-verified gap: first-outcome recording could renew descendant stopping without a failing assertion. A real detached-child test exhausts a one-second stop allowance in recording, then asserts failed native termination and a still-live child until test teardown. |

The frozen intent, original first outcomes, v1 schemas/contract reader, qualifications, pins, ordinary Builds checkout and Platform gitlink are preserved. The existing deferred live-startup question remains untouched.

## Verification

- Implement in an isolated Builds worktree from the recorded baseline; preserve the Platform gitlink and checked-out Builds files. No push/publication.
- Run `dotnet build test/Hexalith.Builds.Module.Tests -c Debug -nodeReuse:false`; execute the built xUnit v3 assembly with `-class` for each affected test class listed above.
- Run `python3 -m unittest discover -s Github/run-module-integration/tests`; validate emitted documents with `TestEnvironmentContractReader` and confirm schema bytes unchanged.

### [spec-2-11-supervise-attached-declared-suite-runs.md](../../../archive-v6/spec-2-11-supervise-attached-declared-suite-runs.md)

- Original build status: done.
- Recorded baseline: ff0b9c73f4d5454915da8da5d1500a56d6667e78.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** An attachment only records a hold. The attaching process runs its own tests with no runner-owned work or access. Expiry or withdrawal therefore stops nothing, and `termination` stays `not-yet-populated`. Declared suites refuse attachment (HXC002), so Story 2.10 cannot produce its owner-cancel-hold or attached-failure-expiry rows, locally or in CI.

**Approach:** `hexalith-module test` runs a declared suite as an attached run of a compatible owner. The runner admits the hold and owns the child process and its per-attachment access. It stops both at the earliest of expiry, withdrawal or the run's own cancellation, always before owner teardown. It then publishes the attached result (`role: attached`) with `termination` populated.

## Boundaries & Constraints

**Always:**
- Reuse the existing admission, hold limits, lineage and retry rules. The first outcome and the original `expiresAt` never change. A late success after expiry stays `withdrawn`.
- The runner's UTC clock decides expiry. The child is stopped at `expiresAt` even mid-execution. Execution deadlines and retries never extend a hold.
- Owner cancellation, developer stop or CI job end follows this order: owner state, then durable withdrawal (existing), then stop attached work and end its access, then record termination. Only after that are owner resources stopped.
- A stopping or access failure is recorded as `failed` items plus `leftoverWorkIds` with diagnostics. It never extends the hold and never grants evidence. Teardown then follows the existing leftover and retry rules.
- An attached run's own cancellation ends only that run, as `cancelled`.
- Each attachment is isolated. It gets its own workspace, descriptor (`role: attached`), credential channel and report paths. Its token is narrowed to the attached run and expires no later than `expiresAt`. The owner's gate and paths are never shared.
- A local attached failure retains the environment (existing HXI012). CI never retains.
- The attached result goes to `diagnostics/<attachedRunId>/test-result.json`. It must be v1-valid, including HXT107.
- The hold-only `attach` / `attach --end` interface is preserved. Its termination items are `not-applicable`.
- **Decision (2026-11-10, user): the live owner hosts attached work.**
  - `test --attach-to` admits the hold and hands an execution request to the live owner `test` process. The owner mints the narrowed token from its in-memory key, then launches the child and stops it in-process before its own teardown. No AppHost change, and the key is never persisted.
  - With no live owner (for example, a failed local owner that has exited), attached-suite execution is refused before admission. Hold-only `attach` still works.
  - A failed local owner command stays open until its runner-owned attached runs end.
- **Decision (2026-11-10, user): when access counts as ended.**
  - Token `exp = min(execution deadline, expiresAt)`. The token is handed only to the child.
  - `environmentAccess` is `terminated` once the process tree is killed, a run-tag scan finds no surviving process tagged with the attached run, and the attachment's credential and descriptor files are deleted. Its diagnostic states "bearer valid until `<exp>`; no holder".
  - A surviving process or undeletable file makes the item `failed`, with its IDs in `leftoverWorkIds`.
  - No service-side revocation.

**Never:**
- Change policy v1, the v1 schema or reader invariants; only existing slots may be filled.
- Populate the executing tool or startup duration (part 2).
- Edit the Parties caller (part 3).
- Accept, qualify or pin a tool (Story 2.10).
- Attach hosted, developer-started or cross-job targets.
- Attach suites that need the owner's retention gate or access observation.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Pass | Suite passes before `expiresAt` | `passed`; hold ends `terminal-outcome`; work and access `terminated` | N/A |
| Attached failure | Suite fails (local / CI) | `failed`; local env retained, owner untouched | HXI012 locally |
| Expiry mid-run | Child still running at `expiresAt` | Tree stopped, access ended; `withdrawn`/`hold-expired` at `expiresAt` | A late child report is ignored |
| Owner withdrawal | Owner cancelled, `down`, or CI job end with an active child | `withdrawn` with the owner cause; work and access ended before any owner resource stops | N/A |
| Own cancel | Ctrl+C on the attached command | `cancelled`; owner and other attachments untouched | N/A |
| Stop failure | Child survives the stop allowance | Item `failed`, PIDs in `leftoverWorkIds`, outcome unchanged | No extension; leftovers listed |
| Retry | Same request id | Same lineage and expiry; refused after expiry | HXR036 |
| Refused | Incompatible or closed owner, gate-requiring suite, `--filter`/`--evidence` | No admission, no child | HXR033–035 / HXC002 |

</frozen-after-approval>

## Code Map

B = `references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling`, T = `references/Hexalith.Builds/test/Hexalith.Builds.Module.Tests`.

- `B/Runtime/ModuleCommandExecutionService.cs`
  - :1095-1114: the HXC002 `runId` refusal in `ExecutePlatformAsync`.
  - :1380-1505: owner post-run flow (CI withdrawal, local observe, success hold wait, owner-cancel withdrawal).
  - :1580-1601: the `StopSessionAsync`/down call sites that termination must precede.
- `B/Runtime/NativeTestExecutor.cs:364-601` `ExecuteSelectedAsync`.
  - Token :431-435, endpoint secrets :437, gate :481, handoff :468.
  - Paths are keyed to the owner, so they collide across concurrent runs.
  - Parameterize it for an attached identity rather than forking it.
- `B/Runtime/CompositionProcess.cs:231-302` `RunSelectedAsync` tree-kill. A kill timeout is silently swallowed at :289-292 and must surface as a stop failure with the surviving PIDs.
- `B/Runtime/CompositionAttachAdmission.cs`: `AdmitAsync`, `EndAsync`, `Retry`, `FinishedOwnerReason` (admission is open while the owner is Ready with no `TestRun`, or local failure-retained).
- `B/Runtime/CompositionAttachment.cs`: the record, `IsConsistent`, `HasConsistentOutcome`, `ToContract`.
- `B/Runtime/CompositionAttachmentStore.cs`: the `UpdateCoreAsync` lock, `WithdrawAsync`, `ObserveAsync`, `WaitForHoldsOrFailureAsync`. Extend the internal `hexalith.g4-run-attachments.v1` record; existing documents must stay readable.
- `B/Runtime/CompositionEngine.cs`: `DownOwnedCoreAsync` :1412-1498 (withdraw, then stop) and `FailAndTearDownAsync` :1911-2031 (CI).
- `B/Runtime/CompositionRunResourceScanner.cs`: run-ID env-tag discovery, used to find leftover attached processes.
- `B/TestEnvironment/TestEnvironmentDescriptorWriter.cs:113` and `TestResultWriter.cs:42-56,186,279`: role hard-coded to owner, and `termination` unpopulated.
- `B/TestEnvironment/TestEnvironmentContractReader.cs:224-303`: attached-role validation already exists. Do not change it.
- `references/Hexalith.Builds/src/libraries/Hexalith.Builds.Module.Cli/ModuleCommandApplication.cs`: `attach` :188-256 and the `test` options :356-382.
- T: the `AttachAdmissionTests.cs` `OwnerRun.StartAsync` fixture (:1904, a `runner.py` child with barriers), `NativeTestExecutorTests.cs`, `ModuleTestSelectionTests.cs:40,68` (the attachment-refusal case to invert), `CiRunLifecycleTests.cs`, `TestResultWriterTests.cs`.

## Tasks & Acceptance

Follows the 2026-11-10 decisions above. Work in a scratch worktree branch cut from Builds `origin/main`, and leave `references/Hexalith.Builds` untouched.

**Execution:**
- [x] `B/Runtime/AttachedSuiteSupervisor.cs` (new): the owner-side supervisor. It runs a liveness lease, takes requests under the attachment lock and prepares the per-attachment workspace. It launches the child, then races child end against `expiresAt`, withdrawal, an attached-cancel request and owner cancellation. It stops the child, ends access, records termination and writes the attached result. It drains before any owner teardown.
- [x] `B/Runtime/NativeTestExecutor.cs`, `B/Runtime/CompositionProcess.cs`: attached identity, paths and narrowed token, with no owner gate. Report stop failures.
- [x] `B/Runtime/CompositionAttachment.cs`, `B/Runtime/CompositionAttachmentStore.cs`: add an execution kind and termination observations to the internal record.
- [x] `B/Runtime/ModuleCommandExecutionService.cs`, `B/Runtime/CompositionEngine.cs`:
  - Replace the HXC002 refusal with the attacher path: admit, request, await, then relay the result and exit code. If the owner never picks up the request, record the run as `failed`.
  - Drain the supervisor after withdrawal and before stopping.
  - A `down` from another process waits within the stop budget, then kills tagged leftovers and records them.
- [x] `B/TestEnvironment/TestResultWriter.cs`, `B/TestEnvironment/TestEnvironmentDescriptorWriter.cs`: attached-role documents with `termination` populated.
- [x] `.../Module.Cli/ModuleCommandApplication.cs`: `test --attach-to <owner-run-id>`, `--hold-seconds`, `--attachment-request-id`. Refuse them together with `--with-owner`, `--candidate-request`, `--evidence`, `--filter` or `--ci-owner-receipt`.
- [x] `T/AttachedSuiteExecutionTests.cs` (new), plus inverting `ModuleTestSelectionTests`: one case per matrix row, local and CI, using real `runner.py` children.
- [x] `references/Hexalith.Builds/README.md` and `_bmad-output/implementation-artifacts/evidence/2-11/README.md`: usage, limits, revisions and test results.

**Acceptance Criteria:**
- Given an owner with an active attached child, when `down` runs from another terminal, then the attached work and access are terminated (or recorded as failed) before the first owner resource stops.
- Given two concurrent attachments, when one is withdrawn or expires, then the other attachment and the owner keep running.
- Given any attached result, when read by `TestEnvironmentContractReader`, then it validates with `role: attached`, matching hold reason/cause and populated `termination`.

## Implementation Notes

- Setup (2026-11-10, orchestrator):
  - Builds work happens in the worktree `/tmp/claude-1000/-home-administrator-projects-hexalith-platform/031b0047-a750-476d-9302-1bebd8191837/scratchpad/builds-2-11`, on branch `feat/2-11-supervised-attached-suites`. The branch was cut from `builds_baseline_commit` and has no upstream.
  - Commit there with Conventional Commits, validated by the worktree's pinned commitlint. Never push.
  - Platform-side files (the evidence README, this spec) stay in the Platform checkout, uncommitted.
  - Builds analyzers are errors. Other sessions build concurrently, so always pass `-nodeReuse:false` and check DLL timestamps.
  - The xUnit v3 runner ANDs `-class` with `-method` filters. Use one kind per invocation.
  - The full Module.Tests run takes about 10 minutes, with about 10 known load flakes (`WorkspaceCommandModeTests`, an `McpCliRunBuildTests` deadline case, `ReadinessDeadlineObservationSharesStoppingBudgetAsync(timeout)`). Rerun those alone before treating them as regressions.
- Implementation (2026-11-10): Builds commit `08db49e8c525d3a8f6116eb4b8b11278d415598b` on the worktree branch. The implementer made these choices where the spec was silent:
  - `attach --end` refuses a runner-owned suite with HXR036 `runner-owned-attachment`.
  - A retry that presents a hold-only lineage becomes a suite run, keeping the same expiry.
  - Attached results are always `baseline-only`.
  - New diagnostics: HXI013 (attached runs stopped) and HXR038 (leftovers).
  - The public `ModuleCommandExecutionService.ExecuteAsync` gains an optional `attachedSuite` parameter, which changes its compiled signature.
  - The new process-discovery override hook is test-only.
  - A `down` from another terminal waits up to half the suite's stop budget for the live owner.
  - The pickup timeout is 30 s.
- Known limits:
  - Owners that require routing-catalog observations are not refused before admission, so the attached run fails as `startup-failure` after it is admitted.
  - A real tree-kill timeout is reported in code, but the stop-failure test reproduces it only through the test-only discovery hook.
- Orchestrator verification:
  - The diff was read in full.
  - Every task and acceptance criterion is satisfied, and every matrix row has a covering test that ran.
  - Independent reruns passed: `AttachedSuiteExecutionTests` 25/25 and `ModuleTestSelectionTests` 46/46.

## Spec Change Log

## Review Triage Log

Pass 1 (2026-11-10). Layers: verification-gap (VG), blind (B), edge-case (E).

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| VG1 | medium | patch (G16) | Pre-verified gap. Nothing tests `attach --end` refusing a runner-owned suite (HXR036 `runner-owned-attachment`). Without the guard, the store is written with an inconsistent `Cause` and the child keeps running. |
| VG2 | medium | patch (G4) | Pre-verified gap. `RecordExecutionAsync` is never exercised. The behaviour is replaced by a refusal under G4, so the test must cover that refusal. |
| VG3 | medium | patch (G17) | Pre-verified gap. Expired, `closed`, dead-PID and start-time-mismatched leases never reach `IsLiveAt`. The only negative test deletes the lease file. |
| VG4 | medium | patch (G18) | Pre-verified gap. No test reaches `TerminateForeignAsync`/`DrainForeignAsync` termination: the lease holder is always the test process, and `Recorder` is never asserted. |
| VG5 | medium | patch (G19) | Pre-verified gap. Nothing tests the owner's `ResolveSelection` re-check (hashes, `Compatible`, gate). Every refusal test stops before admission. |
| VG6 | medium | patch (G20) | Pre-verified gap. These refusals are untested: `--hold-seconds`/`--attachment-request-id` without `--attach-to`, more than one profile, a mismatched mode, and a v1 manifest with `--attach-to`. |
| VG-O1 | medium | patch (G3) | Verified. The `PresentedRequestId` branch returns the lineage without comparing its `Execution` profile or hashes with the request. `AttachedSuiteCommand` then relays that other suite's result. |
| VG-O2 | false | reject | `AttachedSuiteCommand.cs:88` can only see an acceptance without `Execution` when `request.Execution` is null. That never happens for `--attach-to`: both the new and the retry branches return an attachment carrying an execution, or a refusal. |
| VG-O3 | medium | patch (G4) | Verified. A live hold-only lineage is converted into a runner-owned suite, and its holder's `attach --end` is then refused. That breaks the frozen "hold-only attach / attach --end interface is preserved". |
| B1 | medium | patch (G2) | Verified. `WriteAttachedAsync` builds `accessStatement` as "…; no holder" whenever a bearer expiry exists, even when the access item is `failed`. The published diagnostic then contradicts the termination record. |
| B2 | medium | patch (G1) | Verified. `DrainAsync` reports only runs in its current `active` snapshot. The CI, owner-cancel and override drains append HXR038 only to result diagnostics, and the later `DownOwnedCoreAsync` drain sees no active runs. Owner cleanup is then recorded `complete` while a tagged attached process survives. |
| B3 | low | patch (G10) | Verified. The fallback publish passes `[RuleId ?? "HXT009"]`, so a passed record carries HXT009. A fallback publish can also overwrite the owner's richer result in the short window before the owner marks it published. |
| B4 | low | patch (G10) | Verified. An external `down` waits half the stop budget, so it can run `TerminateForeignAsync` concurrently with a healthy owner. Termination is first-writer-wins and harmless; the harm is the publication overwrite in G10. |
| B5 | low | patch (G9) | Verified. `ForceTerminateAsync` records termination but never publishes. If the second drain also times out and the attacher is gone, the result stays unpublished. |
| B6 | low | reject | The post-admission re-read already falls back to the pre-admission owner (`?? owner`). A null owner or an IO error here needs the owner state to vanish or turn unreadable right after admission. That is unlikely, and the fix adds guards. |
| B7 | medium | patch (G3, G4) | Verified. Same two defects as VG-O1 (suite mismatch on reconnect) and VG-O3 (hold-only takeover). |
| B8 | low | patch (G8) | Verified. Expiry, cancel and drain call `RecordOutcomeAsync` (lock wait plus 10 s) before `Signal`, so under contention the child can outlive `expiresAt` by seconds. `RecordOutcomeAsync` already lets expiry win by timestamp, so signalling first is safe. |
| B9 | low | reject | Verified, but only reachable when an older tool rewrites a new owner's `attachments.json` against the same state directory. Everyday use and the 2.10 campaign run one fixed tool. The fix needs schema-version machinery. Residual risk noted in the summary. |
| B10 | low | patch (G15) | Verified. Endpoint secrets (shared Dapr token) and token scopes are copied unchanged; only `runId`/`sub` and `exp` change. This matches decision 2A, but the README and access detail don't state the limit. |
| B11 | low | reject | The in-session `DownOwnedCoreAsync` drain is a near no-op in production: holds have ended, or the owner-cancel path has already drained. The new test would need new fixture infrastructure. |
| B12 | medium | patch (G17, G18) | Verified. The host-lost, PID-reuse and stale-open-lease paths are untested because the holder is always the test process. A lease naming an exited PID makes them testable in-process. |
| B13 | medium | patch (G21) | Verified. The task asks for local and CI cases, but CI covers only pass, failure and job end. Neither `ci-job-cancelled` nor CI expiry is asserted, and those are the CI rows of 2.10. The evidence README overstates coverage and omits the peer-expiry row. |
| B14 | low | patch (G20) / reject | The Memories `functional-retention` refusal is untested; it joins G20. Package mode, the late-success-after-expiry race and the test-name nits are rejected: `RecordOutcomeAsync` decides by `now >= ExpiresAtUtc` by construction, and the names are cosmetic. |
| E1 | medium | patch (G1) | Same root cause as B2. |
| E2 | low | patch (G14) | Verified. `cancelGiveUp` is set before the cancel-request write. If that write throws, it is never retried, and Ctrl+C is later recorded as `failed`/`test-failure`. The fix is a direct reordering. |
| E3 | medium | patch (G3) | Same as VG-O1. |
| E4 | low | reject | A reconnect after the owner passed is refused by the existing `CheckOwnerState` rule, the same as for hold-only retries. The lease is only closed while running during a drain, when the run is ending anyway. |
| E5 | medium | patch (G4) | Same as VG-O3. |
| E6 | medium | patch (G5) | Verified. `TerminateAsync` calls `Kill(entireProcessTree)` on reported PIDs (including `ForceTerminateAsync`'s `run.ProcessId`) without checking that they still carry the attached run tag. A reused PID would take down an unrelated tree. |
| E7 | low | patch (G11) | Verified. With `LaunchedAtUtc` set and an early executor return, `launched=true` and the bearer expiry falls back to `expiresAt`. The record then claims terminated work and a bearer that was never issued. |
| E8 | low | patch (G12) | Verified. `ForceTerminateAsync` gives each unfinished run its own sequential 3 s, unlinked to the owner bound. |
| E9 | low | reject | `TryCloseWhenIdleAsync` runs only when `_runs` is empty. A lock failure can withdraw only a not-yet-picked request as `cleanup`, which is rare; the fix adds retry logic. |
| E10 | low | patch (G13) | Verified. `IsPending` ignores `EndedAtUtc`, so a request withdrawn before pickup is picked up and the owner's endpoint secrets are copied into a new workspace before being deleted. |
| E11 | low | reject | Same as B6. |
| E12 | false | reject | `HoldPollInterval` is an internal option that only tests set, defaulting to 1 s. No user path sets zero or a negative value. |
| E13 | low | reject | Lease renewal only stalls past 10 s under repeated 5 s lock timeouts within one pass, which is rare. An independent timer adds complexity. |
| E14 | medium | patch (G6) | Verified. Attached `dotnet test` children run without `-nodeReuse:false` or `-p:UseSharedCompilation=false`, so reusable MSBuild and compiler-server nodes inherit the attached run tag. The run-tag kill at attachment end can then break owner or peer builds reusing those nodes. Those nodes also hold the bearer in their environment. |
| E15 | low | patch (G8) | Same as B8. |
| E16 | low | reject | This needs an already-cancelled bound plus a microsecond window between `TryAdd` and the `Completion` assignment. The draining flag means that run never launches a child, so the outcome is a late not-applicable record. |
| E17 | medium | patch (G7) | Verified. When `DrainForeignAsync` throws, for example on an exhausted bound, the engine only adds a recording failure and still stops owner resources while the attached child lives. 2.7's rule is no teardown when withdrawal or report cannot be recorded (`WithdrawalRefusal`). |

## Verification

**Commands:**
- `dotnet build test/Hexalith.Builds.Module.Tests -c Debug -nodeReuse:false` (in the worktree) -- expected: 0 warnings/errors and a fresh DLL timestamp
- `dotnet exec <bin>/Hexalith.Builds.Module.Tests.dll -class <C>`, with C in AttachedSuiteExecutionTests, AttachAdmissionTests, ModuleTestSelectionTests, CiRunLifecycleTests, TestResultWriterTests, TestEnvironmentContractReaderTests, ModuleRunnerReviewRegressionTests, LocalRunSourceReviewTests, NativeTestExecutorTests -- expected: all pass
- Full Module.Tests assembly -- expected: only the known load flakes, each passing when rerun alone

